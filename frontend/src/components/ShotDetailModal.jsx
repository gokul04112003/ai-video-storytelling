import { useEffect, useRef } from "react";

export function ShotDetailModal({ shot, asset, visualStyle = "natural", onClose }) {
  const videoRef = useRef(null);

  useEffect(() => {
    if (!shot) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [shot, onClose]);

  useEffect(() => {
    if (videoRef.current && shot) {
      videoRef.current.currentTime = shot.start_time || 0;
    }
  }, [shot]);

  if (!shot) return null;

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label={`Shot ${shot.shot_index} Inspector`}>
      <div className="modal-panel card card-elevated" onClick={(e) => e.stopPropagation()}>
        <div className="section-header" style={{ marginBottom: "1rem" }}>
          <div>
            <span className="tag tag-accent">{shot.story_role}</span>
            <h2 style={{ margin: "0.35rem 0 0", fontSize: "1.3rem" }}>
              Shot #{shot.shot_index} · {shot.shot_type.toUpperCase()} ({shot.duration_sec}s)
            </h2>
            <span className="muted mono" style={{ fontSize: "0.78rem" }}>
              {shot.start_time}s → {shot.end_time}s · {asset?.filename || "Source clip"}
            </span>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
            ✕ Close (Esc)
          </button>
        </div>

        <div className="modal-grid">
          <div style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
            <div className="modal-media-box">
              {asset?.stream_url ? (
                <video
                  ref={videoRef}
                  controls
                  src={asset.stream_url}
                  className={`modal-video style-${visualStyle}`}
                />
              ) : shot.keyframe_url ? (
                <img src={shot.keyframe_url} alt={shot.caption} className={`modal-video style-${visualStyle}`} />
              ) : null}
            </div>

            <div className="shot-tags">
              {(shot.tags || []).map((t) => (
                <span key={t} className="tag">{t}</span>
              ))}
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
            <div className="detail-block">
              <div className="panel-title">BLIP Visual Understanding</div>
              <p style={{ margin: 0 }}>{shot.caption}</p>
            </div>

            {shot.transcript && (
              <div className="detail-block">
                <div className="panel-title">Whisper Speech Transcript</div>
                <div className="speaker-quote-box">&ldquo;{shot.transcript}&rdquo;</div>
              </div>
            )}

            {shot.narration_line && (
              <div className="detail-block">
                <div className="panel-title">AI Story Narration</div>
                <p style={{ margin: 0, color: "var(--accent-2)" }}>{shot.narration_line}</p>
              </div>
            )}

            <div className="detail-block">
              <div className="panel-title">Quality & Audio Telemetry</div>
              <div className="score-bars">
                {[
                  ["Overall Quality", shot.quality_score],
                  ["Focus Sharpness", shot.blur_score],
                  ["Exposure Balance", shot.exposure_score],
                  ["Camera Stability", Math.max(0, 100 - shot.shakiness_score)],
                ].map(([label, val]) => (
                  <div key={label} className="score-bar-row">
                    <span className="score-key">{label}</span>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${Math.min(100, val)}%` }} />
                    </div>
                    <span className="score-val mono">{val}</span>
                  </div>
                ))}
              </div>
              <div className="shot-metrics mono" style={{ marginTop: "0.65rem" }}>
                <span>FACES {shot.faces_count}</span>
                <span>CAM {shot.camera_movement.toUpperCase()}</span>
                <span>{shot.audio_type.toUpperCase()} {Math.round(shot.bpm)} BPM</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
