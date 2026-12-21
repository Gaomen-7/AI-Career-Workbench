# MVP-JD-CORE 基线 v1.0（2026-12-21）

任务书版本：`P3_MVP_JD_CORE_EXECUTION_TASKBOOK_v1.0.md`。起点：`main`，v1.5 工作树收口后 HEAD `3b18c9dd8f8211ea60c62f8ef6b4f6d435f53d3f`（`chore(p3): checkpoint verified v1.5 changes`；此前 `fc9658be5…` 的 9 个本地提交未推送）。

## 执行环境

- Windows 本机（PowerShell 7.6）；Python 3.13 venv `apps/api/.venv`；Node ≥ 22 workspaces；Docker 容器 `acw-db`（PostgreSQL 17，127.0.0.1:5432，开发库 + `workbench_test`）。
- API 启动：`cd apps/api; .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000`；Web 启动：仓库根 `npm run dev:web`（127.0.0.1:3000）。
- 测试：`cd apps/api; .\.venv\Scripts\python.exe -m pytest …`；Web 质量门：`npm run lint:web`、`npm run typecheck:web`、`npm run check:i18n --workspace apps/web`、`npm run build:web`。
- 运行数据：开发库 `workbench` 已有历史合成测试数据；本轮浏览器验收使用**新合成业务对象**（新岗位、新画像、新 JD 分析），不复用旧记录。

## 现有路由盘点（OpenAPI 实测 39 条）

- P0：`/health`、`/health/db`
- P2：`/projects*`、`/repositories*`、`/snapshots*`、`/evidence*`、`/audits*`、`/contributions*`、`/dossier`
- P3/M1：`/career-profiles*`、`/career-profile-revisions*`
- P3/M2：`/skills*`、`/jd-analyses/{id}/skill-mappings`、`/skill-mapping-sets*`
- P3/M3：`/gap-analyses*`
- **缺失**：任何 Job / JobRevision / JdAnalysis 路由（`domain/jd` 与 `repositories/{jobs,revisions,analyses}.py` 仅在测试与仓储层使用）。

## 复用 / 修复 / 新增矩阵

| 任务 | 复用 | 修复/补齐 | 新增 |
|---|---|---|---|
| 01 基线 | `domain/jd`、仓储层、D05 证据 | 收口 v1.5 未提交变更、归档 MVP 文档 | `docs/mvp/`、`ADR-MVP-001`、`ADR-MVP-002` |
| 02 Profile | M1-01..08 API、`ProfileTab` 基础表单 | `ProfileTab` 从"仅 JSON 文本框"改为可视化技能/证据/自述编辑，保留 JSON 高级区；已有修订回填不清空未编辑子行 | `SkillDeclarationEditor`（或同等组件） |
| 03 JD 核心 | `domain/jd/{schemas,validators,enums}`、`repositories/{jobs,revisions,analyses,idempotency}.py`、`p3_idempotency`、`run_in_transaction` | 无既有 JD 路由可修 → 新增最小纵切片 | `api/jobs.py`、`api/jd_analyses.py`、`services/jobs.py`、`domain/jd/http_schemas.py`、前端 `JobTab.tsx`、`lib/api.ts` 的 `jdApi`、i18n 文案 |
| 04 Mapping | M2-06..10 API、`MappingTab` 版本/行操作 | `MappingTab` 由 UUID 输入改为当前 confirmed 分析驱动 + 下拉选技能/候选一键采用，显示候选与阻断原因 | 映射 API 客户端类型、i18n |
| 05 Gap | M3-01..07 API、`rules.py` 五类结论/两轴证据/建议 | `GapTab` 由 UUID 输入改为当前 confirmed 画像修订 + confirmed JD 分析；展示结论分组、两轴证据、建议与 freshness/阻断恢复路径 | Gap 展示组件、i18n |
| 06 集成 | 全部测试与质量门 | 修复本轮引入的回归 | 浏览器 E2E 脚本/证据、执行回执 |

## 冻结契约要点（实现以实际 DTO 为准）

- Profile：`POST /career-profiles`、`POST /career-profiles/{id}/revisions`（`RevisionCreate`：`profile_skills[].{skill_id,self_assessed_theory_level,self_assessed_practice_level,declaration_note,manual_review?,evidence[]}`；`evidence[].{evidence_kind,support_role,education_record_ref?,work_experience_record_ref?,engineering_evidence_id?,project_contribution_id?,source_reference?,note?}`）、`POST /career-profile-revisions/{id}/confirm`。`skill_assessments` 由服务端派生，不接受客户端输入。
- Mapping：`POST /jd-analyses/{analysis_id}/skill-mappings` 仅接受 confirmed 分析；`POST /skill-mapping-sets/{set_id}/rows/{row_id}/review`（`action: approve|reject|select`，`select` 需 `skill_ids` 且 → mapped/manual_selection/approved）；`POST /skill-mapping-sets/{set_id}/confirm`（存在 `needs_review` 则 422 `mapping_review_incomplete`；目录变化 409 `catalog_snapshot_stale`）。
- Gap：`POST /gap-analyses`（`career_profile_revision_id` + `jd_analysis_id`；服务端选取该分析的唯一 active mapping set）；`GET /gap-analyses/{id}?include_freshness=true` → `{analysis, summary, items, recommendations, freshness?}`；`GET /gap-analyses/{id}/snapshot` → `input_snapshot_json`；`POST /gap-analyses/{id}/confirm`。
- 幂等：写端点均需 `Idempotency-Key`（≤128）；`p3_idempotency.request_hash(method, operation, path_params, body)` 为统一指纹。
- 业务规则与 provider 隔离：本轮全部确定性规则 + 人工录入/审核，无需模型 API key。

## 风险与已知限制

- 远端 `origin/main` 仍在 `4bf83a8…`；本轮最终必须 push 并核实 `git ls-remote`。如网络不可达，将如实标记 push 失败并保留所有本地提交。
- 开发库包含历史合成数据（非真实个人数据）；不依赖旧记录进行验收。
- P1_DESIGN 的 LLM/Run 分析链路仍未实现；本轮 `origin=manual` 分析只表示用户录入的结构化要求。