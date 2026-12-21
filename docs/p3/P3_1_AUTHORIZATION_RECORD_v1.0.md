# P3.1 授权原件与限制记录 v1.0

- 生成时间：2026-12-21（Asia/Shanghai）
- 依据：P3.1 验收候选证据整改任务书 v1.0 §5。
- 本文件只登记已存在的授权原件和限制；不补造授权、不修改原件。

## 1. G07-B01/B02（阶段三批准）

- 原件：`docs/p3/evidence/P3_1_v1.2/phase3_approval.md` — `e1a4915a10cb41d459a62820bb94bd680cc7fd9999ddfa266993196d2baa4e41`
- 本轮随附副本：`docs/p3/evidence/P3_1_v1.4/authorization/phase3_approval.md`（原字节，同 hash）。
- 结论：G07-B01/B02 继续 BLOCKED；责任主体=项目负责人；后续阶段=P3.2 或 M4 前运维阶段。批准明确排除 P3.1，非 FAIL。
- 原文记录时间 2026-12-20T22:35+08:00。

## 2. G07-I01（阶段五授权）

- 原件：`docs/p3/evidence/P3_1_v1.2/phase5_approval.md` — `2142aa1f40985fd15c6495f0cb2b94db5fea54b9d0557c1eb73933623b1c6d78`
- 本轮随附副本：`docs/p3/evidence/P3_1_v1.4/authorization/phase5_approval.md`（原字节，同 hash）。
- I01 保留合成 / SAVEPOINT 模拟边界（不建生产备份系统、不建审计表、无公开导出/清除端点）。
- **授权时间证据限制**：首轮日志 22:49+08，书面记录标注 23:05+08 → 实际授权时间 **unknown**。无法取得原始用户批准消息 → 请项目负责人/Architecture Owner 对历史授权证据限制作明示确认；绝不补造、回填或自批。技术 PASS 与授权治理分列。

## 3. 历史修复复测原始输出

- `docs/p3/evidence/P3_1_v1.2/phase1_fix_rerun.txt` — `eef0f2e391b7c9bd2ad5a85a09380935df693a05953100f5b9149b251b1c2747`（本轮随附副本 `docs/p3/evidence/P3_1_v1.4/authorization/phase1_fix_rerun.txt`）。
- 原始四项 FAIL 输出已报告丢失，保持该限制，不重造。

## 4. 警告

- 本轮全量 pytest 3 warnings：StarletteDeprecationWarning + pydantic UnsupportedFieldAttributeWarning（alias 'limit' 与 'body' 两处）。`remediation_warnings.txt` 记录原文。
- 未证明风险消失，不签无风险结论。原 v1.3 warning 分析（phaseE_warnings_analysis.md）保留。
