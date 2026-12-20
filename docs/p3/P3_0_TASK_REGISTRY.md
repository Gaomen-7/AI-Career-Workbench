# P3.0 任务登记（Task Registry）

- 文档版本：1.3（R2.3 定向整改后登记：D01/D04 R2.3 待复审、D02-A 恢复权限与待审核隔离验收项、D05-G01/G06 同步日期范围与展示契约）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（P3.1 编码未授权，P3.1 LOCKED）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main = origin/main）；数据库基线：P2 Migration `0006`（16 张业务表）
- 登记依据：System Architect《P3.0-REVIEW-R1》§5；《P3.0 Architecture Review — R2 定向复审》§五、§六；《P3.0 Architecture Review — R2.1 定向复审》§五～§八；《P3.0 Architecture Review — R2.2 定向复审》§二～§七（R2.3 整改清单）
- 关联文档：`docs/p3/P3_ADR_INDEX.md`（v1.3）、`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（D01-R2.3）、`docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（D04-R2.3）、`docs/p3/P3_0_D01_D04_R23_REVIEW_SUBMISSION.md`；R1/R2/R2.1/R2.2 文档保留为审查历史

## 1. 当前裁决与阶段状态

| 任务 | 当前状态（以最新架构师复审裁决为准） | 说明 |
|---|---|---|
| ADR 归档 | ADR-P3-001～006 `Accepted`；**ADR-P3-007～011 保持 `Proposed`（原则接受，待 PO 正式接受核验）**；`P3_ADR_INDEX.md` v1.3（R2.3 仅补充 R2.3 文档引用关系，状态未变） | 五份 ADR 实质方向经 R2 复审原则接受；仓库未检出 PO 正式接受记录，不能仅凭文件自标 Accepted 完成审批；索引已补充接受依据核验、编号映射与下一可用编号 ADR-P3-012；本轮未修改任何 ADR 文件 |
| D01（M1 Career Profile 数据模型设计） | R1 CONDITIONAL PASS → R2 **FAIL** → R2.1 **FAIL** → R2.2 **FAIL**（F11～F14 基本通过）→ **D01-R2.3 已提交，等待架构师 R2.3 定向复审** | R1/R2/R2.1/R2.2 保留为历史；R2.3 整改 D01-R2.2-F15（P1 未知工程事实状态补 `support_limit_reason='unknown_fact_validity'`、优先级、不变量与反向测试 `T-F01-N8`）、F16（P1 业务 DATE 年份统一 1000–9999：DB CHECK + 服务端校验 + D05-G06 API 校验与错误码 + 跨层测试 `T-F05-B8`） |
| D04（Frontend 简体中文与国际化设计） | R1 CONDITIONAL PASS → R2 **FAIL** → R2.1 **FAIL** → R2.2 **FAIL**（F10～F14 基本通过）→ **D04-R2.3 已提交，等待架构师 R2.3 定向复审** | R1/R2/R2.1/R2.2 保留为历史；R2.3 整改 D04-R2.2-F15（P1 `end_unknown` 展示"`{start} 至 结束日期未填写`"，模板来自 `common.dateRange*`）、F16（P2 AST 来源追踪覆盖解构赋值 `({ status } = project)` 与赋值别名，新增 `T-D04-F02-N14`）；未改前端源码/依赖/锁文件 |
| D02（JD Skill Mapping 设计，含 D02-A） | **Blocked**（继续等待 D01-R2.3 复审通过；本轮不提前执行） | D02-A 纳入 D02；依赖 D01-R2.3 通过、ADR-P3-001；范围含受控种子 + 用户自建目录治理及 D01-R2.3 §5.6 作用域原则（F14，含恢复权限与待审核/未 `active` 条目隔离验收） |
| D03（Gap Analysis 设计） | **Blocked**（本轮不提前执行） | 依赖 D01-R2.3 复审通过、D02 完成；遵守 ADR-P3-003、D01-R2.3 §9（`input_fingerprint` 职责）、§6.4/§6.5（分别消费事实有效性与归属资格；对 `referenced_fact_validity='unknown'` 与 `user_attribution_qualified=true` 并存须分别可见、不得合并）、§10 第 4 条（全部日期顺序状态） |
| D05（API 契约 / 持久化 / 迁移与错误码等实施设计） | **Blocked**（本轮不提前执行） | 依赖 D01～D04 设计冻结；已登记 **D05-G01～G07**（§3），均 OPEN |
| P3.0 Design Freeze | **NOT READY** | D01/D04 尚未关闭，待 R2.3 复审及后续流程 |
| P3.1（编码实施） | **LOCKED / 未授权** | 本轮禁止启动；须 P3.0 Design Freeze 与 PO 单独授权 |

> 本轮（P3.0 R2.3 定向整改轮）仅修改/新增设计文档（`docs/p3/`）；未修改 ADR（ADR-P3-007～011 保持 Proposed）；未执行 D02、D03、D05，未创建 ORM/Migration 0007/HTTP API，未修改 P1/P2 代码、冻结契约或前端源码，未执行 Git Add/Commit/Push 或数据库操作。

## 2. 任务清单（依赖与范围）

| 任务 ID | 名称 | 状态 | 依赖 | 交付物（计划） |
|---|---|---|---|---|
| D01 | M1 Career Profile 数据模型设计 | D01-R2.3 已提交，待架构师 R2.3 复审（R1/R2/R2.1/R2.2 保留历史） | 无（P1/P2 基线） | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（已提交）；R1/R2/R2.1/R2.2 保留 |
| D04 | Frontend 简体中文与国际化设计 | D04-R2.3 已提交，待架构师 R2.3 复审（R1/R2/R2.1/R2.2 保留历史） | ADR-P3-004、D01 术语 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md`（已提交）；R1/R2/R2.1/R2.2 保留 |
| D02 | JD Skill Mapping 设计（**含 D02-A**） | Blocked：等待 D01-R2.3 复审通过 | D01-R2.3 复审通过；P1 JD Intelligence（ADR-P3-001） | `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md`（待实施，含 D02-A 章节） |
| D02-A | 技能目录种子、用户自建治理与确定性初映射规则子任务（纳入 D02） | 纳入 D02，随 D02 Blocked | 随 D02；输入来自 D01-R2.3 §5.6（含作用域原则 F14、恢复权限与待审核隔离验收）、§6、§17 O-03 | 作为 D02 交付文档的必需章节/附录，不单独拆任务、不单独启动 |
| D03 | Gap Analysis 设计 | Blocked | D01-R2.3、D02 完成/复审通过；ADR-P3-003；须分别消费 D01-R2.3 §6.4 工程事实有效性与 §6.5 用户能力归属资格（`unknown_fact_validity` 不得抹掉归属资格），并处理 §10 全部日期顺序状态（`definite_valid`/`indeterminate`/`open_ended`/`not_comparable`） | `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（待实施） |
| D05 | API 契约与实施设计（含迁移/错误码/幂等） | Blocked | D01～D04 设计冻结；须获授权 | `docs/p3/P3_IMPLEMENTATION_PLAN.md` 或架构师指定文件；关闭 D05-G01～G07 |

### 2.1 D02-A 纳入 D02（登记，R2.1 范围更正；R2.2 补充作用域原则 F14；R2.3 补充恢复权限与待审核隔离验收项）

- **D02-A 名称**：Skill Catalog 受控种子、用户自建目录治理与 JD Requirement → Skill 确定性初映射规则（子任务）。
- **归属**：已纳入 D02 交付范围（不单独拆为可独立启动任务）；D02 保持 Blocked，等待 D01-R2.3 复审通过。
- **范围要点**（依据 D01-R2.3 §5.6/§6、§17 O-03、ADR-P3-001、ADR-P3-002；**O-03 既定裁决：受控种子 + 用户自建**）：
  1. 初始 `skill_catalog` 受控种子条目提案（`skill_key`、中文名、P1 12 类 `category`、别名/英文标签规范、`taxonomy_version`）；种子由内部受控种子/导入流程维护。
  2. **用户自建目录条目治理**（`origin='user_created'`）：设计用户创建/编辑/废弃/**恢复（`deprecated → active`）**权限与产品流程、字段校验、别名规范化、与 `seed` 条目及互相之间的去重/冲突处理、分类选择、审核/废弃/不可见规则；D02 不得禁止用户自建（R2 禁止自建已被架构师判定违反既定裁决）。
  3. JD Requirement → Skill 的确定性初映射规则（候选映射实体 `jd_requirement_skill_mappings`，沿用 ADR-P3-001）；包括同键/别名匹配、无法映射/低置信度处理、人工审核状态语义与版本记录；未映射要求显式保留为未映射，用户可按 D02 规则选择/创建 `user_created` 条目。
  4. 为 M3（D03）提供可复现的映射版本标识与 `taxonomy_version` 输入（配合 D01-R2.3 §9.2 M3 `input_fingerprint` 输入清单）；M2 映射只消费 `status='active'` 的目录条目。
- **作用域原则（D01-R2.3 §5.6 F14 冻结，D02-A 必须明确并遵守）**：
  1. **工作区共享**：P3.0 单用户工作区下 `skill_catalog`（`seed` 与 `user_created`）为工作区共享目录，**不是**未来多用户隔离方案；D01 不设创建者/归属列，D02 不得假定已存在按用户隔离，也不得擅自新增归属列；未来多用户私有目录须独立 ADR/设计变更。
  2. **权限（R2.3 扩展恢复权限）**：D02-A 必须明确 `user_created` 条目的创建者、编辑者、废弃权限、**恢复权限（`deprecated → active`，含前置条件、允许/禁止场景与服务端动作）**及服务端动作规则，不得默认存在 D01 未定义字段；复核清单不得只审创建、编辑、废弃而遗漏恢复。
  3. **与 `seed` 冲突**：`user_created` 不得覆盖/改名/改分类/废弃 `seed`；同 `skill_key`、同名/别名冲突处理（拒绝新建并引导选择既有条目等）由 D02-A 设计并复审，不得静默合并或改写 `seed`。
  4. **审核状态与未通过条目隔离**：D01 目录 `status` 仅 `active`/`deprecated`；**D02 不得默认存在 `pending_review` 等 D01 未定义的数据库状态或字段**。若 D02 认为确需审核中间态，必须单独提交 D01 设计变更提案（列/CHECK/迁移影响）并获架构师/PO 批准；未处于 `status='active'` 的条目一律不得被 M2 映射或 M3 使用，D02-A 必须定义未审核通过条目的隔离规则与测试。
  5. **R2.3 验收项（待审核/未 `active` 条目隔离）**：D02-A 必须给出可检查的验收测试：未审核通过/非 `active` 条目不可被 M2 映射、不可被 M3 消费、不出现在可选技能列表；若采用流程性审核（不改持久化状态），须明确其与 M2/M3 消费门控的关系及失败用例。
- **边界**：不引入 LLM 自动评定能力等级；不新增依赖；不提前实现代码/迁移/API；D02-A 的种子内容、用户自建治理与映射规则需在 D02 文档中接受架构师审查。

## 3. D05 缺口登记（D05-G01～D05-G07）

> 以下 7 项按 P3.0-REVIEW-R1 §5 要求登记为 D05 必须关闭的缺口（Status 全部 `OPEN — 待 D05`）；编号固定为 D05-G01～G07，每项在未来 D05 文档中必须有对应章节/证据与验收测试，关闭前不得进入实现。若架构师复审对题面有进一步细化，以复审意见更新描述并保持编号不变。

| 缺口 ID | 主题 | 来源 / 触发依据 | D05 必须交付的内容 | 关闭判据 | 状态 |
|---|---|---|---|---|---|
| D05-G01 | 数据归属方案与服务端隔离落地 | D01-F03/F05、D01-R2.3 §13、O-01/O-07、ADR-P3-005 | **O-01 在 D01 范围仅 CLOSED 于数据模型决策**（`owner_id VARCHAR(100) NOT NULL`、服务端非空赋值、公开 Schema 禁客户端传 `owner_id`/`created_by` 等）；D05 必须**正式冻结**：`owner_id` 配置项名与默认值（`P3_WORKSPACE_OWNER_ID` / `local-workspace` 仅建议）、全部 M1 端点与 Repository 的 owner 过滤/写入赋权与隔离策略矩阵、配置变更不影响 P1/P2；**（R2.3 同步）业务日期年份边界 1000–9999 的 API 输入校验与 `date_year_out_of_range` 错误码按 D05-G06 统一执行，不因 owner 配置/隔离策略放宽** | D05 文档含配置契约、**全部端点 × 隔离策略矩阵**与跨 owner 拒绝/配置切换测试设计；未冻结前 O-01 的 D05 实施契约保持 OPEN | OPEN |
| D05-G02 | M1 修订指纹与 M3 分析输入指纹的契约衔接 | D01-F04、D01-R2.3 §9、O-06、ADR-P3-003 | 在 API/服务契约中固定 `career_profile_revisions.content_fingerprint`（M1 计算、只读）与 `gap_analyses.input_fingerprint`（M3 计算）字段边界；给出 M3 输入清单/规范化与 `rule_version` 来源（输入清单须分别包含 `referenced_fact_validity`/`fact_valid_for_support` 与 `user_attribution_qualified`/`attribution_basis`，D01-R2.3 §6.4/§6.5；**`referenced_fact_validity='unknown'` 且 `user_attribution_qualified=true` 时须分别保留两项事实与 `support_limit_reason='unknown_fact_validity'`，不得合并为单一"不支持"标记**）；明确禁止复用 M1 指纹作分析指纹 | D05 契约中两字段职责/输入源/重算规则明确；含 A05 指纹跨外部状态变化测试设计及 unknown 事实与归属并存的序列化测试 | OPEN |
| D05-G03 | 归档门控、并发控制与幂等 operation 登记 | D01-F03、D01-R2.3 §8、§12、P2 API R2.3 §2.3 风格 | 冻结：归档写门控逐端点表（409 `profile_archived` 等）、**R2.2 唯一执行顺序（D01-R2.3 §12：语法解析+request_hash → 幂等记录查询 → 对目标画像加 `SELECT ... FOR UPDATE` 行锁并在锁内复核幂等 → 持锁领域校验（字段/跨修订 422、父版本、目录状态 422）→ 归档门控 409 `profile_archived`/版本令牌 409 `version_conflict`（读状态不提前拒绝，维持字段错误优先）→ 业务写与幂等记录原子提交/回滚；全程仅一种锁顺序）**、**幂等重放优先于归档门控**（同 key 且 request_hash 匹配的已成功操作重放原响应；同 key 不同 hash 返回 `idempotency_conflict`；新 key 新写才执行归档门控）、幂等记录与业务写事务原子提交/回滚、`expected_updated_at` 令牌与 `version_conflict`、行锁顺序、`idempotency_records` operation 命名与 `request_hash` 规则、同 key 并发语义 | D05 文档含门控矩阵、并发矩阵、operation 清单、幂等冲突/重放（含归档后同 key 重放）测试用例 | OPEN |
| D05-G04 | 跨修订/父版本引用校验与错误码契约 | D01-F03、D01-F05、D01-R2.3 §8、§12、D04-R2.3 §6/§9 | 将 CR-01～CR-14 校验映射到具体 Service/端点/HTTP 状态与稳定错误码；冻结错误码总表（含 `parent_revision_invalid`、`cross_revision_reference`、`skill_deprecated`、`skill_evidence_mismatch`、`assessment_mismatch`、**`date_year_out_of_range`（R2.3 F16，业务 DATE 年份越界，422）** 等建议名；**无 `profile_conflict`**）；明确 `http_<三位>` 模式（100–599）对应前端 `errors.httpStatus`，不将 `http_{status}` 作为错误码字面量写入 `errors.codes`；错误响应保持 `{code,message,request_id}`，message 不承载敏感输入 | 错误码总表与端点校验表完整；与 D04-R2.3 §9 中文映射策略一致；每条规则有正/反/边界测试设计 | OPEN |
| D05-G05 | 评价来源权限与内部规则通道边界 | D01-F05、D01-R2.2 §11、§6.4/§6.5 | 冻结公开 API 入参 Schema（不含 `assessment_origin`/`rule_version`、`extra=forbid`）；明确 `rule_based` 仅由内部 `RuleAssessmentService` 在修订创建事务内生成（无公开 HTTP 端点）、`manual_review` 触发动作与 `self_declared` 生成规则；确认不存在 `system_verified` 评价来源，不提供能力自动升级路径 | D05 含评价来源权限实现表与越权/伪造/内部通道不可达测试设计 | OPEN |
| D05-G06 | 日期精度/年份边界 API 校验、序列化、展示契约与错误码中文目录来源 | D01-F05、D01-R2.3 §5.3/§5.4/§5.5/§10、D04-R2.3 §6.1/§8/§9、D04-F04/I-02 | 冻结业务日期 API 外形（`{"date":"YYYY-MM-DD","precision":"day|month"}` 或 `date`+`precision` 平级字段，二选一）及 month→01 日规范化；**（R2.3 F16）将业务 DATE 年份边界 1000–9999 纳入 API 输入校验与错误码契约**：`education_records`/`work_experience_records` 的 `start_date`/`end_date` 与 `career_goals.target_date` 均适用，`0999` 及更低年份拒绝（422 `date_year_out_of_range`）、`1000`/`9999` 接受，不得依赖前端 formatter 唯一拒绝；明确 `date_order_status`（输出取值 `definite_valid`/`indeterminate`/`open_ended`/`not_comparable`；`definite_invalid` 仅作为校验拒绝结果、不序列化不落库）与 `date_order_reason`（`missing_start`/`end_unknown`/`current_no_end`/`precision_overlap`/NULL）是否序列化，并冻结 M3 对四类状态的处理（`open_ended` 至今、`not_comparable` 缺失开始/结束未知不得推断先后；D01-R2.3 §10 第 4 条 F13）；**（R2.3 展示契约）冻结 `not_comparable/end_unknown` 展示口径为"`{起始} 至 结束日期未填写`"（对应 D04-R2.3 §8.2）**；`date_order_invalid`、`date_year_out_of_range` 等新错误码纳入总表；冻结前端 `errors.codes` 与后端错误码总表的一一对应清单（UI 中文文案由 D04 维护），新增码变更流程 | API 字段/校验/示例与错误码双向清单齐全；含 `T-F05-B8` 跨层测试设计（0999 拒绝 / 1000、9999 接受，API/Service/DB/D04 formatter 一致）；跨精度日期语义、`end_unknown` 展示与 D04 未知码回退无冲突 | OPEN |
| **D05-G07（R2.1 扩展）** | **迁移计划、受控入口与个人数据治理（导出、历史保留、受控清除）** | D01-R2.2 §14/§16、O-05、P2 关闭审查偏差记录、R2 复审 §五（原交接 G04） | ① 迁移计划：规划 `0007+` 迁移顺序与回滚、`compare_metadata` 零漂移与精确表集合（16+9=25 张业务表）断言、测试仅用 `workbench_test`；**禁止复用/改写 `t1_6b_upgrade_head=True` 专用入口**、禁止绕过目标库校验或事后补校验；未授权前不创建迁移/ORM。② **个人数据治理正式设计结论（必须完整承接原交接 G04，不得仅写"未来另行设计/另行讨论"）**：<br>• **个人数据导出**：明确导出范围（M1 九表、P2 关联证据/贡献/简历/JD、审计与幂等记录是否纳入）、格式与结构、脱敏/密钥处理、权限与本人/owner 范围、审计留痕、异步/大小边界；<br>• **历史保留**：明确不可变修订、已归档画像、审计日志、幂等记录、M3 分析引用的保留策略与期限/最小化原则，禁止静默物理删除或覆盖；<br>• **受控清除边界**：明确审批与授权、影响分析（RESTRICT 外键、M3 引用、P2 历史不可改写、审计证据）、失败恢复/事务与幂等、禁止静默级联/破坏 P2 证据信任链、是否允许 tombstone/匿名化及适用边界；<br>• 明确 P3.0 当前不提供物理删除及导出接口（部署/运维层备份保留另行约束），但 D05 必须给出上述三类问题的**正式设计结论、契约边界与验收标准**（即使 P3.1 不实现端点）；如需未来实现导出/清除端点，须独立 ADR/产品批准与单独授权。 | D05 迁移设计完整可审计；D05 文档含个人数据导出、历史保留、受控清除三份正式设计结论、端点/运维边界、风险与测试设计；验收标准逐项可检查；关闭前不得进入实现 | OPEN |

## 4. 状态流转规则

- 仅当架构师/PO 对 R2.3 复审通过并发出下一任务指令后，Blocked 任务方可解除；本轮不主动启动 D02/D03/D05。
- 任何任务启动前检查：依赖任务状态、ADR 归档（`P3_ADR_INDEX.md`）、允许变更范围与禁止事项；跨任务不得越界修改（如 D02 不写 D01 表、D05 不提前写代码）。
- D05-G01～G07 在 D05 文档与回执中逐项给出落点章节与关闭证据，由架构师核验后标记 CLOSED。
- D05-G07 的验收必须明确覆盖个人数据导出、历史保留及受控清除的正式设计结论，不能只写一句"未来另行设计"。
- P3.0 Design Freeze 由架构师/PO 宣布；本登记不宣布 Freeze，不授权 P3.1。

## 5. 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-18 | 1.0 | 新建 P3.0 任务登记：D01/D04 R2 待复审；D02-A 纳入 D02；登记 D05-G01～G07；D02 Blocked 等待 D01-R2 复审；D03、D05 保持 Blocked；P3.1 LOCKED |
| 2026-12-18 | 1.1 | R2.1 同步：D01/D04 状态为 R2 FAIL → R2.1 待复审；ADR 007～011 原则接受、状态 Proposed 待 PO 核验；D02 Blocked 等待 D01-R2.1，D02-A 范围更正为受控种子 + 用户自建目录治理；D05-G01 收紧 O-01 CLOSED 范围；D05-G03 对齐 R2.1 校验/幂等顺序；D05-G04 移除 `profile_conflict`；D05-G07 扩展为正式承接个人数据导出/历史保留/受控清除设计结论；P3.0 Design Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.2 | R2.2 同步：R2.1 复审裁决 D01/D04 均 FAIL → 已提交 D01-R2.2、D04-R2.2 待复审；ADR-P3-007～011 仍为 Proposed，ADR 索引 v1.2 仅补 R2.2 引用关系；D02/D02-A 保持 Blocked 并新增 D01-R2.2 §5.6 作用域原则（工作区共享、无归属列、`status` 仅 active/deprecated、`pending_review` 须 D01 变更、未 active 不得被 M2/M3 消费）；D03 须分别消费工程事实有效性与用户能力归属资格并处理全部日期顺序状态；D05-G02/G03/G06 对齐 R2.2（F11/F12/F13）；D05-G01/G04/G05/G07 保持 OPEN；P3.0 Design Freeze NOT READY；P3.1 LOCKED |
| 2026-12-18 | 1.3 | R2.3 同步：R2.2 复审裁决 D01/D04 均 FAIL（F11～F14 / F10～F14 基本通过；新发现 F15/F16）→ 已提交 D01-R2.3、D04-R2.3 待复审；§1 当前状态表说明改为"以最新架构师复审裁决为准"；ADR-P3-007～011 仍为 Proposed，ADR 索引 v1.3 仅补 R2.3 引用关系；D02-A 补充恢复权限（`deprecated → active`）与待审核/未 `active` 条目隔离验收项；D05-G01/G06 同步业务 DATE 年份 1000–9999、`date_year_out_of_range` 与 `end_unknown` 展示契约；D05-G02/G04 同步 R2.3 引用；D05-G03/G05/G07 保持 OPEN；P3.0 Design Freeze NOT READY；P3.1 LOCKED |