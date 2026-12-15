# P0 开发档案（P0_LOG）

- 日期：2026-12-15（周二），开发时段约 15:30–17:20（UTC+8，含环境准备与排障；时段为约值）
- 阶段：P0 基础工程搭建（依据 P0_PLAN.md，用户已批准后实施）
- 状态标记约定：【已实现且已验证】【已实现未验证】【未验证】【验证失败】

## 1. 开发环境与依赖版本（实测）

| 项 | 版本 |
|---|---|
| OS / Shell | Windows 11，PowerShell 7.6.4 |
| Node / npm | v22.23.2 / 10.9.8（registry: npmmirror） |
| Python | 3.13.16（apps/api/.venv） |
| Docker / Compose | 29.9.3 / v5.7.1 |
| PostgreSQL | postgres:17-alpine（容器 acw-db，127.0.0.1:5432，healthy） |
| next / react / react-dom | 16.5.1 / 19.3.1 / 19.3.1 |
| typescript / eslint / eslint-config-next | 5.9.3 / 9.39.4 / 16.5.1 |
| fastapi / starlette / uvicorn | 0.168.1 / 1.10.0 / 0.57.0 |
| pydantic / pydantic-settings | 2.14.4 / 2.16.4 |
| SQLAlchemy / psycopg / alembic | 2.0.59 / 3.3.10 / 1.20.1 |
| pytest / httpx / ruff / mypy | 8.4.2 / 0.29.0 / 0.17.7 / 2.4.1 |

依赖锁定：前端根 `package-lock.json`（npm workspaces，提交入库）；后端 `apps/api/requirements.lock`（venv 内 `pip freeze --exclude-editable` 生成，含 dev 依赖，提交入库）。复现：`npm ci`；`pip install -r requirements.lock && pip install -e . --no-deps`。

## 2. 新增文件（全部为本次新增；未修改/删除任何既有设计文档）

- 根：`package.json`、`package-lock.json`、`.env.example`、`README.md`、`.github/workflows/ci.yml`
- `infra/compose.yaml`（仅 postgres 服务，127.0.0.1 绑定，命名卷，pg_isready 健康检查）
- `apps/api/`：`pyproject.toml`、`requirements.lock`、`alembic.ini`、`migrations/{env.py,script.py.mako,versions/0001_baseline.py}`、`app/main.py`、`app/core/{config.py,db.py,errors.py}`、`app/api/health.py`、`app/providers/{base.py,mock.py}`、`app/{domain,services,workflows}/__init__.py`（占位）、`tests/{conftest.py,test_health.py,test_providers.py,test_db_integration.py,__init__.py}`
- `apps/web/`：`package.json`、`tsconfig.json`（strict；next build 自动将 jsx 调整为 react-jsx 并补充 include，属框架标准行为）、`next.config.ts`、`eslint.config.mjs`、`next-env.d.ts`（Next 生成）、`AGENTS.md`（Next 16 dev 自动生成的 agent 规则文件，删除会被重建，按框架建议随代码提交）、`src/app/{layout.tsx,page.tsx,globals.css}`
- `docs/dev-log/P0_PLAN.md`（实施计划，已获批准）、本文件
- 本地不入库：`.env`、`apps/web/.env.local`、`.venv`、`node_modules`、`.next`、`*.log`（已用 `git check-ignore` 逐一验证被忽略）

## 3. 关键技术决策与原因

1. **npm workspaces 单锁文件**：本机已有 npm，不引入 pnpm；锁文件在仓库根（workspaces 标准位置），满足"前端提交 package-lock.json"要求。
2. **SQLAlchemy 2.0 同步引擎 + psycopg3**：P0 仅连通性探测，同步足够；避免过早异步化。连接设 `connect_timeout`（默认 5s，可配）+ `statement_timeout=5000`，健康检查不会无限等待。
3. **空 baseline 迁移（0001）**：DATABASE_SCHEMA 标注"迁移脚本待实现"，业务表自 P1 起按模块增量迁移，P0 不预建任何业务表。
4. **测试库隔离**：集成测试仅连 `workbench_test`；fixture 经 postgres 管理库按需 CREATE DATABASE，并断言测试库名 ≠ 开发库名；PG 不可达时显式 skip（单元测试完全离线可重复）。已核对两库均仅含 alembic_version，互不污染。
5. **LLMProvider 抽象 + MockProvider**：接口不含任何供应商 SDK 类型；Mock 输出仅由输入决定（确定性），零网络调用。真实供应商适配留待后续阶段。
6. **request-id 中间件为最外层**：包裹 CORS 与异常处理，任何响应（含 500）都带 X-Request-ID，且与错误体 request_id 一致；未处理异常记日志后转统一 500 结构。
7. **镜像源拉取**：Docker Hub 直连被拒（本机网络），经 `docker.m.daocloud.io/library/postgres:17-alpine` 拉取后重打 tag 为 `postgres:17-alpine`，compose 文件保持官方镜像名不变，未修改 Docker 守护进程配置。
8. **allowedDevOrigins: ["127.0.0.1"]**：Next 16 默认拦截跨 origin dev 资源，用 127.0.0.1 访问 localhost dev 服务时 HMR 握手被拒并阻塞水合；仅放行回环别名，属 dev 专用配置。
9. **CI 用 postgres:17-alpine service container**：与本地同镜像；CI 凭据为合成占位值，非真实密钥。

## 4. 遇到的问题与修复过程（真实记录）

| # | 问题 | 定位 | 修复 | 状态 |
|---|---|---|---|---|
| 1 | Docker Hub 拉取 postgres 失败（dial tcp 拒绝连接） | docker info 无镜像、无加速器 | 经 DaoCloud 镜像源拉取 + retag，不改守护配置 | 【已实现且已验证】 |
| 2 | 含 `npm install` 的命令两次整体超时且首条语句都未执行、无产物 | 检查进程/日志确认命令未真正开始（执行前确认环节停滞）；npm ping 正常 | 拆分无害操作与安装、单独重试，46s 成功（351 包） | 【已实现且已验证】 |
| 3 | ESLint 崩溃：Converting circular structure to JSON | eslint-config-next 16 已原生提供 flat config，FlatCompat 不再适用 | 改用 `defineConfig([...nextCoreWebVitals, ...nextTypescript])`，移除 @eslint/eslintrc | 【已实现且已验证】 |
| 4 | react-hooks/set-state-in-effect 报错（effect 内同步 setState） | 新版 react-hooks 规则；跨函数 async 调用同样被判定 | 取数内联进 effect（await 后才 setState，含 cancelled 清理），按钮经 reloadKey 触发重查；未关闭规则 | 【已实现且已验证】 |
| 5 | 页面停在"检查中…"，点击无反应（水合未完成） | dev 日志显示 Blocked cross-origin request；HMR ws 握手 ERR_INVALID_HTTP_RESPONSE；DOM 无 __react 键 | next.config.ts 加 allowedDevOrigins，dev 自动重启后浏览器实测两项"正常 · 200"，重试按钮正常 | 【已实现且已验证】 |
| 6 | Alembic path_separator 弃用警告 | pytest 警告输出 | alembic.ini 加 `path_separator = os`，复跑警告消失 | 【已实现且已验证】 |

## 5. 实际执行的命令与测试结果

后端（apps/api，.venv）：
- `ruff check .` → All checks passed!（exit 0，两次）
- `mypy`（strict，files=app）→ Success: no issues found in 14 source files（exit 0，两次）
- `pytest -v` → **13 passed**（首轮 2.71s / 终轮 2.32s；单元 10 + 集成 3，无 skip、无失败）
- `alembic upgrade head` CLI 连续两次 → 无错误；`alembic current` → `0001 (head)`
- `docker exec acw-db psql -U workbench -d workbench -c '\dt'` 与 `-d workbench_test` → 两库均仅 alembic_version（隔离确认）
- uvicorn 实测：`GET /api/v1/health` → 200 {"status":"ok"}；`GET /api/v1/health/db`（携 X-Request-ID: live-check-1）→ 200 {"status":"ok","database":"ok"}，响应头回显同值；未知路径 → 404 统一错误结构
- 503 场景由单元测试覆盖（不可达 DB URL）：503 + {code:"database_unavailable", message, request_id}，request_id 与响应头一致

前端（npm workspaces）：
- `npm run typecheck`（tsc --noEmit，strict）→ exit 0（多次）
- `npm run lint`（eslint）→ exit 0（修复 #3/#4 后）
- `npm run build`（next build，含 allowedDevOrigins 修改后复跑）→ exit 0，/ 与 /_not-found 静态生成
- 联调（真实 Chrome，经 chrome-devtools 工具）：页面 200；水合后两项健康卡显示"正常 · 200"及真实响应体；"重新检查"按钮触发重查成功；页面发出的 6 次 API 请求全部 200；CORS 实测 ACAO=http://localhost:3000、expose=X-Request-ID

## 6. 已知警告与非阻断问题

- starlette 1.10 对 httpx TestClient 的弃用警告（第三方内部，建议迁移 httpx2）；P0 不追改依赖，留待后续评估。
- dev 模式 favicon.ico 404（未提供图标，非阻断）。
- dev 控制台曾有 HMR ws 报错，修复 #5 后消失。
- **GitHub Actions Node.js 20 弃用警告**（Run #1 注解原文核实，2 warnings，非阻断）：
  - Web job："Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-node@v4."
  - API job：同上，涉及 actions/checkout@v4、actions/setup-python@v5。
  - 参考：https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
  - 处置：P0 仅记录不改 workflow；建议 P1 顺手升级 actions 主版本（checkout@v5、setup-node@v5、setup-python@v6）消除警告。

## 7. 未验证项 / 未执行项（明示，不宣称通过）

- 【已实现且已验证】GitHub Actions 远端实际运行（2026-12-15 推送后补验）：commit db43882 已推送至 github.com/Gaomen-7/AI-Career-Workbench main；**CI Run #1（id 49506527985）结论 success**，Web（lint/typecheck/build）与 API（ruff/mypy/pytest + PostgreSQL service container）两个 job 均 success。https://github.com/Gaomen-7/AI-Career-Workbench/actions/runs/49506527985
- 【未验证】数据库备份/恢复演练：README 提供命令，未实际执行恢复验证。
- 【未验证】Linux/macOS 本地启动路径（README 已给差异说明；CI 已在 ubuntu-latest 实测通过 Linux 下的安装、迁移与测试）。
- 【未验证】Docker Hub 直连恢复后的原始拉取路径（当前依赖镜像源 + retag）。
- 未执行（超出 P0 范围）：真实 LLM 调用评估、业务功能测试、安全渗透类测试（P1+ 测试矩阵）。
- 无【验证失败】遗留项。

## 8. AI 辅助开发范围

- 本阶段全部代码、配置、测试与文档由 AI 助手（豆包 Agent，豆包桌面端 Agent 模式）在用户批准的 P0_PLAN 范围内生成与调试；用户负责计划审批与验收。
- 开发来源核实（2026-12-15 收尾时复核）：本阶段实际使用的工具为豆包 Agent，**未使用 Qwen4 或其他外部模型/编程工具**；原记录准确，无需修正。底层模型版本信息不在档案披露范围内。
- 未导入或执行任何外部仓库代码；测试数据全部为合成数据；无真实个人信息、密钥入库。
- 排障过程使用了本机 Docker、真实 Chrome（chrome-devtools 工具）与 PowerShell，所有结果均为实际运行输出。