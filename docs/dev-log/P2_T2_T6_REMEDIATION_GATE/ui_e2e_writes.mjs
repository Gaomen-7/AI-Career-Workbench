// P2 final-acceptance remediation: minimal browser WRITE E2E + dossier
// truncation UI state verification over Chrome DevTools Protocol.
// No new dependencies/frameworks: Node built-in fetch + WebSocket + CDP.

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const gateDir = path.dirname(fileURLToPath(import.meta.url));
const logPath = path.join(gateDir, "ui_e2e_writes.log");
const lines = [];
function log(line) {
  lines.push(line);
  console.log(line);
}
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const API = "http://127.0.0.1:8000/api/v1";

async function getPageTarget() {
  for (let i = 0; i < 50; i++) {
    try {
      const resp = await fetch("http://127.0.0.1:9222/json/list");
      const targets = await resp.json();
      const page = targets.find(
        (t) => t.type === "page" && t.url.includes("127.0.0.1:3000"),
      );
      if (page) return page;
    } catch {
      // not ready yet
    }
    await sleep(200);
  }
  throw new Error("Chrome CDP page target not found on port 9222");
}

async function apiGet(urlPath) {
  const resp = await fetch(API + urlPath);
  if (!resp.ok) throw new Error("API GET " + urlPath + " -> " + resp.status);
  return resp.json();
}

async function main() {
  const target = await getPageTarget();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve);
    ws.addEventListener("error", reject);
  });
  let nextId = 1;
  const pending = new Map();
  ws.addEventListener("message", (event) => {
    const msg = JSON.parse(event.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolve(msg.result);
    }
  });
  function send(method, params = {}) {
    const id = nextId++;
    return new Promise((resolve, reject) => {
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async function evaluate(expression) {
    const result = await send("Runtime.evaluate", {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    if (result.exceptionDetails) {
      throw new Error(result.exceptionDetails.text || "Runtime.evaluate failed");
    }
    return result.result.value;
  }
  async function waitForText(text, timeoutMs = 15000) {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      const body = await evaluate("document.body ? document.body.innerText : ''");
      if (typeof body === "string" && body.includes(text)) return true;
      await sleep(150);
    }
    throw new Error("timeout waiting for text: " + text);
  }
  async function waitForExpr(expression, label, timeoutMs = 20000) {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      try {
        const value = await evaluate(expression);
        if (value) return value;
      } catch {
        // page may be navigating/reloading
      }
      await sleep(200);
    }
    throw new Error("timeout waiting for " + label);
  }
  async function clickTestId(testId) {
    const ok = await evaluate(
      "(() => { const el = document.querySelector('[data-testid=\"" + testId + "\"]'); if (!el) return false; el.click(); return true; })()",
    );
    if (!ok) throw new Error("element not found: " + testId);
    await sleep(350);
  }
  async function setValue(testId, value) {
    const expr =
      "(() => { const el = document.querySelector('[data-testid=\"" + testId + "\"]'); if (!el) return false; " +
      "const proto = el.tagName === 'TEXTAREA' ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype; " +
      "const setter = Object.getOwnPropertyDescriptor(proto, 'value').set; " +
      "setter.call(el, " + JSON.stringify(value) + "); " +
      "el.dispatchEvent(new Event('input', { bubbles: true })); return true; })()";
    const ok = await evaluate(expr);
    if (!ok) throw new Error("input not found: " + testId);
    await sleep(120);
  }
  async function textOfTestId(testId) {
    return evaluate(
      "(() => { const el = document.querySelector('[data-testid=\"" + testId + "\"]'); return el ? el.innerText : null; })()",
    );
  }

  const checks = [];
  async function step(name, fn, expect) {
    try {
      await fn();
      checks.push({ ok: true });
      log("PASS " + name + ": " + expect);
    } catch (error) {
      checks.push({ ok: false });
      log("FAIL " + name + ": " + (error instanceof Error ? error.message : String(error)));
    }
  }

  const stamp = Date.now();
  const projectName = "UI写入验收-" + stamp;
  const evidenceTitle = "浏览器写入证据-" + stamp;
  let createdProject = null;

  await step(
    "browser create project via form",
    async () => {
      await clickTestId("tab-projects");
      await waitForText("新建项目");
      await setValue("project-name-input", projectName);
      await clickTestId("project-create-button");
      await waitForText(projectName, 20000);
      for (let i = 0; i < 60; i++) {
        const list = await apiGet("/projects?limit=200");
        const found = (list.items || []).find((p) => p.name === projectName);
        if (found) {
          createdProject = found;
          break;
        }
        await sleep(200);
      }
      if (!createdProject) throw new Error("created project not found via API");
      await waitForExpr(
        "new URL(location.href).searchParams.get('project') === " + JSON.stringify(createdProject.id),
        "selected project id in URL",
      );
    },
    "project persisted via POST /projects and selected in UI",
  );

  await step(
    "browser declare evidence via form",
    async () => {
      if (!createdProject) throw new Error("project missing");
      await clickTestId("tab-evidence");
      await waitForText("登记用户声明证据");
      await setValue("evidence-title-input", evidenceTitle);
      await setValue("evidence-source-ref-input", "ui-e2e/design.md");
      await clickTestId("evidence-declare-button");
      await waitForText("已创建用户声明证据", 20000);
      await waitForText(evidenceTitle, 20000);
      const listing = await apiGet("/projects/" + createdProject.id + "/evidence?limit=200");
      const item = (listing.items || []).find((e) => e.title === evidenceTitle);
      if (!item) throw new Error("declared evidence not found via API");
      if (item.source_type !== "user_declared") throw new Error("bad source_type " + item.source_type);
      if (item.verification_status !== "unverified") throw new Error("bad verification_status " + item.verification_status);
      if (item.source_reference !== "ui-e2e/design.md") throw new Error("bad source_reference");
    },
    "evidence persisted via POST /evidence as user_declared/unverified",
  );

  await step(
    "dossier truncation UI states are distinguished",
    async () => {
      if (!createdProject) throw new Error("project missing");
      const nowIso = new Date().toISOString();
      const stub = {
        project: {
          id: createdProject.id,
          name: createdProject.name,
          goal: null,
          description: null,
          tech_stack: [],
          status: "active",
          created_at: nowIso,
          updated_at: nowIso,
        },
        repositories: [],
        snapshots: [],
        evidence: {
          items: [],
          total_count: 0,
          source_type_counts: {
            git_metadata: 0,
            system_verified: 0,
            agent_reported: 0,
            user_declared: 0,
            user_uploaded: 0,
          },
          pagination: {
            endpoint: "/api/v1/projects/" + createdProject.id + "/evidence",
            limit: 200,
            offset: 0,
          },
        },
        audit: { latest_confirmed: null, history: [] },
        contributions: { latest: null, history: [] },
        truncation: {
          snapshots: true,
          evidence: true,
          audit: true,
          contributions: true,
          repositories: true,
          policy: "p2-dossier-truncation-v1",
        },
      };
      const install =
        "(() => { window.__acwOriginalFetch = window.fetch; const body = " +
        JSON.stringify(stub) +
        "; window.fetch = function(input, init) { const url = typeof input === 'string' ? input : (input && input.url) || ''; " +
        "if (url.includes('/dossier')) { return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } })); } " +
        "return window.__acwOriginalFetch.apply(this, arguments); }; return true; })()";
      await evaluate(install);
      await clickTestId("tab-dossier");
      await waitForText("截断分区不代表数据为空", 20000);
      await waitForExpr(
        "document.querySelector('[data-testid=\"dossier-truncation-summary\"]') !== null",
        "global truncation summary",
      );
      const auditNotice = await textOfTestId("dossier-audit-truncated-notice");
      if (!auditNotice || !auditNotice.includes("不代表没有已确认审计")) {
        throw new Error("audit truncation notice missing: " + auditNotice);
      }
      const contribNotice = await textOfTestId("dossier-contributions-truncated-notice");
      if (!contribNotice || !contribNotice.includes("不代表没有贡献声明")) {
        throw new Error("contribution truncation notice missing: " + contribNotice);
      }
      const repoNotice = await textOfTestId("dossier-repositories-truncated-notice");
      if (!repoNotice || !repoNotice.includes("不代表未关联其他仓库")) {
        throw new Error("repository truncation notice missing: " + repoNotice);
      }
      const auditPanel = await textOfTestId("dossier-audit-panel");
      if (!auditPanel || auditPanel.includes("尚无已确认审计档案")) {
        throw new Error("truncated audit panel wrongly claims no confirmed audit exists");
      }
      await evaluate(
        "(() => { if (window.__acwOriginalFetch) { window.fetch = window.__acwOriginalFetch; delete window.__acwOriginalFetch; } return true; })()",
      );
    },
    "truncated partitions explicitly warn that absence is not proof of no data",
  );

  const failed = checks.filter((c) => !c.ok).length;
  log(failed === 0 ? "UI WRITE/TRUNCATION E2E ALL PASSED" : "UI WRITE/TRUNCATION E2E FAILED (" + failed + ")");
  fs.writeFileSync(logPath, lines.join("\n") + "\n", "utf8");
  ws.close();
  process.exit(failed === 0 ? 0 : 1);
}

main().catch((error) => {
  log("FATAL " + (error instanceof Error ? error.stack : String(error)));
  fs.writeFileSync(logPath, lines.join("\n") + "\n", "utf8");
  process.exit(1);
});
