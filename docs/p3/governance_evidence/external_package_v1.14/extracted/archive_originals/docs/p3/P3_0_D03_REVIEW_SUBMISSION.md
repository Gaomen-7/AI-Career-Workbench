# P3.0-D03 — M3 Gap Analysis 设计交付回执（Review Submission）

- 回执版本：D03 v1.0（首版交付回执）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表）
- 当前状态：**P3.0-D03 AUTHORIZED / IN PROGRESS**；本回执与设计文档为 D03 交付稿，**等待架构师 D03 复审**；不自行宣布 D03 PASS、不宣布 P3.0 Design Freeze、不启动 D05/P3.1
- 依据：架构师《P3.0 架构治理 — Task Registry v1.3 依赖核验与解阻裁决》与《P3.0-D03 正式执行任务书》（2026-12-18）；D01-R2.3 PASS、D02-R1.4 PASS（2026-12-18 正式复审）、ADR-P3-003 Accepted

## 1. 交付物与文件核验

| 交付物 | 字节数 | 行数 | SHA-256 |
|---|---:|---:|---|
| `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（D03 v1.0 设计文档） | 135822 | 1128 | `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7` |
| `docs/p3/P3_0_TASK_REGISTRY_v1.4.md`（任务登记 v1.4；v1.3 原文件保留，未覆盖） | 12311 | 70 | `29A97DF66DCD25BBA10941C60779159888E15007B1FFB5AD3C82821C8983877A` |

- 历史版本文件（`P3_0_TASK_REGISTRY.md` v1.3、D01/D04/D02 历史版本、P3 历史回执）全部保留，未覆盖、未改名。
- 本回执自身不嵌入自身哈希；复审时以文件实际内容为准。

## 2. 交付范围与任务书逐项对照

### 2.1 任务书硬要求对照

| 编号 | 任务书要求 | D03 设计落点 | 验收要点/测试设计 |
|---|---|---|---|
| D03-A1 | 完整继承 D01-R2.3、D02-R1.4、ADR-P3-003 | §1（继承表）、§4.3（D02 消费）、§10（兼容性检查） | 不修改上游冻结模型/表/状态机/枚举；三表模型来自 ADR-P3-003；T-D03-I1～I15 |
| D03-A2 | 明确 M1 事实有效性与用户能力归属资格是两个独立维度 | §6.2（两轴分离与消费规则）、§6.4（两轴明细结构）、§9.2（序列化字段） | `evidence_items[]` 同时保留 `referenced_fact_validity`/`fact_valid_for_support` 与 `user_attribution_qualified`/`attribution_basis`/`support_limit_reason`；T-D03-P12、N18、N19、B6、B19、I7、I15 |
| D03-A3 | `unknown_fact_validity` 与 `user_attribution_qualified=true` 可同时成立，不能合并为单一“不支持”状态 | §6.2 第 4/5 条、§6.4、§9.2；`fact_validity_counts` 与 `attribution_qualified_counts` 分别计数 | 即使 `fact_valid_for_support=false`、`counts_as_capability_support=false`，用户归属字段仍独立 true 可见，不声称“无归属/用户能力不成立”；T-D03-P12/N19/B6/I7 |
| D03-A4 | 完整处理四种日期顺序状态（`definite_valid`/`indeterminate`/`open_ended`/`not_comparable`） | §6.5 四状态表（含 `date_order_reason`、允许消费、禁止推断）；§4.4 `date_context` 快照；§5.2 `date_context_digest` | `m3-rules-1.0` 判定不依赖日期但四状态完整保留/展示；`indeterminate` 不得断言先后、`open_ended` 不得补结束、`not_comparable` 不得推断/补日期、`end_unknown` 展示口径保留 D04；T-D03-P13/N20/B7/B20/I8 |
| D03-A5 | 冻结 M3 `input_fingerprint` 输入清单及确定性计算规则 | §5（5.1 canonical JSON + SHA-256；5.2 完整 `m3.input.v1` 对象；5.3 子摘要；5.4 排除字段；5.5 不变量） | 显式含 M1 `career_profile_revision_id`+`content_fingerprint`、`job_revision_id`+`content_hash`、`jd_analysis_id`+版本/schema/taxonomy+`content_digest`、`skill_taxonomy_version`、映射版本/`mapping_content_fingerprint`/`mapping_rule_version`/`mapping_set_status`/`catalog_snapshot_hash`/目录快照 schema + `requirements_resolution_digest`/`rejected_candidates_digest`/`catalog_skills_consumed_digest`、`rule_version`、`gap_consumer_version`、P2 引用状态两轴字段；T-D03-P1/P11/B11/B13/B16/B17/N10/N15/N28/N29/I1/I6/I10/I13 |
| D03-A6 | 保留 D02 未映射、驳回历史及有效映射之间的区别 | §4.3（三类概念分离冻结）、§4.4（快照完整保存 `requirements_resolution[]`/`rejected_candidates[]`）、§6.1（未解决 Requirement 只生成 `requirement_unresolved`，不猜技能） | `rejected_candidates[]` 完整字段（含 `mapped/rejected` 与 `ambiguous/rejected`、完整 `candidates_json`/`match_basis_json`/`reviewed_at`/`review_note`）；部分选择 `matched` + 历史并存；未解决不虚构技能差距；T-D03-P7～P10、N21、B8/B9/B18/B23、I2～I6/I14 |
| D03-A7 | 明确分析快照、历史复现和版本失效规则 | §7（7.1 版本/状态；7.2 历史复现；7.3 非破坏性版本失效/新鲜度） | 确认后只读冻结快照，不回查当前目录/P2；输入变化新增版本不原地修改；draft 确认失效 `409 analysis_input_stale`/`mapping_catalog_stale`；历史永不自动作废；T-D03-P11、N7～N12、B21/B22、I6/I9/I11/I12 |
| D03-A8 | 完整正向、反向、边界、并发及集成测试矩阵 | §11（11.1～11.5） | 94 个唯一测试 ID：正向 P15 / 反向 N29 / 边界 B23 / 并发 C12 / 集成 I15（§11.6 覆盖对照）；全部为待实施设计规格，**未执行** |

### 2.2 执行限制核对

| 限制 | 核对结果 |
|---|---|
| 不修改 D01、D02、P1、P2 冻结设计 | 未修改任何 D01/D02/P1/P2 文件或仓库代码；仅新增 `docs/p3/` 下 D03 交付文件与登记 v1.4 |
| 不创建 ORM 或 Migration `0007` | 未创建/修改任何 ORM、迁移、数据库模型；仅设计三张表与预计总数 30（16+9+2+3），迁移由 D05-G07 规划 |
| 不实现 HTTP API 或前端 | 未创建/修改 API 路由、前端源码、依赖、锁文件；§9 仅为契约草案，D05 最终冻结 |
| 不启动 D05 | 未开始 D05 设计；仅登记 `P3_0_TASK_REGISTRY_v1.4.md` 中 D05 为 QUEUED / WAITING FOR D03、D05-G01～G07 全部 OPEN |
| 不启动 P3.1 | 未创建/修改任何应用代码；P3.1 保持 LOCKED |
| 不执行 Git Add / Commit / Push | 未执行任何 Git 写操作；仅只读核验（见 §6） |
| 不修改历史版本、不覆盖历史 | D01/D04/D02 历史版本、`P3_0_TASK_REGISTRY.md` v1.3 等均保留；新增 v1.4 文件 |
| 不修改 ADR / D04 | 未修改 ADR-P3-001～011 文件与 `P3_ADR_INDEX.md`；未修改 D04 文件；M3 新增枚举/错误码待 D05 登记 D04 |

## 3. 关键设计摘要（便于复审定位）

### 3.1 三表模型与边界

1. `gap_analyses`：版本容器（作用域 `(career_profile_revision_id, jd_analysis_id)`，`version` 递增），保存 `status`（`draft`/`confirmed`/`superseded`）、`rule_version`、`gap_consumer_version`、`requirement_count`、`input_fingerprint`、不可变 `input_snapshot_json`、`summary_json`、`created_at`/`updated_at`/`confirmed_at`；局部唯一索引约束至多 1 个 `draft`、至多 1 个 `confirmed`。
2. `gap_analysis_items`：五值 `item_kind`（`no_gap`/`skill_gap`/`evidence_gap`/`info_unknown`/`requirement_unresolved`）；`target_skill_id` 仅未解决项为 NULL；`level_evaluation_json`、`evidence_summary_json`、`detail_json` 固定结构；每分析×Requirement×有效技能唯一 / 每分析×Requirement 未解决项唯一。
3. `gap_recommendations`：仅由非 `no_gap` 项确定性派生（`develop_skill_and_evidence`/`provide_supporting_evidence`/`declare_or_assess_skill`/`complete_skill_mapping`），`priority` 仅由 `requirement_type`+`importance` 确定；每 item 至多 1 条。
4. 不可变：items/recommendations 创建后不可 UPDATE/DELETE；`gap_analyses` 仅状态流转与 `updated_at`/`confirmed_at`；不存在 PATCH/DELETE 端点；外键全部 RESTRICT。
5. 不新增 `owner_id`/`created_by` 列：owner 范围经 `career_profile_revisions → career_profiles.owner_id` 派生并在服务端/Repository 过滤；D05-G01 冻结配置与端点矩阵。

### 3.2 输入与指纹

1. 生成只接受 `career_profile_revision_id` 与 `jd_analysis_id`；服务端按 `jd_analysis_id` 解析当前 active 映射版本，不接受客户端指定 `mapping_set_id`/`input_fingerprint`/`rule_version`/`owner_id`。
2. 目录新鲜度：在 `pg_advisory_xact_lock(hashtext('skill_catalog_governance'))` 内重算当前 active 目录快照哈希并与映射版本 `catalog_snapshot_hash` 比对；不一致 `409 mapping_catalog_stale`；一致则消费映射版本固化的 `catalog_snapshot_json`，不回查当前目录；`description` 不参与。
3. `input_snapshot_json`（`m3.input_snapshot.v1`）：M1 修订不可变引用（id+version+`content_fingerprint`）、P1 requirements+证据引用与 `jd_analysis_content_digest`、M2 映射版本标识+`catalog_snapshot_hash`+`catalog_snapshot_ref`+`catalog_skills_consumed[]`+完整 `requirements_resolution[]`+完整 `rejected_candidates[]`、全部 `p2_reference_states[]`（两轴派生字段）、全部 `date_context[]`。
4. `input_fingerprint = SHA-256(canonical_json(fingerprint_object))`，`fingerprint_object`（`m3.input.v1`，§5.2）显式包含 D01/D02 要求全部项；`reviewed_at`/行 UUID/时间戳/当前目录 description/owner 配置等不进入指纹（`reviewed_at` 保留在快照中）；`rejected_candidates_digest` 剔除 `reviewed_at`，保留 `review_note` 与完整 `candidates_json`/`match_basis_json`。

### 3.3 规则与判定

1. 阈值表（§6.3.1）：`required` 按 `importance`（critical 3/4、high 3/3、medium 2/2、low 1/1、unknown 2/2）；`preferred` 为 required 各维度减 1 下限 1（critical 2/3、high 2/2、medium 1/1、low 1/1、unknown 1/1）；`unspecified` 任意 importance 均为 1/1。理论/实践维度独立比较，无平均/加权/总分。
2. 等级来源优先级（按维度独立）：`manual_review` > `rule_based` > `self_declared` 评价 > `profile_skills.self_assessed_*`；NULL 为未知，不 `COALESCE` 为 0；候选值全部记录，不做最大/平均。
3. 证据：`supporting_count` 仅统计 `counts_as_capability_support=true`；`sufficient = supporting_count >= 1`；`total_evidence_count`/`fact_validity_counts`/`attribution_qualified_counts`/`support_limit_reason_counts` 分别保存；`evidence_items[]` 逐条保留全部两轴字段。
4. 分类决策顺序（§6.6）：无声明 → `info_unknown`；任一维度 `below` → `skill_gap`；无 below 但任一 `unknown` → `info_unknown`；两维 `met` 且证据不足 → `evidence_gap`；两维 `met` 且证据足 → `no_gap`。未解决 Requirement → 仅 `requirement_unresolved`。
5. 建议派生（§6.7）与 `summary_json` 恒等式（§6.8）均冻结；不产生总分/百分比/加权就绪度。

### 3.4 快照、历史与失效

1. 已确认分析不可变；输入变化生成新版本（同作用域 version+1 或新作用域 version=1），历史永久保留。
2. 历史读取只用冻结快照 + 不可变引用（M1 修订/ P1 分析/ M2 映射版本及目录快照），不回查当前 `skill_catalog` 或当前 P2 状态；外部目录/P2/映射版本/规则变化不影响历史指纹/items/结论。
3. 确认校验：画像 active、修订当前 confirmed、JD Analysis confirmed、映射版本仍 active/当前、目录新鲜、P2 状态/规则版本与快照一致；否则返回 `409 analysis_input_not_confirmed` / `analysis_input_stale` / `mapping_catalog_stale` / `mapping_not_ready` / `profile_archived`，不改变状态。
4. `freshness` 是可选、只读、非存储派生提示，不构成作废；D05 决定是否默认暴露（U-01）。

### 3.5 并发、幂等与错误码

1. 唯一锁顺序（§8.4）：`pg_advisory_xact_lock(skill_catalog_governance)` → `career_profiles`（FOR SHARE）→ `career_profile_revisions`（FOR SHARE）→ `jd_analyses`（FOR SHARE）→ `jd_skill_mapping_sets`（按 version ASC，FOR SHARE）→ `gap_analyses`（作用域内 version ASC，FOR UPDATE）→ P2 当前状态读取。与 D01/M2 锁序无逆向环。
2. 幂等：生成/确认必须带 `Idempotency-Key`，复用 `idempotency_records`；operation 建议名 `gap_analyses:create`、`gap_analyses.confirm:{gap_analysis_id}`；同 key 同 hash 重放原成功响应（优先于当前状态/输入校验）；同 key 不同 hash `409 idempotency_conflict`；与业务写同事务原子提交/回滚。
3. M3 建议错误码（D05-G04 最终冻结并登记 D04）：`404 gap_analysis_not_found`/`profile_revision_not_found`/`analysis_not_found`；`409 invalid_state_transition`/`profile_archived`/`profile_revision_superseded`/`analysis_superseded`/`analysis_input_not_confirmed`/`analysis_input_stale`/`mapping_not_ready`/`mapping_catalog_stale`/`idempotency_conflict`；`422 validation_error`/`analysis_integrity_error`；`503 database_unavailable`。

## 4. 与 D05-G01～G07 的关系（状态全部保持 OPEN）

- D03 交付不关闭任何 D05 缺口；`P3_0_TASK_REGISTRY_v1.4.md` 中 D05-G01～G07 仍全部 `OPEN`，D05 仍 `QUEUED / WAITING FOR D03`。
- D03 提供的衔接：G01（M3 归属派生/公开 Schema 禁客户端归属字段）；G02（§5 冻结 `input_fingerprint` 完整清单/算法、两轴并存序列化）；G03（§8 operation 建议名、唯一锁顺序、幂等/并发矩阵）；G04（§9.4 M3 错误码建议与验证顺序）；G05（只读消费 M1 评价、不新建来源、不自动升级）；G06（§6.5 四状态消费规则）；G07（M3 三表不可变/无 DELETE/RESTRICT/快照历史保留、纳入导出/清除影响分析；预计业务表 30 张由 D05 迁移规划）。
- 上述衔接不改变 D05-G01～G07 的关闭责任与判据；D05 启动前仍须获得 D03 冻结后的正式授权。

## 5. 假设、未决与设计决策提案（摘要）

完整内容见设计文档 §12。需架构师复审确认的关键点：

| 编号 | 事项 |
|---|---|
| A-01 / U-07 | D02 冻结下 draft JD Analysis 无 active 映射，M3 无法预览；当前临时预览路径为 draft 画像修订 + confirmed JD Analysis + active 映射；若需 draft JD Analysis 预览须独立 D02/D03 设计变更 |
| A-02 | M3 不新增 `owner_id`/`created_by`，owner 由画像修订派生；D05-G01 冻结配置/端点矩阵（若需物化 owner 列须设计变更） |
| A-03 / U-03 | §6.3.1 阈值表作为 `m3-rules-1.0` 的确定性规则选择，提交架构师/PO 确认；调整需新 `rule_version` |
| A-04 | M1 `rule_based` 评价规则内容/版本仍由 D05-G05 落地；D03 仅冻结 M3 消费优先级与不升级边界 |
| A-05 | `m3-rules-1.0` 判定不依赖经历先后；四状态完整保存/展示；未来时间依赖规则须新 `rule_version` 并按 §6.5 定义 |
| U-01 | `freshness` 是否默认暴露及查询参数由 D05 冻结 |
| U-02 | M3 错误码最终名由 D05-G04 冻结并登记 D04 |
| U-04 | D05-G01～G07 保持 OPEN，由 D05 关闭 |
| U-05 | 是否新增 ADR-P3-012（M2/M3 严格确定性、无 LLM）由架构师/PO 决定；当前未改 ADR |
| U-06 | M3 分页/响应包裹/大小上限由 D05 冻结，不影响 §4～§7 语义 |
| A-07 / U-07 | M3 三表纳入 D05-G07 个人数据导出/历史保留/受控清除影响分析；P3.0 不实现导出/清除端点 |

## 6. 静态自检与只读核验

- 已做静态一致性检查：章节结构（0–13 节）、章节引用、三表字段/约束/索引、快照与指纹对象字段一一对应、D02 字段清单（`mapping_set_id`/`mapping_set_version`/`mapping_set_status`/`mapping_content_fingerprint`/`mapping_rule_version`/`skill_taxonomy_version`/`catalog_snapshot_hash`/`catalog_snapshot_schema_version`/`gap_consumer_version`/`jd_analysis_taxonomy_version`）、五值 `item_kind`、四状态日期枚举、错误码与测试 ID 唯一性（94 个）。
- 未执行：编译、Lint、类型检查、单元/集成/并发/契约测试、DB CHECK/约束验证、ORM/Migration/API 启动、PostgreSQL 操作、Git 写操作；**测试设计未执行、未声称通过**。
- 只读核验命令（本轮）：`git rev-parse HEAD`、`git branch --show-current`、`git status --porcelain -- docs/p3`、`Get-FileHash -Algorithm SHA256`；结果见交付时说明。
- 未提交密钥、真实简历、真实工作/面试记录；测试仅规划合成数据与 `workbench_test`（未来实施阶段）。

## 7. 本轮新增/修改文件清单

| 文件 | 操作 | 说明 |
|---|---|---|
| `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md` | 新增 | D03 v1.0 设计文档（135822 bytes，1128 行） |
| `docs/p3/P3_0_D03_REVIEW_SUBMISSION.md` | 新增 | 本回执 |
| `docs/p3/P3_0_TASK_REGISTRY_v1.4.md` | 新增 | 任务登记 v1.4（同步 D02 PASS / D03 AUTHORIZED / D05 QUEUED；保留 v1.3 原文件） |

未修改：D01/D04/D02 各版本设计文档、P1/P2 文档、ADR 文件、`P3_ADR_INDEX.md`、`P3_0_TASK_REGISTRY.md` v1.3、迁移与应用代码、前端源码/依赖/锁文件、历史回执。

## 8. 复审请求

请架构师复审 `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（重点 §3 三表、§4.3 三类概念分离、§4.4 快照、§5 指纹、§6.2 两轴、§6.3–§6.8 规则、§6.5 日期状态、§7 历史复现、§8 并发/幂等、§11 测试矩阵、§12 假设/未决），并确认：

1. D03 v1.0 是否接受为 D03 最新版本，是否 PASS；
2. §12.2 的 U-01～U-07 处理是否符合预期；尤其 A-01（draft JD Analysis 预览受 D02 约束）、A-03（阈值表需 PO/产品确认）、U-05（是否新增 ADR-P3-012）；
3. 是否允许进入 D05 正式执行（须 D03 冻结且另行授权）；在收到裁决前，本 Agent 停止，不启动 D05、P3.1，不自行宣布 PASS/Design Freeze。

> 本回执为 P3.0-D03 首版交付，等待架构师 D03 复审；不构成 D05/P3.1 或 P3.0 Design Freeze 的授权。