# P0 实施计划：基础工程搭建

- 状态：待用户确认（未开始编码）
- 日期：2026-12-15
- 依据：AGENTS.md「首个任务」、DEVELOPMENT_ROADMAP.md P0 行、SYSTEM_ARCHITECTURE.md、DATABASE_SCHEMA.md
- 基线仓库状态：commit 017562e，仅文档与 .gitignore；apps/api、apps/web、infra 为空目录
- 本机环境（实测）：Node v22.23.2 / npm 10.9.8；Python 3.13.16；Docker 29.9.3 / Compose v5.7.1；git 2.56.1

## 1. 任务范围

### 范围内（P0）
1. monorepo 骨架：根 package.json（npm workspaces）、根 README 启动说明。
2. apps/web：Next.js（App Router）+ TypeScript strict 最小应用，首页展示 API 健康状态（含加载/失败态）。
3. apps/api：FastAPI + Pydantic v2 最小应用，按 AGENTS 布局建 app/{api,domain,services,workflows,providers}。
   - GET /api/v1/health → 200 {"status":"ok"}
   - GET /api/v1/health/db → 执行 SELECT 1 验证数据库连通
   - 统一错误结构 {code,message,request_id} 与 request-id 中间件（架构 API 合约基线）
4. PostgreSQL：infra/compose.yaml 仅含 db 服务（postgres:17-alpine），绑定 127.0.0.1，命名卷持久化，pg_isready 健康检查；API/Web 本地进程运行（P0 不容器化应用）。
5. Alembic：接入迁移框架 + 空的 baseline 迁移（不建业务表，DATABASE_SCHEMA 标注"迁移脚本待实现"，业务表从 P1 起按模块落地）。
6. 模型适配器：providers 层定义 LLMProvider 抽象接口 + MockProvider（确定性返回，不调用真实模型、不需密钥），业务与供应商隔离；不引入任何 Agent 编排。
7. 环境变量：根 .env.example（POSTGRES_*、DATABASE_URL、API_PORT、NEXT_PUBLIC_API_BASE_URL），pydantic-settings 读取，密钥不入库不入日志。
8. 测试：pytest 单元（health、错误结构、MockProvider）+ 集成（真实 PG 上 alembic upgrade + /health/db）；web 侧 tsc --noEmit + ESLint + next build。
9. CI：GitHub Actions 两条 job（web：lint/typecheck/build；api：ruff + mypy + pytest，PG 用 service container，先跑 alembic upgrade head）。确定性测试，不含真实模型评估。
10. 开发档案：docs/dev-log/P0_LOG.md 记录实际执行命令、测试结果、决策与 AI 辅助范围。

### 范围外（明确不做）
- 任何业务表/业务 API（jobs、projects、resumes 等，P1 起）
- Agent 编排、LangGraph、真实 LLM 调用、RAG、pgvector
- 用户认证、多租户、应用容器化部署
- UI 设计稿中的业务页面（仅一个健康状态首页）

## 2. 目录结构（P0 完成后）

```
AI Career Workbench/
├── package.json                  # npm workspaces: ["apps/web"]
├── .env.example
├── .github/workflows/ci.yml
├── AGENTS.md / .gitignore / docs/（已有，docs 新增 dev-log/）
├── infra/
│   └── compose.yaml              # 仅 postgres 服务
├── apps/
│   ├── web/
│   │   ├── package.json  tsconfig.json(strict)  next.config.ts
│   │   ├── eslint.config.mjs  .env.example
│   │   └── src/app/{layout.tsx,page.tsx}   # 首页拉取 /health 展示状态
│   └── api/
│       ├── pyproject.toml        # PEP 621，含 dev 依赖组
│       ├── alembic.ini
│       ├── migrations/{env.py,versions/0001_baseline.py}
│       ├── app/
│       │   ├── main.py           # 应用工厂、中间件、异常处理
│       │   ├── core/{config.py,db.py}
│       │   ├── api/health.py
│       │   ├── domain/__init__.py    # 占位，P1 起填充
│       │   ├── services/__init__.py  # 占位
│       │   ├── workflows/__init__.py # 占位
│       │   └── providers/{base.py,mock.py}
│       └── tests/{conftest.py,test_health.py,test_providers.py,test_db_integration.py}
```

## 3. 依赖选型

| 层 | 选型 | 理由 |
|---|---|---|
| 前端 | Next.js 16.x + React 19 + TypeScript 5.x strict | 架构文档指定 Next.js/TS；App Router 为当前默认范式 |
| 包管理 | npm workspaces | 本机已装 npm 10，不额外引入 pnpm，降低环境复杂度 |
| 后端 | FastAPI + Pydantic v2 + pydantic-settings | 架构指定；v2 严格校验符合 Prompt 规范要求 |
| ORM/驱动 | SQLAlchemy 2.0 + psycopg[binary] v3 | Alembic 官方配套；P0 用同步引擎足够，避免过早引入异步复杂度 |
| 迁移 | Alembic | AGENTS 工程规范强制 |
| 服务器 | uvicorn | FastAPI 标准运行时 |
| 数据库 | postgres:17-alpine（Docker） | 稳定大版本；本机不装 PG，避免污染系统 |
| 测试 | pytest + httpx(TestClient)；ruff + mypy | 可重复、确定性；集成测试连真实 PG |
| CI | GitHub Actions + postgres service container | 与本地 Compose 同镜像版本，行为一致 |

版本在编码时以当日可解析的稳定版锁定（web 写 package-lock.json，api 在 pyproject 中约束主版本并记录实测解析版本于 P0_LOG）。

## 4. 实施步骤（确认后执行）

1. 根骨架 + .env.example + infra/compose.yaml，启动 db 并验证 pg_isready。
2. apps/api：配置/DB 会话/健康路由/错误结构/MockProvider，alembic init + baseline。
3. 编写并运行 pytest（单元 + 集成），记录真实输出。
4. apps/web：create-next-app 最小化裁剪，strict 配置，首页健康状态。
5. 本地验证：npm run dev + uvicorn 同时运行，浏览器/curl 验证 200。
6. CI workflow + 根 README（安装、启动、测试、限制说明）。
7. 写 P0_LOG.md（命令、结果、未执行项、风险），提交 commit。

## 5. 风险与对策

| 风险 | 对策 |
|---|---|
| 本机 5432 端口被已有 PG/其他容器占用（用户环境装有多种服务） | 启动前探测端口；.env 支持 POSTGRES_PORT 覆盖，默认仍 5432 |
| Docker Desktop/WSL2 未运行或镜像拉取网络慢 | 启动前 docker info 检查；失败则报告并等待指示，不伪造验收 |
| Python 3.13 与个别依赖 wheel 兼容性 | 选用已支持 3.13 的稳定版（psycopg binary、SQLAlchemy 2.0.x）；CI 固定 3.13 保持一致 |
| npm/PyPI 网络波动导致安装失败 | 如实报告失败命令与日志，不跳过测试 |
| 空 baseline 迁移与 DATABASE_SCHEMA 的关系被误解 | 在 P0_LOG 记录决策：业务表自 P1 按模块增量迁移，契约以 DATABASE_SCHEMA.md 为准 |
| CI 需要 GitHub 远端才能实际运行 | 本地先跑等价命令验证；Actions 实际运行结果待推送后补充记录，不预先声称通过 |

## 6. 验收标准（对应 AGENTS「首个任务」）

1. `docker compose -f infra/compose.yaml up -d` 后 db 服务 healthy。
2. `uvicorn` 启动后 `GET /api/v1/health` 返回 200；`GET /api/v1/health/db` 返回 200 且确认 SELECT 1 成功。
3. `alembic upgrade head` 在空库上可重复执行成功。
4. `pytest` 全部通过且可重复运行（集成测试连真实 PG）；`ruff check`、`mypy` 通过。
5. web：`tsc --noEmit`、ESLint、`next build` 通过；`npm run dev` 首页能显示 API 健康状态。
6. CI 配置文件就绪，本地等价命令全部实测通过并记录于 P0_LOG.md。
7. 无密钥、无个人信息入库；.env.example 仅含占位值。

以上所有测试结果以实际运行输出为准，未执行项在 P0_LOG 中明示。