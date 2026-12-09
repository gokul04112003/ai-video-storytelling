"""N-Video independent analysis, intelligent pairwise connection, sequence suggestion, and multilingual narration."""

from pathlib import Path
import re
import cv2
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.sentiment import extract_emotion
from app.ai.vision_captioner import caption_keyframes_batch
from app.audio_processing.audio_analyzer import analyze_media_shots_audio
from app.core.config import settings
from app.video_processing.shot_analyzer import analyze_shot_frames
from app.video_processing.shot_detector import detect_shots_and_extract_keyframes

_GENERIC_TAGS = {
    "wide", "medium", "close-up", "static", "pan", "dynamic",
    "bright", "low-light", "balanced-light", "warm-tones", "cool-tones",
    "action", "motion", "steady",
}

_ENVIRONMENT_KEYWORDS = {
    "Urban Cityscape": {"city", "street", "building", "buildings", "road", "car", "cars", "traffic", "skyscraper", "train", "neon"},
    "Nature & Landscapes": {"mountain", "mountains", "tree", "trees", "forest", "river", "ocean", "beach", "sky", "hill", "field", "nature"},
    "Indoor / Room": {"room", "desk", "table", "chair", "wall", "screen", "window", "office", "bed", "kitchen"},
    "Map / Graphics": {"map", "chart", "graph", "text", "sign", "poster", "board", "blanket", "flag"},
    "Social / People Setting": {"crowd", "group", "stage", "party", "restaurant", "market"},
}

_TAMIL_WORDS = {
    "city": "நகரம்",
    "street": "தெரு",
    "building": "கட்டிடம்",
    "buildings": "கட்டிடங்கள்",
    "car": "கார்",
    "cars": "கார்கள்",
    "train": "ரயில்",
    "mountain": "மலை",
    "mountains": "மலைகள்",
    "town": "ஊர்",
    "person": "ஒரு நபர்",
    "people": "மக்கள்",
    "man": "ஒருவர்",
    "woman": "ஒரு பெண்",
    "walking": "நடந்து செல்வதை",
    "map": "வரைபடம்",
    "phone": "கைபேசி",
    "water": "நீர்",
    "tree": "மரம்",
    "trees": "மரங்கள்",
    "night": "இரவு நேரம்",
    "sky": "வானம்",
    "crowd": "கூட்டம்",
    "room": "அறை",
    "bridge": "பாலம்",
    "park": "பூங்கா",
    "beach": "கடற்கரை",
    "food": "உணவு",
    "table": "மேசை",
}

_TANGLISH_WORDS = {
    "person": "oru person",
    "people": "makkal",
    "walking": "nadandhu pora",
    "night": "night time",
    "morning": "morning time",
    "crowd": "crowd",
}


def extract_video_thumbnail(video_path: Path, thumb_path: Path) -> str:
    """Extract a representative preview thumbnail JPEG immediately upon upload."""
    thumb_path.parent.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return ""
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if total > 4:
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(total - 1, max(1, total // 4)))
    ret, frame = cap.read()
    cap.release()
    if not ret or frame is None:
        return ""
    resized = cv2.resize(frame, (480, 270))
    cv2.imwrite(str(thumb_path), resized, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    return str(thumb_path)


def _infer_environment(tags: set[str], caption: str) -> str:
    words = tags | set(re.findall(r"[a-z]+", caption.lower()))
    best_env = "General Scene"
    best_hits = 0
    for env_name, kw_set in _ENVIRONMENT_KEYWORDS.items():
        hits = len(words & kw_set)
        if hits > best_hits:
            best_hits = hits
            best_env = env_name
    if best_hits == 0 and "low-light" in tags:
        return "Night / Low-Light Setting"
    if best_hits == 0 and "bright" in tags:
        return "Daylight Setting"
    return best_env


def _infer_activity(caption: str, transcript: str, faces_count: int, motion_energy: float) -> str:
    low = caption.lower()
    if transcript:
        return "Speaker presenting & narrating" if faces_count > 0 else "Voiceover narration over footage"
    if "walking" in low:
        return "People walking through scene"
    if "driving" in low or "car" in low or "train" in low:
        return "Transit and vehicle movement"
    if "holding" in low or "looking" in low:
        return "Subject interacting with object"
    if faces_count > 0:
        return "Person featured on camera"
    if motion_energy > 0.35:
        return "Dynamic visual motion"
    return "Steady scenic observation"


def _extract_objects(tags: list[str], caption: str) -> list[str]:
    words = [
        w
        for w in re.findall(r"[a-z]{3,}", caption.lower())
        if w not in {"with", "and", "the", "from", "view", "there", "that", "this"}
    ]
    merged = [t for t in tags if t not in _GENERIC_TAGS] + words
    return list(dict.fromkeys(merged))[:10]


def _clean_caption_phrase(caption: str) -> str:
    txt = (caption or "").strip().rstrip(".")
    if len(txt) >= 2 and txt[0].isupper() and (txt[1] == " " or txt[1].islower()):
        txt = txt[0].lower() + txt[1:]
    return txt or "a visual scene"


def analyze_clip_video(
    clip_id: str,
    order_index: int,
    video_path: Path,
    clip_meta: dict,
    keyframe_dir: Path,
    file_url_prefix: str,
    video_url: str,
    thumbnail_url: str,
) -> dict:
    """Independently analyze one uploaded video into scenes, objects, activities, and context."""
    detected = detect_shots_and_extract_keyframes(
        video_path=video_path,
        keyframe_dir=keyframe_dir,
        asset_id=clip_id,
        starting_index=1,
    )

    if not detected:
        return {
            "clip_id": clip_id,
            "order_index": order_index,
            "filename": clip_meta.get("filename", "video.mp4"),
            "duration_sec": float(clip_meta.get("duration_sec", 0.0)),
            "width": int(clip_meta.get("width", 0)),
            "height": int(clip_meta.get("height", 0)),
            "fps": float(clip_meta.get("fps", 24.0)),
            "video_url": video_url,
            "thumbnail_url": thumbnail_url,
            "main_context": "Unreadable video stream",
            "description": "No visual frames could be extracted from this video.",
            "environment": "Unknown",
            "objects": [],
            "people_present": False,
            "activities": [],
            "emotions": ["neutral"],
            "speech_summary": "",
            "events": [],
        }

    # Cap representative scenes per clip at 10 so multi-video batches of 5-10+ clips run quickly
    if len(detected) > 10:
        step = len(detected) / 10.0
        detected = [detected[int(i * step)] for i in range(10)]

    vis_list = [analyze_shot_frames(d.sampled_frames) for d in detected]
    cap_inputs = [
        {
            "keyframe_path": d.keyframe_path,
            "shot_type": v.shot_type,
            "camera_movement": v.camera_movement,
            "faces_count": v.faces_count,
            "mean_brightness": v.mean_brightness,
            "motion_energy": v.motion_energy,
        }
        for d, v in zip(detected, vis_list)
    ]
    cap_list = caption_keyframes_batch(cap_inputs, use_blip=settings.enable_hf_models)

    aud_list = analyze_media_shots_audio(
        media_path=video_path,
        shot_windows=[(d.start_time, d.end_time) for d in detected],
        motion_hints=[v.motion_energy for v in vis_list],
        enable_whisper=settings.enable_hf_models,
    )

    events: list[dict] = []
    all_objects: list[str] = []
    all_activities: list[str] = []
    all_emotions: list[str] = []
    env_counts: dict[str, int] = {}
    transcripts: list[str] = []
    people_present = False

    for idx, (dshot, vis, cap, aud) in enumerate(zip(detected, vis_list, cap_list, aud_list), start=1):
        emo = extract_emotion(
            transcript=aud.transcript,
            caption=cap.caption,
            motion_energy=vis.motion_energy,
            mean_brightness=vis.mean_brightness,
            audio_type=aud.audio_type,
        )
        tag_set = set(cap.tags)
        env = _infer_environment(tag_set, cap.caption)
        env_counts[env] = env_counts.get(env, 0) + 1
        objs = _extract_objects(cap.tags, cap.caption)
        act = _infer_activity(cap.caption, aud.transcript, vis.faces_count, vis.motion_energy)

        if vis.faces_count > 0 or "person" in objs or "people" in objs or "man" in objs or "woman" in objs:
            people_present = True

        all_objects.extend(objs)
        all_activities.append(act)
        all_emotions.append(emo.emotion)
        if aud.transcript:
            transcripts.append(aud.transcript)

        kf_name = Path(dshot.keyframe_path).name
        events.append(
            {
                "scene_index": idx,
                "start_time": dshot.start_time,
                "end_time": dshot.end_time,
                "duration_sec": dshot.duration_sec,
                "keyframe_url": f"{file_url_prefix}/keyframes/{kf_name}",
                "visual_caption": cap.caption,
                "objects": objs,
                "activity": act,
                "environment": env,
                "faces_count": vis.faces_count,
                "emotion": emo.emotion,
                "transcript": aud.transcript,
            }
        )

    top_env = max(env_counts, key=env_counts.get) if env_counts else "General Scene"
    unique_objs = list(dict.fromkeys(all_objects))[:8]
    unique_acts = list(dict.fromkeys(all_activities))[:5]
    unique_emos = list(dict.fromkeys(all_emotions))[:4]
    speech_summary = " ".join(transcripts)[:420].strip()

    first_desc = _clean_caption_phrase(events[0]["visual_caption"])
    mid_desc = _clean_caption_phrase(events[len(events) // 2]["visual_caption"])
    last_desc = _clean_caption_phrase(events[-1]["visual_caption"])

    if len(events) == 1:
        seq_summary = f"The clip captures {first_desc}."
    elif len(events) == 2:
        seq_summary = f"It begins with {first_desc}, and ends with {last_desc}."
    else:
        seq_summary = f"It opens with {first_desc}, moves through {mid_desc}, and concludes with {last_desc}."

    speech_note = f' Spoken content: "{speech_summary[:160]}"' if speech_summary else ""
    main_context = f"{top_env} featuring {', '.join(unique_objs[:4]) or 'visual moments'}"

    return {
        "clip_id": clip_id,
        "order_index": order_index,
        "filename": clip_meta.get("filename", "video.mp4"),
        "duration_sec": float(clip_meta.get("duration_sec", 0.0)),
        "width": int(clip_meta.get("width", 0)),
        "height": int(clip_meta.get("height", 0)),
        "fps": float(clip_meta.get("fps", 24.0)),
        "video_url": video_url,
        "thumbnail_url": thumbnail_url,
        "main_context": main_context,
        "description": f"{seq_summary}{speech_note}".strip(),
        "environment": top_env,
        "objects": unique_objs,
        "people_present": people_present,
        "activities": unique_acts,
        "emotions": unique_emos,
        "speech_summary": speech_summary,
        "events": events,
    }


def _pair_bridge(a: dict, b: dict, semantic_sim: float, idx_a: int, idx_b: int) -> dict:
    objs1 = set(a.get("objects", [])) - {"view", "scene", "background", "front"}
    objs2 = set(b.get("objects", [])) - {"view", "scene", "background", "front"}
    shared_objs = sorted(objs1 & objs2)

    same_env = a.get("environment") == b.get("environment") and a.get("environment") != "General Scene"
    both_people = bool(a.get("people_present") and b.get("people_present"))
    shared_emos = sorted(set(a.get("emotions", [])) & set(b.get("emotions", [])))

    shared_elements: list[str] = []
    if same_env:
        shared_elements.append(f"Environment: {a['environment']}")
    if both_people:
        shared_elements.append("People / human presence")
    for obj in shared_objs[:4]:
        shared_elements.append(f"Subject: {obj}")
    if shared_emos:
        shared_elements.append(f"Mood: {', '.join(shared_emos[:2])}")

    raw_score = (
        semantic_sim * 70.0
        + len(shared_objs) * 8.5
        + (18.0 if same_env else 0.0)
        + (8.0 if both_people else 0.0)
    )
    sim_score = round(max(5.0, min(98.0, raw_score)), 1)

    if sim_score >= 52.0:
        is_related = True
        is_creative = False
        rel_type = "Strongly Related"
        trans = "match-cut" if same_env else "dissolve"
        explanation = (
            f"Video {idx_a} and Video {idx_b} share strong continuity around {a['environment']} "
            f"({', '.join(shared_objs[:3]) or 'common visual subjects'}), allowing a seamless continuation."
        )
    elif sim_score >= 26.0 or len(shared_objs) >= 1 or same_env:
        is_related = True
        is_creative = False
        rel_type = "Thematically Connected"
        trans = "dissolve"
        explanation = (
            f"Video {idx_a} ({a['main_context']}) connects naturally to Video {idx_b} ({b['main_context']}) "
            f"via {', '.join(shared_elements[:3]) or 'complementary visual rhythm'}."
        )
    else:
        is_related = False
        is_creative = True
        rel_type = "Different Contexts (Creative Bridge)"
        trans = "fade"
        explanation = (
            f"Creative connection note: Video {idx_a} ({a['main_context']}) and Video {idx_b} ({b['main_context']}) "
            f"depict different settings with no direct object overlap, so they are bridged as distinct story chapters."
        )

    return {
        "from_clip_id": a["clip_id"],
        "to_clip_id": b["clip_id"],
        "from_label": f"Video {idx_a}: {a['filename']}",
        "to_label": f"Video {idx_b}: {b['filename']}",
        "is_related": is_related,
        "is_creative_bridge": is_creative,
        "relationship_type": rel_type,
        "similarity_score": sim_score,
        "shared_elements": shared_elements,
        "bridge_explanation": explanation,
        "recommended_transition": trans,
    }


def analyze_all_videos_connection(ordered_analyses: list[dict]) -> dict:
    """Analyze pairwise relationships across all N uploaded videos and suggest better sequence if helpful."""
    n = len(ordered_analyses)
    if n == 0:
        return {
            "overall_similarity_score": 0.0,
            "overall_relationship": "No Videos",
            "summary_explanation": "Upload videos to analyze connections.",
            "bridges": [],
            "user_order_ids": [],
            "suggested_order_ids": [],
            "has_better_sequence_suggestion": False,
            "sequence_suggestion_reason": "",
        }

    docs = [
        " ".join(
            [a.get("main_context", ""), a.get("description", ""), " ".join(a.get("objects", []))]
            + [e.get("visual_caption", "") + " " + e.get("transcript", "") for e in a.get("events", [])]
        ).strip()
        for a in ordered_analyses
    ]

    sim_matrix = np.eye(n, dtype=np.float32)
    if n >= 2 and any(docs):
        try:
            vec = TfidfVectorizer(stop_words="english")
            mat = vec.fit_transform(docs)
            sim_matrix = cosine_similarity(mat)
        except ValueError:
            pass

    bridges: list[dict] = []
    for i in range(n - 1):
        bridges.append(
            _pair_bridge(
                ordered_analyses[i],
                ordered_analyses[i + 1],
                float(sim_matrix[i, i + 1]),
                i + 1,
                i + 2,
            )
        )

    # Compute greedy optimal continuity sequence starting from Clip 0 (or highest-connectivity hub)
    user_order_ids = [a["clip_id"] for a in ordered_analyses]
    suggested_indices = [0]
    visited = {0}
    while len(visited) < n:
        curr = suggested_indices[-1]
        best_next = max(
            [j for j in range(n) if j not in visited],
            key=lambda j: float(sim_matrix[curr, j]) + (0.2 if ordered_analyses[curr].get("environment") == ordered_analyses[j].get("environment") else 0.0),
        )
        suggested_indices.append(best_next)
        visited.add(best_next)

    suggested_order_ids = [ordered_analyses[idx]["clip_id"] for idx in suggested_indices]
    user_adj_sum = sum(float(sim_matrix[i, i + 1]) for i in range(n - 1))
    sugg_adj_sum = sum(float(sim_matrix[suggested_indices[i], suggested_indices[i + 1]]) for i in range(n - 1))

    has_better = n >= 3 and suggested_order_ids != user_order_ids and (sugg_adj_sum > user_adj_sum + 0.08)
    sugg_reason = ""
    if has_better:
        sugg_names = " → ".join(ordered_analyses[idx]["filename"] for idx in suggested_indices)
        sugg_reason = (
            f"AI found a smoother narrative sequence with stronger visual continuity: {sugg_names}. "
            "Confirm if you would like to reorder clips to this sequence before generating the final story."
        )

    avg_sim = round(sum(b["similarity_score"] for b in bridges) / len(bridges), 1) if bridges else 100.0
    related_count = sum(1 for b in bridges if b["is_related"])
    if not bridges:
        overall_rel = "Single Video"
        summary = f"Single video analyzed: {ordered_analyses[0]['main_context']}."
    elif related_count == len(bridges):
        overall_rel = "Cohesive Connected Storyline"
        summary = f"All {n} videos connect smoothly around shared themes and environments (avg similarity {avg_sim}%)."
    elif related_count > 0:
        overall_rel = "Mixed & Creative Story Bridges"
        summary = (
            f"{related_count} of {len(bridges)} video transitions share direct visual themes; "
            "remaining transitions use transparent creative chapter bridges without inventing unsupported events."
        )
    else:
        overall_rel = "Distinct Contexts (Creative Anthology)"
        summary = (
            f"The {n} uploaded videos cover distinct contexts; the story connects them as sequential visual chapters "
            "grounded strictly in each video's observed content."
        )

    return {
        "overall_similarity_score": avg_sim,
        "overall_relationship": overall_rel,
        "summary_explanation": summary,
        "bridges": bridges,
        "user_order_ids": user_order_ids,
        "suggested_order_ids": suggested_order_ids,
        "has_better_sequence_suggestion": has_better,
        "sequence_suggestion_reason": sugg_reason,
    }


def _translate_keywords_tamil(text: str) -> str:
    out = text
    for en, ta in _TAMIL_WORDS.items():
        out = re.sub(rf"\b{en}\b", f"{ta}", out, flags=re.IGNORECASE)
    return out


def _translate_keywords_tanglish(text: str) -> str:
    out = text
    for en, tg in _TANGLISH_WORDS.items():
        out = re.sub(rf"\b{en}\b", tg, out, flags=re.IGNORECASE)
    return out


def _format_scene_narration(
    event: dict,
    video_index: int,
    scene_pos: int,
    total_scenes: int,
    bridge_for_entry: dict | None,
    language: str,
) -> str:
    """Create non-repetitive narration strictly in Tamil, English, or conversational Tanglish."""
    visual = _clean_caption_phrase(event.get("visual_caption", ""))
    transcript = (event.get("transcript") or "").strip()
    activity = (event.get("activity") or "").lower()

    if language == "tamil":
        visual_ta = _translate_keywords_tamil(visual)
        if scene_pos == 1:
            base = f"முதல் காணொளியில், {visual_ta} என்ற காட்சியுடன் நமது கதை தொடங்குகிறது."
        elif bridge_for_entry is not None:
            if bridge_for_entry["is_related"]:
                base = f"காணொளி {video_index}-க்கு மாறும்போது, {visual_ta} காட்சி கதையை இயல்பாகத் தொடர்கிறது."
            else:
                base = f"இப்போது காணொளி {video_index}-ல், புதிய சூழலாக {visual_ta} காட்சி தெரிகிறது."
        elif scene_pos == total_scenes:
            base = f"நிறைவுப் பகுதியில், {visual_ta} வழியாக இந்தக் கதை முழுமையடைகிறது."
        else:
            leads = [
                f"அடுத்ததாக, {visual_ta} காட்சியைக் காண்கிறோம்.",
                f"தொடர்ந்து, காணொளி {video_index}-ல் {visual_ta} பதிவாகியுள்ளது.",
                f"இந்தத் தருணத்தில், {visual_ta} தெளிவாகக் காட்சிப்படுத்தப்படுகிறது.",
            ]
            base = leads[scene_pos % len(leads)]
        if transcript:
            return f'{base} பேச்சாளர் கூறுகிறார்: "{transcript}"'
        return base

    if language == "tanglish":
        visual_tg = _translate_keywords_tanglish(visual)
        if scene_pos == 1:
            base = f"Vanakkam, namma story Video {video_index}-la {visual_tg} scene-oda start aagudhu."
        elif bridge_for_entry is not None:
            if bridge_for_entry["is_related"]:
                base = f"Ippo Video {video_index}-kku smooth-aa shift aagumbodhu, {visual_tg} story-a azhagaa continue pannudhu."
            else:
                base = f"Adutha chapter-aa Video {video_index}-la, oru pudhu setting-aa {visual_tg} pakkurom."
        elif scene_pos == total_scenes:
            base = f"Kadasilaa, {visual_tg} scene-oda namma motha story nalla mudiyudhu."
        else:
            leads = [
                f"Aduthadhaa, camera {visual_tg} kaatchiya kaattudhu.",
                f"Continue aagumbodhu, Video {video_index}-la {visual_tg} nalla theriyudhu.",
                f"Indha moment-la, {visual_tg} capture aayirukku.",
            ]
            base = leads[scene_pos % len(leads)]
        if transcript:
            return f'{base} Inga speaker solradhu: "{transcript}"'
        return base

    # English
    if scene_pos == 1:
        base = f"Our story opens in Video {video_index} with {visual}."
    elif bridge_for_entry is not None:
        if bridge_for_entry["is_related"]:
            base = f"Transitioning smoothly into Video {video_index}, the story continues with {visual}."
        else:
            base = f"Moving into Video {video_index}'s contrasting setting, we now observe {visual}."
    elif scene_pos == total_scenes:
        base = f"In the closing moment from Video {video_index}, {visual} brings the story to a resonant finish."
    else:
        leads = [
            f"Next in Video {video_index}, the camera reveals {visual}.",
            f"As the storyline progresses, Video {video_index} shows {visual}.",
            f"Continuing from there, {visual} highlights {activity}.",
            f"Moments later in Video {video_index}, we see {visual}.",
        ]
        base = leads[scene_pos % len(leads)]

    if transcript:
        if event.get("faces_count", 0) > 0:
            return f'{base} On camera, the speaker says: "{transcript}"'
        return f'{base} Over this scene, the narrator explains: "{transcript}"'
    return base


def generate_combined_multivideo_story(
    title: str,
    ordered_analyses: list[dict],
    connection: dict,
    language: str = "english",
    voice_gender: str = "female",
) -> dict:
    """Weave all N analyzed videos into one complete story in Tamil, English, or Tanglish."""
    # Select up to 4 representative scenes per video (more if fewer videos) so total story stays crisp
    max_per_clip = 5 if len(ordered_analyses) <= 3 else (3 if len(ordered_analyses) <= 6 else 2)

    bridge_by_to_id = {b["to_clip_id"]: b for b in connection.get("bridges", [])}
    raw_entries: list[tuple[int, dict, dict, bool]] = []
    for v_idx, analysis in enumerate(ordered_analyses, start=1):
        evs = analysis.get("events", [])[:max_per_clip]
        for e_pos, ev in enumerate(evs):
            raw_entries.append((v_idx, analysis, ev, e_pos == 0 and v_idx > 1))

    total_scenes = len(raw_entries)
    scenes: list[dict] = []

    for scene_num, (v_idx, analysis, ev, is_clip_entry) in enumerate(raw_entries, start=1):
        bridge = bridge_by_to_id.get(analysis["clip_id"]) if is_clip_entry else None
        if scene_num == 1:
            trans = "fade"
        elif bridge is not None:
            trans = bridge.get("recommended_transition", "dissolve")
        else:
            trans = "cut" if scene_num % 2 == 0 else "dissolve"

        narr = _format_scene_narration(
            event=ev,
            video_index=v_idx,
            scene_pos=scene_num,
            total_scenes=total_scenes,
            bridge_for_entry=bridge,
            language=language,
        )
        scenes.append(
            {
                "scene_num": scene_num,
                "clip_id": analysis["clip_id"],
                "source_video_index": v_idx,
                "source_filename": analysis["filename"],
                "start_time": ev["start_time"],
                "end_time": ev["end_time"],
                "duration_sec": ev["duration_sec"],
                "keyframe_url": ev["keyframe_url"],
                "video_url": analysis["video_url"],
                "transition_in": trans,
                "visual_summary": ev["visual_caption"],
                "narration_text": narr,
            }
        )

    first_ctx = ordered_analyses[0]["main_context"] if ordered_analyses else "the opening clip"
    last_ctx = ordered_analyses[-1]["main_context"] if ordered_analyses else "the closing clip"
    num_clips = len(ordered_analyses)

    if language == "tamil":
        introduction = f'"{title}" என்ற இந்த {num_clips}-காணொளி கதை {first_ctx} காட்சிகளுடன் தொடங்குகிறது.'
        connection_bridge = (
            f"காணொளிகளின் இணைப்பு: {connection['summary_explanation']}"
        )
        middle_section = " ".join(s["narration_text"] for s in scenes[1:-1]) if len(scenes) > 2 else (scenes[0]["narration_text"] if scenes else "")
        conclusion = (
            f"{scenes[-1]['narration_text']} இவ்வாறு {num_clips} காணொளிகளும் ஒன்றிணைந்து ஒரு முழுமையான கதையாக முடிகிறது."
            if scenes
            else f"{last_ctx} காட்சியுடன் கதை நிறைவடைகிறது."
        )
    elif language == "tanglish":
        introduction = f'"{title}" appadindra indha {num_clips}-video story, {first_ctx} scene-la irundhu start aagudhu.'
        connection_bridge = f"Story connection: {connection['summary_explanation']}"
        middle_section = " ".join(s["narration_text"] for s in scenes[1:-1]) if len(scenes) > 2 else (scenes[0]["narration_text"] if scenes else "")
        conclusion = (
            f"{scenes[-1]['narration_text']} Mothamaa indha {num_clips} videos-um serndhu oru continuous story-aa azhagaa mudiyudhu."
            if scenes
            else f"{last_ctx} oda indha kadhai mudiyudhu."
        )
    else:
        introduction = (
            f'"{title}" brings together {num_clips} video clips, opening in {first_ctx}. '
            f"{ordered_analyses[0].get('description', '') if ordered_analyses else ''}"
        ).strip()
        connection_bridge = connection.get("summary_explanation", "")
        middle_section = " ".join(s["narration_text"] for s in scenes[1:-1]) if len(scenes) > 2 else (scenes[0]["narration_text"] if scenes else "")
        conclusion = (
            f"{scenes[-1]['narration_text']} Across all {num_clips} clips, the narrative journeys smoothly from {first_ctx} to {last_ctx}."
            if scenes
            else f"The story concludes inside {last_ctx}."
        )

    full_story_text = "\n\n".join(
        [
            f"Title: {title}",
            f"Introduction:\n{introduction}",
            f"Story Connection ({connection.get('overall_relationship', '')} — {connection.get('overall_similarity_score', 0)}%):\n{connection_bridge}",
            f"Middle Storyline:\n{middle_section}" if middle_section else "",
            f"Conclusion:\n{conclusion}",
        ]
    ).strip()

    return {
        "title": title,
        "language": language,
        "voice_gender": voice_gender,
        "introduction": introduction,
        "connection_bridge": connection_bridge,
        "middle_section": middle_section,
        "conclusion": conclusion,
        "full_story_text": full_story_text,
        "scenes": scenes,
    }
