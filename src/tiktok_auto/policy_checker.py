"""Pre-flight compliance, originality, and >60s duration checks for TikTok Creator Rewards."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from tiktok_auto.models import (
    LanguageCode,
    LicenseType,
    MarketCode,
    SceneSection,
    SceneSpec,
    VideoProjectSpec,
    VisualType,
)

SUPPORTED_MARKETS: set[MarketCode] = {
    MarketCode.US,
    MarketCode.UK,
    MarketCode.DE,
    MarketCode.FR,
    MarketCode.JP,
    MarketCode.KR,
    MarketCode.BR,
    MarketCode.MX,
}

RISKY_SOURCE_PATTERNS = (
    "youtube",
    "youtu.be",
    "tiktok",
    "anime",
    "manga",
    "netflix",
    "tv show",
    "reup",
    "re-up",
    "podcast clip",
    "movie clip",
)


@dataclass
class CheckItem:
    code: str
    severity: str  # "error" | "warning" | "info"
    message: str


@dataclass
class ComplianceReport:
    passed: bool
    estimated_duration_sec: float
    scene_durations_sec: dict[str, float]
    items: list[CheckItem] = field(default_factory=list)

    @property
    def errors(self) -> list[CheckItem]:
        return [i for i in self.items if i.severity == "error"]

    @property
    def warnings(self) -> list[CheckItem]:
        return [i for i in self.items if i.severity == "warning"]


def estimate_scene_duration_sec(
    scene: SceneSpec,
    language: LanguageCode,
    voice_speed: float = 1.0,
) -> float:
    """Estimate spoken duration (seconds) for a scene based on language cadence."""
    if scene.duration_hint_sec is not None:
        return round(float(scene.duration_hint_sec), 2)

    text = scene.narration.strip()
    speed = max(0.7, min(voice_speed, 1.4))

    if language == LanguageCode.JA:
        # Japanese narration averages ~5.5 spoken characters/sec (excluding whitespace/punct).
        compact = re.sub(r"[\s。、！？「」『』（）\(\)\.,!\?\-—…]+", "", text)
        base_sec = len(compact) / 5.5
        pause_count = len(re.findall(r"[。！？!?]", text))
        spoken = base_sec + pause_count * 0.25
    elif language == LanguageCode.KO:
        # Korean averages ~4.6 Hangul/alphanumeric chars per second at crisp narration speed.
        compact = re.sub(r"[\s\.,!\?\-—…\"'()]+", "", text)
        base_sec = len(compact) / 4.6
        pause_count = len(re.findall(r"[\.!\?]", text))
        spoken = base_sec + pause_count * 0.25
    elif language == LanguageCode.VI:
        words = re.findall(r"\S+", text)
        spoken = len(words) / 2.7
    else:
        # English / DE / FR / PT / ES: ~2.45 words/sec (~147 WPM)
        words = re.findall(r"\S+", text)
        spoken = len(words) / 2.45

    total = (spoken / speed) + float(scene.countdown_seconds) + 0.4
    return round(max(total, 2.0), 2)


def validate_project(project: VideoProjectSpec) -> ComplianceReport:
    """Run Creator Rewards eligibility, originality, licensing, and duration checks."""
    items: list[CheckItem] = []
    scene_durations: dict[str, float] = {}

    for scene in project.scenes:
        scene_durations[scene.scene_id] = estimate_scene_duration_sec(
            scene, project.language, project.voice_speed
        )

    total_est = round(sum(scene_durations.values()), 2)

    # 1. Keep a buffer between the estimated duration and the final >60s runtime.
    if total_est <= 60.0:
        items.append(
            CheckItem(
                code="DURATION_UNDER_60S",
                severity="error",
                message=(
                    f"Estimated duration is {total_est:.2f}s. Add narration or scenes "
                    "to reach the project's 62s minimum estimate."
                ),
            )
        )
    elif total_est < 62.0:
        items.append(
            CheckItem(
                code="DURATION_BELOW_ESTIMATE_MINIMUM",
                severity="error",
                message=(
                    f"Estimated duration is {total_est:.2f}s, below the project's 62s "
                    "minimum estimate. Add narration or scenes to allow for faster TTS."
                ),
            )
        )
    elif total_est < 65.0:
        items.append(
            CheckItem(
                code="DURATION_TIGHT_MARGIN",
                severity="warning",
                message=(
                    f"Estimated duration is {total_est:.2f}s. Aim for at least 65s "
                    "to allow for a faster TTS delivery."
                ),
            )
        )

    # 2. Hook check (first scene should hook quickly within ~3-8s)
    first_scene = project.scenes[0]
    first_dur = scene_durations[first_scene.scene_id]
    if first_scene.section != SceneSection.HOOK:
        items.append(
            CheckItem(
                code="MISSING_HOOK_SECTION",
                severity="warning",
                message="First scene is not tagged as section='hook'. Add a clear 3-5s hook.",
            )
        )
    if first_dur > 9.0:
        items.append(
            CheckItem(
                code="HOOK_TOO_LONG",
                severity="warning",
                message=(
                    f"Opening hook is estimated at {first_dur:.1f}s. Keep hooks concise "
                    "(3-6s) to maximize 5-second qualified-view retention."
                ),
            )
        )

    # 3. Visual pacing & anti-static-slideshow check
    if len(project.scenes) < 6:
        items.append(
            CheckItem(
                code="LOW_SCENE_PACING",
                severity="warning",
                message=(
                    f"Only {len(project.scenes)} scenes for a {total_est:.1f}s video. "
                    "Aim for >=8 visual changes per minute to avoid low-effort/slideshow flags."
                ),
            )
        )

    visual_types = {s.visual_type for s in project.scenes}
    if visual_types == {VisualType.SLIDE_CARD} and len(project.scenes) < 8:
        items.append(
            CheckItem(
                code="STATIC_SLIDE_RISK",
                severity="warning",
                message=(
                    "All scenes are basic slide cards with low scene count. Mix charts, "
                    "quiz reveals, Ken Burns motion, or custom graphics."
                ),
            )
        )

    # 4. Legal provenance & anti-reup licensing check
    for scene in project.scenes:
        lic = scene.license
        if lic.license_type == LicenseType.UNKNOWN:
            items.append(
                CheckItem(
                    code="UNKNOWN_LICENSE",
                    severity="error",
                    message=(
                        f"Scene '{scene.scene_id}' has license_type='unknown'. Specify legal "
                        "provenance (original, public_domain, cc0, pexels, pixabay, etc.)."
                    ),
                )
            )
        if lic.license_type == LicenseType.CC_BY and not lic.attribution:
            items.append(
                CheckItem(
                    code="MISSING_CC_BY_ATTRIBUTION",
                    severity="error",
                    message=(
                        f"Scene '{scene.scene_id}' uses CC-BY license but lacks attribution text."
                    ),
                )
            )
        combined_source = " ".join(
            part for part in (lic.source_name, lic.source_url or "", lic.notes or "") if part
        ).lower()
        for risky in RISKY_SOURCE_PATTERNS:
            if risky in combined_source:
                items.append(
                    CheckItem(
                        code="RISKY_COPYRIGHT_SOURCE",
                        severity="error",
                        message=(
                            f"Scene '{scene.scene_id}' references potentially copyrighted or "
                            f"re-uploaded material ('{risky}'). Replace with original or licensed media."
                        ),
                    )
                )
                break

    # 5. AI disclosure & commercial TTS compliance checks
    if project.uses_realistic_ai_media and not project.ai_disclosure_required:
        items.append(
            CheckItem(
                code="MISSING_AI_DISCLOSURE",
                severity="error",
                message=(
                    "Project uses realistic AI media but ai_disclosure_required is False. "
                    "Enable TikTok's AI-generated content label before posting."
                ),
            )
        )

    if project.tts_provider == "edge_tts":
        items.append(
            CheckItem(
                code="TTS_NONCOMMERCIAL_EDGE",
                severity="warning",
                message=(
                    "edge_tts uses Microsoft's consumer Read Aloud endpoint (non-commercial ToS). "
                    "Switch to voicevox (JP), supertonic (KR), kokoro (EN/JP), openai, or Azure S0 "
                    "before monetizing."
                ),
            )
        )
    elif project.tts_provider == "voicevox":
        has_vv_credit = "voicevox:" in project.caption.lower() or any(
            "voicevox:" in (s.license.attribution or "").lower() for s in project.scenes
        )
        if not has_vv_credit:
            items.append(
                CheckItem(
                    code="VOICEVOX_MISSING_CREDIT",
                    severity="warning",
                    message=(
                        "VOICEVOX commercial use requires visible character credit (e.g., "
                        "'VOICEVOX:ずんだもん') in caption or on-screen credits."
                    ),
                )
            )

    # 6. Market-specific operational reminders
    if project.market == MarketCode.KR:
        items.append(
            CheckItem(
                code="MARKET_KR_AGE_NOTE",
                severity="info",
                message="South Korea Creator Rewards requires account holder age 19+ and local KYC/tax compliance.",
            )
        )
    elif project.market == MarketCode.JP:
        items.append(
            CheckItem(
                code="MARKET_JP_COPYRIGHT_NOTE",
                severity="info",
                message=(
                    "Japan enforces strict copyright rules; verify VOICEVOX speaker commercial "
                    "credit rules if using VOICEVOX."
                ),
            )
        )

    passed = len([i for i in items if i.severity == "error"]) == 0
    return ComplianceReport(
        passed=passed,
        estimated_duration_sec=total_est,
        scene_durations_sec=scene_durations,
        items=items,
    )
