# P3.0-D01-R2.3 — M1 Career Profile 数据模型设计（R2.3 定向修订稿）

- 任务：P3.0-D01（M1 Career Profile Data Model）— **R2.3 定向修订稿（DRAFT FOR ARCHITECT R2.3 REVIEW）**
- 日期：2026-12-18
- 阶段：P3.0 Architecture & Design（仅设计文档；P3.1 编码授权未授予）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：Migration `0006`（16 张业务表）
- 审查轮次：R1（CONDITIONAL PASS）→ R2（FAIL）→ R2.1（FAIL）→ R2.2（FAIL，架构师 2026-12-18 R2.2 定向复审）→ 本文件为 **R2.3 定向修订稿**。R1、R2、R2.1、R2.2 文件均**原样保留为审查历史**，不覆盖。
  - 历史文件：`docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md`（R1）、`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.md`（R2）、`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.1.md`（R2.1）、`docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.2.md`（R2.2）。
- 修订依据：System Architect《P3.0 Architecture Review — R2.2 定向复审》§二、§四、§七：关闭 D01-R2.2-F15（P1，未知工程事实状态缺少限制原因）、D01-R2.2-F16（P1，业务 DATE 年份范围与 D04 不一致）。R2.2 已通过的 F11～F14 结论保持不变，不重新开启九表结构或既有裁决。
- 架构决策引用：ADR-P3-001、002、003、005、006、007、008、009、011（状态见 `docs/p3/P3_ADR_INDEX.md`；ADR-P3-007～011 保持 Proposed，待 PO 正式接受记录核验）

## 1. 修订记录

### 1.1 R1 → R2（保留）

| 整改项 | R1 问题 | R2 处理 | 对应章节 |
|---|---|---|---|
| D01-F01 | E0–E4 序数分级隐含"来源越高越可信/可升级"，混同工程事实验证与用户能力证明 | 废除 E0–E4 序数分级；改为**非序数双轴模型**（证据通道 + 引用事实的 P2 验证状态）；禁止任何来源语义升级；明确工程证据 `system_verified` 只验证工程事实、不证明用户能力 | §6、§5.9 |
| D01-F02 | 要求理论/实践至少一项非空，未知等级声明被阻塞；两维度定义不充分 | 理论、实践分别给出 0–4 语义锚点；允许两项均为 NULL 的"未知等级技能声明"；删除两处 at-least-one CHECK；明确 NULL≠0 | §7、§5.7、§5.8 |
| D01-F03 | 父版本归属、跨修订引用、归档门控、并发控制不完整 | 新增父版本同画像/早期版本校验、跨修订引用校验矩阵、完整归档写入门控表、锁顺序/并发矩阵/幂等与 `updated_at` 单调规则 | §8、§12 |
| D01-F04 | M1 修订指纹与 M3 分析输入指纹职责未分清（O-06 未决） | 新增指纹职责划分：M1 `content_fingerprint` 仅覆盖 M1 修订快照；M3 `input_fingerprint` 由 D03/M3 覆盖全部输入（含 taxonomy/mapping/规则/P2 状态），二者不互相替代 | §9、§8.5 |
| D01-F05 | 评价来源权限不清；日期精度含糊（月精度取 01 日未显式建模） | 新增评价来源创建权限矩阵（公开/内部通道）；日期引入精度模型（`DATE`+`day/month`+`is_current`+规范化 CHECK） | §11、§10、§5.3～§5.5 |
| O-01～O-07 | R1 遗留未决 | 原有处理；**R2.1 修订见 §1.2**（O-02/O-03 恢复既定裁决、O-05/O-01 范围收紧） | §17 |
| 结构约束 | — | **保留九表总体结构，不新增/不删减任何表**；仅调整既有表的列、CHECK、索引与语义 | §5 |

### 1.2 R2 → R2.1 定向修订（本次，逐项回应架构师 R2 复审）

| 复审项 | 严重度 | R2 问题 | R2.1 修正 | 对应章节 |
|---|---|---|---|---|
| O-02 决策冲突 | P0 | R2 擅自增加"每个 owner 至多一个 active 画像"部分唯一索引，改变已接受裁决 | **恢复既定裁决：允许同一 owner 多个 active 画像**；删除活动唯一约束及相关 `profile_conflict` 行为与测试 | §5.1、§8.3、§8.4、§17、§18 |
| O-03 决策冲突 | P0 | R2 改为禁止用户自建技能目录条目（仅 seed/curated_import），与"受控种子 + 用户自建"冲突 | **恢复既定裁决：受控种子 + 用户自建**；`origin IN ('seed','user_created')`；具体创建/审核/别名/重复处理流程由 D02 设计（D02-A 纳入 D02） | §5.6、§17、§20 |
| D01-R2-F06 | P0 | §6.2 未完整继承 P2 `source_type` 语义；`agent_reported` 与 `support_role=context` 禁止性规则未冻结 | 保留 P2 `source_type` 原始语义并在派生模型透传；`agent_reported` 即使工程事实 `system_verified` 也不能认定用户本人完成工作；`support_role=context` 只能作背景，不得直接计入技能充分性支持；不新增/不改 P2 证据模型；新增两组反向测试 | §6.2–§6.5、§5.9、§18.1 |
| D01-R2-F07 | P1 | 父版本默认选择（含"最近修订"）与禁止引用当前 draft、事务顺序冲突 | 冻结唯一父版本选择算法：显式 parent（同画像、version 更小、非 draft）> 当前 confirmed > 最新 superseded > NULL（绝不选 draft）；明确事务顺序：先选/校验 parent → version → supersede draft → 插入新修订；新增连续 draft 测试 | §8.1、§8.2、§8.4、§18.3 |
| D01-R2-F08 | P1 | month 精度规范化为 01 日与 `end_date >= start_date` 直接比较，误判跨精度先后 | 冻结 month 区间语义 `[当月首日, 当月末日]` 与三值判定（确定合法/确定非法/精度不足无法确定）；DB CHECK 仅拒绝确定非法；无法确定允许保存但标记 `indeterminate`、不得断言确定顺序；新增跨精度边界测试 | §5.3、§5.4、§10、§18.5 |
| D01-R2-F09 | P1 | 归档门控先于幂等重放，可能使已成功操作重放返回 409 | 冻结状态化写执行顺序：先查幂等记录——已完成且 hash 匹配直接重放原响应（不受后续归档影响）；同 key 不同 hash → `409 idempotency_conflict`；无记录的新写才依次执行领域校验/归档门控/版本令牌；幂等记录与业务写同事务原子提交 | §8.3、§8.4、§12、§18.3 |
| D01-R2-F10 | P1 | O-01/O-05 标记全部 CLOSED，弱化 D05 尚未完成的实施与个人数据治理责任 | O-01：D01 数据模型决策 CLOSED，D05 配置名/默认值/端点隔离实施契约仍 **OPEN**（D05-G01）；O-05：仅"P3.0 当前不提供物理删除及导出接口" CLOSED，个人数据导出/历史保留/受控清除边界仍 **OPEN**（D05-G07 完整承接，要求正式设计结论） | §17、§14、§20、任务登记 |

### 1.3 R2.1 → R2.2 定向修订（本次，逐项回应架构师 R2.1 复审）

| 复审项 | 严重度 | R2.1 问题 | R2.2 修正 | 对应章节 |
|---|---|---|---|---|
| **D01-R2.1-F11** | P0 | 统一公式 `counts_as_capability_support` 把 `git_metadata`、`system_verified` 等仅验证工程事实、不证明用户完成归属的来源判为 `true`，工程事实有效性与用户能力归属资格混为一个布尔值 | **拆分为两个独立派生概念并分别输出**：①`referenced_fact_validity`（工程事实有效性，仅 `engineering_record` 适用）+`fact_valid_for_support`；②`user_attribution_qualified` + `attribution_basis`（用户能力归属资格）。`counts_as_capability_support` 仅作为二者与 `support_role` 的显式组合结果，不得替代或合并两个概念；M3 必须分别消费两项资格。`git_metadata`/`system_verified`/`agent_reported` 一律 `user_attribution_qualified=false`；`user_uploaded`/`user_declared` 及用户侧通道才具备归属资格。新增四类必需反向测试（`git_metadata`、`system_verified`、`agent_reported`、`context` 分别配 `system_verified`），逐项断言事实有效性与归属资格 | §6.4、§6.5、§6.6、§9.2、§18.1 |
| **D01-R2.1-F12** | P1 | §8.3/§8.4 规定"写事务内先对画像行加锁"，§12 却把行锁放在领域校验/目录校验之后，同一事务存在两种锁顺序 | **统一唯一执行顺序**：①语法解析 + `request_hash` → ②幂等记录查询（已完成且 hash 匹配直接重放；hash 不同 `409 idempotency_conflict`）→ ③对目标画像行 `SELECT ... FOR UPDATE` 加锁并读取 `status`（锁内复核幂等记录）→ ④**持锁**执行领域引用校验、父版本选择、目录状态校验 → ⑤归档门控拒绝与版本令牌校验（读状态时只记录不拒绝，维持"字段错误优先于归档错误"）→ ⑥业务写入 + 幂等记录原子提交/回滚。§8.3、§8.4、§12 引用同一顺序，无第二种定义；创建画像无目标行锁，以幂等唯一约束兜底 | §8.3、§8.4、§12、§18.3 |
| **D01-R2.1-F13** | P1 | `date_order_status` 仅有 `definite_valid`/`definite_invalid`/`indeterminate`；`start_date=NULL`、`end_date=NULL 且 is_current=false`（结束未知）、`end_date=NULL 且 is_current=true`（至今）不属于三值比较结果 | 新增缺失日期状态：`date_order_status` 扩展为 `definite_valid` / `indeterminate` / `open_ended` / `not_comparable`（`definite_invalid` 仅作为校验拒绝结果，从不持久化/输出），并增加 `date_order_reason`（`missing_start` / `end_unknown` / `current_no_end` / `precision_overlap` / `NULL`）；冻结各缺失/至今情形的判定与优先级；要求 D05-G06 同时冻结 API 序列化与 M3 对全部状态的处理 | §5.3、§5.4、§10、§18.5；任务登记 D05-G06 |
| **D01-R2.1-F14** | P1（D02 前置） | 恢复 `user_created` 后未冻结作用域原则：全局共享目录、无创建者字段、`pending_review` 未定，D02 可能默认引入 D01 未定义字段/状态 | 在 D01 冻结作用域原则（不改九表结构）：P3.0 单用户工作区下 `skill_catalog` 为**工作区共享目录**（`seed` 与 `user_created` 同级共享），**不是**未来多用户隔离方案；`skill_catalog` 不新增创建者/归属列，未来多用户私有目录须独立 ADR/设计变更；目录 `status` 保持仅 `active`/`deprecated`，如需 `pending_review` 等审核状态必须提交 D01 设计变更并获批准；D02-A 必须明确作用域、创建/编辑/废弃权限、与 `seed` 冲突处理、未审核通过条目的隔离规则（未 `active` 不得被 M2 映射/M3 使用），且不得默认存在 D01 未定义字段或状态 | §5.6、§17 O-03、§20 A-01；任务登记 D02-A |

### 1.4 R2.2 → R2.3 定向修订（本次，逐项回应架构师 R2.2 复审）

| 复审项 | 严重度 | R2.2 问题 | R2.3 修正 | 对应章节 |
|---|---|---|---|---|
| **D01-R2.2-F15** | P1 | `referenced_fact_validity='unknown'` 时 `fact_valid_for_support=false`，但 `support_limit_reason` 优先级未覆盖该状态，可能出现 `user_attribution_qualified=true`、`fact_valid_for_support=false`、`counts_as_capability_support=false` 而 `support_limit_reason=NULL` | `support_limit_reason` 新增 **`unknown_fact_validity`**；冻结优先级：`context_only` → 归属限制（`agent_reported_not_user_attribution` / `git_metadata_no_user_attribution` / `system_verified_fact_only` / `unknown_source_not_attributed`）→ `evidence_rejected` → `evidence_stale` → `unknown_fact_validity` → `NULL`；明确 `unknown_fact_validity` 仅在 `referenced_fact_validity='unknown'` 且无更高优先级原因时输出，不覆盖用户归属资格展示；新增反向测试 `T-F01-N8`（用户归属为真 + 验证状态未知）与矩阵行 | §6.4、§6.5.2、§6.5.3、§18.1 |
| **D01-R2.2-F16** | P1 | D04-R2.2 冻结业务 DATE 年份 1000–9999，但 D01-R2.2 §5.3/§5.4/§5.5/§10 未定义年份上下界，后端可能保存前端判非法的日期，跨文档契约冲突 | **统一采用 1000–9999**：D01 对教育经历、工作经历、职业目标全部业务 DATE 字段明确年份边界（`start_date`/`end_date`/`target_date`）；DB CHECK 增加年份范围约束（`EXTRACT(YEAR FROM ...) BETWEEN 1000 AND 9999`，并沿用可等价 Service 校验 + 测试兜底的既有约定）；服务端写入校验按同一范围拒绝（422 `date_year_out_of_range`）；D05-G06 将年份边界纳入 API 输入校验与错误码契约；新增 `T-F05-B8` 跨层边界测试（0999 拒绝 / 1000 接受 / 9999 接受，且 D01 服务端与 D04 formatter 口径一致） | §5.3、§5.4、§5.5、§10 第 1/2/7 条、§18.5、§20 U-01；任务登记 D05-G06 |

> 保留 R1/R2/R2.1/R2.2 已通过部分：九表实体划分、容器/修订分离、技能声明与证据分表、双轴非序数证据模型、理论与实践独立等级、未知等级声明、M1/M3 指纹职责分离、P1/P2 复用边界、幂等复用 `idempotency_records`、命名与 SQLAlchemy 约定、O-02 多 active 画像、O-03 受控种子 + 用户自建、F06/F07/F08/F09 既有结论、F11（工程事实有效性与用户能力归属资格分离）、F12（唯一事务/锁顺序）、F13（缺失日期四种正常输出状态）、F14（用户自建目录作用域原则）。**本轮不重新开启上述架构问题**。

## 2. 交付文件清单（R2.3）

| 文件 | 说明 |
|---|---|
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md` | 本文件（D01-R2.3） |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.2.md` | R2.2，保留为审查历史，未改动 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.1.md` | R2.1，保留为审查历史，未改动 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.md` | R2，保留为审查历史，未改动 |
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN.md` | R1，保留为审查历史，未改动 |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md` | D04-R2.3（本轮另交付） |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.2.md`、`..._R2.1.md`、`..._R2.md`、`..._R1.md` | D04 R2.2/R2.1/R2/R1，保留为审查历史，未改动 |
| `docs/adr/ADR-P3-001` … `ADR-P3-011` | 本轮未改动（007～011 保持 Proposed） |
| `docs/p3/P3_ADR_INDEX.md` | ADR 索引（v1.3：补充 R2.3 文档引用关系，状态不变） |
| `docs/p3/P3_0_TASK_REGISTRY.md` | P3.0 任务登记（v1.3：D01/D04 R2.3 待复审、D02-A 恢复权限与待审核隔离验收项、D05-G01/G06 同步日期范围与展示契约） |
| `docs/p3/P3_0_D01_D04_R23_REVIEW_SUBMISSION.md` | 本轮 R2.3 交付回执 |

本轮未修改任何 P1/P2 源码、冻结契约、迁移、ORM、依赖、`docs/dev-log/` 或前端源码；未执行 Git Add/Commit/Push 或数据库操作。

## 3. 目标、范围与硬约束

### 3.1 验收标准（Architect D01）

1. 职业画像能够独立版本化。
2. 技能声明与技能证据分离。
3. 能够区分理论掌握和实际实践。
4. 能够支持未来 JD Skill Mapping（D02）。
5. 能够支持 M3 的历史输入快照（D03）。
6. 不重复 P2 工程项目和工程证据实体。

### 3.2 明确不做

- 不改 P1 七表、P2 六表及 `0001`–`0006`；不创建 `0007`、ORM、Alembic 脚本、HTTP API（D05 冻结并单独授权后实施）。
- 不新建项目/工程证据/审计/贡献实体；不重复 JD/Requirement 实体；不建立 Skill Mapping（D02）或 Gap Analysis（D03）表。
- 不实现身份认证/多租户；仅按 §13 冻结归属预留字段与服务端赋值规则。
- 不引入 LLM、自动能力推断或第三方学历/经历核验；不保存真实个人数据；测试仅用合成数据。
- **不新增表**。若未来确需新表，必须单独提交提案说明理由并获架构师/PO 批准；本轮严格遵守九表结构。

### 3.3 建模约定（沿用 P1/P2）

- UUID 主键（Python `uuid4`）；`TIMESTAMPTZ` 时间 + Python UTC 默认值；**无 server_default**；枚举用 `VARCHAR + 命名 CHECK`（不用 PG 原生 ENUM）；JSONB 整体赋值 + `jsonb_typeof` CHECK；外键全部 `ON DELETE RESTRICT` 且有索引覆盖；SHA-256 存 `CHAR(64)`；版本号 `> 0`；内容行不可原位修改。
- 约束命名：`ck_<table>_<desc>`、`uq_<table>_<desc>`、`ix_<table>_<desc>`。

## 4. 领域概览与 ER Diagram

```
career_profiles (容器，可变：title/status/owner_id)
  └─ career_profile_revisions (不可变内容快照；version；draft/confirmed/superseded；content_fingerprint)
       ├─ education_records        (DATE + precision + is_current)
       ├─ work_experience_records  (DATE + precision + is_current；employment_type 无 personal_project)
       ├─ career_goals             (target_date + precision；可选 target_job_id → P1 jobs)
       ├─ profile_skills           (skill_id → skill_catalog；理论/实践等级均可 NULL)
       ├─ skill_assessments        (评价来源权限矩阵；rule_version)
       └─ career_skill_evidence    (evidence_kind + 互斥目标；引用 P2 只读)
```

共 9 张表（结构不变）：`career_profiles`、`career_profile_revisions`、`education_records`、`work_experience_records`、`career_goals`、`skill_catalog`、`profile_skills`、`skill_assessments`、`career_skill_evidence`。

```mermaid
erDiagram
    career_profiles ||--o{ career_profile_revisions : "versions (parent same profile)"
    career_profile_revisions ||--o| career_profile_revisions : "parent_revision_id"
    career_profile_revisions ||--o{ education_records : "snapshot"
    career_profile_revisions ||--o{ work_experience_records : "snapshot"
    career_profile_revisions ||--o{ career_goals : "snapshot"
    career_profile_revisions ||--o{ profile_skills : "snapshot"
    career_profile_revisions ||--o{ skill_assessments : "snapshot"
    career_profile_revisions ||--o{ career_skill_evidence : "snapshot"
    skill_catalog ||--o{ profile_skills : "catalog"
    profile_skills ||--o{ skill_assessments : "assessed by"
    profile_skills ||--o{ career_skill_evidence : "supported by"
    skill_assessments ||--o{ career_skill_evidence : "optional assessment"
    education_records ||--o{ career_skill_evidence : "same revision"
    work_experience_records ||--o{ career_skill_evidence : "same revision"
    engineering_evidence ||--o{ career_skill_evidence : "P2 read-only ref"
    project_contributions ||--o{ career_skill_evidence : "P2 read-only ref"
    jobs ||--o{ career_goals : "P1 read-only ref"
```

## 5. 表定义（9 张）

> 所有表均含 `id UUID PK`（uuid4）与 `created_at TIMESTAMPTZ NOT NULL`（`_utcnow`）。下表只列差异与关键列；表结构无新增/删除。

### 5.1 `career_profiles`（职业画像容器，可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| owner_id | VARCHAR(100) | NOT NULL | 服务端归属解析（§13；禁止客户端传入） | 归属预留位（O-01/O-07 已裁决） |
| title | VARCHAR(200) | NOT NULL | 创建请求 | 画像显示名称 |
| status | VARCHAR(20) | NOT NULL | `'active'` | `active` / `archived` |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow`；PATCH/确认刷新且严格单调 | 见 §8.4 |

约束与索引：

- `ck_career_profiles_status`：`status IN ('active','archived')`
- `ck_career_profiles_owner_nonempty`：`length(btrim(owner_id)) > 0`
- `ck_career_profiles_title_nonempty`：`length(btrim(title)) > 0`
- `ix_career_profiles_owner_created`：`(owner_id, created_at DESC, id)`
- `ix_career_profiles_owner_status`：`(owner_id, status, created_at DESC, id)`
- **R2.1 恢复 O-02 既定裁决：允许同一 owner 拥有多个 `active` 画像**。不设 `(owner_id) WHERE status='active'` 唯一索引/约束；创建画像或重激活 archived 画像时**不因已有 active 画像冲突**；`profile_conflict` 错误与相关测试移除。D05 可在列表排序/筛选上做产品优化，但不得限制 active 数量。

### 5.2 `career_profile_revisions`（画像修订，版本化不可变内容快照）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| profile_id | UUID | NOT NULL | FK `career_profiles.id` RESTRICT | 所属画像 |
| version | INTEGER | NOT NULL | 行锁内 `max+1` | `> 0`；同一画像唯一 |
| parent_revision_id | UUID | NULL | FK 本表 RESTRICT | 父版本（lineage）；必须同画像且 `parent.version < version`（§8.2） |
| status | VARCHAR(20) | NOT NULL | `'draft'` | `draft` / `confirmed` / `superseded` |
| schema_version | VARCHAR(30) | NOT NULL | 常量 `"1.0"` | 快照结构版本 |
| headline / summary | VARCHAR(300) / TEXT | NULL | 创建请求 | 版本内容，参与指纹 |
| change_summary | TEXT | NULL | 创建请求 | 变更说明 |
| content_fingerprint | CHAR(64) | NOT NULL | 事务内按 §9.1 计算 | M1 快照指纹 |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow`；仅状态流转刷新 | 生命周期时间 |
| confirmed_at | TIMESTAMPTZ | NULL | 确认时写入 | 确认时间 |

约束与索引：

- `uq_career_profile_revisions_profile_version`：`UNIQUE(profile_id, version)`
- `ck_career_profile_revisions_version_positive`：`version > 0`
- `ck_career_profile_revisions_status`、`ck_career_profile_revisions_schema_version_nonempty`
- `ck_career_profile_revisions_fingerprint`：`content_fingerprint ~ '^[0-9a-f]{64}$'`
- `ck_career_profile_revisions_parent_not_self`：`parent_revision_id IS NULL OR parent_revision_id <> id`
- `ck_career_profile_revisions_confirmed_at`：`(status='confirmed' AND confirmed_at IS NOT NULL) OR (status='draft' AND confirmed_at IS NULL) OR (status='superseded')`；被替代的 confirmed 保留原 `confirmed_at`，被替代的 draft 该列为 NULL（历史事实不清理）
- `uq_career_profile_revisions_active_draft`：`(profile_id) WHERE status='draft'`（同一画像最多一个 draft）
- `uq_career_profile_revisions_active_confirmed`：`(profile_id) WHERE status='confirmed'`（同一画像最多一个 confirmed）
- `ix_career_profile_revisions_profile_created`：`(profile_id, created_at DESC, id)`
- `ix_career_profile_revisions_parent`：`(parent_revision_id)`
- 父版本同画像/早期性为跨行规则，DB CHECK 不能表达，由 Service 同事务校验（§8.2、§12）。

### 5.3 `education_records`（教育经历，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| revision_id | UUID | NOT NULL | FK `career_profile_revisions.id` RESTRICT | 所属修订 |
| institution | VARCHAR(300) | NOT NULL | 创建请求 | 学校/机构 |
| degree | VARCHAR(100) | NULL | 创建请求 | 学历/学位 |
| field_of_study | VARCHAR(200) | NULL | 创建请求 | 专业/领域 |
| start_date | DATE | NULL | 创建请求 | 开始日期；NULL 表示未填写 |
| start_date_precision | VARCHAR(10) | NULL | 创建请求 | `day` / `month`；与 `start_date` 同空同非空 |
| end_date | DATE | NULL | 创建请求 | 结束日期；NULL 见 `is_current` |
| end_date_precision | VARCHAR(10) | NULL | 创建请求 | `day` / `month`；与 `end_date` 同空同非空 |
| is_current | BOOLEAN | NOT NULL | `false` | `true` = 至今；`false` 且 `end_date IS NULL` = 未填写（未知） |
| description | TEXT | NULL | 创建请求 | 补充说明 |
| highlights_json | JSONB | NOT NULL | `'[]'` | 字符串数组 |
| sort_order | INTEGER | NOT NULL | `0` | 展示顺序 |

约束与索引：

- `ck_education_records_institution_nonempty`：`length(btrim(institution)) > 0`
- `ck_education_records_start_precision_pair`：`(start_date IS NULL AND start_date_precision IS NULL) OR (start_date IS NOT NULL AND start_date_precision IS NOT NULL)`
- `ck_education_records_end_precision_pair`：`(end_date IS NULL AND end_date_precision IS NULL) OR (end_date IS NOT NULL AND end_date_precision IS NOT NULL)`
- `ck_education_records_start_precision_values`：`start_date_precision IS NULL OR start_date_precision IN ('day','month')`
- `ck_education_records_end_precision_values`：`end_date_precision IS NULL OR end_date_precision IN ('day','month')`
- `ck_education_records_month_first_day`：`(start_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM start_date) = 1) AND (end_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM end_date) = 1)`
- **`ck_education_records_date_year_range`（R2.3 新增，D01-R2.2-F16）**：`(start_date IS NULL OR EXTRACT(YEAR FROM start_date) BETWEEN 1000 AND 9999) AND (end_date IS NULL OR EXTRACT(YEAR FROM end_date) BETWEEN 1000 AND 9999)` —— 教育经历全部业务 DATE 字段（`start_date`、`end_date`）年份限定 **1000–9999**，与 D04-R2.3 §8.1/§8.2 及 D05-G06 API 校验统一；若目标 PostgreSQL 版本不支持 CHECK 中的 `EXTRACT(YEAR FROM date)` 表达式，允许以等价 Service 校验 + 测试兜底（A-06 约定），语义不变，不得放宽范围。
- `ck_education_records_dates_order`（R2.1 修订，仅拒绝"确定非法"）：`end_date IS NULL OR start_date IS NULL OR start_date <= (CASE end_date_precision WHEN 'month' THEN (end_date + INTERVAL '1 month' - INTERVAL '1 day')::date ELSE end_date END)` —— 即 `start_min <= end_max`；跨精度"重叠但无法确定先后"允许保存（§10 三值语义），由 Service 计算 `date_order_status`（`definite_valid` / `indeterminate`），确定非法（`start_min > end_max`）拒绝（422/CHECK）。若目标 PostgreSQL 版本不允许 CHECK 中的日期表达式，允许以等价 Service 校验 + 测试兜底，语义不变，但不得退回简单 `end_date >= start_date` 直接比较（该比较会误拒确定/不确定的跨精度情形）。缺失日期（`start_date IS NULL` 或 `end_date IS NULL`）由 CHECK 直接放行，其顺序状态按 §10 第 4 条（R2.2，F13）为 `not_comparable` / `open_ended`。
- `ck_education_records_current`：`NOT is_current OR (end_date IS NULL AND end_date_precision IS NULL)`
- `ck_education_records_highlights_array`：`jsonb_typeof(highlights_json) = 'array'`
- `ck_education_records_sort_order`：`sort_order >= 0`
- `ix_education_records_revision_sort`：`(revision_id, sort_order, id)`
- 月份规范化由 Service 写入前执行（`month` → 当月 01 日），DB CHECK 仅作兜底；实现时若验证 `EXTRACT(DAY FROM date)` 在目标 PostgreSQL 版本可作 CHECK（immutable），否则等价应用层校验 + 测试；不改变语义。

### 5.4 `work_experience_records`（工作/职业经历，修订内不可变）

字段与 `education_records` 同构的日期精度列：`start_date`、`start_date_precision`、`end_date`、`end_date_precision`、`is_current`；其余字段：

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| revision_id | UUID | NOT NULL | FK | 所属修订 |
| organization | VARCHAR(300) | NOT NULL | 创建请求 | 组织名称 |
| role_title | VARCHAR(200) | NOT NULL | 创建请求 | 职位/角色 |
| employment_type | VARCHAR(30) | NULL | 创建请求 | `full_time` / `part_time` / `internship` / `contract` / `freelance` / `volunteer` / `other`（**不含 personal_project**） |
| description | TEXT | NULL | 创建请求 | 职责说明 |
| highlights_json | JSONB | NOT NULL | `'[]'` | 字符串数组 |
| sort_order | INTEGER | NOT NULL | `0` | 展示顺序 |

约束：

- `ck_work_experience_records_organization_nonempty`、`ck_work_experience_records_role_nonempty`
- `ck_work_experience_records_employment_type`：`employment_type IS NULL OR employment_type IN ('full_time','part_time','internship','contract','freelance','volunteer','other')`
- 日期精度/顺序/至今/年份范围约束与 §5.3 同名模式：`ck_work_experience_records_start_precision_pair`、`..._end_precision_pair`、`..._start_precision_values`、`..._end_precision_values`、`..._month_first_day`、`..._dates_order`（R2.1 与 §5.3 相同的 `start_min <= end_max` 三值语义，仅拒绝确定非法，允许 `indeterminate`）、`..._current`、**`ck_work_experience_records_date_year_range`（R2.3 新增，F16：`start_date`/`end_date` 非空时 `EXTRACT(YEAR FROM ...) BETWEEN 1000 AND 9999`，与 D04 及 D05-G06 统一）**
- `ck_work_experience_records_highlights_array`、`ck_work_experience_records_sort_order`
- `ix_work_experience_records_revision_sort`：`(revision_id, sort_order, id)`
- 产品规则：个人项目不得登记为工作/商业经历；个人项目留 P2 `projects` 并通过 `career_skill_evidence` 引用。

### 5.5 `career_goals`（职业目标，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| revision_id | UUID | NOT NULL | FK | 所属修订 |
| title | VARCHAR(200) | NOT NULL | 创建请求 | 目标名称 |
| target_role / target_industry | VARCHAR(200) | NULL | 创建请求 | 目标角色/行业 |
| description | TEXT | NULL | 创建请求 | 说明 |
| target_date | DATE | NULL | 创建请求 | 期望达成日期 |
| target_date_precision | VARCHAR(10) | NULL | 创建请求 | `day` / `month`；与 `target_date` 同空同非空 |
| target_job_id | UUID | NULL | FK `jobs.id` RESTRICT（P1） | 可选关联目标岗位（只读引用） |
| sort_order | INTEGER | NOT NULL | `0` | 展示顺序 |

约束：

- `ck_career_goals_title_nonempty`、`ck_career_goals_sort_order`
- `ck_career_goals_target_precision_pair`：`(target_date IS NULL AND target_date_precision IS NULL) OR (target_date IS NOT NULL AND target_date_precision IS NOT NULL)`
- `ck_career_goals_target_precision_values`：`target_date_precision IS NULL OR target_date_precision IN ('day','month')`
- `ck_career_goals_target_month_first_day`：`target_date_precision IS DISTINCT FROM 'month' OR EXTRACT(DAY FROM target_date) = 1`
- **`ck_career_goals_target_year_range`（R2.3 新增，D01-R2.2-F16）**：`target_date IS NULL OR EXTRACT(YEAR FROM target_date) BETWEEN 1000 AND 9999` —— 职业目标业务 DATE 字段（`target_date`）年份限定 **1000–9999**，与 D04-R2.3 §8.1/§8.2 及 D05-G06 API 校验统一；DB 不支持时以等价 Service 校验 + 测试兜底（A-06），不得放宽。
- `ix_career_goals_revision_sort`：`(revision_id, sort_order, id)`、`ix_career_goals_target_job`：`(target_job_id)`

### 5.6 `skill_catalog`（技能目录，全局共享受控词表）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| skill_key | VARCHAR(150) | NOT NULL | 内部种子/受控导入 | 稳定机器键（创建后不可变） |
| name | VARCHAR(200) | NOT NULL | 同上 | 简体中文显示名 |
| description | TEXT | NULL | 同上 | 说明 |
| category | VARCHAR(50) | NOT NULL | 同上 | 复用 P1 `CapabilityCategory` 12 值 |
| aliases_json | JSONB | NOT NULL | `'[]'` | 字符串数组：别名/英文标签（服务端规范化去重） |
| taxonomy_version | VARCHAR(30) | NOT NULL | 常量 `"1.0"` | 技能词表版本 |
| origin | VARCHAR(20) | NOT NULL | `'seed'` | **R2.1 恢复 O-03 既定裁决**：`seed`（受控种子）或 `user_created`（用户自建）；两者语义分离，不互相覆盖 |
| status | VARCHAR(20) | NOT NULL | `'active'` | `active` / `deprecated`（不物理删除） |
| created_at / updated_at | TIMESTAMPTZ | NOT NULL | `_utcnow` | — |

约束与索引：

- `uq_skill_catalog_skill_key`：`UNIQUE(skill_key)`
- `ck_skill_catalog_skill_key_format`：`skill_key ~ '^[a-z0-9][a-z0-9_.+-]{0,149}$'`
- `ck_skill_catalog_name_nonempty`、`ck_skill_catalog_category`（12 值同 P1）、`ck_skill_catalog_aliases_array`、`ck_skill_catalog_taxonomy_version_nonempty`
- `ck_skill_catalog_origin`：`origin IN ('seed','user_created')`
- `ck_skill_catalog_status`：`status IN ('active','deprecated')`
- `ix_skill_catalog_category_status`：`(category, status)`
- 权限与来源（O-03 既定裁决，R2.1 恢复）：采用**受控种子 + 用户自建**。`seed` 由内部受控种子/导入流程维护；`user_created` 允许用户创建技能目录条目，其具体产品流程、创建/编辑权限、去重与别名规范化、与 `seed` 冲突处理、`taxonomy_version`/分类选择及审核/废弃规则**由 D02 设计并产出提案**（D01 表结构同时支持两类来源，不提前禁止用户自建）。未映射的岗位要求由 D02 记录其映射/未映射状态，用户可按 D02 规则选择自建条目。
- 技能目录写权限：本表仅由内部种子流程与 D02 定义的目录服务写入；其他 M1 修订只能只读引用 `skill_id`，修改目录不影响既有修订的不可变快照与指纹（§9.1）。
- **作用域原则（R2.2 冻结，D01-R2.1-F14；D02-A 前置）**：
  1. **工作区共享，非多用户隔离方案**：P3.0 为单用户工作区模式，`skill_catalog`（含 `seed` 与 `user_created`）是**当前工作区共享目录**；本表**不设**创建者/归属列（无 `owner_id`/`created_by`），不得把"单用户共享"解读为未来多用户环境已具备按用户隔离能力。未来若需个人私有技能目录，必须提交独立 ADR/设计变更（评估新增归属列或多用户目录模型），在此之前 P3.0 及下游设计一律按工作区共享描述。
  2. **权限主体**：P3.0 单用户工作区下，`user_created` 条目的创建、编辑、废弃、恢复（`deprecated → active`）仅通过 D02 定义的目录服务在服务端执行，操作权限主体为当前工作区；D02 必须明确创建/编辑/废弃/恢复的动作、权限与前置条件规则（R2.3 补充恢复权限，F14 落实），不得引入 D01 未定义的表列。
  3. **与 `seed` 条目冲突**：`seed` 条目受控维护，`user_created` **不得覆盖、改名、改分类或废弃 `seed` 条目**；同 `skill_key`、规范化同名/别名冲突的处理（拒绝新建并提示选择既有条目，或按 D02 规则并入）由 D02-A 设计并复审，但不得静默合并或改写 `seed`。
  4. **审核状态边界**：本表 `status` 仅 `active` / `deprecated`（`ck_skill_catalog_status`）。**D02 不得默认存在 `pending_review` 等 D01 未定义的数据库状态或字段**。若 D02 认为审核流程确需中间态，必须单独提交 D01 设计变更提案（列/CHECK/迁移影响）并获架构师与 PO 批准；在该变更获批前，`user_created` 条目写入后只能为 `active` 或 `deprecated`，D02 的审核（若保留）只能作为不改变持久化状态的流程约束，或明确列为待批准变更项。
  5. **未 `active` 条目不可消费**：无论是否引入审核，未处于 `status='active'` 的目录条目一律不得被 M2 映射（`jd_requirement_skill_mappings` 只引用 `active`）或被 M3 分析输入消费；D02/D03 必须在输入筛选与测试中强制该过滤。若 D02 的审核流程存在"待审"语义，待审条目不得进入 `active`，因而不得被 M2 映射或 M3 使用。
  6. **D02-A 必须回答的四项问题**：①用户自建技能是工作区共享还是个人私有（P3.0 冻结为工作区共享）；②创建者、编辑者、废弃与恢复权限如何确定（**含 `deprecated → active` 恢复权限与前置条件**）；③与已有 `seed` 条目冲突如何处理；④审核未通过的条目如何防止被 M2 映射和 M3 使用（以及是否需要 `pending_review`，如需要则须先走 D01 变更）。D02 不得在未定义字段/状态的前提下设计流程。D02-A 验收必须包含**待审核/未 `active` 条目隔离**检查项。

### 5.7 `profile_skills`（画像技能声明，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| revision_id | UUID | NOT NULL | FK 修订 RESTRICT | 所属修订 |
| skill_id | UUID | NOT NULL | FK `skill_catalog.id` RESTRICT | 目录技能（新写入不得引用 `deprecated`，§8.3） |
| self_assessed_theory_level | SMALLINT | NULL | 创建请求 | 自评理论等级 0–4；NULL = 未知/未声明 |
| self_assessed_practice_level | SMALLINT | NULL | 创建请求 | 自评实践等级 0–4；NULL = 未知/未声明 |
| declaration_note | TEXT | NULL | 创建请求 | 补充说明 |

约束与索引（**F02 修订**）：

- `uq_profile_skills_revision_skill`：`UNIQUE(revision_id, skill_id)`
- `ck_profile_skills_theory_level`：`self_assessed_theory_level IS NULL OR self_assessed_theory_level BETWEEN 0 AND 4`
- `ck_profile_skills_practice_level`：`self_assessed_practice_level IS NULL OR self_assessed_practice_level BETWEEN 0 AND 4`
- **删除** R1 的 `ck_profile_skills_at_least_one_level`：允许 `self_assessed_theory_level` 与 `self_assessed_practice_level` **同时为 NULL**，表示"用户已声明该技能但等级未知"的合法技能声明；两个维度各自独立可为 NULL。
- `ix_profile_skills_skill`：`(skill_id)`

### 5.8 `skill_assessments`（技能评价，修订内不可变）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| revision_id | UUID | NOT NULL | FK 修订 RESTRICT | 所属修订 |
| profile_skill_id | UUID | NOT NULL | FK `profile_skills.id` RESTRICT | 被评价的技能声明（须同修订，§12） |
| assessment_origin | VARCHAR(30) | NOT NULL | **服务端按 §11 权限矩阵赋值，不接受客户端伪造** | `self_declared` / `rule_based` / `manual_review` |
| rule_version | VARCHAR(30) | NULL | 仅 `rule_based` 由内部规则服务写入 | 确定性规则版本；其他 origin 必须 NULL |
| assessed_theory_level | SMALLINT | NULL | 评价结果 | 评价理论等级 0–4；NULL = 未评价/未知 |
| assessed_practice_level | SMALLINT | NULL | 评价结果 | 评价实践等级 0–4；NULL = 未评价/未知 |
| summary | TEXT | NULL | 评价说明 | 说明文字 |

约束与索引（**F02/F05 修订**）：

- `uq_skill_assessments_skill_origin`：`UNIQUE(profile_skill_id, assessment_origin)`
- `ck_skill_assessments_origin`：`assessment_origin IN ('self_declared','rule_based','manual_review')`（**无 system_verified**）
- `ck_skill_assessments_rule_version_required`：`assessment_origin <> 'rule_based' OR (rule_version IS NOT NULL AND length(btrim(rule_version)) > 0)`
- `ck_skill_assessments_rule_version_forbidden`：`assessment_origin = 'rule_based' OR rule_version IS NULL`
- `ck_skill_assessments_theory_level`、`ck_skill_assessments_practice_level`：NULL 或 0–4
- **删除** R1 的 at-least-one CHECK：允许两个 assessed 维度同时为 NULL（表示该评价来源下"结论未知/无法确定"），NULL 不折算为 0。
- `ix_skill_assessments_revision`：`(revision_id)`；不另建 `(profile_skill_id)` 单列索引（`uq_skill_assessments_skill_origin` 前缀已覆盖）。

### 5.9 `career_skill_evidence`（职业技能证据，引用而非复制）

| 字段 | 类型 | 可空 | 默认/来源 | 说明 |
|---|---|---|---|---|
| revision_id | UUID | NOT NULL | FK 修订 RESTRICT | 所属修订 |
| profile_skill_id | UUID | NOT NULL | FK `profile_skills.id` RESTRICT | 支撑的技能声明（同修订） |
| assessment_id | UUID | NULL | FK `skill_assessments.id` RESTRICT | 可选归属评价（同修订且同 `profile_skill_id`） |
| evidence_kind | VARCHAR(30) | NOT NULL | 创建请求（枚举受 CHECK 约束） | 见下表 |
| education_record_id / work_experience_record_id | UUID | NULL | FK 各自表 RESTRICT | 仅对应 kind 时填写，且必须属于同一 `revision_id` |
| engineering_evidence_id | UUID | NULL | FK `engineering_evidence.id` RESTRICT（P2） | 只读引用；不复制内容/状态 |
| project_contribution_id | UUID | NULL | FK `project_contributions.id` RESTRICT（P2） | 只读引用；不复制内容/状态 |
| source_reference | VARCHAR(500) | NULL | 创建请求 | `external_material` 必填 |
| note | TEXT | NULL | 创建请求 | `self_declaration` 必填；其他可选 |
| support_role | VARCHAR(20) | NOT NULL | `'supporting'` | `primary` / `supporting` / `context` |

`evidence_kind` 与目标互斥 CHECK `ck_career_skill_evidence_target` 沿用 R1（6 个枚举值：`self_declaration`、`education_record`、`work_experience_record`、`external_material`、`engineering_evidence`、`project_contribution`；每种 kind 精确匹配目标列，其余三个引用列为 NULL）。

其余约束沿用 R1：`ck_career_skill_evidence_kind`、`ck_career_skill_evidence_self_declaration_note`、`ck_career_skill_evidence_external_reference`、`ck_career_skill_evidence_support_role`；索引 `ix_career_skill_evidence_revision` / `_profile_skill` / `_assessment` / `_education` / `_work` / `_engineering` / `_contribution`。

**R2 语义修订（F01）**：本表不存 `verification_status`、不存来源可信度分数、不使用 E0–E4 序数分级；可信度语义完全按 §6 双轴派生。跨修订一致性见 §12。

**R2.1 增补（F06）**：引用 P2 `engineering_evidence` 时，派生模型一并只读透传 P2 `source_type`（`git_metadata` / `user_uploaded` / `user_declared` / `agent_reported` / `system_verified`）并保留其原始语义；不新增 P2 验证状态、不改 P2 Evidence 模型。`agent_reported` 与 `support_role=context` 的能力证明限制见 §6.4、§6.5。

## 6. 证据分类与验证语义模型（D01-F01 整改）

### 6.1 废除序数分级

R1 的 E0–E4 分级被**废除**。原因：序数阶梯会把"用户提供材料"排列为低于"工程记录"，并可能被误用为"证据等级越高→用户能力越强/可自动升级"，同时把 P2 对工程事实的验证状态（`system_verified` 等）直接等同于对用户个人能力的证明。R2 采用**两个正交、非序数的分类轴**。

### 6.2 轴 A：证据通道（`evidence_channel`，派生，不落库）

由 `career_skill_evidence.evidence_kind` 一对一映射；**通道之间无高低顺序、不可互相折算、不可自动升级**：

| evidence_kind | evidence_channel | 语义 |
|---|---|---|
| `self_declaration` | `user_declaration` | 用户自述 |
| `education_record` | `user_provided_material` | 用户提供的画像内经历记录 |
| `work_experience_record` | `user_provided_material` | 同上 |
| `external_material` | `user_provided_material` | 用户提供的外部材料引用标识 |
| `project_contribution` | `user_project_contribution` | 引用 P2 用户贡献声明（P2 语义：user_declared） |
| `engineering_evidence` | `engineering_record` | 引用 P2 工程证据记录（只读；同时派生 `p2_source_type`，见 §6.3） |

### 6.3 P2 `source_type` 原始语义继承与用户归属证明限制（D01-R2-F06）

P2 `engineering_evidence.source_type` 的 5 个取值保持原义，M1 **只读透传**为派生字段 `p2_source_type`，不重命名、不合并、不新增/修改 P2 验证状态，也不改变 P2 Evidence 模型与迁移：

| P2 `source_type` | P2 原始语义（保持不变） | M1 派生透传 | 对用户能力证明的限制（强制） |
|---|---|---|---|
| `git_metadata` | 由 Snapshot 内部服务从 Git 仓库/快照采集的仓库元数据事实 | `p2_source_type='git_metadata'` | 只证明仓库/提交事实，不证明用户本人能力或完成归属；**`user_attribution_qualified=false`**（`attribution_basis='git_metadata_repository_fact_only'`），即使 `verification_status='system_verified'` 也不具备用户能力归属资格 |
| `user_uploaded` | 用户经真实上传流程提供的工件；初始 `unverified`，仅服务端验证流程可 `source_checked` | `p2_source_type='user_uploaded'` | 用户提供的工程材料，具备用户侧归属资格（`user_attribution_qualified=true`，`attribution_basis='user_uploaded'`）；但不等于系统验证用户能力，不得自动升级为用户能力证明 |
| `user_declared` | 用户声明（P2 仅 `unverified/rejected/stale`，永不自动升级） | `p2_source_type='user_declared'` | 用户自述的工程事实，具备用户侧归属资格（`user_attribution_qualified=true`，`attribution_basis='user_declared'`）；不得自动升级为用户能力证明 |
| `agent_reported` | Coding Agent 提交的执行报告（P2 仅经内部 `AgentReportIntakeService` 创建；初始 `unverified`，永不自动升级 `system_verified`） | `p2_source_type='agent_reported'` | **不证明用户本人完成了项目/工作或具备相应技能**；即使该条关联的工程事实在异常/历史/测试数据中显示 `system_verified`，也只验证工程事实，**绝不据此认定用户本人完成了该工程工作**；`user_attribution_qualified=false`（`attribution_basis='agent_reported_not_user_attribution'`），不得形成用户能力证明；`counts_as_capability_support=false` |
| `system_verified` | P2 系统验证服务对工程事实/工件的验证来源 | `p2_source_type='system_verified'` | 验证对象是工程事实（例如测试通过、工件存在），**不是用户个人能力，也不是用户完成归属**；`user_attribution_qualified=false`（`attribution_basis='system_verified_fact_only'`）；不能据此自动生成或升级 `skill_assessments` 或"用户能力已验证" |

- `project_contribution` 引用同样继承 P2 语义：贡献声明属于用户声明（`user_declared`），不因关联 `system_verified` 工程证据而变为系统验证的用户能力。
- P2 的校验约束（Schema R2.2 §3.1：`user_declared/agent_reported` 只能 `unverified/rejected/stale`）属于 P2 表自身冻结契约；M1 不修改它，但 M1 的派生与充分性逻辑不得依赖"agent_reported 永远不可能配到 system_verified"这一假设——若测试注入或未来历史数据出现 `agent_reported + system_verified`，M1 派生结果同样不得形成用户能力证明（§18.1 T-F01-N4）。

### 6.4 轴 B：工程事实有效性（`referenced_fact_verification` / `referenced_fact_validity`，派生，不落库）

> **R2.2（D01-R2.1-F11）**：本轴只回答"被引用的工程事实本身是否真实、有效、过期或被拒绝"，**不回答**"该事实能否归因于用户本人"。后者由 §6.5 的用户能力归属资格独立表达；两者不得合并为一个布尔值。

仅当 `evidence_channel='engineering_record'` 时适用：实时只读引用 `engineering_evidence.verification_status` 的当前值（原样透传，不做归一化/改写），并派生工程事实有效性：

| P2 `verification_status`（`referenced_fact_verification`） | `referenced_fact_validity` | `fact_valid_for_support` | 含义（只针对工程事实，不涉及用户归属） |
|---|---|---|---|
| `system_verified` | `valid` | `true` | **工程事实**（如测试结果/工件）经系统验证；不证明用户个人能力或完成归属（§6.3） |
| `source_checked` | `valid` | `true` | 工程事实来源已核对，视为事实有效；不证明用户能力或归属 |
| `unverified` | `unverified` | `true` | 工程事实未经验证；未验证不等于无效，仍可作为待核实的事实材料（是否具备用户归属资格另见 §6.5） |
| `rejected` | `rejected`（失效标记） | `false` | 引用事实被拒绝，不得作为支持证据 |
| `stale` | `stale`（失效标记） | `false` | 引用事实过期；保留历史，不计为当前有效支持 |
| 其他/未知取值（防御性） | `unknown` | `false` | fail-closed：不视为有效事实；**R2.3（F15）**：当无更高优先级限制原因时，组合输出 `support_limit_reason='unknown_fact_validity'`（见 §6.5.2），且不得因此抹掉用户归属资格字段 |

其他所有通道：`referenced_fact_verification = not_applicable`、`referenced_fact_validity = not_applicable`、`fact_valid_for_support = true`（无外部工程事实验证机制，不作无效判定，也不构成任何验证背书；M1 不伪造验证标记）。

- `fact_valid_for_support BOOLEAN`：仅表示工程事实维度是否未被拒绝/过期；**绝不表示用户能力成立**。

### 6.5 `support_role`、用户能力归属资格与组合输出（派生，不落库；R2.2 拆分 F11）

`career_skill_evidence.support_role` 保持 `primary` / `supporting` / `context` 三值：

| support_role | 语义 | 是否可直接计入技能充分性支持 |
|---|---|---|
| `primary` | 主要支撑 | 仅当同时满足"用户能力归属资格成立"且"工程事实有效"时才可为 `counts_as_capability_support=true`；不表示系统验证用户能力 |
| `supporting` | 辅助支撑 | 同上 |
| `context` | 仅提供背景/上下文信息（如项目背景、环境说明） | **不得直接作为能力充分性支持证据**；`counts_as_capability_support=false` |

#### 6.5.1 概念二：用户能力归属资格（`user_attribution_qualified` + `attribution_basis`，派生）

**定义**：是否存在足够的用户侧归属依据，允许把该条材料作为"用户本人相关的能力支持材料"引用。归属资格只看**来源与归属依据**，与工程事实是否被系统验证无关，也与 `support_role` 无关。

| 通道 / P2 `source_type` | `attribution_basis` | `user_attribution_qualified` | 理由 |
|---|---|---|---|
| `user_declaration`（`self_declaration`） | `self_declaration` | `true` | 用户本人自述 |
| `user_provided_material`（教育/工作经历记录、`external_material`） | `profile_record` / `external_material` | `true` | 用户本人提供的画像记录或外部材料 |
| `user_project_contribution`（`project_contribution`） | `project_contribution_declaration` | `true` | 引用 P2 用户贡献声明（P2 语义 `user_declared`），属用户侧声明，仍不是系统验证 |
| `engineering_record` + `p2_source_type='user_uploaded'` | `user_uploaded` | `true` | 用户经真实上传流程提供工件，存在用户侧归属依据；不等于系统验证用户能力 |
| `engineering_record` + `p2_source_type='user_declared'` | `user_declared` | `true` | 用户自述该工程事实，存在用户侧归属依据；不等于系统验证用户能力 |
| `engineering_record` + `p2_source_type='git_metadata'` | `git_metadata_repository_fact_only` | **`false`** | 系统采集的仓库/提交事实，只证明仓库事实，不证明由用户完成 |
| `engineering_record` + `p2_source_type='system_verified'` | `system_verified_fact_only` | **`false`** | 系统验证的是工程事实，不证明用户本人完成或具备该能力 |
| `engineering_record` + `p2_source_type='agent_reported'` | `agent_reported_not_user_attribution` | **`false`** | Coding Agent 报告不证明用户本人完成项目 |
| `engineering_record` + `p2_source_type` 缺失/未知 | `unknown_source_not_attributed` | **`false`** | fail-closed |

#### 6.5.2 组合派生输出（仅计算输出，不落库）

- `counts_as_capability_support BOOLEAN`（组合结果，**不得作为两个独立概念的替代**）= `support_role IN ('primary','supporting') AND user_attribution_qualified AND fact_valid_for_support`。
- `support_limit_reason VARCHAR | NULL`（**R2.3，F15 冻结优先级**，按顺序取第一个命中，命中即停止）：
  1. `support_role='context'` → **`context_only`**；
  2. `user_attribution_qualified=false` 时按 `attribution_basis` → **`agent_reported_not_user_attribution`** / **`git_metadata_no_user_attribution`** / **`system_verified_fact_only`** / **`unknown_source_not_attributed`**；
  3. `referenced_fact_validity='rejected'` → **`evidence_rejected`**；
  4. `referenced_fact_validity='stale'` → **`evidence_stale`**；
  5. `referenced_fact_validity='unknown'` → **`unknown_fact_validity`**（R2.3 新增：工程事实验证状态未知/非法取值、`fact_valid_for_support=false`，但用户归属资格可能为 `true`；用于解释 `counts_as_capability_support=false`）；
  6. 以上均不命中 → `NULL`。
- **不变量（R2.3）**：任何 `counts_as_capability_support=false` 的派生行，`support_limit_reason` 不得为 `NULL`；反之 `counts_as_capability_support=true` 时 `support_limit_reason` 必须为 `NULL`。`unknown_fact_validity` 只解释工程事实维度，不改变、不归并 `user_attribution_qualified` / `attribution_basis`。

#### 6.5.3 必需消费规则（M3/D03）

1. M3/D03 不得只消费 `counts_as_capability_support` 单个布尔值；必须**分别**消费并展示 `referenced_fact_validity` / `fact_valid_for_support`（工程事实维度）与 `user_attribution_qualified` / `attribution_basis`（用户能力归属维度），以及 `support_role`、`support_limit_reason`。差距判定中"证据充分性"只可计入 `counts_as_capability_support=true` 的行；`counts_as_capability_support=true` 也只表示"存在用户侧归属依据且事实未被拒绝/过期"，**不表示系统验证用户能力**。
2. `support_role=context` 行只能作为背景展示/上下文引用，不得直接或通过汇总规则计入"技能充分性支持"。
3. `git_metadata`、`system_verified`、`agent_reported` 的工程证据即使 `verification_status='system_verified'`、`referenced_fact_validity='valid'`，也一律 `user_attribution_qualified=false`、`counts_as_capability_support=false`；M3 输出如引用此类证据，必须显式展示限制说明，不得省略限制后显示为有效支撑。
4. 归属资格为 `true` 的 `user_uploaded`/`user_declared`/用户侧材料仍不得呈现为"系统验证的用户能力"。
5. **（R2.3，F15）事实未知与用户归属分别可见**：当 `referenced_fact_validity='unknown'` 且 `user_attribution_qualified=true` 时，M3/D03 必须**分别**看到并展示"工程事实验证状态未知（`fact_valid_for_support=false`、`support_limit_reason='unknown_fact_validity'`）"与"用户侧归属依据成立（`user_attribution_qualified=true`、`attribution_basis`）"两项事实，不得合并为"用户能力不成立"或"无归属"，也不得计入差距判定的充分性支持。

<details>
<summary>派生结果矩阵（R2.2，F11 对照表；R2.3 增补 F15 行）</summary>

| P2 `source_type` | `verification_status` | `support_role` | `referenced_fact_validity` | `fact_valid_for_support` | `user_attribution_qualified` | `attribution_basis` | `counts_as_capability_support` | `support_limit_reason` |
|---|---|---|---|---|---|---|---|---|
| `git_metadata` | `system_verified` | `primary` | `valid` | `true` | `false` | `git_metadata_repository_fact_only` | `false` | `git_metadata_no_user_attribution` |
| `system_verified` | `system_verified` | `primary` | `valid` | `true` | `false` | `system_verified_fact_only` | `false` | `system_verified_fact_only` |
| `agent_reported` | `system_verified` | `primary` | `valid` | `true` | `false` | `agent_reported_not_user_attribution` | `false` | `agent_reported_not_user_attribution` |
| `user_uploaded` | `system_verified` | `primary` | `valid` | `true` | `true` | `user_uploaded` | `true`（用户侧支持，非系统验证能力） | NULL |
| `user_declared` | `unverified` | `primary` | `unverified` | `true` | `true` | `user_declared` | `true`（用户侧支持，非系统验证能力） | NULL |
| `agent_reported` | `unverified` | `primary` | `unverified` | `true` | `false` | `agent_reported_not_user_attribution` | `false` | `agent_reported_not_user_attribution` |
| `system_verified` | `system_verified` | `context` | `valid` | `true` | `false` | `system_verified_fact_only` | `false` | `context_only`（角色门控优先） |
| `user_uploaded` | `system_verified` | `context` | `valid` | `true` | `true` | `user_uploaded` | `false` | `context_only` |
| `user_uploaded` | `rejected` | `primary` | `rejected` | `false` | `true` | `user_uploaded` | `false` | `evidence_rejected` |
| `user_declared` | `stale` | `supporting` | `stale` | `false` | `true` | `user_declared` | `false` | `evidence_stale` |
| **（R2.3，F15）** `user_uploaded` | **`unknown`（未知/非法取值，防御性夹具）** | `primary` | `unknown` | `false` | **`true`** | `user_uploaded` | `false` | **`unknown_fact_validity`**（归属资格仍为真，两项分别可见） |

</details>

### 6.6 强制语义规则

1. **禁止来源语义升级**：任何流程（Service、规则、LLM 辅助、导入、UI、M3 规则）不得把用户声明、用户提供材料、用户贡献声明、`agent_reported` 报告自动改写/标注/呈现为更高"等级"或"已系统验证用户能力"。`skill_assessments.assessment_origin` 不存在 `system_verified` 取值。
2. **工程事实验证 ≠ 用户能力证明**：P2 `engineering_evidence.verification_status='system_verified'` 证明的是该条**工程事实**（例如某测试命令通过、某工件存在）已被系统验证；它**不证明**用户本人具备某技能等级、也不证明该工作由用户独立完成。用户能力仍由 `profile_skills` 自评与 `skill_assessments`（`self_declared`/`rule_based`/`manual_review`）表达，不因引用一条 `system_verified` 证据而变为"系统验证的能力"。
3. **工程事实有效性与用户能力归属资格分离（R2.2，F11）**：`referenced_fact_validity`/`fact_valid_for_support` 只表达工程事实是否真实有效、过期或被拒绝；`user_attribution_qualified`/`attribution_basis` 只表达是否存在用户侧归属依据。**任何 Service、派生函数、M3 规则不得用一个 `counts_as_capability_support` 布尔值同时代替这两个概念**；`git_metadata`、`system_verified`、`agent_reported` 无论工程事实是否 `system_verified`，`user_attribution_qualified` 恒为 `false`；`support_role=context` 不得直接计入能力充分性支持。
4. **轴间不聚合**：M1 派生模型不做加权、求和、序数排名、可信度总分；D03/M3 若需要"证据充分性"判定，必须分别引用 `evidence_channel`、`p2_source_type`（工程记录）、`referenced_fact_verification`、`referenced_fact_validity`、`fact_valid_for_support`、`user_attribution_qualified`、`attribution_basis`、`support_role`、`counts_as_capability_support`、`support_limit_reason` 与上下文，以显式规则版本计算。
5. **失效优先**：`rejected` 证据不得作为支持（可标无效/反证）；`stale` 引用保留历史但不得计为当前有效支持；两者均不删除记录。**（R2.3，F15）** 未知工程事实状态同样 fail-closed（`fact_valid_for_support=false`），并以 `support_limit_reason='unknown_fact_validity'` 解释；该原因只作用于工程事实维度，不否定、不覆盖 `user_attribution_qualified=true` 与 `attribution_basis`。
6. **不复制/不改写 P2**：不缓存 `source_type`/`verification_status`/标题/内容到 M1 列，不修改 P2 状态、模型或迁移；状态变化实时反映在派生视图；历史分析可复现性由 D03 的快照输入保证（§9.3）。
7. **业务日期年份边界（R2.3，F16）**：所有业务 DATE 字段（教育经历 `start_date`/`end_date`、工作经历 `start_date`/`end_date`、职业目标 `target_date`）年份必须位于 **1000–9999**（含端点）；该规则是服务端写入契约，与 D04 formatter 及 D05-G06 API 校验一致，不得仅依赖前端拒绝。

## 7. 技能等级模型（D01-F02 整改）

### 7.1 通用规则

- 等级为 0–4 序数；**NULL 表示"未知/未声明/未评价"**，与 `0`（明确未接触）严格区分；任何 SQL/Service/导出/规则不得把 NULL 合并为 0（禁止 `COALESCE(level, 0)` 等语义）。
- 理论维度与实践维度**分别定义**、独立存储、独立可为 NULL、互不推导、无大小关系约束（允许实践高于理论或理论高于实践）。
- 允许 `profile_skills` 两个维度同时为 NULL（未知等级技能声明），也允许 `skill_assessments` 两个维度同时为 NULL（评价结论未知）。

### 7.2 理论等级（`*_theory_level`，0–4）

| 值 | 名称 | 判定锚点（仅理论） |
|---|---|---|
| 0 | 未接触理论 | 未学习过该技能的基本概念/原理 |
| 1 | 概念了解 | 通过课程、阅读或自学了解基本概念、术语与原理 |
| 2 | 原理掌握 | 掌握核心原理、能够解释典型问题与适用边界 |
| 3 | 系统理论 | 系统掌握原理体系，能分析复杂问题与方案权衡 |
| 4 | 理论精通 | 能构建/评审理论方法，指导他人或处理前沿问题 |

### 7.3 实践等级（`*_practice_level`，0–4）

| 值 | 名称 | 判定锚点（仅实践） |
|---|---|---|
| 0 | 无实践 | 未动手使用过该技能 |
| 1 | 跟随练习 | 在教程/课程实验中照例完成过练习 |
| 2 | 指导实践 | 在指导下完成过小任务或作业项目 |
| 3 | 独立实践 | 能独立在真实任务/实习/项目中交付结果 |
| 4 | 熟练应用 | 在多个复杂场景中稳定应用，能设计、评审并指导他人 |

### 7.4 声明与评价

- `profile_skills.self_assessed_theory_level / self_assessed_practice_level` = 用户自评声明，可为 NULL。
- `skill_assessments.assessed_theory_level / assessed_practice_level` = 某来源的评价结论，可为 NULL；每种来源每技能声明最多一条（`uq_skill_assessments_skill_origin`）。
- 两者分表存储，互不覆盖；D03/M3 如何比较与判定差距由 D03 规则决定。

## 8. 版本管理、父版本归属、归档门控与并发控制（D01-F03 整改）

### 8.1 生命周期状态机

```
career_profiles.status: active ⇄ archived（仅显式纯重激活）
career_profile_revisions.status:
  draft ──confirm──▶ confirmed ──(新 confirmed 产生)──▶ superseded
  draft ──(新 draft 产生)──▶ superseded
```

- 内容不可变：修订的 `headline/summary/schema_version/content_fingerprint` 与全部子行创建后不可更新/删除；draft 亦然。修改草稿 = 创建下一 draft 版本。
- **父版本唯一选择算法（R2.1 冻结，替代 R2 的"最近修订"表述）**：
  1. 若请求显式提供 `parent_revision_id`：必须为同一画像下既有、`parent.version < 新 version`、且状态为 `confirmed` 或 `superseded` 的修订；任何指向 `draft`（含当前 draft）的显式 parent → 422 `parent_revision_invalid`。
  2. 若请求未提供 parent：按以下唯一顺序选择——**a)** 存在当前 `confirmed` 修订 → 选它；**b)** 否则若存在 `superseded` 修订 → 选 `version` 最大的 `superseded`；**c)** 否则（无任何 confirmed/superseded，包括仅有 draft 或空画像）→ `parent_revision_id = NULL`。**任何情况下默认选择都不得选 `draft`**。
  3. 确定 `parent_revision_id` 后再执行 §8.4 事务顺序（先选/校验 parent、分配 version，再将旧 draft 置 superseded，最后插入新修订）；禁止先 supersede 再回头用"最近修订"推断 parent。
- 确认：仅 `draft` 可确认；同一事务内旧 `confirmed` → `superseded`、目标 → `confirmed` 并写 `confirmed_at`；内容与指纹不变。
- 可用性（供 D03）：仅 `confirmed` 修订可被正式 Gap Analysis 引用；`draft` 仅临时预览；`superseded` 仅历史追溯。

### 8.2 父版本归属规则（F03）

1. `parent_revision_id` 必须为同一 `profile_id` 下已存在的修订；**跨画像父版本 → 拒绝**（422 `parent_revision_invalid`，名称 D05 冻结）。
2. `parent.version < 新修订 version`（必须指向早期版本，禁止指向自身或未来版本）；`parent_revision_id <> id` 有 DB CHECK，其余由 Service 校验。
3. 父版本状态只允许 `confirmed` 或 `superseded`；**禁止 `draft` 作为父版本**（默认选择与显式指定均适用）。默认算法按 §8.1（confirmed → 最新 superseded → NULL）确定，绝不使用含糊的"最近修订"。
4. 校验与插入在同一事务、持画像行锁内完成（§8.4）；违反则整个事务回滚，不产生部分行。旧 draft 的 supersede 发生在 parent 选定并校验之后。

### 8.3 归档门控（F03，对齐 P2 API R2.3 §2.3 风格）

**唯一锁顺序（R2.2 统一，D01-R2.1-F12）**：所有针对既有画像的 M1 写操作（PATCH 画像、创建修订、确认修订）均按 §12 的唯一执行顺序执行——**语法解析与 `request_hash` → 幂等记录查询 → 对目标 `career_profiles` 行 `SELECT ... FOR UPDATE` 加锁并读取 `status`（锁内复核幂等记录）→ 持锁完成领域校验 → 归档门控拒绝与版本令牌校验 → 写入与幂等记录原子提交**。行锁一旦获取即持有到事务提交/回滚；§8.4 与 §12 引用同一顺序，不存在第二种锁顺序定义。创建画像无既有目标行，不加行锁，以幂等唯一约束与插入事务兜底。

锁内归档门控表（`status` 在持锁后读取，拒绝动作发生在 §12 第 5 步；字段/引用/目录校验错误按既定优先级先于归档错误返回）：

| 操作 | active 画像 | archived 画像 |
|---|---|---|
| 任意 GET / 只读查询 | 允许 | 允许（只读） |
| `PATCH` 画像元数据（`title`） | 允许（需 `expected_updated_at` 匹配） | `409 profile_archived` |
| `PATCH` 归档（`status='archived'`） | 允许（更新 `updated_at`） | 已归档再归档 = 幂等？→ 仅纯重激活属合法写，否则 `409 profile_archived` |
| `PATCH` 纯重激活（仅 `status='active'`，`expected_updated_at` 匹配） | — | 允许 `200`，恢复 active；**不因已存在其他 active 画像而拒绝**（O-02 允许同一 owner 多个 active；无 `profile_conflict`） |
| `PATCH` archived + 空 PATCH（仅 `expected_updated_at`）或任何其他字段 | — | `409 profile_archived`（不构成重激活） |
| 创建修订（含全部子行） | 允许 | `409 profile_archived` |
| 确认修订 | 允许 | `409 profile_archived`（已存在的 draft 保留但不可确认，待重激活） |
| 新修订引用 `skill_catalog.status='deprecated'` 技能 | `422 skill_deprecated` | （先幂等判定，新写请求再按领域校验/归档门控；校验顺序见 §12 与 §8.4） |
| 幂等重放（已存储成功响应，request_hash 匹配） | 重放存储响应 | **优先于归档门控**：重放存储响应（不受后续归档影响） |
| 同 Idempotency-Key 不同 `request_hash` | `409 idempotency_conflict` | `409 idempotency_conflict`（优先于归档门控） |
| 新 key 的新写操作 | 按本表领域/归档门控执行 | 按本表领域/归档门控执行（`409 profile_archived` 等） |
| 物理删除 | 不提供 | 不提供 |

- **R2.1 幂等重放优先规则（D01-R2-F09；R2.2 对齐锁顺序）**：状态化写请求在进入领域校验与归档门控前，先做幂等判定（§12 第 2 步，此时尚未加画像行锁）：已存在且已完成、`request_hash` 匹配的记录 → 直接返回原存储成功响应（即使画像/目录当前状态已变化）；同 key 但 `request_hash` 不匹配 → `409 idempotency_conflict`；无记录 → 进入行锁与锁内复核（§12 第 3 步），仅当锁内复核仍无已完成记录的新写才执行领域校验、归档门控与版本令牌。幂等记录与业务写在同一事务中提交/回滚（§8.4、§12）。
- 门控与写入同一事务（行锁串行化）：先归档后新写 → 409；先写后归档 → 写成功且随后归档生效。
- `expected_updated_at` 必须为 tz-aware 时间戳；不匹配 → `409 version_conflict`（沿用 P2 PATCH 语义）。

### 8.4 并发控制（F03）

**锁顺序（全模块统一，防止死锁；R2.2 与 §12 唯一顺序对齐）**：在 §12 第 2 步幂等只读查询（不加锁）之后，**先对目标 `career_profiles` 行加 `SELECT ... FOR UPDATE` 行锁**并读取 `status`；**持锁期间**完成 §12 第 4 步全部领域校验（字段/跨修订引用、父版本选择与校验、目录状态）与第 5 步归档门控拒绝、版本令牌校验；随后在锁内锁/读写 `career_profile_revisions` 及子表（如需显式锁，按 `id` 升序）并写入。禁止先锁子表后锁画像行；禁止在未持有画像行锁时执行任何领域校验或写入（第 2 步幂等只读查询与重放除外，锁内须复核）。隔离级别 READ COMMITTED + 行锁 + 唯一约束兜底。创建画像无既有目标行，不加行锁。

| 操作 | 关键步骤（同一事务） |
|---|---|
| 创建画像 | INSERT `career_profiles`（服务端赋 `owner_id`）；**不限制同一 owner 的 active 数量**（O-02 恢复），无 active 唯一冲突；无目标行锁，以幂等唯一约束兜底 |
| 幂等判定（所有有状态写操作，先于行锁/领域/归档门控） | ① 加锁前按 `(operation, idempotency_key)` 只读查询 `idempotency_records`：已存在且 `request_hash` 匹配 → 直接返回存储响应（即使后续归档）；已存在但 hash 不同 → `409 idempotency_conflict`；无记录 → 进入行锁。② 取得画像行锁后复核同一记录（防止并发同 key 胜者在等待锁期间提交）：命中则按上述重放/冲突处理并释放事务；仍无记录才继续锁内领域校验与写入。③ 业务写与幂等记录同事务原子提交/回滚 |
| 更新/归档/重激活画像 | `SELECT ... FOR UPDATE` 锁画像行并读取 `status` → 锁内领域校验（字段合法性）→ 归档门控（§8.3；纯重激活放行）→ 校验 `expected_updated_at`（不匹配 `409 version_conflict`）→ 更新字段 → `updated_at = max(now_utc, old_updated_at + 1µs)`，保证每次成功 PATCH 严格递增（沿用 P2 §1.7） |
| 创建修订 | 锁画像行并读取 `status` → **持锁**执行领域校验（跨修订引用 CR-01～CR-14、父版本选择与校验 §8.1/§8.2：显式 parent 或 confirmed → 最新 superseded → NULL，绝不选 draft、目录状态 `skill_deprecated`）→ 归档门控（409 `profile_archived`）→ `version = COALESCE(MAX(version),0)+1` → **将已有 draft 置 `superseded`（刷新其 `updated_at`）** → 插入新修订（携带已选 parent）与全部子行（应用层预生成 UUID）→ 计算并校验 `content_fingerprint`（§9.1）→ 刷新画像 `updated_at`（严格单调）→ 写幂等记录（同事务提交） |
| 确认修订 | 锁画像行并读取 `status` → 持锁锁目标修订行（按 `id` 升序）并做领域校验（目标存在、`status='draft'`，否则 422/409）→ 归档门控（409 `profile_archived`）→ 旧 confirmed 置 `superseded` → 目标置 `confirmed`、写 `confirmed_at=now()` → 刷新画像 `updated_at`（严格单调）→ 写幂等记录（同事务提交） |
| 子行写入 | 仅随修订创建事务一次性写入；**不提供**对既有修订子行的独立新增/修改/删除端点或 Repository 原语 |

并发兜底与幂等：

- `uq_career_profile_revisions_profile_version`、`uq_..._active_draft`、`uq_..._active_confirmed`、`uq_skill_assessments_skill_origin`、`uq_profile_skills_revision_skill` 等唯一约束在并发冲突时作为最终裁决；唯一冲突由 Service 捕获后按幂等/冲突规则映射（不暴露 500）。
- 所有有状态写操作必须携带 `Idempotency-Key`，复用 `idempotency_records`（与业务写入同事务提交）；operation 建议名（D05 冻结）：`career_profiles:create`、`career_profiles.update:{profile_id}`、`career_profiles.revisions.create:{profile_id}`、`career_profiles.revisions.confirm:{revision_id}`。同 key 同 `request_hash` 且已完成 → 加锁前重放存储响应（先于领域/归档门控），并在取得画像行锁后复核；同 key 不同 hash → `409 idempotency_conflict`；并发同 key → 唯一约束/事务隔离决胜：胜者提交后失败者（在获取画像行锁后的复核中）读取已完成记录并按 hash 重放或冲突，若胜者回滚则失败者可继续执行；业务写与幂等记录必须同一事务原子提交/回滚（业务失败则幂等记录不落库，允许后续重试；业务成功但提交失败则整体回滚）。
- 同 key 并发创建修订：行锁串行化，先到者创建 v(n+1)，后到者若为不同 key 在同一事务锁释放后读 max 得 n+2（且旧 draft 被 supersede）；相同 key 则重放先到者响应。
- 并发"确认 vs 归档/重激活"：由画像行锁排序决定结果；任一顺序都保证不产生非法组合（归档状态下没有新 confirmed 产生）。
- 超出 `expected_updated_at` 的提交不得覆盖（乐观令牌 + 行锁）。

### 8.5 指纹职责（F04 摘要，详见 §9）

- M1 `content_fingerprint`：仅用于标识 M1 修订自身内容快照，不包含目录内容、M3 规则、JD、P2 引用对象状态。
- M3 `input_fingerprint`：由 D03/M3 定义并写入 `gap_analyses`；必须显式包含 M1 指纹及全部外部输入版本/快照。两者不得互相替代。

## 9. 指纹职责划分（D01-F04 整改）

### 9.1 M1 修订内容指纹（`career_profile_revisions.content_fingerprint`）

- 归属：M1 Profile 服务，在修订创建事务内计算并写入。
- 覆盖范围（仅 M1 修订快照）：`schema_version`、`profile_id`、`version`、`parent_revision_id`、`headline`、`summary`，以及 `education_records`、`work_experience_records`、`career_goals`、`profile_skills`、`skill_assessments`、`career_skill_evidence` 的完整逻辑内容（固定键、显式 null、按固定键排序）。
- 规范化算法与 P1/P2 canonical JSON 一致：`json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)` → SHA-256 UTF-8；日期为 ISO `YYYY-MM-DD` 或 null；UUID 转字符串。
- 子行序列化字段（R2 增补精度字段）：
  - `education_records`：`id, institution, degree, field_of_study, start_date, start_date_precision, end_date, end_date_precision, is_current, description, highlights_json, sort_order`（按 `sort_order, id` 排序）
  - `work_experience_records`：`id, organization, role_title, employment_type, start_date, start_date_precision, end_date, end_date_precision, is_current, description, highlights_json, sort_order`（按 `sort_order, id` 排序）
  - `career_goals`：`id, title, target_role, target_industry, description, target_date, target_date_precision, target_job_id, sort_order`（按 `sort_order, id` 排序）
  - `profile_skills`：`id, skill_id, self_assessed_theory_level, self_assessed_practice_level, declaration_note`（按 `skill_id` 排序）
  - `skill_assessments`：`id, profile_skill_id, assessment_origin, rule_version, assessed_theory_level, assessed_practice_level, summary`（按 `profile_skill_id, assessment_origin, id` 排序）
  - `career_skill_evidence`：`id, profile_skill_id, assessment_id, evidence_kind, education_record_id, work_experience_record_id, engineering_evidence_id, project_contribution_id, source_reference, note, support_role`（按 `profile_skill_id, assessment_id or "", evidence_kind, id` 排序）
- **明确不进入 M1 指纹**：数据库时间戳（`created_at/updated_at/confirmed_at`）、`change_summary`、`skill_catalog` 行内容（`name/category/aliases/taxonomy_version/status`）、P2 引用对象当前内容与验证状态、JD/Requirement/Analysis、Skill Mapping、规则版本。
- 校验：写入提交前用最终内存值重算并与存储列比对；任何状态流转（confirm/supersede）不改写指纹。

### 9.2 M3 分析输入指纹（`gap_analyses.input_fingerprint`，由 D03/D05 落地）

- 归属：M3 Gap Analysis 服务；写入 `gap_analyses`（D03 设计）；**M1 不计算、不存储、不替代**。
- 覆盖范围（由 D03 冻结，本文件只冻结职责边界）：至少显式包含：`career_profile_revision_id` + M1 `content_fingerprint`、`job_revision_id`（及其 `content_hash` 或版本标识）、`jd_analysis_id`（及其内容标识/schema/taxonomy 版本）、`skill_taxonomy_version`、所用 Skill Mapping 版本/结果标识、分析规则 `rule_version`、以及分析时引用到的 P2 对象（`engineering_evidence` / `project_contributions`）的 ID 与当时状态摘要（含 `source_type` / `verification_status` / `support_role` 及派生结果：`referenced_fact_validity`、`fact_valid_for_support`、`user_attribution_qualified`、`attribution_basis`、`counts_as_capability_support`、`support_limit_reason`，见 §6）。
- 算法沿用 canonical JSON + SHA-256；任何外部输入变化（换 JD 修订、换分析、词表/映射/规则版本升级、P2 引用状态变化）都必须产生不同 `input_fingerprint`；同一输入重复执行必须得到相同指纹与确定性判断结果（ADR-P3-003）。

### 9.3 职责边界表

| 维度 | M1 `content_fingerprint` | M3 `input_fingerprint` |
|---|---|---|
| 计算方 | M1 Profile 服务 | M3 Gap Analysis 服务（D03 设计） |
| 覆盖对象 | 仅 M1 修订快照内容 | 全部分析与建议输入（M1 + P1 JD/Analysis + 目录/映射/规则 + P2 引用状态快照） |
| 是否随 P2 evidence 状态变化 | **否** | **是**（作为显式输入快照） |
| 是否随 skill_catalog 变化 | **否**（仅存 `skill_id`） | **是**（显式纳入 taxonomy/mapping 版本） |
| 是否随 JD/Analysis 变化 | **否** | **是** |
| 用途 | 修订内容完整性校验、历史版本标识 | 分析可复现性、历史建议追溯、变更检测 |
| 禁止事项 | 不得被 D03 直接当作分析指纹 | 不得回写/覆盖 M1 指纹；不得省略上述外部输入 |

## 10. 日期与时间精度模型（D01-F05 整改）

1. **业务日期（M1）使用 `DATE`（无时区、无时间）**：教育/工作起止、目标日期。`DATE` 只表示日历日期，不参与时区换算。
   - **年份边界（R2.3，D01-R2.2-F16）**：全部业务 DATE 字段——`education_records.start_date`/`end_date`、`work_experience_records.start_date`/`end_date`、`career_goals.target_date`——年份必须位于 **1000–9999**（含端点）。写入时先完成 precision 规范化（`month` → 当月 01 日）再检查年份；`0999` 及更低年份拒绝，`1000` 与 `9999` 接受。**服务端写入校验为强制层**（Service 校验，422 `date_year_out_of_range`）；DB 层以 §5.3/§5.4/§5.5 的 `*_date_year_range` / `*_target_year_range` CHECK 兜底（不支持时按 A-06 以等价 Service 校验 + 测试兜底，不得放宽）；前端 formatter 仅作展示层防御，**不得作为唯一拒绝层**。与 D04-R2.3 §8.1/§8.2 的 1000–9999 范围完全一致，均由 D05-G06 纳入 API 输入校验与错误码契约。
2. **精度显式建模**：每个业务日期配对 `*_precision`（`'day'` / `'month'`）；两列同空或同非空。
   - `month` 精度：存储规范化为当月 01 日（`YYYY-MM-01`），展示/序列化由 D04 formatter 按 `YYYY/MM` 处理，不把 01 日解释为精确日期；DB CHECK 兜底 `EXTRACT(DAY FROM date) = 1`。
   - `day` 精度：存储实际日期，按 `YYYY/MM/DD` 展示。
   - 日期未知/未填写：`date` 与 `precision` 均为 NULL（未知≠某个默认日期）。
3. **"至今"与"未填写"区分**：`education_records`/`work_experience_records` 增加 `is_current BOOLEAN NOT NULL DEFAULT false`：`true` = 至今（此时 `end_date` 与 `end_date_precision` 必须为 NULL）；`false` 且 `end_date IS NULL` = 未填写（未知）。`career_goals.target_date` 可为空（无截止日期）。**展示契约（R2.3，D04-R2.2-F15）**：`open_ended` 展示"至今"；`end_unknown`（`start_date` 非空、`end_date` 为空、`is_current=false`）必须展示为"`{起始} 至 结束日期未填写`"（文案来自 D04 消息目录），不得只显示开始日期；`missing_start` 不得生成虚假开始日期；`indeterminate` 不得展示为确定顺序。
4. **起止日期比较：区间语义 + 完整顺序状态（R2.1 三值 + R2.2 缺失日期状态，D01-R2.1-F13）**：不再直接比较规范化后的 `DATE`。每个业务日期映射为可能区间：`day` → `[D, D]`；`month` → `[当月首日, 当月末日]`。`date_order_status` 为**派生输出（不落库）**，取值全集为 `definite_valid` / `indeterminate` / `open_ended` / `not_comparable`（`definite_invalid` 仅作为校验拒绝结果，从不持久化、不作为输出状态）；`date_order_reason` 为 `missing_start` / `end_unknown` / `current_no_end` / `precision_overlap` / `NULL`。
   - **第 1 层：缺失日期 / 至今（优先级高于区间比较）**：
     - `start_date IS NULL`（无论 `is_current`、`end_date` 取值）→ `date_order_status='not_comparable'`、`date_order_reason='missing_start'`；允许保存，不得推断先后。
     - `start_date` 非空且 `is_current=true`（按 CHECK `end_date` 必为 NULL）→ `date_order_status='open_ended'`、`date_order_reason='current_no_end'`；语义为"至今/尚未结束"，结束日期未知，不与开始日期比较，不得断言具体结束日期。
     - `start_date` 非空且 `is_current=false` 且 `end_date IS NULL` → `date_order_status='not_comparable'`、`date_order_reason='end_unknown'`；语义为"结束日期未知/未填写"，允许保存，不得推断先后。
   - **第 2 层：`start_date` 与 `end_date` 均非空时的区间三值比较**：设开始区间 `[s_min, s_max]`、结束区间 `[e_min, e_max]`：
     - **确定合法（`definite_valid`、reason `NULL`）**：对任意可能的具体日期都有 `start <= end`，即 `s_max <= e_min`。例：2026-09(month) → 2026-10(month)；2026-09(month) → 2026-10-01(day)；2026-09-01(day) → 2026-09(month)（s_max=Sep1 ≤ e_min=Sep1）；同日 day-day `s <= e`。接受。
     - **确定非法（`definite_invalid`，仅校验拒绝结果）**：对任意可能的具体日期都有 `start > end`，即 `s_min > e_max`。例：2026-09(month) → 2026-08(month)（Sep1 > Aug31）；2026-09-15(day) → 2026-08(month)；2026-09-20(day) → 2026-09-15(day)。拒绝（422 `date_order_invalid` / DB CHECK 兜底），不落库，不作为任何序列化/派生状态输出。
     - **因精度不足无法确定（`indeterminate`、reason `precision_overlap`）**：区间重叠但无法保证先后，即 `s_min <= e_max` 且 `s_max > e_min`。例：2026-09(month) → 2026-09-15(day)；2026-09-15(day) → 2026-09(month)；2026-09(month) → 2026-09(month)。**允许保存，不伪造确定顺序**：保留原精度，不得断言"结束不早于开始"或用于严格时间排序规则。
   - **DB CHECK**：仅拒绝"确定非法"（`end_date IS NULL OR start_date IS NULL OR start_min <= e_max`，见 §5.3/§5.4 `dates_order`）；`not_comparable` / `open_ended` / `indeterminate` 均放行。Service 在写事务内按上述两层计算并校验。仅两者均为 `day` 时退化为精确比较；`target_date` 无起止比较约束。
   - **D05-G06 必须同时冻结**：① 业务日期 API 外形是否包含 `date_order_status` 与 `date_order_reason`（及枚举序列化值）；② M3/D03 对四种状态的消费规则——`definite_valid` 可用于确定先后；`indeterminate` 按精度不足显式处理（不得当作确定合法/确定非法）；`open_ended` 按"至今/尚未结束"处理，不得用于任何确定结束日期或"结束早于开始"的推断；`not_comparable` 不得推断先后或补全缺失日期（`missing_start` / `end_unknown` 必须显式呈现为缺失/未知，不得替换为 1970-01-01 或当前日期）。D03 的差距规则若依赖经历先后，必须分别处理以上状态，不得只区分 `indeterminate`。
5. **系统/审计时间（`created_at/updated_at/confirmed_at`）使用 `TIMESTAMPTZ`**（UTC 瞬间），与业务日期严格区分；不进 M1 内容指纹。
6. **Git 原始时间不在 M1 存储**：P2 `git_snapshots.author_timestamp/committer_timestamp`（Unix 秒，可为负）与 `author_tz/committer_tz` 由 P2 保存；M1 只通过 ID 引用 P2 对象，不复制、不转换、不混入 DATE/TIMESTAMPTZ 语义（展示规则见 D04-R2.3 §8）。
7. API 序列化（D05 冻结具体 schema）：建议业务日期输出为 `{"date": "YYYY-MM-DD", "precision": "day|month"}` 或 `date`+`precision` 平级字段（二选一由 D05 统一），NULL 表示未填写；服务端写入前完成 month→01 日规范化。**（R2.3，F16）** 业务日期输入/输出年份统一限定 1000–9999；D05-G06 必须将年份边界纳入 API 输入校验与错误码契约（越界 → 422 `date_year_out_of_range`；不得接受后由前端 formatter 拒绝），并增加 0999 拒绝 / 1000 接受 / 9999 接受的跨层测试（`T-F05-B8`）。`date_order_status`/`date_order_reason` 的对外序列化及 M3 对 `open_ended`/`not_comparable` 的处理由 D05-G06 一并冻结（R2.2，F13）。

## 11. 评价来源权限（D01-F05 整改）

`skill_assessments.assessment_origin` **由服务端按触发动作赋值，公开输入 Schema 永不包含 `assessment_origin`、`rule_version` 字段（`extra=forbid`）**。不存在 `system_verified` 评价来源。

| `assessment_origin` | 允许创建者 / 通道 | 公开 HTTP 输入可否触发 | 写入时机 | `rule_version` | 语义与限制 |
|---|---|---|---|---|---|
| `self_declared` | 用户（自评） | 可以：提交自评等级字段，由服务端置 origin | 仅随修订创建事务 | 必须 NULL | 与 `profile_skills.self_assessed_*` 一致的自评快照（两者都允许 NULL 未知）；不得标为已验证 |
| `rule_based` | 仅内部确定性规则服务 `RuleAssessmentService`（进程内通道，无公开 HTTP 端点） | **不可以**：请求中出现 `rule_based` 相关字段或伪造值 → `422 validation_error` | 仅随修订创建事务由服务端计算写入 | 必填，取自服务端配置/代码常量 | 是确定性规则评价，**不是**系统验证用户能力；不可覆盖自评行（独立 origin 行并存） |
| `manual_review` | 用户显式人工复核动作（服务端标记来源） | 可以：仅显式人工复核动作提交等级；不能声明 origin 或 `rule_version` | 仅随修订创建事务 | 必须 NULL | 人工复核结论，仍属用户侧评价，不产生系统验证标记 |

- 评价行不可原地更新/删除；新评价 = 新修订版本。
- `self_declared` 评价等级若与 `profile_skills` 自评不一致，由业务规则拒绝（422 `assessment_mismatch`，D05 冻结）或在服务端生成时直接取自声明值（推荐后者的确定性规则，D05 实现二选一并测试）。
- P2 引用不改变上述权限：引用 `system_verified` 工程证据不会生成或升级任何评价来源。

## 12. 跨修订引用与一致性校验矩阵（D01-F03 整改）

DB FK 仅保证"存在"；同修订/同画像/同技能归属由 Service 在**同一写事务**校验（违反 → 422；错误码名 D05 冻结）：

| 编号 | 引用/规则 | 约束层 | 规则 | 违反结果（示例码） |
|---|---|---|---|---|
| CR-01 | `career_profile_revisions.profile_id` | DB FK | 必须存在 | 422 / FK 错误 |
| CR-02 | `career_profile_revisions.parent_revision_id` | Service + CHECK(非自引用) | 必须存在、同 `profile_id`、`parent.version < version`、非当前 draft | 422 `parent_revision_invalid` |
| CR-03 | 所有子表 `revision_id` | DB FK | 必须存在；子行只随修订创建事务写入 | 422 / FK |
| CR-04 | `skill_assessments.revision_id` 与 `profile_skill.revision_id` | Service | 必须相等 | 422 `cross_revision_reference` |
| CR-05 | `career_skill_evidence.revision_id` 与 `profile_skill.revision_id` | Service | 必须相等 | 422 `cross_revision_reference` |
| CR-06 | `career_skill_evidence.assessment_id`（非空时） | Service | 必须同 `revision_id`，且该 assessment 的 `profile_skill_id` = evidence 的 `profile_skill_id` | 422 `cross_revision_reference` / `skill_evidence_mismatch` |
| CR-07 | `career_skill_evidence.education_record_id`（kind=education_record） | Service | 记录必须存在且 `education_records.revision_id = evidence.revision_id` | 422 `cross_revision_reference` |
| CR-08 | `career_skill_evidence.work_experience_record_id`（kind=work_experience_record） | Service | 同上，同修订 | 422 `cross_revision_reference` |
| CR-09 | `career_skill_evidence.engineering_evidence_id` | DB FK + Service | P2 记录必须存在；不要求同修订（P2 无修订概念）；只读引用 | 422 `evidence_not_found` |
| CR-10 | `career_skill_evidence.project_contribution_id` | DB FK + Service | P2 记录必须存在；只读引用 | 422 `contribution_not_found` |
| CR-11 | `career_goals.target_job_id` | DB FK | P1 `jobs` 记录必须存在 | 422 / FK |
| CR-12 | `profile_skills.skill_id` | DB FK + Service | 必须存在；**新写入**（新修订）引用 `status='deprecated'` → 拒绝 | 422 `skill_deprecated` |
| CR-13 | `career_skill_evidence` kind 与目标列 | DB 互斥 CHECK | `ck_career_skill_evidence_target` | 422 / DB CHECK |
| CR-14 | 子表 `revision_id` 指向的修订必须处于本次创建事务中生成的修订/同修订 | Service | 禁止引用既有旧修订的教育/工作/评价行来挂到新修订 | 422 `cross_revision_reference` |

- **唯一执行顺序（R2.2 冻结，统一锁顺序与校验顺序；D01-R2.1-F12、D01-R2-F09；D05 仅可细化错误码/字段名，不可改变优先级与锁边界）**：§8.3、§8.4 与本节引用同一定义，不再存在"先锁行"与"校验后再锁行"两种描述。适用于针对既有画像的写操作（PATCH 画像、创建修订、确认修订）；创建画像无目标行，执行第 1、2 步后直接以幂等唯一约束兜底插入。
  1. **请求语法解析与 `request_hash`**：读取 `Idempotency-Key`，解析请求语法并计算规范化 `request_hash`（请求体语法/结构不可解析 → 422；不写业务表，不加锁）。
  2. **幂等记录查询（先于行锁、领域校验与归档门控）**：按 `(operation, key)` 查 `idempotency_records`——已存在且已完成、`request_hash` 匹配 → 直接返回存储成功响应（即使画像已归档/目录状态变化）；已存在但 `request_hash` 不同 → `409 idempotency_conflict`；不存在 → 进入步骤 3。
  3. **加画像行锁并复核幂等**：对目标 `career_profiles` 行执行 `SELECT ... FOR UPDATE` 并读取 `status`（行锁持有至事务结束）；在锁内复核 `idempotency_records`（若并发同 key 胜者已提交 → 按步骤 2 重放或 409；若胜者回滚 → 继续）。**从本步起，一切领域校验与写入均在持有画像行锁的事务内执行**。
  4. **持锁领域校验（字段/引用完整性/跨修订/父版本/目录状态）**：CR-01～CR-14（422）→ 父版本选择与校验（§8.1/§8.2，422 `parent_revision_invalid`）→ 目录状态门控（新修订引用 `deprecated` 技能 → 422 `skill_deprecated`）。本步只读取已获取的画像 `status`，**暂不因 `archived` 拒绝**，以维持"字段/引用/目录错误优先于归档错误"的既定优先级。
  5. **归档门控与版本令牌校验（锁内）**：按 §8.3 执行归档门控（archived 画像的新写请求 → 409 `profile_archived`，纯重激活除外）→ 版本令牌校验（`expected_updated_at` 不匹配 → 409 `version_conflict`）。
  6. **业务写入与幂等记录原子提交/回滚（锁内）**：执行业务写入 + 写 `idempotency_records`，同一事务原子提交；任何失败整事务回滚，释放行锁，不写入部分子行，也不遗留幂等记录。并发同 key 由步骤 3 锁内复核 + 唯一约束决胜。
- 测试要求：每条规则至少 1 条反向用例与必要边界用例（§18）。

## 13. 数据归属与隐私边界（O-01/O-07 裁决落实）

1. **归属字段冻结**：`career_profiles.owner_id VARCHAR(100) NOT NULL` 为最终归属列；不新增 `owners` 表/用户表/租户表。
2. **取值来源（O-01/O-07 裁决，R2.1 范围收紧）**：D01 仅冻结数据模型：`owner_id VARCHAR(100) NOT NULL` 由服务端写入，归属值从部署配置读取（非客户端）且不得为空；**具体配置项名、默认值、全部端点的 owner 隔离/赋权实现与测试仍为 D05 实施契约（D05-G01，OPEN）**，D05 必须冻结，不得以 D01 未定名为由省略。**任何请求体/查询参数/HTTP 头均不得提供或覆盖 `owner_id`**；公开 Pydantic Schema 使用 `extra=forbid`。所有 M1 读/写端点在服务端按 `owner_id` 过滤/赋权。
3. **不是认证**：`owner_id` 不是账号，不证明身份；P2 `created_by` 仅为来源审计字段，绝不作为授权依据；P3.0 不引入注册/登录/多租户/角色权限（ADR-P3-005）。P3.1 实现必须按 D05 的隔离策略对所有列表/详情/写入路由做 owner 过滤并测试跨 owner 拒绝（即使当前只有一个配置值）。
4. **隐私边界**：M1 内容为个人敏感职业数据；不写日志正文/错误信息（仅 ID、状态码、操作名、计数）；校验错误不回显整段敏感文本；列表只返回摘要、完整内容仅详情；不存上传附件（`external_material` 仅存引用文本）；仓库、测试与示例仅用合成数据，不提交真实简历/真实工作/面试记录。
5. **P2 交叉引用只读**：仅 UUID 引用 P2 `engineering_evidence`/`project_contributions`，不反向写 P2、不复制内容/状态。
6. **导出/清除**：P3.0 不提供导出或物理删除端点；未来个人数据导出/清除须独立 ADR 与受控流程（§14、O-05 裁决）。

## 14. 删除与历史保留规则（O-05 裁决落实）

1. P3.0 **无物理删除**：不提供对 `career_profiles`、修订、子表、`skill_catalog` 的 DELETE 端点；Repository 不实现 delete 原语；全部外键 `ON DELETE RESTRICT` 兜底。
2. 画像用归档代替删除（active → archived，只读，可显式纯重激活）；历史修订与子行永久保留。
3. 技能目录用 `deprecated` 代替删除；已引用历史修订仍可读取/追溯；新修订不得新引用 deprecated 技能（CR-12）。
4. `superseded` 修订（含被替代的 draft 与 confirmed）永久保留；M3 历史分析固定引用其确认时的修订 ID 与指纹。
5. 个人数据治理（R2.1 范围收紧）：P3.0 当前不提供物理删除与导出接口，**但个人数据导出、历史保留策略及受控清除边界的设计尚未关闭**；D05（D05-G07，承接原交接 G04）必须给出正式设计结论与验收标准，至少覆盖：导出范围/格式/脱敏/权限与审计、历史保留与不可变修订/归档/审计引用的保留策略、受控清除（审批、影响分析、RESTRICT 外键与 M3 分析引用处理、P2 历史证据不可改写、失败恢复与审计证据、禁止静默级联），不得只以"未来另行讨论"代替设计。实际清除能力实施前仍需独立 ADR/授权与受控运维流程，禁止静默级联删除或改写 P2 历史证据；P3.0 不实施。

## 15. 与 P1/P2 的复用边界与兼容性

| 概念 | 复用对象 | 做法 | 不做什么 |
|---|---|---|---|
| 岗位/JD | P1 `jobs`/`job_revisions` | `career_goals.target_job_id` 可选只读引用；M3 输入来自 P1 | 不建副本、不改表 |
| 岗位要求/分析 | P1 `requirements`/`jd_analyses`/`requirement_evidence` | D02 映射引用；D03 仅 allowed confirmed 分析 | 不重建、不改 P1 状态机 |
| 工程项目 | P2 `projects`/`project_repositories` | 个人项目留 P2；技能证据经 `project_contribution_id`/`engineering_evidence_id` 引用 | 不建重复项目表；工作经历不得登记个人项目 |
| 工程证据 | P2 `engineering_evidence` | 只读外键；验证语义见 §6 | 不复制内容/哈希/验证状态；不写 P2；不新建工程证据实体 |
| 贡献声明 | P2 `project_contributions` | 只读引用（通道 `user_project_contribution`） | 不改 P2 语义/百分比 |
| 幂等 | P1 `idempotency_records` | D05 登记 M1 operation | 不新建幂等表 |
| 能力分类 | P1 taxonomy v1（`CapabilityCategory`） | `skill_catalog.category` 复用 12 值 | 不另起枚举 |
| 迁移 | `0001`–`0006` 冻结 | 未来 P3 迁移仅新增 9 张表（D05 规划 `0007+`，本轮不创建） | 不改既有迁移/表/约束 |

兼容性结论：九表总体结构不变，未触及任何 P1/P2 表、约束、迁移与冻结契约；所有新规则均为 M1 设计内部约束或未来 Service 校验。

## 16. 迁移提示（仅供 D05，不执行）

- 建议顺序：`career_profiles` → `career_profile_revisions` → `education_records` / `work_experience_records` / `career_goals` / `skill_catalog` → `profile_skills` → `skill_assessments` → `career_skill_evidence`；`downgrade()` 逆序。
- 必须经 `apps/api/migrations/env.py` 统一守卫；**禁止复用/改写 `t1_6b_upgrade_head=True` 专用入口**（P2 关闭审查记录的流程偏差不得重演）；不得绕过目标库校验；仅 `workbench_test` 执行迁移测试；设计冻结并获单独授权前不得创建 `0007`。
- 迁移后期望表集合：原有 16 张业务表 + 9 张 M1 表 = 25 张业务表（另有 `alembic_version`）；含 `compare_metadata` 零漂移、精确表集合与约束/索引断言。
- 种子数据（`skill_catalog`）由 D02-A/D02 提案，经审查后以受控方式导入；不得在执行迁移时夹带未审查内容（尤其不得含个人数据）。

## 17. O-01～O-07 裁决落实台账（R2.1：区分 D01 模型决策与下游实施契约）

| 编号 | R1 未决问题 / R2 复审修正 | R2.1 裁决结果（已落实） | 落点章节 | 状态 |
|---|---|---|---|---|
| O-01 | `owner_id` 最终列名/取值/隔离策略；**R2.1 收紧范围（F10）** | D01 数据模型决策：冻结列 `owner_id VARCHAR(100) NOT NULL`、非空、禁止客户端传入；归属值由服务端从部署配置读取。具体配置项名/默认值、全部端点与 Repository 的 owner 过滤/赋权实现、跨 owner 测试仍由 D05 冻结并实现 | §5.1、§13；D05-G01 | **D01 数据模型决策 CLOSED；D05 实施契约 OPEN（D05-G01）** |
| O-02 | 是否限制仅一个 active 画像；**R2 擅自改单 active，R2.1 恢复** | **既定裁决：允许同一 owner 多个 `active` 画像**；无活动唯一索引/约束；创建与纯重激活不因已有 active 冲突；移除 `profile_conflict` | §5.1、§8.3、§8.4 | CLOSED（恢复既定裁决） |
| O-03 | 技能目录种子与用户自建；**R2 擅自禁止自建，R2.1 恢复；R2.2 冻结作用域原则（F14）；R2.3 补恢复权限与待审核隔离验收（F14 落实）** | **既定裁决：受控种子 + 用户自建**；`origin IN ('seed','user_created')`；P3.0 单用户工作区下为**工作区共享目录**（非多用户隔离方案，无创建者列）；`status` 仅 `active`/`deprecated`，如需 `pending_review` 须提交 D01 变更并获批；具体创建/编辑/废弃/**恢复（`deprecated → active`）**权限、别名规范化、与 `seed` 冲突处理、待审核/未 `active` 条目隔离验收与分类规则由 D02 设计并复审（D02-A 纳入 D02） | §5.6；D02/D02-A | CLOSED（D01 模型范围 + 作用域原则）；具体流程由 D02 设计并复审 |
| O-04 | 第三方核验是否在 P3.0 | 不在；M1 不存在对学历/工作/外部材料的系统验证；轴 B 仅适用于 P2 工程事实；相关通道一律 `not_applicable` | §6.4、§6.6 | CLOSED |
| O-05 | 导出/个人数据清除流程；**R2.1 收紧范围（F10）** | **仅当前范围**：P3.0 不提供物理删除与导出接口、不静默级联；个人数据导出、历史保留策略及受控清除边界仍由 D05 完整正式设计（承接原交接 G04，见 D05-G07），不得只写"未来另行讨论" | §14；D05-G07 | **P3.0 当前不提供删除/导出接口 CLOSED；个人数据导出/历史保留/受控清除设计 OPEN（D05-G07）** |
| O-06 | 修订指纹是否叠加 taxonomy/映射等 | 职责分离：M1 指纹仅 M1 快照；M3 `input_fingerprint` 覆盖全部外部输入（含 taxonomy/mapping/规则/P2 状态），由 D03 设计、M3 计算；不得互相替代 | §8.5、§9；D05-G02 | CLOSED（D01 职责边界）；D03/D05 实施待下游 |
| O-07 | 是否落地 `owner_id` 列或改方案；**R2.1 收紧范围** | D01 已冻结落地 `owner_id` 列（O-01），D05 不得取消该列或允许客户端传入 | §5.1、§13；D05-G01 | **D01 模型决策 CLOSED；D05 实施契约 OPEN（D05-G01）** |

## 18. 测试设计（D01-F01～F05 正向 / 反向 / 边界）

> 全部使用合成数据与 `workbench_test`（未来实施阶段）；本轮为设计级测试规格，不执行测试。预期结果列定义验收口径。

### 18.1 D01-F01 证据分类与反升级

| 用例 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-F01-P1（R2.2 修订） | 正向 | 创建修订：引用一条 P2 `engineering_evidence(source_type=user_uploaded, verification_status=system_verified)` 支撑技能（`support_role=primary`） | 派生 `evidence_channel='engineering_record'`、`p2_source_type='user_uploaded'`、`referenced_fact_verification='system_verified'`、`referenced_fact_validity='valid'`、`fact_valid_for_support=true`、`user_attribution_qualified=true`、`attribution_basis='user_uploaded'`、`counts_as_capability_support=true`（用户侧上传材料且事实有效，**不表示系统验证用户能力**）；`skill_assessments` 不出现 `system_verified`；响应无"用户能力已验证"字段/标记 |
| T-F01-P1b（R2.2 正向） | 正向 | 引用 `source_type='user_declared', verification_status='unverified'`（`support_role='supporting'`） | `referenced_fact_verification='unverified'`、`referenced_fact_validity='unverified'`、`fact_valid_for_support=true`（未验证≠无效）、`user_attribution_qualified=true`、`attribution_basis='user_declared'`、`counts_as_capability_support=true`（用户侧声明支持，非系统验证能力）；不生成 `system_verified` 评价 |
| T-F01-P2 | 正向 | `self_declaration`（带 note）与 `external_material`（带 source_reference）分别入库 | 通道分别为 `user_declaration`/`user_provided_material`；轴 B=`not_applicable`；`p2_source_type=NULL`；不升级、不合并排名 |
| T-F01-N1 | 反向 | 调用方在创建请求中提交 `assessment_origin='system_verified'` 或任何"已验证等级"字段 | 422 校验失败（enum/extra=forbid），不落库 |
| T-F01-N2 | 反向 | `evidence_kind='education_record'` 但携带 `engineering_evidence_id`（或目标全空） | DB CHECK/422 拒绝，不落库 |
| T-F01-N3 | 反向 | 试图将 `project_contribution` 派生为 `system_verified` 或为自述生成验证标记 | 派生函数输出恒为 `user_project_contribution`/`not_applicable`；单元断言不存在此类转换 |
| **T-F01-N4（R2.1 必需，R2.2 扩展 F11）** | 反向 | **`agent_reported + system_verified`**：构造/注入一条 P2 工程证据 `source_type='agent_reported'` 且 `verification_status='system_verified'`（违反 P2 常规约束的异常/历史/测试夹具），在技能证据中引用（`support_role=primary`） | **分别断言两个概念**：①工程事实维度：`p2_source_type='agent_reported'`、`referenced_fact_verification='system_verified'`（原始状态透传，不改写 P2）、`referenced_fact_validity='valid'`、`fact_valid_for_support=true`；②用户能力归属维度：`user_attribution_qualified=false`、`attribution_basis='agent_reported_not_user_attribution'`；组合输出 `counts_as_capability_support=false`、`support_limit_reason='agent_reported_not_user_attribution'`；**不因事实有效推导出用户能力**：`skill_assessments` 不自动生成/升级为系统验证，M3 充分性输入不得计入该行且必须分别消费两项资格，响应/派生视图无"用户已完成/能力已验证"标记；P2 模型与状态未修改 |
| **T-F01-N5（R2.1 必需，R2.2 扩展 F11）** | 反向 | **`context + system_verified`**：引用 `source_type='system_verified'`、`verification_status='system_verified'` 的工程证据但 `support_role='context'` | **分别断言**：①`referenced_fact_validity='valid'`、`fact_valid_for_support=true`（工程事实有效）；②`user_attribution_qualified=false`、`attribution_basis='system_verified_fact_only'`（系统验证不证明用户归属）；组合输出 `counts_as_capability_support=false`、`support_limit_reason='context_only'`（角色门控优先）；只能作为背景信息展示，**不得直接计入技能充分性支持**；M3 充分性规则契约测试断言该行被排除且不形成用户能力证明 |
| **T-F01-N6（R2.2 必需，F11）** | 反向 | **`git_metadata + system_verified`**：引用 `source_type='git_metadata'`、`verification_status='system_verified'` 的 P2 工程证据（`support_role='primary'`） | **分别断言**：①`referenced_fact_validity='valid'`、`fact_valid_for_support=true`（仓库/提交事实有效）；②`user_attribution_qualified=false`、`attribution_basis='git_metadata_repository_fact_only'`；`counts_as_capability_support=false`、`support_limit_reason='git_metadata_no_user_attribution'`；不形成用户能力证明，不自动生成/升级 `skill_assessments`，M3 不得计入充分性支持；P2 未修改 |
| **T-F01-N7（R2.2 必需，F11）** | 反向 | **`system_verified + system_verified`**：引用 `source_type='system_verified'`、`verification_status='system_verified'`（`support_role='primary'`） | **分别断言**：①`referenced_fact_validity='valid'`、`fact_valid_for_support=true`（工程事实经系统验证）；②`user_attribution_qualified=false`、`attribution_basis='system_verified_fact_only'`（系统验证对象是工程事实，不证明用户本人完成或具备能力）；`counts_as_capability_support=false`、`support_limit_reason='system_verified_fact_only'`；`skill_assessments` 不出现 `system_verified`，不生成"用户能力已验证"标记 |
| **T-F01-N8（R2.3 必需，F15）** | 反向 | **用户归属为真 + 工程事实验证状态未知**：构造/注入一条 P2 工程证据 `source_type='user_uploaded'` 且 `verification_status` 为未知/非法取值（防御性夹具，例如 `'unknown'` 或不在 P2 枚举内的值；`support_role='primary'`），并补充 `context` 与 `user_declared` 两个变体 | 断言不变量：①`referenced_fact_verification` 原样透传、`referenced_fact_validity='unknown'`、`fact_valid_for_support=false`；②`user_attribution_qualified=true`、`attribution_basis='user_uploaded'`（归属资格**不被事实未知抹掉**）；③`counts_as_capability_support=false`、**`support_limit_reason='unknown_fact_validity'`（不得为 NULL）**；④`context` 变体按优先级输出 `context_only`（而非 `unknown_fact_validity`），`user_declared` 变体输出 `unknown_fact_validity` 且 `attribution_basis='user_declared'`；⑤M3/D03 派生输入/输出**分别**可见事实未知与归属成立两项，且该行不计入充分性支持；⑥全量派生断言：`counts_as_capability_support=false` 的行 `support_limit_reason` 均非 NULL，`counts_as_capability_support=true` 的行 `support_limit_reason` 均为 NULL |
| T-F01-B1 | 边界 | 引用 `rejected` 与 `stale` 的 P2 工程证据 | `rejected` 不得计作支持（标无效/反证）；`stale` 保留历史、标过期、不计当前充分支持；两者均不物理删除；`counts_as_capability_support=false`（由失效状态规则排除） |
| T-F01-B2 | 边界 | `self_declaration` 缺 note / `external_material` 缺 source_reference / kind 与目标列不匹配 | 均拒绝（422 或 CHECK 失败） |
| T-F01-B3 | 边界 | 同一技能多条不同通道/不同 `p2_source_type` 证据并存（含 `primary` 与 `supporting`） | 派生模型按条输出通道、`p2_source_type`、`referenced_fact_validity`、`fact_valid_for_support`、`user_attribution_qualified`、`attribution_basis`、`counts_as_capability_support`、`support_limit_reason`，不生成分数/序数/加权和；不同 `source_type` 不合并为同一可信度 |
| **T-F01-B4（R2.1 边界，R2.2 扩展 F11）** | 边界 | 引用 `engineering_evidence(source_type='user_declared', verification_status='unverified')` 与 `source_type='agent_reported', verification_status='unverified'` | 前者：`referenced_fact_validity='unverified'`、`fact_valid_for_support=true`、`user_attribution_qualified=true`、`attribution_basis='user_declared'`、`counts_as_capability_support=true`（用户侧支持但绝不是系统验证能力）；后者：`referenced_fact_validity='unverified'`、`fact_valid_for_support=true`、`user_attribution_qualified=false`、`attribution_basis='agent_reported_not_user_attribution'`、`counts_as_capability_support=false`、`support_limit_reason='agent_reported_not_user_attribution'`；原始 `source_type`/`verification_status` 分别保留不合并 |

### 18.2 D01-F02 理论与实践的独立等级与未知声明

| 用例 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-F02-P1 | 正向 | `profile_skills` 理论=1、实践=3 | 接受；两维度独立保存，不强制实践≤理论 |
| T-F02-P2 | 正向 | `profile_skills` 理论=NULL、实践=NULL（仅声明技能） | 接受（未知等级声明）；唯一约束生效 |
| T-F02-P3 | 正向 | 理论=4、实践=NULL（仅理论） | 接受；读回 NULL 保持 NULL |
| T-F02-N1 | 反向 | 等级=-1、5、或非整数 | DB CHECK/422 拒绝 |
| T-F02-N2 | 反向 | 同一修订重复声明同一 `skill_id` | UNIQUE 冲突/422 |
| T-F02-N3 | 反向 | 确认/导出路径尝试将未知(NULL)折算为 0（如 `COALESCE`） | 单元测试断言输出保持 NULL/未知标记，不出现 0 |
| T-F02-B1 | 边界 | 等级 0 与 4 边界值（理论与实践分别） | 均接受；`0` 与 `NULL` 语义区分可验证 |
| T-F02-B2 | 边界 | `skill_assessments` 两个 assessed 维度均 NULL | 接受（结论未知），不换算为 0 |
| T-F02-B3 | 边界 | 理论=0、实践=4 组合 | 接受（不设跨维度约束） |

### 18.3 D01-F03 父版本、跨修订、归档门控与并发

| 用例 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-F03-P1 | 正向 | 同一画像 v1→v2（parent=v1 earlier，v1 confirmed） | 接受；默认 parent=当前 confirmed v1；v2 生成，v1 lineage 可追溯 |
| T-F03-P2 | 正向 | 并发两个不同 key 的"创建修订" | 行锁串行：生成 v(n+1) 与 v(n+2)，仅最后 draft 保持 draft，旧 draft 为 superseded；无 500、无版本重复 |
| T-F03-P3 | 正向 | 同一 key 重放创建修订/确认 | 返回首次存储响应与同一资源，不产生新版本 |
| **T-F03-P4（R2.1 恢复 O-02）** | 正向 | 同一 owner 依次创建画像 A、B（均 active）；归档 A 后在其他 active 画像 B 存在时纯重激活 A | 全部成功（201/200）；允许同一 owner 多个 active 画像；无 `profile_conflict`；不存在 active 唯一约束 |
| **T-F03-P5（R2.1 必需，F07）** | 正向 | 画像初始只有 v1 draft：连续创建第二、第三个、第四个 draft（全程无确认） | 创建 v2：无 confirmed 且无 superseded → `parent=NULL`，v1 draft→superseded；创建 v3：无 confirmed、最新 superseded=v1 → `parent=v1`，v2 draft→superseded；创建 v4：最新 superseded=v2 → `parent=v2`，v3→superseded。lineage 引用均指向早期非 draft 修订，无跨状态引用错误，v1/v2/v3 全部保留 |
| T-F03-N1 | 反向 | 显式 `parent_revision_id` 指向其他画像的修订 | 422 `parent_revision_invalid`，事务回滚 |
| T-F03-N2 | 反向 | 显式 `parent_revision_id` 指向自身、更大 version、或**当前/任意 draft**（含仅有单个 draft 时显式指定它） | 422 `parent_revision_invalid`；即使"最近修订"是 draft 也不得被默认选中或显式接受 |
| T-F03-N3 | 反向 | `skill_assessments.revision_id` ≠ 其 `profile_skill.revision_id` | 422 `cross_revision_reference` |
| T-F03-N4 | 反向 | 证据引用其他修订的 `education_record`/`work_experience_record`/`assessment`（即使同画像） | 422 `cross_revision_reference` |
| T-F03-N5 | 反向 | archived 画像上创建修订 / 确认修订 / 修改 title / 空 PATCH / 非纯重激活 PATCH | 均为 409 `profile_archived`；纯重激活 `{status:'active'}` 且令牌匹配返回 200（同 owner 有其他 active 画像也成功） |
| T-F03-N6 | 反向 | 成功 PATCH 使用旧 `expected_updated_at` 再次提交 | 409 `version_conflict`；不覆盖 |
| T-F03-B1 | 边界 | 首修订（空画像）创建时 `parent_revision_id=NULL`；显式 parent 为早期 `superseded` 修订 | 均接受；explicit superseded parent 需满足同画像且更早 version |
| **T-F03-B2（R2.1，F09）** | 边界 | 创建/确认成功并归档画像后：①用同 key 同参数重放；②用同 key 不同 request_hash 重放；③用新 key 同业务请求重放 | ① 返回原存储成功响应（不返回 409 `profile_archived`）；② 返回 `409 idempotency_conflict`（先于归档门控，不是 `profile_archived`）；③ 返回 `409 profile_archived`（新 key 执行归档门控） |
| T-F03-B3 | 边界 | 并发"确认 v2" 与 "归档画像" | 任一顺序结果一致合法（先确认则 v2 confirmed 后归档；先归档则确认 409），无部分更新；确认成功时 v2 confirmed、旧 confirmed superseded、画像 `updated_at` 严格递增 |
| **T-F03-B4（R2.1）** | 边界 | 同 key 不同请求体（request_hash 不同）；以及业务写失败/事务回滚时幂等记录状态 | 前者 409 `idempotency_conflict`；后者业务与幂等记录同一事务回滚、不遗留幂等记录（后续同 key 重试可正常执行），并发同 key 胜者回滚时失败者继续、胜者提交时失败者按 hash 重放或冲突 |
| **T-F03-B5（R2.2 必需，F12）** | 边界 | 顺序验证：①archived 画像 + 新 key + 含非法字段/跨修订引用/`deprecated` 技能的请求；②archived 画像 + 新 key + 字段合法请求；③并发两个同 key 创建修订，胜者先提交，败者在等待画像行锁期间胜者已提交；④对比 §8.3/§8.4/§12 文档规则 | ①返回领域错误 422（字段/跨修订/`skill_deprecated`），**不是** 409 `profile_archived`（锁内先读状态不拒绝，领域校验优先）；②返回 409 `profile_archived`；③败者取得画像行锁后复核 `idempotency_records`，按 hash 匹配重放胜者响应、hash 不同 409，不产生第二个版本；④三处规则文本引用同一执行顺序（解析+hash → 幂等查询 → 行锁 → 持锁领域校验 → 归档门控/版本令牌 → 原子写入），锁在领域校验与写入之前获取并持有至事务结束 |

### 18.4 D01-F04 指纹职责

| 用例 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-F04-P1 | 正向 | 创建修订后从 DB 重算 canonical snapshot 指纹 | 与存储 `content_fingerprint` 逐字节相等（跨重复读取稳定） |
| T-F04-P2 | 正向 | 修订不变，分别改变 JD/Analysis、`skill_catalog` 字段、映射版本、规则版本、P2 证据状态 | M1 指纹不变；按 §9.2 设计的 M3 输入清单生成的 `input_fingerprint` 每次均变化（D03 契约测试） |
| T-F04-N1 | 反向 | P2 `engineering_evidence.verification_status` 更新为 `source_checked` | 重新计算 M1 `content_fingerprint` 与之前相同（未变化） |
| T-F04-N2 | 反向 | 修改 `skill_catalog.name/aliases_json/taxonomy_version` | M1 指纹不变 |
| T-F04-N3 | 反向 | 试图以 M1 `content_fingerprint` 直接填充 `gap_analyses.input_fingerprint`（D03 接口契约检查） | 被拒绝/测试失败（必须由 M3 按完整输入清单计算，异于 M1 指纹场景下必不相等） |
| T-F04-B1 | 边界 | 创建新修订 v(n+1) 后重算旧修订 v(n) | 旧指纹不变；新修订指纹不同（含不同 version/parent/子行 id） |
| T-F04-B2 | 边界 | 同一日期 `2026-09-01` 但 precision 分别为 `day` 与 `month` | canonical JSON 不同 → 指纹不同（precision 字段参与指纹） |
| T-F04-B3 | 边界 | `headline=NULL` vs 空字符串 | 显式 null 与空串不同 → 指纹不同（不静默归一化） |

### 18.5 D01-F05 评价来源权限与日期精度

| 用例 ID | 类型 | 场景 | 预期 |
|---|---|---|---|
| T-F05-P1 | 正向 | 用户提交自评修订 | 服务端写入 `assessment_origin='self_declared'`、`rule_version=NULL`；`profile_skills.self_assessed_*` 正常保存；不出现客户端提供的 origin |
| T-F05-P2 | 正向 | 服务端规则引擎在修订创建事务内生成 rule_based 评价 | `rule_version` 非空且等于服务端常量；与 `self_declared` 行并存（不同 origin） |
| T-F05-P3（R2.2 补充断言） | 正向 | 教育经历 `start_date=2026-09-01` precision=`month`；`end_date=NULL, is_current=true` | 规范化存储；读回 precision=month、is_current=true；派生 `date_order_status='open_ended'`、`date_order_reason='current_no_end'`（"至今"，不与开始比较、不推断结束日期） |
| T-F05-N1 | 反向 | 公开创建请求体包含 `assessment_origin='rule_based'` 或 `rule_version` 字段 | 422 validation_error（extra=forbid），不落库 |
| T-F05-N2 | 反向 | 调用任何公开 HTTP 端点试图直接创建 `rule_based` / `manual_review` 评价而不经对应动作 | 无对应公开端点（404/405）；若经修订动作伪造字段则 422 |
| T-F05-N3 | 反向 | precision=`month` 但 date 为 `2026-09-15`；或 date 与 precision 仅一项为空；或 `is_current=true` 同时 `end_date` 非空 | DB CHECK/422 拒绝 |
| T-F05-N4 | 反向 | `assessment_origin='self_declared'` 却携带 `rule_version` | 422/DB CHECK 拒绝 |
| T-F05-B1 | 边界 | 同精度起止：2026-09-15(day)→2026-09-15(day)；2026-09-20(day)→2026-09-15(day)；2026-09(month)→2026-10(month)；2026-09(month)→2026-08(month) | 前两：同日 `definite_valid` 接受，逆序 `definite_invalid` 拒绝；后两：跨月 `definite_valid` 接受，逆序 `definite_invalid` 拒绝 |
| T-F05-B2 | 边界 | `is_current=false` 且 `end_date=NULL` vs `is_current=true` | 前者"未填写/未知"，后者"至今"，API/派生可区分 |
| T-F05-B3 | 边界 | 闰年日 `2024-02-29` day 精度；`2026-02-01` month 精度；`2026-02-05` month 精度 | 前两者接受；后者拒绝（month 必须 01 日） |
| **T-F05-B4（R2.1 必需，F08）** | 边界 | 跨精度"无法确定"：start=2026-09(month)、end=2026-09-15(day)；start=2026-09-15(day)、end=2026-09(month)；start=2026-09(month)、end=2026-09(month) | 均判为 `indeterminate`：**允许保存**，DB CHECK 不得误拒（尤其 day→month 规范化后 end_date=Sep1 < start_date=Sep15 的情形）；保留原精度；`date_order_status='indeterminate'`，不得断言"结束不早于开始"；D03/M3 按精度不足显式处理，不伪造确定先后 |
| **T-F05-B5（R2.1 必需，F08）** | 边界 | 跨精度"确定合法/确定非法"：start=2026-09(month)、end=2026-10-01(day)；start=2026-09-01(day)、end=2026-09(month)；start=2026-09-15(day)、end=2026-08(month)；start=2026-10(month)、end=2026-09-30(day) | 前两者 `s_max<=e_min` → `definite_valid` 接受；后两者 `s_min>e_max` → `definite_invalid` 拒绝（422/CHECK）；不将"确定非法"降级为 indeterminate |
| **T-F05-B6（R2.2 必需，F13）** | 边界 | 缺失日期与至今：①`start_date=NULL, end_date=NULL, is_current=false`；②`start_date=NULL, end_date=2026-06-01(day), is_current=false`；③`start_date=NULL, end_date=NULL, is_current=true`；④`start_date=2026-09-01(day), end_date=NULL, is_current=false`；⑤`start_date=2026-09-01(day), end_date=NULL, is_current=true` | 均允许保存（DB CHECK 放行、不误判 definite_invalid）；派生状态分别为：①`not_comparable`/`missing_start`；②`not_comparable`/`missing_start`（缺失开始优先于区间比较）；③`not_comparable`/`missing_start`（缺失开始优先于 `open_ended`）；④`not_comparable`/`end_unknown`；⑤`open_ended`/`current_no_end`；任何情况不得推断先后或补全缺失日期；`definite_invalid` 不作为输出状态出现 |
| **T-F05-B7（R2.2 必需，F13）** | 反向 | 同日/同月精度顺序状态全集断言：对 ①②③④⑤ 的输出枚举做穷举 | `date_order_status` 仅出现 `definite_valid`/`indeterminate`/`open_ended`/`not_comparable`（`definite_invalid` 仅在校验拒绝路径出现且永不落库/输出）；`date_order_reason` 仅出现 `missing_start`/`end_unknown`/`current_no_end`/`precision_overlap`/`NULL`；D05-G06 契约测试若未定义 `open_ended`/`not_comparable` 的 API/M3 处理则失败 |
| **T-F05-B8（R2.3 必需，F16）** | 边界（跨层） | **年份边界 1000–9999 跨层一致性**：对 `education_records.start_date/end_date`、`work_experience_records.start_date/end_date`、`career_goals.target_date` 分别以 `0999-12-31`（及 `0999-12` month precision）、`1000-01-01`、`9999-12-31` 调 Service/API；同时以相同输入调 D04 `formatCalendarDate` / 日期范围 formatter；并在有 DB CHECK 的测试库直接尝试越界 INSERT/UPDATE | ①`0999`（含 `0999-12` 规范化后 `0999-12-01`）→ API/Service 返回 422 `date_year_out_of_range`（D05-G06 统一错误码），DB CHECK 直接写入被拒绝，不落库；D04 formatter 返回 `common.invalidDate`；②`1000-01-01` 与 `9999-12-31`（及 `9999-12`）→ API/Service 接受并落库，读出/序列化正常，D04 formatter 返回合法展示；③三层断言一致：不存在"后端接受保存、前端判非法"或"后端拒绝、前端接受"的输入；④不能仅在前端 formatter 拒绝（绕过前端直调 API 的 `0999` 必须被服务端拒绝） |

## 19. 验收标准对照

| D01 验收标准 | 落实 | 状态 |
|---|---|---|
| 职业画像能够独立版本化 | §5.1–5.2、§8.1–8.4（版本唯一、部分唯一、状态机、行锁、幂等、父版本校验） | ✅ |
| 技能声明与技能证据分离 | §5.7/§5.8/§5.9 三表分离；声明/评价/证据互不覆盖 | ✅ |
| 能够区分理论掌握和实际实践 | §7 理论/实践独立 0–4 锚点、NULL 语义、未知等级声明 | ✅ |
| 能够支持未来 JD Skill Mapping | `skill_catalog` 稳定 `skill_key`/`taxonomy_version`/别名/复用 P1 分类（D02 细化） | ✅ |
| 能够支持 M3 的历史输入快照 | 不可变修订 + `content_fingerprint` + 仅 confirmed 可正式引用 + §9 指纹职责 | ✅ |
| 不重复 P2 工程项目和工程证据实体 | 仅只读外键引用 P2；`employment_type` 排除 personal_project；无新工程证据表 | ✅ |
| 九表总体结构保留 | 未新增/删减表；仅调整既有表列/CHECK/索引/校验规则 | ✅ |
| F01–F05 全部关闭 | §6、§7、§8/§12、§9、§10/§11；测试 §18 | ✅ |
| R2.1：O-02/O-03 恢复既定裁决；F06–F10 关闭 | §1.2、§5.1、§5.6、§6.3–§6.6、§8.1–§8.4、§10、§12、§17、§18 | ✅ |
| R2.1：O-01/O-05 范围收紧并衔接 D05 | §17 台账区分 D01 决策与 D05 OPEN；D05-G01/G07 登记于任务登记 | ✅（D05 项保持 OPEN） |
| R2.2：F11 工程事实有效性与用户能力归属资格分离 | §6.4（`referenced_fact_validity`/`fact_valid_for_support`）、§6.5（`user_attribution_qualified`/`attribution_basis`/组合输出/对照表）、§6.6、§9.2、§18.1（N4–N7 分别断言两概念） | ✅ |
| R2.2：F12 行锁与领域校验顺序统一 | §8.3、§8.4、§12 引用同一唯一执行顺序（解析+hash → 幂等查询 → 行锁 → 持锁领域校验 → 归档门控/版本令牌 → 原子写入）；§18.3 T-F03-B5 | ✅ |
| R2.2：F13 缺失日期顺序状态 | §5.3、§5.4、§10 第 4/7 条（`definite_valid`/`indeterminate`/`open_ended`/`not_comparable` + `date_order_reason`，D05-G06 冻结序列化与 M3 处理）；§18.5 T-F05-B6/B7 | ✅（D05-G06 保持 OPEN） |
| R2.2：F14 用户自建目录作用域原则 | §5.6（工作区共享、非多用户隔离、无创建者列、`status` 仅 active/deprecated、`pending_review` 须走 D01 变更、未 active 不得被 M2/M3 消费、D02-A 四项必答）；§17 O-03、§20 A-01、任务登记 D02-A | ✅（D01 冻结原则，D02-A 待复审） |
| R2.3：F15 未知工程事实状态的限制原因与不变量 | §6.4 `unknown` 行、§6.5.2 优先级新增 `unknown_fact_validity` 与全量不变量、§6.5.3 第 5 条 M3 分别可见、矩阵新增行、§18.1 T-F01-N8（含 context/user_declared 变体） | ✅ |
| R2.3：F16 业务 DATE 年份边界 1000–9999 跨层统一 | §5.3/§5.4/§5.5 DB CHECK、§10 第 1/3/7 条、§6.6 第 7 条、§18.5 T-F05-B8（0999 拒绝 / 1000、9999 接受，跨 API/Service/DB/D04 formatter）、§20 U-01 `date_year_out_of_range`、D05-G06 与任务登记 G06 | ✅（D05-G06 保持 OPEN 但契约已冻结） |

## 20. 假设、依赖与剩余未决

假设：

- A-01：`skill_catalog` 为**P3.0 单用户工作区共享**的受控词表（跨画像/修订；非多用户按用户隔离方案，无创建者/归属列），采用**受控种子 + 用户自建**两类来源；具体用户自建创建/编辑/废弃/**恢复**权限（**R2.3 补充恢复权限**，含 `deprecated → active` 前置条件）、审核（如需 `pending_review` 须先提交 D01 变更）、待审核/未 `active` 条目隔离验收、别名/去重/与 seed 冲突流程由 D02 设计并复审（O-03、§5.6 作用域原则 F14）。
- A-02：`skill_catalog.category` 复用 P1 taxonomy v1 的 12 值；如需独立技能分类由 D02 提案修订。
- A-03：日期按 §10 模型存储（业务 DATE 年份统一 **1000–9999**，R2.3 F16）；展示由 D04 formatter 负责（同一范围）；API 字段外形由 D05 冻结。
- A-04：`rule_based` 评价规则内容/版本由 D03/D05 定义；D01 只冻结权限与存储结构。
- A-05：P3.0 不提供 M1 文件上传；`external_material` 仅引用文本。
- A-06：实现阶段 `EXTRACT(DAY FROM date)` 与 `EXTRACT(YEAR FROM date)` 若目标 PostgreSQL 版本不可用于 CHECK，允许以等价 Service 校验 + 测试替代，语义不变（年份仍须 1000–9999）。

依赖（非阻塞，已登记后续任务）：

- D02（含 D02-A）：技能目录种子与词表、映射表设计；等待 D01-R2.3 复审通过后启动；D02-A 须覆盖创建/编辑/废弃/**恢复**权限及待审核/未 `active` 条目隔离验收项。
- D03：Gap Analysis 表与 `input_fingerprint` 清单（按 §9.2 边界设计，须分别消费 §6.4/§6.5 的工程事实有效性与用户能力归属资格；对 `referenced_fact_validity='unknown'` 与 `user_attribution_qualified=true` 并存的证据须分别呈现、不得合并）、差距判定与证据充分性规则。
- D05：端点/错误码/幂等 operation/配置名/迁移计划与 D05-G01～G07 关闭（D05-G06 须覆盖 §10 第 4 条全部日期顺序状态，并将业务 DATE 年份边界 1000–9999 纳入 API 输入校验与错误码 `date_year_out_of_range`，含 0999/1000/9999 跨层测试）。

剩余未决（供架构师 R2.3 复审确认，非设计缺口）：

- U-01：错误码名称（`parent_revision_invalid`、`cross_revision_reference`、`profile_archived`、`skill_deprecated`、`version_conflict`、`idempotency_conflict`、`skill_evidence_mismatch`、`assessment_mismatch`、`date_order_invalid`、**`date_year_out_of_range`（R2.3 F16）** 等；**无 `profile_conflict`**）为建议名，最终以 D05 错误码总表冻结为准。
- U-02：API 业务日期序列化外形（`{"date","precision"}` 对象或平级字段）以及 `date_order_status`/`date_order_reason` 是否输出，由 D05-G06 二选一冻结。
- U-03：`self_declared` 评价行是服务端自动由自评生成还是接受用户独立提交，D05 二选一并测试（§11 推荐前者）。
- U-04：`skill_catalog` 初始种子条目内容与数量（D02-A 提案，架构师审查）。

## 21. 自检结果

- [x] 仅新增/修改 `docs/p3/`；R1/R2/R2.1/R2.2 文件原样保留；未改 P1/P2 代码、冻结契约、0001–0006、ORM、Migration、依赖、前端源码、`docs/dev-log/`。
- [x] 未创建 `0007`，未连接数据库执行任何写操作，未执行 Git Add/Commit/Push，未启动 P3.1、D02、D03、D05。
- [x] D01-F01～F05 全部有对应整改章节与正向/反向/边界测试设计（§18）。
- [x] R2.1 逐项整改（O-02、O-03、F06–F10）保持有效；R2.2 逐项整改：F11（§6.3–§6.6、§9.2、§18.1 N4–N7/P1/P1b/B3/B4，两概念分别输出并逐项断言）、F12（§8.3/§8.4/§12 同一唯一顺序、§18.3 T-F03-B5）、F13（§5.3/§5.4/§10 第 4/7 条、§18.5 T-F05-P3/B6/B7、D05-G06）、F14（§5.6 作用域原则、§17 O-03、§20 A-01、任务登记 D02-A）均有章节与测试。
- [x] R2.3 逐项整改：F15（§6.4/§6.5.2/§6.5.3/§6.6、矩阵、§18.1 T-F01-N8）、F16（§5.3/§5.4/§5.5 DB CHECK、§10 第 1/3/7 条、§6.6 第 7 条、§18.5 T-F05-B8、D05-G06 与 G06）均有章节、约束与测试；`support_limit_reason` 全量不变量与年份 1000–9999 三层一致已显式冻结。
- [x] `counts_as_capability_support` 不再单独代表事实有效性与归属资格：`referenced_fact_validity`/`fact_valid_for_support` 与 `user_attribution_qualified`/`attribution_basis` 分别定义并输出，`git_metadata`/`system_verified`/`agent_reported` 一律不具备用户能力归属资格；`unknown` 事实不再出现无限制原因的 `false`。
- [x] O-01～O-07 台账区分 D01 决策与 D05 OPEN：O-01/O-07 的 D05 实施契约 OPEN（D05-G01）；O-05 的个人数据导出/历史保留/受控清除设计 OPEN（D05-G07）。
- [x] 九表总体结构保持不变，无新增表、无新增列/状态；约束命名完整、外键全 RESTRICT、软枚举 VARCHAR+CHECK、无 server_default；与 P1/P2/D04 兼容性说明与未决/假设均列明。

> 本文件为 D01-R2.3 定向修订交付，等待架构师 R2.3 复审；不构成 P3.1 编码授权，不宣布 P3.0 Design Freeze。