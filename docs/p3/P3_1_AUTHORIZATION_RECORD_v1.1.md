# P3.1 授权原件与限制记录 v1.1

- 生成时间：2026-12-21（Asia/Shanghai）；依据 P3.1 验收候选最后定点闭环任务书 v1.0 §E。
- 本文件只登记已存在的授权原件和限制；不补造授权、不修改原件。v1.0 原件保留未改。

## 1. G07-B01/B02（阶段三批准）

- 原件：`docs/p3/evidence/P3_1_v1.2/phase3_approval.md` — `e1a4915a10cb41d459a62820bb94bd680cc7fd9999ddfa266993196d2baa4e41`
- 本轮随附副本：`docs/p3/evidence/P3_1_v1.4/authorization/phase3_approval.md`（原字节，同 hash）。
- 结论：G07-B01/B02 继续 BLOCKED；责任主体=项目负责人；后续阶段=P3.2 或 M4 前运维阶段。批准明确排除 P3.1，非 FAIL。本轮不重复申请同一范围。
- 原文记录时间 2026-12-20T22:35+08:00。

## 2. G07-I01（阶段五授权）

- 原件：`docs/p3/evidence/P3_1_v1.2/phase5_approval.md` — `2142aa1f40985fd15c6495f0cb2b94db5fea54b9d0557c1eb73933623b1c6d78`
- 本轮随附副本：`docs/p3/evidence/P3_1_v1.4/authorization/phase5_approval.md`（原字节，同 hash）。
- I01 保留合成 / SAVEPOINT 模拟边界（不建生产备份系统、不建审计表、无公开导出/清除端点）；技术 PASS 与授权治理分列。
- **授权时间证据限制**：首轮日志 22:49+08，书面记录标注 23:05+08 → 实际授权时间 **unknown**。无法取得原始用户批准消息 → 请项目负责人/Architecture Owner 对历史授权证据限制作明示书面确认；绝不补造、回填或自批。

## 3. 历史修复复测原始输出

- `docs/p3/evidence/P3_1_v1.2/phase1_fix_rerun.txt` — `eef0f2e391b7c9bd2ad5a85a09380935df693a05953100f5b9149b251b1c2747`（本轮随附副本 `docs/p3/evidence/P3_1_v1.4/authorization/phase1_fix_rerun.txt`）。
- 原始四项 FAIL 输出已报告丢失，保持该限制，不重造。

## 4. 警告（按实际源头）

- 本轮全量 pytest 3 warnings：1× StarletteDeprecationWarning（fastapi/testclient.py，httpx 弃用）+ 2× pydantic UnsupportedFieldAttributeWarning（alias `profile_id` 位于 `tests/test_d05_g03.py::test_d05_g03_c03_catalog_write_vs_m2_m3_confirm`；alias `limit` 位于 `tests/test_p3_skills_api.py::test_m2_concurrent_generate_and_review_same_key`）。
- 未证明风险消失，不签无风险结论；未擅改依赖。

## 5. 本轮授权边界

- 未取得任何 git 写授权（commit/add/push/reset 均未执行）。
- 未取得 M4、生产迁移或生产发布授权。
- 数据库仅 `workbench_test`；仅合成数据。
