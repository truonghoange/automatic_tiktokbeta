"""High-craft sub-pixel motion compositor: zero-jitter camera motion, animated HUD,
audio-reactive visualizer, smooth cross-scene transitions, and animated charts."""

from __future__ import annotations

import math
import subprocess
import wave
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from tiktok_auto.fonts import load_pil_font
from tiktok_auto.models import LanguageCode, SceneSpec, VisualType
from tiktok_auto.visuals import (
    HEIGHT,
    WIDTH,
    _draw_background_gradient,
    _draw_outlined_text,
    _hex_to_rgb,
    _wrap_text,
    render_scene_frame,
)

MASTER_W = 1350
MASTER_H = 2400


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out_sine(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def _extract_audio_envelope(wav_path: Path, fps: int, n_frames: int) -> np.ndarray:
    """Compute smoothed per-frame normalized RMS loudness [0..1] for audio-reactive UI."""
    if not wav_path.exists() or wav_path.suffix.lower() != ".wav":
        return np.full(n_frames, 0.25, dtype=np.float32)

    try:
        with wave.open(str(wav_path), "rb") as wf:
            n_ch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
    except Exception:
        return np.full(n_frames, 0.25, dtype=np.float32)

    if sw != 2 or not raw:
        return np.full(n_frames, 0.25, dtype=np.float32)

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_ch > 1:
        samples = samples.reshape(-1, n_ch).mean(axis=1)

    spf = max(1, int(sr / fps))
    env = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        s0 = i * spf
        chunk = samples[s0 : s0 + spf]
        if chunk.size:
            env[i] = float(np.sqrt(np.mean(chunk * chunk)))

    peak = float(np.percentile(env, 95)) if env.size else 1.0
    if peak > 1e-4:
        env = np.clip(env / peak, 0.0, 1.0)

    # Exponential smoothing so visualizer bars glide rather than flicker
    smoothed = np.zeros_like(env)
    prev = 0.0
    for i, val in enumerate(env):
        prev = 0.55 * prev + 0.45 * val
        smoothed[i] = prev
    return smoothed


def _build_scrim_overlay() -> Image.Image:
    """Pre-compute top & bottom cinematic gradient scrims at exact 1080x1920."""
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    top_h = 430
    for y in range(0, top_h, 4):
        alpha = int(195 * (1.0 - y / top_h) ** 1.3)
        draw.rectangle([0, y, WIDTH, y + 4], fill=(8, 12, 24, alpha))

    bot_start = 1390
    bot_h = HEIGHT - bot_start
    for y in range(bot_start, HEIGHT, 4):
        ratio = (y - bot_start) / bot_h
        alpha = int(215 * (ratio**1.15))
        draw.rectangle([0, y, WIDTH, y + 4], fill=(8, 12, 24, alpha))

    return overlay


def _prepare_sharp_background(scene: SceneSpec, fallback_frame: Path) -> Image.Image:
    """Load & upscale scene artwork once using Lanczos + subtle UnsharpMask for HD crispness."""
    if (
        scene.visual_type == VisualType.IMAGE_KEN_BURNS
        and scene.asset_path
        and Path(scene.asset_path).exists()
    ):
        raw = Image.open(scene.asset_path).convert("RGB")
        fitted = ImageOps.fit(raw, (MASTER_W, MASTER_H), method=Image.Resampling.LANCZOS)
        # Subtle edge sharpening restores fine illustration crispness after upscaling
        return fitted.filter(ImageFilter.UnsharpMask(radius=1.35, percent=105, threshold=2))

    # For slide/quiz scenes, use the static rendered card at master scale
    if fallback_frame.exists():
        raw = Image.open(fallback_frame).convert("RGB")
        return raw.resize((MASTER_W, MASTER_H), Image.Resampling.LANCZOS)

    base_rgb = _hex_to_rgb(scene.background_color, (15, 23, 42))
    accent_rgb = _hex_to_rgb(scene.accent_color, (255, 59, 92))
    return _draw_background_gradient(base_rgb, accent_rgb).resize(
        (MASTER_W, MASTER_H), Image.Resampling.LANCZOS
    )


def _render_hud_layer(
    scene: SceneSpec,
    scene_index: int,
    total_scenes: int,
    language: LanguageCode,
) -> Image.Image:
    """Render crisp 1:1 RGBA HUD (section pill, title, subtitle) kept separate from camera zoom."""
    hud = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    if scene.visual_type != VisualType.IMAGE_KEN_BURNS:
        return hud

    draw = ImageDraw.Draw(hud)
    accent_rgb = _hex_to_rgb(scene.accent_color, (255, 59, 92))

    # Section badge pill
    badge_font = load_pil_font(language, size=34)
    badge_text = f"{scene.section.value.upper()}  •  {scene_index + 1}/{total_scenes}"
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    badge_w = (bbox[2] - bbox[0]) + 52
    draw.rounded_rectangle(
        [64, 152, 64 + badge_w, 214],
        radius=30,
        fill=(accent_rgb[0], accent_rgb[1], accent_rgb[2], 242),
    )
    draw.text((90, 165), badge_text, font=badge_font, fill=(255, 255, 255, 255))

    title_font = load_pil_font(language, size=62)
    subtitle_font = load_pil_font(language, size=38)
    meta_font = load_pil_font(language, size=24)

    content_x = 64
    max_text_w = WIDTH - 64 - 140
    cursor_y = 242

    if scene.on_screen_title:
        for line in _wrap_text(draw, scene.on_screen_title, title_font, max_text_w, language)[:2]:
            _draw_outlined_text(draw, (content_x, cursor_y), line, title_font, stroke_width=5)
            cursor_y += 76

    if scene.on_screen_subtitle:
        cursor_y += 6
        for line in _wrap_text(draw, scene.on_screen_subtitle, subtitle_font, max_text_w, language)[:2]:
            _draw_outlined_text(
                draw,
                (content_x, cursor_y),
                line,
                subtitle_font,
                fill=(254, 240, 138),
                stroke_width=4,
            )
            cursor_y += 48

    if scene.license.attribution:
        credit = f"Credit: {scene.license.attribution}"
        _draw_outlined_text(
            draw,
            (content_x, HEIGHT - 210),
            credit,
            meta_font,
            fill=(203, 213, 225),
            stroke_width=2,
        )

    return hud


def _render_animated_chart_frame(
    scene: SceneSpec,
    scene_index: int,
    total_scenes: int,
    language: LanguageCode,
    progress_ratio: float,
) -> Image.Image:
    """Render crisp 1080x1920 dark-mode animated bar chart directly via Pillow (blazing fast)."""
    base_rgb = _hex_to_rgb(scene.background_color, (15, 23, 42))
    accent_rgb = _hex_to_rgb(scene.accent_color, (255, 59, 92))
    img = _draw_background_gradient(base_rgb, accent_rgb)
    draw = ImageDraw.Draw(img)

    badge_font = load_pil_font(language, size=34)
    title_font = load_pil_font(language, size=60)
    sub_font = load_pil_font(language, size=36)
    label_font = load_pil_font(language, size=38)
    val_font = load_pil_font(language, size=44)

    # Badge
    badge_text = f"{scene.section.value.upper()}  •  {scene_index + 1}/{total_scenes}"
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    badge_w = (bbox[2] - bbox[0]) + 52
    draw.rounded_rectangle([64, 152, 64 + badge_w, 214], radius=30, fill=accent_rgb)
    draw.text((90, 165), badge_text, font=badge_font, fill=(255, 255, 255))

    # Title & subtitle
    max_w = WIDTH - 140
    y = 250
    for line in _wrap_text(draw, scene.on_screen_title or scene.scene_id, title_font, max_w, language)[:2]:
        draw.text((64, y), line, font=title_font, fill=(255, 255, 255))
        y += 76
    if scene.on_screen_subtitle:
        y += 8
        draw.text((64, y), scene.on_screen_subtitle, font=sub_font, fill=(203, 213, 225))
        y += 64

    # Card container for bars (keeps clear above bottom ASS subtitle band)
    card_top = max(y + 40, 460)
    card_bottom = 1310
    draw.rounded_rectangle(
        [64, card_top, WIDTH - 64, card_bottom],
        radius=32,
        fill=(24, 34, 54),
        outline=(51, 65, 85),
        width=2,
    )

    items = scene.chart_items
    if items:
        max_val = max(it.value for it in items) or 1.0
        n = len(items)
        avail_h = (card_bottom - card_top) - 110
        row_step = avail_h // max(n, 1)
        bar_x0 = 104
        bar_max_w = WIDTH - 104 - 230
        eased = _ease_out_cubic(progress_ratio)

        for idx, item in enumerate(items):
            row_y = card_top + 55 + idx * row_step
            draw.text((bar_x0, row_y), item.label, font=label_font, fill=(241, 245, 249))

            track_y0 = row_y + 58
            track_y1 = track_y0 + 66
            draw.rounded_rectangle(
                [bar_x0, track_y0, bar_x0 + bar_max_w, track_y1],
                radius=18,
                fill=(38, 52, 78),
            )

            cur_val = item.value * eased
            fill_w = max(24, int(bar_max_w * (cur_val / max_val))) if cur_val > 0 else 0
            bar_color = accent_rgb if item.highlight else (56, 189, 248)
            if fill_w > 0:
                draw.rounded_rectangle(
                    [bar_x0, track_y0, bar_x0 + fill_w, track_y1],
                    radius=18,
                    fill=bar_color,
                )

            val_str = f"{cur_val:.0f}{item.unit}" if abs(item.value - round(item.value)) < 1e-6 else f"{cur_val:.1f}{item.unit}"
            draw.text(
                (bar_x0 + max(fill_w, 0) + 22, track_y0 + 8),
                val_str,
                font=val_font,
                fill=(255, 255, 255),
            )

    return img


def _sample_subpixel_camera(
    master_bg: Image.Image,
    progress: float,
    motion_index: int,
) -> Image.Image:
    """Sample a 1080x1920 viewport using true floating-point affine interpolation (zero jitter)."""
    eased = _ease_in_out_sine(progress)
    mw, mh = master_bg.size  # 1350 x 2400

    # Four subtle, cinematic camera choreographies cycling across scenes
    mode = motion_index % 4
    if mode == 0:
        # Smooth zoom-in (1.02 -> 1.12) centered slightly above middle (keeps character face framed)
        zoom = 1.02 + 0.10 * eased
        pan_x = 0.0
        pan_y = -0.02 * eased
    elif mode == 1:
        # Smooth gentle zoom-out (1.12 -> 1.02) with subtle left-to-right drift
        zoom = 1.12 - 0.10 * eased
        pan_x = -0.025 + 0.05 * eased
        pan_y = 0.0
    elif mode == 2:
        # Gentle pan right-to-left while softly pushing in
        zoom = 1.04 + 0.07 * eased
        pan_x = 0.025 - 0.05 * eased
        pan_y = 0.01 - 0.02 * eased
    else:
        # Gentle upward tilt while slowly zooming out
        zoom = 1.10 - 0.08 * eased
        pan_x = 0.0
        pan_y = 0.02 - 0.04 * eased

    # Scale mapping output (1080x1920) -> master coordinates (1350x2400)
    scale = (mw / WIDTH) / zoom
    view_w = WIDTH * scale
    view_h = HEIGHT * scale

    max_dx = max(0.0, (mw - view_w) * 0.5)
    max_dy = max(0.0, (mh - view_h) * 0.5)
    tx = (mw - view_w) * 0.5 + pan_x * mw
    ty = (mh - view_h) * 0.5 + pan_y * mh
    tx = max(0.0, min(mw - view_w, tx))
    ty = max(0.0, min(mh - view_h, ty))

    return master_bg.transform(
        (WIDTH, HEIGHT),
        Image.Transform.AFFINE,
        (scale, 0.0, tx, 0.0, scale, ty),
        resample=Image.Resampling.BICUBIC,
    )


def _draw_dynamic_chrome(
    frame: Image.Image,
    global_progress: float,
    audio_level: float,
    accent_rgb: tuple[int, int, int],
    frame_idx: int,
) -> None:
    """Draw smooth continuous progress bar + live audio-reactive voice wave visualizer."""
    draw = ImageDraw.Draw(frame, "RGBA")

    # 1. Continuous razor-sharp top progress bar
    bar_x0, bar_x1, bar_y = 64, WIDTH - 64, 108
    draw.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + 12], radius=6, fill=(255, 255, 255, 65))
    fill_x1 = bar_x0 + max(16, int((bar_x1 - bar_x0) * max(0.0, min(1.0, global_progress))))
    draw.rounded_rectangle(
        [bar_x0, bar_y, fill_x1, bar_y + 12],
        radius=6,
        fill=(accent_rgb[0], accent_rgb[1], accent_rgb[2], 245),
    )

    # 2. Compact live audio-reactive voice wave pill (right above subtitle safe zone)
    n_bars = 16
    bar_w = 8
    gap = 7
    total_w = n_bars * bar_w + (n_bars - 1) * gap
    start_x = (WIDTH - total_w) // 2
    center_y = 1445

    draw.rounded_rectangle(
        [start_x - 24, center_y - 30, start_x + total_w + 24, center_y + 30],
        radius=28,
        fill=(10, 15, 28, 135),
        outline=(255, 255, 255, 35),
        width=1,
    )

    for b in range(n_bars):
        # Symmetric envelope + gentle traveling phase wave modulated by actual speech RMS
        dist_center = abs(b - (n_bars - 1) / 2.0) / (n_bars / 2.0)
        bell = 1.0 - 0.55 * dist_center
        phase = 0.55 + 0.45 * math.sin(frame_idx * 0.28 + b * 0.75)
        h = int(6 + 38 * audio_level * bell * phase)
        x0 = start_x + b * (bar_w + gap)
        y0 = center_y - h // 2
        y1 = center_y + h // 2
        draw.rounded_rectangle(
            [x0, y0, x0 + bar_w, y1],
            radius=4,
            fill=(accent_rgb[0], accent_rgb[1], accent_rgb[2], 230),
        )


@dataclass
class PreparedScene:
    index: int
    scene: SceneSpec
    duration_sec: float
    n_frames: int
    audio_path: Path
    master_bg: Image.Image | None
    hud_rgba: Image.Image
    audio_env: np.ndarray
    accent_rgb: tuple[int, int, int]
    is_animated_chart: bool


def render_smooth_video_mp4(
    ffmpeg_bin: str,
    scenes: list[SceneSpec],
    scene_manifest: list[dict[str, object]],
    language: LanguageCode,
    ass_path: Path,
    output_mp4: Path,
    fps: int = 30,
    transition_sec: float = 0.35,
    max_workers: int = 4,
) -> Path:
    """Render full silky-smooth 1080x1920 HD MP4 via sub-pixel compositor piped into FFmpeg."""
    scrim_rgba = _build_scrim_overlay()
    total_scenes = len(scenes)
    prepared: list[PreparedScene] = []

    for idx, (scene, meta) in enumerate(zip(scenes, scene_manifest)):
        dur = float(meta["duration_sec"])
        n_frames = max(int(round(dur * fps)), fps)
        audio_path = Path(str(meta["audio_path"]))
        fallback_frame = Path(str(meta["frame_path"]))
        is_chart = scene.visual_type == VisualType.DATA_BAR_CHART and bool(scene.chart_items)

        master_bg = None if is_chart else _prepare_sharp_background(scene, fallback_frame)
        hud_rgba = _render_hud_layer(scene, idx, total_scenes, language)
        audio_env = _extract_audio_envelope(audio_path, fps=fps, n_frames=n_frames)
        accent_rgb = _hex_to_rgb(scene.accent_color, (255, 59, 92))

        prepared.append(
            PreparedScene(
                index=idx,
                scene=scene,
                duration_sec=dur,
                n_frames=n_frames,
                audio_path=audio_path,
                master_bg=master_bg,
                hud_rgba=hud_rgba,
                audio_env=audio_env,
                accent_rgb=accent_rgb,
                is_animated_chart=is_chart,
            )
        )

    total_frames = sum(p.n_frames for p in prepared)
    trans_frames = max(1, int(round(transition_sec * fps)))

    # 1. Concatenate all scene audio tracks seamlessly into one unified WAV/AAC audio file
    merged_audio = output_mp4.parent / "_merged_audio.m4a"
    audio_list = output_mp4.parent / "_audio_concat.txt"
    audio_lines = []
    for p in prepared:
        escaped = p.audio_path.resolve().as_posix().replace("'", r"'\''")
        audio_lines.append(f"file '{escaped}'")
    audio_list.write_text("\n".join(audio_lines) + "\n", encoding="utf-8")

    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(audio_list.resolve()),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(merged_audio.resolve()),
        ],
        check=True,
    )

    # 2. Escape ASS path properly for FFmpeg filtergraph
    ass_posix = ass_path.resolve().as_posix()
    opt_val = "".join(f"\\{c}" if c in "\\':" else c for c in ass_posix)
    ass_escaped = "".join(f"\\{c}" if c in "\\'[],;" else c for c in opt_val)

    # 3. Open FFmpeg rawvideo stdin pipe -> crisp CRF 16 H.264 + ASS burn-in + AAC audio
    ffmpeg_cmd = [
        ffmpeg_bin,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(merged_audio.resolve()),
        "-vf",
        f"ass=filename={ass_escaped},format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "16",
        "-c:a",
        "copy",
        "-shortest",
        "-movflags",
        "+faststart",
        str(output_mp4.resolve()),
    ]

    def _render_single_scene_frame(ps: PreparedScene, local_f: int) -> Image.Image:
        progress = local_f / max(ps.n_frames - 1, 1)
        if ps.is_animated_chart:
            # Smooth 1.2s ease-out bar growth then steady display
            grow_frames = max(1, int(1.2 * fps))
            return _render_animated_chart_frame(
                ps.scene,
                ps.index,
                total_scenes,
                language,
                progress_ratio=min(1.0, local_f / grow_frames),
            )

        assert ps.master_bg is not None
        bg = _sample_subpixel_camera(ps.master_bg, progress=progress, motion_index=ps.index)

        if ps.scene.visual_type == VisualType.IMAGE_KEN_BURNS:
            rgba = Image.alpha_composite(bg.convert("RGBA"), scrim_rgba)
            # Smooth cubic ease-out slide-in + fade for top HUD (0.0 -> 0.45s), locked 1:1 after
            anim_frames = max(1, int(0.45 * fps))
            if local_f < anim_frames:
                k = _ease_out_cubic(local_f / anim_frames)
                dy = int(round((1.0 - k) * -48))
                hud_layer = ps.hud_rgba
                if k < 0.99:
                    alpha_band = hud_layer.getchannel("A").point(lambda a: int(a * k))
                    hud_layer = hud_layer.copy()
                    hud_layer.putalpha(alpha_band)
                rgba.alpha_composite(hud_layer, dest=(0, dy))
            else:
                rgba.alpha_composite(ps.hud_rgba)
            return rgba.convert("RGB")
        return bg

    def _compose_global_frame(task: tuple[int, int, int]) -> bytes:
        global_f, s_idx, local_f = task
        ps = prepared[s_idx]
        frame = _render_single_scene_frame(ps, local_f)

        # Smooth cross-dissolve transition from previous scene over first `transition_sec`
        if s_idx > 0 and local_f < trans_frames:
            prev_ps = prepared[s_idx - 1]
            prev_frame = _render_single_scene_frame(prev_ps, prev_ps.n_frames - 1)
            alpha = _ease_in_out_sine(local_f / trans_frames)
            frame = Image.blend(prev_frame, frame, alpha)

        audio_lvl = float(ps.audio_env[min(local_f, len(ps.audio_env) - 1)])
        _draw_dynamic_chrome(
            frame=frame,
            global_progress=global_f / max(total_frames - 1, 1),
            audio_level=audio_lvl,
            accent_rgb=ps.accent_rgb,
            frame_idx=global_f,
        )
        return frame.tobytes()

    # Build frame schedule
    schedule: list[tuple[int, int, int]] = []
    g_idx = 0
    for s_idx, ps in enumerate(prepared):
        for local_f in range(ps.n_frames):
            schedule.append((g_idx, s_idx, local_f))
            g_idx += 1

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        batch_size = max_workers * 8
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            for start in range(0, len(schedule), batch_size):
                batch = schedule[start : start + batch_size]
                for raw_bytes in pool.map(_compose_global_frame, batch):
                    proc.stdin.write(raw_bytes)
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise subprocess.CalledProcessError(ret, ffmpeg_cmd)
    except Exception:
        proc.kill()
        proc.wait()
        raise
    finally:
        for tmp_f in (merged_audio, audio_list):
            if tmp_f.exists():
                tmp_f.unlink(missing_ok=True)

    return output_mp4
