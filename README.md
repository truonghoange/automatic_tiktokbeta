# Automatic TikTok Beta (`automatic_tiktokbeta`)

Cẩm nang nghiên cứu toàn diện (2026), bộ **Antigravity Skills**, và bộ **công cụ Python chạy local** cho quy trình sản xuất nội dung **nguyên gốc, hợp pháp, dài > 60 giây** hướng tới **TikTok Creator Rewards Program** (ưu tiên Nhật Bản, Hàn Quốc và Anh/Mỹ).

---

## Cấu Trúc Repository

```text
.
├── AGENTS.md                              # Quy tắc cứng cho AI agent (Antigravity & Codex CLI)
├── README.md                              # Hướng dẫn tổng quan & cài đặt nhanh
├── pyproject.toml                         # Khai báo package Python `tiktok-auto`
├── research_tiktok_beta.md                # Ghi chú nghiên cứu gốc đã rà soát & chuẩn hóa
├── docs/
│   ├── CAM_NANG_TIKTOK_BETA_2026.md       # Cẩm nang TikTok Beta / Creator Rewards toàn tập (2026)
│   ├── NICHE_MATRIX_JP_KR_EN.md           # Ma trận 14 ngách faceless > 60 giây hợp pháp (JP/KR/EN)
│   └── COMMUNITY_INTELLIGENCE_2026.md     # Báo cáo thực tế cộng đồng (VOZ 14 trang, Reddit, JP, KR)
├── .agents/skills/                        # 4 Antigravity Workspace Skills tự động kích hoạt
│   ├── tiktok-niche-research/SKILL.md     # Chọn thị trường, ngách & lập backlog 15 chủ đề
│   ├── tiktok-script-writer/SKILL.md      # Sinh & kiểm duyệt kịch bản > 65s (Template/Codex/OpenAI/Gemini)
│   ├── tiktok-video-builder/SKILL.md      # Tải asset hợp pháp, dựng frame 1080x1920, TTS, sub & MP4
│   └── tiktok-experiment-auditor/SKILL.md # Ghi sổ thí nghiệm 12-18 video & ra quyết định GO/ITERATE/STOP
├── examples/                              # Kịch bản JSON mẫu chuẩn > 65 giây (JP / KR / EN)
├── src/tiktok_auto/                       # Package Python local automation (`tiktok-auto`)
│   ├── models.py                          # Pydantic schemas (VideoProjectSpec, LicenseInfo, ExperimentRecord)
│   ├── policy_checker.py                  # Tiền kiểm >60s, hook, bản quyền nguồn, nhãn AI, TTS thương mại
│   ├── script_gen.py                      # Sinh kịch bản: Template offline / Codex CLI / OpenAI / Gemini
│   ├── assets.py                          # Tìm & tải tư liệu hợp pháp (Wikimedia Commons, NASA, Pexels)
│   ├── visuals.py                         # Render frame dọc 1080x1920 (Pillow cards, Quiz, Matplotlib charts)
│   ├── tts.py                             # VOICEVOX (JP), Supertonic (KR), Kokoro-82M (EN/JP), OpenAI, mock
│   ├── subtitles.py                       # Xuất SRT & ASS chống che UI TikTok (+ faster-whisper)
│   ├── assembler.py                       # Ghép video FFmpeg (Ken Burns không rung) + xuất render.ps1
│   ├── tracker.py                         # Sổ theo dõi thí nghiệm CSV & báo cáo Go / Iterate / Stop
│   └── cli.py                             # Giao diện dòng lệnh `tiktok-auto`
└── tests/
    └── test_pipeline.py                   # Bộ test tự động toàn bộ pipeline
```

---

## Cài Đặt Nhanh (Windows + Python 3.11–3.13)

1. **Cài FFmpeg (để xuất MP4 trực tiếp):**
   ```powershell
   winget install Gyan.FFmpeg.Essentials
   ```
   *(Khởi động lại terminal sau khi cài, hoặc cài bản gọn trong Python: `pip install imageio-ffmpeg`.)*

2. **Cài package ở chế độ editable (tuỳ chọn) hoặc chạy trực tiếp qua `PYTHONPATH=src`:**
   ```powershell
   pip install -e .[dev]
   ```

3. **Kiểm tra môi trường:**
   ```powershell
   $env:PYTHONPATH="src"
   python -m tiktok_auto doctor
   ```

---

## Quy Trình Sử Dụng Tối Thiểu

### 1. Tạo kịch bản > 65 giây (0 USD với `template`, hoặc dùng `codex` / `openai` / `gemini`)
```powershell
$env:PYTHONPATH="src"

# Chế độ template miễn phí offline (Nhật Bản)
python -m tiktok_auto init-script --topic "コンビニATMの配置の秘密" --market JP --provider template --out examples/jp_demo.json

# Hoặc gọi trực tiếp OpenAI Codex CLI (ChatGPT Plus / Codex) có sẵn trên máy (đã kiểm chứng end-to-end)
python -m tiktok_auto init-script --topic "コンビニATMの配置の秘密" --market JP --niche trivia_data --provider codex --out examples/jp_codex.json
```

### 2. Tiền kiểm chuẩn Creator Rewards (>60s, bản quyền nguồn, nhãn AI, giấy phép TTS)
```powershell
python -m tiktok_auto validate examples/jp_demo.json
```

### 3. Dựng toàn bộ Frame 1080x1920 + Audio + Phụ đề SRT/ASS + Script FFmpeg / MP4
```powershell
# Chạy thử offline (tạo toàn bộ hình, audio preview, SRT, ASS, render_plan.json và render.ps1)
python -m tiktok_auto build examples/jp_demo.json --tts-provider offline_mock --output-dir output

# Chạy thực tế tiếng Nhật với VOICEVOX Engine local (http://127.0.0.1:50021)
python -m tiktok_auto build examples/jp_demo.json --tts-provider voicevox --output-dir output
```

### 4. Ghi sổ thí nghiệm 12–18 video & đánh giá Go / Iterate / Stop
```powershell
python -m tiktok_auto log-experiment --video-id jp_01 --market JP --language ja --niche keigo_quiz --hook-style quiz_3s --duration-sec 68.5 --views 15000 --qualified-views 4000 --retention-5s 64 --avg-watch 21.5 --completion-pct 26 --rpm 0.42 --earnings 1.68 --status eligible
python -m tiktok_auto report-experiments --out output/batch_report.md
```

---

## Chạy Kiểm Thử Tự Động

```powershell
pytest -v
```
