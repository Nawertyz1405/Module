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

function run(requestBody, { backendResponse } = {}) {
  let posted = null;
  let doneValue = null;
  const sandbox = {
    $request: { url: AI_URL, method: "POST", body: JSON.stringify(requestBody) },
    $persistentStore: { read: () => "", write: () => true },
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

test("Composition preset routes to /v1/images/compose", () => {
  const { posted } = run({ imageUrl: PHOTO, filterId: "photobooth_4cut" });
  assert.ok(posted.url.endsWith("/v1/images/compose"), posted.url);
  const body = JSON.parse(posted.body);
  assert.equal(body.presetId, "photobooth_4cut");
  assert.equal(body.imageUrl, PHOTO);
});

test("Composition alias is resolved", () => {
  const { posted } = run({ imageUrl: PHOTO, filterId: "pb_strawberry" });
  const body = JSON.parse(posted.body);
  assert.equal(body.presetId, "frame_berry_days");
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
    $persistentStore: { read: () => "", write: () => true },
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

test("Compositions do not send effectId", () => {
  const { posted } = run({ imageUrl: PHOTO, filterId: "photobooth_4cut" });
  assert.equal(JSON.parse(posted.body).effectId, undefined);
});
