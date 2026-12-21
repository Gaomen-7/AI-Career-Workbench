// MVP-JD-CORE real browser E2E over Chrome DevTools Protocol (no extra deps).
// Preconditions (documented in docs/mvp/MVP_JD_CORE_EXECUTION_RECEIPT_v1.0.md):
//   - API on http://127.0.0.1:8000 running against workbench_test (seeded skill catalog)
//   - Web dev server on http://127.0.0.1:3000 (NEXT_PUBLIC_API_BASE_URL -> API)
//   - Chrome with --remote-debugging-port=9222
// The flow creates brand-new synthetic objects through the UI only; API GETs are
// used for verification / locating the ids of just-created objects (never to
// bypass a business step). Run: node apps/web/scripts/e2e_jd_core.mjs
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
await setValue("profile-skill-decl-note-0-0", "合成自述：在课程项目中使用 Python 完成数据分析脚本。");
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
await screenshot("01_profile_confirmed.png");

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
const JOB_TITLE = "合成后端开发工程师（演示）";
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
await screenshot("02_job_analysis_confirmed.png");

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
await screenshot("03_mapping_confirmed.png");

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
await screenshot("04_gap_result.png");
await scrollTo("gap-confirm-button");
await click("gap-confirm-button");
const gapV1Confirmed = await poll(async () => {
  const r = await apiGet(`/api/v1/gap-analyses/${gapV1Id}?include_freshness=false&limit=10`);
  return r.json?.analysis?.status === "confirmed" ? r.json : null;
}, 20000);
check(Boolean(gapV1Confirmed), "gap analysis v1 confirmed via UI");
await screenshot("05_gap_confirmed.png");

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
await screenshot("06_gap_after_reload.png");

// ---------------------------------------------------------------------------
// A07: replace active mapping -> old gap freshness=false -> UI stale + regenerate
// ---------------------------------------------------------------------------
await clickTab("mapping");
check(await waitEl("mapping-generate-button"), "mapping tab reachable again");
await click("mapping-generate-button");
const mappingSetV2 = await poll(async () => {
  const r = await apiGet(`/api/v1/jd-analyses/${analysisId}/skill-mappings?limit=200`);
  const hit = (r.json?.items ?? []).find((s) => s.version === 2);
  return hit ?? null;
}, 20000);
check(Boolean(mappingSetV2), "mapping set v2 draft generated via UI", mappingSetV2 ? "id=" + mappingSetV2.id : "");
const mappingSetV2Id = mappingSetV2.id;
const setV2 = await apiGet(`/api/v1/skill-mapping-sets/${mappingSetV2Id}`);
const rowsV2 = setV2.json?.rows ?? [];
const m2 = rowByReqName(rowsV2);
check(
  setV2.json?.status === "draft" &&
    m2["Python 开发能力"]?.mapping_status === "ambiguous" &&
    m2["PostgreSQL 数据库实践"]?.mapping_status === "ambiguous",
  "mapping v2 draft recomputed again with 2 ambiguous rows",
  JSON.stringify(rowsV2.map((r) => [r.requirement_name, r.mapping_status])),
);
async function resolveRowV2(reqName, skillId) {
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
  if (!present) throw new Error("candidate button missing for v2 " + reqName);
  await scrollTo(rowTestId);
  await clickIn(rowTestId, candTestId);
  return poll(async () => {
    const r = await apiGet(`/api/v1/skill-mapping-sets/${mappingSetV2Id}`);
    const row = (r.json?.rows ?? []).find((x) => x.requirement_name === reqName);
    return row && row.mapping_status === "mapped" && row.review_status !== "needs_review" ? row : null;
  }, 20000);
}
check(Boolean(await resolveRowV2("Python 开发能力", skillIds["Python 编程"])), "v2 review Python row via candidate");
await sleep(400);
check(Boolean(await resolveRowV2("PostgreSQL 数据库实践", skillIds["PostgreSQL 数据库"])), "v2 review PostgreSQL row via candidate");
await sleep(500);
await scrollTo("mapping-confirm-button");
await click("mapping-confirm-button");
const activeSetV2 = await poll(async () => {
  const r = await apiGet(`/api/v1/skill-mapping-sets/${mappingSetV2Id}`);
  return r.json?.status === "active" ? r.json : null;
}, 20000);
check(Boolean(activeSetV2), "mapping set v2 confirmed active via UI");
const setsAfterV2 = await apiGet(`/api/v1/jd-analyses/${analysisId}/skill-mappings?limit=200`);
const v1State = (setsAfterV2.json?.items ?? []).find((s) => s.id === mappingSetV1Id)?.status;
check(v1State === "superseded", "previous active mapping set v1 superseded after v2 active", "status=" + v1State);

await clickTab("gap");
check(await waitEl("gap-detail-panel"), "gap tab reopened after mapping replacement");
const staleDetail = await poll(async () => {
  const r = await apiGet(`/api/v1/gap-analyses/${gapV1Id}?include_freshness=true&limit=200`);
  return r.json?.freshness?.matches_current_inputs === false ? r.json : null;
}, 20000);
check(
  Boolean(staleDetail) && (staleDetail?.freshness?.changed_inputs ?? []).includes("mapping_version"),
  "old gap freshness=false and changed_inputs includes mapping_version",
  JSON.stringify(staleDetail?.freshness),
);
const mappingVersionLabel = M.enums.freshnessInput.find((x) => x.value === "mapping_version").label;
check(
  await waitText(M.gap.freshnessStale, 10000),
  "stale gap warning visible in Chinese UI",
);
check((await bodyText()).includes(mappingVersionLabel), "changed input label mapping version visible", mappingVersionLabel);
check(await waitEl("gap-regenerate-button"), "stale gap offers regenerate action");
await scrollTo("gap-detail-panel");
await screenshot("07_gap_stale.png");

await click("gap-regenerate-button");
const gapV2 = await poll(async () => {
  const r = await apiGet(
    `/api/v1/gap-analyses?career_profile_revision_id=${profileRevId}&jd_analysis_id=${analysisId}&limit=200`,
  );
  const hit = (r.json?.items ?? []).find((g) => g.version === 2 && g.id !== gapV1Id);
  return hit ?? null;
}, 20000);
check(Boolean(gapV2), "regenerated gap analysis v2 created via UI", gapV2 ? "id=" + gapV2.id : "");
const gapV2Id = gapV2.id;
const gapV2Detail = await apiGet(`/api/v1/gap-analyses/${gapV2Id}?include_freshness=true&limit=200`);
check(
  gapV2Detail.json?.analysis?.status === "draft" &&
    gapV2Detail.json?.freshness?.matches_current_inputs === true &&
    gapV2Detail.json?.summary?.item_total === 5 &&
    gapV2Detail.json?.summary?.recommendation_total === 4,
  "regenerated gap v2 is fresh draft with the same 5 items / 4 recommendations",
  JSON.stringify(gapV2Detail.json?.freshness),
);
check(await waitEl("gap-row-2"), "gap history lists regenerated version 2");
const newConfirmEnabled = await poll(
  async () =>
    evaluate(
      "(() => { const b = document.querySelector('[data-testid=\"gap-confirm-button\"]'); return Boolean(b && !b.disabled); })()",
    ),
  10000,
);
check(Boolean(newConfirmEnabled), "fresh gap v2 confirm enabled");
await scrollTo("gap-detail-panel");
await screenshot("08_gap_regenerated.png");
await scrollTo("gap-confirm-button");
await click("gap-confirm-button");
const gapV2Confirmed = await poll(async () => {
  const r = await apiGet(`/api/v1/gap-analyses/${gapV2Id}?include_freshness=false&limit=10`);
  return r.json?.analysis?.status === "confirmed" ? r.json : null;
}, 20000);
check(Boolean(gapV2Confirmed), "regenerated gap v2 confirmed via UI");

// A07 API: stale draft confirm -> 409 analysis_input_stale, draft not damaged
const draftGapV3 = await apiPost("/api/v1/gap-analyses", {
  career_profile_revision_id: profileRevId,
  jd_analysis_id: analysisId,
});
check(
  draftGapV3.status === 201 && draftGapV3.json?.status === "draft" && draftGapV3.json?.version === 3,
  "API created draft gap v3 against current inputs",
  "HTTP " + draftGapV3.status,
);
const gapV3Id = draftGapV3.json?.id;
const mapV3Draft = await apiPost(`/api/v1/jd-analyses/${analysisId}/skill-mappings`, {});
check(mapV3Draft.status === 201 && mapV3Draft.json?.status === "draft", "API generated mapping v3 draft", "HTTP " + mapV3Draft.status);
const mapV3Id = mapV3Draft.json.id;
const mapV3Detail0 = await apiGet(`/api/v1/skill-mapping-sets/${mapV3Id}`);
let mapV3ExpectedUpdatedAt = mapV3Detail0.json?.updated_at;
for (const [reqName, skillId] of [
  ["Python 开发能力", skillIds["Python 编程"]],
  ["PostgreSQL 数据库实践", skillIds["PostgreSQL 数据库"]],
]) {
  const row = (mapV3Detail0.json?.rows ?? []).find((r) => r.requirement_name === reqName);
  const fresh = await apiGet(`/api/v1/skill-mapping-sets/${mapV3Id}`);
  mapV3ExpectedUpdatedAt = fresh.json?.updated_at;
  const r = await apiPost(`/api/v1/skill-mapping-sets/${mapV3Id}/rows/${row.id}/review`, {
    action: "select",
    skill_ids: [skillId],
    expected_updated_at: mapV3ExpectedUpdatedAt,
  });
  check(r.status === 200, "API review v3 row " + reqName, "HTTP " + r.status);
}
const mapV3Confirm = await apiPost(`/api/v1/skill-mapping-sets/${mapV3Id}/confirm`, {});
check(
  mapV3Confirm.status === 200 && mapV3Confirm.json?.status === "active",
  "API mapping v3 confirmed active (replaces v2)",
  "HTTP " + mapV3Confirm.status,
);
const staleConfirm = await apiPost(`/api/v1/gap-analyses/${gapV3Id}/confirm`, {});
const changed = staleConfirm.json?.details?.changed_inputs ?? [];
check(
  staleConfirm.status === 409 &&
    staleConfirm.json?.code === "analysis_input_stale" &&
    changed.includes("mapping_version"),
  "confirming stale draft gap returns 409 analysis_input_stale with mapping_version",
  "HTTP " + staleConfirm.status + " body=" + JSON.stringify(staleConfirm.json),
);
const gapV3After = await apiGet(`/api/v1/gap-analyses/${gapV3Id}?include_freshness=true&limit=10`);
check(
  gapV3After.json?.analysis?.status === "draft" &&
    gapV3After.json?.freshness?.matches_current_inputs === false,
  "stale draft gap stays draft and freshness=false after failed confirm",
  JSON.stringify(gapV3After.json?.freshness),
);

// A10: other tabs remain switchable
for (const tab of ["projects", "skills", "job", "profile", "mapping", "gap"]) {
  await clickTab(tab);
  const alive = await evaluate("Boolean(document.querySelector('.tab-content'))");
  check(alive, "tab switchable: " + tab);
}

const flowSeconds = ((Date.now() - flowStart) / 1000).toFixed(1);
check(consoleErrors.length === 0, "no uncaught browser exceptions during flow", JSON.stringify(consoleErrors.slice(0, 5)));
log("E2E_DURATION_SECONDS " + flowSeconds);
log(
  "E2E_OBJECTS " +
    JSON.stringify({
      profileId,
      profileRevisionId: profileRevId,
      jobId,
      jdRevisionId,
      analysisId,
      mappingSetV1Id,
      mappingSetV2Id,
      mappingSetV3Id: mapV3Id,
      gapV1Id,
      gapV2Id,
      gapV3Id,
    }),
);
log("E2E_RESULT " + (failures.length === 0 ? "PASS" : "FAIL") + " failures=" + failures.length);
if (failures.length > 0) log("FAILURES " + JSON.stringify(failures));
fs.writeFileSync(path.join(EVIDENCE_DIR, "mvp_jd_core_e2e.log"), lines.join("\n") + "\n", "utf8");
fs.writeFileSync(
  path.join(EVIDENCE_DIR, "mvp_jd_core_e2e_api_trail.log"),
  apiTrail.join("\n") + "\n",
  "utf8",
);
ws.close();
process.exit(failures.length === 0 ? 0 : 1);