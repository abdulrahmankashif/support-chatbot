"""SQLite storage. One short-lived connection per operation keeps it safe across threads."""
import sqlite3
import time
import uuid
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, updated_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS conversations (
  id TEXT PRIMARY KEY, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('user', 'bot')), text TEXT NOT NULL,
  answered INTEGER, created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS by_conversation ON messages (conversation_id, id);
CREATE TABLE IF NOT EXISTS tickets (
  id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  email TEXT NOT NULL, note TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open', created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value INTEGER NOT NULL);
INSERT OR IGNORE INTO meta VALUES ('articles_revision', 1);
"""


class Database:
    def __init__(self, path: str):
        self.path = path
        with self.connect() as con:
            con.execute("PRAGMA journal_mode = WAL")
            con.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            with con:
                yield con
        finally:
            con.close()

    def rows(self, sql: str, *args) -> list[dict]:
        with self.connect() as con:
            return [dict(r) for r in con.execute(sql, args)]

    # Articles. The revision number tells the search index when to rebuild.
    def revision(self) -> int:
        return self.rows("SELECT value FROM meta WHERE key = 'articles_revision'")[0]["value"]

    def articles(self) -> list[dict]:
        return self.rows("SELECT * FROM articles ORDER BY title")

    def _change_article(self, sql: str, *args) -> sqlite3.Cursor:
        with self.connect() as con:
            cur = con.execute(sql, args)
            con.execute("UPDATE meta SET value = value + 1 WHERE key = 'articles_revision'")
            return cur

    def add_article(self, title: str, body: str) -> int:
        return self._change_article(
            "INSERT INTO articles (title, body, updated_at) VALUES (?, ?, ?)", title, body, time.time()).lastrowid

    def update_article(self, id: int, title: str, body: str) -> bool:
        return self._change_article(
            "UPDATE articles SET title = ?, body = ?, updated_at = ? WHERE id = ?", title, body, time.time(), id).rowcount == 1

    def delete_article(self, id: int) -> bool:
        return self._change_article("DELETE FROM articles WHERE id = ?", id).rowcount == 1

    # Conversations. The random id is also the visitor's key to their own chat.
    def start(self) -> str:
        id = str(uuid.uuid4())
        with self.connect() as con:
            con.execute("INSERT INTO conversations VALUES (?, ?)", (id, time.time()))
        return id

    def exists(self, id: str) -> bool:
        return bool(self.rows("SELECT 1 FROM conversations WHERE id = ?", id))

    def messages(self, conversation: str) -> list[dict]:
        return self.rows("SELECT role, text, answered, created_at FROM messages WHERE conversation_id = ? ORDER BY id", conversation)

    def save_exchange(self, conversation: str, question: str, answer: str, answered: bool) -> None:
        now = time.time()
        with self.connect() as con:
            con.executemany(
                "INSERT INTO messages (conversation_id, role, text, answered, created_at) VALUES (?, ?, ?, ?, ?)",
                [(conversation, "user", question, int(answered), now), (conversation, "bot", answer, None, now)])

    def conversations(self) -> list[dict]:
        return self.rows("""
            SELECT c.id, c.created_at, SUM(m.role = 'user') AS questions, SUM(m.answered = 0) AS unanswered,
                   (SELECT text FROM messages WHERE conversation_id = c.id ORDER BY id LIMIT 1) AS first_question
            FROM conversations c JOIN messages m ON m.conversation_id = c.id
            GROUP BY c.id ORDER BY c.created_at DESC LIMIT 100""")

    def unanswered(self) -> list[dict]:
        return self.rows("""
            SELECT MIN(text) AS question, COUNT(*) AS times, MAX(created_at) AS last_asked FROM messages
            WHERE role = 'user' AND answered = 0 GROUP BY LOWER(TRIM(text)) ORDER BY times DESC, last_asked DESC LIMIT 50""")

    # Tickets
    def add_ticket(self, conversation: str, email: str, note: str) -> int:
        with self.connect() as con:
            return con.execute("INSERT INTO tickets (conversation_id, email, note, created_at) VALUES (?, ?, ?, ?)",
                               (conversation, email, note, time.time())).lastrowid

    def tickets(self) -> list[dict]:
        return self.rows("SELECT * FROM tickets ORDER BY status = 'closed', created_at DESC LIMIT 100")

    def set_ticket(self, id: int, status: str) -> bool:
        with self.connect() as con:
            return con.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, id)).rowcount == 1

    def stats(self) -> dict:
        return self.rows("""
            SELECT (SELECT COUNT(*) FROM messages WHERE role = 'user') AS questions,
                   (SELECT COUNT(*) FROM messages WHERE role = 'user' AND answered = 1) AS answered,
                   (SELECT COUNT(*) FROM tickets WHERE status = 'open') AS open_tickets,
                   (SELECT COUNT(*) FROM articles) AS articles""")[0]
