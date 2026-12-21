# P3.1 v1.2 审阅发现更正与复核记录 v1.3

- 生成时间：2026-12-21（Asia/Shanghai）
- 原则：v1.2 历史报告、台账、摘要、MANIFEST 原件一律不改；本文件只记录复核证据与 v1.3 口径。逐项对任务书阶段 C 第 2、3 条的审阅发现。

## C-01 补齐 G07-I01 映射

- v1.2 `docs/p3/evidence/P3_1_v1.2/id_mapping_v1.2.md` 实有 107 条数据行（不含表头），与 108 个唯一 ID 相比，差集恰为 `{T-D05-G07-I01}`。
- v1.3 新文件 `docs/p3/evidence/P3_1_v1.3/d05_137_comprehensive_mapping_v1.3.md` 已含全部 137 条（含 G07-I01 行，并单列 I01 的授权与模拟层级说明）。v1.2 原文件保留不动。

## C-02 107 / 108 与“result 均为 PASS”数字更正

- 复核（v1.2 id_logs 7 文件解析）：**总 219 条记录、108 个唯一 ID、218 PASS / 1 FAIL**；唯一 FAIL = `T-D05-G07-I01` 的早期节点 `test_d05_g07_i01_full_chain_drill`（脚本缺陷；修后 PASS，各 ID 最新记录均 PASS）。`g01=15, g02=23, g03=25, g04=16, g05=15, g06=11, g07=3（N01/B03/I01）` → 108。
- 因此：
  - `docs/p3/evidence/P3_1_v1.2/phase5_quality_gate_summary.md:22` 的“总 219 条，107 个唯一 ID，result 均为 PASS”应更正为：“总 219 条，**108 个唯一 ID，218 PASS / 1 FAIL（I01 早期脚本 FAIL 历史），各 ID 最新记录均 PASS**”。（该句同时把 1 条 FAIL 说成“均为 PASS”，与同句括号自述矛盾。）
  - `docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.2.md:77,81`、`P3_1_HANDOFF_UPDATE_v2.5.md:29`、`P3_1_HANDOFF_UPDATE_v2.6.md:31` 的“107 个唯一 ID”应为 **108**。
  - 对应 107 行 id_map → 新 137 行 comprehensive mapping；v1.2 原文保留。
- v1.3 计数：137 = PASS 135 / FAIL 0 / BLOCKED 2 / NOT RUN 0；108 新 ID 最新 PASS + 27 沿用 PASS + 2 BLOCKED。

## C-03 MANIFEST.md 自身是否被外层 SUM 覆盖

- 复核 v1.2 证据包 `P3_1_D05_ACCEPTANCE_EVIDENCE_PACKAGE_v1.2_2026-12-21.zip`：`SHA256SUMS.txt` 实为 **51 行 = 50 载荷 + 1 行 `MANIFEST.md`**，其行：`e8f230d5a6095174cd57af78285bdb6a81ce86e345ac340495bff20d9134bd06  MANIFEST.md`；`.scratch/build_p5_package.py` 第 66–68 行 `all_for_sum.append(('MANIFEST.md', hashlib.sha256(manifest_bytes).hexdigest()))`。
- 故 v1.2 MANIFEST.md 第 65 行“MANIFEST.md 自身不在所列清单和 SUM 中”：前半对（不在 50 行载荷清单），**后半错（在外层 SHA256SUMS 内）**。v1.3 口径：**外层 SHA256SUMS 覆盖 50 载荷 + MANIFEST.md 共 51 项；MANIFEST 正文的 50 行清单不含自身**。在 v1.3 证据清单/后续重建包时按此改；v1.2 原件保留。

## C-04 执行前后 HEAD / 提交授权 / 起点事实（对照本地 git 记录）

本地 git 实测链（`git log --format='%h %ci %s' ba6703f^..fc9658b`）：

| 提交 | 时间（+0800） | 说明 |
|---|---|---:|
| ba6703f | 2026-12-20 20:01:16 | v1.1 台账/报告/证据/交接（**阶段一实际起点 HEAD**） |
| 4227afd | 2026-12-20 21:41:11 | 阶段一/二 + v1.2 证据 |
| 6e6b0b6 | 2026-12-20 22:33:05 | 阶段四 B03 矩阵 |
| 12c42eb | 2026-12-20 22:42:51 | 阶段三/四文档 |
| dc80d54 | 2026-12-20 23:18:11 | I01 与授权 |
| 0fa9bb4 | 2026-12-20 23:23:43 | 交接 v2.5 |
| 5918e28 | 2026-12-20 23:34:01 | 阶段五后全量回归/质量门证据 |
| fc9658b | 2026-12-20 23:41:57 | 回执/反馈两份文档 |

- `git rev-parse 4227afd^` = `ba6703f66c8aceae06f6cb3adb6d9620e6b51746`。**阶段一实际起点 HEAD 是 ba6703f**（`phase1_report.md:4` 即写“实际 HEAD ba6703f”）；4227afd 是阶段一/二的结果提交，不是起点。`P3_1_D05_TASKBOOK_EXECUTOR_FEEDBACK_v1.0.md` 第 17 行（建议 2）“本轮开始执行时仓库 HEAD 已是 4227afd”应为“本轮开始执行时实际 HEAD 是 ba6703f（4227afd 尚未产生，21:41:11 vs 起点 20:01:16）”；`4bf83a8` 只是任务书所引基线/交接提交。
- `P3_1_D05_EXECUTION_RECEIPT_v1.0.md:8-9` 的“执行基线 4bf83a8 / 执行结束 HEAD 5918e28”是**阶段五后证据时点的 HEAD**，不是回执文件入库后的当前 HEAD（回执/反馈提交 fc9658b 之后 HEAD=fc9658b；再之后本轮 v1.3 工作树为未提交 dirty）。v1.3 表述应两分：v1.2 轮次证据截止 5918e28；回执/反馈文档提交 fc9658b；当前工作树以测试时“commit+dirty 摘要”的 `code_identity` 记录。
- `P3_1_REPAIR_EXECUTION_REPORT_v1.2.md:6` “除用户明确授权的 4227afd 提交外未执行 Git 写操作”与同文件第 3 行、全文列的 6 个提交及 stage 证据矛盾（该句只列 1 个授权提交）。v1.3 口径：**v1.2 轮次实际有提交链 `4227afd→6e6b0b6→12c42eb→dc80d54→0fa9bb4→5918e28→fc9658b`；授权记录见各阶段文本（phase3_approval.md、phase5_approval.md 及本轮用户指令），不得只写 4227afd**。原文保留不改，以本更正为准。

## C-05 I01 授权时间 vs 书面记录时间（证据限制）

- 首轮 I01 结构化日志：`started_at=2026-12-20T14:49:37.353621+00:00`（= **22:49:37 +08**）、result FAIL（`id_logs/g07.jsonl`，旧 `test_d05_g07_i01_full_chain_drill`）；22:49:57 +08 下一轮 PASS。
- `docs/p3/evidence/P3_1_v1.2/phase5_approval.md:3` 写“记录时间：2026-12-20T23:05+08:00”；文件 mtime 为 Dec 20 22:49（同一分钟近首轮）。
- 现有可取得材料**没有原始用户消息时间戳**；该文件是执行端自述的授权记录（第 9 行“本会话用户（项目负责人）在会话问答中选择……”），无法独立证明“授权发生在首轮 22:49 之前”。23:05 晚于 22:49 约 16 分钟、且与 mtime 22:49 不一致。
- v1.3 只引用实际授权记录（phase5_approval.md 授权内容），**不补造时间**；注记“记录时间 23:05 与首轮日志 22:49 存在上述证据限制，实际授权发生时间 unknown”。不改变 I01 的 PASS。

## C-06 四个历史 FAIL 的原始运行输出 / 四项修复节点 / 完整 SHA / 复测输出

- **原始运行输出不可取得**：全工作区搜索 `101 passed` / `4 failed` 只命中 `phase1_report.md:37`、`P3_1_REPAIR_EXECUTION_REPORT_v1.2.md:39`、`P3_1_D05_EXECUTION_RECEIPT_v1.0.md:17` 的叙述性引用（3 个 .md），无原始日志文件；v1.2 `id_logs` 中 4 个 ID 的现存记录均为 PASS，无 FAIL 行；`.scratch` 无 phase1 运行日志。结论：**原始输出丢失，不能恢复**；保留原报告叙述 `101 passed / 4 failed, exit 1` 与真实复测证据 `phase1_fix_rerun.txt`（4 passed, 1 warning in 2.01s, exit 0, sha256 eef0f2e3…c2747）。
- 四个修复节点（v1.2 台账）：

| ID | 节点 | 修复实现文件 | 修复前 SHA-256(ba6703f 版本) | 修复后 SHA-256(4227afd 版本) |
|---|---|---|---|---|
| T-D05-G01-N07 | apps/api/tests/test_d05_g01.py::test_d05_g01_n07_cross_revision_and_cross_owner_m1_references | apps/api/app/services/career_profiles.py | e243a99b…7ab23 | d9fdf2c3…de552 |
| T-D05-G02-N07 | apps/api/tests/test_d05_g02.py::test_d05_g02_n07_m3_snapshot_tamper_variants_rejected | apps/api/app/services/gap_analyses.py | e08935d9…cbefc | c42dc3e4…3ead |
| T-D05-G03-N10 | apps/api/tests/test_d05_g03.py::test_d05_g03_n10_commit_failure_injection | apps/api/app/main.py | 1a8c926f…bb3f9 | a8703eee…8a03a |
| T-D05-G05-N04 | apps/api/tests/test_d05_g05.py::test_d05_g05_n04_duplicate_origin_unique_and_m3_fail_closed | apps/api/app/services/gap_analyses.py | e08935d9…cbefc | c42dc3e4…3ead |

（完整 64 位哈希：career_profiles.py 前 e243a99bc648fabc9dbfcd89f9abddd524a3e5ddbb8ac34b660a224895f7ab23 → 后 d9fdf2c389b7855dca5ba1b00dec023f4cde0df6dc77834a7ee9159cd6dde552；gap_analyses.py 前 e08935d9fb9c0f9df36ffc86abf5d477fb2f7e82b911f8fe7acedff6784cbefc → 后 c42dc3e485538fa6a1b1fa731940c5f99d606a17582bc619159088564f253ead；main.py 前 1a8c926fa9cf79af881dbaf95c15543919473227ef4bbd183d6a95b0277bb3f9 → 后 a8703eee0a261bdfad50f84742660af13ec23a9d86ebaaf0c044aceb48e8a03a；tests/conftest.py（仅测试钩子）a0798d775c24a35dd7f483d8d0f8e7e70ed21b1d0f6093f7e23c3a803d3ec038 → 9b7022da8c9c4ff8ab7d50573c08c700d05bff65e49309710047e331ab2a8c23。修复文件与 v1.2 file_sha256/ MANIFEST 的 after 哈希一致。）

- 复测输出：`docs/p3/evidence/P3_1_v1.2/phase1_fix_rerun.txt`（4 passed, 1 warning in 2.01s, exit 0）。初轮 4 FAIL 原报告叙述保留（`phase1_report.md §3` 给了每个现象/修复/复测三段）。v1.3 新增本文，不改原件。

## 结论

上述更正全部是新 v1.3 文档中的口径，不修改 v1.2 历史原件。经复核：无需要改 D05 终态（135 PASS / 2 BLOCKED / 0 FAIL）。
