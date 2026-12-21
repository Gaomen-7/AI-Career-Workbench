# AI Career Workbench

面向目标岗位的个人求职准备工作台：从职业画像、JD 分析、技能映射、Gap 分析，到内部的 Career Pack、可投递的定向简历（Markdown / A4 PDF），以及私有的面试问答练习。**本地单用户、仅绑定 127.0.0.1**，不提供自动投递，不依赖任何模型 API Key 即可完成完整闭环（确定性规则，无 Mock/真实 LLM 调用）。

当前状态：**MVP JD Core + Career Pack + Application Ready（AR-01～AR-06）已交付**，数据库迁移 head 为 `0012`。设计文档见 `docs/`（`docs/p1/`、`docs/adr/`、`docs/mvp/`）。

## 功能概览

- **职业画像**：技能自评、证据、教育与工作/项目经历、版本化确认。
- **岗位与 JD 分析**：JD 原文 → 结构化要求，需求版本可追踪。
- **技能映射**：把 JD 要求映射到技能目录，区分已匹配 / 未匹配。
- **Gap 分析**：五类结果（无明显差距 / 技能差距 / 证据差距 / 信息未知 / 岗位要求未映射）。
- **Career Pack（内部求职准备材料）**：20 个准备 block（5 个 Gap × 4 个区段），支持编辑、确认、版本、freshness 与 Markdown 导出；**不是投递简历**。
- **定向简历（对外投递）**：
  - 仅允许选入可追溯的画像事实与本人自述项；缺口/证据不足/未知/未映射项只读提示，不可写成已掌握；
  - 编辑、保存、刷新恢复、确认只读；上游变化后旧版本显示 stale 并拒绝导出/打印，新版本不覆写旧快照；
  - 下载 UTF-8 Markdown（`resume-v{version}-{id8}.md`）与独立无导航 A4 打印页（Chrome「另存为 PDF」）。
- **私有面试问答练习**：基于 Career Pack `interview_prep` 题目填写 STAR / 自由回答 / 私人笔记，状态为「已练习 / 待完善」；独立持久记录、不写入简历、不存 localStorage。

## 技术栈

- 前端：Next.js 16（App Router）+ TypeScript strict，npm workspaces
- 后端：FastAPI + Pydantic v2 + SQLAlchemy 2.0 + psycopg 3 + Alembic
- 数据库：PostgreSQL 17（Docker Compose，仅绑定 127.0.0.1）
- CI：GitHub Actions（`.github/workflows/ci.yml`）

## 环境要求

- Node.js ≥ 22、npm ≥ 10
- Python ≥ 3.12（本地与 CI 实测 3.13）
- Docker + Docker Compose
- 真实浏览器 E2E 额外需要 Chrome（`--remote-debugging-port=9222`）

## 本地启动

```powershell
# 1. 配置环境变量（复制后按需修改；.env 不入库）
Copy-Item .env.example .env

# 2. 启动 PostgreSQL（若 Docker Hub 拉取失败，可经镜像源拉取后重打 tag 为 postgres:17-alpine）
docker compose --env-file .env -f infra/compose.yaml up -d

# 3. 后端依赖（首次）
python -m venv apps/api/.venv
apps/api/.venv/Scripts/python -m pip install -r apps/api/requirements.lock
apps/api/.venv/Scripts/python -m pip install -e apps/api --no-deps

# 4. 正常开发库 workbench 前向迁移到 0012（先备份；脚本只接受 0010/0011 -> 0012）
#    说明：普通 alembic upgrade head 对 workbench 开发库有安全 guard，不会直接改开发库
Push-Location apps/api
.venv/Scripts/python migrations/mvp_ar_upgrade_workbench.py
.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Pop-Location

# 5. 前端（另开终端，仓库根目录）
npm ci
Copy-Item .env.example apps/web/.env.local   # 或手写 NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
npm run dev:web
```

访问 http://127.0.0.1:3000 进入工作台；API 文档 http://127.0.0.1:8000/docs。Linux/macOS 将 `.venv/Scripts/` 替换为 `.venv/bin/`。

更详细的步骤（画像 → JD → 映射 → Gap → Career Pack → 定向简历 → 打印 → 面试练习）与「Career Pack 内部分析 vs 对外简历」边界见 `docs/mvp/MVP_APPLICATION_READY_USER_GUIDE_v1.0.md`。

## 验证与测试

```powershell
# 健康检查
curl http://127.0.0.1:8000/api/v1/health      # 存活，不依赖数据库
curl http://127.0.0.1:8000/api/v1/health/db   # 数据库连通；失败返回 503 统一错误结构

# 后端（在 apps/api 下）
.venv/Scripts/ruff check app tests
.venv/Scripts/ruff check .
.venv/Scripts/ruff format --check app
.venv/Scripts/python -m mypy app
.venv/Scripts/python -m pytest -q   # 测试库 workbench_test；历史上传/删除类测试在受限 Windows 环境可能受环境限制，见回执

# 前端（仓库根目录）
npm run check:i18n --workspace apps/web
npm run typecheck --workspace apps/web
npm run lint --workspace apps/web
npm run build --workspace apps/web

# 真实浏览器 E2E（需：API 指向 workbench_test、Web :3000、Chrome CDP :9222）
node apps/web/scripts/e2e_jd_core.mjs
node apps/web/scripts/e2e_career_pack.mjs
node apps/web/scripts/e2e_application_ready.mjs
```

## 数据库与迁移

- 开发库 `workbench` 与测试库 `workbench_test` 严格分离；自动化测试与 E2E 只连接测试库。
- 迁移链：`0001` baseline → `0007`～`0009` P3.1（画像 / JD 映射 / Gap）→ `0010` Career Pack → `0011` `resumes` → `0012` `interview_practices`。
- 开发库前向迁移使用受控入口 `apps/api/migrations/mvp_ar_upgrade_workbench.py`（校验库名、版本与精确表集；不接受参数/降级）；测试库由 pytest 自动升级到 head。
- 备份：`docker exec acw-db pg_dump -U workbench -Fc -f /tmp/workbench.dump workbench` 后 `docker cp` 到仓外；恢复：`docker cp` 回容器后 `pg_restore`。备份文件与真实个人数据不得提交。

## 安全与边界

- 仅本地单用户；服务绑定 127.0.0.1，无认证，禁止直接暴露公网。`p3_owner_id` 是工作区归属配置，不等同于认证。
- CORS 允许来源由 `CORS_ORIGINS` 环境变量控制，默认仅 localhost:3000。
- 密钥仅存 `.env`（已 gitignore）；`.env.example` 只有占位值。
- 不引入自动投递/发送；导出的 Markdown 与 PDF 保存到本地后无法撤回，系统只保证生成时基于已确认且 fresh 的快照。
- 真实简历、真实 JD、面试回答、`.env`、密钥与含个人信息的日志/截图禁止提交；测试与证据一律使用合成数据。

## 相关文档

- `docs/mvp/MVP_APPLICATION_READY_USER_GUIDE_v1.0.md`：启动、迁移、简历/打印/面试操作步骤与边界
- `docs/mvp/ADR-MVP-002-career-pack-persistence-and-export.md`：Career Pack 快照与导出
- `docs/mvp/ADR-MVP-003-targeted-resume-and-interview-practice.md`：定向简历与私有面试练习
- `docs/mvp/MVP_APPLICATION_READY_EXECUTION_RECEIPT_v1.0.md`：本轮执行回执、验证命令与遗留项
- `docs/mvp/evidence/`：合成截图、样例 Markdown、A4 PDF 与验证日志
- `docs/p1/`、`docs/adr/`：早期设计与架构决策