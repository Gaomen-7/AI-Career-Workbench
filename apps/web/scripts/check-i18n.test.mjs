import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { checkI18n } from "./check-i18n.mjs";
import { renderCatalogTypes } from "./gen-i18n-types.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const webRoot = resolve(here, "..");
const fixturesRoot = join(here, "check-i18n.fixtures");
const sharedRoot = join(fixturesRoot, "_shared");

function makeRoot(name) {
  const root = mkdtempSync(join(tmpdir(), "acw-i18n-" + name + "-"));
  mkdirSync(join(root, "src", "i18n", "messages"), { recursive: true });
  cpSync(join(sharedRoot, "i18n", "index.ts"), join(root, "src", "i18n", "index.ts"));
  const fixtureRoot = join(fixturesRoot, name);
  const catalogPath = join(fixtureRoot, "catalog.json");
  const catalogText = existsSync(catalogPath)
    ? readFileSync(catalogPath, "utf8")
    : readFileSync(join(sharedRoot, "i18n", "messages", "zh-CN.json"), "utf8");
  writeFileSync(join(root, "src", "i18n", "messages", "zh-CN.json"), catalogText, "utf8");
  const wrongTypes = join(fixtureRoot, "wrong-types.ts");
  if (existsSync(wrongTypes)) {
    writeFileSync(join(root, "src", "i18n", "messages", "zh-CN.types.ts"), readFileSync(wrongTypes, "utf8"), "utf8");
  } else {
    try {
      const parsed = JSON.parse(catalogText);
      writeFileSync(join(root, "src", "i18n", "messages", "zh-CN.types.ts"), renderCatalogTypes(parsed), "utf8");
    } catch {
      // invalid JSON: leave types missing; catalog structure rules report the error
    }
  }
  if (existsSync(join(fixtureRoot, "src"))) {
    cpSync(join(fixtureRoot, "src"), join(root, "src"), { recursive: true });
  }
  return root;
}

function withFixture(name, fn) {
  const root = makeRoot(name);
  try {
    return fn(root);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

function expectRules(name, expectedRules) {
  return withFixture(name, (root) => {
    const result = checkI18n({ webRoot: root });
    const got = new Set(result.violations.map((v) => v.rule));
    for (const rule of expectedRules) {
      assert.ok(got.has(rule), name + ": expected rule " + rule + ", got: " + [...got].join(", "));
    }
    for (const v of result.violations) {
      assert.ok(v.file && v.line >= 1 && v.column >= 1 && v.message, "violation must carry location and message");
    }
    return result;
  });
}

test("positive fixture: approved patterns pass with 0 violations", () => {
  withFixture("positive", (root) => {
    const result = checkI18n({ webRoot: root });
    assert.equal(result.violations.length, 0, JSON.stringify(result.violations, null, 2));
    assert.ok(result.filesScanned >= 4);
  });
});

test("jsx text/attribute/expression literals are rejected", () => {
  expectRules("jsx-text", ["AST-JSX-1", "AST-JSX-2", "AST-JSX-3", "AST-STR-1"]);
});

test("technical strings, local aliases and unapproved calls are rejected", () => {
  expectRules("tech-vars", ["AST-TEXT-1", "AST-TEXT-2", "AST-STR-1"]);
});

test("dynamic keys, bad enum groups and placeholder params are rejected", () => {
  expectRules("key-params", ["AST-KEY-1", "AST-KEY-2", "AST-CALL-1"]);
});

test("raw enum fields are rejected across access, destructuring, aliases and assignments", () => {
  const result = expectRules("enum-raw", ["AST-TEXT-3"]);
  const text3 = result.violations.filter((v) => v.rule === "AST-TEXT-3");
  assert.ok(text3.length >= 10, "expected raw enum violations across all forms, got " + text3.length);
});

test("import restrictions and dangerouslySetInnerHTML are rejected", () => {
  expectRules("import-bad", ["AST-IMP-1"]);
});

test("catalog structural rules reject duplicate keys, bad enums, error codes, placeholders and unknown namespaces", () => {
  expectRules("catalog-bad", ["AST-CAT-1", "AST-CAT-2", "AST-CAT-3", "AST-CAT-4", "AST-CAT-5"]);
});

test("catalog drift vs generated literal types is rejected", () => {
  expectRules("catalog-drift", ["AST-CAT-TYPES"]);
});

test("CLI supports default output, --json and exit codes 0/1/2", () => {
  const okRoot = makeRoot("positive");
  try {
    const ok = spawnSync(process.execPath, [join(here, "check-i18n.mjs"), "--json", "--root", okRoot], { encoding: "utf8" });
    assert.equal(ok.status, 0, ok.stderr);
    const parsed = JSON.parse(ok.stdout);
    assert.equal(parsed.violations.length, 0);
    assert.ok(parsed.filesScanned >= 1);
    const text = spawnSync(process.execPath, [join(here, "check-i18n.mjs"), "--root", okRoot], { encoding: "utf8" });
    assert.equal(text.status, 0);
    assert.match(text.stdout, /scanned \d+ files, 0 violations/);
  } finally {
    rmSync(okRoot, { recursive: true, force: true });
  }
  const badRoot = makeRoot("jsx-text");
  try {
    const bad = spawnSync(process.execPath, [join(here, "check-i18n.mjs"), "--json", "--root", badRoot], { encoding: "utf8" });
    assert.equal(bad.status, 1);
    const parsed = JSON.parse(bad.stdout);
    assert.ok(parsed.violations.length > 0);
    assert.ok(parsed.violations.every((v) => typeof v.file === "string" && typeof v.line === "number" && typeof v.rule === "string"));
  } finally {
    rmSync(badRoot, { recursive: true, force: true });
  }
  const missing = spawnSync(process.execPath, [join(here, "check-i18n.mjs"), "--root", join(tmpdir(), "acw-i18n-does-not-exist-xyz")], { encoding: "utf8" });
  assert.equal(missing.status, 2);
  assert.match(missing.stderr, /execution error/);
});

test("real workspace sources pass check-i18n and generated types match catalog", () => {
  const result = checkI18n({ webRoot });
  assert.equal(result.violations.length, 0, JSON.stringify(result.violations.slice(0, 10), null, 2));
  const catalog = JSON.parse(readFileSync(join(webRoot, "src", "i18n", "messages", "zh-CN.json"), "utf8"));
  const expected = renderCatalogTypes(catalog);
  const actual = readFileSync(join(webRoot, "src", "i18n", "messages", "zh-CN.types.ts"), "utf8");
  assert.equal(actual, expected);
});
