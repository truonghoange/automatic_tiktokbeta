---
name: tiktok-script-writer
description: >-
  Drafts and validates compliant >65-second TikTok Creator Rewards VideoProjectSpec JSON
  scripts for Japanese, Korean, and English faceless channels using local templates,
  OpenAI Codex CLI, OpenAI SDK, or Gemini SDK. Use this skill when creating new video
  scripts, optimizing 0-5s hooks, or enforcing originality and native JP/KR tone.
---

# TikTok >60s Script Writer & Pre-Flight Validator

Follow this procedure to generate a structured `VideoProjectSpec` JSON that passes TikTok Creator Rewards duration (>60s), retention, licensing, and linguistic standards.

## Steps

1. **Generate Initial Structured Project**
   Choose the appropriate provider (`template` for zero-cost offline, `codex` for local OpenAI Codex CLI, `openai`, or `gemini`):
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto init-script --topic "<TOPIC>" --market JP --niche trivia_data --provider template --out examples/<project_id>.json
   ```
   To delegate drafting to the local OpenAI Codex CLI (ChatGPT Plus / Codex auth):
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto init-script --topic "<TOPIC>" --market JP --niche keigo_quiz --provider codex --out examples/<project_id>.json
   ```

2. **Enforce >60s Retention & Pacing Architecture**
   Edit the JSON scenes to verify:
   - **Scene 1 (`section: "hook"`):** 3–6 seconds max. Zero greeting fluff; state a high-tension premise or question immediately.
   - **Total estimated duration:** Target **65–80 seconds** (never below 62s so faster TTS delivery cannot drop below 60.0s).
   - **Visual pacing:** At least **8 distinct scenes** mixing `slide_card`, `quiz_card`, `data_bar_chart`, or `image_ken_burns` (visual reset every ~6–8 seconds).
   - **Mid-roll re-hook & late payoff:** Place an interactive 3-second quiz or open loop around 20–30s and hold the main reveal (`section: "payoff"`) until after 55–60s.

3. **Apply Native Market Tone & Commercial Licensing Rules**
   - **Japanese (`ja`):** Use a sharp opening hook, then clear polite `です・ます` narration for trivia/explainers; keep on-screen lines concise without awkward mid-word line breaks. If using `voicevox`, include mandatory credit (e.g., `VOICEVOX:ずんだもん`) in `caption` and/or scene credits.
   - **Korean (`ko`):** Keep register strictly consistent (`존댓말` for finance/office/tech; `반말` only for casual Gen-Z trivia). Keep subtitle chunks short (10–18 chars) for mute mobile viewing.
   - **TTS Commercial Check:** Avoid `edge_tts` for monetized uploads (consumer ToS). Prefer `voicevox` (JP), `supertonic` (KR), `kokoro` (EN/JP), `openai`, or Azure Speech S0.
   - **AI Disclosure:** Set `uses_realistic_ai_media: true` and `ai_disclosure_required: true` whenever realistic synthetic visuals/voices are included.
   - **Legal Provenance:** Every scene must declare a valid `license.license_type` (`original`, `public_domain`, `cc0`, `cc_by`, `pexels`, `pixabay`, `nasa_public`).

4. **Run Automated Pre-Flight Validation (Required)**
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto validate examples/<project_id>.json
   ```
   Do not proceed to video rendering until `Passed: True` with zero `ERROR` items.
