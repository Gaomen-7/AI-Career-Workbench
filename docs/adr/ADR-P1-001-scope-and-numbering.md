# AI Career Workbench V3.0

日期：2026-12-15 ｜ 阶段：P1-T0b — Architecture Decision & Design Freeze

## ADR-P1-001 — Scope and Feature Numbering

**状态：Accepted**

**背景：** 原 PRD 使用全局 F01–F08；P1 交接模块表又把 JD Parser、Skill Extractor 等重新编号为 F02–F06，造成语义冲突。原 Roadmap P1 退出标准 F01–F03 也与当前仅做岗位侧 JD 分析的范围冲突。

**决策：** 当前 P1 仅交付 F01 — JD Intelligence。内部模块使用 P1-01–P1-07；F02 Skill Gap Analysis 与 F03 Job-Oriented Project Builder 后移，不重编号 P2–P6。

**后果：** PRD、Roadmap、Handover 与 P1 设计统一编号；Roadmap P1 退出标准改为 F01 / P1-01–P1-07。