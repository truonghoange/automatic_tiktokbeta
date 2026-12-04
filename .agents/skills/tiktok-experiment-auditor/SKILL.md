---
name: tiktok-experiment-auditor
description: >-
  Tracks 12-18 video TikTok Creator Rewards validation batches in CSV, computes 5-second
  retention, completion rate, qualified-view ratio, RPM, and unoriginality strike counts,
  and outputs a quantitative GO / ITERATE / STOP decision. Use this skill when logging
  published video metrics or deciding whether to scale, pivot, or stop a niche.
---

# TikTok Experiment Tracker & Go/No-Go Auditor

Use this skill after publishing videos from a test batch to evaluate real performance objectively before spending more budget on tools, TTS, or scaling.

## Steps

1. **Log Each Published Video (After 48–72 Hours of FYP Distribution)**
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto log-experiment `
     --ledger data/experiments.csv `
     --video-id jp_keigo_01 `
     --market JP `
     --language ja `
     --niche keigo_quiz `
     --hook-style quiz_3s `
     --duration-sec 68.5 `
     --views 12400 `
     --qualified-views 3100 `
     --retention-5s 64.0 `
     --avg-watch 21.5 `
     --completion-pct 24.0 `
     --new-followers 95 `
     --rpm 0.42 `
     --earnings 1.30 `
     --status eligible `
     --minutes 18 `
     --cost 0.01 `
     --notes "Strong save rate on quiz reveal"
   ```

2. **Generate Quantitative Batch Report**
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto report-experiments --ledger data/experiments.csv --out output/batch_report.md
   ```

3. **Apply Strict Decision Rules**
   - **STOP (Immediate Redesign):** `>= 3` videos flagged `disqualified_unoriginal` within 30 days (TikTok's 5-strike rolling 30-day rule risks full CRP removal), OR after 12+ videos average 5-second retention `< 40%` and average watch time `< 10s`.
   - **ITERATE:** Fewer than 12 videos logged, OR mixed retention (`40–59%` 5s retention). Isolate the highest-performing `hook_style`, drop weak hooks, and run 6–10 more videos.
   - **GO (Scale Carefully):** `>= 12` videos logged, **0 originality disqualifications**, avg 5-second retention `>= 60%`, avg watch time `>= 18s`, and non-zero RPM `>= $0.25`.

4. **Verification**
   Confirm `data/experiments.csv` parses cleanly and `output/batch_report.md` displays the updated aggregate metrics and verdict.
