# P3.0-D05 — API Contract & Implementation Design 复审回执（Review Submission）

- 回执版本：D05 v1.0（首版交付回执）
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅实施设计；本轮只执行 D05）
- 执行角色：Coding Agent
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（16 张业务表，`workbench_test`）
- 当前状态：**D05 AUTHORIZED / IN PROGRESS**；D05 v1.0 已交付，**等待架构师 D05 正式复审**；D05-G01～G07 仍为 **OPEN**（本回执提交关闭证据，不自行 CLOSED）；不宣布 D05 PASS、不宣布 P3.0 Design Freeze、不启动 P3.1
- 授权依据：PO 正式授权（2026-12-18，本会话转达）、《P3.0-D05 — API Contract & Implementation Design》正式启动任务书；D01-R2.3/D02-R1.4/D03 v1.0/D04-R2.3 均已 PASS；P3.0 Design Freeze 授权推进但门禁未完成；P3.1 PO 已授权但保持 LOCKED
- 本回执不构成 D05 PASS/Design Freeze/P3.1 启动授权；不修改 D01～D04、P1/P2、ADR 或历史版本。

## 1. 交付物与文件核验

| 交付物 | 操作 | 字节数 | 行数 | SHA-256 |
|---|---|---:|---:|---|
| `docs/p3/P3_IMPLEMENTATION_PLAN.md`（D05 v1.0 实施设计） | 新增 | 198438 | 1281 | `6C1569B0478651D8599BFF3211D7A18211084FA4322A6FBDD70DFF1B24F8FA6E` |
| `docs/p3/P3_0_TASK_REGISTRY_v1.5.md`（任务登记 v1.5；v1.4 与 v1.3 原文件保留） | 新增 | 15431 | 111 | `F732B7BA8F4CD240237C3B3AC70826790F623CF65AD27EAA2513B7CDC07E3037` |
| `docs/p3/P3_0_D05_REVIEW_SUBMISSION.md`（本回执） | 新增 | — | — | 本回执不自嵌自身哈希；复审以实际文件为准 |

- 保留未覆盖且哈希与交接一致的上游文件：
  - `P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`（129284 bytes，SHA-256 `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E`）
  - `P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`（173153 bytes，SHA-256 `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F`）
  - `P3_M3_GAP_ANALYSIS_DESIGN.md`（135822 bytes，SHA-256 `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7`）
  - `P3_FRONTEND_ZH_CN_I18N_R2.3.md`（102043 bytes，SHA-256 `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C`）
  - `P3_0_TASK_REGISTRY_v1.4.md`（12311 bytes，SHA-256 `29A97DF66DCD25BBA10941C60779159888E15007B1FFB5AD3C82821C8983877A`）
- 未修改：D01/D02/D03/D04 全部通过/历史版本、D03 交付稿/回执、P1/P2 文档、ADR 文件、`P3_ADR_INDEX.md`、`P3_0_TASK_REGISTRY.md` v1.3 与 v1.4、历史回执、源码/依赖/锁文件、迁移文件。

## 2. 本轮范围与任务书逐项对照

### 2.1 D05 特别强制要求

| # | 任务书要求 | D05 交付落点 | 核对结果（设计层面） |
|---|---|---|---|
| 1 | 承接 D01-R2.3、D02-R1.4、D03 v1.0、D04-R2.3 全部冻结契约 | 计划 §1～§11；§15.2；回执 §4 | 未修改上游；API/表/规则/阈值/日期/错误映射均承接；差异仅登记（§11.2），不擅改 |
| 2 | 预计 30 张业务表，迁移必须有精确表集合断言 | 计划 §10.1～§10.3、§10.5、§10.9 | 16（P1/P2）+9（M1）+2（M2）+3（M3）=30；0007/0008/0009 逐表枚举与精确集合断言设计；head=0009 |
| 3 | 只允许 `workbench_test` 作为未来测试数据库 | 计划 §10.1、§10.5、§12.2、§13.3 | 迁移测试及所有 DB 测试只连 `workbench_test`；env.py 统一守卫不变 |
| 4 | 不得复用/改写 `t1_6b_upgrade_head=True` 专用迁移入口 | 计划 §10.1、§10.5、T-D05-G07-P06 | P3 不使用/不设置该 marker；不改 env.py 目标守卫/分支；测试用统一 guarded helper |
| 5 | D03 的 `m3-rules-1.0` 阈值不得擅自修改 | 计划 §2.1 I-05、§8.4、§9.5、§11 E-01 | 只引用/消费 D03 冻结阈值/优先级，不改阈值表/规则版本；未来改动须新 `rule_version` |
| 6 | M3 三张表必须纳入 G07 个人数据治理 | 计划 §10.6～§10.8、§10.9 | 导出范围含 M3 三表；历史保留；受控清除按 owner 删除 M3 依赖图并明确 RESTRICT/P2 边界 |
| 7 | 补齐此前 C1～C4 四项非阻断性架构修正 | 计划 §11.1、§14 D05-Q01 | 按仓库/源评审材料唯一可核验的 P2 API R2.3 §5.3 C1～C4 承接并加入 G07 不回归约束；若架构师指其他编号，需提供原文（D05-Q01） |
| 8 | 核实 M1 同来源评价记录的唯一性及选择规则 | 计划 §8.3、§8.6 | `UNIQUE(profile_skill_id, assessment_origin)` 最终裁决；请求层/服务层生成；重复 fail-closed；D03 优先级逐维首个非 NULL、候选全部保留；详见 §4 |

### 2.2 D05 禁止事项核对

| 限制 | 核对结果 |
|---|---|
| 不创建实际 ORM | 未创建/修改 ORM 或实体代码；§13 仅 P3.1 计划 |
| 不创建 Migration 0007 / 不执行数据库迁移 | 仅 §10 规划 0007–0009；未创建迁移文件；未连接数据库/未执行迁移 |
| 不启动实际 HTTP API 或前端开发 | 未创建路由/API 客户端/前端代码；仅冻结契约与 P3.1 计划 |
| 不修改 D01～D04 已通过设计、不修改 P1/P2 冻结契约 | 上游文件哈希与交接一致；未修改任何上游文档/ADR/索引 |
| 不执行 Git Add、Commit、Push | 只读 git 核验；未执行任何 Git 写操作 |
| 不提前启动 P3.1 | P3.1 保持 PO AUTHORIZED / LOCKED；本轮未启动 P3.1 工作 |

## 3. D05-G01～G07 关闭证据摘要（状态全部保持 OPEN，待架构师逐项复核）

| 缺口 | D05 设计证据（计划章节） | 验收测试设计 | 本轮交付状态 |
|---|---|---|---|
| D05-G01 | §2.3 D05-A01/A10；§4.1 归属/配置（`p3_owner_id`/`P3_OWNER_ID`/默认 `local-workspace`）；§4.2 全端点隔离矩阵；§4.3 Repository 约束；§11 差异 | §4.4（15 项） | 证据已交付，**OPEN — 待架构师逐项复核** |
| D05-G02 | §5.1 共同规范化；§5.2 M1 精确指纹对象；§5.3 M2 三指纹与重算；§5.4 M3 快照/fingerprint/子摘要；§5.5 重算对照表 | §5.6（18 项） | **OPEN — 待复核** |
| D05-G03 | §6.1 全局锁顺序（advisory→profile→revision→jd_analysis→mapping sets→mapping rows→gap analyses）；§6.2 归档门控；§6.3 P3 operation 白名单；§6.4 request_hash；§6.5 端点事务步骤（M1/M2/M3）；§6.6 提交不确定；§6.7 并发矩阵 | §6.8（21 项） | **OPEN — 待复核** |
| D05-G04 | §7.1 校验层级/优先级；§7.2 端点校验矩阵；§7.3 错误码总表；§7.4 D04 中文映射（含 P1/P2 完整目录文案）；§7.5 前端展示对接；§7.6 D04 枚举组登记 | §7.7（11 项） | **OPEN — 待复核** |
| D05-G05 | §8.1 来源权限矩阵；§8.2 自评/人工/规则生成规则；§8.3 同来源唯一性与选择规则；§8.4 `RuleAssessmentService` 内部通道与 `m1-assessments-1.0`；§8.5 P2 信任边界 | §8.6（15 项） | **OPEN — 待复核** |
| D05-G06 | §9.1 API 字段外形；§9.2 写入校验顺序；§9.3 四状态算法；§9.4 D04 formatter 对接；§9.5 M3 消费四状态 | §9.6（13 项） | **OPEN — 待复核** |
| D05-G07 | §10.1 迁移原则/env 守卫；§10.2 30 表分配；§10.3 0007/0008/0009 DDL 实现约束；§10.4 种子边界；§10.5 迁移测试/旧测试兼容；§10.6 导出；§10.7 保留；§10.8 受控清除；§11 C1～C4 | §10.9（18 项） | **OPEN — 待复核** |

- 合计 D05 设计测试 **111 项**（G01 15、G02 18、G03 21、G04 11、G05 15、G06 13、G07 18；按文件扫描唯一 ID 统计），全部为待实施设计规格，**未执行、未声称通过**。
- 上述状态按 PO 治理要求保持 OPEN；只有架构师逐项复核后才能 CLOSED；本回执不自行关闭任何缺口。

## 4. 关键设计摘要与需复审确认的 D05 提案

### 4.1 关键设计摘要

1. **owner 与隔离**：`career_profiles.owner_id` 为唯一归属列；M1 直接/派生过滤，M3 经 revision→profile 派生过滤，跨 owner 统一 404；owner 配置 `p3_owner_id`（env `P3_OWNER_ID`）默认 `local-workspace`，仅服务端使用，响应不返回 `owner_id`，客户端字段 422；配置变更不迁移旧数据。`skill_catalog` 与 M2 表无 owner 列，是工作区共享资源（不宣称为多租户隔离），P1/P2 完全不变。
2. **API 面**：M1 8 个端点（画像 create/list/get/patch、修订 create/list/get/confirm）、M2 10 个端点（目录 5 + 映射 5，路径沿用 D02 草案）、M3 7 个端点（generate/confirm/list/detail/items/recommendations/snapshot）；全部 `extra=forbid`、状态化写必须 `Idempotency-Key`、公开响应不返回完整个人正文（写响应为摘要，完整内容仅 GET 详情/快照）；无 P3 DELETE/PUT/导出/清除端点。
3. **指纹**：M1 `content_fingerprint` 精确对象/子行排序按 D01 §9.1 补全；M2 `catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint` 按 D02 既有定义与重算时机；M3 `input_snapshot_json`/`input_fingerprint`/五个子摘要严格按 D03 §4.4/§5；三模块统一 canonical JSON+SHA-256，禁止复用 M1 指纹为 M3 指纹；M1 生成时、M2 生成/审核/确认、M3 生成/确认重算规则见 §5.5。
4. **锁/幂等/并发**：全模块部分序 `advisory → career_profiles → career_profile_revisions → jd_analyses → jd_skill_mapping_sets → jd_requirement_skill_mappings → gap_analyses`（各模块按需跳过）；P3 13 个 operation 登记；幂等预查锁外、第一把锁内复核、重放优先于领域/归档/状态校验、同事务 ledger；端点事务步骤严格按 D01/D02/D03；并发矩阵覆盖 generate/confirm/review、归档、目录、M1/M2/M3 交错；提交不确定不补失败 ledger。
5. **错误/D04**：P3 新错误码与继承可达码逐项映射到 D04 中文安全文案；补充 D04 `errors.codes` 新增键集合与 D04 枚举组登记（P3.1 前端实施同步，D04 文件本轮不改）；P1/P2 错误码完整目录保留，不重命名/不改状态码；`details` 仅白名单、不回显用户正文。
6. **评价来源**：公开 Schema 不出现 `assessment_origin`/`rule_version`/`system_verified`；`self_declared` 由服务端从 `profile_skills.self_assessed_*` 自动派生；`manual_review` 仅在修订创建内显式动作生成；`rule_based` 仅内部 `RuleAssessmentService` 生成（无公开路由/无 OpenAPI 路径），rule_version=`m1-assessments-1.0`；同来源唯一性由 `UNIQUE(profile_skill_id, assessment_origin)` 最终裁决；重复数据 fail-closed；跨来源逐维优先级/候选全留按 D03。
7. **日期**：业务 DATE API 采用平级 `date`+`precision`（输出规范 `YYYY-MM-DD`，month 保留精度且为当月 01 日）；输入只接受完整 `YYYY-MM-DD`（month 日必须 01）；服务端强制年份 1000–9999（`date_year_out_of_range`）、pair/current 校验、区间三值顺序（`date_order_invalid`）；教育/工作输出 `date_order_status`/`date_order_reason`，职业目标无顺序字段；四状态完整进入 M3 快照与历史；D04 formatter/文案对接按 D04 §8。
8. **G07**：规划 `0007_p3_career_profile`（M1 9 表）→`0008_p3_skill_mapping`（M2 2 表）→`0009_p3_gap_analysis`（M3 3 表）；head=0009/精确 30 业务表；手写迁移、应用侧默认值、枚举 VARCHAR+CHECK、FK RESTRICT、env.py 只追加实体导入、守卫不变、不复用 t1_6b；种子不在迁移内；P2 迁移测试需做不删断言兼容重构；导出/历史保留/受控清除给出正式设计结论（P3.0 不实现端点），导出含 M3 三表，清除按 owner 全量 P3 个人图显式顺序删除、不动 P1/P2/M2/目录、禁静默级联、失败整事务回滚、备份/审计/残余风险说明。

### 4.2 需架构师复审确认的 D05 提案（计划 §2.3/§14）

| 编号 | 事项 | D05 当前冻结提案 |
|---|---|---|
| D05-A01 | owner 配置名/默认值 | `p3_owner_id` / `P3_OWNER_ID` / 默认 `local-workspace`；非空、≤100、无首尾空白/控制字符，非法启动失败 |
| D05-A02 | `rule_based` 内部规则内容/版本 | `m1-assessments-1.0`：逐维镜像用户显式自评声明，不读证据/P2/时间/目录、不升级；两维均 NULL 不插行 |
| D05-A03 | 日期 API 外形/输入格式 | 平级 date+precision；输入仅完整 `YYYY-MM-DD`，month 必须日为 01；输出带顺序状态/原因（目标除外） |
| D05-A04 | M3 freshness | 默认不暴露；仅详情 `include_freshness=true` 可选只读派生；列表不返回；不落库/不作废 |
| D05-A05 | M3 分页/包裹 | 列表/items `{items,limit,offset}`；limit 1..200 默认 50；详情 items 分页；独立 items/recommendations/snapshot 端点 |
| D05-A06 | 同来源评价唯一性/选择 | DB 唯一约束最终；请求层/服务层生成；重复 fail-closed；逐维首个非 NULL；候选全留 |
| D05-A07 | 缺失/超长 Idempotency-Key 状态码 | P3 缺失/空白→422 validation_error；超 128→422 idempotency_key_invalid；P1/P2 原行为保持 |
| D05-A08 | C1～C4 承接 | 以仓库唯一可核验 P2 API R2.3 §5.3 C1～C4 承接；如指其他编号需补充原文 |
| D05-A09 | D03 确认校验顺序差异 | 采用 D03 §8.2 编号顺序；§9.4 末句概括不采用；登记 E-01 建议勘误 |
| D05-A10 | 响应 owner_id | P3 响应不返回 owner_id；客户端禁传 |
| D05-A11 | P3 列表分页 | 统一 `{items,limit,offset}`，不新增 total；默认 50/上限 200 |
| D05-A12 | 写响应最小化 | 写接口仅返回摘要 DTO；个人正文仅 GET 详情/快照；幂等 response_json 仅存摘要 |

### 4.3 上游差异/C1～C4 说明（不修改上游）

- **E-01**：D03 §8.2 与 §9.4 末句确认校验顺序表述不同；D05 采用 §8.2（明示不得改变顺序/边界），建议架构师对 §9.4 末句勘误；如裁定相反，需 D03 新版本并同步 D05。
- **E-02**：缺失 Idempotency-Key 的 400（P1/P2 既有）与 422（D02/D03 P3）差异；D05 按模块保留，P3 新端点使用 422。
- **E-03**：`skill_not_found`/`evidence_not_found`/`contribution_not_found` 在直接资源（404）与 M1 引用上下文（422）的 HTTP 差异；按上下文保留，D04 只按 code 映射文案。
- **E-04/E-05/E-06/E-07**：见计划 §11.2（D02/D03 字段最终版采用、D04 目录同步、D05 冻结 freshness/分页/ADR-012 不决定、catalog GET/q 语义）。
- **C1～C4**：见计划 §11.1；经验证仓库/源材料唯一可核验 C1～C4 为 P2 API R2.3 §5.3 上传四项（对账活跃保护、配额派生、提交不确定、单缓冲读取）；D05 核对不回归并纳入 G07 约束/测试；若架构师所指其他四项，见回执 §5 问题 5。

## 5. 请架构师复审与确认事项

1. 是否接受 `docs/p3/P3_IMPLEMENTATION_PLAN.md` 为 D05 最新交付版本，并给出 D05 PASS/整改项？
2. 是否接受 §4.2 D05-A01～A12 冻结提案；尤其请确认 D05-A02（`m1-assessments-1.0` 保守镜像）、D05-A03（日期输入仅完整 `YYYY-MM-DD`）、D05-A07（P3 缺失 key 422，P1/P2 保持原行为）、D05-A08（C1～C4 来源）、D05-A09（采用 D03 §8.2 顺序）。
3. 是否逐项确认/关闭 D05-G01～G07？本回执保持全部 OPEN，等待架构师逐项复核；未 CLOSED 前不进入 Freeze。
4. 是否接受 E-01 的 D05 采用口径（采用 D03 §8.2），或要求 D03 勘误/新版本后调整 D05？
5. 若任务书“C1～C4”指 P2 上传四项以外的修正，请提供原文；如需补充，D05 将以新修订版本（不覆盖 v1.0）整改后再提交。
6. D05 PASS 且 D05-G01～G07 CLOSED 后，请按 PO 授权与架构师治理流程完成：ADR 归档/接受状态核验、架构师最终一致性审查、PO 与架构师正式确认 P3.0 Design Freeze（当前 P3.0 Design Freeze 仍为 CONDITIONAL，未宣布）；P3.1 PO 授权在 Freeze 正式通过后生效，无需重复申请，当前仍 LOCKED。

## 6. 静态自检与只读核验

- 已做设计自检：章节结构 §1～§15；端点总表 25 个（M1 8 + M2 10 + M3 7）与各章一致；D05-G01～G07 均有章节/证据/测试；30 表分配与 D01/D02/D03 表数一致；测试 ID 唯一性扫描 111 项（G01 15、G02 18、G03 21、G04 11、G05 15、G06 13、G07 18），无重复定义；D04 错误码/枚举登记覆盖 P3 新码；锁顺序与 §6.5 端点步骤/§6.7 矩阵一致；m3-rules-1.0 阈值未改；M3 三表纳入 G07。
- 只读核验命令（本轮实际执行）：`git rev-parse HEAD`、`git status --porcelain -- docs/p3`、`git diff --stat`、`git diff --cached --stat`、`Get-FileHash -Algorithm SHA256`（上游/交付文件）、文件字节/行数统计。结果：HEAD=`7e0a9bc7...`；tracked/staged diff 为空；`docs/p3/` 为未跟踪设计目录（含新增 D05 文件）；上游 D01～D04/D03 交付物/Registry v1.4 哈希与交接一致；交付文件哈希见 §1。
- **未执行**：编译、Lint、类型检查、单元/集成/并发/契约/迁移测试、DB CHECK/约束验证、ORM/Migration/API 启动、PostgreSQL 连接/操作、Git 写操作。**全部测试设计未执行、未声称通过**。
- 未提交密钥、真实简历、真实工作/面试记录；全部测试设计使用合成数据/`workbench_test`（未来实施阶段）。

## 7. 本轮新增/修改文件清单

| 文件 | 操作 | 说明 |
|---|---|---|
| `docs/p3/P3_IMPLEMENTATION_PLAN.md` | 新增 | D05 v1.0 实施设计（198438 bytes，1281 行；SHA-256 `6C1569B0478651D8599BFF3211D7A18211084FA4322A6FBDD70DFF1B24F8FA6E`） |
| `docs/p3/P3_0_TASK_REGISTRY_v1.5.md` | 新增 | 任务登记 v1.5（15431 bytes，111 行；SHA-256 `F732B7BA8F4CD240237C3B3AC70826790F623CF65AD27EAA2513B7CDC07E3037`） |
| `docs/p3/P3_0_D05_REVIEW_SUBMISSION.md` | 新增 | 本回执 |

- 未修改：D01～D04 设计/历史版本与回执、P1/P2 文档、ADR、`P3_ADR_INDEX.md`、`P3_0_TASK_REGISTRY.md` v1.3、`P3_0_TASK_REGISTRY_v1.4.md`、迁移/应用/前端代码、依赖/锁文件。

## 8. D05 交付后状态

- D05：AUTHORIZED / IN PROGRESS — v1.0 已交付，等待架构师正式复审（不自行宣布 PASS）。
- D05-G01～G07：全部 OPEN — 待架构师逐项复核。
- P3.0 Design Freeze：CONDITIONAL — PO 已授权推进，但 D05 未 PASS、G 缺口未 CLOSED、ADR 核验/最终一致性审查/PO+架构师确认未完成；当前不宣布 Freeze。
- P3.1 Coding：PO AUTHORIZED / LOCKED — 授权已记录，Freeze 正式通过后生效，无需重复申请；当前保持 LOCKED。
- 本轮只执行 D05；Coding Agent 交付后停止，不启动其他阶段。

