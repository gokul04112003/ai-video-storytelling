import { Palette, Settings, Volume2 } from "lucide-react";
import { useState } from "react";
import { useToast } from "../components/ToastProvider";
import { STUDIO_THEMES } from "../layouts/MainLayout";

export function SettingsPage({ user, theme, onThemeChange }) {
  const [defaultLang, setDefaultLang] = useState(
    () => localStorage.getItem("storystudio_default_lang") || "english"
  );
  const [defaultVoice, setDefaultVoice] = useState(
    () => localStorage.getItem("storystudio_default_voice") || "female"
  );
  const { addToast } = useToast();

  function saveDefaults(lang, voice) {
    setDefaultLang(lang);
    setDefaultVoice(voice);
    localStorage.setItem("storystudio_default_lang", lang);
    localStorage.setItem("storystudio_default_voice", voice);
    addToast("Saved default narration preferences", "success");
  }

  return (
    <div className="workspace-stack">
      <section className="card card-elevated hero-banner" style={{ marginBottom: 0 }}>
        <div>
          <span className="tag tag-info"><Settings size={12} /> Preferences</span>
          <h1 style={{ margin: "0.3rem 0 0.15rem", fontSize: "1.55rem" }}>Studio Settings</h1>
          <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
            Customize appearance, default multilingual narration voice, and workspace profile ({user?.email}).
          </p>
        </div>
      </section>

      <div className="dashboard-grid">
        <section className="card">
          <div className="section-title-group" style={{ marginBottom: "1rem" }}>
            <span className="section-icon"><Palette size={16} /></span>
            <div>
              <h2 style={{ margin: 0, fontSize: "1.12rem" }}>Cinematic Studio Theme</h2>
              <span className="muted" style={{ fontSize: "0.8rem" }}>Switch color palette & ambient lighting</span>
            </div>
          </div>

          <div className="template-cards-grid">
            {STUDIO_THEMES.map((t) => (
              <button
                key={t.key}
                type="button"
                className={`template-card ${theme === t.key ? "selected" : ""}`}
                onClick={() => {
                  onThemeChange(t.key);
                  addToast(`Applied ${t.label} theme`, "info");
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
                  <span className="theme-swatch" style={{ background: t.swatch }} />
                  <strong>{t.label}</strong>
                </div>
              </button>
            ))}
          </div>
        </section>

        <section className="card">
          <div className="section-title-group" style={{ marginBottom: "1rem" }}>
            <span className="section-icon"><Volume2 size={16} /></span>
            <div>
              <h2 style={{ margin: 0, fontSize: "1.12rem" }}>Default AI Voice Settings</h2>
              <span className="muted" style={{ fontSize: "0.8rem" }}>Applied to new Multi-Video sessions</span>
            </div>
          </div>

          <div className="field">
            <label htmlFor="pref-lang">Default Narration Language</label>
            <select
              id="pref-lang"
              value={defaultLang}
              onChange={(e) => saveDefaults(e.target.value, defaultVoice)}
            >
              <option value="tamil">தமிழ் – Tamil</option>
              <option value="english">English</option>
              <option value="tanglish">Tanglish</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="pref-voice">Default Voice Option</label>
            <select
              id="pref-voice"
              value={defaultVoice}
              onChange={(e) => saveDefaults(defaultLang, e.target.value)}
            >
              <option value="female">Female Voice</option>
              <option value="male">Male Voice</option>
            </select>
          </div>

          <div className="detail-block" style={{ marginTop: "1rem" }}>
            <div className="panel-title">Keyboard Shortcuts</div>
            <div className="shortcuts-grid mono">
              <span><kbd>Space</kbd> Play / Pause</span>
              <span><kbd>←</kbd> / <kbd>→</kbd> Step Clips</span>
              <span><kbd>Drag</kbd> Reorder Sequence</span>
              <span><kbd>Esc</kbd> Close Modal</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
