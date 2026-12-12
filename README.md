# Surveya: Land Record Digitization and Validation System

[![CI](https://github.com/blookycodes/surveya/actions/workflows/ci.yml/badge.svg)](https://github.com/blookycodes/surveya/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A pilot FastAPI backend for Indian tehsil revenue offices to digitize scanned land records, extract structured fields, run deterministic geometric and ownership validations, route flagged records for officer review, serve sanitized public search responses, and record every state transition in a tamper-evident audit log using synthetic data only.

## Repository layout

| Path | What it is | Where it runs |
| --- | --- | --- |
| `app/`, `scripts/`, `tests/`, `Dockerfile`, `requirements.txt` | FastAPI backend | Docker host (Render blueprint in `render.yaml`) |
| `frontend/` | Next.js dashboard (see `frontend/README.md`) | Vercel, with **Root Directory = `frontend`** |

The frontend never calls the backend from the browser. Its `/api/*` route handlers sign in to the
backend, keep the JWT in an `httpOnly` cookie, and proxy requests, so set `API_BASE_URL` (server-side)
on the frontend deployment. The backend is not designed for Vercel serverless: it needs OCR system
packages, disk storage, and background tasks.

## Pipeline

```text
Capture -> Extract -> Validate -> Link -> Review -> Serve
```

## Features

- Role-based JWT authentication (`clerk`, `officer`, `citizen`, `admin`) using OAuth2 password flow and bcrypt hashing.
- Pluggable field extraction (`MockExtractor`, `TesseractExtractor` for `eng+tam+tel+hin` with OpenCV preprocessing, and `VisionLLMExtractor` with strict Pydantic JSON validation and low-confidence fallback).
- Pure-function validation checks (`area`, `boundary`, `ownership_chain`, `overlap`, `alteration`) with configurable thresholds; LLMs never make validation or approval decisions.
- Automatic parcel linking by normalized village and survey number, plus Shapely polygon overlap checks.
- Officer review queue filtered by status, village, and flag type, sorted by risk score, with mandatory comments on rejections.
- SHA-256 hash-chained `audit_entries` table protected by idempotent `BEFORE UPDATE / DELETE` triggers on both SQLite and PostgreSQL.
- Rate-limited public `/portal/search` endpoint returning only status, owner, area, and mutation timeline (never flags, checks, or confidence scores). Filtering and pagination run in SQL.
- Next.js dashboard with clerk/officer sign-in, record list and detail, per-record audit trail, and upload (`frontend/`).

## Tech Stack

- Python 3.11+, FastAPI, Uvicorn
- SQLAlchemy 2, SQLite (development default) / PostgreSQL (`psycopg` v3)
- Pydantic v2 + pydantic-settings
- PyJWT, passlib + bcrypt
- Shapely, OpenCV (`opencv-python-headless`), Tesseract (`pytesseract`)
- pytest, httpx, ruff, Docker

## Quick Start

### Local (without Docker)

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS:        source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
python scripts/seed.py
uvicorn app.main:app --reload
```

### Local (with Docker Compose)

`docker-compose.yml` is provided for **local development only**:

```bash
cp .env.example .env
docker compose up --build
```

In another terminal, optionally seed synthetic data inside the running container:

```bash
docker compose exec api python scripts/seed.py
```

Synthetic demo accounts created by `scripts/seed.py` (development only):
- `clerk1` / `clerk123` (`clerk`)
- `officer1` / `officer123` (`officer`)
- `citizen1` / `citizen123` (`citizen`)
- `admin1` / `admin123` (`admin`)

> **Storage note:** `UPLOAD_DIR` writes uploaded scans to local disk. Container disks are usually temporary and reset on redeploy or scaling; real deployments should store uploaded scans in durable object storage (such as S3, GCS, or R2).

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `ENV` | `development` | `development` or `production` |
| `PORT` | `8000` | HTTP port bound by the server inside a container |
| `DATABASE_URL` | `sqlite:///./land_records.db` | SQLAlchemy DB URL (`postgres://` and `postgresql://` are normalized to `postgresql+psycopg://`) |
| `JWT_SECRET` | `dev-only-...` | JWT signing key (startup refuses defaults when `ENV=production`) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime in minutes |
| `UPLOAD_DIR` | `./uploads` | Local directory for uploaded scan files |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins (wildcard `*` rejected when `ENV=production`) |
| `DISABLE_DOCS` | `false` | Set `true` to disable `/docs`, `/redoc`, and `/openapi.json` |
| `ALLOW_SEED` | `false` | Must be `true` to allow `scripts/seed.py` when `ENV=production` |
| `EXTRACTOR_MODE` | `mock` | `mock`, `auto`, `tesseract`, or `vision` |
| `VISION_API_URL` | `""` | OpenAI-compatible Vision LLM endpoint URL |
| `VISION_API_KEY` | `""` | API key for Vision LLM service |
| `VISION_MODEL` | `gpt-4o-mini` | Vision model identifier |
| `AREA_WARN_PCT` | `5.0` | Area difference percentage warning threshold |
| `AREA_FLAG_PCT` | `15.0` | Area difference percentage flag threshold |
| `DOUBLE_SALE_DAYS` | `30` | Days window for double-sale warning |
| `OVERLAP_FLAG_ACRES` | `0.05` | Parcel overlap flag threshold in acres |
| `ALTERATION_WARN_CONF` | `0.75` | Minimum field confidence warning threshold |
| `ALTERATION_FLAG_CONF` | `0.55` | Minimum field confidence flag threshold |
| `AUTO_APPROVE_CONFIDENCE` | `0.90` | Confidence threshold for auto-approval when unflagged |
| `OCR_FALLBACK_THRESHOLD` | `0.70` | OCR confidence threshold triggering Vision fallback |
| `PORTAL_RATE_LIMIT_PER_MIN` | `60` | Per-IP rate limit for `/portal/search` |

## API Endpoints

| Method | Path | Role |
| --- | --- | --- |
| `GET` | `/health` | Public |
| `POST` | `/auth/token` | Public |
| `GET` | `/auth/me` | Any authenticated user |
| `POST` | `/records/upload` | `clerk` |
| `GET` | `/records` | `clerk`, `officer` |
| `GET` | `/records/{record_id}` | `clerk`, `officer` |
| `GET` | `/records/{record_id}/audit` | `clerk`, `officer` |
| `GET` | `/review/queue` | `officer` |
| `POST` | `/review/{record_id}/decision` | `officer` |
| `GET` | `/audit` | `admin` |
| `GET` | `/audit/verify` | `admin` |
| `GET` | `/portal/search` | Public (rate-limited) |

## Running Tests

```bash
ruff check .
pytest -v

cd frontend && npm ci && npm run lint && npx tsc --noEmit && npm run build
```

CI (`.github/workflows/ci.yml`) runs both.

## Deploy

### Deploy to Render (`render.yaml`)

1. Push this repository to GitHub.
2. In the Render dashboard, select **New -> Blueprint** and choose your repository (`render.yaml` provisions a Docker web service and a managed PostgreSQL database).
3. Fill in `CORS_ORIGINS` when prompted (production refuses `*`). The Next.js frontend calls the API server-side, so this only matters for browsers that call the API directly; use your frontend origin, for example `https://surveya.vercel.app`. `JWT_SECRET` and `DATABASE_URL` are wired automatically.
4. Render checks `/health` and routes traffic to `$PORT`.

### Deploy the frontend to Vercel

1. Import the repository in Vercel and set **Root Directory** to `frontend`. Without this, Vercel detects both the FastAPI app at the repo root and the Next.js app, and shows multiple applications.
2. Set `API_BASE_URL` to the deployed backend URL (for example the Render service).
3. Keep `ALLOW_SEED=false` on the production backend; the seeded demo accounts are for development only.

### Deploy to Any Docker Host (Railway, Fly.io, Koyeb, Cloud Run)

1. Build and deploy directly from the included `Dockerfile` (which installs `tesseract-ocr` with `eng`, `tam`, `tel`, and `hin` language packs, runs as a non-root user, and binds to `0.0.0.0:$PORT`).
2. Attach a managed PostgreSQL database and pass `DATABASE_URL`.
3. Set `ENV=production`, a strong `JWT_SECRET`, and explicit `CORS_ORIGINS`.

## Production Checklist

- Set a strong, randomly generated `JWT_SECRET` (do not reuse `.env.example` values).
- Set explicit `CORS_ORIGINS` without `*` wildcards.
- Use managed PostgreSQL (`DATABASE_URL`) instead of SQLite.
- Replace ephemeral local `UPLOAD_DIR` storage with durable object storage.
- Keep `ALLOW_SEED=false` so synthetic demo accounts are never seeded in production.
- Rotate `JWT_SECRET` and `VISION_API_KEY` regularly.
- Never upload real personal data or real citizen revenue records to this pilot.

## Known Limitations

- This is a **pilot system built exclusively with synthetic data**.
- Validation thresholds (`AREA_WARN_PCT`, `AREA_FLAG_PCT`, `DOUBLE_SALE_DAYS`, `OVERLAP_FLAG_ACRES`, confidence cutoffs) are configurable heuristics and not statutory determinations.
- **A human revenue officer must review all flagged records** before any legal or mutation action is taken.
- Scan uploads through the Vercel proxy are limited to about 4.5 MB per request; use direct-to-storage uploads for larger scans.
- Portal rate limiting uses in-memory per-process buckets; multi-worker deployments should place rate limiting at the reverse proxy or in Redis.
