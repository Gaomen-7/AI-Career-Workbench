# P3.1 实施状态与交接文档 v3.0（工作文件，非验收申明）

- 更新时间：前端构建修复（P0）完成后的交接快照。
- 工作目录：`D:/Project/AI Career Workbench`；API 在 `apps/api`，Web 在 `apps/web`。
- 主仓 HEAD（只读确认）：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；**未获 git 写授权，禁止 commit/stage/add 等写操作**，目前所有改动均为工作树修改 / 未跟踪文件。
- **数据库只允许 `workbench_test`**（PostgreSQL 17 容器 `acw-db`，127.0.0.1:5432）；禁止开发库 `workbench`；不读 `.env`。
- 任务依据：`D:/Download/P3_1_CODING_D05_137_EXECUTION_TASKBOOK_v1.0.md`；实施 WP0–WP5（M1/M2/M3 + D04 Web），执行 D05 137 项及上游矩阵/P1/P2 回归/前后端质量门。
- 冻结基线不可覆盖：Registry v1.18、`docs/p3/P3_0_DESIGN_FREEZE_MANIFEST_FINAL_v1.0.md`、PO/AO/GOV06/07 文件、D01/D02/D03/D04 设计文档正文。
- **诚实性约束**：不得删除/弱化断言或伪造结果；当前绝非 137/137 PASS，须按真实结果登记。

## 1. 已完成（WP0–WP3，后端实现 + 单测/集成测）

### WP0 ORM / 迁移 / schema
- ORM 11 表：`app/domain/profile/{enums,entities}.py`（9）、`app/domain/skills/{enums,entities}.py`（2，21 元组 `RULE_TUPLES`/`MAP_RULE_TUPLES_SQL`）、`app/domain/gap/{enums,entities}.py`（3）。
- 迁移 `0007_p3_career_profile.py`、`0008_p3_skill_mapping.py`、`0009_p3_gap_analysis.py`；`migrations/env.py` 仅追加 3 行导入。
- 实测：`tests/test_p3_migrations.py` 10 passed；P2 迁移测试适配后 110 passed；0006→0007→0008→0009 升级/降级链与 `compare_metadata` 零差异通过。
- 关键实测事实：`ck_gap_analysis_items_required_levels` 在 PG 中被规范化为 `>=1/<=4` 形式（源码常量保留 `BETWEEN 1 AND 4`）；M2 21 元组 CHECK 名 `ck_jd_req_skill_map_rule_tuple`；`careers` 无 owner 单 active 部分唯一索引，部分唯一索引共 10 个；`jobs` 最小插入列 id/status/created_at/updated_at；`db_url.replace('/workbench_test','/postgres')` 用于 admin 连接守卫。

### WP1 M1
- `app/core/config.py` 加 `p3_owner_id`；`app/core/canonical.py`（严格 JSON 树/指纹）；`app/core/errors.py` details 可选；`app/main.py` 注册 P3 routers。
- `app/domain/profile/{date_rules,fingerprints,evidence_rules,schemas,validators}.py`；`app/services/rule_assessment_service.py`（`m1-assessments-1.0`）；`app/repositories/career_profiles.py`；`app/services/{p3_idempotency,career_profiles}.py`；`app/api/career_profiles.py`。
- 实测：`tests/test_p3_m1_pure.py` 64 passed；`tests/test_p3_profiles_api.py` 12 passed。
- 真实行为：revision 创建时按 self_assessed 自动生成 `rule_based` 评价；M3 等级来源优先级 manual_review > rule_based > self_declared > self_assessed。

### WP2 M2
- `app/domain/skills/{normalization,rules,fingerprints,schemas}.py`、21 条 seed 技能；`app/repositories/{skill_catalog,skill_mappings}.py`；`app/services/{skill_catalog,skill_mappings}.py`；`app/api/{skills,skill_mappings}.py`。
- 实测：`tests/test_p3_skills_api.py` 11 passed（seed 导入/冲突、M2-01..10、完整性异常、并发同 key/不同 key）。M2-09 review 返回 `{rows,summary}`；M2-02~05 返回最小 `SkillMutationSummary`。

### WP3 M3
- `app/domain/gap/{rules,snapshot,schemas}.py`（`m3-rules-1.0`、`m3-input.v1`、`m3.input_snapshot.v1`、严格 `validate_snapshot_schema`）；`app/repositories/gap_analyses.py`（`p2_reference_rows_for_revision` 单条 SQL outerjoin 三表）；`app/services/gap_analyses.py`（~1600 行）；`app/api/gap_analyses.py`（M3-01..07）。
- 实测：`tests/test_p3_gap_pure.py` 7 passed；`tests/test_p3_gap_api.py` 7 passed；`mypy app` 96 files 0 errors；ruff format/check 新 M3 文件通过。

## 2. 本轮完成（WP5 / D04 Web，P0 构建修复）

本轮未运行后端测试（无后端改动）；以下均为前端工作树改动，未提交。

### 2.1 中断点修复（上一版遗留 P0）
1. **P3 页面已补齐**：`apps/web/src/components/{ProfileTab,SkillsTab,MappingTab,GapTab}.tsx` 新建，使用 `p3Api`（M1 画像/修订/确认；M2 技能目录 CRUD/废弃/恢复、映射生成/列表/review(approve|reject|select)/确认；M3 差距分析生成/列表/详情/items/recs/freshness/snapshot/确认），全部可见文案经 `t()`/`enumLabel()`，时间经 `formatInstant`，错误经 `formatApiError`。
2. **5 个旧组件完成 i18n 迁移**：`SnapshotsTab`、`EvidenceTab`、`AuditsTab`、`ContributionsTab`、`DossierTab` 全部移除 `errorMessage`/`formatTime`/`*_LABELS`/`ui.formatBytes` 依赖与硬编码中文；枚举改用 `enumLabel`（snapshotStatus/integrityStatus/auditStatus/evidenceSourceType/evidenceType/verificationStatus/auditLinkRole/aiAssistanceLevel/proficiencyLevel/availabilityStatus/contentInspectionStatus 等），时间改用 `formatInstant`，字节改用 `formatBytes`。
3. **目录补齐**：`zh-CN.json` 增加 snapshots/evidence/audits/contributions/dossier 全套文案、`profile.*`（画像）、`gap.*`（差距）以及 `profile.skills.*` / `profile.mapping.*` 嵌套命名空间（因 `TOP_LEVEL_NAMESPACES` 白名单无 skills/mapping 顶层键）；新增枚举组 `repositoryLayoutStatus`、`repositoryAvailabilityStatus`、`proficiencyLevel`、`verificationMarker`、`skillCategory`；新增错误模板 `errors.timeout`/`errors.unexpected`；移除各命名空间空串 `placeholder`。
4. **`i18n/index.ts` 修正**：`t()` 签名改为基于 `ParamsOf<MessageValue<K>> extends never ? [] : [params: ParamsFor<K>]`，无占位符键不再要求第二参、有占位符键缺参/多参编译报错；`render` 开发环境下对缺失/多余参数 `console.error`；`formatApiError` 增加 `http_<三位>`（100–599）→ `errors.httpStatus`，非 ApiError 区分 timeout/network/unexpected，**不再把 request_id 拼进主错误文案**。
5. **`i18n/types.ts` 与类型字面量**：TypeScript 对 JSON import 的字符串值是宽化 `string`，无法从 `typeof zhCN` 推出占位符集合；新增脚本 `apps/web/scripts/gen-i18n-types.mjs`（`npm run gen:i18n --workspace apps/web`）由 `zh-CN.json` 生成字面量类型文件 `src/i18n/messages/zh-CN.types.ts`，`types.ts` 从该生成文件取 `Catalog`。**改动 zh-CN.json 后必须重新运行 gen:i18n**，否则类型与目录漂移。
6. **`lib/api.ts` 修正**：`p3Api.listSkills` 过滤参数名由 `query` 改为后端实际的 `q`。

### 2.2 本轮实际运行的命令与结果
- `npm run typecheck:web`：0 error（TS strict；含 P3 全部新页面与 `t()` 占位符类型检查）。
- `npm run lint:web`（eslint，Next 规则含 react-hooks/set-state-in-effect）：0 error 0 warning（新页面 useEffect 采用既有 `setTimeout(0)` 约定）。
- `npm run build:web`（Next.js 16.5.1 Turbopack）：Compiled successfully，TypeScript 检查通过，静态路由 `/` 与 `/_not-found` 生成成功。
- 未运行：E2E、Playwright、后端 pytest/mypy（本轮无后端改动）、`check:i18n`（脚本尚未创建）。

### 2.3 风险与未决
- `profile.skills.*` / `profile.mapping.*` 为满足 D04 §6.1 顶层白名单（无 `skills`/`mapping`）而嵌套在 `profile` 下；如评审认为应为独立顶层命名空间，需按 U-I18N-04 走设计变更评审后再改白名单与目录。
- `zh-CN.types.ts` 为生成文件，新增/修改目录后忘记重新生成会造成 `t()` 参数类型与目录不一致；建议在 `check:i18n` 实现时加入"生成文件与目录一致"检查或在 CI 预步骤运行 gen:i18n。
- P3 页面的 4 个组件为**最小可用功能实现**，未与后端真实启动做端到端联调（需 PostgreSQL `workbench_test` + 已确认的 JD 分析/画像数据种子），交互细节/样式未按设计稿逐项验收。
- `GapTab` 列表与详情直接展示服务端返回的 summary/freshness/snapshot 原始 JSON（折叠在技术信息区），未做逐字段中文标签化；若 D04/D05 要求逐字段展示，需按 D03 §9 响应结构细化。
- 旧组件中部分字段名/术语（如 created_by、source_reference）保留技术原样展示，未完全按 D04 §10.2 "中文（代码）" 形式改写，可能触发后续 `check:i18n` 的 AST 规则（该检查器尚未实现，未验证）。

## 3. 待做（按优先级）

- **P1 D04 检查器与测试**：`apps/web/scripts/check-i18n.mjs`（TypeScript Compiler API Program+TypeChecker，扫描 src 排除 src/i18n/**，规则 AST-TEXT-1/2/3、AST-JSX-1/2/3、AST-KEY-1/2、AST-CALL-1、AST-STR-1、AST-IMP-1、AST-CAT-1..5；`--json`；退出码 0/1/2）+ `scripts/check-i18n.fixtures/` 正反夹具；`apps/web/package.json` 加 `"check:i18n": "node scripts/check-i18n.mjs"`；Node `node --test` 测 formatters/enum fallback/formatApiError/bytes/date/checker fixtures（不新增依赖、不改锁文件）。创建后必须对现有组件跑一遍并修完所有违规（预期旧组件中仍有可被 AST-JSX-1/TEXT 命中的细节，如未包装的技术字符串/术语格式）。
- **P2 前端质量门**：`npm run check:i18n`，E2E 核心流程与 P1/P2 页面回归；如有 Playwright/浏览器环境需实测 P3 四页与后端联调。
- **P3 WP4 / G07 横切与回归**：后端全量 pytest + P1/P2 基线回归（此前基线 536 passed, 1 warning, ~88s）+ P2-UPLOAD-C1～C4；G04 隐私静态核对；G02-P07 规范化调用点；G01 owner 语义；G03 提交失败/锁顺序；G05 来源权限唯一性；G07 静态/演练；未实现/无法证明的子场景登记 BLOCKED 而非 PASS。
- **P4 收尾**：更新 `docs/p3/P3_1_D05_137_TEST_LEDGER_v1.0.md` 137 行逐 ID 真实结果；独立跟踪 D01/D02/D03 94 项、D04 矩阵、P1/P2 回归；删除 `docs/p3/.p3_1_d05_rows.json`；最终质量门记录实际命令/结果/测试数；不做 git 写操作、不覆盖冻结文档。

## 4. 常用命令与参考位置

- 后端 lint/类型：`cd apps/api && ./.venv/Scripts/python.exe -m ruff check app migrations tests`、`... -m mypy app`（ruff 100 字符，用 `ruff format`）。
- 后端测试：`./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`（`.venv` 为 Python 3.13；勿把 `pytest-of-admin` 临时目录纳入 lint）。
- `TestClient(create_app(settings=Settings(_env_file=None, p3_owner_id=owner), engine=engine))`；`_client(engine, owner)`/`_key()` 来自 `tests.test_p3_profiles_api`；迁移 helper 来自 `tests.test_migration_0002`。
- Web 根脚本：`npm run dev:web/build:web/lint:web/typecheck:web`；`cd apps/web && npm run gen:i18n`（目录改动后重新生成字面量类型）。`apps/web/AGENTS.md` 要求改 Web 前查 `node_modules/next/dist/docs/`。
- D05：M3 顺序 §6.5.4/§6.5.5（行 538–561）、错误码 §7.3–7.4（681–791）、枚举 §7.6（800–831）、日期 §9（942–1027）、G07 §10（1028–1167）、P2 上传 §11.1.1、测试 ID §12。
- D03：snapshot §4.4、fingerprint §5、规则 §6、状态/确认 §8、API §9。D04：目录 §6、类型 §7、formatter §8、错误/敏感 §9、术语 §10、AST 检查器 §12、验收 §14、测试 §16。
- 相关 Mnemon 项目文档（历史设计，不是实施结果）：`628fdbfe-730a-4b6b-8c3b-443746f56b85`（D05 API 契约 v1.0 摘要）、`582ad80e-a4a4-478d-8542-364cd9399b77`（D05 R1.4 I-01 整改）、`0d72fa51-9075-4792-a8b0-435e055b6aae`（D03 Gap 设计）、`d4f3cc4c-099e-4c93-a7f4-beb6a1cd4263`（P2 门禁 C1～C4 来源）。

## 5. 交付口径

当前可核实完成范围：WP0–WP3 后端实现与其单元/集成测试（约 111 项新测试通过，另有 P2 迁移 110 passed）、`mypy app` 96 files 0 errors；WP5/D04 Web 已完成 P0 构建修复（4 个 P3 页面、5 个旧组件迁移、目录与枚举补齐、`t()` 类型安全与错误处理修正），本轮实测 `typecheck:web` 0 error、`lint:web` 0 error、`build:web` 成功。**D04 检查器（check-i18n）、其夹具与 node 测试、E2E、WP4 全量回归、G07 静态/演练、137 项台账终态与上游矩阵均未完成**。最终答复须如实报告已完成范围、实际测试结果、剩余未通过/未执行项、阻塞与证据；未 137/137 通过绝不声称全量 PASS。
