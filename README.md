# AI Service Orchestrator

Minimal FastAPI backend on Neon Postgres (SQLModel + Alembic), managed with `uv`.

## Prereqs

- Python 3.13
- [`uv`](https://docs.astral.sh/uv/) installed

## Setup

```powershell
uv sync
copy .env.example .env
# then paste your Neon DATABASE_URL into .env (use the pooled endpoint, keep ?ssl=require)
```

## Run

```powershell
uv run uvicorn app.main:app --reload
```

Verify:

- `GET http://127.0.0.1:8000/health` → `{"status":"ok"}`
- `GET http://127.0.0.1:8000/db-ping` → `{"db":"ok","result":1}`

## Migrations (Alembic)

```powershell
uv run alembic revision --autogenerate -m "your message"
uv run alembic upgrade head
```

Models live in `app/models/`. Alembic auto-discovers anything imported by `app/models/__init__.py`.

## Notes

- The async app uses `postgresql+asyncpg://...`. Alembic transparently rewrites this to `postgresql+psycopg://...` so migrations run on the sync driver.
- `statement_cache_size=0` is set in `app/core/db.py` for compatibility with Neon's pooled (PgBouncer) endpoint.
