---
name: tiktok-video-builder
description: >-
  Executes the local Python + FFmpeg pipeline to fetch legal visual assets, render
  1080x1920 vertical scene frames, synthesize audio, generate TikTok-safe SRT/ASS
  subtitles, and assemble final >60s MP4 videos. Use this skill when building videos
  from a validated VideoProjectSpec JSON or diagnosing local media tooling.
---

# Local TikTok >60s Video Builder

Run this end-to-end procedure to turn a validated `VideoProjectSpec` JSON into publish-ready vertical assets and MP4 output.

## Steps

1. **Check Local Environment Health**
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto doctor
   ```
   Verify:
   - Fonts resolved for target language (`YuGothB.ttc` for `ja`, `malgunbd.ttf` for `ko`, `segoeuib.ttf` for `en`).
   - `ffmpeg` detected. If `NOT FOUND`, install via `winget install Gyan.FFmpeg.Essentials` (and restart terminal) or `pip install imageio-ffmpeg`.

2. **Optionally Fetch Legal Visual Assets (with License Sidecars)**
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto fetch-asset --source nasa --query "james webb nebula" --download-first assets/jwst.jpg
   python -m tiktok_auto fetch-asset --source wikimedia --query "Hokusai Great Wave" --download-first assets/wave.jpg
   ```
   Every downloaded image writes a `.license.json` sidecar; copy its `license` fields into the matching scene in the project JSON.

3. **Validate Before Rendering**
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto validate examples/<project_id>.json
   ```

4. **Build Frames, Audio, Subtitles & MP4**
   - **Dry-run / preview mode** (zero cost, works offline):
     ```powershell
     $env:PYTHONPATH="src"
     python -m tiktok_auto build examples/<project_id>.json --tts-provider offline_mock --output-dir output
     ```
   - **Production TTS mode** (examples: `--tts-provider voicevox` for local JP VOICEVOX Engine at `127.0.0.1:50021`, `--tts-provider supertonic` for KR, `--tts-provider kokoro` for EN/JP, `--tts-provider openai` for cloud TTS):
     ```powershell
     $env:PYTHONPATH="src"
     python -m tiktok_auto build examples/<project_id>.json --tts-provider voicevox --output-dir output
     ```

5. **Post-Build Verification Checklist**
   Inspect `output/<project_id>/render_plan.json` and confirm:
   - `creator_rewards_duration_ok` is `true` (`total_duration_sec > 60.0`, ideally `>= 62.0`).
   - All `frames/*.png` are `1080x1920` with readable native text and zero overlapping UI zones.
   - `<project_id>.ass` places subtitles above TikTok's bottom overlay (`MarginV: 400`, `MarginR: 150`).
   - If `ffmpeg` was unavailable during build, run `output/<project_id>/render.ps1` after installing FFmpeg.
   - Upload manually via **TikTok Studio** (or TikTok Draft API `video.upload`) and enable TikTok's AI-generated content toggle if `ai_disclosure_required` is `true`.
