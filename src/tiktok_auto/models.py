"""Core Pydantic schemas for TikTok Creator Rewards content projects and tracking."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class MarketCode(str, Enum):
    US = "US"
    UK = "UK"
    DE = "DE"
    FR = "FR"
    JP = "JP"
    KR = "KR"
    BR = "BR"
    MX = "MX"


class LanguageCode(str, Enum):
    EN = "en"
    JA = "ja"
    KO = "ko"
    DE = "de"
    FR = "fr"
    PT = "pt"
    ES = "es"
    VI = "vi"


class SceneSection(str, Enum):
    HOOK = "hook"
    SETUP = "setup"
    BODY = "body"
    COUNTDOWN = "countdown"
    PAYOFF = "payoff"
    CTA = "cta"


class VisualType(str, Enum):
    SLIDE_CARD = "slide_card"
    QUIZ_CARD = "quiz_card"
    DATA_BAR_CHART = "data_bar_chart"
    IMAGE_KEN_BURNS = "image_ken_burns"
    STOCK_VIDEO = "stock_video"
    SCREEN_RECORDING = "screen_recording"


class LicenseType(str, Enum):
    ORIGINAL = "original"
    PUBLIC_DOMAIN = "public_domain"
    CC0 = "cc0"
    CC_BY = "cc_by"
    PEXELS = "pexels"
    PIXABAY = "pixabay"
    NASA_PUBLIC = "nasa_public"
    LICENSED_COMMERCIAL = "licensed_commercial"
    UNKNOWN = "unknown"


class LicenseInfo(BaseModel):
    license_type: LicenseType = LicenseType.ORIGINAL
    source_name: str = "Self-created"
    source_url: str | None = None
    attribution: str | None = None
    notes: str | None = None


class ChartBarItem(BaseModel):
    label: str
    value: float
    unit: str = ""
    highlight: bool = False


class SceneSpec(BaseModel):
    scene_id: str
    section: SceneSection = SceneSection.BODY
    narration: str = Field(..., min_length=1)
    on_screen_title: str = ""
    on_screen_subtitle: str = ""
    on_screen_bullets: list[str] = Field(default_factory=list)
    visual_type: VisualType = VisualType.SLIDE_CARD
    asset_path: str | None = None
    chart_items: list[ChartBarItem] = Field(default_factory=list)
    countdown_seconds: int = 0
    duration_hint_sec: float | None = Field(default=None, gt=0)
    accent_color: str = "#FF3B5C"
    background_color: str = "#0F172A"
    license: LicenseInfo = Field(default_factory=LicenseInfo)

    @field_validator("narration")
    @classmethod
    def _strip_narration(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Scene narration cannot be empty")
        return cleaned


class VideoProjectSpec(BaseModel):
    project_id: str
    title: str
    market: MarketCode = MarketCode.JP
    language: LanguageCode = LanguageCode.JA
    niche: str
    format_type: str = "trivia_explainer"
    target_duration_sec: float = Field(default=68.0, ge=61.0)
    uses_realistic_ai_media: bool = False
    ai_disclosure_required: bool = False
    tts_provider: str = "edge_tts"
    tts_voice: str = "ja-JP-NanamiNeural"
    voice_speed: float = Field(default=1.0, ge=0.7, le=1.4)
    bgm_path: str | None = None
    bgm_volume: float = Field(default=0.12, ge=0.0, le=0.5)
    caption: str = ""
    hashtags: list[str] = Field(default_factory=list)
    scenes: list[SceneSpec] = Field(default_factory=list, min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExperimentStatus(str, Enum):
    PENDING = "pending"
    ELIGIBLE = "eligible"
    DISQUALIFIED_UNORIGINAL = "disqualified_unoriginal"
    DISQUALIFIED_POLICY = "disqualified_policy"
    LOW_VIEWS = "low_views"


class ExperimentRecord(BaseModel):
    video_id: str
    published_date: date
    market: MarketCode
    language: LanguageCode
    niche: str
    hook_style: str
    duration_sec: float = Field(..., gt=0)
    views_total: int = Field(default=0, ge=0)
    qualified_views: int = Field(default=0, ge=0)
    five_sec_retention_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    avg_watch_sec: float = Field(default=0.0, ge=0.0)
    completion_rate_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    new_followers: int = Field(default=0, ge=0)
    rpm_usd: float = Field(default=0.0, ge=0.0)
    earnings_usd: float = Field(default=0.0, ge=0.0)
    status: ExperimentStatus = ExperimentStatus.PENDING
    production_minutes: float = Field(default=0.0, ge=0.0)
    cost_usd: float = Field(default=0.0, ge=0.0)
    notes: str = ""
