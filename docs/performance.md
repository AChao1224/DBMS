# 索引与性能对比（B5）

- owner：B
- 日期：2026-12-31
- 环境：Windows + PostgreSQL 16.10，`sedb_b4_test`
- 数据：bioacoustics 2026-03-31 社区镜像（Posts 1,859 / Votes 11,069 / Post_tag 1,596）
- 方法：先不建 `040` 索引，`ANALYZE` 后用 `EXPLAIN (ANALYZE, BUFFERS)` 采集基线；再执行 `040_indexes.sql` 并 `ANALYZE`，跑同一组查询。所有时间为本机单次执行时间，绝对值很小，重点看访问路径与 buffer 变化。

## 1  查询与结果

| 编号 | 查询（简化） | 基线（无 040 索引） | 加索引后 | 主要变化 |
|---|---|---|---|---|
| Q1 | 标签 `pam` 下最近 20 个问题 | 0.417 ms；Seq Scan `post_tag` + Hash Join | 0.319 ms；Index Only Scan `idx_post_tag_tag_post` + Nested Loop | `post_tag` 由 1,596 行全扫变为按 tag 反查 |
| Q2 | 问题 121 的回答列表 | 1.112 ms；Seq Scan `posts`，过滤 `parent_id` | 0.288 ms；Bitmap Index Scan `idx_posts_parent` | 访问路径由全表过滤变为位图索引 |
| Q3 | 帖子 2 的投票按类型统计 | 0.756 ms；Seq Scan `votes` | 0.362 ms；Index Only Scan `idx_votes_post_type` | `votes` 由 11,069 行全扫变为按 post_id |
| Q4 | 用户 1053 的投票时间线 | 0.807 ms；Seq Scan `votes`，过滤 `user_id` | 0.177 ms；Index Scan Backward `idx_votes_user_created` | 用户投票按 `(user_id, creation_date)` 定位 |

**基线/加索引后的 Execution Time**：Q1 0.417 → 0.319 ms；Q2 1.112 → 0.288 ms；Q3 0.756 → 0.362 ms；Q4 0.807 → 0.177 ms。Q2–Q4 的改善更明显；Q1 仍对 206 行的 `tags` 做 Seq Scan，因为表很小，规划器认为不值得用 `tags_tag_name_key` 做索引查找。

## 2  查询 SQL

```sql
-- Q1 标签问题时间线
SELECT p.id, p.title, p.score
FROM posts p
JOIN post_tag pt ON pt.post_id = p.id
JOIN tags t ON t.id = pt.tag_id
WHERE t.tag_name = 'pam' AND p.post_type_id = 1
ORDER BY p.creation_date DESC
LIMIT 20;

-- Q2 问题的回答
SELECT id, score, creation_date
FROM posts
WHERE parent_id = 121
ORDER BY score DESC;

-- Q3 帖子的投票统计
SELECT vote_type_id, count(*)
FROM votes
WHERE post_id = 2
GROUP BY vote_type_id
ORDER BY vote_type_id;

-- Q4 用户投票时间线
SELECT id, post_id, vote_type_id, creation_date
FROM votes
WHERE user_id = 1053
ORDER BY creation_date DESC;
```

## 3  索引清单

`sql/040_indexes.sql` 共创建 19 个 B-tree 索引，按查询/外键覆盖分布：

- `posts`：`(post_type_id, creation_date)`、`parent_id`、`owner_user_id`、`last_editor_user_id`、`last_activity_date`、`accepted_answer_id`
- `comments`：`post_id`、`user_id`
- `post_history`：`(post_id, creation_date)`、`user_id`
- `post_links`：`post_id`、`related_post_id`、`link_type_id`
- `post_tag`：`(tag_id, post_id)`
- `tags`：`excerpt_post_id`、`wiki_post_id`
- `votes`：`(post_id, vote_type_id)`、`(user_id, creation_date)`
- `badges`：`user_id`

未建：

- 与 C 的 `030` 重复的局部索引（D-009）；
- GIN/全文索引：当前数据量小、无对应查询需求，且会显著增加导入/存储成本；
- 低选择性的单列索引（如 `votes.vote_type_id`、`posts.post_type_id` 单列）：由组合索引首列覆盖或查询不需要。

## 4  结论与限制

1. 索引对 Q2–Q4 的访问路径和耗时改善明显；Q1 也消除了 `post_tag` 全扫，但 `tags` 仍因表小选择 Seq Scan。
2. 当前站点只有 1.86k 帖子，执行时间都在毫秒级；绝对耗时和 buffer 数受缓存、统计信息影响很大。报告应把本页写成**样本/小规模验证**，不能外推 Stack Overflow 级收益。
3. 若课程/教师希望更有说服力的性能结论，建议补一个中等站点（如 `dba.stackexchange.com`）并以同一组 SQL 复测；或在本页明确“以 bioacoustics 样本为例”。
4. 索引以 FK 覆盖和 B2/C3 的查询模式为依据；后续若查询模式变化，应按 `EXPLAIN` 继续裁剪，而不是继续加索引。
