# Architecture Overview

`AI-Video-Storytelling` implements an end-to-end multimodal video storytelling pipeline:

1. **Authentication & Storage (`core/security.py`, `models/entities.py`)**:
   - JWT bearer auth (`PyJWT` + `bcrypt`) with `creator` and `admin` roles.
   - SQLAlchemy ORM (SQLite by default, PostgreSQL-compatible via `DATABASE_URL`).
2. **Video & Audio Analysis (`video_processing/`, `audio_processing/`)**:
   - `shot_detector.py` segments clips via HSV histogram Bhattacharyya distance and extracts keyframes.
   - `shot_analyzer.py` scores blur (Laplacian variance), exposure, shakiness, face count (Haar cascade), framing, and camera motion.
   - `audio_analyzer.py` computes RMS energy, zero-crossing rate, and BPM onset peaks.
3. **Multimodal AI & Story Engine (`ai/`, `storytelling/`)**:
   - `vision_captioner.py` & `sentiment.py` produce captions, tags, and emotion cues.
   - `embeddings.py` builds combined TF-IDF + visual feature embeddings, runs `KMeans` clustering, and flags redundant takes.
   - `story_engine.py` assigns narrative roles from 5 templates, generates 3 candidate cuts, and computes a 5-factor Storytelling Score.
4. **Interactive Timeline & Exports (`frontend/`, `video_processing/exporter.py`, `pdf_report.py`, `proxy_renderer.py`)**:
   - Drag-and-drop timeline with live re-scoring (`/projects/{id}/rescore`), proxy MP4 rendering, CMX 3600 EDL, FCP/Premiere XML, and Storyboard PDF.
