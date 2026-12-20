# P3.0-D02（含 D02-A）— D02-R1.1 定向修订交付回执

- 回执：P3.0-D02 R1.1 Review Submission（DRAFT FOR ARCHITECT D02-R1.1 REVIEW）
- 日期：2026-12-18
- 触发：架构师 2026-12-18 D02 首轮复审裁决 **FAIL**，要求 D02-R1.1 定向修订（关闭 D02-R1～R10 及两项契约冻结）
- 执行角色：Coding Agent
- 当前状态：D02-A R1.1 REQUIRED / D02 R1.1 REQUIRED；**不自行宣布 D02 PASS**，不启动 D03/D05/P3.1
- 仓库基线：`D:\Project\AI Career Workbench`，分支 `main`，HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；tracked 改动 0、staged 改动 0；本轮新增未跟踪文件

## 1. 交付文件与文件变更清单

| 文件 | 操作 | 字节数 | SHA256 | 说明 |
|---|---|---|---|---|
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.1.md` | 新增（本轮交付） | 118623 | `B094FD3EA0E2A14966EAF511F859732364CADD41D766138A144A9A3CD6EDD996` | D02（含 D02-A）R1.1 完整修订设计文档（923 行） |
| `docs/p3/P3_0_D02_R11_REVIEW_SUBMISSION.md` | 新增（本轮交付） | — | — | 本交付回执 |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md` | **历史保留，未覆盖** | 77442 | `BD3E449A54F6374AF5A08EA72D9F4694330181B401BF18B400AA14DC4467332C` | R1 首轮设计（历史） |
| `docs/p3/P3_0_D02_REVIEW_SUBMISSION.md` | **历史保留，未覆盖** | 8388 | `52E4E9FE8A550BB4A64AA4DEFC6F2A881190F585DD196C5A509818250A81262E` | R1 首轮回执（历史） |

**未修改**：R1 与 R1.1 以外的 D01-R2.3 / D04-R2.3 / Task Registry v1.3 / ADR Index v1.3 / `docs/adr/` / `docs/p1/` / `docs/p2/` / P1、P2 代码与冻结契约 / Migration 0001–0006 / 前端源码/依赖/锁文件 / `docs/dev-log/` / `.scratch/` / 根目录历史 patch/zip。

## 2. R1.1 整改清单关闭矩阵

| 编号 | 级别 | 架构师整改要求 | R1.1 落点与处理 | 状态 |
|---|---|---|---|---|
| D02-R1 | P1 | Seed 导入全目录冲突检查及 `skill_key` 对称冲突 | §2.3：同一事务同一 advisory lock 内构建“导入后完整目录镜像”复检，任何冲突整批回滚、无部分提交；§2.5 冻结全局 token 命名空间（`skill_key`+规范化 name+规范化 aliases 同一集合，跨所有 origin/status，双向对称）；§2.6 新增对称冲突与种子导入冲突行；T-D02-A-N4b/B3 | 已整改 |
| D02-R2 | P1 | 明确用户自建写入即 active 的审核政策 | §0.1 第 1 条、§2.4.2、§2.4.3、§2.7 第 2 条冻结唯一政策：创建时同步校验、成功立即 active；不提供创建前审核/先审后上架；事后质量审查不通过 only deprecate；无第二套流程暗示 | 已整改 |
| D02-R3 | P1 | 让 unmapped Requirement 可以实际执行人工 select | §3.4.2 状态机与规则、§4.4、§6.1 review API：`unmapped + not_required` 行允许 `action='select'`（等价 `manual_map`）转 `mapped/high/manual_selection/approved`，支持多选并重算指纹；不自动改 R5 为 needs_review；T-D02-P10/N14 | 已整改 |
| D02-R4 | P1 | 明确 mapped/rejected 的 M3 未解决状态及统计 | §4.4 冻结每 Requirement 唯一 `resolution_status`（`matched` / `rejected_only` / `ambiguous` / `unmapped`，优先级互斥）；`mapped/medium/rejected` 归 `rejected_only` 计入未解决并保留历史；summary 与 M3 计数恒等式 `matched_count + unresolved_count = requirement_count`；§5.4 M3 快照必须含 `requirements_resolution[]`、`rejected_candidates[]`；T-D02-N6/I3/I4 | 已整改 |
| D02-R5 | P1 | 确认时验证目录快照没有过期 | §5.5 confirm 在 advisory lock 内重算当前 active 目录快照哈希，不一致 `409 catalog_snapshot_stale`（不切换 active）；§5.3/§5.5 明确 generate/confirm 以同一 advisory 锁串行保证一致读取，不依赖 READ COMMITTED 跨语句快照；§5.4 M3 新分析目录新鲜度检查 `409 mapping_catalog_stale`；§6.4 错误码；T-D02-N15/B6/I1 | 已整改 |
| D02-R6 | P1 | 统一 generate/review/confirm 锁顺序 | §6.3 全局锁顺序：幂等预查询 → 目录 advisory lock → 锁内复核幂等 → `jd_analyses` 行锁 → `jd_skill_mapping_sets` 行锁（按 version）→ mapping rows 行锁 → 校验 → 原子写入/提交；confirm 锁内复核 draft 状态并同事务切换旧 active→superseded；§3.4.1 说明生成×确认合法串行结果；T-D02-B3/B6 并发测试 | 已整改 |
| D02-R7 | P1 | 完整继承幂等查询、重放、冲突及原子提交 | §2.6 目录幂等流程与 §6.2 统一幂等语义：覆盖目录 create/patch/deprecate/restore 与映射 generate/review/confirm；预查询→锁内复核→同 key 同 hash 原响应重放（含 201）→不同 hash `409 idempotency_conflict`→业务与幂等记录同事务提交、失败回滚不记录；T-D02-A-P5/N9、T-D02-P11、N11 | 已整改 |
| D02-R8 | P1 | 统一 `content_fingerprint` 与 T-D02-P8 预期 | §5.3 保留 `version` 于 content_fingerprint 输入；§4.5/T-D02-P8 修正为 snapshot/input 指纹与逻辑行相同、version 不同、content_fingerprint 必不同；行排序键冻结 `(requirement_id, skill_id)`，行 UUID 不入哈希 | 已整改 |
| D02-R9 | P1 | 补足历史技能目录快照的可恢复机制 | 不新增第三表；在 M2 新表 `jd_skill_mapping_sets` 新增 `catalog_snapshot_json JSONB NOT NULL`（§3.2），§5.3 冻结 `m2.catalog_snapshot.v1` 完整快照内容（id/skill_key/name/aliases 原文与规范化值/category/origin/taxonomy_version/status）与 hash 算法；确认后不可变；§5.4 M3 输入指纹与输入快照固定该快照 hash/不可变引用，历史分析只读快照不查当前 `skill_catalog`；T-D02-I5 | 已整改 |
| D02-R10 | P2 | 明确 description 是否影响映射版本 | §5.1 冻结决策：`description` 不参与 M2 匹配/M3 语义/快照哈希/版本触发；仅改 description 不要求新映射版本、不使 draft 过期；若未来 M3 消费 description 须设计变更；T-D02-N15/I5 | 已整改 |
| 契约完善 | — | 冻结 `match_basis_json` 逐规则 JSON Schema 与数据库 CHECK 组合限制 | 新增 §3.5：`candidates_json` 元素 `m2.candidate.v1` 与 R1/R2/R3/R4/R5/MANUAL 固定键 Schema、禁额外字段；§3.3 新增 `ck_jd_req_skill_map_rule_tuple` 冻结 21 个允许元组并保留辅助 CHECK；T-D02-B7 | 已整改 |

## 3. 兼容性与边界核对

- **D01 九表不变**：未改 `skill_catalog` 及 D01 任何表字段/状态/约束；不新增 `owner_id`/`created_by`；目录 `status` 仍仅 `active`/`deprecated`，不引入 `pending_review` 目录持久化状态；未覆盖 seed；未 active 不可被 M2 候选/M3 消费/可选列表返回。
- **P1 冻结契约不变**：不重建 `jobs`/`job_revisions`/`jd_analyses`/`requirements`/`requirement_evidence`/`idempotency_records`；复用 P1 幂等表；仅只读引用 P1 实体；未修改 P1/P2 代码、迁移 0001–0006；未创建 ORM/Migration 0007/HTTP API/前端代码。
- **ADR**：引用 ADR-P3-001/003/005/006/010 原则；未修改或新建任何 ADR 文件；若架构师需要固化新决策由架构师决定。
- **R1.1 变更仅限 M2 新表**：仅新增 `jd_skill_mapping_sets.catalog_snapshot_json` 一列（M2 自有新表），仍为两张 M2 表，无第三表。
- **无 LLM/能力等级**：无 LLM、嵌入、语义相似度、数值置信度分数或用户能力自动评定；映射严格 R1–R5 + 人工审核。
- **Git/DB 边界**：仅新增两个 R1.1 docs 文件；未执行 Git Add/Commit/Push；未连接/修改数据库；R1 两份历史文件字节与 SHA256 保持原值。

## 4. 测试与验证声明（如实）

| 项目 | 本轮执行情况 |
|---|---|
| 文档编写与逐项对照 R1–R10、Schema/CHECK/状态机/API/指纹一致性检查 | 是 |
| 只读 Git 状态采集、文件大小/SHA256 采集、R1 历史文件哈希核验 | 是 |
| 代码编译/静态检查/自动化测试 | **否**（本轮仅设计文档，无代码改动） |
| 数据库/迁移/ORM/运行时 API 验证 | **否**（未连接数据库，未创建 Migration 0007） |
| §9 全部测试（含新增 R1.1 用例） | **未执行**；均为待实施设计规格，不声称通过（回执原声明继续有效） |

## 5. 待架构师复审确认

- 请复审 D02-R1.1 文档对 R1～R10 与两项契约完善的关闭情况。
- 请确认新表列 `jd_skill_mapping_sets.catalog_snapshot_json`、错误码 `catalog_snapshot_stale` 及 M3 契约（`mapping_catalog_stale`/`mapping_not_ready` 由 D03/D05 落地）是否可接受。
- 仍等待架构师 R1.1 复审裁决；不自行宣布 PASS，不启动后续任务。

> 本回执与 R1.1 设计文档等待架构师 D02-R1.1 复审；完成后停止。不构成 D03/D05/P3.1 或 P3.0 Design Freeze 的授权。