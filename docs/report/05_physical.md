# 第 5 章  物理结构设计（草稿）

- 负责人：殷启超
- 对应任务：B3/B4/B5
- 依据：张惜惟的 `010`/`015`、殷启超的 `020`、刘子城的 `030`/`050`/`060`/`070`/`080`
- 环境：PostgreSQL 16.10（Windows），UTF8，时区 Asia/Shanghai

## 5.1 物理环境与部署

- DBMS：PostgreSQL 16.10（便携版）；数据目录 `D:/pgdata/sedb`，端口 5432。
- 开发库：`sedb_b4_test`；从零重建库：`sedb_rebuild_test`。
- 原始数据：`bioacoustics.stackexchange.com`（2026-03-31 社区镜像，8 个核心 XML）。
- 当前数据库大小约 **30 MB**；`public` 下 32 张表（22 张业务表 + 10 张暂存/异常表）、6 个视图、53 个索引（含 PK/UK 自动索引）。
- 原始 XML 与数据库均不在 Git；ETL 通过 `COPY` 写入暂存表，再按依赖顺序转换。

## 5.2 数据类型与存储

| 对象 | 物理选择 | 理由 |
|---|---|---|
| 源 ID | `bigint` | Stack Exchange ID 可能超过 int；保留 `-1` 哨兵 |
| 时间 | `timestamptz` | 源时间戳为 UTC；数据库统一时区显示 |
| 正文/标题/简介 | `text` / `varchar` | 长文本由 PostgreSQL TOAST 处理 |
| 枚举 ID | `smallint` | PostTypeId、VoteTypeId、Class 等取值小 |
| 布尔 | `boolean` | `Badges.TagBased` 从 `True/False` 转换 |
| 暂存层 | 全部 `text` | 先原样保存，类型/约束错误可由转换 SQL 定位 |
| 派生统计 | `bigint`/`numeric`/`timestamptz` | `tag_stats.avg_score` 为生成列（D-013） |

## 5.3 约束与完整性

- **主键**：所有业务表有主键；`users`、`badges`、`votes` 等使用源 `Id`，`post_tag` 使用复合主键 `(post_id, tag_id)`。
- **外键**：
  - 内容域内部：`posts.parent_id`、`posts.accepted_answer_id`（可延迟、初始延迟）；`comments/post_history/post_links/votes` → `posts`；`post_tag` → `posts`/`tags`。
  - 内容 → users：由张惜惟的 `015` 在 `020` 之后补 4 个外键；`users.Id=-1` 的 Community 哨兵是合法目标（D-024）。
  - 用户域：`badges.user_id`、`votes.user_id`、`votes.vote_type_id` 正常外键；`votes.user_id` 可空（真实仅 8 行有值，D-017）。
  - `votes.post_id`：真实数据 242 个历史孤儿；殷启超选择**保留全部行 + NOT VALID 外键**（`025`/ETL，D-018）。新写入仍受检查，历史孤儿由 `fn_orphan_report` 报告。
- **唯一约束**：`users.account_id` 唯一（3,874 个值、无重复、无空值）；`tags.tag_name` 唯一；`post_tag` 复合主键；`badges(user_id,name,date)` **不建**唯一约束（B2：19 组重复）。
- **检查约束**：`Badges.Class ∈ {1,2,3}`、`Votes.BountyAmount >= 0`、`posts` 的类型/父子/采纳关系等。
- **跨行规则**：刘子城的 `trg_accept_answer_check` 保证 `accepted_answer_id` 指向同题回答；227 个真实采纳均通过（A2）。
- **历史快照**：`posts.owner_display_name`、`comments.user_display_name`、`post_history.user_display_name` 按源保留，不随用户改名更新。

## 5.4 索引设计

`040_indexes.sql` 创建 19 个 B-tree 索引，按查询/外键覆盖分布：

- `posts`：`(post_type_id, creation_date)`、`parent_id`、`owner_user_id`、`last_editor_user_id`、`last_activity_date`、`accepted_answer_id`
- `comments`：`post_id`、`user_id`
- `post_history`：`(post_id, creation_date)`、`user_id`
- `post_links`：`post_id`、`related_post_id`、`link_type_id`
- `post_tag`：`(tag_id, post_id)`
- `tags`：`excerpt_post_id`、`wiki_post_id`
- `votes`：`(post_id, vote_type_id)`、`(user_id, creation_date)`
- `badges`：`user_id`

不建 GIN/全文、低选择性单列索引，也不重复刘子城的 `030` 局部索引（D-009）。索引收益与限制见第 8 章及 `docs/performance.md`。

## 5.5 暂存层与 ETL 物理设计

- `stg_*`（8 个核心文件 + `stg_post_tag`）全部为 text 列，`COPY` 流式装载；`stg_error` 记录质量问题。
- ETL 默认全量重载：`TRUNCATE users CASCADE` 清空核心/派生统计，重跑不翻倍；`import_batch`/`audit_log` 保留历史。
- `posts.accepted_answer_id` 先置 NULL，全部 posts 到位后批量更新，满足刘子城的采纳校验触发器。
- `post_tag` 由 `stg_posts.tags` 解析，兼容 `<t1><t2>` 与 `t1|t2` 两种格式（D-014）。
- 导入末尾补 `fk_votes_post`（NOT VALID），再调用刘子城的三个 `sp_refresh_*`。
- 详细流程、字段口径与复现命令见 `docs/etl.md`。

## 5.6 容量与可复现性

- 真实数据：8 个核心文件共 28,294 行；`post_tag` 1,596 行；数据库约 30 MB。
- 暂存表约占数据库一半空间（`stg_post_history`、`stg_posts` 等）；报告统计的是核心表行数，不把暂存表计入 22 张业务表。
- 重建：`sql/run_all.sql` 一键建库，`etl/import_dump.py` 导入；记录见 `docs/rebuild_log.md`。
- 当前数据量小，索引/性能结论只作样本验证；换中等站点需重跑 `docs/performance.md` 与 `docs/etl.md` 中的检查。

## 5.7 未决事项

- `votes.post_id` 的 NOT VALID 外键是否最终保留，或其他成员倾向隔离 242 行（D-018）。
- `close_reason_types` 无独立来源，当前按官方 schema 种子保留；是否保留由张惜惟/刘子城决定（D-001/D-019）。
- 是否补中等站点做性能实验；当前仅 bioacoustics 1.86k 帖子。
- 报告第 5 章与张惜惟的第 4 章、刘子城的第 6 章在字段/对象口径上需统一引用；最终以 `docs/decisions.md` 为准。
