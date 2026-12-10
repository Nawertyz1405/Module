// Node test for scripts/nawstore-upload.js — Plan B apply-on-send swap.
// When a fresh nawstore_pending exists and the POST carries image bytes, the hook
// sends the bytes to the backend /v1/images/process and swaps in the result.
// It must never touch ordinary posts, and must never block posting on error.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-upload.js", import.meta.url), "utf8");
const UP_URL = "https://api.locketcamera.com/uploadImageV2";

function runUpload(body, ctype, store, backend) {
  let posted = null, done = null;
  const kv = store || {};
  const sandbox = {
    $request: { url: UP_URL, method: "POST", headers: { "Content-Type": ctype }, body },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: {
      post(opts, cb) {
        posted = opts;
        const b = backend || { status: 200, data: "FILTERED-BYTES" };
        cb(b.error || null, b.status !== undefined ? { status: b.status } : null, b.data);
      },
    },
    $done: (v) => { done = v; },
    console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  return { posted, done, kv };
}

const freshEdit = (extra = {}) => ({ nawstore_pending: JSON.stringify({ k: "edit", e: "golden_hour", p: "", ts: Date.now(), ...extra }) });

test("JSON requests pass through untouched and never call the backend", () => {
  const { posted, done } = runUpload('{"caption":"hi"}', "application/json", freshEdit());
  assert.equal(posted, null);
  assert.ok(done && !done.body && Object.keys(done).length === 0, "pass-through");
});

test("no pending: ordinary image post passes through untouched", () => {
  const { posted, done, kv } = runUpload("RAWIMAGE", "image/jpeg", {});
  assert.equal(posted, null, "backend not called");
  assert.ok(done && Object.keys(done).length === 0);
  assert.ok((kv.nawstore_upload_last || "").startsWith("no-pending"));
});

test("fresh edit pending + image: swaps in the filtered bytes and clears pending", () => {
  const store = freshEdit({ e: "", p: "make it anime" });
  const { posted, done, kv } = runUpload("RAWIMAGE", "image/jpeg", store);
  assert.ok(posted, "backend was called");
  assert.ok(posted.url.endsWith("/v1/images/process"), posted.url);
  assert.equal(posted.body, "RAWIMAGE", "the captured bytes are forwarded");
  assert.ok(posted.headers.Authorization.startsWith("Bearer "));
  assert.equal(done.body, "FILTERED-BYTES", "the upload body is replaced with the result");
  assert.equal(kv.nawstore_pending, "", "pending is consumed after one upload");
  assert.ok((kv.nawstore_upload_last || "").startsWith("swapped"));
});

test("local effect is sent via X-Naw-Effect; AI prompt via base64 X-Naw-Prompt (UTF-8)", () => {
  const vietnamese = "áo dài Việt Nam ✨";
  const { posted } = runUpload("IMG", "image/jpeg", freshEdit({ e: "nws_ao_dai", p: vietnamese }));
  assert.equal(posted.headers["X-Naw-Effect"], "nws_ao_dai");
  const decoded = Buffer.from(posted.headers["X-Naw-Prompt"], "base64").toString("utf8");
  assert.equal(decoded, vietnamese, "base64 header round-trips UTF-8 exactly");
});

test("backend error keeps the original image (never blocks posting) and clears pending", () => {
  const { done, kv } = runUpload("RAWIMAGE", "image/jpeg", freshEdit(), { status: 500, data: "err" });
  assert.ok(done && Object.keys(done).length === 0, "original image passes through");
  assert.equal(kv.nawstore_pending, "", "pending cleared even on error");
  assert.ok((kv.nawstore_upload_last || "").startsWith("backend-500"));
});

test("transport error keeps the original image", () => {
  const { done } = runUpload("RAWIMAGE", "image/jpeg", freshEdit(), { error: "timeout" });
  assert.ok(done && Object.keys(done).length === 0);
});

test("stale pending (older than 5 minutes) is ignored", () => {
  const store = { nawstore_pending: JSON.stringify({ k: "edit", e: "golden_hour", p: "", ts: Date.now() - 6 * 60 * 1000 }) };
  const { posted, done } = runUpload("RAWIMAGE", "image/jpeg", store);
  assert.equal(posted, null);
  assert.ok(done && Object.keys(done).length === 0);
});

test("compose (photobooth) pending is skipped in phase 1", () => {
  const store = { nawstore_pending: JSON.stringify({ k: "compose", preset: "nws_pb2_couple", ts: Date.now() }) };
  const { posted, kv } = runUpload("RAWIMAGE", "image/jpeg", store);
  assert.equal(posted, null);
  assert.ok((kv.nawstore_upload_last || "").startsWith("skip-compose"));
});

test("empty body passes through", () => {
  let done = null;
  const kv = freshEdit();
  const sandbox = {
    $request: { url: UP_URL, method: "POST", headers: { "Content-Type": "image/jpeg" }, body: "" },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post: () => { throw new Error("must not be called"); } },
    $done: (v) => { done = v; }, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.ok(done && Object.keys(done).length === 0);
});
