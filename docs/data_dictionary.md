# 全库数据字典（汇总版）

- owner：A；任务：A4（汇总）；版本：v1.0（2026-12-31）
- 结构口径：**22 张基线**（A 内容域 10 + B 用户互动域 5 + C 派生/治理域 7）；审核/公告 5 张为可选扩展，文件存在时到 27 张
- A 域逐列明细：[`docs/data_dictionary_content.md`](data_dictionary_content.md)
- 数据版本与行数：`docs/data.md`、`docs/profiling/content.md`
- 状态：**A 的 10 表逐列完成**；C 的 7 表按 `030` 汇总（A 已复核）；B 的 5 表已有 **B2 剖析 + B3 `020`**（均已合入 `main`）；B4 真实导入在独立测试库通过，主库 `sedb`/最终验收仍待确认

## 1 表清单与字典状态

| 域 | 表 | 源 / 生成 | 粒度 | PK | 字典状态 | 主责 |
|---|---|---|---|---|---|---|
| A | `posts` | `Posts.xml` | 一帖一行 | `id` | 逐列完成（内容字典） | A |
| A | `comments` | `Comments.xml` | 一评论一行 | `id` | 逐列完成 | A |
| A | `post_history` | `PostHistory.xml` | 一修订事件一行 | `id` | 逐列完成 | A |
| A | `post_links` | `PostLinks.xml` | 一链接一行 | `id` | 逐列完成 | A |
| A | `tags` | `Tags.xml` | 一标签一行 | `id` | 逐列完成 | A |
| A | `post_tag` | `Posts.Tags` 拆分 | 一帖一标签一行 | `(post_id, tag_id)` | 逐列完成 | A |
| A | `post_types` | 实测枚举 + schema 种子 | 一类型一行 | `id` | 逐列完成 | A |
| A | `link_types` | 实测枚举 + schema 种子 | 一类型一行 | `id` | 逐列完成 | A |
| A | `history_types` | 实测枚举 + schema 种子 | 一类型一行 | `id` | 逐列完成 | A |
| A | `content_license` | 三表许可去重 + schema | 一许可码一行 | `code` | 逐列完成 | A |
| B | `users` | `Users.xml` | 一用户一行（含 -1 哨兵） | `id` | B2/B3 已合入 `main`（12 列；`account_id` UK） | B |
| B | `badges` | `Badges.xml` | 一徽章一行 | `id` | B3 已合入 `main` | B |
| B | `votes` | `Votes.xml` | 一票一行 | `id` | B3 已合入；B4 保留 242 孤儿并用 NOT VALID FK | B |
| B | `vote_types` | 实测枚举 + schema 种子 | 一类型一行 | `id` | B3 已合入；枚举覆盖见 C1 | B |
| B | `close_reason_types` | 字典种子/可选 | 一原因一行 | `id` | B3 已建；是否保留由 A/B 定 | B |
| C | `tag_stats` | `tags` + `post_tag` + `posts` 聚合 | 一标签一行 | `tag_id` | 已汇总（C 的 030） | C |
| C | `tag_cooccurrence` | `post_tag` 自连接 | 一无序标签对一行 | `(tag_a_id, tag_b_id)` | 已汇总 | C |
| C | `user_activity_summary` | `users` 为中心聚合 | 一用户一行（含零活跃） | `user_id` | 已汇总 | C |
| C | `analysis_job` | 过程运行记录 | 一任务一行 | `id` | 已汇总 | C |
| C | `analysis_result` | 任务结果 | 一任务一结果行 | `id` / `(job_id, row_no)` | 已汇总 | C |
| C | `import_batch` | ETL 血缘 | 一批次一行 | `id` | 已汇总 | C |
| C | `audit_log` | 安全审计 | 一事件一行 | `id` | 已汇总 | C |

> 可选 5 张（当前 dump 无文件，不建）：`post_notices`、`post_notice_types`、`review_tasks`、`review_task_types`、`review_task_results`；表名/字段/外键见 ER 第 4 行与总体方案 7.1。文件出现时再扩展，不能为了凑 27 建空表。

## 2 A 内容域摘要

A 的 10 张表共 59 个目标列；逐列的“源属性→目标列→类型→可空→转换→约束”见 [`docs/data_dictionary_content.md`](data_dictionary_content.md)。要点：

- `posts` 20 列：`id, post_type_id, accepted_answer_id, parent_id, creation_date, score, view_count, body, owner_user_id, owner_display_name, last_editor_user_id, last_editor_display_name, last_edit_date, last_activity_date, title, answer_count, comment_count, closed_date, community_owned_date, content_license`。
  - 不建 `tags` 列（拆 `post_tag`）；不建 `favorite_count`（本 dump 无 `FavoriteCount`）；不建 `deletion_date`（SEDE 的 PostsWithDeleted 列）。
- `comments` 8 列：`id, post_id, score, text, creation_date, user_display_name, user_id, content_license`。
- `post_history` 10 列：`id, post_id, post_history_type_id, revision_guid, creation_date, user_id, user_display_name, comment, text, content_license`。
- `post_links` 5 列；`tags` 5 列；`post_tag` 2 列；`post_types` / `link_types` / `history_types` 各 2 列；`content_license` 3 列。
- 关键约束：`tags.tag_name` 区分大小写 UK；`posts` 的类型/父子 CHECK、自引用可延迟 FK、许可 FK；`post_history` 不建 revision_guid UK；`content_license` 三处可空 FK。

## 3 B 用户互动域摘要（B2/B3 已合入 main）

目标基线 5 张：

| 表 | 粒度 | 计划 PK | 主要来源 | 已知接口/约束 |
|---|---|---|---|---|
| `users` | 一用户一行 | `id` | `Users.xml` | B2 确认 12 个实际列：`id, account_id, reputation, creation_date, display_name, last_access_date, website_url, location, about_me, views, up_votes, down_votes`；含 `Id=-1`；`account_id` 无重复可 UK；**无 `email_hash`/`profile_image_url`/`age`** |
| `badges` | 一徽章一行 | `id` | `Badges.xml` | `user_id → users.id`；`class` 1/2/3；`tag_based` 全 False；`(user_id,name,date)` 19 组重复，不建 UK（B2） |
| `votes` | 一票一行 | `id` | `Votes.xml` | `post_id → posts.id`（B4：保留 242 个历史孤儿，导入后建 `NOT VALID` FK）、`user_id → users.id`（仅 8 行有值）、`vote_type_id → vote_types.id`；`bounty_amount >= 0` |
| `vote_types` | 一类型一行 | `id` | 实测枚举 + schema | 实际 12 个 VoteTypeId（C1），种子覆盖 |
| `close_reason_types` | 一原因一行 | `id` | 可选字典 | 无独立引用列；是否保留待 A/B 确认 |

> A2 与 B2 均确认：真实 `Users.xml` 有上述 12 列，**没有 `EmailHash`、`ProfileImageUrl`、`Age`**；`Id=-1`/`AccountId=-1` 是 Community；`AccountId` 3,874 个不同值、无重复、无空值，可建 UK；`DisplayName` 52 个重复不能当唯一键。C 的 080 已按 B2 删除不存在的审计列并合入 `main`；B3 `020` 已按 12 个实际列落地；B6 `050` 已移除 `posts.favorite_count`（D-008/D-016/D-028）。

## 4 C 派生/治理域摘要（按 C 的 030）

来源：`c-b6`/当前分支的 `sql/030_derived_governance_schema.sql`（A 已复核，见 `docs/reviews.md`）。详细设计由 C 的 `docs/derived_design.md` 维护。

### 4.1 `tag_stats`（一标签一行，PK `tag_id`，FK `tags.id`，ON DELETE CASCADE）
列：`tag_id`, `question_count`, `answer_count`, `post_count`, `score_sum`, `avg_score`（GENERATED STORED，`score_sum/post_count` 两位小数）, `last_post_date`, `updated_at`。检查：计数 ≥0，`post_count >= question_count + answer_count`。

### 4.2 `tag_cooccurrence`（无序标签对一行，PK `(tag_a_id, tag_b_id)`，FK `tags.id` ×2）
列：`tag_a_id`, `tag_b_id`, `cooccurrence_count` (>0), `updated_at`；`CHECK (tag_a_id < tag_b_id)`；局部索引 `(tag_b_id, tag_a_id)`。

### 4.3 `user_activity_summary`（一用户一行，含零活跃用户，PK/FK `user_id → users.id`）
列：`user_id`, `question_count`, `answer_count`, `comment_count`, `vote_given_count`, `badge_count`, `last_post_date`, `updated_at`；计数 ≥0。

### 4.4 `analysis_job`（一任务一行，PK `id`）
列：`id`, `job_name`, `rq_code`, `params` jsonb, `status`, `requested_by`, `created_at`, `started_at`, `finished_at`, `error_message`；`rq_code ∈ {RQ1,RQ2,RQ3,ADHOC}`；`status ∈ {pending,running,succeeded,failed,cancelled}`；时间先后 CHECK；索引 `(rq_code, created_at DESC)`。

### 4.5 `analysis_result`（一任务多行结果，PK `id`，UK `(job_id, row_no)`，FK `analysis_job.id`）
列：`id`, `job_id`, `row_no` (≥1), `payload` jsonb, `created_at`。

### 4.6 `import_batch`（一批次一行，PK `id`）
列：`id`, `batch_name`, `site`, `dump_release`, `source_file`, `source_sha256`, `status`, `rows_read`, `rows_loaded`, `rows_rejected`, `started_at`, `finished_at`, `note`；状态 CHECK；SHA256 格式 CHECK；时间 CHECK；两个局部索引。

### 4.7 `audit_log`（一事件一行，PK `id`）
列：`id`, `occurred_at`, `actor`, `action`, `object_type`, `object_id`, `detail` jsonb；由 C 的 `trg_users_audit` 等写入；不记录敏感原值；索引 `(occurred_at DESC)`。

> C 的 080 在对象总账上新增了 `v_audit_public`（当前暂为 6 个视图）；C 的 030 与 A 的 010 联调结果见 `docs/reviews.md`；A 认为 030 与 A 的列名一致（`tags.id`、`users.id`），可在 A 010 + B users 后创建。

## 5 派生/字典一致性与命名

- 全库统一小写下划线命名；源 Id 原样保留；时间 `timestamptz` UTC；缺失→NULL；不用 0/空串替代 NULL。
- 类型/许可字典：`post_types`、`link_types`、`history_types`、`vote_types`、`close_reason_types`、`content_license` 均只存 Id/Code + name/url，不在业务表存名称。
- 派生层：`tag_stats`、`tag_cooccurrence`、`user_activity_summary` 是分析冗余，可全量重算；`analysis_job/result`、`import_batch`、`audit_log` 是血缘/审计，不参与统计重算。
- 用户敏感字段：`users` 的 `about_me`、`location`、`website_url`、`last_access_date` 等只由 `analyst_ro`/受控视图访问；`web_ro` 走 `v_users_public`。真实 Users 无 `email_hash`/`profile_image_url`/`age`；C 的 080 已按 B2 删除无效引用并合入 `main`（§3、D-008/D-016）。

## 6 待补齐项

1. B2/B3/B4/B5/B6/B7 与 C 的 030/080 均已合入 `main`；`vote_types`/`close_reason_types` 种子已落地；B6 `050` 的 favorite_count 冲突已关闭。
2. 真实数据最终导入空的主库 `sedb` / G4 最终验收口径（当前 B4 在独立测试库 `sedb_b4_test` 通过；C 在独立库 `sedb_c_real` 完成真实数据 B6 复跑）；**C 的 B6 真实数据重跑已在 PG14.25 完成，PG16 真实库的最终 B6 复跑与主库 G4 待确认**；
3. `close_reason_types` 去留最终确认；
4. 若换站点/官方 Archive.org 包，重跑 A2/B2/C1，更新本汇总、ER、010 和种子。
