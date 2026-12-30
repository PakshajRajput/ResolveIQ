# ResolveIQ — Deployment Guide

ResolveIQ is ready for deployment using **Neon PostgreSQL** + **Render (Docker)** + **Vercel**.

## 1. Database (Neon PostgreSQL)

1. Create a Neon project and copy the connection string (`postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require`).
2. The backend automatically normalizes `postgres://` and `postgresql://` to `postgresql+psycopg://`.

## 2. Backend (Render Docker)

Use the included [`render.yaml`](../render.yaml) blueprint or create a Web Service pointing to `backend/Dockerfile`:

| Env Variable | Value |
|---|---|
| `ENVIRONMENT` | `production` |
| `SECRET_KEY` | Strong random string |
| `DATABASE_URL` | Your Neon PostgreSQL URL |
| `CORS_ORIGINS` | Your Vercel domain (e.g. `https://resolveiq.vercel.app`) |

Seed the production database once after first deploy:
```bash
python -m scripts.seed
```
Verify readiness at `GET /health` (`database_connected: true`, `models_loaded: true`).

## 3. Frontend (Vercel)

1. Import the repo into Vercel and set the Root Directory to `frontend`.
2. Add environment variable:
   - `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com/api/v1`
3. Deploy and verify login, dashboard, ticket detail, live prediction, CSV upload, and analytics.

> **Note:** No public deployment URLs are claimed in this repository because external hosting credentials (Vercel, Render, Neon) are not attached to this local workspace.
