// Generates src/i18n/messages/zh-CN.types.ts from zh-CN.json (literal types for t()).
// Run with: npm run gen:i18n --workspace apps/web
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const webRoot = resolve(here, "..");
const jsonPath = resolve(webRoot, "src/i18n/messages/zh-CN.json");
const outPath = resolve(webRoot, "src/i18n/messages/zh-CN.types.ts");

function literal(value) {
  if (typeof value === "string") return JSON.stringify(value);
  throw new Error(`unsupported leaf: ${typeof value}`);
}

function typeOf(value, depth) {
  const pad = "  ".repeat(depth);
  if (typeof value === "string") return literal(value);
  if (Array.isArray(value)) {
    const entries = value.map((item) => typeOf(item, depth + 1));
    return `readonly (${entries.join(" | ")})[]`;
  }
  if (value && typeof value === "object") {
    const entries = Object.entries(value).map(
      ([key, child]) => `${pad}  ${JSON.stringify(key)}: ${typeOf(child, depth + 1)};`,
    );
    return `{\n${entries.join("\n")}\n${pad}}`;
  }
  throw new Error(`unsupported node: ${typeof value}`);
}

export function renderCatalogTypes(data) {
  return [
    "// AUTO-GENERATED from zh-CN.json by scripts/gen-i18n-types.mjs. Do not edit by hand.",
    "// TypeScript widens JSON module values to string, so t() placeholder checking needs literal types.",
    `export type Catalog = ${typeOf(data, 0)};`,
    "",
  ].join("\n");
}

function main() {
  const data = JSON.parse(readFileSync(jsonPath, "utf8"));
  const body = renderCatalogTypes(data);
  writeFileSync(outPath, body, "utf8");
  console.log(`wrote ${outPath}`);
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  main();
}
