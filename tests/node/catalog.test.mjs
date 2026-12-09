// Integrity checks for the filter catalog and render presets.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const catalog = JSON.parse(readFileSync(root + "assets/filters/catalog.json", "utf8"));
const presets = JSON.parse(readFileSync(root + "assets/filters/render-presets.json", "utf8"));
const BASE = "https://raw.githubusercontent.com/nguyenngan1405/Locket-Gold/main/assets/filters/";

test("catalog has 110 filters (54 AI + 27 frames + 11 NawStore effects + 18 NawStore frames)", () => {
  assert.equal(catalog.filters.length, 110);
  const ids = catalog.filters.map((f) => f.id);
  for (const hidden of ["stk_shrek_ogre", "stk_superhero_cape"]) {
    assert.ok(!ids.includes(hidden), hidden);
    assert.ok(!JSON.stringify(catalog.groups).includes(hidden), hidden);
    assert.ok(!catalog.pickerIds.includes(hidden), hidden);
  }
  const nws = catalog.filters.filter((f) => f.id.startsWith("nws_") && !f.ptbFrameId);
  assert.equal(nws.length, 11);
  assert.equal(catalog.groups[0].id, "group_nawstore");
  assert.deepEqual(catalog.groups[0].filterIds, nws.map((f) => f.id));
});

test("config.js embeds exactly the catalog arrays", () => {
  const cfg = readFileSync(root + "scripts/nawstore-config.js", "utf8");
  const arr = (name) => {
    const i = cfg.indexOf(`var ${name} = [`) + `var ${name} = `.length;
    return JSON.parse(cfg.slice(i, cfg.indexOf("\n];", i) + 2));
  };
  assert.deepEqual(arr("locketAIFilters"), catalog.filters);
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

test("render presets version 1 with 45 entries, each asset present", () => {
  assert.equal(presets.version, 1);
  assert.equal(Object.keys(presets.presets).length, 45);
  for (const [id, p] of Object.entries(presets.presets)) {
    assert.ok(["frame", "photobooth"].includes(p.kind), id);
    const slots = p.slots.length;
    assert.ok((p.kind === "frame" && slots === 1) || (p.kind === "photobooth" && (slots === 2 || slots === 4)), id);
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
