"""Audio decoding via PyAV, Whisper speech transcription, and beat/BPM analysis."""

from dataclasses import dataclass
from pathlib import Path
import sys
import wave
import av
import numpy as np
from scipy.signal import find_peaks

# Guard against broken torchvision builds when importing transformers
sys.modules.setdefault("torchvision", None)

_WHISPER_SINGLETON: tuple | None = None


@dataclass
class AudioAnalysisResult:
    """Analyzed audio features and speech transcript for a shot."""

    audio_type: str  # dialogue, music, ambient, silence
    bpm: float
    rms_energy: float
    transcript: str


def _get_whisper():
    """Load and cache Whisper tiny processor + model locally."""
    global _WHISPER_SINGLETON
    if _WHISPER_SINGLETON is not None:
        return _WHISPER_SINGLETON

    import torch
    from transformers import WhisperForConditionalGeneration, WhisperProcessor

    try:
        processor = WhisperProcessor.from_pretrained("openai/whisper-tiny", local_files_only=True)
        model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny", local_files_only=True)
    except Exception:
        processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
        model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")

    model.eval()
    _WHISPER_SINGLETON = (processor, model, torch)
    return _WHISPER_SINGLETON


def decode_audio_16k(media_path: Path) -> tuple[np.ndarray, int]:
    """Decode audio stream from video or audio file into 16kHz mono float32 PCM."""
    if not media_path.exists():
        return np.array([], dtype=np.float32), 16000

    try:
        container = av.open(str(media_path))
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            container.close()
            return np.array([], dtype=np.float32), 16000

        resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
        chunks: list[np.ndarray] = []
        for frame in container.decode(audio=0):
            for resampled in resampler.resample(frame):
                chunks.append(resampled.to_ndarray().flatten().astype(np.float32))
        container.close()
        if chunks:
            return np.concatenate(chunks), 16000
    except Exception:
        pass

    if media_path.suffix.lower() == ".wav":
        try:
            with wave.open(str(media_path), "rb") as wf:
                channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                sr = wf.getframerate()
                raw = wf.readframes(wf.getnframes())
            if sampwidth == 2:
                data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            else:
                data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
            if channels > 1:
                data = data.reshape(-1, channels).mean(axis=1)
            if sr != 16000 and len(data) > 0:
                new_len = int(len(data) * 16000 / sr)
                data = np.interp(np.linspace(0, len(data) - 1, new_len), np.arange(len(data)), data).astype(np.float32)
            return data, 16000
        except Exception:
            pass

    return np.array([], dtype=np.float32), 16000


def _estimate_bpm(seg: np.ndarray, sr: int) -> float:
    hop = max(1, int(sr * 0.05))
    if len(seg) <= hop * 8:
        return 0.0
    env = np.array([np.sqrt(np.mean(seg[i : i + hop] ** 2)) for i in range(0, len(seg) - hop, hop)])
    peaks, _ = find_peaks(env, distance=max(2, int(0.3 / 0.05)), prominence=max(0.01, float(np.std(env)) * 0.5))
    if len(peaks) >= 2:
        median_sec = float(np.median(np.diff(peaks) * 0.05))
        if median_sec > 0:
            return round(max(55.0, min(180.0, 60.0 / median_sec)), 1)
    return 0.0


def _transcribe_slices_whisper(slices: list[np.ndarray], sr: int = 16000) -> list[str]:
    """Run batched Whisper transcription over non-silent shot audio slices."""
    if not slices:
        return []
    try:
        processor, model, torch = _get_whisper()
    except Exception:
        return [""] * len(slices)

    results: list[str] = []
    batch_size = 6
    for i in range(0, len(slices), batch_size):
        batch = [s[: int(sr * 29.0)] for s in slices[i : i + batch_size]]
        inputs = processor(batch, sampling_rate=sr, return_tensors="pt")
        with torch.no_grad():
            ids = model.generate(
                inputs.input_features,
                max_new_tokens=72,
                no_repeat_ngram_size=3,
                repetition_penalty=1.18,
            )
        texts = processor.batch_decode(ids, skip_special_tokens=True)
        for txt in texts:
            cleaned = " ".join(txt.strip().split())
            # Filter pure hallucination artifacts on music/noise
            if cleaned.lower() in {"you", "thank you.", "thanks for watching.", "bye.", ".", "..."}:
                cleaned = ""
            results.append(cleaned)
    return results


def analyze_media_shots_audio(
    media_path: Path,
    shot_windows: list[tuple[float, float]],
    motion_hints: list[float],
    enable_whisper: bool = True,
) -> list[AudioAnalysisResult]:
    """Decode a media file's audio once and analyze + transcribe every shot window."""
    samples, sr = decode_audio_16k(media_path)
    if len(samples) == 0:
        return [
            AudioAnalysisResult(
                audio_type="music" if mh > 0.45 else "ambient",
                bpm=round(85.0 + mh * 65.0, 1),
                rms_energy=round(0.12 + mh * 0.35, 3),
                transcript="",
            )
            for mh in motion_hints
        ]

    segments: list[np.ndarray] = []
    speech_candidate_indices: list[int] = []
    speech_slices: list[np.ndarray] = []
    meta_list: list[tuple[str, float, float]] = []

    for idx, (start_t, end_t) in enumerate(shot_windows):
        s_idx = max(0, int(start_t * sr))
        e_idx = min(len(samples), int(end_t * sr))
        seg = samples[s_idx:e_idx] if e_idx > s_idx else np.array([], dtype=np.float32)
        segments.append(seg)

        if len(seg) < int(sr * 0.25):
            meta_list.append(("silence", 0.0, 0.0))
            continue

        rms = float(np.sqrt(np.mean(seg ** 2)))
        if rms < 0.008:
            meta_list.append(("silence", 0.0, round(rms, 4)))
            continue

        zcr = float(np.mean(np.abs(np.diff(np.signbit(seg).astype(np.int8)))))
        bpm = _estimate_bpm(seg, sr)

        if zcr > 0.045 and rms > 0.015:
            audio_type = "dialogue"
            if enable_whisper and len(seg) >= int(sr * 0.6):
                speech_candidate_indices.append(idx)
                speech_slices.append(seg)
        elif bpm >= 70.0 and rms > 0.02:
            audio_type = "music"
        else:
            audio_type = "ambient"

        meta_list.append((audio_type, bpm or 100.0, round(rms, 4)))

    transcripts = [""] * len(shot_windows)
    if enable_whisper and speech_slices:
        # Cap direct Whisper calls on huge videos to 36 speech shots for responsiveness
        capped_indices = speech_candidate_indices[:36]
        capped_slices = speech_slices[:36]
        transcribed = _transcribe_slices_whisper(capped_slices, sr=sr)
        for shot_pos, text in zip(capped_indices, transcribed):
            transcripts[shot_pos] = text

    results: list[AudioAnalysisResult] = []
    for idx, (atype, bpm, rms) in enumerate(meta_list):
        txt = transcripts[idx]
        if txt:
            atype = "dialogue"
        results.append(AudioAnalysisResult(audio_type=atype, bpm=bpm, rms_energy=rms, transcript=txt))
    return results


def analyze_audio_segment(
    media_path: Path,
    start_time: float = 0.0,
    end_time: float | None = None,
    motion_energy_hint: float = 0.2,
) -> AudioAnalysisResult:
    """Single-segment audio analyzer helper (e.g., for standalone audio tracks)."""
    samples, sr = decode_audio_16k(media_path)
    if len(samples) == 0:
        return AudioAnalysisResult(
            audio_type="music" if motion_energy_hint > 0.45 else "ambient",
            bpm=round(85.0 + motion_energy_hint * 65.0, 1),
            rms_energy=round(0.15 + motion_energy_hint * 0.4, 3),
            transcript="",
        )
    end_t = len(samples) / sr if end_time is None else end_time
    return analyze_media_shots_audio(media_path, [(start_time, end_t)], [motion_energy_hint], enable_whisper=False)[0]
