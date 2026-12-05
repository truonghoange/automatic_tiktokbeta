"""Procedural 1080x1920 vertical scene renderer (Pillow + Matplotlib) for legal original visuals."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageOps

from tiktok_auto.fonts import load_pil_font, resolve_font_path
from tiktok_auto.models import LanguageCode, SceneSpec, VisualType

WIDTH = 1080
HEIGHT = 1920


def _hex_to_rgb(hex_color: str, fallback: tuple[int, int, int] = (15, 23, 42)) -> tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        return fallback
    try:
        return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))
    except ValueError:
        return fallback


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: object,
    max_width: int,
    language: LanguageCode,
) -> list[str]:
    """Wrap text cleanly for both CJK (char-level) and Latin (word-level) scripts."""
    if not text:
        return []

    lines: list[str] = []
    if language in {LanguageCode.JA}:
        current = ""
        for ch in text:
            if ch == "\n":
                lines.append(current)
                current = ""
                continue
            candidate = current + ch
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = ch
        if current:
            lines.append(current)
        return lines

    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


def _draw_background_gradient(base_rgb: tuple[int, int, int], accent_rgb: tuple[int, int, int]) -> Image.Image:
    """Create a subtle vertical gradient background suitable for mobile readability."""
    img = Image.new("RGB", (WIDTH, HEIGHT), base_rgb)
    draw = ImageDraw.Draw(img)
    r0, g0, b0 = base_rgb
    r1 = min(255, int(r0 * 0.65 + accent_rgb[0] * 0.22))
    g1 = min(255, int(g0 * 0.65 + accent_rgb[1] * 0.22))
    b1 = min(255, int(b0 * 0.65 + accent_rgb[2] * 0.22))

    step = 8
    for y in range(0, HEIGHT, step):
        ratio = y / HEIGHT
        color = (
            int(r0 + (r1 - r0) * ratio),
            int(g0 + (g1 - g0) * ratio),
            int(b0 + (b1 - b0) * ratio),
        )
        draw.rectangle([0, y, WIDTH, y + step], fill=color)
    return img


def _draw_header_and_progress(
    draw: ImageDraw.ImageDraw,
    scene: SceneSpec,
    scene_index: int,
    total_scenes: int,
    language: LanguageCode,
    accent_rgb: tuple[int, int, int],
) -> None:
    """Draw top progress bar and section pill within TikTok safe margins."""
    # Progress bar (top safe area at y=110)
    bar_x0, bar_x1, bar_y = 70, WIDTH - 70, 110
    draw.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + 14], radius=7, fill=(51, 65, 85))
    progress = (scene_index + 1) / max(total_scenes, 1)
    fill_x1 = bar_x0 + int((bar_x1 - bar_x0) * progress)
    draw.rounded_rectangle([bar_x0, bar_y, max(bar_x0 + 20, fill_x1), bar_y + 14], radius=7, fill=accent_rgb)

    # Section badge
    badge_font = load_pil_font(language, size=34)
    badge_text = f"{scene.section.value.upper()}  •  {scene_index + 1}/{total_scenes}"
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    badge_w = (bbox[2] - bbox[0]) + 52
    draw.rounded_rectangle([70, 160, 70 + badge_w, 224], radius=30, fill=accent_rgb)
    draw.text((96, 174), badge_text, font=badge_font, fill=(255, 255, 255))


def _render_data_chart(
    scene: SceneSpec,
    language: LanguageCode,
    output_path: Path,
    scene_index: int,
    total_scenes: int,
) -> Path:
    """Render a high-DPI 1080x1920 vertical data bar chart card."""
    font_path = resolve_font_path(language)
    font_prop = font_manager.FontProperties(fname=str(font_path)) if font_path else None

    fig, ax = plt.subplots(figsize=(10.8, 19.2), dpi=100)
    bg_hex = scene.background_color
    fig.patch.set_facecolor(bg_hex)
    ax.set_facecolor("#1E293B")

    items = scene.chart_items
    labels = [item.label for item in items]
    values = [item.value for item in items]
    colors = [scene.accent_color if item.highlight else "#38BDF8" for item in items]

    y_pos = list(range(len(labels)))
    bars = ax.barh(y_pos, values, color=colors, height=0.55)
    ax.set_yticks(y_pos)
    ytick_font = font_manager.FontProperties(fname=str(font_path), size=24) if font_path else None
    ax.set_yticklabels(labels, color="white", fontproperties=ytick_font)
    ax.invert_yaxis()
    ax.tick_params(axis="x", colors="#CBD5E1", labelsize=20)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#475569")

    max_val = max(values) if values else 1.0
    ax.set_xlim(0, max_val * 1.32)

    val_font = font_manager.FontProperties(fname=str(font_path), size=28, weight="bold") if font_path else None
    for bar, item in zip(bars, items):
        val_text = f"{item.value:g}{item.unit}"
        ax.text(
            bar.get_width() + max_val * 0.03,
            bar.get_y() + bar.get_height() / 2,
            val_text,
            va="center",
            ha="left",
            color="white",
            fontproperties=val_font,
        )

    title_text = scene.on_screen_title or scene.scene_id
    fig.suptitle(
        title_text,
        x=0.5,
        y=0.87,
        color="white",
        fontsize=34,
        fontweight="bold",
        fontproperties=font_prop,
    )
    if scene.on_screen_subtitle:
        fig.text(
            0.5,
            0.81,
            scene.on_screen_subtitle,
            ha="center",
            color="#CBD5E1",
            fontsize=22,
            fontproperties=font_prop,
        )
    fig.text(
        0.08,
        0.93,
        f"{scene.section.value.upper()}  •  {scene_index + 1}/{total_scenes}",
        color=scene.accent_color,
        fontsize=20,
        fontweight="bold",
        fontproperties=font_prop,
    )
    if scene.license.attribution:
        fig.text(
            0.5,
            0.14,
            f"Source: {scene.license.attribution}",
            ha="center",
            color="#94A3B8",
            fontsize=16,
            fontproperties=font_prop,
        )

    plt.subplots_adjust(left=0.32, right=0.88, top=0.77, bottom=0.31)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=100, facecolor=bg_hex)
    plt.close(fig)
    return output_path


def _apply_cinematic_scrims(img: Image.Image) -> Image.Image:
    """Apply smooth top & bottom gradient scrims while keeping the center artwork vibrant."""
    rgba = img.convert("RGBA")
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Top gradient scrim (0 -> 440px) for progress bar & headline legibility
    top_h = 440
    for y in range(0, top_h, 4):
        alpha = int(195 * (1.0 - y / top_h) ** 1.25)
        draw.rectangle([0, y, WIDTH, y + 4], fill=(8, 12, 24, alpha))

    # Bottom gradient scrim (1360 -> 1920px) for ASS subtitle legibility
    bot_start = 1360
    bot_h = HEIGHT - bot_start
    for y in range(bot_start, HEIGHT, 4):
        ratio = (y - bot_start) / bot_h
        alpha = int(215 * (ratio ** 1.15))
        draw.rectangle([0, y, WIDTH, y + 4], fill=(8, 12, 24, alpha))

    return Image.alpha_composite(rgba, overlay).convert("RGB")


def _draw_outlined_text(
    draw: ImageDraw.ImageDraw,
    pos: tuple[int, int],
    text: str,
    font: object,
    fill: tuple[int, int, int] = (255, 255, 255),
    outline: tuple[int, int, int] = (10, 14, 26),
    stroke_width: int = 4,
) -> None:
    draw.text(
        pos,
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=outline,
    )


def render_scene_frame(
    scene: SceneSpec,
    language: LanguageCode,
    output_path: Path,
    scene_index: int,
    total_scenes: int,
) -> Path:
    """Render a 1080x1920 PNG visual frame for a given SceneSpec."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if scene.visual_type == VisualType.DATA_BAR_CHART and scene.chart_items:
        return _render_data_chart(scene, language, output_path, scene_index, total_scenes)

    base_rgb = _hex_to_rgb(scene.background_color, (15, 23, 42))
    accent_rgb = _hex_to_rgb(scene.accent_color, (255, 59, 92))

    # Full-bleed character/scene artwork mode: keep middle artwork vibrant & clean
    if (
        scene.visual_type == VisualType.IMAGE_KEN_BURNS
        and scene.asset_path
        and Path(scene.asset_path).exists()
    ):
        raw = Image.open(scene.asset_path).convert("RGB")
        img = ImageOps.fit(raw, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)
        img = _apply_cinematic_scrims(img)
        draw = ImageDraw.Draw(img)
        _draw_header_and_progress(draw, scene, scene_index, total_scenes, language, accent_rgb)

        title_font = load_pil_font(language, size=62)
        subtitle_font = load_pil_font(language, size=38)
        meta_font = load_pil_font(language, size=24)

        content_x = 64
        max_text_w = WIDTH - 64 - 140
        cursor_y = 248

        title_text = scene.on_screen_title
        if title_text:
            for line in _wrap_text(draw, title_text, title_font, max_text_w, language)[:2]:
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
                (content_x, HEIGHT - 220),
                credit,
                meta_font,
                fill=(203, 213, 225),
                stroke_width=2,
            )

        img.save(output_path, format="PNG")
        return output_path

    img = _draw_background_gradient(base_rgb, accent_rgb)

    draw = ImageDraw.Draw(img)
    _draw_header_and_progress(draw, scene, scene_index, total_scenes, language, accent_rgb)

    title_font = load_pil_font(language, size=72)
    subtitle_font = load_pil_font(language, size=44)
    bullet_font = load_pil_font(language, size=44)
    meta_font = load_pil_font(language, size=28)

    # Keep content left of TikTok right-side engagement buttons (right margin 150px)
    content_x = 70
    max_text_w = WIDTH - 70 - 150
    cursor_y = 290

    title_text = scene.on_screen_title or scene.narration[:45]
    for line in _wrap_text(draw, title_text, title_font, max_text_w, language):
        draw.text((content_x, cursor_y), line, font=title_font, fill=(255, 255, 255))
        cursor_y += 92

    if scene.on_screen_subtitle:
        cursor_y += 18
        for line in _wrap_text(draw, scene.on_screen_subtitle, subtitle_font, max_text_w, language):
            draw.text((content_x, cursor_y), line, font=subtitle_font, fill=(203, 213, 225))
            cursor_y += 60

    # Quiz countdown badge
    if scene.visual_type == VisualType.QUIZ_CARD and scene.countdown_seconds > 0:
        cursor_y += 30
        draw.rounded_rectangle(
            [content_x, cursor_y, content_x + 420, cursor_y + 94],
            radius=24,
            fill=(30, 41, 59),
            outline=accent_rgb,
            width=4,
        )
        draw.text(
            (content_x + 34, cursor_y + 22),
            f"TIMER: {scene.countdown_seconds}s",
            font=subtitle_font,
            fill=(255, 255, 255),
        )
        cursor_y += 126

    # Bullet / option cards
    if scene.on_screen_bullets:
        cursor_y += 28
        for idx, bullet in enumerate(scene.on_screen_bullets[:5], start=1):
            wrapped = _wrap_text(draw, bullet, bullet_font, max_text_w - 88, language)
            card_h = max(100, 44 + len(wrapped) * 56)
            if cursor_y + card_h > HEIGHT - 450:
                break
            draw.rounded_rectangle(
                [content_x, cursor_y, WIDTH - 140, cursor_y + card_h],
                radius=24,
                fill=(30, 41, 59),
                outline=(71, 85, 105),
                width=2,
            )
            # Number dot
            draw.ellipse(
                [content_x + 22, cursor_y + 24, content_x + 74, cursor_y + 76],
                fill=accent_rgb,
            )
            draw.text((content_x + 38, cursor_y + 28), str(idx), font=subtitle_font, fill=(255, 255, 255))

            text_y = cursor_y + 22
            for line in wrapped:
                draw.text((content_x + 92, text_y), line, font=bullet_font, fill=(248, 250, 252))
                text_y += 56
            cursor_y += card_h + 24

    # Optional license/attribution credit in lower safe area
    if scene.license.attribution:
        credit = f"Credit: {scene.license.attribution}"
        draw.text((content_x, HEIGHT - 280), credit, font=meta_font, fill=(148, 163, 184))

    img.save(output_path, format="PNG")
    return output_path
