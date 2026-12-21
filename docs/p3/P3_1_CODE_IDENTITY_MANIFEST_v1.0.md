# P3.1 代码身份清单 v1.0（只读）

- 生成时间：2026-12-21；未执行 git 提交（未获授权）。
- HEAD：`fc9658be543a212922c4d563d5cc201a580f8dd5`；branch：`main`；worktree_dirty=True
- tracked_file_count: 550；tracked_snapshot_sha256: `0ce3d8da5e1784219dbca47da680923f76e082ae89611141a58d295d3938cb63`；worktree_status_sha256: `be6089d426b38c7437a736aed32ac4b708b9ee148bca9bb577e6457481b0fe9c`
- 说明：tracked_snapshot_sha256 = 对 git ls-files 全量排序文件内容 sha256 的稳定摘要；完整清单见 P3_1_CODE_IDENTITY_MANIFEST_v1.0.json。

## 受跟踪变更文件（11，相对 HEAD）

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `apps/api/app/main.py` | 6190 | `897b4c9981f396f4afebb6435afceca59af38d3d6f1307a3e901bf1b1d32e058` |
| `apps/api/tests/conftest.py` | 1453 | `9900cbbc4b8c25d561ad932051b0689eaca74f3d75880a6d73f490e3cc53c3e8` |
| `apps/api/tests/d05_support.py` | 12948 | `5523115cdded4132eb2bb8dcaf61d637d484c4c4df8771a14adcd34e4587d05a` |
| `apps/api/tests/d05_web.py` | 3418 | `b1970e59137d1d767c2fcccd674422df978a2dd67dbe0e9b121d831fd6ff3d59` |
| `apps/api/tests/test_d05_g01.py` | 34579 | `4b9b4ac8708d92d3efeeef70e3e52dcc13166071f17cc98de6072239b643159f` |
| `apps/api/tests/test_d05_g02.py` | 61939 | `352992c55379d0c401fbdcf1ba4ce6337db248b74243440b24e50a8badcf4122` |
| `apps/api/tests/test_d05_g03.py` | 103994 | `ed5938db0e9e0a985483ca8782623b61eaed03bbe28c7fa34b9a07acecca5568` |
| `apps/api/tests/test_d05_g04.py` | 75637 | `1644eed5b0501fb508293e40f0b3ed5b47a33cba44d6a9857d3957c82294c4b6` |
| `apps/api/tests/test_d05_g05.py` | 37526 | `1006bb497fd6c2879e61c4836033653218ab9af16e63015e670dd885c316b467` |
| `apps/api/tests/test_d05_g06.py` | 32776 | `ce946cb42c663fd932a97f994b083beeca0f075cc4d817df4b9d69fe0cd46e08` |
| `apps/api/tests/test_d05_g07_n01.py` | 66058 | `0694bcc322a029a8f2aa4db64dac5409e55ada410ec72471d9b4b4d42b3bef6e` |

## 依赖锁摘要

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `apps/api/requirements.lock` | 796 | `19c8e87ada8263496218972beecf02298dd38909b10f1cd94a6653f93b919aef` |
| `package.json` | 455 | `c6d69de1c8e69de48622f7c241f1aef99d096e6807d7f35f2595320f3c96e359` |
| `package-lock.json` | 220817 | `3eb5eafc0610a57f11b649b233de50ff655bd32de9c03e7e5e97e7c74cbea219` |

## 目标新增文件（本轮，51 个）

见 P3_1_CODE_IDENTITY_MANIFEST_v1.0.json new_target_files 数组（逐文件 sha256/bytes）。

- 新增测试：apps/api/tests/test_d05_evidence_recorder.py
- 新增证据：docs/p3/evidence/P3_1_v1.4/（全部）
- 新增文档：见该 json new_target_files
