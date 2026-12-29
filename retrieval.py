"""Splits help articles by heading and ranks the sections with BM25."""
import math
import re
from collections import Counter
from dataclasses import dataclass

STOP = set("a an the is are was be to of in on for and or i my me you your we our it do does can how what when where "
           "which who long much will with from at by this that have has if get work".split())


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    # Very light stemming so "returns" matches "return".
    stems = (w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words)
    return [w for w in stems if w not in STOP]


@dataclass(frozen=True)
class Section:
    article_id: int
    title: str
    text: str


def split(article_id: int, title: str, body: str) -> list[Section]:
    """One section per '## ' heading. Text before the first heading belongs to the article itself."""
    intro, *parts = re.split(r"^## ", body, flags=re.M)
    sections = [Section(article_id, title, intro.strip())] if intro.strip() else []
    for part in parts:
        heading, _, text = part.partition("\n")
        if text.strip():
            sections.append(Section(article_id, heading.strip(), text.strip()))
    return sections


class Index:
    def __init__(self, sections: list[Section], k1: float = 1.5, b: float = 0.75):
        self.sections, self.k1, self.b = sections, k1, b
        # The title is counted twice because it says what the section is about.
        self.bags = [Counter(tokens(f"{s.title} {s.title} {s.text}")) for s in sections]
        self.lengths = [sum(bag.values()) for bag in self.bags]
        self.average = sum(self.lengths) / max(len(self.lengths), 1)
        self.df = Counter(word for bag in self.bags for word in bag)

    def search(self, query: str, limit: int = 3) -> list[tuple[Section, float]]:
        words, n, scored = set(tokens(query)), len(self.sections), []
        for section, bag, length in zip(self.sections, self.bags, self.lengths):
            score = 0.0
            for word in words & bag.keys():
                idf = math.log(1 + (n - self.df[word] + 0.5) / (self.df[word] + 0.5))
                tf = bag[word]
                score += idf * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * length / self.average))
            if score > 0:
                scored.append((section, score))
        return sorted(scored, key=lambda pair: -pair[1])[:limit]
