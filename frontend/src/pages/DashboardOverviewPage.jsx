import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Clapperboard,
  Film,
  FolderKanban,
  Mic,
  Sparkles,
  Wand2,
} from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../services/api";

export function DashboardOverviewPage({
  searchQuery = "",
  onNavigate,
  onOpenProject,
  onOpenMultiVideoSession,
}) {
  const [projects, setProjects] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.listProjects(), api.listMultiVideoSessions()])
      .then(([p, s]) => {
        setProjects(p || []);
        setSessions(s || []);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const totalProjects = projects.length + sessions.length;
  const videosUploaded =
    projects.reduce((acc, p) => acc + (p.assets_count || 0), 0) +
    sessions.reduce((acc, s) => acc + (s.clips?.length || 0), 0);
  const storiesGenerated =
    projects.filter((p) => p.status === "ready").length +
    sessions.filter((s) => Boolean(s.combined_story)).length;
  const narrationsGenerated =
    projects.filter((p) => p.status === "ready").length +
    sessions.filter((s) => Boolean(s.narration_audio_url)).length;

  const q = searchQuery.trim().toLowerCase();
  const recentCombined = [
    ...sessions.map((s) => ({
      id: s.id,
      kind: "multi",
      title: s.title,
      status: s.status,
      meta: `${s.clips?.length || 0} videos · ${s.language ? s.language.toUpperCase() : "Draft"}`,
      updatedAt: s.updated_at || s.created_at,
    })),
    ...projects.map((p) => ({
      id: p.id,
      kind: "single",
      title: p.title,
      status: p.status,
      meta: `${p.assets_count} clips · ${p.shots_count} shots`,
      updatedAt: p.updated_at || p.created_at,
    })),
  ]
    .filter((item) => !q || item.title.toLowerCase().includes(q))
    .sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt))
    .slice(0, 6);

  const activities = [
    ...sessions.slice(0, 4).map((s) => ({
      title: s.title,
      detail: s.current_stage || `Multi-video status: ${s.status}`,
      time: new Date(s.updated_at || s.created_at).toLocaleString(),
      kind: "multi",
    })),
    ...projects.slice(0, 3).map((p) => ({
      title: p.title,
      detail: `Single-project NLE (${p.template}) — ${p.status}`,
      time: new Date(p.updated_at || p.created_at).toLocaleString(),
      kind: "single",
    })),
  ].slice(0, 5);

  return (
    <div className="workspace-stack">
      {/* Hero Banner */}
      <section className="card card-elevated hero-banner">
        <div>
          <span className="tag tag-info">
            <Sparkles size={12} /> AI Filmmaker SaaS Workspace
          </span>
          <h1 style={{ margin: "0.45rem 0 0.25rem", fontSize: "1.85rem" }}>
            Direct Multi-Video Stories with <span className="gradient-text">Cinematic AI</span>
          </h1>
          <p className="muted" style={{ margin: 0, maxWidth: "620px" }}>
            Analyze raw clips with BLIP Vision & Whisper ASR, weave connected storylines, and narrate in Tamil,
            English, or Tanglish.
          </p>
        </div>

        <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-primary" onClick={() => onNavigate("multi-video")}>
            <Wand2 size={16} /> New Multi-Video Story
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => onNavigate("projects")}>
            <Clapperboard size={16} /> Single-Clip NLE Studio
          </button>
        </div>
      </section>

      {/* 4 KPI Overview Cards */}
      <div className="kpi-grid">
        {loading ? (
          Array.from({ length: 4 }).map((_, i) => <div key={i} className="card skeleton-card" />)
        ) : (
          [
            { label: "Total Projects", val: totalProjects, icon: FolderKanban, accent: "var(--accent)" },
            { label: "Videos Uploaded", val: videosUploaded, icon: Film, accent: "var(--accent-2)" },
            { label: "Stories Generated", val: storiesGenerated, icon: BookOpen, accent: "var(--success)" },
            { label: "Narrations Generated", val: narrationsGenerated, icon: Mic, accent: "var(--warn)" },
          ].map((kpi) => {
            const Icon = kpi.icon;
            return (
              <motion.div
                key={kpi.label}
                whileHover={{ y: -3 }}
                className="card card-elevated kpi-card"
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span className="muted" style={{ fontSize: "0.84rem" }}>{kpi.label}</span>
                  <span className="section-icon" style={{ color: kpi.accent }}>
                    <Icon size={16} />
                  </span>
                </div>
                <strong>{kpi.val}</strong>
              </motion.div>
            );
          })
        )}
      </div>

      {/* Quick Action Cards */}
      <div className="quick-actions-grid">
        {[
          {
            title: "Multi-Video Story Generator",
            desc: "Upload 3–10+ videos, connect scenes, and craft one continuous narrative.",
            icon: Wand2,
            action: () => onNavigate("multi-video"),
          },
          {
            title: "Multilingual AI Voice Studio",
            desc: "Narrate stories in தமிழ் – Tamil, English, or Tanglish with Male/Female voices.",
            icon: Mic,
            action: () => onNavigate("narration"),
          },
          {
            title: "Video Asset Library",
            desc: "Browse thumbnails, durations, and resolutions of all uploaded clips.",
            icon: Film,
            action: () => onNavigate("library"),
          },
          {
            title: "Generated Story Gallery",
            desc: "Search, filter, replay, and download your finished AI stories & voiceovers.",
            icon: BookOpen,
            action: () => onNavigate("stories"),
          },
        ].map((qa) => {
          const Icon = qa.icon;
          return (
            <motion.button
              key={qa.title}
              type="button"
              whileHover={{ y: -3 }}
              whileTap={{ scale: 0.99 }}
              className="card quick-action-card"
              onClick={qa.action}
            >
              <div className="section-icon">
                <Icon size={17} />
              </div>
              <strong style={{ fontSize: "0.98rem" }}>{qa.title}</strong>
              <span className="muted" style={{ fontSize: "0.8rem", lineHeight: 1.4 }}>{qa.desc}</span>
              <span className="quick-link">
                Open <ArrowRight size={13} />
              </span>
            </motion.button>
          );
        })}
      </div>

      {/* Recent Projects & Activity */}
      <div className="dashboard-grid">
        <section className="card">
          <div className="section-header" style={{ marginBottom: "0.9rem" }}>
            <h2 style={{ margin: 0, fontSize: "1.12rem" }}>Recent Projects</h2>
            <button type="button" className="link-btn" onClick={() => onNavigate("stories")}>
              View All
            </button>
          </div>
          {loading ? (
            <div className="skeleton-card" style={{ height: "140px" }} />
          ) : recentCombined.length === 0 ? (
            <p className="muted">No projects yet. Launch Multi-Video Story Generator to begin.</p>
          ) : (
            <div className="project-list">
              {recentCombined.map((item) => (
                <div key={`${item.kind}-${item.id}`} className="project-card-row">
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <span className={`status-dot ${item.status === "ready" ? "ready" : ""}`} />
                      <strong>{item.title}</strong>
                      <span className="tag">{item.kind === "multi" ? "Multi-Video" : "Single NLE"}</span>
                    </div>
                    <div className="muted mono" style={{ fontSize: "0.76rem", marginTop: "0.2rem" }}>
                      {item.meta}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() =>
                      item.kind === "multi" ? onOpenMultiVideoSession(item.id) : onOpenProject(item.id)
                    }
                  >
                    Open
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="card">
          <div className="section-header" style={{ marginBottom: "0.9rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <Activity size={17} style={{ color: "var(--accent-2)" }} />
              <h2 style={{ margin: 0, fontSize: "1.12rem" }}>Recent Activity</h2>
            </div>
          </div>
          {activities.length === 0 ? (
            <p className="muted">Upload videos or analyze clips to see live activity.</p>
          ) : (
            <div className="project-list">
              {activities.map((act, idx) => (
                <div key={idx} className="detail-block">
                  <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                    <strong style={{ fontSize: "0.86rem" }}>{act.title}</strong>
                    <span className="tag">{act.kind === "multi" ? "Multi" : "NLE"}</span>
                  </div>
                  <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.2rem" }}>
                    {act.detail}
                  </div>
                  <div className="muted mono" style={{ fontSize: "0.68rem", marginTop: "0.25rem" }}>
                    {act.time}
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
