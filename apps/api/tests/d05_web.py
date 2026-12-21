"""Run a node probe against the real apps/web i18n formatters (D04)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
WEB_ROOT = ROOT / "apps" / "web"

PROBE = r"""
import { createRequire } from "node:module";
import { readFileSync, statSync } from "node:fs";
import { resolve, dirname } from "node:path";
const require = createRequire(import.meta.url);
const ts = require("typescript");
const srcRoot = resolve(process.cwd(), "src");
process.env.NODE_ENV = "production";
const cache = new Map();
function load(abs0) {
  const abs = resolve(abs0);
  if (cache.has(abs)) return cache.get(abs).exports;
  if (abs.endsWith(".json")) return JSON.parse(readFileSync(abs, "utf8"));
  const src = readFileSync(abs, "utf8");
  const out = ts.transpileModule(src, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      esModuleInterop: true,
      resolveJsonModule: true,
    },
  }).outputText;
  const mod = { exports: {} }; cache.set(abs, mod);
  const localRequire = (spec) => {
    if (spec.startsWith(".") || spec.startsWith("@/")) {
      const base = spec.startsWith("@/")
        ? resolve(srcRoot, spec.slice(2))
        : resolve(dirname(abs), spec);
      const cand = [base, base + ".ts", base + ".tsx", base + ".json", resolve(base, "index.ts")];
      for (const c of cand) {
        try { if (statSync(c).isFile()) return load(c); } catch {}
      }
      throw new Error("cannot resolve " + spec);
    }
    return require(spec);
  };
  new Function(
    "require", "module", "exports", "__filename", "__dirname", out
  )(localRequire, mod, mod.exports, abs, dirname(abs));
  return mod.exports;
}
const i18n = load(resolve(srcRoot, "i18n", "index.ts"));
const req = JSON.parse(process.env.D05_WEB_INPUT);
const out = { ranges: [], errors: [], enums: [], dates: [] };
for (const item of req.ranges) out.ranges.push(i18n.formatDateRange(...item));
for (const item of req.errors) {
  const e = new Error("BACKEND_MESSAGE_SENTINEL_NEVER_SHOWN");
  e.name = "ApiError";
  e.code = item.code;
  e.status = item.status ?? 400;
  if (item.requestId) e.requestId = item.requestId;
  out.errors.push(i18n.formatApiError(e));
}
for (const item of req.errorsExtra ?? []) {
  if (item.kind === "timeout") {
    const e = new Error("x");
    e.name = item.name;
    out.errors.push(i18n.formatApiError(e));
  }
  if (item.kind === "network") {
    const e = new TypeError("x");
    out.errors.push(i18n.formatApiError(e));
  }
  if (item.kind === "unexpected") out.errors.push(i18n.formatApiError({ weird: true }));
}
for (const item of req.enums) out.enums.push(i18n.enumLabel(item[0], item[1]));
for (const item of req.dates) out.dates.push(i18n.formatCalendarDate(item[0], item[1]));
process.stdout.write(JSON.stringify(out));
"""


def run_web_probe(payload: dict[str, Any]) -> dict[str, Any]:
    env = dict(os.environ)
    env["D05_WEB_INPUT"] = json.dumps(payload)
    env["NODE_ENV"] = "production"
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", PROBE],
        cwd=str(WEB_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    return json.loads(proc.stdout)
