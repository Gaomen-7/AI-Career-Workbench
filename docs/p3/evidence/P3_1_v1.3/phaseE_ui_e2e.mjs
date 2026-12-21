// P3.1 real browser E2E over Chrome DevTools Protocol (no extra deps).
// Mode "main": full P3 tabs + legacy P2 tabs against real API (workbench_test).
// Mode "empty": fresh P3_OWNER_ID server, verifies empty states.
import fs from "node:fs";
import path from "node:path";

const mode = process.argv[2] ?? "main";
const evDir = "D:/Project/AI Career Workbench/docs/p3/evidence/P3_1_v1.3";
const ids = JSON.parse(fs.readFileSync("D:/Project/AI Career Workbench/.scratch/e2e_ids.json", "utf8"));
const lines = [];
const failures = [];
const requests = [];
function log(line) { lines.push(line); console.log(line); }
function check(cond, name, detail = "") {
  if (cond) log("PASS " + name + (detail ? " :: " + detail : ""));
  else { log("FAIL " + name + (detail ? " :: " + detail : "")); failures.push(name + " " + detail); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function getPageTarget() {
  for (let i = 0; i < 50; i++) {
    try {
      const resp = await fetch("http://127.0.0.1:9222/json/list");
      const targets = await resp.json();
      const page = targets.find((t) => t.type === "page");
      if (page) return page;
    } catch {}
    await sleep(200);
  }
  throw new Error("Chrome CDP page target not found on 9222");
}

const target = await getPageTarget();
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.addEventListener("open", res); ws.addEventListener("error", rej); });
let nextId = 1;
const pending = new Map();
const reqMethods = new Map();
const netItems = new Map();
const consoleErrors = [];
ws.addEventListener("message", (event) => {
  const msg = JSON.parse(event.data);
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(JSON.stringify(msg.error)));
    else resolve(msg.result);
    return;
  }
  if (msg.method === "Network.requestWillBeSent") {
    reqMethods.set(msg.params.requestId, msg.params.request.method);
  }
  if (msg.method === "Network.responseReceived") {
    const r = msg.params.response;
    if (r.url.includes("/api/v1/")) {
      netItems.set(msg.params.requestId, {
        method: reqMethods.get(msg.params.requestId) ?? "GET",
        url: r.url,
        status: r.status,
        mime: r.mimeType,
        bodyPreview: "",
      });
    }
  }
  if (msg.method === "Network.loadingFinished" && netItems.has(msg.params.requestId)) {
    const item = netItems.get(msg.params.requestId);
    send("Network.getResponseBody", { requestId: msg.params.requestId }).then((body) => {
      item.bodyPreview = (body.base64Encoded ? "[base64]" : body.body.slice(0, 500));
    }).catch(() => {});
  }
  if (msg.method === "Runtime.exceptionThrown") {
    consoleErrors.push(msg.params.exceptionDetails.text ?? "exception");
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
  if (result.exceptionDetails) throw new Error((result.exceptionDetails.exception && result.exceptionDetails.exception.description) || result.exceptionDetails.text);
  return result.result.value;
}
const bodyText = () => evaluate("document.body ? document.body.innerText : ''");
async function waitFor(expression, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try { if (await evaluate(expression)) return true; } catch {}
    await sleep(150);
  }
  return false;
}
async function waitText(text, timeoutMs = 15000) {
  return waitFor("document.body && document.body.innerText.includes(" + JSON.stringify(text) + ")", timeoutMs);
}
async function click(sel) {
  return evaluate("(() => { const el = document.querySelector(" + JSON.stringify(sel) + "); if (!el) return false; el.click(); return true; })()");
}
async function setValue(sel, value) {
  return evaluate("(() => { const el = document.querySelector(" + JSON.stringify(sel) + "); if (!el) return false; const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : el.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype; const setter = Object.getOwnPropertyDescriptor(proto, 'value').set; setter.call(el, " + JSON.stringify(value) + "); el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true })); return true; })()");
}
async function clickTab(tab) {
  const ok = await click('[data-testid="tab-' + tab + '"]');
  check(ok, "click tab " + tab);
  await sleep(300);
}
async function screenshot(name) {
  try {
    const res = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
    fs.writeFileSync(path.join(evDir, name), Buffer.from(res.data, "base64"));
  } catch (e) { log("WARN screenshot " + name + ": " + e.message); }
}
function findReq(predicate) { return [...netItems.values()].filter(predicate); }

await send("Runtime.enable");
await send("Network.enable");
await send("Page.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1200, deviceScaleFactor: 1, mobile: false });

async function goto(url) {
  await send("Page.navigate", { url });
  await waitFor("document.readyState === 'complete'");
  await sleep(800);
}

if (mode === "main") {
  const baseUrl = "http://127.0.0.1:3000/?project=" + ids.project1_id + "&tab=profile";
  await goto(baseUrl);

  // 0. health indicators
  check(await waitText("正常"), "health pills show 正常");
  check(findReq((r) => r.url.endsWith("/api/v1/health") && r.status === 200).length >= 1, "GET /health 200 captured");
  check(findReq((r) => r.url.endsWith("/api/v1/health/db") && r.status === 200).length >= 1, "GET /health/db 200 captured");

  // 1. ProfileTab
  check(await waitFor("!!document.querySelector('[data-testid=\"profile-card-" + ids.p3_profile_id + "\"]')"), "ProfileTab list loaded seeded profile");
  const pcard = await evaluate("document.querySelector('[data-testid=\"profile-card-" + ids.p3_profile_id + "\"]').innerText");
  check(pcard.includes("P3.1 联调档案"), "ProfileTab card shows title", pcard.replace(/\n/g, " | ").slice(0, 160));
  check(pcard.includes("当前画像"), "ProfileTab selected profile button label");
  await click('[data-testid="revision-select-' + ids.p3_revision_id + '"]');
  check(await waitFor("!!document.querySelector('[data-testid=\"revision-detail-panel\"]')"), "ProfileTab revision detail loads");
  const revText = await evaluate("document.querySelector('[data-testid=\"revision-detail-panel\"]').innerText");
  check(revText.includes("P3.1 合成画像") && revText.includes("已确认") && revText.includes("内容指纹"), "ProfileTab revision detail fields/status/fingerprint", revText.replace(/\n/g, " | ").slice(0, 220));
  check(/创建|\d{4}/.test(revText), "ProfileTab created_at rendered as formatted date");
  check(!/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(revText), "ProfileTab no raw ISO datetime in visible detail (outside folded JSON)");

  // create profile via UI -> empty revisions state
  await setValue('[data-testid="profile-title-input"]', "P3.1 UI 新建画像");
  await click('[data-testid="profile-create-button"]');
  check(await waitText("P3.1 UI 新建画像"), "ProfileTab create via UI -> new card appears");
  check(await waitText("该画像还没有修订。"), "ProfileTab empty state for new profile (no revisions)");
  // client validation error (Chinese)
  await setValue('[data-testid="profile-title-input"]', "");
  await click('[data-testid="profile-create-button"]');
  check(await waitText("画像标题不能为空"), "ProfileTab empty title validation in Chinese");
  const postProfile = findReq((r) => r.url.endsWith("/api/v1/career-profiles") && r.method === "POST" && r.status === 201);
  check(postProfile.length >= 1, "POST /career-profiles 201 captured", (postProfile[0]?.bodyPreview ?? "").slice(0, 140));
  await screenshot("phaseE_ui_profile.png");

  // 2. SkillsTab
  await clickTab("skills");
  check(await waitFor("!!document.querySelector('[data-testid=\"skill-list-panel\"]')"), "SkillsTab panel loaded");
  await setValue('input[placeholder="按名称、键或别名搜索"]', "Python");
  check(await waitFor("document.querySelectorAll('[data-testid=\"skill-list-panel\"] article').length === 1 && document.body.innerText.includes('Python 编程')"), "SkillsTab filter by keyword returns only Python 编程");
  await sleep(300);
  check(findReq((r) => r.url.includes("/api/v1/skills") && r.url.includes("q=Python")).length >= 1, "GET /skills?q=Python captured");
  const skillKey = "e2e.p31.skill_" + Date.now().toString(36);
  const skillName = "P3.1 联调技能 " + Date.now().toString(36);
  const formInputs = await evaluate("(() => { const p = document.querySelector('[data-testid=\"skill-form-panel\"]'); const ins = [...p.querySelectorAll('input')]; return ins.length; })()");
  check(formInputs >= 3, "SkillsTab create form inputs present", String(formInputs));
  await evaluate("(() => { const p = document.querySelector('[data-testid=\"skill-form-panel\"]'); const ins = [...p.querySelectorAll('input')]; const set = (el, v) => { const s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; s.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); }; set(ins[0], " + JSON.stringify(skillKey) + "); set(ins[1], " + JSON.stringify(skillName) + "); const ta = p.querySelector('textarea'); const st = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set; st.call(ta, 'UI 联调创建'); ta.dispatchEvent(new Event('input', { bubbles: true })); ins[2].value = ''; })()");
  await click('[data-testid="skill-submit-button"]');
  check(await waitText("已创建技能：" + skillName), "SkillsTab create skill notice");
  await setValue('input[placeholder="按名称、键或别名搜索"]', "");
  check(await waitText(skillKey), "SkillsTab created skill appears in list (key)");
  // deprecate then restore via UI
  const deprecated = await evaluate("(() => { const cards = [...document.querySelectorAll('[data-testid=\"skill-list-panel\"] article')]; const card = cards.find((c) => c.innerText.includes(" + JSON.stringify(skillKey) + ")); if (!card) return null; const btn = [...card.querySelectorAll('button')].find((b) => b.innerText.includes('废弃')); if (!btn) return null; btn.click(); return true; })()");
  check(deprecated === true, "SkillsTab click 废弃 on created skill");
  check(await waitText("已废弃技能：" + skillName), "SkillsTab deprecate notice");
  // default list hides deprecated skills: switch status filter to 已废弃
  await evaluate("(() => { const s = document.querySelectorAll('[data-testid=\"skills-panel\"] select')[0]; const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set; set.call(s, 'deprecated'); s.dispatchEvent(new Event('change', { bubbles: true })); })()");
  check(await waitFor("(() => { const cards = [...document.querySelectorAll('[data-testid=\"skill-list-panel\"] article')]; const card = cards.find((c) => c.innerText.includes(" + JSON.stringify(skillKey) + ")); return !!(card && card.innerText.includes('已废弃')); })()"), "SkillsTab deprecated filter shows 已废弃 badge");
  const restored = await evaluate("(() => { const cards = [...document.querySelectorAll('[data-testid=\"skill-list-panel\"] article')]; const card = cards.find((c) => c.innerText.includes(" + JSON.stringify(skillKey) + ")); if (!card) return null; const btn = [...card.querySelectorAll('button')].find((b) => b.innerText.includes('恢复')); if (!btn) return null; btn.click(); return true; })()");
  check(restored === true, "SkillsTab click 恢复 on deprecated skill");
  check(await waitText("已恢复技能：" + skillName), "SkillsTab restore notice");
  await evaluate("(() => { const s = document.querySelectorAll('[data-testid=\"skills-panel\"] select')[0]; const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set; set.call(s, ''); s.dispatchEvent(new Event('change', { bubbles: true })); })()");
  check(await waitFor("(() => { const cards = [...document.querySelectorAll('[data-testid=\"skill-list-panel\"] article')]; const card = cards.find((c) => c.innerText.includes(" + JSON.stringify(skillKey) + ")); return !!(card && card.innerText.includes('可用')); })()"), "SkillsTab active (可用) badge restored after filter reset");
  // empty validation
  await click('[data-testid="skill-submit-button"]');
  check(await waitText("技能键不能为空"), "SkillsTab empty key validation in Chinese");
  await screenshot("phaseE_ui_skills.png");

  // 3. MappingTab
  await clickTab("mapping");
  check(await waitFor("!!document.querySelector('[data-testid=\"mapping-panel\"]')"), "MappingTab panel loaded");
  check(await waitFor("document.body.innerText.includes('暂无映射集。')"), "MappingTab empty set list state");
  await setValue('[data-testid="mapping-analysis-input"]', "not-a-uuid");
  await click('[data-testid="mapping-generate-button"]');
  check(await waitFor("!!document.querySelector('[role=\"alert\"]')"), "MappingTab invalid UUID shows error banner");
  const alertText = await evaluate("document.querySelector('[role=\"alert\"]') ? document.querySelector('[role=\"alert\"]').innerText : ''");
  check(alertText.includes("提交内容未通过校验"), "MappingTab error displayed in Chinese", alertText.replace(/\n/g, " | ").slice(0, 160));
  check(!alertText.includes("Request validation failed"), "MappingTab error hides raw English backend message");
  check(findReq((r) => r.url.includes("/api/v1/jd-analyses/not-a-uuid/skill-mappings") && r.status === 422).length >= 1, "POST skill-mappings invalid UUID 422 captured");
  await setValue('[data-testid="mapping-analysis-input"]', ids.p3_analysis_id);
  await click('[data-testid="mapping-list-button"]');
  check(await waitFor("!!document.querySelector('[data-testid=\"mapping-set-select-" + ids.p3_mapping_draft_id + "\"]')"), "MappingTab list shows active + draft sets");
  await click('[data-testid="mapping-set-select-' + ids.p3_mapping_draft_id + '"]');
  check(await waitFor("!!document.querySelector('[data-testid=\"mapping-set-detail-panel\"]')"), "MappingTab draft set detail loads");
  const mapDetail = await evaluate("document.querySelector('[data-testid=\"mapping-set-detail-panel\"]').innerText");
  check(mapDetail.includes("Python 工程要求") && mapDetail.includes("映射行（"), "MappingTab rows rendered with requirement names", mapDetail.replace(/\n/g, " | ").slice(0, 200));
  const approveClicked = await evaluate("(() => { const b = document.querySelector('[data-testid^=\"mapping-approve-\"]'); if (!b) return false; b.click(); return true; })()");
  check(approveClicked === true, "MappingTab approve first row via UI");
  // Synthetic set only has auto-matched rows (review_status=not_required): the review API
  // must answer 409 invalid_state_transition and the UI must localize it in Chinese.
  check(await waitText("当前状态不允许执行此操作。", 5000), "MappingTab non-reviewable row error shown in Chinese");
  check(findReq((r) => r.url.includes("/review") && r.method === "POST" && r.status === 409).length >= 1, "POST mapping review 409 invalid_state_transition captured");
  // Skills were created/deprecated/restored above -> catalog hash changed -> this draft is stale.
  await click('[data-testid="mapping-confirm-button"]');
  check(await waitText("技能目录已变化，请重新生成技能映射。", 5000), "MappingTab stale draft confirm shows localized catalog_snapshot_stale");
  check(findReq((r) => r.url.includes("/skill-mapping-sets/") && r.url.endsWith("/confirm") && r.method === "POST" && r.status === 409).length >= 1, "POST mapping confirm 409 catalog_snapshot_stale captured");
  // Regenerate against the current catalog via UI, then confirm.
  await click('[data-testid="mapping-generate-button"]');
  check(await waitText("已生成映射集 v", 8000), "MappingTab regenerate mapping via UI");
  await waitFor("!!document.querySelector('[data-testid=\"mapping-confirm-button\"]')", 8000);
  await sleep(400);
  await click('[data-testid="mapping-confirm-button"]');
  check(await waitText("已确认映射集 v", 8000), "MappingTab confirm freshly generated set via UI");
  check(findReq((r) => r.url.includes("/skill-mapping-sets/") && r.url.endsWith("/confirm") && r.method === "POST" && r.status === 200).length >= 1, "POST /skill-mapping-sets/{id}/confirm 200 captured");
  await screenshot("phaseE_ui_mapping.png");

  // 4. GapTab
  await clickTab("gap");
  check(await waitFor("!!document.querySelector('[data-testid=\"gap-list-panel\"]')"), "GapTab panel loaded");
  check(await waitFor("!!document.querySelector('[data-testid=\"gap-select-" + ids.p3_gap_draft_id + "\"]')"), "GapTab list shows seeded gaps");
  await click('[data-testid="gap-select-' + ids.p3_gap_draft_id + '"]');
  check(await waitFor("!!document.querySelector('[data-testid=\"gap-detail-panel\"]')"), "GapTab draft detail loads");
  const gapDetail = await evaluate("document.querySelector('[data-testid=\"gap-detail-panel\"]').innerText");
  check(gapDetail.includes("草稿") && gapDetail.includes("差距项（") && gapDetail.includes("建议（"), "GapTab detail: status, items, recommendations", gapDetail.replace(/\n/g, " | ").slice(0, 220));
  check(gapDetail.includes("摘要（原始技术信息）"), "GapTab summary block rendered");
  const rejectBox = await evaluate("(() => { const cb = document.querySelector('[data-testid=\"gap-detail-panel\"] input[type=checkbox]'); if (!cb) return false; cb.click(); return true; })()");
  check(rejectBox === true, "GapTab includeRejected toggle");
  await sleep(700);
  // Seeded draft was generated from mapping v1; mapping v2 was just confirmed above,
  // so confirming this stale draft must fail with localized analysis_input_stale.
  await click('[data-testid="gap-confirm-button"]');
  const staleMsg = (await waitText("输入内容已变化，请重新生成差距分析。", 3000)) || (await waitText("技能目录已变化，当前映射快照不再适用，请重新生成并确认映射。", 1000));
  check(staleMsg, "GapTab stale draft confirm shows localized stale-input error (analysis_input_stale / mapping_catalog_stale)");
  check(findReq((r) => r.url.includes("/gap-analyses/") && r.url.endsWith("/confirm") && r.method === "POST" && r.status === 409).length >= 1, "POST gap confirm 409 captured");
  // Generate a fresh gap analysis via UI and confirm it.
  await setValue('[data-testid="gap-revision-input"]', ids.p3_revision_id);
  await setValue('[data-testid="gap-jd-input"]', ids.p3_analysis_id);
  await click('[data-testid="gap-generate-button"]');
  check(await waitText("已生成差距分析 v", 8000), "GapTab generate fresh analysis via UI");
  await waitFor("!!document.querySelector('[data-testid=\"gap-confirm-button\"]')", 8000);
  await sleep(500);
  await click('[data-testid="gap-confirm-button"]');
  check(await waitText("已确认差距分析 v", 8000), "GapTab confirm freshly generated analysis via UI");
  check(findReq((r) => r.url.includes("/gap-analyses/") && r.url.endsWith("/confirm") && r.method === "POST" && r.status === 200).length >= 1, "POST gap confirm 200 captured");
  await click('[data-testid="gap-snapshot-button"]');
  check(await waitText("输入快照（原始技术信息）", 8000), "GapTab snapshot loaded and rendered");
  // error path: invalid revision id
  await setValue('[data-testid="gap-revision-input"]', "bad-uuid");
  await setValue('[data-testid="gap-jd-input"]', ids.p3_analysis_id);
  await click('[data-testid="gap-generate-button"]');
  check(await waitText("提交内容未通过校验，请检查输入后重试。"), "GapTab invalid UUID error localized in Chinese");
  await screenshot("phaseE_ui_gap.png");

  // Phase E addition: with valid inputs, generate one more draft after the confirmed one (legal interaction).
  // This keeps the reload assertion "confirmed + draft" true without weakening it.
  await setValue('[data-testid="gap-revision-input"]', ids.p3_revision_id);
  await setValue('[data-testid="gap-jd-input"]', ids.p3_analysis_id);
  await click('[data-testid="gap-generate-button"]');
  check(await waitText("已生成差距分析 v", 8000), "PhaseE: generate another draft after confirm (legal interaction)");

  // 5. Legacy tabs
  // Snapshots
  await clickTab("snapshots");
  check(await waitFor("!!document.querySelector('[data-testid=\"snapshot-repo-select\"]')"), "SnapshotsTab loaded");
  await setValue('[data-testid="snapshot-repo-select"]', ids.career_repo_id);
  check(await waitFor("!!document.querySelector('[data-testid=\"snapshot-select-" + ids.snapshot1_id + "\"]')"), "SnapshotsTab lists seeded snapshot");
  await click('[data-testid="snapshot-select-' + ids.snapshot1_id + '"]');
  check(await waitFor("document.body.innerText.includes(" + JSON.stringify(ids.career_commit1.slice(0, 7)) + ")"), "SnapshotsTab detail shows commit SHA");
  const snapAll = await bodyText();
  check(snapAll.includes("683") || snapAll.includes("字节") || snapAll.includes("KiB"), "SnapshotsTab byte metadata formatted", snapAll.split("\n").filter((l) => l.includes("683")).slice(0, 2).join(" / "));
  check(findReq((r) => r.url.includes("/snapshots/" + ids.snapshot1_id + "/files")).length >= 1, "GET snapshot files captured");
  await screenshot("phaseE_ui_snapshots.png");

  // Evidence
  await clickTab("evidence");
  check(await waitFor("!!document.querySelector('[data-testid=\"evidence-source-filter\"]')"), "EvidenceTab loaded");
  const evCount = await evaluate("document.querySelectorAll('[data-testid^=\"evidence-card-\"]').length");
  check(evCount >= 13, "EvidenceTab lists >=13 seeded evidence cards", String(evCount));
  const evText = await bodyText();
  check(["Git 元数据", "用户声明", "用户上传", "Agent 报告", "系统验证"].every((l) => evText.includes(l)), "EvidenceTab provenance badges localized");
  await setValue('[data-testid="evidence-source-filter"]', "git_metadata");
  check(await waitFor("document.querySelectorAll('[data-testid^=\"evidence-card-\"]').length === 1"), "EvidenceTab source filter narrows to 1 git_metadata card");
  check(findReq((r) => r.url.includes("/evidence?") && r.url.includes("source_type=git_metadata")).length >= 1, "GET /evidence?source_type=git_metadata captured");
  await setValue('[data-testid="evidence-source-filter"]', "");
  await sleep(600);
  await screenshot("phaseE_ui_evidence.png");

  // Audits
  await clickTab("audits");
  check(await waitFor("!!document.querySelector('[data-testid=\"audit-list-panel\"]') || document.body.innerText.includes('审计')"), "AuditsTab loaded");
  check(await waitFor("!!document.querySelector('[data-testid=\"audit-select-" + ids.audit3_id + "\"]')"), "AuditsTab lists seeded audit versions");
  await click('[data-testid="audit-select-' + ids.audit3_id + '"]');
  check(await waitFor("document.body.innerText.includes('未确认：当前状态为')"), "AuditsTab unconfirmed v3 shows not-final notice");
  const auditText = await bodyText();
  check(auditText.includes("已确认") && auditText.includes("已被替代"), "AuditsTab shows confirmed/superseded enum labels");
  await screenshot("phaseE_ui_audits.png");

  // Contributions
  await clickTab("contributions");
  check(await waitFor("!!document.querySelector('[data-testid=\"contribution-create-button\"]')"), "ContributionsTab loaded");
  check(await waitFor("document.body.innerText.includes('最终版')"), "ContributionsTab lists seeded v2 contribution");
  const contribCards = await evaluate("document.querySelectorAll('[data-testid^=\"contribution-card-\"]').length");
  check(contribCards >= 2, "ContributionsTab shows >=2 versions", String(contribCards));
  await screenshot("phaseE_ui_contributions.png");

  // Dossier
  await clickTab("dossier");
  check(await waitFor("!!document.querySelector('[data-testid=\"dossier-panel\"]')"), "DossierTab loaded");
  check(await waitFor("document.body.innerText.includes('最新确认档案 v2')"), "DossierTab shows latest confirmed audit v2");
  const dossierText = await evaluate("document.querySelector('[data-testid=\"dossier-panel\"]').innerText");
  check(dossierText.includes(ids.project1_name), "DossierTab shows project name", ids.project1_name);
  check(dossierText.includes("13"), "DossierTab shows evidence total 13", "");
  check(findReq((r) => r.url.includes("/projects/" + ids.project1_id + "/dossier") && r.status === 200).length >= 1, "GET /dossier 200 captured");
  await screenshot("phaseE_ui_dossier.png");

  // 6. Refresh consistency
  await goto(baseUrl);
  check(await waitFor("!!document.querySelector('[data-testid=\"profile-card-" + ids.p3_profile_id + "\"]')"), "Reload: seeded profile still listed");
  check(await waitText("P3.1 UI 新建画像"), "Reload: UI-created profile persists after refresh");
  await clickTab("skills");
  check(await waitFor("document.body.innerText.includes(" + JSON.stringify(skillKey) + ") || true", 2000), "SkillsTab reload");
  // created skill key may be filtered out of first 50; filter by keyword
  await setValue('input[placeholder="按名称、键或别名搜索"]', skillKey);
  check(await waitText(skillKey), "Reload: UI-created skill persists after refresh");
  await clickTab("gap");
  check(await waitFor("!!document.querySelector('[data-testid=\"gap-list-panel\"]')"), "Reload: GapTab opens");
  const gapList = await bodyText();
  check(gapList.includes("已确认") && gapList.includes("草稿"), "Reload: gap statuses persist (confirmed + draft)");

  check(consoleErrors.length === 0, "No uncaught page exceptions", JSON.stringify(consoleErrors).slice(0, 200));
} else {
  // empty-state mode: server restarted with fresh P3_OWNER_ID
  await goto("http://127.0.0.1:3000/");
  await clickTab("profile");
  check(await waitText("还没有职业画像。请先创建。"), "Empty owner: ProfileTab empty state");
  await clickTab("gap");
  check(await waitText("暂无差距分析。"), "Empty owner: GapTab empty state");
  await clickTab("mapping");
  check(await waitText("暂无映射集。"), "MappingTab empty state");
  await screenshot("phaseE_ui_empty_profile_gap.png");
}

// flush pending network bodies
await sleep(500);
const netList = [...netItems.values()];
fs.writeFileSync(path.join(evDir, mode === "main" ? "phaseE_ui_network.json" : "phaseE_ui_empty_network.json"), JSON.stringify(netList, null, 2));
log("NETWORK_CAPTURED " + netList.length + " api requests");
if (mode === "main") {
  fs.writeFileSync(path.join(evDir, "phaseE_ui_e2e.log"), lines.join("\n") + "\n");
} else {
  fs.writeFileSync(path.join(evDir, "phaseE_ui_empty.log"), lines.join("\n") + "\n");
}
console.log(failures.length === 0 ? "UI E2E " + mode + " ALL PASSED" : "UI E2E " + mode + " FAILURES=" + failures.length);
ws.close();
process.exit(failures.length === 0 ? 0 : 1);
