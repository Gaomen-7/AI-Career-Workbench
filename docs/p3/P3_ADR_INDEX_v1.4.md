# P3.0 ADR 索引（正式编号与治理状态总表）v1.4

- 文档版本：**1.4**（canonical 集成：S1～S5 正式裁决归档、ADR-P3-007～012 治理状态集成、外部包 v1.14 独立归档）
- 日期：2026-12-19
- 基线：实际仓库 `docs/p3/P3_ADR_INDEX.md` v1.3（保留原字节未改）；本文件为新版本文件，不覆盖历史
- 维护依据：`P3.0-GOV-FINAL-01 v1.1` §2 / §4 / §5 / §6 / §14；PO 正式治理决定记录 `P3_0_PO_GOVERNANCE_DECISION_RECORD.md`；S1～S5 归档文件；PO Decision Record v1.0/v1.1（外部原件隔离归档）
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`（main）；数据库基线：P2 Migration `0006`（本轮未连接数据库）
- 归档目录：`docs/adr/`；历史 ADR-P3-001～011 原件保存于 `docs/p3/governance_evidence/adr_preintegration_v1/`，ADR-P3-012 候选 v1.1 独立保存
- 约束：保留 ADR-P3-001～006 正式编号与内容；已归档 ADR 编号与文件不改名、不重排；不丢失任何历史决策；本索引仅登记状态与依据，不构成编码授权

## 1. 正式编号与治理状态总表（ADR-P3-001 ～ ADR-P3-012）

| 正式编号 | 文件 | 标题 | 当前状态 | 审批依据 / 精确审批版本 | 适用模块 / 阶段 |
|---|---|---|---|---|---|
| ADR-P3-001 | `docs/adr/ADR-P3-001-reuse-p1-jd-intelligence.md` | Reuse P1 JD Intelligence Domain | **Accepted** | System Architect《P3.0 架构决策与任务拆解》Part I；PO 2026-12-17 接受方向；R1 归档 | M1/M2/M3 复用 P1 JD 领域；P3.0 设计 |
| ADR-P3-002 | `docs/adr/ADR-P3-002-career-skills-vs-engineering-evidence.md` | Separate Career Skills from Engineering Evidence | **Accepted** | 同上 | M1/M2/M3、P2 证据边界；P3.0 设计 |
| ADR-P3-003 | `docs/adr/ADR-P3-003-versioned-gap-analysis.md` | Versioned and Reproducible Gap Analysis | **Accepted** | 同上 | M3 Gap Analysis；P3.0 设计 |
| ADR-P3-004 | `docs/adr/ADR-P3-004-simplified-chinese-default.md` | Simplified Chinese as Default UI Language | **Accepted** | 同上 | D04 / 前端界面语言；P3.0 设计 |
| ADR-P3-005 | `docs/adr/ADR-P3-005-single-user-authentication-deferred.md` | Single-user Scope and Authentication Deferred | **Accepted** | 同上 | P3.0 范围与认证延后 |
| ADR-P3-006 | `docs/adr/ADR-P3-006-preserve-p2-evidence-trust-model.md` | Preserve P2 Evidence Trust Model | **Accepted** | 同上 | 证据信任模型；P3.0 设计 |
| ADR-P3-007 | `docs/adr/ADR-P3-007-design-execution-separation-no-coding-runtime.md` | Separation of Design and Execution; No Coding Runtime | **Accepted**（2026-12-19 集成） | 架构师 R2 原则接受（2026-12-18）+ PO 2026-12-18 正式 ACCEPT（PO Decision Record v1.0） | 设计/执行职责分离；P3.0 及后续阶段；不建设 Coding Runtime |
| ADR-P3-008 | `docs/adr/ADR-P3-008-file-package-first-agent-handoff.md` | File-Package-First Handoff to External Agents | **Accepted**（2026-12-19 集成） | 架构师 R2 原则接受 + PO 2026-12-18 正式 ACCEPT（PO Decision Record v1.0） | 外部 Agent 文件包交接；P3.0 |
| ADR-P3-009 | `docs/adr/ADR-P3-009-blueprint-project-lifecycle-separation.md` | Blueprint 与 P2 Project 生命周期分离 | **Accepted**（2026-12-19 集成） | 架构师 R2 原则接受 + PO 2026-12-18 正式 ACCEPT（PO Decision Record v1.0） | Blueprint（未来 M4）与 P2 Project；P3.0 设计 |
| ADR-P3-010 | `docs/adr/ADR-P3-010-replaceable-llm-provider.md` | Replaceable LLM Provider | **Accepted**（2026-12-19 集成） | 架构师 R2 原则接受 + PO 2026-12-18 正式 ACCEPT（PO Decision Record v1.0）；不授权 P3.0 真实 LLM / 不放宽 M2/M3 与 P2 fixture 约束 | Provider 架构；M2/M3/后续 LLM 相关能力；P3.0 设计 |
| ADR-P3-011 | `docs/adr/ADR-P3-011-published-blueprints-task-packages-immutable.md` | Published Blueprints and Task Packages Are Not Silently Overwritten | **Proposed / DEFERRED / NON-BLOCKING / P3.0 Accepted Scope: Excluded** | PO 2026-12-18 DEFER（PO Decision Record v1.0）+ Architecture Owner 2026-12-19 正式分类 NON-BLOCKING / FUTURE M4（S5 归档）+ PO-02 CLOSED 2026-12-19 | 已发布 Blueprint/任务包；延期至未来 M4 治理；不阻塞 P3.0 Freeze；不授权 M4 |
| ADR-P3-012 | `docs/adr/ADR-P3-012-deterministic-m2-m3-no-llm-embeddings-numeric-confidence.md` | Deterministic M2/M3 Processing; No LLM, Embeddings or Numeric Confidence | **Accepted**（2026-12-19 集成） | 精确候选 v1.1；PO 2026-12-18 ACCEPT 精确 v1.1（PO Decision Record v1.1）+ Architecture Owner 2026-12-19 正式 APPROVED（S3 归档）；不要求 v1.2 | M2 JD Skill Mapping / M3 Gap Analysis 核心处理路径；P3.0 设计；与 ADR-P3-010 兼容（见 §2） |

合计：ADR 总数 **12**；**Accepted 11**（001～010、012）；**Proposed / DEFERRED / NON-BLOCKING 1**（011）。

### 1.1 原件与集成后文件 SHA-256（分别登记，不混用）

| 编号 | 审批版本原件 / 候选 SHA-256 | 集成后实际文件 SHA-256 | 说明 |
|---|---|---|---|
| ADR-P3-001 | `3D0FB4F901FA26A09FA154AD1837B848395F3E01AD85DB391337BEC54743A827` | 同左（未改） | 1504 bytes / 23 行，Accepted |
| ADR-P3-002 | `AD5AA2D02492191D6F3665C7BA04C62E89E554FDC8D4B1E29FA03A0F55733F9A` | 同左（未改） | 1584 bytes / 25 行，Accepted |
| ADR-P3-003 | `D7368618BBB60C784EABBF57FA2B4FE1315EC35E465DF94A1449C20FF1EBBBDB` | 同左（未改） | 1571 bytes / 27 行，Accepted |
| ADR-P3-004 | `EB94B5571BD4CC2197B166E6499E5CDDDD55260D55BF859338EA3D2CAF6D8D5D` | 同左（未改） | 1354 bytes / 33 行，Accepted |
| ADR-P3-005 | `DADCCD359BDC2DBCD9A979EF442FC6D37E72F5BBE98FE0C3C1B4635D84807FE5` | 同左（未改） | 1318 bytes / 23 行，Accepted |
| ADR-P3-006 | `620CADF0F64506C6F5DC15F2165CE3CA0A43920000CC3FD265316B1E2B3CE734` | 同左（未改） | 1287 bytes / 23 行，Accepted |
| ADR-P3-007 | 原件 `B162AF6FC036CFA303145172D77C5D330DE6019BE39EFE46DDC9F14E55A2CFBE` | `376F6DF381DBB0FC26E579B1E4D4CE5E887AE703C47747326710EAF5B12A3E54` | 4024 bytes / 39 行；治理状态更新 |
| ADR-P3-008 | 原件 `A089605C2D05256EB44C4BE88AAD29342C28D113B593BDF22127142EDFE99776` | `FB879CCAC751BF085E6DC7962F329F106814F58305CBE25B23B2B92B0F72E1F7` | 3858 bytes / 39 行；治理状态更新 |
| ADR-P3-009 | 原件 `9824DE5146398246DF00462E4635CCDC7A51BCBC0D543410E091BD06CF26DA8B` | `4CD844D6AE0D5AAB7F2D81D5FA452BD63D82368F189090E29CA4626190A726EE` | 3890 bytes / 39 行；治理状态更新 |
| ADR-P3-010 | 原件 `946D245065879DCA9805E6705333B0AA2AB9F645999066064A03D1A8DDF01073` | `8970C8885A06356EDB7DA3DD8040F597C1D16AF869C7F51DAA2B9AE2E3572624` | 4268 bytes / 39 行；治理状态更新 |
| ADR-P3-011 | 原件 `D060337CD1DEF32BC873AFA95CD12B58D23CEA0F462166ECC20C6618B041D557` | `5F2297D6CA8C552B6A9095582CBFAB1755CCB66CCE4569F2CBD46FE331029EF4` | 4299 bytes / 42 行；保持 Proposed，追加延期/分类登记 |
| ADR-P3-012 | 精确候选 v1.1 `847180654B72812F8C61B0C4C726DCDAF8E88DC2E0CAE330BFF7BCFF51A538D3`（7273 bytes / 111 行） | `B5610E078F5CD99883C2903CDBE3D3C097305ABE803CB91A03F762F6F1515A67`（8040 bytes / 115 行） | 仅治理状态/接受依据/历史元数据更新；决策正文未改 |

### 1.2 审批证据路径

- ADR-P3-007～010：PO Decision Record v1.0 `docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.0.md`（`B227956C…CA95`）；PO-01/PO-02 归档 `docs/p3/P3_0_PO_GOVERNANCE_DECISION_RECORD.md`（`D46CBB50…12DD`）。
- ADR-P3-011：S5 `docs/p3/P3_0_ADR_P3_011_ARCHITECTURE_SCOPE_CLASSIFICATION.md`（`186B3B91…6C97`）；PO-02 记录同上；延期清单 `docs/p3/P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md`（`56B574BB…8CD5`）。
- ADR-P3-012：S3 `docs/p3/P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md`（`D8865301…51FB`）；PO Decision Record v1.1 `docs/p3/governance_evidence/external_package_v1.14/extracted/docs/p3/P3_0_ADR_PO_DECISION_RECORD_v1.1.md`（`5A6A3274…46C6`）。
- D01/D04 正式 PASS 证据：`docs/p3/P3_0_D01_R2.3_ARCHITECTURE_REVIEW.md`、`docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md`。
- 外部并行 Index v1.7（`5F63AEB0…9105`）未采用；未生成的 v1.8 不采用；外部版本隔离归档见 `docs/p3/governance_evidence/external_package_v1.14/ARCHIVE_MAP.md`。

## 2. 专项治理登记

### 2.1 ADR-P3-011 延期治理记录

- 状态：Proposed；PO Disposition：DEFERRED；Architecture Classification：NON-BLOCKING；Mandatory P3.0 Accepted Scope：Excluded；Follow-up：Future M4 Governance。
- 不改为 Accepted、不删除 ADR、不授权 M4 编码；延期边界与后续事项见 `docs/p3/P3_0_M4_DEFERRED_GOVERNANCE_ITEMS.md`。
- 相关决定：PO Decision Record v1.0（2026-12-18 DEFER）；PO-02 CLOSED（2026-12-19）；S5 正式架构分类（2026-12-19）；外部 Impact Review v1.2 仅作技术输入。

### 2.2 ADR-P3-012 与 ADR-P3-010 兼容关系

- ADR-P3-010 Accepted：建立可替换/可关闭 Provider 抽象与确定性优先原则；其 Provider 抽象本身不授予 M2/M3 核心处理使用 LLM 的权限。
- ADR-P3-012 Accepted（精确 v1.1）：对 M2/M3 核心处理路径施加更严格的模块级确定性边界（无 LLM、无 Embedding/向量相似度、无数值置信度/加权总分、M2 无外部网络调用；保留既有离散置信标签语义；不修改 ADR-P3-010 的 Provider 架构，也不放宽 P2 `project_audits.provider_name='fixture'` 约束）。
- 两者兼容：ADR-P3-010 管 Provider 架构与另行授权的未来 AI 辅助能力；ADR-P3-012 管 M2/M3 模块边界；任何放宽须经新 ADR 与正式设计复审。

### 2.3 D03 U-05 CLOSED

- D03 v1.0 §12.2 U-05（是否将 M2/M3 严格确定性、无 LLM/嵌入/数值置信度固化为 ADR-P3-012）由 ADR-P3-012 的批准/集成正式关闭：**U-05 CLOSED**。
- D03 v1.0 原件未修改（`9BC47688…6CF7`）；状态登记见 Registry v1.14 与 GOV-04 集成报告。

## 3. 编号治理规则

1. 正式编号格式 `ADR-P3-NNN`，单调递增；已归档编号不复用、不重排、不改名。
2. 新增 ADR 必须同步更新本索引并记录状态、依据、精确版本与 SHA-256。
3. 状态取值：Accepted（已接受并生效）、Proposed（提案待裁决/原则接受待治理处置）、DEFERRED（PO 暂缓/延期，作为 Proposed 的处置标签）。
4. 内容修订不得改变决策语义；改变语义须以新 ADR 替代并保留旧文件。
5. 下一个可用编号：**ADR-P3-013**。
6. 本索引不构成编码授权；P3.1 及以后阶段须按治理流程另行解锁。

## 4. 设计文档引用关系（当前有效版本）

| 设计文档 | 引用的 ADR-P3 |
|---|---|
| `docs/p3/P3_M1_CAREER_PROFILE_DESIGN_R2.3.md` | 001、002、003、005、006、007、008、009、011（历史版本 R1/R2/R2.1/R2.2 保留） |
| `docs/p3/P3_M2_JD_SKILL_MAPPING_DESIGN_R1.4.md` | 001、002、006、010、012（相关确定性边界） |
| `docs/p3/P3_M3_GAP_ANALYSIS_DESIGN.md`（v1.0） | 001、002、003、006、007、009、010、011、012；§12.2 U-05 CLOSED |
| `docs/p3/P3_FRONTEND_ZH_CN_I18N_R2.3.md` | 004、007、008（历史版本保留） |
| `docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md`（D05） | 按 D05 §11.2 记录的引用；不改变任何设计正文 |

## 5. 历史与变更记录

- v1.3（2026-12-18）：R2.3 更新；保留原文件 `docs/p3/P3_ADR_INDEX.md`，本轮未改。
- v1.4（2026-12-19）：S0-R PASS；S1～S5 归档；PO-01/PO-02 CLOSED；ADR-P3-007～010 集成 Accepted；ADR-P3-011 登记 Proposed/DEFERRED/NON-BLOCKING/Excluded；ADR-P3-012 集成 Accepted（精确 v1.1）；ADR-P3-001～006 维持 Accepted；D03 U-05 CLOSED；外部 Index v1.7 等独立归档、未采用。

## 6. 限制声明

- 本索引仅做治理状态与依据登记；未修改任何 ADR 实质决策、设计文档、代码、依赖、锁文件、Migration 或数据库。
- 未运行任何测试（D05 137 项测试设计全部 NOT RUN）；未执行 Git 写操作。
- 未宣布 P3.0 Design Freeze；GOV-05/06/07 尚未执行；P3.1 保持 PO AUTHORIZED / LOCKED。