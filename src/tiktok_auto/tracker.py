"""Experiment batch tracker and Go/Iterate/Stop decision engine for 12-18 video tests."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from tiktok_auto.models import (
    ExperimentRecord,
    ExperimentStatus,
    LanguageCode,
    MarketCode,
)

CSV_COLUMNS = [
    "video_id",
    "published_date",
    "market",
    "language",
    "niche",
    "hook_style",
    "duration_sec",
    "views_total",
    "qualified_views",
    "five_sec_retention_pct",
    "avg_watch_sec",
    "completion_rate_pct",
    "new_followers",
    "rpm_usd",
    "earnings_usd",
    "status",
    "production_minutes",
    "cost_usd",
    "notes",
]


@dataclass
class BatchSummary:
    total_videos: int
    eligible_videos: int
    disqualified_unoriginal: int
    total_views: int
    total_qualified_views: int
    qualified_view_ratio_pct: float
    avg_five_sec_retention_pct: float
    avg_watch_sec: float
    avg_completion_rate_pct: float
    avg_rpm_usd: float
    total_earnings_usd: float
    total_cost_usd: float
    avg_cost_per_video_usd: float
    avg_production_minutes: float
    verdict: str  # "GO" | "ITERATE" | "STOP"
    verdict_reasons: list[str]


def append_experiment(csv_path: Path, record: ExperimentRecord) -> Path:
    """Append one ExperimentRecord row to a UTF-8 CSV ledger."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = csv_path.exists() and csv_path.stat().st_size > 0
    row = {
        "video_id": record.video_id,
        "published_date": record.published_date.isoformat(),
        "market": record.market.value,
        "language": record.language.value,
        "niche": record.niche,
        "hook_style": record.hook_style,
        "duration_sec": f"{record.duration_sec:.2f}",
        "views_total": str(record.views_total),
        "qualified_views": str(record.qualified_views),
        "five_sec_retention_pct": f"{record.five_sec_retention_pct:.2f}",
        "avg_watch_sec": f"{record.avg_watch_sec:.2f}",
        "completion_rate_pct": f"{record.completion_rate_pct:.2f}",
        "new_followers": str(record.new_followers),
        "rpm_usd": f"{record.rpm_usd:.4f}",
        "earnings_usd": f"{record.earnings_usd:.4f}",
        "status": record.status.value,
        "production_minutes": f"{record.production_minutes:.2f}",
        "cost_usd": f"{record.cost_usd:.4f}",
        "notes": record.notes,
    }
    with csv_path.open("a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
    return csv_path


def load_experiments(csv_path: Path) -> list[ExperimentRecord]:
    """Load all ExperimentRecords from a CSV ledger."""
    if not csv_path.exists():
        return []
    records: list[ExperimentRecord] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            if not row.get("video_id"):
                continue
            records.append(
                ExperimentRecord(
                    video_id=row["video_id"],
                    published_date=date.fromisoformat(row["published_date"]),
                    market=MarketCode(row["market"]),
                    language=LanguageCode(row["language"]),
                    niche=row["niche"],
                    hook_style=row["hook_style"],
                    duration_sec=float(row["duration_sec"]),
                    views_total=int(row["views_total"]),
                    qualified_views=int(row["qualified_views"]),
                    five_sec_retention_pct=float(row["five_sec_retention_pct"]),
                    avg_watch_sec=float(row["avg_watch_sec"]),
                    completion_rate_pct=float(row["completion_rate_pct"]),
                    new_followers=int(row["new_followers"]),
                    rpm_usd=float(row["rpm_usd"]),
                    earnings_usd=float(row["earnings_usd"]),
                    status=ExperimentStatus(row["status"]),
                    production_minutes=float(row["production_minutes"]),
                    cost_usd=float(row["cost_usd"]),
                    notes=row.get("notes", ""),
                )
            )
    return records


def summarize_batch(records: list[ExperimentRecord]) -> BatchSummary:
    """Aggregate KPIs and evaluate Go / Iterate / Stop recommendation."""
    if not records:
        return BatchSummary(
            total_videos=0,
            eligible_videos=0,
            disqualified_unoriginal=0,
            total_views=0,
            total_qualified_views=0,
            qualified_view_ratio_pct=0.0,
            avg_five_sec_retention_pct=0.0,
            avg_watch_sec=0.0,
            avg_completion_rate_pct=0.0,
            avg_rpm_usd=0.0,
            total_earnings_usd=0.0,
            total_cost_usd=0.0,
            avg_cost_per_video_usd=0.0,
            avg_production_minutes=0.0,
            verdict="ITERATE",
            verdict_reasons=["No videos logged yet. Publish 12-18 test videos first."],
        )

    n = len(records)
    eligible = sum(1 for r in records if r.status == ExperimentStatus.ELIGIBLE)
    disq_unorig = sum(1 for r in records if r.status == ExperimentStatus.DISQUALIFIED_UNORIGINAL)
    tot_views = sum(r.views_total for r in records)
    tot_qviews = sum(r.qualified_views for r in records)
    q_ratio = (tot_qviews / tot_views * 100.0) if tot_views > 0 else 0.0
    avg_5s = sum(r.five_sec_retention_pct for r in records) / n
    avg_watch = sum(r.avg_watch_sec for r in records) / n
    avg_comp = sum(r.completion_rate_pct for r in records) / n
    rpm_rows = [r.rpm_usd for r in records if r.rpm_usd > 0]
    avg_rpm = sum(rpm_rows) / len(rpm_rows) if rpm_rows else 0.0
    tot_earn = sum(r.earnings_usd for r in records)
    tot_cost = sum(r.cost_usd for r in records)
    avg_cost = tot_cost / n
    avg_mins = sum(r.production_minutes for r in records) / n

    reasons: list[str] = []
    if disq_unorig >= 3:
        verdict = "STOP"
        reasons.append(
            f"High unoriginality strike rate ({disq_unorig}/{n} videos disqualified; "
            "TikTok 5-strike/30-day limit risks full CRP removal). Redesign visual format immediately."
        )
    elif n < 12:
        verdict = "ITERATE"
        reasons.append(f"Sample size too small ({n}/12 minimum videos). Continue batch testing.")
    elif avg_5s >= 60.0 and avg_watch >= 18.0 and disq_unorig == 0 and (avg_rpm == 0 or avg_rpm >= 0.25):
        verdict = "GO"
        reasons.append(
            f"Strong retention (5s={avg_5s:.1f}%, avg_watch={avg_watch:.1f}s) with 0 originality "
            "disqualifications. Safe to scale this format."
        )
    elif avg_5s < 40.0 and avg_watch < 10.0:
        verdict = "STOP"
        reasons.append(
            f"Weak opening retention (5s={avg_5s:.1f}%, avg_watch={avg_watch:.1f}s) across {n} videos. "
            "Pivot niche or hook structure before investing further."
        )
    else:
        verdict = "ITERATE"
        reasons.append(
            f"Mixed signals (5s={avg_5s:.1f}%, avg_watch={avg_watch:.1f}s, q_ratio={q_ratio:.1f}%). "
            "Keep top-performing hook_style and re-test 6-10 videos."
        )

    return BatchSummary(
        total_videos=n,
        eligible_videos=eligible,
        disqualified_unoriginal=disq_unorig,
        total_views=tot_views,
        total_qualified_views=tot_qviews,
        qualified_view_ratio_pct=round(q_ratio, 2),
        avg_five_sec_retention_pct=round(avg_5s, 2),
        avg_watch_sec=round(avg_watch, 2),
        avg_completion_rate_pct=round(avg_comp, 2),
        avg_rpm_usd=round(avg_rpm, 3),
        total_earnings_usd=round(tot_earn, 2),
        total_cost_usd=round(tot_cost, 2),
        avg_cost_per_video_usd=round(avg_cost, 3),
        avg_production_minutes=round(avg_mins, 1),
        verdict=verdict,
        verdict_reasons=reasons,
    )


def render_markdown_report(records: list[ExperimentRecord]) -> str:
    """Format a Markdown KPI report from experiment records."""
    summary = summarize_batch(records)
    lines = [
        "# TikTok Creator Rewards Batch Validation Report",
        "",
        f"**Verdict:** `{summary.verdict}`",
        "",
    ]
    for reason in summary.verdict_reasons:
        lines.append(f"- {reason}")

    lines.extend(
        [
            "",
            "## Aggregate KPIs",
            "",
            "| Metric | Value |",
            "| :--- | :--- |",
            f"| Videos Logged | {summary.total_videos} (Eligible: {summary.eligible_videos}, Unoriginal Flags: {summary.disqualified_unoriginal}) |",
            f"| Total Views / Qualified Views | {summary.total_views:,} / {summary.total_qualified_views:,} ({summary.qualified_view_ratio_pct:.1f}%) |",
            f"| Avg 5-Second Retention | {summary.avg_five_sec_retention_pct:.1f}% |",
            f"| Avg Watch Time | {summary.avg_watch_sec:.1f}s |",
            f"| Avg Completion Rate | {summary.avg_completion_rate_pct:.1f}% |",
            f"| Avg RPM (non-zero) | ${summary.avg_rpm_usd:.3f} |",
            f"| Total Earnings / Cost | ${summary.total_earnings_usd:.2f} / ${summary.total_cost_usd:.2f} |",
            f"| Avg Cost / Production Time | ${summary.avg_cost_per_video_usd:.3f} / {summary.avg_production_minutes:.1f} min |",
            "",
        ]
    )
    return "\n".join(lines)
