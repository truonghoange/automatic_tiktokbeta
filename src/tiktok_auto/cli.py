"""Command-line interface for automatic-tiktokbeta."""

from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import date
from pathlib import Path

import click

from tiktok_auto.assembler import build_project, find_ffmpeg
from tiktok_auto.assets import (
    download_asset,
    search_nasa_images,
    search_pexels_photos,
    search_wikimedia_commons,
)
from tiktok_auto.fonts import resolve_font_path
from tiktok_auto.models import (
    ExperimentRecord,
    ExperimentStatus,
    LanguageCode,
    MarketCode,
    VideoProjectSpec,
)
from tiktok_auto.policy_checker import validate_project
from tiktok_auto.script_gen import (
    build_template_project,
    generate_via_codex_cli,
    generate_via_gemini_sdk,
    generate_via_openai_sdk,
)
from tiktok_auto.tracker import append_experiment, load_experiments, render_markdown_report


@click.group()
def main() -> None:
    """TikTok Creator Rewards local automation toolkit (>60s compliant workflows)."""


@main.command()
def doctor() -> None:
    """Check local dependencies: Python, FFmpeg, Codex CLI, VOICEVOX, fonts, and API keys."""
    ffmpeg_bin = find_ffmpeg()
    codex_bin = shutil.which("codex")
    try:
        import supertonic  # noqa: F401

        supertonic_installed = True
    except ImportError:
        supertonic_installed = False

    checks = {
        "python": sys.version.split()[0],
        "ffmpeg": ffmpeg_bin or "NOT FOUND (install via: winget install Gyan.FFmpeg.Essentials OR pip install imageio-ffmpeg)",
        "supertonic_tts_installed": supertonic_installed,
        "codex_cli": codex_bin or "NOT FOUND",
        "font_ja": str(resolve_font_path(LanguageCode.JA) or "FALLBACK"),
        "font_ko": str(resolve_font_path(LanguageCode.KO) or "FALLBACK"),
        "font_en": str(resolve_font_path(LanguageCode.EN) or "FALLBACK"),
        "OPENAI_API_KEY_set": bool(os.getenv("OPENAI_API_KEY")),
        "GEMINI_API_KEY_set": bool(os.getenv("GEMINI_API_KEY")),
        "PEXELS_API_KEY_set": bool(os.getenv("PEXELS_API_KEY")),
    }
    click.echo(json.dumps(checks, ensure_ascii=False, indent=2))


@main.command("init-script")
@click.option("--topic", required=True, help="Video topic title.")
@click.option(
    "--market",
    type=click.Choice([m.value for m in MarketCode]),
    default="JP",
    show_default=True,
)
@click.option(
    "--language",
    type=click.Choice([l.value for l in LanguageCode]),
    default=None,
    help="Override language code (defaults to market language).",
)
@click.option("--niche", default="trivia_data", show_default=True)
@click.option(
    "--provider",
    type=click.Choice(["template", "codex", "openai", "gemini"]),
    default="template",
    show_default=True,
)
@click.option("--model", default=None, help="Optional LLM model override.")
@click.option("--out", "out_path", type=click.Path(path_type=Path), required=True)
def init_script_cmd(
    topic: str,
    market: str,
    language: str | None,
    niche: str,
    provider: str,
    model: str | None,
    out_path: Path,
) -> None:
    """Generate a validated >60s VideoProjectSpec JSON file."""
    m_code = MarketCode(market)
    l_code = LanguageCode(language) if language else {
        MarketCode.JP: LanguageCode.JA,
        MarketCode.KR: LanguageCode.KO,
        MarketCode.US: LanguageCode.EN,
        MarketCode.UK: LanguageCode.EN,
        MarketCode.DE: LanguageCode.DE,
        MarketCode.FR: LanguageCode.FR,
        MarketCode.BR: LanguageCode.PT,
        MarketCode.MX: LanguageCode.ES,
    }.get(m_code, LanguageCode.EN)

    if provider == "template":
        spec = build_template_project(topic=topic, market=m_code, language=l_code, niche=niche)
    elif provider == "codex":
        spec = generate_via_codex_cli(topic=topic, market=m_code, language=l_code, niche=niche, model=model)
    elif provider == "openai":
        spec = generate_via_openai_sdk(
            topic=topic, market=m_code, language=l_code, niche=niche, model=model or "gpt-4o-mini"
        )
    else:
        spec = generate_via_gemini_sdk(
            topic=topic, market=m_code, language=l_code, niche=niche, model=model or "gemini-2.5-flash"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")
    report = validate_project(spec)
    click.echo(
        f"Wrote {out_path} | scenes={len(spec.scenes)} | est_duration={report.estimated_duration_sec:.1f}s | passed={report.passed}"
    )


@main.command()
@click.argument("project_json", type=click.Path(exists=True, path_type=Path))
def validate(project_json: Path) -> None:
    """Run TikTok Creator Rewards pre-flight duration, originality, and license checks."""
    spec = VideoProjectSpec.model_validate_json(project_json.read_text(encoding="utf-8"))
    report = validate_project(spec)
    click.echo(f"Project: {spec.project_id} ({spec.market.value}/{spec.language.value})")
    click.echo(f"Estimated duration: {report.estimated_duration_sec:.1f}s | Passed: {report.passed}")
    for item in report.items:
        click.echo(f"  [{item.severity.upper()}] {item.code}: {item.message}")
    if not report.passed:
        sys.exit(1)


@main.command()
@click.argument("project_json", type=click.Path(exists=True, path_type=Path))
@click.option("--output-dir", type=click.Path(path_type=Path), default=Path("output"), show_default=True)
@click.option(
    "--tts-provider",
    type=click.Choice(["offline_mock", "voicevox", "supertonic", "kokoro", "edge_tts", "openai"]),
    default=None,
    help="Override project tts_provider.",
)
@click.option("--no-mp4", is_flag=True, help="Generate frames, audio, subtitles, and render.ps1 without calling FFmpeg.")
@click.option("--no-ken-burns", is_flag=True, help="Disable Ken Burns zoompan filter.")
def build(
    project_json: Path,
    output_dir: Path,
    tts_provider: str | None,
    no_mp4: bool,
    no_ken_burns: bool,
) -> None:
    """Build 1080x1920 frames, TTS audio, SRT/ASS subtitles, render plan, and final MP4."""
    spec = VideoProjectSpec.model_validate_json(project_json.read_text(encoding="utf-8"))
    artifacts = build_project(
        project=spec,
        output_root=output_dir,
        tts_provider=tts_provider,
        render_mp4=not no_mp4,
        enable_ken_burns=not no_ken_burns,
    )
    click.echo(
        json.dumps(
            {
                "project_dir": str(artifacts.project_dir),
                "total_duration_sec": artifacts.total_duration_sec,
                "srt_path": str(artifacts.srt_path),
                "ass_path": str(artifacts.ass_path),
                "render_plan": str(artifacts.render_plan_path),
                "powershell_script": str(artifacts.powershell_script_path),
                "ffmpeg_available": artifacts.ffmpeg_available,
                "rendered_mp4": artifacts.rendered_mp4,
                "output_mp4": str(artifacts.output_mp4_path) if artifacts.output_mp4_path else None,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


@main.command("fetch-asset")
@click.option("--source", type=click.Choice(["wikimedia", "nasa", "pexels"]), required=True)
@click.option("--query", required=True)
@click.option("--limit", default=3, show_default=True)
@click.option("--download-first", type=click.Path(path_type=Path), default=None)
def fetch_asset_cmd(source: str, query: str, limit: int, download_first: Path | None) -> None:
    """Search and optionally download legal visual assets with license sidecars."""
    if source == "wikimedia":
        results = search_wikimedia_commons(query, limit=limit)
    elif source == "nasa":
        results = search_nasa_images(query, limit=limit)
    else:
        results = search_pexels_photos(query, limit=limit)

    payload = [
        {
            "title": r.title,
            "download_url": r.download_url,
            "page_url": r.page_url,
            "license": r.license.model_dump(),
        }
        for r in results
    ]
    click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
    if download_first and results:
        saved = download_asset(results[0], download_first)
        click.echo(f"Downloaded first result + license sidecar to: {saved}")


@main.command("log-experiment")
@click.option("--ledger", type=click.Path(path_type=Path), default=Path("data/experiments.csv"), show_default=True)
@click.option("--video-id", required=True)
@click.option("--market", type=click.Choice([m.value for m in MarketCode]), required=True)
@click.option("--language", type=click.Choice([l.value for l in LanguageCode]), required=True)
@click.option("--niche", required=True)
@click.option("--hook-style", required=True)
@click.option("--duration-sec", type=float, required=True)
@click.option("--views", "views_total", type=int, default=0)
@click.option("--qualified-views", type=int, default=0)
@click.option("--retention-5s", type=float, default=0.0)
@click.option("--avg-watch", type=float, default=0.0)
@click.option("--completion-pct", type=float, default=0.0)
@click.option("--new-followers", type=int, default=0)
@click.option("--rpm", type=float, default=0.0)
@click.option("--earnings", type=float, default=0.0)
@click.option(
    "--status",
    type=click.Choice([s.value for s in ExperimentStatus]),
    default="pending",
    show_default=True,
)
@click.option("--minutes", type=float, default=15.0)
@click.option("--cost", type=float, default=0.0)
@click.option("--notes", default="")
def log_experiment_cmd(
    ledger: Path,
    video_id: str,
    market: str,
    language: str,
    niche: str,
    hook_style: str,
    duration_sec: float,
    views_total: int,
    qualified_views: int,
    retention_5s: float,
    avg_watch: float,
    completion_pct: float,
    new_followers: int,
    rpm: float,
    earnings: float,
    status: str,
    minutes: float,
    cost: float,
    notes: str,
) -> None:
    """Append one published video experiment record to the CSV ledger."""
    rec = ExperimentRecord(
        video_id=video_id,
        published_date=date.today(),
        market=MarketCode(market),
        language=LanguageCode(language),
        niche=niche,
        hook_style=hook_style,
        duration_sec=duration_sec,
        views_total=views_total,
        qualified_views=qualified_views,
        five_sec_retention_pct=retention_5s,
        avg_watch_sec=avg_watch,
        completion_rate_pct=completion_pct,
        new_followers=new_followers,
        rpm_usd=rpm,
        earnings_usd=earnings,
        status=ExperimentStatus(status),
        production_minutes=minutes,
        cost_usd=cost,
        notes=notes,
    )
    append_experiment(ledger, rec)
    click.echo(f"Logged {video_id} to {ledger}")


@main.command("report-experiments")
@click.option("--ledger", type=click.Path(path_type=Path), default=Path("data/experiments.csv"), show_default=True)
@click.option("--out", "out_path", type=click.Path(path_type=Path), default=None)
def report_experiments_cmd(ledger: Path, out_path: Path | None) -> None:
    """Generate a Markdown KPI and Go/Iterate/Stop report from the experiment ledger."""
    records = load_experiments(ledger)
    md = render_markdown_report(records)
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
        click.echo(f"Wrote report to {out_path}")
    else:
        click.echo(md)


if __name__ == "__main__":
    main()
