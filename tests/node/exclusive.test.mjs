// "Ngoại lệ" frame: only @nawertyz and @hiimi may use it (soft, on-device lock).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";

const root = new URL("../../", import.meta.url).pathname;
const read = (p) => readFileSync(root + p, "utf8");
const catalog = JSON.parse(read("assets/filters/catalog.json"));
const ID = "nws_c_vip_ngoaile";

function config(username) {
  let out = null;
  const env = {
    $request: { url: "https://firebaseremoteconfig.googleapis.com/v1/projects/locket-4252a/namespaces/firebase:fetch", headers: {} },
    $response: { body: JSON.stringify({ entries: {}, state: "UPDATE" }) },
    $httpClient: { get() {} },
    $persistentStore: { read(k) { return k === "nawstore_username" ? username : null; }, write() {} },
    $notification: { post() {} },
    $done: (o) => { out = o; },
  };
  new Function(...Object.keys(env), read("scripts/nawstore-config.js"))(...Object.values(env));
  const cfg = JSON.parse(JSON.parse(out.body).entries.camera_filter_config);
  return cfg.remote_filters.find((f) => f.id === ID);
}

test("catalog: 'BST Ngoại lệ' holds the six exclusive frames, all locked for others", () => {
  const g = catalog.groups.find((x) => x.id === "group_ngoai_le");
  assert.ok(g);
  const ids = g.filter_ids || g.filterIds;
  assert.equal(ids.length, 6);
  assert.ok(ids.every((x) => x.startsWith("nws_c_vip_")));
  const cfg = read("scripts/nawstore-config.js");
  for (const x of ids) assert.ok(cfg.includes(`"${x}": "`), x + " has a padlock tile");
  assert.equal(catalog.filters.find((f) => f.id === ID).name, "Ngoại lệ");
});

for (const name of ["nawertyz", "hiimi", "HiiMi"]) {
  test(`config: @${name} sees the real frame`, () => {
    const f = config(name);
    assert.equal(f.name, "Ngoại lệ");
    assert.equal(f.iconUrl, catalog.filters.find((x) => x.id === ID).iconUrl);
  });
}

for (const name of [null, "", "someone", "nawertyz2"]) {
  test(`config: '${name}' gets the blurred padlock tile`, () => {
    const f = config(name);
    assert.equal(f.name, "🔒 Ngoại lệ");
    const real = catalog.filters.find((x) => x.id === ID);
    assert.notEqual(f.iconUrl, real.iconUrl);
    for (const k of ["iconUrl", "imageUrl", "overlayImageUrl"]) if (k in f) assert.equal(f[k], f.iconUrl, k);
    assert.equal(f.icon.url, f.iconUrl);
    assert.ok(existsSync(root + "assets/filters/" + f.iconUrl.split("/").pop()));
  });
}

function client(username) {
  const kv = { nawstore_username: username };
  let posted = null, done = null;
  const env = {
    $request: { url: "https://api.locketcamera.com/generateFilteredImage", method: "POST",
      body: JSON.stringify({ imageUrl: "https://firebasestorage.googleapis.com/v0/b/x/o/p.jpg?alt=media", filterId: ID }) },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $httpClient: { post(o, cb) { posted = o; cb(null, { status: 200 }, JSON.stringify({ outputUrl: "https://naw-locket-photobooth.onrender.com/images/" + "c".repeat(48) + ".png", expiresInSeconds: 900, sourceImageCount: 1, slotCount: 1 })); } },
    $done: (v) => { done = v; },
    setTimeout: () => 0, clearTimeout: () => {}, console,
  };
  new Function(...Object.keys(env), read("scripts/nawstore-ai-client.js"))(...Object.values(env));
  return { posted, out: JSON.parse(done.response.body).result.outputUrl };
}

test("client: allowed account composes on the backend", () => {
  const { posted } = client("hiimi");
  assert.ok(posted && JSON.parse(posted.body).presetId === ID);
});

test("client: other accounts get the locked card, backend never called", () => {
  const { posted, out } = client("someone");
  assert.equal(posted, null);
  assert.ok(out.endsWith("/assets/booth/locked.jpg"), out);
  assert.ok(existsSync(root + "assets/booth/locked.jpg"));
});

function jwt(claims) {
  const b = (o) => Buffer.from(JSON.stringify(o)).toString("base64url");
  return b({ alg: "RS256" }) + "." + b(claims) + ".sig";
}

function user(body, { uid = "U1", reqBody = null, kv = {} } = {}) {
  let done = null;
  const env = {
    $request: { url: "https://api.locketcamera.com/fetchUserV2", headers: { Authorization: "Bearer " + jwt({ user_id: uid }) }, body: reqBody ? JSON.stringify(reqBody) : "" },
    $response: { body: JSON.stringify(body) },
    $persistentStore: { read: (k) => kv[k] || "", write: (v, k) => { kv[k] = v; return true; } },
    $done: (v) => { done = v; },
  };
  new Function(...Object.keys(env), read("scripts/nawstore-user.js"))(...Object.values(env));
  assert.deepEqual(done, {}, "response passes through unchanged");
  return kv;
}

test("user script: stores only the signed-in account's username, lowercased", () => {
  const kv = user({ result: { data: [{ uid: "F9", username: "friend" }, { uid: "U1", username: "NawErtyz" }] } });
  assert.equal(kv.nawstore_username, "nawertyz");
  assert.equal(kv.nawstore_user_diag, "/fetchUserV2:ok:ask=none:n=2:k=uid");
  assert.ok(!JSON.stringify(kv).includes("Bearer") && !JSON.stringify(kv).includes("eyJ"));
});

test("user script: a friend's profile is ignored", () => {
  const kv = user({ result: { data: { uid: "F9", username: "friend" } } });
  assert.equal(kv.nawstore_username, undefined);
  assert.equal(kv.nawstore_user_diag, "/fetchUserV2:no_match:ask=none:n=1:k=uid");
});

test("user script: profile without uid counts only when the request asked for my uid", () => {
  assert.equal(user({ result: { username: "hiimi" } }, { reqBody: { data: { user_uid: "U1" } } }).nawstore_username, "hiimi");
  assert.equal(user({ result: { username: "x_friend" } }, { reqBody: { data: { user_uid: "F9" } } }).nawstore_username, undefined);
});

test("user script: my own profile under another id key is still recognised", () => {
  const kv = user({ result: { data: { profile_uid: "x", username: "NawErtyz" } } }, { reqBody: { data: { user_uid: "U1" } } });
  assert.equal(kv.nawstore_username, "nawertyz");
  assert.equal(user({ result: { data: { localId: "U1", username: "hiimi" } } }).nawstore_username, "hiimi");
});

test("user script: a friend lookup never stores a username, even a single one", () => {
  const kv = user({ result: { data: { username: "friend" } } }, { reqBody: { data: { user_uid: "F9" } } });
  assert.equal(kv.nawstore_username, undefined);
  assert.equal(kv.nawstore_user_diag, "/fetchUserV2:no_match:ask=other:n=1:k=none");
  assert.ok(!kv.nawstore_user_diag.includes("friend"));
});

test("account change clears the old photos and refuses a mismatched profile", () => {
  const kv = user({ uid: "U1", username: " @NAWertyz " });
  assert.equal(kv.nawstore_username, "nawertyz");
  kv.nawstore_pb_session = "previous photos";
  kv.nawstore_ai_last = "previous result";
  user({ uid: "F9", username: "hiimi" }, { uid: "U2", reqBody: { uid: "U2" }, kv });
  assert.equal(kv.nawstore_username, "");
  assert.equal(kv.nawstore_pb_session, "");
  assert.equal(kv.nawstore_ai_last, "");
  user({ uid: "U2", username: "@HIIMI" }, { uid: "U2", kv });
  assert.equal(kv.nawstore_username, "hiimi");
});
