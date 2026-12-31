# 概念、逻辑设计说明与规范化论证（A5 + A7）

- owner：A；任务：A5 / A7；版本：v1.0（2026-12-31）
- 配套：ER 图见 `docs/er_model.drawio` / `docs/er_model.png`；字段级映射见 `docs/data_dictionary_content.md`；DDL 见 `sql/010_content_schema.sql` 与 `sql/015_content_user_fks.sql`
- 口径：实际 dump 决定 **22 张基线表**；审核/公告 5 张表作为可选扩展（文件存在时到 27 张），不建空表
- 状态：设计已按真实数据源完成；A/B/C 正式脚本已合入并在真实数据上验证（C 的 PG14.25 独立库、B 的 PG16.10 测试库）；剩余为小组对 D-006/D-015 等的确认

## 1 设计方法与范围

遵循“源结构识别 → 实体/联系 → 关系模式 → 键/约束 → 规范化 → 物理实现”的顺序（不先写 DDL 再补 ER）。A 负责内容域 10 张表，并与 B/C 的 5 + 7 张基线表组成全库 22 张：

| 领域 | 表 | 主责 | 当前状态 |
|---|---|---|---|
| 内容域（10） | `posts`、`comments`、`post_history`、`post_links`、`tags`、`post_tag`、`post_types`、`link_types`、`history_types`、`content_license` | A | 本文 + 010 |
| 用户互动域基线（5） | `users`、`badges`、`votes`、`vote_types`、`close_reason_types` | B | 020 已合入；真实数据导入与约束检查通过 |
| 派生/治理域（7） | `tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log` | C | 已实现；派生刷新与真实数据验证通过 |
| 可选审核/公告（5） | `post_notices`、`post_notice_types`、`review_tasks`、`review_task_types`、`review_task_results` | B | 当前 dump 无文件，不建；ER 第 2 页保留扩展 |

> 数量口径说明：评审建议的 22 张基线是“8 个核心 XML 表 + `post_tag` + `content_license` + 5 张种子查找表 + 7 张派生/治理表”。`post_types`、`link_types`、`history_types`、`vote_types`、`close_reason_types` 均无独立 XML，但由核心文件枚举 + 官方 schema 种子化，仍计为表。

## 2 实体簇与核心联系

### 2.1 实体簇

1. **内容核心**：`posts`（问题/回答/其他帖子）、`comments`、`post_history`、`post_links`；
2. **标签**：`tags`、由 `Posts.Tags` 拆分出的 `post_tag`；
3. **用户**：`users`、`badges`、`votes`；
4. **类型/许可**：`post_types`、`link_types`、`history_types`、`vote_types`、`close_reason_types`、`content_license`；
5. **审核/公告（可选）**：`post_notices`、`post_notice_types`、`review_tasks`、`review_task_types`、`review_task_results`；
6. **派生/治理**：`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log`。

### 2.2 核心联系与基数

| 联系 | 基数 | 实现 | 说明 |
|---|---|---|---|
| 用户拥有帖子 | 1:N | `posts.owner_user_id → users.id` | 可空（源缺属性）；本数据含 `-1` 哨兵 |
| 用户最后编辑帖子 | 1:N | `posts.last_editor_user_id → users.id` | 与 owner 是两种角色，不能合并 |
| 问题—回答 | 1:N | `posts.parent_id → posts.id` | 自引用；问题为空、回答必有；可延迟 |
| 问题—采纳回答 | 0..1 : 1 | `posts.accepted_answer_id → posts.id` | 普通 FK 只保证存在，同题/回答类型由触发器校验 |
| 帖子—评论 | 1:N | `comments.post_id → posts.id` | 评论作者可空 |
| 帖子—标签 | M:N | `post_tag(post_id, tag_id)` | 复合主键；多值属性规范化 |
| 帖子—修订 | 1:N | `post_history.post_id → posts.id` | 修订者 `user_id` 可空，有显示名快照 |
| 帖子—链接 | 1:N × 2 | `post_links.post_id`、`related_post_id → posts.id` | 双角色都指向 `posts`，要标明方向 |
| 标签—摘要/Wiki 帖 | 0..1 : 0..1 | `tags.excerpt_post_id`、`wiki_post_id → posts.id` | 可空；Archive 数据不做级联 |
| 帖子—许可 | N:1 | 三张内容表的 `content_license → content_license.code` | 许可码去重，三处都可空（PostHistory 实测有缺失） |
| 分析任务—结果 | 1:N | `analysis_result.job_id → analysis_job.id` | 复合唯一 `(job_id, row_no)` |
| 审核任务—结果 | 1:N | `review_task_results.review_task_id → review_tasks.id` | 可选扩展，当前不建 |

### 2.3 双角色外键与自引用

- `posts.owner_user_id`（作者）与 `posts.last_editor_user_id`（最后编辑者）都指向 `users`，是两种业务角色；ER 中分别标注 `owner` / `editor`，不因指向同表而合并。
- `post_links.post_id`（源帖）与 `related_post_id`（目标/相关帖）都指向 `posts`；方向不能丢。
- `posts.parent_id` 是自引用；`posts.accepted_answer_id` 也指向 `posts`，但语义不同。二者都用 `DEFERRABLE INITIALLY DEFERRED`，允许回答先于问题出现时在同一事务内提交。
- 自引用外键的删除动作采用默认 `NO ACTION`，因为源数据是归档数据；A 的 `post_tag` 等领域内引用也不做删除级联，清理需按依赖顺序显式执行。C 的派生表可随 `tags` 级联重建（见 C 的 030），那是派生层策略，不改变源归档语义。

## 3 关键概念取舍

### 3.1 为什么 Posts 不拆成 Questions / Answers 两张表

1. **源结构就是单表**：`PostTypeId` 是判别列；拆分会让“源 Id 原样保留、同表自引用”变复杂，且跨表 `parent_id` 不能直接作为自引用表达。
2. **查询简单**：问题与回答的列表、排序、采纳关系都可在同一表内完成；RQ2 的“同题回答”用 `parent_id` 自连接。
3. **保留非问答类型**：实际有类型 4/5/6（tag wiki excerpt、tag wiki、moderator nomination），拆成两张表也要为其他类型准备第三张表，反而割裂。
4. **代价可控**：空列（如回答无 `title/tags`）由可空性承担；语义约束（问题 parent 为空、回答 parent 非空）用 CHECK + 触发器；这比拆表更贴近源模式，也把复杂性放在约束层，符合课程对“实体关联与规范化”的考查。
5. **未把 `OwnerDisplayName` 当冗余**：见 3.2。

### 3.2 为什么保留 OwnerDisplayName / UserDisplayName

这些字段是**历史快照**，记录“事件发生当时显示名”，不能由 `users.display_name` 当前值推导。例如用户改过名或被删除，旧帖仍需显示旧名；被删用户的 `user_id` 为空时，快照更可能是唯一线索。它们不是函数依赖于 `users.id` 的副本，而是**事件事实**的一部分，因此保留。

本数据：Posts 有 `OwnerDisplayName` 45 行、缺 `OwnerUserId` 45 行；Comments 有 `UserDisplayName` 65 行、缺 `UserId` 65 行；PostHistory 有 `UserDisplayName` 83 行、缺 `UserId` 248 行。不能把显示名反推为 user id，也不能用 users 当前值覆盖。

### 3.3 被删用户、NULL 与 `-1` 哨兵

- 源 XML 缺 `OwnerUserId`/`UserId` 时按 **NULL** 存；不写 0、空串或伪造 id。
- 保留 `OwnerDisplayName` / `UserDisplayName` 快照。
- 本数据 `Users.xml` 存在 `Id=-1` 的哨兵用户；内容表上的 `-1` 是有效引用，不是孤儿。A2 的 12 组引用全部 0 孤儿。**不能为了“跑通”把 -1 一律改为 NULL。**
- 若换站点出现真正的孤儿，按评审 §5：量化 → 隔离/保留 → 决策（NULL/弱引用/哨兵）→ 记录；不静默删行或删外键。

### 3.4 标签：规范化、大小写与双格式

- `Posts.Tags` 是单列多值；拆分后 `post_tag(post_id, tag_id)` 满足 1NF，并支持标签反查与共现（RQ1）。最终模式不保留 `posts.tags` 字符串。
- 实际 2026-03-31 社区镜像全部是 `<tag1><tag2>`（583/583），旧版为 `tag1|tag2`；D-014 要求 B 的 ETL 同时兼容。拆分时去首尾空白、忽略空标签；`Tags.xml` 与 Posts 拆分的标签名、频次双向核对为 206/206、0 孤儿、0 Count 不一致。
- `tags.tag_name` 用**区分大小写**的 `UNIQUE`。本数据没有仅大小写不同的标签，但也不能擅自 `lower()` 归一化：这会把源数据中两个不同的标签误合并；若出现这种情况应保留并在质量报告单列。
- 为什么不合并 `R` / `r`：标签是站点社区约定的标识符，大小写、连字符、版本号等可能承载语义；数据库层只保证“精确名称唯一”，不做语义猜测。需要合并时应另建同义词/归并映射并保留原始标签，而不是在唯一约束前改值。

### 3.5 历史快照与不建唯一约束的 RevisionGUID

- `post_history.revision_guid` 在源 schema 中用于把“同一次操作的多个事件”分组，多个历史事件共享同一 GUID；本数据 4,688 行 / 3,291 个 GUID，803 个 GUID 重复。因此**不建 `UNIQUE(revision_guid)`**，避免臆造 1:1 语义。
- `post_history.text` 对关闭/投票等类型是 JSON/字符串，对编辑是 Markdown；`comment` 对类型 10 是关闭原因、对 33/34 是公告 id、其他是自由文本。保留源多态载荷，不拆成大量空列；在字典中标注类型相关的语义。

### 3.6 许可去重与三处引用

`content_license` 是 `ContentLicense` 属性去重后的字典（`code` 为 PK，附 `name`、`url`）。`posts`、`comments`、`post_history` 各有可空外键。当前 dump 只有 `CC BY-SA 4.0`；PostHistory 有 192 行缺属性，按 NULL。`content_license` 仍种子化官方 2.5/3.0/4.0，以支持历史内容和其他站点。

### 3.7 受控冗余

| 冗余 | 性质 | 为什么保留 | 如何保证一致 |
|---|---|---|---|
| `posts.owner_display_name`、`comments.user_display_name`、`post_history.user_display_name` | 历史快照 | 记录事件时显示名，不能由当前 users 推导 | 不由 users 更新；导入时原样写入 |
| `posts.answer_count`、`comment_count`、`view_count`、`score` | 源站点快照/缓存 | 保留 dump 的显示计数，供对照与数据质量分析 | 不用于派生统计；C 的 tag_stats/user_activity 以实际行聚合；差异写入质量报告 |
| `tags.count` | 源站点缓存计数 | 保留站点原始统计，便于和拆分频次对账 | 当前 206/206 一致；不代替 post_tag 聚合 |
| `tag_stats`、`tag_cooccurrence`、`user_activity_summary` | 派生统计表 | RQ1/RQ3 性能与可复现；避免每次全量聚合 | B 的过程/触发器维护；C 的全量重算；可 TRUNCATE 重建 |
| `tag_stats.avg_score` | 生成列 | 避免应用层重复四舍五入；从 `score_sum/post_count` 计算 | `GENERATED ALWAYS AS ... STORED`；B 不写该列（D-013） |

> 结论：A 的 10 张基表按 1NF/2NF/3NF 设计，核心键/依赖满足 BCNF；快照与源计数是**有业务语义的受控冗余**。C 的派生表是有意的反规范化分析层，单独论证，不把派生表与核心表混为一谈。

### 3.8 以实际 XML 为准：不建“文档有、数据没有”的列

- 官方 schema 文档提到 `Posts.FavoriteCount`、`Tags.IsModeratorOnly`、`Tags.IsRequired` 等列，但本 dump 的 `Posts.xml` / `Tags.xml` **实际没有**这些属性（A2 已按字段逐一核对）；正式 010 不建这些列，避免空列/臆造列。C 的联调夹具中出现 `favorite_count` 只是占位，不是最终口径。
- `Posts.DeletionDate` 是 SEDE `PostsWithDeleted` 的列，公开 dump 的 `Posts` 不含；不建。
- 相反，`Comments.UserDisplayName` 在官方文档和实际数据中都存在，正式 `comments` 表必须保留；C 的联调夹具省略了它，合并时以本字典/010 为准。
- 若换用不同版本/站点的 dump，先重跑 A2，确认新增/缺失属性后再走变更流程；不得先改 010。

### 3.9 可选审核/公告扩展

当前只有 8 个核心 XML，`PostNotices`、`PostNoticeTypes`、`ReviewTasks`、`ReviewTaskTypes`、`ReviewTaskResults` 不存在。若未来使用含这些文件的 dump，按 ER 第 2 页增加 5 表及 `post_notices.post_id → posts.id`、`review_tasks.post_id → posts.id`、`review_task_results.review_task_id → review_tasks.id` 等联系；对应 27 张。**当前不建空表**。

## 4 关系模式与约束（基线 22）

### 4.1 内容域（A）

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

约束摘要：`post_types`/`link_types`/`history_types`/`content_license` 的 ID/code 为 PK；`tags.tag_name` UK；`post_tag` 复合 PK；`posts` 的 `post_type_id` → `post_types`，`parent_id`/`accepted_answer_id` 自引用（可延迟），`content_license → content_license.code`；`comments` 的 `post_id`，`post_history` 的 `post_id`、`post_history_type_id`，`post_links` 的 `post_id`/`related_post_id`/`link_type_id`，`tags` 的 `excerpt_post_id`/`wiki_post_id` 均是域内外键。`posts.owner_user_id`/`last_editor_user_id`、`comments.user_id`、`post_history.user_id` 的 users 外键在 `sql/015_content_user_fks.sql`（B 的 020 建好 users 后执行，已纳入 `run_all.sql`）。

### 4.2 用户互动域（B，基线 5）

`users(id, account_id, reputation, creation_date, display_name, last_access_date, website_url, location, about_me, views, up_votes, down_votes)`（B2 确认 12 个实际列；无 `email_hash`/`profile_image_url`/`age`，`account_id` 无重复可 UK/已建 UK，`Id=-1` 为 Community）；`badges(id, user_id, name, date, class, tag_based)`；`votes(id, post_id, vote_type_id, user_id, creation_date, bounty_amount)`；`vote_types`、`close_reason_types`。B3 `020` 已按此落地并入 `main`；A 在数据字典中按实际 dump 与 020 复核回填。

### 4.3 派生/治理域（C）

`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log`。设计依据见 C 的 `docs/derived_design.md`；A 复核其与 `tags`/`users` 的接口（见 `docs/reviews.md`）。

## 5 规范化论证（1NF / 2NF / 3NF / BCNF）

### 5.1 第一范式（1NF）

- `Posts.Tags` 是重复组/多值属性；拆为 `post_tag`（`post_id, tag_id`）后，基表每个属性都是原子值。`tags` 保存标签字典，`post_tag` 保存实例关系。
- 源 `post_types`/`link_types`/`history_types` 是“Id–Name”字典，独立成表；`content_license` 独立成表。没有把多个类型名塞进一个逗号串。
- `post_history` 的 `text`/`comment` 是单个文本值；其语义随 `post_history_type_id` 变化（多态载荷），但不含多值重复组。源 JSON/HTML 作为整体文本保存，不在数据库内切分，避免破坏原始内容。
- 其他表无重复组；`post_tag` 的复合主键保证同一帖子-标签只出现一次。

**结论**：核心基表满足 1NF；`posts` 不保留 Tags 字符串，是多值属性规范化的直接落点。

### 5.2 第二范式（2NF）

- 单列主键表：`posts(id)`、`comments(id)`、`post_history(id)`、`post_links(id)`、`tags(id)`、`post_types(id)`、`link_types(id)`、`history_types(id)`；非主属性都完全依赖于整个主键（单列），不会出现部分依赖。
- 复合主键表：`post_tag(post_id, tag_id)` 的非主属性不存在（仅有主键列）；`tag_cooccurrence(tag_a_id, tag_b_id)` 的 `cooccurrence_count` 同时依赖于一对标签，不单独依赖 `tag_a_id` 或 `tag_b_id`；`analysis_result(job_id, row_no)` 的 `payload` 依赖于“任务 + 序号”整体；`tag_stats` 单列 PK。
- `content_license(code)` 单列 PK；`analysis_job(id)` 单列 PK。

**结论**：核心基表满足 2NF；未发现非主属性只依赖复合主键一部分的情况。

### 5.3 第三范式（3NF）

- 类型名不放在 `posts`/`post_history`/`post_links`：分别只存 `post_type_id`、`post_history_type_id`、`link_type_id`，名称在查找表；避免 `post_id → type_id → type_name` 的传递依赖。
- `content_license` 只存 code；不把许可名称/URL 放进三张内容表；避免通过 code 传递依赖。
- `comments` 不存 `post.title`、`post.score`；`post_links` 不存两端帖子标题；`post_history` 不存帖子正文（除本次修订的 `text` 历史载荷），不把当前 `users.display_name` 复制进来；`post_history.user_display_name` 是事件快照，不是对当前 users 的传递依赖（见 3.2）。
- `post_links` 不把 `link_type_name` 放入；`tags` 不把类型/计数描述放入。

**结论**：核心基表满足 3NF；`posts` 的类型/许可通过外键引用，消除传递依赖。

### 5.4 BCNF

- 每个表的候选键与决定因素：
  - `post_types(id)`、`link_types(id)`、`history_types(id)`：`id` 为候选键；`name` 不决定 id（当前无同名），但若 `name` 唯一，`name` 也可作候选键；`id → name`，`name → id` 只有在名称唯一时成立，均不产生非超级键决定。
  - `content_license(code)`：`code` 为候选键；`name`/`url` 不决定其他列（仅作描述属性），无部分/传递依赖。
  - `tags(id)`：`id` 为 PK；`tag_name` 是候选键（UK）。`id → tag_name/count/...`，`tag_name → id`，二者都是超级键；其他属性不决定键。
  - `posts(id)`：`id` 唯一；其余属性不决定 `id`；`owner_user_id` 等多值语义不产生候选键。
  - `comments(id)`、`post_history(id)`、`post_links(id)`：同 `id` 为唯一候选键；`post_history.revision_guid` 不唯一，不是候选键，且不决定其他非主属性（仅分组用）。
  - `post_tag(post_id, tag_id)`：只有组合候选键；无其他非平凡函数依赖。
  - `tag_stats(tag_id)`：`tag_id` 是唯一候选键；`avg_score` 由 `score_sum/post_count` 生成，见下面对受控冗余的说明。
  - `tag_cooccurrence(tag_a_id, tag_b_id)`：组合键；`cooccurrence_count` 是组合键的函数。
  - `user_activity_summary(user_id)`：`user_id` 是唯一候选键。
  - `analysis_job(id)`、`analysis_result(id)`（另有 UK `(job_id,row_no)`）、`import_batch(id)`、`audit_log(id)`：各自代理主键/自然键为候选键；`analysis_result` 的 `(job_id,row_no)` 也是候选键。
- 受控冗余说明：C 的 `tag_stats.avg_score` 是生成列，按 `score_sum/post_count` 计算；它不承担业务事实定义，B 的过程不能写入，C 可以重建。若按严格的“所有存储属性”定义，它属于派生物化；设计上把它排除在核心 BCNF 结论之外，并在受控冗余表中单列。`posts` 的源计数器和 `tags.count` 同样作为源快照/缓存保留，不能反推为规范化缺陷；A2 记录了源计数分布与 `tags.count` 对账结果，派生统计不使用这些缓存，导入后由 B/C 继续核对实际行数。

**结论**：A 的 10 张基表在逻辑模式上满足 1NF–3NF；在无受控冗余/快照列的核心关系上满足 BCNF。C 的派生表是有意的分析冗余，单独维护、可重算。

## 6 约束、索引建议与接口

### 6.1 A 的 010 重点约束

- `posts`：`post_type_id` NOT NULL + FK；`parent_id`/`accepted_answer_id` 自引用且 `DEFERRABLE INITIALLY DEFERRED`；`CHECK` 表达 BR-01（问题 parent 为空、回答 parent 非空）；`accepted_answer_id` 只允许问题；`content_license` FK。
- `tags`：`tag_name` 唯一（区分大小写）、非空且不能有首尾空白；`count >= 0`；`excerpt_post_id`/`wiki_post_id` FK。
- `post_tag`：复合 PK；两端 FK；不重复。
- `post_history`：`post_history_type_id` FK；不建 `revision_guid` UK；`content_license` 可空 FK。
- `comments`/`post_links`：帖子 FK、类型 FK、许可 FK；NULL 语义见字典。

### 6.2 给 B 的索引建议（A7 交接，B 决定最终 040）

| 表 | 建议索引 | 支撑的查询 |
|---|---|---|
| `posts` | `(post_type_id, creation_date)`；可加部分索引 `(creation_date) WHERE post_type_id = 1` | RQ1 年度问题趋势、问题时间线 |
| `posts` | `(parent_id)` | RQ2 某问题回答列表、触发器的同题校验 |
| `posts` | `(owner_user_id)` | RQ3/用户发帖 |
| `posts` | `(accepted_answer_id)` | 采纳答案反查（可选） |
| `posts` | `(last_activity_date)` | 活动度排序（实测后决定） |
| `comments` | `(post_id)`、`(user_id)` | RQ2 评论、RQ3 用户评论 |
| `post_history` | `(post_id, creation_date)`、`(user_id)` | RQ3、修订时间线 |
| `post_links` | `(post_id)`、`(related_post_id)` | 链接反查与双角色 FK |
| `post_tag` | `(tag_id, post_id)` | RQ1 标签反查；与 PK 互补 |
| `tags` | `UNIQUE(tag_name)` | 精确标签匹配（010 已建，B 不重复） |

> 原则：先跑通小站点，再按查询实测建/删；每组做 EXPLAIN (ANALYZE, BUFFERS) 前后对比；不建立无用途的索引；`posts` 的 GIN/全文索引为 P2，按实测决定。

### 6.3 与 B/C 的接口

- B3 `020` 已按 B2 的 12 个实际列（含 `id=-1` 哨兵；`account_id` UK）落地；B4 的 `025` 对 `votes.post_id` 的 242 个历史孤儿采用“保留 + 导入后 `NOT VALID` 外键”，`votes.user_id` 仅 8 行有值；A 的 `015` 在 020 之后补 4 个内容↔users 外键，已纳入 `run_all.sql`。
- B 的 ETL 必须：兼容两种 Tags 编码；按 `post_types`/`link_types`/`history_types` 校验枚举；保留 `-1`；PostHistory 缺失许可写 NULL；按 `content_license` 码写入三表；`posts` 自引用两阶段/可延迟。
- C 的 030 使用 `tags(id)`、`users(id)`，A 的字段名与其依赖一致；C 的 080 已授权 A 的 10 张表并按 B2 删除不存在的 users 审计列；C 的 B6 050 已从 `v_question_detail` 删除 `posts.favorite_count`（D-028），相关脚本均已合入 `main`。
- 任何表/列/约束变更：A 先改本文件 + ER + 字典，通知 B/C，再改脚本/测试/报告；G3 后只修错。

## 7 容量与取舍

- 当前小站点：原始解压约 11 MB；内容域 5 文件合计 8,565 行；`post_tag` 1,596 行；`posts.body` 最大 10,031 字符，`post_history.text` 最大 25,265 字符，长文本用 `text`/TOAST，不设人为长度截断。
- 全量 Stack Overflow 需另估磁盘；方案要求预留原始解压 2–3 倍。A 的内容模式不依赖具体行数；换站点只需重跑 A2 与种子枚举核对。
- `posts` 单表保留类型，避免拆表带来的自引用/跨表连接与第三类型表；受控冗余保留源计数与快照，换取可追溯性；派生表避免重复聚合。

## 8 答辩要点（A 负责的 3 个跨领域问题）

1. **为什么 Posts 不拆成问题表和回答表？** 源结构是单表 + PostTypeId；拆表会破坏自引用 parent_id/accepted_answer_id 的自然表达，并与 tag wiki、moderation 等其他类型纠缠；我们保留源 Id，用 CHECK/触发器表达类型语义，复杂度放在约束而不是多表连接。
2. **为什么保留 OwnerDisplayName？被删用户 NULL 怎么处理？** 显示名是事件快照，不能由当前 users 推导；源缺 user id 时存 NULL，保留快照；`-1` 是 Users 中的哨兵用户，不等于孤儿；不能用 0/空串替代 NULL，也不能把 -1 一律删除。
3. **标签大小写为什么不合并且怎么避免误合并？** 标签名是社区标识符；数据库用区分大小写的 `UNIQUE`，不做 lower()；拆分时只去首尾空白/空标签（双格式兼容），保留原大小写；若未来需要合并，另建同义词映射并保留原始标签。当前数据 206 个标签、与 Posts 拆分双向一致、0 孤儿、0 Count 不一致。
