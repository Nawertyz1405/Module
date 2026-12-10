# Trạng thái kiểm thử — NawStore Locket

Không mục nào được ghi PASS nếu chưa kiểm thử thực tế.

## Kiểm thử tự động
- **Python** `pytest tests/python` — **74/74 PASS** (gồm 10 bộ lọc miễn phí, Cloudflare + thứ tự dự phòng) (contract backend, ghép ảnh
  Pillow kiểm pixel từng ô, alias preset, các mã lỗi, chuyển model dự phòng).
- **Node** `npm test` — **21/21 PASS** (gồm nhận diện bộ lọc miễn phí từ filterId hoặc nguyên văn prompt, config.js khớp catalog) (client AI định tuyến edit/compose, không báo
  thành công khi backend trả lại ảnh gốc, toàn vẹn catalog/presets/module).

## Bản 2026.12.09-r4 (commit 75717e4) — theo tài liệu "Lỗi và hướng sửa"

Mẫu: mã | nguyên nhân | file sửa | cách sửa | bằng chứng | trạng thái.
"Lỗi đã gặp" = người dùng báo; "nghi vấn" = suy ra từ code, chưa thử trên iPhone.

| Mã | Nguyên nhân | File | Cách sửa | Bằng chứng | Trạng thái |
|---|---|---|---|---|---|
| UP01/UP02 (lỗi đã gặp: đăng ảnh/video "Thử lại") | Nghi vấn mạnh: module **Katem Nguyen (anhtu4n)** đang bật cùng lúc ghi đè `storage_bucket=gs://locket-img`, `storage_bucket_video=gs://locket-video`, `upload_main=false`. NawStore không ghi đè các khoá này. | — (module bên ngoài) | Tắt mọi module Locket khác, chỉ giữ NawStore | Đọc `locketfix.js` của anhtu4n; `grep` NawStore: không có khoá upload/storage | NOT TESTED trên iPhone |
| Thương hiệu (lỗi đã gặp: "Locketgoldbyanhtu4n", "NHỚ BẬT DNS NHA", "từ 10 thg 7, 2026") | Các chuỗi này nằm trong `locketfix.js` / `revenuecat.js` của anhtu4n, ghi đè NawStore khi bật chung | `scripts/nawstore-config.js`, `tools/make_intro.py`, `assets/nawstore-intro.png` | Chip `locketgoldbynaw`, tiêu đề "Welcome Locket Gold", "Ra mắt 14 thg 5, 2026 / Cần hỗ trợ ib zl: 033.789.3954", ảnh đen-vàng mới, đổi campaign, chống cache ảnh; bỏ mục caption "HuyHoang" | Ảnh mới render; node kiểm cú pháp | NOT TESTED trên iPhone |
| AI01/AI02/AI05/BE05 (lỗi đã gặp: "Không thể tạo/áp dụng bộ lọc") | Client chờ 45s nhưng backend cho mỗi provider 90s × 5 lượt; Render free ngủ đông ~50s | `app.py`, `scripts/nawstore-ai-client.js`, `scripts/nawstore-config.js` | Hạn chót tổng 40s cho chuỗi provider; client chờ 56s; mở Locket là ping `/health` để đánh thức backend | Test `test_edit_chain_respects_deadline`; live: prompt "Kính" 200 trong 30,8s, prompt mô tả rõ 200 trong 7,4s | PASS (API) / NOT TESTED (iPhone) |
| AI11/CF05 | Gửi lại cùng ảnh + cùng hiệu ứng tốn quota lần nữa | `scripts/nawstore-ai-client.js` | Trong 5 phút dùng lại kết quả cũ (chỉ lưu dấu vân tay + URL tạm, không lưu ảnh/token) | Node test "Identical repeat request…" | PASS (unit) |
| PB01/PB02/PB05–PB07/PB12 | Backend chỉ chấp nhận 1/2/4 ô | `app.py`, `backend/composition.py`, client, `tools/nawstore_frames.py`, `tools/sync_catalog.py` | Hỗ trợ 3 ô; 6 khung 3 ảnh tự vẽ; menu chia Khung 1 / Photobooth 2 / 3 / 4 ảnh, bỏ hiệu ứng AI lặp trong nhóm khung; thiếu ảnh bị từ chối (không tự nhân bản) | Live Render: 6/6 khung 3 ảnh, 3 ảnh khác nhau đúng thứ tự; 2 ảnh vào khung 3 ô → `invalid_source_count` | PASS (API) / NOT TESTED (iPhone) |
| CM01 Camera Disposable | "Chủ đề máy ảnh" là tính năng gốc của Locket Gold, cổng `camera_theme` đã bật | `scripts/nawstore-config.js` | Không tạo cấu hình giả | Ảnh hồ sơ người dùng đã thấy mục "Chủ đề máy ảnh" | NOT TESTED |
| CF01–CF15 | Cùng URL cho Config và Modules; nhiều module Locket bật cùng lúc | `module/nawstore-locket.module` | Phiên bản r4 + `?v=` mới để làm mới cache | — | Giới hạn: chỉ dùng **một** nơi (khuyến nghị: Modules) và tắt module Locket khác |
| 120 filter / 120 Photobooth / NawStore Studio | Mục tiêu mở rộng | — | Xem bản r5 bên dưới | — | Xem r5 |

## Bản 2026.12.09-r10 — mất cả video 60s, nút âm thanh, Photobooth (lỗi đã gặp)
Toàn bộ script Remote Config không áp dụng (không chỉ filter). Script đã phình 752 KB (r5) → 967 KB (r8) → 839 KB (r9).
Sửa: catalog nhúng dạng mẫu chung + phần khác biệt, giải nén trong script (`nawX`) → **254 KB**; nội dung gửi Locket
giữ nguyên (Node test so khớp từng mục với catalog.json, giới hạn script < 400 KB). Trạng thái: NOT TESTED (iPhone).

## Bản 2026.12.09-r9 — mất nút filter sau r8 (lỗi đã gặp 01:38)

| Mã | Nguyên nhân | File | Cách sửa | Bằng chứng | Trạng thái |
|---|---|---|---|---|---|
| CF/AI mất nút filter | Remote Config trả về 2,3 MB: danh sách filter bị gửi 3 lần (`remote_filters`, `remoteFilters`, `filters`) và nhóm 4 lần; r5 (≈1,75 MB) còn hiện | `scripts/nawstore-config.js`, `tools/sync_catalog.py` | Chỉ gửi khoá snake_case mà Locket gốc dùng (`remote_filters`, `sheet_filters`, `filter_groups`, `picker_filters`); JSON gọn mỗi dòng 1 mục | Node test: output 834 KB < 1,2 MB, danh sách gửi 1 lần | NOT TESTED (iPhone) |

## Bản 2026.12.09-r6 — phản hồi từ iPhone (00:15–00:17)

| Mã | Nguyên nhân | File | Cách sửa | Bằng chứng | Trạng thái |
|---|---|---|---|---|---|
| AI "Không thể áp dụng bộ lọc" (lỗi đã gặp) | Log Render: các yêu cầu từ iPhone bị trả **400** (không phải hết quota). Log cũ không ghi mã lỗi | `app.py`, `backend/net.py` | Ghi log mã lỗi + tên miền ảnh (không ghi URL); chấp nhận thêm subdomain lưu trữ Firebase/Locket và cổng :443; prompt dài của Locket được cắt còn 4000 ký tự thay vì từ chối | Test allowlist; cần iPhone thử lại để đọc log | NOT TESTED (iPhone) |
| Menu "chỉ hiển thị chữ" | Icon là ô chữ cái tự vẽ; ảnh khung có ô trong suốt nên trên nền tối chỉ thấy chữ | `tools/emoji_icons.py`, `tools/sync_catalog.py` | Icon emoji (Noto Color Emoji, giấy phép OFL) cho mọi hiệu ứng; ảnh xem trước khung có ô xám + hình người mẫu | Ảnh xem trước menu | NOT TESTED (iPhone) |
| Nhóm cuối chỉ hiện vài mục | Locket chỉ hiện mỗi filter ở nhóm đầu tiên chứa nó | `tools/sync_catalog.py` | Mỗi filter chỉ nằm trong 1 nhóm, bỏ nhóm rỗng | Node test "every filter is in exactly one group" | PASS (unit) |
| Camera Disposable (chủ đề máy ảnh) | `upsell_features.camera_theme = true` (mọi module tham khảo đặt `false`) | `scripts/nawstore-config.js` | Đặt `false` cho camera_theme và các mục Gold khác | — | NOT TESTED (iPhone) |
| Nền Photobooth | Nền trơn | `tools/photobooth_themes.py` | Hoạ tiết (kẻ ô, caro, chấm bi, sọc), sticker emoji viền trắng ở góc ảnh và lề | Ảnh xem trước | Xem kiểm thử live |

## Bản 2026.12.09-r5 — 120 filter, 130 Photobooth, Camera, Studio

| Mã | Nội dung | File | Cách làm | Bằng chứng kiểm thử | Trạng thái |
|---|---|---|---|---|---|
| FL Camera Filter (20) | 18 bộ lọc máy ảnh tự viết (Disposable, CCD, Digicam, Film, VHS, Polaroid, ngày giờ cam…) + 2 có sẵn; chạy Pillow, không tốn quota AI | `backend/filters.py`, `tools/filter_library.py` | Bộ lọc cục bộ | Live Render 18/18 ảnh khác ảnh gốc; test pixel | PASS (API) |
| FL Studio AI (20) | 16 mới + 4 có sẵn | `tools/filter_library.py` | Prompt riêng, ánh xạ `effectId` | Live 16/16 | PASS (API) |
| FL AI thú cưng (15) | 14 mới + 1 | như trên | | Live 14/14 | PASS (API) |
| FL AI ghép cảnh Hot (25) | 22 mới + 3 | như trên | | Live 21 PASS; `nws_sc_aurora` bị bộ lọc an toàn chặn → ẩn | 24 PASS / 1 BLOCKED (ẩn) |
| FL AI nghệ thuật (20) | 14 mới + 6 | như trên | | Live 1 PASS, 3 hết quota, 10 chưa thử | **7/20 hiện**, 13 NOT TESTED (ẩn) |
| FL AI diện mạo (20) | 10 mới + 10 | như trên + `backend/looks.py` (dịch "kính", "tóc hồng"…) | Tự gõ diện mạo tiếng Việt được bọc thành lệnh sửa ảnh | Live "Kính" 200; 10 mẫu mới chưa thử | **10/20 hiện**, 10 NOT TESTED (ẩn) |
| Tổng thư viện | 120 mục trong 6 nhóm | `tools/sync_catalog.py` | Chỉ bật mẫu có trạng thái PASS trong `tools/filter_status.json` | Node test so catalog với trạng thái | **96/120 đang hiện**; 24 ẩn chờ thử lại khi quota reset (7:00 VN) |
| PB 120 Photobooth | 12 chủ đề (Hàn Quốc, Coquette, Matcha, Y2K, thú cưng, tình yêu, bạn thân, sinh nhật, Tết, Giáng sinh, film, Gold) × 7 bố cục = 76 khung mới; tổng 1 ảnh 37 / 2 ảnh 33 / 3 ảnh 30 / 4 ảnh 30 = **130** | `tools/photobooth_themes.py`, `backend/composition.py` | Khung PNG tự vẽ, không nhân vật có bản quyền | Live Render 20 khung (đủ 12 chủ đề, đủ 7 bố cục): kích thước đúng, mỗi ô chứa đúng ảnh theo thứ tự | PASS (API) / NOT TESTED (iPhone) |
| ST01–ST10 Studio | Trang `/studio` | `backend/studio.py`, `app.py`, `static/studio.html`, `docs/STUDIO.md` | Xem `docs/STUDIO.md` | 9 test tự động; live: trang 200, API trả `studio_disabled` khi chưa đặt mật khẩu | PASS (khoá) / NOT TESTED (đã mở khoá) — cần chủ dự án đặt `STUDIO_ADMIN_TOKEN` |
| ST02, ST08 | Ghi trực tiếp catalog / đồng bộ GitHub, rollback | — | Không làm: Render free không có ổ đĩa lâu dài; không đặt GitHub token lên server | — | NOT DONE (dùng gói nháp + commit) |
| CM01 Camera Disposable gốc | — | — | Không tạo cấu hình giả | — | BLOCKED/NOT TESTED (thay thế: 20 Camera Filter) |

## Kiểm thử trên Render thật — https://naw-locket-photobooth.onrender.com
Ảnh thử: ảnh công khai trên `storage.googleapis.com` (host được allowlist).

| Hạng mục | Kết quả |
| --- | --- |
| `GET /health` | PASS — `configured:true`, `compositionConfigured:true` |
| `GET /v1/diagnostics/models` | PASS — key thấy 68 model, gồm `gemini-2.5-flash-image`, `gemini-3.1-flash-image`, `gemini-3.1-flash-lite-image`, `gemini-3-pro-image` |
| Ghép Photobooth 4 ô (`photobooth_4cut`, 1 ảnh) | PASS — 5,6 s, PNG 1000×1400, 946 KB, `sourceImageCount:1, slotCount:4` |
| Ghép Photobooth 4 ảnh riêng (`pb_holo_4cut`) | PASS — 200 |
| Khung 1 ô (`frame_classic_pb`) | PASS — 200 |
| **Tạo ảnh AI bằng Gemini** (`/v1/images/edit`) | **FAIL — do hạn mức, không phải lỗi code.** Cả 4 model ảnh trả `429 RESOURCE_EXHAUSTED: you exceeded your current quota, please check your plan and billing` ngay từ yêu cầu đầu tiên. Gói Gemini API miễn phí có hạn mức 0 cho tạo ảnh. Backend trả đúng mã `provider_rate_limited`, không trả ảnh giả. |
| 401 thiếu/sai token | PASS |
| 415 sai Content-Type | PASS |
| 400 JSON lỗi / thiếu trường / preset lạ | PASS |
| 400 host không allowlist, http thay vì https (chống SSRF) | PASS |
| 502 ảnh nguồn không tải được | PASS |
| 404 ảnh hết hạn | PASS |
| 405 sai phương thức | PASS |
| 429 vượt 6 yêu cầu/phút | PASS |
| **10 bộ lọc miễn phí** (`effectId`: watercolor_art, golden_hour, minecraft, fortnite_llama, disco_lights, ocean_underwater, fireworks, cutesy, sweet_hearts, love_bug) | PASS — cả 10 trả 200, `processing:"filter"`, 1,0–3,4 s/ảnh, không gọi Gemini |
| **AI tạo sinh qua Cloudflare Workers AI** (FLUX.2 klein 4B, gói miễn phí) | **PASS 44/46** — ảnh thử: ảnh stock người không nổi tiếng. 44 hiệu ứng trả 200 `processing:"ai"`, 5–10 s/ảnh, ảnh đầu ra khác ảnh gốc và có thay đổi đúng hướng prompt (đã xem từng ảnh). |
| Hiệu ứng bị Cloudflare chặn | `stk_shrek_ogre`, `stk_superhero_cape` → 422 `generation_blocked` ("Your output has been flagged"), kiểm duyệt đầu ra của FLUX (nhân vật có bản quyền). Backend trả lỗi rõ, không trả ảnh giả. |
| Hiệu ứng ra ảnh nhưng thay đổi yếu/lệch | `stk_dio_elf`, `stk_dio_toothless`, `stk_dio_pm2`, `stk_dio_braces`, `stk_dio_bowling_ball`: thay đổi nhỏ. `stk_rain_storm`: đổi trang phục thay vì thêm mưa. Model đôi khi thêm kính vì ảnh thử cầm kính. |
| Ảnh người nổi tiếng | FLUX có thể chặn biến đổi ảnh người nổi tiếng (thử với ảnh Grace Hopper bị chặn). |
| **11 hiệu ứng NawStore mới** (nhóm "NawStore Mới ✨") | PASS 11/11 — 5 bộ lọc miễn phí (Film Cổ Điển, Đen Trắng Điện Ảnh, Ký Họa Bút Chì, Viền Neon, Tuyết Rơi: `processing:"filter"`, 3,6–5 s) + 6 AI (Áo Dài, Nón Lá, Tết Lì Xì, Áo Len Noel, Mèo Cưng, Anime: `processing:"ai"`, 6–8 s). Đã xem từng ảnh. Anime có thể làm gương mặt khác đi (đặc trưng phong cách vẽ). |
| **3 khung nhân vật dễ thương** (Teddy 4 Cut, Khung Thỏ Bông, Puppy 2 Cut) | PASS 3/3 ghép thật, 5,2–7,1 s. Nhân vật (gấu/thỏ/cún) tự vẽ, không dùng nhân vật thương hiệu. |
| **8 khung NawStore thêm** (Ren Pastel, Y2K Holo, Hoa Xuân, Scrapbook 4 Cut, Super Star 4 Cut, Galaxy 4 Cut, Birthday 4 Cut, Kitty 2 Cut) | PASS 8/8 ghép thật trên Render, 5,4–7,5 s. Khung tự vẽ, không dùng nhân vật bản quyền. |
| **10 mẫu Photobooth/khung NawStore mới** (Film 4 Cut, Photobooth Tết, Photobooth Noel, Best Friends 4 Cut, Couple 2 Cut, Film 2 Cut, Sky Diary 2 Cut, Khung Polaroid, Khung Tết, Khung Noel) | PASS 12/12 trên Render: mỗi mẫu ghép từ 1 ảnh, thêm 2 lần ghép 2 ảnh khác nhau (Couple, Sky Diary) đúng thứ tự ô; 5,7–7,4 s. Đã xem từng ảnh. |
| Ẩn hiệu ứng bị kiểm duyệt | `stk_shrek_ogre`, `stk_superhero_cape` đã gỡ khỏi menu, nhóm và picker (test tự động). |
| Link raw module + 6 scripts + 82 ảnh + catalog trên GitHub | PASS — tất cả 200 |

## Chưa kiểm thử (cần iPhone thật)
- Danh mục 83 mục hiển thị trong Locket sau khi cài module.
- Chọn khung/Photobooth trong Locket → ảnh ghép hiển thị và gửi được.
- Locket có gửi riêng 2 hoặc 4 ảnh cho Photobooth hay không (`captureCountHint` chỉ là gợi ý). Nếu chỉ gửi 1 ảnh, ảnh đó lặp lại ở mọi ô.
- Locket Gold hiển thị.
- Video 60 giây: người nhận xem được và **nghe được âm thanh**.
- Tương thích phiên bản iOS/Locket cụ thể.

## Việc còn mở
- **10/56 hiệu ứng** chạy bằng bộ lọc miễn phí; **44/46** hiệu ứng AI chạy qua Cloudflare miễn phí.
- Hạn mức Cloudflare: 10.000 neurons/ngày dùng chung cho mọi người dùng (ước tính ~70–80 ảnh), reset 00:00 UTC (7:00 VN). Hết lượt → `provider_rate_limited`, thử Gemini dự phòng.
- **AI tạo sinh qua Gemini** chỉ hoạt động khi bật thanh toán (billing) cho Gemini API key trên
  Google AI Studio. Đây là quyết định chi phí của chủ dự án; dự án không tự nâng cấp.
  Khi bật, không cần sửa code: backend tự dùng danh sách model trong
  `GEMINI_IMAGE_MODEL`.
- Repo `NawStore/Module` chưa cấp quyền cho Claude, nên module được phục vụ từ
  `nguyenngan1405/Locket-Gold`.

## r14 — Photobooth chụp nhiều tấm (2026-12-10)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Khung N ô: tấm 1..N-1 trả thẻ "Đã chụp K/N – ấn X để chụp tiếp" (Locket Gold by Naw) | PASS (test Node) | tests/node/client.test.mjs |
| Tấm cuối ghép đủ N ảnh khác nhau vào khung | PASS (test Node) | imageUrls = 4 ảnh theo thứ tự |
| Locket gửi lại tấm cuối → trả lại khung đã ghép | PASS (test Node) | |
| Phiên quá 10 phút hoặc đổi khung → bắt đầu lại | PASS (test Node) | |
| Chạy thật trên iPhone (ảnh tấm trước còn tải được sau khi ấn X) | NOT TESTED | chờ người dùng thử |

## r15 — Lời chào hiện lại mỗi lần mở Locket (2026-12-10)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Popup "Locket Gold by Naw" dùng mã chiến dịch mới mỗi lần tải Remote Config | PASS (đọc mã + node --check) | scripts/nawstore-config.js |
| Popup hiện lại sau khi xoá Locket khỏi đa nhiệm và mở lại | NOT TESTED | phụ thuộc Locket có tải lại Remote Config khi mở hay không |
| Mẫu thẻ/lời chào | Thay bằng ảnh của chủ (r17) | tools/art/booth_card_base.png |

## r16 — Ảnh chào mừng của Naw, thẻ "Đã chụp" đen vàng, sticker từ ảnh của chủ (2026-12-10)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Popup chào dùng ảnh do chủ cung cấp (assets/nawstore-intro.jpg, 1080px) | PASS (tải raw GitHub) | scripts/nawstore-config.js |
| Thẻ "Đã chụp K/N" kiểu lụa đen vàng cùng tông | PASS (xem ảnh) | assets/booth/*.png |
| custom_stickers/: PNG nền trong → bộ lọc sticker dán (không AI) | PASS (test cục bộ) | tools/quick_stickers.py |
| Sticker kéo/phóng to/di chuyển trên Locket | KHÔNG HỖ TRỢ | Locket nhận ảnh phẳng từ bộ lọc, không có lớp sticker chỉnh được |
| Backend nhận preset nws_sk_* | Chờ Render deploy | backend/composition.py |

## r17 — Thẻ "Đã chụp" theo ảnh của Naw (2026-12-10)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Thẻ 1/2 = ảnh chủ cung cấp; 1/3, 2/3, 1/4, 2/4, 3/4 vẽ lại số trên cùng nền | PASS (xem ảnh) | tools/make_booth_cards_art.py |
| Thẻ dạng JPG ~215 KB (thay PNG 1,5 MB) | PASS | assets/booth/*.jpg |
| Hiển thị trên iPhone | NOT TESTED | |

## r18 — Bộ sưu tập Locket Gold by Naw + chữ ký LOCKETGOLDBYNAW (2026-12-10)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Chữ ký LOCKETGOLDBYNAW ở chân 192 khung NawStore (thay "NawStore") | PASS (vẽ lại) | tools/nawstore_frames.py, tools/photobooth_themes.py |
| 4 nhóm mới: BST Noel (6), BST Tết Đinh Mùi (6), Lễ lạt (6), Đọc To Lên (10) | PASS (test ghép cục bộ) | tools/naw_collections.py |
| Ghép thật trên Render (deploy dep-dccrnjjbc2fs73cnr72g) — 6 khung mẫu: noel_argyle (2), noel_snow (3), tet_2027 (3), tet_blossom (4), le_birthday (4), quote_1 (1) | PASS 6/6 | POST /v1/images/compose 200, đúng kích thước, mỗi ô khớp đúng ảnh nguồn theo thứ tự; 22 khung còn lại chưa ghép thật |
| Hiển thị trên iPhone | NOT TESTED | |

## r19 — BST Noel thêm 7 khung kiểu scrapbook (2026-12-10)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| 7 khung Noel mới vẽ bằng code (nhung đỏ 4 ảnh, nỉ đỏ-xanh 3 ảnh, sọc nhung, cành thông, Christmas Frame 2 và 3 ảnh, merry Christmas 2 polaroid nghiêng); font OFL trong tools/fonts | PASS (test ghép cục bộ) | tools/naw_noel2.py; BST Noel nay 13 khung |
| Ghép thật trên Render (deploy dep-dccrvm3bc2fs73coafk0) cho 7 khung mới | PASS 7/7 | POST /v1/images/compose 200, đúng kích thước, mỗi ô khớp đúng ảnh nguồn theo thứ tự |
| Hiển thị trên iPhone | NOT TESTED | |

## r20 — Khung "Đêm Xanh Giáng Sinh" vẽ lại (2026-12-10)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| nws_c_noel_navy: nền xanh hoàng gia, viền kem có bóng, MERRY trong ô, CHRISTMAS chữ vàng, lời chúc tiếng Việt | PASS (test ghép cục bộ) | tools/naw_noel2.py |
| Ghép thật trên Render (bản r20, viền kem đã thấy trong ảnh trả về) | PASS 1/1 | POST /v1/images/compose 200, 1000x1000, ô ảnh khớp ảnh nguồn |
| Hiển thị trên iPhone | NOT TESTED | |

## r21 — Khung "Ngoại lệ" chỉ cho @nawertyz và @hiimi (2026-12-10)

Khoá mềm trên máy: script `nawstore-user.js` đọc username của chính tài khoản đang đăng nhập từ phản hồi hồ sơ Locket (chỉ đọc, không sửa phản hồi; uid lấy tạm trong bộ nhớ từ token của chính yêu cầu, token không được lưu/gửi đi), lưu username trên máy. Ai sửa được script vẫn có thể gỡ khoá.

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Khung nws_c_vip_ngoaile (đen-vàng, vương miện, "Ngoại lệ") trong nhóm "Ngoại lệ 👑" | PASS (test ghép cục bộ) | tools/naw_vip.py |
| Catalog: tài khoản khác thấy ảnh mờ + ổ khoá, tên "🔒 Ngoại lệ"; 2 tài khoản được phép thấy khung thật | PASS (test Node) | tests/node/exclusive.test.mjs |
| Client: tài khoản khác nhận thẻ "Khung độc quyền", không gọi backend | PASS (test Node) | tests/node/exclusive.test.mjs |
| Ghép thật trên Render | PASS 1/1 | POST /v1/images/compose 200, 1000x1250, ô ảnh khớp ảnh nguồn |
| Nhận đúng username trên iPhone (endpoint/hình dạng dữ liệu Locket thật) | NOT TESTED | xem trang http://nawstore-locket.invalid/ mục "Tài khoản Locket" |

## r22 — BST Ngoại lệ (6 khung, chỉ @nawertyz và @hiimi)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Nhóm đổi tên "BST Ngoại lệ 👑", thêm 5 khung: Đôi (2), 3 Tấm (3), 4 Tấm (4), Ngọc Trai (vòm), Trái Tim (cửa sổ trái tim) | PASS (test ghép cục bộ) | tools/naw_vip.py |
| Cả 6 khung có ảnh mờ + ổ khoá và bị chặn ở client với tài khoản khác | PASS (test Node) | tests/node/exclusive.test.mjs |
| Ghép thật trên Render cho 5 khung mới | PASS 5/5 | POST /v1/images/compose 200, đúng kích thước, mỗi ô khớp ảnh nguồn theo thứ tự |
| Trên iPhone | NOT TESTED | |

## r23 — BST Tết thêm 4 khung + nhóm mới "Hồi Ức Xưa 📻" (4 khung)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Tết: mái ngói + chữ "tết" đè lên ảnh (1), Chúc Mừng Năm Mới (2), Linh Dê 2027 có ô vát góc (3), mái ngói 4 ô (4) | PASS (test ghép cục bộ) | tools/naw_tet2.py |
| Hồi Ức Xưa: 1900 hồi đó (vải hoa), Sức khoẻ dồi dào (caro uốn), Oẳn tù xì, Một hai ba zô | PASS (test ghép cục bộ) | tools/naw_tet2.py |
| Ghép thật trên Render cho 8 khung mới | PASS 8/8 | POST /v1/images/compose 200, đúng kích thước, mỗi ô khớp ảnh nguồn theo thứ tự |
| Trên iPhone | NOT TESTED | |

## r24 — BST Tết Đinh Mùi đủ bộ (16 khung)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Gộp 4 khung "Hồi Ức Xưa" vào BST Tết (id mới nws_c_tet_*), bỏ nhóm riêng; thêm "Háp pi liu dia" (poster chữ, 2 ảnh) và "Giàu sang sung túc" (phủ toàn ảnh, cỏ + bò thiền) | PASS (test ghép cục bộ) | tools/naw_tet2.py |
| sync_catalog xoá preset nws_c_* không còn trong code | PASS | tools/sync_catalog.py |
| Ghép thật trên Render cho 6 khung đổi id/mới | PASS 6/6 | POST /v1/images/compose 200, đúng kích thước, ô ảnh khớp ảnh nguồn (Giàu sang có chữ đè lên ảnh nên sai khác 25/255, dưới ngưỡng 40) |
| Trên iPhone | NOT TESTED | |

## Sửa lỗi mặt bị che (khung ngang) — commit 2d879a0

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Cắt ảnh theo vị trí mặt (YuNet, chạy trên server, không lưu ảnh) | PASS (test cục bộ + 4 test pytest) | backend/facecrop.py, tests/python/test_facecrop.py |
| Trên iPhone | NOT TESTED | |

## r25 — Lễ lạt đồ đó 🎉 (17 khung mới) · r26 — Rạp xiếc trung ương 🤡 (8 khung)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Ghép thật trên Render: 17 khung lễ + 8 khung hài + 3 khung Tết | PASS 28/28 | POST /v1/images/compose 200, đúng kích thước, mỗi ô khớp ảnh nguồn (cắt theo mặt) |
| Trên iPhone | NOT TESTED | |

## r27 — "Bá Khí V2" + nhóm mới "Bánh bèo nhào zô 🐽" (12 khung)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Vẽ lại bằng code, không dùng nhân vật có bản quyền (Hello Kitty → thỏ nơ hồng, Kuromi → mèo dơi), không logo Locket | PASS (test ghép cục bộ) | tools/naw_beo.py, tools/naw_vui.py |
| sync 473 filter / 28 nhóm, Node 40/40, pytest 82 | PASS | |
| Ghép thật trên Render cho 13 khung mới | PASS 13/13 | POST /v1/images/compose 200, 1000x1000, mỗi ô khớp ảnh nguồn theo thứ tự (sai khác ≤ 2.8/255) |
| Trên iPhone | NOT TESTED | |

## r28 — nhóm "Khung gốc 🖼️": khung do chủ cung cấp (đã có phép tác giả)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Polaroid Nơ Đỏ: tự dò 2 ô tối → trong suốt, xoá huy hiệu app góc dưới phải, thêm chữ ký | PASS (test ghép cục bộ) | tools/naw_import.py, tools/frames_src/goc/polaroid_do.png |
| sync 474 filter / 29 nhóm, Node 40/40 | PASS | |
| Ghép thật trên Render | PASS 1/1 | POST /v1/images/compose 200, 1000x1000, 2 ô khớp ảnh nguồn theo thứ tự |
| Trên iPhone | NOT TESTED | |

## r29 — dùng khung gốc (bản trong suốt do chủ cung cấp, đã có phép tác giả)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| 50 khung gốc: 34 thay bản vẽ lại (giữ id), 2 nhóm mới Aesthetic ✨ (7) và Vintage 📼 (9); bỏ nhóm "Khung gốc" (Polaroid Nơ Đỏ chuyển sang Aesthetic) | PASS (test ghép cục bộ) | tools/naw_import.py, tools/frames_src/ |
| Xoá huy hiệu trái tim của app, tự dò ô, tách ô chồng nhau (polaroid nghiêng), lấp lỗ trong suốt thừa | PASS (kiểm tra từng khung bằng ảnh) | |
| Không nhập: Hello Kitty, Kuromi, Snoopy, Spider-Man, Mario (aesthetic_03), logo Locket (3 khung), Free Fire, ảnh người thật (5 meme), ảnh chụp màn hình app (frame_04) — giữ bản vẽ lại | — | |
| sync 489 filter / 30 nhóm, Node 40/40, pytest 82 | PASS | |
| Ghép thật trên Render | PASS 50/50 | POST /v1/images/compose 200, ô ảnh khớp ảnh nguồn theo thứ tự, phần khung ngoài ô khớp file trong repo (sai khác < 12/255) |
| Trên iPhone | NOT TESTED | |

## r30 — xoá chữ ký tác giả trong ảnh gốc, thêm khung Nhà giáo xanh

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Xoá "anhtu4n" trong chính file ảnh (vintage_01 ×2, vintage_03, tet_04, christmas_4), vẽ lại nền và ghi LOCKETGOLDBYNAW / "by naw" | PASS (kiểm tra bằng ảnh cắt cận) | tools/frames_src/ |
| Nhà giáo Việt Nam xanh (ảnh phủ kín, chữ đè lên ảnh) thay bản vẽ lại nws_c_le_thayco | PASS (test ghép cục bộ) | tools/frames_src/extra/frame_04_nha_giao_20_11_blue.png |
| sync 489 filter / 30 nhóm, Node 40/40, pytest 82 | PASS | |
| Ghép thật trên Render cho 5 khung đổi | PASS 5/5 | POST /v1/images/compose 200; khung ngoài ô khớp repo (0.0); Nhà giáo xanh: ảnh phủ kín, so ở 760062 điểm khung trong suốt lệch 0.26/255 (bài so vùng giữa báo 57 vì chữ đè lên ảnh — đã xem ảnh trả về) |
| Trên iPhone | NOT TESTED | |

## r31 — Bói Toán 🔮 (5 hiệu ứng) và Giải Bài Tập 📚

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| 5 hiệu ứng Bói Toán (Đỏ đen, Nên/Kỵ, Tình duyên, Vũ trụ, Gieo quẻ): xử lý trên server, không gọi AI, kết quả ngẫu nhiên, ghi rõ "Chỉ để vui thôi" | PASS 5/5 trên Render | tools/filter_status.json: processing "filter", ảnh trả về khác ảnh gốc, đã xem ảnh |
| Giải Bài Tập: gửi ảnh cho Gemini (model chữ gemini-3.5-flash-lite → 3.5-flash → flash-latest), nhận JSON, vẽ thẻ đáp án; ghi "AI có thể sai, kiểm tra lại nhé" | PASS trên Render | Đề thật homework.png (Google cloud-samples-data): trả "x + 4√(3x) + 12" và "x - 3" — đúng |
| Ảnh không có đề | PASS | Ảnh chân dung → "CHƯA THẤY ĐỀ / Chụp rõ đề bài rồi thử lại nhé", không bịa đáp án |
| Lỗi ban đầu: gemini-2.5-* trả 404 "no longer available to new users" | Đã sửa | Đổi sang 3.5; lỗi giờ trả kèm lý do của Gemini (không chứa key) |
| Đáp án LaTeX (\sqrt, \frac, ^2) đổi sang ký tự √ ² / | PASS | tests/python/test_fortune.py |
| Độ chính xác với đề tiếng Việt / trắc nghiệm chụp bằng điện thoại | NOT TESTED | chưa có ảnh đề thật trên host được phép |
| Trên iPhone | NOT TESTED | |

## r32 — thêm 12 kiểu Bói Toán (tổng 17)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Rút Bài Tarot, Cung Hoàng Đạo May Mắn, Vận Tài Lộc, Kiếp Trước Bạn Là, 10 Năm Nữa Bạn Sẽ, Người Yêu Tương Lai, Vận Thi Cử, Hôm Nay Ăn Gì?, Hôm Nay Bạn Là Con Gì?, Crush Nghĩ Gì Về Bạn?, Có Hay Không?, Pin Năng Lượng — xử lý trên server, không gọi AI; thẻ màu hồng (tình yêu), tím (vũ trụ), xanh-vàng (tiền/thi) | PASS 12/12 trên Render | tools/filter_status.json (processing "filter", ảnh khác ảnh gốc), docs/boi_toan_them_preview.jpg |
| sync 553 filter / 35 nhóm, Node 40/40, pytest 88 | PASS | |
| Trên iPhone | NOT TESTED | |

## r33 — bỏ tên "Huy Hoang"

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| 27 khung cf_huyhoang_*: xoá chữ "HOANG / LOCKET", "HOANG / PHOTOBOOTH" trong ảnh, ghi "LOCKET GOLD / BY NAW" hoặc "LOCKET GOLD / PHOTOBOOTH" (chữ sáng trên nền tối) | PASS (xem ảnh cắt cận) | custom_frames/huyhoang_*.png |
| Tên trong menu: "Photobooth Gold NN", "Khung Gold NN"; nhóm "PhotoBooth Locket Gold · 4 ảnh", "Khung Locket Gold · 1 ảnh" | PASS | custom_frames/frames.json, tools/sync_catalog.py |
| Ghép thật trên Render | PASS 27/27 | POST /v1/images/compose 200; dải chữ của ảnh trả về khớp file mới (lệch 0.0) |
| Lỗi "Không thể áp dụng bộ lọc" lúc 16:34 trên iPhone | CHƯA RÕ | Render không nhận yêu cầu nào từ máy lúc đó → script dừng trên máy; cần trang trạng thái để biết mã lỗi |
| Video mất âm thanh | CHƯA RÕ | module không đổi phần âm thanh gần đây; cần thử tắt module để so sánh |
| Trên iPhone | NOT TESTED | |

## r34 — bỏ hẳn 27 khung Huy Hoang

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Xoá 27 khung cf_huyhoang_* (ảnh nguồn, mục trong frames.json, 54 file ảnh khung/thumbnail, 2 nhóm "PhotoBooth/Khung Locket Gold") | PASS | sync 526 filter / 33 nhóm; không còn "huyhoang" trong catalog, presets, script |
| Node 40/40, pytest 88 | PASS | |
| Trên iPhone | NOT TESTED | |

## r35 — nhận username cho khung Ngoại lệ

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| iPhone báo `/fetchUserV2:no_match` (chưa nhận ra username) | Đã sửa cách nhận | Khớp uid với các khoá uid/user_uid/userUid/user_id/userId/id/localId; nếu request hỏi đúng uid của mình và phản hồi chỉ có 1 username thì lấy username đó |
| Chẩn đoán thêm `ask=self/other/none`, `n=` số username, `k=` tên khoá id (không ghi giá trị) | PASS | tests/node/exclusive.test.mjs (42/42) |
| Lỗi bộ lọc lúc 16:34–16:41 | Nguyên nhân: hết lượt AI miễn phí trong ngày (`server_provider_rate_limited`) | trang trạng thái trên iPhone |
| Trên iPhone | NOT TESTED | chờ ảnh trang trạng thái sau khi cập nhật |

## r36 — tách phần áp bộ lọc ra module riêng

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| iPhone: bộ lọc Camera, khung 1 ảnh, Bói Toán đều báo "Không thể áp dụng bộ lọc" | FAIL trên iPhone | Render trả 200 nhưng iPhone không tải ảnh kết quả (không có GET /images từ máy) → nghi Locket không nhận dạng câu trả lời của module |
| `module/nawstore-locket.module`: bỏ luật generateFilteredImage; giữ Gold, menu, trang trạng thái, nhận username | PASS (test) | tests/node/catalog.test.mjs |
| `module/nawstore-filters.module` (mới): chỉ luật generateFilteredImage → nawstore-ai-client.js | PASS (test) | luật giống hệt bản cũ |
| Trên iPhone | NOT TESTED | |

## Quay về r36 (theo yêu cầu)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| r37 (module chẩn đoán) và r38 (sửa trang trạng thái): trên iPhone trang http://nawstore-locket.invalid/ vẫn trắng sau khi cập nhật r38 | FAIL trên iPhone, nguyên nhân chưa rõ | ảnh chụp người dùng |
| Hoàn tác r37 + r38: module, scripts, tests giống hệt r36 (bbfec11) | Đã làm | `git diff bbfec11 -- module scripts tests` rỗng |

## Quay về r35 (theo yêu cầu)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Bỏ việc tách module (r36): một module duy nhất `nawstore-locket.module` có lại luật áp bộ lọc generateFilteredImage; xoá `nawstore-filters.module` | Đã làm | `git diff a077022 -- module scripts tests` rỗng |
| Lỗi "Không thể áp dụng bộ lọc" trên iPhone | CHƯA SỬA | |

## r39 — cấu hình áp lại mỗi lần mở (mất nút micro/bộ lọc)

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| iPhone: lúc có lúc mất nút micro + nút bộ lọc + màn hình chào (đều do script cấu hình tạo) | Nguyên nhân: câu trả lời cấu hình không đổi ETag và không có no-store → Locket giữ bản cũ, bỏ qua script ở lần mở sau | ảnh 16:27 (có đủ) vs 19:46 (mất hết); script cũ `$done({body})` không gắn header |
| Mỗi lần trả về: `etag` mới (nawstore-<time>-<rand>), `state=UPDATE`, header `Cache-Control: no-store`, bỏ ETag/Last-Modified/Cache-Control gốc | PASS (test) | tests/node/catalog.test.mjs: 2 lần chạy ra 2 etag khác nhau, có no-store, bỏ validator |
| Vẫn 1 module duy nhất (có luật áp bộ lọc) như r35 | PASS | |
| Trên iPhone | NOT TESTED | |

## Kiểm thử nhánh riêng ngày 10/12/2026

Xem [kết quả Photobooth, kiểm thử tải, phạm vi và các bước nghiệm thu trên iPhone](QA-2026-12-10.md).
