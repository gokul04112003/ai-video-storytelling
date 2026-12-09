import { Pause, Play, SkipBack, SkipForward, ZoomIn, ZoomOut } from "lucide-react";
import { useEffect, useState } from "react";

function formatClock(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const mm = String(Math.floor(s / 60)).padStart(2, "0");
  const ss = String(s % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}

export function MultiVideoTimeline({ clips, onReorderClips, busy }) {
  const [zoom, setZoom] = useState(1);
  const [dragIdx, setDragIdx] = useState(null);
  const [activeIdx, setActiveIdx] = useState(0);
  const [playing, setPlaying] = useState(false);

  const totalDur = (clips || []).reduce((sum, c) => sum + (c.duration_sec || 0), 0);
  const safeIdx = Math.min(activeIdx, Math.max(0, (clips?.length || 1) - 1));
  const currentClip = clips?.[safeIdx];

  // Calculate cumulative start offset of active clip for playhead indicator
  const elapsedBefore = (clips || [])
    .slice(0, safeIdx)
    .reduce((sum, c) => sum + (c.duration_sec || 0), 0);

  useEffect(() => {
    if (!playing || !clips?.length) return;
    const ms = Math.max(1500, Math.min(5000, (currentClip?.duration_sec || 2) * 1000));
    const timer = setTimeout(() => {
      if (safeIdx + 1 < clips.length) {
        setActiveIdx(safeIdx + 1);
      } else {
        setPlaying(false);
        setActiveIdx(0);
      }
    }, ms);
    return () => clearTimeout(timer);
  }, [playing, safeIdx, clips, currentClip]);

  if (!clips?.length) return null;

  function moveClip(fromIdx, toIdx) {
    if (toIdx < 0 || toIdx >= clips.length || fromIdx === toIdx) return;
    const copy = [...clips];
    const [moved] = copy.splice(fromIdx, 1);
    copy.splice(toIdx, 0, moved);
    setActiveIdx(toIdx);
    onReorderClips(copy.map((c) => c.id));
  }

  return (
    <section className="card card-elevated">
      <div className="section-header" style={{ marginBottom: "0.85rem" }}>
        <div>
          <span className="tag tag-accent">NLE SEQUENCE TIMELINE</span>
          <h3 style={{ margin: "0.3rem 0 0", fontSize: "1.08rem" }}>
            Horizontal Story Timeline ({clips.length} Clips · {formatClock(totalDur)})
          </h3>
        </div>

        <div className="save-group">
          <div className="timeline-play-group">
            <button
              type="button"
              className="icon-btn"
              disabled={safeIdx === 0}
              onClick={() => setActiveIdx(Math.max(0, safeIdx - 1))}
              title="Previous clip"
            >
              <SkipBack size={14} />
            </button>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => setPlaying((p) => !p)}
            >
              {playing ? <Pause size={14} /> : <Play size={14} />}
              <span>{playing ? "Pause" : "Play Timeline"}</span>
            </button>
            <button
              type="button"
              className="icon-btn"
              disabled={safeIdx >= clips.length - 1}
              onClick={() => setActiveIdx(Math.min(clips.length - 1, safeIdx + 1))}
              title="Next clip"
            >
              <SkipForward size={14} />
            </button>
          </div>

          <div className="timeline-zoom-group">
            <button
              type="button"
              className="icon-btn"
              onClick={() => setZoom((z) => Math.max(0.7, Number((z - 0.25).toFixed(2))))}
              title="Zoom out"
            >
              <ZoomOut size={14} />
            </button>
            <span className="mono" style={{ fontSize: "0.75rem", minWidth: "42px", textAlign: "center" }}>
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              className="icon-btn"
              onClick={() => setZoom((z) => Math.min(2.0, Number((z + 0.25).toFixed(2))))}
              title="Zoom in"
            >
              <ZoomIn size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* Playhead Position & Ruler */}
      <div className="timeline-deck" style={{ marginTop: 0 }}>
        <div className="timeline-ruler">
          <span className="mono">
            PLAYHEAD: {formatClock(elapsedBefore)} / {formatClock(totalDur)} · CLIP #{safeIdx + 1} (
            {currentClip?.filename})
          </span>
          <span className="mono">DRAG CLIPS TO REORDER SEQUENCE</span>
        </div>

        <div className="nle-track-scroll">
          {clips.map((clip, idx) => {
            const widthPx = Math.max(150, Math.round(180 * zoom + Math.min(180, clip.duration_sec * 3 * zoom)));
            const sceneCount = clip.analysis?.events?.length || 0;
            const isActive = idx === safeIdx;
            return (
              <div
                key={clip.id}
                draggable={!busy}
                onDragStart={() => setDragIdx(idx)}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => {
                  if (dragIdx !== null) moveClip(dragIdx, idx);
                  setDragIdx(null);
                }}
                onClick={() => setActiveIdx(idx)}
                className={`nle-clip-block ${isActive ? "active" : ""}`}
                style={{ minWidth: `${widthPx}px`, maxWidth: `${widthPx}px` }}
              >
                <div className="nle-clip-top">
                  <span className="tag tag-accent">#{idx + 1}</span>
                  <span className="mono muted" style={{ fontSize: "0.72rem" }}>{clip.duration_sec}s</span>
                </div>

                <div className="nle-thumb-strip">
                  {clip.thumbnail_url ? (
                    <img src={clip.thumbnail_url} alt={clip.filename} />
                  ) : (
                    <video src={clip.video_url} />
                  )}
                  {isActive && <span className="playhead-pin" />}
                </div>

                <div className="nle-clip-foot">
                  <span className="mv-clip-name" style={{ fontSize: "0.76rem" }}>{clip.filename}</span>
                  {/* Scene Markers */}
                  {sceneCount > 0 && (
                    <div className="scene-markers-row" title={`${sceneCount} detected scene markers`}>
                      {Array.from({ length: Math.min(8, sceneCount) }).map((_, m) => (
                        <span key={m} className="scene-marker-dot" />
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
