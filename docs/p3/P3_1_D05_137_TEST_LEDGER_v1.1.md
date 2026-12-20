# P3.1 D05 R1.4 — 137 项测试 ID 台账 v1.1

- 依据：`docs/p3/P3_IMPLEMENTATION_PLAN_R1.4.md` §12.1 / §15.1 与附录 A（137 个唯一 ID）。
- 任务书：`D:/Download/P3_1_CODING_D05_137_EXECUTION_TASKBOOK_v1.0.md` §3。
- 状态口径：仅当该 ID 的必需断言全部在真实环境通过才登记 PASS；SKIPPED/预期失败/未执行不计 PASS。
- 初始状态（任务签发）：全部 NOT RUN。v1.1 于 2026-12-20 在 PostgreSQL 17.12 `workbench_test` 上重跑并更新；每个 ID 仅记真实终态。
- v1.1 结论：**27 PASS / 0 FAIL / 4 BLOCKED / 106 NOT RUN（合计 137）**；未达到全量验收。
- 环境：Node v26.15.0 / npm 12.2.3 / Python 3.13.16 / pytest 8.4.2 / ruff 0.17.7 / mypy 2.4.1；全量命令 `pytest -q -p no:cacheprovider`（`workbench_test`），结果 `652 passed, 1 warning` 退出码 0（2026-12-20T19:27+08:00）。
- 测试节点命名占位：待测试文件落地后回填；未执行行保持 `—`。

## 汇总

| 组 | 规范章节 | 数量 | PASS | FAIL | BLOCKED | NOT RUN |
|---|---|---:|---:|---:|---:|---:|
| G01 | §4.4 | 15 | 0 | 0 | 0 | 15 |
| G02 | §5.6 | 23 | 0 | 0 | 0 | 23 |
| G03 | §6.8 | 25 | 0 | 0 | 0 | 25 |
| G04 | §7.7 | 16 | 0 | 0 | 0 | 16 |
| G05 | §8.6 | 15 | 0 | 0 | 0 | 15 |
| G06 | §9.6 | 16 | 5 | 0 | 0 | 11 |
| G07 | §10.9 | 27 | 22 | 0 | 4 | 1 |
| 合计 | §12.1 | 137 | 27 | 0 | 4 | 106 |

## 明细

| D05 ID | 组 | 规范章节 | 类型 | 测试层级 | 测试文件::测试节点 | 参数/场景 | 结果 | 证据路径 |
|---|---|---|---|---|---|---|---|---|
| T-D05-G01-P01 | G01 | §4.4 | 正向 | — | — | 默认/显式 `P3_OWNER_ID` 创建画像 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-P02 | G01 | §4.4 | 正向 | — | — | 同 owner 多个 active 画像 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-P03 | G01 | §4.4 | 正向 | — | — | 两个 owner 配置分别创建画像/修订/分析，切换配置读取 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N01 | G01 | §4.4 | 反向 | — | — | 请求体/查询/头/路径含 `owner_id`/`created_by` 任意 P3 端点 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N02 | G01 | §4.4 | 反向 | — | — | 用 owner A 配置按 ID 读取/修改/确认 owner B 的 M1 画像、修订、M3 分析（GET/PATCH/confirm/items/snapshot） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N03 | G01 | §4.4 | 反向 | — | — | 列表查询时数据库中混有多 owner 记录 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N04 | G01 | §4.4 | 反向 | — | — | P3 响应全文/错误 details/日志捕获检查 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N05 | G01 | §4.4 | 反向 | — | — | `P3_OWNER_ID` 为空/纯空白/首尾空白/超 100/含控制字符 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N06 | G01 | §4.4 | 反向 | — | — | M3 请求引用另一 owner 的 `career_profile_revision_id` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N07 | G01 | §4.4 | 反向 | — | — | M1 子行引用跨修订/跨 owner（构造内部绕过请求或旧数据夹具） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-N08 | G01 | §4.4 | 反向 | — | — | 变更 `P3_OWNER_ID` 后读取旧 owner M1/M3 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-B01 | G01 | §4.4 | 边界 | — | — | owner_id 长度 1、100、Unicode 字符（非控制） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-B02 | G01 | §4.4 | 边界 | — | — | 默认值 `local-workspace` 与显式相同/不同值 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-C01 | G01 | §4.4 | 并发 | — | — | 不同 owner 同时读取/写各自 M1/M3 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G01-C02 | G01 | §4.4 | 并发 | — | — | 配置变更在运行中不发生（启动加载固定）；测试重启切换配置 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-P01 | G02 | §5.6 | 正向 | — | — | 相同落库内容的 M1 修订内存投影重复计算 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-P02 | G02 | §5.6 | 正向 | — | — | M2 同 confirmed 分析/同 active 目录重复生成（两次版本） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-P03 | G02 | §5.6 | 正向 | — | — | M3 同输入两次生成（不同 scope 版本） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-P04 | G02 | §5.6 | 正向 | — | — | M3 快照确认重算 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-P05 | G02 | §5.6 | 正向 | — | — | M1 创建包含 rule_based/self_declared/various evidence | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-P06 | G02 | §5.6 | 正向 | — | — | 允许的显式投影（UUID→小写串、业务 DATE→YYYY-MM-DD、JSONB→JSON 值、null/Unicode/emoji）经 `canonical_json_strict` 计算 M1/M2/M3 指纹与子摘要 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-P07 | G02 | §5.6 | 正向 | — | — | 调用点一致性静态/单元检查（R1.2 / R12-02）：M1 `content_fingerprint`、M2 `catalog_snapshot_hash`/`input_fingerprint`/`content_fingerprint`、M3 `input_fingerprint` 与 5 个子摘要、所有公开写端点 `request_hash`、内部种子导入 `skills.seed_import` `request_hash` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N01 | G02 | §5.6 | 反向 | — | — | 分别改动 M1 headline/summary/子行任一字段/排序键/日期精度 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N02 | G02 | §5.6 | 反向 | — | — | 改动 `change_summary`/时间戳/owner_id/catalog 名称/P2 当前状态 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N03 | G02 | §5.6 | 反向 | — | — | 修改 M2 目录 description（name/category/aliases/status 不变） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N04 | G02 | §5.6 | 反向 | — | — | 分别改 M2 行 `review_note`、`candidates_json`、`match_basis_json`、`reviewed_at` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N05 | G02 | §5.6 | 反向 | — | — | 构造 M3 快照字段变化（profile 指纹、JD 内容摘要、mapping 内容指纹、catalog hash、P2 状态任一轴、日期状态、需求/有效映射、rejected 历史、rule_version） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N06 | G02 | §5.6 | 反向 | — | — | 尝试用 M1 `content_fingerprint` 填 M3 `input_fingerprint` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N07 | G02 | §5.6 | 反向 | — | — | M3 快照 JSONB 被篡改任一字段/删除多余键/改数组顺序 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N08 | G02 | §5.6 | 反向 | — | — | M2 confirm 前篡改存储行或 `content_fingerprint` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N09 | G02 | §5.6 | 反向 | — | — | 未投影的 `datetime`/`date`/`UUID` 实例或自定义对象直接进入 M1/M2/M3 指纹对象/子摘要或 `request_hash` 输入 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-N10 | G02 | §5.6 | 反向 | — | — | `Decimal`/`bytes`/`set`/`tuple`/未知对象/有限浮点进入业务指纹或 `request_hash`（防御性夹具） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-B01 | G02 | §5.6 | 边界 | — | — | 空列表/全 null/显式 null/Unicode/emoji/长文本（≤字段上限）进入 M1/M3 指纹 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-B02 | G02 | §5.6 | 边界 | — | — | `skill_id IS NULL` 的 M2 行排序在 `content_fingerprint` 中 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-B03 | G02 | §5.6 | 边界 | — | — | 浮点/NaN/Infinity 进入哈希对象（防御性夹具） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-B04 | G02 | §5.6 | 边界 | — | — | `request_hash` JSON 输入边界：合法请求经 `model_dump(mode="json")`（UUID/枚举/datetime 显式转换、无浮点）计算 hash；注入非 JSON 类型（未投影 UUID/datetime/Decimal/自定义对象） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-C01 | G02 | §5.6 | 并发 | — | — | 同 key/不同 key 并发生成/确认 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G02-I01 | G02 | §5.6 | 集成 | — | — | M1→M2→M3 全链路用同一合成数据多次重放 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-P01 | G03 | §6.8 | 正向 | — | — | 每个 P3 写端点首次请求带 key | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-P02 | G03 | §6.8 | 正向 | — | — | 同 key 同 body 重试（在状态/归档/目录/P2 变化后） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-P03 | G03 | §6.8 | 正向 | — | — | 同 key 不同 body/hash（含 skill_ids 顺序不同） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-P04 | G03 | §6.8 | 正向 | — | — | M1 归档后重放旧成功 PATCH/确认 key | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N01 | G03 | §6.8 | 反向 | — | — | 缺失/空白 Idempotency-Key；超 128 字符 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N02 | G03 | §6.8 | 反向 | — | — | 业务校验失败后同 key 重试修正请求 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N03 | G03 | §6.8 | 反向 | — | — | M1 对 archived 画像新 key 改 title/创建修订/确认 draft；空 PATCH | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N04 | G03 | §6.8 | 反向 | — | — | archived 画像纯重激活带 title 或空 body | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N05 | G03 | §6.8 | 反向 | — | — | 锁定顺序回归：在持有 jd_analyses/mapping/gap 锁后尝试申请 advisory/profile/revision 的注入实现检查 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N06 | G03 | §6.8 | 反向 | — | — | M2 integrity anomaly / needs_review / snapshot stale / content fingerprint mismatch 各触发条件 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N07 | G03 | §6.8 | 反向 | — | — | M3 confirm 各 stale 输入（profile/JD/mapping/P2/rule/catalog） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N08 | G03 | §6.8 | 反向 | — | — | M3 confirm 快照篡改或 items 覆盖/summary 恒等式破坏 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N09 | G03 | §6.8 | 反向 | — | — | 两个不同 key 并发 confirm 同 draft、generate vs confirm、confirm vs archive | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N10 | G03 | §6.8 | 反向 | — | — | 依赖数据库提交失败/连接中断模拟（注入） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N11 | G03 | §6.8 | 反向 | — | — | 实现契约检查：M1-05 未按 §6.1/§6.5.2 对引用技能行取 `FOR SHARE`（或锁序非 `id ASC`、仅用普通 SELECT）的注入变体 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-N12 | G03 | §6.8 | 反向 | — | — | M1-05 校验顺序/错误优先级矩阵（R1.2 / R12-03；断言 §6.1/§6.5.2/§7.2 顺序文本逐字一致）：(a) 引用 deprecated 技能 + 非法 parent_revision_id；(b) 引用不存在技能 + 非法 parent_revision_id；(c) 引用 deprecated 技能 + 合法父版本 + archived 画像；(d) 引用 active 技能 + 非法 parent_revision_id；(e) 合法 payload/父版本/deprecated 技能且非归档 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-B01 | G03 | §6.8 | 边界 | — | — | 同 key 并发创建画像（无行锁） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-B02 | G03 | §6.8 | 边界 | — | — | updated_at 恰好等于 now 的情况 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-B03 | G03 | §6.8 | 边界 | — | — | M3 无 active 映射（draft JD Analysis）生成 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-C01 | G03 | §6.8 | 并发 | — | — | 全模块混合并发（M1/M2/M3/目录/seed 写 + 读）重复运行 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-C02 | G03 | §6.8 | 并发 | — | — | 同作用域/同 key 多请求并发 generate/confirm | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-C03 | G03 | §6.8 | 并发 | — | — | 目录写与 M2/M3 confirm 竞争 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-C04 | G03 | §6.8 | 并发 | — | — | M1-05 创建修订（引用 Skill A，可含多技能按 id ASC）与 M2 废弃/恢复/更新 Skill A 并发（两种提交顺序 + 多轮重复） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-C05 | G03 | §6.8 | 并发 | — | — | P2 更新落在 M3 P2 状态读取线性化时点之后、M3 提交之前（注入屏障：M3 generate 的 L_gen / confirm 的 L_conf 后暂停，提交 P2 状态更新，再提交 M3；覆盖两类 M3 操作；另测更新在 L_conf 之前提交） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G03-I01 | G03 | §6.8 | 集成 | — | — | 验证 P1/P2 既有幂等操作未受影响 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-P01 | G04 | §7.7 | 正向 | — | — | 每个 P3 成功响应/错误响应结构 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-P02 | G04 | §7.7 | 正向 | — | — | 所有 P3 新 code 在 D04 登记表有中文文案且键符合正则 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-P03 | G04 | §7.7 | 正向 | — | — | A12 写响应矩阵：逐一调用 P3 写端点检查成功响应与幂等 `response_json` 形状 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-P04 | G04 | §7.7 | 正向 | — | — | M2-02～M2-05 写响应契约（R1.3 / R13-01）：四个端点成功响应与 `idempotency_records.response_json` 结构 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N01 | G04 | §7.7 | 反向 | — | — | 各写端点缺 key/空白 key/超长 key | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N02 | G04 | §7.7 | 反向 | — | — | 请求体附加 owner_id/created_by/assessment_origin/rule_version/id/version/指纹/skill_key（PATCH）等 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N03 | G04 | §7.7 | 反向 | — | — | Pydantic/FastAPI 类型错误/缺字段/枚举非法/UUID 非法/limit 越界 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N04 | G04 | §7.7 | 反向 | — | — | 各端点校验优先级（§7.2）：如 archived + 非法字段、M2 anomaly + needs_review、M3 non-draft + archived | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N05 | G04 | §7.7 | 反向 | — | — | 同一 `skill_not_found`/`evidence_not_found` 在直接资源与 M1 引用上下文 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N06 | G04 | §7.7 | 反向 | — | — | 错误 details 注入含用户文本的触发场景 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N07 | G04 | §7.7 | 反向 | — | — | M2-09 review 响应/ledger/隐私边界：响应含 `review_note`；同 key 重放；检查应用日志、错误 details、D04 文案及其他写端点响应/ledger | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N08 | G04 | §7.7 | 反向 | — | — | A12/`review_note` 允许路径与保留边界矩阵（R1.2 / R12-04、R12-05）：M2-09 review 写入含哨兵文本的 `note`，生成 M3 分析；枚举 M2-08 GET、M2-09 响应及同 key 重放、M3-07 GET `/snapshot`、M3-05 GET `/items?include_rejected_history=true`、M3-04/列表、M1/M3 写响应与 ledger、应用日志、错误 details、`message`、D04 文案；再按 §10.8 检查 owner 清除范围 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-N09 | G04 | §7.7 | 反向 | — | — | P3 全部写端点 A12 唯一例外矩阵（R1.3 / R13-01）：逐一枚举 M1/M2/M3 写端点，比对成功响应与 ledger `response_json` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-B01 | G04 | §7.7 | 边界 | — | — | 长度/范围边界（title 1/200、skill_key 正则、note 500、aliases 20、版本号、limit 200/201、offset 0） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-I01 | G04 | §7.7 | 集成 | — | — | 前端 API 客户端消费 P3 错误码（D04 设计实现后） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G04-I02 | G04 | §7.7 | 集成 | — | — | P1/P2 既有端点错误契约回归 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-P01 | G05 | §8.6 | 正向 | — | — | 创建修订含自评两维非空 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-P02 | G05 | §8.6 | 正向 | — | — | 创建修订含 manual_review 对象（含两个维度/单个维度/两维 NULL） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-P03 | G05 | §8.6 | 正向 | — | — | 自评非空触发 RuleAssessmentService | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-P04 | G05 | §8.6 | 正向 | — | — | 两维均 NULL 的技能声明 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-P05 | G05 | §8.6 | 正向 | — | — | 同技能同时有 manual_review/rule_based/self_declared/self_assessed | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-N01 | G05 | §8.6 | 反向 | — | — | 公开请求体/嵌套 manual_review 出现 `assessment_origin`/`rule_version`/`system_verified` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-N02 | G05 | §8.6 | 反向 | — | — | 直接 HTTP 猜测 `/rule-assessments` 等端点/调用任何公开端点创建 rule_based | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-N03 | G05 | §8.6 | 反向 | — | — | 篡改/构造 DB 插入 `assessment_origin='system_verified'` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-N04 | G05 | §8.6 | 反向 | — | — | 构造同一 profile_skill 同 origin 两行（违反唯一约束） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-N05 | G05 | §8.6 | 反向 | — | — | 请求 `profile_skills[]` 重复 skill_id | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-N06 | G05 | §8.6 | 反向 | — | — | 公开请求替用户设置 self_declared 高分/伪造 manual_review 以外来源 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-B01 | G05 | §8.6 | 边界 | — | — | 自评 0、4、NULL 各自组合；manual_review 两维 NULL/0/4 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-B02 | G05 | §8.6 | 边界 | — | — | 修改 `m1-assessments-1.0` 规则输入外的任何证据/P2/时间/目录 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-I01 | G05 | §8.6 | 集成 | — | — | 新修订确认后 M3 读取 `level_evaluation_json.candidates[]` | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G05-I02 | G05 | §8.6 | 集成 | — | — | 仅 `git_metadata`/`system_verified`/`agent_reported`/`context` 证据的技能 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-P01 | G06 | §9.6 | 正向 | — | — | 合法日期对/月份精度/至今/结束未知/开始未知/目标日期分别创建修订 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-P02 | G06 | §9.6 | 正向 | — | — | 年份 1000-01-01 与 9999-12-31（day/month） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-P03 | G06 | §9.6 | 正向 | — | — | 四状态用例集（D01 §10 示例） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-N01 | G06 | §9.6 | 反向 | — | tests/test_p3_m1_pure.py::test_parse_date_year_out_of_range_first | 年份 0999/0000/小于 1000 | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-N02 | G06 | §9.6 | 反向 | — | tests/test_p3_m1_pure.py::test_parse_date_format_or_calendar_rejected_without_strip; test_date_precision_pair_and_month_first_day | 日期格式非法/不存在日期（2026-02-30、非闰年 2/29、月份 13）/month 非 01 日/带时间/`YYYY-MM` | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-N03 | G06 | §9.6 | 反向 | — | — | date/precision 不成对；is_current=true 带 end_date/precision | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-N04 | G06 | §9.6 | 反向 | — | — | 确定非法（start_min > end_max）多种精度组合 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-N05 | G06 | §9.6 | 反向 | — | — | 任意 M3 入口篡改 date_context 顺序/状态/补日期 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-B01 | G06 | §9.6 | 边界 | — | tests/test_p3_m1_pure.py::test_derive_date_order_states | 跨精度重叠（month-month 同月、day-month 同月、month-day 同月） | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-B02 | G06 | §9.6 | 边界 | — | — | 闰年 2024-02-29 / 非闰 2025-02-29；月末区间 2026-09-month [09-01,09-30] | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-B03 | G06 | §9.6 | 边界 | — | — | `start_date=NULL` + is_current=true/end 存在各组合 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-B04 | G06 | §9.6 | 边界 | — | tests/test_p3_m1_pure.py::test_parse_date_valid; test_parse_date_year_out_of_range_first; test_parse_date_format_or_calendar_rejected_without_strip | 年份优先校验顺序矩阵：`0000-01-01`、`0999-12-31`、`1000-01-01`、`9999-12-31`、`2026-02-30`、`0000-13-01` | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-B05 | G06 | §9.6 | 边界 | — | tests/test_p3_m1_pure.py::test_parse_date_format_or_calendar_rejected_without_strip; test_parse_date_valid | ASCII 与年份上界格式矩阵（R1.2 / R12-06）：`10000-01-01`、`10000-13-01`、全角数字 `２０２６-０１-０１`、阿拉伯-印度数字 `٢٠٢٦-٠١-٠١`、`+2026-01-01`、`2026-1-1`、`026-01-01`、正常 ASCII `2026-01-01`（含 `0000-01-01`、`0999-12-31` 对照） | PASS | docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G06-B06 | G06 | §9.6 | 边界 | — | — | 日期完整字符串匹配矩阵（R1.3 / R13-03）：`2026-01-01`、`2026-01-01\n`、`2026-01-01\r\n`、`\n2026-01-01`、` 2026-01-01`、`2026-01-01 `（经 API JSON 字符串与 Service 直接调用两条路径） | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-I01 | G06 | §9.6 | 集成 | — | — | 创建含全四状态的 M1 修订→M3 生成→确认→快照读取 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G06-I02 | G06 | §9.6 | 集成 | — | — | D04 格式化（实现后）对 P3 日期字段/四状态展示 | NOT RUN | —（实现测试见 test_p3_* 本轮通过，但未建立/执行本 ID 级验收节点） |
| T-D05-G07-P01 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p01_stepwise_upgrade_exact_tables | 从 0006 逐级升级 0007→0008→0009 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P02 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p02_upgrade_head_twice_idempotent | `upgrade head` 连续执行两次 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P03 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p03_stepwise_downgrade_roundtrip_keeps_p1_p2 | 逐级 downgrade 0009→0008→0007→0006 再 upgrade | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P04 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p04_compare_metadata_zero_diff | `compare_metadata` head 对比 `Base.metadata` | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P05 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p05_exact_introspection | 精确 introspection：30 表列类型/可空/无 server_default/FK RESTRICT/约束与索引名/部分唯一索引 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P06 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p06_guard_rejects_other_database | 迁移只使用 `workbench_test`/统一守卫；尝试指向 workbench_other 或注入 t1_6b 路径 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P07 | G07 | §10.9 | 正向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_p07_seed_import_and_empty_catalog_boundary | 种子导入（内部）与空表迁移边界 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P08 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 非 `requirement_unresolved` 项 `required_theory_level`/`required_practice_level` 取 1..4 边界值（1/4）；`requirement_unresolved` 两项 NULL | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-P09 | G07 | §10.9 | 正向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | DB 直接 INSERT（绕过 Service）`requirement_unresolved` 项 `required_theory_level=NULL` 且 `required_practice_level=NULL`；同构造经 Service/生成器生成 `requirement_unresolved`；对照组 `requirement_unresolved` 理论=3 实践=NULL、理论=NULL 实践=3、理论=3 实践=3 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N01 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_n01_check_constraints_reject_invalid_values（仅 DB 代表性 CHECK） | 修改 0007–0009 任何 CHECK 允许/禁止值（系统日期越界/年份/rule tuple/kind target/重复唯一等） | BLOCKED | 阻塞：DB 代表性 CHECK 拒绝已通过；服务层同集合一致性全矩阵未建。可恢复条件：补齐 N01 全表 CHECK 与 Service 同集合拒绝映射测试。 |
| T-D05-G07-N02 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_n02_p3_migrations_scope_static | 尝试在 P3 迁移中创建额外表/列/触发器或修改 P1/P2 表 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N03 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_n03_fk_restrict_blocks_parent_deletes | 绕过公开输入直接构造 P2/P1/M3 FK 引用或删除父行 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N04 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill | 导出范围测试：多 owner 合成数据 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt；事务内只读导出范围/清单哈希演练（未新增公开端点） |
| T-D05-G07-N05 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n05_no_public_export_or_clear_endpoints | 导出期间尝试调用公开导出端点 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N06 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill | 受控清除顺序测试：先删父行/乱序/直接尝试 P2 删除 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt；§10.8 顺序删除与乱序 FK RESTRICT 探针（事务回滚，无持久删除） |
| T-D05-G07-N07 | G07 | §10.9 | 反向 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill | 清除事务中人为注入失败（中途 SQL 错/校验失败） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt；嵌套事务注入失败后计数不变、可重试 |
| T-D05-G07-N08 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项等级为 0 / 5 / NULL；Service/生成器尝试输出 0 值 | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N09 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | DB 直接 INSERT/UPDATE（绕过 Service）非 `requirement_unresolved` 项：`required_theory_level=NULL`、`required_practice_level=3`（其余字段合法） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N10 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项：`required_theory_level=3`、`required_practice_level=NULL` | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N11 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 直接 INSERT/UPDATE 非 `requirement_unresolved` 项：`required_theory_level=NULL`、`required_practice_level=NULL` | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-N12 | G07 | §10.9 | 反向 | DB 集成/静态 | tests/test_p3_migrations.py::test_p08_p09_and_n08_n12_required_levels_matrix; tests/test_p3_g07_lifecycle_drill.py::test_g07_p08_p09_n08_n12_service_level_matrix | 0/5 数据库拒绝矩阵（R1.2 / R12-01）：非 `requirement_unresolved` 项 (theory,practice) ∈ {(0,3),(3,0),(5,3),(3,5),(0,0),(5,5)} 直接 INSERT/UPDATE（绕过 Service） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-B01 | G07 | §10.9 | 边界 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill（范围/计数/空/仅 M1/混合/多 active 演练） | 30 表精确集合；空表/仅 M1/仅 M3/混合数据清除；多 active 画像 owner | BLOCKED | 阻塞：清除范围与计数演练通过；备份与数据库外运维审计档案未实现（P3.0/P3.1 不建备份系统/审计表）。可恢复条件：独立审批的备份/审计运维流程落地后补验。 |
| T-D05-G07-B02 | G07 | §10.9 | 边界 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill（哈希/个人数据清除断言） | 清除后 P1/P2/M2/目录内容哈希对比 | BLOCKED | 阻塞：P1/P2/M2/目录哈希一致与个人数据清除断言通过；运维审计档案未实现，无法验证“审计不含个人正文”。可恢复条件：同 B01。 |
| T-D05-G07-B03 | G07 | §10.9 | 边界 | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n06_n07_b01_b02_b03_export_and_clear_drill（部分：哈希/M2 ledger/导出副本） | 数据生命周期矩阵（R1.3 / R13-02、R13-04）：正常运行观察自动清理；经 PO 与架构师批准清除 owner 后检查 M1/M3 个人数据图与对应 P3 幂等记录；再检查 M2 共享数据与 M2-09 ledger；检查 M3 快照 `review_note` 副本；比对 P1/P2/M2 源数据哈希与计数；检查导出副本 | BLOCKED | 阻塞：部分演练通过；缺 M2-09 review 完整 {rows,summary}（含 review_note）与 M3 快照 review_note 副本的合成夹具，且未做运行期无自动清理的时域观察。可恢复条件：构造含 review_note 的映射集与 M2-09 ledger 夹具后补齐。 |
| T-D05-G07-N13 | G07 | §10.9 | 反向（静态交叉引用） | — | tests/test_p3_g07_lifecycle_drill.py::test_g07_n13_static_cross_reference | 静态交叉引用测试（R1.4 / R14-01～R14-03）：扫描 §2.1 I-01、§10.7、§10.8、§10.9 及 P3.1 静态交付物（路由表/Repository 接口/迁移 DDL 中的 DELETE/级联） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |
| T-D05-G07-I01 | G07 | §10.9 | 集成 | — | — | 合成数据全量迁移升级+种子导入+导出/清除设计演练（未来，不在 P3.0 执行） | NOT RUN | NOT RUN：设计规格标注“未来，不在 P3.0 执行”；审批/备份/恢复重放链不在 P3.1 授权范围，未建公开工具。 |
| T-D05-G07-I02 | G07 | §10.9 | 集成 | DB 集成/静态 | tests/test_migration_0002..0006.py（全部通过）+ tests/test_p3_migrations.py（10 passed） | 现有 P2 迁移测试在 0007–0009 加入后运行（P3.1 兼容重构后） | PASS | docs/p3/evidence/P3_1_v1.1/g07_pytest.txt; docs/p3/evidence/P3_1_v1.1/full_pytest.txt |

## 本轮复测说明（修复任务 v1.0，2026-12-20）

- 本轮环境探测：Docker daemon 未运行，`127.0.0.1:5432` 连接拒绝，PostgreSQL `workbench_test` 不可用；未连接任何数据库。
- 实测后端全量 pytest：351 passed, 296 skipped, 1 warning（skip 为 DB 不可用跳过）；P3 六文件子集：72 passed, 39 skipped。
- 本轮未重跑 G07 数据库迁移/清除演练，台账中 G07 结果保持历史登记；其余 D05 项保持 NOT RUN/BLOCKED，未达到 137/137 PASS。
- 详细执行记录见 `docs/p3/P3_1_REPAIR_EXECUTION_REPORT_v1.0.md`。


## 本轮复测说明（v1.1，2026-12-20）

- 基线 commit：`4bf83a845018ef8871174fcfbf76e9f89da3f21d`（工作树含本轮未提交修改；未执行任何 Git 写操作）。
- 环境：PostgreSQL 17.12，只连接 `workbench_test`；Node v26.15.0 / npm 12.2.3；Python 3.13.16 / pytest 8.4.2 / ruff 0.17.7 / mypy 2.4.1。
- 命令与真实结果：
  - `apps/api/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` → **652 passed, 1 warning, 0 failed, 0 skipped**，退出码 0（日志 `docs/p3/evidence/P3_1_v1.1/full_pytest.txt`）。
  - `pytest -q tests/test_p3_migrations.py tests/test_p3_g07_lifecycle_drill.py` → **15 passed, 1 warning**，退出码 0（`docs/p3/evidence/P3_1_v1.1/g07_pytest.txt`）。
  - ruff check app tests / ruff format --check app / mypy app → 退出码 0（`ruff_check_app_tests.txt`、`ruff_format_check_app.txt`、`mypy_app.txt`）。
- 本轮新增 G07 覆盖（真实测试节点见各行）：
  - 新增 `tests/test_p3_g07_lifecycle_drill.py`（5 个节点）：P07 种子/空目录边界；P08/P09/N08–N12 的 Service 1..4 自检与 422 不落库/不写 ledger；N04 事务内只读导出范围/清单哈希；N05 无公开导出/清除端点；N06/N07/B01/B02 受控清除顺序、乱序 FK RESTRICT、失败回滚、空/仅 M1/混合/多 active 范围与 P1/P2/M2 哈希不变；N13 静态交叉引用；B03 部分演练。
  - `app/services/gap_analyses.py` 增加生成期 required level 1..4 自检（C1/R1.2 Service 侧缺失修复），否则 P08/P09/N08–N12 的 Service 断言无法通过。
- 明确未做 ID 级验收的组：G01–G06 共 110 项中 105 项保持 `NOT RUN`；其功能由 `test_p3_profiles_api.py` / `test_p3_skills_api.py` / `test_p3_gap_api.py` / `test_p3_gap_pure.py` / `test_p3_m1_pure.py` 等实现测试覆盖并全部通过，但这些节点并非逐 ID 设计的验收断言，故不登记 PASS。
- G07 剩余 BLOCKED：N01（仅 DB 代表性 CHECK，服务层同集合全矩阵未建）、B01/B02（备份与数据库外运维审计档案未实现）、B03（缺 M2-09 review_note ledger 与 M3 快照 review_note 副本合成夹具及运行期观察）；I01 保持 NOT RUN（未来事项，不在 P3.1 授权范围）。
- 未修改冻结设计、Registry v1.18、Freeze Manifest、GOV06/07、D01–D05 正文；未新增公开导出/清除端点或 Repository 删除原语；未读取/提交 `.env`/密钥。
