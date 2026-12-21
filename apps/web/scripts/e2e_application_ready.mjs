// MVP Application Ready real browser E2E over Chrome DevTools Protocol (no extra deps).
// Preconditions:
//   - API on http://127.0.0.1:8000 running against workbench_test (seeded skill catalog)
//   - Web dev server on http://127.0.0.1:3000 (NEXT_PUBLIC_API_BASE_URL -> API)
//   - Chrome with --remote-debugging-port=9222
// The flow creates brand-new synthetic objects through the UI only: profile (skills + education/work + self-declaration)
// -> job/JD -> mapping -> gap -> career pack (edit/save/confirm) -> targeted resume (select/edit/save/reload/confirm)
// -> Markdown download -> no-navigation A4 print view + Chrome printToPDF -> private interview practice
// -> upstream profile change -> stale resume refused. API GETs are only used for verification / locating created ids.
// Run: node apps/web/scripts/e2e_application_ready.mjs

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../../..");
const API_BASE = process.env.E2E_API_BASE ?? "http://127.0.0.1:8000";
const WEB_BASE = process.env.E2E_WEB_BASE ?? "http://127.0.0.1:3000";
const CDP_BASE = process.env.E2E_CDP_BASE ?? "http://127.0.0.1:9222";
const EVIDENCE_DIR = path.join(REPO_ROOT, "docs/mvp/evidence");
const M = JSON.parse(
  fs.readFileSync(path.join(REPO_ROOT, "apps/web/src/i18n/messages/zh-CN.json"), "utf8"),
);
fs.mkdirSync(EVIDENCE_DIR, { recursive: true });

const token = Date.now().toString(36);
const lines = [];
const failures = [];
const consoleErrors = [];
const apiTrail = [];
function log(line) {
  lines.push(line);
  console.log(line);
}
function check(cond, name, detail = "") {
  if (cond) log("PASS " + name + (detail ? " :: " + detail : ""));
  else {
    log("FAIL " + name + (detail ? " :: " + detail : ""));
    failures.push(name + (detail ? " " + detail : ""));
  }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function apiGet(pathname) {
  const res = await fetch(API_BASE + pathname);
  let json = null;
  try {
    json = await res.json();
  } catch {}
  apiTrail.push("GET " + pathname + " -> " + res.status);
  return { status: res.status, json };
}
async function apiPost(pathname, body, headers = {}) {
  const res = await fetch(API_BASE + pathname, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": crypto.randomUUID(),
      ...headers,
    },
    body: JSON.stringify(body),
  });
  let json = null;
  try {
    json = await res.json();
  } catch {}
  apiTrail.push("POST " + pathname + " -> " + res.status);
  return { status: res.status, json };
}
async function apiPatch(pathname, body) {
  const res = await fetch(API_BASE + pathname, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
    body: JSON.stringify(body),
  });
  let json = null;
  try {
    json = await res.json();
  } catch {}
  apiTrail.push("PATCH " + pathname + " -> " + res.status);
  return { status: res.status, json };
}
async function poll(fn, timeoutMs = 20000, intervalMs = 200) {
  const deadline = Date.now() + timeoutMs;
  let last;
  while (Date.now() < deadline) {
    try {
      last = await fn();
      if (last) return last;
    } catch {}
    await sleep(intervalMs);
  }
  return null;
}

async function getPageTarget() {
  for (let i = 0; i < 50; i++) {
    try {
      const resp = await fetch(CDP_BASE + "/json/list");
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
await new Promise((res, rej) => {
  ws.addEventListener("open", res);
  ws.addEventListener("error", rej);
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
    return;
  }
  if (msg.method === "Runtime.exceptionThrown") {
    const d = msg.params.exceptionDetails;
    consoleErrors.push((d.exception && d.exception.description) || d.text || "exception");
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
    throw new Error(
      (result.exceptionDetails.exception && result.exceptionDetails.exception.description) ||
        result.exceptionDetails.text,
    );
  }
  return result.result.value;
}
function qs(testId) {
  return '[data-testid=' + JSON.stringify(testId) + "]";
}
const bodyText = () => evaluate("document.body ? document.body.innerText : ''");
async function waitFor(expression, timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      if (await evaluate(expression)) return true;
    } catch {}
    await sleep(120);
  }
  return false;
}
async function waitEl(testId, timeoutMs = 20000) {
  return waitFor("Boolean(document.querySelector(" + JSON.stringify(qs(testId)) + "))", timeoutMs);
}
async function waitText(text, timeoutMs = 20000) {
  return waitFor(
    "document.body && document.body.innerText.includes(" + JSON.stringify(text) + ")",
    timeoutMs,
  );
}
async function click(testId) {
  const ok = await evaluate(
    "(() => { const el = document.querySelector(" +
      JSON.stringify(qs(testId)) +
      "); if (!el) return false; el.click(); return true; })()",
  );
  if (!ok) throw new Error("missing element to click: " + testId);
  return true;
}
async function clickIn(parentTestId, childTestId) {
  const ok = await evaluate(
    "(() => { const p = document.querySelector(" +
      JSON.stringify(qs(parentTestId)) +
      "); if (!p) return false; const el = p.querySelector(" +
      JSON.stringify(qs(childTestId)) +
      "); if (!el) return false; el.click(); return true; })()",
  );
  if (!ok) throw new Error("missing element to click: " + parentTestId + " > " + childTestId);
  return true;
}
async function setValue(testId, value) {
  const ok = await evaluate(
    "(() => { const el = document.querySelector(" +
      JSON.stringify(qs(testId)) +
      "); if (!el) return false; const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : el.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype; const setter = Object.getOwnPropertyDescriptor(proto, 'value').set; setter.call(el, " +
      JSON.stringify(value) +
      "); el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true })); return true; })()",
  );
  if (!ok) throw new Error("missing input to set: " + testId);
  return true;
}
async function clickTab(tab) {
  const ok = await click("tab-" + tab);
  check(ok, "click tab " + tab);
  await sleep(350);
}
async function screenshot(name) {
  try {
    const res = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
    fs.writeFileSync(path.join(EVIDENCE_DIR, name), Buffer.from(res.data, "base64"));
  } catch (e) {
    log("WARN screenshot " + name + ": " + e.message);
  }
}
async function scrollTo(testId) {
  await evaluate(
    "(() => { const el = document.querySelector(" +
      JSON.stringify(qs(testId)) +
      "); if (el) el.scrollIntoView({ block: 'start' }); return Boolean(el); })()",
  );
  await sleep(150);
}

await send("Runtime.enable");
await send("Network.enable");
await send("Page.enable");
await send("Emulation.setDeviceMetricsOverride", {
  width: 1440,
  height: 1000,
  deviceScaleFactor: 1,
  mobile: false,
});

// Seed skill ids (reference catalog data only; lookup via public GET).
const skillIds = {};
for (const [q, name] of [
  ["Python", "Python 编程"],
  ["PostgreSQL", "PostgreSQL 数据库"],
  ["FastAPI", "FastAPI 框架"],
  ["Redis", "Redis 缓存"],
]) {
  const r = await apiGet(`/api/v1/skills?q=${encodeURIComponent(q)}&status=active&limit=200`);
  const hit = (r.json?.items ?? []).find((s) => s.name === name);
  if (!hit) throw new Error("seed skill not found: " + name);
  skillIds[name] = hit.id;
}
log("SEED_SKILLS " + JSON.stringify(skillIds));

// ---------------------------------------------------------------------------
// A01: new synthetic profile via UI -> draft -> confirm -> reload
// ---------------------------------------------------------------------------
const flowStart = Date.now();
await evaluate("(() => { try { localStorage.clear(); } catch {} return true; })()");
await send("Page.navigate", { url: WEB_BASE + "/" });
check(
  await waitFor("document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"tab-profile\"]'))"),
  "web app loaded",
);
await clickTab("profile");
check(await waitEl("profile-title-input"), "profile form visible");

// A09 form error: blank title is rejected in Chinese, no crash
await click("profile-create-button");
check(
  await waitText(M.profile.titleRequired, 5000),
  "profile blank title shows Chinese validation error",
);

const profileTitle = `合成画像（演示）${token}`;
await setValue("profile-title-input", profileTitle);
// A09 duplicate click: rapid double click must create only one profile
await evaluate(
  "(() => { const el = document.querySelector('[data-testid=\"profile-create-button\"]'); el.click(); el.click(); return true; })()",
);
const profileList = await poll(async () => {
  const r = await apiGet("/api/v1/career-profiles?limit=200");
  const matches = (r.json?.items ?? []).filter((p) => p.title === profileTitle);
  return matches.length >= 1 ? matches : null;
}, 20000);
check(Boolean(profileList), "profile persisted via UI create", profileList ? "HTTP 201" : "");
const myProfiles = profileList ? profileList.filter((p) => p.title === profileTitle) : [];
check(myProfiles.length === 1, "rapid double click creates exactly one profile", "count=" + myProfiles.length);
const profileId = myProfiles[0].id;
check(await waitEl("profile-card-" + profileId), "new profile card rendered");
await scrollTo("profile-card-" + profileId);
await click("profile-select-" + profileId);
await sleep(400);
await waitFor("!document.querySelector('[data-testid=\"revision-row-1\"]')");

await setValue("profile-headline-input", `合成画像 ${token}`);
await setValue("profile-summary-input", "合成测试画像：Python 熟练、PostgreSQL 初学、FastAPI 自评熟练但暂无证据。");
await setValue("profile-change-summary-input", "合成数据：初始画像");
await setValue("profile-education-json", "[\n  {\n    \"client_ref\": \"edu-ar-1\",\n    \"institution\": \"合成大学（数据科学）\",\n    \"degree\": \"工学学士\",\n    \"field_of_study\": \"数据科学与大数据技术\",\n    \"start_date\": \"2023-09-01\",\n    \"start_date_precision\": \"month\",\n    \"end_date\": \"2027-06-01\",\n    \"end_date_precision\": \"month\",\n    \"is_current\": false,\n    \"description\": \"合成教育经历：主修数据库、统计与机器学习课程。\",\n    \"highlights\": [\n      \"合成课程项目：使用 Python 完成数据清洗练习\"\n    ],\n    \"sort_order\": 0\n  }\n]");
await setValue("profile-work-json", "[\n  {\n    \"client_ref\": \"work-ar-1\",\n    \"organization\": \"合成科技有限公司\",\n    \"role_title\": \"数据分析实习生（合成经历）\",\n    \"employment_type\": \"full_time\",\n    \"start_date\": \"2025-07-01\",\n    \"start_date_precision\": \"month\",\n    \"end_date\": \"2025-09-01\",\n    \"end_date_precision\": \"month\",\n    \"is_current\": false,\n    \"description\": \"合成工作经历：使用 Python 清洗业务数据并输出周报。\",\n    \"highlights\": [\n      \"使用 Python 与 Pandas 完成合成数据清洗流程\",\n      \"编写 SQL 查询核对合成指标口径\"\n    ],\n    \"sort_order\": 0\n  }\n]");

async function addSkill(query, name) {
  await setValue("profile-skill-search-input", query);
  await click("profile-skill-search-button");
  const testId = "profile-skill-add-" + skillIds[name];
  const found = await waitEl(testId);
  if (!found) throw new Error("skill search result missing: " + name);
  await sleep(200);
  await click(testId);
  await sleep(150);
}
await addSkill("Python", "Python 编程");
await addSkill("PostgreSQL", "PostgreSQL 数据库");
await addSkill("FastAPI", "FastAPI 框架");
check(await waitEl("profile-skill-card-0"), "declared skill card 0");
check(await waitEl("profile-skill-card-1"), "declared skill card 1");
check(await waitEl("profile-skill-card-2"), "declared skill card 2");
// order of declared rows == add order
const cardNames = await evaluate(
  "[0,1,2].map((i) => { const el = document.querySelector('[data-testid=\"profile-skill-card-' + i + '\"]'); return el ? el.querySelector('strong')?.textContent ?? '' : ''; })",
);
check(
  cardNames[0] === "Python 编程" &&
    cardNames[1] === "PostgreSQL 数据库" &&
    cardNames[2] === "FastAPI 框架",
  "declared skills in expected order",
  JSON.stringify(cardNames),
);

async function setLevel(index, theory, practice) {
  await setValue("profile-skill-theory-" + index, theory);
  await setValue("profile-skill-practice-" + index, practice);
}
await setLevel(0, "4", "4");
await setLevel(1, "1", "1");
await setLevel(2, "4", "4");
// Python: self declaration (primary, note)
await click("profile-skill-decl-add-0");
check(await waitEl("profile-skill-decl-note-0-0"), "self declaration note input");
await setValue("profile-skill-decl-note-0-0", "合成自述：练习项目使用 Python 编写数据处理脚本。");
const roleValue = await evaluate(
  "document.querySelector('[data-testid=\"profile-skill-decl-role-0-0\"]')?.value ?? ''",
);
if (roleValue !== "primary") await setValue("profile-skill-decl-role-0-0", "primary");

await scrollTo("profile-save-revision-button");
await click("profile-save-revision-button");
const draftPoll = await poll(async () => {
  const r = await apiGet(`/api/v1/career-profiles/${profileId}/revisions?limit=200`);
  const hit = (r.json?.items ?? []).find((x) => x.version === 1);
  return hit ?? null;
}, 20000);
check(Boolean(draftPoll), "profile draft revision saved via UI", draftPoll ? "id=" + draftPoll.id + " status=" + draftPoll.status : "");
const profileRevId = draftPoll.id;
const draftDetail = await apiGet(`/api/v1/career-profile-revisions/${profileRevId}`);
const draftSkills = draftDetail.json?.profile_skills ?? [];
check(
  draftDetail.json?.status === "draft" &&
    draftSkills.length === 3 &&
    draftSkills.find((s) => s.skill_id === skillIds["Python 编程"])?.self_assessed_theory_level === 4 &&
    draftSkills.find((s) => s.skill_id === skillIds["PostgreSQL 数据库"])?.self_assessed_practice_level === 1 &&
    draftSkills.find((s) => s.skill_id === skillIds["FastAPI 框架"])?.self_assessed_theory_level === 4,
  "saved draft has correct theory/practice levels",
  JSON.stringify(draftSkills.map((s) => [s.skill_id, s.self_assessed_theory_level, s.self_assessed_practice_level])),
);
const pySkill = draftSkills.find((s) => s.skill_id === skillIds["Python 编程"]);
check(
  (pySkill?.evidence ?? []).some(
    (ev) => ev.evidence_kind === "self_declaration" && ev.support_role === "primary" && (ev.note ?? "").includes("合成自述"),
  ),
  "saved draft keeps self declaration evidence (primary + note)",
);
check(await waitEl("profile-editor-confirm-button"), "confirm draft button visible");
await click("profile-editor-confirm-button");
const confirmedProfile = await poll(async () => {
  const r = await apiGet(`/api/v1/career-profile-revisions/${profileRevId}`);
  return r.json?.status === "confirmed" ? r.json : null;
}, 20000);
check(Boolean(confirmedProfile), "profile draft confirmed via UI", confirmedProfile ? "confirmed_at=" + confirmedProfile.confirmed_at : "");
check(await waitEl("profile-editor-gap-button"), "confirmed revision exposes use-for-gap action");
await scrollTo("profile-editor-panel");
await screenshot("cp_01_profile_confirmed.png");

// A01 reload: selected tab (URL) + confirmed data still readable from server
await send("Page.reload");
check(
  await waitFor("document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"profile-editor-panel\"]'))", 25000),
  "profile tab restored after reload",
);
check(await waitEl("revision-row-1"), "revision table restored after reload");
const reloadedDetail = await apiGet(`/api/v1/career-profile-revisions/${profileRevId}`);
check(
  reloadedDetail.json?.status === "confirmed" &&
    (reloadedDetail.json?.profile_skills ?? []).length === 3,
  "reload re-reads confirmed profile revision from server",
);
check(
  await waitText("合成画像 " + token, 10000),
  "profile headline restored in editor after reload",
);

// ---------------------------------------------------------------------------
// A02: new job + raw JD + manual requirement rows + confirm analysis
// ---------------------------------------------------------------------------
const JOB_TITLE = `合成后端开发工程师（演示）${token}`;
const RAW_JD =
  "必须熟练使用 Python 开发；具备 PostgreSQL 数据库实践；熟悉 FastAPI 框架；掌握 Redis 缓存；了解特殊内部流程「ZXQ-内部规则-演示」。以上内容仅为合成测试岗位。";
await clickTab("job");
check(await waitEl("job-title-input"), "job form visible");
// A09 validation: blank title rejected in Chinese
await click("job-create-button");
check(
  await waitText(M.job.titleRequired, 5000),
  "job blank title shows Chinese validation error",
);
await setValue("job-title-input", JOB_TITLE);
await setValue("job-company-input", "合成公司");
await setValue("job-raw-jd-input", RAW_JD);
await click("job-create-button");
const createdJob = await poll(async () => {
  const r = await apiGet("/api/v1/jobs?limit=200");
  const hit = (r.json?.items ?? []).find(
    (j) => j.title === JOB_TITLE && j.company === "合成公司" && j.latest_revision,
  );
  return hit ?? null;
}, 20000);
check(Boolean(createdJob), "job created via UI with revision v1", createdJob ? "job_id=" + createdJob.id : "");
const jobId = createdJob.id;
const jdRevisionId = createdJob.latest_revision.id;
const jobDetail = await apiGet(`/api/v1/jobs/${jobId}`);
check(jobDetail.status === 200 && !JSON.stringify(jobDetail.json).includes("raw_jd"), "job detail does not leak raw_jd", "HTTP " + jobDetail.status);
const jdRevision = await apiGet(`/api/v1/job-revisions/${jdRevisionId}`);
check(
  jdRevision.status === 200 && jdRevision.json?.raw_jd === RAW_JD && jdRevision.json?.version === 1,
  "job revision persists raw JD verbatim via API GET",
  "HTTP " + jdRevision.status,
);
check(await waitEl("job-req-row-0"), "requirement editor ready after job creation");
const jobSelectState = await evaluate(
  "document.querySelector('[data-testid=\"job-title-input\"]').value",
);
check(jobSelectState === "", "job create form cleared after creation");

const requirements = [
  {
    name: "Python 开发能力",
    key: "python_dev",
    category: "programming",
    reqType: "required",
    importance: "high",
    tech: "Python",
    desc: "熟练使用 Python 开发后端服务",
    quote: "必须熟练使用 Python 开发",
  },
  {
    name: "PostgreSQL 数据库实践",
    key: "postgresql_db",
    category: "backend",
    reqType: "required",
    importance: "high",
    tech: "PostgreSQL",
    desc: "具备 PostgreSQL 数据库设计与实践",
    quote: "具备 PostgreSQL 数据库实践",
  },
  {
    name: "FastAPI 框架",
    key: "fastapi_framework",
    category: "backend",
    reqType: "required",
    importance: "high",
    tech: "FastAPI",
    desc: "熟悉 FastAPI 框架开发接口",
    quote: "熟悉 FastAPI 框架",
  },
  {
    name: "Redis 缓存",
    key: "redis_cache",
    category: "backend",
    reqType: "required",
    importance: "high",
    tech: "Redis",
    desc: "掌握 Redis 缓存使用",
    quote: "掌握 Redis 缓存",
  },
  {
    name: "ZXQ-内部规则-演示",
    key: "zxq_internal_demo_rule",
    category: "other",
    reqType: "required",
    importance: "high",
    tech: "",
    desc: "了解特殊内部流程",
    quote: "了解特殊内部流程「ZXQ-内部规则-演示」",
  },
];

for (let i = 0; i < requirements.length; i++) {
  if (i > 0) {
    await click("job-req-add-button");
    check(await waitEl("job-req-row-" + i), "requirement row added " + i);
  }
  const req = requirements[i];
  await setValue(`job-req-name-${i}`, req.name);
  await setValue(`job-req-key-${i}`, req.key);
  await setValue(`job-req-category-${i}`, req.category);
  await setValue(`job-req-type-${i}`, req.reqType);
  await setValue(`job-req-type-source-${i}`, "explicit");
  await setValue(`job-req-importance-${i}`, req.importance);
  await setValue(`job-req-tech-${i}`, req.tech);
  await setValue(`job-req-desc-${i}`, req.desc);
  await click(`job-req-evidence-add-${i}`);
  check(await waitEl(`job-req-evidence-quote-${i}-0`), "evidence quote input added " + i);
  await setValue(`job-req-evidence-quote-${i}-0`, req.quote);
}
await scrollTo("job-analysis-submit-button");
await click("job-analysis-submit-button");
const draftAnalysis = await poll(async () => {
  const r = await apiGet(`/api/v1/job-revisions/${jdRevisionId}/analyses?limit=200`);
  const hit = (r.json?.items ?? []).find((a) => a.status === "draft" && a.version === 1);
  return hit ?? null;
}, 20000);
check(Boolean(draftAnalysis), "manual JD analysis draft saved via UI", draftAnalysis ? "id=" + draftAnalysis.id : "");
const analysisId = draftAnalysis.id;
const analysisDetail = await apiGet(`/api/v1/jd-analyses/${analysisId}`);
const anReqs = analysisDetail.json?.requirements ?? [];
check(
  analysisDetail.status === 200 &&
    analysisDetail.json?.requirement_count === 5 &&
    anReqs.length === 5 &&
    analysisDetail.json?.origin === "manual",
  "analysis detail has 5 manual requirements",
  "requirement_count=" + analysisDetail.json?.requirement_count,
);
let evidenceOk = true;
for (let i = 0; i < requirements.length; i++) {
  const r = anReqs.find((x) => x.sort_order === i);
  const ev = r?.evidence?.[0];
  const quote = requirements[i].quote;
  if (
    !r ||
    r.name !== requirements[i].name ||
    r.requirement_type !== "required" ||
    r.requirement_type_source !== "explicit" ||
    r.importance !== "high" ||
    !ev ||
    ev.source_quote !== quote ||
    RAW_JD.slice(ev.start_offset, ev.end_offset) !== quote
  ) {
    evidenceOk = false;
    log("BAD_REQUIREMENT " + JSON.stringify({ i, r, ev }));
  }
}
check(evidenceOk, "requirement sources/offsets map back to raw JD quotes");
check(analysisDetail.json?.status === "draft", "analysis starts as draft");
check(await waitEl("job-analysis-confirm-1"), "analysis confirm button visible");
await click("job-analysis-confirm-1");
const confirmedAnalysis = await poll(async () => {
  const r = await apiGet(`/api/v1/jd-analyses/${analysisId}`);
  return r.json?.status === "confirmed" ? r.json : null;
}, 20000);
check(Boolean(confirmedAnalysis), "JD analysis confirmed via UI", confirmedAnalysis ? "confirmed_at=" + confirmedAnalysis.confirmed_at : "");
check(await waitEl("job-analysis-mapping-1"), "confirmed analysis exposes enter-mapping action");
await scrollTo("job-analysis-row-1");
await screenshot("cp_02_job_analysis_confirmed.png");

// ---------------------------------------------------------------------------
// A04: confirmed JD -> mapping -> real human select -> active confirm
// ---------------------------------------------------------------------------
await click("job-analysis-mapping-1");
check(await waitEl("mapping-generate-button"), "mapping tab opened from confirmed JD");
check((await bodyText()).includes(JOB_TITLE), "mapping context shows the selected job title");
await click("mapping-generate-button");
const mappingSetV1 = await poll(async () => {
  const r = await apiGet(`/api/v1/jd-analyses/${analysisId}/skill-mappings?limit=200`);
  const hit = (r.json?.items ?? []).find((s) => s.version === 1);
  return hit ?? null;
}, 20000);
check(Boolean(mappingSetV1), "draft mapping set generated via UI", mappingSetV1 ? "id=" + mappingSetV1.id : "");
const mappingSetV1Id = mappingSetV1.id;
const setV1 = await apiGet(`/api/v1/skill-mapping-sets/${mappingSetV1Id}`);
const rowsV1 = setV1.json?.rows ?? [];
const rowByReqName = (rows) => Object.fromEntries(rows.map((r) => [r.requirement_name, r]));
let m1 = rowByReqName(rowsV1);
check(
  setV1.json?.status === "draft" &&
    m1["Python 开发能力"]?.mapping_status === "ambiguous" &&
    m1["PostgreSQL 数据库实践"]?.mapping_status === "ambiguous" &&
    m1["FastAPI 框架"]?.mapping_status === "mapped" &&
    m1["Redis 缓存"]?.mapping_status === "mapped" &&
    m1["ZXQ-内部规则-演示"]?.mapping_status === "unmapped",
  "initial mapping rows: 2 ambiguous, 2 exact mapped, 1 unmapped",
  JSON.stringify(rowsV1.map((r) => [r.requirement_name, r.mapping_status, r.review_status])),
);
const reqIdByName = Object.fromEntries(rowsV1.map((r) => [r.requirement_name, r.requirement_id]));
// A05 in browser: confirming with pending review rows fails with Chinese hint, state intact
await scrollTo("mapping-confirm-button");
await click("mapping-confirm-button");
check(
  await waitText(M.mapping.incompleteHint, 8000),
  "confirm blocked while review rows pending (Chinese hint)",
);
const stillDraft = await apiGet(`/api/v1/skill-mapping-sets/${mappingSetV1Id}`);
check(stillDraft.json?.status === "draft", "incomplete confirm leaves mapping set draft");

async function resolveRowByCandidate(reqName, skillId) {
  const rowTestId = "mapping-row-" + reqIdByName[reqName];
  const candTestId = "mapping-candidate-" + skillId;
  const present = await waitFor(
    "(() => { const p = document.querySelector(" +
      JSON.stringify(qs(rowTestId)) +
      "); return Boolean(p && p.querySelector(" +
      JSON.stringify(qs(candTestId)) +
      ")); })()",
    10000,
  );
  if (!present) throw new Error("candidate button missing for " + reqName);
  await scrollTo(rowTestId);
  await clickIn(rowTestId, candTestId);
  const resolved = await poll(async () => {
    const r = await apiGet(`/api/v1/skill-mapping-sets/${mappingSetV1Id}`);
    const row = (r.json?.rows ?? []).find((x) => x.requirement_name === reqName);
    return row && row.mapping_status === "mapped" && row.review_status !== "needs_review" ? row : null;
  }, 20000);
  return resolved;
}
const pyResolved = await resolveRowByCandidate("Python 开发能力", skillIds["Python 编程"]);
check(Boolean(pyResolved), "human select resolved Python row via candidate button");
await sleep(400);
const pgResolved = await resolveRowByCandidate("PostgreSQL 数据库实践", skillIds["PostgreSQL 数据库"]);
check(Boolean(pgResolved), "human select resolved PostgreSQL row via candidate button");
check(
  await waitFor(
    "!document.querySelector('[data-testid=\"mapping-candidate-" +
      skillIds["PostgreSQL 数据库"] +
      "\"]')",
    10000,
  ),
  "selected candidate action reflects in UI",
);
await sleep(500);
await scrollTo("mapping-confirm-button");
await click("mapping-confirm-button");
const activeSetV1 = await poll(async () => {
  const r = await apiGet(`/api/v1/skill-mapping-sets/${mappingSetV1Id}`);
  return r.json?.status === "active" ? r.json : null;
}, 20000);
check(Boolean(activeSetV1), "mapping set v1 confirmed active via UI");
check(
  activeSetV1?.summary?.matched_count === 4 &&
    activeSetV1?.summary?.unmapped_count === 1 &&
    activeSetV1?.summary?.ambiguous_count === 0 &&
    activeSetV1?.summary?.unresolved_requirement_ids?.includes(reqIdByName["ZXQ-内部规则-演示"]),
  "active mapping summary: 4 matched, unknown requirement preserved unmapped",
  JSON.stringify(activeSetV1?.summary),
);
check(await waitEl("mapping-go-gap-button"), "active mapping exposes go-to-gap action");
await screenshot("cp_03_mapping_confirmed.png");

// ---------------------------------------------------------------------------
// A06: gap generation, exact 5 outcomes + 4 recommendations, confirm, reload
// ---------------------------------------------------------------------------
await click("mapping-go-gap-button");
check(await waitEl("gap-context-panel"), "gap tab opened from active mapping");
const gapReady = await poll(
  async () =>
    evaluate(
      "(() => { const b = document.querySelector('[data-testid=\"gap-generate-button\"]'); return Boolean(b && !b.disabled); })()",
    ),
  15000,
);
check(Boolean(gapReady), "gap generate enabled once profile revision and JD analysis are confirmed");
await scrollTo("gap-generate-button");
await click("gap-generate-button");
const gapV1 = await poll(async () => {
  const r = await apiGet(
    `/api/v1/gap-analyses?career_profile_revision_id=${profileRevId}&jd_analysis_id=${analysisId}&limit=200`,
  );
  const hit = (r.json?.items ?? []).find((g) => g.version === 1);
  return hit ?? null;
}, 20000);
check(Boolean(gapV1), "gap analysis generated via UI", gapV1 ? "id=" + gapV1.id : "");
const gapV1Id = gapV1.id;
const gapDetail = await apiGet(`/api/v1/gap-analyses/${gapV1Id}?include_freshness=true&limit=200`);
const snap = await apiGet(`/api/v1/gap-analyses/${gapV1Id}/snapshot`);
const snapJson = snap.json?.input_snapshot_json ?? {};
const snapReqName = Object.fromEntries((snapJson.jd?.requirements ?? []).map((r) => [r.id, r.name]));
const snapSkillName = Object.fromEntries((snapJson.mapping?.catalog_skills_consumed ?? []).map((s) => [s.id, s.name]));
const gsum = gapDetail.json?.summary ?? {};
check(
  gsum.requirement_count === 5 &&
    gsum.matched_requirement_count === 4 &&
    gsum.unresolved_requirement_count === 1 &&
    gsum.item_total === 5,
  "gap summary counts: 5 requirements / 4 matched / 1 unresolved / 5 items",
  JSON.stringify(gsum),
);
check(
  gsum.item_counts?.no_gap === 1 &&
    gsum.item_counts?.skill_gap === 1 &&
    gsum.item_counts?.evidence_gap === 1 &&
    gsum.item_counts?.info_unknown === 1 &&
    gsum.item_counts?.requirement_unresolved === 1,
  "gap summary item_counts: exactly one of each of five kinds",
  JSON.stringify(gsum.item_counts),
);
check(
  gsum.recommendation_total === 4 &&
    gsum.recommendation_counts?.develop_skill_and_evidence === 1 &&
    gsum.recommendation_counts?.provide_supporting_evidence === 1 &&
    gsum.recommendation_counts?.declare_or_assess_skill === 1 &&
    gsum.recommendation_counts?.complete_skill_mapping === 1,
  "gap summary recommendation_counts: exactly four actionable recommendations",
  JSON.stringify(gsum.recommendation_counts),
);
check(
  gapDetail.json?.freshness?.matches_current_inputs === true &&
    (gapDetail.json?.freshness?.changed_inputs ?? []).length === 0,
  "new gap freshness matches current inputs",
);
const itemsByKind = Object.fromEntries((gapDetail.json?.items ?? []).map((it) => [it.item_kind, it]));
const noGapItem = itemsByKind.no_gap;
check(
  snapReqName[noGapItem?.requirement_id] === "Python 开发能力" &&
    snapSkillName[noGapItem?.target_skill_id] === "Python 编程" &&
    noGapItem?.level_evaluation?.theory?.known_level === 4 &&
    noGapItem?.level_evaluation?.theory?.required_level === 3 &&
    noGapItem?.level_evaluation?.theory?.status === "met" &&
    noGapItem?.level_evaluation?.practice?.known_level === 4 &&
    noGapItem?.level_evaluation?.practice?.status === "met" &&
    noGapItem?.evidence_summary?.supporting_count === 1 &&
    noGapItem?.evidence_summary?.total_evidence_count === 1 &&
    noGapItem?.evidence_summary?.sufficient === true,
  "no_gap item: Python theory/practice met + self-declaration supporting evidence",
  JSON.stringify(noGapItem?.evidence_summary),
);
const selfDecl = (noGapItem?.evidence_summary?.evidence_items ?? [])[0];
check(
  selfDecl?.evidence_kind === "self_declaration" &&
    selfDecl?.support_role === "primary" &&
    selfDecl?.counts_as_capability_support === true &&
    selfDecl?.referenced_fact_validity === "not_applicable" &&
    selfDecl?.user_attribution_qualified === true,
  "no_gap evidence shows self_declaration primary + two-axis qualification",
  JSON.stringify(selfDecl),
);
const skillGapItem = itemsByKind.skill_gap;
check(
  snapReqName[skillGapItem?.requirement_id] === "PostgreSQL 数据库实践" &&
    snapSkillName[skillGapItem?.target_skill_id] === "PostgreSQL 数据库" &&
    skillGapItem?.level_evaluation?.theory?.known_level === 1 &&
    skillGapItem?.level_evaluation?.theory?.status === "below" &&
    skillGapItem?.level_evaluation?.practice?.known_level === 1 &&
    skillGapItem?.level_evaluation?.practice?.status === "below",
  "skill_gap item: PostgreSQL theory/practice below required level",
  JSON.stringify(skillGapItem?.level_evaluation),
);
const evidenceGapItem = itemsByKind.evidence_gap;
check(
  snapReqName[evidenceGapItem?.requirement_id] === "FastAPI 框架" &&
    snapSkillName[evidenceGapItem?.target_skill_id] === "FastAPI 框架" &&
    evidenceGapItem?.level_evaluation?.theory?.status === "met" &&
    evidenceGapItem?.level_evaluation?.practice?.status === "met" &&
    evidenceGapItem?.evidence_summary?.supporting_count === 0 &&
    evidenceGapItem?.evidence_summary?.sufficient === false,
  "evidence_gap item: FastAPI levels met but no supporting evidence",
);
const infoUnknownItem = itemsByKind.info_unknown;
check(
  snapReqName[infoUnknownItem?.requirement_id] === "Redis 缓存" &&
    snapSkillName[infoUnknownItem?.target_skill_id] === "Redis 缓存" &&
    infoUnknownItem?.level_evaluation?.theory?.status === "unknown" &&
    infoUnknownItem?.level_evaluation?.theory?.known_level === null &&
    infoUnknownItem?.level_evaluation?.practice?.status === "unknown",
  "info_unknown item: Redis has no declared profile skill",
);
const unresolvedItem = itemsByKind.requirement_unresolved;
check(
  snapReqName[unresolvedItem?.requirement_id] === "ZXQ-内部规则-演示" &&
    unresolvedItem?.target_skill_id === null,
  "requirement_unresolved item: ZXQ internal demo rule stays unmapped",
);
const recByName = Object.fromEntries((gapDetail.json?.recommendations ?? []).map((r) => [r.recommendation_kind, r]));
check(
  snapReqName[recByName.develop_skill_and_evidence?.requirement_id] === "PostgreSQL 数据库实践" &&
    snapSkillName[recByName.develop_skill_and_evidence?.target_skill_id] === "PostgreSQL 数据库" &&
    recByName.develop_skill_and_evidence?.priority === "high",
  "recommendation develop_skill_and_evidence targets PostgreSQL requirement + skill",
);
check(
  snapReqName[recByName.provide_supporting_evidence?.requirement_id] === "FastAPI 框架" &&
    snapSkillName[recByName.provide_supporting_evidence?.target_skill_id] === "FastAPI 框架" &&
    recByName.provide_supporting_evidence?.priority === "high",
  "recommendation provide_supporting_evidence targets FastAPI requirement + skill",
);
check(
  snapReqName[recByName.declare_or_assess_skill?.requirement_id] === "Redis 缓存" &&
    snapSkillName[recByName.declare_or_assess_skill?.target_skill_id] === "Redis 缓存" &&
    recByName.declare_or_assess_skill?.priority === "high",
  "recommendation declare_or_assess_skill targets Redis requirement + skill",
);
check(
  snapReqName[recByName.complete_skill_mapping?.requirement_id] === "ZXQ-内部规则-演示" &&
    recByName.complete_skill_mapping?.target_skill_id === null &&
    recByName.complete_skill_mapping?.priority === "high",
  "recommendation complete_skill_mapping targets unresolved ZXQ requirement",
);

check(
  (await waitEl("gap-detail-panel")) &&
    (await waitEl("gap-item-no_gap")) &&
    (await waitEl("gap-item-skill_gap")) &&
    (await waitEl("gap-item-evidence_gap")) &&
    (await waitEl("gap-item-info_unknown")) &&
    (await waitEl("gap-item-requirement_unresolved")),
  "gap UI renders five items in five groups",
);
const groupsPresent = await evaluate(
  "['no_gap','skill_gap','evidence_gap','info_unknown','requirement_unresolved'].map((k) => Boolean(document.querySelector('[data-testid=\"gap-group-' + k + '\"]'))).every(Boolean)",
);
const recsPresent = await evaluate(
  "['develop_skill_and_evidence','provide_supporting_evidence','declare_or_assess_skill','complete_skill_mapping'].map((k) => Boolean(document.querySelector('[data-testid=\"gap-rec-' + k + '\"]'))).every(Boolean)",
);
check(groupsPresent, "five gap groups visible");
check(recsPresent, "four recommendation cards visible");
const gapText = await bodyText();
const renderedTextChecks = [
  ["Python 开发能力", "requirement name Python"],
  ["PostgreSQL 数据库实践", "requirement name PostgreSQL"],
  ["FastAPI 框架", "requirement name FastAPI"],
  ["Redis 缓存", "requirement name Redis"],
  ["ZXQ-内部规则-演示", "requirement name ZXQ"],
  ["Python 编程", "skill name Python"],
  ["PostgreSQL 数据库", "skill name PostgreSQL"],
  [M.enums.evidenceKind.find((x) => x.value === "self_declaration").label, "evidence kind label self_declaration"],
  [M.enums.supportRole.find((x) => x.value === "primary").label, "support role label primary"],
  [M.gap.freshnessOk, "freshness OK notice"],
  [M.enums.gapKindUser.find((x) => x.value === "skill_gap").label, "user-facing kind label skill_gap"],
  [M.enums.recommendationKind.find((x) => x.value === "develop_skill_and_evidence").label, "recommendation label"],
];
for (const [needle, label] of renderedTextChecks) {
  check(gapText.includes(needle), "gap UI text contains " + label, needle);
}
// Scope the UUID check to the MVP gap detail panel: the shared project toolbar
// (P2) still renders the selected project's id and synthetic test project names.
const gapPanelText = await evaluate(
  "(document.querySelector('[data-testid=\"gap-detail-panel\"]')?.innerText) ?? ''",
);
const uuidLeak = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i.test(gapPanelText);
check(!uuidLeak && gapPanelText.length > 0, "gap detail visible text does not expose raw UUIDs");
await scrollTo("gap-detail-panel");
await screenshot("cp_04_gap_result.png");
await scrollTo("gap-confirm-button");
await click("gap-confirm-button");
const gapV1Confirmed = await poll(async () => {
  const r = await apiGet(`/api/v1/gap-analyses/${gapV1Id}?include_freshness=false&limit=10`);
  return r.json?.analysis?.status === "confirmed" ? r.json : null;
}, 20000);
check(Boolean(gapV1Confirmed), "gap analysis v1 confirmed via UI");
await screenshot("cp_05_gap_confirmed.png");

// reload: gap tab + confirmed result restored from server
await send("Page.reload");
check(
  await waitFor("document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"gap-detail-panel\"]'))", 25000),
  "gap tab restored after reload",
);
check((await bodyText()).includes("Python 开发能力"), "confirmed gap result reopened after reload");
const reloadGap = await apiGet(`/api/v1/gap-analyses/${gapV1Id}?include_freshness=true&limit=200`);
check(
  reloadGap.json?.analysis?.status === "confirmed" &&
    reloadGap.json?.summary?.item_total === 5 &&
    reloadGap.json?.summary?.recommendation_total === 4,
  "reload re-reads confirmed gap analysis from server",
);
await screenshot("cp_06_gap_after_reload.png");

// ---------------------------------------------------------------------------
// CP-A03/A04: Career Pack generated from the confirmed gap (UI entry + API)
// ---------------------------------------------------------------------------
await click("gap-go-career-pack-button");
check(await waitEl("career-pack-context-panel"), "career pack tab opened from confirmed gap page");
check(await waitText(M.careerPack.gapFreshnessOk, 12000), "career pack context shows gap freshness ok");
check((await bodyText()).includes(JOB_TITLE), "career pack context shows selected job title");
const cpGenEnabled = await poll(
  async () =>
    evaluate(
      "(() => { const b = document.querySelector('[data-testid=\"career-pack-generate-button\"]'); return Boolean(b && !b.disabled); })()",
    ),
  15000,
);
check(Boolean(cpGenEnabled), "career pack generate enabled for confirmed fresh gap");
await scrollTo("career-pack-generate-button");
// rapid double click must still create exactly one draft (sync in-flight lock)
await evaluate(
  "(() => { const el = document.querySelector('[data-testid=\"career-pack-generate-button\"]'); el.click(); el.click(); return true; })()",
);
const cpV1List = await poll(async () => {
  const r = await apiGet(`/api/v1/career-packs?gap_analysis_id=${gapV1Id}&limit=200`);
  const items = (r.json?.items ?? []).filter((p) => p.version === 1);
  return items.length >= 1 ? items : null;
}, 20000);
check(Boolean(cpV1List), "career pack draft v1 generated via UI", cpV1List ? "id=" + cpV1List[0].id : "");
check((cpV1List?.length ?? 0) === 1, "rapid double click creates exactly one career pack draft", "count=" + (cpV1List?.length ?? 0));
const packV1Id = cpV1List[0].id;
check(await waitEl("career-pack-detail-panel"), "career pack detail rendered after generation");
check(await waitText(M.careerPack.draftHint, 10000), "draft hint visible in Chinese UI");
await scrollTo("career-pack-detail-panel");
await screenshot("cp_09_career_pack_draft.png");

const pd = (await apiGet(`/api/v1/career-packs/${packV1Id}`)).json;
check(
  pd?.status === "draft" &&
    pd?.version === 1 &&
    pd?.gap_analysis_id === gapV1Id &&
    pd?.template_version === "mvp.career_pack.template.v1" &&
    pd?.rule_version === "mvp-cp-rules-1.0" &&
    pd?.freshness?.matches_current_inputs === true,
  "pack v1 persisted as draft with template/rule versions and fresh inputs",
  JSON.stringify({ status: pd?.status, version: pd?.version, freshness: pd?.freshness }),
);
const sections = pd?.sections ?? [];
check(
  sections.map((s) => s.code).join("|") === "resume_focus|jd_keywords|interview_prep|improvement_plan" &&
    sections.map((s) => s.title).join("|") === "简历定向建议|JD 关键词与覆盖情况|面试准备|技能与证据提升计划",
  "four sections with fixed codes and Chinese titles",
  sections.map((s) => s.code + ":" + s.title).join(", "),
);
const rfSec = sections.find((s) => s.code === "resume_focus");
const kwSec = sections.find((s) => s.code === "jd_keywords");
const ipSec = sections.find((s) => s.code === "interview_prep");
const plSec = sections.find((s) => s.code === "improvement_plan");
check(
  [rfSec, kwSec, ipSec, plSec].every((s) => (s?.blocks ?? []).length === 5),
  "each section has one block per gap item (5 blocks)",
  JSON.stringify(sections.map((s) => s.blocks.length)),
);
const blockForReq = (section, reqName) =>
  section.blocks.find((b) =>
    b.provenance.some((p) => p.ref_type === "requirement" && p.ref_id === reqIdByName[reqName]),
  );
const pyRf = blockForReq(rfSec, "Python 开发能力");
const pgRf = blockForReq(rfSec, "PostgreSQL 数据库实践");
const faRf = blockForReq(rfSec, "FastAPI 框架");
const reRf = blockForReq(rfSec, "Redis 缓存");
const zxRf = blockForReq(rfSec, "ZXQ-内部规则-演示");
check(
  pyRf?.block_id === "rf-001" &&
    pyRf?.kind === "existing_claim" &&
    pyRf?.title === "可突出：Python 编程" &&
    pyRf?.content.includes("练习项目使用 Python 编写数据处理脚本") &&
    pyRf?.content.includes("用户自评/规则评估，非系统验证") &&
    pyRf?.content.includes("用户自述，未经验证") &&
    pyRf?.edited === false,
  "no_gap -> resume existing_claim quotes the real self-declaration with unverified markers",
  pyRf?.title ?? "",
);
const pyProvTypes = (pyRf?.provenance ?? []).map((p) => p.ref_type);
check(
  ["gap_analysis", "gap_item", "requirement", "skill", "profile_skill", "profile_evidence"].every((t) =>
    pyProvTypes.includes(t),
  ),
  "no_gap resume block provenance covers gap/item/requirement/skill/profile_skill/profile_evidence",
  pyProvTypes.join(","),
);
const pyProvEvidence = (pyRf?.provenance ?? []).find((p) => p.ref_type === "profile_evidence");
check(
  pyProvEvidence?.label === "用户自述（可计入支撑）" &&
    pyProvEvidence?.detail === "用户自述：合成自述：练习项目使用 Python 编写数据处理脚本。",
  "profile_evidence provenance carries readable label + detail only for internal notes",
  JSON.stringify(pyProvEvidence),
);
check(
  pgRf?.kind === "suggestion" &&
    pgRf?.title === "暂缓主张：PostgreSQL 数据库（能力差距）" &&
    pgRf?.content.includes("暂不建议在简历中把「PostgreSQL 数据库」写为已掌握") &&
    (pgRf?.provenance ?? []).some((p) => p.ref_type === "gap_recommendation"),
  "skill_gap -> resume suggestion does not claim the skill; links recommendation",
  pgRf?.title ?? "",
);
check(
  faRf?.kind === "pending" &&
    faRf?.title === "待补证据：FastAPI 框架" &&
    faRf?.content.includes("尚未达到") &&
    faRf?.content.includes("补充真实、可归属的经历描述或证明材料"),
  "evidence_gap -> resume pending asks for verifiable evidence",
  faRf?.title ?? "",
);
check(
  reRf?.kind === "pending" &&
    reRf?.title === "待补充信息：Redis 缓存" &&
    reRf?.content.includes("尚未声明「Redis 缓存」") &&
    reRf?.content.includes("未确认前不要写入简历"),
  "info_unknown -> resume pending refuses to invent ability",
  reRf?.title ?? "",
);
check(
  zxRf?.kind === "pending" &&
    zxRf?.title === "待补充映射：ZXQ-内部规则-演示" &&
    zxRf?.content.includes("尚未映射到技能目录") &&
    zxRf?.content.includes("不要臆测") &&
    !(zxRf?.provenance ?? []).some((p) => p.ref_type === "skill" || p.ref_type === "profile_skill"),
  "requirement_unresolved -> resume pending points back to mapping without guessing a skill",
  zxRf?.title ?? "",
);
const kwBy = (reqName) => blockForReq(kwSec, reqName);
check(
  kwBy("Python 开发能力")?.title === "关键词：Python 开发能力 / Python 编程" &&
    kwBy("Python 开发能力")?.kind === "existing_claim" &&
    kwBy("Python 开发能力")?.content.includes("覆盖情况：已声明且自评达标"),
  "jd_keywords no_gap block shows covered status with skill keyword",
);
check(
  kwBy("PostgreSQL 数据库实践")?.kind === "suggestion" &&
    kwBy("PostgreSQL 数据库实践")?.content.includes("覆盖情况：能力不足"),
  "jd_keywords skill_gap block shows below-level coverage",
);
check(
  kwBy("FastAPI 框架")?.kind === "pending" &&
    kwBy("FastAPI 框架")?.content.includes("覆盖情况：已声明且自评达标") &&
    kwBy("FastAPI 框架")?.content.includes("证据不足"),
  "jd_keywords evidence_gap block marks evidence insufficient",
);
check(
  kwBy("Redis 缓存")?.kind === "pending" &&
    kwBy("Redis 缓存")?.content.includes("覆盖情况：信息待补充（画像尚未声明该技能）"),
  "jd_keywords info_unknown block marks info pending and preserves unknown",
);
check(
  kwBy("ZXQ-内部规则-演示")?.title === "关键词：ZXQ-内部规则-演示" &&
    kwBy("ZXQ-内部规则-演示")?.kind === "pending" &&
    kwBy("ZXQ-内部规则-演示")?.content.includes("要求未映射到技能目录"),
  "jd_keywords unresolved block keeps ZXQ unmapped keyword",
);
check(
  ipSec.blocks.every((b) => b.kind === "generic_example" && b.title.startsWith("面试准备：")) &&
    ipSec.blocks.every((b) =>
      b.content.includes("通用回答框架（仅为通用模板，必须替换为你自己的真实经历，不得照搬或编造）"),
    ),
  "interview_prep blocks are all generic_example templates (never user claims)",
);
const ipBy = (reqName) => blockForReq(ipSec, reqName);
check(
  ipBy("Python 开发能力")?.content.includes("请结合真实经历说明你如何运用「Python 编程」") &&
    ipBy("Python 开发能力")?.content.includes("请准备 1 个真实案例"),
  "interview_prep no_gap question anchors the declared skill + asks for a real case",
);
check(
  ipBy("PostgreSQL 数据库实践")?.content.includes("低于岗位门槛") &&
    ipBy("PostgreSQL 数据库实践")?.content.includes("不要夸大"),
  "interview_prep skill_gap states current level honestly + practice plan",
);
check(
  ipBy("FastAPI 框架")?.content.includes("可归属到你本人") &&
    ipBy("FastAPI 框架")?.content.includes("勿使用无法核实或不属于你的材料"),
  "interview_prep evidence_gap asks for attributable real case",
);
check(
  ipBy("Redis 缓存")?.content.includes("未知不等同于不具备") &&
    ipBy("Redis 缓存")?.content.includes("不要假设自己已掌握"),
  "interview_prep info_unknown treats unknown as unknown",
);
check(
  ipBy("ZXQ-内部规则-演示")?.content.includes("尚未映射到技能目录") &&
    ipBy("ZXQ-内部规则-演示")?.content.includes("不要臆测对应技能"),
  "interview_prep unresolved points back to mapping",
);
check(
  plSec.blocks.every((b) => b.kind === "suggestion" && b.title.startsWith("提升计划：")),
  "improvement_plan blocks are all suggestions",
);
const plBy = (reqName) => blockForReq(plSec, reqName);
check(
  plBy("Python 开发能力")?.content.includes("建议（保持优势）") &&
    plBy("Python 开发能力")?.content.includes("确认可归属到本人"),
  "improvement_plan no_gap suggests keeping advantage with verifiable example",
);
check(
  plBy("PostgreSQL 数据库实践")?.content.includes("学习知识要点") &&
    plBy("PostgreSQL 数据库实践")?.content.includes("优先级：") &&
    plBy("PostgreSQL 数据库实践")?.content.includes("完成条件：自评达到要求"),
  "improvement_plan skill_gap carries priority + learning/practice/evidence steps",
);
check(
  plBy("FastAPI 框架")?.content.includes("补充真实、可归属的证据") &&
    plBy("FastAPI 框架")?.content.includes("至少 1 条可计入支撑的证据"),
  "improvement_plan evidence_gap targets supporting evidence",
);
check(
  plBy("Redis 缓存")?.content.includes("新增技能声明「Redis 缓存」") &&
    plBy("Redis 缓存")?.content.includes("信息未知不等同于能力不足"),
  "improvement_plan info_unknown points to profile declaration/self-assessment",
);
check(
  plBy("ZXQ-内部规则-演示")?.content.includes("回到「技能映射」") &&
    plBy("ZXQ-内部规则-演示")?.content.includes("重新生成并确认差距分析"),
  "improvement_plan unresolved points back to mapping",
);
check(
  pd?.summary?.section_count === 4 &&
    pd?.summary?.block_count === 20 &&
    pd?.summary?.edited_block_count === 0 &&
    pd?.summary?.item_kind_counts?.no_gap === 1 &&
    pd?.summary?.item_kind_counts?.skill_gap === 1 &&
    pd?.summary?.item_kind_counts?.evidence_gap === 1 &&
    pd?.summary?.item_kind_counts?.info_unknown === 1 &&
    pd?.summary?.item_kind_counts?.requirement_unresolved === 1 &&
    pd?.summary?.block_kind_counts?.user_edited === 0,
  "pack summary keeps all five gap kinds distinct (each 1) and zero edits",
  JSON.stringify(pd?.summary),
);
const allBlocksV1 = sections.flatMap((s) => s.blocks);
check(
  allBlocksV1.every((b) => b.provenance.length > 0 && b.content.trim().length > 0 && b.generated_content === b.content),
  "every block keeps non-empty content and provenance; generated_content mirrors content",
);
check(
  !allBlocksV1.some((b) => b.content.includes("系统验证通过") || b.content.includes("已验证具备")),
  "generated content never asserts system-verified capabilities",
);

// UI rendering checks for the draft
for (const code of ["resume_focus", "jd_keywords", "interview_prep", "improvement_plan"]) {
  check(await waitEl("career-pack-section-" + code), "career pack section panel rendered: " + code);
}
const uiBlockCount = await evaluate(
  "document.querySelectorAll('[data-testid^=\"career-pack-block-\"]').length",
);
check(uiBlockCount === 20, "UI renders 20 structured blocks", "count=" + uiBlockCount);
const uiKinds = await evaluate(
  "[...document.querySelectorAll('[data-testid^=\"career-pack-block-\"]')].map((el) => el.getAttribute('data-block-kind'))",
);
check(
  uiKinds.filter((k) => k === "existing_claim").length === 2 &&
    uiKinds.filter((k) => k === "suggestion").length === 7 &&
    uiKinds.filter((k) => k === "pending").length === 6 &&
    uiKinds.filter((k) => k === "generic_example").length === 5,
  "UI block kind distribution matches deterministic generator",
  JSON.stringify({ existing: uiKinds.filter((k) => k === "existing_claim").length, suggestion: uiKinds.filter((k) => k === "suggestion").length, pending: uiKinds.filter((k) => k === "pending").length, generic: uiKinds.filter((k) => k === "generic_example").length }),
);
const cpPanelText = await evaluate(
  "(document.querySelector('[data-testid=\"career-pack-detail-panel\"]')?.innerText) ?? ''",
);
check(
  cpPanelText.includes(M.careerPack.provenanceTitle) &&
    cpPanelText.includes("用户自述（可计入支撑）") &&
    cpPanelText.includes("通用示例（非你的经历）"),
  "UI shows provenance summary, evidence label and generic-example badge",
);
check(
  cpPanelText.length > 0 &&
    !/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i.test(cpPanelText),
  "career pack detail visible text does not expose raw UUIDs",
);

// ---------------------------------------------------------------------------
// CP-A05: structured edit -> discard -> unsaved guard -> save -> reload -> confirm
// ---------------------------------------------------------------------------
const pyResumeBlockId = pyRf.block_id;
const editedText = "（用户编辑，未经验证）我使用 Python 编写课程数据处理脚本，待补充可公开的项目细节与结果。";
await scrollTo("career-pack-input-" + pyResumeBlockId);
await setValue("career-pack-input-" + pyResumeBlockId, "临时未保存编辑");
await sleep(250);
const unsavedState = await evaluate(
  "(() => { const s = document.querySelector('[data-testid=\"career-pack-save-button\"]'); const c = document.querySelector('[data-testid=\"career-pack-confirm-button\"]'); const b = document.querySelector('[data-testid=\"career-pack-block-" +
    pyResumeBlockId +
    "\"]'); return { saveEnabled: Boolean(s && !s.disabled), confirmDisabled: Boolean(c && c.disabled), dirty: Boolean(b && b.getAttribute('data-block-dirty') === 'true'), confirmHint: document.body.innerText.includes(" +
    JSON.stringify(M.careerPack.unsavedBeforeConfirm) +
    ") }; })()",
);
check(
  unsavedState.saveEnabled && unsavedState.confirmDisabled && unsavedState.dirty && unsavedState.confirmHint,
  "unsaved edit enables save, disables confirm with Chinese hint and marks block dirty",
  JSON.stringify(unsavedState),
);
await click("career-pack-discard-button");
await sleep(300);
const afterDiscard = await evaluate(
  "document.querySelector('[data-testid=\"career-pack-input-" + pyResumeBlockId + "\"]')?.value ?? ''",
);
check(afterDiscard === pyRf.content, "discard restores the generated content");
await setValue("career-pack-input-" + pyResumeBlockId, editedText);
await sleep(250);
await screenshot("cp_10_career_pack_editing.png");
await scrollTo("career-pack-save-button");
await click("career-pack-save-button");
const savedPack = await poll(async () => {
  const r = await apiGet(`/api/v1/career-packs/${packV1Id}`);
  const b = (r.json?.sections ?? [])[0]?.blocks?.find((x) => x.block_id === pyResumeBlockId);
  return b && b.content === editedText && b.edited === true ? r.json : null;
}, 20000);
check(Boolean(savedPack), "edited block saved to server via UI");
const savedBlock = (savedPack?.sections ?? [])[0]?.blocks?.find((x) => x.block_id === pyResumeBlockId);
check(
  savedBlock?.kind === "user_edited" &&
    savedBlock?.origin_kind === "existing_claim" &&
    savedBlock?.generated_content === pyRf.generated_content &&
    Boolean(savedBlock?.edited_at),
  "edited block keeps generated_content + origin_kind, becomes user_edited",
  savedBlock?.kind ?? "",
);
check(
  JSON.stringify(savedBlock?.provenance) === JSON.stringify(pyRf.provenance),
  "provenance references unchanged after manual text edit",
);
check(
  savedPack?.status === "draft" &&
    savedPack?.version === 1 &&
    savedPack?.updated_at !== pd.updated_at &&
    savedPack?.summary?.edited_block_count === 1 &&
    savedPack?.summary?.block_kind_counts?.user_edited === 1,
  "saved draft increments updated_at and summary edit counters",
  JSON.stringify(savedPack?.summary),
);
check(await waitText(M.careerPack.blockEditedNotice, 10000), "edited block shows unverified user-edited notice in UI");
check(
  await waitFor(
    "document.querySelector('[data-testid=\"career-pack-block-" +
      pyResumeBlockId +
      "\"]')?.getAttribute('data-block-edited') === 'true'",
    8000,
  ),
  "saved block marked edited in UI",
);
check(
  await waitFor(
    "(() => { const b = document.querySelector('[data-testid=\"career-pack-save-button\"]'); return Boolean(b) && b.disabled; })()",
    8000,
  ),
  "save button disabled after save when no further changes",
);

// reload restores saved edit from the server (localStorage only keeps ids)
await send("Page.reload");
check(
  await waitFor(
    "document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"career-pack-detail-panel\"]'))",
    25000,
  ),
  "career pack tab restored after reload",
);
check(
  await waitFor(
    "document.querySelector('[data-testid=\"career-pack-input-" +
      pyResumeBlockId +
      "\"]')?.value === " +
      JSON.stringify(editedText),
    15000,
  ),
  "saved edit restored from server after reload",
);
const reloadedPack = (await apiGet(`/api/v1/career-packs/${packV1Id}`)).json;
check(
  reloadedPack?.status === "draft" &&
    reloadedPack?.version === 1 &&
    reloadedPack?.sections?.[0]?.blocks?.find((x) => x.block_id === pyResumeBlockId)?.content === editedText,
  "reload re-reads saved draft revision from server",
);
check((await bodyText()).includes(M.careerPack.blockEditedNotice), "edited notice visible after reload");
await screenshot("cp_11_career_pack_reloaded.png");

await scrollTo("career-pack-confirm-button");
const cpConfirmEnabled = await poll(
  async () =>
    evaluate(
      "(() => { const b = document.querySelector('[data-testid=\"career-pack-confirm-button\"]'); return Boolean(b && !b.disabled); })()",
    ),
  15000,
);
check(Boolean(cpConfirmEnabled), "confirm enabled for fresh draft with saved edits");
await click("career-pack-confirm-button");
const confirmedPackV1 = await poll(async () => {
  const r = await apiGet(`/api/v1/career-packs/${packV1Id}`);
  return r.json?.status === "confirmed" ? r.json : null;
}, 20000);
check(Boolean(confirmedPackV1), "career pack v1 confirmed via UI", confirmedPackV1 ? "confirmed_at=" + confirmedPackV1.confirmed_at : "");
check(
  confirmedPackV1?.sections?.[0]?.blocks?.find((x) => x.block_id === pyResumeBlockId)?.content === editedText &&
    confirmedPackV1?.sections?.[0]?.blocks?.find((x) => x.block_id === pyResumeBlockId)?.kind === "user_edited",
  "confirmed pack keeps the user-edited block (marked user_edited)",
);
check(
  await waitFor(
    "!document.querySelector('[data-testid=\"career-pack-input-" + pyResumeBlockId + "\"]')",
    12000,
  ),
  "confirmed pack becomes read-only (no textarea inputs)",
);
const confirmedUiText = await evaluate(
  "document.querySelector('[data-testid=\"career-pack-content-" + pyResumeBlockId + "\"]')?.textContent ?? ''",
);
check(confirmedUiText === editedText, "confirmed pack displays saved content read-only");
check(await waitEl("career-pack-export-panel"), "export panel visible for confirmed fresh pack");
check(await waitText(M.careerPack.confirmedHint, 8000), "confirmed hint visible in UI");
await scrollTo("career-pack-detail-panel");
await screenshot("cp_12_career_pack_confirmed.png");

// ===========================================================================
// AR-03/04/05: application-ready resume from confirmed fresh career pack
// ===========================================================================
const AR_NAME = `合成候选人甲${token}`;
const AR_EMAIL = `candidate-${token}@example.test`;
const AR_PHONE = "13800000000";
const AR_LOC = "合成城市";
const AR_HEADLINE = `合成数据分析求职者（${token}）`;
const AR_LINK = `https://example.test/portfolio-${token}`;
const AR_SUMMARY =
  "合成个人概述：具备 Python 数据分析与 SQL 查询练习经验；以上内容均为合成演示数据，待本人核实。";
const AR_SELF_SKILL = "Pandas（本人自述）";
const AR_SELF_ROLE = `数据清洗练习项目（本人自述 ${token}）`;
const AR_SELF_ORG = "合成练习小组";
const AR_LONG_DESC = [
  "第一段合成练习说明：这是我本人完成的数据清洗练习项目，使用 Python 读取合成 CSV 数据，处理缺失值与重复记录，并输出清洗报告。",
  "第二段合成练习说明：在项目中我练习了分组聚合、时间字段解析与异常值检查；所有数据均为课程公开的合成样例，不包含任何真实用户信息。",
  "第三段合成练习说明：为了验证长简历分页，我补充了多段练习过程记录，包括数据字段口径核对、缺失比例统计、清洗前后对比以及结果复核步骤。",
  "第四段合成练习说明：我使用 Pandas 完成合成分组统计，并用简单图表检查分布是否合理；该段内容仅为打印分页样本，不代表真实项目成果。",
  "第五段合成练习说明：在练习过程中我记录了遇到的问题，例如日期格式不一致与分类字段拼写差异，并通过统一映射规则解决合成数据的清洗问题。",
  "第六段合成练习说明：最后我整理了清洗规则清单与复盘笔记，用于后续学习；所有描述均为本人自述草稿，需自行核实后再用于任何正式材料。",
].join("\n\n");
const AR_LONG_HIGHLIGHTS = [
  "合成练习要点一：使用 Python 读取并检查合成 CSV 的字段类型与缺失比例。",
  "合成练习要点二：使用 Pandas 完成缺失值填充与重复记录去重。",
  "合成练习要点三：输出合成数据清洗前后的统计摘要与对比表。",
  "合成练习要点四：整理合成练习复盘笔记，标注待本人核实的内容。",
  "合成练习要点五：以上条目均为合成演示数据，不代表真实项目成果。",
];

await waitEl("career-pack-make-resume-button", 15000);
check(
  (await bodyText()).includes(M.careerPack.boundaryNote),
  "career pack tab states internal-prep vs external-resume boundary",
);
check(
  await waitEl("interview-practice-panel"),
  "confirmed career pack embeds private interview practice panel",
);
await scrollTo("career-pack-make-resume-panel");
await screenshot("ar_01_cp_confirmed_make_resume.png");
await click("career-pack-make-resume-button");
check(await waitEl("resume-context-panel"), "resume tab opened from confirmed fresh career pack");
check(await waitEl("resume-generate-button"), "resume generate button visible");
check((await bodyText()).includes(M.resume.boundaryNote), "resume tab shows boundary note in Chinese");
const resumeGenEnabled = await poll(
  async () =>
    evaluate(
      "(() => { const b = document.querySelector('[data-testid=\"resume-generate-button\"]'); return Boolean(b && !b.disabled); })()",
    ),
  15000,
);
check(Boolean(resumeGenEnabled), "resume generate enabled for confirmed fresh career pack");
await scrollTo("resume-generate-button");
await evaluate(
  "(() => { const el = document.querySelector('[data-testid=\"resume-generate-button\"]'); el.click(); el.click(); return true; })()",
);
const resumeListV1 = await poll(async () => {
  const r = await apiGet(`/api/v1/resumes?career_pack_id=${packV1Id}&limit=200`);
  const items = (r.json?.items ?? []).filter((x) => x.version === 1);
  return items.length >= 1 ? items : null;
}, 20000);
check(Boolean(resumeListV1), "resume draft v1 generated via UI", resumeListV1 ? "id=" + resumeListV1[0].id : "");
check(
  (resumeListV1?.length ?? 0) === 1,
  "rapid double click creates exactly one resume draft",
  "count=" + (resumeListV1?.length ?? 0),
);
const resumeV1Id = resumeListV1[0].id;
check(await waitEl("resume-detail-panel"), "resume detail rendered after generation");
check(
  (await waitEl("resume-materials-panel")) &&
    (await waitEl("resume-editor-panel")) &&
    (await waitEl("resume-preview")),
  "internal materials, editor and external preview rendered",
);
const rd0 = (await apiGet(`/api/v1/resumes/${resumeV1Id}?include_freshness=true`)).json;
const rd0Cand = rd0?.candidates ?? {};
const candSkillNames = (rd0Cand.skills ?? []).map((c) => c.name).sort().join("|");
const expectedSkillNames = ["FastAPI 框架", "PostgreSQL 数据库", "Python 编程"].sort().join("|");
check(
  rd0?.status === "draft" &&
    rd0?.version === 1 &&
    rd0?.source?.career_pack_version === 1 &&
    rd0?.source?.job_title === JOB_TITLE &&
    rd0?.content?.target_role === JOB_TITLE &&
    rd0?.content?.basics?.full_name === null &&
    (rd0?.content?.skills ?? []).length === 0 &&
    rd0?.freshness?.matches_current_inputs === true,
  "resume draft persisted with CP source, prefilled target role, empty content and fresh inputs",
);
check(
  candSkillNames === "Python 编程" &&
    rd0Cand.skills.find((c) => c.name === "Python 编程")?.origin === "user_edited_unverified" &&
    rd0Cand.skills.find((c) => c.name === "Python 编程")?.jd_alignment?.item_kind === "no_gap" &&
    !(rd0Cand.skills ?? []).some((c) => c.name === "PostgreSQL 数据库") &&
    !(rd0Cand.skills ?? []).some((c) => c.name === "FastAPI 框架") &&
    (rd0Cand.blocked ?? []).length === 4 &&
    ["skill_gap", "evidence_gap", "info_unknown", "requirement_unresolved"].every((k) =>
      (rd0Cand.blocked ?? []).some((b) => b.reason === k),
    ) &&
    !(rd0Cand.skills ?? []).some((c) => c.name === "Redis 缓存") &&
    (rd0Cand.experiences ?? []).some(
      (c) => c.kind === "work" && c.organization === "合成科技有限公司",
    ) &&
    (rd0Cand.experiences ?? []).some((c) => c.origin === "profile_evidence") &&
    (rd0Cand.education ?? []).some((c) => c.institution === "合成大学（数据科学）") &&
    (rd0Cand.summary_hints ?? []).length === 1 &&
    rd0Cand.summary_hints[0].origin === "user_edited_unverified",
  "candidates only offer no-gap declared skill (Python); blocked gap blocks stay non-selectable; edited CP block stays unverified",
  JSON.stringify({
    skills: (rd0Cand.skills ?? []).map((c) => c.name + ":" + c.origin),
    blocked: (rd0Cand.blocked ?? []).map((b) => b.reason),
    experiences: (rd0Cand.experiences ?? []).map((c) => c.origin),
  }),
);
const blockedIds = (rd0Cand.blocked ?? []).map((b) => b.block_id);
let allBlockedShown = blockedIds.length === 4;
for (const id of blockedIds) {
  if (!(await waitEl("resume-blocked-" + id))) allBlockedShown = false;
}
check(allBlockedShown, "blocked gap blocks shown as read-only internal warnings");
check(
  await evaluate(
    "document.querySelectorAll('[data-testid=\"resume-blocked-panel\"] button').length === 0",
  ),
  "blocked panel exposes no select/add actions",
);
const materialsText = await evaluate(
  "(document.querySelector('[data-testid=\"resume-materials-panel\"]')?.innerText) ?? ''",
);
check(
  materialsText.includes("Python 编程") &&
    materialsText.includes("合成科技有限公司") &&
    materialsText.includes("合成大学（数据科学）") &&
    materialsText.includes(M.resume.originUserEditedUnverified) &&
    materialsText.includes(M.resume.originProfileWork) &&
    materialsText.includes(M.resume.originProfileEducation) &&
    materialsText.includes(M.resume.originProfileEvidence) &&
    !(await evaluate(
      "Array.from(document.querySelectorAll('[data-testid=\"resume-materials-panel\"] button')).some((b) => /PostgreSQL|FastAPI|Redis|ZXQ/.test(b.closest('.list-card')?.innerText ?? ''))",
    )),
  "materials panel only offers selectable facts with origin labels; blocked blocks have no select button",
);

// edit basics, link, select real candidates, add self-declared skill + project
await setValue("resume-input-full-name", AR_NAME);
await setValue("resume-input-email", AR_EMAIL);
await setValue("resume-input-phone", AR_PHONE);
await setValue("resume-input-location", AR_LOC);
await setValue("resume-input-headline", AR_HEADLINE);
await setValue("resume-input-summary", AR_SUMMARY);
await setValue("resume-link-input", AR_LINK);
await click("resume-link-add-button");
check(await waitEl("resume-link-0"), "external link added to resume basics");
await scrollTo("resume-add-skill-Python 编程");
await click("resume-add-skill-Python 编程");
check(await waitEl("resume-skill-row-0"), "Python declared skill candidate selected into resume");
const workCandidate = (rd0Cand.experiences ?? []).find((c) => c.kind === "work");
const evidenceCandidate = (rd0Cand.experiences ?? []).find((c) => c.origin === "profile_evidence");
check(
  Boolean(workCandidate) && Boolean(evidenceCandidate),
  "profile work record and supporting-evidence candidates exist",
);
await scrollTo("resume-add-experience-" + workCandidate.candidate_key);
await click("resume-add-experience-" + workCandidate.candidate_key);
await sleep(250);
await scrollTo("resume-add-education-合成大学（数据科学）");
await click("resume-add-education-合成大学（数据科学）");
await sleep(250);
await setValue("resume-self-skill-input", AR_SELF_SKILL);
await click("resume-self-skill-add-button");
check(await waitEl("resume-skill-row-1"), "self-declared skill added as user-declared entry");
const skillRowsState = await evaluate(
  "[0,1].map((i) => { const el = document.querySelector('[data-testid=\"resume-skill-row-' + i + '\"]'); return el ? [el.getAttribute('data-source-user-declared'), el.querySelector('input')?.value ?? ''] : null; })",
);
check(
  skillRowsState[0]?.[0] === "false" &&
    skillRowsState[0]?.[1] === "Python 编程" &&
    skillRowsState[1]?.[0] === "true" &&
    skillRowsState[1]?.[1] === AR_SELF_SKILL,
  "skill rows keep source-linked vs user-declared distinction",
  JSON.stringify(skillRowsState),
);
await click("resume-add-self-experience-button");
await sleep(250);
await setValue("resume-experience-org-1", AR_SELF_ORG);
await setValue("resume-experience-role-1", AR_SELF_ROLE);
await setValue("resume-experience-start-1", "2026-03");
await setValue("resume-experience-end-1", "2026-06");
await setValue("resume-experience-desc-1", AR_LONG_DESC);
for (let h = 0; h < AR_LONG_HIGHLIGHTS.length; h++) {
  await click("resume-experience-highlight-add-1");
  await sleep(120);
  await setValue(`resume-experience-highlight-1-${h}`, AR_LONG_HIGHLIGHTS[h]);
}
const selfExpState = await evaluate(
  "(() => { const el = document.querySelector('[data-testid=\"resume-experience-1\"]'); return el ? el.getAttribute('data-source-user-declared') : null; })()",
);
check(selfExpState === "true", "self-declared project marked as user-declared entry");
const noticeText = await evaluate(
  "(document.querySelector('[data-testid=\"resume-user-declared-notice\"]')?.innerText) ?? ''",
);
check(
  noticeText.includes(AR_SELF_SKILL) && noticeText.includes(AR_SELF_ROLE),
  "confirmation checklist lists self-declared items before confirm",
);
const previewName = await evaluate(
  "document.querySelector('[data-testid=\"resume-preview-name\"]')?.textContent ?? ''",
);
const previewText = await evaluate(
  "(document.querySelector('[data-testid=\"resume-preview-sheet\"]')?.innerText) ?? ''",
);
check(
  previewName === AR_NAME &&
    previewText.includes(AR_EMAIL) &&
    previewText.includes(AR_PHONE) &&
    previewText.includes(AR_LOC) &&
    previewText.includes(AR_LINK) &&
    previewText.includes(AR_HEADLINE) &&
    previewText.includes(AR_SUMMARY),
  "external preview shows edited basics, contact, link, headline and summary",
);
check(
  previewText.includes("Python 编程") &&
    previewText.includes(AR_SELF_SKILL) &&
    previewText.includes(AR_SELF_ROLE) &&
    previewText.includes("合成科技有限公司") &&
    previewText.includes("合成大学（数据科学）"),
  "external preview shows selected skill/work/education and self-declared project",
);
check(
  !previewText.includes("PostgreSQL") &&
    !previewText.includes("FastAPI") &&
    !previewText.includes("Redis") &&
    !previewText.includes("ZXQ-内部规则-演示") &&
    !previewText.includes("用户自述证据"),
  "external preview omits unselected and blocked materials",
);
check(
  !previewText.includes(M.resume.originUserEditedUnverified) &&
    !previewText.includes(M.resume.originProfileDeclared) &&
    !previewText.includes(M.resume.jdAlignmentNone) &&
    !previewText.includes(M.resume.blockedTitle) &&
    !previewText.includes(M.careerPack.provenanceTitle) &&
    !previewText.includes(M.resume.userDeclaredNotice.split("{items}")[0]),
  "external preview excludes internal diagnostics and self-declaration notices",
);
const unsavedGuard = await evaluate(
  "(() => { const c = document.querySelector('[data-testid=\"resume-confirm-button\"]'); return { confirmDisabled: Boolean(c && c.disabled), hint: document.body.innerText.includes(" +
    JSON.stringify(M.resume.unsavedBeforeConfirm) +
    ") }; })()",
);
check(
  unsavedGuard.confirmDisabled && unsavedGuard.hint,
  "confirm disabled with Chinese hint while resume draft has unsaved edits",
  JSON.stringify(unsavedGuard),
);
await scrollTo("resume-editor-panel");
await screenshot("ar_02_resume_editing.png");
await scrollTo("resume-save-button");
await click("resume-save-button");
const savedResume = await poll(async () => {
  const r = await apiGet(`/api/v1/resumes/${resumeV1Id}?include_freshness=true`);
  const c = r.json?.content;
  return Boolean(
    c?.basics?.full_name === AR_NAME &&
      c?.basics?.email === AR_EMAIL &&
      c?.basics?.links?.includes(AR_LINK) &&
      c?.skills?.length === 2 &&
      c?.skills?.[0]?.user_declared === false &&
      c?.skills?.[0]?.source_ref?.ref_type === "profile_skill" &&
      c?.skills?.[1]?.user_declared === true &&
      c?.skills?.[1]?.source_ref === null &&
      c?.experiences?.length === 2 &&
      c?.experiences?.some(
        (e) =>
          e.kind === "work" &&
          e.source_ref?.ref_type === "work_experience_record" &&
          e.user_declared === false,
      ) &&
      c?.experiences?.some(
        (e) =>
          e.kind === "self_declared" &&
          e.user_declared === true &&
          e.source_ref === null &&
          e.description === AR_LONG_DESC &&
          e.highlights?.length === AR_LONG_HIGHLIGHTS.length,
      ) &&
      c?.education?.length === 1 &&
      c?.education?.[0]?.institution === "合成大学（数据科学）" &&
      c?.education?.[0]?.user_declared === false,
  );
}, 20000);
check(Boolean(savedResume), "resume draft saved to server with source-linked and self-declared entries separated");

await send("Page.reload");
check(
  await waitFor(
    "document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"resume-editor-panel\"]'))",
    25000,
  ),
  "resume tab restored after reload",
);
check(
  await waitFor(
    "document.querySelector('[data-testid=\"resume-input-full-name\"]')?.value === " +
      JSON.stringify(AR_NAME),
    15000,
  ),
  "saved resume restored from server after reload",
);
check(await waitText(AR_SELF_ROLE, 10000), "self-declared project restored after reload");
const reloadedResume = (await apiGet(`/api/v1/resumes/${resumeV1Id}?include_freshness=true`)).json;
check(
  reloadedResume?.status === "draft" &&
    reloadedResume?.content?.basics?.full_name === AR_NAME &&
    reloadedResume?.freshness?.matches_current_inputs === true,
  "reload re-reads saved resume draft from server",
);
await screenshot("ar_03_resume_reloaded.png");

await scrollTo("resume-confirm-button");
const resumeConfirmEnabled = await poll(
  async () =>
    evaluate(
      "(() => { const b = document.querySelector('[data-testid=\"resume-confirm-button\"]'); return Boolean(b && !b.disabled); })()",
    ),
  15000,
);
check(Boolean(resumeConfirmEnabled), "confirm enabled for saved fresh resume draft");
await click("resume-confirm-button");
const confirmedResume = await poll(async () => {
  const r = await apiGet(`/api/v1/resumes/${resumeV1Id}?include_freshness=true`);
  return r.json?.status === "confirmed" && r.json?.confirmed_at ? r.json : null;
}, 20000);
check(Boolean(confirmedResume), "resume v1 confirmed via UI", confirmedResume ? "confirmed_at=" + confirmedResume.confirmed_at : "");
check(
  confirmedResume?.version === 1 &&
    confirmedResume?.content?.basics?.full_name === AR_NAME &&
    confirmedResume?.content?.experiences?.length === 2,
  "confirmed resume keeps the saved content snapshot",
);
check(await waitEl("resume-export-panel"), "export panel visible for confirmed fresh resume");
const readonlyState = await evaluate(
  "(() => ({ nameDisabled: Boolean(document.querySelector('[data-testid=\"resume-input-full-name\"]')?.disabled), saveGone: !document.querySelector('[data-testid=\"resume-save-button\"]'), confirmGone: !document.querySelector('[data-testid=\"resume-confirm-button\"]'), addSelfGone: !document.querySelector('[data-testid=\"resume-add-self-experience-button\"]') }))()",
);
check(
  readonlyState.nameDisabled &&
    readonlyState.saveGone &&
    readonlyState.confirmGone &&
    readonlyState.addSelfGone,
  "confirmed resume is read-only in UI",
  JSON.stringify(readonlyState),
);
const patchConfirmed = await fetch(API_BASE + `/api/v1/resumes/${resumeV1Id}`, {
  method: "PATCH",
  headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
  body: JSON.stringify({ expected_updated_at: confirmedResume.updated_at, content: confirmedResume.content }),
});
check(patchConfirmed.status === 409, "PATCH on confirmed resume rejected with 409", "HTTP " + patchConfirmed.status);
const confirmAgain = await fetch(API_BASE + `/api/v1/resumes/${resumeV1Id}/confirm`, {
  method: "POST",
  headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
  body: "{}",
});
check(confirmAgain.status === 409, "re-confirm of already confirmed resume rejected with 409", "HTTP " + confirmAgain.status);
await scrollTo("resume-detail-panel");
await screenshot("ar_04_resume_confirmed.png");

// AR-04: real markdown download equals preview and API, safe minimal disclosure
await send("Page.setDownloadBehavior", { behavior: "allow", downloadPath: EVIDENCE_DIR });
const resumeMdName = `resume-v1-${resumeV1Id.slice(0, 8)}.md`;
const resumeMdPath = path.join(EVIDENCE_DIR, resumeMdName);
try {
  fs.rmSync(resumeMdPath, { force: true });
} catch {}
await scrollTo("resume-export-button");
await click("resume-export-button");
const exportPreview = await poll(async () => {
  const txt = await evaluate(
    "document.querySelector('[data-testid=\"resume-export-preview\"]')?.textContent ?? ''",
  );
  return txt.length > 0 ? txt : null;
}, 15000);
check(Boolean(exportPreview), "resume external Markdown preview rendered in UI");
const downloadedMd = await poll(async () => {
  try {
    const buf = fs.readFileSync(resumeMdPath);
    return buf.length > 0 ? buf : null;
  } catch {
    return null;
  }
}, 15000);
check(Boolean(downloadedMd), "browser downloaded a real resume .md file", resumeMdName);
check(
  Boolean(downloadedMd) && Buffer.from(exportPreview ?? "", "utf8").equals(downloadedMd),
  "downloaded resume bytes equal preview text (UTF-8)",
);
const resumeExportResp = await fetch(API_BASE + `/api/v1/resumes/${resumeV1Id}/export?format=markdown`);
const resumeExportText = await resumeExportResp.text();
check(
  resumeExportResp.status === 200 && resumeExportText === (exportPreview ?? ""),
  "API export bytes equal resume preview",
  "len=" + resumeExportText.length,
);
const resumeDisposition = resumeExportResp.headers.get("content-disposition") ?? "";
check(
  (resumeExportResp.headers.get("content-type") ?? "").includes("text/markdown") &&
    resumeDisposition.includes(resumeMdName),
  "export response has UTF-8 markdown media type and safe version-scoped filename",
  resumeDisposition,
);
check(
  resumeExportText.startsWith("# " + AR_NAME) &&
    resumeExportText.includes(AR_EMAIL) &&
    resumeExportText.includes(AR_PHONE) &&
    resumeExportText.includes(AR_LOC) &&
    resumeExportText.includes(AR_LINK) &&
    resumeExportText.includes(AR_HEADLINE) &&
    resumeExportText.includes("## 个人概述") &&
    resumeExportText.includes(AR_SUMMARY),
  "resume markdown renders selected basics, contact, link, headline and summary",
);
check(
  resumeExportText.includes("## 技能") &&
    resumeExportText.includes("- Python 编程") &&
    resumeExportText.includes("- " + AR_SELF_SKILL) &&
    resumeExportText.includes("## 经历") &&
    resumeExportText.includes("合成科技有限公司") &&
    resumeExportText.includes(AR_SELF_ROLE) &&
    resumeExportText.includes("## 教育经历") &&
    resumeExportText.includes("合成大学（数据科学）") &&
    resumeExportText.includes("目标岗位：" + JOB_TITLE),
  "resume markdown renders selected skills, work, education, self-declared project and target role",
);
check(
  !resumeExportText.includes("PostgreSQL") &&
    !resumeExportText.includes("FastAPI") &&
    !resumeExportText.includes("Redis") &&
    !resumeExportText.includes("ZXQ-内部规则-演示") &&
    !resumeExportText.includes("用户自述证据"),
  "resume markdown excludes unselected candidates and blocked gap skills",
);
check(
  !resumeExportText.includes(RAW_JD) &&
    !resumeExportText.includes("以上内容仅为合成测试岗位") &&
    ![profileId, profileRevId, jobId, gapV1Id, packV1Id].some((v) => resumeExportText.includes(v)) &&
    !/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i.test(resumeExportText),
  "resume markdown excludes raw JD, internal ids and UUIDs",
);
check(
  !resumeExportText.includes("block_id") &&
    !resumeExportText.includes("source_ref") &&
    !resumeExportText.includes("user_declared") &&
    !resumeExportText.includes("能力差距") &&
    !resumeExportText.includes("证据不足") &&
    !resumeExportText.includes("面试") &&
    !resumeExportText.includes("画像声明") &&
    !resumeExportText.includes("Career Pack"),
  "resume markdown excludes internal diagnostics, career pack and interview materials",
);

// AR-04: print DTO + no-navigation print page + real Chrome A4 PDF (long sample)
const printJson = await apiGet(`/api/v1/resumes/${resumeV1Id}/print`);
const printJsonText = JSON.stringify(printJson.json ?? {});
check(
  printJson.status === 200 &&
    printJson.json?.resume?.basics?.full_name === AR_NAME &&
    (printJson.json?.resume?.skills ?? []).includes("Python 编程") &&
    (printJson.json?.resume?.skills ?? []).includes(AR_SELF_SKILL),
  "print DTO returns filtered external resume data",
);
check(
  !printJsonText.includes("source_ref") &&
    !printJsonText.includes("user_declared") &&
    !printJsonText.includes("candidates") &&
    !printJsonText.includes("freshness") &&
    !printJsonText.includes("block_id"),
  "print DTO omits internal source metadata, candidates and diagnostics",
);
await send("Page.navigate", { url: WEB_BASE + "/resume-print?id=" + encodeURIComponent(resumeV1Id) });
check(
  await waitFor(
    "document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"resume-print-document\"]'))",
    25000,
  ),
  "resume print page rendered in real browser",
);
const printState = await evaluate(
  "(() => { const sheet = document.querySelector('[data-testid=\"resume-print-document\"]'); const doc = document.documentElement; return { noNav: !document.querySelector('nav') && !document.querySelector('[data-testid=\"tab-profile\"]') && !document.querySelector('[data-testid=\"tab-careerPack\"]'), hasToolbar: Boolean(document.querySelector('.print-toolbar.no-print')), noOverflow: doc.scrollWidth <= doc.clientWidth + 1, sheetWidth: sheet ? Math.round(sheet.getBoundingClientRect().width) : 0, sheetText: sheet ? sheet.innerText : '' }; })()",
);
check(
  printState.noNav && printState.hasToolbar && printState.noOverflow,
  "print view has no workspace navigation, hides toolbar on print and does not overflow horizontally",
  JSON.stringify({
    noNav: printState.noNav,
    hasToolbar: printState.hasToolbar,
    noOverflow: printState.noOverflow,
    sheetWidth: printState.sheetWidth,
  }),
);
check(
  printState.sheetText.includes(AR_NAME) &&
    printState.sheetText.includes(AR_EMAIL) &&
    printState.sheetText.includes(AR_HEADLINE) &&
    printState.sheetText.includes(AR_SUMMARY) &&
    printState.sheetText.includes("Python 编程") &&
    printState.sheetText.includes(AR_SELF_ROLE) &&
    printState.sheetText.includes("合成科技有限公司") &&
    printState.sheetText.includes("合成大学（数据科学）") &&
    printState.sheetText.includes("2026-03") &&
    printState.sheetText.includes("第六段合成练习说明") &&
    printState.sheetText.includes(AR_LONG_HIGHLIGHTS[4]),
  "print sheet renders full selected content including multi-paragraph long experience without truncation",
);
check(
  printState.sheetText.includes("目标岗位：" + JOB_TITLE) &&
    !printState.sheetText.includes("PostgreSQL") &&
    !printState.sheetText.includes("FastAPI") &&
    !printState.sheetText.includes("Redis") &&
    !printState.sheetText.includes("ZXQ-内部规则-演示") &&
    !printState.sheetText.includes("用户自述证据") &&
    !printState.sheetText.includes("能力差距") &&
    !printState.sheetText.includes("画像声明") &&
    !printState.sheetText.includes("source_ref") &&
    !printState.sheetText.includes("block_id"),
  "print sheet excludes unselected materials and internal diagnostics",
);
await screenshot("ar_05_print_view.png");
const pdfRes = await send("Page.printToPDF", {
  printBackground: true,
  preferCSSPageSize: true,
  displayHeaderFooter: false,
});
const pdfBuf = Buffer.from(pdfRes.data, "base64");
const resumePdfPath = path.join(EVIDENCE_DIR, "ar_resume_A4.pdf");
fs.writeFileSync(resumePdfPath, pdfBuf);
check(
  pdfBuf.length > 20000 && pdfBuf.slice(0, 5).toString("latin1") === "%PDF-",
  "Chrome generated a real PDF file from resume print view",
  "bytes=" + pdfBuf.length,
);
const pdfLatin = pdfBuf.toString("latin1");
const pageMatches = pdfLatin.match(/\/Type\s*\/Page(?![s])/g) ?? [];
const mediaBoxes = [...pdfLatin.matchAll(/\/MediaBox\s*\[\s*0\s+0\s+([0-9.]+)\s+([0-9.]+)\s*\]/g)].map((m) => [
  Number(m[1]),
  Number(m[2]),
]);
log("PDF_INFO " + JSON.stringify({ pages: pageMatches.length, mediaBoxes }));
check(
  pageMatches.length >= 2,
  "long resume PDF flows onto multiple pages instead of shrinking to one page",
  "pages=" + pageMatches.length,
);
check(
  mediaBoxes.length > 0 &&
    mediaBoxes.every(([w, h]) => Math.abs(w - 595) <= 2 && Math.abs(h - 842) <= 2),
  "PDF pages use A4 dimensions from @page",
  JSON.stringify(mediaBoxes),
);

// AR-05: private interview practice on confirmed career pack
await send("Page.navigate", { url: WEB_BASE + "/?tab=careerPack" });
check(
  await waitFor(
    "document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"career-pack-detail-panel\"]'))",
    25000,
  ),
  "career pack tab reopened for interview practice",
);
check(await waitEl("interview-practice-panel"), "interview practice panel visible on confirmed career pack");
check(
  (await waitEl("interview-question-ip-001", 15000)) && (await waitEl("interview-question-ip-005")),
  "interview questions rendered from CP interview_prep blocks",
);
const qCount = await evaluate(
  "document.querySelectorAll('[data-testid^=\"interview-question-ip-\"]').length",
);
check(qCount === 5, "interview question list uses CP blocks (one per gap item)", "count=" + qCount);
const ip0Text = await evaluate(
  "(document.querySelector('[data-testid=\"interview-question-ip-001\"]')?.innerText) ?? ''",
);
check(
  ip0Text.includes(M.interview.frameworkHint) &&
    ip0Text.includes(M.interview.practiceStatusNone) &&
    ip0Text.includes(
      M.enums.careerPackBlockKind.find((x) => x.value === "generic_example").label,
    ),
  "unpracticed question shows generic framework hint, block kind and unpracticed status",
);
check(
  await evaluate("!document.querySelector('[data-testid=\"interview-record-ip-001\"]')"),
  "no record shown before practice",
);
await scrollTo("interview-question-ip-001");
await screenshot("ar_06_interview_questions.png");
await click("interview-start-ip-001");
check(await waitEl("interview-editor-ip-001"), "interview editor opens for selected question");
await click("interview-save-ip-001");
check(await waitText(M.interview.blankAnswer, 8000), "blank interview answer rejected with Chinese hint");
await sleep(300);
const noPracticeYet = await apiGet(`/api/v1/interview-practices?career_pack_id=${packV1Id}&limit=200`);
check(
  (noPracticeYet.json?.items ?? []).length === 0,
  "blank interview answer is not persisted as practiced",
  "count=" + (noPracticeYet.json?.items ?? []).length,
);
const IV = {
  situation: "合成情境：课程项目中需要清洗一份合成订单数据。",
  task: "合成任务：我负责用 Python 完成缺失值处理与统计汇总。",
  action: "合成行动：我编写 Pandas 脚本清洗合成数据，并核对字段口径。",
  result: "合成结果：输出合成清洗报告，作为本人练习记录待核实。",
  free: "合成自由回答：以上均为合成练习文本，不代表真实工作经历。",
  notes: "合成私人笔记：下次补充指标口径解释。",
};
await setValue("interview-input-situation-ip-001", IV.situation);
await setValue("interview-input-task-ip-001", IV.task);
await setValue("interview-input-action-ip-001", IV.action);
await setValue("interview-input-result-ip-001", IV.result);
await setValue("interview-input-free-ip-001", IV.free);
await setValue("interview-input-notes-ip-001", IV.notes);
await click("interview-save-ip-001");
const savedPractice = await poll(async () => {
  const r = await apiGet(`/api/v1/interview-practices?career_pack_id=${packV1Id}&limit=200`);
  const hit = (r.json?.items ?? []).find((x) => x.question_key === "ip-001");
  return hit && hit.status === "practiced" && hit.answer?.situation === IV.situation ? hit : null;
}, 20000);
check(Boolean(savedPractice), "interview answer saved to server via UI", savedPractice ? "id=" + savedPractice.id : "");
check(await waitEl("interview-record-ip-001"), "saved interview record rendered in UI");
const practiceId = savedPractice.id;
const ivDetail = (await apiGet(`/api/v1/interview-practices/${practiceId}`)).json;
check(
  ivDetail?.answer?.action === IV.action &&
    ivDetail?.answer?.notes === IV.notes &&
    ivDetail?.stale === false &&
    ivDetail?.career_pack_version === 1,
  "server re-read keeps STAR/free text/private notes and pack version",
);
const storageDump = await evaluate("JSON.stringify(localStorage)");
check(
  !storageDump.includes(IV.situation) && !storageDump.includes(IV.notes),
  "private interview text is not stored in localStorage",
);
await click("interview-edit-ip-001");
check(await waitEl("interview-editor-ip-001"), "existing practice can be reopened for editing");
await setValue("interview-status-select-ip-001", "needs_improvement");
await click("interview-save-ip-001");
const updatedPractice = await poll(async () => {
  const r = await apiGet(`/api/v1/interview-practices/${practiceId}`);
  return r.json?.status === "needs_improvement" ? r.json : null;
}, 20000);
check(Boolean(updatedPractice), "practice status updated to needs_improvement via UI");
await send("Page.reload");
check(
  await waitFor(
    "document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"interview-record-ip-001\"]'))",
    25000,
  ),
  "saved interview record reopened after refresh",
);
const reopenedText = await evaluate(
  "(document.querySelector('[data-testid=\"interview-record-ip-001\"]')?.innerText) ?? ''",
);
const reopenedCardText = await evaluate(
  "(document.querySelector('[data-testid=\"interview-question-ip-001\"]')?.innerText) ?? ''",
);
check(
  reopenedText.includes(IV.situation) &&
    reopenedText.includes(IV.action) &&
    reopenedText.includes(IV.free) &&
    reopenedText.includes(IV.notes) &&
    reopenedCardText.includes(
      M.enums.practiceStatus.find((x) => x.value === "needs_improvement").label,
    ) &&
    reopenedCardText.includes(
      M.enums.practiceStatus.find((x) => x.value === "practiced").label,
    ) === false &&
    reopenedCardText.includes(M.interview.editPractice),
  "reopened record shows updated status, STAR, free text and notes after refresh",
);
await scrollTo("interview-question-ip-001");
await screenshot("ar_07_interview_saved.png");
const resumeAfterInterview = await fetch(API_BASE + `/api/v1/resumes/${resumeV1Id}/export?format=markdown`).then((r) => r.text());
check(
  !resumeAfterInterview.includes(IV.situation) &&
    !resumeAfterInterview.includes(IV.action) &&
    !resumeAfterInterview.includes(IV.notes) &&
    !resumeAfterInterview.includes("面试问答练习"),
  "private interview answers never appear in external resume markdown",
);

// AR-A07: real upstream change -> old confirmed resume becomes stale and refuses export/print
await clickTab("profile");
check(await waitEl("profile-editor-panel"), "profile tab reopened for upstream change");
await setValue("profile-base-select", profileRevId);
await click("profile-base-load-button");
const baseLoaded = await waitFor(
  "document.querySelector('[data-testid=\"profile-headline-input\"]')?.value === " +
    JSON.stringify(`合成画像 ${token}`),
  15000,
);
check(Boolean(baseLoaded), "confirmed profile revision loaded as base for a new revision");
await setValue("profile-headline-input", `合成画像（上游更新）${token}`);
await setValue("profile-change-summary-input", "合成数据：上游画像更新，用于验证旧简历 stale");
await scrollTo("profile-save-revision-button");
await click("profile-save-revision-button");
const profileV2 = await poll(async () => {
  const r = await apiGet(`/api/v1/career-profiles/${profileId}/revisions?limit=200`);
  const hit = (r.json?.items ?? []).find((x) => x.version === 2);
  return hit ?? null;
}, 20000);
check(Boolean(profileV2), "profile revision v2 saved via UI", profileV2 ? "id=" + profileV2.id : "");
check(await waitEl("profile-editor-confirm-button"), "profile v2 confirm button visible");
await scrollTo("profile-editor-confirm-button");
await click("profile-editor-confirm-button");
const profileV2Confirmed = await poll(async () => {
  const r = await apiGet(`/api/v1/career-profile-revisions/${profileV2.id}`);
  return r.json?.status === "confirmed" ? r.json : null;
}, 20000);
check(Boolean(profileV2Confirmed), "profile revision v2 confirmed via UI (real upstream change)");
await clickTab("resume");
check(await waitEl("resume-detail-panel"), "resume tab reopened after upstream change");
check(await waitText(M.resume.staleTitle, 12000), "old confirmed resume displays stale notice after upstream change");
const staleState = await evaluate(
  "(() => ({ exportPanel: Boolean(document.querySelector('[data-testid=\"resume-export-panel\"]')), exportButton: Boolean(document.querySelector('[data-testid=\"resume-export-button\"]')), confirmButton: Boolean(document.querySelector('[data-testid=\"resume-confirm-button\"]')) }))()",
);
check(
  !staleState.exportPanel && !staleState.exportButton && !staleState.confirmButton,
  "stale resume hides export/confirm actions in UI",
  JSON.stringify(staleState),
);
const staleDetail = (await apiGet(`/api/v1/resumes/${resumeV1Id}?include_freshness=true`)).json;
check(
  staleDetail?.status === "confirmed" &&
    staleDetail?.freshness?.matches_current_inputs === false &&
    (staleDetail?.freshness?.changed_inputs ?? []).includes("career_pack_freshness") &&
    staleDetail?.content?.basics?.full_name === AR_NAME &&
    staleDetail?.version === 1,
  "stale resume keeps confirmed snapshot intact and reports changed inputs",
  JSON.stringify(staleDetail?.freshness),
);
const staleExport = await fetch(API_BASE + `/api/v1/resumes/${resumeV1Id}/export?format=markdown`);
check(staleExport.status === 409, "export of stale confirmed resume rejected with 409", "HTTP " + staleExport.status);
const stalePrint = await apiGet(`/api/v1/resumes/${resumeV1Id}/print`);
check(stalePrint.status === 409, "print data of stale confirmed resume rejected with 409", "HTTP " + stalePrint.status);
await send("Page.navigate", { url: WEB_BASE + "/resume-print?id=" + encodeURIComponent(resumeV1Id) });
check(
  (await waitEl("resume-print-error", 20000)) &&
    !(await evaluate("Boolean(document.querySelector('[data-testid=\"resume-print-document\"]'))")),
  "print page re-checks freshness and refuses stale resume with visible error",
);
await send("Page.navigate", { url: WEB_BASE + "/?tab=resume" });
check(
  await waitFor(
    "document.readyState === 'complete' && Boolean(document.querySelector('[data-testid=\"resume-detail-panel\"]'))",
    25000,
  ),
  "resume tab restores confirmed stale snapshot for review",
);
await scrollTo("resume-detail-panel");
await screenshot("ar_08_resume_stale.png");

// remaining tabs switchable incl. resume
for (const tab of ["projects", "skills", "job", "profile", "mapping", "gap", "careerPack", "resume"]) {
  await clickTab(tab);
  const alive = await evaluate("Boolean(document.querySelector('.tab-content'))");
  check(alive, "tab switchable: " + tab);
}

const arFlowSeconds = ((Date.now() - flowStart) / 1000).toFixed(1);
check(
  consoleErrors.length === 0,
  "no uncaught browser exceptions during full flow",
  JSON.stringify(consoleErrors.slice(0, 5)),
);
log("E2E_DURATION_SECONDS " + arFlowSeconds);
log(
  "E2E_OBJECTS " +
    JSON.stringify({
      profileId,
      profileRevId,
      profileV2Id: profileV2.id,
      jobId,
      jdRevisionId,
      analysisId,
      mappingSetV1Id,
      gapV1Id,
      packV1Id,
      resumeV1Id,
      practiceId,
    }),
);
log("E2E_PASS_COUNT " + lines.filter((line) => line.startsWith("PASS ")).length);
log("E2E_RESULT " + (failures.length === 0 ? "PASS" : "FAIL") + " failures=" + failures.length);
if (failures.length > 0) log("FAILURES " + JSON.stringify(failures));
fs.writeFileSync(path.join(EVIDENCE_DIR, "mvp_ar_e2e.log"), lines.join("\n") + "\n", "utf8");
fs.writeFileSync(
  path.join(EVIDENCE_DIR, "mvp_ar_e2e_api_trail.log"),
  apiTrail.join("\n") + "\n",
  "utf8",
);
ws.close();
process.exit(failures.length === 0 ? 0 : 1);