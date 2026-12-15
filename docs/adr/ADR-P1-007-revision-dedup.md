# AI Career Workbench V3.0

日期：2026-12-15 ｜ 阶段：P1-T1 设计修订（P1-T0b 设计冻结后的正式修正案）

## ADR-P1-007 — Revision Dual Deduplication（Revision 双重去重）

**状态：Accepted（Product Owner 2026-12-15 正式批准）**

**背景：** `job_revisions.metadata_json` 是不可变岗位元数据快照。原去重规则仅比较 content_hash，会在 JD 原文相同但 title/company/source_url 变化时复用旧 Revision，静默丢失元数据变化、破坏历史快照追溯（P1_T1_PLAN R1 复审问题 2）。

**决策：**

1. Revision 复用必须同时满足：
   - `content_hash` 相同；
   - 规范化 `metadata_json` 相同。
2. 规范化 metadata 口径：固定键 `title`、`company`、`source_url`；键排序；紧凑 JSON；`ensure_ascii=False`；缺失显式 null。不静默 trim 或改写元数据。
3. JD 原文相同但元数据任一变化 ⇒ 创建新 Revision，保留历史元数据快照。
4. 纯元数据 PATCH（不带 jd_text）不创建 Revision。
5. `content_hash` 定义不变：继续只计算 raw_jd UTF-8 字节 SHA-256。

**后果：**

- P1_DESIGN.md 1.3 §5.3/§7.4 文字同步：原"内容 hash 相同则不创建重复正文版本""只有 JD 正文实际变化时才创建新 Revision"两句按本规则修订；不带 jd_text 的纯元数据更新不创建 Revision 的语义保持不变。
- DATABASE_SCHEMA.md job_revisions 行字段不变，补充复用规则注记。
- T1 Repository `create_revision` 按双重一致判定复用；补充单元测试（规范化确定性、去重判定矩阵）与 PostgreSQL 集成测试（同原文同元数据复用、同原文异元数据新建且旧快照保留、异原文新建）。
- 元数据变化不再被静默吞没，历史元数据快照完整可追溯；版本号可能因元数据变化递增，属预期行为。
- 本 ADR 不改变其他已批准架构决策；不构成业务编码授权。