import base64
import hashlib
import hmac
import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from answering import Answerer
from db import Database

STATIC = Path(__file__).parent / "static"


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    conversation_id: str | None = Field(default=None, max_length=64)


class NewTicket(BaseModel):
    conversation_id: str = Field(max_length=64)
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    note: str = Field(default="", max_length=1000)


class ArticleIn(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    body: str = Field(min_length=1, max_length=50_000)


class TicketStatus(BaseModel):
    status: Literal["open", "closed"]


class RateLimit:
    """Sliding window per client address, held in memory (one server process)."""

    def __init__(self, limit: int, window: float = 60):
        self.limit, self.window, self.hits = limit, window, defaultdict(deque)

    def __call__(self, request: Request) -> None:
        now, key = time.monotonic(), request.client.host if request.client else "unknown"
        if len(self.hits) > 10_000:
            self.hits = defaultdict(deque, {k: q for k, q in self.hits.items() if q and q[-1] > now - self.window})
        hits = self.hits[key]
        while hits and hits[0] <= now - self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            raise HTTPException(429, "Too many messages. Please wait a minute.")
        hits.append(now)


def create_app(db: Database, admin_password: str, origins: list[str], api_key: str = "", model: str = "",
               transport: httpx.AsyncBaseTransport | None = None, per_minute: int = 20) -> FastAPI:
    if not admin_password:
        raise RuntimeError("Set ADMIN_PASSWORD (see .env.example)")
    app, answerer, limit = FastAPI(title="Support Chatbot"), Answerer(db, api_key, model, transport), RateLimit(per_minute)
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["content-type"])

    # ---- Public: used by the widget ----
    @app.post("/api/chat", dependencies=[Depends(limit)])
    async def chat(body: Ask) -> dict:
        question = body.question.strip()
        if len(question) < 2:
            raise HTTPException(422, "Please type a question.")
        conversation = body.conversation_id if body.conversation_id and db.exists(body.conversation_id) else db.start()
        text, sources, answered = await answerer.answer(question, db.messages(conversation))
        db.save_exchange(conversation, question, text, answered)
        return {"conversation_id": conversation, "answer": text, "sources": sources, "answered": answered}

    @app.get("/api/chat/{conversation}")
    def history(conversation: str) -> list[dict]:
        if not db.exists(conversation):
            raise HTTPException(404, "Conversation not found")
        return [{"role": m["role"], "text": m["text"]} for m in db.messages(conversation)]

    @app.post("/api/tickets", status_code=201, dependencies=[Depends(limit)])
    def ticket(body: NewTicket) -> dict:
        if not db.exists(body.conversation_id):
            raise HTTPException(404, "Conversation not found")
        return {"ticket": db.add_ticket(body.conversation_id, body.email, body.note.strip())}

    # ---- Admin ----
    def admin(request: Request, authorization: str = Header(default="")) -> None:
        try:
            given = base64.b64decode(authorization.removeprefix("Basic "))
        except ValueError:
            given = b""
        digest = lambda value: hashlib.sha256(value).digest()
        if not hmac.compare_digest(digest(given), digest(f"admin:{admin_password}".encode())):
            raise HTTPException(401, "Sign in required", {"WWW-Authenticate": 'Basic realm="Support Chatbot"'})
        # Other websites cannot send this header without CORS permission, which stops forged requests.
        if request.method != "GET" and "x-admin-action" not in request.headers:
            raise HTTPException(403, "Missing X-Admin-Action header")

    def found(ok: bool) -> dict:
        if not ok:
            raise HTTPException(404, "Not found")
        return {"ok": True}

    api = APIRouter(prefix="/api/admin", dependencies=[Depends(admin)])
    api.get("/stats")(lambda: db.stats())
    api.get("/articles")(lambda: db.articles())
    api.get("/conversations")(lambda: db.conversations())
    api.get("/unanswered")(lambda: db.unanswered())
    api.get("/tickets")(lambda: db.tickets())

    @api.get("/conversations/{id}")
    def conversation(id: str) -> list[dict]:
        found(db.exists(id))
        return db.messages(id)

    @api.post("/articles", status_code=201)
    def create(body: ArticleIn) -> dict:
        return {"id": db.add_article(body.title, body.body)}

    @api.put("/articles/{id}")
    def update(id: int, body: ArticleIn) -> dict:
        return found(db.update_article(id, body.title, body.body))

    @api.delete("/articles/{id}")
    def delete(id: int) -> dict:
        return found(db.delete_article(id))

    @api.put("/tickets/{id}")
    def ticket_status(id: int, body: TicketStatus) -> dict:
        return found(db.set_ticket(id, body.status))

    app.include_router(api)

    # ---- Pages ----
    app.get("/health")(lambda: {"ok": True})
    app.get("/widget.js", include_in_schema=False)(lambda: FileResponse(STATIC / "widget.js"))
    app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")
    app.get("/", include_in_schema=False)(lambda: FileResponse(STATIC / "store.html"))
    app.get("/admin", include_in_schema=False, dependencies=[Depends(admin)])(lambda: FileResponse(STATIC / "admin.html"))
    return app


def from_env() -> FastAPI:
    """Run with: uvicorn app:from_env --factory"""
    return create_app(
        Database(os.getenv("DB_PATH", "chatbot.db")), os.getenv("ADMIN_PASSWORD", ""),
        [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()],
        os.getenv("OPENAI_API_KEY", ""), os.getenv("OPENAI_MODEL", ""))
