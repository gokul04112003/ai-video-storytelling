import { useEffect, useState } from "react";
import { api } from "../services/api";
import { AudioWaveformVisualizer } from "./AudioWaveformVisualizer";
import { EmotionalArcChart } from "./EmotionalArcChart";

const TRANSITION_OPTIONS = ["cut", "fade", "dissolve", "match-cut", "J-cut", "L-cut"];

function formatTimecode(totalSeconds) {
  const s = Math.max(0, Math.floor(totalSeconds));
  const mm = String(Math.floor(s / 60)).padStart(2, "0");
  const ss = String(s % 60).padStart(2, "0");
  const ff = String(Math.round((totalSeconds % 1) * 24)).padStart(2, "0");
  return `00:${mm}:${ss}:${ff}`;
}

export function TimelineEditor({
  project,
  templates,
  visualStyles = [],
  versions,
  activeVersionId,
  editedItems,
  liveScore,
  onSelectVersion,
  onRescore,
  onChangeTemplate,
  onRenderProxy,
  onInspectShot,
  onPreviewExport,
  busyMessage,
}) {
  const [dragIndex, setDragIndex] = useState(null);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speakAloud, setSpeakAloud] = useState(true);
  const [visualStyle, setVisualStyle] = useState("natural");
  const [playIndex, setPlayIndex] = useState(0);
  const [proxyUrl, setProxyUrl] = useState("");
  const [saveLabel, setSaveLabel] = useState("Creator Custom Edit");

  const shotsById = Object.fromEntries((project?.shots || []).map((s) => [s.id, s]));
  const includedItems = editedItems.filter((it) => it.included);
  const currentPreviewItem = includedItems[playIndex] || includedItems[0];
  const currentPreviewShot = currentPreviewItem ? shotsById[currentPreviewItem.shot_id] : null;
  const activeNarrationLine =
    currentPreviewItem?.narration_line || currentPreviewShot?.narration_line || currentPreviewShot?.caption || "";

  const totalDuration = includedItems.reduce((sum, it) => sum + (it.recommended_duration || 0), 0);

  useEffect(() => {
    const activeVer = versions.find((v) => v.id === activeVersionId);
    setProxyUrl(activeVer?.proxy_video_url || "");
  }, [versions, activeVersionId]);

  // Speak current shot's narration aloud via Web Speech API when Story Preview plays
  useEffect(() => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    if (!isPlaying || !speakAloud || !activeNarrationLine) return;
    const utterance = new SpeechSynthesisUtterance(activeNarrationLine);
    utterance.rate = 1.0;
    window.speechSynthesis.speak(utterance);
    return () => window.speechSynthesis.cancel();
  }, [isPlaying, speakAloud, playIndex, activeNarrationLine]);

  // Sequence storyboard playback timer
  useEffect(() => {
    if (!isPlaying || includedItems.length === 0) return;
    const wordDelay =
      speakAloud && activeNarrationLine ? Math.max(2500, activeNarrationLine.split(" ").length * 360) : 0;
    const durMs = Math.max(1200, (currentPreviewItem?.recommended_duration || 2) * 1000, wordDelay);
    const timer = setTimeout(() => {
      setPlayIndex((prev) => (prev + 1 >= includedItems.length ? 0 : prev + 1));
    }, durMs);
    return () => clearTimeout(timer);
  }, [isPlaying, playIndex, includedItems.length, currentPreviewItem, speakAloud, activeNarrationLine]);

  function handleTimelineKeyDown(e) {
    if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
    if (e.code === "Space") {
      e.preventDefault();
      setIsPlaying((p) => !p);
    } else if (e.code === "ArrowRight") {
      e.preventDefault();
      setSelectedIdx((i) => Math.min(editedItems.length - 1, i + 1));
    } else if (e.code === "ArrowLeft") {
      e.preventDefault();
      setSelectedIdx((i) => Math.max(0, i - 1));
    }
  }

  function moveItem(fromIdx, toIdx) {
    if (toIdx < 0 || toIdx >= editedItems.length || fromIdx === toIdx) return;
    const copy = [...editedItems];
    const [moved] = copy.splice(fromIdx, 1);
    copy.splice(toIdx, 0, moved);
    setSelectedIdx(toIdx);
    onRescore(copy, false);
  }

  function toggleInclude(idx) {
    const copy = editedItems.map((it, i) => (i === idx ? { ...it, included: !it.included } : it));
    onRescore(copy, false);
  }

  function changeTransition(idx, transition_in) {
    const copy = editedItems.map((it, i) => (i === idx ? { ...it, transition_in } : it));
    onRescore(copy, false);
  }

  if (!editedItems.length) return null;

  // Radial SVG Score Ring math
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const clampedScore = Math.max(0, Math.min(100, liveScore.overall || 0));
  const strokeDashoffset = circumference - (clampedScore / 100) * circumference;

  return (
    <section className="card card-elevated" tabIndex={0} onKeyDown={handleTimelineKeyDown}>
      <div className="section-header">
        <div className="section-title-group">
          <span className="section-icon" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M4 6h16M4 12h10M4 18h16" />
            </svg>
          </span>
          <div>
            <h2 style={{ margin: 0, fontSize: "1.18rem" }}>2. Interactive NLE Timeline & Story Studio</h2>
            <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
              Drag clips to reorder, switch narrative cuts, apply color grading, and export to Premiere / Resolve / PDF.
            </p>
          </div>
        </div>

        <div className="save-group">
          <div className="template-picker">
            <label htmlFor="tpl-select" className="muted" style={{ fontSize: "0.76rem", fontWeight: 600 }}>
              Narrative Template
            </label>
            <select
              id="tpl-select"
              value={project.template}
              disabled={Boolean(busyMessage)}
              onChange={(e) => onChangeTemplate(e.target.value)}
            >
              {templates.map((t) => (
                <option key={t.key} value={t.key}>
                  {t.name} ({t.description})
                </option>
              ))}
            </select>
          </div>

          <div className="template-picker">
            <label htmlFor="style-select" className="muted" style={{ fontSize: "0.76rem", fontWeight: 600 }}>
              Visual Color Grade
            </label>
            <select
              id="style-select"
              value={visualStyle}
              onChange={(e) => setVisualStyle(e.target.value)}
            >
              {(visualStyles.length
                ? visualStyles
                : [{ key: "natural", name: "Natural True-Color" }]
              ).map((s) => (
                <option key={s.key} value={s.key}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Candidate Sequences + Radial Storytelling Score */}
      <div className="timeline-top-grid">
        <div className="versions-panel">
          <div className="panel-title">Candidate & Saved Sequences</div>
          <div className="versions-list">
            {versions.map((ver) => (
              <button
                key={ver.id}
                type="button"
                className={`version-tab ${ver.id === activeVersionId ? "active" : ""}`}
                onClick={() => onSelectVersion(ver.id)}
              >
                <div>
                  <strong>v{ver.version_number}: {ver.label}</strong>
                </div>
                <span className="score-pill">{ver.overall_score}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="score-panel">
          <div className="panel-title">Live Storytelling Score</div>
          <div className="score-panel-body">
            <div className="score-gauge">
              <svg width="112" height="112" viewBox="0 0 112 112">
                <defs>
                  <linearGradient id="scoreGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="var(--accent)" />
                    <stop offset="100%" stopColor="var(--accent-2)" />
                  </linearGradient>
                </defs>
                <circle
                  cx="56"
                  cy="56"
                  r={radius}
                  fill="none"
                  stroke="var(--surface-2)"
                  strokeWidth="10"
                />
                <circle
                  cx="56"
                  cy="56"
                  r={radius}
                  fill="none"
                  stroke="url(#scoreGrad)"
                  strokeWidth="10"
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  strokeDashoffset={strokeDashoffset}
                  style={{ transition: "stroke-dashoffset 0.4s ease" }}
                />
              </svg>
              <div className="score-gauge-center">
                <strong>{clampedScore.toFixed(0)}</strong>
                <span>/ 100</span>
              </div>
            </div>

            <div className="score-bars">
              {Object.entries(liveScore.breakdown || {}).map(([key, val]) => (
                <div key={key} className="score-bar-row">
                  <span className="score-key">{key.replace("_", " ")}</span>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${Math.min(100, val)}%` }} />
                  </div>
                  <span className="score-val mono">{val}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Cinema Monitor Preview Stage */}
      <div className="preview-box">
        <div className="preview-monitor-bar">
          <span>PROGRAM MONITOR · {visualStyle.replace("_", " ").toUpperCase()}</span>
          <span className="mono">
            {includedItems.length} ACTIVE CLIPS · TOTAL {formatTimecode(totalDuration)}
          </span>
        </div>

        <div className="preview-stage">
          {currentPreviewShot?.keyframe_url ? (
            <img
              src={currentPreviewShot.keyframe_url}
              alt={currentPreviewShot.caption}
              className={`preview-img transition-${currentPreviewItem?.transition_in || "cut"} style-${visualStyle}`}
            />
          ) : (
            <div className="muted">No active shots included</div>
          )}

          {currentPreviewShot && (
            <>
              <div className="preview-hud-top">
                <span className="hud-chip">
                  CLIP {playIndex + 1}/{includedItems.length} · {currentPreviewItem.story_role.toUpperCase()}
                </span>
                <span className="hud-chip">
                  {currentPreviewItem.transition_in.toUpperCase()} · {currentPreviewItem.recommended_duration}s
                </span>
              </div>
              <div className="preview-overlay">
                <span style={{ fontWeight: 500 }}>{activeNarrationLine}</span>
              </div>
            </>
          )}
        </div>

        <div className="preview-controls">
          <div style={{ display: "flex", gap: "0.65rem", alignItems: "center", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => setIsPlaying((p) => !p)}
              disabled={includedItems.length === 0}
            >
              {isPlaying ? "Pause Narrated Story (Space)" : "Play Narrated Story (Space)"}
            </button>

            <label className="voice-toggle">
              <input
                type="checkbox"
                checked={speakAloud}
                onChange={(e) => setSpeakAloud(e.target.checked)}
              />
              <span>Narrate Aloud</span>
            </label>
          </div>

          <div style={{ display: "flex", gap: "0.55rem", alignItems: "center", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={Boolean(busyMessage)}
              onClick={async () => {
                const url = await onRenderProxy(visualStyle);
                if (url) setProxyUrl(url);
              }}
            >
              Render Proxy MP4 ({visualStyle.replace("_", " ")})
            </button>

            {proxyUrl && (
              <a href={proxyUrl} download className="btn btn-ghost btn-sm">
                Download Proxy MP4
              </a>
            )}
          </div>
        </div>
      </div>

      {/* Emotional Arc Curve + Audio Beat Waveform */}
      <div className="analytics-visual-grid">
        <EmotionalArcChart
          items={editedItems}
          shotsById={shotsById}
          activePlayIndex={playIndex}
          onSelectIndex={(idx) => {
            setPlayIndex(idx);
            setIsPlaying(false);
          }}
        />
        <AudioWaveformVisualizer
          items={editedItems}
          shotsById={shotsById}
          activePlayIndex={playIndex}
          onSelectIndex={(idx) => {
            setPlayIndex(idx);
            setIsPlaying(false);
          }}
        />
      </div>

      {/* Drag-and-Drop Timeline Strip with Timecode Ruler */}
      <div className="timeline-deck">
        <div className="timeline-ruler">
          <span className="mono">V1 STORY TRACK · DRAG TO REORDER</span>
          <span className="mono">KEYS: [SPACE] PLAY · [←/→] STEP</span>
        </div>

        <div className="timeline-strip" aria-label="Editable Timeline">
          {editedItems.map((item, idx) => {
            const shot = shotsById[item.shot_id];
            if (!shot) return null;
            return (
              <div
                key={`${item.shot_id}-${idx}`}
                draggable
                onDragStart={() => setDragIndex(idx)}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => {
                  if (dragIndex !== null) moveItem(dragIndex, idx);
                  setDragIndex(null);
                }}
                onClick={() => {
                  setSelectedIdx(idx);
                  const incIdx = includedItems.findIndex((x) => x.shot_id === item.shot_id);
                  if (incIdx >= 0) setPlayIndex(incIdx);
                }}
                className={`timeline-clip ${!item.included ? "excluded" : ""} ${
                  selectedIdx === idx ? "selected" : ""
                }`}
              >
                <div className="clip-head">
                  <span className="tag tag-accent">{item.story_role}</span>
                  <button
                    type="button"
                    className="icon-btn"
                    title={item.included ? "Reject/exclude shot" : "Accept/include shot"}
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleInclude(idx);
                    }}
                  >
                    {item.included ? "✓" : "✕"}
                  </button>
                </div>

                {shot.keyframe_url && (
                  <img
                    src={shot.keyframe_url}
                    alt={`Clip ${shot.shot_index}`}
                    className={`clip-thumb style-${visualStyle}`}
                  />
                )}

                <div className="clip-meta">
                  <strong>Shot #{shot.shot_index}</strong>
                  <div style={{ display: "flex", gap: "0.35rem", alignItems: "center" }}>
                    <span className="mono muted">{item.recommended_duration}s</span>
                    {onInspectShot && (
                      <button
                        type="button"
                        className="icon-btn"
                        title="Inspect shot video & metrics"
                        onClick={(e) => {
                          e.stopPropagation();
                          onInspectShot(shot);
                        }}
                      >
                        🔍
                      </button>
                    )}
                  </div>
                </div>

                <div className="clip-controls" onClick={(e) => e.stopPropagation()}>
                  <select
                    aria-label={`Transition for shot ${shot.shot_index}`}
                    value={item.transition_in}
                    onChange={(e) => changeTransition(idx, e.target.value)}
                  >
                    {TRANSITION_OPTIONS.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                  <div className="move-btns">
                    <button
                      type="button"
                      className="icon-btn"
                      disabled={idx === 0}
                      onClick={() => moveItem(idx, idx - 1)}
                    >
                      ◀
                    </button>
                    <button
                      type="button"
                      className="icon-btn"
                      disabled={idx === editedItems.length - 1}
                      onClick={() => moveItem(idx, idx + 1)}
                    >
                      ▶
                    </button>
                  </div>
                </div>

                {item.continuity_warning && (
                  <div className="continuity-warn" title={item.continuity_warning}>
                    ⚠ {item.continuity_warning}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Save Version & Export Toolbar */}
      <div className="export-toolbar">
        <div className="save-group">
          <input
            type="text"
            value={saveLabel}
            onChange={(e) => setSaveLabel(e.target.value)}
            placeholder="Version name..."
            aria-label="Edit version name"
          />
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => onRescore(editedItems, true, saveLabel || "Custom Edit")}
          >
            Save Edit Version
          </button>
        </div>

        <div className="export-buttons">
          {onPreviewExport && (
            <>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => onPreviewExport("edl")}>
                Preview EDL
              </button>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => onPreviewExport("xml")}>
                Preview XML
              </button>
            </>
          )}
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => api.downloadExport(project.id, "edl", activeVersionId, `${project.title}.edl`)}
          >
            Export EDL
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => api.downloadExport(project.id, "xml", activeVersionId, `${project.title}.xml`)}
          >
            Export FCP/Premiere XML
          </button>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() =>
              api.downloadExport(project.id, "pdf", activeVersionId, `${project.title}_storyboard.pdf`)
            }
          >
            Export Storyboard PDF
          </button>
        </div>
      </div>
    </section>
  );
}
