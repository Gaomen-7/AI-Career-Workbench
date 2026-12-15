# AI Career Workbench V3.0

面向目标岗位的 AI 求职竞争力构建工作台。当前处于 **P1 设计冻结阶段（JD Intelligence Engine）**：P0 基础工程已关闭，仓库仅包含最小可运行全栈骨架与健康检查；P1 业务编码尚未开始，无任何业务功能。

设计文档见 `docs/`（PRD、系统架构、数据模型、开发路线等）；P1 设计基线见 `docs/p1/P1_DESIGN.md`，已批准架构决策见 `docs/adr/`；开发过程档案见 `docs/dev-log/`。

## 技术栈

- 前端：Next.js 16（App Router）+ TypeScript strict，npm workspaces
- 后端：FastAPI + Pydantic v2 + SQLAlchemy 2.0 + psycopg 3 + Alembic
- 数据库：PostgreSQL 17（Docker Compose，仅绑定 127.0.0.1）
- CI：GitHub Actions（`\.github/workflows/ci.yml`）

## 环境要求

- Node.js ≥ 22、npm ≥ 10
- Python ≥ 3.12（本地与 CI 实测 3.13）
- Docker + Docker Compose

## 本地启动

```powershell
# 1. 配置环境变量（复制后按需修改密码；.env 不入库）
Copy-Item .env.example .env

# 2. 启动 PostgreSQL（若 Docker Hub 拉取失败，可经镜像源拉取后重打 tag 为 postgres:17-alpine）
docker compose --env-file .env -f infra/compose.yaml up -d

# 3. 后端
python -m venv apps/api/.venv
apps/api/.venv/Scripts/python -m pip install -r apps/api/requirements.lock
apps/api/.venv/Scripts/python -m pip install -e apps/api --no-deps
Push-Location apps/api
.venv/Scripts/alembic upgrade head
.venv/Scripts/uvicorn app.main:app --host 127.0.0.1 --port 8000
Pop-Location

# 4. 前端（另开终端）
npm ci
Copy-Item .env.example apps/web/.env.local   # 或手写 NEXT_PUBLIC_API_BASE_URL
npm run dev:web
```

访问 http://127.0.0.1:3000 查看服务健康状态；API 文档 http://127.0.0.1:8000/docs。

Linux/macOS 将 `.venv/Scripts/` 替换为 `.venv/bin/`。

## 验证与测试

```powershell
# 健康检查
curl http://127.0.0.1:8000/api/v1/health      # 存活，不依赖数据库
curl http://127.0.0.1:8000/api/v1/health/db   # 数据库连通；失败返回 503 统一错误结构

# 后端（在 apps/api 下）
.venv/Scripts/ruff check .
.venv/Scripts/mypy
.venv/Scripts/pytest -v          # 集成测试使用独立 workbench_test 库；PG 未启动时自动跳过并注明原因

# 前端（仓库根目录）
npm run lint:web
npm run typecheck:web
npm run build:web
```

## 数据库与迁移

- 开发库 `workbench` 与测试库 `workbench_test` 严格分离；集成测试只连接测试库。
- P0 仅含空 baseline 迁移（`0001`）；业务表自 P1 起按 `docs/DATABASE_SCHEMA.md` 增量迁移。
- 备份：`docker exec acw-db pg_dump -U workbench workbench > backup.sql`；恢复：`docker exec -i acw-db psql -U workbench -d workbench < backup.sql`（恢复演练尚未执行，见 P0_LOG 未验证项）。

## 安全与限制（P0）

- 仅本地单用户；服务绑定 127.0.0.1，无认证，禁止直接暴露公网。
- CORS 允许来源由 `CORS_ORIGINS` 环境变量控制，默认仅 localhost:3000。
- 密钥仅存 `.env`（已 gitignore）；`.env.example` 只有占位值。
- LLM 仅有确定性 MockProvider，不调用真实模型。
- 禁止提交个人简历、真实面试记录等敏感数据；测试一律使用合成数据。