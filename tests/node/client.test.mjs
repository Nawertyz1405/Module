// Node test for scripts/nawstore-client.js — 307 redirect (live apply), the mechanism
// the working reference module (ptb_307_redirect.js) uses. On a filter/sticker/fortune/
// photobooth selection the client answers with a bare 307 to the backend's
// /generateFilteredImage?k=token; Locket itself re-POSTs there and receives the backend's
// genuine reply. The client never calls the backend and never synthesizes a 200.
// Also covers scripts/nawstore-auth.js, which strips the Locket login on the redirect.
// Run: node --test tests/node/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-client.js", import.meta.url), "utf8");
const AI_URL = "https://api.locketcamera.com/generateFilteredImage";
const PHOTO = "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media";
const BACKEND_HOST = "naw-locket-photobooth.onrender.com";
const TOKEN = "17S2MZRblQU9OKoCNmNQebBdNwKxEozV";
const TARGET = "https://" + BACKEND_HOST + "/generateFilteredImage?k=" + TOKEN;
// AI looks (hiệu ứng 1 ảnh có prompt trong catalog) đi thẳng tới Worker AI;
// frame/photobooth/local/bói giữ nguyên về Render. Worker tự 307 về Render khi lỗi/hết quota.
const AI_HOST = "ai.locketgoldbynaw.workers.dev";
const AI_TARGET = "https://" + AI_HOST + "/gfi?k=" + TOKEN;
const OUT = "https://" + BACKEND_HOST + "/v1/files/out.png";
const ENVELOPE = { result: { status: 200, outputUrl: OUT, url: OUT, data: { outputUrl: OUT } } };

function run(requestBody, { store, url, headers, argument } = {}) {
  let posted = null;
  const kv = store || {};
  let doneValue = null;
  const sandbox = {
    $request: { url: url || AI_URL, method: "POST", body: JSON.stringify(requestBody), headers: headers || {} },
    $argument: argument,
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(opts) { posted = opts; throw new Error("the client must not call the backend; it answers 307"); } },
    $done: (v) => { doneValue = v; },
    setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  return { posted, doneValue, kv };
}

function sel(requestBody, store, headers) {
  const { posted, doneValue, kv } = run(requestBody, { store, headers });
  let diag = null;
  try { diag = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  return { posted, done: doneValue, diag, kv };
}

function assertRewrittenTo(done, base) {
  assert.ok(done && done.response, "a response is returned");
  assert.equal(done.response.status, 307, "bare 307, like the reference");
  const loc = done.response.headers.Location;
  assert.ok(loc.startsWith(base + "&d="), "Location is " + base + " + token gate + booth id, got " + loc);
  assert.match(loc.slice((base + "&d=").length), /^[a-f0-9]{32}$/);
  assert.equal(done.response.headers["Content-Length"], "0");
  assert.equal(done.response.body, "");
}
function assertRewritten(done) { assertRewrittenTo(done, TARGET); }       // -> Render
function assertRewrittenAI(done) { assertRewrittenTo(done, AI_TARGET); }  // -> Worker AI

test("an AI-look selection answers 307 to the Worker AI (no backend call from the phone script)", () => {
  const { posted, done, diag } = sel({ imageUrl: PHOTO, filterId: "stk_rose_flower" });
  assert.equal(posted, null);
  assertRewrittenAI(done);
  assert.equal(diag.code, "redirect_307_ai");
});

test("snake_case and data-wrapped bodies also redirect (AI-look -> Worker, local -> Render)", () => {
  assertRewrittenAI(sel({ image_url: PHOTO, filterId: "stk_minecraft" }).done);     // AI look
  assertRewritten(sel({ data: { image_url: PHOTO, filter_id: "golden_hour" } }).done); // local filter -> Render
});

test("module argument backend=render sends AI looks to Render, not the Worker", () => {
  const done = run({ imageUrl: PHOTO, filterId: "nws_anime_style" }, { argument: "backend=render" }).doneValue;
  assertRewritten(done);  // -> Render
  const done2 = run({ imageUrl: PHOTO, filterId: "nws_anime_style" }, { argument: "backend=cloudflare" }).doneValue;
  assertRewrittenAI(done2);  // -> Worker
  const done3 = run({ imageUrl: PHOTO, filterId: "nws_anime_style" }, {}).doneValue;
  assertRewrittenAI(done3);  // default = Worker
});

test("backend=render still keeps frames/photobooth on Render (unchanged)", () => {
  const done = run({ image_urls: [PHOTO, PHOTO], filterId: "nws_pb4_quad" }, { argument: "backend=render" }).doneValue;
  assertRewritten(done);
});

test("a Photobooth frame (image_urls array) redirects the same way", () => {
  const urls = [PHOTO, PHOTO.replace("p.jpg", "q.jpg"), PHOTO.replace("p.jpg", "r.jpg"), PHOTO.replace("p.jpg", "s.jpg")];
  assertRewritten(sel({ image_urls: urls, filterId: "nws_pb4_quad" }).done);
});

test("a body with no recognizable image field is still redirected (worker/backend extracts it)", () => {
  // AI-look effect -> Worker (which 307s to Render if it cannot resolve an image).
  assertRewrittenAI(sel({ filterId: "stk_rose_flower", some_other_field: "x" }).done);
});

test("a streaming callable is redirected too and the status page records it", () => {
  const { done, diag } = sel({ imageUrl: PHOTO, filterId: "golden_hour" }, undefined, { Accept: "text/event-stream" });
  assertRewritten(done);
  assert.equal(diag.code, "redirect_307_stream");
});

test("the 307 never carries the Locket login", () => {
  const { done } = sel({ imageUrl: PHOTO, filterId: "golden_hour" }, undefined, { Authorization: "Bearer eyJsecret", Cookie: "s=1" });
  const h = JSON.stringify(done.response.headers);
  assert.ok(!h.includes("eyJsecret") && !h.includes("s=1"));
});

test("a VIP-locked frame for a non-allowed account is blocked (no rewrite)", () => {
  const lockedId = Object.keys(JSON.parse(SRC.match(/var NAW_LOCKED = (\{[^;]*\});/)[1]))[0];
  const { posted, done, diag } = sel({ imageUrl: PHOTO, filterId: lockedId }, { nawstore_username: "stranger" });
  assert.equal(posted, null);
  assert.equal(done.url, undefined, "locked frame is not forwarded for a stranger");
  assert.ok(done && Object.keys(done).length === 0, "passthrough so Locket shows its own notice");
  assert.equal(diag.code, "locked_frame");
});

test("a VIP-locked frame for an allowed account rewrites normally", () => {
  const lockedId = Object.keys(JSON.parse(SRC.match(/var NAW_LOCKED = (\{[^;]*\});/)[1]))[0];
  assertRewritten(sel({ imageUrl: PHOTO, filterId: lockedId }, { nawstore_username: "nawertyz" }).done);
});

test("Non-Locket URL is ignored (passes through untouched)", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "golden_hour" }, { url: "https://example.com/other" });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.response && !doneValue.url && Object.keys(doneValue).length === 0);
  assert.equal(kv.LOCKET_AI_STATUS, undefined);
});

test("capture (probe) mode passes the request through and does not rewrite", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "golden_hour" }, { store: { nawstore_probe: "1" } });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.response && !doneValue.url && Object.keys(doneValue).length === 0, "passthrough");
  let d = null; try { d = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  assert.equal(d.code, "passthrough");
});

test("redirects even when $httpClient and setTimeout are absent (real http-request context)", () => {
  let doneValue = null;
  const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify({ imageUrl: PHOTO, filterId: "golden_hour" }), headers: {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $done: (v) => { doneValue = v; }, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assertRewritten(doneValue);
});

test("GET requests are not rewritten (only POST carries a filter body)", () => {
  let doneValue = null;
  const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "GET", body: "", headers: {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post: () => { throw new Error("should not be called"); } },
    $done: (v) => { doneValue = v; }, setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.ok(doneValue && !doneValue.url, "GET passes through");
});

const AUTH = readFileSync(new URL("../../scripts/nawstore-auth.js", import.meta.url), "utf8");
function runAuth(url, headers) {
  let out = null;
  const sb = { $request: { url, method: "POST", headers }, $done: (v) => { out = v; }, console };
  vm.createContext(sb); vm.runInContext(AUTH, sb);
  return out;
}

test("auth script strips the Locket login from the redirected request, keeps the rest", () => {
  const out = runAuth(TARGET, { Authorization: "Bearer eyJ", cookie: "s=1", Host: "x", "Content-Type": "application/json", Accept: "text/event-stream", "Content-Length": "99" });
  const h = JSON.parse(JSON.stringify(out.headers));
  assert.equal(h.Authorization, undefined);
  assert.equal(h.cookie, undefined);
  assert.equal(h.Host, undefined);
  assert.equal(h["Content-Type"], "application/json");
  assert.equal(h.Accept, "text/event-stream");
  assert.equal(h["Content-Length"], "99");
  assert.equal(h["X-NawStore"], "1");
});

test("auth script ignores any other URL", () => {
  const out = runAuth("https://naw-locket-photobooth.onrender.com/health", { Authorization: "Bearer eyJ" });
  assert.equal(Object.keys(out).length, 0);
});

test("the Photobooth session id is random, kept on the phone and reused across captures", () => {
  const store = {};
  const a = sel({ imageUrl: PHOTO, filterId: "nws_pb2_couple" }, store).done.response.headers.Location;
  const b = sel({ imageUrl: PHOTO.replace("p.jpg", "q.jpg"), filterId: "nws_pb2_couple" }, store).done.response.headers.Location;
  assert.equal(a, b, "same id for every shot of the session");
  assert.match(store.nawstore_booth_id, /^[a-f0-9]{32}$/);
  const other = sel({ imageUrl: PHOTO, filterId: "nws_pb2_couple" }, {}).done.response.headers.Location;
  assert.notEqual(other, a, "another phone gets another id");
});
