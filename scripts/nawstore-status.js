/* NawStore Locket — on-device status page (read-only).
 * Served locally by Shadowrocket for http://nawstore-locket.invalid/.
 * The backend URL and app token are baked into the AI client, so there is
 * nothing to configure here. This page only shows diagnostics. It never
 * stores or displays any API key, Locket token, photo or image URL.
 */
(function () {
    var BACKEND = "https://naw-locket-photobooth.onrender.com";

    function escapeHtml(v) {
        return String(v || "").replace(/[&<>"']/g, function (c) {
            return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
        });
    }

    function read(key) {
        try { return String($persistentStore.read(key) || ""); } catch (e) { return ""; }
    }

    function diagnosticText() {
        var messages = {
            received: "Đã nhận yêu cầu tạo ảnh từ Locket.",
            unsupported_method: "Yêu cầu ảnh chưa đúng phương thức hỗ trợ.",
            invalid_body: "Chưa đọc được nội dung yêu cầu ảnh.",
            runtime_unavailable: "Môi trường script chưa hỗ trợ kết nối backend.",
            endpoint_invalid: "URL backend NawStore không hợp lệ.",
            invalid_json: "Yêu cầu ảnh từ Locket chưa đúng định dạng.",
            image_missing: "Chưa tìm thấy ảnh đầu vào trong yêu cầu Locket.",
            prompt_missing: "Chưa tìm thấy hiệu ứng trong yêu cầu Locket.",
            unknown_preset: "Hiệu ứng này chưa được nhận diện.",
            invalid_images: "Danh sách ảnh chưa hợp lệ (1 hoặc 4 ảnh).",
            image_count_mismatch: "Số ảnh chưa phù hợp với khung đã chọn.",
            composition_required: "Danh sách nhiều ảnh chỉ dùng cho khung/Photobooth.",
            composition_success: "Backend NawStore đã ghép khung và trả ảnh mới.",
            composition_single_source: "Đã ghép Photobooth từ 1 ảnh (các ô dùng lại ảnh này).",
            prompt_too_long: "Mô tả hiệu ứng vượt giới hạn.",
            started: "Đã gửi yêu cầu tới backend NawStore.",
            timeout: "Backend chưa trả kết quả trong thời gian chờ.",
            transport_error: "Không kết nối được backend NawStore.",
            http_error: "Backend trả lỗi. Kiểm tra cấu hình/quota.",
            server_image_download_failed: "Backend không tải được ảnh nguồn từ Locket.",
            server_provider_unavailable: "Dịch vụ AI (Cloudflare/Gemini) không phản hồi hoặc xử lý quá lâu.",
            server_provider_rate_limited: "Đã hết lượt AI miễn phí hôm nay (Cloudflare reset 7:00 sáng giờ VN). Bộ lọc miễn phí vẫn dùng được.",
            server_generation_blocked: "Dịch vụ AI từ chối ảnh này vì kiểm duyệt (thường do nhân vật có bản quyền hoặc người nổi tiếng). Thử hiệu ứng khác.",
            server_provider_rejected_request: "Dịch vụ AI từ chối yêu cầu: kiểm tra CF_ACCOUNT_ID/CF_API_TOKEN trên Render.",
            server_not_configured: "Backend chưa cấu hình GEMINI_API_KEY/model.",
            server_unauthorized: "App token không khớp với backend.",
            server_backend_busy: "Backend đang xử lý ảnh khác.",
            server_backend_rate_limited: "Backend đã đạt giới hạn mỗi phút.",
            server_unknown_preset: "Khung/Photobooth này chưa được backend hỗ trợ.",
            success: "Backend đã trả ảnh AI mới. Kiểm tra ảnh trong Locket.",
            filter_success: "Đã áp dụng bộ lọc miễn phí (xử lý thuật toán, không phải AI tạo sinh).",
            passthrough: "Chế độ bắt tín hiệu đang BẬT: yêu cầu đã cho đi thẳng tới Locket để ghi lại định dạng thật.",
            pending_edit: "Đã ghi nhận bộ lọc bạn chọn. Bộ lọc sẽ được áp dụng khi bạn ĐĂNG ảnh.",
            pending_compose: "Đã chọn khung Photobooth (ghép nhiều ảnh) — tính năng này đang được làm ở bước sau.",
            runtime_error: "Script gặp lỗi khi xử lý yêu cầu ảnh."
        };
        try {
            var status = JSON.parse(read("LOCKET_AI_STATUS"));
            if (status && status.code) {
                return escapeHtml(messages[status.code] || "Mã chẩn đoán") + " [" + escapeHtml(status.stage || "") + "/" + escapeHtml(status.code) + "] (" + escapeHtml(status.timestamp || "") + ")";
            }
        } catch (e) {}
        return "Chưa ghi nhận yêu cầu tạo ảnh. Mở Locket và chọn một hiệu ứng để thử.";
    }

    // Quick-pick: effects whose effectId alone is enough (local filters + fortunes).
    // Picking one records nawstore_pending so a NORMAL send gets filtered — no need to
    // tap the filter inside Locket (which errors). AI "diện mạo" effects still go through
    // Locket because their prompt comes from Locket's own request.
    var PICKS = [
        ["nws_boi_tarot", "🔮 Tarot"], ["nws_boi_dode", "🎲 Đỏ hay đen"],
        ["nws_boi_tinhduyen", "💘 Tình duyên"], ["nws_boi_tienbac", "💰 Tiền bạc"],
        ["nws_boi_tuonglai", "✨ Tương lai"], ["nws_boi_vutru", "🌌 Vũ trụ"],
        ["golden_hour", "🌅 Nắng hoàng hôn"], ["nws_bw_noir", "⚫ Đen trắng"],
        ["nws_film_vintage", "🎞️ Film cổ điển"], ["watercolor_art", "🎨 Màu nước"],
        ["nws_cam_polaroid", "📷 Polaroid"], ["nws_snow_fall", "❄️ Tuyết rơi"]
    ];
    function pickLabel(id) {
        for (var i = 0; i < PICKS.length; i++) { if (PICKS[i][0] === id) return PICKS[i][1]; }
        return id;
    }
    function pickCard() {
        var cur = "";
        try {
            var p = JSON.parse(read("nawstore_pending") || "null");
            if (p && p.k === "edit" && p.e && p.ts && (Date.now() - p.ts) <= 15 * 60 * 1000) cur = p.e;
        } catch (e) {}
        var html = '<div class="card"><b>Chọn nhanh bộ lọc để đăng:</b><br>' +
            '<small>Bấm 1 hiệu ứng, rồi vào Locket chụp ảnh THƯỜNG và ĐĂNG — ảnh gửi đi sẽ được áp bộ lọc. Chọn có hiệu lực 15 phút.</small><br><br>';
        for (var i = 0; i < PICKS.length; i++) {
            var on = PICKS[i][0] === cur;
            html += '<a href="?pick=' + encodeURIComponent(PICKS[i][0]) + '" style="display:inline-block;margin:3px 4px;padding:6px 10px;border-radius:999px;text-decoration:none;' +
                (on ? 'background:#2d6a4f;color:#fff;font-weight:600' : 'background:#e0d8c4;color:#25241f') + '">' + escapeHtml(PICKS[i][1]) + '</a> ';
        }
        if (cur) html += '<br><br>Đang chọn: <b>' + escapeHtml(pickLabel(cur)) + '</b> &nbsp; <a href="?pick=clear">Bỏ chọn</a>';
        return html + '</div>';
    }

    function probeCard() {
        var on = read("nawstore_probe") === "1";
        var req = read("nawstore_ai_probe_req");
        var res = read("nawstore_ai_probe");
        var vals = read("nawstore_ai_probe_vals");
        var html = '<div class="card"><b>Chế độ bắt tín hiệu (chẩn đoán định dạng):</b> ' +
            (on ? '<b style="color:#146c2e">ĐANG BẬT</b>' : 'đang tắt') + '<br>' +
            '<small>Dùng để sửa lỗi "Không thể áp dụng bộ lọc". Khi BẬT, module cho yêu cầu đi thẳng tới Locket (bộ lọc NawStore tạm ngưng) và chỉ ghi lại <i>cấu trúc</i> dữ liệu, không lưu ảnh/URL/token.</small><br>' +
            '<a href="?probe=on">Bật</a> &nbsp;·&nbsp; <a href="?probe=off">Tắt + xoá dữ liệu</a>';
        if (req) html += '<br><br><b>Request thật:</b><br><code>' + escapeHtml(req) + '</code>';
        if (res) html += '<br><br><b>Response thật:</b><br><code>' + escapeHtml(res) + '</code>';
        if (vals) html += '<br><br><b>Giá trị (an toàn):</b><br><code>' + escapeHtml(vals) + '</code>';
        var disc = read("nawstore_discover");
        html += '<br><br><b>Dò endpoint tải ảnh lên:</b><br>' +
            (disc
                ? '<code>' + escapeHtml(disc).replace(/\n/g, "<br>") + '</code>'
                : '<small>Chưa bắt được. BẬT chế độ trên, rồi trong Locket chụp 1 ảnh <b>KHÔNG chọn bộ lọc AI</b> và GỬI (đăng bình thường). Sau đó tải lại trang.</small>');
        if (on && !res) html += '<br><br><small>Chưa bắt được response generateFilteredImage. Nếu chỉ cần dò endpoint tải lên thì bỏ qua dòng này.</small>';
        return html + '</div>';
    }

    function page() {
        var catalogVersion = read("LOCKET_AI_CATALOG_VERSION");
        var catalogOk = /^r13:\d+:\d+$/.test(catalogVersion);
        var html = '<!doctype html><html lang="vi"><meta charset="utf-8">' +
            '<meta name="viewport" content="width=device-width,initial-scale=1">' +
            '<title>NawStore Locket</title><style>body{font:16px system-ui;margin:0;background:#faf7f0;color:#25241f}' +
            'main{max-width:560px;margin:36px auto;padding:22px}h1{font-size:26px}' +
            '.card{padding:14px;border-radius:12px;background:#ede8da;margin:12px 0;line-height:1.5}' +
            'code{background:#e0d8c4;padding:2px 6px;border-radius:6px;word-break:break-all}</style>' +
            '<main><h1>NawStore Locket 💛</h1>' +
            '<div class="card"><b>Backend:</b><br><code>' + escapeHtml(BACKEND) + '</code></div>' +
            '<div class="card"><b>Danh mục:</b> ' +
            (catalogOk ? "Đã chạy cấu hình r13 (tổng mục / số khung tải lên): " + escapeHtml(catalogVersion) + ""
                       : "Chưa ghi nhận. Cập nhật module rồi đóng/mở lại Locket.") + '</div>' +
            '<div class="card"><b>Lần xử lý gần nhất:</b><br>' + diagnosticText() + '</div>' +
            '<div class="card"><b>Áp bộ lọc khi đăng:</b><br>' +
            (read("nawstore_upload_last")
                ? "Lần đăng gần nhất: <code>" + escapeHtml(read("nawstore_upload_last")) + "</code>"
                : "Chưa ghi nhận lần đăng nào. Chọn bộ lọc (bỏ qua báo lỗi), rồi chụp ảnh THƯỜNG và ĐĂNG.") +
            '<br><small>swapped = đã thay bằng ảnh đã lọc · no-pending = đăng thường (chưa chọn bộ lọc) · backend-… = lỗi backend · skip-… = không phải ảnh đăng.</small></div>' +
            pickCard() +
            probeCard() +
            '<div class="card"><b>Tài khoản Locket (khung Ngoại lệ):</b><br>' +
            (read("nawstore_username") ? "@" + escapeHtml(read("nawstore_username")) : "Chưa nhận ra username. Mở Locket, vào trang cá nhân rồi quay lại.") +
            '<br><small>Chẩn đoán: <code>' + escapeHtml(read("nawstore_user_diag") || "chưa có") + '</code> · username chỉ lưu trên máy này.</small></div>' +
            '<div class="card">Không cần nhập gì. Backend và app token đã tích hợp sẵn. ' +
            'Trang này chỉ hiển thị trạng thái, không lưu khóa, token hay ảnh.</div>' +
            '</main></html>';
        return { response: { status: 200, headers: {
            "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"
        }, body: html } };
    }

    try {
        if (typeof $response !== "undefined" || typeof $request === "undefined" || !$request) return $done({});
        var url = String($request.url || "");
        if (!/^http:\/\/nawstore-locket\.invalid(?::80)?(\/[^?#]*)?(?:\?[^#]*)?$/.test(url)) return $done({});
        // Capture-mode toggle (read-only diagnostic for the "cannot apply filter" error).
        try {
            var query = url.split("?")[1] || "";
            if (/(?:^|&)probe=on(?:&|$)/.test(query)) {
                $persistentStore.write("1", "nawstore_probe");
            } else if (/(?:^|&)probe=off(?:&|$)/.test(query)) {
                $persistentStore.write("", "nawstore_probe");
                $persistentStore.write("", "nawstore_ai_probe");
                $persistentStore.write("", "nawstore_ai_probe_req");
                $persistentStore.write("", "nawstore_ai_probe_vals");
                $persistentStore.write("", "nawstore_discover");
            }
            var pm = query.match(/(?:^|&)pick=([^&]+)/);
            if (pm) {
                var pid = decodeURIComponent(pm[1]);
                if (pid === "clear") {
                    $persistentStore.write("", "nawstore_pending");
                } else {
                    var ok = false;
                    for (var pi = 0; pi < PICKS.length; pi++) { if (PICKS[pi][0] === pid) { ok = true; break; } }
                    if (ok) $persistentStore.write(JSON.stringify({ k: "edit", e: pid, p: "", ts: Date.now() }), "nawstore_pending");
                }
            }
        } catch (ignoredToggle) {}
        return $done(page());
    } catch (e) {
        return $done({ response: { status: 200, headers: { "Content-Type": "text/html; charset=utf-8" },
            body: "<h1>NawStore Locket</h1><p>Status unavailable.</p>" } });
    }
})();
