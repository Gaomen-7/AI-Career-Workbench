# ADR 集成差异与实质决策未变证据

- 日期：2026-12-19
- 依据：`P3.0-GOV-FINAL-01 v1.1` §5.3 / §5.5；`docs/p3/P3_0_PO_GOVERNANCE_DECISION_RECORD.md`；`docs/p3/P3_0_ADR_P3_012_ARCHITECTURE_APPROVAL.md`

## 1. 修改前原件保存

修改前原件原字节保存于 `docs/p3/governance_evidence/adr_preintegration_v1/`：

| 原件 | 大小 / 行数 | SHA-256（实测） |
|---|---|---|
| ADR-P3-007 原件 | 3343 / 31 | `B162AF6FC036CFA303145172D77C5D330DE6019BE39EFE46DDC9F14E55A2CFBE` |
| ADR-P3-008 原件 | 3191 / 31 | `A089605C2D05256EB44C4BE88AAD29342C28D113B593BDF22127142EDFE99776` |
| ADR-P3-009 原件 | 3231 / 31 | `9824DE5146398246DF00462E4635CCDC7A51BCBC0D543410E091BD06CF26DA8B` |
| ADR-P3-010 原件 | 3455 / 31 | `946D245065879DCA9805E6705333B0AA2AB9F645999066064A03D1A8DDF01073` |
| ADR-P3-011 原件 | 3147 / 32 | `D060337CD1DEF32BC873AFA95CD12B58D23CEA0F462166ECC20C6618B041D557` |
| ADR-P3-012 候选 v1.1 | 7273 / 111 | `847180654B72812F8C61B0C4C726DCDAF8E88DC2E0CAE330BFF7BCFF51A538D3` |

## 2. 集成后实际文件与差异

| ADR | 集成后大小 / 行数 | 集成后 SHA-256 | 差异文件 | 差异文件 SHA-256 |
|---|---|---|---|---|
| ADR-P3-007 | 4024 / 39 | `376F6DF381DBB0FC26E579B1E4D4CE5E887AE703C47747326710EAF5B12A3E54` | `ADR-P3-007_before_after.diff` | `9664C52C5AE5924ED2B62AE4FF703276196EF61ABC569CE2C6B744F4B31BE29C` |
| ADR-P3-008 | 3858 / 39 | `FB879CCAC751BF085E6DC7962F329F106814F58305CBE25B23B2B92B0F72E1F7` | `ADR-P3-008_before_after.diff` | `BB484DDFF99972D6F5A3C980B0C43AA3E71E16728711163B30A6A246874FB6A5` |
| ADR-P3-009 | 3890 / 39 | `4CD844D6AE0D5AAB7F2D81D5FA452BD63D82368F189090E29CA4626190A726EE` | `ADR-P3-009_before_after.diff` | `7C3E7E1C5C45FE50B20CF87051F7842B26E836AD05070C92A1BEBEBABD51BECB` |
| ADR-P3-010 | 4268 / 39 | `8970C8885A06356EDB7DA3DD8040F597C1D16AF869C7F51DAA2B9AE2E3572624` | `ADR-P3-010_before_after.diff` | `5D253ECD76948C87F20C3EA9259DA42520BA65B3101431C571E8C1AEFB859121` |
| ADR-P3-011 | 4299 / 42 | `5F2297D6CA8C552B6A9095582CBFAB1755CCB66CCE4569F2CBD46FE331029EF4` | `ADR-P3-011_before_after.diff` | `84A156E50581B13D3F548C81EB97F9588797FA39A9357C047195606F2C8D3063` |
| ADR-P3-012 | 8040 / 115 | `B5610E078F5CD99883C2903CDBE3D3C097305ABE803CB91A03F762F6F1515A67` | `ADR-P3-012_candidate_to_accepted.diff` | `49B15219EC8ADA0A495634CDCF9F37BACD3BD2C942FDFABBE6D9371A02F937AB` |

## 3. 实质决策未变结论

- **ADR-P3-007～010**：与 `adr_preintegration_v1/` 原件逐行 diff 后，变更仅为 (a) 首部状态行由 Proposed 改为 Accepted 并补充批准依据；(b) 文末追加「PO 正式接受登记（2026-12-18）」治理区块。Context / Decision / Consequences 等决策正文所有行未改；历史 R2.1 治理更正说明保留原样并在新增区块注明由本次状态更新取代。
- **ADR-P3-011**：变更仅为 (a) 首部状态行补充 `Proposed/DEFERRED/NON-BLOCKING/Excluded/Future M4 Governance` 信息；(b) 文末追加「治理状态登记（2026-12-19）」区块。原决策正文未改；状态仍为 Proposed，未改为 Accepted，未删除。
- **ADR-P3-012**：与精确候选 v1.1（`84718065…538D3`）逐行 diff 后，变更仅限 Status 行、Approval references/集成日期元数据、Acceptance and implementation status 的治理状态字段，以及 Change history 中状态记录；Context / Decision / Decision drivers / Alternatives considered / Consequences / Compatibility and impact / References 全部未改，含 M2 无 LLM/Embedding/向量相似度/无数值置信度/零外部网络调用条款、M3 确定性/无 LLM/无嵌入/无数值总分条款、离散置信标签语义、`m2-rules-1.0` / `m3-rules-1.0` / 阈值/历史复现规则。Change history 重复 v1.1 行保留，未修正。
- **ADR-P3-001～006**：本轮未修改任何字节（与 .pad 前初始哈希一致），状态均为 Accepted。

## 4. 外部包同名版本对照

- 外部包 `docs/adr/ADR-P3-007～010` 更新版与对应原件差异经检查也仅为状态行 + PO 接受登记区块，无实质决策差异；但外部引用路径为外部历史布局，canonical 采用「仓库原件 + 本轮治理更新」，不直接复制外部文件。
- 外部包 `docs/adr/ADR-P3-011` 为 Proposed/PO DEFER 版本；canonical 在其基础上增加 S5 分类与 PO-02 范围排除登记，保留实质正文。
- 外部包 `docs/adr/ADR-P3-012` 即精确候选 v1.1 原件，未改动，作为独立候选保存。
- 上述对照仅作为核验输入；正式结论以本文件 §3 与 GOV-04 集成报告为准。