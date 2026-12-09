import { motion } from "framer-motion";
import { Clapperboard, Play, Plus, Sparkles, Trash2, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";

const ALLOWED_EXT = [".mp4", ".mov", ".avi", ".mkv", ".webm"];
const MAX_MB = 500;

export function MultiVideoUploader({
  clips,
  uploading,
  analyzing,
  onUploadFiles,
  onReorderClips,
  onRemoveClip,
  onAnalyzeAll,
}) {
  const inputRef = useRef(null);
  const [dragOverZone, setDragOverZone] = useState(false);
  const [dragClipIdx, setDragClipIdx] = useState(null);
  const [previewClipId, setPreviewClipId] = useState(null);
  const [localError, setLocalError] = useState("");

  function validateAndUpload(fileList) {
    setLocalError("");
    const arr = Array.from(fileList || []);
    if (!arr.length) return;
    const valid = [];
    for (const file of arr) {
      const lower = file.name.toLowerCase();
      if (!ALLOWED_EXT.some((ext) => lower.endsWith(ext))) {
        setLocalError(`Unsupported format for "${file.name}". Allowed: MP4, MOV, AVI, MKV, WEBM.`);
        return;
      }
      if (file.size === 0) {
        setLocalError(`"${file.name}" is empty.`);
        return;
      }
      if (file.size > MAX_MB * 1024 * 1024) {
        setLocalError(`"${file.name}" exceeds the ${MAX_MB} MB limit.`);
        return;
      }
      valid.push(file);
    }
    onUploadFiles(valid);
  }

  function moveClip(fromIdx, toIdx) {
    if (toIdx < 0 || toIdx >= clips.length || fromIdx === toIdx) return;
    const copy = [...clips];
    const [moved] = copy.splice(fromIdx, 1);
    copy.splice(toIdx, 0, moved);
    onReorderClips(copy.map((c) => c.id));
  }

  const busy = uploading || analyzing;

  return (
    <section className="card card-elevated">
      <div className="section-header" style={{ marginBottom: "1rem" }}>
        <div className="section-title-group">
          <span className="section-icon" aria-hidden="true">
            <Clapperboard size={16} />
          </span>
          <div>
            <h2 style={{ margin: 0, fontSize: "1.18rem" }}>
              Multi-Video Upload Workspace ({clips.length} {clips.length === 1 ? "Clip" : "Clips"})
            </h2>
            <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
              Drop 3, 5, 10+ clips (MP4, MOV, AVI). Drag cards to reorder sequence or add more clips anytime.
            </p>
          </div>
        </div>

        <div className="save-group">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={busy}
            onClick={() => inputRef.current?.click()}
          >
            <Plus size={14} /> Add More Videos
          </button>
          <button
            type="button"
            className="btn btn-primary"
            disabled={clips.length === 0 || busy}
            onClick={onAnalyzeAll}
          >
            <Sparkles size={15} />
            {analyzing ? "Analyzing All Videos..." : `Analyze All Videos (${clips.length})`}
          </button>
        </div>
      </div>

      {localError && <div className="alert-error">{localError}</div>}

      <motion.div
        animate={{ scale: dragOverZone ? 1.01 : 1 }}
        transition={{ duration: 0.18 }}
        className={`dropzone ${dragOverZone ? "drag-over" : ""}`}
        style={{ padding: clips.length ? "1.2rem" : "2.6rem 1.5rem", marginTop: 0 }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOverZone(true);
        }}
        onDragLeave={() => setDragOverZone(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOverZone(false);
          validateAndUpload(e.dataTransfer.files);
        }}
        onClick={() => !busy && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if ((e.key === "Enter" || e.key === " ") && !busy) inputRef.current?.click();
        }}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".mp4,.mov,.avi,.mkv,.webm"
          hidden
          onChange={(e) => {
            validateAndUpload(e.target.files);
            e.target.value = "";
          }}
        />
        <div className={`upload-orb ${uploading ? "pulsing" : ""}`}>
          <UploadCloud size={28} />
        </div>
        <strong style={{ fontSize: "1.02rem" }}>
          {uploading
            ? "Uploading Clips & Generating Thumbnails..."
            : clips.length === 0
              ? "Drop Your Raw Videos Here to Begin Storytelling"
              : "Drop Additional Videos Here or Click to Browse"}
        </strong>
        <span className="muted" style={{ fontSize: "0.82rem" }}>
          Supports MP4, MOV, AVI, MKV, WEBM · Mixed durations · Drag-and-drop sequence ordering
        </span>
      </motion.div>

      {uploading && (
        <div className="bar-track" style={{ marginTop: "0.8rem" }}>
          <div className="bar-fill indeterminate-bar" />
        </div>
      )}

      {clips.length === 0 && !uploading && (
        <div className="empty-cinema-state" style={{ marginTop: "1rem" }}>
          <span className="tag tag-accent">AI FILMMAKER READY</span>
          <p className="muted" style={{ margin: "0.35rem 0 0", fontSize: "0.86rem", maxWidth: "520px" }}>
            Upload multiple clips from different moments, trips, or shoots. Our vision & speech AI will understand
            each clip, map connections, and narrate a unified story.
          </p>
        </div>
      )}

      {clips.length > 0 && (
        <div className="mv-clips-grid">
          {clips.map((clip, idx) => {
            const isPreviewing = previewClipId === clip.id;
            return (
              <motion.article
                key={clip.id}
                layout
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                draggable={!busy}
                onDragStart={() => setDragClipIdx(idx)}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => {
                  if (dragClipIdx !== null) moveClip(dragClipIdx, idx);
                  setDragClipIdx(null);
                }}
                className="mv-clip-card"
              >
                <div className="mv-clip-head">
                  <span className="tag tag-accent">VIDEO #{idx + 1}</span>
                  <div style={{ display: "flex", gap: "0.35rem", alignItems: "center" }}>
                    <span
                      className={`tag ${
                        clip.upload_status === "analyzed"
                          ? "tag-success"
                          : clip.upload_status === "analyzing"
                            ? "tag-info"
                            : ""
                      }`}
                    >
                      {clip.upload_status.toUpperCase()}
                    </span>
                    <button
                      type="button"
                      className="icon-btn"
                      title="Remove video"
                      disabled={busy}
                      onClick={() => onRemoveClip(clip.id)}
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                </div>

                <div className="mv-clip-media">
                  {isPreviewing ? (
                    <video controls autoPlay src={clip.video_url} className="mv-clip-thumb" />
                  ) : clip.thumbnail_url ? (
                    <img src={clip.thumbnail_url} alt={clip.filename} className="mv-clip-thumb" />
                  ) : (
                    <video src={clip.video_url} className="mv-clip-thumb" />
                  )}
                  <span className="shot-badge-tr mono">{clip.duration_sec}s</span>
                </div>

                <div className="mv-clip-body">
                  <strong className="mv-clip-name" title={clip.filename}>
                    {clip.filename}
                  </strong>
                  <div className="muted mono" style={{ fontSize: "0.73rem" }}>
                    {clip.width}×{clip.height} · {clip.fps}fps · {(clip.file_size / (1024 * 1024)).toFixed(1)} MB
                  </div>

                  <div className="mv-clip-actions">
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => setPreviewClipId(isPreviewing ? null : clip.id)}
                    >
                      <Play size={12} /> {isPreviewing ? "Thumbnail" : "Preview"}
                    </button>
                    <div className="move-btns">
                      <button
                        type="button"
                        className="icon-btn"
                        disabled={idx === 0 || busy}
                        onClick={() => moveClip(idx, idx - 1)}
                        title="Move earlier"
                      >
                        ◀
                      </button>
                      <button
                        type="button"
                        className="icon-btn"
                        disabled={idx === clips.length - 1 || busy}
                        onClick={() => moveClip(idx, idx + 1)}
                        title="Move later"
                      >
                        ▶
                      </button>
                    </div>
                  </div>
                </div>
              </motion.article>
            );
          })}
        </div>
      )}
    </section>
  );
}
