// Node test for scripts/nawstore-upload.js — Plan C apply-on-send via postMomentV2.
// When a fresh nawstore_pending exists, the hook sends the just-uploaded photo
// (thumbnail_url) to the backend /v1/images/edit and rewrites thumbnail_url + md5 to
// the filtered copy. It must never touch ordinary posts, and never block posting.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-upload.js", import.meta.url), "utf8");
const PM_URL = "https://api.locketcamera.com/postMomentV2";
const THUMB = "https://firebasestorage.googleapis.com/v0/b/locket-img/o/users%2FX%2Fmoments%2Fthumbnails%2Fabc?alt=media&token=t";
const OUT = "https://naw-locket-photobooth.onrender.com/images/out.png";

function moment(extra = {}) {
  return JSON.stringify({ thumbnail_url: THUMB, md5: "ORIGINALMD5==", recipients: ["a"], sent_to_all: true, ...extra });
}

function run(body, store, backend) {
  let posted = null, done = null;
  const kv = store || {};
  const sandbox = {
    $request: { url: PM_URL, method: "POST", headers: { "Content-Type": "application/json" }, body },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: {
      post(opts, cb) {
        posted = opts;
        const b = backend || { status: 200, data: JSON.stringify({ outputUrl: OUT, md5: "NEWMD5==", md5Hex: "deadbeef" }) };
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

test("non-JSON body passes through untouched and never calls the backend", () => {
  const { posted, done } = run("RAWBYTES", freshEdit());
  assert.equal(posted, null);
  assert.ok(done && !done.body && Object.keys(done).length === 0, "pass-through");
});

test("no pending: ordinary moment passes through untouched", () => {
  const { posted, done, kv } = run(moment(), {});
  assert.equal(posted, null, "backend not called");
  assert.ok(done && Object.keys(done).length === 0);
  assert.ok((kv.nawstore_upload_last || "").startsWith("no-pending"));
});

test("fresh edit pending: rewrites thumbnail_url + md5 and clears pending", () => {
  const { posted, done, kv } = run(moment(), freshEdit({ e: "", p: "make it anime" }));
  assert.ok(posted, "backend was called");
  assert.ok(posted.url.endsWith("/v1/images/edit"), posted.url);
  const sent = JSON.parse(posted.body);
  assert.equal(sent.imageUrl, THUMB, "the uploaded photo URL is forwarded");
  assert.equal(sent.prompt, "make it anime");
  assert.ok(posted.headers.Authorization.startsWith("Bearer "));
  const out = JSON.parse(done.body);
  assert.equal(out.thumbnail_url, OUT, "thumbnail_url now points at the filtered copy");
  assert.equal(out.md5, "NEWMD5==", "md5 updated to the filtered copy's hash");
  assert.deepEqual(out.recipients, ["a"], "other fields untouched");
  assert.equal(kv.nawstore_pending, "", "pending is consumed after one post");
  assert.ok((kv.nawstore_upload_last || "").startsWith("swapped"));
});

test("local effect with no prompt: effectId forwarded, prompt falls back to the id", () => {
  const { posted } = run(moment(), freshEdit({ e: "nws_ao_dai", p: "" }));
  const sent = JSON.parse(posted.body);
  assert.equal(sent.effectId, "nws_ao_dai");
  assert.equal(sent.prompt, "nws_ao_dai", "edit requires a non-empty prompt; local effect ignores it");
});

test("AI prompt (UTF-8 Vietnamese) is forwarded intact", () => {
  const vn = "áo dài Việt Nam ✨";
  const { posted } = run(moment(), freshEdit({ e: "nws_custom", p: vn }));
  assert.equal(JSON.parse(posted.body).prompt, vn);
});

test("video moments are never touched", () => {
  const { posted, done } = run(moment({ video_url: "https://x/v.mp4" }), freshEdit());
  assert.equal(posted, null, "backend not called for video");
  assert.ok(done && Object.keys(done).length === 0);
});

test("backend error keeps the original moment and clears pending", () => {
  const { done, kv } = run(moment(), freshEdit(), { status: 500, data: "err" });
  assert.ok(done && Object.keys(done).length === 0, "original moment passes through");
  assert.equal(kv.nawstore_pending, "", "pending cleared even on error");
  assert.ok((kv.nawstore_upload_last || "").startsWith("backend-500"));
});

test("backend returns no usable url: original moment preserved", () => {
  const { done, kv } = run(moment(), freshEdit(), { status: 200, data: JSON.stringify({ processing: "x" }) });
  assert.ok(done && Object.keys(done).length === 0);
  assert.ok((kv.nawstore_upload_last || "").startsWith("backend-nourl"));
});

test("transport error keeps the original moment", () => {
  const { done } = run(moment(), freshEdit(), { error: "timeout" });
  assert.ok(done && Object.keys(done).length === 0);
});

test("stale pending (older than 15 minutes) is ignored", () => {
  const store = { nawstore_pending: JSON.stringify({ k: "edit", e: "golden_hour", p: "", ts: Date.now() - 16 * 60 * 1000 }) };
  const { posted, done } = run(moment(), store);
  assert.equal(posted, null);
  assert.ok(done && Object.keys(done).length === 0);
});

test("compose (photobooth) pending is skipped in phase 1", () => {
  const store = { nawstore_pending: JSON.stringify({ k: "compose", preset: "nws_pb2_couple", ts: Date.now() }) };
  const { posted, kv } = run(moment(), store);
  assert.equal(posted, null);
  assert.ok((kv.nawstore_upload_last || "").startsWith("skip-compose"));
});

test("Firebase-callable wrapper {data:{...}} is unwrapped and rewritten", () => {
  const wrapped = JSON.stringify({ data: { thumbnail_url: THUMB, md5: "ORIG==", recipients: ["a"] } });
  const { posted, done, kv } = run(wrapped, freshEdit({ e: "nws_boi_tarot", p: "" }));
  assert.ok(posted, "backend called for wrapped payload");
  assert.equal(JSON.parse(posted.body).imageUrl, THUMB);
  const out = JSON.parse(done.body);
  assert.equal(out.data.thumbnail_url, OUT, "rewrites inside data");
  assert.equal(out.data.md5, "NEWMD5==");
  assert.ok((kv.nawstore_upload_last || "").startsWith("swapped"));
});

test("moment without a thumbnail_url is left alone", () => {
  const { posted, done, kv } = run(JSON.stringify({ recipients: ["a"] }), freshEdit());
  assert.equal(posted, null);
  assert.ok(done && Object.keys(done).length === 0);
  assert.ok((kv.nawstore_upload_last || "").startsWith("skip-"));
});
