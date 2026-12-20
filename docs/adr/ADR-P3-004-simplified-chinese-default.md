# ADR-P3-004 — Simplified Chinese as Default UI Language

- 状态：Accepted（Product Owner 已接受本次架构方向）
- 日期：2026-12-17
- 阶段：P3.0 Architecture & Design
- 仓库基线：`7e0a9bc7c82695f4c42f250d9170b1864f54d96c`；数据库基线：P2 Migration `0006`
- 来源：System Architect《AI Career Workbench — P3.0 架构决策与任务拆解》Part I

## 背景

现有前端已有简体中文界面，但文案分散在 React 组件中，没有统一的语言资源管理机制。

## 决策

1. 简体中文 `zh-CN` 为默认语言；作为整个产品的默认前端语言，而不是某个新模块的局部功能。
2. 所有用户可见文案进入统一消息资源。
3. 日期、时间和数字格式采用对应 Locale。
4. 不要求 P3.0 实现英文切换。
5. 第一阶段不引入不必要的国际化依赖。
6. 保持现有页面路由和项目选择状态行为。
7. 建议目录：

```
apps/web/src/
├── i18n/
│   ├── config.ts
│   ├── formatters.ts
│   └── messages/
│       └── zh-CN.json
```

## 后果

简体中文成为统一的 UI 文案来源；将来增加英文时不需要重新改造全部页面。详细范围、键命名、类型安全与验收标准由 P3.0-D04 在 `docs/p3/P3_FRONTEND_ZH_CN_I18N.md` 中细化。本 ADR 不构成编码授权。