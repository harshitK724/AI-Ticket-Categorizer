# AI Ticket Categorizer

Support-ticket pipeline: **OpenAI** (or a mock classifier) tags each ticket and drafts a reply, **PostgreSQL** stores users/tickets/drafts/audits, **FastAPI** serves the React dashboard, and a custom **MCP** server (JSON-RPC 2.0 over stdio) exposes the same tools to AI agents.

## Stack

- Python 3.12+, FastAPI, PostgreSQL 16 via **psycopg 3** (parameterized SQL, no ORM)
- OpenAI structured output (`gpt-4o-mini`) or `NLP_MODE=mock`
- PostgreSQL 16 (Docker Compose)
- Official MCP Python SDK over stdio
- Vite, React, TypeScript, Tailwind

## Run locally

Three terminals. Default NLP mode is **mock** so you can demo without an API key.

### 1. Database

```bash
copy .env.example .env
docker compose up -d
```

Postgres is required. There is no SQLite or SQLAlchemy fallback.

### 2. API

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m app.db.migrate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Optional sample data (keep the API off or use a second shell with the venv):

```bash
python scripts/seed.py
```

Health check: `http://127.0.0.1:8000/health`

### 3. Dashboard

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Pages: **Queue** `/`, **New ticket** `/new`, **Detail** `/tickets/:id`, **Analytics** `/stats`.

## Live OpenAI

In `.env`:

```
NLP_MODE=live
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

Restart the API. Low-confidence tickets (`< CONFIDENCE_THRESHOLD`, default 0.7) land in **pending review**. Drafts are never auto-sent.

## MCP server

From `backend` with the same venv and `.env`:

```bash
python -m app.mcp_server
```

Example MCP host config:

```json
{
  "mcpServers": {
    "ticket-categorizer": {
      "command": "python",
      "args": ["-m", "app.mcp_server"],
      "cwd": "C:/Users/Hp/Desktop/Python projects/AI Ticket Categorizer/backend",
      "env": {
        "NLP_MODE": "mock"
      }
    }
  }
}
```

If `python` is not the venv interpreter, set `command` to the full path of `backend/.venv/Scripts/python.exe`.

Tools: `ingest_ticket`, `get_ticket`, `list_tickets`, `search_tickets`, `update_ticket_status`, `revise_draft`, `get_user_profile`, `ticket_history`, `category_stats`.

Resources: `ticket://{id}`, `schema://tickets`.

Prompts: `triage_ticket`, `empathetic_reply`.

## Tests

```bash
cd backend
pytest
cd ../frontend
npm test
```

Ticket/API tests need PostgreSQL (`docker compose up -d`). NLP tests run without it. If Postgres is down, those tests skip.

## API (short)

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | App + database ping |
| POST | `/api/tickets` | Ingest `{ name, email, subject, body }` |
| GET | `/api/tickets` | List; `category`, `status`, `q`, `limit`, `offset` |
| GET | `/api/tickets/{id}` | Detail + drafts |
| PATCH | `/api/tickets/{id}` | `{ status }` |
| POST | `/api/tickets/{id}/draft` | `{ text }` or `{ regenerate: true }` |
| POST | `/api/tickets/{id}/approve` | Mark latest draft approved |
| GET | `/api/stats` | Counts by category and status |

Send `X-Actor: dashboard` from the UI (default `api`). MCP tools use actor `mcp`.
