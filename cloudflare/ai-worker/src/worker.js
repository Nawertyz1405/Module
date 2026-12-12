/**
 * NawStore — Worker AI "looks" (img2img) trên Cloudflare Workers AI (FLUX.2).
 *
 * Mục đích: chịu tải đồng thời cao (Worker tự scale) thay cho cổ chai của Render.
 * Nhận {imageUrl, prompt}, tải ảnh nguồn, biến ảnh bằng FLUX.2 edit, lưu kết quả
 * vào R2, trả {outputUrl}. KHÔNG chứa bí mật (dùng AI binding, không cần token).
 *
 * Fallback về Render do phía client xử lý (gọi Worker trước; lỗi/hết quota -> Render).
 */
const MODEL = "@cf/black-forest-labs/flux-2-klein-4b";
// Chỉ nhận ảnh nguồn từ các host hợp lệ của Locket (chống SSRF).
const ALLOWED = [".googleapis.com", ".firebasestorage.app", ".appspot.com",
  ".googleusercontent.com", ".locketcamera.com", "firebasestorage.googleapis.com",
  "storage.googleapis.com", "cdn.locketcamera.com"];
const MAX_IN = 12 * 1024 * 1024;  // 12MB ảnh vào
const OUT_TTL = 3600;             // kết quả giữ 1 giờ (client dùng ngay)

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store", "access-control-allow-origin": "*" },
  });
}
function hostOk(h) {
  h = (h || "").toLowerCase();
  return ALLOWED.some((a) => a.startsWith(".") ? (h === a.slice(1) || h.endsWith(a)) : h === a);
}

async function edit(env, imgBuf, prompt) {
  const fd = new FormData();
  fd.append("prompt", String(prompt).slice(0, 2048));
  fd.append("input_image_0", new Blob([imgBuf], { type: "image/jpeg" }), "input.jpg");
  const built = new Request("http://x", { method: "POST", body: fd });
  const r = await env.AI.run(MODEL, {
    multipart: { body: built.body, contentType: built.headers.get("content-type") },
  });
  if (r instanceof ReadableStream) return new Response(r).arrayBuffer();
  if (r && r.image) return Uint8Array.from(atob(r.image), (c) => c.charCodeAt(0)).buffer;
  if (r instanceof ArrayBuffer || r instanceof Uint8Array) return r;
  throw new Error("unexpected_ai_output");
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;
    const origin = `${url.protocol}//${url.host}`;

    if (request.method === "OPTIONS")
      return new Response(null, { headers: { "access-control-allow-origin": "*",
        "access-control-allow-methods": "GET,POST,OPTIONS", "access-control-allow-headers": "content-type" } });

    if (path === "/api/health") return json({ ok: true, service: "nawstore-ai", model: MODEL });

    // Phục vụ kết quả đã lưu.
    if (path.startsWith("/out/") && request.method === "GET") {
      const obj = await env.OUT.get(path.slice(1));
      if (!obj) return json({ ok: false, error: "not_found" }, 404);
      const h = new Headers();
      obj.writeHttpMetadata(h);
      h.set("cache-control", "public, max-age=3600");
      h.set("access-control-allow-origin", "*");
      if (!h.get("content-type")) h.set("content-type", "image/jpeg");
      return new Response(obj.body, { headers: h });
    }

    if (path === "/v1/edit" && request.method === "POST") {
      let body;
      try { body = await request.json(); } catch { return json({ ok: false, error: "invalid_json" }, 400); }
      const imageUrl = body.imageUrl || body.image_url || body.url;
      const prompt = body.prompt || body.text;
      if (!imageUrl || typeof imageUrl !== "string") return json({ ok: false, error: "image_missing" }, 400);
      if (!prompt || typeof prompt !== "string") return json({ ok: false, error: "prompt_missing" }, 400);
      let host;
      try { host = new URL(imageUrl).hostname; } catch { return json({ ok: false, error: "bad_url" }, 400); }
      if (!hostOk(host)) return json({ ok: false, error: "host_not_allowed" }, 400);

      // Tải ảnh nguồn.
      let imgBuf;
      try {
        const res = await fetch(imageUrl, { headers: { "user-agent": "NawStore-AI" } });
        if (!res.ok) return json({ ok: false, error: "source_fetch_failed", status: res.status }, 502);
        imgBuf = await res.arrayBuffer();
        if (imgBuf.byteLength > MAX_IN) return json({ ok: false, error: "source_too_large" }, 413);
      } catch { return json({ ok: false, error: "source_unavailable" }, 502); }

      // Biến ảnh.
      let out;
      try { out = await edit(env, imgBuf, prompt); }
      catch (e) {
        const m = String(e && e.message || e);
        if (/nsfw|safety|flagged/i.test(m)) return json({ ok: false, error: "generation_blocked", detail: m }, 422);
        if (/429|limit|quota|allocation/i.test(m)) return json({ ok: false, error: "provider_rate_limited", detail: m }, 429);
        return json({ ok: false, error: "provider_error", detail: m }, 502);
      }
      if (!out || out.byteLength < 2048) return json({ ok: false, error: "empty_result" }, 502);

      // Lưu R2 + trả URL.
      const id = crypto.randomUUID().replace(/-/g, "");
      const key = `out/${id}.jpg`;
      await env.OUT.put(key, out, { httpMetadata: { contentType: "image/jpeg" } });
      return json({ ok: true, outputUrl: `${origin}/${key}`,
        output_url: `${origin}/${key}`, url: `${origin}/${key}`,
        expiresInSeconds: OUT_TTL, provider: "cloudflare", bytes: out.byteLength });
    }

    return json({ ok: false, error: "not_found", path }, 404);
  },
};
