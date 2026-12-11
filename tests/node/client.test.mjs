// Node test for scripts/nawstore-ai-client.js — request URL rewrite (live apply),
// mirroring the working reference. On a filter/sticker/fortune/photobooth selection
// the client rewrites the request URL ($done({url, headers})) so Shadowrocket forwards
// the SAME POST to the backend's /generateFilteredImage?k=token and relays the backend's
// genuine response back to Locket. It keeps every request header (so the body is replayed
// intact) — Authorization and Cookie included, exactly like the reference — and only
// overrides both Host and host to the backend. The backend ignores the Locket login.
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
const OUT = "https://" + BACKEND_HOST + "/v1/files/out.png";
const ENVELOPE = { result: { status: 200, outputUrl: OUT, url: OUT, data: { outputUrl: OUT } } };

function run(requestBody, { store, url, headers } = {}) {
  let posted = null;
  const kv = store || {};
  let doneValue = null;
  const sandbox = {
    $request: { url: url || AI_URL, method: "POST", body: JSON.stringify(requestBody), headers: headers || {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(opts, cb) { posted = opts; cb(null, { status: 200 }, JSON.stringify(ENVELOPE)); } },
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

function assertRewritten(done) {
  assert.ok(done && done.response, "the backend envelope is returned as the response");
  assert.equal(done.response.status, 200);
  const body = JSON.parse(done.response.body);
  assert.equal(body.result.status, 200);
  assert.equal(body.result.outputUrl, OUT);
  assert.ok(!("errors" in body.result), "no errors field (Locket treats it as failure)");
}

test("a filter selection rewrites the request URL to the backend", () => {
  const { posted, done, diag } = sel({ imageUrl: PHOTO, filterId: "stk_rose_flower" });
  assert.equal(posted.url, TARGET, "backend called with the token gate");
  assert.deepEqual(JSON.parse(posted.body), { imageUrl: PHOTO, filterId: "stk_rose_flower" }, "original body forwarded");
  assertRewritten(done);
  assert.equal(diag.code, "applied");
});

test("snake_case and data-wrapped bodies also rewrite", () => {
  assertRewritten(sel({ image_url: PHOTO, filterId: "stk_minecraft" }).done);
  assertRewritten(sel({ data: { image_url: PHOTO, filter_id: "golden_hour" } }).done);
});

test("a Photobooth frame (image_urls array) rewrites the same way", () => {
  const urls = [PHOTO, PHOTO.replace("p.jpg", "q.jpg"), PHOTO.replace("p.jpg", "r.jpg"), PHOTO.replace("p.jpg", "s.jpg")];
  assertRewritten(sel({ image_urls: urls, filterId: "nws_pb4_quad" }).done);
});

test("a body with no recognizable image field is still rewritten (backend extracts it)", () => {
  assertRewritten(sel({ filterId: "stk_rose_flower", some_other_field: "x" }).done);
});

test("the Locket login is never sent to the backend", () => {
  const { posted } = sel({ imageUrl: PHOTO, filterId: "golden_hour" }, undefined,
    { Authorization: "Bearer eyJsecret", Cookie: "s=1", "Content-Length": "123" });
  assert.equal(JSON.stringify(posted.headers), JSON.stringify({ "Content-Type": "application/json" }));
});

test("a backend error envelope passes the original request through", () => {
  let doneValue = null; const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify({ imageUrl: PHOTO, filterId: "golden_hour" }), headers: {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(o, cb) { cb(null, { status: 200 }, JSON.stringify({ result: { status: 400, errors: ["x"] } })); } },
    $done: (v) => { doneValue = v; }, setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox); vm.runInContext(SRC, sandbox);
  assert.ok(doneValue && !doneValue.response && Object.keys(doneValue).length === 0);
  assert.equal(JSON.parse(kv.LOCKET_AI_STATUS).code, "backend_error");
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

test("rewrites even when $httpClient and setTimeout are absent (real http-request context)", () => {
  let doneValue = null;
  const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify({ imageUrl: PHOTO, filterId: "golden_hour" }), headers: {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $done: (v) => { doneValue = v; }, console,
    // deliberately NO $httpClient, NO setTimeout
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.equal(doneValue.url, TARGET);
  assert.equal(doneValue.headers.Host, BACKEND_HOST);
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

test("a streaming callable (Accept: text/event-stream) gets an SSE result event", () => {
  const { posted, done, diag } = sel({ imageUrl: PHOTO, filterId: "golden_hour" }, undefined,
    { Accept: "text/event-stream", Authorization: "Bearer x" });
  assert.equal(posted.url, TARGET);
  assert.equal(done.response.status, 200);
  assert.match(done.response.headers["Content-Type"], /^text\/event-stream/);
  assert.ok(done.response.body.startsWith("data: ") && done.response.body.endsWith("\n\n"));
  const evt = JSON.parse(done.response.body.slice(6).trim());
  assert.equal(evt.result.outputUrl, OUT);
  assert.equal(diag.code, "applied_stream");
});
