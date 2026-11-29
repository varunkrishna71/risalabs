# Deploying CampusFest Growth Center to Vercel

This project is pre-configured for one-step deployment to **Vercel** (Python ASGI serverless runtime via `api/index.py` + `vercel.json`).

## What Is Included in the Vercel Bundle
- `api/index.py` — Vercel ASGI entrypoint exporting Starlette `app`
- `vercel.json` — Uses explicit `@vercel/python` `builds` + catch-all `routes` (`"src": "/(.*)", "dest": "api/index.py"`) so Starlette receives exact paths (`/`, `/static/*`, `/api/*`) without 404 path-rewriting mismatches
- `.vercelignore` — Excludes offline notebooks, PDFs, `outputs/`, `documentation/`, `tests/`, `Sponsor Dataset (1).xlsx`, and `data/app_db/` so the serverless bundle stays lightweight (< 250 MB)
- `requirements.txt` — Lean runtime dependencies (`starlette`, `uvicorn`, `httpx`, `pandas`, `numpy`, `openpyxl`); offline notebook/chart/PDF tools are separated into `requirements-dev.txt`

## Option A: Deploy via Vercel CLI (Fastest)
1. Install Vercel CLI (requires Node.js):
   ```bash
   npm i -g vercel
   ```
2. Log in and deploy from the project root (`risalabs/`):
   ```bash
   vercel login
   vercel --prod
   ```
3. *(Optional)* Add `GEMINI_API_KEY` in **Vercel Dashboard → Project → Settings → Environment Variables** (`GEMINI_API_KEY`, optional `GEMINI_MODEL=gemini-2.5-flash`) and redeploy. Without `GEMINI_API_KEY`, the AI Growth Analyst runs 100% deterministically on live data and the preserved 2025 dataset.

## Option B: Deploy via GitHub + Vercel Dashboard
1. Push this repository to GitHub (ensure `.env` is not committed; `.env.example` is safe).
2. In Vercel Dashboard, click **Add New → Project** and import the GitHub repository.
3. Leave **Framework Preset** as **Other** (Vercel reads `vercel.json` and `api/index.py` automatically).
4. Click **Deploy**.

## Serverless Persistence Note (`/tmp` SQLite)
- Locally, edits persist to `data/app_db/growth_center.db`.
- On Vercel Serverless, `/var/task` is read-only, so `app/db.py` automatically writes SQLite to `/tmp/growth_center.db` and seeds it on cold start.
- Mutations (campaigns, budgets, tasks, confirmed AI actions) persist across warm serverless requests, but `/tmp` resets on serverless cold starts. For permanent multi-user cloud persistence, attach an external database (e.g., Supabase Postgres or Turso) and point `app/db.py` to it.
