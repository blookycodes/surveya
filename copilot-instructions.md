Project: Land Record Digitization and Validation backend (pilot).
Stack: Python 3.11, FastAPI, SQLAlchemy 2 + Alembic, PostgreSQL 16 +
PostGIS, Celery + Redis, Pydantic v2 + pydantic-settings, pytest, ruff,
Docker Compose.
 
Rules:
- Layered structure: routers -> services -> repositories -> models.
- Validation logic must be deterministic pure functions with unit tests.
  Never let an LLM make a validation or approval decision. LLMs may only
  extract text.
- Every OCR/extraction provider sits behind an interface.
- Every state change writes a hash-chained audit entry.
- Synthetic data only. No real personal records.
- Type hints everywhere, ruff for linting, pytest for every service.
- Config via environment variables. No secrets in code.
