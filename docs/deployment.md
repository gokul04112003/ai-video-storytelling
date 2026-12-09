# Online Deployment Guide

`AI-Video-Storytelling` supports three production deployment options out of the box.

> **Important Note on AI Models & Memory**: Because the backend runs PyTorch, BLIP (`~990 MB`), and Whisper (`~150 MB`), deploy the backend on a container with **at least 2 GB RAM** (4 GB recommended). Standard serverless platforms like Vercel Functions cannot host PyTorch video processing directly.

---

## Option 1: One-Click Unified Deployment on Render (Recommended)

`render.yaml` deploys both the React frontend and FastAPI AI backend together in a single container (`docker/unified.Dockerfile`) with persistent upload storage.

1. Push the `AI-Video-Storytelling/` folder to a GitHub repository:
   ```bash
   cd AI-Video-Storytelling
   git init
   git add .
   git commit -m "Initial AI-Video-Storytelling deployment"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. Go to **Render Dashboard → New → Blueprint** and connect your GitHub repository.
3. Render reads `render.yaml` automatically and provisions `storyforge-ai-studio` with persistent `/workspace/backend/uploads` disk storage.
4. Once live, open `https://<your-render-app>.onrender.com` — both the UI and API run on the same HTTPS domain.

---

## Option 2: Split Deployment (Vercel Frontend + Render/Railway Backend)

### Step A — Deploy Backend (Railway or Render Docker)
1. Deploy using `docker/backend.Dockerfile` (root context: `.`).
2. Set environment variables:
   - `APP_ENV=production`
   - `JWT_SECRET_KEY=<long-random-secret>`
   - `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`
3. Copy your live backend URL, e.g. `https://storyforge-api.onrender.com`.

### Step B — Deploy Frontend (Vercel / Netlify)
1. Import the `frontend/` directory in Vercel (`frontend/vercel.json` handles SPA routing).
2. Add Environment Variable:
   - `VITE_API_BASE_URL=https://storyforge-api.onrender.com/api/v1`
3. Deploy! Media URLs (thumbnails, keyframes, videos, narration MP3/WAV) automatically resolve to `https://storyforge-api.onrender.com`.

---

## Option 3: Docker Compose on Any VPS (AWS EC2 / DigitalOcean / Azure)

```bash
cd AI-Video-Storytelling
JWT_SECRET_KEY=$(openssl rand -hex 32) docker compose -f docker/docker-compose.yml up -d --build
```

- Nginx serves the production React build on port `80`, proxies `/api/` to FastAPI, and allows video uploads up to `512 MB` (`docker/nginx.conf`).
- Put Caddy or Certbot/Let's Encrypt in front of port `80` for HTTPS.
