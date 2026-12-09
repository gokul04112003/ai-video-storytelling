import { motion } from "framer-motion";
import {
  Check,
  Copy,
  Download,
  Edit3,
  Languages,
  Mic,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  SkipBack,
  SkipForward,
  Volume2,
  Wand2,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import { useToast } from "./ToastProvider";

const LANGUAGE_CARDS = [
  {
    key: "tamil",
    title: "தமிழ் – Tamil",
    subtitle: "Natural Tamil script with authentic Tamil neural voice pronunciation",
    sample: "இயல்பான தமிழ் கதை சொல்லல்",
  },
  {
    key: "english",
    title: "English",
    subtitle: "Clear, expressive cinematic English storytelling & narration",
    sample: "Fluent cinematic English storytelling",
  },
  {
    key: "tanglish",
    title: "Tanglish",
    subtitle: "Tamil words in English letters with natural spoken Tamil accent",
    sample: "Namma story indha scene-la start aagudhu",
  },
];

const VOICES = [
  { key: "female", label: "Female Voice" },
  { key: "male", label: "Male Voice" },
];

const NARRATION_STYLES = [
  { key: "storyteller", label: "Cinematic Storyteller" },
  { key: "documentary", label: "Documentary Host" },
  { key: "conversational", label: "Warm Conversational" },
];

function formatClock(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const mm = String(Math.floor(s / 60)).padStart(2, "0");
  const ss = String(s % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}

export function MultiVideoStoryView({ session, generating, onGenerateStory }) {
  const { addToast } = useToast();
  const [selectedLanguage, setSelectedLanguage] = useState(
    () => session?.language || localStorage.getItem("storystudio_default_lang") || ""
  );
  const [voiceGender, setVoiceGender] = useState(
    () => session?.voice_gender || localStorage.getItem("storystudio_default_voice") || "female"
  );
  const [narrationStyle, setNarrationStyle] = useState("storyteller");
  const [previewingVoice, setPreviewingVoice] = useState(false);

  // Editable Document Story State
  const [isEditing, setIsEditing] = useState(false);
  const [editedTitle, setEditedTitle] = useState("");
  const [editedIntro, setEditedIntro] = useState("");
  const [editedBridge, setEditedBridge] = useState("");
  const [editedMiddle, setEditedMiddle] = useState("");
  const [editedConclusion, setEditedConclusion] = useState("");
  const [editedSceneTexts, setEditedSceneTexts] = useState({});
  const [copied, setCopied] = useState(false);

  // Synchronized playback & audio waveform state
  const [activeSceneIdx, setActiveSceneIdx] = useState(0);
  const [isSyncedPlaying, setIsSyncedPlaying] = useState(false);
  const [audioPlaying, setAudioPlaying] = useState(false);
  const [audioTime, setAudioTime] = useState(0);
  const [audioDuration, setAudioDuration] = useState(0);

  const videoRef = useRef(null);
  const audioRef = useRef(null);
  const previewAudioRef = useRef(null);

  const analyzedReady =
    (session?.clips || []).length > 0 && session.clips.every((c) => Boolean(c.analysis));
  const story = session?.combined_story;
  const scenes = story?.scenes || [];
  const activeScene = scenes[activeSceneIdx] || scenes[0];

  useEffect(() => {
    if (session?.language) setSelectedLanguage(session.language);
    if (session?.voice_gender) setVoiceGender(session.voice_gender);
  }, [session?.language, session?.voice_gender]);

  useEffect(() => {
    if (!story) return;
    setEditedTitle(story.title || session?.title || "");
    setEditedIntro(story.introduction || "");
    setEditedBridge(story.connection_bridge || "");
    setEditedMiddle(story.middle_section || "");
    setEditedConclusion(story.conclusion || "");
    const map = {};
    (story.scenes || []).forEach((s) => {
      map[s.scene_num] = s.narration_text;
    });
    setEditedSceneTexts(map);
  }, [story, session?.title]);

  useEffect(() => {
    const vid = videoRef.current;
    if (!vid || !activeScene?.video_url) return;
    if (vid.getAttribute("data-src") !== activeScene.video_url) {
      vid.setAttribute("data-src", activeScene.video_url);
      vid.src = activeScene.video_url;
    }
    const seek = () => {
      try {
        vid.currentTime = activeScene.start_time || 0;
        if (isSyncedPlaying) vid.play().catch(() => {});
      } catch {
        // ignore before ready
      }
    };
    if (vid.readyState >= 1) seek();
    else vid.onloadedmetadata = seek;
  }, [activeSceneIdx, activeScene?.video_url, activeScene?.start_time, isSyncedPlaying]);

  useEffect(() => {
    if (!isSyncedPlaying || scenes.length === 0) return;
    const durMs = Math.max(2400, (activeScene?.duration_sec || 3) * 1000);
    const timer = setTimeout(() => {
      if (activeSceneIdx + 1 < scenes.length) {
        setActiveSceneIdx((i) => i + 1);
      } else {
        setIsSyncedPlaying(false);
        videoRef.current?.pause();
      }
    }, durMs);
    return () => clearTimeout(timer);
  }, [isSyncedPlaying, activeSceneIdx, scenes.length, activeScene?.duration_sec]);

  async function handlePreviewVoice() {
    if (!selectedLanguage) {
      addToast("Select Tamil, English, or Tanglish first", "error");
      return;
    }
    setPreviewingVoice(true);
    try {
      const url = await api.fetchVoicePreviewUrl(selectedLanguage, voiceGender);
      if (previewAudioRef.current) {
        previewAudioRef.current.src = url;
        previewAudioRef.current.play().catch(() => {});
      }
      addToast(`Playing ${selectedLanguage} (${voiceGender}) voice preview`, "info");
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setPreviewingVoice(false);
    }
  }

  function handleCopyStory() {
    const full = [
      `Title: ${editedTitle}`,
      `\nIntroduction:\n${editedIntro}`,
      `\nStory Transitions & Connection:\n${editedBridge}`,
      editedMiddle ? `\nMain Storyline:\n${editedMiddle}` : "",
      `\nConclusion:\n${editedConclusion}`,
      "\nScene-by-Scene Narration:\n" +
        scenes
          .map(
            (s) =>
              `[Scene ${s.scene_num} · Video #${s.source_video_index} (${s.source_filename})] ${
                editedSceneTexts[s.scene_num] ?? s.narration_text
              }`
          )
          .join("\n"),
    ]
      .filter(Boolean)
      .join("\n");

    navigator.clipboard?.writeText(full);
    setCopied(true);
    addToast("Combined story copied to clipboard", "success");
    setTimeout(() => setCopied(false), 1800);
  }

  function handleAudioPlayResume() {
    audioRef.current?.play().catch(() => {});
  }

  function handleAudioPause() {
    audioRef.current?.pause();
  }

  function handleAudioReplay() {
    if (!audioRef.current) return;
    audioRef.current.currentTime = 0;
    audioRef.current.play().catch(() => {});
    setActiveSceneIdx(0);
    setIsSyncedPlaying(true);
  }

  function handleSyncedPlayPause() {
    if (!scenes.length) return;
    if (isSyncedPlaying) {
      setIsSyncedPlaying(false);
      videoRef.current?.pause();
      audioRef.current?.pause();
    } else {
      setIsSyncedPlaying(true);
      videoRef.current?.play().catch(() => {});
      audioRef.current?.play().catch(() => {});
    }
  }

  if (!analyzedReady) return null;

  const progressPct = audioDuration > 0 ? Math.min(100, (audioTime / audioDuration) * 100) : 0;

  return (
    <div className="workspace-stack">
      {/* Language Selection + AI Narration Studio Controls */}
      <section className="card card-elevated">
        <div className="section-header" style={{ marginBottom: "1rem" }}>
          <div className="section-title-group">
            <span className="section-icon">
              <Languages size={16} />
            </span>
            <div>
              <h2 style={{ margin: 0, fontSize: "1.18rem" }}>
                Language Selection & AI Narration Studio
              </h2>
              <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.84rem" }}>
                Choose தமிழ் – Tamil, English, or Tanglish before generating the combined story and voiceover.
              </p>
            </div>
          </div>
        </div>

        <div className="lang-cards-grid" role="radiogroup" aria-label="Narration Language">
          {LANGUAGE_CARDS.map((lang) => {
            const isSelected = selectedLanguage === lang.key;
            return (
              <motion.button
                key={lang.key}
                type="button"
                role="radio"
                aria-checked={isSelected}
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.99 }}
                className={`lang-card ${isSelected ? "selected" : ""}`}
                onClick={() => setSelectedLanguage(lang.key)}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong style={{ fontSize: "1.06rem" }}>{lang.title}</strong>
                  {isSelected && <span className="tag tag-success">ACTIVE</span>}
                </div>
                <span className="muted" style={{ fontSize: "0.8rem" }}>{lang.subtitle}</span>
                <span className="lang-sample">&ldquo;{lang.sample}&rdquo;</span>
              </motion.button>
            );
          })}
        </div>

        <div className="voice-config-bar">
          <div className="save-group">
            <div style={{ display: "flex", gap: "0.4rem" }} role="group" aria-label="Voice Gender">
              {VOICES.map((v) => (
                <button
                  key={v.key}
                  type="button"
                  className={`nav-pill ${voiceGender === v.key ? "active" : ""}`}
                  onClick={() => setVoiceGender(v.key)}
                >
                  <Mic size={13} style={{ marginRight: "0.25rem" }} />
                  {v.label}
                </button>
              ))}
            </div>

            <select
              aria-label="Narration style"
              value={narrationStyle}
              onChange={(e) => setNarrationStyle(e.target.value)}
            >
              {NARRATION_STYLES.map((st) => (
                <option key={st.key} value={st.key}>
                  Style: {st.label}
                </option>
              ))}
            </select>

            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={!selectedLanguage || previewingVoice}
              onClick={handlePreviewVoice}
            >
              <Volume2 size={14} />
              {previewingVoice ? "Synthesizing..." : "Preview Voice"}
            </button>
            <audio ref={previewAudioRef} hidden />
          </div>

          <button
            type="button"
            className="btn btn-primary"
            disabled={!selectedLanguage || generating}
            onClick={() => onGenerateStory(selectedLanguage, voiceGender)}
          >
            <Wand2 size={15} />
            {generating
              ? "Generating Combined Story & Voice..."
              : !selectedLanguage
                ? "Select Language Above First"
                : `Generate Combined Story (${selectedLanguage.toUpperCase()})`}
          </button>
        </div>
      </section>

      {/* Generated Story Document Editor + Cinematic Audio Player */}
      {story && (
        <>
          {session.narration_audio_url && (
            <section className="card card-elevated custom-audio-player">
              <audio
                ref={audioRef}
                key={session.narration_audio_url}
                src={session.narration_audio_url}
                onPlay={() => setAudioPlaying(true)}
                onPause={() => setAudioPlaying(false)}
                onEnded={() => setAudioPlaying(false)}
                onTimeUpdate={(e) => setAudioTime(e.currentTarget.currentTime)}
                onLoadedMetadata={(e) => setAudioDuration(e.currentTarget.duration)}
              />

              <div className="section-header" style={{ marginBottom: "0.75rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.7rem", flexWrap: "wrap" }}>
                  <span className="tag tag-info">
                    {story.language.toUpperCase()} · {story.voice_gender.toUpperCase()} VOICE
                  </span>
                  <strong>AI Voice Narration Player</strong>
                </div>

                <span className="mono" style={{ fontSize: "0.85rem" }}>
                  {formatClock(audioTime)} / {formatClock(audioDuration)}
                </span>
              </div>

              {/* Animated Equalizer Waveform Bars */}
              <div className={`cinema-eq-strip ${audioPlaying ? "playing" : ""}`} aria-hidden="true">
                {Array.from({ length: 42 }).map((_, i) => (
                  <span
                    key={i}
                    className="eq-bar"
                    style={{
                      height: `${24 + Math.round(((Math.sin(i * 0.7) + 1) * 0.5) * 70)}%`,
                      animationDelay: `${(i % 9) * 0.09}s`,
                    }}
                  />
                ))}
              </div>

              <input
                type="range"
                min={0}
                max={audioDuration || 100}
                step={0.1}
                value={audioTime}
                aria-label="Narration playback progress"
                onChange={(e) => {
                  const val = Number(e.target.value);
                  setAudioTime(val);
                  if (audioRef.current) audioRef.current.currentTime = val;
                }}
                className="audio-scrubber"
                style={{
                  marginTop: "0.75rem",
                  background: `linear-gradient(90deg, var(--accent) ${progressPct}%, var(--surface-2) ${progressPct}%)`,
                }}
              />

              <div className="preview-controls" style={{ marginTop: "0.8rem" }}>
                <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
                  {!audioPlaying ? (
                    <button type="button" className="btn btn-primary btn-sm" onClick={handleAudioPlayResume}>
                      <Play size={14} /> {audioTime > 0.2 ? "Resume" : "Play"}
                    </button>
                  ) : (
                    <button type="button" className="btn btn-secondary btn-sm" onClick={handleAudioPause}>
                      <Pause size={14} /> Pause
                    </button>
                  )}
                  <button type="button" className="btn btn-ghost btn-sm" onClick={handleAudioReplay}>
                    <RotateCcw size={14} /> Replay
                  </button>
                </div>

                <a
                  href={session.narration_audio_url}
                  download={`${editedTitle || story.title}_${story.language}_${story.voice_gender}`}
                  className="btn btn-secondary btn-sm"
                >
                  <Download size={14} /> Download Audio
                </a>
              </div>
            </section>
          )}

          <div className="mv-story-grid">
            {/* Synchronized Video Story Monitor */}
            <section className="card card-elevated" style={{ padding: "1rem" }}>
              <div className="preview-monitor-bar">
                <span>
                  STORY MONITOR · {activeScene ? `VIDEO #${activeScene.source_video_index}` : ""}
                </span>
                {activeScene && (
                  <span className="mono">
                    SCENE {activeScene.scene_num}/{scenes.length} · {activeScene.transition_in.toUpperCase()}
                  </span>
                )}
              </div>

              <div className="preview-stage">
                {activeScene?.video_url ? (
                  <video
                    ref={videoRef}
                    muted
                    playsInline
                    controls
                    className="preview-img"
                    poster={activeScene.keyframe_url || undefined}
                  />
                ) : activeScene?.keyframe_url ? (
                  <img src={activeScene.keyframe_url} alt={activeScene.visual_summary} className="preview-img" />
                ) : null}

                {activeScene && (
                  <div className="preview-overlay">
                    <span className="tag tag-accent" style={{ alignSelf: "flex-start" }}>
                      Video #{activeScene.source_video_index}: {activeScene.source_filename} ({activeScene.start_time}s–
                      {activeScene.end_time}s)
                    </span>
                    <span style={{ fontWeight: 500 }}>
                      {editedSceneTexts[activeScene.scene_num] ?? activeScene.narration_text}
                    </span>
                  </div>
                )}
              </div>

              <div className="preview-controls">
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={handleSyncedPlayPause}
                  disabled={!scenes.length}
                >
                  {isSyncedPlaying ? <Pause size={14} /> : <Play size={14} />}
                  <span>{isSyncedPlaying ? "Pause Synced Story" : "Play Synced Videos + Voice"}</span>
                </button>
                <div style={{ display: "flex", gap: "0.4rem" }}>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    disabled={activeSceneIdx === 0}
                    onClick={() => setActiveSceneIdx((i) => Math.max(0, i - 1))}
                  >
                    <SkipBack size={13} /> Prev
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    disabled={activeSceneIdx >= scenes.length - 1}
                    onClick={() => setActiveSceneIdx((i) => Math.min(scenes.length - 1, i + 1))}
                  >
                    Next <SkipForward size={13} />
                  </button>
                </div>
              </div>
            </section>

            {/* Cinematic Document-Style Story Editor */}
            <section className="card card-elevated story-doc-editor">
              <div className="section-header" style={{ marginBottom: "0.85rem" }}>
                <div>
                  <span className="tag tag-accent">{story.language.toUpperCase()} STORY DOCUMENT</span>
                </div>
                <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className={`btn btn-sm ${isEditing ? "btn-primary" : "btn-secondary"}`}
                    onClick={() => setIsEditing((e) => !e)}
                  >
                    <Edit3 size={13} /> {isEditing ? "Done Editing" : "Edit Story"}
                  </button>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={handleCopyStory}>
                    {copied ? <Check size={13} /> : <Copy size={13} />}
                    {copied ? "Copied" : "Copy Story"}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    disabled={generating}
                    onClick={() => onGenerateStory(selectedLanguage || story.language, voiceGender)}
                  >
                    <RefreshCw size={13} /> Regenerate
                  </button>
                </div>
              </div>

              {isEditing ? (
                <div className="doc-edit-stack">
                  <div className="field">
                    <label>Story Title</label>
                    <input value={editedTitle} onChange={(e) => setEditedTitle(e.target.value)} />
                  </div>
                  <div className="field">
                    <label>Introduction</label>
                    <textarea rows={2} value={editedIntro} onChange={(e) => setEditedIntro(e.target.value)} />
                  </div>
                  <div className="field">
                    <label>Story Connection & Transitions</label>
                    <textarea rows={2} value={editedBridge} onChange={(e) => setEditedBridge(e.target.value)} />
                  </div>
                  <div className="field">
                    <label>Main Storyline</label>
                    <textarea rows={3} value={editedMiddle} onChange={(e) => setEditedMiddle(e.target.value)} />
                  </div>
                  <div className="field">
                    <label>Conclusion</label>
                    <textarea rows={2} value={editedConclusion} onChange={(e) => setEditedConclusion(e.target.value)} />
                  </div>
                </div>
              ) : (
                <article className="story-doc-read">
                  <h2 style={{ margin: "0 0 0.75rem", fontSize: "1.35rem" }}>{editedTitle}</h2>
                  <div className="doc-section">
                    <span className="doc-kicker">INTRODUCTION</span>
                    <p>{editedIntro}</p>
                  </div>
                  <div className="doc-section">
                    <span className="doc-kicker">TRANSITIONS & CONNECTION</span>
                    <p>{editedBridge}</p>
                  </div>
                  {editedMiddle && (
                    <div className="doc-section">
                      <span className="doc-kicker">MAIN STORYLINE</span>
                      <p>{editedMiddle}</p>
                    </div>
                  )}
                  <div className="doc-section">
                    <span className="doc-kicker">CONCLUSION</span>
                    <p>{editedConclusion}</p>
                  </div>
                </article>
              )}
            </section>
          </div>

          {/* Scene-by-Scene Storytelling Breakdown */}
          <section className="card">
            <div className="panel-title">Scene-by-Scene Storytelling ({scenes.length} Scenes)</div>
            <div className="mv-scene-list">
              {scenes.map((sc, idx) => (
                <div
                  key={sc.scene_num}
                  onClick={() => setActiveSceneIdx(idx)}
                  className={`mv-scene-row ${idx === activeSceneIdx ? "active" : ""}`}
                >
                  {sc.keyframe_url && (
                    <img src={sc.keyframe_url} alt={sc.visual_summary} className="mv-scene-thumb" />
                  )}
                  <div style={{ textAlign: "left", flex: 1 }}>
                    <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap", marginBottom: "0.3rem" }}>
                      <span className="tag tag-accent">Scene {sc.scene_num}</span>
                      <span className="tag tag-info">
                        Video #{sc.source_video_index}: {sc.source_filename}
                      </span>
                      <span className="tag mono">{sc.start_time}s–{sc.end_time}s</span>
                      <span className="tag">{sc.transition_in.toUpperCase()}</span>
                    </div>

                    {isEditing ? (
                      <textarea
                        rows={2}
                        style={{ width: "100%", marginTop: "0.25rem" }}
                        value={editedSceneTexts[sc.scene_num] ?? sc.narration_text}
                        onClick={(e) => e.stopPropagation()}
                        onChange={(e) =>
                          setEditedSceneTexts((prev) => ({ ...prev, [sc.scene_num]: e.target.value }))
                        }
                      />
                    ) : (
                      <div style={{ fontWeight: 500, fontSize: "0.9rem" }}>
                        {editedSceneTexts[sc.scene_num] ?? sc.narration_text}
                      </div>
                    )}

                    <div className="muted" style={{ fontSize: "0.78rem", marginTop: "0.2rem" }}>
                      Visual: {sc.visual_summary}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
