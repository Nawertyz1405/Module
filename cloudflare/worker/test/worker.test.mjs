/**
 * Kiểm thử Worker THẬT: nạp handler và gọi với Request giả.
 * Lấy cấu hình thật từ GitHub raw (cần mạng). Chạy:
 *   node cloudflare/worker/test/worker.test.mjs
 */
import worker from "../src/worker.js";

let pass = 0, fail = 0;
const results = [];
function check(name, cond, detail = "") {
  if (cond) { pass++; results.push(`  PASS  ${name}`); }
  else { fail++; results.push(`  FAIL  ${name}  ${detail}`); }
}
const req = (path, method = "GET") =>
  new Request(`https://m.locketgoldbynaw.workers.dev${path}`, { method });

async function run() {
  const env = {};

  // 1) Trang chủ
  let r = await worker.fetch(req("/"), env);
  let body = await r.text();
  check("TC-W01 GET / → 200", r.status === 200, `status=${r.status}`);
  check("TC-W02 / là HTML", (r.headers.get("content-type") || "").includes("text/html"));
  check("TC-W03 / có link cài Shadowrocket", body.includes("shadowrocket://install?url="));
  check("TC-W04 / có nút tải .sgmodule", body.includes("/nawstore.sgmodule"));

  // 2) Health
  r = await worker.fetch(req("/api/health"), env);
  let j = await r.json();
  check("TC-W05 /api/health → 200 ok", r.status === 200 && j.ok === true, JSON.stringify(j));
  check("TC-W06 health báo brand", j.brand === "NawStore", j.brand);

  // 3) Version (lấy config thật)
  r = await worker.fetch(req("/api/version"), env);
  j = await r.json();
  check("TC-W07 /api/version → 200 ok", r.status === 200 && j.ok === true, JSON.stringify(j).slice(0, 200));
  check("TC-W08 version đúng dạng YYYYMMDD-rNN", /^\d{8}-r\d+$/.test(j.version || ""), j.version);
  check("TC-W09 sha256 là 64 hex", /^[0-9a-f]{64}$/.test(j.sha256 || ""), j.sha256);
  check("TC-W10 bytes > 0", (j.bytes || 0) > 0, String(j.bytes));
  check("TC-W11 status=active", j.status === "active", j.status);
  const verSha = j.sha256, verBytes = j.bytes, verVersion = j.version;

  // 4) Tệp cấu hình (GET)
  r = await worker.fetch(req("/nawstore.sgmodule"), env);
  body = await r.text();
  check("TC-W12 /nawstore.sgmodule → 200", r.status === 200, `status=${r.status}`);
  check("TC-W13 content-type text/plain", (r.headers.get("content-type") || "").includes("text/plain"));
  check("TC-W14 có #!name=", body.includes("#!name="));
  check("TC-W15 có [Script]", body.includes("[Script]"));
  check("TC-W16 header x-content-sha256 khớp /api/version", r.headers.get("x-content-sha256") === verSha,
    `${r.headers.get("x-content-sha256")} vs ${verSha}`);
  check("TC-W17 header x-nawstore-version khớp", r.headers.get("x-nawstore-version") === verVersion);
  check("TC-W18 content-disposition .sgmodule", (r.headers.get("content-disposition") || "").includes("NawStore.sgmodule"));
  check("TC-W19 bytes khớp /api/version", Buffer.byteLength(body, "utf-8") === verBytes,
    `${Buffer.byteLength(body, "utf-8")} vs ${verBytes}`);

  // 5) Alias paths
  for (const p of ["/m/nawstore.sgmodule", "/nawstore.module"]) {
    r = await worker.fetch(req(p), env);
    check(`TC-W20 alias ${p} → 200`, r.status === 200, `status=${r.status}`);
  }

  // 6) HEAD
  r = await worker.fetch(req("/nawstore.sgmodule", "HEAD"), env);
  check("TC-W21 HEAD → 200", r.status === 200);
  check("TC-W22 HEAD có content-length", (parseInt(r.headers.get("content-length"), 10) || 0) === verBytes,
    r.headers.get("content-length"));

  // 7) Method & 404
  r = await worker.fetch(req("/", "POST"), env);
  check("TC-W23 POST → 405", r.status === 405, `status=${r.status}`);
  r = await worker.fetch(req("/khong-ton-tai"), env);
  check("TC-W24 path lạ → 404", r.status === 404, `status=${r.status}`);

  // 8) Bảo trì
  const mEnv = { MAINTENANCE: "1" };
  r = await worker.fetch(req("/nawstore.sgmodule"), mEnv);
  check("TC-W25 bảo trì → config 503", r.status === 503, `status=${r.status}`);
  r = await worker.fetch(req("/api/health"), mEnv);
  j = await r.json();
  check("TC-W26 bảo trì: health vẫn 200, maintenance=true", r.status === 200 && j.maintenance === true);

  console.log(results.join("\n"));
  console.log(`\nWorker tests: ${pass} PASS / ${fail} FAIL  (version=${verVersion}, ${verBytes} bytes)`);
  process.exit(fail ? 1 : 0);
}
run().catch((e) => { console.error("ERROR", e); process.exit(2); });
