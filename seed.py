"""Loads the sample help articles into an empty database: python seed.py"""
import os
from pathlib import Path

from db import Database

if __name__ == "__main__":
    db = Database(os.getenv("DB_PATH", "chatbot.db"))
    if db.articles():
        raise SystemExit("The database already has articles. Nothing was changed.")
    for path in sorted((Path(__file__).parent / "seed").glob("*.md")):
        title, _, body = path.read_text(encoding="utf-8").partition("\n")
        db.add_article(title.removeprefix("# ").strip(), body.strip())
    print(f"Added {len(db.articles())} articles.")
