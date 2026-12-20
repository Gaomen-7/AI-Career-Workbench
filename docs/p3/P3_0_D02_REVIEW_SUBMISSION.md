# P3.0-D02（含 D02-A）— 首轮设计交付回执

- 回执：P3.0-D02 Design Submission（DRAFT FOR ARCHITECT D02 REVIEW）
- 日期：2026-12-18
- 授权依据：Product Owner 2026-12-18 正式授权启动 P3.0-D02（含 D02-A）；依据 D01-R2.3 PASS、D04-R2.3 PASS、ADR-P3-001 Accepted、Task Registry v1.3 前置依赖满足
- 执行角色：Coding Agent
- 任务状态：D02 AUTHORIZED / IN PROGRESS（含 D02-A）；不自行宣布 D02 PASS
- 仓库基线：`D:\Project\AI Career Workbench`，分支 `main`，HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；tracked 改动 0、staged 改动 0；新增文件为未跟踪

## 1. 文件变更清单

| 文件 | 变更 | 字节数 | SHA256 | 说明 |
|---|---|---|---|---|
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md` | 新增 | 77442 | `BD3E449A54F6374AF5A08EA72D9F4694330181B401BF18B400AA14DC4467332C` | D02（含 D02-A）完整设计文档 |
| `docs/p3/P3_0_D02_REVIEW_SUBMISSION.md` | 新增 | — | — | 本交付回执 |

**未修改**：D01-R2.3、D04-R2.3 及其全部历史版本；Task Registry v1.3；ADR Index v1.3；`docs/adr/ADR-P3-*`；P1/P2 源码与冻结契约；Migration `0001`–`0006`；前端源码/依赖/锁文件；`docs/dev-log/`；`.scratch/` 与根目录历史 patch/zip。

## 2. 交付内容对照（用户授权 §二、§四）

| 要求 | 落点 | 状态 |
|---|---|---|
| D02-A 受控种子技能目录设计（`skill_key`、分类、别名、`taxonomy_version`） | 设计文档 §2.2、§2.3 | 已完成 |
| D02-A `user_created` 用户自建技能目录治理 | §2.4（输入字段、权限矩阵、生命周期状态机） | 已完成 |
| 创建、编辑、废弃、恢复（`deprecated → active`）权限与流程 | §2.4.1、§2.4.2、§2.4.3、§2.9、§6.2 | 已完成 |
| 与 `seed` 的同键、同名、别名冲突处理 | §2.5 规范化、§2.6 冲突矩阵 | 已完成 |
| 审核未通过条目的隔离机制 | §2.7（写入即 active；不合规走 deprecate；全链路 active 过滤；无目录 `pending_review` 状态） | 已完成 |
| 未 active 技能不得被 M2 映射、M3 消费或出现在可选列表 | §2.7 第 3 点、§4.1 第 3 点、§5.4、§9.1 T-D02-A-N6 | 已完成 |
| 继承 D01-R2.3 §5.6 硬约束（工作区共享、无归属列、`status` 仅 active/deprecated、不引入目录 `pending_review`、不覆盖 seed） | §0.2、§1.2、§2.4.2、§2.7、§8 | 已完成 |
| P1 Requirement ↔ P3 Skill Catalog 映射关系、复用 `jd_requirement_skill_mappings`、不重建 P1 实体 | §3.1、§3.2、§3.3、§8 | 已完成 |
| 同键匹配规则 | §4.2 R1 `exact_key` | 已完成 |
| 别名匹配及冲突规则 | §4.2 R2/R3/R4、§2.5、§2.6 | 已完成 |
| 无法映射 Requirement 保留机制 | §4.2 R5、§4.3、§4.4、§3.3 跨行完整性 | 已完成 |
| 低置信度及人工审核流程 | §3.4.2、§4.2 R3/R4、§4.3、§6.1 审核/确认 | 已完成 |
| 映射结果确定性与版本管理 | §4.5、§5.1–§5.3、§9.2 T-D02-P8/B2/B3 | 已完成 |
| 映射版本及 `taxonomy_version` 进入 D03 `input_fingerprint` 输入清单 | §5.4（最小输入契约） | 已完成 |
| 领域模型及状态流转图 | §3.1 ER 图、§2.4.3 目录状态机、§3.4.1 映射版本状态机、§3.4.2 行审核状态机 | 已完成 |
| Requirement → Skill 映射规则矩阵 | §4.2、§4.3 | 已完成 |
| 错误与异常处理设计 | §2.8、§6.1、§6.2 | 已完成 |
| 正向/反向/边界测试矩阵 | §9.1、§9.2、§9.3 | 已完成 |
| D01、P1、ADR-P3-001 兼容性检查 | §8 | 已完成 |
| 不使用 LLM 自动评定能力/不把未批准 LLM 映射当确定性事实 | §0.1 第 7 条、§4.1 第 5 条、§9.2 T-D02-N13、§10.3 ADR 提案 | 已完成 |

## 3. 核心设计决定摘要

1. **D02-A 不新增 D01 表/列/状态**：`skill_catalog` 完全沿用 D01-R2.3；工作区共享、无 `owner_id`/`created_by`；`status` 仅 `active`/`deprecated`；**不引入目录 `pending_review` 状态**（如产品要求"先审后上架"须走 D01 设计变更，已列为 U-04，不擅自实现）。
2. **审核未通过隔离实现方式**：用户自建通过校验后写入即 `active`；后续审核不通过以 `deprecate` 隔离；可选列表、M2 候选生成、人工 `select` 目标、确认校验、M3 消费过滤全部强制 `status='active'`；未来若 D01 新增中间态，过滤谓词只放行 `active` 仍兼容。
3. **目录冲突与并发**：统一规范化（NFKC + trim + 空白折叠 + casefold）；按 `skill_key` 全局唯一、规范化名称/别名跨越 `seed`/`user_created` 全状态查重；目录治理写事务使用事务级 advisory lock + UNIQUE 兜底；`seed` 对公开接口只读（403 `seed_skill_immutable`）。
4. **M2 两表模型**：`jd_skill_mapping_sets`（分析内版本容器：`draft`/`active`/`superseded`，同分析至多一个 active、至多一个 draft，存 `mapping_rule_version`/`taxonomy_version`/`catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint`/`requirement_count`）与 `jd_requirement_skill_mappings`（关系与审核行：支持一 Requirement 多 Skill、一 Skill 多 Requirement；未映射/冲突占位行保留）。
5. **确定性匹配优先级**：R1 `skill_key` 精确 → R2 原始名称/别名精确（唯一 high 自动；多命中 ambiguous/low 待审）→ R3 规范化名称/别名（唯一 medium 待人工审核；多命中 ambiguous/low）→ R4 技术标签候选（永不自动映射，仅 low 待审）→ R5 无候选 `unmapped` 保留。无模糊/语义/LLM 匹配，无虚假数值置信度。
6. **人工审核与确认门控**：映射行 `review_status` 使用 `not_required`/`needs_review`/`approved`/`rejected`（区别于目录状态）；确认前必须无 `needs_review` 行，校验行覆盖完整性、所有 mapped 技能为 active、指纹一致；确认后映射版本不可变，旧 active 自动 `superseded`。
7. **未映射保留与 M3 可复现**：active 版本中未映射/被驳回的 Requirement 以占位行永久保留；M3 必须按 active 集合 + `mapped` 行 + `not_required|approved` + 当前技能 `active` 过滤消费，并把 `mapping_set_id/version/content_fingerprint/mapping_rule_version/taxonomy_version/catalog_snapshot_hash` 纳入 `input_fingerprint`。

## 4. 验证与未验证范围（如实声明）

| 项目 | 本轮实际执行？ | 说明 |
|---|---|---|
| 文档编写与一致性自查 | 是 | 已核对与 D01-R2.3 §5.6/§9、P1_DESIGN、ADR-P3-001 对齐；核查目录无 `pending_review` 持久化状态、无 `owner_id`/`created_by` 新列 |
| 只读 Git 状态采集 | 是 | HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`，分支 `main`；tracked/staged 改动 0；新增文档为未跟踪 |
| 代码/编译/静态检查（`tsc`、`eslint`、Python 测试） | **否** | 本轮仅设计文档，无代码改动 |
| 数据库/迁移/ORM | **否** | 未连接数据库，未创建 Migration `0007`、ORM 或表 |
| 测试执行 | **否** | §9 全部测试（`T-D02-A-*`、`T-D02-*`、`T-D02-I*`）为**待实施测试设计**，未执行、未声称通过 |
| 架构复审 | 待进行 | 等待架构师 D02 复审裁决 |

## 5. 执行边界核对

- 仅新增 `docs/p3/` 两个文件；未修改 D01 九表结构、`docs/p1/`、`docs/p2/`、`docs/adr/`、`docs/dev-log/`、P1/P2 代码、冻结契约、Migration `0001`–`0006`、前端源码/依赖/锁文件、Task Registry/ADR Index。
- 未创建 ORM、Migration 0007、HTTP API、前端代码或 `check-i18n.mjs`；未启动 D03、D05、P3.1；未执行 Git Add/Commit/Push 或数据库操作；未宣布 P3.0 Design Freeze。
- 未引入 LLM、嵌入或任何外部 provider 调用；未自动评定用户能力等级。

## 6. 待架构师复审确认点

- §10.2 U-01～U-06（表名/字段/规则版本常量、审计表、种子包与种子清单、是否需先审后上架、是否需放弃 draft 动作、前端枚举标签登记）。
- 双表结构（`jd_skill_mapping_sets` + `jd_requirement_skill_mappings`）与"用户自建写入即 active、审核不通过走 deprecate"的隔离方式是否符合架构师预期。
- 是否将"M2 映射严格确定性、无 LLM 参与"固化为 ADR-P3-012（本轮未创建/修改任何 ADR 文件）。

> 本回执与设计文档等待架构师 D02 复审；完成后停止，不自行宣布 D02 PASS，不启动后续任务。