import { useEffect, useState } from "react";
import { BatchUploader } from "../components/BatchUploader";
import { ExportPreviewModal } from "../components/ExportPreviewModal";
import { ShotDetailModal } from "../components/ShotDetailModal";
import { ShotInspector } from "../components/ShotInspector";
import { StoryboardView } from "../components/StoryboardView";
import { StoryNarratorPanel } from "../components/StoryNarratorPanel";
import { TimelineEditor } from "../components/TimelineEditor";
import { useProjectWorkspace } from "../hooks/useProjectWorkspace";
import { api } from "../services/api";

const WORKSPACE_TABS = [
  { key: "all", label: "Full Studio" },
  { key: "timeline", label: "NLE Timeline & Arc" },
  { key: "storyboard", label: "Storyboard Sheet" },
  { key: "narrator", label: "Voiceover Booth" },
  { key: "shots", label: "Shot Telemetry" },
];

export function WorkspacePage({ projectId, onBack }) {
  const [templates, setTemplates] = useState([]);
  const [visualStyles, setVisualStyles] = useState([]);
  const [activeTab, setActiveTab] = useState("all");
  const [inspectedShot, setInspectedShot] = useState(null);
  const [previewExportKind, setPreviewExportKind] = useState("");

  const {
    project,
    activeVersionId,
    editedItems,
    liveScore,
    job,
    loading,
    busyMessage,
    error,
    uploadFiles,
    triggerAnalysis,
    selectVersion,
    updateAndRescore,
    changeTemplate,
    renderProxy,
    generateNarration,
  } = useProjectWorkspace(projectId);

  useEffect(() => {
    api.listTemplates().then(setTemplates).catch(() => {});
    api.listStyles().then(setVisualStyles).catch(() => {});
  }, []);

  if (loading) {
    return <div className="card">Loading studio workspace...</div>;
  }

  if (!project) {
    return (
      <div className="card">
        <p className="alert-error">{error || "Project not found"}</p>
        <button type="button" className="btn btn-ghost" onClick={onBack}>
          Back to Projects
        </button>
      </div>
    );
  }

  const isAnalyzing = job && (job.status === "queued" || job.status === "running");
  const activeVersion = (project.timeline_versions || []).find((v) => v.id === activeVersionId) || null;
  const assetsById = Object.fromEntries((project.assets || []).map((a) => [a.id, a]));

  const hasAssets = (project.assets || []).length > 0;
  const hasShots = (project.shots || []).length > 0;
  const hasTimeline = (project.timeline_versions || []).length > 0;
  const hasNarration = Boolean(activeVersion?.narration_script);

  return (
    <div className="workspace-stack">
      <div className="workspace-banner card card-elevated">
        <div>
          <button type="button" className="link-btn" onClick={onBack}>
            ← Back to Command Center
          </button>
          <h1 style={{ margin: "0.3rem 0 0.15rem", fontSize: "1.55rem" }}>{project.title}</h1>
          {project.description && (
            <p className="muted" style={{ margin: 0, fontSize: "0.9rem" }}>{project.description}</p>
          )}
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
          <span className={`tag ${project.status === "ready" ? "tag-success" : "tag-info"}`}>
            {project.status.toUpperCase()}
          </span>
          <span className="tag tag-accent">{project.template}</span>
          {project.processing_time_sec > 0 && (
            <span className="tag mono">Analyzed in {project.processing_time_sec}s</span>
          )}
        </div>
      </div>

      {/* 4-Stage Pipeline Stepper */}
      <div className="pipeline-stepper" aria-label="Studio Workflow Progress">
        <div className={`step-pill ${hasAssets ? "done" : ""}`}>
          <span className="step-num">1</span>
          <span>Ingest Raw Media</span>
        </div>
        <div className={`step-pill ${hasShots ? "done" : ""}`}>
          <span className="step-num">2</span>
          <span>BLIP Vision & Whisper</span>
        </div>
        <div className={`step-pill ${hasTimeline ? "done" : ""}`}>
          <span className="step-num">3</span>
          <span>Timeline & Scoring</span>
        </div>
        <div className={`step-pill ${hasNarration ? "done" : ""}`}>
          <span className="step-num">4</span>
          <span>Narrate & NLE Export</span>
        </div>
      </div>

      {/* Workspace View Mode Tabs */}
      {hasShots && (
        <div className="workspace-tabs-bar" role="tablist" aria-label="Workspace Views">
          {WORKSPACE_TABS.map((tab) => (
            <button
              key={tab.key}
              type="button"
              role="tab"
              aria-selected={activeTab === tab.key}
              className={`nav-pill ${activeTab === tab.key ? "active" : ""}`}
              onClick={() => setActiveTab(tab.key)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      )}

      {error && <div className="alert-error">{error}</div>}
      {busyMessage && <div className="alert-info">{busyMessage}</div>}

      {isAnalyzing && (
        <div className="card card-elevated">
          <div className="section-header">
            <strong>AI Pipeline Running: {job.current_stage}</strong>
            <span className="mono">{job.progress}%</span>
          </div>
          <div className="bar-track" style={{ marginTop: "0.65rem" }}>
            <div className="bar-fill" style={{ width: `${job.progress}%` }} />
          </div>
        </div>
      )}

      {(activeTab === "all" || !hasShots) && (
        <BatchUploader
          assets={project.assets || []}
          onUpload={uploadFiles}
          onAnalyze={triggerAnalysis}
          isAnalyzing={Boolean(isAnalyzing)}
          busyMessage={busyMessage}
        />
      )}

      {(activeTab === "all" || activeTab === "timeline") && (
        <TimelineEditor
          project={project}
          templates={templates}
          visualStyles={visualStyles}
          versions={project.timeline_versions || []}
          activeVersionId={activeVersionId}
          editedItems={editedItems}
          liveScore={liveScore}
          onSelectVersion={selectVersion}
          onRescore={updateAndRescore}
          onChangeTemplate={changeTemplate}
          onRenderProxy={renderProxy}
          onInspectShot={setInspectedShot}
          onPreviewExport={setPreviewExportKind}
          busyMessage={busyMessage}
        />
      )}

      {activeTab === "storyboard" && (
        <StoryboardView
          project={project}
          items={editedItems}
          onInspectShot={setInspectedShot}
        />
      )}

      {(activeTab === "all" || activeTab === "narrator") && (
        <StoryNarratorPanel
          project={project}
          activeVersion={activeVersion}
          editedItems={editedItems}
          onGenerateNarration={generateNarration}
          onPreviewExport={setPreviewExportKind}
          busyMessage={busyMessage}
        />
      )}

      {(activeTab === "all" || activeTab === "shots") && (
        <ShotInspector shots={project.shots || []} onInspectShot={setInspectedShot} />
      )}

      <ShotDetailModal
        shot={inspectedShot}
        asset={inspectedShot ? assetsById[inspectedShot.asset_id] : null}
        onClose={() => setInspectedShot(null)}
      />

      <ExportPreviewModal
        project={project}
        versionId={activeVersionId}
        kind={previewExportKind}
        onClose={() => setPreviewExportKind("")}
      />
    </div>
  );
}
