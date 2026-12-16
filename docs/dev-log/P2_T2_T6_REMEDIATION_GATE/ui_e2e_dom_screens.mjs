// P2 remediation browser DOM verification + screenshots over CDP (no deps).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const gateDir = path.dirname(fileURLToPath(import.meta.url));
const logPath = path.join(gateDir, "ui_e2e_checks.log");
const shotDir = path.join(gateDir, "screenshots");
fs.mkdirSync(shotDir, { recursive: true });
const lines = [];
function log(line) {
  lines.push(line);
  console.log(line);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function getPageTarget() {
  for (let i = 0; i < 50; i++) {
    try {
      const resp = await fetch("http://127.0.0.1:9222/json/list");
      const targets = await resp.json();
      const page = targets.find((t) => t.type === "page" && t.url.includes("127.0.0.1:3000"));
      if (page) return page;
    } catch {}
    await sleep(250);
  }
  throw new Error("Chrome CDP page target not found on port 9222");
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
    const result = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text || "Runtime.evaluate failed");
    return result.result.value;
  }
  async function waitForText(text, timeoutMs = 15000) {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      const body = await evaluate("document.body ? document.body.innerText : ''");
      if (typeof body === "string" && body.includes(text)) return true;
      await sleep(150);
    }
    return false;
  }
  async function capture(name, params = {}) {
    const res = await send("Page.captureScreenshot", { format: "png", ...params });
    fs.writeFileSync(path.join(shotDir, name), Buffer.from(res.data, "base64"));
  }
  const steps = [
    { tab: "projects", texts: ["求职竞争力工作台 · P2 演示", "新建项目"], expect: "project list + create panel rendered" },
    { tab: "repositories", texts: ["career-workbench", "campus-market", "当前项目关联仓库"], expect: "linked repositories visible" },
    { tab: "snapshots", texts: ["文件元数据", "不展示 Blob 内容"], expect: "snapshot import form + file metadata visible" },
    { tab: "evidence", texts: ["架构设计说明", "Git 元数据", "Agent 报告", "用户声明"], expect: "evidence registry with provenance badges" },
    { tab: "audits", texts: ["Fixture/Rule", "待审阅（未确认）", "不是最终确认档案"], expect: "unconfirmed audit clearly not final" },
    { tab: "contributions", texts: ["后端 API 与证据存储（最终版）", "用户声明"], expect: "contribution history v2 visible" },
    { tab: "dossier", texts: ["Engineering Practice Dossier", "最新确认档案 v2", "Fixture/Rule", "Git 元数据：1"], expect: "dossier partitions + confirmed audit visible" },
  ];
  let failed = 0;
  for (const step of steps) {
    try {
      const clicked = await evaluate(
        "(() => { const el = document.querySelector('[data-testid=\"tab-" + step.tab + "\"]'); if (!el) return false; el.click(); return true; })()",
      );
      if (!clicked) throw new Error("tab button not found: " + step.tab);
      await sleep(700);
      await evaluate("window.scrollTo(0, 0); true");
      for (const text of step.texts) {
        const ok = await waitForText(text, 15000);
        if (!ok) throw new Error("missing text: " + text);
      }
      await capture(step.tab + ".png");
      if (step.tab === "dossier") {
        try {
          await capture("dossier_full.png", { captureBeyondViewport: true });
        } catch (err) {
          log("WARN dossier_full screenshot failed: " + (err instanceof Error ? err.message : String(err)));
        }
      }
      log("PASS " + step.tab + " tab: " + step.expect);
    } catch (error) {
      failed += 1;
      log("FAIL " + step.tab + " tab: " + (error instanceof Error ? error.message : String(error)));
    }
  }
  log(failed === 0 ? "UI DOM CHECK ALL PASSED (7/7)" : "UI DOM CHECK FAILED (" + failed + ")");
  fs.writeFileSync(logPath, lines.join("\n") + "\n", "utf8");
  ws.close();
  process.exit(failed === 0 ? 0 : 1);
}

main().catch((error) => {
  log("FATAL " + (error instanceof Error ? error.stack : String(error)));
  fs.writeFileSync(logPath, lines.join("\n") + "\n", "utf8");
  process.exit(1);
});
