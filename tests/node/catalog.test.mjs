// Integrity checks for the filter catalog and render presets.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const catalog = JSON.parse(readFileSync(root + "assets/filters/catalog.json", "utf8"));
const presets = JSON.parse(readFileSync(root + "assets/filters/render-presets.json", "utf8"));
const BASE = "https://raw.githubusercontent.com/nguyenngan1405/Locket-Gold/main/assets/filters/";

const statusPath = root + "tools/filter_status.json";
const status = existsSync(statusPath) ? JSON.parse(readFileSync(statusPath, "utf8")) : {};
const libSrc = readFileSync(root + "tools/filter_library.py", "utf8");
const libraryIds = [...libSrc.matchAll(/\("(nws_(?:cam|st|pet|sc|art|look|boi|giai)_[a-z0-9_]+)"/g)].map((m) => m[1]);
const customFrames = Object.keys(presets.presets).filter((k) => k.startsWith("cf_")).length;
const quickStickers = Object.keys(presets.presets).filter((k) => k.startsWith("nws_sk_")).length;
const collections = Object.keys(presets.presets).filter((k) => k.startsWith("nws_c_")).length;
const passed = libraryIds.filter((id) => status[id] && status[id].status === "PASS");

test("catalog = 284 base entries + only the live-PASS library effects", () => {
  assert.equal(libraryIds.length, 112);
  assert.equal(catalog.filters.length, 284 + customFrames + quickStickers + collections + passed.length);
  const ids = catalog.filters.map((f) => f.id);
  for (const id of libraryIds) assert.equal(ids.includes(id), passed.includes(id), id);
  for (const hidden of ["stk_shrek_ogre", "stk_superhero_cape"]) {
    assert.ok(!ids.includes(hidden), hidden);
    assert.ok(!JSON.stringify(catalog.groups).includes(hidden), hidden);
    assert.ok(!catalog.pickerIds.includes(hidden), hidden);
  }
  const original = catalog.filters.filter((f) => f.id.startsWith("nws_") && !f.ptbFrameId && !libraryIds.includes(f.id));
  assert.equal(original.length, 11);
  // Locket shows a filter only in the first group listing it: every filter is in exactly one group.
  const listed = catalog.groups.flatMap((g) => g.filterIds);
  assert.equal(new Set(listed).size, listed.length);
  for (const g of catalog.groups) assert.deepEqual(g.filterIds, g.filter_ids, g.id);
  for (const f of original) assert.ok(listed.includes(f.id), f.id);
  assert.equal(catalog.groups[0].id, "group_studio_ai");
  assert.ok(!ids.some((id) => id === "stk_minecraft" && catalog.filters.find((f) => f.id === id).name.includes("Minecraft")));
});

test("config.js embeds exactly the catalog arrays", () => {
  const cfg = readFileSync(root + "scripts/nawstore-config.js", "utf8");
  const arr = (name) => {
    const i = cfg.indexOf(`var ${name} = [`) + `var ${name} = `.length;
    return JSON.parse(cfg.slice(i, cfg.indexOf("\n];", i) + 2));
  };
  assert.deepEqual(arr("locketAIGroups"), catalog.groups);
  assert.deepEqual(arr("locketAIPickerIds"), catalog.pickerIds);
});

test("every catalog asset URL points to the NawStore repo and exists on disk", () => {
  for (const f of catalog.filters) {
    const url = f.iconUrl || f.imageUrl;
    assert.ok(url.startsWith(BASE), `bad base: ${url}`);
    const fn = url.slice(BASE.length);
    assert.ok(existsSync(root + "assets/filters/" + fn), `missing asset ${fn}`);
  }
});

test("no leftover reference repo URLs anywhere in catalog", () => {
  assert.ok(!JSON.stringify(catalog).includes("nghhoag05-art"));
});

test("render presets version 1 with 219 entries, each asset present", () => {
  assert.equal(presets.version, 1);
  assert.equal(Object.keys(presets.presets).length, 219 + customFrames + quickStickers + collections);
  for (const [id, p] of Object.entries(presets.presets)) {
    assert.ok(["frame", "photobooth"].includes(p.kind), id);
    const slots = p.slots.length;
    assert.ok((p.kind === "frame" && slots === 1) || (p.kind === "photobooth" && (slots >= 2 && slots <= 4)), id);
    const fn = p.asset.split("/").pop();
    assert.ok(existsSync(root + "assets/filters/" + fn), `missing frame ${fn}`);
  }
});

test("module file references only NawStore repo + backend", () => {
  const mod = readFileSync(root + "module/nawstore-locket.module", "utf8");
  assert.ok(!mod.includes("nghhoag05-art"));
  assert.ok(!mod.includes("anhtu4nn"));
  assert.ok(mod.includes("nguyenngan1405/Locket-Gold"));
  assert.ok(mod.includes("naw-locket-photobooth.onrender.com"));
});

test("Remote Config output stays small enough for Locket (filter list sent once)", () => {
  const src = readFileSync(root + "scripts/nawstore-config.js", "utf8");
  let out = null;
  const env = {
    $request: { url: "https://firebaseremoteconfig.googleapis.com/v1/projects/locket-4252a/namespaces/firebase:fetch", headers: {} },
    $response: { body: JSON.stringify({ entries: {}, state: "UPDATE" }) },
    $httpClient: { get() {} },
    $persistentStore: { read(k) { return k === "nawstore_username" ? "nawertyz" : null; }, write() {} },
    $done: (o) => { out = o; },
  };
  new Function(...Object.keys(env), src)(...Object.values(env));
  // 2.3 MB lost the filter button on iPhone, 1.75 MB still worked (docs/STATUS.md): keep a margin below that
  assert.ok(out && out.body.length < 1500000, `output ${out && out.body.length} bytes`);
  const cfg = JSON.parse(JSON.parse(out.body).entries.camera_filter_config);
  assert.deepEqual(cfg.remote_filters, catalog.filters);
  assert.ok(src.length < 400000, `script ${src.length} bytes`);
  assert.ok(!("remoteFilters" in cfg) && !("filters" in cfg));
});

test("Remote Config answer is never cached, so Locket re-applies it every launch", () => {
  const src = readFileSync(root + "scripts/nawstore-config.js", "utf8");
  const run = () => {
    let out = null;
    const env = {
      $request: { url: "https://firebaseremoteconfig.googleapis.com/v1/projects/locket-4252a/namespaces/firebase:fetch", headers: {} },
      $response: { headers: { ETag: 'W/"abc"', "Cache-Control": "max-age=300" }, body: JSON.stringify({ entries: {}, state: "NO_CHANGE", etag: "old" }) },
      $httpClient: { get() {} }, $notification: { post() {} },
      $persistentStore: { read: (k) => (k === "nawstore_username" ? "nawertyz" : null), write() {} },
      $done: (o) => { out = o; },
    };
    new Function(...Object.keys(env), src)(...Object.values(env));
    return out;
  };
  const a = run(), b = run();
  const ba = JSON.parse(a.body), bb = JSON.parse(b.body);
  assert.equal(ba.state, "UPDATE");                       // even when the server said NO_CHANGE
  assert.ok(/^nawstore-/.test(ba.etag) && ba.etag !== bb.etag, "a fresh etag each time");
  const cc = (a.headers["Cache-Control"] || "").toLowerCase();
  assert.ok(cc.includes("no-store"), "no-store on the config response");
  assert.ok(!("ETag" in a.headers) && !("etag" in a.headers), "the upstream validator is dropped");
});

test("quick stickers: single-slot full-canvas overlays in their own group", () => {
  for (const [id, p] of Object.entries(presets.presets).filter(([k]) => k.startsWith("nws_sk_"))) {
    assert.equal(p.kind, "frame", id);
    assert.deepEqual(p.slots, [[0, 0, 1080, 1080]], id);
  }
  const g = catalog.groups.find((x) => x.id === "group_quick_stickers");
  if (quickStickers === 0) assert.equal(g, undefined);
  else assert.equal((g.filter_ids || g.filterIds).length, quickStickers);
});

test("Locket Gold by Naw collections: 8 groups + Ngoại lệ, 105 frames, each only in its own group", () => {
  assert.equal(collections, 105);
  const want = { group_ngoai_le: 6, group_bst_noel: 13, group_bst_tet: 16, group_le_lat: 23, group_hai_huoc: 9, group_banh_beo: 12, group_aesthetic: 7, group_vintage: 9, group_doc_to_len: 10 };
  for (const [gid, n] of Object.entries(want)) {
    const g = catalog.groups.find((x) => x.id === gid);
    assert.ok(g, gid);
    // the owner may add her own custom_frames (cf_*) to these groups; count the collection's own frames
    const ids = (g.filter_ids || g.filterIds).filter((id) => !id.startsWith("cf_"));
    assert.equal(ids.length, n, gid);
    for (const id of ids) assert.ok(id.startsWith("nws_c_"), id);
  }
});
