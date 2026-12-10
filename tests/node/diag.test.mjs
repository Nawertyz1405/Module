// "Chẩn đoán bộ lọc": records only the shape of Locket's own filter request/response.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const read = (p) => readFileSync(root + p, "utf8");

function run(script, { request, response }, kv = {}) {
  let done = null;
  const env = {
    $request: request,
    $persistentStore: { read: (k) => kv[k] || null, write: (v, k) => { kv[k] = v; return true; } },
    $done: (v) => { done = v; },
  };
  if (response) env.$response = response;
  new Function(...Object.keys(env), read(script))(...Object.values(env));
  return { kv, done };
}

const URL_ = "https://api.locketcamera.com/generateFilteredImage";
const secretImage = "https://firebasestorage.googleapis.com/v0/b/locket-img/o/users%2FUID123%2Fphoto.jpg?alt=media&token=SECRET-TOKEN";

test("request side: passes through unchanged and stores only the shape", () => {
  const body = JSON.stringify({ data: { image_url: secretImage, filter_id: "disco_lights", prompt: "Show the person", count: 1 } });
  const { kv, done } = run("scripts/nawstore-diag.js", {
    request: { url: URL_, method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer eyJ.SECRET.sig" }, body },
  });
  assert.deepEqual(done, {});
  const rec = JSON.parse(kv.nawstore_diag_request);
  assert.equal(rec.side, "request");
  assert.equal(rec.host, "api.locketcamera.com");
  assert.equal(rec.shape.json.data.image_url, "url(firebasestorage.googleapis.com)");
  assert.equal(rec.shape.json.data.filter_id, "str(12)");
  assert.equal(rec.shape.json.data.count, "num");
  const all = JSON.stringify(kv);
  for (const leak of ["UID123", "SECRET", "token", "eyJ", "disco_lights", "Show the person"]) assert.ok(!all.includes(leak), leak);
});

test("response side: status, content type and nested result shape, body untouched", () => {
  const body = JSON.stringify({ result: { status: "success", output_url: secretImage, width: 1080, extra: [{ url: secretImage }] } });
  const { kv, done } = run("scripts/nawstore-diag.js", {
    request: { url: URL_, headers: {} },
    response: { status: 200, headers: { "content-type": "application/json; charset=utf-8" }, body },
  });
  assert.deepEqual(done, {}, "response is not modified");
  const rec = JSON.parse(kv.nawstore_diag_response);
  assert.equal(rec.status, 200);
  assert.equal(rec.contentType, "application/json; charset=utf-8");
  assert.equal(rec.shape.json.result.status, "str:success");
  assert.equal(rec.shape.json.result.output_url, "url(firebasestorage.googleapis.com)");
  assert.deepEqual(rec.shape.json.result.extra, ["array(1)", { url: "url(firebasestorage.googleapis.com)" }]);
  assert.ok(!JSON.stringify(kv).includes("SECRET") && !JSON.stringify(kv).includes("UID123"));
});

test("response side: error answers and base64 images are summarised", () => {
  const big = "A".repeat(5000);
  let { kv } = run("scripts/nawstore-diag.js", {
    request: { url: URL_, headers: {} },
    response: { status: 403, headers: {}, body: JSON.stringify({ error: { status: "PERMISSION_DENIED", message: "Requires Locket Gold" } }) },
  });
  let rec = JSON.parse(kv.nawstore_diag_response);
  assert.equal(rec.status, 403);
  assert.deepEqual(rec.shape.json.error, { status: "str:PERMISSION_DENIED", message: "str:Requires Locket Gold" });
  ({ kv } = run("scripts/nawstore-diag.js", {
    request: { url: URL_, headers: {} },
    response: { status: 200, headers: {}, body: JSON.stringify({ result: { image: big, uri: "data:image/jpeg;base64," + big } }) },
  }));
  rec = JSON.parse(kv.nawstore_diag_response);
  assert.equal(rec.shape.json.result.image, "base64?(5000)");
  assert.equal(rec.shape.json.result.uri, "data-uri(image/jpeg,5023)");
});

test("status page shows both diagnostics, escaped", () => {
  const kv = {
    nawstore_diag_request: JSON.stringify({ side: "request", shape: { json: { data: { x: "<b>" } } } }),
    nawstore_diag_response: JSON.stringify({ side: "response", status: 200 }),
  };
  const { done } = run("scripts/nawstore-status.js", { request: { url: "http://nawstore-locket.invalid/", headers: {} } }, kv);
  const html = done.response.body;
  assert.ok(html.includes("Chẩn đoán: yêu cầu Locket gửi đi") && html.includes("Chẩn đoán: câu trả lời Locket nhận"));
  assert.ok(html.includes("&lt;b&gt;") && !html.includes('"<b>"'));
});

test("diagnostic module only observes generateFilteredImage and changes nothing else", () => {
  const mod = read("module/nawstore-diag.module");
  const rules = mod.split("\n").filter((l) => /^[a-z_]+ = type=/.test(l));
  assert.equal(rules.length, 2);
  assert.ok(rules.every((r) => r.includes("generateFilteredImage") && r.includes("scripts/nawstore-diag.js")));
  assert.ok(!/\[(Rule|Header Rewrite|URL Rewrite|Map Local)\]/.test(mod));
  assert.ok(!mod.includes("nawstore-ai-client"));
});
