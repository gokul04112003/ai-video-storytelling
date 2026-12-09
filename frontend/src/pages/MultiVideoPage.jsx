import { Plus, Wand2 } from "lucide-react";
import { useEffect, useState } from "react";
import { MultiVideoAnalysisView } from "../components/MultiVideoAnalysisView";
import { MultiVideoStoryView } from "../components/MultiVideoStoryView";
import { MultiVideoTimeline } from "../components/MultiVideoTimeline";
import { MultiVideoUploader } from "../components/MultiVideoUploader";
import { useToast } from "../components/ToastProvider";
import { api } from "../services/api";

export function MultiVideoPage({ initialSessionId = null, focusSection = "all" }) {
  const { addToast } = useToast();
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [title, setTitle] = useState("Multi-Video Connected Story");
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [stageTab, setStageTab] = useState(focusSection === "narration" ? "narration" : "all");

  useEffect(() => {
    setStageTab(focusSection === "narration" ? "narration" : "all");
  }, [focusSection]);

  async function initSessions() {
    setLoading(true);
    setError("");
    try {
      const list = await api.listMultiVideoSessions();
      setSessions(list);
      if (initialSessionId) {
        const target = list.find((s) => s.id === initialSessionId);
        if (target) {
          setActiveSession(target);
          return;
        }
      }
      if (list.length > 0) {
        setActiveSession(list[0]);
      } else {
        const created = await api.createMultiVideoSession("Multi-Video Connected Story");
        setSessions([created]);
        setActiveSession(created);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    initSessions();
  }, [initialSessionId]);

  useEffect(() => {
    if (!activeSession || activeSession.status !== "analyzing") return;
    const timer = setInterval(async () => {
      try {
        const latest = await api.getMultiVideoSession(activeSession.id);
        setActiveSession(latest);
        setSessions((prev) => prev.map((s) => (s.id === latest.id ? latest : s)));
        if (latest.status !== "analyzing") {
          clearInterval(timer);
          if (latest.status === "error") {
            setError(latest.error_message || "Analysis failed");
            addToast(latest.error_message || "Analysis failed", "error");
          } else {
            addToast("All videos analyzed successfully!", "success");
          }
        }
      } catch (err) {
        clearInterval(timer);
        setError(err.message);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [activeSession?.id, activeSession?.status, addToast]);

  function syncSession(updated) {
    setActiveSession(updated);
    setSessions((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
  }

  async function handleCreateNew(e) {
    e.preventDefault();
    setError("");
    try {
      const created = await api.createMultiVideoSession(title.trim() || "Multi-Video Story");
      setSessions((prev) => [created, ...prev]);
      setActiveSession(created);
      addToast(`Created session "${created.title}"`, "success");
    } catch (err) {
      setError(err.message);
      addToast(err.message, "error");
    }
  }

  async function handleUploadFiles(files) {
    if (!activeSession) return;
    setError("");
    setUploading(true);
    try {
      const updated = await api.uploadMultiVideos(activeSession.id, files);
      syncSession(updated);
      addToast(`Uploaded ${files.length} video(s)`, "success");
    } catch (err) {
      setError(err.message);
      addToast(err.message, "error");
    } finally {
      setUploading(false);
    }
  }

  async function handleReorderClips(clipIds) {
    if (!activeSession) return;
    setError("");
    try {
      const updated = await api.reorderMultiVideos(activeSession.id, clipIds);
      syncSession(updated);
      addToast("Updated video sequence order", "info");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleRemoveClip(clipId) {
    if (!activeSession) return;
    setError("");
    try {
      const updated = await api.removeMultiVideoClip(activeSession.id, clipId);
      syncSession(updated);
      addToast("Removed video clip", "info");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAnalyzeAll() {
    if (!activeSession) return;
    setError("");
    try {
      const updated = await api.analyzeMultiVideos(activeSession.id);
      syncSession(updated);
      addToast("Started AI analysis for all videos", "info");
    } catch (err) {
      setError(err.message);
      addToast(err.message, "error");
    }
  }

  async function handleGenerateStory(language, voiceGender, useSuggestedOrder = false) {
    if (!activeSession) return;
    setError("");
    setGenerating(true);
    try {
      const updated = await api.generateMultiVideoStory(activeSession.id, {
        language,
        voice_gender: voiceGender,
        use_ai_suggested_order: useSuggestedOrder,
        synthesize_audio: true,
      });
      syncSession(updated);
      addToast(`Generated ${language} story & AI voice narration!`, "success");
    } catch (err) {
      setError(err.message);
      addToast(err.message, "error");
    } finally {
      setGenerating(false);
    }
  }

  if (loading) {
    return (
      <div className="workspace-stack">
        <div className="card skeleton-card" style={{ height: "110px" }} />
        <div className="card skeleton-card" style={{ height: "240px" }} />
      </div>
    );
  }

  const isAnalyzing = activeSession?.status === "analyzing";

  return (
    <div className="workspace-stack">
      <section className="card card-elevated hero-banner" style={{ marginBottom: 0 }}>
        <div>
          <span className="tag tag-info"><Wand2 size={12} /> Multi-Video AI Story Generator</span>
          <h1 style={{ margin: "0.25rem 0 0.2rem", fontSize: "1.6rem" }}>
            {activeSession?.title || "Multi-Video Story"}
          </h1>
          <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
            Upload 3, 5, 10+ videos, edit timeline sequence, inspect AI analysis, and narrate in Tamil, English, or Tanglish.
          </p>
        </div>

        <form onSubmit={handleCreateNew} className="save-group">
          <input
            type="text"
            value={title}
            minLength={2}
            required
            onChange={(e) => setTitle(e.target.value)}
            placeholder="New story title..."
            aria-label="New multi-video story title"
          />
          <button type="submit" className="btn btn-secondary btn-sm">
            <Plus size={14} /> New Story
          </button>
          {sessions.length > 0 && (
            <select
              aria-label="Select multi-video session"
              value={activeSession?.id || ""}
              onChange={(e) => {
                const found = sessions.find((s) => s.id === e.target.value);
                if (found) setActiveSession(found);
              }}
            >
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title} ({s.clips?.length || 0} clips)
                </option>
              ))}
            </select>
          )}
        </form>
      </section>

      <div className="workspace-tabs-bar" role="tablist">
        {[
          ["all", "Full Studio Pipeline"],
          ["upload", "Upload & Timeline"],
          ["analysis", "AI Video Analysis"],
          ["narration", "Story & AI Voice Studio"],
        ].map(([k, lbl]) => (
          <button
            key={k}
            type="button"
            role="tab"
            aria-selected={stageTab === k}
            className={`nav-pill ${stageTab === k ? "active" : ""}`}
            onClick={() => setStageTab(k)}
          >
            {lbl}
          </button>
        ))}
      </div>

      {error && <div className="alert-error">{error}</div>}

      {(stageTab === "all" || stageTab === "upload") && (
        <>
          <MultiVideoUploader
            clips={activeSession?.clips || []}
            uploading={uploading}
            analyzing={isAnalyzing}
            onUploadFiles={handleUploadFiles}
            onReorderClips={handleReorderClips}
            onRemoveClip={handleRemoveClip}
            onAnalyzeAll={handleAnalyzeAll}
          />

          <MultiVideoTimeline
            clips={activeSession?.clips || []}
            onReorderClips={handleReorderClips}
            busy={isAnalyzing || uploading}
          />
        </>
      )}

      {(stageTab === "all" || stageTab === "analysis") && (
        <MultiVideoAnalysisView
          session={activeSession}
          clips={activeSession?.clips || []}
          connection={activeSession?.connection}
          busy={isAnalyzing || generating}
          onConfirmSuggestedOrder={handleReorderClips}
        />
      )}

      {(stageTab === "all" || stageTab === "narration") && (
        <MultiVideoStoryView
          session={activeSession}
          generating={generating}
          onGenerateStory={handleGenerateStory}
        />
      )}
    </div>
  );
}
