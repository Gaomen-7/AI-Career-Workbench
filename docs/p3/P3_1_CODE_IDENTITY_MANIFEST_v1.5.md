# P3.1 候选代码身份清单 v1.5（只读）

- 生成时间：2026-12-21T17:08:04+08:00；未执行 git 提交（未获授权）。
- HEAD：`fc9658be543a212922c4d563d5cc201a580f8dd5`；branch：`main`；worktree_dirty=True
- tracked_file_count：550；tracked_snapshot_sha256：`c0a1e5cac072dbcc2b520fa9de152263c2c753e854e7d4e59b8e0c0d78d931d2`；worktree_status_sha256：`0d51e165055a1459d77b2f2ec5c5724e3c695b72ee544d32f9839f11bdc9f6f2`
- canonical_file_count：551；canonical_snapshot_sha256：`c5b2ca6166a721983442c7eabecd27a468d8e1ada1c0a8657b8c7822f10fe908`
- canonical 口径：git ls-files + untracked apps/ source files + lock files (content SHA-256)；摘要=按路径排序、逐文件 path\0完整SHA256\n 的 SHA-256。
- 运行身份（最终全量 run `P3.1-v1.5-FINAL-20261221-05` / attempt 1）：canonical 553 文件，SHA `c75d434f0a5fbf1f4e909c04986fb5fe3c1fe593bd67275e24f929b843ea7527`；运行前后一致（`id_logs_final5/_session.json` `code_identity_consistent=true`）。
- 运行清单与当前清单差异：运行当时多 2 个 0 字节 untracked 临时文件 `apps/api/tmpb491_m79`、`apps/api/tmpdia806e3`（测试临时文件，运行后已消失，非源码）；其余 551 文件内容 SHA 完全一致；运行证据 `_code_identity_files.json` 原样保留。
- 说明：`apps/api/pytest-of-admin/` 为 pytest 临时目录，不纳入源码清单。

## 依赖锁摘要

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `apps/api/requirements.lock` | 796 | `19c8e87ada8263496218972beecf02298dd38909b10f1cd94a6653f93b919aef` |
| `apps/web/package.json` | 629 | `b6faedb9247edaaec41ea04e67c11d6e1a5dcd6047609104d71493178c2047e8` |
| `package-lock.json` | 220817 | `3eb5eafc0610a57f11b649b233de50ff655bd32de9c03e7e5e97e7c74cbea219` |
| `package.json` | 455 | `c6d69de1c8e69de48622f7c241f1aef99d096e6807d7f35f2595320f3c96e359` |

## 受跟踪变更文件（11，相对 HEAD）

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `apps/api/app/main.py` | 6190 | `897b4c9981f396f4afebb6435afceca59af38d3d6f1307a3e901bf1b1d32e058` |
| `apps/api/tests/conftest.py` | 1917 | `3066842d747ed134177250e64743abc8bc939f218bbac85cf52a8a119a13066f` |
| `apps/api/tests/d05_support.py` | 20001 | `9a91c8774c4374bad1942351106aaa22807a265aee6b3cf1bc6df5920996d7fc` |
| `apps/api/tests/d05_web.py` | 3418 | `b1970e59137d1d767c2fcccd674422df978a2dd67dbe0e9b121d831fd6ff3d59` |
| `apps/api/tests/test_d05_g01.py` | 34579 | `4b9b4ac8708d92d3efeeef70e3e52dcc13166071f17cc98de6072239b643159f` |
| `apps/api/tests/test_d05_g02.py` | 61939 | `352992c55379d0c401fbdcf1ba4ce6337db248b74243440b24e50a8badcf4122` |
| `apps/api/tests/test_d05_g03.py` | 103994 | `ed5938db0e9e0a985483ca8782623b61eaed03bbe28c7fa34b9a07acecca5568` |
| `apps/api/tests/test_d05_g04.py` | 75637 | `1644eed5b0501fb508293e40f0b3ed5b47a33cba44d6a9857d3957c82294c4b6` |
| `apps/api/tests/test_d05_g05.py` | 37526 | `1006bb497fd6c2879e61c4836033653218ab9af16e63015e670dd885c316b467` |
| `apps/api/tests/test_d05_g06.py` | 32776 | `ce946cb42c663fd932a97f994b083beeca0f075cc4d817df4b9d69fe0cd46e08` |
| `apps/api/tests/test_d05_g07_n01.py` | 66556 | `ff25518d89cdaeef86e93226b2863465248c0bb6dcb99900e908fc5c227b7eef` |

## 新增未跟踪源码（1）

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `apps/api/tests/test_d05_evidence_recorder.py` | 10860 | `3f591194bd514eee87024e0bf81317c891312dad8dfdb189f7db37021de2fb29` |

## 完整目标源码清单（551）

- 完整逐文件 path/bytes/SHA-256 见 `P3_1_CODE_IDENTITY_MANIFEST_v1.5.json` 的 `files` 数组。

- 复算命令：`python .scratch/v15_identity_manifest.py`（读取 git ls-files + untracked apps/ 源码 + 锁文件，输出同一 canonical 摘要）。
- patch：`P3_1_FINAL_CLOSURE_CODE_DIFF_v1.5.patch`（`git diff` 只读生成；untracked 测试源码另列完整 SHA）。

