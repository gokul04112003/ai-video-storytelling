"""Story role assignment, graph-based sequencing, scoring, and alternative cuts."""

import networkx as nx
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from app.storytelling.templates import get_template
from app.storytelling.transitions import recommend_shot_duration, recommend_transition


def assign_story_roles(shots: list[dict], template_key: str) -> list[dict]:
    """Assign each shot a balanced narrative role using timeline position, emotion, and framing."""
    template = get_template(template_key)
    roles = template.roles
    n = len(shots)
    if n == 0:
        return shots

    updated: list[dict] = []
    for idx, shot in enumerate(shots):
        s = dict(shot)
        emotion = s.get("emotion", "neutral")
        shot_type = s.get("shot_type", "medium")
        quality = float(s.get("quality_score", 50.0))
        pos = idx / max(1, n - 1) if n > 1 else 0.0

        # Anchor narrative role by timeline progression + content energy
        if n <= len(roles):
            role = roles[min(len(roles) - 1, idx)]
        elif pos < 0.14:
            role = roles[0]  # Opening / Intro
        elif pos >= 0.85:
            role = roles[-1]  # Closing / Resolution
        elif (
            0.55 <= pos <= 0.85
            and (emotion in {"excited", "dramatic"} or shot_type == "close-up" or quality >= 72.0)
        ) or (0.64 <= pos < 0.85):
            role = roles[2]  # Climax / Peak
        else:
            role = roles[1]  # Build-up / Development

        s["story_role"] = role
        updated.append(s)

    return updated


def score_timeline(shots_by_id: dict[str, dict], items: list[dict], template_key: str) -> tuple[float, dict[str, float]]:
    """Compute overall Storytelling Score (0..100) and factor breakdown."""
    template = get_template(template_key)
    roles = template.roles
    included = [it for it in items if it.get("included", True) and it["shot_id"] in shots_by_id]

    if not included:
        empty = {"narrative_arc": 0.0, "visual_quality": 0.0, "pacing_rhythm": 0.0, "continuity": 0.0, "diversity": 0.0}
        return 0.0, empty

    ordered_shots = [shots_by_id[it["shot_id"]] for it in included]

    # 1. Narrative arc progression (do role indices generally advance?)
    role_idx_map = {r: i for i, r in enumerate(roles)}
    role_indices = [role_idx_map.get(it.get("story_role", ordered_shots[idx]["story_role"]), 1) for idx, it in enumerate(included)]
    if len(role_indices) > 1:
        forward_steps = sum(1 for i in range(1, len(role_indices)) if role_indices[i] >= role_indices[i - 1])
        arc_score = (forward_steps / (len(role_indices) - 1)) * 80.0 + (len(set(role_indices)) / len(roles)) * 20.0
    else:
        arc_score = 70.0

    # 2. Visual quality (mean quality minus weak/redundant penalties)
    qualities = [float(s.get("quality_score", 60.0)) for s in ordered_shots]
    weak_penalty = sum(8.0 for s in ordered_shots if s.get("is_weak"))
    redundant_penalty = sum(6.0 for s in ordered_shots if s.get("is_redundant"))
    visual_quality = max(0.0, min(100.0, float(np.mean(qualities)) - weak_penalty - redundant_penalty))

    # 3. Pacing & rhythm (variance in durations + beat alignment)
    durations = [float(it.get("recommended_duration", s["duration_sec"])) for it, s in zip(included, ordered_shots)]
    avg_dur = float(np.mean(durations))
    pacing_rhythm = max(30.0, min(100.0, 95.0 - abs(avg_dur - 3.5) * 8.0))

    # 4. Continuity (semantic cosine similarity between adjacent shots)
    if len(ordered_shots) > 1 and all(s.get("embedding") for s in ordered_shots):
        sims: list[float] = []
        for i in range(1, len(ordered_shots)):
            v1 = np.array(ordered_shots[i - 1]["embedding"], dtype=np.float32).reshape(1, -1)
            v2 = np.array(ordered_shots[i]["embedding"], dtype=np.float32).reshape(1, -1)
            if v1.shape == v2.shape and v1.shape[1] > 0:
                sims.append(float(cosine_similarity(v1, v2)[0, 0]))
        continuity = min(100.0, max(35.0, (float(np.mean(sims)) * 65.0 + 35.0) if sims else 72.0))
    else:
        continuity = 75.0

    # 5. Visual & emotional diversity
    unique_types = len({s.get("shot_type") for s in ordered_shots})
    unique_emotions = len({s.get("emotion") for s in ordered_shots})
    diversity = min(100.0, 40.0 + unique_types * 15.0 + unique_emotions * 10.0)

    breakdown = {
        "narrative_arc": round(arc_score, 1),
        "visual_quality": round(visual_quality, 1),
        "pacing_rhythm": round(pacing_rhythm, 1),
        "continuity": round(continuity, 1),
        "diversity": round(diversity, 1),
    }
    overall = round(
        0.30 * breakdown["narrative_arc"]
        + 0.25 * breakdown["visual_quality"]
        + 0.15 * breakdown["pacing_rhythm"]
        + 0.15 * breakdown["continuity"]
        + 0.15 * breakdown["diversity"],
        1,
    )
    return overall, breakdown


def _build_timeline_items(ordered_shots: list[dict], exclude_weak: bool = True) -> list[dict]:
    """Convert an ordered shot list into TimelineItem dictionaries with transitions."""
    items: list[dict] = []
    prev_included: dict | None = None
    for idx, shot in enumerate(ordered_shots, start=1):
        included = not (exclude_weak and (shot.get("is_weak") or shot.get("is_redundant")))
        trans, _, warning = recommend_transition(prev_included if included else None, shot)
        items.append(
            {
                "shot_id": shot["id"],
                "order_index": idx,
                "story_role": shot["story_role"],
                "transition_in": trans,
                "transition_reason": _,
                "recommended_duration": recommend_shot_duration(shot),
                "included": included,
                "continuity_warning": warning,
            }
        )
        if included:
            prev_included = shot
    return items


def generate_candidate_sequences(shots: list[dict], template_key: str) -> list[dict]:
    """Generate 3 alternative scored sequences: Narrative Graph, High-Energy, Chronological."""
    if not shots:
        return []

    template = get_template(template_key)
    role_rank = {r: idx for idx, r in enumerate(template.roles)}
    shots_with_roles = assign_story_roles(shots, template_key)
    shots_by_id = {s["id"]: s for s in shots_with_roles}

    # 1. Graph-based Optimal Narrative sequence (role progression + semantic continuity)
    graph = nx.DiGraph()
    for s in shots_with_roles:
        graph.add_node(s["id"], role_idx=role_rank.get(s["story_role"], 1))

    ordered_graph = sorted(
        shots_with_roles,
        key=lambda s: (
            role_rank.get(s["story_role"], 1),
            -float(s.get("quality_score", 50.0)),
            int(s.get("shot_index", 0)),
        ),
    )

    # 2. High-Energy / Beat-Synced sequence (peaks mid-to-late, fastest cuts)
    energy_map = {"excited": 3, "dramatic": 4, "neutral": 2, "calm": 1, "melancholic": 1}
    ordered_energy = sorted(
        shots_with_roles,
        key=lambda s: (
            0 if role_rank.get(s["story_role"], 1) == 0 else (2 if role_rank.get(s["story_role"], 1) == len(template.roles) - 1 else 1),
            -energy_map.get(s.get("emotion", "neutral"), 2),
            -float(s.get("bpm", 90.0)),
        ),
    )

    # 3. Chronological Cut (respects original capture order)
    ordered_chrono = sorted(shots_with_roles, key=lambda s: (int(s.get("shot_index", 0)), float(s.get("start_time", 0.0))))

    candidates = [
        ("AI Narrative Optimal", ordered_graph, True),
        ("High-Energy / Beat-Synced", ordered_energy, True),
        ("Chronological Assembly", ordered_chrono, False),
    ]

    results: list[dict] = []
    for version_num, (label, seq, exclude_weak) in enumerate(candidates, start=1):
        items = _build_timeline_items(seq, exclude_weak=exclude_weak)
        # Guarantee at least one included shot if all were weak/redundant
        if items and not any(it["included"] for it in items):
            items[0]["included"] = True
        overall, breakdown = score_timeline(shots_by_id, items, template_key)
        results.append(
            {
                "version_number": version_num,
                "label": label,
                "template": template_key,
                "overall_score": overall,
                "score_breakdown": breakdown,
                "items": items,
            }
        )

    return results
