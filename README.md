# 🎬 AI-Based Video Storytelling Assistant

An AI-powered video storytelling platform that transforms multiple raw video and audio clips into meaningful, engaging stories.

The platform analyzes visual quality, shot boundaries, audio rhythm, emotions, and scene context to automatically organize clips into coherent narrative sequences. It also provides an interactive drag-and-drop timeline editor, live storytelling scores, video previews, and professional editing exports.

## 🚀 Key Features

### 🔐 1. Authentication & Authorization
- Secure user registration and login.
- Password hashing using bcrypt.
- JWT-based authentication.
- Role-Based Access Control (RBAC).
- User-specific project isolation.
- Admin dashboard access.

### 🎥 2. Batch Media Ingestion
- Upload multiple video and audio files.
- Supports MP4, MOV, MKV, AVI, and WEBM video formats.
- Supports WAV and MP3 audio formats.
- Drag-and-drop upload interface.
- Organized media management.

### 🤖 3. AI-Powered Video Analysis
- Automatic shot boundary detection.
- Keyframe extraction.
- Video quality assessment.
- Blur detection using Laplacian variance.
- Exposure analysis.
- Camera shakiness detection.
- Face detection using Haar cascades.
- Shot classification: Wide, Medium, and Close-up.
- Camera movement detection: Static, Pan, and Dynamic.

### 🎵 4. Audio & Multimodal Analysis
- Audio classification: Dialogue, Music, Ambient, and Silence.
- Beat and BPM detection.
- Audio rhythm analysis.
- Scene captioning.
- Object and activity recognition.
- Emotion and sentiment analysis.
- TF-IDF and visual feature embeddings.
- KMeans-based scene clustering.
- Duplicate and redundant scene detection.

### 📖 5. Intelligent Storytelling Engine
- Automatic story generation.
- Five narrative templates:
  - Classic Narrative Arc
  - Creator Vlog
  - Documentary
  - Travel Film
  - Event Highlights
- Graph-based video sequencing using NetworkX.
- Storytelling Score (0–100).
- Three alternative candidate cuts.
- Intelligent transition recommendations.
- Continuity warnings.

### 🎞️ 6. Interactive Timeline Editor
- Drag-and-drop clip reordering.
- Accept or reject individual shots.
- Edit video transitions.
- Live storytelling score updates.
- Save different timeline versions.
- Preview generated video sequences.

### 📤 7. Video Rendering & Export
- Low-resolution proxy MP4 rendering.
- CMX 3600 EDL export.
- Final Cut Pro XML export.
- Adobe Premiere XML export.
- Multi-page Storyboard PDF export.

### 📊 8. Admin Dashboard
- System performance KPIs.
- Most-used storytelling templates.
- Storage usage monitoring.
- Background analysis job queue monitoring.
- Administrative access control.

## 🛠️ Technology Stack

### Frontend
- React.js
- Vite
- JavaScript
- HTML5
- CSS3

### Backend
- Python
- FastAPI
- REST APIs
- SQLAlchemy
- Pydantic v2

### AI & Machine Learning
- OpenCV
- NumPy
- Scikit-learn
- NetworkX
- TF-IDF
- KMeans Clustering
- Audio Analysis

### Authentication & Security
- JWT
- bcrypt
- Role-Based Access Control (RBAC)

### Development Tools
- Git
- GitHub
- VS Code
- Postman

## 📁 Project Structure

```text
AI-Video-Storytelling/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── StoryboardView.jsx
│   │   │   ├── StoryNarratorPanel.jsx
│   │   │   ├── TimelineEditor.jsx
│   │   │   └── ToastProvider.jsx
│   │   │
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── App.jsx
│   │   └── main.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── ai/
│   │   ├── video_processing/
│   │   ├── audio_processing/
│   │   ├── storytelling/
│   │   └── main.py
│   │
│   ├── uploads/
│   ├── tests/
│   └── requirements.txt
│
├── docs/
├── docker/
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

### Prerequisites

Make sure you have installed:

- Python 3.10+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/gokul04112003/ai-video-storytelling.git

cd ai-video-storytelling
```

### 2. Backend Setup

Open a terminal:

```bash
cd backend
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Start the backend server:

```bash
python -m uvicorn app.main:app --reload --port 8000
```

Backend API:

```text
http://localhost:8000
```

### 3. Frontend Setup

Open another terminal from the project root:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the frontend:

```bash
npm run dev
```

Frontend:

```text
http://localhost:5173
```

## 🧪 Testing

### Backend Tests

```bash
cd backend
python -m pytest -v
```

### Frontend Build

```bash
cd frontend
npm run build
```

## 🔒 Security Notes

- Passwords should be stored using secure password hashing.
- JWT secrets must be stored in environment variables.
- Never commit `.env` files or API keys.
- Validate uploaded media files.
- Protect private API endpoints with authentication.
- Apply role-based permissions to administrative endpoints.

## 🎯 Project Objective

The main objective of this project is to simplify video editing by using Artificial Intelligence and Machine Learning to understand video content and automatically generate meaningful stories.

Instead of manually reviewing and arranging every clip, users can upload multiple videos and let the system analyze, organize, and recommend suitable storytelling sequences.

## 🔮 Future Enhancements

- Multilingual AI voice narration.
- Tamil, English, and Tanglish narration support.
- Advanced generative AI storytelling.
- Automatic subtitle generation.
- More intelligent scene transitions.
- Cloud-based video processing.
- Advanced video editing capabilities.

## 👨‍💻 Author

**Gokul Raj**

AI & Machine Learning | Full Stack Development

GitHub: https://github.com/gokul04112003

---

⭐ If you find this project interesting, consider giving it a star!

**AI-Based Video Storytelling Assistant – Transforming Raw Clips into Meaningful Stories.**