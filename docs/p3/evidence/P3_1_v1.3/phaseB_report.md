# P3.1 最终验收任务书 v1.0 — 阶段 B 报告：恢复 ruff 质量门

- 日期：2026-12-21
- 依据：`D:/Download/P3_1_FINAL_ACCEPTANCE_TASKBOOK_v1.0.md` §3（阶段 B）
- 代码身份：`fc9658be543a212922c4d563d5cc201a580f8dd5` + 本轮未提交工作树变更（尚未提交）

## 1. 初始状态（修前）

- `cd apps/api && .venv/Scripts/ruff.exe check app tests` → exit 1，**Found 792 errors**：E501 733、F401 17、B007 11、E702 10、F841 10、I001 5、B023 3、B905 2、UP042 1（`phaseB_ruff_apptests_initial.json` / `.txt`）。
- `ruff check .` 初始 936 errors：除上述 792 外，另 144 条全部来自未跟踪 pytest 临时目录 `apps/api/pytest-of-admin/`（32 MB、7755 个文件，pytest 临时夹具的 parent.py/child.py/fake_git.py；`git ls-files apps/api/pytest-of-admin` = 0）。已核对为临时产物后原样移动到 `.scratch/pytest-of-admin_phaseB_archive/`（未删除，内容保留）；移动后 `ruff check .` 与 `ruff check app tests` 同为 792（`phaseB_ruff_dot_initial.json`）。
- 初始分布按文件：test_d05_g03 225、test_d05_g04 178、test_d05_g02 127、test_d05_g05 83、test_d05_g07_n01 71、test_d05_g06 55、test_d05_g01 44、d05_web 7、app/main.py 1、d05_support 1。

## 2. 修复顺序与中间数量

| 步骤 | 操作 | 剩余 errors |
|---|---|---:|
| 0 | 初始 | 792 |
| 1 | 对 7 个 D05 测试文件 `ruff format` | 157 |
| 2 | `ruff check --fix`（安全自动修复） | 130（E501 103、F841 10、B007 11、B023 3、B905 2、UP042 1） |
| 3 | `ruff check --fix --unsafe-fixes`（逐项复核后采用） | 106（E501 103、B023 3） |
| 4 | 手工修复 B023 3 处、d05_web JS 7 行、f-string 1 行、docstring 1 行、注释 39 行、SQL/字符串 55 行 | 0 |

最终：`ruff check app tests` → `All checks passed!` exit 0；`ruff check .` → exit 0；`ruff format --check app` → 96 files already formatted exit 0；`mypy app` → Success: no issues found in 96 source files exit 0（`phaseB_quality_gate_final.txt`）。

## 3. 语义复核（全部功能性修改）

- 安全自动修复：F401 移除未用 import（17）；I001 import 排序（5：`app/main.py` 1 + 测试 4）；均无逻辑变化。
- unsafe 自动修复（逐条检查）：B007 11 处循环变量改下划线名（`_i`/`_j`/`_name`/`_blob`）；F841 10 处删除/去掉未用赋值（保留有副作用调用，如 `expect_error(...)`、`_insert_skill(engine)`）；B905 2 处 `zip(..., strict=False)`（显式保持原最短截断语义）；UP042 1 处 `class Color(str, Enum)` 改 `class Color(StrEnum)`（枚举值语义相同，旧 import Enum 改 StrEnum）。
- 手工：`test_d05_g03.py` 3 处 B023（`do_confirm(set_id=set_id)`、`do_gconf(gid=gid)`、`do_patch(round_no=round_no)`，默认参数绑定循环变量）；`test_d05_g03.py` 长 f-string 改为先算 `rev_pid` 再拼串；`test_d05_g07_n01.py` 模块 docstring 折行；39 行注释折行；55 行 SQL/字符串字面量拆为相邻字面量（内容逐字节等价）；`d05_web.py` PROBE 原始字符串内 7 行 JS 折行。
- AST 对比（`.scratch/compare_ast_phaseB.py`，`phaseB_ast_compare.txt`）：7 个 D05 测试文件 test_ 函数数完全一致（15/23/25/16/15/11/1，共 106）；Assert 数完全一致（107/158/266/191/101/90/32，共 945）；字符串常量仅 G07-N01 docstring 变化（折行）；其他常量无差。
- `d05_support.py`：`EVIDENCE_DIR` 改为 `D05_EVIDENCE_DIR` 环境变量可配，缺省指向 `docs/p3/evidence/P3_1_v1.3/id_logs`（原 v1.2 路径硬编码）；`import os` 恢复使用（原 F401 删去后复加）。作用：新运行不再写 v1.2 归档。
- 没有删除测试节点、没有弱化断言、没有改 ruff 配置/没有 noqa。

## 4. D05 复跑（受影响节点）

- 首次复跑（字符串拆分初版丢空格 bug）：`16 failed, 92 passed, 1 warning in 75.52s`，exit 1（`phaseB_d05_rerun.txt`，失败历史保留）。例：`AND idempotency_key` 拆成 `"... AND" "idempotency_key ..."` 后拼成 `ANDidempotency_key` → SQL syntax error。
- 修复：回滚 7 文件至原样 → 重放 formatter/自动修复/手工修复，拆分器改为边界处保留空格并断言 `''.join(chunks) == content`；复测 `108 passed, 2 warnings in 48.01s`，exit 0（`phaseB_d05_rerun_after_fix.txt`）。
- v1.3 `id_logs/` 共 216 行：含首轮 FAIL 记录（16 FAIL）与重跑 PASS 记录（108 PASS）；未覆盖失败历史。逐 ID 最终判定以最终代码身份最新完整有效运行为准（阶段 C 进一步出具）。

## 5. 变更文件与证据

- `git diff --stat`：10 文件，+4155 / -897（`phaseB_diff_stat.txt`、`phaseB_changed_files.txt`）。
- 变更：`apps/api/app/main.py`（I001 1 行拆 import）；`tests/d05_support.py`（EVIDENCE_DIR）；`tests/d05_web.py`；`tests/test_d05_g01.py` … `test_d05_g06.py`、`test_d05_g07_n01.py`。未改任何实现逻辑（app 仅 import 排序）。
- 前后 SHA-256：`phaseB_file_sha256_before.txt` / `phaseB_file_sha256_after.txt`（原文件在 `.scratch/phaseB_original/` 备份）。
- 证据：`phaseB_ruff_apptests_initial.json/.txt`、`phaseB_ruff_dot_initial.json`、`phaseB_ruff_after_format_autofix.json`、`phaseB_ruff_after_unsafe_autofix.json`、`phaseB_quality_gate_final.txt`、`phaseB_ast_compare.txt`、`phaseB_d05_rerun.txt`、`phaseB_d05_rerun_after_fix.txt`。

## 6. 阶段 B 结论

- 阶段 B 完成：`ruff check app tests` 与 `ruff check .` 均 exit 0，`ruff format --check app`、`mypy app` exit 0；受影响 D05 节点 108 passed。
- 未提交（无用户 git 授权）。下一阶段：阶段 C — D05 证据收尾与定向复核。
