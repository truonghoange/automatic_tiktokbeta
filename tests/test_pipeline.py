"""Comprehensive unit & end-to-end tests for automatic-tiktokbeta."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from click.testing import CliRunner
from PIL import Image

from tiktok_auto.assembler import build_project
from tiktok_auto.cli import main
from tiktok_auto.fonts import ass_font_name, resolve_font_path
from tiktok_auto.models import (
    ExperimentRecord,
    ExperimentStatus,
    LanguageCode,
    LicenseInfo,
    LicenseType,
    MarketCode,
    SceneSection,
    SceneSpec,
    VideoProjectSpec,
)
from tiktok_auto.policy_checker import validate_project
from tiktok_auto.script_gen import _to_strict_json_schema, build_template_project
from tiktok_auto.subtitles import build_cues_from_scenes, write_ass, write_srt
from tiktok_auto.tracker import append_experiment, load_experiments, render_markdown_report, summarize_batch
from tiktok_auto.tts import synthesize_kokoro, voicevox_required_credit


@pytest.mark.parametrize(
    ("market", "lang", "topic"),
    [
        (MarketCode.JP, LanguageCode.JA, "コンビニATMの配置の秘密"),
        (MarketCode.KR, LanguageCode.KO, "직장인 복리 저축 습관"),
        (MarketCode.US, LanguageCode.EN, "Compound Interest Math"),
    ],
)
def test_template_projects_pass_compliance_over_60s(
    market: MarketCode, lang: LanguageCode, topic: str
) -> None:
    project = build_template_project(topic=topic, market=market, language=lang)
    report = validate_project(project)
    assert report.passed, f"Unexpected errors: {report.errors}"
    assert report.estimated_duration_sec >= 62.0
    assert len(project.scenes) >= 8


@pytest.mark.parametrize(
    ("seconds", "passed", "duration_code"),
    [
        (60.0, False, "DURATION_UNDER_60S"),
        (61.99, False, "DURATION_BELOW_ESTIMATE_MINIMUM"),
        (62.0, True, "DURATION_TIGHT_MARGIN"),
        (64.99, True, "DURATION_TIGHT_MARGIN"),
        (65.0, True, None),
    ],
)
def test_policy_checker_enforces_estimate_buffer(
    seconds: float, passed: bool, duration_code: str | None
) -> None:
    project = VideoProjectSpec(
        project_id="duration_demo",
        title="Duration demo",
        niche="quiz",
        tts_provider="offline_mock",
        scenes=[
            SceneSpec(
                scene_id="s1",
                section=SceneSection.HOOK,
                narration="Test narration.",
                duration_hint_sec=seconds,
            )
        ],
    )
    report = validate_project(project)
    assert report.passed == passed
    assert [item.code for item in report.items if item.code.startswith("DURATION_")] == (
        [duration_code] if duration_code else []
    )


def test_policy_checker_blocks_under_60s_and_risky_sources() -> None:
    short_reup = VideoProjectSpec(
        project_id="bad_reup",
        title="Clip test",
        market=MarketCode.US,
        language=LanguageCode.EN,
        niche="reup",
        uses_realistic_ai_media=True,
        ai_disclosure_required=False,
        tts_provider="edge_tts",
        scenes=[
            SceneSpec(
                scene_id="s1",
                section=SceneSection.BODY,
                narration="Short clip taken from somewhere.",
                license=LicenseInfo(
                    license_type=LicenseType.UNKNOWN,
                    source_name="YouTube podcast clip",
                ),
            )
        ],
    )
    report = validate_project(short_reup)
    error_codes = {item.code for item in report.errors}
    warning_codes = {item.code for item in report.warnings}
    assert not report.passed
    assert "DURATION_UNDER_60S" in error_codes
    assert "UNKNOWN_LICENSE" in error_codes
    assert "RISKY_COPYRIGHT_SOURCE" in error_codes
    assert "MISSING_AI_DISCLOSURE" in error_codes
    assert "TTS_NONCOMMERCIAL_EDGE" in warning_codes


def test_policy_checker_warns_voicevox_without_credit() -> None:
    project = build_template_project("テスト雑学", market=MarketCode.JP, language=LanguageCode.JA)
    project.tts_provider = "voicevox"
    project.caption = "雑学解説 #雑学"
    report = validate_project(project)
    warning_codes = {item.code for item in report.warnings}
    assert "VOICEVOX_MISSING_CREDIT" in warning_codes

    project.caption = f"雑学解説 {voicevox_required_credit(3)}"
    report2 = validate_project(project)
    assert "VOICEVOX_MISSING_CREDIT" not in {item.code for item in report2.warnings}


def test_codex_strict_json_schema_has_no_open_objects() -> None:
    strict = _to_strict_json_schema(VideoProjectSpec.model_json_schema())
    assert strict["additionalProperties"] is False
    assert "metadata" not in strict["properties"]
    assert set(strict["required"]) == set(strict["properties"].keys())
    for definition in strict.get("$defs", {}).values():
        if definition.get("type") == "object":
            assert definition["additionalProperties"] is False
            assert set(definition["required"]) == set(definition["properties"].keys())


def test_kokoro_rejects_korean_clearly(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Korean"):
        synthesize_kokoro("안녕하세요", tmp_path / "ko.wav", LanguageCode.KO)


def test_fonts_resolve_for_jp_kr_en() -> None:
    assert ass_font_name(LanguageCode.JA) == "Yu Gothic"
    assert ass_font_name(LanguageCode.KO) == "Malgun Gothic"
    assert ass_font_name(LanguageCode.EN) == "Segoe UI"
    # On Windows these resolve to real TTF/TTC files; verify callable without error
    _ = resolve_font_path(LanguageCode.JA)
    _ = resolve_font_path(LanguageCode.KO)
    _ = resolve_font_path(LanguageCode.EN)


def test_end_to_end_local_build_jp_and_kr(tmp_path: Path) -> None:
    for market, lang, topic in (
        (MarketCode.JP, LanguageCode.JA, "新NISAの複利効果"),
        (MarketCode.KR, LanguageCode.KO, "한국 직장인 시간관리"),
    ):
        project = build_template_project(topic=topic, market=market, language=lang)
        artifacts = build_project(
            project=project,
            output_root=tmp_path,
            tts_provider="offline_mock",
            render_mp4=False,
        )
        assert artifacts.total_duration_sec > 60.0
        assert artifacts.srt_path.exists()
        assert artifacts.ass_path.exists()
        assert artifacts.render_plan_path.exists()
        assert artifacts.powershell_script_path.exists()

        frames = sorted(artifacts.frames_dir.glob("*.png"))
        assert len(frames) == len(project.scenes)
        with Image.open(frames[0]) as im:
            assert im.size == (1080, 1920)
        # Verify chart scene also rendered at exact 1080x1920
        chart_frame = [f for f in frames if "data" in f.name][0]
        with Image.open(chart_frame) as im_chart:
            assert im_chart.size == (1080, 1920)

        ass_content = artifacts.ass_path.read_text(encoding="utf-8")
        assert "PlayResX: 1080" in ass_content
        assert "PlayResY: 1920" in ass_content


def test_subtitles_srt_and_ass_formatting(tmp_path: Path) -> None:
    project = build_template_project("テスト", market=MarketCode.JP, language=LanguageCode.JA)
    durations = {s.scene_id: 9.0 for s in project.scenes}
    cues = build_cues_from_scenes(project.scenes, durations, LanguageCode.JA)
    assert len(cues) >= len(project.scenes)
    srt = write_srt(cues, tmp_path / "out.srt")
    ass = write_ass(cues, tmp_path / "out.ass", LanguageCode.JA)
    assert "-->" in srt.read_text(encoding="utf-8")
    assert "Dialogue:" in ass.read_text(encoding="utf-8")


def test_motion_renderer_subpixel_and_animated_chart() -> None:
    from tiktok_auto.motion_renderer import (
        MASTER_H,
        MASTER_W,
        _draw_dynamic_chrome,
        _render_animated_chart_frame,
        _sample_subpixel_camera,
    )

    project = build_template_project("テスト", market=MarketCode.JP, language=LanguageCode.JA)
    chart_scene = [s for s in project.scenes if s.chart_items][0]
    im_mid = _render_animated_chart_frame(chart_scene, 4, len(project.scenes), LanguageCode.JA, 0.5)
    assert im_mid.size == (1080, 1920)

    master = Image.new("RGB", (MASTER_W, MASTER_H), (20, 30, 50))
    for mode in range(4):
        out = _sample_subpixel_camera(master, progress=0.45, motion_index=mode)
        assert out.size == (1080, 1920)
    _draw_dynamic_chrome(out, global_progress=0.5, audio_level=0.7, accent_rgb=(255, 59, 92), frame_idx=12)


def test_experiment_tracker_go_and_stop_verdicts(tmp_path: Path) -> None:
    ledger = tmp_path / "experiments.csv"
    for i in range(12):
        append_experiment(
            ledger,
            ExperimentRecord(
                video_id=f"jp_vid_{i:02d}",
                published_date=date(2026, 12, 1),
                market=MarketCode.JP,
                language=LanguageCode.JA,
                niche="keigo_quiz",
                hook_style="quiz_3s",
                duration_sec=68.0,
                views_total=15000,
                qualified_views=4000,
                five_sec_retention_pct=65.0,
                avg_watch_sec=22.0,
                completion_rate_pct=28.0,
                new_followers=120,
                rpm_usd=0.45,
                earnings_usd=1.80,
                status=ExperimentStatus.ELIGIBLE,
                production_minutes=15.0,
                cost_usd=0.01,
            ),
        )
    loaded = load_experiments(ledger)
    assert len(loaded) == 12
    summary = summarize_batch(loaded)
    assert summary.verdict == "GO"
    assert "Verdict:** `GO`" in render_markdown_report(loaded)

    # 3 unoriginal flags must force STOP
    stop_records = loaded[:3]
    for rec in stop_records:
        rec.status = ExperimentStatus.DISQUALIFIED_UNORIGINAL
    assert summarize_batch(stop_records).verdict == "STOP"


def test_cli_workflow_commands(tmp_path: Path) -> None:
    runner = CliRunner()

    res_doc = runner.invoke(main, ["doctor"])
    assert res_doc.exit_code == 0
    assert "python" in res_doc.output

    script_file = tmp_path / "jp_demo.json"
    res_init = runner.invoke(
        main,
        [
            "init-script",
            "--topic",
            "敬語クイズ",
            "--market",
            "JP",
            "--provider",
            "template",
            "--out",
            str(script_file),
        ],
    )
    assert res_init.exit_code == 0, res_init.output
    assert script_file.exists()

    res_val = runner.invoke(main, ["validate", str(script_file)])
    assert res_val.exit_code == 0, res_val.output

    res_build = runner.invoke(
        main,
        [
            "build",
            str(script_file),
            "--tts-provider",
            "offline_mock",
            "--no-mp4",
            "--output-dir",
            str(tmp_path / "out"),
        ],
    )
    assert res_build.exit_code == 0, res_build.output
