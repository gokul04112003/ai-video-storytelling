export function StoryboardView({ project, items, visualStyle = "natural", onInspectShot }) {
  const shotsById = Object.fromEntries((project?.shots || []).map((s) => [s.id, s]));
  const included = (items || []).filter((it) => it.included && shotsById[it.shot_id]);

  if (!included.length) {
    return (
      <section className="card">
        <p className="muted" style={{ margin: 0 }}>
          Analyze your video clips to generate a visual storyboard contact sheet.
        </p>
      </section>
    );
  }

  let runningTime = 0;

  return (
    <section className="card card-elevated">
      <div className="section-header" style={{ marginBottom: "1rem" }}>
        <div>
          <h2 style={{ margin: 0, fontSize: "1.22rem" }}>Director Storyboard Contact Sheet</h2>
          <p className="muted" style={{ margin: "0.2rem 0 0", fontSize: "0.85rem" }}>
            Ordered beat-by-beat visual sequence with transitions, timecodes, and voiceover narration.
          </p>
        </div>
        <span className="tag tag-info mono">{included.length} STORYBOARD BEATS</span>
      </div>

      <div className="storyboard-grid">
        {included.map((item, idx) => {
          const shot = shotsById[item.shot_id];
          const startTc = runningTime.toFixed(1);
          runningTime += item.recommended_duration || shot.duration_sec;
          const endTc = runningTime.toFixed(1);

          return (
            <article key={`${item.shot_id}-${idx}`} className="storyboard-card">
              <div className="storyboard-head">
                <span className="tag tag-accent">
                  BEAT #{idx + 1} · {item.story_role}
                </span>
                <span className="mono muted" style={{ fontSize: "0.75rem" }}>
                  {startTc}s → {endTc}s
                </span>
              </div>

              <div className="shot-thumb-wrap" onClick={() => onInspectShot(shot)} style={{ cursor: "pointer" }}>
                {shot.keyframe_url && (
                  <img
                    src={shot.keyframe_url}
                    alt={shot.caption}
                    className={`shot-thumb style-${visualStyle}`}
                  />
                )}
                <span className="shot-badge-tl">Shot #{shot.shot_index}</span>
                <span className="shot-badge-tr">{item.transition_in.toUpperCase()}</span>
              </div>

              <div className="shot-body">
                <p style={{ margin: 0, fontSize: "0.86rem", fontWeight: 500 }}>
                  {item.narration_line || shot.narration_line || shot.caption}
                </p>
                <p className="muted" style={{ margin: 0, fontSize: "0.78rem" }}>
                  Visual: {shot.caption}
                </p>
                {shot.transcript && (
                  <div className="speaker-quote-box" style={{ fontSize: "0.76rem" }}>
                    Speaker: &ldquo;{shot.transcript}&rdquo;
                  </div>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
