"""Font resolution helpers for Japanese, Korean, Vietnamese, and English rendering."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

from PIL import ImageFont

from tiktok_auto.models import LanguageCode

FONT_SEARCH_DIRS: tuple[Path, ...] = (
    Path("C:/Windows/Fonts"),
    Path("/usr/share/fonts"),
    Path("/System/Library/Fonts"),
    Path("/Library/Fonts"),
)

LANGUAGE_FONT_CANDIDATES: dict[LanguageCode, tuple[str, ...]] = {
    LanguageCode.JA: (
        "YuGothB.ttc",
        "YuGothM.ttc",
        "meiryob.ttc",
        "meiryo.ttc",
        "msgothic.ttc",
        "NotoSansJP-Bold.otf",
        "NotoSansCJKjp-Bold.otf",
    ),
    LanguageCode.KO: (
        "malgunbd.ttf",
        "malgun.ttf",
        "NotoSansKR-Bold.otf",
        "NotoSansCJKkr-Bold.otf",
        "gulim.ttc",
    ),
    LanguageCode.EN: (
        "segoeuib.ttf",
        "arialbd.ttf",
        "segoeui.ttf",
        "arial.ttf",
        "DejaVuSans-Bold.ttf",
    ),
    LanguageCode.VI: (
        "segoeuib.ttf",
        "arialbd.ttf",
        "segoeui.ttf",
        "arial.ttf",
        "DejaVuSans-Bold.ttf",
    ),
    LanguageCode.DE: ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
    LanguageCode.FR: ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
    LanguageCode.PT: ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
    LanguageCode.ES: ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
}

ASS_FONT_NAMES: dict[LanguageCode, str] = {
    LanguageCode.JA: "Yu Gothic",
    LanguageCode.KO: "Malgun Gothic",
    LanguageCode.EN: "Segoe UI",
    LanguageCode.VI: "Segoe UI",
    LanguageCode.DE: "Segoe UI",
    LanguageCode.FR: "Segoe UI",
    LanguageCode.PT: "Segoe UI",
    LanguageCode.ES: "Segoe UI",
}


def resolve_font_path(
    language: LanguageCode,
    extra_dirs: Iterable[Path] = (),
) -> Path | None:
    """Return the first existing font file suitable for the given language."""
    candidates = LANGUAGE_FONT_CANDIDATES.get(
        language, LANGUAGE_FONT_CANDIDATES[LanguageCode.EN]
    )
    search_dirs = [*extra_dirs, *FONT_SEARCH_DIRS]
    for directory in search_dirs:
        if not directory.exists():
            continue
        for filename in candidates:
            candidate = directory / filename
            if candidate.exists():
                return candidate
        # Fallback: shallow walk for Linux / custom font folders
        if directory.as_posix().startswith("/usr/share/fonts"):
            for root, _, files in os.walk(directory):
                for filename in candidates:
                    if filename in files:
                        return Path(root) / filename
    return None


def load_pil_font(
    language: LanguageCode,
    size: int,
    extra_dirs: Iterable[Path] = (),
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a Pillow font supporting the requested language, with safe fallback."""
    font_path = resolve_font_path(language, extra_dirs=extra_dirs)
    if font_path is not None:
        try:
            return ImageFont.truetype(str(font_path), size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def ass_font_name(language: LanguageCode) -> str:
    """Return the ASS subtitle font family name for FFmpeg libass rendering."""
    return ASS_FONT_NAMES.get(language, "Segoe UI")
