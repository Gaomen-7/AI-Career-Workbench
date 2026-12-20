# P3.1 阶段五后全量回归与质量门复跑

- 时间：2026-12-20T23:27+08:00（本会话）
- 环境：PostgreSQL 17.12，`current_database()=workbench_test`；Python 3.13.16；pytest 8.4.2；ruff 0.17.7；mypy 2.4.1。
- 触发：阶段五 G07-I01 新增测试与文档提交（dc80d54）后，按用户指示复跑全量 pytest 与 ruff/mypy 质量门。

## 命令与结果

| 项 | 命令 | 退出码 | 结果 | 证据 |
|---|---|---:|---|---|
| 全量后端回归 | cd apps/api && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp="D:/Project/AI Career Workbench/.scratch/bt_full" tests | 0 | 760 passed, 2 warnings in 186.38s | full_backend_pytest_after_phase5.txt |
| ruff check | .venv/Scripts/ruff.exe check app tests | 1 | Found 792 errors（E501 733、F401 17、B007 11、E702 10、F841 10、I001 5、B023 3、B905 2、UP042 1） | ruff_check_app_tests.txt |
| ruff format | .venv/Scripts/ruff.exe format --check app | 0 | 96 files already formatted | ruff_format_check_app.txt |
| mypy | .venv/Scripts/mypy.exe app | 0 | Success: no issues found in 96 source files | mypy_app.txt |

## 结论

- 全量 pytest：**760 passed, 2 warnings, 0 failed，exit 0**。对照阶段一后 758 passed，增加 2 项（阶段四 G07-B03 + 阶段五 G07-I01）；无回归。
- mypy 与 ruff format：通过（exit 0）。
- ruff check：**未通过（exit 1，Found 792 errors）**。同命令在阶段五前提交 12c42eb 的临时 worktree 复测同为 792 errors，故非阶段五引入；阶段五新增 apps/api/tests/test_d05_g07_i01.py 无任何报错；属阶段一至四新增测试的既有 lint 欠账（v1.1 之后首次重跑质量门即呈现）。按实测登记，未修改代码或断言。
- 未执行：前端质量门与 E2E（v1.1 记录，本轮未复跑）。
- 附注：全量 pytest 通过 d05_support 证据夹具向 `id_logs/g01..g07.jsonl` 追加本轮运行记录（总 219 条，107 个唯一 ID，result 均为 PASS；g07 保留 1 条早前 I01 测试脚本缺陷的 FAIL 历史记录）；file_sha256.txt 已按新内容重算（45 项全 OK）。
