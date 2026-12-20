# P3.0-D02（含 D02-A）— D02-R1.4 定向修订交付回执

- 回执：P3.0-D02 R1.4 Review Submission（DRAFT FOR ARCHITECT D02-R1.4 REVIEW）
- 日期：2026-12-18
- 触发：架构师 2026-12-18 D02-R1.3 复审裁决 **FAIL**（R17/R19/R20 PASS、**R18 PARTIAL**、D02-A PASS），D02-R1.4 REQUIRED，仅要求定向修订关闭 **D02-R21（P1）**：R18 的 matched + ambiguous/rejected 混合审核历史与跨行完整性约束、状态机冲突；D02-A 不重开，已通过决定不重开
- 执行角色：Coding Agent
- 当前状态：D02-A PASS（保留）；D02 R1.3 FAIL → R1.4 定向修订已交付；**不自行宣布 D02 PASS**，不宣布 P3.0 Design Freeze，不启动 D03/D05/P3.1
- 仓库基线：`D:\Project\AI Career Workbench`，分支 `main`，HEAD `7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；tracked diff 0、staged 0；`docs/p3/` 为未跟踪新增目录；未执行任何 Git 写操作或数据库操作

## 1. 交付文件与文件变更清单

| 文件 | 操作 | 字节数 | SHA256 | 说明 |
|---|---|---|---|---|
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` | 新增（本轮交付） | 173153 | `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F` | D02（含 D02-A）R1.4 定向修订设计文档（983 行；仅关闭 D02-R21） |
| `docs/p3/P3_0_D02_R14_REVIEW_SUBMISSION.md` | 新增（本轮交付） | — | — | 本交付回执 |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.3.md` | **历史保留，未覆盖** | 146034 | `0353E22BB97A4E98FFC86AE6D221C61A0F1ACD74AE7E5318137406753095F872` | R1.3 设计（历史，哈希与 R1.3 回执一致） |
| `docs/p3/P3_0_D02_R13_REVIEW_SUBMISSION.md` | **历史保留，未覆盖** | 8544 | `BEA3F03884B9E825205AD6E6B2302F9BD3503AE222D71A2E0F5B55C9B0102F79` | R1.3 回执（历史） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.2.md` | **历史保留，未覆盖** | 128763 | `756EEEC60ECE90049B23F2B2BDE397C4B79BAF38FBA8616EEE666C6FE95D20E7` | R1.2 设计（历史） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.1.md` | **历史保留，未覆盖** | 118623 | `B094FD3EA0E2A14966EAF511F859732364CADD41D766138A144A9A3CD6EDD996` | R1.1 设计（历史） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN.md` | **历史保留，未覆盖** | 77442 | `BD3E449A54F6374AF5A08EA72D9F4694330181B401BF18B400AA14DC4467332C` | R1 设计（历史） |

**未修改**：D01-R2.3 / D04-R2.3 / Task Registry v1.3 / ADR Index v1.3 / `docs/adr/` / `docs/p1/` / `docs/p2/` / P1、P2 代码与冻结契约 / Migration 0001–0006 / 前端源码/依赖/锁文件 / `docs/dev-log/` / 根目录历史 patch/zip；R1、R1.1、R1.2、R1.3 设计文档与对应回执均未改名、未覆盖。

> 交接说明：本轮开始时 `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` 已存在一份未完成的 R1.4 草稿（仅含头部修订说明与 §3.1/§3.3 少量字段说明，正文其余仍为 R1.3 文本，且尚无 R1.4 回执）；本轮在该文件上补齐 R21 全部落点并新增本回执。

## 2. D02-R21 整改关闭矩阵

| 编号 | 级别 | 架构师整改要求 | R1.4 落点与处理 | 状态 |
|---|---|---|---|---|
| D02-R21-① | P1 | `ambiguous/rejected` 与有效 `mapped` 行混合审核历史冲突：明确其是独立历史记录而非未决占位 | §0.1 摘要第 4/5 条、§3.1、§3.3 字段说明（`mapping_status`/`review_status`/`candidates_json`）、§3.4.2 状态机注释、§4.4、§5.4、§6.1：`ambiguous/rejected` 为**独立历史审核记录**（终态、不可消费、不可再审核、不再是未决占位），不阻塞 confirm，可与有效 `mapped` 行共存于同一 Requirement；仅 `ambiguous/needs_review` 是未决占位 | 已整改 |
| D02-R21-② | P1 | §3.3 跨行完整性允许 mapped + ambiguous/rejected 共存，消除与 R18 的约束冲突 | §3.3 跨行完整性改写：`skill_id IS NULL` 行每 Requirement 至多 1 条（`uq_jd_req_skill_map_set_req_unresolved` 保持）；有 ≥1 条 `mapping_status='mapped'` 行时仅禁止 `unmapped/not_required` 与 `ambiguous/needs_review` 占位行混存，**允许**至多 1 条 `ambiguous/rejected` 历史行共存；无任何 mapped 行时必须恰有 1 条未解决载体行（`unmapped/not_required`、`ambiguous/needs_review` 或 `ambiguous/rejected`）；§5.5/§6.1/§6.4 `mapping_integrity_error` 语义同步（mapped + 独立历史行合法，不报该错） | 已整改 |
| D02-R21-③ | P1 | 状态机与 API 无正常路径产生 R18 的混合历史：定义 R4 技术候选行的部分选择 | §3.4.2、§3.5、§4.4、§5.4、§6.1、§6.3：非异常 R4 `ambiguous/low/technology_candidate/needs_review` 行 `select` 冻结为**部分选择**。设原始候选集合 `C`（原 `candidates_json`）、本次去重选中集合 `S`（非空、全部 active；不要求 `S⊆C`）、未被选中的原始候选 `U=C\S`：① `S` 中每个技能得到/转为 `mapped/high/manual_selection/approved` 行（原占位行按 `skill_id` 升序更新为首个 mapped，其余插入；`candidates_json=[]`；`MANUAL.original` 保存原 `ambiguous/technology_candidate/low/R4` 与完整原始候选 `C`，`selected.skill_ids=S` 升序、`selected.requirement_id` 稳定逻辑标识、`reviewed_at`/`review_note` 同写）；② 仅当 `U` 非空时另插入**恰 1 条**独立 `ambiguous/low/technology_candidate/rejected` 历史行：`skill_id=NULL`、`candidates_json` 为 `U` 全部原始元素（完整 `m2.candidate.v1` 六字段、原排序、不含已选中 `S`）、`match_basis_json` 原样保留原 R4 完整 `input`/`matches`（不裁剪不改写）、`reviewed_at`/`review_note` 同写；③ `U=∅` 不插历史行，完整原始候选仍保存在 mapped 行 `MANUAL.original.candidates_snapshot`；④ 整行 `reject` 保留全部原始候选 `C`（`candidates_json` 原样非空）且不产生 mapped 行。同一事务、同一 §6.3 9 步锁顺序，非法输入整笔回滚；重算 `content_fingerprint`，行 UUID 不入指纹 | 已整改 |
| D02-R21-④ | P1 | 限制混合历史的正常可达来源，保持 R17 门控不被绕过 | §3.4.2/§4.4/§5.4/§6.1：正常合法可达的 `ambiguous/rejected` 仅来自**非完整性异常**的 R4 技术候选（`match_method='technology_candidate'` 且 `match_basis_json` 无 `integrity_anomaly:true`）；R2/R3 `result="multiple"` 的 `integrity_anomaly=true` 行仍受 R17 门控（approve/reject/select 一律 `409 catalog_integrity_anomaly`，含该行的 draft confirm 一律 `409 catalog_integrity_anomaly`），永不进入 active/`rejected_candidates[]`。`mapped/rejected` 正常合法路径仅为 R3 唯一 medium 行整行 reject（归 `rejected_only`，不与有效 mapped 行共存；若异常历史数据并存仍按 §4.4 优先级 `matched` 且保留记录） | 已整改 |
| D02-R21-⑤ | P1 | 复核索引、CHECK 元组、summary 与聚合规则 | `uq_jd_req_skill_map_set_req_unresolved`（`(mapping_set_id, requirement_id) WHERE skill_id IS NULL`）**保持不变**，语义明确为“至多 1 条未映射载体/未决占位/独立 `ambiguous/rejected` 历史行”；mapped 行 `skill_id` 非空不受约束，故 mapped 与 1 条历史行合法共存；21 个 CHECK 元组不增不减（元组 #11 `ambiguous + technology_candidate + low + rejected` 已覆盖）；summary/`resolution_status` 优先级不变（matched > rejected_only > ambiguous > unmapped），补充 `ambiguous_rows` 计入 `ambiguous/rejected` 历史行、`rejected_rows` 计入所有 rejected 行、R4 部分选择后 Requirement 归 `matched` 且 `unresolved_count` 不因未选中候选历史增加；不新增表/列/索引/状态/错误码 | 已整改 |
| D02-R21-⑥ | P1 | T-D02-I6/I7 改为经正常合法状态转换构造；新增部分选择/部分驳回用例 | §9.2：更新 T-D02-P5/P6、N6、N7、N9；新增正向 T-D02-P12（原始候选 B/C/D，`select [B,C]` → 2 mapped + 仅含 D 的历史行）、T-D02-P13（全部选中/含额外 active → 无历史行）、反向/边界 T-D02-N17（历史行与已 mapped 行不可再审核；非法部分选择原子回滚；混合 draft 可确认）、边界 T-D02-B9（`U=C\S` 大小 0/1/多、乱序/重复/非候选选择/终态/唯一索引）。§9.3：T-D02-I4 改为合法构造说明；T-D02-I6 改为非异常 R4 选 A 留 B（`matched` + 1 条完整 `ambiguous/rejected` 历史）；T-D02-I7 改为原始候选 A/B/C、选 A 留 B/C 两条完整候选快照；新增 T-D02-I8（整行 reject R4 保留全部原始候选，归 `ambiguous`） | 已整改 |

## 3. R1.3 / R1.2 / D02-A 既有结论保持

- **D02-A — PASS**：不重开；Seed 版本化幂等、全局 token 命名空间、`user_created` 创建即 active、Seed 缺席条目生命周期（R20）等全部不变。
- **R1.3 已关闭项 R17/R19/R20 全部保留**：R17 完整性异常门控与 `409 catalog_integrity_anomaly` 错误码不变；R19 `m2.candidate.v1` 六字段统一不变（历史行 `candidates_json` 仍使用同一 Schema，仅元素集合按 `U` 确定）；R20 Seed 生命周期不变。
- **R1.2/R1.1/R1 已通过项全部保留**：R11 Seed 版本化幂等、R12 防御异常分支、R13 §6.3 唯一 9 步锁顺序、R14 rejected 行进入 M3、R15 行 UUID/`source_row_id` 不入指纹、R16 21 个具体 CHECK 元组；两张 M2 表模型、`catalog_snapshot_json`、全局 token 命名空间、创建即 active、R1–R5 优先级、不调用 LLM/Embedding 等均未改变；不新增第三张表/列/状态。

## 4. 兼容性与边界核对

- **D01**：九表不变；`skill_catalog` 不改表/字段/状态/约束，无归属字段，不引入目录 `pending_review`。
- **P1/P2**：未修改 P1/P2 代码、冻结契约或迁移 0001–0006；仅只读引用 P1 领域实体并复用 `idempotency_records`；未创建 ORM、Migration 0007、HTTP API 或前端代码。
- **M3 契约**：R21 仅使用 active 映射版本既有行字段与既有 `row_counts`；`rejected_candidates[]` 行级完整逻辑记录格式（R18）不变，部分选择历史行的 `candidates_json` 为未被选中的原始候选完整快照；不改 D01 表结构；无新增错误码（仍沿用 `409 invalid_state_transition` / `422 mapping_integrity_error` / `409 catalog_integrity_anomaly` 等既有建议码，待 D05/D04 冻结登记）。
- **Git/DB 边界**：仅新增/补齐 `docs/p3/` 的 R1.4 文档与本回执；未执行 Git Add/Commit/Push/Reset/Clean/Stash/Rebase/Amend；未连接或修改数据库；R1、R1.1、R1.2、R1.3 历史文档与回执均未覆盖。

## 5. 测试与验证声明（如实）

| 项目 | 本轮执行情况 |
|---|---|
| 文档编写、R21 六项逐项对照与静态一致性检查（跨行完整性/状态机/API/索引/CHECK/summary/M3 消费/测试用例） | 是 |
| 只读 Git 状态采集、文件大小/SHA256 采集、R1.3 及更早历史文件哈希核验（与 R1.3 回执一致） | 是 |
| TypeScript/Python 代码编译或静态检查 | **否**（本轮仅设计文档，无代码改动） |
| 自动化测试 / PostgreSQL CHECK 实测 / 运行时 API 验证 | **否**（未连接数据库，未创建 ORM/Migration 0007/HTTP API） |
| §9 全部测试（含 R1.4 新增 T-D02-P12/P13/N17/B9/I8 及改写 I4/I6/I7/N6/N7/N9/P5/P6） | **未执行**；均为待实施设计规格，不声称通过 |

## 6. 待架构师复审确认

- 请复审 D02-R1.4 对 D02-R21 的关闭情况（R17/R19/R20 与 D02-A 保持不动）。
- 特别确认三处设计取舍：① R4 部分选择的历史行 `candidates_json` 仅保留**未被选中的原始候选 `U=C\S`**（已选中候选完整快照保留在各 mapped 行 `MANUAL.original.candidates_snapshot`），`match_basis_json` 原样保留原 R4 完整 `matches`；② `select` 不要求 `S⊆C`（允许人工改选任意 active 技能，未被选中的原候选进入历史行），以及全部选中 `U=∅` 时不产生历史行；③ 正常可达的 matched + rejected 历史混合仅来自非异常 R4 部分选择（`ambiguous/rejected`），`mapped/rejected` 正常仅单独出现并归 `rejected_only`。
- 仍等待架构师 D02-R1.4 复审裁决；不自行宣布 PASS，不启动 D03/D05/P3.1。

> 本回执与 R1.4 设计文档等待架构师 D02-R1.4 复审；完成后停止。不构成 D03/D05/P3.1 或 P3.0 Design Freeze 的授权。
