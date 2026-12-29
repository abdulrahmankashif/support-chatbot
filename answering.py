"""Finds the relevant help sections, then answers with an LLM or with the article text itself."""
import logging
import threading

import httpx

from db import Database
from retrieval import Index, Section, split

MIN_SCORE = 1.0
NO_ANSWER = "I couldn't find that in our help articles. You can leave your email and our team will reply."
log = logging.getLogger("chatbot")


class Answerer:
    def __init__(self, db: Database, api_key: str = "", model: str = "", transport: httpx.AsyncBaseTransport | None = None):
        self.db, self.api_key, self.model, self.transport = db, api_key, model, transport
        self._lock, self._revision, self._index = threading.Lock(), None, None

    def index(self) -> Index:
        revision = self.db.revision()
        with self._lock:
            if revision != self._revision:
                self._index = Index([s for a in self.db.articles() for s in split(a["id"], a["title"], a["body"])])
                self._revision = revision
            return self._index

    def find(self, query: str) -> list[Section]:
        hits = self.index().search(query)
        # Weak matches next to a strong one are usually a shared common word, so they are dropped.
        return [s for s, score in hits if score >= max(MIN_SCORE, hits[0][1] * 0.5)]

    async def answer(self, question: str, history: list[dict]) -> tuple[str, list[str], bool]:
        """Returns (text, source titles, whether it was answered)."""
        sections, use_llm = self.find(question), bool(self.api_key and self.model)
        if use_llm and not sections:
            # "And how much is it?" only makes sense together with the previous question.
            previous = [m["text"] for m in history if m["role"] == "user"][-1:]
            sections = self.find(" ".join([*previous, question])) if previous else []
        if not sections:
            return NO_ANSWER, [], False
        if use_llm:
            try:
                text = await self._ask_llm(question, history, sections)
                if text == NO_ANSWER:
                    return NO_ANSWER, [], False
                return text, [s.title for s in sections], True
            except (httpx.HTTPError, LookupError, TypeError, ValueError, AttributeError):
                log.exception("LLM call failed; replying with the matching article")
        return sections[0].text, [sections[0].title], True

    async def _ask_llm(self, question: str, history: list[dict], sections: list[Section]) -> str:
        context = "\n\n".join(f"[{s.title}]\n{s.text}" for s in sections)
        messages = [{"role": "system", "content":
                     "You are a customer support assistant. Answer only from the help sections below, in at most three "
                     f"sentences. If they do not contain the answer, reply exactly: {NO_ANSWER}\n\n{context}"}]
        messages += [{"role": "user" if m["role"] == "user" else "assistant", "content": m["text"]} for m in history[-6:]]
        messages.append({"role": "user", "content": question})
        async with httpx.AsyncClient(timeout=20, transport=self.transport) as http:
            res = await http.post("https://api.openai.com/v1/chat/completions", json={"model": self.model, "messages": messages},
                                  headers={"Authorization": f"Bearer {self.api_key}"})
            res.raise_for_status()
            return res.json()["choices"][0]["message"]["content"].strip()
