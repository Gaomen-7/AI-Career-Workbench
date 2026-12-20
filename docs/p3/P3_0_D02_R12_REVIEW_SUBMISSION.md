# P3.0-D02（含 D02-A）— D02-R1.2 定向修订交付回执

- 回执：P3.0-D02 R1.2 Review Submission（DRAFT FOR ARCHITECT D02-R1.2 REVIEW）
- 日期：2026-12-18
- 触发：架构师 2026-12-18 D02-R1.1 复审裁决 **FAIL**，要求 D02-R1.2 定向修订（关闭 D02-R11～R16）
- 执行角色：Coding Agent
- 当前状态：D02-A R1.2 REQUIRED / D02 R1.2 REQUIRED；**不自行宣布 D02 PASS**，不启动 D03/D05/P3.1
- 仓库基线：`D:\Project\AI Career Workbench`，分支 `main`，HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；tracked 改动 0、staged 改动 0；本轮新增未跟踪文件

## 1. 交付文件与文件变更清单

| 文件 | 操作 | 字节数 | SHA256 | 说明 |
|---|---|---|---|---|
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.2.md` | 新增（本轮交付） | 128763 | `756EEEC60ECE90049B23F2B2BDE397C4B79BAF38FBA8616EEE666C6FE95D20E7` | D02（含 D02-A）R1.2 完整修订设计文档（922 行） |
| `docs/p3/P3_0_D02_R12_REVIEW_SUBMISSION.md` | 新增（本轮交付） | — | — | 本交付回执 |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md` | **历史保留，未覆盖** | 77442 | `BD3E449A54F6374AF5A08EA72D9F4694330181B401BF18B400AA14DC4467332C` | R1 首轮设计（历史） |
| `docs/p3/P3_0_D02_REVIEW_SUBMISSION.md` | **历史保留，未覆盖** | 8388 | `52E4E9FE8A550BB4A64AA4DEFC6F2A881190F585DD196C5A509818250A81262E` | R1 首轮回执（历史） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.1.md` | **历史保留，未覆盖** | 118623 | `B094FD3EA0E2A14966EAF511F859732364CADD41D766138A144A9A3CD6EDD996` | R1.1 设计（历史） |
| `docs/p3/P3_0_D02_R11_REVIEW_SUBMISSION.md` | **历史保留，未覆盖** | 8715 | `38FCA8CB4F1BD33699E94766B2C2D256AE767AFC5340051CE8DFA3B514B2775E` | R1.1 回执（历史） |

**未修改**：D01-R2.3 / D04-R2.3 / Task Registry v1.3 / ADR Index v1.3 / `docs/adr/` / `docs/p1/` / `docs/p2/` / P1、P2 代码与冻结契约 / Migration 0001–0006 / 前端源码/依赖/锁文件 / `docs/dev-log/` / `.scratch/` / 根目录历史 patch/zip。

## 2. R1.2 整改清单关闭矩阵

| 编号 | 级别 | 架构师整改要求 | R1.2 落点与处理 | 状态 |
|---|---|---|---|---|
| D02-R11 | P1 | Seed 导入幂等键与 `seed_version` 绑定 | §2.3 冻结：`operation='skills.seed_import'`、`idempotency_key='seed:{seed_version}'`、`request_hash=seed_package_hash`；同版本同包重放原结果（不改目录/`updated_at`）；同版本不同包拒绝 `409 idempotency_conflict`（`details.reason='seed_version_conflict'`）；新 `seed_version` 使用独立 key 合法升级且仍做完整目录复检+整批原子提交；§2.6/§6.3 统一顺序；新增 T-D02-A-P6/P7/N10 | 已整改 |
| D02-R12 | P1 | 统一全局 token 唯一性与 R2/R3 多候选语义 | 采用**方案 A**：§4.1 新增目录完整性前提；§4.2/§4.3 明确健康目录下 R2/R3 跨技能多命中不可达，仅作为历史脏数据/外部导入异常/完整性破坏的**防御性异常分支**（`ambiguous/low/needs_review` + `match_basis_json.result="multiple"` + `integrity_anomaly:true`，不得自动任选）；正常 API/Seed 写入必须拒绝构造该状态；§3.5 Schema 增加条件字段 `integrity_anomaly`；T-D02-N2/N3 明确采用直接数据库/受控脏数据夹具并断言正常路径 409；明确 R4 多候选正常可达（多个不同 technologies 标签） | 已整改 |
| D02-R13 | P1 | 统一五处锁顺序描述 | §6.3 冻结**唯一规范 9 步顺序**：请求解析/request_hash → 幂等预查询 → 事务级目录 advisory lock → 锁内复核幂等记录 → `jd_analyses` 行锁 → `mapping_sets` 行锁（version ASC）→ `mapping_rows` 行锁 → 领域校验与快照校验 → 业务写入 + 幂等记录原子提交。§2.3、§2.6、§3.4.1、§5.5、§6.1 confirm、§6.1 generate、§6.2、§6.3 全部改为引用/逐项对齐该唯一顺序，统一规定锁内复核幂等发生在 advisory lock 之后、任何表行锁之前；新增 T-D02-B8 校验执行顺序 | 已整改 |
| D02-R14 | P1 | 被驳回候选历史的 M3 快照范围不完整 | §4.4 明确概念分离：`resolution_status` 为 Requirement 级互斥聚合；`rejected_candidates[]` 为行级历史集合——active 版本中**所有 `review_status='rejected'` 的映射行**均进入 M3 输入快照，不受 Requirement 最终 `resolution_status` 影响（含 `matched + rejected` 并存场景）；`rejected` 不计有效匹配；summary `row_counts` 增加 `rejected_rows`；§5.4 同步；新增 T-D02-I6（approved + rejected → matched 且保留 rejected 历史） | 已整改 |
| D02-R15 | P2 | 解决 `source_row_id` 进入 `content_fingerprint` | §3.5 MANUAL Schema 移除 `source_row_id`，改为稳定逻辑标识 `selected.requirement_id`；新增禁止条款：行 UUID/随机标识不得进入 `match_basis_json`、`candidates_json`、`content_fingerprint`；T-D02-P10/B7 更新断言 | 已整改 |
| D02-R16 | P2 | 修正 9/21 元组数量描述 | §3.3 将 `ck_jd_req_skill_map_rule_tuple` 描述修正为“11 个等价分组展开为 **21 个具体元组**”，要求数据库 CHECK 与服务层使用同一 21 元组允许集合、完整逐项覆盖、非法组合全部拒绝；T-D02-B7 明确 21 元组逐一通过 | 已整改 |

## 3. R1.1 原结论保持

- D02-R1～R10 的整改（全局 token 命名空间与 Seed 整批回滚、创建即 active 政策、unmapped 人工补映射、resolution_status 四态、确认时目录快照过期检查、并发控制、完整幂等重放、content_fingerprint 与 version 一致、catalog_snapshot_json 历史快照、description 边界）全部保留未被推翻。
- 两表总体模型（`jd_skill_mapping_sets` + `jd_requirement_skill_mappings`）、不新增第三张表、R1–R5 匹配优先级、人工审核/多技能、无 LLM/数值置信度边界保持不变。

## 4. 兼容性与边界核对

- **D01**：九表不变；`skill_catalog` 不改表/字段/状态/约束，无 `owner_id`/`created_by`，仍仅 `active`/`deprecated`，不引入目录 `pending_review`。
- **P1/P2**：未修改 P1/P2 代码、冻结契约或迁移 0001–0006；仅只读引用 P1 领域实体并复用 `idempotency_records`；未创建 ORM、Migration 0007、HTTP API 或前端代码。
- **ADR / 任务登记**：未修改或新建任何 ADR 文件；未修改 Task Registry / ADR Index。
- **Git/DB 边界**：仅新增 R1.2 文档与本回执；未执行 Git Add/Commit/Push；未连接或修改数据库；R1、R1.1 历史文件字节与 SHA256 与上轮回执记录一致。

## 5. 测试与验证声明（如实）

| 项目 | 本轮执行情况 |
|---|---|
| 文档编写、R11–R16 逐项对照与静态一致性检查（锁顺序/幂等/Schema/CHECK/M3 快照/指纹） | 是 |
| 只读 Git 状态采集、文件大小/SHA256 采集、R1/R1.1 历史文件哈希核验 | 是 |
| 代码编译、静态检查、自动化测试 | **否**（本轮仅设计文档，无代码改动） |
| 数据库/迁移/ORM/运行时 API 验证 | **否**（未连接数据库，未创建 Migration 0007） |
| §9 全部测试（含 R1.2 新增 P6/P7/N10/B8/I6 等） | **未执行**；均为待实施设计规格，不声称通过 |

## 6. 待架构师复审确认

- 请复审 D02-R1.2 文档对 R11～R16 的关闭情况。
- 特别确认：R12 采用方案 A 的防御性异常语义（含 `match_basis_json.integrity_anomaly:true`），以及 R13 以 §6.3 唯一 9 步顺序为准。
- 仍等待架构师 R1.2 复审裁决；不自行宣布 PASS，不启动 D03/D05/P3.1。

> 本回执与 R1.2 设计文档等待架构师 D02-R1.2 复审；完成后停止。不构成 D03/D05/P3.1 或 P3.0 Design Freeze 的授权。