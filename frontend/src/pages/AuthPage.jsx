import { AuthForm } from "../components/AuthForm";

export function AuthPage({ onLogin, onRegister, error }) {
  return (
    <div className="auth-split">
      <div className="auth-hero">
        <span className="hero-badge">AI + Video Understanding + Multimodal Storytelling</span>
        <h1>
          Turn Unorganized Footage into <span className="gradient-text">Narrated Cinema.</span>
        </h1>
        <p className="muted" style={{ fontSize: "1.02rem", maxWidth: "560px", margin: 0 }}>
          Upload raw video clips and let BLIP scene vision, Whisper speech transcription, beat tracking, and
          graph-based sequencing craft a scored timeline, spoken voiceover, and NLE-ready export.
        </p>

        <div className="hero-features">
          <div className="hero-feat-card">
            <strong>BLIP Vision & Shot Quality</strong>
            <span>Detects cuts, framing, blur, shake, faces, and real visual scenes.</span>
          </div>
          <div className="hero-feat-card">
            <strong>Whisper Speech & BPM Audio</strong>
            <span>Transcribes what speakers say and tracks music rhythm for synced cuts.</span>
          </div>
          <div className="hero-feat-card">
            <strong>Interactive NLE Timeline</strong>
            <span>Drag-and-drop sequence editor with live 5-axis Storytelling Score.</span>
          </div>
          <div className="hero-feat-card">
            <strong>Voiceover, EDL, XML & PDF</strong>
            <span>Synthesizes spoken narration WAV, SRT subtitles, and Premiere/Resolve timelines.</span>
          </div>
        </div>
      </div>

      <AuthForm onLogin={onLogin} onRegister={onRegister} error={error} />
    </div>
  );
}
