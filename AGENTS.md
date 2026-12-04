# Workspace Rules — Automatic TikTok Beta (`automatic_tiktokbeta`)

This repository contains the TikTok Creator Rewards research handbook, Antigravity skills, and local Python automation pipeline for compliant >60-second vertical videos.

## Hard Compliance Guardrails
1. **No copyright evasion or re-up tooling:** Never write code, prompts, or workflows intended to scrape copyrighted YouTube/TikTok/anime/TV/podcast videos and alter them to bypass Content ID or originality checks.
2. **No KYC, tax, or region-bypass instructions:** Never generate scripts or guidance for faking identity documents, tax IDs (SSN/EIN/My Number/RRN), or purchasing/selling accounts.
3. **Mandatory legal provenance:** Every visual scene in a `VideoProjectSpec` must declare an explicit legal `license_type` (`original`, `public_domain`, `cc0`, `cc_by`, `pexels`, `pixabay`, `nasa_public`, `licensed_commercial`).
4. **Strict >60s Creator Rewards margin:** Target **>= 65 seconds** (minimum validated estimate **>= 62 seconds**) so TTS pacing never drops final runtime under 60.0s.
5. **Commercial TTS compliance:** Do not use `edge_tts` for monetized channels (Microsoft consumer ToS). Use `voicevox` (JP, with mandatory character credit such as `VOICEVOX:ずんだもん`), `supertonic` (KR/EN/JP), `kokoro` (EN/JP), `openai`, or Azure AI Speech S0.
6. **AI transparency:** Whenever realistic synthetic media is used, set `uses_realistic_ai_media: true` and `ai_disclosure_required: true`.

## Key Commands
```powershell
$env:PYTHONPATH="src"
python -m tiktok_auto doctor
python -m tiktok_auto init-script --topic "<TOPIC>" --market JP --provider template --out examples/sample_jp.json
python -m tiktok_auto validate examples/sample_jp.json
python -m tiktok_auto build examples/sample_jp.json --tts-provider offline_mock --output-dir output
pytest -v
```
