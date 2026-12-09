import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";

export function useProjectWorkspace(projectId) {
  const [project, setProject] = useState(null);
  const [activeVersionId, setActiveVersionId] = useState(null);
  const [editedItems, setEditedItems] = useState([]);
  const [liveScore, setLiveScore] = useState({ overall: 0, breakdown: {} });
  const [job, setJob] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyMessage, setBusyMessage] = useState("");
  const [error, setError] = useState("");

  const loadProject = useCallback(async () => {
    if (!projectId) return;
    try {
      const data = await api.getProject(projectId);
      setProject(data);
      setJob(data.latest_job || null);

      if (data.timeline_versions?.length) {
        const chosen =
          data.timeline_versions.find((v) => v.id === activeVersionId) || data.timeline_versions[0];
        setActiveVersionId(chosen.id);
        setEditedItems(chosen.items);
        setLiveScore({ overall: chosen.overall_score, breakdown: chosen.score_breakdown });
      } else {
        setActiveVersionId(null);
        setEditedItems([]);
        setLiveScore({ overall: 0, breakdown: {} });
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [projectId, activeVersionId]);

  useEffect(() => {
    setLoading(true);
    loadProject();
  }, [projectId]);

  // Poll running background analysis job
  useEffect(() => {
    if (!job || (job.status !== "queued" && job.status !== "running")) return;
    const timer = setInterval(async () => {
      try {
        const latest = await api.getJobStatus(projectId, job.id);
        setJob(latest);
        if (latest.status === "completed" || latest.status === "failed") {
          clearInterval(timer);
          if (latest.status === "failed") {
            setError(latest.error_message || "Analysis pipeline failed");
          }
          await loadProject();
        }
      } catch (err) {
        clearInterval(timer);
        setError(err.message);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [job, projectId, loadProject]);

  async function uploadFiles(files) {
    setError("");
    setBusyMessage("Uploading media clips...");
    try {
      await api.uploadClips(projectId, files);
      await loadProject();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyMessage("");
    }
  }

  async function triggerAnalysis() {
    setError("");
    try {
      const createdJob = await api.startAnalysis(projectId);
      setJob(createdJob);
    } catch (err) {
      setError(err.message);
    }
  }

  function selectVersion(versionId) {
    const found = project?.timeline_versions?.find((v) => v.id === versionId);
    if (!found) return;
    setActiveVersionId(found.id);
    setEditedItems(found.items);
    setLiveScore({ overall: found.overall_score, breakdown: found.score_breakdown });
  }

  async function updateAndRescore(nextItems, saveVersion = false, label = "Creator Custom Cut") {
    setEditedItems(nextItems);
    try {
      const res = await api.rescoreTimeline(projectId, {
        label,
        template: project?.template,
        items: nextItems,
        save_version: saveVersion,
      });
      setEditedItems(res.items);
      setLiveScore({ overall: res.overall_score, breakdown: res.score_breakdown });
      if (saveVersion && res.saved_version) {
        setActiveVersionId(res.saved_version.id);
        await loadProject();
      }
    } catch (err) {
      setError(err.message);
    }
  }

  async function changeTemplate(templateKey) {
    setError("");
    setBusyMessage("Generating narrative sequences...");
    try {
      const created = await api.regenerateSequences(projectId, templateKey);
      if (created?.length) {
        setActiveVersionId(created[0].id);
      }
      await loadProject();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyMessage("");
    }
  }

  async function renderProxy(visualStyle = "natural") {
    setError("");
    setBusyMessage("Rendering low-resolution proxy preview...");
    try {
      const res = await api.renderProxy(projectId, activeVersionId, visualStyle);
      await loadProject();
      return res.proxy_video_url;
    } catch (err) {
      setError(err.message);
      return "";
    } finally {
      setBusyMessage("");
    }
  }

  async function generateNarration(tone, customLines = null) {
    setError("");
    setBusyMessage("Generating story narration & voiceover audio...");
    try {
      const updated = await api.narrateStory(projectId, {
        version_id: activeVersionId,
        tone,
        custom_lines: customLines,
        synthesize_audio: true,
      });
      setEditedItems(updated.items);
      await loadProject();
      return updated;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setBusyMessage("");
    }
  }

  return {
    project,
    activeVersionId,
    editedItems,
    liveScore,
    job,
    loading,
    busyMessage,
    error,
    setError,
    uploadFiles,
    triggerAnalysis,
    selectVersion,
    updateAndRescore,
    changeTemplate,
    renderProxy,
    generateNarration,
    reload: loadProject,
  };
}
