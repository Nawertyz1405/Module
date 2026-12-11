// Node test for scripts/nawstore-ai-client.js — request URL rewrite (live apply).
// When Locket calls generateFilteredImage, the client does NOT fabricate a response
// (Locket rejects synthesized ones) and does NOT call the backend itself, and it does
// NOT return an HTTP 307 (Locket rejects a cross-origin redirect for its callable).
// It rewrites the request URL ($done({url, headers})) so Shadowrocket transparently
// forwards the SAME POST (the uploaded photo URL(s) + chosen filter) to our backend's
// /generateFilteredImage, which applies the effect / composes the frame and returns a
// real success envelope that the app renders live and posts.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-ai-client.js", import.meta.url), "utf8");
const AI_URL = "https://api.locketcamera.com/generateFilteredImage";
const PHOTO = "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media";
const BACKEND = "https://naw-locket-photobooth.onrender.com";
const BACKEND_HOST = "naw-locket-photobooth.onrender.com";
const TOKEN = "17S2MZRblQU9OKoCNmNQebBdNwKxEozV";
const TARGET = BACKEND + "/generateFilteredImage?k=" + TOKEN;

function run(requestBody, { store, url, headers } = {}) {
  let posted = null;
  const kv = store || {};
  let doneValue = null;
  const sandbox = {
    $request: { url: url || AI_URL, method: "POST", body: JSON.stringify(requestBody), headers: headers || {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(opts) { posted = opts; throw new Error("the client must not call the backend; it rewrites the URL"); } },
    $done: (v) => { doneValue = v; },
    setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  return { posted, doneValue, kv };
}

// Parse the rewrite outcome and the recorded diagnostic code.
function sel(requestBody, store, headers) {
  const { posted, doneValue, kv } = run(requestBody, { store, headers });
  let diag = null;
  try { diag = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  return { posted, done: doneValue, diag, kv };
}

// A valid selection rewrites the request URL to the backend; no synthesized response, no backend call.
function assertRewritten(done) {
  assert.ok(done, "a $done value was returned");
  assert.equal(done.response, undefined, "must NOT synthesize a response (no 307, no mock body)");
  assert.equal(done.url, TARGET, "request URL is rewritten to the backend + token gate");
  assert.equal(done.headers.Host, BACKEND_HOST, "Host header names the backend so Render routes correctly");
}

test("a single-photo filter selection rewrites the request URL to the backend, no backend call", () => {
  const { posted, done, diag } = sel({ imageUrl: PHOTO, filterId: "stk_rose_flower" });
  assert.equal(posted, null, "the backend must NOT be called by the client");
  assertRewritten(done);
  assert.equal(diag.code, "redirect");
});

test("image_url (snake_case) and data-wrapped bodies also rewrite", () => {
  assertRewritten(sel({ image_url: PHOTO, filterId: "stk_minecraft" }).done);
  assertRewritten(sel({ data: { image_url: PHOTO, filter_id: "golden_hour" } }).done);
});

test("a Photobooth frame (image_urls array) rewrites just the same", () => {
  const urls = [PHOTO, PHOTO.replace("p.jpg", "q.jpg"), PHOTO.replace("p.jpg", "r.jpg"), PHOTO.replace("p.jpg", "s.jpg")];
  const { posted, done } = sel({ image_urls: urls, filterId: "nws_pb4_quad" });
  assert.equal(posted, null);
  assertRewritten(done);
});

test("a free-form prompt with no filterId still rewrites (backend resolves it)", () => {
  const { done, diag } = sel({ imageUrl: PHOTO, prompt: "add a small red balloon" });
  assertRewritten(done);
  assert.equal(diag.code, "redirect");
});

test("Locket's Authorization and cookies are stripped; backend auth is the ?k= token only", () => {
  const { done } = sel({ imageUrl: PHOTO, filterId: "golden_hour" }, undefined,
    { Authorization: "Bearer eyJsecret", Cookie: "session=abc", "X-Other": "keep" });
  assert.equal(done.headers.Authorization, undefined, "Locket bearer must not be forwarded to our backend");
  assert.equal(done.headers.Cookie, undefined, "cookies must not be forwarded");
  assert.equal(done.headers["X-Other"], "keep", "unrelated headers are preserved");
});

test("a body without a recognizable image field STILL rewrites (backend extracts the source)", () => {
  // The bug fix: never gate the rewrite on finding the photo URL ourselves. The working
  // reference forwards unconditionally; the backend parses the body across Locket's variants.
  const { posted, done, diag } = sel({ filterId: "stk_rose_flower", some_other_field: "x" });
  assert.equal(posted, null);
  assertRewritten(done);
  assert.equal(diag.code, "redirect");
});

test("an unparseable body still rewrites (forward unconditionally, like the reference)", () => {
  let doneValue = null;
  const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: "{not json", headers: {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post: () => { throw new Error("must not call backend"); } },
    $done: (v) => { doneValue = v; }, setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.equal(doneValue.url, TARGET, "even an unparseable body is forwarded");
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

test("Non-Locket URL is ignored (passes through untouched, no rewrite)", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, { url: "https://example.com/other" });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.url && Object.keys(doneValue).length === 0);
  assert.equal(kv.LOCKET_AI_STATUS, undefined, "no diagnostic recorded for a non-Locket URL");
});

test("capture (probe) mode passes the request through to Locket and does not rewrite", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, { store: { nawstore_probe: "1" } });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.url && Object.keys(doneValue).length === 0, "passthrough");
  let diag = null; try { diag = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  assert.equal(diag.code, "passthrough");
});

test("rewrites even when $httpClient and setTimeout are absent (real http-request context)", () => {
  // Shadowrocket's http-request script context need not expose $httpClient or setTimeout.
  // The rewrite must not depend on them (that leftover guard was the bug that passed the
  // request straight to Locket, so it never reached the backend).
  let doneValue = null;
  const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify({ imageUrl: PHOTO, filterId: "golden_hour" }), headers: {} },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $done: (v) => { doneValue = v; }, console,
    // deliberately NO $httpClient, NO setTimeout, NO clearTimeout
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.equal(doneValue.url, TARGET, "forwarded despite missing $httpClient/setTimeout");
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
