// Node test for scripts/nawstore-ai-client.js — Plan B (apply-on-send).
// At filter selection the client no longer calls the backend: it RECORDS the chosen
// effect in nawstore_pending and answers with the user's own photo URL (a native
// Locket result) so the app shows a preview without the "cannot apply filter" error.
// The actual filtering happens later in nawstore-upload.js, covered by upload.test.mjs.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-ai-client.js", import.meta.url), "utf8");
const AI_URL = "https://api.locketcamera.com/generateFilteredImage";
const PHOTO = "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media";

function run(requestBody, { store } = {}) {
  let posted = null;
  const kv = store || {};
  let doneValue = null;
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify(requestBody) },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(opts) { posted = opts; throw new Error("Plan B must not call the backend at selection time"); } },
    $done: (v) => { doneValue = v; },
    setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  return { posted, doneValue, kv };
}

// Parse the selection outcome: the pending record and the preview result returned to Locket.
function sel(requestBody, store) {
  const { posted, doneValue, kv } = run(requestBody, { store });
  const pending = kv.nawstore_pending ? JSON.parse(kv.nawstore_pending) : null;
  const result = doneValue && doneValue.response ? JSON.parse(doneValue.response.body).result : null;
  return { posted, pending, result, doneValue, kv };
}

test("selection records an edit pending (prompt + effectId), no backend call, preview = input photo", () => {
  const { posted, pending, result } = sel({ imageUrl: PHOTO, filterId: "stk_rose_flower" });
  assert.equal(posted, null, "the backend must NOT be called at selection time");
  assert.ok(pending, "a pending selection was recorded");
  assert.equal(pending.k, "edit");
  assert.equal(pending.e, "rose_flower");
  assert.ok(pending.p && pending.p.length > 10, "the AI prompt is recorded");
  assert.ok(pending.ts > 0);
  assert.equal(result.url, PHOTO, "preview is the user's own photo");
});

test("preview answer matches Locket's envelope: status 200, empty errors, url variants", () => {
  const { result } = sel({ imageUrl: PHOTO, filterId: "stk_minecraft" });
  assert.equal(result.status, 200);
  assert.deepEqual(result.errors, []);
  for (const f of ["url", "imageUrl", "image_url", "outputUrl", "mediaUrl"]) {
    assert.equal(result[f], PHOTO, f);
  }
});

test("effectId alias is resolved into the pending record", () => {
  assert.equal(sel({ imageUrl: PHOTO, filterId: "stk_watercolor_art" }).pending.e, "watercolor_art");
  assert.equal(sel({ imageUrl: PHOTO, filterId: "stk_dio_disco" }).pending.e, "disco_lights");
});

test("NawStore effects resolve by id and by catalog prompt", () => {
  for (const id of ["nws_film_vintage", "nws_ao_dai"]) {
    assert.equal(sel({ imageUrl: PHOTO, filterId: id }).pending.e, id);
  }
});

test("free-form prompt plus filterId records the filter's effectId", () => {
  const { pending } = sel({ imageUrl: PHOTO, prompt: "make it lovely", filterId: "stk_watercolor_art" });
  assert.equal(pending.e, "watercolor_art");
});

test("unknown free-form prompt records the prompt and no effectId", () => {
  const { pending } = sel({ imageUrl: PHOTO, prompt: "add a small red balloon" });
  assert.equal(pending.e, "");
  assert.equal(pending.p, "add a small red balloon");
  assert.equal(pending.k, "edit");
});

test("catalog prompt text alone still resolves the free-filter effectId", () => {
  const CATALOG = JSON.parse(readFileSync(new URL("../../assets/filters/catalog.json", import.meta.url), "utf8"));
  const promptOf = (id) => CATALOG.filters.find((f) => f.id === id).prompt;
  const expected = {
    stk_watercolor_art: "watercolor_art", stk_golden_hour: "golden_hour", stk_minecraft: "minecraft",
    stk_fortnite_llama: "fortnite_llama", disco_lights: "disco_lights", stk_ocean_underwater: "ocean_underwater",
    nws_pencil_sketch: "nws_pencil_sketch",
  };
  for (const [id, effect] of Object.entries(expected)) {
    assert.equal(sel({ imageUrl: PHOTO, prompt: promptOf(id) }).pending.e, effect, id);
  }
});

test("a Photobooth frame records a compose pending (deferred) and previews the first photo", () => {
  const urls = [PHOTO, PHOTO.replace("p.jpg", "q.jpg")];
  const { posted, pending, result } = sel({ imageUrls: urls, filterId: "nws_pb2_couple" });
  assert.equal(posted, null);
  assert.equal(pending.k, "compose");
  assert.equal(pending.preset, "nws_pb2_couple");
  assert.equal(pending.e, "");
  assert.equal(result.url, urls[0]);
});

test("Non-Locket URL is ignored (passes through untouched)", () => {
  let done = "unset";
  const kv = {};
  const sandbox = {
    $request: { url: "https://example.com/other", method: "POST", body: "{}" },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post: () => { throw new Error("should not be called"); } },
    $done: (v) => { done = v; }, setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.ok(done && !done.response && Object.keys(done).length === 0);
  assert.equal(kv.nawstore_pending, undefined, "no pending recorded for a non-Locket URL");
});

test("capture (probe) mode still passes the request through and records nothing pending", () => {
  const { posted, doneValue, kv } = run({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, { store: { nawstore_probe: "1" } });
  assert.equal(posted, null);
  assert.ok(doneValue && !doneValue.response && Object.keys(doneValue).length === 0, "passthrough");
  assert.equal(kv.nawstore_pending, undefined, "probe mode records no pending selection");
});
