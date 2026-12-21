# P3.1 归档前后哈希校验 v1.0

- 生成时间：2026-12-21；对象：docs/p3/evidence/P3_1_v1.2/** 与 P3_1_v1.3/** 全部文件（126）。
- 快照：remediation_archive_before.sha256（运行前） / remediation_archive_after.sha256（本轮完成后的快照，文件列表相同、sha 相同）。
- 比较：sorted 行完全一致（126 = 126），changed 0 / added 0 / removed 0 → **zero drift**。详见 remediation_archive_compare.txt。
- 历史 16 FAIL（v1.3 id_logs older）与 phaseE_ui_e2e_attempt1.log 的首轮 E2E FAIL 在原处保留。
- 本轮全量 pytest 与 v1.4 id_logs 只写 docs/p3/evidence/P3_1_v1.4/ 新目录；默认 temp（D05_EVIDENCE_DIR unset）不写任何归档（selftest 覆盖）。
