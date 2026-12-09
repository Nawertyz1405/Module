import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
const src = readFileSync(new URL("../../scripts/nawstore-config.js", import.meta.url), "utf8");
function run(entries) {
  let out;
  vm.runInNewContext(src, {
    $request: { url: "https://firebaseremoteconfig.googleapis.com/v1/projects/locket-4252a/namespaces/firebase:fetch", headers: {} },
    $response: { body: JSON.stringify({ entries, state: "UPDATE" }) },
    $httpClient: { get() {} },
    $persistentStore: { read() { return null; }, write() {} },
    $done(o) { out = o; }
  });
  assert.ok(out?.body);
  return JSON.parse(out.body).entries;
}
test("video defaults preserve unknown native camera options and upload routing", () => {
  const e = run({ camera: JSON.stringify({ native_audio_option: "sentinel" }), camera_roll: JSON.stringify({ native_export_option: "sentinel" }), storage_bucket_video: "server-bucket", upload_main: "server-upload", cdn_domain_replacements_video: "server-cdn" });
  assert.equal(JSON.parse(e.camera).native_audio_option, "sentinel");
  assert.equal(JSON.parse(e.camera_roll).native_export_option, "sentinel");
  assert.equal(e.video_sound_enabled, "true");
  assert.equal(e.video_quality_mbps, "0.6");
  assert.equal(JSON.parse(e.camera).quality_mbps, 0.6);
  assert.equal(JSON.parse(e.camera_roll).quality_mbps, 0.6);
  assert.equal(e.audio_session_deactivation_enabled, "true");
  assert.equal(e.storage_bucket_video, "server-bucket");
  assert.equal(e.upload_main, "server-upload");
  assert.equal(e.cdn_domain_replacements_video, "server-cdn");
});
test("server-supplied audio session is preserved and video bitrate is capped", () => {
  const e = run({ video_quality_mbps: "1.2", audio_session_deactivation_enabled: "false" });
  assert.equal(e.video_quality_mbps, "0.6");
  assert.equal(run({ video_quality_mbps: "0.4" }).video_quality_mbps, "0.4");
  assert.equal(e.audio_session_deactivation_enabled, "false");
});
