import { useEffect, useState } from "react";
import { api } from "../services/api";

export function AdminPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getAdminAnalytics()
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="alert-error">{error}</div>;
  if (!data) return <div className="card">Loading admin telemetry...</div>;

  const maxTplCount = Math.max(1, ...(data.most_used_templates || []).map((t) => Number(t.count) || 0));

  return (
    <div className="workspace-stack">
      <div className="card card-elevated hero-banner" style={{ marginBottom: 0 }}>
        <div>
          <span className="tag tag-info">Studio Operations</span>
          <h1 style={{ margin: "0.25rem 0 0", fontSize: "1.55rem" }}>Admin Telemetry & Queue Monitor</h1>
        </div>
        <span className="tag mono">STORAGE: {data.storage_used_mb} MB</span>
      </div>

      <div className="kpi-grid">
        <div className="card kpi-card">
          <span className="muted">Studio Users</span>
          <strong>{data.total_users}</strong>
        </div>
        <div className="card kpi-card">
          <span className="muted">Projects</span>
          <strong>{data.total_projects}</strong>
        </div>
        <div className="card kpi-card">
          <span className="muted">Uploaded Clips</span>
          <strong>{data.total_assets}</strong>
        </div>
        <div className="card kpi-card">
          <span className="muted">Analyzed Shots</span>
          <strong>{data.total_shots}</strong>
        </div>
        <div className="card kpi-card">
          <span className="muted">Avg Pipeline Time</span>
          <strong>{data.avg_processing_time_sec}s</strong>
        </div>
      </div>

      <div className="dashboard-grid">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Template Popularity</h2>
          {data.most_used_templates.length === 0 ? (
            <p className="muted">No projects yet.</p>
          ) : (
            <div className="project-list">
              {data.most_used_templates.map((t) => (
                <div key={t.template} className="project-card-row" style={{ flexDirection: "column", alignItems: "stretch" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <strong>{t.template}</strong>
                    <span className="tag tag-accent">{t.count} projects</span>
                  </div>
                  <div className="bar-track">
                    <div
                      className="bar-fill"
                      style={{ width: `${Math.round((Number(t.count) / maxTplCount) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Recent Analysis Job Queue</h2>
          {data.recent_jobs.length === 0 ? (
            <p className="muted">No analysis jobs recorded yet.</p>
          ) : (
            <div className="project-list">
              {data.recent_jobs.map((j) => (
                <div key={j.id} className="project-card-row">
                  <div>
                    <strong>{j.current_stage}</strong>
                    <div className="muted mono" style={{ fontSize: "0.78rem" }}>
                      Project {j.project_id.slice(0, 8)} · {j.progress}%
                    </div>
                  </div>
                  <span className={`tag ${j.status === "completed" ? "tag-success" : "tag-warn"}`}>
                    {j.status.toUpperCase()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
