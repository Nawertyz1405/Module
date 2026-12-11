# NawStore · Hạ tầng Cloudflare

Thư mục này chứa hạ tầng Cloudflare **do NawStore sở hữu**. Không có khoá bí mật
nào trong đây. Mọi lệnh deploy bạn chạy trên máy của bạn sau khi đăng nhập
Cloudflare — Claude không giữ và không cần token của bạn.

```
cloudflare/
  worker/          Worker phân phối tệp cấu hình .sgmodule  (PHẦN 1 — xong, deploy được)
  r2/              Hướng dẫn + script đưa tài nguyên lên R2   (PHẦN 2 — khi bạn tạo bucket)
```

---

## PHẦN 1 — Worker phân phối tệp cấu hình

Phục vụ `NawStore.module` tại một URL sạch, đúng định dạng `.sgmodule`, UTF-8,
kèm phiên bản + mã kiểm tra toàn vẹn (SHA-256). Worker chỉ **lấy lại** tệp cấu
hình công khai từ GitHub raw của bạn — không chứa bí mật, không can thiệp xác
thực ứng dụng nào.

### Endpoint
| Đường dẫn | Chức năng |
|---|---|
| `/` | Trang cài đặt (nút 1 chạm cho Shadowrocket trên iPhone) |
| `/nawstore.sgmodule` · `/m/nawstore.sgmodule` | Tải tệp cấu hình |
| `/api/version` | JSON: phiên bản, dung lượng, SHA-256, nguồn |
| `/api/health` | Trạng thái hoạt động / bảo trì |

### Yêu cầu
- Node.js (18+) trên máy bạn.
- Một tài khoản **Cloudflare miễn phí**. Worker **KHÔNG cần thẻ thanh toán**.

### Các bước deploy
```bash
cd cloudflare/worker
npx wrangler login          # mở trình duyệt, bạn đăng nhập Cloudflare (không đưa token cho ai)
npx wrangler deploy
```
Lần đầu, Cloudflare yêu cầu đặt **tên miền phụ tài khoản** (một lần):
Dashboard → **Workers & Pages** → **Subdomain** → đặt, ví dụ `locketgoldbynaw`.

### URL sau khi deploy
Cloudflare cấp URL dạng `https://<tên-worker>.<tên-miền-phụ>.workers.dev`.

> ⚠️ **Thành thật về tên miền:** Cloudflare **không** cho `locketgoldbynaw.workers.dev`
> ở cấp cao nhất. URL luôn là `<worker>.<subdomain>.workers.dev`. Muốn nhìn giống
> ý bạn nhất: đặt **subdomain tài khoản = `locketgoldbynaw`** và **tên worker = `m`**
> → URL thành `m.locketgoldbynaw.workers.dev`, và tệp tại
> `https://m.locketgoldbynaw.workers.dev/nawstore.sgmodule`.
> (Nếu muốn vậy, đổi `name = "m"` trong `wrangler.toml` trước khi deploy.)
> Tên miền tuỳ chỉnh thật (vd `cfg.locketgoldbynaw.com`) cần bạn sở hữu domain đó.

### Cài trên iPhone
- Mở trang `/` của Worker trên Safari → bấm **“Cài vào Shadowrocket (1 chạm)”**, hoặc
- Trong Shadowrocket → Modules → thêm URL `.../nawstore.sgmodule`.

### Quản lý phiên bản & bảo trì
- **Phiên bản** tự suy ra từ token `nawstore-YYYYMMDD-NN` trong tệp cấu hình —
  mỗi lần bạn bump cache-buster là phiên bản tự đổi, không cần sửa Worker.
- **Tạm ngừng phát hành:** đặt `MAINTENANCE = "1"` trong `wrangler.toml` rồi
  `npx wrangler deploy` (Worker trả 503, không lộ cấu hình). Đặt lại `"0"` để mở.
- **Đổi nguồn/thương hiệu:** sửa `[vars]` trong `wrangler.toml` rồi deploy lại.

### Giới hạn gói Free (tài liệu Cloudflare)
100.000 request/ngày · 10 ms CPU/request · 50 subrequest/request · Worker ~1 MB nén.
Phục vụ một tệp cấu hình thì thừa sức, HTTPS/SSL tự động.

### Worker này KHÔNG làm gì
- Không chứa API key / token / mật khẩu.
- Không giả lập quyền trả phí, không can thiệp xác thực ứng dụng bên thứ ba.
- Không chạy backend xử lý ảnh (phần đó vẫn ở Render).

---

## PHẦN 2 — R2 (đang chuẩn bị)

Bạn đã đồng ý thêm thẻ để bật R2. Xem `cloudflare/r2/README.md` cho kế hoạch
đưa overlay/thumbnail lên R2 và phục vụ qua URL thương hiệu. Phần này cần bạn
tạo bucket + cấp khoá R2 trước khi chạy script tải lên.
