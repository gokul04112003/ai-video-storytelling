"""Story narration script generator combining real visual scene captions and speaker speech/actions."""

from app.storytelling.templates import get_template

_VISUAL_LEADINS_BY_TONE = {
    "cinematic": [
        "On screen, we see {visual}.",
        "The camera reveals {visual}.",
        "Shifting into a {shot_type} frame, we see {visual}.",
        "The visual cuts to {visual}.",
        "Next, {visual} fills the frame.",
        "In this shot, {visual}.",
    ],
    "documentary": [
        "The footage shows {visual}.",
        "Here, the camera documents {visual}.",
        "Visually, this segment captures {visual}.",
        "Turning to the scene, we observe {visual}.",
        "The frame focuses on {visual}.",
    ],
    "vlog": [
        "Right here we see {visual}.",
        "Next up, check out {visual}.",
        "The camera catches {visual}.",
        "Moving along, we get a look at {visual}.",
        "In this clip, we've got {visual}.",
    ],
    "poetic": [
        "Before us unfolds {visual}.",
        "The lens lingers on {visual}.",
        "Quietly, the frame reveals {visual}.",
        "Light and motion gather around {visual}.",
        "In passing, we glimpse {visual}.",
    ],
}

_MOTION_DESC = {
    "static": "held in a steady frame",
    "pan": "captured with a smooth camera pan",
    "dynamic": "shot with energetic camera movement",
}


def _clean_visual_caption(shot: dict) -> str:
    """Extract a lowercase natural phrase describing what the video shows."""
    raw = (shot.get("caption") or "").strip().rstrip(".")
    if not raw:
        return f"a {shot.get('shot_type', 'medium')} view of the scene"
    # Lowercase first character unless it starts with an all-caps acronym (e.g. "USA", "NYC")
    if len(raw) >= 2 and raw[0].isupper() and (raw[1] == " " or raw[1].islower()):
        raw = raw[0].lower() + raw[1:]
    return raw


def _describe_speaker_action(shot: dict, tone: str, pos: int) -> str:
    """Describe what the speaker does or says in this shot."""
    transcript = (shot.get("transcript") or "").strip()
    if "Spoken segment detected" in transcript:
        transcript = ""
    faces = int(shot.get("faces_count", 0))
    audio_type = shot.get("audio_type", "ambient")

    if transcript:
        quoted = transcript.strip('"')
        if faces >= 1:
            verbs = ["says", "explains", "shares", "notes"]
            verb = verbs[pos % len(verbs)]
            return f'On camera, the speaker {verb}: "{quoted}"'
        if tone == "vlog":
            return f'Over the clip, the creator says: "{quoted}"'
        return f'Over this scene, the speaker narrates: "{quoted}"'

    if faces >= 2:
        return "People appear together on camera, interacting within the scene."
    if faces == 1:
        return "A person is visible on camera while the action unfolds."
    if audio_type == "music":
        bpm = int(round(float(shot.get("bpm", 100.0))))
        return f"Rhythmic music ({bpm} BPM) drives the pacing of the visual beat."
    return ""


def _build_shot_narration(
    shot: dict,
    role: str,
    tone: str,
    pos: int,
    total_included: int,
    title: str,
) -> str:
    """Compose a specific, non-repetitive narration line grounded in visual & audio reality."""
    visual = _clean_visual_caption(shot)
    shot_type = shot.get("shot_type", "medium")
    motion = _MOTION_DESC.get(shot.get("camera_movement", "static"), "")
    speaker_part = _describe_speaker_action(shot, tone, pos)

    if pos == 1:
        if tone == "documentary":
            visual_sentence = f'"{title}" begins with {visual} ({motion}).'
        elif tone == "vlog":
            visual_sentence = f"Welcome to {title} — we open with {visual}."
        elif tone == "poetic":
            visual_sentence = f"The story of {title} opens on {visual}, {motion}."
        else:
            visual_sentence = f"The story of {title} opens with {visual}, {motion}."
    elif pos == total_included and total_included > 1:
        if tone == "vlog":
            visual_sentence = f"To wrap up {title}, the final clip shows {visual}."
        elif tone == "poetic":
            visual_sentence = f"In the closing moment, {visual} brings the story to rest."
        else:
            visual_sentence = f"To close the story, the final scene shows {visual}."
    else:
        pool = _VISUAL_LEADINS_BY_TONE.get(tone, _VISUAL_LEADINS_BY_TONE["cinematic"])
        template_str = pool[(pos - 2) % len(pool)]
        visual_sentence = template_str.format(visual=visual, shot_type=shot_type, role=role)
        if pos % 3 == 0 and motion:
            visual_sentence = visual_sentence.rstrip(".") + f", {motion}."

    if speaker_part:
        return f"{visual_sentence} {speaker_part}"
    return visual_sentence


def generate_story_narration(
    project_title: str,
    project_description: str,
    template_key: str,
    tone: str,
    ordered_items: list[dict],
    shots_by_id: dict[str, dict],
    custom_lines: dict[str, str] | None = None,
) -> tuple[dict[str, str], str]:
    """Generate per-shot voiceover lines and a cohesive full story script."""
    template = get_template(template_key)
    included_items = [it for it in ordered_items if it.get("included", True) and it["shot_id"] in shots_by_id]
    total_included = len(included_items)

    lines_by_shot_id: dict[str, str] = {}
    script_sections: list[str] = []

    if total_included == 0:
        return {}, f"{project_title}: No active shots selected on the timeline."

    for pos, item in enumerate(included_items, start=1):
        sid = item["shot_id"]
        shot = shots_by_id[sid]
        role = item.get("story_role") or shot.get("story_role") or "Build-up"

        if custom_lines and sid in custom_lines and custom_lines[sid].strip():
            line = custom_lines[sid].strip()
        else:
            line = _build_shot_narration(
                shot=shot,
                role=role,
                tone=tone,
                pos=pos,
                total_included=total_included,
                title=project_title,
            )

        lines_by_shot_id[sid] = line
        script_sections.append(f"[{role} — Shot #{shot['shot_index']}] {line}")

    intro_note = f" ({project_description.strip()})" if project_description and project_description.strip() else ""
    header = f"{project_title}{intro_note}\nTemplate: {template.name} | Tone: {tone.capitalize()}\n"
    full_script = header + "\n" + "\n\n".join(script_sections)
    return lines_by_shot_id, full_script


def _srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    ms = ms_total % 1000
    s_total = ms_total // 1000
    ss = s_total % 60
    mm = (s_total // 60) % 60
    hh = s_total // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def export_narration_srt(ordered_items: list[dict], shots_by_id: dict[str, dict]) -> str:
    """Format included timeline narration lines as synchronized SRT subtitles."""
    blocks: list[str] = []
    cursor = 0.0
    sub_idx = 1

    for item in ordered_items:
        if not item.get("included", True):
            continue
        shot = shots_by_id.get(item["shot_id"])
        if not shot:
            continue
        dur = max(0.8, float(item.get("recommended_duration", shot.get("duration_sec", 2.0))))
        line = (item.get("narration_line") or shot.get("narration_line") or shot.get("caption") or "").strip()
        if line:
            start_ts = _srt_timestamp(cursor)
            end_ts = _srt_timestamp(cursor + dur)
            blocks.append(f"{sub_idx}\n{start_ts} --> {end_ts}\n{line}\n")
            sub_idx += 1
        cursor += dur

    return "\n".join(blocks)
