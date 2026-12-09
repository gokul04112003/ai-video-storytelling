"""Low-resolution proxy preview renderer with transitions."""

from pathlib import Path
import cv2
import numpy as np


def _read_shot_frames(
    video_path: Path,
    keyframe_path: Path,
    start_time: float,
    end_time: float,
    target_fps: int,
    max_frames: int,
    size: tuple[int, int] = (480, 270),
) -> list[np.ndarray]:
    """Read frames for a shot segment, falling back to keyframe still if needed."""
    frames: list[np.ndarray] = []
    if video_path.exists():
        cap = cv2.VideoCapture(str(video_path))
        if cap.isOpened():
            src_fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
            if src_fps <= 0:
                src_fps = 24.0
            cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, start_time * 1000.0))
            step = max(1, int(round(src_fps / target_fps)))
            read_idx = 0
            while len(frames) < max_frames:
                pos_sec = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                if pos_sec > end_time and len(frames) > 0:
                    break
                ret, frame = cap.read()
                if not ret:
                    break
                if read_idx % step == 0:
                    frames.append(cv2.resize(frame, size))
                read_idx += 1
            cap.release()

    if not frames and keyframe_path.exists():
        img = cv2.imread(str(keyframe_path))
        if img is not None:
            resized = cv2.resize(img, size)
            frames = [resized.copy() for _ in range(max(6, min(max_frames, target_fps * 2)))]

    return frames


def _apply_visual_style(frame: np.ndarray, style: str) -> np.ndarray:
    """Apply lightweight OpenCV color grading to a frame."""
    if style == "noir_bw":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8)).apply(gray)
        return cv2.cvtColor(clahe, cv2.COLOR_GRAY2BGR)
    if style == "vintage_film":
        sepia = cv2.transform(
            frame,
            np.array([[0.131, 0.534, 0.272], [0.168, 0.686, 0.349], [0.189, 0.769, 0.393]], dtype=np.float32),
        )
        return np.clip(sepia, 0, 255).astype(np.uint8)
    if style == "teal_orange":
        out = frame.astype(np.float32)
        out[:, :, 0] = np.clip(out[:, :, 0] * 1.10 + 8, 0, 255)   # Cool blue boost
        out[:, :, 2] = np.clip(out[:, :, 2] * 1.12 + 10, 0, 255)  # Warm orange highlights
        return out.astype(np.uint8)
    if style == "vibrant_pop":
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.28, 0, 255)
        hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.06, 0, 255)
        return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    return frame


def render_proxy_video(
    output_path: Path,
    clip_specs: list[dict],
    target_fps: int = 12,
    size: tuple[int, int] = (480, 270),
    visual_style: str = "natural",
) -> Path:
    """Render an edited timeline sequence to a low-res proxy MP4 with transitions."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, float(target_fps), size)

    prev_tail: np.ndarray | None = None
    trans_frames = max(3, int(round(target_fps * 0.4)))

    for spec in clip_specs:
        if not spec.get("included", True):
            continue

        max_frames = max(6, int(round(spec["duration"] * target_fps)))
        frames = _read_shot_frames(
            video_path=Path(spec["video_path"]),
            keyframe_path=Path(spec["keyframe_path"]),
            start_time=spec["start_time"],
            end_time=spec["end_time"],
            target_fps=target_fps,
            max_frames=max_frames,
            size=size,
        )
        if not frames:
            continue

        transition = spec.get("transition_in", "cut")
        role_label = f"{spec.get('story_role', '')} | {transition.upper()}"

        # Apply transition from previous shot
        if transition == "fade":
            for i in range(trans_frames):
                alpha = (i + 1) / trans_frames
                blended = cv2.convertScaleAbs(frames[0], alpha=alpha, beta=0)
                writer.write(blended)
        elif transition in {"dissolve", "match-cut"} and prev_tail is not None:
            for i in range(trans_frames):
                alpha = (i + 1) / trans_frames
                blended = cv2.addWeighted(prev_tail, 1.0 - alpha, frames[0], alpha, 0)
                writer.write(blended)

        for frame in frames:
            annotated = _apply_visual_style(frame, visual_style)
            cv2.rectangle(annotated, (0, size[1] - 26), (size[0], size[1]), (15, 23, 42), -1)
            cv2.putText(
                annotated,
                role_label[:48],
                (10, size[1] - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (226, 232, 240),
                1,
                cv2.LINE_AA,
            )
            writer.write(annotated)

        prev_tail = frames[-1]

    writer.release()
    return output_path
