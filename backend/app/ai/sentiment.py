"""Multimodal sentiment and emotion extraction from speech and visual cues."""

from dataclasses import dataclass


@dataclass
class EmotionResult:
    """Extracted emotional tone and arousal score (0..1)."""

    emotion: str
    arousal: float


_POSITIVE_WORDS = {"love", "amazing", "happy", "joy", "excited", "beautiful", "win", "great", "celebrate"}
_DRAMATIC_WORDS = {"danger", "storm", "shock", "secret", "urgent", "climax", "intense", "fear", "crisis"}
_CALM_WORDS = {"quiet", "peace", "sunset", "morning", "gentle", "calm", "soft", "walk", "memory"}


def extract_emotion(
    transcript: str,
    caption: str,
    motion_energy: float,
    mean_brightness: float,
    audio_type: str,
) -> EmotionResult:
    """Combine lexical cues with visual energy and lighting to infer shot emotion."""
    tokens = set((transcript + " " + caption).lower().split())

    pos_hits = len(tokens & _POSITIVE_WORDS)
    dramatic_hits = len(tokens & _DRAMATIC_WORDS)
    calm_hits = len(tokens & _CALM_WORDS)

    arousal = min(1.0, max(0.05, 0.55 * motion_energy + (0.25 if audio_type == "music" else 0.1)))

    if dramatic_hits > 0 or (motion_energy > 0.5 and mean_brightness < 95):
        emotion = "dramatic"
        arousal = max(arousal, 0.78)
    elif pos_hits > 0 or (motion_energy > 0.35 and mean_brightness >= 120):
        emotion = "excited"
        arousal = max(arousal, 0.7)
    elif mean_brightness < 75 and motion_energy < 0.25:
        emotion = "melancholic"
        arousal = min(arousal, 0.4)
    elif calm_hits > 0 or motion_energy < 0.2:
        emotion = "calm"
        arousal = min(arousal, 0.35)
    else:
        emotion = "neutral"

    return EmotionResult(emotion=emotion, arousal=round(arousal, 3))
