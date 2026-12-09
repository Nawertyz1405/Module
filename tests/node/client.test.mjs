// Node test for scripts/nawstore-ai-client.js — verifies the Shadowrocket AI
// client parses Locket requests and calls the correct NawStore backend endpoint.
// Run: node --test tests/node/
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const SRC = readFileSync(new URL("../../scripts/nawstore-ai-client.js", import.meta.url), "utf8");
const BACKEND = "https://naw-locket-photobooth.onrender.com";
const AI_URL = "https://api.locketcamera.com/generateFilteredImage";
const PHOTO = "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media";

function run(requestBody, { backendResponse, store } = {}) {
  let posted = null;
  const kv = store || {};
  let doneValue = null;
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify(requestBody) },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: {
      post(opts, cb) {
        posted = opts;
        const resp = backendResponse || {
          status: 200,
          body: JSON.stringify({ outputUrl: BACKEND + "/images/" + "a".repeat(48) + ".png", expiresInSeconds: 900, sourceImageCount: 1, slotCount: 4 }),
        };
        cb(null, { status: resp.status }, resp.body);
      },
    },
    $done: (v) => { doneValue = v; },
    setTimeout: () => 0,
    clearTimeout: () => {},
    console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  return { posted, doneValue };
}

test("AI effect by filterId routes to /v1/images/edit with prompt+imageUrl", () => {
  const { posted } = run({ imageUrl: PHOTO, filterId: "stk_rose_flower" });
  assert.ok(posted, "backend was called");
  assert.ok(posted.url.endsWith("/v1/images/edit"), posted.url);
  const body = JSON.parse(posted.body);
  assert.equal(body.imageUrl, PHOTO);
  assert.ok(body.prompt && body.prompt.length > 10);
  assert.equal(posted.headers.Authorization.startsWith("Bearer "), true);
});

const PHOTOS = [1, 2, 3, 4].map((n) => PHOTO.replace("p.jpg", "p" + n + ".jpg"));
const composeOk = (n, slots) => ({ status: 200, body: JSON.stringify({ outputUrl: BACKEND + "/images/" + "b".repeat(48) + ".png", expiresInSeconds: 900, sourceImageCount: n, slotCount: slots }) });

test("Multi-shot Photobooth: shots 1..3 return progress cards, shot 4 composes all four", () => {
  const store = {};
  for (let k = 1; k <= 3; k++) {
    const { posted, doneValue } = run({ imageUrl: PHOTOS[k - 1], filterId: "photobooth_4cut" }, { store });
    assert.equal(posted, null, "no backend call before the last shot");
    const out = JSON.parse(doneValue.response.body).result.outputUrl;
    assert.ok(out.endsWith("/assets/booth/shot_" + k + "_of_4.jpg"), out);
  }
  const { posted, doneValue } = run({ imageUrl: PHOTOS[3], filterId: "photobooth_4cut" }, { store, backendResponse: composeOk(4, 4) });
  assert.ok(posted.url.endsWith("/v1/images/compose"), posted.url);
  const body = JSON.parse(posted.body);
  assert.equal(body.presetId, "photobooth_4cut");
  assert.deepEqual(body.imageUrls, PHOTOS);
  assert.equal(body.effectId, undefined);
  assert.ok(JSON.parse(doneValue.response.body).result.outputUrl.includes("/images/"));
  assert.equal(store.nawstore_pb_session, "", "session cleared after composing");
  // Locket retrying the final shot gets the finished frame back, not a new session.
  const again = run({ imageUrl: PHOTOS[3], filterId: "photobooth_4cut" }, { store });
  assert.equal(again.posted, null);
  assert.ok(JSON.parse(again.doneValue.response.body).result.outputUrl.includes("/images/"));
});

test("Multi-shot: the same photo sent twice counts once; another frame starts over", () => {
  const store = {};
  run({ imageUrl: PHOTOS[0], filterId: "photobooth_4cut" }, { store });
  const dup = run({ imageUrl: PHOTOS[0], filterId: "photobooth_4cut" }, { store });
  assert.ok(JSON.parse(dup.doneValue.response.body).result.outputUrl.endsWith("shot_1_of_4.jpg"));
  const other = run({ imageUrl: PHOTOS[1], filterId: "pb_strawberry" }, { store });
  assert.ok(JSON.parse(other.doneValue.response.body).result.outputUrl.endsWith("shot_1_of_4.jpg"));
  assert.equal(JSON.parse(store.nawstore_pb_session).p, "frame_berry_days", "alias resolved");
});

test("Multi-shot: an expired session (over 10 minutes) starts over", () => {
  const store = { nawstore_pb_session: JSON.stringify({ p: "photobooth_4cut", u: PHOTOS.slice(0, 3), t: Date.now() - 700000 }) };
  const { posted, doneValue } = run({ imageUrl: PHOTOS[3], filterId: "photobooth_4cut" }, { store });
  assert.equal(posted, null);
  assert.ok(JSON.parse(doneValue.response.body).result.outputUrl.endsWith("shot_1_of_4.jpg"));
});

test("Single-slot frame composes immediately", () => {
  const { posted } = run({ imageUrl: PHOTO, filterId: "frame_classic_pb" }, { backendResponse: composeOk(1, 1) });
  assert.ok(posted.url.endsWith("/v1/images/compose"), posted.url);
  assert.equal(JSON.parse(posted.body).imageUrl, PHOTO);
});

test("Successful backend response is rewritten to a native Locket result", () => {
  const { doneValue } = run({ imageUrl: PHOTO, filterId: "stk_minecraft" });
  assert.ok(doneValue && doneValue.response, "a response was produced");
  assert.equal(doneValue.response.status, 200);
  const payload = JSON.parse(doneValue.response.body);
  assert.ok(payload.result.outputUrl.includes("/images/"));
});

test("Unchanged output (echo of input) is NOT reported as success", () => {
  const echo = { status: 200, body: JSON.stringify({ outputUrl: PHOTO, expiresInSeconds: 900 }) };
  const { doneValue } = run({ imageUrl: PHOTO, filterId: "stk_minecraft" }, { backendResponse: echo });
  // Client passes through (empty $done) instead of claiming a fake AI image.
  assert.ok(doneValue && !doneValue.response && Object.keys(doneValue).length === 0);
});

test("Non-Locket URL is ignored (passes through)", () => {
  let done = "unset";
  const sandbox = {
    $request: { url: "https://example.com/other", method: "POST", body: "{}" },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post: () => { throw new Error("should not be called"); } },
    $done: (v) => { done = v; }, setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  assert.ok(done && !done.response && Object.keys(done).length === 0);
});

test("AI effect sends its canonical effectId (alias resolved)", () => {
  const { posted } = run({ imageUrl: PHOTO, filterId: "stk_watercolor_art" });
  assert.equal(JSON.parse(posted.body).effectId, "watercolor_art");
  const alias = run({ imageUrl: PHOTO, filterId: "stk_dio_disco" });
  assert.equal(JSON.parse(alias.posted.body).effectId, "disco_lights");
});

const CATALOG = JSON.parse(readFileSync(new URL("../../assets/filters/catalog.json", import.meta.url), "utf8"));
const promptOf = (id) => CATALOG.filters.find((f) => f.id === id).prompt;

test("catalog prompt text alone still yields the free-filter effectId (all 10 + NawStore)", () => {
  const expected = {
    stk_watercolor_art: "watercolor_art", stk_golden_hour: "golden_hour", stk_minecraft: "minecraft",
    stk_fortnite_llama: "fortnite_llama", disco_lights: "disco_lights", stk_ocean_underwater: "ocean_underwater",
    stk_fireworks: "fireworks", stk_dio_cutesy: "cutesy", stk_dio_sweat_hearts: "sweet_hearts",
    stk_dio_love_bug: "love_bug", nws_pencil_sketch: "nws_pencil_sketch",
  };
  for (const [id, effect] of Object.entries(expected)) {
    const body = JSON.parse(run({ imageUrl: PHOTO, prompt: promptOf(id) }).posted.body);
    assert.equal(body.effectId, effect, id);
  }
});

test("free-form prompt plus filterId carries the filter's effectId", () => {
  const { posted } = run({ imageUrl: PHOTO, prompt: "make it lovely", filterId: "stk_watercolor_art" });
  assert.equal(JSON.parse(posted.body).effectId, "watercolor_art");
});

test("unknown free-form prompt sends no effectId", () => {
  const { posted } = run({ imageUrl: PHOTO, prompt: "add a small red balloon" });
  assert.equal(JSON.parse(posted.body).effectId, undefined);
});

test("NawStore effects resolve by id and by catalog prompt", () => {
  for (const id of ["nws_film_vintage", "nws_ao_dai"]) {
    assert.equal(JSON.parse(run({ imageUrl: PHOTO, filterId: id }).posted.body).effectId, id);
    assert.equal(JSON.parse(run({ imageUrl: PHOTO, prompt: promptOf(id) }).posted.body).effectId, id);
  }
});

test("two photos route to a 2-slot Photobooth", () => {
  const urls = [PHOTO, PHOTO.replace("p.jpg", "q.jpg")];
  const { posted } = run({ imageUrls: urls, filterId: "nws_pb2_couple" });
  const body = JSON.parse(posted.body);
  assert.ok(posted.url.endsWith("/v1/images/compose"));
  assert.equal(body.presetId, "nws_pb2_couple");
  assert.deepEqual(body.imageUrls, urls);
});

test("Three photos are sent in order to a 3-slot Photobooth", () => {
  const urls = [1, 2, 3].map((i) => PHOTO.replace("p.jpg", "p" + i + ".jpg"));
  const { posted } = run({ imageUrls: urls, filterId: "nws_pb3_film" }, {
    backendResponse: { status: 200, body: JSON.stringify({ outputUrl: BACKEND + "/images/" + "c".repeat(48) + ".png", expiresInSeconds: 900, sourceImageCount: 3, slotCount: 3 }) },
  });
  const body = JSON.parse(posted.body);
  assert.equal(body.presetId, "nws_pb3_film");
  assert.deepEqual(body.imageUrls, urls);
});

test("Identical repeat request reuses the result instead of spending AI quota again", () => {
  const store = {};
  const first = run({ imageUrl: PHOTO, filterId: "stk_minecraft" }, { store });
  assert.ok(first.posted, "first request calls the backend");
  const second = run({ imageUrl: PHOTO, filterId: "stk_minecraft" }, { store });
  assert.equal(second.posted, null, "duplicate must not call the backend");
  assert.equal(second.doneValue.response.status, 200);
  const third = run({ imageUrl: PHOTO, filterId: "stk_rose_flower" }, { store });
  assert.ok(third.posted, "a different effect is a new request");
});
