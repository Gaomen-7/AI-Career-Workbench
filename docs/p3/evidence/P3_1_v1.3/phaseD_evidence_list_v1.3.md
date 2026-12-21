# Phase D v1.3 证据清单与文件哈希

- 生成时间：2026-12-21（Asia/Shanghai）
- 范围：phaseD 阶段新增文件（docs/p3/evidence/P3_1_v1.3/phaseD_* + 3 个 docs/p3 文档）。`phaseD_sha256_v1.3.txt` 与 `phaseD_evidence_list_v1.3.md` 自身不入本表（避免自引用）。

| 文件（相对仓库根） | bytes | SHA-256 |
|---|---:|---|
| `docs/p3/P3_1_D03_94_TEST_LEDGER_v1.0.md` | 58064 | `ce3323802695989e796142c6440e43c28fdfbfa949909d30dfbc8813c6489ef5` |
| `docs/p3/P3_1_HANDOFF_UPDATE_v2.8.md` | 33081 | `8a72d62314841c2d1f26d922fb828234fcfc48a08fa8333018b8cb0c741be4c7` |
| `docs/p3/P3_1_UPSTREAM_ACCEPTANCE_MATRIX_v1.0.md` | 206800 | `e2a6a90657ea52344279b0695eb209be0abced33ef763f4b22b36e89bd4333fe` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d01_id_log.jsonl` | 53751 | `536cd671b0b92edcc5637f8af4b02c791ccf1278c715848132cddae9e4da7493` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d01_rerun.txt` | 673 | `ae33df1c85f78426c68fe1b0390e9a693453e1e3c3bb80fb83ff8398b6548add` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d02_id_log.jsonl` | 66052 | `5a356cbf0cfd55b8f9eff5df438d3091b655ea9926fbc7265efccd9a57d393f8` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d02_rerun.txt` | 592 | `111a4414424512eb6aaf7c5b37b1a0fa5ba54ea27bdf430e30491f11fe11b15a` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d03_id_log.jsonl` | 68440 | `47adc15ec9d5ccaaab9e3b24c5c8eded00e2a239b5efda7b30e5d4b83d75ff44` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d03_rerun.txt` | 1254 | `f35c94c3ae16d3d7071b660038cf8e168f79e8dc5bdb20f60e3fad6c0d270cd7` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d04_id_log.jsonl` | 55071 | `baed774ef3474a6d2b9c6b9366ace8329da4cff198b32651a5e7bbd2b22d4b6b` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d04_node_test.txt` | 1670 | `99e3e6db158e338db3610b45d560cce2bbdf4cc32d7d9145271a92914202138d` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_d04_web_gate.txt` | 1430 | `11d25c1f6803226d9ef3dc64b6d5137211cf8fd38557e3168bcafcf8892893ea` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_p1p2_rerun.txt` | 1334 | `61aae66c64aed3193ecb9d88c49d38e8411437dc6e17b366247b30d6fc34bfb9` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_report.md` | 6805 | `14e4f136a425a39f89ec8ac98618a844b21bdaf96dd75363461c6b9ed202b47d` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_runs.json` | 2196 | `eb99e3de7a7d12b327808c9f5c9249fc5983cfd8dc2549fd2eaf97ed4e2cef52` |
| `docs/p3/evidence/P3_1_v1.3/phaseD_start_environment.md` | 1025 | `01477604ce02c33ac342c4f5676ae11404e65442ec55c017dca98b441dddfefb` |

- 复核：`cd <repo> && sha256sum -c docs/p3/evidence/P3_1_v1.3/phaseD_sha256_v1.3.txt`（逐行 16 项，全部 OK）。