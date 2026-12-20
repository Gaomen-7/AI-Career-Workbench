# P3.0-GOV-FINAL-01 v1.1 — S0-R 恢复后基线完整性核验报告

- 文档版本：v1.0（S0-R 输出）
- 日期：2026-12-19（Asia/Shanghai）
- 任务书：`P3.0-GOV-FINAL-01 v1.1`（PO 授权的 AI Architecture Owner 于本会话签发；实际执行范围 S0-R → S1～S5 证据归档 → S6 GOV-04 → STOP）
- 执行角色：Governance Agent / Coding Agent（本会话）；本报告仅做只读核验与裁决登记，不实施业务功能
- 仓库：`D:\Project\AI Career Workbench`；数据库基线：P2 Migration `0006`（**本轮未连接数据库**）
- 裁决：**S0-R PASS**（全部预期值与实测值一致，无新阻断项；可继续正式治理集成）

## 1. 实际执行的只读命令与结果

### 1.1 Git 基线

执行命令（workdir = 仓库根目录）：

```bash
git rev-parse --abbrev-ref HEAD
git rev-parse HEAD
git worktree list
git status --porcelain
git status --porcelain -- docs/p3
git status --porcelain -- docs/adr
git diff --stat
git diff --cached --stat
```

实测结果：

| 项目 | 预期 | 实测 | 结论 |
|---|---|---|---|
| 分支 | `main` | `main` | MATCH |
| HEAD | `7e0a9bc7c82695f4c42f250d9170b1864f54d96c` | `7e0a9bc7c82695f4c42f250d9170b1864f54d96c` | MATCH |
| 工作树 | 单工作树 | `D:/Project/AI Career Workbench 7e0a9bc [main]` | MATCH |
| `git status --porcelain -- docs/p3` | `?? docs/p3/` | `?? docs/p3/` | MATCH |
| `git status --porcelain -- docs/adr` | ADR-P3-001～011 未跟踪 | 11 个 `?? docs/adr/ADR-P3-00x-*.md` / `01x`（001～011） | MATCH |
| `git diff --stat` | 空 | 空 | MATCH |
| `git diff --cached --stat` | 空 | 空 | MATCH |

`git status --porcelain` 全量另显示：`.scratch/`、仓库根历史 P2 提交包/patch 文件、`docs/dev-log/` 若干历史 P2 gate 记录、`docs/p3/` 与 `docs/adr/ADR-P3-001～011` 均为未跟踪。**tracked/staged diff 为空不代表这些文件已经纳入版本控制**；本轮未执行 Git 写操作。

### 1.2 正式设计原件核验

执行：`wc -c`、`wc -l`、`sha256sum`（实测见下表）。

| 对象 | 文件 | 预期大小 | 实测大小 | 预期行数 | 实测行数 | 预期 SHA-256 | 实测 SHA-256（小写） | 结论 |
|---|---|---:|---:|---:|---:|---|---|---|
| D01-R2.3 | `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md` | 129284 | 129284 | — | 898 | `1BFB1B208AD2751283D882EBE26FE77F12A250508068E8FFFC3F5BBAA1C91E8E` | `1bfb1b208ad2751283d882ebe26fe77f12a250508068e8fffc3f5bbaa1c91e8e` | MATCH |
| D02-R1.4 | `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` | 173153 | 173153 | — | 983 | `1EBAC38896D50B621E9D436AC4250DE4455167F5C3A750026371E2F6EDD4745F` | `1ebac38896d50b621e9d436ac4250de4455167f5c3a750026371e2f6edd4745f` | MATCH |
| D03 v1.0 | `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md` | 135822 | 135822 | — | 1127 | `9BC47688498A0ED7E2AA0E6B790CCAC2F627514728511B3F40B0F4389E3F6CF7` | `9bc47688498a0ed7e2aa0e6b790ccac2f627514728511b3f40b0f4389e3f6cf7` | MATCH |
| D04-R2.3 | `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md` | 102043 | 102043 | — | 593 | `541BE905C844F40086BBA11A49B2EC57FA82EF6B986EDB13585C479273173E7C` | `541be905c844f40086bba11a49b2ec57fa82ef6b986edb13585c479273173e7c` | MATCH |
| D05 R1.4 | `docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md` | 269454 | 269454 | 1412 | 1412 | `218FCA5F67680D4AE18B045859A5999AE3E666DBEB0A945675FB62855C4D593E` | `218fca5f67680d4ae18b045859a5999ae3e666dbeb0a945675fb62855c4d593e` | MATCH |

未发生不明变化，未修改任何正式设计文件。

### 1.3 Canonical Registry 历史核验

| 版本 | 文件 | 大小 / 行数（实测） | 预期 SHA-256 | 实测 SHA-256（小写） | 结论 |
|---|---|---|---|---|---|
| v1.10 | `docs/p3/P3_0_TASK_REGISTRY_v1.10.md` | 20519 / 138 | `EB9225620DE6A3C63A88C17EC2D983F4D232369B792A42AC4C558545B852D05B` | `eb9225620de6a3c63a88c17ec2d983f4d232369b792a42ac4c558545b852d05b` | MATCH |
| v1.11 | `docs/p3/P3_0_TASK_REGISTRY_v1.11.md` | 9587 / 99 | `93EF3D47BEFC98203D8EB85A7FDEC139C1154A61ABB3E4C3301CDDA849F3F3F2` | `93ef3d47befc98203d8eb85a7fdec139c1154a61abb3e4c3301cdda849f3f3f2` | MATCH |
| v1.12 | `docs/p3/P3_0_TASK_REGISTRY_v1.12.md` | 13519 / 115 | `88F9608CC1F89A5EBDBCAA82A0F68BA1C301F91F4A3CFF9BCDBBF15D12303D6C` | `88f9608cc1f89a5ebdbcaa82a0f68ba1c301f91f4a3cff9bcdbbf15d12303d6c` | MATCH |
| v1.13 | `docs/p3/P3_0_TASK_REGISTRY_v1.13.md` | 9757 / 82 | `D1A593D01A5617956DAC78412E9B4CB459DAB45D7B8ED929CDCF9253F9D475D0` | `d1a593d01a5617956dac78412e9b4cb459dab45d7b8ed929cdcf9253f9d475d0` | MATCH |

确认四条历史版本未被覆盖、未被外部同名 Registry 替换。

### 1.4 外部执行包核验

文件 `D:\Download\P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14.zip`：

- 实测大小 423964 bytes；实测 SHA-256 `d6023ca798fb35da59830288e0a7ce027e723f650925a0897081fe8945bd3009`，与预期 `D6023CA798FB35DA59830288E0A7CE027E723F650925A0897081FE8945BD3009` MATCH。
- 解压目录 `.scratch/gov_pkg_v1.14/P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14/`（嵌套一层）：`SHA256SUMS.txt` 共 65 条；`sha256sum -c` 结果 **65 OK / 0 FAIL**。
- `archive_originals/` 共 13 个文件（ADR-P3-007～011 五份原件、Acceptance Register v1.0、ADR-P3-012 Decision Record、D03 回执、D05 R1.4 治理复审登记、D05 R1.4 回执、Registry v1.10、ADR Index v1.3、D05 R1.4 计划），逐文件与仓库现行文件 SHA-256 比对 **13/13 MATCH**。
- 包内关键文件实测哈希（与交接/外部映射一致）：

| 文件（包内相对路径） | 大小 / 行数 | SHA-256 |
|---|---|---|
| `docs/p3/P3_0_TASK_REGISTRY_v1.11.md`（外部并行版） | 5303 / 95 | `c49370025030a111f4e22a61e105ff3e3dd6e016705075cd1a5ca6174d0bb241` |
| `docs/p3/P3_0_TASK_REGISTRY_v1.12.md`（外部并行版） | 5235 / 100 | `cfdc0997ecb4f9c992dc401a401e16409c36c94f54a7d504437e2b6b47aa7eda` |
| `docs/p3/P3_0_TASK_REGISTRY_v1.13.md`（外部并行版） | 5353 / 98 | `60607fb123d326a1107be9633c1b6716ece508f9413522da3122e603b43c0099` |
| `docs/p3/P3_0_TASK_REGISTRY_v1.14.md`（外部并行版） | 5950 / 99 | `c7cab505919ed4c925f64e275a4d2edcee993bcdf102128fd0711796d5dcf21f` |
| `docs/p3/P3_ADR_INDEX.md`（外部 v1.7） | 12461 / 113 | `5f63aeb0af918c4c02ec5791c1294b4a2a984b1a8168e926940b950793ae9105` |
| `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.1.md`（外部） | 4010 / 60 | `f99a5b6cc959979572565cf6109f021fdb0d94111ec7e369bd8a399c5467a96a` |
| `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.2.md`（外部） | 3277 / 62 | `bc6b9964be84a72848f9ae65b62cad9c6bef4e6c21afd1b9eb6b7ccf436add56` |
| `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.3.md`（外部） | 3732 / 61 | `f5f125c83d81f98ec209836724a9b746ba83f915b1db99d6030c46f0c51e8529` |
| `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.4.md`（外部） | 3846 / 65 | `8a721f5ef3e4ab9a4d077aa847061989860e145c431be11fb0fb5c5c2adc4df1` |

**同名不同内容冲突**：包内 Registry v1.11/v1.12/v1.13/v1.14 与 canonical 仓库 v1.11（`93EF3D47…F3F2`）/v1.12（`88F9608C…3D6C`）/v1.13（`D1A593D0…475D0`）/本轮将生成的 v1.14 同名不同内容；包内 Acceptance Register v1.1～v1.4 与 canonical v1.0/本轮将生成的 v1.1 同名关系需隔离。按 PO-01 正式决定，仓库 v1.10 → v1.11 → v1.12 → v1.13 为唯一 canonical 主版本线，外部同名版本只独立归档、不覆盖。

性质分类（用于集成与后续证据包）：

- 正式 PO 决定证据：`P3_0_ADR_PO_DECISION_RECORD_v1.0.md`（2723 bytes / 40 行 / `b227956c…ca95`）、`P3_0_ADR_PO_DECISION_RECORD_v1.1.md`（2966 bytes / 56 行 / `5a6a3274…46c6`）。
- 精确获批 ADR 文本：`docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md`（7273 bytes / 111 行 / `847180654b72812f8c61b0c4c726dcdaf8e88dc2e0cae330bff7bcff51a538d3` 的小写形式实测一致）。
- 并行/历史治理草案（非正式批准、需隔离）：外部 Registry v1.11～v1.14、ADR Index v1.7、Acceptance Register v1.1～v1.4、Final Architecture Consistency Review v1.0～v1.3、Design Freeze Manifest/Approval Draft v0.4、GOV 执行报告、ADR-P3-012 Decision Record v1.1～v1.3、Architecture Recommendation v1.0/v1.1、Technical Consistency Review v1.0/v1.1、D01/D04 Targeted Review、ADR-P3-011 Impact Review 等。**历史草案不得作为正式 Freeze 批准记录。**
- 技术综合/辅助输入（需核验但不替代正式裁决）：D01/D04 Targeted Review v1.0、ADR-P3-011 Impact Review v1.2、ADR-P3-012 Architecture Recommendation v1.1、Technical Consistency Review v1.0/v1.1、Final Consistency Review v1.3。

### 1.5 关键审批证据核验

| 证据 | 文件 | 大小 / 行数 | 预期 SHA-256 | 实测 SHA-256（小写） | 结论 |
|---|---|---|---|---|---|
| D05 R1.4 架构补签（S4） | `docs/p3/P3_0_D05_R1.4_ARCHITECTURE_REVIEW_FINAL.md` | 3863 / 118 | `7D756F1D52CFC358BC7C3C0BE9C35857BA3CC9EFE3F79A92C70AC57BB27C627F` | `7d756f1d52cfc358bc7c3c0be9c35857ba3cc9efe3f79a92c70ac57bb27c627f` | MATCH |
| ADR-P3-012 精确候选 v1.1 | `.scratch/gov_pkg_v1.14/.../docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md` | 7273 / 111 | `847180654B72812F8C61B0C4C726DCDAF8E88DC2E0CAE330BFF7BCFF51A538D3` | `847180654b72812f8c61b0c4c726dcdaf8e88dc2e0cae330bff7bcff51a538d3` | MATCH |
| ADR-P3-011 历史原件 | `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` | 3147 / 32 | `D060337CD1DEF32BC873AFA95CD12B58D23CEA0F462166ECC20C6618B041D557` | `d060337cd1def32bc873afa95cd12b58d23cea0f462166ecc20c6618b041d557` | MATCH |
| PO Decision Record v1.0 | 包内 `docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md` | 2723 / 40 | `B227956C7994DBFD63402A991BEB55D509F0D02BE7E7FD377670190F381CCA95` | `b227956c7994dbfd63402a991beb55d509f0d02be7e7fd377670190f381cca95` | MATCH |
| PO Decision Record v1.1 | 包内 `docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.1.md` | 2966 / 56 | `5A6A3274BB131342EE45CFF4E2A6FCD2D865578D00B467D9B071DBCCDCB546C6` | `5a6a3274bb131342ee45cff4e2a6fcd2d865578d00b467d9b071dbccdcb546c6` | MATCH |

其他只读核验（与集成相关）：`docs/p3/P3_ADR_INDEX.md` v1.3 = 8288 bytes / 68 行 / `dd4870df…7a00e` MATCH；`P3_0_ADR_ACCEPTANCE_REGISTER_v1.0.md` = 10913 bytes / 82 行 / `09f58064…ff26` MATCH；`P3_0_ADR_P3_012_DECISION_RECORD.md` = 9028 bytes / 73 行 / `a7aa7254…bea6` MATCH；`P3_0_GOV_FINAL_PREFLIGHT_REPORT.md` = 10950 bytes / 87 行 / `b718c499…da06` MATCH；`P3_0_GOV_BASELINE_RECONCILIATION_REPORT.md` = 20598 bytes / 179 行 / `dad35591…6a19` MATCH；ADR-P3-007～010 原件哈希与 1.4 节归档一致（007 `b162af6f…cfbe`、008 `a089605c…9776`、009 `9824de51…a8b`、010 `946d2450…1073`）；ADR-P3-001～006 均为 Accepted，哈希见 GOV-04 集成报告。

P1/P2 冻结输入与 Migration 基线（供给后续审查证据包，实测）：

| 文件 | 大小 / 行数 | SHA-256 |
|---|---|---|
| `docs/p1/P1_DESIGN.md` | 48046 / 970 | `e7c671615123bfc842893a277b5981dfad7477485b9e665aacf1f972ea926f52` |
| `docs/p2/P2_DESIGN.md` | 32115 / 823 | `f5729049d0c14505efb514cbc4179adb4612218a93b1d07406d6ff21230e0eb1` |
| `docs/p2/API_CONTRACT_P2_V1_R2.3.md` | 45994 / 488 | `064c372c780e9e0dec137a4fea7793c9b194f3b114e0fd6aa035a2ee130f7354` |
| `docs/DATABASE_SCHEMA_P2_T3_T5_PROPOSAL_R2.2.md` | 17068 / 219 | `b08bd3a4dad1fc715b85126b46d2deb1993ebd0cf92851e87dfdf7c7c3afba89` |
| `P2_RELEASE_CLOSEOUT_2026-12-16.zip` | 22605 | `7e2eb7a52085f0f5d0ff64f84dcec205d5a3e79c645f324e7b9904544c59c4fb` |
| `apps/api/migrations/versions/0001_baseline.py` | 510 / 23 | `a466e84faee08c734d6cf8202351e553b9b99247d9dc05e01ebad3ca9540e16c` |
| `apps/api/migrations/versions/0002_jd_intelligence.py` | 12683 / 248 | `dcdd53210b036d6bbe70e97dc7342ea6e2abc86ce5fb9b00a5c172cdce6c189a` |
| `apps/api/migrations/versions/0003_p2_project_foundation.py` | 4495 / 96 | `cd7e8bd2e8b5cb5246e638e96fc9ec3b4a93efa4e631836d8420879d1785f1c1` |
| `apps/api/migrations/versions/0004_p2_git_snapshots.py` | 7165 / 153 | `b6cc02ec36832277d1beaee381223a2900272ec4f35326d996c1c733eeae9f2a` |
| `apps/api/migrations/versions/0005_p2_engineering_evidence.py` | 5246 / 121 | `c380539b38878683c6e83bb03d5b341cf97cccead8444eb06c8a9a6a59776530` |
| `apps/api/migrations/versions/0006_p2_audit_contribution.py` | 9720 / 235 | `43ee9482c8a7957561cef70df3c5b95d82a2d533f08926a5b1901d27fce2743a` |

### 1.6 本会话正式裁决核对（来源：P3.0-GOV-FINAL-01 v1.1 §2/§14）

- D01-R2.3：**PASS**；F15/F16 CLOSED；不要求 R2.4。
- D02-R1.4：**PASS**。
- D03 v1.0：**PASS**；U-05 CLOSED（由 ADR-P3-012 固化边界）。
- D04-R2.3：**PASS**；F15/F16 CLOSED；不要求 R2.4。
- D05 R1.4：**PASS**；D05-G01～G07 全部 CLOSED；R14-01～R14-04 全部 ACCEPTED / CLOSED；137 项测试规格全部 **NOT RUN**；不要求 D05 R1.5。
- ADR-P3-001～006：维持 Accepted。
- ADR-P3-007～010：历史架构原则接受 + 恢复的 PO ACCEPT 证据具备，正式核验后集成 Accepted。
- ADR-P3-011：Architecture Owner 正式裁决 **NON-BLOCKING / FUTURE M4**；PO 已确认 **DEFERRED** 及 P3.0 Freeze 范围排除。
- ADR-P3-012 v1.1：PO 已接受精确文本，Architecture Owner 已正式 **APPROVED**；不要求 v1.2；Change history 重复行属于已接受的非阻断勘误。
- PO-01：**CLOSED**（仓库 Registry v1.10 → v1.11 → v1.12 → v1.13 为 canonical 主版本线；外部同名版本独立归档，禁止覆盖）。
- PO-02：**CLOSED**（ADR-P3-011 排除出 P3.0 Freeze 必须 Accepted 范围，延期未来 M4；保持 Proposed / DEFERRED；不授权 M4 编码）。
- PO 数据治理七项政策：ACCEPT 保持有效（记录见 `docs/p3/P3_0_TASK_REGISTRY_v1.8.md`、`docs/p3/P3_0_D05_R1.3_REVIEW_SUBMISSION.md` §5、D05 R1.4 计划 §10.7 第 5 条/§14.1.2；本轮未改动该决定）。
- 本轮归档日期：2026-12-19；裁决主体记为「PO 授权的 AI Architecture Owner（本会话）」；不伪造外部身份签名、历史日期或密码学数字签名。

## 2. 原有阻断项 B1～B6 核验与解决情况

| 编号 | 验收要求 | 当前证据 | 本轮 S0-R 后状态 |
|---|---|---|---|
| B1 | 有效基线更正及 PO-01 正式归档 | 本报告 §1.1～1.4；PO-01 正式决定（任务书 §2.3；将归档于 `P3_0_PO_GOVERNANCE_DECISION_RECORD.md`） | 满足核验前置；集成阶段归档 PO 决定后 **CLOSED** |
| B2 | ADR-P3-012 精确文本及双方批准完成集成 | 候选 v1.1 哈希 MATCH；PO Record v1.1 MATCH；Architecture Owner APPROVED（任务书 §2.2）；仓库尚未创建 ADR-P3-012 | 待 S6 集成（S3 归档 + ADR 创建 + Index/Register 同步） |
| B3 | ADR-P3-007～011 状态与正式决策一致 | 仓库五份原件仍为先前状态（007～010 Proposed、011 Proposed）；正式处置已明确（任务书 §2.2）；外部包同名更新版仅作参考 | 待 S6 集成更新状态与依据 |
| B4 | S1～S5 正式架构审批证据真实归档 | S4 FINAL 已归档 MATCH；S1/S2/S3/S5 裁决已在任务书 §2 明确，但仓库尚无对应归档文件 | 待阶段 B 归档后 CLOSED；其中 GOV-05/GOV-06 尚未执行，单列待办不虚报 |
| B5 | D01/D04 正式 PASS 口径统一 | 本会话正式裁决 D01/D04 PASS、F15/F16 CLOSED（任务书 §2.1）；Registry v1.13 仍为 PASS (HISTORICAL)/EVIDENCE PENDING | 待 S6 在 Registry v1.14/Index/Register 统一为 PASS + 证据齐备 |
| B6 | 全部恢复 PO 决策及新增 PO-01/02 正式归档 | PO Record v1.0/v1.1 原件 MATCH（在外部包）；PO-01/02 正式决定在任务书 §2.3/§2.4 | PO Record 将随外部包隔离归档并引用；PO-01/02 待新增 PO 治理决定记录归档后 CLOSED |

## 3. 新发现的冲突或缺失

- 未发现设计原件、审批证据、ZIP 包或 65 文件校验的缺失/不符。
- 已知并已登记：外部包 Registry v1.11～v1.14 与 canonical 仓库版本线同名不同内容；外部 Acceptance Register v1.1～v1.4 与 canonical 同名；外部 Index v1.7 与 canonical v1.3 不同版本线；这些按 PO-01 独立归档处理，不替换、不采用为 canonical。
- 外部包 README/Registry v1.14 将 D01/D04 R2.3 标为 SUBMITTED / ARCHITECTURE REVIEW PENDING，与本会话正式 PASS 裁决冲突；该等外部文件保持原样作为历史包证据，canonical 状态以本轮 S1/S2 归档及 Registry v1.14 为准，并在归档映射中说明。
- 已知版本映射：PO-01 决定 canonical 主版本线截至 v1.13；本轮新增 canonical Registry v1.14 由本任务书授权，仅表示本轮真实集成登记，不采用外部同名 v1.14。
- Git 风险：`docs/p3/`、`docs/adr/` 全部未跟踪，任何文件尚未进入版本控制；本轮按授权不执行 Git 写操作。

## 4. S0-R 裁决

**S0-R PASS**。全部预期值与实测值一致；基线、设计原件、历史 canonical Registry、外部执行包、关键审批证据均完整且可追溯；无新阻断。允许按任务书顺序继续 **S1～S5 证据归档 → S6 GOV-04 集成 → STOP**。

## 5. 本轮限制声明

- 本报告仅记录只读核验与正式裁决登记；未修改任何正式设计文件、历史治理文件或 ADR。
- 未连接数据库、未执行迁移、未运行任何编译/Lint/类型检查/业务测试；D05 137 项测试设计全部 NOT RUN。
- 未执行 Git add/commit/push/merge 或其他 Git 写操作。
- 未批准 GOV-05、未签署 GOV-06、未执行 GOV-07、未宣布 Freeze、未解锁 P3.1。