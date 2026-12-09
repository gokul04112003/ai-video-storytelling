"""Voiceover TTS synthesis supporting Tamil, English, and Tanglish in Male/Female voices."""

import asyncio
import base64
from pathlib import Path
import platform
import re
import struct
import subprocess
import wave
import numpy as np

# Both Tamil and Tanglish use Tamil Neural TTS so Tamil words in Tanglish are pronounced naturally!
_EDGE_VOICES = {
    ("english", "female"): "en-US-AriaNeural",
    ("english", "male"): "en-US-GuyNeural",
    ("tamil", "female"): "ta-IN-PallaviNeural",
    ("tamil", "male"): "ta-IN-ValluvarNeural",
    ("tanglish", "female"): "ta-IN-PallaviNeural",
    ("tanglish", "male"): "ta-IN-ValluvarNeural",
}

_TANGLISH_PHONETIC_MAP = {
    "vanakkam": "வணக்கம்",
    "namma": "நம்ம",
    "indha": "இந்த",
    "andha": "அந்த",
    "irundhu": "இருந்து",
    "irukku": "இருக்கு",
    "irukkom": "இருக்கோம்",
    "aagudhu": "ஆகுது",
    "aayirukku": "ஆயிருக்கு",
    "aduthadhaa": "அடுத்ததா",
    "aduthu": "அடுத்து",
    "ippo": "இப்போ",
    "inga": "இங்க",
    "anga": "அங்க",
    "makkal": "மக்கள்",
    "pakkurom": "பார்க்குறோம்",
    "pakkalam": "பார்க்கலாம்",
    "kaattudhu": "காட்டுது",
    "solradhu": "சொல்றது",
    "solraanga": "சொல்றாங்க",
    "pesuraanga": "பேசுறாங்க",
    "mudiyudhu": "முடியுது",
    "mudiyum": "முடியும்",
    "nadandhu": "நடந்து",
    "poranga": "போறாங்க",
    "varudhu": "வருது",
    "nalla": "நல்லா",
    "theriyudhu": "தெரியுது",
    "oru": "ஒரு",
    "rendu": "ரெண்டு",
    "ella": "எல்லா",
    "kadhai": "கதை",
    "kaatchi": "காட்சி",
    "aanaa": "ஆனா",
    "adhanaala": "அதனால",
    "kooda": "கூட",
    "pannudhu": "பண்ணுது",
    "pannirukkom": "பண்ணிருக்கோம்",
    "pannalam": "பண்ணலாம்",
    "azhagaa": "அழகா",
    "veetla": "வீட்ல",
    "veliya": "வெளிய",
    "kadasilaa": "கடைசில",
    "mothamaa": "மொத்தமா",
    "serndhu": "சேர்ந்து",
}

_VOICE_PREVIEW_SAMPLES = {
    "english": "Hello! This is a preview of your English AI storyteller voice.",
    "tamil": "வணக்கம்! இது உங்கள் தமிழ் கதை சொல்லும் குரலின் முன்னோட்டம்.",
    "tanglish": "Vanakkam! Namma Tanglish AI storyteller voice eppadi irukku-nu ippo neenga kekkalam.",
}


def tanglish_to_speech_text(text: str) -> str:
    """Convert Romanized Tamil tokens in Tanglish to Tamil script so Tamil Neural TTS speaks naturally."""
    out = text
    # Handle hyphenated Tanglish case suffixes like video-la, story-oda, clip-kku
    out = re.sub(r"\b([A-Za-z0-9]+)-la\b", r"\1 ல", out, flags=re.IGNORECASE)
    out = re.sub(r"\b([A-Za-z0-9]+)-oda\b", r"\1 ஓட", out, flags=re.IGNORECASE)
    out = re.sub(r"\b([A-Za-z0-9]+)-kku\b", r"\1 க்கு", out, flags=re.IGNORECASE)
    out = re.sub(r"\b([A-Za-z0-9]+)-aa\b", r"\1 ஆ", out, flags=re.IGNORECASE)
    out = re.sub(r"\b([A-Za-z0-9]+)-nu\b", r"\1 னு", out, flags=re.IGNORECASE)
    out = re.sub(r"\b([A-Za-z0-9]+)-um\b", r"\1 உம்", out, flags=re.IGNORECASE)

    for roman, tamil in _TANGLISH_PHONETIC_MAP.items():
        out = re.sub(rf"\b{roman}\b", tamil, out, flags=re.IGNORECASE)
    return out


def _write_fallback_wav(output_path: Path, duration_sec: float = 2.0, sr: int = 16000) -> Path:
    """Create a clean soft-tone WAV fallback when OS/neural TTS is unavailable."""
    n_samples = max(sr, int(sr * max(1.0, min(duration_sec, 10.0))))
    t = np.linspace(0, n_samples / sr, n_samples, endpoint=False)
    envelope = np.exp(-3.0 * t)
    signal = 0.05 * envelope * np.sin(2 * np.pi * 523.25 * t)
    pcm = (signal * 32767).astype(np.int16)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(pcm)}h", *pcm))
    return output_path


async def _run_edge_tts(text: str, voice: str, output_mp3: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(output_mp3))


def _synthesize_edge_tts(spoken_text: str, language: str, voice_gender: str, mp3_path: Path) -> Path | None:
    """Run Microsoft Neural TTS for English, Tamil, and Tanglish Male/Female voices."""
    voice = _EDGE_VOICES.get((language.lower(), voice_gender.lower()), "en-US-AriaNeural")
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(asyncio.run, _run_edge_tts(spoken_text, voice, mp3_path)).result(timeout=35)
        else:
            asyncio.run(_run_edge_tts(spoken_text, voice, mp3_path))

        if mp3_path.exists() and mp3_path.stat().st_size > 200:
            return mp3_path
    except Exception:
        mp3_path.unlink(missing_ok=True)
    return None


def _synthesize_windows_sapi(clean_text: str, output_wav: Path, rate: int = 0, voice_gender: str = "female") -> Path | None:
    """Offline Windows System.Speech synthesis with Male/Female hint."""
    if platform.system() != "Windows":
        return None
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    txt_file = output_wav.with_suffix(".tts.txt")
    txt_file.write_text(clean_text, encoding="utf-8")
    gender_enum = "Male" if voice_gender.lower() == "male" else "Female"
    ps_script = (
        "Add-Type -AssemblyName System.Speech\n"
        "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer\n"
        f"try {{ $synth.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::{gender_enum}) }} catch {{}}\n"
        f"$synth.Rate = {max(-5, min(5, int(rate)))}\n"
        f"$text = [System.IO.File]::ReadAllText('{txt_file.as_posix()}', [System.Text.Encoding]::UTF8)\n"
        f"$synth.SetOutputToWaveFile('{output_wav.as_posix()}')\n"
        "$synth.Speak($text)\n"
        "$synth.Dispose()\n"
    )
    encoded = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-EncodedCommand", encoded],
            capture_output=True,
            text=True,
            timeout=45,
        )
        if res.returncode == 0 and output_wav.exists() and output_wav.stat().st_size > 44:
            return output_wav
    except Exception:
        pass
    finally:
        txt_file.unlink(missing_ok=True)
    return None


def synthesize_narration_audio(
    narration_text: str,
    output_stem: Path,
    language: str = "english",
    voice_gender: str = "female",
    rate: int = 0,
) -> Path:
    """Synthesize spoken voiceover (neural MP3 via edge-tts, offline SAPI WAV fallback)."""
    clean_text = " ".join(narration_text.strip().split())
    if not clean_text:
        return _write_fallback_wav(output_stem.with_suffix(".wav"))

    spoken_text = tanglish_to_speech_text(clean_text) if language.lower() == "tanglish" else clean_text

    mp3_path = output_stem.with_suffix(".mp3")
    neural_result = _synthesize_edge_tts(spoken_text, language, voice_gender, mp3_path)
    if neural_result is not None:
        return neural_result

    wav_path = output_stem.with_suffix(".wav")
    sapi_result = _synthesize_windows_sapi(clean_text, wav_path, rate=rate, voice_gender=voice_gender)
    if sapi_result is not None:
        return sapi_result

    return _write_fallback_wav(wav_path, duration_sec=max(2.0, len(clean_text.split()) * 0.35))


def synthesize_voice_preview(language: str, voice_gender: str, output_stem: Path) -> Path:
    """Synthesize a short sample audio clip for the selected language & voice gender."""
    sample = _VOICE_PREVIEW_SAMPLES.get(language.lower(), _VOICE_PREVIEW_SAMPLES["english"])
    return synthesize_narration_audio(sample, output_stem, language=language, voice_gender=voice_gender)


def synthesize_narration_wav(narration_text: str, output_path: Path, rate: int = 0) -> Path:
    """Backward-compatible helper returning a WAV voiceover path for existing timeline routes."""
    clean_text = " ".join(narration_text.strip().split())
    if not clean_text:
        return _write_fallback_wav(output_path)

    sapi_result = _synthesize_windows_sapi(clean_text, output_path, rate=rate, voice_gender="female")
    if sapi_result is not None:
        return sapi_result
    return _write_fallback_wav(output_path, duration_sec=max(2.0, len(clean_text.split()) * 0.35))
