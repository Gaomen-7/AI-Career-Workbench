# P3.1 阶段 E — 2 条历史 warning 的来源与影响分析

- 分析对象：`phaseE_full_pytest.txt` 的 `760 passed, 2 warnings in 160.33s` 中 2 条（与 v1.2 时相同）。

## Warning 1 — StarletteDeprecationWarning（fastapi.testclient）

- 文本：`Using httpx with starlette.testclient is deprecated; install httpx2 instead.`
- 位置：`apps/api/.venv/Lib/site-packages/fastapi/testclient.py:1`（导入 TestClient 时的 Starlette 弃用告警，第三方依赖）。
- 来源：Starlette/FastAPI 的 TestClient 实现提示改用 httpx2；非本仓库代码。
- 影响：只涉及测试客户端依赖，不影响运行时代码；760 项断言全部通过。
- 处置：不能在本任务范围内升级依赖（范围外）；登记为依赖升级风险，无功能影响。

## Warning 2 — pydantic UnsupportedFieldAttributeWarning（alias 'limit'）

- 文本：`The 'alias' attribute with value 'limit' was provided to the Field() function, which has no effect in the context it was used. ... single member of a union type.`
- 位置：`apps/api/.venv/Lib/site-packages/pydantic/_internal/_generate_schema.py:2422`（pydantic schema 生成告警）。
- pytest 归属：本轮 `tests/test_p3_profiles_api.py::test_m1_concurrent_same_key_create_and_confirm`；v1.2 记为 `tests/test_d05_g03.py::test_d05_g03_c02_concurrent_generate_and_confirm_same_scope`。归属随首个触发测试变化 → 属 pytest 警告汇总归因位置，不是行为差异。
- 影响：pydantic 提示该 Field(alias) 属性在此上下文无效；但所有 `?limit=` 查询参数在 760 项用例中均正常（含 GET /career-profiles?limit=1 手工复验 200）。无功能影响。
- 处置：非本仓库业务逻辑；不改。登记为 pydantic/FastAPI 依赖告警风险。
- 复验：`-W error::pydantic.warnings.UnsupportedFieldAttributeWarning` 全量重跑 760 passed，只剩 1 条 Starlette warning（phaseE_warnings_trace.txt）；说明该项不影响通过。

## 结论

两条均为第三方依赖的告警，非本仓库实现缺陷，无功能影响，无需要修复的功能性问题；已登记风险，不删除/不屏蔽。
