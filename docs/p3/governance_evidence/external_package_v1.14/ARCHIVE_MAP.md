# 外部执行包 v1.14 独立归档与来源映射清单

- 文档版本：v1.0
- 归档日期：2026-12-19
- 依据：PO-01 正式决定（`P3.0-GOV-FINAL-01 v1.1` §2.3；`docs/p3/P3_0_PO_GOVERNANCE_DECISION_RECORD.md`）
- 本目录性质：**独立历史证据归档**。不替换 canonical 仓库同名文件；不将外部草案/并行版本作为正式 Freeze 批准记录。

## 1. 归档内容与校验

| 项目 | 路径 | 大小 / 结果 | SHA-256 |
|---|---|---|---|
| 原始 ZIP 副本 | `original/P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14.zip` | 423964 bytes | `d6023ca798fb35da59830288e0a7ce027e723f650925a0897081fe8945bd3009` |
| 解压树 | `extracted/` | 66 文件（含 `SHA256SUMS.txt`）；65/65 校验通过（0 失败） | 清单见 `extracted/SHA256SUMS.txt` |

- 解压树与 `.scratch/gov_pkg_v1.14/P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14/` 一致，未修改任何包内文件；`SHA256SUMS.txt` 不包含自身哈希。
- `extracted/archive_originals/` 13 个原件与仓库历史文件逐文件 SHA-256 一致（见 S0-R 报告 §1.4）。
- 原始 ZIP 源文件：`D:\Download\P3_0_GOV_04_07_EXECUTION_PACKAGE_v1.14.zip`（归档时保持原字节）。

## 2. Canonical 版本线关系（PO-01）

| 版本名 | canonical 仓库（唯一主版本线） | 外部包并行版本（本归档） | 处置 |
|---|---|---|---|
| Registry v1.10 | `docs/p3/P3_0_TASK_REGISTRY_v1.10.md` `EB922562…D05B` | （包内 `archive_originals/` 同原件） | 保留 canonical 原件；不覆盖 |
| Registry v1.11 | `docs/p3/P3_0_TASK_REGISTRY_v1.11.md` `93EF3D47…F3F2` | `extracted/docs/p3/P3_0_TASK_REGISTRY_v1.11.md` `C4937002…B241`（5303 bytes / 95 行） | **同名不同内容**；外部件独立归档，不替换 canonical |
| Registry v1.12 | `docs/p3/P3_0_TASK_REGISTRY_v1.12.md` `88F9608C…3D6C` | `extracted/docs/p3/P3_0_TASK_REGISTRY_v1.12.md` `CFDC0997…7EDA`（5235 bytes / 100 行） | 同上 |
| Registry v1.13 | `docs/p3/P3_0_TASK_REGISTRY_v1.13.md` `D1A593D0…475D0` | `extracted/docs/p3/P3_0_TASK_REGISTRY_v1.13.md` `60607FB1…0099`（5353 bytes / 98 行） | 同上 |
| Registry v1.14 | 本轮新增 `docs/p3/P3_0_TASK_REGISTRY_v1.14.md`（承接 canonical v1.13） | `extracted/docs/p3/P3_0_TASK_REGISTRY_v1.14.md` `C7CAB505…C21F`（5950 bytes / 99 行） | **同名不同内容**；外部件仅作历史并行登记，不直接作为当前仓库最终登记 |
| ADR Index | canonical v1.3 `docs/p3/P3_ADR_INDEX.md` `DD4870DF…7A00E`；本轮新增 canonical v1.4 `docs/p3/P3_ADR_INDEX_v1.4.md` | `extracted/docs/p3/P3_ADR_INDEX.md`（外部 v1.7）`5F63AEB0…9105` | 外部 v1.7 仅作输入，不直接采用；不生成外部 v1.8 |
| Acceptance Register | canonical v1.0 `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.0.md` `09F58064…FF26`；本轮新增 canonical v1.1 `docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.1.md` | `extracted/docs/p3/P3_0_ADR_ACCEPTANCE_REGISTER_v1.1～v1.4.md`（`F99A5B6C…A96A`、`BC6B9964…DD56`、`F5F125C8…8529`、`8A721F5E…4DF1`） | 外部同名版本独立归档；**不覆盖 canonical v1.0 或本轮 canonical v1.1** |

## 3. 外部包文件分类与 canonical 处置

### 3.1 正式决定证据（保留原件并引用）

| 外部文件 | 性质 | 处置 / canonical 引用 |
|---|---|---|
| `extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md` | PO 正式决定记录（GOV-02/03；2026-12-18） | 原样保留；`P3_0_PO_GOVERNANCE_DECISION_RECORD.md` 与 ADR-P3-007～011 状态引用 |
| `extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.1.md` | PO 对 ADR-P3-012 精确 v1.1 的 ACCEPT（2026-12-18） | 原样保留；S3 归档、ADR-P3-012 集成引用 |

### 3.2 精确获批 ADR 文本

| 外部文件 | 性质 | 处置 |
|---|---|---|
| `extracted/docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md`（7273 bytes / 111 行 / `84718065…538D3`） | 精确候选 v1.1（PO ACCEPT + AO APPROVED） | 原样独立保存；另存 `adr_preintegration_v1/ADR-P3-012_candidate_v1.1.md`；canonical 集成文件见 `docs/adr/`（仅治理状态更新，实际哈希另行登记） |

### 3.3 外部 ADR 更新版（仅作参考，不直接采用）

- `extracted/docs/adr/ADR-P3-007～010-*.md`：含外部状态行与 PO 接受登记；经逐项比对仅治理元数据差异，但引用路径为外部历史路径。**canonical 以仓库原件 + 本轮治理更新为准**，不直接复制外部文件。
- `extracted/docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md`：外部为 Proposed/PO DEFER 版本；canonical 集成在此基础纳入 S5 NON-BLOCKING 与 P3.0 范围排除登记，保留原始实质决策。

### 3.4 并行历史草案 / 技术输入（不得作为正式批准）

- 并行治理/草案：外部 Registry v1.11～v1.14、ADR Index v1.7、Acceptance Register v1.1～v1.4、`P3_0_FINAL_ARCHITECTURE_CONSISTENCY_REVIEW*.md`（v1.0～v1.3）、`P3_0_DESIGN_FREEZE_MANIFEST_DRAFT*.md`（v0.4 等）、`P3_0_DESIGN_FREEZE_APPROVAL_DRAFT*.md`（v0.4 等）、`P3_0_GOV_03_07_EXECUTION_REPORT*.md`、`P3_0_GOV_04_07_EXECUTION_REPORT*.md`、`P3_0_ADR_P3_012_DECISION_RECORD_v1.1～v1.3.md`。
- 技术/辅助综合：`P3_0_D01_D04_R23_TARGETED_REVIEW_v1.0.md`、`P3_0_ADR_P3_011_IMPACT_REVIEW_v1.2.md`、`P3_0_ADR_P3_012_ARCHITECTURE_RECOMMENDATION*.md`、`P3_0_ADR_P3_012_TECHNICAL_CONSISTENCY_REVIEW*.md`、`P3_0_FINAL_ARCHITECTURE_CONSISTENCY_REVIEW*.md`。
- 证据副本：`extracted/evidence/`（D01/D04/D05 设计副本、回执、D05 治理复审登记等）及 `archive_originals/`：与仓库原件一致，仅作只读证据，不替代 canonical 路径。

**明确声明**：外部 `P3_0_DESIGN_FREEZE_MANIFEST_DRAFT_v0.4`、`P3_0_DESIGN_FREEZE_APPROVAL_DRAFT_v0.4`、`P3_0_FINAL_ARCHITECTURE_CONSISTENCY_REVIEW_v1.3` 等均为草案或技术综合，**不构成正式 Freeze Manifest/Approval、不构成架构/PO 批准**；本轮未以其为依据宣布 Freeze 或签署 GOV-06。

## 4. 外部包过时状态标签与 canonical 当前口径

- 外部包 README / Registry v1.14 将 D01-R2.3、D04-R2.3 记为 `SUBMITTED / ARCHITECTURE REVIEW PENDING`，并称 v1.13 PASS 标签被取代；该口径反映外部编制时的状态。
- 本会话 Architecture Owner 已正式裁决 D01-R2.3、D04-R2.3 **PASS；F15/F16 CLOSED**（见 `docs/p3/P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md`、`docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md`）；canonical 口径以 S1/S2 归档与 Registry v1.14 为准。
- 外部包对 ADR-P3-011 的 `PO DEFER / non-blocking technical recommendation / PO scope confirmation pending` 口径由本轮 S5 正式分类与 PO-02 CLOSED 记录补全；外部文件保留原样。
- 外部包对 ADR-P3-012 的 `Architecture Owner review pending` 口径由本轮 S3 APPROVED 归档补全。
- 外部 Registry v1.11～v1.14 与 canonical 同名不同内容的事实见 §2；canonical 唯一主版本线按 PO-01 执行。

## 5. 未修改声明

本目录新增文件仅为归档副本与映射说明；未修改外部包内任何原件字节。所有涉及修改的 canonical 治理文档均采用新版本文件，历史文件不覆盖。