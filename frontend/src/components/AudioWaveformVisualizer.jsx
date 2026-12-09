export function AudioWaveformVisualizer({ items, shotsById, activePlayIndex, onSelectIndex }) {
  const included = (items || []).filter((it) => it.included && shotsById[it.shot_id]);
  if (!included.length) return null;

  const totalDur = included.reduce((sum, it) => sum + Math.max(0.8, it.recommended_duration || 1), 0);

  return (
    <div className="waveform-deck">
      <div className="timeline-ruler" style={{ marginBottom: "0.45rem" }}>
        <span className="mono">A1 AUDIO & BEAT RHYTHM TRACK</span>
        <span className="mono">CLICK ANY SEGMENT TO SCRUB PLAYHEAD</span>
      </div>

      <div className="waveform-track">
        {included.map((item, idx) => {
          const shot = shotsById[item.shot_id];
          const dur = Math.max(0.8, item.recommended_duration || 1);
          const pctWidth = (dur / Math.max(1, totalDur)) * 100;
          const isCurrent = idx === activePlayIndex;
          const barCount = Math.max(4, Math.min(18, Math.round(dur * 3)));
          const baseEnergy = shot.audio_type === "dialogue" ? 0.85 : shot.audio_type === "music" ? 0.72 : 0.4;

          return (
            <button
              key={`${item.shot_id}-${idx}`}
              type="button"
              onClick={() => onSelectIndex(idx)}
              className={`waveform-segment ${isCurrent ? "active" : ""}`}
              style={{ width: `${pctWidth}%` }}
              title={`Shot #${shot.shot_index} (${item.story_role}) · ${shot.audio_type} · ${Math.round(shot.bpm)} BPM`}
            >
              <div className="wave-bars">
                {Array.from({ length: barCount }).map((_, bIdx) => {
                  const amp = 25 + Math.round(((Math.sin((idx + 1) * 1.9 + bIdx * 1.3) + 1) * 0.5) * 65 * baseEnergy);
                  return (
                    <span
                      key={bIdx}
                      className={`wave-bar ${shot.audio_type}`}
                      style={{ height: `${amp}%` }}
                    />
                  );
                })}
              </div>
              <span className="wave-label mono">
                #{shot.shot_index} · {Math.round(shot.bpm)}bpm
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
