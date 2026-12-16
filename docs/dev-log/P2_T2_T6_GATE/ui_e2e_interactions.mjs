// P2-T6 UI interaction E2E over Chrome DevTools Protocol (no extra deps).
// Requires Chrome/Edge already launched with --remote-debugging-port=9222 and
// the workspace URL open. Clicks tab controls like a user and verifies rendered text.

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const gateDir = path.dirname(fileURLToPath(import.meta.url));
const logPath = path.join(gateDir, "ui_e2e_interactions.log");
const lines = [];
function log(line) {
  lines.push(line);
  console.log(line);
}
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function getPageTarget() {
  for (let i = 0; i < 50; i++) {
    try {
      const resp = await fetch("http://127.0.0.1:9222/json/list");
      const targets = await resp.json();
      const page = targets.find((t) => t.type === "page" && t.url.includes("127.0.0.1:3000"));
      if (page) return page;
    } catch {
      // not ready yet
    }
    await sleep(200);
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
    return false;
  }
  async function clickTab(tab) {
    const clicked = await evaluate(
      `(() => { const el = document.querySelector('[data-testid="tab-${tab}"]'); if (!el) return false; el.click(); return true; })()`,
    );
    if (!clicked) throw new Error(`tab button not found: ${tab}`);
    await sleep(600);
  }

  const steps = [
    {
      name: "initial load (projects tab)",
      check: async () => (await waitForText("求职竞争力工作台 · P2 演示")) && (await waitForText("新建项目")),
      expect: "project list + create panel rendered",
    },
    {
      name: "click repositories tab",
      check: async () => {
        await clickTab("repositories");
        return (
          (await waitForText("career-workbench")) &&
          (await waitForText("campus-market")) &&
          (await waitForText("当前项目关联仓库"))
        );
      },
      expect: "linked repositories visible",
    },
    {
      name: "click snapshots tab",
      check: async () => {
        await clickTab("snapshots");
        return (await waitForText("文件元数据")) && (await waitForText("不展示 Blob 内容"));
      },
      expect: "snapshot import form + snapshot detail/file metadata visible",
    },
    {
      name: "click evidence tab",
      check: async () => {
        await clickTab("evidence");
        return (
          (await waitForText("架构设计说明")) &&
          (await waitForText("Git 元数据")) &&
          (await waitForText("Agent 报告")) &&
          (await waitForText("用户声明"))
        );
      },
      expect: "evidence registry with distinct provenance badges",
    },
    {
      name: "click audits tab",
      check: async () => {
        await clickTab("audits");
        return (
          (await waitForText("Fixture/Rule")) &&
          (await waitForText("待审阅（未确认）")) &&
          (await waitForText("不是最终确认档案"))
        );
      },
      expect: "unconfirmed audit review clearly not shown as final dossier",
    },
    {
      name: "click contributions tab",
      check: async () => {
        await clickTab("contributions");
        return (
          (await waitForText("后端 API 与证据存储（最终版）")) &&
          (await waitForText("用户声明"))
        );
      },
      expect: "contribution declaration history v2 visible",
    },
    {
      name: "click dossier tab",
      check: async () => {
        await clickTab("dossier");
        return (
          (await waitForText("Engineering Practice Dossier")) &&
          (await waitForText("最新确认档案 v2")) &&
          (await waitForText("Fixture/Rule")) &&
          (await waitForText("Git 元数据：1"))
        );
      },
      expect: "dossier partitions, latest confirmed audit and provenance counts visible",
    },
  ];

  let failed = 0;
  for (const step of steps) {
    let passed = false;
    try {
      passed = Boolean(await step.check());
    } catch (error) {
      log(`FAIL ${step.name}: ${error instanceof Error ? error.message : String(error)}`);
      failed += 1;
      continue;
    }
    if (passed) log(`PASS ${step.name}: ${step.expect}`);
    else {
      log(`FAIL ${step.name}: expected ${step.expect}`);
      failed += 1;
    }
  }
  log(failed === 0 ? "UI INTERACTION E2E ALL PASSED" : `UI INTERACTION E2E FAILED (${failed})`);
  fs.writeFileSync(logPath, lines.join("\n") + "\n", "utf8");
  ws.close();
  process.exit(failed === 0 ? 0 : 1);
}

main().catch((error) => {
  log(`FATAL ${error instanceof Error ? error.stack : String(error)}`);
  fs.writeFileSync(logPath, lines.join("\n") + "\n", "utf8");
  process.exit(1);
});
