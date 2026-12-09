import { useEffect, useState } from "react";
import { api } from "../services/api";

const NARRATION_TONES = [
  { key: "cinematic", label: "Cinematic" },
  { key: "documentary", label: "Documentary" },
  { key: "vlog", label: "Vlog / Casual" },
  { key: "poetic", label: "Poetic" },
];

export function StoryNarratorPanel({
  project,
  activeVersion,
  editedItems,
  onGenerateNarration,
  onPreviewExport,
  busyMessage,
}) {
  const [tone, setTone] = useState(activeVersion?.narration_tone || "cinematic");
  const [customLines, setCustomLines] = useState({});

  useEffect(() => {
    if (activeVersion?.narration_tone) {
      setTone(activeVersion.narration_tone);
    }
    const nextMap = {};
    (editedItems || []).forEach((it) => {
      if (it.narration_line) nextMap[it.shot_id] = it.narration_line;
    });
    setCustomLines(nextMap);
  }, [activeVersion?.id, activeVersion?.narration_tone, editedItems]);

  if (!activeVersion || !editedItems?.length) return null;

  const shotsById = Object.fromEntries((project?.shots || []).map((s) => [s.id, s]));
  const includedItems = editedItems.filter((it) => it.included && shotsById[it.shot_id]);

  return (
    <section className="card card-elevated">
      <div className="section-header">
        <div className="section-title-group">
          <span className="section-icon" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M12 1a3 3 0 00-3 3v8a3 3 0 006 0V4a3 3 0 00-3-3z" />
              <path d="M19 10v2a7 7 0 01-14 0v-2M12 19v4M8 23h8" />
            </svg>
          </span>
          <div>
            <h2 style={{ margin: 0, fontSize: "1.18rem" }}>3. AI Voiceover Booth & Story Script</h2>
            <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
              Narrates what each shot visually shows and what speakers say, synthesized into WAV voiceover & SRT.
            </p>
          </div>
        </div>

        <div className="save-group">
          <select
            aria-label="Narration tone"
            value={tone}
            disabled={Boolean(busyMessage)}
            onChange={(e) => setTone(e.target.value)}
          >
            {NARRATION_TONES.map((t) => (
              <option key={t.key} value={t.key}>
                {t.label} Tone
              </option>
            ))}
          </select>

          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={Boolean(busyMessage)}
            onClick={() => onGenerateNarration(tone, null)}
          >
            Regenerate Narration
          </button>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={Boolean(busyMessage)}
            onClick={() => onGenerateNarration(tone, customLines)}
          >
            Save Lines & Synthesize WAV
          </button>
        </div>
      </div>

      {activeVersion.narration_audio_url && (
        <div className="narration-audio-bar">
          <div>
            <strong>Master Voiceover Track</strong>
            <div className="muted" style={{ fontSize: "0.78rem" }}>
              Tone: <span className="tag tag-info">{activeVersion.narration_tone}</span> · Ready to play or export
            </div>
          </div>
          <audio key={activeVersion.narration_audio_url} controls src={activeVersion.narration_audio_url} />
          <a href={activeVersion.narration_audio_url} download className="btn btn-ghost btn-sm">
            Download Voiceover (.wav)
          </a>
        </div>
      )}

      <div className="narration-grid">
        <div className="narration-lines-list">
          <div className="panel-title">Shot-by-Shot Voiceover Lines ({includedItems.length})</div>
          <div className="narration-lines-scroll">
            {includedItems.map((item, idx) => {
              const shot = shotsById[item.shot_id];
              return (
                <div key={item.shot_id} className="narration-line-card">
                  <div className="narration-line-head">
                    <span className="tag tag-accent">
                      #{idx + 1} · {item.story_role}
                    </span>
                    <span className="muted mono" style={{ fontSize: "0.75rem" }}>
                      Shot #{shot.shot_index} · {item.recommended_duration}s · {shot.emotion}
                    </span>
                  </div>
                  <textarea
                    rows={2}
                    value={customLines[item.shot_id] ?? item.narration_line ?? shot.narration_line ?? ""}
                    onChange={(e) =>
                      setCustomLines((prev) => ({ ...prev, [item.shot_id]: e.target.value }))
                    }
                  />
                </div>
              );
            })}
          </div>
        </div>

        <div className="narration-script-box">
          <div className="panel-title">Compiled Story Script</div>
          <pre className="script-pre">{activeVersion.narration_script || "Run analysis to generate story script."}</pre>
          <div className="export-buttons" style={{ marginTop: "0.85rem" }}>
            {onPreviewExport && (
              <>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => onPreviewExport("script")}>
                  Preview Script
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={() => onPreviewExport("srt")}>
                  Preview SRT
                </button>
              </>
            )}
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() =>
                api.downloadExport(project.id, "script", activeVersion.id, `${project.title}_script.txt`)
              }
            >
              Download Script (.txt)
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() =>
                api.downloadExport(project.id, "srt", activeVersion.id, `${project.title}_subtitles.srt`)
              }
            >
              Download Subtitles (.srt)
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
