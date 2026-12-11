// Node test for scripts/nawstore-ai-client.js — 307 redirect (live apply).
// When Locket calls generateFilteredImage, the client does NOT fabricate a response
// (Locket rejects synthesized ones) and does NOT call the backend itself. It answers
// with an HTTP 307 redirect so the app re-POSTs the SAME request (the uploaded photo
// URL(s) + chosen filter) to our backend's /generateFilteredImage, which applies the
// effect / composes the frame and returns a real success envelope. The app then shows
// the filtered result live and posts it.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-ai-client.js", import.meta.url), "utf8");
const AI_URL = "https://api.locketcamera.com/generateFilteredImage";
const PHOTO = "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media";
const BACKEND = "https://naw-locket-photobooth.onrender.com";
const TOKEN = "17S2MZRblQU9OKoCNmNQebBdNwKxEozV";
const REDIRECT = BACKEND + "/generateFilteredImage?k=" + TOKEN;

function run(requestBody, { store, url } = {}) {
  let posted = null;
  const kv = store || {};
  let doneValue = null;
  const sandbox = {
    $request: { url: url || AI_URL, method: "POST", body: JSON.stringify(requestBody) },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(opts) { posted = opts; throw new Error("the client must not call the backend; it redirects"); } },
    $done: (v) => { doneValue = v; },
    setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  return { posted, doneValue, kv };
}

// Parse the redirect outcome and the recorded diagnostic code.
function sel(requestBody, store) {
  const { posted, doneValue, kv } = run(requestBody, { store });
  const resp = doneValue && doneValue.response ? doneValue.response : null;
  let diag = null;
  try { diag = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  return { posted, resp, diag, doneValue, kv };
}

test("a single-photo filter selection answers with a 307 redirect to the backend, no backend call", () => {
  const { posted, resp, diag } = sel({ imageUrl: PHOTO, filterId: "stk_rose_flower" });
  assert.equal(posted, null, "the backend must NOT be called by the client");
  assert.ok(resp, "a response was returned");
  assert.equal(resp.status, 307);
  assert.equal(resp.headers.Location, REDIRECT, "redirect carries the backend origin + token gate");
  assert.equal(resp.headers["Cache-Control"], "no-store");
  assert.equal(resp.body, "");
  assert.equal(diag.code, "redirect");
});

test("image_url (snake_case) and data-wrapped bodies also redirect", () => {
  assert.equal(sel({ image_url: PHOTO, filterId: "stk_minecraft" }).resp.status, 307);
  assert.equal(sel({ data: { image_url: PHOTO, filter_id: "golden_hour" } }).resp.status, 307);
});

test("a Photobooth frame (image_urls array) redirects just the same", () => {
  const urls = [PHOTO, PHOTO.replace("p.jpg", "q.jpg"), PHOTO.replace("p.jpg", "r.jpg"), PHOTO.replace("p.jpg", "s.jpg")];
  const { posted, resp } = sel({ image_urls: urls, filterId: "nws_pb4_quad" });
  assert.equal(posted, null);
  assert.equal(resp.status, 307);
  assert.equal(resp.headers.Location, REDIRECT);
});

test("a free-form prompt with no filterId still redirects (backend resolves it)", () => {
  const { resp, diag } = sel({ imageUrl: PHOTO, prompt: "add a small red balloon" });
  assert.equal(resp.status, 307);
  assert.equal(diag.code, "redirect");
});

test("missing image → no redirect, diagnostic image_missing, request passes through to Locket", () => {
  const { posted, resp, doneValue, diag } = sel({ filterId: "stk_rose_flower" });
  assert.equal(posted, null);
  assert.equal(resp, null, "no synthesized response");
  assert.ok(doneValue && Object.keys(doneValue).length === 0, "passthrough: $done({})");
  assert.equal(diag.code, "image_missing");
});

test("a VIP-locked frame for a non-allowed account is blocked (no redirect)", () => {
  const CLIENT = SRC;
  const lockedId = Object.keys(JSON.parse(CLIENT.match(/var NAW_LOCKED = (\{[^;]*\});/)[1]))[0];
  const { posted, resp, doneValue, diag } = sel({ imageUrl: PHOTO, filterId: lockedId }, { nawstore_username: "stranger" });
  assert.equal(posted, null);
  assert.equal(resp, null, "locked frame is not redirected for a stranger");
  assert.ok(doneValue && Object.keys(doneValue).length === 0, "passthrough so Locket shows its own notice");
  assert.equal(diag.code, "locked_frame");
});

test("a VIP-locked frame for an allowed account redirects normally", () => {
  const lockedId = Object.keys(JSON.parse(SRC.match(/var NAW_LOCKED = (\{[^;]*\});/)[1]))[0];
  const { resp } = sel({ imageUrl: PHOTO, filterId: lockedId }, { nawstore_username: "nawertyz" });
  assert.equal(resp.status, 307);
});

test("Non-Locket URL is ignored (passes through untouched, no redirect)", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, { url: "https://example.com/other" });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.response && Object.keys(doneValue).length === 0);
  assert.equal(kv.LOCKET_AI_STATUS, undefined, "no diagnostic recorded for a non-Locket URL");
});

test("capture (probe) mode passes the request through to Locket and does not redirect", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, { store: { nawstore_probe: "1" } });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.response && Object.keys(doneValue).length === 0, "passthrough");
  let diag = null; try { diag = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  assert.equal(diag.code, "passthrough");
});

test("GET requests are not redirected (only POST carries a filter body)", () => {
  let doneValue = null;
  const kv = {};
  const sandbox = {
    $request: { url: AI_URL, method: "GET", body: "" },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post: () => { throw new Error("should not be called"); } },
    $done: (v) => { doneValue = v; }, setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.ok(doneValue && !doneValue.response, "GET passes through");
});
