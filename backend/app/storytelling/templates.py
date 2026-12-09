"""Narrative templates, story role definitions, and visual color-grade styles."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NarrativeTemplate:
    """Ordered story roles, pacing profile, and preferred visual characteristics."""

    key: str
    name: str
    description: str
    vibe: str
    default_tone: str
    roles: list[str]
    preferred_shot_types: dict[str, str]


TEMPLATES: dict[str, NarrativeTemplate] = {
    "intro_buildup_climax_resolution": NarrativeTemplate(
        key="intro_buildup_climax_resolution",
        name="Classic Cinema Arc",
        description="Intro -> Build-up -> Climax -> Resolution",
        vibe="Balanced theatrical storytelling with emotional rise and calm finish.",
        default_tone="cinematic",
        roles=["Intro", "Build-up", "Climax", "Resolution"],
        preferred_shot_types={"Intro": "wide", "Build-up": "medium", "Climax": "close-up", "Resolution": "wide"},
    ),
    "vlog": NarrativeTemplate(
        key="vlog",
        name="Creator Vlog",
        description="Hook -> Setup -> Highlights -> Outro",
        vibe="Personal, conversational flow opening with an immediate hook.",
        default_tone="vlog",
        roles=["Hook", "Setup", "Highlights", "Outro"],
        preferred_shot_types={"Hook": "close-up", "Setup": "medium", "Highlights": "wide", "Outro": "close-up"},
    ),
    "documentary": NarrativeTemplate(
        key="documentary",
        name="Investigative Documentary",
        description="Context -> Investigation -> Turning Point -> Conclusion",
        vibe="Journalistic clarity pairing wide context with speaker insights.",
        default_tone="documentary",
        roles=["Context", "Investigation", "Turning Point", "Conclusion"],
        preferred_shot_types={"Context": "wide", "Investigation": "medium", "Turning Point": "close-up", "Conclusion": "wide"},
    ),
    "travel": NarrativeTemplate(
        key="travel",
        name="Wanderlust Travel Film",
        description="Arrival -> Exploration -> Peak Experience -> Reflection",
        vibe="Scenic progression from arrival vistas to personal cultural moments.",
        default_tone="poetic",
        roles=["Arrival", "Exploration", "Peak Experience", "Reflection"],
        preferred_shot_types={"Arrival": "wide", "Exploration": "medium", "Peak Experience": "wide", "Reflection": "close-up"},
    ),
    "event_highlights": NarrativeTemplate(
        key="event_highlights",
        name="Event Highlights Reel",
        description="Opening -> Crowd & Energy -> Main Moment -> Finale",
        vibe="Upbeat crowd momentum building to the headline moment.",
        default_tone="vlog",
        roles=["Opening", "Crowd & Energy", "Main Moment", "Finale"],
        preferred_shot_types={"Opening": "wide", "Crowd & Energy": "medium", "Main Moment": "close-up", "Finale": "wide"},
    ),
    "cinematic_trailer": NarrativeTemplate(
        key="cinematic_trailer",
        name="Movie Trailer Cut",
        description="Teaser -> Rising Tension -> Hero Reveal -> Title Drop",
        vibe="High-drama quick cuts escalating toward an intense reveal.",
        default_tone="cinematic",
        roles=["Teaser", "Rising Tension", "Hero Reveal", "Title Drop"],
        preferred_shot_types={"Teaser": "wide", "Rising Tension": "medium", "Hero Reveal": "close-up", "Title Drop": "wide"},
    ),
    "music_montage": NarrativeTemplate(
        key="music_montage",
        name="Beat-Synced Montage",
        description="Atmosphere -> Rhythm Drop -> Peak Montage -> Fade Out",
        vibe="Rhythm-first visual montage locked to tempo and motion energy.",
        default_tone="poetic",
        roles=["Atmosphere", "Rhythm Drop", "Peak Montage", "Fade Out"],
        preferred_shot_types={"Atmosphere": "wide", "Rhythm Drop": "medium", "Peak Montage": "close-up", "Fade Out": "wide"},
    ),
    "social_reel": NarrativeTemplate(
        key="social_reel",
        name="Short-Form Viral Reel",
        description="Scroll-Stopper -> Story Core -> Payoff -> Call-to-Action",
        vibe="Snappy pacing designed to hook viewers in the first 3 seconds.",
        default_tone="vlog",
        roles=["Scroll-Stopper", "Story Core", "Payoff", "Call-to-Action"],
        preferred_shot_types={"Scroll-Stopper": "close-up", "Story Core": "medium", "Payoff": "close-up", "Call-to-Action": "medium"},
    ),
}


VISUAL_STYLES: dict[str, dict[str, str]] = {
    "natural": {"name": "Natural True-Color", "description": "Original camera colors with clean contrast"},
    "teal_orange": {"name": "Cinema Teal & Orange", "description": "Warm skin highlights with cool cinematic shadows"},
    "vintage_film": {"name": "35mm Vintage Film", "description": "Warm nostalgic grain and soft sepia tone"},
    "noir_bw": {"name": "Noir Monochrome", "description": "High-contrast black-and-white dramatic grade"},
    "vibrant_pop": {"name": "Vibrant Travel Pop", "description": "Punchy saturation and crisp daylight contrast"},
}


def get_template(template_key: str) -> NarrativeTemplate:
    """Return requested template or fall back to Classic Cinema Arc."""
    return TEMPLATES.get(template_key, TEMPLATES["intro_buildup_climax_resolution"])
