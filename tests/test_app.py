import json
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from answering import NO_ANSWER
from app import create_app
from db import Database

ADMIN = {"auth": ("admin", "secret"), "headers": {"x-admin-action": "1"}}


@pytest.fixture
def make(tmp_path):
    def build(**options):
        db = Database(str(tmp_path / "test.db"))
        for path in (ROOT / "seed").glob("*.md"):
            title, _, body = path.read_text().partition("\n")
            db.add_article(title[2:], body)
        return TestClient(create_app(db, "secret", ["https://shop.example"], **options))
    return build


def ask(client, question, conversation=None):
    res = client.post("/api/chat", json={"question": question, "conversation_id": conversation})
    assert res.status_code == 200
    return res.json()


@pytest.mark.parametrize("question,title", [
    ("How long does express delivery take?", "Delivery times"), ("How do I reset my password?", "Reset your password"),
    ("When will I get my refund?", "Refunds"), ("Can I return an item?", "Return window")])
def test_finds_the_right_section(make, question, title):
    assert ask(make(), question)["sources"] == [title]


def test_unknown_question_is_logged_not_invented(make):
    client = make()
    reply = ask(client, "Do you sell gift cards?")
    assert reply["answer"] == NO_ANSWER and not reply["answered"]
    ask(client, "do you sell gift cards?")
    assert client.get("/api/admin/unanswered", **ADMIN).json()[0]["times"] == 2


def test_new_article_is_used_immediately_and_gone_after_delete(make):
    client = make()
    id = client.post("/api/admin/articles", json={"title": "Gift cards", "body": "We sell gift cards from $10."}, **ADMIN).json()["id"]
    assert ask(client, "Do you sell gift cards?")["answer"] == "We sell gift cards from $10."
    assert client.delete(f"/api/admin/articles/{id}", **ADMIN).status_code == 200
    assert not ask(client, "Do you sell gift cards?")["answered"]


def test_works_with_no_articles(tmp_path):
    client = TestClient(create_app(Database(str(tmp_path / "e.db")), "secret", []))
    assert not ask(client, "hello there")["answered"]


def test_conversation_is_saved_and_ticket_can_be_closed(make):
    client = make()
    id = ask(client, "Do you sell gift cards?")["conversation_id"]
    assert ask(client, "Can I return an item?", id)["conversation_id"] == id
    assert len(client.get(f"/api/chat/{id}").json()) == 4
    assert client.post("/api/tickets", json={"conversation_id": id, "email": "bad"}).status_code == 422
    assert client.post("/api/tickets", json={"conversation_id": "nope", "email": "a@b.co"}).status_code == 404
    ticket = client.post("/api/tickets", json={"conversation_id": id, "email": "a@b.co"}).json()["ticket"]
    client.put(f"/api/admin/tickets/{ticket}", json={"status": "closed"}, **ADMIN)
    assert client.get("/api/admin/tickets", **ADMIN).json()[0]["status"] == "closed"
    assert client.get("/api/admin/stats", **ADMIN).json()["open_tickets"] == 0


def test_admin_is_protected(make):
    client = make()
    assert client.get("/admin").status_code == 401
    assert client.get("/api/admin/tickets", auth=("admin", "wrong")).status_code == 401
    assert client.get("/api/admin/tickets", headers={"authorization": "Basic %%%"}).status_code == 401
    assert client.delete("/api/admin/articles/1", auth=("admin", "secret")).status_code == 403


def test_rate_limit_and_cors(make):
    client = make(per_minute=2)
    ask(client, "refund"); ask(client, "refund")
    assert client.post("/api/chat", json={"question": "refund"}).status_code == 429
    allowed = lambda origin: client.get("/health", headers={"origin": origin}).headers.get("access-control-allow-origin")
    assert allowed("https://shop.example") == "https://shop.example" and allowed("https://evil.example") is None


def test_llm_gets_history_and_only_relevant_sections(make):
    sent = []

    def reply(request):
        sent.append(json.loads(request.content)["messages"])
        return httpx.Response(200, json={"choices": [{"message": {"content": "Within 7 days."}}]})

    client = make(api_key="k", model="m", transport=httpx.MockTransport(reply))
    first = ask(client, "How do refunds work?")
    assert first["answer"] == "Within 7 days."
    ask(client, "Really?", first["conversation_id"])
    assert "original payment method" in sent[0][0]["content"] and "Forgot password" not in sent[0][0]["content"]
    assert [m["role"] for m in sent[1]] == ["system", "user", "assistant", "user"]


def test_falls_back_to_the_article_when_the_llm_is_down(make):
    client = make(api_key="k", model="m", transport=httpx.MockTransport(lambda _: httpx.Response(500)))
    assert ask(client, "When will I get my refund?")["answer"].startswith("Refunds go back")
