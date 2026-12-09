"""Scene captioning and object/activity tagging using BLIP vision-language model + CV cues."""

from dataclasses import dataclass
from pathlib import Path
import re
import sys
import cv2
import numpy as np
from PIL import Image

sys.modules.setdefault("torchvision", None)

_BLIP_SINGLETON: tuple | None = None
_STOPWORDS = {
    "a", "an", "the", "of", "in", "on", "at", "to", "with", "and", "is", "are",
    "for", "by", "from", "that", "this", "it", "there", "over", "under", "front",
}


@dataclass
class VisionCaptionResult:
    """Generated visual scene description, subject, and activity/object tags."""

    subject: str
    caption: str
    tags: list[str]


def _get_blip():
    """Load and cache BLIP image captioning processor and model."""
    global _BLIP_SINGLETON
    if _BLIP_SINGLETON is not None:
        return _BLIP_SINGLETON

    import torch
    from transformers import BlipForConditionalGeneration, BlipProcessor

    try:
        processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base", local_files_only=True)
        model = BlipForConditionalGeneration.from_pretrained(
            "Salesforce/blip-image-captioning-base", local_files_only=True
        )
    except Exception:
        processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
        model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")

    model.eval()
    _BLIP_SINGLETON = (processor, model, torch)
    return _BLIP_SINGLETON


def _blip_caption_images(keyframe_paths: list[Path]) -> list[str]:
    """Run batched greedy BLIP inference on keyframes to describe what is in each shot."""
    if not keyframe_paths:
        return []
    try:
        processor, model, torch = _get_blip()
    except Exception:
        return [""] * len(keyframe_paths)

    captions: list[str] = []
    batch_size = 8
    for i in range(0, len(keyframe_paths), batch_size):
        batch_paths = keyframe_paths[i : i + batch_size]
        pil_imgs: list[Image.Image] = []
        valid_indices: list[int] = []
        for idx, kp in enumerate(batch_paths):
            if kp.exists():
                try:
                    with Image.open(kp) as im:
                        pil_imgs.append(im.convert("RGB"))
                    valid_indices.append(idx)
                except Exception:
                    pass

        batch_out = [""] * len(batch_paths)
        if pil_imgs:
            inputs = processor(images=pil_imgs, return_tensors="pt", padding=True)
            with torch.no_grad():
                ids = model.generate(**inputs, max_new_tokens=24, num_beams=1)
            decoded = processor.batch_decode(ids, skip_special_tokens=True)
            for v_idx, text in zip(valid_indices, decoded):
                batch_out[v_idx] = " ".join(text.strip().split())
        captions.extend(batch_out)
    return captions


def _extract_keywords(text: str) -> list[str]:
    words = re.findall(r"[a-z]{3,}", text.lower())
    return [w for w in words if w not in _STOPWORDS][:6]


def _cv_fallback_caption(
    keyframe_path: Path,
    shot_type: str,
    camera_movement: str,
    faces_count: int,
    mean_brightness: float,
    motion_energy: float,
) -> str:
    palette_desc = "balanced lighting"
    if keyframe_path.exists():
        img = cv2.imread(str(keyframe_path))
        if img is not None:
            b, g, r = [float(np.mean(img[:, :, c])) for c in range(3)]
            if r > b + 18 and g > b + 8:
                palette_desc = "warm golden lighting"
            elif b > r + 18:
                palette_desc = "cool blue tones"
            elif g > r + 12 and g > b + 12:
                palette_desc = "green outdoor scenery"
    if faces_count >= 2:
        subj = "people interacting"
    elif faces_count == 1:
        subj = "a person on screen"
    else:
        subj = "a visual scene"
    motion = "active movement" if motion_energy > 0.35 else "steady framing"
    return f"{subj} in a {shot_type} {camera_movement} shot with {palette_desc} and {motion}"


def caption_keyframes_batch(shot_items: list[dict], use_blip: bool = True) -> list[VisionCaptionResult]:
    """Generate real BLIP scene descriptions, subjects, and tags for a list of shots."""
    if not shot_items:
        return []

    paths = [Path(item["keyframe_path"]) for item in shot_items]
    blip_texts = _blip_caption_images(paths) if use_blip else [""] * len(shot_items)

    results: list[VisionCaptionResult] = []
    for item, raw_blip in zip(shot_items, blip_texts):
        kp = Path(item["keyframe_path"])
        shot_type = item["shot_type"]
        camera_movement = item["camera_movement"]
        faces_count = int(item["faces_count"])
        mean_brightness = float(item["mean_brightness"])
        motion_energy = float(item["motion_energy"])

        tags: list[str] = [shot_type, camera_movement]
        if mean_brightness >= 155:
            tags.append("bright")
        elif mean_brightness <= 75:
            tags.append("low-light")
        else:
            tags.append("balanced-light")

        if kp.exists():
            img = cv2.imread(str(kp))
            if img is not None:
                b, g, r = [float(np.mean(img[:, :, c])) for c in range(3)]
                if r > b + 18 and g > b + 8:
                    tags.append("warm-tones")
                elif b > r + 18:
                    tags.append("cool-tones")
                elif g > r + 12 and g > b + 12:
                    tags.append("nature")

        if raw_blip:
            blip_kw = _extract_keywords(raw_blip)
            tags.extend(blip_kw)
            subject = " ".join(blip_kw[:3]) if blip_kw else "scene"
            caption = raw_blip[0].upper() + raw_blip[1:]
            if not caption.endswith("."):
                caption += "."
        else:
            caption = _cv_fallback_caption(
                kp, shot_type, camera_movement, faces_count, mean_brightness, motion_energy
            )
            subject = "people" if faces_count > 0 else "scene"

        if faces_count > 0:
            tags.append("person")
        if motion_energy > 0.4:
            tags.append("action")

        results.append(
            VisionCaptionResult(
                subject=subject,
                caption=caption,
                tags=list(dict.fromkeys(tags)),
            )
        )
    return results


def caption_keyframe(
    keyframe_path: Path,
    shot_type: str,
    camera_movement: str,
    faces_count: int,
    mean_brightness: float,
    motion_energy: float,
    use_blip: bool = True,
) -> VisionCaptionResult:
    """Single-keyframe wrapper around batched BLIP captioning."""
    return caption_keyframes_batch(
        [
            {
                "keyframe_path": str(keyframe_path),
                "shot_type": shot_type,
                "camera_movement": camera_movement,
                "faces_count": faces_count,
                "mean_brightness": mean_brightness,
                "motion_energy": motion_energy,
            }
        ],
        use_blip=use_blip,
    )[0]
