"""Transition recommendation, pacing duration tuning, and continuity checks."""


def recommend_transition(prev_shot: dict | None, curr_shot: dict) -> tuple[str, str, str]:
    """Recommend transition type, rationale, and any continuity warning for a shot pair."""
    if prev_shot is None:
        return "fade", "Opening fade-in establishes the story.", ""

    warning = ""
    exp_diff = abs(float(prev_shot.get("exposure_score", 60)) - float(curr_shot.get("exposure_score", 60)))
    if exp_diff > 45:
        warning = "Abrupt lighting/exposure jump between adjacent shots."
    elif (
        prev_shot.get("shot_type") == curr_shot.get("shot_type") == "close-up"
        and prev_shot.get("cluster_id") != curr_shot.get("cluster_id")
    ):
        warning = "Back-to-back close-ups from different scenes; consider a wide cutaway."

    if prev_shot.get("audio_type") == "dialogue" and curr_shot.get("audio_type") != "dialogue":
        return "L-cut", "Carries speaker audio briefly into the next visual beat.", warning

    if curr_shot.get("audio_type") == "dialogue" and prev_shot.get("audio_type") != "dialogue":
        return "J-cut", "Leads in with spoken dialogue before cutting visually.", warning

    if prev_shot.get("story_role") != curr_shot.get("story_role"):
        return "dissolve", f"Smoothly bridges {prev_shot.get('story_role')} into {curr_shot.get('story_role')}.", warning

    if prev_shot.get("shot_type") == curr_shot.get("shot_type") and prev_shot.get("camera_movement") == curr_shot.get("camera_movement"):
        return "match-cut", "Preserves visual momentum across matching framing/motion.", warning

    return "cut", "Clean rhythmic cut matching scene pacing.", warning


def recommend_shot_duration(shot: dict) -> float:
    """Tune clip duration based on content energy, BPM, and role."""
    raw_dur = float(shot.get("duration_sec", 3.0))
    bpm = float(shot.get("bpm", 100.0))
    emotion = shot.get("emotion", "neutral")

    if emotion in {"excited", "dramatic"} or bpm >= 125:
        target = min(raw_dur, max(1.5, round(raw_dur * 0.75, 2)))
    elif emotion in {"calm", "melancholic"}:
        target = min(raw_dur, max(2.0, round(raw_dur * 0.95, 2)))
    else:
        target = min(raw_dur, max(1.8, round(raw_dur * 0.85, 2)))
    return round(max(1.0, target), 2)
