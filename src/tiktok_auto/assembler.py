"""FFmpeg video assembly, render-plan generation, and runtime verification."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from tiktok_auto.models import VideoProjectSpec
from tiktok_auto.policy_checker import validate_project
from tiktok_auto.subtitles import build_cues_from_scenes, write_ass, write_srt
from tiktok_auto.tts import synthesize_scene_audio
from tiktok_auto.visuals import render_scene_frame


@dataclass
class BuildArtifacts:
    project_dir: Path
    frames_dir: Path
    audio_dir: Path
    srt_path: Path
    ass_path: Path
    render_plan_path: Path
    powershell_script_path: Path
    output_mp4_path: Path | None
    total_duration_sec: float
    ffmpeg_available: bool
    rendered_mp4: bool


def find_ffmpeg() -> str | None:
    """Locate ffmpeg executable on PATH or via imageio-ffmpeg."""
    on_path = shutil.which("ffmpeg")
    if on_path:
        return on_path
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except Exception:
        pass
    return None


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Escape a filename for both the filter option and the filtergraph parser."""
    filename = path.resolve().as_posix()
    option_value = "".join(f"\\{char}" if char in "\\':" else char for char in filename)
    return "".join(f"\\{char}" if char in "\\'[],;" else char for char in option_value)


def _powershell_literal(argument: str) -> str:
    escaped = "".join(char * 2 if char in "'‘’‚‛" else char for char in argument)
    return f"'{escaped}'"


def build_ffmpeg_scene_command(
    ffmpeg_bin: str,
    image_path: Path,
    audio_path: Path,
    duration_sec: float,
    output_clip: Path,
    fps: int = 30,
    enable_ken_burns: bool = True,
    motion_index: int = 0,
) -> list[str]:
    """Build deterministic FFmpeg command to render one 1080x1920 vertical scene clip."""
    frames = max(int(round(duration_sec * fps)), fps)
    if enable_ken_burns:
        # Smooth alternating zoom-in / zoom-out with 2x pre-upscale for fast CPU rendering
        if motion_index % 2 == 0:
            zoom_expr = f"1+0.08*on/{frames}"
        else:
            zoom_expr = f"1.08-0.08*on/{frames}"
        vf = (
            f"scale=2160:3840:flags=bilinear,"
            f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s=1080x1920:fps={fps},format=yuv420p"
        )
    else:
        vf = f"scale=1080:1920,fps={fps},format=yuv420p"

    return [
        ffmpeg_bin,
        "-y",
        "-loop",
        "1",
        "-i",
        str(image_path),
        "-i",
        str(audio_path),
        "-vf",
        vf,
        "-t",
        f"{duration_sec:.3f}",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-shortest",
        "-movflags",
        "+faststart",
        str(output_clip),
    ]


def build_project(
    project: VideoProjectSpec,
    output_root: Path,
    tts_provider: str | None = None,
    render_mp4: bool = True,
    enable_ken_burns: bool = True,
    strict_compliance: bool = True,
) -> BuildArtifacts:
    """Run full local build: compliance check -> frames -> TTS -> SRT/ASS -> FFmpeg MP4."""
    report = validate_project(project)
    if strict_compliance and not report.passed:
        error_msgs = "; ".join(f"[{e.code}] {e.message}" for e in report.errors)
        raise ValueError(f"Project failed pre-flight compliance check: {error_msgs}")

    project_dir = output_root / project.project_id
    frames_dir = project_dir / "frames"
    audio_dir = project_dir / "audio"
    clips_dir = project_dir / "clips"
    for d in (frames_dir, audio_dir, clips_dir):
        d.mkdir(parents=True, exist_ok=True)

    provider = tts_provider or project.tts_provider
    scene_durations: dict[str, float] = {}
    scene_manifest: list[dict[str, object]] = []

    total_scenes = len(project.scenes)
    for idx, scene in enumerate(project.scenes):
        frame_path = frames_dir / f"{idx + 1:02d}_{scene.scene_id}.png"
        render_scene_frame(
            scene=scene,
            language=project.language,
            output_path=frame_path,
            scene_index=idx,
            total_scenes=total_scenes,
        )

        audio_path, duration_sec = synthesize_scene_audio(
            scene=scene,
            language=project.language,
            output_dir=audio_dir,
            provider=provider,
            voice=project.tts_voice,
            voice_speed=project.voice_speed,
        )
        scene_durations[scene.scene_id] = duration_sec
        scene_manifest.append(
            {
                "index": idx + 1,
                "scene_id": scene.scene_id,
                "section": scene.section.value,
                "frame_path": str(frame_path.resolve()),
                "audio_path": str(audio_path.resolve()),
                "clip_path": str((clips_dir / f"{idx + 1:02d}_{scene.scene_id}.mp4").resolve()),
                "duration_sec": duration_sec,
                "license": scene.license.model_dump(),
            }
        )

    total_duration_sec = round(sum(scene_durations.values()), 3)

    # Subtitles (SRT + TikTok-safe ASS)
    cues = build_cues_from_scenes(project.scenes, scene_durations, project.language)
    srt_path = write_srt(cues, project_dir / f"{project.project_id}.srt")
    ass_path = write_ass(cues, project_dir / f"{project.project_id}.ass", project.language)

    ffmpeg_bin = find_ffmpeg()
    ffmpeg_cmd_name = ffmpeg_bin or "ffmpeg"
    concat_file = project_dir / "concat_list.txt"
    concat_lines = []
    for item in scene_manifest:
        clip_path = Path(str(item["clip_path"])).as_posix().replace("'", r"'\''")
        concat_lines.append(f"file '{clip_path}'")
    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    merged_no_sub = project_dir / f"{project.project_id}_raw.mp4"
    final_mp4 = project_dir / f"{project.project_id}_final.mp4"

    scene_commands = [
        build_ffmpeg_scene_command(
            ffmpeg_bin=ffmpeg_cmd_name,
            image_path=Path(str(item["frame_path"])),
            audio_path=Path(str(item["audio_path"])),
            duration_sec=float(item["duration_sec"]),
            output_clip=Path(str(item["clip_path"])),
            enable_ken_burns=enable_ken_burns,
            motion_index=int(item["index"]),
        )
        for item in scene_manifest
    ]

    concat_cmd = [
        ffmpeg_cmd_name,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_file.resolve()),
        "-c",
        "copy",
        str(merged_no_sub.resolve()),
    ]

    ass_filter_arg = _escape_ffmpeg_filter_path(ass_path)
    burn_cmd = [
        ffmpeg_cmd_name,
        "-y",
        "-i",
        str(merged_no_sub.resolve()),
        "-vf",
        f"ass=filename={ass_filter_arg}",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(final_mp4.resolve()),
    ]

    # Save reproducible render plan & PowerShell runner
    render_plan = {
        "project_id": project.project_id,
        "market": project.market.value,
        "language": project.language.value,
        "total_duration_sec": total_duration_sec,
        "creator_rewards_duration_ok": total_duration_sec > 60.0,
        "ai_disclosure_required": project.ai_disclosure_required,
        "ffmpeg_detected": ffmpeg_bin,
        "srt_path": str(srt_path.resolve()),
        "ass_path": str(ass_path.resolve()),
        "final_mp4_path": str(final_mp4.resolve()),
        "scenes": scene_manifest,
    }
    render_plan_path = project_dir / "render_plan.json"
    render_plan_path.write_text(json.dumps(render_plan, ensure_ascii=False, indent=2), encoding="utf-8")

    ps_lines = [
        "$ErrorActionPreference = 'Stop'",
        "# Auto-generated FFmpeg build script.",
    ]
    for cmd in [*scene_commands, concat_cmd, burn_cmd]:
        quoted = " ".join(_powershell_literal(part) for part in cmd)
        ps_lines.append(f"& {quoted}")
        ps_lines.append("if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }")
    ps_script_path = project_dir / "render.ps1"
    ps_script_path.write_text("\n".join(ps_lines) + "\n", encoding="utf-8-sig")

    rendered = False
    if render_mp4 and ffmpeg_bin:
        if enable_ken_burns:
            from tiktok_auto.motion_renderer import render_smooth_video_mp4

            render_smooth_video_mp4(
                ffmpeg_bin=ffmpeg_bin,
                scenes=project.scenes,
                scene_manifest=scene_manifest,
                language=project.language,
                ass_path=ass_path,
                output_mp4=final_mp4,
            )
        else:
            for cmd in [*scene_commands, concat_cmd, burn_cmd]:
                subprocess.run(cmd, check=True)
        rendered = final_mp4.exists()

    return BuildArtifacts(
        project_dir=project_dir,
        frames_dir=frames_dir,
        audio_dir=audio_dir,
        srt_path=srt_path,
        ass_path=ass_path,
        render_plan_path=render_plan_path,
        powershell_script_path=ps_script_path,
        output_mp4_path=final_mp4 if rendered else None,
        total_duration_sec=total_duration_sec,
        ffmpeg_available=ffmpeg_bin is not None,
        rendered_mp4=rendered,
    )
