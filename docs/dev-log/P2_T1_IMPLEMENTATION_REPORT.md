# P2-T1 Project Foundation 实施报告（Final Remediation 后最终版）

日期：2026-12-16 ｜ 角色：豆包 = Coding Agent ｜ 依据：PO《P2-T1 Official Execution Authorization》+《P2-T1 Final Remediation — Official Authorization》+ `docs/DATABASE_SCHEMA_P2_PROPOSAL_R2.md`（R2 APPROVED）

**最终结论（含 Final Fix 单调保护）：全量质量门全绿 —— pytest 251 passed / 0 failed / 0 skipped（exit 0），ruff exit 0，mypy strict exit 0（38 文件）。Issue A/B/C 与 updated_at 单调递增保护全部按授权完成；P0 13、P1 138、P2 100 全部通过。无 Git 写操作；无数据库结构变更；workbench 开发库未连接、未迁移。**

## 0. Final Remediation 概况（本轮）

| Issue | 根因 | 解决方案 | 验证 |
|---|---|---|---|
| A：Archived 并发竞争 | Service 的 link/unlink write() 用无锁 `get_project`（identity map 缓存读）检查状态，archive 走 `lock_project_for_update`（FOR UPDATE），两者未在同一行锁上串行化——归档提交后关联写入仍可落地 | link/unlink 状态检查改用同一 `lock_project_for_update`（SELECT FOR UPDATE + populate_existing=True），状态检查与关联写入同事务；归档与 link/unlink 经同一 projects 行锁串行化；R2 Archived 只读规则与 link/unlink 不触碰 updated_at 均未改变 | 新增 tests/test_project_concurrency.py 4 组双独立 Session 真实 PG 测试，锁竞争经 pg_stat_activity（wait_event_type='Lock'）实证，4/4 通过 |
| B：Alembic metadata 注册不完整 | env.py 只导入 P1 jd entities；独立 Alembic 进程的 target_metadata 缺 P2 三表（此前 compare_metadata 测试自行导入两模块掩盖了缺口） | env.py 追加 `from app.domain.project import entities as project_entities`（noqa F401）；守卫、connection injection、冻结目标、T1.6b 入口全部未动；无循环导入（project/__init__ 仅 docstring，entities 只依赖 base/enums） | 新增 test_standalone_alembic_metadata_registration：子进程 `python -m alembic check`（全新解释器、DATABASE_URL 仅覆盖为测试库）exit 0 = 十表注册完整且 compare_metadata 零漂移；另断言 Base.metadata 恰为 P1∪P2 十表 |
| C：P0/P1 版本跟踪断言 | 0003 获准后 head=0003、测试库十表，10 处旧断言必然冲突 | 按 PO 授权最小更新四个测试文件（§10 逐文件说明）；不删除不弱化功能性断言 | 全量 244/244 通过 |

另按授权修正本报告字段名与 Idempotency 作用域描述错误（§3、§5 已对照实际代码重写）。

## 1. 执行边界核验

- Git HEAD：`cebe8d48dd5447a88b91a57680e25bf2ea3307b2`（main，ahead origin/main 2），全程未变；未执行 git add/commit/push/reset/clean/stash/rebase；保留全部工作区修改与未跟踪文件。
- 未安装/升级依赖；未调用真实 LLM/网络；未执行导入仓库代码；未进入 P2-T2；未实现 Snapshot/Evidence/Audit/discover。
- 数据库：本轮全部命令仅指向 workbench_test 与 postgres 管理库；迁移连接全部经同连接 `SELECT current_database()` 断言；未使用 T1.6b 入口；0001/0002 未改（git diff --quiet 断言通过）；P1 七表零结构修改。
- workbench 未连接证据：本轮所有 DB 命令的目标库均为 workbench_test/postgres（命令记录在 P2_LOG §8）；收尾时从 workbench_test 查询 pg_stat_activity，按库分组仅 `workbench_test: 1`（即查询自身），无任何后端连接 workbench；workbench 最后一次只读核对（上一轮收尾）为 0002，本轮未对其执行任何操作。
- 收尾只读核对：workbench_test alembic_version = **0003**。

## 2. 新增 / 修改文件清单

### P2 新增（未跟踪）
| 文件 | 内容 |
|---|---|
| app/domain/project/{__init__,enums,entities,schemas,validators}.py | StrEnum、三表 ORM、strict schemas、T1 路径验证器 |
| app/repositories/{projects,git_repositories,project_repositories}.py | 三组 repository 原语 |
| app/services/projects.py | Service（幂等编排、archived 规则、路径安全、错误映射） |
| app/api/{helpers,projects,repositories}.py | HTTP 层 |
| migrations/versions/0003_p2_project_foundation.py | 0003 手写增量（revises 0002） |
| tests/test_project_domain.py（22）/ test_migration_0003.py（15）/ test_project_repositories.py（20）/ test_project_api.py（32） | P2 测试 |
| **tests/test_project_concurrency.py（4，本轮新增）** | Issue A 双 Session 归档↔关联并发矩阵 |

### 修改
| 文件 | 轮次 | 内容 |
|---|---|---|
| app/core/config.py | 实施轮 | 仅新增 p2_workspace_root: str \| None = None |
| app/repositories/idempotency.py | 实施轮 | 唯一获准 P1 触点：P2 白名单追加式扩展（§5） |
| app/main.py | 实施轮 | 挂两个 router + RequestValidationError 统一 422 |
| **app/services/projects.py** | 本轮 | link/unlink 改用 lock_project_for_update（Issue A） |
| **app/repositories/projects.py** | 本轮 | lock_project_for_update docstring 补充关联串行化语义（无逻辑变更） |
| **migrations/env.py** | 本轮 | 仅追加 P2 entities 导入 + docstring 说明（Issue B，PO 限定授权） |
| **tests/test_migration_0003.py** | 本轮 | 追加独立 Alembic 注册验证测试 + os/sys/API_ROOT 导入 |
| **tests/test_db_integration.py / test_domain_validators.py / test_migration_0002.py / test_schema_constraints.py** | 本轮 | Issue C 授权最小更新（§10） |
| .env（gitignored） | 实施轮 | 注释态 P2_WORKSPACE_ROOT 说明（默认未设值=失败关闭） |
| docs/dev-log/P2_LOG.md | 持续 | 只追加（§5–§8） |

## 3. 三表 ORM ↔ Migration 0003 对照（已对照实际代码修正）

对照证据：compare_metadata P2 零漂移（test_orm_metadata_matches_database）+ information_schema 逐列 + pg_catalog 约束/索引实测 + 独立 alembic check exit 0。UUID 亲和：ORM `Uuid(as_uuid=True)` ↔ 迁移 `sa.Uuid(as_uuid=True)`。**全部列无 server_default**（应用层 uuid4/_utcnow/list/字面量默认）。

### projects
| 列/对象 | ORM | 0003 | 一致 |
|---|---|---|---|
| id | Uuid(as_uuid=True) PK, default=uuid4 | sa.Uuid(as_uuid=True) PK | ✓ |
| name | String(200) NOT NULL | sa.String(200) nullable=False | ✓ |
| goal | Text NULL | sa.Text() | ✓ |
| **description** | Text NULL | sa.Text() | ✓ |
| tech_stack | JSONB NOT NULL default=list | postgresql.JSONB(astext_type=Text) | ✓ |
| status | **String(20)** default="active" | sa.String(20) | ✓ |
| created_at / updated_at | DateTime(tz) default/onupdate=_utcnow | sa.DateTime(timezone=True) | ✓ |
| ck_projects_status | CHECK status IN ('active','archived') | 同名同表达式 | ✓ |
| ix_projects_created_id | **(created_at DESC, id)** 表达式索引 | op.create_index 同列序 | ✓ |

### git_repositories
| 列/对象 | ORM | 0003 | 一致 |
|---|---|---|---|
| id | Uuid PK | sa.Uuid PK | ✓ |
| **name** | String(200) NOT NULL | sa.String(200) | ✓ |
| **path_normalized** | Text NOT NULL（服务端计算的规范化路径，身份键） | sa.Text() nullable=False | ✓ |
| availability_status | **String(20)** default="available" | sa.String(20) | ✓ |
| created_at / updated_at | DateTime(tz) | sa.DateTime(timezone=True) | ✓ |
| **uq_git_repositories_path_normalized** | UNIQUE(path_normalized) | 同名 | ✓ |
| ck_git_repositories_availability_status | CHECK IN ('available','unavailable') | 同名同表达式 | ✓ |
| ix_git_repositories_created_id | (created_at DESC, id) | 同名同列序 | ✓ |

### project_repositories
| 列/对象 | ORM | 0003 | 一致 |
|---|---|---|---|
| **id** | Uuid PK（代理主键，default=uuid4） | sa.Uuid PK | ✓ |
| project_id | Uuid NOT NULL, FK projects.id RESTRICT | FK ondelete="RESTRICT" | ✓ |
| **repository_id** | Uuid NOT NULL, FK git_repositories.id RESTRICT | FK ondelete="RESTRICT" | ✓ |
| created_at | DateTime(tz)（**无 updated_at**，不可变关联行） | sa.DateTime(timezone=True) | ✓ |
| uq_project_repositories_project_repository | UNIQUE(project_id, repository_id) | 同名 | ✓ |
| ix_project_repositories_repository | (repository_id) 非唯一 | 同名 | ✓ |

创建序 projects→git_repositories→project_repositories；downgrade 逆序。无 ix_projects_status_created_id（测试显式断言不存在）。

## 4. Repository / Service / API 实现报告

- **Repositories**：乐观并发 = SELECT FOR UPDATE + populate_existing 比对 expected_updated_at；唯一冲突在 begin_nested() SAVEPOINT 内 add/flush，按约束名识别后返回既有行（created=False）；unlink 仅删关联行；反向共享查询；availability 仅内部原语。
- **Service**：Archived 只读（归档项目唯一获准写入为纯重新激活 PATCH）；**link/unlink 与 archive 经同一 projects 行锁串行化（本轮 Issue A 修复）**；link/unlink 不触碰 projects.updated_at；路径失败关闭；幂等回放/409/并发 SAVEPOINT 回放。
- **API（T1 interim 约定，P2-T0 冻结待办）**：/api/v1；统一错误 {code,message,request_id}；有状态写（POST/PATCH/DELETE unlink）必须 Idempotency-Key（缺失/空 400 idempotency_key_required，>128 422 idempotency_key_invalid）；link/register 新建 201/既有 200，unlink 204（回放存储状态）；PATCH 用 model_fields_set，**goal/description 接受显式 null 清空，name/tech_stack/status 显式 null → 422 invalid_patch**；expected_updated_at 必须 tz-aware；列表 {"items","limit","offset"}，limit 1..200 默认 50；request_hash=SHA-256(canonical JSON{path params+body.model_dump(mode="json")}, sort_keys/compact/ensure_ascii=False/default=str)；相对路径按工作区根解析；错误消息不含绝对路径。
- 错误码全集：project_not_found / repository_not_found / association_not_found (404)；project_archived / version_conflict / idempotency_conflict (409)；idempotency_key_required (400)；workspace_root_unavailable (503)；path_validation_failed (422，子码 path_unresolvable / path_not_found / path_not_directory / path_outside_workspace / name_too_long)；validation_error / invalid_patch (422)。

## 5. Idempotency 扩展说明（已修正作用域描述）

追加式扩展（P1 常量/规则/存储键后缀/错误消息逐字保留）：
- **Collection-level（请求时无 resource_id，normalize 拒绝携带；新建资源 id 写入台账 resource_id 列）**：`projects:create`、`repositories:register`。
- **Scoped（必须以 project_id 作用域化，存储键 `<operation>:{project_id}`）**：`projects:update`、`projects:link_repository`、`projects:unlink_repository`。
- 新增 `P2_COLLECTION_OPERATIONS` / `P2_SCOPED_OPERATIONS` 两个 frozenset 与 normalize_operation 识别分支；同键不同 operation 永不冲突；同键异 request_hash → 409。P1 幂等测试全部通过。

## 6. Workspace Path 安全测试证据（全部 PASSED，0 skip）

canonical 解析 + 组件级边界（越界/前缀兄弟目录/`..` 穿越 → 422 path_outside_workspace）；缺失 422 path_not_found；非目录 422 path_not_directory；名称 >200 name_too_long；junction 逃逸实测拒绝（_winapi.CreateJunction，无需管理员权限）；不可解析分支 monkeypatch 确定性覆盖（Windows NUL 平台差异）；根缺失/无效 503 失败关闭；错误响应不含绝对路径（实测断言）。

## 7. PostgreSQL 集成测试报告（workbench_test，postgres:17-alpine）

- 迁移矩阵：空库 0001→0002→0003、head 重复执行、downgrade 0003→0002→0001 全往返、current/heads 报告。
- Schema 对照：逐列类型/可空、CHECK/UNIQUE/FK RESTRICT（pg_catalog confdeltype='r'）、索引列序（含 created_at DESC）、无 server_default、compare_metadata P2 零漂移、P1 七表零变化。
- FK RESTRICT 实际行为：删被引用 project/repository → IntegrityError（ORM + 原生 SQL）。
- 双独立 Session 并发：重复登记/重复关联各仅 1 行（败者返回胜者）；并发同 Idempotency-Key 单资源回放。
- **Issue A 并发矩阵（本轮新增，4/4）**：archive 先提交 → link 拒绝（无关联行）；archive 先提交 → unlink 拒绝（关联保留）；link 先提交 → archive 成功（关联保留，且用 link 前的 expected_updated_at 通过乐观校验，证明 link 未触碰 updated_at）；unlink 先提交 → archive 成功（关联已删）。每组均经 pg_stat_activity 实证锁等待后才放行提交顺序。
- **Issue B 独立注册（本轮新增）**：子进程 alembic check exit 0；Base.metadata 恰为十表。
- 守卫：同连接 current_database() 断言贯穿；默认路径/T1.6b 标记语义复测通过。

## 8. Ruff / Mypy / Pytest 真实结果（最终）

| 门 | 命令 | 结果 | 退出码 |
|---|---|---|---|
| Ruff | `ruff check .` | All checks passed! | **0** |
| Mypy | `mypy`（strict, files=app） | Success: no issues found in 38 source files | **0** |
| Pytest 全量 | `pytest -v --tb=line`（含 integration） | **244 passed, 0 failed, 0 skipped**（12.18s） | **0** |

历史轮次（日志存 Coding Agent 工作区）：run1 227/12、run2 228/11、run3 229/10（10 处均为版本断言冲突）；本轮 remediation 全量 244/0/0。本轮过程中修复一处 P2 新测试自身缺陷：合成 request_hash 未满足 strict schema 64 位 SHA-256 要求（改为 hashlib.sha256(uuid4().bytes).hexdigest()）。

## 9. P0 / P1 / P2 回归数量（最终全量）

| 层 | 测试文件 | 通过数 |
|---|---|---|
| P0（13） | test_health 7、test_db_integration 3、test_providers 3 | 13/13 |
| P1（138） | test_domain_validators 88、test_migration_0002 16、test_repositories 17、test_schema_constraints 17 | 138/138 |
| P2（93） | test_project_domain 22、test_migration_0003 15、test_project_repositories 20、test_project_api 32、test_project_concurrency 4 | 93/93 |
| 合计 | | **244/244** |

P0/P1 原有测试全部保留（仅 §10 授权范围内的版本跟踪更新与两处准确性更名）；P1 幂等/守卫/约束语义测试全部通过。

## 10. 四个 P0/P1 测试文件具体修改说明（Issue C，PO 授权）

1. **tests/test_db_integration.py**：line 82 head 断言 "0002"→"0003"；迁移可重复性、守卫、隔离断言全部保留。
2. **tests/test_domain_validators.py**：新增 P2 entities 显式导入（保证注册确定性，不依赖收集顺序）与本地 P2_TABLES 常量；精确集合断言改为 `set(Base.metadata.tables) == P1_TABLES | P2_TABLES`（**保持精确相等，非子集**）；测试更名 test_metadata_registers_exactly_the_seven_p1_tables → test_metadata_registers_exactly_the_p1_and_p2_tables（准确性）；其余 P1 断言未动。
3. **tests/test_migration_0002.py**：新增共享 P2_TABLES 常量；逐一审查 7 处版本断言——6 处 upgrade head 后断言改 "0003"（repeatable/roundtrip/guard-mismatch/default-path/T1.6b×2）；**test_empty_database_upgrade_0001_then_0002 保持针对 0002**：第二次升级由 head 改为显式 pin "0002"（测试名与语义不变，非机械替换）；**test_alembic_current_reports_0002 重写为 test_alembic_current_reports_head_revision**：断言数据库实际 revision（_version_num == "0003"）+ current 输出含 "0003"，不再依赖 verbose 字符串包含（旧检查因修订链含历史 0002 而虚假通过）；0001 步断言、守卫语义、冻结文件 git 断言全部保留。
4. **tests/test_schema_constraints.py**：导入 P2_TABLES；精确差集断言改为 `names - P1_TABLES == {"alembic_version"} | P2_TABLES`（保持精确集合比较）；测试更名 test_seven_business_tables_exist → test_p1_and_p2_business_tables_exist；其余 P1 Schema 约束测试全部未动。

## 11. Git status（只读采集）

- HEAD cebe8d48（main，ahead origin/main 2）；无任何 Git 写操作。
- M（5）：config.py、main.py（实施轮）；**env.py、test_db_integration.py（本轮授权修改）**；P1_LOG.md（P1 时代遗留，未触碰）。
- 未跟踪：全部 P1/P2 源码、测试、迁移、docs（含本报告、P2_LOG、test_project_concurrency.py）。
- 增量 Diff 工件：`D:\Project\AI Career Workbench_P2_T1_remediation_diff.patch`（本轮 11 个文件相对上一轮交付状态的完整增量；基线重建自上一轮 full diff 工件 + HEAD）。上一轮全量工件 `AI Career Workbench_P2_T1_full_diff.patch` 保留未覆盖。

## 12. 剩余风险与未完成事项

1. API interim 约定（§4）待 P2-T0 契约冻结追认；若冻结结果不同需定向返工。
2. ~~Windows 微秒级时钟可致连续两次 updated_at 相同~~ **已由 Final Fix 单调保护消除**（§14）：行锁内 new = max(now, old+1µs)，固定/回拨时钟下仍严格递增；相关测试已移除 sleep 依赖。
3. schemas.py 一处 documented `# type: ignore[assignment]`（Pydantic 子类覆写 disjoint Literal 的 mypy 已知限制；运行时校验仍由 Pydantic 强制）。
4. .env P2_WORKSPACE_ROOT 未设值（当前失败关闭）；部署值由 PO 决定。
5. ChatGPT T1.6b 最终审查 / PO 验收沿袭未收（P1 遗留）。
6. P2-T2 Git Import 未启动（未授权）；T1 未读取 Git 对象。
7. 并发测试依赖 pg_stat_activity 锁等待观测；若未来 PG 版本改变等待事件命名需同步（当前 postgres:17-alpine 实测有效）。

## 13. Final Remediation 声明（历史轮次）

P2-T1 remediation completed. Full test suite passed. No development database operation. No Git commit/push. Waiting for ChatGPT final architecture review and Product Owner acceptance.

## 14. Final Fix：updated_at 单调递增保护（最新轮次）

依据：PO《P2-T1 Final Fix — Project updated_at Monotonic Protection》。

### 14.1 实现说明
- 唯一代码触点 `app/repositories/projects.py::update_project_metadata`：在既有 SELECT FOR UPDATE + populate_existing 行锁与 expected_updated_at 校验之后、flush 之前，显式赋值 `project.updated_at = max(datetime.now(UTC), project.updated_at + timedelta(microseconds=1))`。
- 显式赋值使 updated_at 进入 UPDATE 语句，SQLAlchemy 列级 onupdate 默认不再覆盖（onupdate 仅在列未被显式赋值时生效）；entities.py 未动（无 ORM 字段变更），onupdate=_utcnow 保留为兜底。
- 归档与重新激活经同一原语 → 同一版本规则；link/unlink 不调用该原语 → updated_at 不变。
- 无迁移创建；0001/0002/0003 未动（git diff --quiet exit 0）；P1 代码零触碰。

### 14.2 确定性测试证据（tests/test_project_updated_at_monotonic.py，7/7 PASSED）
时钟冻结仅 monkeypatch repository 模块的 datetime（实体默认保持真实时钟），**无 sleep/人为延迟**：
| 场景 | 断言 | 结果 |
|---|---|---|
| 固定时钟连续更新 | 精确 +1µs/+2µs；session.refresh 验证持久化 | PASSED |
| 旧 token 冲突/最新成功 | t0、t1 均 VersionConflictError；冲突不改戳；t2 成功 +3µs | PASSED |
| 前进时钟分支 | 冻结 t0+1h → 取 wall time | PASSED |
| 系统时钟回拨 1h | 仍精确 +1µs/+2µs 严格递增 | PASSED |
| Archive 递增 | 固定时钟下 +1µs | PASSED |
| Reactivate 递增 | 累计 +2µs，严格大于归档戳 | PASSED |
| Link/Unlink 不变 | 固定时钟下 refresh 验证 updated_at 恒等 | PASSED |

既有 test_archive_reactivate_refreshes_updated_at 移除 sleep 依赖、断言由 != 强化为 >（保留未删除）。

### 14.3 最终质量门与回归数量
| 门 | 结果 | 退出码 |
|---|---|---|
| ruff check . | All checks passed! | 0 |
| mypy（strict, files=app） | 38 文件无问题 | 0 |
| pytest -v --tb=line 全量 | **251 passed / 0 failed / 0 skipped**（12.21s） | 0 |

分层：P0 13/13（health 7、db_integration 3、providers 3）；P1 138/138（domain_validators 88、migration_0002 16、repositories 17、schema_constraints 17）；P2 100/100（domain 22、migration_0003 15、repositories 20、api 32、concurrency 4、**monotonic 7**）。此前 244 项全部保留，无删除无弱化。

### 14.4 数据库安全与 Git
- workbench_test alembic=0003（只读核对）；pg_stat_activity 无 workbench 后端连接；本轮全部 DB 命令仅指向 workbench_test/postgres 管理库；未执行开发库迁移。
- HEAD cebe8d48 未变；无 Git 写操作；M（5）与上轮一致，本轮代码触点均在未跟踪 P2 文件内。
- 增量工件：`D:\Project\AI Career Workbench_P2_T1_monotonic_diff.patch`（5 文件，基线为本轮编辑前快照）。

### 14.5 剩余风险（本轮后）
- §12 中时钟粒度风险已消除；其余（API interim 待 T0 冻结、type: ignore 一处、.env 未设值、T1.6b 审查沿袭、P2-T2 未授权）不变。
- 单调戳使无字段变更的 PATCH 也会推进版本（原语内统一规则）；当前 API 测试矩阵无与之冲突的断言，T0 冻结时可追认该语义。

### 14.6 最终声明

P2-T1 updated_at monotonic protection completed. Full regression passed. No database schema change. No P1 code modification. No development database operation. No Git commit/push. Waiting for ChatGPT final architecture review and Product Owner acceptance.
