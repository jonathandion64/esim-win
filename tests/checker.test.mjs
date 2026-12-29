// Tests for the built phone checker (assets/checker.<hash>.js): matching, the
// exact model-name index, and "Check this phone" (browser model hints).
// Run: node --test --test-concurrency=2 tests/checker.test.mjs
// check.py runs it against the build it checks (ESIMWIN_DIR=<build dir>).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const dir = process.env.ESIMWIN_DIR || root;
const asset = readdirSync(path.join(dir, "assets")).find((f) => /^checker\.[0-9a-f]{10}\.js$/.test(f));
const src = readFileSync(path.join(dir, "assets", asset), "utf8");
const mod = { exports: {} };
new Function("module", src)(mod);
const C = mod.exports;
const codes = JSON.parse(readFileSync(path.join(root, "data", "model-codes.json"), "utf8")).samsung;

const lineOf = (q) => {
  const m = C.match(q);
  return m.line ? m.line.line : null;
};

test("every Samsung model number on our list resolves to a phone line", () => {
  assert.ok(codes.length > 50, "expected the Samsung model-number list");
  for (const c of codes) {
    const r = C.readModel(`SM-${c.stem}B`);
    assert.equal(r.kind, "match", c.stem);
    assert.equal(r.name, c.name);
    assert.ok(lineOf(r.name), `${c.stem} ${c.name} has no line`);
  }
});

test("Samsung model numbers give the right line", () => {
  const cases = {
    "SM-A546B": "Galaxy A54 / A55 / A56",
    "SM-A546U": "Galaxy A54 / A55 / A56",
    "SM-S711B": "Galaxy S23 series",
    "SM-S921B": "Galaxy S24 series",
    "SM-S926B": "Galaxy S24 series",
    "SM-S937B": "Galaxy S25 series / S25 Edge",
    "SM-G990B": "Galaxy S20 FE / S21 FE",
    "SM-G781B": "Galaxy S20 FE / S21 FE",
    "SM-N986B": "Galaxy S20 series / Note20",
    "SM-F946B": "Galaxy Z Flip / Z Fold (any)",
    "SM-G973F": "Galaxy S10 or older",
    "SM-A155F": "Other Galaxy A / M series",
    "SM-M346B2": "Other Galaxy A / M series",
  };
  for (const [code, line] of Object.entries(cases)) {
    const r = C.readModel(code);
    assert.equal(r.kind, "match", code);
    assert.equal(lineOf(r.name), line, code);
  }
  assert.equal(C.readModel("SAMSUNG SM-S918B").name, C.readModel("SM-S918B").name);
  const unknown = C.readModel("SM-X999B");
  assert.equal(unknown.kind, "unknown");
  assert.equal(unknown.family, "samsung");
});

test("typed Samsung model numbers resolve like reported ones", () => {
  assert.equal(lineOf("SM-A546B/DS"), "Galaxy A54 / A55 / A56");
  assert.equal(lineOf("sm-s711b"), "Galaxy S23 series");
  assert.equal(lineOf("Samsung SM-G973F"), "Galaxy S10 or older");
  assert.equal(C.match("SM-A546B").codeName, "Galaxy A54 5G");
  const unknown = C.match("SM-X999B");
  assert.equal(unknown.line, null);
  assert.equal(unknown.family, "samsung");
  assert.equal(unknown.verdict, "maybe");
});

test("exact model names use the maker tables, typed names still work", () => {
  assert.equal(lineOf("Galaxy S23 FE"), "Galaxy S23 series");
  assert.equal(lineOf("galaxy s24+"), "Galaxy S24 series");
  assert.equal(lineOf("Galaxy S24 Plus"), "Galaxy S24 series");
  assert.equal(lineOf("Galaxy A16 5G"), "Other Galaxy A / M series");
  assert.equal(C.match("Galaxy A16 5G").model.name, "Galaxy A16 5G");
  assert.equal(C.match("Galaxy A16").model.name, "Galaxy A16"); // the A16 without 5G has its own row since 27 Dec 2026
  assert.equal(lineOf("iPhone 13"), "iPhone 13 / 13 mini / 13 Pro");
  assert.equal(lineOf("iPhone 16"), "iPhone 16 / 16 Pro / 16e");
  assert.equal(lineOf("iPhone SE"), null);
  assert.equal(lineOf("Pixel 7a"), "Pixel 6 / 7 series");
  assert.equal(C.match("Pixel 4a (5G)").model.name, "Pixel 4a (5G)");
  assert.equal(C.match("Pixel 4a").model.name, "Pixel 4a");
  assert.equal(C.match("Galaxy Note20").verdict, "yes");
  assert.ok(C.match("Galaxy Note20").model.note.length > 0);
  assert.equal(C.match("Galaxy S23").verdict, "yes");
  assert.equal(C.match("Galaxy A54").verdict, "maybe");
  assert.equal(C.match("iPhone 8").verdict, "no");
});

test("model token from an Android User-Agent", () => {
  const ua = (p) => `Mozilla/5.0 (${p}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36`;
  assert.equal(C.uaModel(ua("Linux; Android 10; K")), "");
  assert.equal(C.uaModel(ua("Linux; Android 13; SM-A546B Build/TP1A.220624.014; wv")), "SM-A546B");
  assert.equal(C.uaModel(ua("Linux; Android 14; Pixel 7a")), "Pixel 7a");
  assert.equal(C.uaModel(ua("Linux; Android 13; SAMSUNG SM-S918B")), "SAMSUNG SM-S918B");
  assert.equal(C.uaModel(ua("Linux; U; Android 4.4.2; en-us; SM-G900F Build/KOT49H")), "SM-G900F");
  assert.equal(C.uaModel("Mozilla/5.0 (Android 14; Mobile; rv:133.0) Gecko/133.0 Firefox/133.0"), "");
  assert.equal(C.uaModel("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15"), "");
});

test("device(): iPhone, Android with and without client hints, desktop", async () => {
  const iphone = await C.device({ userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15" });
  assert.equal(iphone.os, "ios");
  const reduced = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36";
  const hinted = await C.device({ userAgent: reduced, userAgentData: { platform: "Android", getHighEntropyValues: async () => ({ model: "Pixel 8" }) } });
  assert.deepEqual(hinted, { os: "android", model: "Pixel 8" });
  const refused = await C.device({ userAgent: reduced, userAgentData: { platform: "Android", getHighEntropyValues: () => Promise.reject(new Error("no")) } });
  assert.deepEqual(refused, { os: "android", model: "" });
  const empty = await C.device({ userAgent: reduced, userAgentData: { platform: "Android", getHighEntropyValues: async () => ({ model: "" }) } });
  assert.deepEqual(empty, { os: "android", model: "" });
  const firefox = await C.device({ userAgent: "Mozilla/5.0 (Android 14; Mobile; rv:133.0) Gecko/133.0 Firefox/133.0" });
  assert.deepEqual(firefox, { os: "android", model: "" });
  const desktop = await C.device({ userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36", userAgentData: { platform: "macOS", getHighEntropyValues: async () => ({ model: "" }) } });
  assert.equal(desktop.os, "other");
});

test("other brands: exact names from the makers' own eSIM lists", () => {
  const xiaomi = "Xiaomi 13T / 14 / 15 series (or newer)";
  assert.equal(lineOf("Xiaomi 14"), xiaomi);
  assert.equal(C.match("Xiaomi 14").model.name, "Xiaomi 14");
  assert.equal(C.match("Xiaomi 14").verdict, "maybe");
  assert.equal(C.match("Redmi Note 13 Pro+ 5G").model.name, "Redmi Note 13 Pro+ 5G");
  // Not on Xiaomi's list by that name (the 4G Redmi Note 13 Pro is another phone): brand only
  assert.equal(C.match("Redmi Note 13 Pro").model, null);
  assert.equal(C.match("Redmi Note 13 Pro").brand.line, xiaomi);
  assert.equal(lineOf("Honor 90"), "Honor Magic5 / 90 or newer");
  assert.ok(/Europe/.test(C.match("vivo V50e").model.note));
  assert.ok(/Japan/.test(C.match("Nothing Phone (3a)").model.note));
  assert.equal(C.match("Nothing Phone (2)").model.name, "Nothing Phone (2)");
  // Makers that publish no eSIM list keep the brand answer
  assert.equal(C.match("OnePlus 12").model, null);
  assert.equal(C.match("OnePlus 12").brand.line, "OnePlus 11 or newer");
});

test("Pixel and other brands: reported names go through the checker", () => {
  const p = C.readModel("Pixel 9 Pro Fold");
  assert.equal(p.kind, "match");
  assert.equal(lineOf(p.name), "Pixel 9 / 9 Pro / 9a");
  const moto = C.readModel("moto g54 5G");
  assert.equal(moto.kind, "match");
  assert.equal(C.match(moto.name).brand.line, "Motorola Razr / Edge (2022+)");
  assert.equal(C.readModel("CPH2581").kind, "unknown");
  assert.equal(C.readModel("").kind, "none");
});

test("an exact model with its own page links that page, once the page is built", () => {
  const phones = JSON.parse(readFileSync(path.join(root, "data", "phones.json"), "utf8"));
  const exact = phones.exact || [];
  assert.ok(exact.length > 0, "expected exact-model pages in data/phones.json");
  for (const x of exact) {
    let built = true;
    try { readFileSync(path.join(dir, "phones", x.slug, "index.html")); } catch { built = false; }
    const m = C.match(x.row);
    assert.ok(m.model, `${x.row} resolves to its maker-table row`);
    assert.equal(m.model.url, built ? `/phones/${x.slug}/` : "", x.slug);
  }
  // A model without a page of its own still gets its line's page
  assert.equal(C.match("Galaxy S23 Ultra").model.url, "");
});

test("Nothing and CMF phones: the maker's answer for the exact model, however people type it", () => {
  const cases = {
    "Nothing Phone (3)": ["Nothing Phone (3)", "yes"],
    "nothing phone 3": ["Nothing Phone (3)", "yes"],
    "nothing 4b": ["Nothing Phone (4b)", "maybe"],
    "Nothing Phone 4a": ["Nothing Phone (4a)", "maybe"],
    "nothing phone 4a pro": ["Nothing Phone (4a) Pro", "yes"],
    "Nothing 3a Pro": ["Nothing Phone (3a) Pro", "yes"],
    "nothing phone 2": ["Nothing Phone (2)", "no"],
    "cmf phone 2 pro": ["CMF Phone 2 Pro", "maybe"],
    "CMF by Nothing Phone 1": ["CMF Phone 1", "no"],
  };
  for (const [typed, [name, verdict]] of Object.entries(cases)) {
    const r = C.match(typed);
    assert.equal(r.model && r.model.name, name, typed);
    assert.equal(r.verdict, verdict, typed);
    assert.equal(r.line.line, "Nothing Phone (2) or newer", typed);
  }
  assert.equal(C.match("nothing phone").brand.line, "Nothing Phone (2) or newer");
  assert.match(C.match("nothing 4a pro").model.note, /except India/);
});

test("Honor and vivo phones with a page of their own: the maker's answer, however people type it", () => {
  const cases = {
    "Honor Magic7 Pro": ["Honor Magic7 Pro", "yes"],
    "honor magic 7 pro": ["Honor Magic7 Pro", "yes"],
    "Honor 400": ["Honor 400", "yes"],
    "honor 400 5g": ["Honor 400", "yes"],
    "honor 400 lite": ["Honor 400 Lite", "maybe"],
    "Honor 400 Pro": ["Honor 400 Pro", "maybe"],
    "honor x9c": ["Honor X9c", "maybe"],
    "vivo V50": ["vivo V50", "maybe"],
    "vivo v50 5g": ["vivo V50", "maybe"],
    "vivo V50e": ["vivo V50e", "maybe"],
    "vivo v27": ["vivo V27", "no"],
    "vivo v27 5g": ["vivo V27", "no"],
  };
  for (const [typed, [name, verdict]] of Object.entries(cases)) {
    const r = C.match(typed);
    assert.equal(r.model && r.model.name, name, typed);
    assert.equal(r.verdict, verdict, typed);
  }
  // Another phone, on no vivo list we read
  assert.equal(C.match("vivo V27 Pro").model, null);
  assert.match(C.match("honor 400 lite").model.note, /European model/);
  assert.match(C.match("honor x9c").model.note, /no eSIM/);
});

test("Galaxy A phones answered country by country, and the X9d and V60", () => {
  const cases = {
    "Galaxy A57": ["Galaxy A57", "yes"],
    "samsung a57 5g": ["Galaxy A57", "yes"],
    "Galaxy A37 5G": ["Galaxy A37", "maybe"],
    "Galaxy A27 5G": ["Galaxy A27", "maybe"],
    "Galaxy A17 5G": ["Galaxy A17 5G", "maybe"],
    "samsung a17": ["Galaxy A17", "maybe"],
    "honor x9d": ["Honor X9d", "maybe"],
    "honor x8c": ["Honor X8c", "maybe"],
    "honor 600 lite": ["Honor 600 Lite", "maybe"],
    "vivo v60": ["vivo V60", "maybe"],
  };
  for (const [typed, [name, verdict]] of Object.entries(cases)) {
    const r = C.match(typed);
    assert.equal(r.model && r.model.name, name, typed);
    assert.equal(r.verdict, verdict, typed);
  }
  assert.match(C.match("Galaxy A57").model.note, /Hong Kong.s page lists none/);
  assert.match(C.match("Galaxy A37").model.note, /India, Kazakhstan and Hong Kong/);
  assert.match(C.match("samsung a17").model.note, /not on Samsung's eSIM list/);
  // Both A17 phones are on the same page
  assert.equal(C.match("samsung a17").model.url, C.match("Galaxy A17 5G").model.url);
  // The model number a phone reports leads to the same row
  assert.equal(C.match(C.readModel("SM-A376E").name).model.name, "Galaxy A37");
  assert.equal(C.match(C.readModel("SM-A175F").name).model.name, "Galaxy A17");
});

test("Honor and vivo pages of 28 Dec: Magic V5 and V6, X9e Pro, V70, V40 Lite", () => {
  const cases = {
    "honor magic v5": ["Honor Magic V5", "yes"],
    "Honor Magic V6": ["Honor Magic V6", "yes"],
    "honor x9e pro": ["Honor X9e Pro", "no"],
    "honor x9e pro 5g": ["Honor X9e Pro", "no"],
    "vivo v70": ["vivo V70", "maybe"],
    "vivo v70 5g": ["vivo V70", "maybe"],
    "vivo v70 fe": ["vivo V70 FE", "maybe"],
    "vivo V40 Lite": ["vivo V40 Lite", "maybe"],
    "vivo v40 lite 5g": ["vivo V40 Lite", "maybe"],
  };
  for (const [typed, [name, verdict]] of Object.entries(cases)) {
    const r = C.match(typed);
    assert.equal(r.model && r.model.name, name, typed);
    assert.equal(r.verdict, verdict, typed);
  }
  // The version sold in mainland China is named wherever Honor's Chinese page lists no eSIM
  for (const typed of ["honor magic v5", "honor magic 7 pro", "honor 400", "honor 200"]) {
    assert.match(C.match(typed).model.note, /mainland China/, typed);
  }
});

test("vivo and Xiaomi versions sold in mainland China (29 Dec): the checker says so, and only where a Chinese page was read", () => {
  const note = (typed) => C.match(typed).model.note;
  for (const typed of ["Xiaomi 15", "xiaomi 18 pro max", "Xiaomi 17T", "Redmi Note 15 Pro 5G", "vivo X300", "vivo x90 pro", "vivo X Fold6"])
    assert.equal(note(typed), "Except the version sold in mainland China.", typed);
  assert.match(note("vivo X500 Pro"), /1 TB version only/);
  assert.match(note("vivo X500 Pro Max"), /mainland China too/);
  for (const typed of ["Xiaomi 15T", "Xiaomi 14T Pro", "Redmi Note 17 Pro Max", "POCO F9 Pro", "vivo X300 FE", "vivo V80"])
    assert.doesNotMatch(note(typed) || "", /mainland China/, typed);
});
