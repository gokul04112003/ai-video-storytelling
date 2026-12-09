const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(/\/$/, "");
const API_ORIGIN = API_BASE.startsWith("http") ? new URL(API_BASE).origin : "";

const MEDIA_URL_KEYS = new Set([
  "stream_url",
  "keyframe_url",
  "video_url",
  "thumbnail_url",
  "narration_audio_url",
  "proxy_video_url",
]);

function normalizeMediaUrls(node) {
  if (!API_ORIGIN || node === null || node === undefined) return node;
  if (Array.isArray(node)) return node.map(normalizeMediaUrls);
  if (typeof node === "object") {
    const out = {};
    for (const [k, v] of Object.entries(node)) {
      if (MEDIA_URL_KEYS.has(k) && typeof v === "string" && v.startsWith("/")) {
        out[k] = `${API_ORIGIN}${v}`;
      } else {
        out[k] = normalizeMediaUrls(v);
      }
    }
    return out;
  }
  return node;
}

export function getStoredToken() {
  return localStorage.getItem("storystudio_token") || "";
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem("storystudio_token", token);
  } else {
    localStorage.removeItem("storystudio_token");
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch {
      const text = await res.text();
      if (text) message = text;
    }
    throw new Error(message);
  }
  if (res.status === 204) return null;
  const data = await res.json();
  return normalizeMediaUrls(data);
}

export const api = {
  // Auth
  register: (payload) => request("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) => request("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => request("/auth/me"),

  // Templates, Visual Styles & Projects
  listTemplates: () => request("/projects/templates"),
  listStyles: () => request("/projects/styles"),
  listProjects: () => request("/projects"),
  createProject: (payload) => request("/projects", { method: "POST", body: JSON.stringify(payload) }),
  getProject: (id) => request(`/projects/${id}`),
  deleteProject: (id) => request(`/projects/${id}`, { method: "DELETE" }),

  // Upload & Analysis
  uploadClips: (projectId, files) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return request(`/projects/${projectId}/upload`, { method: "POST", body: form });
  },
  startAnalysis: (projectId) => request(`/projects/${projectId}/analyze`, { method: "POST" }),
  getJobStatus: (projectId, jobId) => request(`/projects/${projectId}/jobs/${jobId}`),

  // Story Engine, Narration & Timeline
  regenerateSequences: (projectId, template) =>
    request(`/projects/${projectId}/sequences`, {
      method: "POST",
      body: JSON.stringify({ template }),
    }),
  rescoreTimeline: (projectId, payload) =>
    request(`/projects/${projectId}/rescore`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  narrateStory: (projectId, payload) =>
    request(`/projects/${projectId}/narrate`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Proxy & Exports
  renderProxy: (projectId, versionId, visualStyle = "natural") => {
    const params = new URLSearchParams();
    if (versionId) params.set("version_id", versionId);
    if (visualStyle) params.set("visual_style", visualStyle);
    const qs = params.toString();
    return request(`/projects/${projectId}/proxy-render${qs ? `?${qs}` : ""}`, {
      method: "POST",
    });
  },
  downloadExport: async (projectId, kind, versionId, filename) => {
    const token = getStoredToken();
    const q = versionId ? `?version_id=${versionId}` : "";
    const res = await fetch(`${API_BASE}/projects/${projectId}/export/${kind}${q}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error(`Export ${kind.toUpperCase()} failed`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  // Admin
  getAdminAnalytics: () => request("/admin/analytics"),

  // Multi-Video (N-video) Story Generation & Multilingual Narration
  listMultiVideoSessions: () => request("/multi-video/sessions"),
  createMultiVideoSession: (title) =>
    request("/multi-video/sessions", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),
  getMultiVideoSession: (sessionId) => request(`/multi-video/sessions/${sessionId}`),
  deleteMultiVideoSession: (sessionId) =>
    request(`/multi-video/sessions/${sessionId}`, { method: "DELETE" }),
  uploadMultiVideos: (sessionId, files) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return request(`/multi-video/sessions/${sessionId}/videos`, {
      method: "POST",
      body: form,
    });
  },
  reorderMultiVideos: (sessionId, clipIds) =>
    request(`/multi-video/sessions/${sessionId}/reorder`, {
      method: "PUT",
      body: JSON.stringify({ clip_ids: clipIds }),
    }),
  removeMultiVideoClip: (sessionId, clipId) =>
    request(`/multi-video/sessions/${sessionId}/videos/${clipId}`, {
      method: "DELETE",
    }),
  analyzeMultiVideos: (sessionId) =>
    request(`/multi-video/sessions/${sessionId}/analyze`, { method: "POST" }),
  generateMultiVideoStory: (sessionId, payload) =>
    request(`/multi-video/sessions/${sessionId}/generate-story`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  fetchVoicePreviewUrl: async (language, voiceGender) => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/multi-video/voice-preview`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ language, voice_gender: voiceGender }),
    });
    if (!res.ok) throw new Error("Failed to generate voice preview");
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },
};
