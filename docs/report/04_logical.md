# 4 逻辑结构设计

- 撰写：张惜惟；版本：2026-12-29
- 配套：`sql/010_content_schema.sql`、`sql/015_content_user_fks.sql`；`docs/data_dictionary_content.md`、`docs/data_dictionary.md`、`docs/design_notes.md`
- 说明：当前表数口径为 22 张基线（张惜惟 10 + 殷启超 5 + 刘子城 7）；审核/公告 5 表为可选扩展。

## 4.1 关系模式总览

### 4.1.1 张惜惟负责的内容域（10 张）

```text
post_types(id, name)
link_types(id, name)
history_types(id, name)
content_license(code, name, url)

tags(id, tag_name, count, excerpt_post_id, wiki_post_id)
posts(id, post_type_id, accepted_answer_id, parent_id, creation_date, score,
      view_count, body, owner_user_id, owner_display_name,
      last_editor_user_id, last_editor_display_name, last_edit_date,
      last_activity_date, title, answer_count, comment_count,
      closed_date, community_owned_date, content_license)
comments(id, post_id, score, text, creation_date, user_display_name,
         user_id, content_license)
post_history(id, post_id, post_history_type_id, revision_guid, creation_date,
             user_id, user_display_name, comment, text, content_license)
post_links(id, post_id, related_post_id, link_type_id, creation_date)
post_tag(post_id, tag_id)
```

### 4.1.2 殷启超负责的用户互动域（基线 5 张，已合入 main）

`users`、`badges`、`votes`、`vote_types`、`close_reason_types`。用户互动域建表 `020` 已按实际字段合入：`users` 12 列、含 `Id=-1`、`account_id` 唯一；不建 `EmailHash`/`ProfileImageUrl`/`Age`；`votes.post_id` 的 242 个历史孤儿在导入后以 `NOT VALID` 外键处理（`025`），`votes.user_id` 仅 8 行有值。

### 4.1.3 刘子城负责的派生/治理域（7 张）

`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log`；按刘子城的 `sql/030_derived_governance_schema.sql`。列/约束摘要见 `docs/data_dictionary.md` §4。

### 4.1.4 可选审核/公告（5 张，不建）

`post_notices`、`post_notice_types`、`review_tasks`、`review_task_types`、`review_task_results`；文件存在时扩展至 27，详见 ER 与总体方案 7.1。

## 4.2 键与完整性设计

### 4.2.1 主键

- 源 Id 原样保留，不生成代理键：`posts.id`、`comments.id`、`post_history.id`、`post_links.id`、`tags.id` 等；便于与源 XML 对账。
- 复合主键：`post_tag(post_id, tag_id)`（M:N 防重复）；刘子城的 `tag_cooccurrence(tag_a_id, tag_b_id)`（无序对）；`analysis_result` 用 `id` + UK `(job_id, row_no)`。
- 查找表用自然 Id/Code（`post_types.id`、`content_license.code`）；派生关联键 `tag_stats.tag_id`、`user_activity_summary.user_id`。
- 殷启超/刘子城的代理键（`analysis_job.id`、`import_batch.id`、`audit_log.id` 等）由刘子城的 030 定义，张惜惟复核接口。

### 4.2.2 外键与动作

- 内容域内：`posts.post_type_id → post_types`，`posts.parent_id`/`accepted_answer_id → posts`（可延迟），`posts.content_license → content_license`；`comments.post_id`，`post_history.post_id`/`post_history_type_id`，`post_links.post_id`/`related_post_id`/`link_type_id`，`tags.excerpt_post_id`/`wiki_post_id`，`post_tag` 两端。
- 跨域：`posts.owner_user_id`、`posts.last_editor_user_id`、`comments.user_id`、`post_history.user_id → users`，在 `015` 中补齐（020 后执行）。
- 删除动作：源归档不做级联，统一 `NO ACTION`；刘子城的派生表按刘子城的设计可 `ON DELETE CASCADE`，仅影响派生层。
- 自引用：`posts.parent_id`/`accepted_answer_id` 使用 `DEFERRABLE INITIALLY DEFERRED`，支持回答先于问题出现时在同一事务内提交。

### 4.2.3 唯一、检查与跨行规则

| 对象 | 约束 | 理由/证据 |
|---|---|---|
| `tags.tag_name` | `UNIQUE`，区分大小写；`<> ''` 且 `= btrim()` | 标签精确匹配；本数据 206 个名称，0 组仅大小写不同；不做 lower() 合并 |
| `posts.post_type_id` | FK、NOT NULL | 类型合法；实际 1/2/4/5/6 |
| `posts.parent_id` | CHECK：type=1 时 NULL；type=2 时 NOT NULL | BR-01；实际 1,228 个回答全部有 parent |
| `posts.accepted_answer_id` | CHECK：非空时 type=1 | 实际 227 个采纳均为问题；同题/回答类型由殷启超的触发器校验 |
| `post_tag` | 复合 PK | 防止同帖同标签重复 |
| `tags.count` | `>= 0` | 源计数 |
| `post_history.post_history_type_id` | FK | 实际 18 个值；种子覆盖 |
| `post_links.link_type_id` | FK | 实际 1/3 |
| `content_license` | 三张内容表可空 FK | 三处引用；PostHistory 缺 192 行 |
| `posts` 自引用 | 延迟 FK | 导入顺序不依赖文件顺序 |
| `RevisionGUID` | 不建 UK | 803 个 GUID 重复，源语义为分组 |
| `accepted_answer_id` 同题 | 触发器（殷启超的 `trg_accept_answer_check`） | 普通 FK 只能保证存在，不能保证同 parent 且为回答 |
| `trg_tag_stats_inc`（殷启超） | `post_tag` 增删后按 tag 重算 | 避免 avg_score/last_post_date 的增量困难；批量导入后统一刷新 |
| 版本/权限 | `status`/`rq_code`/SHA256 等 CHECK（刘子城的 030） | ETL/分析/审计一致性 |

### 4.2.4 空值、哨兵与快照

- 源属性缺失 → NULL；不使用 0/空串替代。`Body` 18 个空串、`PostHistory.Text` 36 个空串保留为空串。
- `Users.Id=-1` 是哨兵；`-1` 引用不是孤儿。殷启超的导入必须保留该行；张惜惟的 015 用它满足 FK。
- `owner_display_name`、`user_display_name` 是事件快照；不随 users 更新。
- 内容域 12 组引用孤儿 0（含 -1）；内容域剖析已验证。

### 4.2.5 实际字段取舍

- `Posts.FavoriteCount`、`Posts.DeletionDate`、`Tags.IsModeratorOnly`、`Tags.IsRequired` 不在本 dump，010 不建列。官方文档不能覆盖实际 XML。
- `Comments.UserDisplayName` 实际存在，必须保留；刘子城的联调夹具省略它，正式结构以 010 为准。
- 以上均按“以实际 XML 为准”的原则记录；刘子城的 `c_base_stub` 只是占位，不得当作正式模式。刘子城的视图、过程与触发器 `050` 已从 `v_question_detail` 移除 `posts.favorite_count` 并合入 `main`。

## 4.3 规范化论证（1NF / 2NF / 3NF / BCNF）

### 4.3.1 1NF

- `Posts.Tags` 是多值属性；拆成 `post_tag(post_id, tag_id)` 后每个属性都是原子值；最终不再保留 `posts.tags` 字符串。这是 1NF 的直接落点。
- `post_types`/`link_types`/`history_types` 独立成表，不把类型名写成逗号串；`content_license` 独立成表。
- `post_history.text` / `comment` 是单值文本；其语义随 `post_history_type_id` 变化（多态载荷），但不存在“同一行多个标签”的重复组。源 JSON/HTML 作为整体 text 保存，不切断，避免破坏历史内容。
- `post_tag` 的复合 PK 保证同一帖-标签只出现一次；`tag_cooccurrence` 的 PK 保证同一无序对只出现一次。

**结论**：张惜惟的 10 张基表满足 1NF；`posts` 不保留标签串。

### 4.3.2 2NF

- 单列 PK 的表：`posts(id)`、`comments(id)`、`post_history(id)`、`post_links(id)`、`tags(id)`、`post_types(id)`、`link_types(id)`、`history_types(id)`、`content_license(code)`；非主属性完全依赖整个主键，不存在部分依赖。
- 复合 PK 的表：`post_tag(post_id, tag_id)` 无额外非主属性；`tag_cooccurrence(tag_a_id, tag_b_id)` 的 `cooccurrence_count` 依赖整对标签，不单独依赖某个 tag；`analysis_result(job_id, row_no)` 的 `payload` 依赖任务+序号整体；`tag_stats`/`user_activity_summary` 为单列 PK。
- `content_license` 的描述属性依赖 code；`tags` 的描述/计数依赖 id。

**结论**：满足 2NF；没有非主属性只依赖复合主键一部分的异常。

### 4.3.3 3NF

- `posts` 只存 `post_type_id`，类型名在 `post_types`；只存 `content_license` code，许可名/URL 在 `content_license`；`post_history`/`post_links` 同样只存类型 Id。避免 `post_id → type_id → type_name` 的传递依赖。
- `comments` 不存帖子标题/得分；`post_links` 不存两端标题；`post_history` 不把当前 `users.display_name` 复制进来（保存的 `user_display_name` 是事件快照，不是当前 users 的传递依赖）。
- `tags` 不存计数描述以外的类型/许可；`tags.count` 是源缓存值，不是通过其他列推导的名称。
- 结果：类型名称、许可名称、帖子事实之间没有传递依赖；各表中的非主属性由主键（或复合键）直接决定。

**结论**：张惜惟的基表满足 3NF；类型/许可通过外键消除传递依赖。

### 4.3.4 BCNF

逐表检查候选键与决定因素：

- `post_types`/`link_types`/`history_types(id)`：`id` 是主键；`name` 唯一时也可作候选键；`id ↔ name` 都是超级键；没有非超级键决定。
- `content_license(code)`：`code` 是主键；`name`/`url` 只作描述、不决定其他属性；没有非超级键决定。
- `tags(id)`：`id` 主键，`tag_name` 是候选键（UK）；二者都是超级键；其他属性不决定键。
- `posts(id)`/`comments(id)`/`post_history(id)`/`post_links(id)`：`id` 是唯一候选键；`post_history.revision_guid` 不唯一，不是候选键，也不决定其他非主属性（仅分组用）。
- `post_tag(post_id, tag_id)`：只有组合候选键，无其他非平凡函数依赖。
- `tag_stats(tag_id)`、`user_activity_summary(user_id)`：唯一候选键；`tag_cooccurrence(tag_a_id, tag_b_id)` 为组合键，`cooccurrence_count` 依赖整对。
- `analysis_job(id)`、`analysis_result(id)` + UK `(job_id,row_no)`、`import_batch(id)`、`audit_log(id)`：代理/自然键为候选键；`analysis_result` 的 `(job_id,row_no)` 也是候选键。刘子城的 030 由张惜惟复核。
- **受控冗余**：`tag_stats.avg_score` 是生成列，由 `score_sum/post_count` 计算；不承担业务事实定义，殷启超的过程不能写入，刘子城可重建。严格地说它是派生物化，张惜惟在 BCNF 结论中把它排除并从受控冗余表单列。`posts` 的源计数器、`tags.count` 是源站点快照/缓存，不是张惜惟关系模式的派生依赖。

**结论**：张惜惟的 10 张基表在逻辑模式上满足 1NF–3NF；无受控冗余/快照列的核心关系满足 BCNF。刘子城的派生表是有意的分析冗余，可重算，单独维护。

## 4.4 受控冗余与设计取舍

| 冗余 | 性质 | 保留理由 | 一致性 |
|---|---|---|---|
| 三张内容表的 `*_display_name` | 事件快照 | 记录当时显示名；被删用户仍有线索 | 导入时原样写入；不由 users 更新 |
| `posts.answer_count`、`comment_count`、`view_count`、`score`；`tags.count` | 源缓存/快照 | 保留源站点视图；与重算对照 | 派生统计不用它们；内容域剖析已量化 Tags.Count 一致，其他由殷启超/刘子城在导入后对照 |
| `tag_stats`、`tag_cooccurrence`、`user_activity_summary` | 派生分析表 | RQ1/RQ3 性能与可复现 | 过程/触发器维护；可全量重算；刘子城的 030 |
| `tag_stats.avg_score` | 生成列 | 统一四舍五入口径 | 生成列，殷启超不写入 |

## 4.5 索引建议（张惜惟提出，最终由殷启超的 040 决定）

| 表 | 建议索引 | 支撑 |
|---|---|---|
| `posts` | `(post_type_id, creation_date)`；可选部分索引 `(creation_date) WHERE post_type_id = 1` | RQ1 年度趋势/问题时间线 |
| `posts` | `(parent_id)` | RQ2 回答列表、同题校验 |
| `posts` | `(owner_user_id)` | RQ3/用户发帖 |
| `posts` | `(accepted_answer_id)` | 采纳反查（可选） |
| `posts` | `(last_activity_date)` | 活动排序（实测后定） |
| `comments` | `(post_id)`、`(user_id)` | RQ2/RQ3 |
| `post_history` | `(post_id, creation_date)`、`(user_id)` | RQ3、修订时间线 |
| `post_links` | `(post_id)`、`(related_post_id)` | 双角色 FK |
| `post_tag` | `(tag_id, post_id)` | RQ1 标签反查 |
| `tags` | `UNIQUE(tag_name)` | 精确标签匹配（010 已建，殷启超不重复） |

原则：先跑通小站点，再按查询实测建/删；每组用 EXPLAIN (ANALYZE, BUFFERS) 对比；`posts` 的 GIN/全文为 P2；删除无收益索引。张惜惟只给建议，殷启超的 040/性能报告负责最终选择。

## 4.6 与殷启超/刘子城的接口与当前验证

- 010 空库执行成功（张惜惟的 PG16 测试）；10 张表、种子 15/2/35/3；`\d+` 与约束清单已留档（`docs/test-results/a-content-schema-pg16.txt`）。
- 015 在 users 缺失时显式报错，在 users 存在后建立 4 个内容→users 外键；`run_all.sql` 需采用 `005→010→020→015→030`（015 补内容域到 users 的跨域外键）。
- 约束测试 12 个负例全部被拒（`docs/test-results/a-content-constraint-tests-pg16.txt`）；自引用可延迟、问题/回答 CHECK、标签 UK、许可 FK、post_tag PK、users FK 均按预期。
- 刘子城的 030 在张惜惟的 010 + users 占位后创建成功（`docs/test-results/a-c030-compat-pg16.txt`）；刘子城的 080 已按真实 Users 字段删除不存在的 `email_hash`/`profile_image_url` 引用并合入 `main`。
- 刘子城的视图、过程与触发器 `050` 已在 `main` 中移除 `q.favorite_count`；仅删该列后 4 个视图曾创建成功（`docs/test-results/a-b6-050-interface-check.md`），该问题已关闭。
- 用户互动域建表 `020`、005 暂存层与 ETL 导入、索引与性能 `040`、从零重建 `run_all`/重建、报告与 PPT 制作、视图、过程与触发器 `050/060/070`（刘子城接管）均已合入 `main`；真实数据在殷启超的 PG16.10 测试库与刘子城的 PG14.25 独立库完成导入/安全/RQ/前端验证；刘子城还在真实数据上重跑了 `tests/b6_objects_tests.sql`（5 节 PASS，孤儿注入因真实 FK 被拒而 SKIP，函数已报告存量 242 条；`c-real-data-validation.md`）。主库 `sedb` 的最终导入/验收待确认。

## 4.7 未决问题（不伪造完成）

1. 是否把真实数据最终导入空的主库 `sedb` / 确认 G4 的最终验收入口；ETL 导入目前已在独立测试库 `sedb_b4_test` 与 `sedb_rebuild_test` 验证，刘子城在 PG14.25 独立库 `sedb_c_real` 完成真实数据复跑。
2. `close_reason_types` 去留；若删除，22 口径变 21，需同步 README/报告/验收。
3. RQ1/RQ2 的分工是否移交给张惜惟/殷启超；张惜惟未擅自搬动刘子城的 SQL。
4. 是否使用 Archive.org 官方原包；当前为社区镜像。
5. ~~刘子城的 `tests/b6_objects_tests.sql` 固定期望仍以合成夹具为主，真实数据上的视图、过程与触发器复跑待补~~：**已在真实数据（PG14.25 独立库）完成**；PG16 真实库上的视图、过程与触发器复跑与主库 G4 待确认。
6. 张惜惟的本地 PG16 验证是张惜惟负责的域内 010/015、刘子城的 030 与视图、过程与触发器 050 的接口检查；最终 G4 以主库复跑为准。
