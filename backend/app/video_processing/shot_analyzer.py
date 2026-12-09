"""Shot attribute and visual quality analysis using OpenCV."""

from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np

_FACE_CASCADE_PATH = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
_FACE_CASCADE = cv2.CascadeClassifier(str(_FACE_CASCADE_PATH)) if _FACE_CASCADE_PATH.exists() else None


@dataclass
class ShotVisualMetrics:
    """Computed shot attributes and quality scores."""

    shot_type: str
    camera_movement: str
    blur_score: float
    exposure_score: float
    shakiness_score: float
    faces_count: int
    quality_score: float
    is_weak: bool
    weak_reason: str
    mean_brightness: float
    motion_energy: float


def analyze_shot_frames(frames: list[np.ndarray]) -> ShotVisualMetrics:
    """Compute blur, exposure, shakiness, face presence, shot type, and motion."""
    if not frames:
        return ShotVisualMetrics(
            shot_type="medium",
            camera_movement="static",
            blur_score=50.0,
            exposure_score=50.0,
            shakiness_score=10.0,
            faces_count=0,
            quality_score=55.0,
            is_weak=False,
            weak_reason="",
            mean_brightness=128.0,
            motion_energy=0.1,
        )

    gray_frames = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
    mid_gray = gray_frames[len(gray_frames) // 2]
    h, w = mid_gray.shape[:2]
    frame_area = max(1, h * w)

    # 1. Sharpness / Blur score via Variance of Laplacian
    lap_vars = [float(cv2.Laplacian(g, cv2.CV_64F).var()) for g in gray_frames]
    mean_lap = float(np.mean(lap_vars))
    blur_score = round(min(100.0, (mean_lap / 250.0) * 100.0), 1)

    # 2. Exposure score (ideal mean luma around 95..165)
    mean_brightness = float(np.mean([float(np.mean(g)) for g in gray_frames]))
    dist_from_ideal = abs(mean_brightness - 130.0)
    exposure_score = round(max(0.0, min(100.0, 100.0 - (dist_from_ideal / 130.0) * 100.0)), 1)

    # 3. Motion energy & camera shakiness (high-frequency jitter in frame diffs)
    diffs: list[float] = []
    for i in range(1, len(gray_frames)):
        diff = cv2.absdiff(gray_frames[i - 1], gray_frames[i])
        diffs.append(float(np.mean(diff)))

    mean_diff = float(np.mean(diffs)) if diffs else 0.0
    diff_std = float(np.std(diffs)) if len(diffs) > 1 else 0.0
    motion_energy = round(min(1.0, mean_diff / 35.0), 3)
    shakiness_score = round(min(100.0, (diff_std / 14.0) * 100.0), 1)

    if mean_diff < 2.8:
        camera_movement = "static"
    elif diff_std < 4.5:
        camera_movement = "pan"
    else:
        camera_movement = "dynamic"

    # 4. Face detection on middle frame
    faces_count = 0
    max_face_ratio = 0.0
    if _FACE_CASCADE is not None and not _FACE_CASCADE.empty():
        faces = _FACE_CASCADE.detectMultiScale(mid_gray, scaleFactor=1.15, minNeighbors=4, minSize=(20, 20))
        faces_count = int(len(faces))
        if faces_count > 0:
            max_face_ratio = max((fw * fh) / frame_area for (_, _, fw, fh) in faces)

    # 5. Shot type heuristic
    edges = cv2.Canny(mid_gray, 60, 150)
    edge_density = float(np.mean(edges > 0))
    if max_face_ratio >= 0.07:
        shot_type = "close-up"
    elif max_face_ratio >= 0.015 or (faces_count > 0 and edge_density < 0.14):
        shot_type = "medium"
    else:
        shot_type = "wide"

    # 6. Composite quality score and weak-clip flagging
    steadiness = max(0.0, 100.0 - shakiness_score)
    quality_score = round(0.40 * blur_score + 0.35 * exposure_score + 0.25 * steadiness, 1)

    weak_reasons: list[str] = []
    if blur_score < 20.0:
        weak_reasons.append("Soft/blurry focus")
    if exposure_score < 28.0:
        weak_reasons.append("Under/over-exposed")
    if shakiness_score > 68.0:
        weak_reasons.append("High camera shake")

    return ShotVisualMetrics(
        shot_type=shot_type,
        camera_movement=camera_movement,
        blur_score=blur_score,
        exposure_score=exposure_score,
        shakiness_score=shakiness_score,
        faces_count=faces_count,
        quality_score=quality_score,
        is_weak=len(weak_reasons) > 0,
        weak_reason="; ".join(weak_reasons),
        mean_brightness=round(mean_brightness, 1),
        motion_energy=motion_energy,
    )
