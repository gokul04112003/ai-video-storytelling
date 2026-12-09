import { useState } from "react";

export function ShotInspector({ shots, onInspectShot }) {
  const [filter, setFilter] = useState("all");

  if (!shots?.length) return null;

  const filtered = shots.filter((s) => {
    if (filter === "weak") return s.is_weak || s.is_redundant;
    if (filter === "speech") return Boolean(s.transcript);
    if (filter === "faces") return s.faces_count > 0;
    return true;
  });

  return (
    <section className="card">
      <div className="section-header">
        <div className="section-title-group">
          <span className="section-icon" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <rect x="3" y="3" width="7" height="7" rx="1" />
              <rect x="14" y="3" width="7" height="7" rx="1" />
              <rect x="3" y="14" width="7" height="7" rx="1" />
              <rect x="14" y="14" width="7" height="7" rx="1" />
            </svg>
          </span>
          <div>
            <h2 style={{ margin: 0, fontSize: "1.18rem" }}>
              4. Shot Inspector & Telemetry ({filtered.length}/{shots.length})
            </h2>
            <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
              BLIP visual scene captions, Whisper speaker transcripts, framing, and quality diagnostics.
            </p>
          </div>
        </div>

        <div className="filter-pills" role="group" aria-label="Filter shots">
          {[
            ["all", `All (${shots.length})`],
            ["speech", "With Speech"],
            ["faces", "People"],
            ["weak", "Flagged"],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`nav-pill ${filter === key ? "active" : ""}`}
              onClick={() => setFilter(key)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="shots-grid">
        {filtered.map((shot) => (
          <article key={shot.id} className={`shot-card ${shot.is_weak ? "shot-weak" : ""}`}>
            <div className="shot-thumb-wrap">
              {shot.keyframe_url ? (
                <img src={shot.keyframe_url} alt={`Shot ${shot.shot_index}`} className="shot-thumb" />
              ) : (
                <div className="shot-thumb-empty">No preview</div>
              )}
              <span className="shot-badge-tl">Shot #{shot.shot_index}</span>
              <span className="shot-badge-tr">{shot.duration_sec}s</span>
            </div>

            <div className="shot-body">
              <div className="shot-tags">
                <span className="tag tag-accent">{shot.story_role}</span>
                <span className="tag">{shot.shot_type}</span>
                <span className="tag">{shot.camera_movement}</span>
                <span className="tag">{shot.emotion}</span>
                {shot.is_weak && <span className="tag tag-warn">Weak: {shot.weak_reason}</span>}
                {shot.is_redundant && <span className="tag tag-warn">Redundant</span>}
              </div>

              <p className="shot-caption">
                <strong>Visual:</strong> {shot.caption}
              </p>

              {shot.transcript && (
                <div className="speaker-quote-box">
                  <strong>Speaker:</strong> &ldquo;{shot.transcript}&rdquo;
                </div>
              )}

              <div className="shot-metrics mono">
                <span>QUAL {shot.quality_score}</span>
                <span>BLUR {shot.blur_score}</span>
                <span>SHAKE {shot.shakiness_score}</span>
                <span>FACES {shot.faces_count}</span>
                <span>{shot.audio_type.toUpperCase()}</span>
                <span>{Math.round(shot.bpm)} BPM</span>
              </div>

              {onInspectShot && (
                <button
                  type="button"
                  className="btn btn-secondary btn-sm full-width"
                  onClick={() => onInspectShot(shot)}
                >
                  Inspect Clip & Video Telemetry
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
