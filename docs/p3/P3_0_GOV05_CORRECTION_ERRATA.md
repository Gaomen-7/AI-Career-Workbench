# P3.0-GOV-FINAL-01 v1.1 — GOV-05 哈希文本勘误记录（GOV05-01 / GOV05-02）

- 文档版本：v1.0
- 日期：2026-12-19（Asia/Shanghai）
- 执行角色：Governance Agent / Coding Agent（本会话）
- 依据：`docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW.md`（5933 bytes / 138 行 / SHA-256 `6D10DE0772FAF46CC77C4203A61D1037FBEED68CAD08D5D656564366B5056C45`，2026-12-19 架构裁决 **GOV-05：BLOCKED / CORRECTION REQUIRED**）§3、§6
- 性质：审计哈希文本勘误记录；不是架构裁决、不是 Freeze 批准、不宣布 P3.0 Design Freeze、不构成密码学数字签名

## 1. GOV-05 裁决登记（原文）

- 裁决：**GOV-05：BLOCKED / CORRECTION REQUIRED**。证据包完整性独立核验 PASS：ZIP `P3_0_GOV04_INTEGRATION_EVIDENCE_PACKAGE_v1.0.zip` 大小 1403989 bytes、SHA-256 `C8FFBFD866A9BD812F749B4ECB015FAA513895176AF3CDAC1B35648E754A7D3D`、内部 `SHA256SUMS.txt` 140/140 通过、0 缺失、0 错误；ADR 状态、Freeze 门禁与未越权声明一致。
- 阻断原因：两处审计哈希文本错误（GOV05-01、GOV05-02），不影响证据包内容，但影响完整哈希登记的审计准确性。
- 状态登记（按审查记录 §5）：S6 GOV-04 = CONDITIONALLY ACCEPTED（待哈希勘误闭环）；S7 GOV-05 = BLOCKED / CORRECTION REQUIRED；S8 GOV-06 = PENDING；S9 GOV-07 = PENDING；P3.0 Design Freeze = CONDITIONAL / NOT APPROVED；P3.1 Coding = PO AUTHORIZED / LOCKED。

## 2. GOV05-01 — D04-R2.3 归档哈希文本错误（已勘误）

- 涉及对象：`docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md`（2280 bytes / 43 行）
- 错误记录值（65 位，非有效 SHA-256，多 1 个 `D`）：`B73CD9EAFFFE78A3934116F3BF7FF0DF58A4BE72FDDDFC99721B932EEEBFC971B`
- 正确值（64 位，实测）：`B73CD9EAFFFE78A3934116F3BF7FF0DF58A4BE72FDDFC99721B932EEEBFC971B`
- 错误出现位置（历史文件，按原字节保留未改）：
  - `docs/p3/P3_0_TASK_REGISTRY_v1.14.md` 第 58、121 行
  - `docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT.md` 第 35、112 行
  - `docs/p3/P3_0_GOV04_DELIVERY_RECORD.md` 第 15 行
- 短哈希形式 `B73CD9EA…971B`（Registry v1.14 第 18 行、Acceptance Register v1.1 第 50 行）与正确值一致，无需更正。
- 实测命令：`Get-FileHash -LiteralPath 'docs/p3/P3_0_D04_R2.3_ARCHITECTURE_REVIEW.md' -Algorithm SHA256`
- 实测结果：`B73CD9EAFFFE78A3934116F3BF7FF0DF58A4BE72FDDFC99721B932EEEBFC971B`（与证据包内副本一致）。

## 3. GOV05-02 — P2 API Contract 归档哈希文本错误（已勘误）

- 涉及对象：`docs/p2/API_CONTRACT_P2_V1_R2.3.md`（45994 bytes / 488 行）
- 错误记录值（65 位，非有效 SHA-256，多 1 个 `A`）：`064C372C780E9E0DEC137A4FEAA7793C9B194F3B114E0FD6AA035A2EE130F7354`
- 正确值（64 位，实测）：`064C372C780E9E0DEC137A4FEA7793C9B194F3B114E0FD6AA035A2EE130F7354`
- 错误出现位置（历史文件，按原字节保留未改）：`docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT.md` 第 258 行。
- 证据包 `SHA256SUMS.txt` 原即使用正确值，包内载荷未被破坏。
- 实测命令：`Get-FileHash -LiteralPath 'docs/p2/API_CONTRACT_P2_V1_R2.3.md' -Algorithm SHA256`
- 实测结果：`064C372C780E9E0DEC137A4FEA7793C9B194F3B114E0FD6AA035A2EE130F7354`（与证据包内副本一致）。

## 4. 实测核验记录（2026-12-19）

- 字符串长度核验：错误值长度 65；正确值长度 64（对 4 个字符串逐一计数）。
- `Get-FileHash` 分别对上述两个对象实测，结果见 §2、§3。
- 位置定位：`grep` 检索 `B73CD9EA|064C372C` 于 `docs/`，命中 3 份历史文件与审查记录本身。
- 归因：仅登记文本编辑时多写 1 个字符；源文件、证据包载荷与包内 `SHA256SUMS.txt` 均正确。

## 5. 闭环动作与新增文件（审查记录 §6 第 2～4 项）

| 动作 | 文件 | 规模（bytes/行） | SHA-256 |
|---|---|---|---|
| §6-2 哈希勘误记录 | `docs/p3/P3_0_GOV05_CORRECTION_ERRATA.md`（本文件） | 见交付记录 | 见交付记录 |
| §6-3 修订版 GOV-04 报告（仅更正两处哈希字符串 + 版本说明） | `docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT_v1.1.md` | 27552 / 273 | `BCEBD27DC3D3A0335F9F9CD540E1C7CB6EF1209661C676AA29399100E1656726` |
| §6-3 Registry 增量版本（更正哈希登记并登记 GOV-05 裁决） | `docs/p3/P3_0_TASK_REGISTRY_v1.15.md` | 23479 / 164 | `9BAD454D8F5BFC7830392258C0AABBCDE5962A104F875F0C64C998A2EA1983D1` |
| §6-4 重建 GOV-05 复审输入证据包 | `P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip` | 见包外交付记录 | 见包外交付记录 |

- 包外登记：`docs/p3/P3_0_GOV05_CORRECTION_DELIVERY_RECORD.md`（登记本文件、Registry v1.15、复审证据包 ZIP 的路径/大小/完整 SHA-256 与独立复核结果）。
- 说明：本勘误记录、Registry v1.15 与复审证据包 ZIP 存在自引用，其自身哈希统一登记于包外交付记录；不写入包内文件。

## 6. 历史保留声明（审查记录 §6 第 1 项）

- 未覆盖原文件；以下原交付物/历史输入保留原字节，仍含错误字符串作为历史记录，其登记值以本勘误记录为准：
  - `docs/p3/P3_0_TASK_REGISTRY_v1.14.md`（18344 / 150 / `1C92BBC179A262FA0D71061E771133D002996C746B9A7871A8161072F71DE71F`）
  - `docs/p3/P3_0_GOV04_REPOSITORY_INTEGRATION_REPORT.md`（26470 / 272 / `C75581A61445620EF07F9543C7CFFC93E97C98790211BF1CAEE16D8F0502B916`）
  - `docs/p3/P3_0_GOV04_DELIVERY_RECORD.md`（9191 / 71 / `EBE82F8D5CFD0331A42FEF52853DB72E17998E772B8DF53F3EFC36B015CA0531`）
  - `P3_0_GOV04_INTEGRATION_EVIDENCE_PACKAGE_v1.0.zip`（1403989 / `C8FFBFD866A9BD812F749B4ECB015FAA513895176AF3CDAC1B35648E754A7D3D`）
- 未修改：D01～D05 设计原件与回执；ADR-P3-001～012；Index v1.4；Register v1.0/v1.1；S1～S5 归档；PO/M4 记录；外部包归档；P1/P2 冻结输入、Migration 0001～0006；`docs/p3/P3_0_GOV05_ARCHITECTURE_CONSISTENCY_REVIEW.md`。
- 未执行：业务代码/依赖/锁文件/Migration 修改；数据库连接/迁移/写入；编译/Lint/类型检查/任何测试（D05 137 项维持 NOT RUN）；Git 写操作；S8 GOV-06 签署；S9 GOV-07 登记；Freeze 宣布；P3.1 解锁；M4 编码授权；未代签、未改写架构裁决。

## 7. 下一步

- Architecture Owner 确认本轮哈希勘误闭环并**重新执行 S7 GOV-05 最终独立一致性审查**（复审输入：`P3_0_GOV05_CORRECTION_EVIDENCE_PACKAGE_v1.1.zip`）。
- 仅 S7 复审 PASS 后才可进入 S8 GOV-06 双签（同一最终 Manifest 完整 SHA-256，F09/F10/F11）与 S9 GOV-07 Freeze 登记（F12）；F07 在此之前保持 PENDING；Freeze 保持 CONDITIONAL / NOT APPROVED；P3.1 保持 LOCKED。
