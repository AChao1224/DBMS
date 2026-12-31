# 第 8 章  索引与性能测试（草稿）

- 负责人：殷启超
- 对应任务：B5
- 代码：`sql/040_indexes.sql`
- 详细记录：`docs/performance.md`

## 8.1 测试方法

- 环境：Windows + PostgreSQL 16.10；`sedb_b4_test`；bioacoustics 2026-03-31（Posts 1,859、Votes 11,069、Post_tag 1,596）。
- 基线：不执行 `040_indexes.sql`，`ANALYZE` 后采集 `EXPLAIN (ANALYZE, BUFFERS)`。
- 加索引：执行 `040` 的 19 个 B-tree 索引并 `ANALYZE`，同一组 SQL 重跑。
- 指标：访问路径、Execution Time、shared buffer；每组各执行一次，绝对值在毫秒级。

## 8.2 查询与结果

| 编号 | 业务问题 | 基线 | 加索引后 | 变化 |
|---|---|---|---:|---|
| Q1 | 标签 `pam` 下最近 20 个问题 | 0.417 ms，Seq Scan `post_tag` + Hash Join | 0.319 ms，Index Only Scan `idx_post_tag_tag_post` | `post_tag` 1,596 行全扫 → 按 tag 反查 |
| Q2 | 问题 121 的回答 | 1.112 ms，Seq Scan `posts` 过滤 `parent_id` | 0.288 ms，Bitmap Index Scan `idx_posts_parent` | 全表过滤 → 位图索引 |
| Q3 | 帖子 2 的投票类型统计 | 0.756 ms，Seq Scan `votes` | 0.362 ms，Index Only Scan `idx_votes_post_type` | 11,069 行全扫 → 按 post_id |
| Q4 | 用户 1053 的投票时间线 | 0.807 ms，Seq Scan `votes` 过滤 `user_id` | 0.177 ms，Index Scan Backward `idx_votes_user_created` | 按 `(user_id, creation_date)` 定位 |

Q2–Q4 的改善更明显；Q1 的 `tags`（206 行）仍由规划器选择 Seq Scan，因为太小，但 `post_tag` 已用索引。所有查询及计划细节见 `docs/performance.md`。

## 8.3 索引设计原则

- 查询驱动：标签反查、回答列表、投票统计、用户投票时间线。
- 外键覆盖：`posts` 的 owner/editor/parent、`comments.post_id`、`post_history.user_id`、`post_links` 两端、`post_tag` 的 tag 方向、`tags` 的 excerpt/wiki、`votes` 的 post/user、`badges.user_id`。
- 不重复刘子城的 `030` 局部索引（D-009）；不建 GIN/全文；不为低选择性单列再加索引。
- 索引不是越多越好：当前 53 个索引（含 PK/UK/C 的局部索引/B 的 19 个），导入需维护全部索引；报告按“查询收益 vs 维护成本”说明取舍。

## 8.4 局限与结论

1. 当前站点只有 1.86k 帖子，执行时间在 0.1–1.1 ms，cache 与统计信息影响大；本页是**样本/小规模验证**，不能外推到 Stack Overflow 级数据。
2. 绝对值小，但 Q2–Q4 的访问路径变化是稳定的：Seq Scan → Index/Bitmap Index/Index Only Scan，buffer 从 253/85/85 降到 18/4/6。
3. 若需要更有说服力的性能结论，应补中等站点（如 `dba.stackexchange.com`）用同一 SQL 复测；这是待小组决定的事项。
4. 报告结论应写“在 bioacoustics 样本上验证了索引可被规划器使用”，而不是“数据库整体性能提升 X 倍”。
