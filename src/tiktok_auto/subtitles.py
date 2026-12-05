"""SRT and TikTok-safe stylized ASS subtitle generation (+ optional faster-whisper)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from tiktok_auto.fonts import ass_font_name
from tiktok_auto.models import LanguageCode, SceneSpec


@dataclass
class SubtitleCue:
    index: int
    start_sec: float
    end_sec: float
    text: str


def format_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def format_ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    hours, rem = divmod(cs_total, 360_000)
    minutes, rem = divmod(rem, 6_000)
    secs, cs = divmod(rem, 100)
    return f"{hours:d}:{minutes:02d}:{secs:02d}.{cs:02d}"


def split_caption_chunks(text: str, language: LanguageCode) -> list[str]:
    """Split narration text into readable telop/subtitle chunks for 9:16 mobile screens."""
    cleaned = re.sub(r"\s+", " ", text.strip())
    if not cleaned:
        return []

    if language == LanguageCode.JA:
        max_chars = 16
        parts = re.split(r"(?<=[。！？、])", cleaned)
        chunks: list[str] = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            while len(part) > max_chars:
                chunks.append(part[:max_chars])
                part = part[max_chars:]
            if part:
                chunks.append(part)
        return chunks

    if language == LanguageCode.KO:
        max_chars = 18
        words = cleaned.split(" ")
        chunks = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if len(candidate) <= max_chars or not current:
                current = candidate
            else:
                chunks.append(current)
                current = word
        if current:
            chunks.append(current)
        return chunks

    # Latin-script languages (EN, VI, DE, FR, PT, ES): ~4-6 words or <=28 chars
    max_chars = 28
    words = cleaned.split(" ")
    chunks = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            chunks.append(current)
            current = word
    if current:
        chunks.append(current)
    return chunks


def build_cues_from_scenes(
    scenes: list[SceneSpec],
    scene_durations: dict[str, float],
    language: LanguageCode,
) -> list[SubtitleCue]:
    """Build evenly weighted subtitle cues across scenes based on scene durations."""
    cues: list[SubtitleCue] = []
    cursor = 0.0
    idx = 1

    for scene in scenes:
        dur = float(scene_durations[scene.scene_id])
        chunks = split_caption_chunks(scene.narration, language)
        if not chunks:
            cursor += dur
            continue

        weights = [max(len(c), 1) for c in chunks]
        total_weight = sum(weights)
        usable_dur = max(dur - 0.15, 0.5)
        local_cursor = cursor

        for chunk, weight in zip(chunks, weights):
            chunk_dur = usable_dur * (weight / total_weight)
            cues.append(
                SubtitleCue(
                    index=idx,
                    start_sec=round(local_cursor, 3),
                    end_sec=round(local_cursor + chunk_dur, 3),
                    text=chunk,
                )
            )
            local_cursor += chunk_dur
            idx += 1

        cursor += dur

    return cues


def write_srt(cues: list[SubtitleCue], output_path: Path) -> Path:
    """Write standard UTF-8 SRT file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for cue in cues:
        lines.append(str(cue.index))
        lines.append(f"{format_srt_time(cue.start_sec)} --> {format_srt_time(cue.end_sec)}")
        lines.append(cue.text)
        lines.append("")
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def write_ass(
    cues: list[SubtitleCue],
    output_path: Path,
    language: LanguageCode,
    play_res_x: int = 1080,
    play_res_y: int = 1920,
) -> Path:
    """Write TikTok-safe 9:16 ASS subtitle file (positioned above bottom UI overlay)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    font = ass_font_name(language)
    font_size = 64 if language in {LanguageCode.JA, LanguageCode.KO} else 60

    header = "\n".join(
        [
            "[Script Info]",
            "ScriptType: v4.00+",
            f"PlayResX: {play_res_x}",
            f"PlayResY: {play_res_y}",
            "WrapStyle: 2",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            (
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
                "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
                "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
                "Alignment, MarginL, MarginR, MarginV, Encoding"
            ),
            (
                f"Style: Default,{font},{font_size},&H00FFFFFF,&H0000D7FF,"
                "&H00121212,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,90,150,350,1"
            ),
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]
    )

    events: list[str] = []
    for cue in cues:
        escaped = cue.text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")
        events.append(
            f"Dialogue: 0,{format_ass_time(cue.start_sec)},{format_ass_time(cue.end_sec)},"
            f"Default,,0,0,0,,{{\\fad(90,70)}}{escaped}"
        )

    output_path.write_text(header + "\n" + "\n".join(events) + "\n", encoding="utf-8")
    return output_path


def transcribe_with_faster_whisper(
    audio_path: Path,
    language: LanguageCode,
    model_size: str = "small",
    device: str = "cpu",
    compute_type: str = "int8",
) -> list[SubtitleCue]:
    """Generate timestamped subtitle cues directly from audio via faster-whisper."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Run: pip install faster-whisper"
        ) from exc

    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments, _ = model.transcribe(
        str(audio_path),
        language=language.value,
        vad_filter=True,
        word_timestamps=True,
    )

    cues: list[SubtitleCue] = []
    idx = 1
    for seg in segments:
        text = seg.text.strip()
        if not text:
            continue
        cues.append(
            SubtitleCue(
                index=idx,
                start_sec=round(float(seg.start), 3),
                end_sec=round(float(seg.end), 3),
                text=text,
            )
        )
        idx += 1
    return cues
