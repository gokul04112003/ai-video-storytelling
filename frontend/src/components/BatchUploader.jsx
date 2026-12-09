import { useRef, useState } from "react";

export function BatchUploader({ assets, onUpload, onAnalyze, isAnalyzing, busyMessage }) {
  const inputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);

  function handleFiles(fileList) {
    const arr = Array.from(fileList || []);
    if (arr.length > 0) {
      onUpload(arr);
    }
  }

  return (
    <section className="card card-elevated">
      <div className="section-header">
        <div className="section-title-group">
          <span className="section-icon" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12" />
            </svg>
          </span>
          <div>
            <h2 style={{ margin: 0, fontSize: "1.18rem" }}>1. Media Ingest Bay</h2>
            <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
              Batch upload MP4, MOV, MKV, AVI, WEBM video clips or WAV/MP3 soundtracks.
            </p>
          </div>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          disabled={assets.length === 0 || isAnalyzing || Boolean(busyMessage)}
          onClick={onAnalyze}
        >
          {isAnalyzing ? "Analyzing Footage..." : "Run AI Story Analysis"}
        </button>
      </div>

      <div
        className={`dropzone ${dragOver ? "drag-over" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
        }}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".mp4,.mov,.mkv,.avi,.webm,.wav,.mp3,.aac,.m4a"
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ color: "var(--accent-2)" }}>
          <rect x="2" y="6" width="14" height="12" rx="2" />
          <path d="M16 10l6-3v10l-6-3v-4z" />
        </svg>
        <div style={{ fontWeight: 600 }}>Drop raw video or audio files here, or click to browse</div>
        <div className="muted" style={{ fontSize: "0.82rem" }}>
          Multi-clip batch ingestion · Automatic shot detection, BLIP vision & Whisper transcription
        </div>
      </div>

      {assets.length > 0 && (
        <div className="asset-list">
          {assets.map((asset) => (
            <div key={asset.id} className="asset-chip">
              <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", minWidth: 0 }}>
                <span className="tag tag-info">{asset.media_type.toUpperCase()}</span>
                <strong style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {asset.filename}
                </strong>
              </div>
              <span className="muted mono" style={{ fontSize: "0.75rem", flexShrink: 0 }}>
                {asset.media_type === "video"
                  ? `${asset.duration_sec}s · ${asset.width}×${asset.height} · ${asset.fps}fps`
                  : `${(asset.file_size / 1024).toFixed(1)} KB`}
              </span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
