# P3.0-GOV-FINAL-01 v1.1
## S0-R Baseline Integrity Recheck & GOV-04 Repository Integration

## 1. 任务目标

基于 PO 正式治理决定和 Architecture Owner 已完成的 S1～S5 技术裁决，完成：

1. S0-R 恢复后基线完整性核验。
2. S1～S5 正式审批证据归档。
3. ADR-P3-001～012 正式治理状态集成。
4. Canonical Registry、ADR Index、Acceptance Register 更新。
5. B1～B6 治理阻断项复核。
6. F01～F12 Freeze 门禁状态登记。
7. GOV-05 最终独立架构审查证据包准备。

本轮仅执行治理文档工作，不实施业务功能。

---

## 2. 正式架构及 PO 裁决

以下裁决已经完成，不要求重新审批。

### 2.1 正式设计状态

| 对象 | 正式裁决 |
|---|---|
| D01-R2.3 | PASS；F15/F16 CLOSED |
| D02-R1.4 | PASS |
| D03 v1.0 | PASS；U-05 CLOSED |
| D04-R2.3 | PASS；F15/F16 CLOSED |
| D05 R1.4 | PASS |
| D05-G01～G07 | 全部 CLOSED |
| R14-01～R14-04 | 全部 ACCEPTED / CLOSED |
| D05 测试规格 | 137 项，全部 NOT RUN |

不要求 D01/D04 R2.4 或 D05 R1.5。

PO 已确认的七项个人数据治理政策保持有效。

### 2.2 ADR 裁决

- ADR-P3-001～006：维持 Accepted。
- ADR-P3-007～010：历史架构原则接受及恢复的 PO ACCEPT 证据已具备，正式核验后集成 Accepted。
- ADR-P3-011：Architecture Owner 正式裁决 NON-BLOCKING / FUTURE M4；PO 已确认 DEFERRED 及当前 P3.0 Freeze 范围排除。
- ADR-P3-012 v1.1：PO 已接受精确文本，Architecture Owner 已正式 APPROVED。
- ADR-P3-012 不要求 v1.2；Change history 重复行属于已接受的非阻断勘误。

### 2.3 PO-01 正式决策

CLOSED。

采用实际仓库 Registry v1.10 → v1.11 → v1.12 → v1.13 为 canonical 主治理版本线。

外部同名版本独立归档，禁止覆盖。

### 2.4 PO-02 正式决策

CLOSED。

ADR-P3-011 正式排除出当前 P3.0 Freeze 必须 Accepted 的范围，延期至未来 M4 治理。

状态保持 Proposed / DEFERRED。

本决定不授权 M4 编码。

---

## 3. S0-R — 恢复后基线完整性核验

### 3.1 Git 基线

预期仓库：

`D:\Project\AI Career Workbench`

预期：

- 分支：main。
- HEAD：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`。
- 数据库基线：P2 Migration 0006。
- Canonical Registry：v1.13。

只读执行：

```bash
git rev-parse --abbrev-ref HEAD
git rev-parse HEAD
git status --porcelain
git diff --stat
git diff --cached --stat
git worktree list
```

记录实际 tracked、staged、untracked 状态。

不得因为 tracked/staged diff 为空而认定未跟踪文件已经纳入版本控制。

本轮不得连接数据库。

### 3.2 正式设计原件核验

重新计算 D01～D05 文件大小、行数、SHA-256。

D01：

`P3_M1_CAREER_PROFILE_DESIGN_R2.3.md`

- 129284 bytes
- SHA-256：`1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E`

D02：

`P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md`

- 173153 bytes
- SHA-256：`1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F`

D03：

`P3_M3_GAP_ANALYSIS_DESIGN.md`

- 135822 bytes
- SHA-256：`9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7`

D04：

`P3_FRONTEND_ZH_CN_I18N_R2.3.md`

- 102043 bytes
- SHA-256：`541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C`

D05：

`P3_IMPLEMENTATION_PLAN_R1.4.md`

- 269454 bytes
- SHA-256：`218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E`

任意正式设计原件发生不明变化，立即停止对应工作包，提交 Architecture Owner 裁决。

禁止自行重建或修改正式通过的设计文件。

### 3.3 Canonical Registry 历史核验

| 版本 | 预期 SHA-256 |
|---|---|
| v1.10 | EB9225620DE6A3C63A88C17EC2D983F4D232369B792A42AC4C558545B852D05B |
| v1.11 | 93EF3D47BEFC98203D8EB85A7FDEC139C1154A61ABB3E4C3301CDDA849F3F3F2 |
| v1.12 | 88F9608CC1F89A5EBDBCAA82A0F68BA1C301F91F4A3CFF9BCDBBF15D12303D6C |
| v1.13 | D1A593D01A5617956DAC78412E9B4CB459DAB45D7B8ED929CDCF9253F9D475D0 |

确认历史文件未覆盖、未被外部同名 Registry 替换。

### 3.4 外部执行包核验

文件：

`P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14.zip`

- 423964 bytes。
- SHA-256：`D6023CA798FB35DA59830288E0A7CE027E723F650925A0897081FE8945BD3009`。

重新核验包内 SHA256SUMS.txt 覆盖的 65 个文件。

检查：

- 清单完整性。
- archive_originals 原件与仓库历史文件一致性。
- 外部 Registry v1.11～v1.14 与 canonical 主版本线的冲突关系。
- 外部正式决策、历史草案及技术综合报告之间的性质区别。

历史草案不得作为正式 Freeze 批准记录。

### 3.5 关键审批证据核验

D05 R1.4 FINAL 补签：

`P3_0_D05_R1.4_ARCHITECTURE_REVIEW_FINAL.md`

SHA-256：

`7D756F1D52CFC358BC7C3C0BE9C35857BA3CC9EFE3F79A92C70AC57BB27C627F`

ADR-P3-012 精确候选 v1.1：

`847180654B72812F8C61B0C4C726DCDAF8E88DC2E0CAE330BFF7BCFF51A538D3`

ADR-P3-011 历史原件：

`D060337CD1DEF32BC873AFA95CD12B58D23CEA0F462166ECC20C6618B041D557`

PO Decision Record v1.0：

`B227956C7994DBFD63402A991BEB55D509F0D02BE7E7FD377670190F381CCA95`

PO Decision Record v1.1：

`5A6A3274BB131342EE45CFF4E2A6FCD2D865578D00B467D9B071DBCCDCB546C6`

同时核对本会话：

- D01-R2.3 正式 PASS 裁决。
- D04-R2.3 正式 PASS 裁决。
- ADR-P3-012 v1.1 APPROVED 裁决。
- ADR-P3-011 NON-BLOCKING 正式架构分类。
- PO-01、PO-02 正式决策。
- PO 数据治理七项政策 ACCEPT 记录。

### 3.6 S0-R 输出与门禁

新增：

`docs/p3/P3_0_GOV_FINAL_PREFLIGHT_RECHECK_REPORT.md`

必须记录：

- 实际执行命令。
- 预期值与实测值。
- 文件完整性验证结果。
- 证据来源。
- 原有阻断项解决情况。
- 新发现的冲突或缺失。
- S0-R PASS / BLOCKED 裁决。

只有 S0-R 通过后，才允许继续正式治理集成。

---

## 4. S1～S5 裁决证据归档

依据 Architecture Owner 已实际出具的裁决文本，归档：

| 工作包 | 文件 |
|---|---|
| S1 | P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md |
| S2 | P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md |
| S3 | P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md |
| S4 | P3_0_D05_R1.4_ARCHITECTURE_REVIEW_FINAL.md |
| S5 | P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md |

新增：

- `P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md`
- `P3_0_PO_GOVERNANCE_DECISION_RECORD.md`

S4 已完成归档，本轮只核验，不覆盖。

归档要求：

1. 忠实保留原始正式裁决内容。
2. 记录真实审查主体。
3. 记录实际归档日期。
4. 记录审查对象及完整 SHA-256。
5. 保留审查范围与限制。
6. 不伪造历史时间、外部身份签名或数字签名。
7. 以独立文件保存 PO-01 与 PO-02 正式决策。

S1～S5 只有在真实证据落盘并核验后才登记仓库执行 DONE。

不得将会话裁决齐备与实际归档完成混为一谈。

---

## 5. S6 GOV-04 — 正式仓库集成

### 5.1 外部治理版本隔离

推荐目录：

`docs/p3/governance_evidence/external_package_v1.14/`

保存外部原始执行包、完整哈希清单及并行治理文档。

禁止：

- 外部 Registry v1.11 替换 canonical v1.11。
- 外部 Registry v1.12 替换 canonical v1.12。
- 外部 Registry v1.13 替换 canonical v1.13。
- 外部 Registry v1.14 直接作为当前仓库真实最终登记。
- 外部 Freeze 草案冒充正式批准记录。

建立原件来源与 canonical 集成结果的映射清单。

### 5.2 ADR-P3-001～006

维持 Accepted。

核验现有 ADR、Index 及 Acceptance Register 状态一致。

不得修改实质决策内容。

### 5.3 ADR-P3-007～010

逐项执行：

1. 核验历史 ADR 原件。
2. 核验对应 PO ACCEPT 证据。
3. 核验历史架构接受证据。
4. 检查新版和原版差异。
5. 确认没有未经批准的实质决策修改。
6. 保存修改前原件及完整哈希。
7. 更新状态及批准依据。
8. 计算修改后实际文件哈希。

目标状态：Accepted。

仅允许治理状态、审批依据及必要历史元数据变化。

发现实质性正文变更时，暂停对应集成，提交 Architecture Owner 裁决。

### 5.4 ADR-P3-011

正式登记：

- Status：Proposed。
- PO Disposition：DEFERRED。
- Architecture Classification：NON-BLOCKING。
- Mandatory P3.0 Accepted Scope：Excluded。
- Follow-up：Future M4 Governance。

要求：

- 保留原始实质决策。
- 绑定正式 PO-02 及架构分类证据。
- 不改为 Accepted。
- 不删除 ADR。
- 不授权 M4 开发。

### 5.5 ADR-P3-012 v1.1

将已批准的候选文本正式集成至：

`docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md`

目标状态：Accepted。

原始批准文本 SHA-256：

`847180654B72812F8C61B0C4C726DCDAF8E88DC2E0CAE330BFF7BCFF51A538D3`

必须独立保存原始候选 v1.1。

允许修改：

- Status。
- Approval references。
- 正式接受依据。
- 必要治理历史记录。

不允许修改：

- M2/M3 实质决策。
- 确定性计算约束。
- LLM/Embedding/向量相似度限制。
- M2 外部网络调用限制。
- 离散置信标签语义。
- m2-rules-1.0。
- m3-rules-1.0。
- 阈值及历史复现规则。

Change history 重复行已被裁决为非阻断性问题，不要求本轮修正。

分别登记：

1. 原始候选 v1.1 SHA-256。
2. PO 接受证据。
3. Architecture Owner 正式批准证据。
4. 状态更新后的实际文件 SHA-256。
5. 原始候选与 Accepted 文件逐行差异。

禁止将原始候选哈希冒充修改后文件哈希。

### 5.6 ADR Index

以实际 canonical ADR Index v1.3 为基线。

建议新增 canonical v1.4；如采用固定文件名发布，必须先独立保存 v1.3 原始字节及哈希。

新索引至少包含：

- ADR-P3-001～012。
- 实际状态。
- 审批依据及来源。
- 精确审批版本。
- 原件和集成后文件 SHA-256。
- 模块及阶段适用范围。
- ADR-P3-011 延期治理记录。
- ADR-P3-012 与 ADR-P3-010 兼容关系。
- D03 U-05 CLOSED。

不直接采用外部 v1.7 或尚未生成的 v1.8。

### 5.7 Acceptance Register

以 canonical Acceptance Register v1.0 为直接前版，建议新增 canonical v1.1。

外部同名版本独立归档。

登记全部 ADR 的真实决策依据、审批版本、原件哈希、集成后哈希、正式状态和延期范围。

若建议版本号已实际存在，停止并核验其来源，不得覆盖。

### 5.8 目标状态

| ADR | 目标状态 |
|---|---|
| ADR-P3-001～006 | Accepted |
| ADR-P3-007～010 | Accepted |
| ADR-P3-011 | Proposed / DEFERRED / NON-BLOCKING |
| ADR-P3-012 | Accepted |

目标合计：

- ADR 总数：12。
- Accepted：11。
- Proposed / DEFERRED：1。

以上是验收目标，不允许为了满足数量而强行关闭证据不充分的 ADR。

---

## 6. Canonical Registry v1.14

新增：

`docs/p3/P3_0_TASK_REGISTRY_v1.14.md`

直接承接实际仓库 canonical v1.13。

必须登记：

- S0-R 实际核验结果。
- S1～S5 实际归档结果。
- GOV-04 实际执行结果。
- D01～D05 全部 PASS。
- D05-G01～G07 全部 CLOSED。
- D03 U-05 CLOSED。
- ADR-P3-011 正式延期。
- ADR-P3-012 正式批准与集成状态。
- PO-01 / PO-02 CLOSED。
- 外部治理版本独立归档。
- B1～B6 最新状态。
- F01～F12 最新状态。
- 137 项 D05 测试全部 NOT RUN。
- S7～S9 尚未执行。

Registry v1.14 只表示本轮真实集成登记，不代表 Freeze 正式完成。

---

## 7. B1～B6 治理阻断复核

| 编号 | 验收要求 |
|---|---|
| B1 | 有效基线更正及 PO-01 正式归档 |
| B2 | ADR-P3-012 精确文本及双方批准完成集成 |
| B3 | ADR-P3-007～011 状态与正式决策一致 |
| B4 | S1～S5 正式架构审批证据真实归档 |
| B5 | D01/D04 正式 PASS 口径统一 |
| B6 | 全部恢复 PO 决策及新增 PO-01/02 正式归档 |

B4 原先包含的 GOV-05/GOV-06 尚未执行部分应独立保留为待办。

不得因为 S1～S5 审批补齐，便虚报 GOV-05/GOV-06 已批准。

---

## 8. Freeze 门禁 F01～F12

若本轮全部成功，预期登记为：

| 门禁 | 预期状态 |
|---|---|
| F01 D01～D04 PASS 及证据齐备 | SATISFIED |
| F02 D05 R1.4 PASS 及证据齐备 | SATISFIED |
| F03 G01～G07 CLOSED | SATISFIED |
| F04 ADR-P3-007～011 决策集成 | SATISFIED |
| F05 ADR-P3-012 正式批准集成 | SATISFIED |
| F06 ADR Index 同步 | SATISFIED |
| F07 GOV-05 最终一致性审查 | PENDING |
| F08 测试状态如实保留 NOT RUN | SATISFIED |
| F09 PO Freeze 确认 | PENDING |
| F10 Architect Freeze 确认 | PENDING |
| F11 最终 Freeze Manifest | PENDING |
| F12 GOV-07 Freeze 登记 | PENDING |

预期 7/12 满足，剩余 5 项待后续治理。

F08 满足表示测试状态真实登记，不表示测试通过。

F12 属于 S9 的执行结果，不是启动 S8 双签的前置条件。

最终状态以实际核验结果为准。

---

## 9. GOV-04 集成报告

新增：

`docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT.md`

必须包含：

1. 本轮授权及正式裁决依据。
2. S0-R 实际核验结论。
3. S1～S5 实际归档结果。
4. ADR 集成前后状态矩阵。
5. ADR 实质决策不变的差异证据。
6. ADR 原件及新版本完整 SHA-256。
7. Canonical 版本线关系。
8. 外部版本隔离归档结果。
9. 新增、修改、归档文件清单。
10. D01～D05 正式设计原件哈希不变证明。
11. B1～B6 最新状态。
12. F01～F12 最新状态。
13. Git HEAD 及工作区状态。
14. 未跟踪治理文件的版本控制风险。
15. 测试全部 NOT RUN 的真实声明。
16. 尚未解决的问题。
17. GOV-04 DONE / BLOCKED 实际结论。
18. GOV-05 完整审查输入清单。

---

## 10. GOV-05 审查证据包

建议生成：

`P3_0_GOV04_INTEGRATION_EVIDENCE_PACKAGE_v1.0.zip`

注意：这是 GOV-05 审查输入包，不是正式 Freeze FINAL Manifest 或批准包。

### A. 正式设计原件

- D01-R2.3。
- D02-R1.4。
- D03 v1.0。
- D04-R2.3。
- D05 R1.4。

### B. ADR 原件及集成证据

- ADR-P3-001～012 集成后实际文件。
- ADR-P3-007～011 修改前原件。
- ADR-P3-012 精确候选 v1.1。
- ADR 状态变更前后差异。
- 实质决策未发生变化的证据。

### C. 正式审批证据

- S1～S5 全部架构裁决。
- D05 R1.4 FINAL 补签。
- PO Decision Record v1.0/v1.1。
- PO-01 / PO-02 正式决策。
- PO 数据治理七项政策 ACCEPT。
- ADR-P3-011 M4 延期记录。

### D. Canonical 治理文件

- Registry v1.10～v1.14。
- ADR Index 历史及当前集成版本。
- Acceptance Register 历史及当前集成版本。
- S0 原报告。
- RECOVERY-01 恢复报告。
- S0-R 核验报告。
- GOV-04 集成报告。
- 外部并行版本归档及来源映射清单。

### E. P1/P2 冻结输入

必须提供实际原件：

- `docs/p1/P1_DESIGN.md`
- `docs/p2/P2_DESIGN.md`
- `docs/p2/API_CONTRACT_P2_V1_R2.3.md`
- `docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md`

另附 P2 Migration 0001～0006 基线及相关上游冻结证据。

不得只提供文件名、哈希摘要或引用表代替需要直接读取的完整原件。

### F. 完整性说明

包含：

- README.md。
- SHA256SUMS.txt。
- 文件路径及大小清单。
- Canonical 与外部版本来源说明。
- 文件总数。
- 清单覆盖文件验证结果。

SHA256SUMS.txt 不包含自身哈希。

另行计算 ZIP 整包 SHA-256，登记在交付报告中。

证据包生成后重新解压至独立检查目录，验证所有清单覆盖文件均可读取且哈希一致。

---

## 11. 最终交付物

| 编号 | 交付物 |
|---|---|
| D1 | P3_0_GOV_FINAL_PREFLIGHT_RECHECK_REPORT.md |
| D2 | S1～S5 正式架构裁决归档 |
| D3 | PO 正式治理决定归档 |
| D4 | P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md |
| D5 | 集成后的正式 ADR 与历史原件 |
| D6 | Canonical ADR Index 新版本 |
| D7 | Canonical Acceptance Register 新版本 |
| D8 | P3_0_TASK_REGISTRY_v1.14.md |
| D9 | P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT.md |
| D10 | P3_0_GOV04_INTEGRATION_EVIDENCE_PACKAGE_v1.0.zip |

所有交付物必须附实际路径、大小及完整 SHA-256。

保持所有历史原件，不覆盖既有版本。

---

## 12. 强制禁止事项

- 不重新设计 D01～D05。
- 不修改任何已通过设计正文。
- 不创建 D01/D04 R2.4。
- 不创建 D05 R1.5。
- 不改变 ADR 实质决策。
- 不将 ADR-P3-011 标为 Accepted。
- 不覆盖历史治理文件。
- 不伪造历史审批或代签未实际作出的决定。
- 不执行 Git Add、Commit、Push、Merge。
- 不修改源码、依赖、锁文件或 Migration。
- 不开发 ORM、API、前端或业务功能。
- 不连接数据库或执行迁移。
- 不运行或虚报业务测试。
- 不修改 m2-rules-1.0 或 m3-rules-1.0。
- 不提前批准 GOV-05。
- 不提前签署 GOV-06。
- 不提前执行 GOV-07。
- 不宣布 P3.0 Design Freeze。
- 不解锁 P3.1 Coding。

---

## 13. 停止点及验收状态

本轮必须在 S6 GOV-04 完成后停止，等待 Architecture Owner 执行 S7 GOV-05 最终独立一致性审查。

若本轮成功：

- S0-R：PASS。
- S1～S5：DONE。
- S6 GOV-04：DONE / PENDING ARCHITECT ACCEPTANCE。
- S7 GOV-05：READY FOR REVIEW。
- S8 GOV-06：PENDING。
- S9 GOV-07：PENDING。
- Canonical Registry：v1.14。
- P3.0 Design Freeze：CONDITIONAL / NOT APPROVED。
- P3.1 Coding：PO AUTHORIZED / LOCKED。

若发现阻断项，提交具体文件、哈希、冲突证据、影响范围及拟议处理方式。

禁止强行继续受影响工作包。

## 14. 正式签发

签发角色：PO 授权的 AI Architecture Owner。

签发依据：本会话已完成的架构审查裁决及 PO 正式决策。

本任务书仅授权本轮治理核验、证据归档及仓库集成，不构成实际执行完成证明，也不构成密码学数字签名或正式 Freeze 批准。

**正式执行范围：S0-R → S1～S5 证据归档 → S6 GOV-04 → STOP。**

---

> 归档说明（Governance Agent，2026-12-19）：本文件为 `P3.0-GOV-FINAL-01 v1.1` 任务书在本会话收到的原文归档，供证据追溯；属会话文本来源，不是外部签名件，也不构成密码学数字签名。