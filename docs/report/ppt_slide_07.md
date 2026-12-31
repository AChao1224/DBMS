# PPT 第 7 页内容（草稿）——索引与查询优化：4 组 EXPLAIN 前后对比

- owner：B；任务：B5
- 用途：报告第 8 章（性能）配套；建议约 60 秒

## 页面标题

**19 个 B-tree：让标签反查、回答列表、投票统计走索引**

副标题：bioacoustics 样本；同一 SQL 在 `040_indexes.sql` 前后各跑一次 `EXPLAIN (ANALYZE, BUFFERS)`

## 页面要点（建议 4 行表格）

| 查询 | 基线（无 040 索引） | 加索引后 | 访问路径变化 |
|---|---:|---:|---|
| Q1 标签 `pam` 下最近 20 个问题 | 0.417 ms | 0.319 ms | `post_tag` Seq Scan → Index Only Scan |
| Q2 问题 121 的回答 | 1.112 ms | 0.288 ms | `posts` Seq Scan → Bitmap Index Scan |
| Q3 帖子 2 的投票类型统计 | 0.756 ms | 0.362 ms | `votes` Seq Scan → Index Only Scan |
| Q4 用户 1053 的投票时间线 | 0.807 ms | 0.177 ms | `votes` Seq Scan → Index Scan Backward |

底部硬证据：

> 设计原则：查询驱动 + 外键覆盖；不重复 C 的 `030` 局部索引，不建 GIN/全文；Q2–Q4 路径与 buffer 明显下降（253/85/85 → 18/4/6）。

## 建议口播（约 60 秒）

> “索引这部分我们没有盲目加索引，而是先选四类典型查询：标签反查、回答列表、帖子投票统计、用户投票时间线。先在不建 040 索引的库上采集 EXPLAIN，再执行 19 个 B-tree 索引并 ANALYZE，跑同一组 SQL。可以看到 Q2–Q4 从 Seq Scan 变成 Bitmap Index 或 Index Only Scan，执行时间从约 1 毫秒降到 0.2–0.4 毫秒；Q1 的 `post_tag` 也从全扫变成按 tag 索引。需要说明，这是 1.86k 帖子的样本，绝对值很小，不能外推到 Stack Overflow；但访问路径的变化是稳定的。若需要更强的性能结论，下一步是补一个中等站点复测。”

## 备注（讲稿备查）

- 详细计划、buffer、查询 SQL 在 `docs/performance.md`；本页只放摘要。
- Q1 的 `tags`（206 行）仍是 Seq Scan，因为表太小；不要说“所有表都走索引”。
- 53 个索引包含 PK/UK 自动索引、C 的 030 局部索引和 B 的 19 个；导入时需维护全部索引，当前数据量下耗时约 1.4–2.4 秒。
- 若被问“索引是否过多”：当前是课程样本 + FK 覆盖；生产应继续用 EXPLAIN 裁剪，不能把索引数量当成绩。
- 待小组决定：是否补中等站点；报告第 8 章已按“小规模样本验证”表述。
