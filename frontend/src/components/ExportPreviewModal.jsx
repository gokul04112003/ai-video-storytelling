import { useEffect, useState } from "react";
import { getStoredToken } from "../services/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export function ExportPreviewModal({ project, versionId, kind, onClose }) {
  const [content, setContent] = useState("");
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!kind || !project) return;
    setLoading(true);
    setCopied(false);
    const token = getStoredToken();
    const q = versionId ? `?version_id=${versionId}` : "";
    fetch(`${API_BASE}/projects/${project.id}/export/${kind}${q}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
      .then((res) => res.text())
      .then((txt) => setContent(txt))
      .catch(() => setContent("Failed to load export preview."))
      .finally(() => setLoading(false));
  }, [kind, project, versionId]);

  if (!kind) return null;

  const titles = {
    edl: "CMX 3600 Edit Decision List (.edl)",
    xml: "Premiere / Final Cut Pro XML (.xml)",
    srt: "Synchronized Subtitles (.srt)",
    script: "Full Story Narration Script (.txt)",
  };

  function handleCopy() {
    navigator.clipboard?.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  function handleDownload() {
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${project.title}.${kind === "script" ? "txt" : kind}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true">
      <div className="modal-panel card card-elevated" onClick={(e) => e.stopPropagation()}>
        <div className="section-header" style={{ marginBottom: "0.85rem" }}>
          <div>
            <span className="tag tag-info">NLE EXPORT INSPECTOR</span>
            <h2 style={{ margin: "0.3rem 0 0", fontSize: "1.25rem" }}>{titles[kind] || kind.toUpperCase()}</h2>
          </div>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleCopy} disabled={loading}>
              {copied ? "Copied!" : "Copy Code"}
            </button>
            <button type="button" className="btn btn-primary btn-sm" onClick={handleDownload} disabled={loading}>
              Download File
            </button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
              ✕
            </button>
          </div>
        </div>

        <pre className="export-code-pre mono">
          {loading ? "Generating export preview..." : content}
        </pre>
      </div>
    </div>
  );
}
