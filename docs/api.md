# API Reference

Base URL: `http://localhost:8000/api/v1`

## Auth
- `POST /auth/register` — Register user (`creator` or `admin`) and receive JWT token.
- `POST /auth/login` — Authenticate and receive JWT token.
- `GET /auth/me` — Get current authenticated user profile.

## Projects & Pipeline
- `GET /projects/templates` — List narrative templates.
- `POST /projects` — Create a storytelling project.
- `GET /projects` — List projects owned by current user (or all for admin).
- `GET /projects/{project_id}` — Fetch project workspace, assets, shots, timeline versions, and latest job.
- `DELETE /projects/{project_id}` — Delete project and its uploaded files.
- `POST /projects/{project_id}/upload` — Batch upload video/audio clips (`multipart/form-data`).
- `POST /projects/{project_id}/analyze` — Queue background analysis (`?sync=true` for synchronous execution).
- `GET /projects/{project_id}/jobs/{job_id}` — Poll analysis job progress.

## Timeline, Preview & Export
- `POST /projects/{project_id}/sequences` — Regenerate candidate sequences for a chosen template.
- `POST /projects/{project_id}/rescore` — Re-score edited timeline immediately and optionally save a new version.
- `POST /projects/{project_id}/proxy-render` — Render low-resolution proxy MP4 preview.
- `GET /projects/{project_id}/export/edl` — Download CMX 3600 `.edl`.
- `GET /projects/{project_id}/export/xml` — Download Premiere / Final Cut Pro `.xml`.
- `GET /projects/{project_id}/export/pdf` — Download Storyboard `.pdf`.

## Admin
- `GET /admin/analytics` — System KPIs, template popularity, storage metrics, and job queue (Admin only).
