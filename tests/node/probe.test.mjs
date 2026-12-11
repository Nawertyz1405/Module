// Node test for the read-only capture/probe diagnostic used to fix the
// "Không thể áp dụng bộ lọc" error by learning Locket's real response shape.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const CLIENT = readFileSync(new URL("../../scripts/nawstore-ai-client.js", import.meta.url), "utf8");
const PROBE = readFileSync(new URL("../../scripts/nawstore-ai-probe.js", import.meta.url), "utf8");
const AI_URL = "https://api.locketcamera.com/generateFilteredImage";
const PHOTO = "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media";

function runClient(requestBody, store) {
  let posted = null, doneValue = null;
  const kv = store || {};
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify(requestBody) },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(opts, cb) { posted = opts; cb(null, { status: 200 }, "{}"); } },
    $done: (v) => { doneValue = v; },
    setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(CLIENT, sandbox);
  return { posted, doneValue, kv };
}

function runProbe(response, store) {
  let doneValue = null;
  const kv = store || {};
  const sandbox = {
    $response: response,
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $done: (v) => { doneValue = v; },
    console,
  };
  vm.createContext(sandbox);
  vm.runInContext(PROBE, sandbox);
  return { doneValue, kv };
}

test("capture ON: client passes the real request through and records only its shape", () => {
  const { posted, doneValue, kv } = runClient({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, { nawstore_probe: "1" });
  assert.equal(posted, null, "must NOT call the backend while capturing");
  assert.ok(doneValue && typeof doneValue === "object" && !doneValue.response && Object.keys(doneValue).length === 0, "must let the real Locket request through");
  const req = kv.nawstore_ai_probe_req || "";
  assert.ok(req.includes("imageUrl:string"), req);
  assert.ok(req.includes("filterId:string"), req);
  // The shape must never leak the actual value (the photo URL / preset id).
  assert.ok(!req.includes(PHOTO), "request VALUE must not be stored");
  assert.ok(!req.includes("stk_rose_flower"), "preset VALUE must not be stored");
});

test("capture OFF: client rewrites the filter request URL to the backend, no backend call", () => {
  const { posted, doneValue, kv } = runClient({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, {});
  assert.equal(posted, null, "the client rewrites the URL; it never calls the backend itself");
  assert.equal(doneValue.response, undefined, "no synthesized response");
  assert.ok(doneValue.url && doneValue.url.includes("/generateFilteredImage?k="), "request URL is rewritten to the backend");
  let diag = null; try { diag = JSON.parse(kv.LOCKET_AI_STATUS); } catch (e) {}
  assert.equal(diag.code, "redirect");
});

test("probe records response status + Content-Type + key shape, never values", () => {
  const body = JSON.stringify({ result: { url: "https://x/y.png", md5: "abc", width: 1024, meta: { ok: true } } });
  const { doneValue, kv } = runProbe(
    { status: 200, headers: { "Content-Type": "application/json; charset=utf-8" }, body },
    { nawstore_probe: "1" }
  );
  assert.ok(doneValue && typeof doneValue === "object" && Object.keys(doneValue).length === 0, "probe must pass the real response through unchanged");
  const rec = kv.nawstore_ai_probe || "";
  assert.ok(rec.startsWith("status=200"), rec);
  assert.ok(rec.includes("ct=application/json"), rec);
  assert.ok(rec.includes("result:{"), rec);
  assert.ok(rec.includes("url:string"), rec);
  assert.ok(rec.includes("width:number"), rec);
  assert.ok(rec.includes("meta:{ok:boolean}"), rec);
  assert.ok(!rec.includes("https://x/y.png"), "image URL VALUE must never be stored");
  assert.ok(!rec.includes("abc"), "md5 VALUE must never be stored");
});

test("probe safe-values: keeps status numbers + short codes, redacts URLs/tokens/blobs", () => {
  const body = JSON.stringify({ result: {
    status: 429,
    errors: ["rate_limited"],
    url: "https://cdn.example.com/out.png",
    token: "Bearer abc.def.ghi",
    blob: "A".repeat(60),
    ok: true,
    long: "x".repeat(140),
  } });
  const { kv } = runProbe(
    { status: 200, headers: { "Content-Type": "application/json" }, body },
    { nawstore_probe: "1" }
  );
  const vals = kv.nawstore_ai_probe_vals || "";
  assert.ok(vals.includes("result.status=429"), vals);          // numbers kept
  assert.ok(vals.includes("result.ok=true"), vals);             // booleans kept
  assert.ok(vals.includes('result.errors[0]="rate_limited"'), vals); // short code kept
  assert.ok(vals.includes("result.url=<url>"), vals);           // URL redacted
  assert.ok(!vals.includes("cdn.example.com"), "URL value must not leak");
  assert.ok(vals.includes("result.token=<redacted>"), vals);    // token redacted
  assert.ok(!vals.includes("abc.def.ghi"), "token value must not leak");
  assert.ok(/result\.blob=<blob:\d+>/.test(vals), vals);        // base64-ish redacted
  assert.ok(/result\.long=<str:140>/.test(vals), vals);         // long string redacted
});

test("probe does nothing while capture is OFF", () => {
  const { doneValue, kv } = runProbe(
    { status: 200, headers: { "Content-Type": "application/json" }, body: '{"result":{"url":"https://x/y.png"}}' },
    {}
  );
  assert.ok(doneValue && typeof doneValue === "object" && Object.keys(doneValue).length === 0, "passes through");
  assert.equal(kv.nawstore_ai_probe, undefined, "records nothing when capture off");
});
