/**
 * NawStore — Cloudflare Worker phân phối tệp cấu hình Shadowrocket (.sgmodule).
 *
 * Worker này KHÔNG chứa bí mật. Nó chỉ lấy tệp cấu hình công khai do NawStore
 * sở hữu từ GitHub raw, rồi phục vụ lại tại một URL sạch có thương hiệu, đúng
 * định dạng .sgmodule, UTF-8, kèm thông tin phiên bản và mã kiểm tra toàn vẹn.
 *
 * Nguồn cấu hình và thương hiệu đặt trong wrangler.toml ([vars]) — đổi được
 * mà không sửa code. Mọi tài nguyên đều thuộc quyền quản lý của NawStore.
 */

const DEFAULTS = {
  // Tệp cấu hình gốc (công khai) trên GitHub. Không phải bí mật.
  CONFIG_RAW_URL:
    "https://raw.githubusercontent.com/Nawertyz1405/Module/main/NawStore.module",
  BRAND: "NawStore",
  BRAND_DESC: "LOCKET GOLD BY NAW",
  // "1" để tạm ngừng phát hành (trả 503, không lộ cấu hình).
  MAINTENANCE: "0",
  // Thời gian cache ở biên (giây).
  EDGE_TTL: "300",
};

// Các đường dẫn trả về chính tệp cấu hình.
const CONFIG_PATHS = new Set([
  "/nawstore.sgmodule",
  "/m/nawstore.sgmodule",
  "/nawstore.module",
]);

function cfg(env, key) {
  return (env && env[key] != null && env[key] !== "") ? env[key] : DEFAULTS[key];
}

function json(body, status = 200, extra = {}) {
  return new Response(JSON.stringify(body, null, 2), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "access-control-allow-origin": "*",
      ...extra,
    },
  });
}

async function sha256Hex(buf) {
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Phiên bản được suy ra từ token cache-buster trong tệp (nawstore-YYYYMMDD-NN).
function extractVersion(text) {
  const m = text.match(/nawstore-(\d{8})-(\d+)/);
  return m ? `${m[1]}-r${m[2]}` : "unknown";
}

// Lấy tệp cấu hình gốc, kèm kiểm tra tính toàn vẹn cơ bản.
async function fetchConfig(env) {
  const url = cfg(env, "CONFIG_RAW_URL");
  const ttl = parseInt(cfg(env, "EDGE_TTL"), 10) || 300;
  const res = await fetch(url, {
    cf: { cacheTtl: ttl, cacheEverything: true },
    headers: { "user-agent": "NawStore-Worker" },
  });
  if (!res.ok) {
    const err = new Error(`upstream ${res.status}`);
    err.status = res.status;
    throw err;
  }
  const buf = await res.arrayBuffer();
  const text = new TextDecoder("utf-8").decode(buf);
  // Toàn vẹn: phải là module Shadowrocket hợp lệ của NawStore.
  if (!text.includes("#!name=") || !text.includes("[Script]")) {
    const err = new Error("invalid config");
    err.status = 502;
    throw err;
  }
  return { buf, text, bytes: buf.byteLength, version: extractVersion(text) };
}

function landingHTML(env, origin) {
  const brand = cfg(env, "BRAND");
  const desc = cfg(env, "BRAND_DESC");
  const sgmodule = `${origin}/nawstore.sgmodule`;
  // Một chạm cài trên iPhone (Shadowrocket URL scheme).
  const install = `shadowrocket://install?url=${encodeURIComponent(sgmodule)}`;
  return `<!doctype html><html lang="vi"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${brand} — Cấu hình</title>
<style>
:root{color-scheme:dark}
body{margin:0;min-height:100vh;display:grid;place-items:center;font-family:-apple-system,system-ui,"Segoe UI",Roboto,sans-serif;
background:radial-gradient(1200px 600px at 50% -10%,#2a2320,#0d0b0a);color:#f4ecdd}
.card{width:min(92vw,440px);padding:34px 28px;border-radius:22px;background:#17130f;
border:1px solid #3a2f23;box-shadow:0 20px 60px rgba(0,0,0,.5);text-align:center}
.logo{font-weight:800;letter-spacing:.14em;font-size:26px;color:#e2ba5c}
.desc{opacity:.7;font-size:13px;margin:6px 0 22px;letter-spacing:.08em}
a.btn{display:block;text-decoration:none;padding:15px;border-radius:14px;font-weight:700;margin:10px 0}
.primary{background:linear-gradient(180deg,#e9c46a,#cfa23f);color:#2a1d05}
.ghost{background:#20191200;border:1px solid #3a2f23;color:#f4ecdd}
.meta{margin-top:18px;font-size:12px;opacity:.6;line-height:1.7;word-break:break-all}
code{background:#241c14;padding:2px 6px;border-radius:6px}
</style></head><body><div class="card">
<div class="logo">${brand}</div><div class="desc">${desc}</div>
<a class="btn primary" href="${install}">Cài vào Shadowrocket (1 chạm)</a>
<a class="btn ghost" href="${sgmodule}">Tải tệp .sgmodule</a>
<div class="meta">Link cấu hình:<br><code id="u">${sgmodule}</code><br>
<span id="v">Phiên bản: đang tải…</span></div>
</div>
<script>
fetch("/api/version").then(r=>r.json()).then(d=>{
  document.getElementById("v").textContent="Phiên bản: "+(d.version||"?")+" · "+(d.bytes||0)+" bytes";
}).catch(()=>{document.getElementById("v").textContent="Phiên bản: không tải được";});
</script></body></html>`;
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";
    const origin = `${url.protocol}//${url.host}`;
    const brand = cfg(env, "BRAND");

    // Chỉ cho đọc.
    if (request.method !== "GET" && request.method !== "HEAD") {
      return json({ ok: false, error: "method_not_allowed" }, 405, { allow: "GET, HEAD" });
    }

    // Bảo trì / tạm ngừng phát hành.
    const maintenance = cfg(env, "MAINTENANCE") === "1";

    try {
      if (path === "/") {
        return new Response(landingHTML(env, origin), {
          headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" },
        });
      }

      if (path === "/api/health") {
        return json({ ok: true, brand, maintenance, time: new Date().toISOString() });
      }

      if (path === "/api/version") {
        if (maintenance) return json({ ok: false, status: "maintenance" }, 503);
        const c = await fetchConfig(env);
        return json({
          ok: true,
          brand,
          name: `${brand}.sgmodule`,
          version: c.version,
          bytes: c.bytes,
          sha256: await sha256Hex(c.buf),
          source: cfg(env, "CONFIG_RAW_URL"),
          url: `${origin}/nawstore.sgmodule`,
          status: "active",
          updatedAt: new Date().toISOString(),
        });
      }

      if (CONFIG_PATHS.has(path)) {
        if (maintenance) {
          return json({ ok: false, status: "maintenance", message: "Đang bảo trì, vui lòng thử lại sau." }, 503);
        }
        const c = await fetchConfig(env);
        if (request.method === "HEAD") {
          return new Response(null, {
            headers: {
              "content-type": "text/plain; charset=utf-8",
              "content-length": String(c.bytes),
              "x-nawstore-version": c.version,
            },
          });
        }
        const sha = await sha256Hex(c.buf);
        return new Response(c.buf, {
          headers: {
            "content-type": "text/plain; charset=utf-8",
            "content-disposition": `attachment; filename="${brand}.sgmodule"`,
            "cache-control": `public, max-age=${parseInt(cfg(env, "EDGE_TTL"), 10) || 300}`,
            "x-nawstore-version": c.version,
            "x-content-sha256": sha,
            "access-control-allow-origin": "*",
          },
        });
      }

      // Phục vụ overlay/thumbnail từ R2 qua /assets/... (CDN có thương hiệu).
      // Cache ở biên bằng Cache API: lần đầu đọc R2 (~0.4s), các lần sau phục vụ
      // thẳng từ edge (~chục ms) — quan trọng vì trình chọn bộ lọc tải hàng trăm
      // thumbnail. workers.dev KHÔNG tự cache, nên phải dùng caches.default thủ công.
      if (path.startsWith("/assets/") && env && env.ASSETS) {
        const cache = caches.default;
        const cacheKey = new Request(url.toString(), { method: "GET" });
        const hit = await cache.match(cacheKey);
        if (hit) {
          return request.method === "HEAD" ? new Response(null, { headers: hit.headers }) : hit;
        }
        const key = path.slice(1); // bỏ "/" đầu → "assets/filters/<hash>.png"
        const obj = await env.ASSETS.get(key);
        if (!obj) return json({ ok: false, error: "asset_not_found", key }, 404);
        const headers = new Headers();
        obj.writeHttpMetadata(headers);
        headers.set("etag", obj.httpEtag);
        headers.set("cache-control", "public, max-age=31536000, immutable");
        headers.set("access-control-allow-origin", "*");
        if (!headers.get("content-type")) headers.set("content-type", "image/png");
        const body = await obj.arrayBuffer();
        const response = new Response(body, { headers });
        // Lưu bản sao vào cache biên mà không chặn phản hồi hiện tại.
        if (ctx && typeof ctx.waitUntil === "function") ctx.waitUntil(cache.put(cacheKey, response.clone()));
        return request.method === "HEAD" ? new Response(null, { headers }) : response;
      }

      // Không tìm thấy.
      return json({ ok: false, error: "not_found", path }, 404);
    } catch (e) {
      const status = e && e.status ? e.status : 500;
      // Lỗi lấy tệp gốc → báo rõ, không che giấu.
      const map = {
        404: "config_not_found",
        502: "config_invalid",
        500: "internal_error",
      };
      return json({ ok: false, error: map[status] || "upstream_error", detail: String(e && e.message || e) },
        status === 404 ? 404 : status >= 500 ? 502 : status);
    }
  },
};
