# MVP Application Ready 用户指南 v1.0（定向简历 · A4 打印 · 私有面试练习）

适用版本：迁移 `0012`（`resumes` + `interview_practices`）。文档范围仅本机 loopback 运行。

## 1. 启动与迁移

```powershell
# 1) 数据库（已存在 acw-db 容器时无需重复）
docker compose up -d db

# 2) 正常开发库 workbench 前向迁移（先备份；脚本只接受 0010/0011 -> 0012，不接受参数/降级）
docker exec -e PGPASSWORD=$env:POSTGRES_PASSWORD acw-db pg_dump -U workbench -d workbench -Fc -f /tmp/workbench_backup.dump
docker cp acw-db:/tmp/workbench_backup.dump D:\Project\_acw_backups\workbench_backup.dump
cd apps\api
.\.venv\Scripts\python.exe migrations\mvp_ar_upgrade_workbench.py

# 3) API（默认连接 workbench；仅本机访问）
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 4) Web（另一个终端）
cd apps\web
npm run dev   # http://127.0.0.1:3000
```

- 测试库 `workbench_test` 由 pytest / E2E 使用，guard 不变；跑测试或 E2E 时用 `$env:DATABASE_URL=<TEST_DATABASE_URL>` 启动 API，**不要**对开发库做破坏式回滚。
- 旧命令 `alembic upgrade head` 对 `workbench` 仍被拒绝（只在 `workbench_test` 或专用受控入口生效）。

## 2. 定向简历（resume）操作步骤

1. 在「职业包（Career Pack）」确认并保持最新（fresh）后，页面会出现「制作定向简历」按钮（同时展示边界提示：Career Pack 是内部准备材料，投递请使用定向简历）。
2. 点击进入「定向简历」Tab →「生成简历草稿」。服务端校验 owner、CP 已确认且 fresh，幂等生成 v1 草稿（`target_role` 预填岗位标题，内容默认全部留空）。
3. 内部素材区（仅本人可见）：
   - **可引用技能**：仅列出 CP 中「无明显差距（no_gap）」且来源可追溯的画像技能；被编辑过的 CP block 标为「Career Pack 编辑内容（未经验证）」。
   - **不能写入简历的缺口项**：`skill_gap` / `evidence_gap` / `info_unknown` / `requirement_unresolved` 只作为内部提醒展示，**没有任何选入按钮**，不会写成已掌握。
   - **可引用经历/教育**：来自画像的工作经历、自述证据、教育档案，逐项手动选入（明确排除即可不选）。
4. 在编辑区填写姓名、邮箱、电话、地点、链接（最多 5 条）、目标岗位、一句话定位与个人概述；可调整技能/经历顺序、增删要点。**本人自述**技能与「本人自述项目」单独标注，保存为 `user_declared=true, source_ref=null`，与画像来源不混淆；确认按钮上方会列出所有本人自述项供核对。
5. 保存（服务端持久化）→ 刷新页面可恢复；确认前有未保存修改会被禁用并提示。确认后只读，不能修改或重复确认；有冲突（`version_conflict`）时页面自动重载最新版本。
6. 确认成功后出现导出区：预览与实际下载共用同一服务端 Markdown；点击「下载 Markdown」得到 `resume-v{version}-{id8}.md`（UTF-8）。外部预览/导出只包含你选入的内容，不含 CP 内部分析、来源标注、缺口提醒、JD 原文或任何面试练习。

## 3. A4 打印 / 另存为 PDF

1. 已确认且 fresh 的简历，在导出区点击「打印 / 另存为 PDF」打开 `/resume-print?id=<resume id>`（独立页面，无工作台导航）。
2. 页面只渲染对外投递内容；CSS `@page { size: A4; margin: 15mm 14mm; }`。点击「打印 / 另存为 PDF」→ 浏览器打印对话框选择「另存为 PDF」、纸张 A4。
3. 工具栏在打印时自动隐藏。打印页在获得焦点/重新打开时会再次向服务端复核状态；若上游画像/CP 已变化导致简历 stale，会显示错误并拒绝渲染内容，请回到工作台重新生成新版本简历。

## 4. 私有面试问答练习

- 入口：已确认的 Career Pack 详情页内「面试问答练习（私有）」面板。
- 每题来自 CP `interview_prep` 区块（对应各 Gap 项，提供通用回答框架、对应需求与来源，标记「通用示例（非你的经历）」）。
- 点击「开始练习」填写情境/任务/行动/结果（STAR）、自由回答与私人笔记；至少需要一项 STAR 或自由回答非空（只写笔记不算完成回答）。状态仅「已练习 / 待完善」；空白不能保存。
- 保存后刷新仍可重新打开编辑；回答只存服务端独立表 `interview_practices`（按 pack + 问题稳定 ID 唯一，owner 隔离），**不写入 localStorage**，**不会进入简历 Markdown/打印内容**。
- 若后续画像/CP 变化（CP stale 或被新版本替代），历史练习记录仍可只读查看并标注旧岗位版本，但不再允许写入；旧题/回答不会自动迁入新 Career Pack。

## 5. 边界速查：Career Pack（内部） vs 定向简历（对外）

| 内容 | Career Pack（内部准备） | 定向简历（对外投递） |
|---|---|---|
| 20 个 gap 准备 block、缺口诊断、建议 | 展示/导出为内部准备 Markdown | 不包含 |
| 来源标注、未验证编辑、自评等级 | 保留供本人参考 | 不包含 |
| 自己选入的事实、本人自述项目（已标注） | — | 仅包含所选内容 |
| 面试练习回答与笔记 | 仅在私有练习面板可见 | 不包含 |
| 上游变化后的旧版本 | 显示 stale，可重新生成新版本 | 旧确认快照保留可查，但拒绝导出/打印，需基于最新 CP 生成新版本（不覆写旧快照） |

## 6. 验证命令（摘录）

```powershell
# 后端质量门
cd apps\api
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check app
.\.venv\Scripts\python.exe -m mypy app

# Web 质量门
cd apps\web
npm run check:i18n; npm run typecheck; npm run lint; npm run build

# 真实浏览器 E2E（需 API 指向 workbench_test、Web :3000、Chrome CDP :9222）
node scripts/e2e_jd_core.mjs
node scripts/e2e_career_pack.mjs
node scripts/e2e_application_ready.mjs
```