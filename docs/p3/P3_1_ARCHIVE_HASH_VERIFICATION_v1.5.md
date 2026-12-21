# P3.1 归档哈希校验 v1.5

- 生成时间：2026-12-21；对象：`docs/p3/evidence/P3_1_v1.1/**`、`P3_1_v1.2/**`、`P3_1_v1.3/**`、`P3_1_v1.4/**` 全部文件（196 个）。
- 快照：`docs/p3/evidence/P3_1_v1.5/stageA_archive_snapshot_v1.1_v1.4.sha256`（196 行）。
- 校验命令：`sha256sum -c docs/p3/evidence/P3_1_v1.5/stageA_archive_snapshot_v1.1_v1.4.sha256`
- 结果：exit 0；**196/196 OK，0 项失败，0 drift**。原始输出：`docs/p3/evidence/P3_1_v1.5/stageA_archive_verify_v1.1_v1.4.txt`。
- 结论：v1.1–v1.4 历史证据与文档未在本轮被修改；本轮新证据只写入 `docs/p3/evidence/P3_1_v1.5/`。
- 历史失败保留：v1.3 的 16 个历史 FAIL 与 phaseE 首轮 E2E FAIL、v1.4 的 attempt1 失败记录原处保留。
- 说明：v1.1–v1.4 的证据目录只作为归档对象校验；其文档版本（矩阵/台账/N01）亦在快照内，未被覆盖。
