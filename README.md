# AI-Based Video Storytelling Assistant

An AI-powered video storytelling platform that ingests raw video and audio clips, detects shots, analyzes visual quality, audio rhythm, and emotion, sequences shots into coherent narrative arcs, and provides an interactive drag-and-drop timeline editor with live re-scoring, proxy video rendering, and NLE exports (EDL, XML, Storyboard PDF).

## Key Features

- **JWT Auth & RBAC**: Secure registration/login (`bcrypt` + `PyJWT`), per-user project isolation, and Admin Analytics role gating.
- **Batch Media Ingestion**: Drag-and-drop upload for MP4, MOV, MKV, AVI, WEBM video and WAV/MP3 audio.
- **Video & Shot Analysis (`app/video_processing/`)**:
  - Automatic shot boundary detection via HSV histogram correlation and keyframe extraction (`shot_detector.py`).
  - Quality & framing metrics: Laplacian blur, exposure, camera shakiness, Haar-cascade face counts, shot type (`wide`, `medium`, `close-up`), and camera movement (`static`, `pan`, `dynamic`) (`shot_analyzer.py`).
- **Audio & Multimodal Understanding (`app/audio_processing/`, `app/ai/`)**:
  - Audio type detection (`dialogue`, `music`, `ambient`, `silence`) and beat/BPM onset tracking (`audio_analyzer.py`).
  - Scene captioning, object/activity tagging, emotion/sentiment extraction, TF-IDF + visual feature embeddings, KMeans scene clustering, and redundancy detection.
- **Story Structure Engine (`app/storytelling/`)**:
  - 5 narrative templates (`Classic Narrative Arc`, `Creator Vlog`, `Documentary`, `Travel Film`, `Event Highlights`).
  - Graph-based sequencing (`networkx`), Storytelling Score (0–100) breakdown, 3 alternative candidate cuts, transition recommendations (`cut`, `fade`, `dissolve`, `match-cut`, `J-cut`, `L-cut`), and continuity warnings.
- **Interactive Timeline & Exports**:
  - Drag-and-drop clip reordering, accept/reject shots, transition editing, instant live re-scoring, and version saving.
  - Low-resolution proxy MP4 preview rendering, CMX 3600 EDL export, Final Cut Pro / Premiere XML export, and multi-page Storyboard PDF export.
- **Admin Dashboard**: System KPIs, most-used templates, storage usage (MB), and analysis job queue monitoring.

## Project Structure

```text
AI-Video-Storytelling/
├── frontend/
│   ├── src/
│   │   ├── components/     # AuthForm, BatchUploader, ShotInspector, TimelineEditor
│   │   ├── pages/          # AuthPage, DashboardPage, WorkspacePage, AdminPage
│   │   ├── layouts/        # MainLayout
│   │   ├── services/       # REST API client
│   │   ├── hooks/          # useAuth, useProjectWorkspace
│   │   └── assets/         # Studio CSS theme
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/            # auth, projects, admin endpoints
│   │   ├── core/           # config, logging, JWT security
│   │   ├── models/         # SQLAlchemy database & ORM entities
│   │   ├── schemas/        # Pydantic v2 schemas
│   │   ├── services/       # Async pipeline orchestration
│   │   ├── ai/             # captioning, sentiment, embeddings/clustering
│   │   ├── video_processing/ # shot detection, quality analysis, proxy render, EDL/XML/PDF
│   │   ├── audio_processing/ # audio classification & BPM tracking
│   │   ├── storytelling/   # templates, transitions, story engine & scoring
│   │   └── main.py
│   ├── uploads/
│   ├── tests/
│   └── requirements.txt
├── docs/
├── docker/
├── .gitignore
└── README.md
```

## Quick Start (Local)

### 1. Backend
```bash
cd AI-Video-Storytelling/backend
python -m uvicorn app.main:app --reload --port 8000
```

Demo accounts seeded automatically on first launch:
- **Creator**: `creator@storystudio.ai` / `creator123`
- **Admin**: `admin@storystudio.ai` / `admin123`

### 2. Frontend
```bash
cd AI-Video-Storytelling/frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 3. Run Tests & Frontend Build
```bash
cd AI-Video-Storytelling/backend
python -m pytest -v

cd ../frontend
npm run build
```
