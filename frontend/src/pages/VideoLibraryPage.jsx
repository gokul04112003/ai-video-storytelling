import { Film, Play, X } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../services/api";

export function VideoLibraryPage({ searchQuery = "", onOpenMultiVideoSession }) {
  const [clips, setClips] = useState([]);
  const [loading, setLoading] = useState(true);
  const [previewClip, setPreviewClip] = useState(null);

  useEffect(() => {
    api
      .listMultiVideoSessions()
      .then((sessions) => {
        const flattened = [];
        (sessions || []).forEach((s) => {
          (s.clips || []).forEach((c) => {
            flattened.push({
              ...c,
              sessionTitle: s.title,
              sessionId: s.id,
            });
          });
        });
        setClips(flattened);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const q = searchQuery.trim().toLowerCase();
  const filtered = clips.filter(
    (c) => !q || c.filename.toLowerCase().includes(q) || c.sessionTitle.toLowerCase().includes(q)
  );

  return (
    <div className="workspace-stack">
      <section className="card card-elevated hero-banner" style={{ marginBottom: 0 }}>
        <div>
          <span className="tag tag-info"><Film size={12} /> Media Asset Vault</span>
          <h1 style={{ margin: "0.3rem 0 0.15rem", fontSize: "1.55rem" }}>Video Library</h1>
          <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
            All raw footage uploaded across your multi-video storytelling sessions ({filtered.length} clips).
          </p>
        </div>
      </section>

      {loading ? (
        <div className="mv-clips-grid">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="card skeleton-card" style={{ height: "210px" }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div className="card empty-cinema-state">
          <Film size={36} style={{ color: "var(--accent-2)" }} />
          <h3>No Videos in Library Yet</h3>
          <p className="muted">Upload clips in the Story Generator to populate your searchable video library.</p>
        </div>
      ) : (
        <div className="mv-clips-grid">
          {filtered.map((clip) => (
            <article key={clip.id} className="mv-clip-card" style={{ cursor: "default" }}>
              <div className="mv-clip-media">
                {clip.thumbnail_url ? (
                  <img src={clip.thumbnail_url} alt={clip.filename} className="mv-clip-thumb" />
                ) : (
                  <video src={clip.video_url} className="mv-clip-thumb" />
                )}
                <span className="shot-badge-tr mono">{clip.duration_sec}s</span>
                <span className="shot-badge-tl">{clip.upload_status.toUpperCase()}</span>
              </div>
              <div className="mv-clip-body">
                <strong className="mv-clip-name" title={clip.filename}>{clip.filename}</strong>
                <span className="muted" style={{ fontSize: "0.75rem" }}>Story: {clip.sessionTitle}</span>
                <span className="muted mono" style={{ fontSize: "0.72rem" }}>
                  {clip.width}×{clip.height} · {clip.fps}fps · {(clip.file_size / (1024 * 1024)).toFixed(1)} MB
                </span>
                <div className="mv-clip-actions">
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => setPreviewClip(clip)}>
                    <Play size={13} /> Watch
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => onOpenMultiVideoSession(clip.sessionId)}
                  >
                    Open Story
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {previewClip && (
        <div className="modal-backdrop" onClick={() => setPreviewClip(null)}>
          <div className="modal-panel card card-elevated" style={{ maxWidth: "740px" }} onClick={(e) => e.stopPropagation()}>
            <div className="section-header" style={{ marginBottom: "0.75rem" }}>
              <strong>{previewClip.filename}</strong>
              <button type="button" className="icon-btn" onClick={() => setPreviewClip(null)}>
                <X size={15} />
              </button>
            </div>
            <video controls autoPlay src={previewClip.video_url} style={{ width: "100%", borderRadius: "10px", maxHeight: "420px" }} />
          </div>
        </div>
      )}
    </div>
  );
}
