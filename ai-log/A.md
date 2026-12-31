# AI 贡献台账 — A（建模与需求）

- 记录人：A；日期：2026-12-31
- 使用工具：DeepSeek Harness 编程代理（模型 `deepseek-flash`）；本机 Python 3.12 + lxml、PGlite 0.6.4、PostgreSQL 16.16（WSL/Docker 临时验证环境）
- 说明：以下为 A 的交付物生成/验证过程中实际使用的 AI 辅助记录。AI 不是“最终签字人”；所有结构、数字和结论需由 A/B/C 人工复核。
- 状态说明：本会话中 AI 已执行实际数据剖析与 PostgreSQL 测试；**B/C 复核、最终定稿尚未完成**，因此不写“已人工验收”。

| 序号 | 日期 | 工具 / 模型 | 任务 / 问题 | 提示摘要 | 输出去向 | 采纳情况 | 人工修改 / 验证 |
|---:|---|---|---|---|---|---|---|
| A-01 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 阅读课程任务书、三人分工方案与仓库现状，明确成员 A 的 A1–A9 范围与依赖 | 只负责 A；按项目要求完成；不要越权改 B/C；完成后推送到单独分支 | 本文件、`docs/handoff/A-deliver.md`、`docs/reviews.md`、`docs/decisions.md` | 部分采纳：用于梳理 A 范围与接口冲突 | 人工复核待 B/C；A 范围的结论由当前会话实际核对源码/任务书 |
| A-02 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 编写只读内容域剖析脚本，分析真实 `bioacoustics` 2026-03-31 社区镜像 | 读者要 Posts/Comments/PostHistory/PostLinks/Tags 每字段空值/样例/重复/日期/枚举/孤儿/Tags 双格式；每文件 3 行样例；生成 Markdown | `tools/profile_content.py`、`docs/profiling/content.md` | 部分采纳：是 A2 的主要产物 | 真实数据执行成功；A2 的字段/孤儿/Tags 结论由当前会话重算核对；B/C 待评审 |
| A-03 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 写 `docs/requirements.md`：4 类使用者、FR-01–08、NFR、RQ1–3、BR-01–08、追溯矩阵 | 按分工方案第 3 章与真实数据；BR/FR 编号完整；每条追溯到表/列 | `docs/requirements.md`、`docs/report/01_requirements.md` | 初稿（部分采纳） | A 自检 FR/BR/RQ 覆盖；B/C 尚未正式评审；数据事实已用 A2 核对 |
| A-04 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 写 10 张内容表的字段映射、NULL 语义、查找表种子和 `010` DDL | 按“源属性→目标列→类型→可空→转换→约束”逐列；不写索引/视图/过程/触发器；真实字段优先 | `docs/data_dictionary_content.md`、`sql/010_content_schema.sql`、`sql/015_content_user_fks.sql` | 初稿；部分采纳 | 当前会话在 PostgreSQL 16.16 空库执行 010、015 及 C 的 030；12 个约束负例通过；B/C 待复核 |
| A-05 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 设计概念模型：22 张基线 + 可选 5 张，实体/联系/基数/自引用/双角色/规范化论证 | 先 ER 后 DDL；覆盖 27 表口径；受控冗余说明；ER 可编辑且 PNG 可读 | `docs/design_notes.md`、`docs/er_model.drawio`、`docs/er_model.png`、`docs/report/03_conceptual.md` | 初稿；部分采纳 | 生成后检查 PNG；B/C 的 G1 评审未完成；结构字段与实际 XML 已核对 |
| A-06 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 写逻辑设计章节与全库字典汇总，给出 B 的索引建议 | 规范化 1NF–BCNF + 受控冗余；索引建议以 RQ/查询为依据；不越权写 B/C 的 DDL | `docs/report/04_logical.md`、`docs/data_dictionary.md` | 初稿；部分采纳 | 与 C 的 030 做接口兼容性测试；B 的 020/040/060/070 未交付，无法复核 |
| A-07 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 复核 C 的 `c-deliver` 030/080，检查接口/列/权限冲突 | 只读复核；列出通过项与阻塞；不修改 C 的文件 | `docs/reviews.md`、`docs/test-results/a-c030-compat-pg16.txt` | 部分采纳 | 030 兼容性测试通过；080 因 B 的 020 与实际 users 列冲突未通过；C/B 需处理 D-008 |
| A-08 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 整理 A 的交付说明与后续集成步骤 | 给其他组员一份“我做了什么/怎么验证/还差什么”的交接文件 | `docs/handoff/A-deliver.md` | 初稿 | 以本分支实际文件为准；git 提交前复核 |
| A-09 | 2026-12-31 | DeepSeek Harness / deepseek-flash | 读取远端新增的 B2 剖析、C 的 c-b6（B6 050/060/070/080），更新 A 的复核/决策/交接 | 核对 A 的 010 与 B2/C B6 的接口；发现 B6 050 依赖 `posts.favorite_count`；确认 c-b6 已按 B2 修正 users 审计列 | `docs/reviews.md`、`docs/decisions.md`、`docs/handoff/A-deliver.md`、`docs/test-results/a-b6-050-interface-check.md` | 部分采纳：A 依据 A2/B2 做接口复核，未修改 C 的 B6 文件 | A 在 PG16 上验证：原版 050 报 favorite_count 不存在；临时删该列后 4 视图创建成功；B2/C B6 的完整正式联调仍需 B 的 020 与真实数据 |

## 附：人工核验点（提交前请 A/B/C 逐项确认）

- [ ] A 的 010/015 在 B 的正式 PostgreSQL 16.10（或最终环境）按 `005→010→020→015→030` 从空库复跑；
- [ ] B 的 020 保留 `Users.Id=-1`，并确认 C 的 080 中 `email_hash`/`profile_image_url` 的实际列问题；
- [ ] B/C 对 requirements、ER、内容字典给“通过/修改后通过/不通过”；
- [ ] C 确认 `docs/decisions.md` 中 D-001/D-003/D-004/D-006/D-008/D-010/D-014 的最终状态；
- [ ] 若改用官方 Archive.org 原包或换站点，重跑 A2/C1 并更新字典/ER/种子。
