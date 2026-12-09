import { Cpu, GitBranch, Sparkles } from "lucide-react";

const ANALYSIS_STAGES = [
  { threshold: 5, label: "Uploading videos" },
  { threshold: 20, label: "Extracting frames" },
  { threshold: 45, label: "Understanding scenes" },
  { threshold: 70, label: "Analyzing video context" },
  { threshold: 88, label: "Connecting story elements" },
];

export function MultiVideoAnalysisView({
  session,
  clips,
  connection,
  onConfirmSuggestedOrder,
  busy,
}) {
  const isAnalyzing = session?.status === "analyzing";
  const progress = session?.progress || 0;
  const analyzedClips = (clips || []).filter((c) => Boolean(c.analysis));

  if (!isAnalyzing && !analyzedClips.length) return null;

  return (
    <div className="workspace-stack">
      {/* 5-Stage AI Processing Stepper */}
      {(isAnalyzing || analyzedClips.length > 0) && (
        <section className="card card-elevated">
          <div className="section-header" style={{ marginBottom: "0.85rem" }}>
            <div className="section-title-group">
              <span className="section-icon">
                <Cpu size={16} />
              </span>
              <div>
                <h2 style={{ margin: 0, fontSize: "1.15rem" }}>AI Video Analysis Pipeline</h2>
                <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
                  {isAnalyzing
                    ? session.current_stage
                    : `Completed multi-clip vision & speech analysis (${analyzedClips.length} videos)`}
                </p>
              </div>
            </div>
            <span className={`tag mono ${isAnalyzing ? "tag-info" : "tag-success"}`}>
              {isAnalyzing ? `${progress}% PROCESSING` : "100% ANALYZED"}
            </span>
          </div>

          <div className="five-stage-stepper">
            {ANALYSIS_STAGES.map((st, idx) => {
              const done = !isAnalyzing ? analyzedClips.length > 0 : progress >= st.threshold + 15;
              const active = isAnalyzing && progress >= st.threshold && !done;
              return (
                <div key={st.label} className={`step-pill ${done ? "done" : active ? "active-pulse" : ""}`}>
                  <span className="step-num">{idx + 1}</span>
                  <span>{st.label}</span>
                </div>
              );
            })}
          </div>

          {isAnalyzing && (
            <div className="bar-track" style={{ marginTop: "0.85rem" }}>
              <div className="bar-fill" style={{ width: `${progress}%` }} />
            </div>
          )}
        </section>
      )}

      {/* Individual Video Analysis Cards */}
      {analyzedClips.length > 0 && (
        <section className="card">
          <div className="section-header" style={{ marginBottom: "1rem" }}>
            <div>
              <h2 style={{ margin: 0, fontSize: "1.15rem" }}>
                Individual Video Understandings ({analyzedClips.length})
              </h2>
              <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
                Scene thumbnails, detected objects, activities, events, and Whisper speaker transcripts.
              </p>
            </div>
          </div>

          <div className="mv-analyses-grid">
            {analyzedClips.map((clip, idx) => {
              const an = clip.analysis;
              return (
                <article key={clip.id} className="mv-analysis-card card">
                  <div className="section-header" style={{ marginBottom: "0.65rem" }}>
                    <div>
                      <span className="tag tag-accent">VIDEO #{idx + 1}</span>
                      <h3 style={{ margin: "0.3rem 0 0", fontSize: "1.02rem" }}>{an.filename}</h3>
                    </div>
                    <span className="tag mono">
                      {an.duration_sec}s · {an.events?.length || 0} scenes
                    </span>
                  </div>

                  <div className="detail-block" style={{ marginBottom: "0.65rem" }}>
                    <div className="panel-title">Context & Summary</div>
                    <p style={{ margin: "0 0 0.35rem", fontWeight: 600, fontSize: "0.9rem" }}>{an.main_context}</p>
                    <p className="muted" style={{ margin: 0, fontSize: "0.82rem" }}>{an.description}</p>
                  </div>

                  <div className="mv-tags-block">
                    <div>
                      <span className="muted" style={{ fontSize: "0.72rem", display: "block" }}>Environment</span>
                      <span className="tag tag-info">{an.environment}</span>
                    </div>
                    <div>
                      <span className="muted" style={{ fontSize: "0.72rem", display: "block" }}>People</span>
                      <span className="tag">{an.people_present ? "Present" : "None"}</span>
                    </div>
                    <div>
                      <span className="muted" style={{ fontSize: "0.72rem", display: "block" }}>Emotions</span>
                      <span className="tag">{(an.emotions || []).join(", ") || "neutral"}</span>
                    </div>
                  </div>

                  <div style={{ marginTop: "0.65rem" }}>
                    <div className="shot-tags">
                      {(an.objects || []).slice(0, 6).map((obj) => (
                        <span key={obj} className="tag">{obj}</span>
                      ))}
                      {(an.activities || []).slice(0, 3).map((act) => (
                        <span key={act} className="tag tag-accent">{act}</span>
                      ))}
                    </div>
                  </div>

                  {an.speech_summary && (
                    <div className="speaker-quote-box" style={{ marginTop: "0.65rem" }}>
                      <strong>Speech:</strong> &ldquo;{an.speech_summary}&rdquo;
                    </div>
                  )}

                  <div style={{ marginTop: "0.75rem" }}>
                    <div className="panel-title">Detected Scenes & Events ({an.events?.length || 0})</div>
                    <div className="mv-events-strip">
                      {(an.events || []).map((ev) => (
                        <div key={ev.scene_index} className="mv-event-chip">
                          {ev.keyframe_url && (
                            <img src={ev.keyframe_url} alt={ev.visual_caption} className="mv-event-thumb" />
                          )}
                          <div style={{ padding: "0.45rem" }}>
                            <div className="mono muted" style={{ fontSize: "0.68rem" }}>
                              Scene {ev.scene_index} · {ev.start_time}s–{ev.end_time}s
                            </div>
                            <div style={{ fontSize: "0.76rem", marginTop: "0.18rem" }}>{ev.visual_caption}</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      )}

      {/* Intelligent Story Connection Card */}
      {connection && (
        <section className="card card-elevated mv-connection-card">
          <div className="section-header" style={{ marginBottom: "0.75rem" }}>
            <div className="section-title-group">
              <span className="section-icon" aria-hidden="true">
                <GitBranch size={16} />
              </span>
              <div>
                <h2 style={{ margin: 0, fontSize: "1.15rem" }}>Intelligent Multi-Video Story Connections</h2>
                <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
                  Cross-video thematic relationships & honest creative bridges grounded strictly in observed footage
                </p>
              </div>
            </div>

            <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
              <span className="tag tag-info">{connection.overall_relationship}</span>
              <span className="tag tag-accent mono">Avg Similarity: {connection.overall_similarity_score}%</span>
            </div>
          </div>

          <p style={{ margin: "0 0 0.85rem", fontSize: "0.94rem", lineHeight: 1.55 }}>
            {connection.summary_explanation}
          </p>

          {connection.has_better_sequence_suggestion && (
            <div className="sequence-confirm-banner">
              <div>
                <strong style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                  <Sparkles size={15} /> AI Recommended Sequence Available
                </strong>
                <p style={{ margin: "0.2rem 0 0", fontSize: "0.84rem" }}>
                  {connection.sequence_suggestion_reason}
                </p>
              </div>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={busy}
                onClick={() => onConfirmSuggestedOrder(connection.suggested_order_ids)}
              >
                Apply AI Recommended Order
              </button>
            </div>
          )}

          {connection.bridges?.length > 0 && (
            <div className="mv-bridges-grid">
              {connection.bridges.map((b, i) => (
                <div key={`${b.from_clip_id}-${b.to_clip_id}-${i}`} className="detail-block">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", marginBottom: "0.4rem" }}>
                    <strong style={{ fontSize: "0.82rem" }}>
                      {b.from_label} → {b.to_label}
                    </strong>
                    <span className={`tag ${b.is_related ? "tag-success" : "tag-warn"}`}>
                      {b.relationship_type} ({b.similarity_score}%)
                    </span>
                  </div>
                  <p className="muted" style={{ margin: "0 0 0.45rem", fontSize: "0.82rem" }}>
                    {b.bridge_explanation}
                  </p>
                  <div className="shot-tags">
                    <span className="tag tag-accent">Transition: {b.recommended_transition.toUpperCase()}</span>
                    {(b.shared_elements || []).map((el) => (
                      <span key={el} className="tag">{el}</span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
