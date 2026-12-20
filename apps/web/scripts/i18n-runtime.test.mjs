import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFileSync, statSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const ts = require("typescript");
const here = dirname(fileURLToPath(import.meta.url));
const webRoot = resolve(here, "..");
const srcRoot = resolve(webRoot, "src");
process.env.NODE_ENV = "production";

const moduleCache = new Map();
function loadModule(filePath) {
  const abs = resolve(filePath);
  const cached = moduleCache.get(abs);
  if (cached) return cached.exports;
  if (abs.endsWith(".json")) return JSON.parse(readFileSync(abs, "utf8"));
  const source = readFileSync(abs, "utf8");
  const output = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      esModuleInterop: true,
      resolveJsonModule: true,
    },
  }).outputText;
  const mod = { exports: {} };
  moduleCache.set(abs, mod);
  const localRequire = (spec) => {
    if (spec.startsWith(".") || spec.startsWith("@/")) {
      const base = spec.startsWith("@/") ? resolve(srcRoot, spec.slice(2)) : resolve(dirname(abs), spec);
      for (const candidate of [base, base + ".ts", base + ".tsx", base + ".json", resolve(base, "index.ts")]) {
        try {
          if (statSync(candidate).isFile()) return loadModule(candidate);
        } catch {
          // try next candidate
        }
      }
      throw new Error("cannot resolve " + spec + " from " + abs);
    }
    return require(spec);
  };
  const fn = new Function("require", "module", "exports", "__filename", "__dirname", output);
  fn(localRequire, mod, mod.exports, abs, dirname(abs));
  return mod.exports;
}

const i18n = loadModule(resolve(srcRoot, "i18n", "index.ts"));
const api = loadModule(resolve(srcRoot, "lib", "api.ts"));

function withTz(tz, fn) {
  const previous = process.env.TZ;
  process.env.TZ = tz;
  try {
    return fn();
  } finally {
    if (previous === undefined) delete process.env.TZ;
    else process.env.TZ = previous;
  }
}

test("t() renders static messages and placeholders", () => {
  assert.equal(i18n.t("nav.projects"), "项目");
  assert.equal(i18n.t("errors.unknownWithCode", { code: "x_y" }), "操作失败（错误码：x_y）。请稍后重试。");
  assert.equal(i18n.t("errors.unknownWithCode", {}), "操作失败（错误码：{code}）。请稍后重试。");
  assert.equal(i18n.t("errors.unknownWithCode", { code: { a: 1 } }), "操作失败（错误码：{code}）。请稍后重试。");
});

test("enumOptions preserves catalog order and enumLabel falls back safely", () => {
  assert.deepEqual(i18n.enumOptions("projectStatus").map((o) => o.value), ["active", "archived"]);
  assert.deepEqual(i18n.enumOptions("projectStatus").map((o) => o.label), ["进行中", "已归档"]);
  assert.equal(i18n.enumLabel("projectStatus", "archived"), "已归档");
  assert.equal(i18n.enumLabel("projectStatus", "legacy_status"), "未知状态（legacy_status）");
  assert.equal(i18n.enumLabel("projectStatus", "<img onerror=alert(1)>"), "未知状态");
  assert.equal(i18n.enumLabel("projectStatus", "a".repeat(200)), "未知状态");
  assert.equal(i18n.enumLabel("projectStatus", ""), "未知状态");
  assert.equal(i18n.enumLabel("projectStatus", null), "未知状态");
  assert.equal(i18n.enumLabel("projectStatus", undefined), "未知状态");
});

test("formatApiError maps known, unknown, http-pattern and non-API errors without raw messages", () => {
  const known = i18n.formatApiError(new api.ApiError(409, { code: "project_archived", message: "Project is archived", request_id: "req-1" }));
  assert.deepEqual(known, { title: "项目已归档，不能执行此操作。", requestId: "req-1" });
  const unknown = i18n.formatApiError(new api.ApiError(400, { code: "some_unknown_code", message: "SQL SELECT secret", request_id: "bad id!" }));
  assert.deepEqual(unknown, { title: "操作失败（错误码：some_unknown_code）。请稍后重试。" });
  assert.equal(i18n.formatApiError(new api.ApiError(400, { code: "__proto__" })).title, "操作失败，请稍后重试。");
  assert.equal(i18n.formatApiError(new api.ApiError(400, { code: "constructor" })).title, "操作失败（错误码：constructor）。请稍后重试。");
  assert.equal(i18n.formatApiError(new api.ApiError(404, { code: "http_404" })).title, "请求失败（HTTP 404），请稍后重试。");
  assert.equal(i18n.formatApiError(new api.ApiError(500, { code: "http_999" })).title, "操作失败（错误码：http_999）。请稍后重试。");
  assert.equal(i18n.formatApiError(new api.ApiError(500, { code: "http_{status}" })).title, "操作失败，请稍后重试。");
  const typeError = new TypeError("Failed to fetch");
  assert.equal(i18n.formatApiError(typeError).title, "无法连接服务，请检查服务是否已启动后重试。");
  const timeout = new Error("aborted");
  timeout.name = "TimeoutError";
  assert.equal(i18n.formatApiError(timeout).title, "请求超时，请检查网络或服务状态后重试。");
  assert.equal(i18n.formatApiError(new Error("raw stack trace")).title, "发生意外错误，请稍后重试。");
});

test("formatCalendarDate validates format, calendar dates and year bounds", () => {
  assert.equal(i18n.formatCalendarDate(null, null), "未填写");
  assert.equal(i18n.formatCalendarDate("2026-09-01", "day"), "2026/09/01");
  assert.equal(i18n.formatCalendarDate("2026-09-01", "month"), "2026/09");
  assert.equal(i18n.formatCalendarDate("2024-02-29", "day"), "2024/02/29");
  assert.equal(i18n.formatCalendarDate("2026-02-01", "month"), "2026/02");
  assert.equal(i18n.formatCalendarDate("1000-01-01", "day"), "1000/01/01");
  assert.equal(i18n.formatCalendarDate("1000-01-01", "month"), "1000/01");
  assert.equal(i18n.formatCalendarDate("9999-12-31", "day"), "9999/12/31");
  for (const bad of ["2026-02-30", "2026-9-1", "2025-02-29", "2026-13-01", "2026-09-15", "0000-01-01", "0999-12-31", "2026-09-01T00:00:00Z"]) {
    const precision = bad === "2026-09-15" ? "month" : "day";
    assert.equal(i18n.formatCalendarDate(bad, precision), "日期无效", bad);
  }
});

test("formatDateRange covers open_ended, definite, indeterminate, end_unknown and missing_start", () => {
  assert.equal(i18n.formatDateRange("2024-06-01", "month", null, null, true), "2024/06 至今");
  assert.equal(i18n.formatDateRange("2024-06-01", "month", "2026-09-01", "month", false), "2024/06 至 2026/09");
  assert.equal(i18n.formatDateRange("2024-06-01", "month", "2024-06-01", "month", false), "2024/06 至 2024/06");
  assert.equal(i18n.formatDateRange("2024-06-01", "month", null, null, false), "2024/06 至 结束日期未填写");
  assert.equal(i18n.formatDateRange(null, null, null, null, true), "开始日期未填写 至今");
  assert.equal(i18n.formatDateRange(null, null, "2026-09-01", "month", false), "开始日期未填写 至 2026/09");
  assert.equal(i18n.formatDateRange(null, null, null, null, false), "开始日期未填写 至 结束日期未填写");
});

test("formatInstant is strict, local-timezone based and timezone-independent in tests", () => {
  assert.equal(i18n.formatInstant(null), "未知状态");
  withTz("Asia/Shanghai", () => {
    assert.equal(i18n.formatInstant("2026-12-17T15:20:36Z"), "2026/12/17 23:20:36");
    assert.equal(i18n.formatInstant("2026-12-17T15:20:36+08:00"), "2026/12/17 15:20:36");
  });
  withTz("UTC", () => {
    assert.equal(i18n.formatInstant("2026-12-17T15:20:36Z"), "2026/12/17 15:20:36");
    assert.equal(i18n.formatInstant("2024-02-29T23:59:59Z"), "2024/02/29 23:59:59");
    assert.equal(i18n.formatInstant("2026-12-17T15:20:36.123456789Z"), "2026/12/17 15:20:36");
    assert.equal(i18n.formatInstant("2026-12-17T15:20:36+14:00"), "2026/12/17 01:20:36");
    assert.equal(i18n.formatInstant("2026-12-17T15:20:36-00:00"), "2026/12/17 15:20:36");
  });
  const invalid = [
    "2026-12-17 15:20:36", "2026-12-17T15:20:36", "2026-12-17T15:20:36z", "2026-12-17T15:20:36+0800",
    "2026-02-30T15:20:36Z", "2026-13-01T00:00:00Z", "2025-02-29T00:00:00Z", "2026-12-17T24:00:00Z",
    "2026-12-17T15:60:00Z", "2026-12-17T15:20:60Z", "2026-12-17T15:20:36+15:00", "2026-12-17T15:20:36+14:30",
    "2026-12-17T15:20:36+08:60", "2026-12-17T15:20:36-25:00", "1734456789", "2026-12-17T15:20:36.1234567890Z",
  ];
  for (const value of invalid) assert.equal(i18n.formatInstant(value), "时间无效", value);
  assert.equal(i18n.formatInstant(""), "时间无效");
});

test("formatUnixSeconds validates BigInt range, negative seconds and invalid inputs", () => {
  withTz("UTC", () => {
    assert.equal(i18n.formatUnixSeconds("-86400"), "1969/12/31 00:00:00");
    assert.equal(i18n.formatUnixSeconds(0), "1970/01/01 00:00:00");
    assert.equal(i18n.formatUnixSeconds("1734456789"), i18n.formatUnixSeconds(1734456789));
    assert.ok(i18n.formatUnixSeconds("1734456789") !== null);
    assert.ok(i18n.formatUnixSeconds("-8640000000000") !== null);
    assert.ok(i18n.formatUnixSeconds("8640000000000") !== null);
  });
  for (const bad of [null, undefined, "1734456789abc", " 1734456789 ", "+1734456789", "00173", "173.0", "1e9", "", "8640000000001", "-8640000000001", "9007199254740993", NaN, Infinity, -Infinity, 1734456789.5, Number.MAX_SAFE_INTEGER + 1, {}, true]) {
    assert.equal(i18n.formatUnixSeconds(bad), null, String(bad));
  }
});

test("formatBytes uses 1024-based B/KiB/MiB with frozen fraction digits", () => {
  assert.equal(i18n.formatBytes(0), "0 B");
  assert.equal(i18n.formatBytes(1023), "1,023 B");
  assert.equal(i18n.formatBytes(1024), "1.0 KiB");
  assert.equal(i18n.formatBytes(1536), "1.5 KiB");
  assert.equal(i18n.formatBytes(1048576), "1.00 MiB");
  assert.equal(i18n.formatBytes(1536000), "1.46 MiB");
  assert.equal(i18n.formatBytes(1048575), "1,024.0 KiB");
  assert.equal(i18n.formatBytes(null), "未知状态");
  assert.equal(i18n.formatBytes(Number.NaN), "未知状态");
  assert.equal(i18n.formatBytes(-1), "未知状态");
  for (const value of [0, 1023, 1024, 1536, 1048576, 1536000]) {
    assert.ok(!/\b(KB|MB|GB)\b/.test(i18n.formatBytes(value)));
  }
});
