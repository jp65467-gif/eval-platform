# Railway deployment — step by step

## Prerequisites
- [Railway CLI](https://docs.railway.app/develop/cli): `npm install -g @railway/cli`
- A Railway account (free tier works): https://railway.app
- This repo pushed to GitHub (or deploy directly from local)

---

## 1. Push to GitHub

```bash
cd /root/eval-platform
git init
git add .
git commit -m "Initial commit"
# Create a repo on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/eval-platform.git
git push -u origin main
```

---

## 2. Create Railway project

```bash
railway login
railway init
# Choose "Empty project", name it "eval-platform"
```

---

## 3. Add managed services (Postgres + Redis)

In the Railway dashboard (https://railway.app/dashboard):
1. Click **+ New** → **Database** → **PostgreSQL** — Railway auto-sets `DATABASE_URL`
2. Click **+ New** → **Database** → **Redis** — Railway auto-sets `REDIS_URL`

---

## 4. Deploy backend

```bash
cd /root/eval-platform/backend
railway up --service backend
```

Railway will:
- Build from `backend/Dockerfile`
- Run `alembic upgrade head && python -m scripts.seed_demo && uvicorn ...`
- Expose a public URL like `https://backend-xxxx.railway.app`

**Set these env vars in Railway dashboard → backend service → Variables:**

| Variable | Value |
|---|---|
| `ANTHROPIC_API_KEY` | your Anthropic key |
| `JWT_SIGNING_SECRET` | any random 32-char string |
| `AUTH_SECRET` | any random 32-char string |
| `OFFLINE_MODE` | `false` |
| `NEXT_PUBLIC_API_BASE_URL` | `https://backend-xxxx.railway.app` |
| `NEXTAUTH_URL` | `https://frontend-xxxx.railway.app` (set after frontend deploys) |
| `S3_ENDPOINT_URL` | leave blank (uses in-memory for MVP, or add MinIO service) |

---

## 5. Deploy frontend

```bash
cd /root/eval-platform/frontend
railway up --service frontend
```

**Set these env vars in Railway dashboard → frontend service → Variables:**

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `https://backend-xxxx.railway.app` |
| `NEXTAUTH_URL` | `https://frontend-xxxx.railway.app` |

---

## 6. Get your public URLs

```bash
railway status
```

Or check the Railway dashboard — each service gets a URL like:
- Frontend: `https://frontend-xxxx.up.railway.app`
- Backend API docs: `https://backend-xxxx.up.railway.app/docs`

---

## 7. Verify

Open your frontend URL. The seed script runs automatically on first deploy, so the demo dashboard will be live immediately.

Test endpoints:
- `GET https://backend-xxxx.up.railway.app/health` → `{"status": "ok"}`
- `GET https://backend-xxxx.up.railway.app/docs` → Swagger UI

---

## Optional: Add MinIO for file storage

```bash
# In Railway dashboard → + New → Docker Image
# Image: minio/minio:RELEASE.2024-12-18T13-15-44Z
# Start command: server /data --console-address ':9001'
# Add env vars: MINIO_ROOT_USER, MINIO_ROOT_PASSWORD
# Then set in backend: S3_ENDPOINT_URL, S3_ACCESS_KEY, S3_SECRET_KEY
```
