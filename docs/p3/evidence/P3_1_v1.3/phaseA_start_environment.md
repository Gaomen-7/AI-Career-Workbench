# P3.1 最终验收任务书 v1.0 — 阶段 A 执行记录（执行起点、环境与证据保全）

- 记录时间：2026-12-21 11:28 +0800
- 任务书：`D:/Download/P3_1_FINAL_ACCEPTANCE_TASKBOOK_v1.0.md`（15,545 bytes，SHA-256 `e49f34fdeaa31cea3204c17c14e29c906829d96bc8735c1df458d73345c88fdb`）
- 工作目录：`D:/Project/AI Career Workbench`

## 1. 执行起点（git）

- 审阅参考提交：`5918e2886bb240ed3030ebeb11a0f74815e4b5e7`（证据包所列执行结束 HEAD）。
- 实际起点 HEAD：`fc9658be543a212922c4d563d5cc201a580f8dd5`（branch `main`）。
- 参考提交→实际 HEAD 的后续提交：`fc9658b` 1 个，仅新增 2 个文档（`docs/p3/P3_1_D05_EXECUTION_RECEIPT_v1.0.md`、`docs/p3/P3_1_D05_TASKBOOK_EXECUTOR_FEEDBACK_v1.0.md`），+101 行，无代码/测试/迁移/冻结文档改动；与 v2.6 交接记载一致，作为本轮有效起点。
- 工作树：`git status --porcelain` 53 行，全部为 `??` 未跟踪（0 条 modified/deleted）；未跟踪包括 `docs/p3/P3_1_HANDOFF_UPDATE_v2.6.md`、`.scratch/`、根目录 zip/patch/.sha256 等本地产物。完整清单见 `phaseA_git_status_porcelain.txt`。
- 详细 git 记录见 `phaseA_git_details.txt`。

## 2. 环境复测（2026-12-21）

- 数据库：`workbench_test` @ 127.0.0.1:5432，`current_database()=workbench_test`，PostgreSQL 17.12（x86_64-pc-linux-musl）；`workbench_test_only=true`。使用 `Settings().test_database_url` 探测，见 `.scratch/probe_db.py`。
- 端口探测：5432 OPEN；8000 CLOSED；3000 CLOSED —— 本会话无常驻 API/Web 进程（与 v1.2 记录一致）。
- 工具链：Python 3.13.16；pytest 8.4.2；Node v26.15.0；npm 12.2.3；ruff 0.17.7；mypy 2.4.1。
- 依赖锁：`apps/api/requirements.lock` 43 行 SHA-256 `19c8e87ada8263496218972beecf02298dd38909b10f1cd94a6653f93b919aef`；`package-lock.json` 6260 行 SHA-256 `3eb5eafc0610a57f11b649b233de50ff655bd32de9c03e7e5e97e7c74cbea219`。
- 明细见 `phaseA_toolchain_versions.txt`。

## 3. v1.2 证据只读基线与保全

- `docs/p3/evidence/P3_1_v1.2/file_sha256.txt` 校验：**45/45 OK**（任何运行之前）。
- 证据包 ZIP SHA-256 = `b5777c48d8dfc206af0e353012fcb080fb0927359af864bd27ab6c8f3053bc68`，与 `.zip.sha256` 侧车一致（52 条目）。
- `docs/p3/evidence/P3_1_v1.2/` 下 27 个文件的基线 SHA-256 已记录于 `phaseA_v12_evidence_hashes_before.txt`；运行后复算比对。见 `phaseA_v12_sha_verify.txt`。
- 本轮所有新运行日志只写入 `docs/p3/evidence/P3_1_v1.3/`（新建）；不改 v1.2 归档 JSONL 或哈希清单。`d05_support.py` 的 `EVIDENCE_DIR` 现硬编码 v1.2，阶段 C 之前改为按本轮目录配置。

## 4. 阶段 A 结论

- 阶段 A 完成：起点、环境、证据保全三项均已取得实测记录。
- 本轮未改动任何受版本控制文件（除新建 `docs/p3/evidence/P3_1_v1.3/` 证据记录）。
- 下一阶段：阶段 B — 修复 ruff 质量门。
