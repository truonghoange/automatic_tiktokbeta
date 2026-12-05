"""Multi-backend TTS engine: VOICEVOX (local JP), Edge-TTS, OpenAI TTS, and offline dry-run."""

from __future__ import annotations

import asyncio
import math
import struct
import wave
from pathlib import Path

import requests

from tiktok_auto.models import LanguageCode, SceneSpec
from tiktok_auto.policy_checker import estimate_scene_duration_sec

DEFAULT_VOICES: dict[LanguageCode, dict[str, str]] = {
    LanguageCode.JA: {
        "voicevox": "3",  # Zundamon (Normal) - mandatory credit: VOICEVOX:ずんだもん
        "kokoro": "jf_alpha",
        "supertonic": "F1",
        "edge_tts": "ja-JP-NanamiNeural",  # prototyping only (non-commercial ToS)
        "openai": "alloy",
    },
    LanguageCode.KO: {
        "supertonic": "M1",
        "edge_tts": "ko-KR-SunHiNeural",  # prototyping only (non-commercial ToS)
        "openai": "alloy",
    },
    LanguageCode.EN: {
        "kokoro": "af_heart",
        "supertonic": "M1",
        "edge_tts": "en-US-AndrewNeural",  # prototyping only (non-commercial ToS)
        "openai": "onyx",
    },
    LanguageCode.VI: {
        "edge_tts": "vi-VN-HoaiMyNeural",
        "openai": "alloy",
    },
}

VOICEVOX_SPEAKER_CREDITS: dict[int, str] = {
    0: "VOICEVOX:四国めたん",
    1: "VOICEVOX:ずんだもん",
    2: "VOICEVOX:四国めたん",
    3: "VOICEVOX:ずんだもん",
    4: "VOICEVOX:四国めたん",
    5: "VOICEVOX:ずんだもん",
    6: "VOICEVOX:四国めたん",
    7: "VOICEVOX:ずんだもん",
    22: "VOICEVOX:ずんだもん",
    36: "VOICEVOX:四国めたん",
}


def voicevox_required_credit(speaker_id: int) -> str:
    """Return the mandatory commercial attribution credit for common VOICEVOX speakers."""
    return VOICEVOX_SPEAKER_CREDITS.get(speaker_id, f"VOICEVOX (speaker_id={speaker_id})")


_SUPERTONIC_CACHE: object | None = None
SUPERTONIC_VALID_VOICES: set[str] = {"M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"}


def synthesize_supertonic(
    text: str,
    output_path: Path,
    language: LanguageCode,
    voice_name: str = "M1",
    speed: float = 1.0,
) -> Path:
    """Synthesize local commercial-friendly speech via Supertonic ONNX (supports ko/en/ja)."""
    global _SUPERTONIC_CACHE
    try:
        from supertonic import TTS
    except ImportError as exc:
        raise RuntimeError(
            "supertonic is not installed. Run: pip install supertonic soundfile"
        ) from exc

    if _SUPERTONIC_CACHE is None:
        _SUPERTONIC_CACHE = TTS(auto_download=True)
    tts = _SUPERTONIC_CACHE

    chosen_voice = voice_name if voice_name in SUPERTONIC_VALID_VOICES else DEFAULT_VOICES.get(
        language, {}
    ).get("supertonic", "F1")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    style = tts.get_voice_style(voice_name=chosen_voice)
    wav, _ = tts.synthesize(
        text=text,
        voice_style=style,
        total_steps=8,
        speed=speed,
        lang=language.value,
    )
    import numpy as np

    peak = float(np.max(np.abs(wav))) if wav.size else 0.0
    if peak > 1e-4:
        wav = wav * (0.85 / peak)
    tts.save_audio(wav, str(output_path))
    return output_path


def synthesize_kokoro(
    text: str,
    output_path: Path,
    language: LanguageCode,
    voice: str = "af_heart",
    speed: float = 1.0,
) -> Path:
    """Synthesize local Apache-2.0 speech via Kokoro-82M (supports en/ja; NOT Korean)."""
    if language == LanguageCode.KO:
        raise ValueError(
            "Kokoro-82M does not ship official Korean voice weights. "
            "Use provider='supertonic', 'openai', or Azure Speech S0 for Korean."
        )
    try:
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError as exc:
        raise RuntimeError(
            "kokoro or soundfile is not installed. Run: pip install kokoro soundfile"
        ) from exc

    lang_code = "j" if language == LanguageCode.JA else "a"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pipeline = KPipeline(lang_code=lang_code)
    chunks = [audio for _, _, audio in pipeline(text, voice=voice, speed=speed)]
    if not chunks:
        raise RuntimeError("Kokoro pipeline returned empty audio.")
    merged = np.concatenate(chunks)
    sf.write(str(output_path), merged, 24000)
    return output_path


def get_wav_duration_sec(wav_path: Path) -> float:
    """Read exact duration of a PCM WAV file."""
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return round(frames / float(rate), 3) if rate > 0 else 0.0


def synthesize_offline_mock(
    text: str,
    output_path: Path,
    duration_sec: float,
    sample_rate: int = 24000,
) -> Path:
    """Generate a lightweight, valid PCM WAV preview track matching estimated duration."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    n_samples = max(int(duration_sec * sample_rate), sample_rate)
    # Soft subtle cadence tone (very low volume) so audio stream is valid & non-silent
    freq = 220.0 + (sum(ord(c) for c in text[:24]) % 120)
    amplitude = 900  # gentle preview volume

    with wave.open(str(output_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            # Subtle pulse every 0.45s to simulate speech cadence
            t = i / sample_rate
            env = 0.5 + 0.5 * math.sin(2 * math.pi * 2.2 * t)
            sample = int(amplitude * env * math.sin(2 * math.pi * freq * t))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return output_path


def synthesize_voicevox(
    text: str,
    output_path: Path,
    speaker_id: int = 3,
    speed_scale: float = 1.0,
    base_url: str = "http://127.0.0.1:50021",
    timeout: int = 30,
) -> Path:
    """Synthesize Japanese speech via local VOICEVOX Engine HTTP API."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    query_resp = requests.post(
        f"{base_url}/audio_query",
        params={"text": text, "speaker": speaker_id},
        timeout=timeout,
    )
    query_resp.raise_for_status()
    query_json = query_resp.json()
    query_json["speedScale"] = speed_scale

    synth_resp = requests.post(
        f"{base_url}/synthesis",
        params={"speaker": speaker_id},
        json=query_json,
        timeout=timeout,
    )
    synth_resp.raise_for_status()
    output_path.write_bytes(synth_resp.content)
    return output_path


def synthesize_edge_tts(
    text: str,
    output_path: Path,
    voice: str,
    voice_speed: float = 1.0,
) -> Path:
    """Synthesize speech using edge-tts (requires `pip install edge-tts` + internet)."""
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("edge-tts is not installed. Run: pip install edge-tts") from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)
    rate_pct = int(round((voice_speed - 1.0) * 100))
    rate_str = f"{rate_pct:+d}%"

    async def _run() -> None:
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate_str)
        await comm.save(str(output_path))

    asyncio.run(_run())
    return output_path


def synthesize_openai_tts(
    text: str,
    output_path: Path,
    voice: str = "alloy",
    model: str = "gpt-4o-mini-tts",
    speed: float = 1.0,
) -> Path:
    """Synthesize speech using OpenAI TTS API (requires OPENAI_API_KEY)."""
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("openai package is not installed. Run: pip install openai") from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)
    client = OpenAI()
    with client.audio.speech.with_streaming_response.create(
        model=model,
        voice=voice,
        input=text,
        speed=speed,
        response_format="wav",
    ) as response:
        response.stream_to_file(output_path)
    return output_path


def synthesize_scene_audio(
    scene: SceneSpec,
    language: LanguageCode,
    output_dir: Path,
    provider: str = "offline_mock",
    voice: str | None = None,
    voice_speed: float = 1.0,
    voicevox_url: str = "http://127.0.0.1:50021",
) -> tuple[Path, float]:
    """Synthesize audio for one scene and return (audio_path, duration_sec)."""
    est_dur = estimate_scene_duration_sec(scene, language, voice_speed=voice_speed)
    selected_voice = voice or DEFAULT_VOICES.get(language, {}).get(provider, "alloy")

    if provider == "offline_mock":
        out = output_dir / f"{scene.scene_id}.wav"
        synthesize_offline_mock(scene.narration, out, duration_sec=est_dur)
        return out, get_wav_duration_sec(out)

    if provider == "voicevox":
        out = output_dir / f"{scene.scene_id}.wav"
        speaker_id = int(selected_voice) if str(selected_voice).isdigit() else 3
        synthesize_voicevox(
            scene.narration,
            out,
            speaker_id=speaker_id,
            speed_scale=voice_speed,
            base_url=voicevox_url,
        )
        return out, get_wav_duration_sec(out)

    if provider == "supertonic":
        out = output_dir / f"{scene.scene_id}.wav"
        synthesize_supertonic(
            scene.narration,
            out,
            language=language,
            voice_name=selected_voice,
            speed=voice_speed,
        )
        return out, get_wav_duration_sec(out)

    if provider == "kokoro":
        out = output_dir / f"{scene.scene_id}.wav"
        synthesize_kokoro(
            scene.narration,
            out,
            language=language,
            voice=selected_voice,
            speed=voice_speed,
        )
        return out, get_wav_duration_sec(out)

    if provider == "edge_tts":
        out = output_dir / f"{scene.scene_id}.mp3"
        synthesize_edge_tts(scene.narration, out, voice=selected_voice, voice_speed=voice_speed)
        return out, est_dur

    if provider == "openai":
        out = output_dir / f"{scene.scene_id}.wav"
        synthesize_openai_tts(scene.narration, out, voice=selected_voice, speed=voice_speed)
        return out, get_wav_duration_sec(out)

    raise ValueError(f"Unsupported TTS provider: {provider}")
