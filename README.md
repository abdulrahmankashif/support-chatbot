# Support Chatbot

A support chat that a business can add to its website with one script tag. It answers from the business's own help articles, and hands the visitor to a person when it can't.

![Chat on a website](docs/chat.png)
![Unanswered questions](docs/unanswered.png)

## What it does

- **Embeddable widget:** works on any site you allow, with its styles isolated from the page.
- **Answers from your articles only:** if nothing matches, it says so instead of guessing.
- **Optional OpenAI replies:** the model gets only the matching sections and recent messages. If the API is down, visitors still get the article text.
- **Tickets:** visitors can leave an email when the bot has no answer or its answer didn't help.
- **Admin area:** edit articles, read conversations, close tickets, and see which questions need an article.

## Run it

Needs Python 3.11 or newer.

```bash
pip install -r requirements.txt
cp .env.example .env        # set ADMIN_PASSWORD
python seed.py              # optional sample articles
uvicorn app:from_env --factory --env-file .env
```

Open http://localhost:8000 for the sample store and http://localhost:8000/admin for the admin area (user `admin`).

Or with Docker:

```bash
docker build -t support-chatbot .
docker run -p 8000:8000 --env-file .env -e DB_PATH=/data/chatbot.db -v chatbot-data:/data support-chatbot
```

## Add it to a website

Add the site to `ALLOWED_ORIGINS`, then paste:

```html
<script src="https://your-server/widget.js" data-title="Help" defer></script>
```

Optional settings on the same tag:

| Attribute | Example | What it does |
|---|---|---|
| `data-title` | `Northfield help` | Name at the top of the chat |
| `data-accent` | `#7a1fa2` | Brand color, as a six-digit hex value |
| `data-suggestions` | `Can I return an item?\|How long is delivery?` | Up to four starter questions, separated by a vertical bar |

The chat uses the visitor's system font. To use the site's own, set `--support-chat-font` in the page's CSS.

## How it works

| File | Job |
|---|---|
| `retrieval.py` | Splits articles by heading and ranks them with BM25 |
| `answering.py` | Chooses the sections and calls the LLM, with a fallback |
| `db.py` | SQLite tables and queries |
| `app.py` | HTTP API, admin sign-in, rate limit, CORS |
| `static/` | Widget, admin page, sample store |

## Tests

`pytest -q`. The OpenAI call is tested against a fake server, so no key is needed.

## Limits

- Search matches words, not meaning. "Money back" will not find "Refunds" unless the article uses those words, and a question that shares words with an article can get a related but wrong section.
- The rate limit lives in memory, so run one server process or move it to Redis.
- Tickets appear in the admin area. They are not emailed.
- Use HTTPS in production, because the admin area uses Basic authentication.

The store and its articles are sample data.
