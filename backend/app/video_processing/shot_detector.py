"""Shot boundary detection and keyframe extraction using OpenCV."""

from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np


@dataclass
class DetectedShot:
    """Raw shot segment detected inside a video clip."""

    shot_index: int
    start_time: float
    end_time: float
    duration_sec: float
    keyframe_path: str
    sampled_frames: list[np.ndarray]


def inspect_video_metadata(video_path: Path) -> dict[str, float | int]:
    """Read FPS, resolution, frame count, and duration of a video file."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {"fps": 24.0, "width": 0, "height": 0, "frame_count": 0, "duration_sec": 0.0}

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    if fps <= 0:
        fps = 24.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    cap.release()

    duration_sec = round(frame_count / fps, 2) if frame_count > 0 else 0.0
    return {
        "fps": round(fps, 2),
        "width": width,
        "height": height,
        "frame_count": frame_count,
        "duration_sec": duration_sec,
    }


def detect_shots_and_extract_keyframes(
    video_path: Path,
    keyframe_dir: Path,
    asset_id: str,
    starting_index: int = 1,
    hist_threshold: float = 0.42,
    min_shot_sec: float = 1.5,
) -> list[DetectedShot]:
    """Detect shot boundaries via HSV histogram delta and save middle keyframes."""
    keyframe_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return []

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    if fps <= 0:
        fps = 24.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration_sec = total_frames / fps if total_frames > 0 else 0.0

    sample_step = max(1, int(round(fps * 0.25)))  # Sample ~4 frames per second
    sampled: list[tuple[float, np.ndarray, np.ndarray]] = []

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % sample_step == 0:
            small = cv2.resize(frame, (320, 180))
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            sampled.append((frame_idx / fps, small, hist))
        frame_idx += 1

    cap.release()

    if not sampled:
        return []

    if duration_sec <= 0:
        duration_sec = max(1.0, len(sampled) * 0.25)

    # Identify cut timestamps using Bhattacharyya histogram distance
    boundaries: list[float] = [0.0]
    for i in range(1, len(sampled)):
        prev_t, _, prev_hist = sampled[i - 1]
        curr_t, _, curr_hist = sampled[i]
        dist = cv2.compareHist(prev_hist, curr_hist, cv2.HISTCMP_BHATTACHARYYA)
        if dist >= hist_threshold and (curr_t - boundaries[-1]) >= min_shot_sec:
            boundaries.append(round(curr_t, 2))

    # If a long clip has no hard cuts, divide into natural ~6s segments so story engine can sequence beats
    if len(boundaries) == 1 and duration_sec > 7.5:
        step = max(4.0, round(duration_sec / min(4, int(duration_sec // 4)), 2))
        t = step
        while duration_sec - t >= 2.0:
            boundaries.append(round(t, 2))
            t += step

    boundaries.append(round(duration_sec, 2))

    shots: list[DetectedShot] = []
    for idx in range(len(boundaries) - 1):
        start_t = boundaries[idx]
        end_t = boundaries[idx + 1]
        shot_dur = round(max(0.5, end_t - start_t), 2)
        shot_frames = [f for t, f, _ in sampled if start_t <= t <= end_t]
        if not shot_frames:
            shot_frames = [sampled[min(len(sampled) - 1, idx)][1]]

        mid_frame = shot_frames[len(shot_frames) // 2]
        shot_num = starting_index + idx
        kf_path = keyframe_dir / f"{asset_id}_shot_{shot_num:03d}.jpg"
        cv2.imwrite(str(kf_path), mid_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 88])

        shots.append(
            DetectedShot(
                shot_index=shot_num,
                start_time=start_t,
                end_time=end_t,
                duration_sec=shot_dur,
                keyframe_path=str(kf_path),
                sampled_frames=shot_frames,
            )
        )

    return shots
