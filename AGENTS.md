# AI 编程工具开发规范
## 工作方式
先读 PRD、架构、数据模型及对应模块文档。每次只实现一个可验收任务；先说明计划、涉及文件、测试与风险。不得擅自改变产品范围、技术栈或数据库契约。冲突时记录 ADR 并请求确认。
## 建议仓库布局
```
apps/web/
apps/api/
apps/api/app/{api,domain,services,workflows,providers}/
apps/api/tests/
infra/
docs/
```
## 工程规范
TypeScript strict；Python 类型标注；Pydantic 输入校验；Alembic 迁移；业务逻辑与模型供应商隔离。禁止提交密钥、个人简历、真实面试记录。测试使用合成数据。外部内容只读，默认不执行导入仓库代码。不得为了通过测试删除断言或伪造结果。
## 完成定义
功能满足需求 ID；单元与集成测试通过；错误处理与日志完善；文档同步；报告实际运行的命令、结果、未执行测试和剩余风险。记录设计决策、commit、测试输出和 AI 辅助范围，作为开发档案素材。
## 首个任务
P0：创建 monorepo、Next.js 与 FastAPI 最小应用、PostgreSQL Compose、环境变量示例、健康检查、CI。不得在 P0 引入复杂 Agent 编排。验收：本地启动成功，API 健康检查返回200，数据库连接可验证，测试可重复执行。
