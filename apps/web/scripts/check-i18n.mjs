// D04 i18n AST checker (TypeScript Compiler API). See docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md §12.
// Usage: node scripts/check-i18n.mjs [--json] [--root <apps/web dir>]
import { createRequire } from "node:module";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { renderCatalogTypes } from "./gen-i18n-types.mjs";

const require = createRequire(import.meta.url);
const ts = require("typescript");

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const DEFAULT_WEB_ROOT = resolve(SCRIPT_DIR, "..");

const CJK_RE = /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/u;
const PLACEHOLDER_NAME_RE = /^[a-z][a-zA-Z0-9]{0,31}$/;
const ERROR_CODE_RE = /^[a-z][a-z0-9_]{0,63}$/;
const HTTP_LITERAL_CODE_RE = /^http_\d{3}$/;
const PUNCT_ONLY_RE = /^[\s\p{P}\p{S}]*$/u;

const DEFAULT_TOP_LEVEL = [
  "common", "app", "nav", "projects", "repositories", "snapshots", "evidence",
  "audits", "contributions", "dossier", "profile", "gap", "errors", "enums", "units",
];
const DEFAULT_RAW_ENUM_FIELDS = [
  "status", "source_type", "evidence_type", "verification_status", "snapshot_status",
  "integrity_status", "availability_status", "link_role", "ai_assistance_level",
  "item_kind", "recommendation_kind", "priority", "requirement_type", "importance",
  "mapping_status", "match_method", "confidence", "review_status", "resolution_status",
  "origin", "assessment_origin", "evidence_kind", "support_role", "evidence_channel",
  "p2_source_type", "referenced_fact_validity", "attribution_basis", "support_limit_reason",
  "level_source", "level_status", "date_order_status", "date_order_reason",
];
const VISIBLE_ATTRS = new Set([
  "placeholder", "title", "aria-label", "aria-description", "alt", "label", "hint",
  "summary", "description", "message",
]);
const APPROVED_VISIBLE_CALLS = new Set([
  "t", "enumLabel", "formatApiError", "formatCalendarDate", "formatDateRange",
  "formatInstant", "formatUnixSeconds", "formatBytes", "formatNumber",
]);
const KNOWN_I18N_EXPORTS = new Set([...APPROVED_VISIBLE_CALLS, "enumOptions", "hasMessage"]);
const ARRAY_METHODS = new Set([
  "map", "flatMap", "filter", "slice", "sort", "reverse", "concat", "at", "find", "join",
]);
const FIXED_PLACEHOLDERS = new Map([
  ["errors.unknownWithCode", ["code"]],
  ["common.unknownValueWithCode", ["code"]],
  ["errors.httpStatus", ["status"]],
  ["common.dateRange", ["start", "end"]],
  ["common.dateRangeOpen", ["start"]],
  ["common.dateRangeEndUnknown", ["start"]],
  ["common.dateRangeStartUnknown", ["end"]],
  ["common.dateRangeStartUnknownOpen", []],
  ["common.dateRangeBothUnknown", []],
]);

function relPosix(root, file) {
  return relative(root, file).split("\\").join("/");
}

function nameText(nameNode) {
  if (!nameNode) return null;
  if (ts.isIdentifier(nameNode) || ts.isPrivateIdentifier(nameNode)) return nameNode.text;
  if (ts.isStringLiteral(nameNode) || ts.isNumericLiteral(nameNode) || ts.isNoSubstitutionTemplateLiteral(nameNode)) {
    return nameNode.text;
  }
  return null;
}

function unwrap(expr) {
  let node = expr;
  while (
    node &&
    (ts.isParenthesizedExpression(node) || ts.isAsExpression(node) ||
      ts.isTypeAssertionExpression(node) || ts.isNonNullExpression(node) ||
      (ts.isSatisfiesExpression && ts.isSatisfiesExpression(node)))
  ) {
    node = node.expression;
  }
  return node;
}

function readConfig(webRoot) {
  const cfgPath = join(webRoot, "src", "i18n", "config.ts");
  const result = {
    topLevel: [...DEFAULT_TOP_LEVEL],
    rawEnumFields: new Set(DEFAULT_RAW_ENUM_FIELDS),
  };
  if (!existsSync(cfgPath)) return result;
  const sf = ts.createSourceFile(cfgPath, readFileSync(cfgPath, "utf8"), ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
  const readStringArray = (node) => {
    const arr = ts.isArrayLiteralExpression(node)
      ? node
      : ts.isNewExpression(node) && node.expression.getText(sf) === "Set" && node.arguments && node.arguments.length === 1 &&
        ts.isArrayLiteralExpression(node.arguments[0])
        ? node.arguments[0]
        : null;
    if (!arr) return null;
    const out = [];
    for (const el of arr.elements) {
      const u = unwrap(el);
      if (ts.isStringLiteral(u)) out.push(u.text);
      else return null;
    }
    return out;
  };
  for (const stmt of sf.statements) {
    if (!ts.isVariableStatement(stmt)) continue;
    for (const decl of stmt.declarationList.declarations) {
      if (!ts.isIdentifier(decl.name) || !decl.initializer) continue;
      const values = readStringArray(decl.initializer);
      if (!values) continue;
      if (decl.name.text === "TOP_LEVEL_NAMESPACES") result.topLevel = values;
      if (decl.name.text === "RAW_ENUM_FIELDS") result.rawEnumFields = new Set(values);
    }
  }
  return result;
}

function collectSrcFiles(dir, out, excludeI18n, srcRoot) {
  if (!existsSync(dir)) return;
  for (const entry of readdirSync(dir).sort()) {
    const full = join(dir, entry);
    const st = statSync(full);
    if (st.isDirectory()) {
      if (entry === "node_modules" || entry === ".next" || entry === "dist") continue;
      if (excludeI18n && full === join(srcRoot, "i18n")) continue;
      collectSrcFiles(full, out, excludeI18n, srcRoot);
    } else if (entry.endsWith(".ts") || entry.endsWith(".tsx")) {
      if (entry.endsWith(".d.ts")) continue;
      out.push(full);
    }
  }
}

export function checkI18n(options = {}) {
  const webRoot = resolve(options.webRoot || DEFAULT_WEB_ROOT);
  const srcRoot = join(webRoot, "src");
  const catalogPath = join(srcRoot, "i18n", "messages", "zh-CN.json");
  const typesPath = join(srcRoot, "i18n", "messages", "zh-CN.types.ts");
  const cfg = readConfig(webRoot);
  const TOP_LEVEL = new Set(cfg.topLevel);
  const RAW_ENUM_FIELDS = cfg.rawEnumFields;

  const violations = [];
  const report = (file, sf, node, rule, message) => {
    const pos = sf.getLineAndCharacterOfPosition(node ? node.getStart(sf) : 0);
    violations.push({ file, line: pos.line + 1, column: pos.character + 1, rule, message });
  };
  const reportAt = (file, sf, node, rule, message) => report(file, sf, node, rule, message);

  // ------------------------------------------------------------------ catalog
  const catalogText = readFileSync(catalogPath, "utf8");
  const catalogFile = relPosix(webRoot, catalogPath);
  const catalogSf = ts.createSourceFile(catalogPath, catalogText, ts.ScriptTarget.Latest, true, ts.ScriptKind.JSON);
  const catalogValues = new Map();
  const placeholdersByKey = new Map();
  const enumGroups = new Map();
  const messageKeys = new Set();

  function parsePlaceholders(text) {
    const names = [];
    let i = 0;
    while (i < text.length) {
      const ch = text[i];
      if (ch === "}") return { ok: false, names, error: "unmatched closing brace" };
      if (ch === "{") {
        const end = text.indexOf("}", i + 1);
        if (end < 0) return { ok: false, names, error: "unclosed brace" };
        const inner = text.slice(i + 1, end);
        if (inner.includes("{")) return { ok: false, names, error: "nested brace" };
        if (!PLACEHOLDER_NAME_RE.test(inner)) return { ok: false, names, error: "invalid placeholder name: " + inner };
        names.push(inner);
        i = end + 1;
      } else {
        i += 1;
      }
    }
    const seen = new Set();
    for (const n of names) {
      if (seen.has(n)) return { ok: false, names, error: "duplicate placeholder: " + n };
      seen.add(n);
    }
    return { ok: true, names, error: null };
  }

  function checkMessageValue(node, value, key) {
    const parsed = parsePlaceholders(value);
    if (!parsed.ok) {
      report(catalogFile, catalogSf, node, "AST-CAT-3", key + " 占位符非法：" + parsed.error);
      return;
    }
    const names = new Set(parsed.names);
    if (FIXED_PLACEHOLDERS.has(key)) {
      const allowed = new Set(FIXED_PLACEHOLDERS.get(key));
      const missing = [...allowed].filter((n) => !names.has(n));
      const extra = [...names].filter((n) => !allowed.has(n));
      if (missing.length || extra.length) {
        report(catalogFile, catalogSf, node, "AST-CAT-3",
          key + " 占位符集合不符，期望：" + [...allowed].join(",") + " 实际：" + [...names].join(","));
      }
    }
    placeholdersByKey.set(key, names);
  }

  function validateOrdinary(node, pathParts) {
    if (!ts.isObjectLiteralExpression(node)) {
      report(catalogFile, catalogSf, node, "AST-CAT-1", pathParts.join(".") + " 必须是消息对象");
      return;
    }
    const seen = new Set();
    for (const prop of node.properties) {
      if (!ts.isPropertyAssignment(prop)) {
        report(catalogFile, catalogSf, prop, "AST-CAT-1", pathParts.join(".") + " 含非法成员（数组/展开不允许）");
        continue;
      }
      const key = nameText(prop.name);
      if (key === null) {
        report(catalogFile, catalogSf, prop.name, "AST-CAT-1", "消息键必须是静态字符串");
        continue;
      }
      if (seen.has(key)) report(catalogFile, catalogSf, prop.name, "AST-CAT-1", "重复键：" + key);
      seen.add(key);
      const childPath = pathParts.concat(key);
      const init = prop.initializer;
      if (ts.isObjectLiteralExpression(init)) {
        validateOrdinary(init, childPath);
      } else if (ts.isStringLiteral(init) || ts.isNoSubstitutionTemplateLiteral(init)) {
        const value = init.text;
        if (value.trim() === "") {
          report(catalogFile, catalogSf, init, "AST-CAT-1", childPath.join(".") + " 不得为空串/纯空白");
        }
        const keyStr = childPath.join(".");
        catalogValues.set(keyStr, value);
        messageKeys.add(keyStr);
        checkMessageValue(init, value, keyStr);
      } else {
        report(catalogFile, catalogSf, init, "AST-CAT-1", childPath.join(".") + " 叶子必须是字符串（数组/对象不允许）");
      }
    }
  }

  function validateEnums(node) {
    if (!ts.isObjectLiteralExpression(node)) {
      report(catalogFile, catalogSf, node, "AST-CAT-2", "enums 必须是对象");
      return;
    }
    const seenGroups = new Set();
    for (const prop of node.properties) {
      if (!ts.isPropertyAssignment(prop)) {
        report(catalogFile, catalogSf, prop, "AST-CAT-2", "enums 含非法成员");
        continue;
      }
      const group = nameText(prop.name);
      if (group === null) {
        report(catalogFile, catalogSf, prop.name, "AST-CAT-2", "枚举组名必须是静态字符串");
        continue;
      }
      if (seenGroups.has(group)) report(catalogFile, catalogSf, prop.name, "AST-CAT-2", "重复枚举组：" + group);
      seenGroups.add(group);
      if (!enumGroups.has(group)) enumGroups.set(group, new Set());
      const arr = prop.initializer;
      if (!ts.isArrayLiteralExpression(arr) || arr.elements.length === 0) {
        report(catalogFile, catalogSf, arr, "AST-CAT-2", "枚举组 " + group + " 必须是非空有序数组");
        continue;
      }
      for (const el of arr.elements) {
        if (!ts.isObjectLiteralExpression(el)) {
          report(catalogFile, catalogSf, el, "AST-CAT-2", "枚举项必须是 {value,label} 对象");
          continue;
        }
        const item = new Map();
        let bad = false;
        for (const p of el.properties) {
          if (!ts.isPropertyAssignment(p)) {
            report(catalogFile, catalogSf, p, "AST-CAT-2", "枚举项含非法成员");
            bad = true;
            continue;
          }
          const k = nameText(p.name);
          if (k !== "value" && k !== "label") {
            report(catalogFile, catalogSf, p.name, "AST-CAT-2", "枚举项只允许 value/label 字段");
            bad = true;
            continue;
          }
          if (item.has(k)) {
            report(catalogFile, catalogSf, p.name, "AST-CAT-2", "枚举项重复字段：" + k);
            bad = true;
          }
          const v = p.initializer;
          if (!ts.isStringLiteral(v) && !ts.isNoSubstitutionTemplateLiteral(v)) {
            report(catalogFile, catalogSf, v, "AST-CAT-2", "枚举项 " + k + " 必须是字符串");
            bad = true;
            continue;
          }
          if (v.text.trim() === "") {
            report(catalogFile, catalogSf, v, "AST-CAT-2", "枚举项 " + k + " 不得为空");
            bad = true;
          }
          item.set(k, v.text);
        }
        if (!item.has("value") || !item.has("label")) {
          report(catalogFile, catalogSf, el, "AST-CAT-2", "枚举项必须同时含 value/label");
          continue;
        }
        if (!bad) {
          const values = enumGroups.get(group);
          if (values.has(item.get("value"))) {
            report(catalogFile, catalogSf, el, "AST-CAT-2", "枚举组 " + group + " 存在重复 value：" + item.get("value"));
          } else {
            values.add(item.get("value"));
          }
        }
      }
    }
  }

  function validateErrorCodes(node) {
    if (!ts.isObjectLiteralExpression(node)) {
      report(catalogFile, catalogSf, node, "AST-CAT-4", "errors.codes 必须是对象");
      return;
    }
    const seen = new Set();
    for (const prop of node.properties) {
      if (!ts.isPropertyAssignment(prop)) {
        report(catalogFile, catalogSf, prop, "AST-CAT-4", "errors.codes 含非法成员");
        continue;
      }
      const code = nameText(prop.name);
      if (code === null) {
        report(catalogFile, catalogSf, prop.name, "AST-CAT-4", "错误码键必须是静态字符串");
        continue;
      }
      if (seen.has(code)) report(catalogFile, catalogSf, prop.name, "AST-CAT-4", "重复错误码：" + code);
      seen.add(code);
      if (!ERROR_CODE_RE.test(code) || HTTP_LITERAL_CODE_RE.test(code)) {
        report(catalogFile, catalogSf, prop.name, "AST-CAT-4", "非法错误码键：" + code);
      }
      const v = prop.initializer;
      if (!ts.isStringLiteral(v) && !ts.isNoSubstitutionTemplateLiteral(v)) {
        report(catalogFile, catalogSf, v, "AST-CAT-4", "错误码 " + code + " 文案必须是字符串");
        continue;
      }
      if (v.text.trim() === "") {
        report(catalogFile, catalogSf, v, "AST-CAT-4", "错误码 " + code + " 文案不得为空");
      }
      if (/[{]|}/.test(v.text)) {
        report(catalogFile, catalogSf, v, "AST-CAT-4", "错误码文案不得含占位符/花括号：" + code);
      }
      const keyStr = "errors.codes." + code;
      catalogValues.set(keyStr, v.text);
      messageKeys.add(keyStr);
      placeholdersByKey.set(keyStr, new Set());
    }
  }

  function validateErrors(node) {
    if (!ts.isObjectLiteralExpression(node)) {
      report(catalogFile, catalogSf, node, "AST-CAT-1", "errors 必须是对象");
      return;
    }
    const seen = new Set();
    for (const prop of node.properties) {
      if (!ts.isPropertyAssignment(prop)) {
        report(catalogFile, catalogSf, prop, "AST-CAT-1", "errors 含非法成员");
        continue;
      }
      const key = nameText(prop.name);
      if (key === null) {
        report(catalogFile, catalogSf, prop.name, "AST-CAT-1", "errors 键必须静态");
        continue;
      }
      if (seen.has(key)) report(catalogFile, catalogSf, prop.name, "AST-CAT-1", "重复键：errors." + key);
      seen.add(key);
      if (key === "codes") {
        validateErrorCodes(prop.initializer);
        continue;
      }
      const init = prop.initializer;
      if (!ts.isStringLiteral(init) && !ts.isNoSubstitutionTemplateLiteral(init)) {
        report(catalogFile, catalogSf, init, "AST-CAT-1", "errors." + key + " 必须是字符串");
        continue;
      }
      if (init.text.trim() === "") {
        report(catalogFile, catalogSf, init, "AST-CAT-1", "errors." + key + " 不得为空");
      }
      const keyStr = "errors." + key;
      catalogValues.set(keyStr, init.text);
      messageKeys.add(keyStr);
      checkMessageValue(init, init.text, keyStr);
    }
  }

  const rootExpr = catalogSf.statements.find((s) => ts.isExpressionStatement(s));
  if (!rootExpr || !ts.isObjectLiteralExpression(rootExpr.expression)) {
    report(catalogFile, catalogSf, rootExpr || catalogSf, "AST-CAT-5", "zh-CN.json 顶层必须是对象");
  } else {
    const seenTop = new Set();
    for (const prop of rootExpr.expression.properties) {
      if (!ts.isPropertyAssignment(prop)) {
        report(catalogFile, catalogSf, prop, "AST-CAT-5", "顶层含非法成员");
        continue;
      }
      const key = nameText(prop.name);
      if (key === null) {
        report(catalogFile, catalogSf, prop.name, "AST-CAT-5", "顶层键必须静态");
        continue;
      }
      if (seenTop.has(key)) report(catalogFile, catalogSf, prop.name, "AST-CAT-5", "顶层重复键：" + key);
      seenTop.add(key);
      if (!TOP_LEVEL.has(key)) {
        report(catalogFile, catalogSf, prop.name, "AST-CAT-5", "顶层未登记命名空间：" + key);
        continue;
      }
      if (key === "enums") validateEnums(prop.initializer);
      else if (key === "errors") validateErrors(prop.initializer);
      else validateOrdinary(prop.initializer, [key]);
    }
  }

  // generated literal types must match catalog
  try {
    const parsedJson = JSON.parse(catalogText);
    const expected = renderCatalogTypes(parsedJson);
    const actual = existsSync(typesPath) ? readFileSync(typesPath, "utf8") : null;
    if (actual !== expected) {
      violations.push({
        file: relPosix(webRoot, typesPath), line: 1, column: 1, rule: "AST-CAT-TYPES",
        message: "zh-CN.types.ts 与 zh-CN.json 不一致，请运行 npm run gen:i18n --workspace apps/web",
      });
    }
  } catch {
    // invalid JSON is reported by catalog AST structure rules above
  }

  // ------------------------------------------------------------------- source
  const scannedFiles = [];
  collectSrcFiles(srcRoot, scannedFiles, true, srcRoot);
  const programFiles = [];
  collectSrcFiles(srcRoot, programFiles, false, srcRoot);

  const tsconfigPath = join(webRoot, "tsconfig.json");
  let baseOptions = {};
  if (existsSync(tsconfigPath)) {
    const cfgFile = ts.readConfigFile(tsconfigPath, ts.sys.readFile);
    if (!cfgFile.error) {
      const parsed = ts.parseJsonConfigFileContent(cfgFile.config, ts.sys, webRoot);
      baseOptions = parsed.options;
    }
  }
  const programOptions = {
    ...baseOptions,
    target: baseOptions.target || ts.ScriptTarget.ES2022,
    module: baseOptions.module || ts.ModuleKind.ESNext,
    moduleResolution: baseOptions.moduleResolution || ts.ModuleResolutionKind.Bundler,
    jsx: baseOptions.jsx || ts.JsxEmit.ReactJSX,
    strict: true,
    skipLibCheck: true,
    noEmit: true,
    incremental: false,
    composite: false,
    allowJs: false,
    resolveJsonModule: true,
    esModuleInterop: true,
    baseUrl: webRoot,
    paths: { "@/*": ["./src/*"] },
  };
  const program = ts.createProgram({ rootNames: programFiles, options: programOptions });
  const checker = program.getTypeChecker();

  const symbolOfNode = (node) => {
    if (!node) return undefined;
    let sym;
    if (ts.isPropertyAccessExpression(node)) sym = checker.getSymbolAtLocation(node.name);
    else if (ts.isElementAccessExpression(node)) sym = checker.getSymbolAtLocation(node.argumentExpression);
    else sym = checker.getSymbolAtLocation(node);
    if (!sym) return undefined;
    try {
      if (sym.flags & ts.SymbolFlags.Alias) sym = checker.getAliasedSymbol(sym);
    } catch {
      // keep original
    }
    return sym;
  };

  const approvedApiName = (callee) => {
    const target = unwrap(callee);
    if (!target) return null;
    if (!ts.isIdentifier(target) && !ts.isPropertyAccessExpression(target)) return null;
    const sym = symbolOfNode(target);
    if (!sym) return null;
    const decls = sym.getDeclarations() || [];
    const inI18n = decls.some((d) => {
      const f = relPosix(webRoot, d.getSourceFile().fileName);
      return f === "src/i18n/index.ts" || f === "src/i18n/formatters.ts";
    });
    if (!inI18n) return null;
    const symName = sym.getName();
    return KNOWN_I18N_EXPORTS.has(symName) ? symName : null;
  };

  const isNamedCall = (expr, names, moduleRel) => {
    const e = unwrap(expr);
    if (!e || !ts.isCallExpression(e)) return null;
    const callee = unwrap(e.expression);
    const n = ts.isIdentifier(callee) ? callee.text : ts.isPropertyAccessExpression(callee) ? callee.name.text : null;
    if (!n || !names.includes(n)) return null;
    const sym = symbolOfNode(callee);
    const decls = sym?.getDeclarations() || [];
    if (moduleRel) {
      if (decls.some((d) => relPosix(webRoot, d.getSourceFile().fileName) === moduleRel)) return n;
      return null;
    }
    return n;
  };
  const isUseStateCall = (expr) => isNamedCall(expr, ["useState"], null);
  const isApiClientCall = (expr) => {
    const e = unwrap(expr);
    if (!e || !ts.isCallExpression(e)) return false;
    const callee = unwrap(e.expression);
    const sym = symbolOfNode(callee);
    const decls = sym?.getDeclarations() || [];
    return decls.some((d) => relPosix(webRoot, d.getSourceFile().fileName) === "src/lib/api.ts");
  };

  const findAncestor = (node, pred) => {
    let p = node.parent;
    while (p && !pred(p)) p = p.parent;
    return p || null;
  };

  const typeHasRawEnumField = (type, seenTypes = new Set()) => {
    if (!type || seenTypes.has(type)) return false;
    seenTypes.add(type);
    if (typeof type.isUnionOrIntersection === "function" && type.isUnionOrIntersection()) {
      for (const t of type.types) if (typeHasRawEnumField(t, seenTypes)) return true;
    }
    const props = typeof type.getProperties === "function" ? type.getProperties() : [];
    for (const p of props) if (RAW_ENUM_FIELDS.has(p.getName())) return true;
    const apparent = checker.getApparentType ? checker.getApparentType(type) : null;
    if (apparent && apparent !== type && typeHasRawEnumField(apparent, seenTypes)) return true;
    return false;
  };

  // collect assignments (destructuring + ordinary) before classification
  const assignments = new Map();
  const failClosedAssignments = [];
  const addAssignment = (sym, record) => {
    if (!sym) {
      failClosedAssignments.push(record);
      return;
    }
    const list = assignments.get(sym) || [];
    list.push(record);
    assignments.set(sym, list);
  };
  const collectAssignments = (sf, node) => {
    if (ts.isBinaryExpression(node) && node.operatorToken.kind === ts.SyntaxKind.EqualsToken) {
      const left = unwrap(node.left);
      if (ts.isObjectLiteralExpression(left)) {
        for (const prop of left.properties) {
          if (ts.isShorthandPropertyAssignment(prop)) {
            const sym = symbolOfNode(prop.name);
            addAssignment(sym, { kind: "destructure", sourceExpr: node.right, propertyName: prop.name.text, node });
          } else if (ts.isPropertyAssignment(prop)) {
            const pname = nameText(prop.name);
            const target = unwrap(prop.initializer);
            if (pname !== null && ts.isIdentifier(target)) {
              const sym = symbolOfNode(target);
              addAssignment(sym, { kind: "destructure", sourceExpr: node.right, propertyName: pname, node });
            } else {
              failClosedAssignments.push({ kind: "unparsed", node, file: relPosix(webRoot, sf.fileName) });
            }
          } else if (ts.isSpreadAssignment(prop)) {
            failClosedAssignments.push({ kind: "unparsed", node: prop, file: relPosix(webRoot, sf.fileName) });
          }
        }
      } else if (ts.isIdentifier(left)) {
        const sym = symbolOfNode(left);
        addAssignment(sym, { kind: "expr", expr: node.right, node, operator: "=" });
      }
    } else if (
      ts.isBinaryExpression(node) &&
      node.operatorToken.kind === ts.SyntaxKind.PlusEqualsToken &&
      ts.isIdentifier(unwrap(node.left))
    ) {
      const sym = symbolOfNode(unwrap(node.left));
      addAssignment(sym, { kind: "concat", expr: node.right, node, operator: "+=" });
    }
    ts.forEachChild(node, (child) => collectAssignments(sf, child));
  };
  for (const sf of program.getSourceFiles()) {
    if (sf.isDeclarationFile) continue;
    const rel = relPosix(webRoot, sf.fileName);
    if (!rel.startsWith("src/") || rel.startsWith("src/i18n/")) continue;
    collectAssignments(sf, sf);
  }
  for (const fail of failClosedAssignments) {
    const sf = program.getSourceFiles().find((s) => relPosix(webRoot, s.fileName) === fail.file) || null;
    if (sf) violations.push({
      file: fail.file,
      line: sf.getLineAndCharacterOfPosition(fail.node.getStart(sf)).line + 1,
      column: sf.getLineAndCharacterOfPosition(fail.node.getStart(sf)).character + 1,
      rule: "AST-TEXT-3",
      message: "无法静态解析赋值目标/解构来源（fail-closed）",
    });
  }

  const okResult = () => ({ kind: "ok" });
  const unapproved = (detail) => ({ kind: "unapproved", detail });
  const unapprovedString = (detail, declNode) => ({ kind: "unapproved-string", detail, declNode });
  const rawEnum = (detail, declNode) => ({ kind: "raw-enum", detail, declNode });
  const enumOptionsResult = () => ({ kind: "enum-options" });

  const isEnumOptionsCallbackParam = (identifier) => {
    const sym = symbolOfNode(identifier);
    const decls = sym?.getDeclarations() || [];
    for (const decl of decls) {
      if (!ts.isParameter(decl)) continue;
      const fn = decl.parent;
      if (!fn || (!ts.isArrowFunction(fn) && !ts.isFunctionExpression(fn))) continue;
      let p = fn.parent;
      while (p && (ts.isParenthesizedExpression(p) || ts.isAsExpression(p))) p = p.parent;
      if (p && ts.isCallExpression(p) && p.arguments.includes(fn)) {
        const callee = unwrap(p.expression);
        if (
          ts.isPropertyAccessExpression(callee) &&
          (callee.name.text === "map" || callee.name.text === "find" || callee.name.text === "filter" || callee.name.text === "flatMap") &&
          isEnumOptionsDerived(callee.expression)
        ) return true;
      }
    }
    return false;
  };

  const isEnumOptionsDerived = (expr, depth = 0) => {
    const e = unwrap(expr);
    if (!e || depth > 8) return false;
    if (ts.isCallExpression(e)) {
      const callee = unwrap(e.expression);
      if (approvedApiName(callee) === "enumOptions") return true;
      if (
        ts.isPropertyAccessExpression(callee) &&
        ["find", "filter", "slice", "sort", "reverse", "concat", "at"].includes(callee.name.text)
      ) return isEnumOptionsDerived(callee.expression, depth + 1);
      return false;
    }
    if (ts.isElementAccessExpression(e)) return isEnumOptionsDerived(e.expression, depth + 1);
    if (ts.isIdentifier(e)) {
      const sym = symbolOfNode(e);
      for (const decl of sym?.getDeclarations() || []) {
        if (ts.isVariableDeclaration(decl) && decl.initializer) {
          if (isEnumOptionsDerived(decl.initializer, depth + 1)) return true;
        }
      }
      return isEnumOptionsCallbackParam(e);
    }
    return false;
  };

  const findObjectLiteralProperty = (baseExpr, propName) => {
    let base = unwrap(baseExpr);
    if (ts.isPropertyAccessExpression(base) || ts.isElementAccessExpression(base)) return null;
    let obj = null;
    if (ts.isObjectLiteralExpression(base)) obj = base;
    else if (ts.isIdentifier(base)) {
      const sym = symbolOfNode(base);
      for (const decl of sym?.getDeclarations() || []) {
        if (ts.isVariableDeclaration(decl) && decl.initializer) {
          const init = unwrap(decl.initializer);
          if (ts.isObjectLiteralExpression(init)) obj = init;
        }
      }
    }
    if (!obj) return null;
    for (const p of obj.properties) {
      if (ts.isPropertyAssignment(p) && nameText(p.name) === propName) return p;
    }
    return null;
  };

  function classifyBindingElement(decl, depth, seen) {
    const parent = decl.parent;
    const propName = decl.propertyName
      ? nameText(decl.propertyName)
      : ts.isIdentifier(decl.name)
        ? decl.name.text
        : null;
    if (parent && ts.isObjectBindingPattern(parent)) {
      if (propName && RAW_ENUM_FIELDS.has(propName)) return rawEnum(propName, decl);
      const varDecl = findAncestor(parent, ts.isVariableDeclaration);
      if (varDecl && varDecl.initializer) {
        const init = unwrap(varDecl.initializer);
        if (ts.isObjectLiteralExpression(init)) {
          const prop = init.properties.find((p) => ts.isPropertyAssignment(p) && nameText(p.name) === propName);
          if (prop) return classifyExpression(prop.initializer, depth + 1, seen);
          return okResult();
        }
        if (!isUseStateCall(init) && !isApiClientCall(init)) {
          const r = classifyExpression(init, depth + 1, seen);
          if (r.kind !== "ok" && r.kind !== "enum-options") return r;
        }
      }
      return okResult();
    }
    if (parent && ts.isArrayBindingPattern(parent)) {
      const varDecl = findAncestor(parent, ts.isVariableDeclaration);
      if (varDecl && varDecl.initializer) {
        const init = unwrap(varDecl.initializer);
        if (isUseStateCall(init) || isApiClientCall(init)) return okResult();
        const r = classifyExpression(init, depth + 1, seen);
        if (r.kind === "ok" || r.kind === "enum-options") return okResult();
        return r;
      }
      return okResult();
    }
    if (propName && RAW_ENUM_FIELDS.has(propName)) return rawEnum(propName, decl);
    return okResult();
  }

  function classifyVariable(decl, depth, seen) {
    let result = okResult();
    if (decl.initializer) {
      const init = unwrap(decl.initializer);
      if (!ts.isObjectLiteralExpression(init) && !isUseStateCall(init)) {
        const r = classifyExpression(init, depth + 1, seen);
        if (r.kind !== "ok") result = r;
      }
    }
    const sym = symbolOfNode(decl.name);
    const assigns = sym ? assignments.get(sym) || [] : [];
    for (const a of assigns) {
      let r = okResult();
      if (a.kind === "concat") r = unapprovedString("字符串拼接赋值", a.node);
      else if (a.kind === "destructure") {
        if (a.propertyName && RAW_ENUM_FIELDS.has(a.propertyName)) r = rawEnum(a.propertyName, a.node);
        else if (a.sourceExpr) {
          const src = unwrap(a.sourceExpr);
          if (ts.isObjectLiteralExpression(src)) {
            const prop = src.properties.find((p) => ts.isPropertyAssignment(p) && nameText(p.name) === a.propertyName);
            r = prop ? classifyExpression(prop.initializer, depth + 1, seen) : okResult();
          }
        }
      } else {
        r = classifyExpression(a.expr, depth + 1, seen);
      }
      if (r.kind !== "ok") result = r;
    }
    if (!decl.initializer && assigns.length === 0) return unapproved("变量无静态初始化来源");
    return result;
  }

  function classifyIdentifier(node, depth, seen) {
    const sym = symbolOfNode(node);
    if (!sym) return unapproved("无法解析标识符：" + node.text);
    if (seen.has(sym)) return okResult();
    const nextSeen = new Set(seen);
    nextSeen.add(sym);
    const decls = sym.getDeclarations() || [];
    if (decls.length === 0) return unapproved("无法解析标识符声明：" + node.text);
    for (const decl of decls) {
      if (ts.isParameter(decl)) continue;
      if (ts.isBindingElement(decl)) {
        const r = classifyBindingElement(decl, depth + 1, nextSeen);
        if (r.kind !== "ok") return r;
      } else if (ts.isVariableDeclaration(decl)) {
        const r = classifyVariable(decl, depth + 1, nextSeen);
        if (r.kind !== "ok") return r;
      } else if (ts.isPropertyDeclaration(decl) || ts.isPropertySignature(decl) || ts.isMethodSignature(decl)) {
        continue;
      } else if (
        ts.isFunctionDeclaration(decl) || ts.isMethodDeclaration(decl) || ts.isArrowFunction(decl) ||
        ts.isFunctionExpression(decl) || ts.isImportSpecifier(decl) || ts.isEnumMember(decl)
      ) {
        return unapproved("函数/枚举/导入标识符不可作为可见文本：" + node.text);
      }
    }
    return okResult();
  }

  function classifyAccess(node, depth, seen) {
    let propName = null;
    if (ts.isPropertyAccessExpression(node)) propName = node.name.text;
    else if (ts.isElementAccessExpression(node)) {
      const arg = unwrap(node.argumentExpression);
      if (ts.isStringLiteral(arg) || ts.isNoSubstitutionTemplateLiteral(arg)) propName = arg.text;
    }
    if (propName !== null) {
      if (RAW_ENUM_FIELDS.has(propName)) return rawEnum(propName, node);
      if (propName === "label" && (isEnumOptionsDerived(node.expression) || ts.isIdentifier(unwrap(node.expression)) && isEnumOptionsCallbackParam(unwrap(node.expression)))) {
        return okResult();
      }
      const base = classifyExpression(node.expression, depth + 1, seen);
      if (base.kind !== "ok") return base;
      const objProp = findObjectLiteralProperty(node.expression, propName);
      if (objProp) {
        const r = classifyExpression(objProp.initializer, depth + 1, seen);
        if (r.kind !== "ok") return r;
      }
      return okResult();
    }
    if (ts.isElementAccessExpression(node)) {
      const type = checker.getTypeAtLocation(node.expression);
      if (typeHasRawEnumField(type)) return rawEnum("动态索引" , node);
      const base = classifyExpression(node.expression, depth + 1, seen);
      if (base.kind !== "ok") return base;
      return okResult();
    }
    return unapproved("无法解析成员访问");
  }

  const collectReturnExpressions = (body) => {
    if (!body) return [];
    if (!ts.isBlock(body)) return [body];
    const out = [];
    const walk = (n) => {
      if (ts.isReturnStatement(n) && n.expression) out.push(n.expression);
      if (ts.isFunctionLike(n) && n !== body) return;
      ts.forEachChild(n, walk);
    };
    walk(body);
    return out;
  };

  const isMapLikeType = (type) => {
    if (!type) return false;
    const str = checker.typeToString(type);
    return /^(Readonly)?(Map|WeakMap|Set|WeakSet)</.test(str) || /\b(Map|WeakMap|Set|WeakSet)< /.test(str);
  };

  function classifyCall(node, depth, seen) {
    const callee = unwrap(node.expression);
    const apiName = approvedApiName(callee);
    if (apiName) {
      if (apiName === "enumOptions") return enumOptionsResult();
      if (apiName === "hasMessage") return unapproved("内部 API hasMessage 不可用于可见文本");
      if (APPROVED_VISIBLE_CALLS.has(apiName)) return okResult();
      return unapproved("未批准的 i18n API：" + apiName);
    }
    if (isApiClientCall(node)) return okResult();
    if (ts.isPropertyAccessExpression(callee)) {
      const method = callee.name.text;
      // JSON.stringify / Object.entries etc. are technical data serializers.
      const receiver = unwrap(callee.expression);
      if (ts.isIdentifier(receiver) && receiver.text === "JSON" && method === "stringify") {
        for (const arg of node.arguments) {
          const r = classifyExpression(arg, depth, seen);
          if (r.kind !== "ok") return okResult();
        }
        return okResult();
      }
      if (ts.isIdentifier(receiver) && receiver.text === "Object" && ["entries", "keys", "values", "assign", "freeze"].includes(method)) {
        for (const arg of node.arguments) {
          const r = classifyExpression(arg, depth, seen);
          if (r.kind !== "ok") return r;
        }
        return okResult();
      }
      if (ARRAY_METHODS.has(method)) {
        let baseKind = "ok";
        if (isEnumOptionsDerived(callee.expression)) baseKind = "enum-options";
        else {
          const base = classifyExpression(callee.expression, depth, seen);
          if (base.kind !== "ok" && base.kind !== "enum-options") return base;
          baseKind = base.kind === "enum-options" ? "enum-options" : "ok";
        }
        if (method === "map" || method === "flatMap") {
          for (const arg of node.arguments) {
            const fn = unwrap(arg);
            if (ts.isArrowFunction(fn) || ts.isFunctionExpression(fn)) {
              for (const ret of collectReturnExpressions(fn.body)) {
                const r = classifyExpression(ret, depth, seen);
                if (r.kind !== "ok" && r.kind !== "enum-options") return r;
              }
            }
          }
          return okResult();
        }
        if (baseKind === "enum-options") return enumOptionsResult();
        return okResult();
      }
      if ((method === "get" || method === "has") && isMapLikeType(checker.getTypeAtLocation(callee.expression))) {
        const base = classifyExpression(callee.expression, depth, seen);
        if (base.kind !== "ok") return base;
        return okResult();
      }
      return unapproved("未批准的方法调用：." + method);
    }
    if (ts.isIdentifier(callee) && ["String", "Number", "Boolean"].includes(callee.text)) {
      for (const arg of node.arguments) {
        const r = classifyExpression(arg, depth, seen);
        if (r.kind !== "ok") return r;
      }
      return okResult();
    }
    if (isUseStateCall(node)) return okResult();
    return unapproved("未批准的函数调用");
  }

  function classifyExpression(rawExpr, depth, seen) {
    if (depth > 40) return unapproved("来源追踪超过深度上限");
    const expr = unwrap(rawExpr);
    if (!expr) return unapproved("空表达式");
    if (ts.isStringLiteral(expr) || ts.isNoSubstitutionTemplateLiteral(expr) || ts.isTemplateExpression(expr)) {
      if (ts.isStringLiteral(expr) && expr.text === "") return okResult();
      return unapprovedString("字符串/模板字面量", expr);
    }
    if (ts.isNumericLiteral(expr) || expr.kind === ts.SyntaxKind.TrueKeyword || expr.kind === ts.SyntaxKind.FalseKeyword ||
        expr.kind === ts.SyntaxKind.NullKeyword) {
      return okResult();
    }
    if (ts.isJsxElement(expr) || ts.isJsxSelfClosingElement(expr) || ts.isJsxFragment(expr)) return okResult();
    if (ts.isIdentifier(expr)) return classifyIdentifier(expr, depth, seen);
    if (ts.isPropertyAccessExpression(expr) || ts.isElementAccessExpression(expr)) return classifyAccess(expr, depth, seen);
    if (ts.isCallExpression(expr)) return classifyCall(expr, depth, seen);
    if (ts.isConditionalExpression(expr)) {
      const a = classifyExpression(expr.whenTrue, depth + 1, seen);
      if (a.kind !== "ok") return a;
      const b = classifyExpression(expr.whenFalse, depth + 1, seen);
      if (b.kind !== "ok") return b;
      return okResult();
    }
    if (ts.isBinaryExpression(expr)) {
      const op = expr.operatorToken.kind;
      if (op === ts.SyntaxKind.AmpersandAmpersandToken || op === ts.SyntaxKind.BarBarToken || op === ts.SyntaxKind.QuestionQuestionToken) {
        const a = classifyExpression(expr.left, depth + 1, seen);
        if (a.kind !== "ok") return a;
        const b = classifyExpression(expr.right, depth + 1, seen);
        if (b.kind !== "ok") return b;
        return okResult();
      }
      if (op === ts.SyntaxKind.PlusToken) return unapprovedString("字符串拼接", expr);
      return unapproved("未批准的二元表达式");
    }
    if (ts.isArrayLiteralExpression(expr)) {
      for (const el of expr.elements) {
        if (ts.isSpreadElement(el)) continue;
        const r = classifyExpression(el, depth + 1, seen);
        if (r.kind !== "ok") return r;
      }
      return okResult();
    }
    if (ts.isAwaitExpression(expr)) return classifyExpression(expr.expression, depth + 1, seen);
    if (ts.isNewExpression(expr)) {
      const callee = unwrap(expr.expression);
      if (ts.isIdentifier(callee) && ["Map", "Set", "WeakMap", "WeakSet", "Array"].includes(callee.text)) return okResult();
      return unapproved("未批准的构造调用");
    }
    if (ts.isObjectLiteralExpression(expr)) return okResult();
    return unapproved("未批准的表达式类型：" + ts.SyntaxKind[expr.kind]);
  }

  for (const file of scannedFiles) {
    const relFile = relPosix(webRoot, file);
    const sf = program.getSourceFile(file) || program.getSourceFiles().find((s) => resolve(s.fileName) === resolve(file));
    if (!sf) continue;

    // AST-STR-1: CJK literals anywhere in source (comments excluded by AST)
    const visitStrings = (node) => {
      if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) {
        if (CJK_RE.test(node.text)) {
          reportAt(relFile, sf, node, "AST-STR-1", "硬编码中文字符串字面量：" + node.text.slice(0, 24));
        }
      } else if (ts.isTemplateExpression(node)) {
        if (CJK_RE.test(node.head.text)) reportAt(relFile, sf, node.head, "AST-STR-1", "硬编码中文模板字面量");
        for (const span of node.templateSpans) {
          if (CJK_RE.test(span.literal.text)) reportAt(relFile, sf, span.literal, "AST-STR-1", "硬编码中文模板字面量");
        }
      }
      ts.forEachChild(node, visitStrings);
    };
    visitStrings(sf);

    const validateTCall = (node) => {
      const args = node.arguments;
      if (args.length === 0) {
        reportAt(relFile, sf, node, "AST-KEY-1", "t() 缺少静态消息键");
        return;
      }
      const keyArg = unwrap(args[0]);
      if (!ts.isStringLiteral(keyArg)) {
        reportAt(relFile, sf, args[0], "AST-KEY-1", "t() 第一参数必须是静态字符串字面量键");
        return;
      }
      const key = keyArg.text;
      if (!messageKeys.has(key)) {
        reportAt(relFile, sf, keyArg, "AST-KEY-1", "消息键不在目录中：" + key);
        return;
      }
      const expected = placeholdersByKey.get(key) || new Set();
      if (expected.size === 0) {
        if (args.length > 1) reportAt(relFile, sf, args[1], "AST-CALL-1", "无占位符消息不得传第二参数");
        return;
      }
      if (args.length < 2) {
        reportAt(relFile, sf, node, "AST-CALL-1", "缺少占位符参数：" + [...expected].join(","));
        return;
      }
      const params = unwrap(args[1]);
      if (!ts.isObjectLiteralExpression(params)) {
        reportAt(relFile, sf, args[1], "AST-CALL-1", "占位符参数必须是对象字面量");
        return;
      }
      const present = new Set();
      for (const p of params.properties) {
        if (ts.isSpreadAssignment(p)) {
          reportAt(relFile, sf, p, "AST-CALL-1", "占位符参数不允许展开");
          continue;
        }
        let pname = null;
        if (ts.isShorthandPropertyAssignment(p)) pname = p.name.text;
        else if (ts.isPropertyAssignment(p)) pname = nameText(p.name);
        if (pname === null) {
          reportAt(relFile, sf, p, "AST-CALL-1", "参数名必须静态");
          continue;
        }
        if (present.has(pname)) reportAt(relFile, sf, p, "AST-CALL-1", "重复参数：" + pname);
        present.add(pname);
        if (!expected.has(pname)) reportAt(relFile, sf, p, "AST-CALL-1", "多余占位符参数：" + pname);
        if (ts.isPropertyAssignment(p)) {
          const v = unwrap(p.initializer);
          if ((ts.isStringLiteral(v) || ts.isNoSubstitutionTemplateLiteral(v)) && v.text === "") {
            reportAt(relFile, sf, p, "AST-CALL-1", "占位符参数值不得为空字符串");
          }
        }
      }
      for (const name of expected) {
        if (!present.has(name)) reportAt(relFile, sf, params, "AST-CALL-1", "缺少占位符参数：" + name);
      }
      if (args.length > 2) reportAt(relFile, sf, args[2], "AST-CALL-1", "多余参数");
    };

    const validateEnumApiCall = (node, name) => {
      const args = node.arguments;
      if (args.length === 0) {
        reportAt(relFile, sf, node, "AST-KEY-2", name + "() 缺少枚举组参数");
        return;
      }
      const g = unwrap(args[0]);
      if (!ts.isStringLiteral(g)) {
        reportAt(relFile, sf, args[0], "AST-KEY-2", name + "() 第一参数必须是静态枚举组字面量");
        return;
      }
      if (!enumGroups.has(g.text)) {
        reportAt(relFile, sf, g, "AST-KEY-2", "枚举组不在目录中：" + g.text);
      }
    };

    const reportClassifyResult = (node, res) => {
      if (res.kind === "ok") return;
      if (res.kind === "enum-options") {
        reportAt(relFile, sf, node, "AST-TEXT-1", "enumOptions(...) 结果必须取 .label 项后渲染");
        return;
      }
      if (res.kind === "raw-enum") {
        let extra = "";
        if (res.declNode) {
          const dpos = res.declNode.getSourceFile().getLineAndCharacterOfPosition(res.declNode.getStart(res.declNode.getSourceFile()));
          extra = "（来源 " + relPosix(webRoot, res.declNode.getSourceFile().fileName) + ":" + (dpos.line + 1) + ":" + (dpos.character + 1) + "）";
        }
        reportAt(relFile, sf, node, "AST-TEXT-3", "原始枚举字段 " + res.detail + " 未使用 enumLabel(...) 包装" + extra);
        return;
      }
      if (res.kind === "unapproved-string") {
        let extra = "";
        if (res.declNode && res.declNode.getSourceFile() !== sf) {
          const dsf = res.declNode.getSourceFile();
          const dpos = dsf.getLineAndCharacterOfPosition(res.declNode.getStart(dsf));
          extra = "（来源 " + relPosix(webRoot, dsf.fileName) + ":" + (dpos.line + 1) + ":" + (dpos.character + 1) + "）";
        }
        reportAt(relFile, sf, node, "AST-TEXT-2", "未批准字符串变量/常量进入可见文本" + extra);
        return;
      }
      reportAt(relFile, sf, node, "AST-TEXT-1", "可见文本来源未批准：" + (res.detail || "unknown"));
    };

    const checkVisibleExpression = (rawExpr, position) => {
      const expr = unwrap(rawExpr);
      if (!expr) return;
      if (ts.isStringLiteral(expr) || ts.isNoSubstitutionTemplateLiteral(expr) || ts.isTemplateExpression(expr)) {
        const text = ts.isTemplateExpression(expr) ? expr.getText(sf) : expr.text;
        if (text.trim() === "") return;
        if (PUNCT_ONLY_RE.test(text)) return;
        if (position === "attr") {
          reportAt(relFile, sf, expr, "AST-JSX-2", "可见属性不得使用字符串/模板字面量");
        } else {
          reportAt(relFile, sf, expr, "AST-JSX-3", "JSX 可见子节点不得直接使用字符串/模板字面量");
        }
        return;
      }
      if (ts.isConditionalExpression(expr)) {
        checkVisibleExpression(expr.whenTrue, position);
        checkVisibleExpression(expr.whenFalse, position);
        return;
      }
      if (ts.isBinaryExpression(expr)) {
        const op = expr.operatorToken.kind;
        if (op === ts.SyntaxKind.AmpersandAmpersandToken || op === ts.SyntaxKind.BarBarToken || op === ts.SyntaxKind.QuestionQuestionToken) {
          checkVisibleExpression(expr.left, position);
          checkVisibleExpression(expr.right, position);
          return;
        }
      }
      if (ts.isArrayLiteralExpression(expr)) {
        for (const el of expr.elements) {
          if (ts.isSpreadElement(el)) continue;
          checkVisibleExpression(el, position);
        }
        return;
      }
      if (ts.isJsxElement(expr) || ts.isJsxSelfClosingElement(expr) || ts.isJsxFragment(expr)) return;
      const res = classifyExpression(expr, 0, new Set());
      reportClassifyResult(expr, res);
    };

    const visit = (node) => {
      if (ts.isCallExpression(node)) {
        const callee = unwrap(node.expression);
        const apiName = approvedApiName(callee);
        if (apiName === "t") validateTCall(node);
        else if (apiName === "enumLabel" || apiName === "enumOptions") validateEnumApiCall(node, apiName);
      }
      if (ts.isJsxText(node)) {
        const text = node.getText(sf);
        if (text.trim() !== "") {
          reportAt(relFile, sf, node, "AST-JSX-1", "JSX 硬编码文本：" + text.trim().slice(0, 24));
        }
      }
      if (ts.isJsxAttribute(node)) {
        const attrName = node.name.getText(sf);
        const init = node.initializer;
        if (init && VISIBLE_ATTRS.has(attrName)) {
          if (ts.isStringLiteral(init)) {
            if (init.text.trim() !== "" && !PUNCT_ONLY_RE.test(init.text)) {
              reportAt(relFile, sf, init, "AST-JSX-2", "可见属性 " + attrName + " 不得使用硬编码字符串");
            }
          } else if (ts.isJsxExpression(init) && init.expression) {
            checkVisibleExpression(init.expression, "attr");
          }
        }
      }
      if (ts.isJsxExpression(node) && node.parent && (ts.isJsxElement(node.parent) || ts.isJsxFragment(node.parent))) {
        if (node.expression) {
          const e = unwrap(node.expression);
          if (ts.isStringLiteral(e) || ts.isNoSubstitutionTemplateLiteral(e) || ts.isTemplateExpression(e)) {
            const text = ts.isTemplateExpression(e) ? e.getText(sf) : e.text;
            if (text.trim() !== "") {
              reportAt(relFile, sf, node, "AST-JSX-3", "JSX 可见子节点不得直接使用字符串/模板字面量");
            }
          } else {
            checkVisibleExpression(e, "child");
          }
        }
      }
      if (ts.isImportDeclaration(node)) {
        const spec = node.moduleSpecifier;
        if (ts.isStringLiteral(spec)) {
          const text = spec.text;
          if (text.startsWith("@/i18n/") || text.includes("/i18n/messages") || text.endsWith("zh-CN.json")) {
            reportAt(relFile, sf, spec, "AST-IMP-1", "禁止直接导入 i18n 内部模块/JSON 目录：" + text);
          }
        }
        const clause = node.importClause;
        if (clause && clause.namedBindings && ts.isNamedImports(clause.namedBindings)) {
          for (const el of clause.namedBindings.elements) {
            if ((el.propertyName || el.name).text === "hasMessage") {
              reportAt(relFile, sf, el.name, "AST-IMP-1", "组件不得导入内部函数 hasMessage");
            }
          }
        }
        if (clause && clause.name && clause.name.text === "hasMessage") {
          reportAt(relFile, sf, clause.name, "AST-IMP-1", "组件不得导入内部函数 hasMessage");
        }
      }
      if (ts.isJsxAttribute(node) && node.name.getText(sf) === "dangerouslySetInnerHTML") {
        reportAt(relFile, sf, node.name, "AST-IMP-1", "禁止 dangerouslySetInnerHTML");
      }
      ts.forEachChild(node, visit);
    };
    visit(sf);
  }

  violations.sort((a, b) => {
    if (a.file !== b.file) return a.file < b.file ? -1 : 1;
    if (a.line !== b.line) return a.line - b.line;
    if (a.column !== b.column) return a.column - b.column;
    return a.rule < b.rule ? -1 : a.rule > b.rule ? 1 : 0;
  });

  return { filesScanned: scannedFiles.length, violations };
}

function main() {
  const args = process.argv.slice(2);
  let json = false;
  let webRoot = DEFAULT_WEB_ROOT;
  for (let i = 0; i < args.length; i += 1) {
    if (args[i] === "--json") json = true;
    else if (args[i] === "--root" && args[i + 1]) {
      webRoot = args[i + 1];
      i += 1;
    } else {
      console.error("unknown argument: " + args[i]);
      process.exit(2);
    }
  }
  try {
    const result = checkI18n({ webRoot });
    if (json) {
      process.stdout.write(JSON.stringify(result, null, 2) + "\n");
    } else {
      let current = null;
      for (const v of result.violations) {
        if (v.file !== current) {
          current = v.file;
          process.stdout.write(v.file + "\n");
        }
        process.stdout.write("  " + v.line + ":" + v.column + " [" + v.rule + "] " + v.message + "\n");
      }
      process.stdout.write("scanned " + result.filesScanned + " files, " + result.violations.length + " violations\n");
    }
    process.exit(result.violations.length === 0 ? 0 : 1);
  } catch (err) {
    console.error("check-i18n execution error: " + (err && err.stack ? err.stack : String(err)));
    process.exit(2);
  }
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  main();
}
