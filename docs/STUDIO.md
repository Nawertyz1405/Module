# NawStore Studio — trang quản trị

Địa chỉ: **https://naw-locket-photobooth.onrender.com/studio**

## Bật Studio (làm một lần)
1. Vào Render → dịch vụ `naw-locket-photobooth` → **Environment**.
2. Thêm biến `STUDIO_ADMIN_TOKEN` = một mật khẩu dài **ít nhất 16 ký tự** do bạn tự nghĩ
   (không dùng lại mật khẩu khác, không gửi qua chat).
3. Lưu → Render tự deploy lại (~1 phút). Khi chưa đặt biến này, Studio tự khoá (`studio_disabled`).

## Chức năng
| Mã | Chức năng | Trạng thái |
|---|---|---|
| ST01 | Tổng quan: số mục trong menu, số khung theo 1/2/3/4 ảnh, số mẫu PASS/chưa bật, nhóm | Có |
| ST03 | Xem ảnh khung PNG từng mẫu (lọc theo số ảnh, tìm kiếm) | Có |
| ST04 | Thử filter/AI bằng ảnh thật, hoặc tự gõ diện mạo | Có |
| ST05 | Khai báo số ô, toạ độ, kích thước cho mẫu nháp | Có |
| ST06 | Tự kiểm tra ID trùng, ô chồng nhau, ô chưa trong suốt, kích thước; xuất gói manifest + checksum | Có |
| ST07 | Phòng thử bằng ảnh thật trước khi xuất bản (ảnh không lưu lại) | Có |
| ST09 | Mật khẩu quản trị riêng, khoá 10 phút sau 10 lần sai, không trả bí mật nào | Có |
| ST10 | Không giới hạn cứng số mẫu (hiện 130 khung, 120 filter thư viện) | Có |
| ST02 | Thêm/sửa/xoá trực tiếp vào catalog đang chạy | **Chưa** — xuất bản qua GitHub (xem dưới) |
| ST08 | Quản lý phiên bản, đồng bộ GitHub tự động, rollback | **Chưa** — dùng lịch sử commit GitHub |

Lý do ST02/ST08 chưa làm: Render gói miễn phí không có ổ đĩa lâu dài, nên ghi trực tiếp sẽ mất khi
deploy lại; còn tự đẩy lên GitHub thì phải đặt GitHub token trên server. Hiện mẫu nháp hợp lệ được
**tải về dạng gói .json** rồi đưa vào repo (thêm vào `tools/photobooth_themes.py` /
`tools/filter_library.py` và chạy `tools/sync_catalog.py`); lịch sử commit chính là phiên bản và rollback.

## Bảo mật
- Trang không chứa khoá API hay token; mật khẩu chỉ nằm trong tab trình duyệt (sessionStorage).
- Header: `X-Frame-Options: DENY`, CSP chặt, `no-store`, `noindex`.
- Ảnh thử xử lý trong bộ nhớ, trả thẳng về trình duyệt, không ghi đĩa.
- Dùng chung giới hạn tốc độ/đồng thời của backend; hiệu ứng AI vẫn tốn lượt miễn phí trong ngày.
