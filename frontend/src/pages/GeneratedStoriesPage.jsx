import { BookOpen, Mic, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useToast } from "../components/ToastProvider";
import { api } from "../services/api";

export function GeneratedStoriesPage({ searchQuery = "", onOpenMultiVideoSession, onCreateNewStory }) {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [langFilter, setLangFilter] = useState("all");
  const [sortBy, setSortBy] = useState("newest");
  const { addToast } = useToast();

  function loadSessions() {
    setLoading(true);
    api
      .listMultiVideoSessions()
      .then((list) => setSessions(list || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadSessions();
  }, []);

  async function handleDelete(id, title) {
    try {
      await api.deleteMultiVideoSession(id);
      setSessions((prev) => prev.filter((s) => s.id !== id));
      addToast(`Deleted "${title}"`, "info");
    } catch (err) {
      addToast(err.message, "error");
    }
  }

  const q = searchQuery.trim().toLowerCase();
  const filtered = sessions
    .filter((s) => !q || s.title.toLowerCase().includes(q))
    .filter((s) => langFilter === "all" || (s.language || "none") === langFilter)
    .sort((a, b) => {
      if (sortBy === "videos") return (b.clips?.length || 0) - (a.clips?.length || 0);
      if (sortBy === "title") return a.title.localeCompare(b.title);
      return new Date(b.created_at) - new Date(a.created_at);
    });

  return (
    <div className="workspace-stack">
      <section className="card card-elevated hero-banner" style={{ marginBottom: 0 }}>
        <div>
          <span className="tag tag-info"><BookOpen size={12} /> Story Archive</span>
          <h1 style={{ margin: "0.3rem 0 0.15rem", fontSize: "1.55rem" }}>Generated Story Library</h1>
          <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
            Search, filter by narration language, and reopen or manage your multi-video story projects.
          </p>
        </div>

        <div className="save-group">
          <select aria-label="Filter by language" value={langFilter} onChange={(e) => setLangFilter(e.target.value)}>
            <option value="all">All Languages</option>
            <option value="tamil">தமிழ் – Tamil</option>
            <option value="english">English</option>
            <option value="tanglish">Tanglish</option>
          </select>

          <select aria-label="Sort stories" value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="newest">Sort: Newest</option>
            <option value="videos">Sort: Most Videos</option>
            <option value="title">Sort: Title A–Z</option>
          </select>
        </div>
      </section>

      {loading ? (
        <div className="mv-clips-grid">
          {Array.from({ length: 3 }).map((_, i) => <div key={i} className="card skeleton-card" style={{ height: "230px" }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div className="card empty-cinema-state">
          <BookOpen size={36} style={{ color: "var(--accent-2)" }} />
          <h3>No Matching Stories</h3>
          <p className="muted">Create a new Multi-Video Story to see your generated stories and narrations here.</p>
          <button type="button" className="btn btn-primary" onClick={onCreateNewStory}>
            Create New Story
          </button>
        </div>
      ) : (
        <div className="mv-clips-grid">
          {filtered.map((s) => {
            const thumb = s.clips?.[0]?.thumbnail_url || "";
            const hasNarration = Boolean(s.narration_audio_url);
            return (
              <article key={s.id} className="mv-clip-card" style={{ cursor: "default" }}>
                <div className="mv-clip-media">
                  {thumb ? (
                    <img src={thumb} alt={s.title} className="mv-clip-thumb" />
                  ) : (
                    <div className="empty-thumb-box">
                      <BookOpen size={28} className="muted" />
                    </div>
                  )}
                  <span className="shot-badge-tl">{s.clips?.length || 0} VIDEOS</span>
                  {s.language && <span className="shot-badge-tr">{s.language.toUpperCase()}</span>}
                </div>

                <div className="mv-clip-body">
                  <strong style={{ fontSize: "1rem" }}>{s.title}</strong>
                  <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                    <span className={`tag ${hasNarration ? "tag-success" : "tag-warn"}`}>
                      <Mic size={11} /> {hasNarration ? "Voice Ready" : s.status.toUpperCase()}
                    </span>
                    <span className="tag mono">
                      {new Date(s.created_at).toLocaleDateString()}
                    </span>
                  </div>

                  <div className="mv-clip-actions" style={{ marginTop: "0.45rem" }}>
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => onOpenMultiVideoSession(s.id)}
                    >
                      Open Project
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => handleDelete(s.id, s.title)}
                      title="Delete project"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
