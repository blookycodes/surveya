# Surveya frontend

Next.js (App Router) dashboard for the Surveya land-record backend.

## How it talks to the backend

The browser only calls this app's own `/api/*` route handlers (`app/api/`). Those handlers log in
to the FastAPI backend, keep the JWT in an `httpOnly` cookie, call the backend with it, and map the
backend's response shape into the types in `lib/types.ts` (`lib/backend.ts`). Consequences:

- the token never reaches browser JavaScript, and the frontend needs no CORS configuration;
- only the **backend** needs the Next.js origin in `CORS_ORIGINS` if you also call it directly (for example from `/docs`);
- when the backend is unreachable, the dashboard falls back to clearly labelled synthetic demo data. Auth errors are never hidden behind demo data.

## Run locally

```bash
cp .env.example .env.local
npm install
npm run dev        # http://localhost:3000
```

Start the backend first (see the repository README) and seed it with `python scripts/seed.py`, then sign
in with a synthetic account such as `clerk1` / `clerk123`.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `API_BASE_URL` | `http://localhost:8000` | FastAPI base URL, read on the server only |
| `SESSION_MAX_AGE_SECONDS` | `3600` | Session cookie lifetime |

## Deploy to Vercel

1. Import the repository and set **Root Directory** to `frontend` (Project Settings -> General). This stops Vercel from also detecting the FastAPI app at the repo root.
2. Add `API_BASE_URL` pointing at the deployed backend.
3. The backend is a Docker service (OCR packages, disk storage); deploy it separately, for example with the root `render.yaml`.

Vercel serverless functions accept request bodies up to about 4.5 MB, which limits scan uploads
through this proxy. For larger scans, upload to object storage directly from the browser instead.

## Checks

```bash
npm run lint && npx tsc --noEmit && npm run build
```
