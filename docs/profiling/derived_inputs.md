# C1 剖析：派生输入清单与统计口径

- owner：C
- 对应任务：C1（派生输入剖析）
- 状态：**字段清单与口径已定；真实 dump 计数待补**（同 `lookups.md`，D-011）
- 相关：`docs/derived_design.md`（表结构与刷新规则）、`tools/profile_c_inputs.py`、`docs/test-results/c-local-validation.md`

## 1  派生表需要哪些输入

| 派生对象 | 来源表 / 字段 | 计算口径 | 用于 |
|---|---|---|---|
| `content_license` | `Posts.ContentLicense`、`Comments.ContentLicense`、`PostHistory.ContentLicense` | 三个文件的属性值去重为 `content_license.code`；三处分别以外键引用；某文件无此属性时按 NULL 记录 | 许可合规（非 RQ，但评审 §6 明确三个内容表都有该字段） |
| `tag_stats.question_count` | `posts.post_type_id`、`post_tag.post_id`、`tags.id` | 带该 tag 的帖子中 `post_type_id = 1` 的数量 | RQ1 |
| `tag_stats.answer_count` | 同上 | 带该 tag 的帖子中 `post_type_id = 2` 的数量（通常为 0） | RQ1 |
| `tag_stats.post_count` | `post_tag` | 带该 tag 的全部帖子数（不看 post_type） | RQ1 |
| `tag_stats.score_sum` / `avg_score` | `posts.score` | `sum(score)`；`avg_score` 由生成列按 `score_sum / post_count` 计算，过程不得写 | RQ1 |
| `tag_stats.last_post_date` | `posts.creation_date` | 带该 tag 帖子的 `max(creation_date)` | RQ1 |
| `tag_cooccurrence` | `post_tag` 自连接 | 同一帖子上无序标签对，`tag_a_id < tag_b_id`，`count(*) = 同时带两标签的帖子数` | RQ1 |
| `user_activity_summary.*` | `users.id`；`posts.owner_user_id/post_type_id/creation_date`；`comments.user_id`；`votes.user_id`；`badges.user_id` | 以 `users` 为左表（含零活跃用户）；问题/回答按 `owner_user_id` 与 `post_type_id`；评论/投票（投出）/徽章按 user_id 计数；`last_post_date = max(posts.creation_date)` | RQ3 |
| `analysis_job` / `analysis_result` | 由过程写入 | 不来自 dump 值频次；参数与结果由 `sp_run_analysis` / 人工 SQL 产生 | RQ1–RQ3 结果留存 |
| `import_batch` | 由 ETL 写入 | 不来自 dump 值频次；用于导入血缘（B 的 ETL） | 运行与质量追溯 |
| `audit_log` | 由 `trg_users_audit` 等写入 | 不来自 dump 值频次；记录敏感字段变更列名 | 安全审计 |

## 2  C1 剖析工具实际给出的输入统计

| 工具报告章节 | 提供的数 | 用到的派生 / 分析 |
|---|---|---|
| §1 文件清单 | 候选文件是否存在、大小 | 判断可建哪些表（A/B 的基线范围） |
| §2 查找表剖析 | 行数、字段、重复 ID、缺 Name、ID→Name 样例 | `post_types` / `link_types` / `history_types` / `vote_types` / `close_reason_types` 的种子与字典 |
| §3 枚举对账 | 每个枚举属性：行数、缺属性行数、不同取值数、用到但无定义、定义但未用 | 通知 A/B 修正种子；避免 `tag_stats` 等依赖的 `post_type_id` 无法映射 |
| §4 ContentLicense | 三个内容表的取值种数与 Top 值、空值行 | `content_license` 表内容；`posts.comments.post_history.content_license` 外键检查 |
| §5 标签/问答 | `Posts` 行数、问题/回答数、带 `AcceptedAnswerId` 的问题数、`Tags` 拆分后的 Top 标签、按年问题/回答/采纳引用、`AnswerCount` 分布 | `tag_stats` / `tag_cooccurrence` 的输入规模预估；RQ1 年度趋势的合理性检查；`Posts.AnswerCount` 与重算差异的数据质量线索 |

工具不替代 A/B 的完整数据质量报告（字段空值率、孤儿、重复主键等由 A/B 的 profiling 负责）；C1 只做“查找字典与派生输入”的交叉核对。

## 3  统计口径与注意

1. **标签**：按 `Posts.Tags` 的 `|` 拆分并去首尾空格；空片段跳过；大小写按原样保留（与 A 的 `post_tag` 拆分规则一致）；`Tags.xml` 的 `Count` 可能与拆分结果不一致 → 记为数据质量线索，派生表不采用 `Tags.Count`；
2. **问题/回答**：仅 `PostTypeId = 1/2` 计入问题/回答；其他类型不计入（但若带 `post_tag` 仍会计入 `tag_stats.post_count` 与共现，口径见 `docs/derived_design.md`）；
3. **用户活跃**：包含零活跃用户（`users` 左表）；`owner_user_id` 为 NULL 的帖子不计入任何用户的 `question_count`/`answer_count`（但仍在 `posts` 表中）；孤儿用户引用不进入派生统计（A/B 的孤儿策略决定是否保留核心行）；
4. **源计数不采信**：`Posts.AnswerCount`、`CommentCount`、`FavoriteCount`、`Score`（源字段）与重算结果的差异由 A/B 记录；派生表一律按实际行聚合（`score` 本身是源字段，用于 `score_sum`）；
5. **时间**：`timestamptz` 统一按 UTC 存储；C1 的按年统计使用 `AT TIME ZONE 'UTC'` 再取年份，避免本地时区跨年偏差；
6. **许可**：三个内容表都可能带 `ContentLicense`；缺失文件 / 属性按 NULL 记录，在数据字典中说明；
7. **共现**：所有出现在 `post_tag` 的帖子都参与（不限定问题类型）；标签对无序、去重；次数 = 帖子数（不是投票数）。

## 4  需要真实数据确认的清单

- [ ] 三个内容文件是否都含 `ContentLicense` 属性？取值中是否有 `CC BY-SA 4.0` 之外的值？
- [ ] `Posts.PostTypeId` 的实际取值集合是否超过 `{1, 2}`？是否有其他类型带 `Tags`？
- [ ] `Posts.Tags` 中是否存在重复标签、空片段、大小写差异或标签名在 `Tags.xml` 中找不到的情况？（评审 §6 的“标签名孤儿”）
- [ ] `Posts.AnswerCount` 与按 `post_type_id = 2` 重算的答案数差异比例（数据质量亮点）；
- [ ] 零活跃用户比例（用于评估 `user_activity_summary` 全量刷新的行数与耗时）；
- [ ] 标签共现对数量与最大的单标签帖子数（评估 `tag_cooccurrence` 的大小；全量 Stack Overflow 需要关注存储与刷新耗时）。

## 5  合成样例自测（仅验证工具）

用 9 个合成 XML（8 核心 + `PostTypes.xml`）运行 `tools/profile_c_inputs.py`：

- Posts 3 行（2 问题 / 1 回答），1 个问题带 `AcceptedAnswerId`；
- `Posts.Tags` 拆分：3 个不同标签，Top 为 `sql`（2 次）、`database`（1）、`python`（1）；
- `ContentLicense`：Posts 有 `CC BY-SA 4.0`（2）与 `CC BY-SA 3.0`（1）；Comments、PostHistory 各 1 个 `CC BY-SA 4.0`；
- `PostTypes.xml` 对账通过（`1=Question`, `2=Answer`）；其他查找表缺失时对账栏显示“无法对账”。

同 `lookups.md`：这是合成样例，**不是真实 dump 的结果**。

## 6  真实数据到位后的动作

- [ ] 运行 `python tools/profile_c_inputs.py --site-dir <站点目录> --top 20 --out docs/profiling/generated/<site>_c1.md`；
- [ ] 把报告里的 §4、§5 摘要回填本文件（增加“真实数据结果”小节）；
- [ ] 若标签/许可/枚举出现异常，提给 A/B：A 改字典/ER，B 改导入与质量报告；
- [ ] 更新 `docs/decisions.md` D-011 状态。
