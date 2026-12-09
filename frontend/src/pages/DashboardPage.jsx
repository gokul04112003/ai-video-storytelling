import { useEffect, useState } from "react";
import { api } from "../services/api";

export function DashboardPage({ onOpenProject }) {
  const [projects, setProjects] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [template, setTemplate] = useState("intro_buildup_climax_resolution");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadAll() {
    setLoading(true);
    try {
      const [projList, tplList] = await Promise.all([api.listProjects(), api.listTemplates()]);
      setProjects(projList);
      setTemplates(tplList);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    try {
      const created = await api.createProject({ title, description, template });
      setTitle("");
      setDescription("");
      onOpenProject(created.id);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(id) {
    try {
      await api.deleteProject(id);
      setProjects((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      setError(err.message);
    }
  }

  const readyCount = projects.filter((p) => p.status === "ready").length;
  const totalShots = projects.reduce((sum, p) => sum + (p.shots_count || 0), 0);

  return (
    <div>
      <section className="card card-elevated hero-banner">
        <div>
          <span className="tag tag-info" style={{ marginBottom: "0.5rem" }}>Director Command Center</span>
          <h1 style={{ margin: "0.2rem 0 0.25rem", fontSize: "1.65rem" }}>
            Craft Your Next <span className="gradient-text">AI-Directed Story</span>
          </h1>
          <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>
            Pick a narrative blueprint below, drop raw footage, and generate a narrated, scored edit.
          </p>
        </div>

        <div className="hero-stats-strip">
          <div className="mini-stat">
            <strong>{projects.length}</strong>
            <span>Projects</span>
          </div>
          <div className="mini-stat">
            <strong>{readyCount}</strong>
            <span>Ready Cuts</span>
          </div>
          <div className="mini-stat">
            <strong>{totalShots}</strong>
            <span>Analyzed Shots</span>
          </div>
        </div>
      </section>

      <div className="dashboard-grid">
        <section className="card card-elevated">
          <div className="section-title-group" style={{ marginBottom: "1rem" }}>
            <span className="section-icon" aria-hidden="true">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <path d="M12 5v14M5 12h14" />
              </svg>
            </span>
            <div>
              <h2 style={{ margin: 0, fontSize: "1.18rem" }}>Create Story Project</h2>
              <span className="muted" style={{ fontSize: "0.8rem" }}>
                Choose from {templates.length} specialized storytelling structures
              </span>
            </div>
          </div>

          {error && <div className="alert-error">{error}</div>}

          <form onSubmit={handleCreate}>
            <div className="field">
              <label htmlFor="proj-title">Project Title</label>
              <input
                id="proj-title"
                type="text"
                required
                minLength={2}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Kyoto After Rain"
              />
            </div>

            <div className="field">
              <label htmlFor="proj-desc">Director Brief / Story Focus</label>
              <textarea
                id="proj-desc"
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Optional goal, audience, or narrative theme..."
              />
            </div>

            <div className="field">
              <label>Narrative Template Blueprint</label>
              <div className="template-cards-grid">
                {templates.map((t) => (
                  <button
                    key={t.key}
                    type="button"
                    className={`template-card ${template === t.key ? "selected" : ""}`}
                    onClick={() => setTemplate(t.key)}
                  >
                    <div className="template-card-top">
                      <strong style={{ fontSize: "0.88rem" }}>{t.name}</strong>
                      {t.default_tone && <span className="tag">{t.default_tone}</span>}
                    </div>
                    <div className="template-roles-row">
                      {(t.roles || []).map((r) => (
                        <span key={r} className="tag tag-accent">
                          {r}
                        </span>
                      ))}
                    </div>
                    <span className="muted" style={{ fontSize: "0.75rem", lineHeight: 1.35 }}>
                      {t.vibe || t.description}
                    </span>
                  </button>
                ))}
              </div>
            </div>

            <button type="submit" className="btn btn-primary full-width">
              Create & Open Studio Workspace
            </button>
          </form>
        </section>

        <section className="card">
          <div className="section-title-group" style={{ marginBottom: "1rem" }}>
            <span className="section-icon" aria-hidden="true">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <path d="M3 7a2 2 0 012-2h5l2 2h7a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2V7z" />
              </svg>
            </span>
            <div>
              <h2 style={{ margin: 0, fontSize: "1.18rem" }}>Project Library</h2>
              <span className="muted" style={{ fontSize: "0.8rem" }}>
                Resume editing, re-score timelines, or export cuts
              </span>
            </div>
          </div>

          {loading ? (
            <p className="muted">Loading projects...</p>
          ) : projects.length === 0 ? (
            <div className="dropzone" style={{ cursor: "default" }}>
              <strong>No projects yet</strong>
              <span className="muted" style={{ fontSize: "0.85rem" }}>
                Select a template on the left to start your first video story.
              </span>
            </div>
          ) : (
            <div className="project-list">
              {projects.map((p) => (
                <div key={p.id} className="project-card-row">
                  <div style={{ minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <span className={`status-dot ${p.status}`} />
                      <strong style={{ fontSize: "1rem" }}>{p.title}</strong>
                    </div>
                    <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.25rem" }}>
                      <span className="tag" style={{ marginRight: "0.35rem" }}>{p.template}</span>
                      <span className="mono">{p.assets_count} clips · {p.shots_count} shots</span>
                    </div>
                  </div>
                  <div className="project-actions">
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => onOpenProject(p.id)}>
                      Open Studio
                    </button>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => handleDelete(p.id)}>
                      Delete
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
