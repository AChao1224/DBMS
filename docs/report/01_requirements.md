# 1 需求分析

- 撰写：张惜惟；对应需求分析；版本：2026-12-29
- 说明：本章是 `docs/requirements.md` 的报告稿；详细编号、追溯矩阵与评审状态以该文件为准。用户互动域剖析、查找与派生输入剖析、用户互动域建表 `020`、005 暂存层与 ETL 导入、索引与性能 `040`、视图、过程与触发器 `050/060/070`（刘子城接管）、从零重建与刘子城的实现均已合入 `main`；真实 bioacoustics 数据已在独立测试库跑通建库→导入→安全/RQ/前端；主库 `sedb` 是否最终导入仍待确认。

## 1.1 背景与目标

本组选择“数据库设计（第 2 题）”，研究对象为 Stack Exchange Data Dump。Stack Exchange 把站点内容以 XML `row` 属性的形式导出：问题与回答同表、标签是帖子上的多值字符串、历史修订保存当时显示名、用户可能被删除、类型名称在查找表中。把这些扁平数据还原为可查询、可约束、可重复构建的本地关系数据库，是本题的核心。

本项目要交付的数据库需要：

1. 覆盖内容、用户互动、派生治理三块领域，不少于 20 张表（实际口径 22 张，可选扩展到 27）；
2. 用 PK/FK/UK/CHECK、自引用/可延迟外键与触发器表达源数据隐含的完整性规则；
3. 支撑“标签主题演化、回答质量与采纳、用户成长与参与”三个研究问题（RQ1–RQ3）；
4. 提供可复现的 ETL、校验、刷新、只读展示与安全设计；
5. 如实记录 AI 辅助内容与人工验证。

## 1.2 范围与口径

- **数据**：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`flymin/stackexchange_20260331`），压缩包 1,893,635 字节，SHA-256 `8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000`；版本、来源与限制见 `docs/data.md`。
- **表数**：当前 dump 只有 8 个核心 XML，没有查找表/审核公告 XML。因此实际按 **22 张基线**：8 核心表 + `post_tag` + `content_license` + 5 张种子查找表 + 7 张派生/治理表。审核/公告 5 张为可选扩展，文件存在时到 27 张；当前不建空表。
- **不在范围**：爬虫、自然语言处理/机器学习模型本身、高并发在线服务、复杂交互式可视化。
- **数据前提**：查找表名称来自随包 `sede-and-data-dump-schema.md`；不凭记忆为“文档有、XML 没有”的字段建列。

## 1.3 使用者与典型场景

| 使用者 | 典型场景 | 主要对象 |
|---|---|---|
| 研究分析者（只读） | 按标签/时间/用户检索问答；RQ1 标签共现、RQ2 采纳质量、RQ3 用户成长；用户字段只看脱敏视图 | `posts`、`comments`、`post_history`、`post_links`、`tags`、`post_tag`、`v_users_public`、派生表 |
| ETL 管理员 | 校验 8 个核心 XML；按字段映射拆标签；分批装载；失败重跑；查看行数/批次 | `sql/005_staging.sql`、殷启超的 `import_dump.py`、`import_batch`、`stg_error` |
| 数据库管理员 | 从空库按脚本重建；维护索引/过程/触发器；备份；审批结构变更 | `sql/010~080`、`run_all.sql`、`docs/decisions.md` |
| 展示用户 | 只读浏览业务表/视图，分页，按主键排序，无写入口 | `web/`、`v_users_public`、`v_audit_public` |

## 1.4 功能需求

| 编号 | 需求 | 验收证据 |
|---|---|---|
| FR-01 | 批次导入 8 个核心 XML；记录批次、行数、耗时、校验值；失败可重跑且不翻倍 | 殷启超的 ETL、`import_batch`、`docs/etl.md` |
| FR-02 | 字段级可追溯：源属性→目标列→类型→可空→转换→约束/备注 | 字段映射与数据字典；3 个字段抽样回查 |
| FR-03 | 完整性：PK/FK/UK/CHECK；跨行规则用触发器/过程；异常隔离 | 张惜惟的 010/015；殷启超的 020/025；刘子城的 050/060/070；测试记录 |
| FR-04 | 标签规范化：Posts.Tags 拆成 post_tag；兼容双格式；可反查与共现 | `post_tag`、`tags`；RQ1 |
| FR-05 | 支撑 RQ1–RQ3 的查询与结果留存 | 刘子城的分析 SQL、`analysis_job/result`、殷启超的索引/过程 |
| FR-06 | 分析参数与结果可保存、可复现 | `analysis_job`、`analysis_result` |
| FR-07 | 只读展示：分页、按主键排序、无写入口；users 脱敏 | `web/`、`v_users_public` |
| FR-08 | 导入血缘与敏感字段变更审计；提供校验/重建入口 | `import_batch`、`audit_log`、殷启超/刘子城的测试脚本 |

## 1.5 非功能需求

| 编号 | 类别 | 要求 |
|---|---|---|
| NFR-01 | 性能 | 小站点导入分钟级；典型研究查询尽量秒级；用 EXPLAIN (ANALYZE, BUFFERS) 做前后对比 |
| NFR-02 | 可复现 | 固定版本/URL/SHA256；按编号脚本从空库重建；UTF-8；文件头 owner/task |
| NFR-03 | 可靠性 | 批次失败可重试；幂等；约束不可绕过；失败有血缘记录 |
| NFR-04 | 安全 | 最小权限、脱敏、审计；防注入/XXE/XSS |
| NFR-05 | 可维护性 | 统一小写下划线命名；G1/G3 后结构变更受控；字典/ER/DDL/报告一致 |
| NFR-06 | 容量 | 长文本用 text/TOAST；预留解压体积 2–3 倍空间；按实际行数估算 |
| NFR-07 | 数据保真 | 缺失→NULL；空串保留；时间按 UTC 存 timestamptz；不臆造列 |
| NFR-08 | 可审计 | 每次变更有问题—选项—决定—理由—影响文件；复核有结论 |

## 1.6 研究问题（RQ）

### RQ1 技术主题演化与标签共现

- 输入：`posts(id, post_type_id, score, creation_date)`、`tags(id, tag_name)`、`post_tag(post_id, tag_id)`，以及 `tag_stats`、`tag_cooccurrence`。
- 输出：热门标签 Top-N（帖子数/问题数/平均分/最近发帖）；共现对 Top-N（阈值≥2）；Top 10 标签的年度问题数。
- 口径：同帖的无序标签对，`tag_a_id < tag_b_id`；年度按 UTC；只统计问题。
- 验收：`analysis/RQ1_tag_cooccurrence.sql`（刘子城已实现）；索引需求 `post_tag(tag_id, post_id)`、`posts(post_type_id, creation_date)`。

### RQ2 回答质量与采纳行为

- 输入：`posts` 的自引用 `parent_id`、`accepted_answer_id`、`score`、`answer_count`；`votes`、`comments`、`users`（公开列）。
- 输出：回答数分桶的采纳率/平均分；被采纳/未采纳回答的得分与投票；被采纳回答是否最高分（并列算最高）。
- 口径：VoteTypeId 2/3 = UpMod/DownMod；采纳以 `posts.accepted_answer_id` 为准；同题合法性由 BR-02 保证。
- 验收：`analysis/RQ2_answer_quality.sql`（刘子城已实现）。

### RQ3 用户成长与社区参与

- 输入：`users(creation_date, reputation)`、`posts(owner_user_id, post_type_id, creation_date)`、`comments(user_id)`、`badges(user_id)`、`votes(user_id)`、`post_history(user_id)`，以及 `user_activity_summary`。
- 输出：按注册年份/声望/徽章分段的用户数、人均问题/回答/评论/徽章/投票；只输出公开字段。
- 口径：以 users 左连接，保留零活跃用户；不用源计数字段代替聚合；敏感字段只用 `v_users_public`。
- 数据限制：Votes 11,069 行中仅 8 行有 `user_id`（6 BountyStart、2 Favorite），其余 11,061 行为 NULL；RQ3 主指标用注册年份/声望/徽章、问题/回答/评论，`vote_given_count` 只作最小口径并在报告中注明。
- 验收：`analysis/RQ3_user_growth.sql`（刘子城已实现）。

## 1.7 业务规则

| 编号 | 规则 | 落点 |
|---|---|---|
| BR-01 | PostTypeId=1 问题 `parent_id` 为空；2 回答必有 `parent_id`；其他类型按枚举 | `posts` CHECK；`post_types` FK；ETL |
| BR-02 | `accepted_answer_id` 必须指向同题下的回答 | 殷启超的 `trg_accept_answer_check`；普通 FK + 触发器 |
| BR-03 | 标签多值拆分：兼容 `<a><b>` 与 `a|b`，去空白/空标签；大小写原样保留，不做 lower() 合并 | 殷启超的 ETL；`post_tag`；区分大小写 UK |
| BR-04 | 源缺 user id → NULL；保留显示名快照；`-1` 是 Users 哨兵，不能当孤儿/删除 | 张惜惟的字典；殷启超的 import；015 |
| BR-05 | `owner_display_name` / `user_display_name` 是历史快照 | 字典；触发器/ETL |
| BR-06 | 许可：`content_license` 覆盖 posts/comments/post_history；PostHistory 缺失按 NULL；保留 CC BY-SA 归属 | 张惜惟的 010；刘子城的视图/前端 |
| BR-07 | 审核/公告文件存在才建 5 表；当前不建空表，22 张基线 | 字典/ER；殷启超的可选扩展 |
| BR-08 | 隐私最小化：users 敏感字段不进入只读前端；研究输出聚合/公开字段；真实 Users 无 `email_hash`/`profile_image_url`，不造空列 | 刘子城的 080/安全测试已按真实 Users 字段修正并入 `main` |

## 1.8 追溯与假设

- 需求到表/列的追溯矩阵见 `docs/requirements.md` §7；张惜惟负责的域内字段映射见 `docs/data_dictionary_content.md`，全库索引见 `docs/data_dictionary.md`。
- 当前采用 **22 张基线**；若课程要求 27 张且能提供审核公告 XML，按 BR-07 扩展。
- **脚本顺序**：任务书要求 005→010→020→030，但 010 的 4 个 users 外键与殷启超的 020 存在先后冲突。张惜惟把跨域外键放到 020 之后的 `015_content_user_fks.sql`；殷启超的 `run_all.sql` 已采用 `005→010→020→015→030→...`（015 补内容域到 users 的跨域外键）。
- **数据列口径**：真实 Posts 无 FavoriteCount/DeletionDate，Tags 无 IsModeratorOnly/IsRequired；正式 010 不建这些列。**Users.xml 实际无 EmailHash/ProfileImageUrl/Age**；刘子城的 080 已按真实 Users 字段修正，视图、过程与触发器 `050` 已从 `v_question_detail` 移除 `favorite_count`，相关脚本均已合入 `main`。
- **站点假设**：当前为社区镜像；如必须使用 Archive.org 官方原包，需重跑内容域剖析、查找与派生输入剖析。
- 殷启超/刘子城的实现已合并并使用本章的 requirements/ER；刘子城已在 `c-finish` 补接口核对结论（通过，`docs/reviews.md` §4）；**殷启超对本章的逐条书面评审记录仍待殷启超本人补**，本报告稿不伪造殷启超的签收。
