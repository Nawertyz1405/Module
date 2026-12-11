// Node test for scripts/nawstore-ai-client.js — apply via direct backend call.
// On a filter/sticker/fortune/photobooth selection the client calls the backend
// itself ($httpClient.post to /generateFilteredImage?k=token with the ORIGINAL body)
// and returns the backend's Firebase-callable envelope as the 200 response to that
// very request, so Locket applies the processed photo live. If $httpClient is not
// available in the context, it falls back to rewriting the request URL.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-ai-client.js", import.meta.url), "utf8");
const AI_URL = "https://api.locketcamera.com/generateFilteredImage";
const PHOTO = "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media";
const BACKEND_HOST = "naw-locket-photobooth.onrender.com";
const TOKEN = "17S2MZRblQU9OKoCNmNQebBdNwKxEozV";
const TARGET = "https://" + BACKEND_HOST + "/generateFilteredImage?k=" + TOKEN;
const ENVELOPE = JSON.stringify({ result: { status: 200, errors: [], url: "https://x/out.png", outputUrl: "https://x/out.png" } });

// Run with a working $httpClient.post that replies with `reply` (or an error).
function run(requestBody, { store, url, headers, httpClient, noHttp } = {}) {
  let posted = null;
  const kv = store || {};
  let doneValue = null;
  const sandbox = {
    $request: { url: url || AI_URL, method: "POST", body: JSON.stringify(requestBody), headers: headers || {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $done: (v) => { doneValue = v; },
    setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  if (!noHttp) {
    sandbox.$httpClient = httpClient || { post(opts, cb) { posted = opts; cb(null, { status: 200 }, ENVELOPE); } };
  }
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

test("a filter selection calls the backend with the original body and returns its 200 envelope", () => {
  const { posted, done, diag } = sel({ imageUrl: PHOTO, filterId: "stk_rose_flower" });
  assert.ok(posted, "the backend was called");
  assert.equal(posted.url, TARGET, "calls /generateFilteredImage with the ?k= token");
  assert.equal(posted.body, JSON.stringify({ imageUrl: PHOTO, filterId: "stk_rose_flower" }), "forwards the ORIGINAL body");
  assert.ok(done.response, "a response is returned to Locket");
  assert.equal(done.response.status, 200);
  assert.equal(done.response.body, ENVELOPE, "relays the backend envelope verbatim");
  assert.equal(diag.code, "applied");
});

test("snake_case and data-wrapped bodies are forwarded too", () => {
  assert.equal(sel({ image_url: PHOTO, filterId: "stk_minecraft" }).done.response.status, 200);
  assert.equal(sel({ data: { image_url: PHOTO, filter_id: "golden_hour" } }).done.response.status, 200);
});

test("a Photobooth frame (image_urls array) is forwarded the same way", () => {
  const urls = [PHOTO, PHOTO.replace("p.jpg", "q.jpg"), PHOTO.replace("p.jpg", "r.jpg"), PHOTO.replace("p.jpg", "s.jpg")];
  const { posted, done } = sel({ image_urls: urls, filterId: "nws_pb4_quad" });
  assert.equal(posted.url, TARGET);
  assert.equal(done.response.status, 200);
});

test("a body with no recognizable image field is still forwarded (backend extracts it)", () => {
  const { posted, done } = sel({ filterId: "stk_rose_flower", some_other_field: "x" });
  assert.equal(posted.url, TARGET);
  assert.equal(done.response.status, 200);
});

test("backend unreachable → passthrough to Locket, diagnostic transport_error", () => {
  const r = run({ imageUrl: PHOTO, filterId: "golden_hour" }, { httpClient: { post(o, cb) { cb(new Error("boom")); } } });
  assert.ok(r.doneValue && !r.doneValue.response && Object.keys(r.doneValue).length === 0, "passthrough on transport error");
  let d = null; try { d = JSON.parse(r.kv.LOCKET_AI_STATUS); } catch (e) {}
  assert.equal(d.code, "transport_error");
});

test("the Locket Authorization/cookie headers are NOT sent to the backend", () => {
  const { posted } = sel({ imageUrl: PHOTO, filterId: "golden_hour" }, undefined,
    { Authorization: "Bearer eyJsecret", Cookie: "s=1" });
  const h = posted.headers || {};
  for (const k of Object.keys(h)) {
    assert.notEqual(k.toLowerCase(), "authorization", "no Locket bearer to our backend");
    assert.notEqual(k.toLowerCase(), "cookie");
  }
});

test("fallback: with no $httpClient, the client rewrites the request URL", () => {
  const { doneValue, kv } = run({ imageUrl: PHOTO, filterId: "golden_hour" }, { noHttp: true });
  assert.equal(doneValue.url, TARGET, "rewrites to the backend when it cannot call itself");
  assert.equal(doneValue.headers.Host, BACKEND_HOST);
  let d = null; try { d = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  assert.equal(d.code, "redirect");
});

test("a VIP-locked frame for a non-allowed account is blocked (no backend call)", () => {
  const lockedId = Object.keys(JSON.parse(SRC.match(/var NAW_LOCKED = (\{[^;]*\});/)[1]))[0];
  const { posted, done, diag } = sel({ imageUrl: PHOTO, filterId: lockedId }, { nawstore_username: "stranger" });
  assert.equal(posted, null, "locked frame is not sent to the backend for a stranger");
  assert.ok(done && Object.keys(done).length === 0, "passthrough so Locket shows its own notice");
  assert.equal(diag.code, "locked_frame");
});

test("a VIP-locked frame for an allowed account is processed normally", () => {
  const lockedId = Object.keys(JSON.parse(SRC.match(/var NAW_LOCKED = (\{[^;]*\});/)[1]))[0];
  const { posted, done } = sel({ imageUrl: PHOTO, filterId: lockedId }, { nawstore_username: "nawertyz" });
  assert.equal(posted.url, TARGET);
  assert.equal(done.response.status, 200);
});

test("Non-Locket URL is ignored (passes through untouched, no backend call)", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "golden_hour" }, { url: "https://example.com/other" });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.response && !doneValue.url && Object.keys(doneValue).length === 0);
  assert.equal(kv.LOCKET_AI_STATUS, undefined);
});

test("capture (probe) mode passes the request through to Locket and does not call the backend", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "golden_hour" }, { store: { nawstore_probe: "1" } });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.response && !doneValue.url && Object.keys(doneValue).length === 0, "passthrough");
  let d = null; try { d = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  assert.equal(d.code, "passthrough");
});

test("GET requests are not processed (only POST carries a filter body)", () => {
  let doneValue = null, posted = null;
  const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "GET", body: "", headers: {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post: (o, cb) => { posted = o; cb(null, {}, ENVELOPE); } },
    $done: (v) => { doneValue = v; }, setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.equal(posted, null, "no backend call for GET");
  assert.ok(doneValue && !doneValue.response);
});
