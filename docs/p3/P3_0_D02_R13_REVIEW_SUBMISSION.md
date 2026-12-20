# P3.0-D02（含 D02-A）— D02-R1.3 定向修订交付回执

- 回执：P3.0-D02 R1.3 Review Submission（DRAFT FOR ARCHITECT D02-R1.3 REVIEW）
- 日期：2026-12-18
- 触发：架构师 2026-12-18 D02-R1.2 复审裁决 **FAIL**，要求 D02-R1.3 定向修订（关闭 D02-R17～R20）；D02-A 本轮已 **PASS**，不重开
- 执行角色：Coding Agent
- 当前状态：D02-A PASS（保留）；D02 R1.3 REQUIRED；**不自行宣布 D02 PASS**，不启动 D03/D05/P3.1
- 仓库基线：`D:\Project\AI Career Workbench`，分支 `main`，HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；tracked 改动 0、staged 改动 0；`docs/p3/` 为未跟踪新增目录（本轮新增未跟踪文件）

## 1. 交付文件与文件变更清单

| 文件 | 操作 | 字节数 | SHA256 | 说明 |
|---|---|---|---|---|
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.3.md` | 新增（本轮交付） | 146034 | `0353E22BB97A4E98FFC86AE6D221C61A0F1ACD74AE7E5318137406753095F872` | D02（含 D02-A）R1.3 定向修订设计文档（963 行） |
| `docs/p3/P3_0_D02_R13_REVIEW_SUBMISSION.md` | 新增（本轮交付） | — | — | 本交付回执 |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md` | **历史保留，未覆盖** | 77442 | `BD3E449A54F6374AF5A08EA72D9F4694330181B401BF18B400AA14DC4467332C` | R1 首轮设计（历史） |
| `docs/p3/P3_0_D02_REVIEW_SUBMISSION.md` | **历史保留，未覆盖** | 8388 | `52E4E9FE8A550BB4A64AA4DEFC6F2A881190F585DD196C5A509818250A81262E` | R1 首轮回执（历史） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.1.md` | **历史保留，未覆盖** | 118623 | `B094FD3EA0E2A14966EAF511F859732364CADD41D766138A144A9A3CD6EDD996` | R1.1 设计（历史） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.2.md` | **历史保留，未覆盖** | 128763 | `756EEEC60ECE90049B23F2B2BDE397C4B79BAF38FBA8616EEE666C6FE95D20E7` | R1.2 设计（历史） |
| `docs/p3/P3_0_D02_R12_REVIEW_SUBMISSION.md` | **历史保留，未覆盖** | 7706 | `CDCC75167755AC6500D46F85DAE65978FC9C8F1EF5BD8120CB2BA61F616A51FB` | R1.2 回执（历史） |

**未修改**：D01-R2.3 / D04-R2.3 / Task Registry v1.3 / ADR Index v1.3 / `docs/adr/` / `docs/p1/` / `docs/p2/` / P1、P2 代码与冻结契约 / Migration 0001–0006 / 前端源码/依赖/锁文件 / `docs/dev-log/` / 根目录历史 patch/zip。

## 2. R1.3 整改清单关闭矩阵

| 编号 | 级别 | 架构师整改要求 | R1.3 落点与处理 | 状态 |
|---|---|---|---|---|
| D02-R17 | P1 | 完整性异常不得通过人工 select 绕过，增加 confirm 门控 | §3.4.2 与 §6.1 审核校验：`match_basis_json.integrity_anomaly=true`（R2/R3 multiple）行属于目录完整性异常、不属于普通人工审核；含任一异常行的 draft 上任何 `approve`/`reject`/`select` 一律 `409 catalog_integrity_anomaly`，不改变行状态/审核字段/指纹、不写幂等成功记录。§5.5 与 §6.1 确认校验在 `needs_review` 与快照校验之前扫描异常谓词（`integrity_anomaly===true` 或 `rule_id∈{R2,R3} AND result="multiple"`），命中即 `409 catalog_integrity_anomaly`，即使人工 select/篡改已清除 `needs_review` 也不能绕过；不切换 active、不 supersede 旧 active。唯一路径：修复目录 token 冲突后重新 generate（旧异常 draft 被新 draft supersede，永不 confirm）。§6.4 新增错误码 `409 catalog_integrity_anomaly`；更新 T-D02-N2/N3 并新增 T-D02-N16 绕过防护测试 | 已整改 |
| D02-R18 | P1 | ambiguous/rejected 必须将完整候选快照纳入 M3 | §4.4 冻结 `rejected_candidates[]` 为行级完整逻辑记录：`requirement_id`、`resolution_status`、`mapping_status`、`skill_id`/`skill_key`/`name`（ambiguous 行均为 null）、`match_method`、`confidence`、`review_status='rejected'`、`taxonomy_version`、`mapping_rule_version`、完整 `candidates_json`、完整 `match_basis_json`、`reviewed_at`、`review_note`。`mapped/rejected` 保留被驳回具体 Skill；`ambiguous/rejected` 必须保留 `candidates_json` 中全部原始候选技能的 `m2.candidate.v1` 快照，不得仅保留 `skill_id=NULL`。§5.4 要求 M3 输入与历史快照完整保存，不得删减为摘要。更新 T-D02-I6，新增 T-D02-I7（有效映射 + ambiguous/rejected 多候选） | 已整改 |
| D02-R19 | P2 | 统一 candidates_json 两处 Schema | §3.3 字段说明与 §3.5 `m2.candidate.v1` 统一为六字段 `{skill_id, skill_key, name, matched_field, matched_value, matched_values}` 全部必填、按 `(skill_key, id)` 排序；name/alias 命中时 `matched_values=[matched_value]` 单元素数组；technology 命中时 `matched_values` 为全部去重升序规范化技术标签数组，`matched_value` 固定取字典序最小者作展示代表值；ORM/Pydantic/DB 校验同一元素模型。更新 T-D02-P5/B7 | 已整改 |
| D02-R20 | P2 | 冻结 Seed 包中缺失条目的生命周期语义 | §2.3 与 §2.6 冻结：Seed v2 `skills` 数组缺少旧 `seed` 的 `skill_key` 仅为该次导入不更新该条目——不删除、不自动 deprecated、不自动恢复；既有条目保持当前 `status`/字段/`updated_at` 不变；重新列出的 deprecated seed 也不自动恢复 active；Seed 导入绝不静默改变任何旧目录条目的生命周期；状态变化只能由显式受控 `SeedCatalogService` `deprecate`/`restore` 操作触发（锁内全目录复检 + 原子提交）；不新增数据库字段。新增 T-D02-A-B4 | 已整改 |

## 3. R1.2 / D02-A 既有结论保持

- **D02-A — PASS**：R11 Seed 版本化幂等（`operation='skills.seed_import'`、`idempotency_key='seed:{seed_version}'`、`request_hash=seed_package_hash`）保持不变；全局 token 命名空间、用户自建创建即 active、Seed 整批原子回滚均未重开。
- **D02 R1.2 已 PASS 项全部保留**：R13 唯一 9 步锁顺序（仅 §6.3 引用规范）、R15 行 UUID 不进入内容指纹、R16 21 个具体 CHECK 元组；R12 防御性异常分支保留，并由 R17 增加确认门控与审核禁止。
- **总体模型不变**：D01 九表、P1 领域实体、两张 M2 表（`jd_skill_mapping_sets` + `jd_requirement_skill_mappings`）、`catalog_snapshot_json`、R1–R5 优先级、R4 多技术标签候选、unmapped 人工 select、Requirement 四态聚合、无 LLM/Embedding 边界均保留；不新增第三张表。

## 4. 兼容性与边界核对

- **D01**：九表不变；`skill_catalog` 不改表/字段/状态/约束，无归属字段，不引入目录 `pending_review`。
- **P1/P2**：未修改 P1/P2 代码、冻结契约或迁移 0001–0006；仅只读引用 P1 领域实体并复用 `idempotency_records`；未创建 ORM、Migration 0007、HTTP API 或前端代码。
- **M3 契约**：R18 只需 M3 消费 active 映射版本已有字段（行逻辑字段已全部持久化），不改 D01 表结构；新增 `409 catalog_integrity_anomaly` 为 M2 错误码，待 D05 错误码总表与 D04 文案登记（本轮不改 D04）。
- **Git/DB 边界**：仅新增 R1.3 文档与本回执；未执行 Git Add/Commit/Push；未连接或修改数据库；R1、R1.1、R1.2 历史文档与回执均未覆盖。

## 5. 测试与验证声明（如实）

| 项目 | 本轮执行情况 |
|---|---|
| 文档编写、R17～R20 逐项对照与静态一致性检查（异常门控/审核状态机/确认顺序/M3 字段/Schema/Seed 生命周期） | 是 |
| 只读 Git 状态采集、文件大小/SHA256 采集、历史文件哈希核验 | 是 |
| TypeScript/Python 代码编译或静态检查 | **否**（本轮仅设计文档，无代码改动） |
| 自动化测试 / PostgreSQL CHECK 实测 / 运行时 API 验证 | **否**（未连接数据库，未创建 ORM/Migration 0007/HTTP API） |
| §9 全部测试（含 R1.3 新增 T-D02-N16、T-D02-I7、T-D02-A-B4 及更新 T-D02-N2/N3/P5/B7/I6） | **未执行**；均为待实施设计规格，不声称通过 |

## 6. 待架构师复审确认

- 请复审 D02-R1.3 文档对 R17～R20 的关闭情况。
- 特别确认：R17 采用“整份含完整性异常 draft 的任何 review/confirm 均 `409 catalog_integrity_anomaly`，异常只能通过修复目录+重新 generate 解除”；R18 `rejected_candidates[]` 的完整行级逻辑字段表；R20 采用“包内缺席 = 不操作，生命周期仅显式受控操作改变”方案。
- 仍等待架构师 D02-R1.3 复审裁决；不自行宣布 PASS，不启动 D03/D05/P3.1。

> 本回执与 R1.3 设计文档等待架构师 D02-R1.3 复审；完成后停止。不构成 D03/D05/P3.1 或 P3.0 Design Freeze 的授权。