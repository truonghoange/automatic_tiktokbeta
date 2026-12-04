# Cẩm Nang TikTok Beta / Creator Rewards Toàn Tập (2026)

> **Cập nhật:** 05/12/2026  
> **Phạm vi:** Tổng hợp đa nguồn từ tài liệu chính thức của TikTok, C2PA, phân tích cộng đồng thực chiến (VOZ 14 trang giai đoạn 11/2025–11/2026, Reddit `r/Tiktokhelp` / `r/TikTokCreators`, blog creator Nhật `note.com`, báo công nghệ Hàn `ZDNet Korea` / `News1`), kèm kiến trúc tự động hóa nội dung gốc > 60 giây chạy local trên Windows + Python 3.13.  
> **Quy ước độ tin cậy:** `[Chính thức]` = tài liệu TikTok/C2PA/cơ quan chức năng; `[Cộng đồng]` = lặp lại nhất quán trên nhiều dashboard/thảo luận độc lập; `[Lời kể]` = kinh nghiệm cá nhân chưa xác minh độc lập.

---

## Mục Lục

1. [Bản chất TikTok Creator Rewards (2025–2026)](#1-bản-chất-tiktok-creator-rewards-20252026)
2. [Ma trận 8 thị trường & So sánh sâu Nhật – Hàn – Mỹ/EU](#2-ma-trận-8-thị-trường--so-sánh-sâu-nhật--hàn--mỹeu)
3. [Chính sách AI (AIGC), C2PA, VeraDura & Luật 5 gậy / 30 ngày](#3-chính-sách-ai-aigc-c2pa-veradura--luật-5-gậy--30-ngày)
4. [Thực tế cộng đồng: Vì sao 90% người mới gãy & Bẫy mua acc / KYC](#4-thực-tế-cộng-đồng-vì-sao-90-người-mới-gãy--bẫy-mua-acc--kyc)
5. [Đề xuất chiến lược chọn thị trường & ngách > 60 giây](#5-đề-xuất-chiến-lược-chọn-thị-trường--ngách--60-giây)
6. [Kiến trúc kỹ thuật & Stack tự động hóa Local (0 USD – 0,03 USD/video)](#6-kiến-trúc-kỹ-thuật--stack-tự-động-hóa-local-0-usd--003-usdvideo)
7. [Lộ trình kiểm chứng 30 ngày & Khung quyết định Go / Iterate / Stop](#7-lộ-trình-kiểm-chứng-30-ngày--khung-quyết-định-go--iterate--stop)

---

## 1. Bản chất TikTok Creator Rewards (2025–2026)

"TikTok Beta" là cách gọi quen thuộc tại Việt Nam cho **Creativity Program Beta**, chương trình đã chính thức rời giai đoạn beta từ **18/03/2024** và mang tên **Creator Rewards Program (CRP)** `[Chính thức]`.

### 1.1. Điều kiện tham gia `[Chính thức]`
* **Quốc gia hỗ trợ (8 nước tính đến 12/2026):** Mỹ (US), Anh (UK), Đức (DE), Pháp (FR), Nhật Bản (JP), Hàn Quốc (KR), Brazil (BR), và **Mexico (MX — mở từ 10/2025)**. Việt Nam **không** thuộc danh sách.
* **Độ tuổi:** Từ **18 tuổi trở lên** tại 7 nước; riêng **Hàn Quốc yêu cầu 19+ tuổi**.
* **Người theo dõi:** Tối thiểu **10.000 followers thật** tại **cả 8 nước**. *(Đính chính tin đồn: Một số blog cũ ghi Hàn/Nhật cần 50.000 follow — thực tế TikTok Hàn Quốc đã hạ ngưỡng từ 50.000 xuống 10.000 từ Q4/2024 và Nhật Bản cũng áp dụng mốc 10.000).*
* **Lượt xem 30 ngày:** Tối thiểu **100.000 lượt xem hợp lệ** trong 30 ngày trước khi đăng ký.
* **Loại tài khoản:** Bắt buộc là **Tài khoản Cá nhân (Personal Account)** ở trạng thái tốt. Tài khoản Doanh nghiệp (Business), tổ chức, chính trị bị loại.

### 1.2. Cơ chế tính tiền: "Qualified Views" mới là thứ tạo ra tiền `[Chính thức]`
TikTok **không** trả tiền theo tổng lượt xem hiển thị công khai trên profile. Một lượt xem chỉ được tính là **Qualified View (Lượt xem đủ điều kiện)** khi thỏa mãn đồng thời:
1. Video dài **trên 60 giây** và được đăng **sau khi** tài khoản đã vào chương trình.
2. Lượt xem đến từ **For You feed** (lượt xem từ trang cá nhân, tab Following, link nhúng ngoài không tính).
3. Người xem ở lại tối thiểu **5 giây**.
4. Là **lượt xem duy nhất** của mỗi tài khoản (xem lặp, bot, quảng cáo trả phí, hoặc người bấm *"Không quan tâm"* bị lọc bỏ).
5. Video phải chạm sàn tối thiểu **1.000 lượt xem đủ điều kiện** mới bắt đầu nhảy tiền (dưới 1.000 sẽ hiển thị 0 USD).
6. **Vị trí người xem quyết định tiền:** Chỉ lượt xem từ người dùng ở nhóm quốc gia hỗ trợ mới có giá trị thưởng cao; lượt xem đổ về từ Việt Nam hoặc nước không hỗ trợ ("view tạp") kéo RPM rơi thẳng về sát 0 USD `[Chính thức + Cộng đồng]`.

* **Thực tế tỷ lệ chuyển đổi:** Trên dashboard cộng đồng, thường chỉ **10%–30% tổng lượt xem** trở thành *qualified views* `[Cộng đồng]`. Tức là 1 triệu view tổng có thể chỉ cho 200.000–300.000 lượt xem đủ điều kiện.
* **Định dạng bị loại trừ `[Chính thức]`:** Video <= 60 giây, Duet, Stitch, Photo Mode (ảnh trượt), TikTok Series, nội dung tài trợ/quảng cáo trả phí, và video re-up/không nguyên gốc.

### 1.3. Công thức RPM & Thưởng bổ sung `[Chính thức]`
TikTok không công bố mức RPM cố định. RPM biến động theo từng video dựa trên 4 trụ cột + nhu cầu quảng cáo:
1. **Tính nguyên bản (Originality):** Ý tưởng, kịch bản, dàn dựng và góc nhìn riêng.
2. **Thời lượng xem (Play Duration):** Thời gian xem trung bình + tỷ lệ xem hết video.
3. **Giá trị tìm kiếm (Search Value):** Khớp từ khóa người dùng đang tìm (theo dõi qua *Creator Search Insights*).
4. **Tương tác (Audience Engagement):** Bình luận, lưu video (Save), chia sẻ, thích.
5. **Additional Rewards / Special Rewards Program (SRP):** Tầng thưởng cộng thêm (ở Hàn Quốc có chương trình **Creator Rewards 2X** cho video tiếng Hàn >60s và **SRP thưởng tới 3x** ở các mảng ưu tiên như giải trí/thể thao/giáo dục) `[Chính thức]`.

---

## 2. Ma trận 8 thị trường & So sánh sâu Nhật – Hàn – Mỹ/EU

| Thị trường | Ngưỡng tuổi / Follow | RPM tham khảo (`[Cộng đồng]`, USD / 1k qualified views) | Độ cạnh tranh & Khả năng lên view | Yêu cầu KYC / Thuế `[Chính thức]` | Đánh giá tổng quan |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Mỹ (US)** | 18+ / 10k | **0,40 – 1,50+** (Tài chính/Tech có thể 1,50–2,00+) | Cực cao; trần view lớn nhất nhưng lọc bản quyền/AI gắt nhất; VOZ báo hay bị 0 view nếu up từ web PC sớm | **W-9 (SSN / ITIN / US LLC EIN)**, báo cáo 1099-NEC, PayPal/ngân hàng Mỹ | Trần tiền cao nhất, nhưng rào cản thuế/KYC gắt nhất nếu không có pháp nhân/đối tác Mỹ |
| **Anh (UK)** | 18+ / 10k | **0,35 – 0,90** | Cao; dùng tiếng Anh như Mỹ nhưng bớt bão hòa hơn đôi chút | ID Anh + địa chỉ, HMRC Self Assessment, báo cáo UK DAC7 | Phương án thay thế tốt cho thị trường tiếng Anh |
| **Đức / Pháp (DE / FR)** | 18+ / 10k | **0,30 – 0,85** | Trung bình – cao; cộng đồng VN hay chọn để tránh kẹt 0 view web PC của Mỹ | KYC EU, VAT/TIN (Đức có *Gewerbe/Freiberufler*) | Dễ lên view ban đầu hơn Mỹ nhưng đòi hỏi bản địa hóa ngôn ngữ Đức/Pháp tự nhiên |
| **Nhật Bản (JP)** | 18+ / 10k | **0,15 – 0,75** (20–80 JPY / 1k view) | Trung bình; khán giả chuộng nội dung telop rõ ràng, trung thành cao nhưng **siêu gắt bản quyền** | ID Nhật / Zairyu Card + My Number + thuế *Kakutei Shinkoku* (visa du học bị giới hạn) | **Rất hợp làm faceless tự động nội dung gốc** (VOICEVOX + telop), nhưng tuyệt đối cấm re-up anime/TV |
| **Hàn Quốc (KR)** | **19+** / 10k | **0,25 – 0,80+** (có **2X / SRP tới 3x** cho nội dung bản địa chuẩn; nhưng VOZ ghi nhận acc view tạp/không đạt chuẩn rơi < 0,01 USD) | Trung bình – cao; nhịp dựng nhanh, người xem rất nhạy với TTS/dịch máy | Xác thực tên thật (*실명인증*) qua nhà mạng Hàn + RRN/ARC, thuế NTS | Tiềm năng cao nhờ thưởng 2X/SRP nếu tiếng Hàn chuẩn; dễ tụt RPM thảm nếu dính view tạp hoặc tiếng Hàn gượng |
| **Brazil / Mexico (BR / MX)** | 18+ / 10k | **0,05 – 0,25** | Thấp – trung bình | BR: **CPF/CNPJ**; MX: **RFC + CURP** | RPM quá thấp cho mô hình chỉ ăn view; chỉ hợp làm phễu affiliate/sản phẩm số |

### Phân tích riêng lựa chọn Nhật vs. Hàn (dành cho bạn)
* **Vì sao Nhật Bản dễ tự động hóa hơn Hàn Quốc ở giai đoạn đầu?**
  1. **Văn hóa xem video "đọc chữ + nghe kể":** Người Nhật cực quen với phong cách video giải thích (解説), đố vui, trivia (`雑学`), chữ telop to rõ, chuyển slide mạch lạc — khớp hoàn toàn với pipeline render tự động bằng Python + FFmpeg.
  2. **Hệ sinh thái giọng đọc local miễn phí chuẩn bản địa:** **VOICEVOX** (Zundamon, Shikoku Metan...) chạy local 0 USD, được phép dùng thương mại khi ghi rõ credit (`VOICEVOX:ずんだもん`) và đã quá quen thuộc trên TikTok Nhật.
  3. **Bẫy chết người tại Nhật cần né 100%:** Luật bản quyền Nhật xử lý hình sự rất nặng (tháng 11/2025 cảnh sát Hyogo đã bắt giữ người đăng clip sân khấu lên TikTok sau báo cáo của ACCS; án lệ "fast movie" từng bị phạt dân sự 500 triệu yên) `[Chính thức]`. Tuyệt đối **không** cắt ghép anime, manga, TV show hay nhạc CD Nhật.
* **Khi nào nên chọn Hàn Quốc?**
  1. Khi bạn có thể kiểm soát chất lượng câu chữ tiếng Hàn (phân biệt đúng kính ngữ `존댓말` cho kiến thức/tài chính vs văn nói `반말` cho trivia/đời sống) và dựng nhịp cắt nhanh (2–3 giây/nhịp, chữ *tomak* có từ khóa tô vàng).
  2. Tránh bẫy RPM < 0,01 USD (như báo cáo trên VOZ tháng 03/2026) bằng cách giữ 100% nội dung tiếng Hàn bản địa, tối ưu Search Value và tránh kéo view tạp ngoài Hàn Quốc.

---

## 3. Chính sách AI (AIGC), C2PA, VeraDura & Luật 5 gậy / 30 ngày

### 3.1. Bước ngoặt kiểm duyệt 2025–2026 `[Chính thức]`
* **Gắn nhãn AI bắt buộc:** Phải bật công tắc **AI-generated content** nếu video chứa hình ảnh/giọng nói/cảnh quay *chân thực* do AI tạo hoặc chỉnh sửa đáng kể. Dùng AI hỗ trợ kịch bản, phụ đề, chỉnh màu không cần bật nhãn.
* **C2PA Content Credentials:** TikTok đã trở thành thành viên Ban điều hành C2PA (07/2026) và tự đọc metadata C2PA để gắn nhãn tự động hơn 3 tỷ video (11/2026).
* **VeraDura (thủy vân vô hình):** Triển khai từ 11/2025–2026 giúp nhận diện nội dung AI ngay cả khi đã xóa metadata hoặc tải về đăng lại.
* **Manage Topics Slider:** Người dùng có thể kéo giảm tỷ lệ nội dung AI trên For You feed.

### 3.2. Gắn nhãn AI KHÔNG cứu được lỗi "Không nguyên gốc"
* **AI-assisted (ĐƯỢC CHẤP NHẬN):** Kịch bản gốc có góc nhìn/nghiên cứu riêng + đồ họa/biểu đồ/slide tự thiết kế bằng code + ảnh Public Domain/CC0/Pexels/tự quay màn hình + giọng đọc tự nhiên + nhịp dựng có thay đổi hình ảnh liên tục (mỗi 4–7 giây).
* **AI Slop / Re-up (BỊ LOẠI):** Cắt clip YouTube/podcast/phim rồi đổi khung/thêm sub; đọc nguyên văn bài Reddit/Namuwiki trên nền gameplay lặp; chuỗi ảnh AI tĩnh không có nội dung biến đổi.
* **Luật 5 gậy trong 30 ngày `[Cộng đồng]`:** Tích lũy **5 video bị gắn cờ không nguyên gốc/chất lượng thấp trong 30 ngày trượt** sẽ tự động đá tài khoản khỏi Creator Rewards, đóng băng phần thưởng chờ duyệt và khóa đăng ký lại 30 ngày.
* **Cảnh báo về làn sóng quét nhầm:** Tháng 12/2025 từng xảy ra đợt quét nhầm hàng loạt tại Nhật và toàn cầu khiến nhiều kênh gốc rơi doanh thu về 0 và nút kháng nghị trong app tự động từ chối sau vài giây `[Cộng đồng]`. **Bài học:** Không bao giờ để TikTok CRP là nguồn thu duy nhất — luôn chạy song song **YouTube (Long-form/Shorts)** hoặc **Affiliate/Sản phẩm số** bằng chính bộ video đó.

---

## 4. Thực tế cộng đồng: Vì sao 90% người mới gãy & Bẫy mua acc / KYC

Tổng hợp đối chiếu từ **14 trang thảo luận VOZ (`1168685`, 11/2025–11/2026)** và **Reddit `r/Tiktokhelp` / `r/TikTokCreators`**:

| Lời quảng cáo của "thầy bà" / bán khóa học | Thực tế trên Dashboard cộng đồng (`[Cộng đồng]`) |
| :--- | :--- |
| *"Auto AI 100%, không cần kỹ năng, tháng 30–50 triệu"* | Kênh AI công thức/re-up thường bị kẹt **0–200 view**, rơi RPM về **0,01–0,10 USD**, hoặc dính 5 gậy *unoriginal* trong 30 ngày. |
| *"1 triệu view nước ngoài = 1.000 USD"* | Chỉ **10%–30% view tổng** là qualified view. 1M view tổng × 25% qualified × 0,40 USD RPM = **~100 USD**, chưa trừ chi phí/thuế. |
| *"Mua acc bật kiếm tiền (BKT) về đăng là rút tiền ngay"* | Đổi thiết bị/IP/ngách đột ngột dễ dính **lỗi bảo mật (Security Issue)** mất quyền kháng cáo, bị **tụt follow buff** xuống dưới 10k là rớt chương trình, bị lừa đảo mua acc (VOZ `#210`), và **kẹt ở bước KYC/thuế khi rút tiền**. |
| *"Lấy video YouTube cũ chưa có trên TikTok thì không dính bản quyền"* | Bản quyền tồn tại từ lúc tác phẩm ra đời; ngoài DMCA, TikTok lọc riêng tính nguyên bản và chất lượng thấp (*lỗi chất lượng thấp* — VOZ `#180`). |

### Nút thắt pháp lý & Rút tiền (Payout) cần giải quyết TRƯỚC khi dồn vốn
* Khi rút thưởng, TikTok yêu cầu **quốc gia tài khoản + giấy tờ KYC + mã số thuế + tài khoản nhận tiền khớp nhau** `[Chính thức]`.
* Nếu bạn sống tại Việt Nam và muốn xây tài sản bền vững (không sợ bị đóng băng tiền):
  1. **Phương án song song an toàn nhất:** Dùng cùng một pipeline video dọc/ngang > 60 giây để đăng **YouTube** (Việt Nam được bật kiếm tiền, xác minh AdSense/thuế và nhận tiền ngân hàng hợp pháp 100%).
  2. **Nếu làm TikTok CRP tại Nhật/Hàn/Mỹ:** Cần có pháp nhân hoặc đối tác/người thân cư trú hợp pháp tại nước đó đứng tên KYC, khai thuế và chia doanh thu minh bạch bằng thỏa thuận rõ ràng — không dùng giấy tờ giả hoặc dịch vụ lách rủi ro mất trắng số dư.

---

## 5. Đề xuất chiến lược chọn thị trường & ngách > 60 giây

Từ toàn bộ dữ liệu trên, phương án **rủi ro thấp nhất – tự động hóa tốt nhất – giữ chân >60s cao nhất** cho giai đoạn kiểm chứng đầu tiên:

* **Thị trường ưu tiên #1 (theo sở thích của bạn): Nhật Bản (JP)** — nhờ hệ sinh thái **VOICEVOX local miễn phí** + gu khán giả rất hợp video **telop/slide/biểu đồ/đố vui** sạch sẽ.
* **Thị trường ưu tiên #2 (hoặc chạy song song bản tiếng Anh để so RPM): Mỹ/Anh (EN)** — cùng bộ data/template, chỉ đổi kịch bản + giọng **Kokoro-82M** (Apache 2.0, miễn phí thương mại) để test thêm trên cả YouTube/TikTok.
* **Thị trường ưu tiên #3: Hàn Quốc (KR)** — chỉ mở rộng sau khi có quy trình duyệt kính ngữ tiếng Hàn kỹ và dùng giọng **Supertonic** local hoặc **Azure S0 / OpenAI TTS**.

### Top 5 ngách khởi đầu tốt nhất (chi tiết đủ 14 ngách xem tại [NICHE_MATRIX_JP_KR_EN.md](./NICHE_MATRIX_JP_KR_EN.md))
1. **Đố vui tiếng Nhật / Kính ngữ / Sai lầm công sở (`大人の日本語・敬語クイズ`)** — Dễ tự động hóa **1/5**, giữ người xem tới giây 65+ để xem đáp án, 100% đồ họa tự render bằng Python + FFmpeg.
2. **So sánh dữ liệu & Tài chính lãi kép (`新NISA・複利計算` / `경제 데이터 비교` / Compound Math)** — Dễ tự động hóa **1/5**, biểu đồ Matplotlib tự vẽ 100% nguyên bản, RPM thuộc nhóm cao nhất thị trường.
3. **Trivia đời thường & Giải thích "Tại sao..." (`雑学・なぜシリーズ`)** — Dễ tự động hóa **2/5**, giọng VOICEVOX + ảnh Pexels/Pixabay + thẻ tóm tắt.
4. **Bí ẩn Vũ trụ NASA & Kho tàng Public Domain (`宇宙雑学` / Deep Space / Old Patents)** — Dùng ảnh/video **NASA Public Domain** & **Wikimedia Commons PD**, tự động thêm hiệu ứng Ken Burns không rung.
5. **Mẹo công cụ văn phòng / Excel / AI (`직장인 칼퇴 꿀팁`)** — Tự quay màn hình thao tác thật (0% rủi ro bản quyền), tự động cắt ghép + tạo phụ đề.

---

## 6. Kiến trúc kỹ thuật & Stack tự động hóa Local (0 USD – 0,03 USD/video)

Toàn bộ stack đã được kiểm chứng tương thích **Windows + Python 3.13** trên máy của bạn:

```text
Chủ đề (Backlog)
  -> Sinh kịch bản >65s chuẩn JSON Schema (Template Local / Codex CLI / OpenAI / Gemini)
  -> Kiểm duyệt tự động Pre-Flight (thời lượng >62s, hook 3-6s, nguồn bản quyền hợp lệ, nhãn AI)
  -> Tạo hình 1080x1920 tự động (Pillow cards / Quiz / Matplotlib charts / Wikimedia-NASA-Pexels)
  -> Tạo giọng đọc (VOICEVOX local JP / Supertonic local KR / Kokoro-82M EN / OpenAI / Azure S0)
  -> Tạo phụ đề SRT + ASS chống che UI TikTok (hoặc căn mốc bằng faster-whisper / VOICEVOX phoneme)
  -> Ghép video FFmpeg (1080x1920, 30fps, yuv420p, Ken Burns không rung, +faststart)
  -> Kiểm tra thủ công 30 giây & Đăng qua TikTok Studio (hoặc Draft API `video.upload`)
  -> Ghi sổ thí nghiệm CSV -> Đánh giá Go / Iterate / Stop
```

### Cảnh báo giấy phép công cụ (rất quan trọng cho kênh kiếm tiền!)
* **`edge-tts` (KHÔNG có bản quyền thương mại):** Gọi endpoint Read Aloud người tiêu dùng của Microsoft. Chỉ dùng để dựng nháp/test; khi chạy kênh kiếm tiền hãy chuyển sang **VOICEVOX** (JP, miễn phí thương mại + bắt buộc ghi credit như `VOICEVOX:ずんだもん`), **Supertonic** (KR/EN/JP, OpenRAIL-M/MIT), **Kokoro-82M** (EN/JP, Apache 2.0 — *lưu ý: không có tiếng Hàn*), **Azure AI Speech S0** (~15 USD / 1 triệu ký tự — bản thương mại hợp pháp của chính giọng Edge), hoặc **OpenAI `gpt-4o-mini-tts`** (~15 USD / 1 triệu ký tự).
* **Tích hợp ChatGPT Plus / Codex CLI có sẵn trên máy:** Máy bạn đã cài sẵn `codex-cli 0.154.0`. Bộ tool `tiktok-auto` trong repo này đã tích hợp sẵn chế độ `--provider codex` gọi `codex exec --ephemeral --output-schema ... -o ...` để sinh kịch bản JSON chuẩn cấu trúc trực tiếp vào pipeline.
* **Font chữ trên Windows của bạn:** Đã kiểm tra thực tế có sẵn `YuGothB.ttc` (Nhật), `malgunbd.ttf` (Hàn), `segoeuib.ttf` (Anh/Việt) — không bị lỗi ô vuông ký tự.
* **TikTok Content Posting API:** Giai đoạn thử nghiệm nên **đăng thủ công qua TikTok Studio** (hoặc dùng `video.upload` đẩy vào Inbox/Drafts — tối đa 5 nháp/24h). Direct Post (`video.publish`) khi chưa qua audit bị ép chế độ riêng tư (`SELF_ONLY`) và giới hạn 5 tài khoản test/24h.

---

## 7. Lộ trình kiểm chứng 30 ngày & Khung quyết định Go / Iterate / Stop

### Quy trình thử nghiệm kỷ luật (không đốt tiền sớm)
1. **Tuần 1 (Thiết lập & 6 video nháp):** Chọn **1 thị trường + 1 ngách duy nhất**; cài `ffmpeg` (`winget install Gyan.FFmpeg.Essentials` hoặc `pip install imageio-ffmpeg`) + TTS thương mại hợp lệ; xuất 6 video > 65 giây, test 3 kiểu mở đầu (Hook Câu hỏi sốc / Hook Quiz 3 giây / Hook Biểu đồ đối lập).
2. **Tuần 2–3 (Đăng đều 12–18 video):** Nhịp độ tối ưu là **1 video chất lượng/ngày (5–6 video/tuần)** — không xả spam 3–5 video/ngày.
3. **Tuần 4 (Đo lường bằng `tiktok-auto report-experiments`):**

| Chỉ số KPI (video > 60s) | Ngưỡng **STOP / Đổi ngách** | Ngưỡng **ITERATE / Tối ưu Hook** | Ngưỡng **GO / Nhân rộng** |
| :--- | :--- | :--- | :--- |
| **Gậy không nguyên gốc (30 ngày)** | >= 3 video (cận mức khóa 5 gậy) | 1–2 video (đổi cấu trúc hình ngay) | **0 video** |
| **Giữ chân qua 5 giây đầu** | < 40% | 40% – 59% | **>= 60%** |
| **Thời gian xem trung bình** | < 10 giây | 10 – 17 giây | **>= 18 giây** |
| **Tỷ lệ xem hết (Completion)** | < 10% | 10% – 19% | **>= 20%–30%** (40%+ là mức viral) |
| **Tỷ lệ Qualified Views / Tổng Views** | < 10% (dấu hiệu view tạp) | 10% – 20% | **>= 25%** |
| **Chi phí sản xuất / video** | > 1,00 USD (khi chưa có RPM ổn) | 0,10 – 0,50 USD | **<= 0,05 USD** (pipeline local) |

---

## Tài liệu liên kết trong Repository

* [Ma trận 14 ngách > 60 giây (Nhật / Hàn / Anh)](./NICHE_MATRIX_JP_KR_EN.md)
* [Báo cáo thực tế cộng đồng 2025–2026 (VOZ, Reddit, JP, KR)](./COMMUNITY_INTELLIGENCE_2026.md)
* [Ghi chú nghiên cứu gốc đã chuẩn hóa](../research_tiktok_beta.md)
* [Hướng dẫn chạy công cụ Python `tiktok-auto`](../README.md)
