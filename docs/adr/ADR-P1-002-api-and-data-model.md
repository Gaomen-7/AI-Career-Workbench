# AI Career Workbench V3.0

日期：2026-12-15 ｜ 阶段：P1-T0b — Architecture Decision & Design Freeze

## ADR-P1-002 — API and Versioned Data Model

**状态：Accepted**

**背景：** 原架构将 POST /jobs 的保存与分析合并；原数据库模型将 JD 原文与岗位记录耦合，不足以支持历史原文、重复分析和证据追溯。

**决策：** POST /jobs 只创建岗位与 JD Revision，返回 201；POST /jobs/{id}/analyses 启动异步分析，返回 202。新增 job_revisions、jd_analyses、requirement_evidence、idempotency_records；扩展 jobs、runs、requirements。P1 不创建 profiles。

**后果：** JD Revision、Analysis、Run 独立版本化；历史报告可追溯；数据库通过 0002 增量迁移实现，不修改 0001。

**修订记录（2026-12-15，PO 批准设计修订）：** ADR-P1-006 为 requirements 新增 `requirement_type_source`（BR-05 方案 A），Analysis `schema_version` 升级为 1.1；ADR-P1-007 确立 Revision 双重去重（content_hash + 规范化 metadata_json 同时一致才复用）。本 ADR 原决策继续有效；字段与约束细则以 P1_DESIGN.md 1.3 §5 为准。