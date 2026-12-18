# Deployment (free tier)

## Option A — Render (backend) + Vercel/Netlify (frontend) — recommended

### Backend on Render

1. Push the repo to GitHub.
2. Render → New → Web Service → connect the repo.
3. Settings:
   - **Root directory:** `backend`
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Environment variables:**
     - `DEMO_MODE` — leave unset/false on the public deployment: the demo
       reset endpoint then returns 403, so visitors cannot wipe the shared DB.
       Set it to `true` only on a private instance used for rehearsing.
     - SQLite persistence: on Render free instances the disk is ephemeral —
       the database resets on every redeploy/restart. The app re-seeds the
       synthetic dataset automatically at startup, so this is acceptable for
       the demo; there is **no persistent user data** by design. State this
       limitation in the Devpost description.
4. Free instance note: SQLite lives on the instance disk; on the free tier the
   DB resets on redeploy — acceptable for a demo because the app re-seeds the
   synthetic dataset on every startup. For persistence use a Render Disk (paid)
   or Option B.

The API auto-seeds the Fairview dataset at startup, so no manual setup needed.
Verify: `https://<service>.onrender.com/api/health` → `{"ok": true, ...}`.

### Frontend on Vercel / Netlify

1. Import the repo; set **Root directory** = `frontend`.
2. Build command `npm run build`, output directory `dist`.
3. **Important:** set the API base URL. Edit `frontend/src/api.ts`:

```ts
export const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";
```

   then set `VITE_API_URL=https://<service>.onrender.com/api` in the host's
   environment variables. (Also set it locally if you deploy locally.)
4. Verify the deployed site loads, the Dashboard shows KPIs, and the
   Assistant answers a question.

Free-tier caveat: Render free instances sleep after ~15 min idle; first request
takes ~30–60 s to wake. Mention this in the Devpost demo video description.

## Option B — Single container (Fly.io free allowance / any Docker host)

```dockerfile
FROM node:22-alpine AS fe
WORKDIR /app/frontend
COPY frontend/ .
RUN npm ci && npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/ ./backend/
COPY --from=fe /app/frontend/dist ./frontend/dist
RUN pip install --no-cache-dir -r backend/requirements.txt
ENV DEMO_MODE=true VITE_API_URL=/api
WORKDIR /app/backend
EXPOSE 8000
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
```

(Serving the built SPA from FastAPI requires adding
`StaticFiles(html=True)` for `frontend/dist` — left out of the shipping code
to keep the repo config-free; add these 2 lines if you choose this route.)

## Pre-deploy verification checklist

- [ ] `/api/health` returns ok on the deployed backend
- [ ] Dashboard KPIs load (CORS working)
- [ ] Create donation → Accept → plan execute flow works online
- [ ] What-If simulate works (read-only DB path)
- [ ] Demo reset returns **403** on the public deployment (DEMO_MODE unset)
- [ ] Backend restart re-seeds data automatically (ephemeral disk accepted)
