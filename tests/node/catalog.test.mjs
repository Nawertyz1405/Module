// Integrity checks for the filter catalog and render presets.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const catalog = JSON.parse(readFileSync(root + "assets/filters/catalog.json", "utf8"));
const presets = JSON.parse(readFileSync(root + "assets/filters/render-presets.json", "utf8"));
const BASE = "https://raw.githubusercontent.com/nguyenngan1405/Locket-Gold/main/assets/filters/";

test("catalog has 83 filters (56 AI + 27 frames)", () => {
  assert.equal(catalog.filters.length, 83);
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

test("render presets version 1 with 27 entries, each asset present", () => {
  assert.equal(presets.version, 1);
  assert.equal(Object.keys(presets.presets).length, 27);
  for (const [id, p] of Object.entries(presets.presets)) {
    assert.ok(["frame", "photobooth"].includes(p.kind), id);
    const slots = p.slots.length;
    assert.ok((p.kind === "frame" && slots === 1) || (p.kind === "photobooth" && slots === 4), id);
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
