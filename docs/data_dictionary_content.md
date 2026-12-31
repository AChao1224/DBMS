# 内容域字段映射与数据字典（A4）

- owner：A；任务：A4；版本：v1.0（2026-12-31）
- 对应 DDL：`sql/010_content_schema.sql`（10 张内容表）与 `sql/015_content_user_fks.sql`（4 个跨域外键）
- 剖析依据：`docs/profiling/content.md`（A2，真实 dump）
- 数据版本：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像，详见 `docs/data.md`
- 状态：**A 的 10 张表字段 100% 已映射**；B/C 域明细汇总见 `docs/data_dictionary.md`。B 的 020/005/015/run_all 已合入（`308f823`），A 的 010/015 已与真实数据联调（C 的 `c-real-data-validation.md`）

## 1 映射口径

1. **以实际 XML 为准**：字段是否存在、是否缺失，逐文件核对；不因官方文档提到某列就建列。本 dump 的 `Posts` 没有 `FavoriteCount` / `DeletionDate`，`Tags` 没有 `IsModeratorOnly` / `IsRequired`，故 010 不建这些列（见 §8）。
2. **源 Id 原样保留**：`bigint` 主键，不生成代理键；查找表 Id 用 `smallint`；时间统一 `timestamptz`，按 UTC 存。
3. **空值**：XML 属性缺失 → NULL；属性存在但值为空串 → 保留空串（源数据质量信息，不擅自改 NULL）。不用 0/空串替代 NULL。
4. **枚举**：业务表只存 Id/Code 外键，不存名称；名称放查找表。
5. **标签**：`Posts.Tags` 不落列，由 B 的 ETL 拆分到 `post_tag`；兼容 `<tag1><tag2>` 与 `tag1|tag2`，去首尾空白、忽略空标签、保留大小写。
6. **字面值**：`Body`/`Text`/`Comment` 中的 HTML、Markdown、JSON 原样保存，不在入库时解释/执行；SQL 一律参数化。
7. **删除/重跑**：源 Id 保留，按主键幂等；外键 `NO ACTION`，不做级联删除。
8. **历史快照**：`owner_display_name` / `user_display_name` 保存“事件当时”的显示名，不随 users 当前值更新。

## 2 表级总览（A 的 10 张表）

| 表 | 源 / 生成方式 | 本 dump 行数 | PK | 关键约束 |
|---|---|---:|---|---|
| `posts` | `Posts.xml` | 1,859 | `id` | FK → `post_types`、自引用 `parent_id` / `accepted_answer_id`、FK → `content_license`；BR-01 CHECK |
| `comments` | `Comments.xml` | 1,700 | `id` | FK → `posts`、FK → `content_license`；用户外键见 015 |
| `post_history` | `PostHistory.xml` | 4,688 | `id` | FK → `posts`、FK → `history_types`、FK → `content_license`；用户外键见 015 |
| `post_links` | `PostLinks.xml` | 112 | `id` | FK → `posts` ×2、FK → `link_types` |
| `tags` | `Tags.xml` | 206 | `id` | UK `tag_name`；FK → `posts` ×2；`count >= 0`；非空去首尾空白 |
| `post_tag` | 从 `Posts.Tags` 拆分 | 1,596 个标签标记 | `(post_id, tag_id)` | FK → `posts`、FK → `tags`；复合 PK 防重复 |
| `post_types` | 枚举 + 官方 schema 种子 | 15（本数据用 5 个 Id） | `id` | `name` UK/非空 |
| `link_types` | 枚举 + 官方 schema 种子 | 2 | `id` | `name` UK/非空 |
| `history_types` | 枚举 + 官方 schema 种子 | 35（本数据用 18 个 Id） | `id` | `name` UK/非空 |
| `content_license` | 三张内容表 `ContentLicense` 去重 + 官方值 | 3（本数据实际用 1 个 Code） | `code` | `code/name/url` 非空 |

> 内容域 5 个核心 XML 合计 8,565 行；`post_tag` 由 583 个含 Tags 的帖子拆分出 1,596 个标签标记；`Tags.xml` 206 个标签名与拆分结果双向一致（A2 §7）。

## 3 `posts` 字段映射

源文件：`Posts.xml`（1,859 行；21 个实际属性）。

| 源属性 | 目标列 | 类型 | 可空 | 源缺失 | 转换规则 | 约束 / 备注 |
|---|---|---|---:|---:|---|---|
| `Posts.Id` | `posts.id` | `bigint` | 否 | 0.00% | 字符串转整数，保留源值 | PK；源值唯一（A2 无重复） |
| `Posts.PostTypeId` | `posts.post_type_id` | `smallint` | 否 | 0.00% | 转 smallint | FK → `post_types.id`；实际值 1/2/4/5/6 |
| `Posts.AcceptedAnswerId` | `posts.accepted_answer_id` | `bigint` | 是 | 87.79% | 缺失 → NULL；转整数 | FK → `posts.id`，`DEFERRABLE INITIALLY DEFERRED`；非空时 `post_type_id=1`；同题/回答校验由 B 的触发器 |
| `Posts.ParentId` | `posts.parent_id` | `bigint` | 是 | 33.94% | 缺失 → NULL；转整数 | FK → `posts.id`，`DEFERRABLE INITIALLY DEFERRED`；问题为空、回答必有 |
| `Posts.CreationDate` | `posts.creation_date` | `timestamptz` | 否 | 0.00% | ISO 8601 无时区字符串按 UTC → timestamptz | 实际范围 2022-06-22 ~ 2026-03-31；非法日期 0 |
| `Posts.Score` | `posts.score` | `integer` | 否 | 0.00% | 转 integer | 可负（本数据最小 -3）；不设 `>=0` |
| `Posts.ViewCount` | `posts.view_count` | `integer` | 是 | 68.64% | 转 integer；缺失 → NULL | 仅问题有；实际只有问题带该属性 |
| `Posts.Body` | `posts.body` | `text` | 是 | 0.00%（空串 18） | 原样保存 HTML；空串保留为空串 | 最大长度 10,031；不截断 |
| `Posts.OwnerUserId` | `posts.owner_user_id` | `bigint` | 是 | 2.42% | 缺失 → NULL；转整数 | 015 外键 → `users.id`；`-1` 是哨兵用户；不是 0 |
| `Posts.OwnerDisplayName` | `posts.owner_display_name` | `varchar(150)` | 是 | 97.58% | 原样保存；缺失 → NULL | **历史快照**；45 行；不得用 users 当前值覆盖 |
| `Posts.LastEditorUserId` | `posts.last_editor_user_id` | `bigint` | 是 | 58.96% | 缺失 → NULL；转整数 | 015 外键 → `users.id`；与 Owner 是两种角色 |
| `Posts.LastEditorDisplayName` | `posts.last_editor_display_name` | `varchar(150)` | 是 | 99.09% | 原样保存；缺失 → NULL | 历史快照 |
| `Posts.LastEditDate` | `posts.last_edit_date` | `timestamptz` | 是 | 58.15% | 缺失 → NULL；UTC | 最近编辑时间；与 `creation_date` 的先后不在 CHECK 中硬约束 |
| `Posts.LastActivityDate` | `posts.last_activity_date` | `timestamptz` | 否 | 0.00% | UTC → timestamptz | 源站点快照；不由导入/评论触发自动更新 |
| `Posts.Title` | `posts.title` | `varchar(300)` | 是 | 68.64% | 原样保存；缺失 → NULL | 只问题有；最大 149 字符 |
| `Posts.AnswerCount` | `posts.answer_count` | `integer` | 是 | 68.64% | 缺失 → NULL；转 integer | 源站点快照；派生统计不使用 |
| `Posts.CommentCount` | `posts.comment_count` | `integer` | 是 | 0.00% | 转 integer | 源站点快照；可与评论实际行数不一致 |
| `Posts.ClosedDate` | `posts.closed_date` | `timestamptz` | 是 | 99.57% | 缺失 → NULL；UTC | 关闭时间 |
| `Posts.CommunityOwnedDate` | `posts.community_owned_date` | `timestamptz` | 是 | 98.06% | 缺失 → NULL；UTC | 社区 wiki 化时间 |
| `Posts.ContentLicense` | `posts.content_license` | `varchar(64)` | 是 | 0.00% | 取原值，不归一化 | FK → `content_license.code`；本数据仅 `CC BY-SA 4.0` |
| `Posts.Tags` | `post_tag(post_id, tag_id)`（不落列） | `bigint, bigint` | — | 68.64% | 拆分：兼容 `<a><b>` 与 `a|b`；去首尾空白；空标记丢弃；同名精确匹配 `tags.tag_name` → `tags.id` | `posts.tags` **不建**；拆分明细见 §6；本数据 583 行/1,596 标记 |

> `Posts.FavoriteCount` 在官方文档/旧设计中出现，但本 dump 的 `Posts.xml` 没有该属性（A2 字段清单无此项），故不建列、不映射。

## 4 `comments` 字段映射

源文件：`Comments.xml`（1,700 行；8 个实际属性）。

| 源属性 | 目标列 | 类型 | 可空 | 源缺失 | 转换规则 | 约束 / 备注 |
|---|---|---|---:|---:|---|---|
| `Comments.Id` | `comments.id` | `bigint` | 否 | 0.00% | 转整数，保留源值 | PK；源值唯一 |
| `Comments.PostId` | `comments.post_id` | `bigint` | 否 | 0.00% | 转整数 | FK → `posts.id`；A2 孤儿 0 |
| `Comments.Score` | `comments.score` | `integer` | 否 | 0.00% | 转 integer | 可负；不设 `>=0` |
| `Comments.Text` | `comments.text` | `text` | 否 | 0.00% | 原样保存 | 最大 600；不解释 Markdown |
| `Comments.CreationDate` | `comments.creation_date` | `timestamptz` | 否 | 0.00% | UTC | 实际范围 2022-06-22 ~ 2026-03-10 |
| `Comments.UserDisplayName` | `comments.user_display_name` | `varchar(150)` | 是 | 96.18% | 原样保存；缺失 → NULL | 事件当时显示名快照；65 行；不用 users 当前值覆盖 |
| `Comments.UserId` | `comments.user_id` | `bigint` | 是 | 3.82% | 缺失 → NULL；转整数 | 015 外键 → `users.id`；`-1` 为哨兵；8 行 `-1`，不是孤儿 |
| `Comments.ContentLicense` | `comments.content_license` | `varchar(64)` | 是 | 0.00% | 原值 | FK → `content_license.code`；本数据均 4.0 |

> 官方 schema 的 `Comments.UserDisplayName` 在本数据中确实存在（65 行），必须保留；C 的联调夹具未含该列，正式 010 以本表为准。

## 5 `post_history` 字段映射

源文件：`PostHistory.xml`（4,688 行；10 个实际属性）。

| 源属性 | 目标列 | 类型 | 可空 | 源缺失 | 转换规则 | 约束 / 备注 |
|---|---|---|---:|---:|---|---|
| `PostHistory.Id` | `post_history.id` | `bigint` | 否 | 0.00% | 转整数，保留源值 | PK；源值唯一 |
| `PostHistory.PostId` | `post_history.post_id` | `bigint` | 否 | 0.00% | 转整数 | FK → `posts.id`；A2 孤儿 0 |
| `PostHistory.PostHistoryTypeId` | `post_history.post_history_type_id` | `smallint` | 否 | 0.00% | 转 smallint | FK → `history_types.id`；实际 18 个值，种子覆盖 |
| `PostHistory.RevisionGUID` | `post_history.revision_guid` | `uuid` | 是 | 0.00% | 字符串 → uuid（合法 UUID） | **不建 UNIQUE**：同一 GUID 分组多条事件（803 个重复组） |
| `PostHistory.CreationDate` | `post_history.creation_date` | `timestamptz` | 否 | 0.00% | UTC | 实际范围 2022-06-22 ~ 2026-03-31 |
| `PostHistory.UserId` | `post_history.user_id` | `bigint` | 是 | 5.29% | 缺失 → NULL；转整数 | 015 外键 → `users.id`；`-1` 为哨兵；149 行 `-1` |
| `PostHistory.UserDisplayName` | `post_history.user_display_name` | `varchar(150)` | 是 | 98.23% | 原样保存；缺失 → NULL | 历史快照；83 行 |
| `PostHistory.Comment` | `post_history.comment` | `text` | 是 | 68.60% | 原样保存；缺失 → NULL | 类型 10 为 CloseReasonId、33/34 为 PostNoticeId，其余为自由文本；不切断/不改写 |
| `PostHistory.Text` | `post_history.text` | `text` | 是 | 6.53%（空串 36） | 原样保存；空串保留 | 最大 25,265；关闭/投票类型的值是 JSON/字符串；不截断 |
| `PostHistory.ContentLicense` | `post_history.content_license` | `varchar(64)` | 是 | 4.10% | 缺失 → NULL；不补默认值 | FK → `content_license.code`；192 行缺失（本数据） |

## 6 `post_links` 字段映射

源文件：`PostLinks.xml`（112 行；5 个实际属性）。

| 源属性 | 目标列 | 类型 | 可空 | 源缺失 | 转换规则 | 约束 / 备注 |
|---|---|---|---:|---:|---|---|
| `PostLinks.Id` | `post_links.id` | `bigint` | 否 | 0.00% | 转整数，保留源值 | PK；源值唯一 |
| `PostLinks.PostId` | `post_links.post_id` | `bigint` | 否 | 0.00% | 转整数 | FK → `posts.id`；角色 1：源帖 |
| `PostLinks.RelatedPostId` | `post_links.related_post_id` | `bigint` | 否 | 0.00% | 转整数 | FK → `posts.id`；角色 2：目标/相关帖 |
| `PostLinks.LinkTypeId` | `post_links.link_type_id` | `smallint` | 否 | 0.00% | 转 smallint | FK → `link_types.id`；实际 1/3 |
| `PostLinks.CreationDate` | `post_links.creation_date` | `timestamptz` | 否 | 0.00% | UTC | 实际范围 2022-06-23 ~ 2026-01-29 |

## 7 `tags` 字段映射

源文件：`Tags.xml`（206 行；5 个实际属性）。

| 源属性 | 目标列 | 类型 | 可空 | 源缺失 | 转换规则 | 约束 / 备注 |
|---|---|---|---:|---:|---|---|
| `Tags.Id` | `tags.id` | `bigint` | 否 | 0.00% | 转整数，保留源值 | PK；源值唯一 |
| `Tags.TagName` | `tags.tag_name` | `varchar(35)` | 否 | 0.00% | 原样保存（不 lower()、不合并大小写；去首尾空白） | **UK**；`<> ''` 且 `= btrim()`；本数据 206 个不同名字，0 组仅大小写不同 |
| `Tags.Count` | `tags.count` | `integer` | 否 | 0.00% | 转 integer | `count >= 0`；源站点缓存值，不是 RQ1 统计口径；本数据 206/206 与拆分频次一致 |
| `Tags.ExcerptPostId` | `tags.excerpt_post_id` | `bigint` | 是 | 91.26% | 缺失 → NULL；转整数 | FK → `posts.id`；18 行 |
| `Tags.WikiPostId` | `tags.wiki_post_id` | `bigint` | 是 | 91.26% | 缺失 → NULL；转整数 | FK → `posts.id`；18 行 |

> `Tags.IsModeratorOnly`、`Tags.IsRequired` 在官方 schema 文档中出现，但本 dump 的 `Tags.xml` 没有这两个属性（A2 字段清单只有 5 个），010 不建列。

### 7.1 `post_tag` 字段映射（M:N，无源列）

| 源 / 生成 | 目标列 | 类型 | 可空 | 生成规则 | 约束 / 备注 |
|---|---|---|---:|---|---|
| `Posts.Tags` 拆分 + `Posts.Id` | `post_tag.post_id` | `bigint` | 否 | 取该帖 Id | PK 之一；FK → `posts.id` |
| `Posts.Tags` 中的每个标签名 + `Tags.TagName` | `post_tag.tag_id` | `bigint` | 否 | 按区分大小写的 `tag_name` 精确匹配 `tags.id`；找不到则报错/隔离，不新建标签 | PK 之一；FK → `tags.id`；本数据标签名孤儿 0 |
| `Posts.Tags` 原始串 | — | — | — | `<a><b>`：按 `<...>` 取标记；`a|b`：按竖线切分；去首尾空白；空标记丢弃 | 不写入 `posts.tags`（该列不存在）；同一帖子同一标签只保留一行 |

- 本数据 583 个带 Tags 的帖子、1,596 个标记、206 个不同标签；`Posts.Tags` 全部为 angle 格式（0 个 pipe）。
- 兼容旧格式的原因：D-014；若 ETL 只按 `|` 拆分，会把整串 `<a><b>` 当成一个标签，导致 `post_tag` / 标签统计全部错误。
- `Tags.Count` 与 `post_tag` 拆分频次一致是**本数据实测**（206/206）；其他站点可能因删帖/历史口径不同而不一致，应记录，不应据 Count 反推 post_tag。

## 8 查找表与 `content_license` 映射

### 8.1 `post_types`

| 源 | 目标列 | 类型 | 可空 | 转换 | 约束 / 备注 |
|---|---|---|---:|---|---|
| `PostTypeId` 实际枚举 {1,2,4,5,6} + 官方 schema 名称 | `post_types.id` / `post_types.name` | `smallint` / `text` | 否 / 否 | Id 去重；名称取随包 schema 文档 | PK；`name` UK、非空；当前 15 行（覆盖官方 1、2、3、4、5、6、7、8、9、10、12、13、14、15、17） |

实际值对应：1 Question、2 Answer、4 Tag Wiki Excerpt、5 Tag Wiki、6 Moderator Nomination；本数据没有 3/7/8/9/10/12/13/14/15/17 的帖子，但保留种子以兼容其他站点。

### 8.2 `link_types`

| 源 | 目标列 | 类型 | 可空 | 转换 | 约束 / 备注 |
|---|---|---|---:|---|---|
| `LinkTypeId` 实际枚举 {1,3} + 官方 schema 名称 | `link_types.id` / `link_types.name` | `smallint` / `text` | 否 / 否 | Id 去重；名称取随包 schema 文档 | PK；`name` UK、非空；当前 2 行：1 Linked、3 Duplicate |

### 8.3 `history_types`

| 源 | 目标列 | 类型 | 可空 | 转换 | 约束 / 备注 |
|---|---|---|---:|---|---|
| `PostHistoryTypeId` 实际 18 个值 + 官方 schema 名称 | `history_types.id` / `history_types.name` | `smallint` / `text` | 否 / 否 | Id 去重；名称取随包 schema 文档 | PK；`name` UK、非空；当前 35 行，覆盖实际 18 个值 |
| 官方文档标为 older dumps / 猜测的 23、26–30 等 | 不建立 | — | — | 不凭猜测入库 | 如换站点出现，先由 A 核对官方定义，再走变更流程 |

### 8.4 `content_license`

| 源 | 目标列 | 类型 | 可空 | 转换 | 约束 / 备注 |
|---|---|---|---:|---|---|
| `Posts.ContentLicense`、`Comments.ContentLicense`、`PostHistory.ContentLicense` 去重 | `content_license.code` | `varchar(64)` | 否 | 原值；不归一化 | PK；本数据出现 `CC BY-SA 4.0`；PostHistory 缺失是 NULL，不是空串 |
| 官方 schema 文档的许可名称 | `content_license.name` | `text` | 否 | 取官方名称 | 例：Creative Commons Attribution-ShareAlike 4.0 |
| 官方 schema 文档的许可 URL | `content_license.url` | `text` | 否 | 取官方 URL | 例：https://creativecommons.org/licenses/by-sa/4.0/ |

种子 3 行：`CC BY-SA 4.0`、`CC BY-SA 3.0`、`CC BY-SA 2.5`。当前三张内容表实际都只出现 4.0；保留旧版本以支持历史数据，不把未出现的 Code 当成错误。

## 9 跨域外键（015）与执行顺序

| 内容列 | 引用 | 外键名 | 说明 |
|---|---|---|---|
| `posts.owner_user_id` | `users.id` | `fk_posts_owner_user` | 作者；可空；`-1` 为哨兵 |
| `posts.last_editor_user_id` | `users.id` | `fk_posts_last_editor_user` | 最后编辑者；第二种角色 |
| `comments.user_id` | `users.id` | `fk_comments_user` | 评论作者；可空 |
| `post_history.user_id` | `users.id` | `fk_post_history_user` | 修订者；可空 |

- `010` 在空库可独立执行（不依赖 `users`）；B 的 `020` 建好 `users` 后执行 `015`，4 个外键才建立。
- `015` 在 `users` 不存在时**显式报错**，不静默跳过；可重复执行。
- B 的 `run_all.sql` 需调整为 `005 → 010 → 020 → 015 → 030 → ...`；理由与证据见 `docs/reviews.md` 与 `docs/test-results/a-content-schema-pg16.txt`。
- `vote_types` / `close_reason_types` 属于 B 的字典；`users` 的 `id=-1` 行必须由 B 的导入保留，否则 4 个外键会把 18/22/8/149 个 `-1` 引用判成孤儿（A2 实测）。

## 10 抽样回查 XML（3 个字段）

| 回查字段 | 源 XML 实际值 | 目标映射结果 | 结论 |
|---|---|---|---|
| `Posts.Id = 681` | `OwnerDisplayName="user213"`；无 `OwnerUserId`；`PostTypeId=1` | `posts.owner_display_name='user213'`，`owner_user_id=NULL`，`post_type_id=1` | 快照与 NULL 语义一致；不把显示名当 userId |
| `Comments.Id = 1` | `PostId=2`、`UserId=2`、有 `Text`、无 `UserDisplayName` | `comments.post_id=2`、`user_id=2`、`text=...`、`user_display_name=NULL` | 缺失属性→NULL 与映射一致 |
| `Tags.Id = 1` | `TagName="bats"`、`Count=4`、无 ExcerptPostId/WikiPostId | `tags.tag_name='bats'`、`count=4`、两个 FK=NULL | 标签名称/计数/FK 空值与源一致 |

> 抽样命令可用 `python tools/profile_content.py` 重新生成；完整字段统计与 3 行样例见 `docs/profiling/content.md`。

## 11 完整性与质量结论（A2 汇总）

- 5 个内容文件主键无重复；12 组隐含引用孤儿均为 0；`Users` 含 `Id=-1` 哨兵，`-1` 不当作孤儿。
- `Posts` 227 个 `AcceptedAnswerId` 的目标全部存在、均为回答、parent_id 均等于问题 Id；仍需 B 的触发器在后续变更时保持 BR-02。
- `Tags` 206 个名称与 Posts 拆分双向一致，`Tags.Count` 206/206 一致；0 组仅大小写不同名称。
- `PostHistory.RevisionGUID` 803 个重复组，不能设唯一；`ContentLicense` 在 PostHistory 缺 192 行；`Body` 有 18 个空串、`PostHistory.Text` 有 36 个空串，均保留为空串，不擅自改 NULL。
- 查找表 XML 缺失，种子取自实际枚举 + 官方 schema；审核/公告 5 表不建（22 张基线）。

## 12 未决与依赖（已更新）

1. ~~B 的 `020` 尚未合入；以上 4 个 users 外键的参数/顺序需 B 在 `run_all.sql` 落实~~：B 的 `020`/`005`/ETL 已合入，`sql/run_all.sql` 已按 `005→010→020→015→030→040→050→060→070→080` 落实；真实数据验证通过。
2. ~~B 的 `users` 是否保留 `Id=-1` 的哨兵行~~：B2 确认真实 `Users` 含 Community `Id=-1`，ETL 保留，内容表 -1 引用通过约束检查（D-024）；C 的 `080` 已删除 `email_hash`/`profile_image_url` 引用（D-008/D-016）。
3. 若使用官方 Archive.org 原包或换站点，需重跑 A2，确认枚举值、Tags 格式、ContentLicense 与 Users 列，再同步本字典/010。
4. 规范化的文字论证见 `docs/design_notes.md` 第 5 节。
5. `close_reason_types` 去留、D-006/D-015/D-018 等待小组确认，见 `docs/decisions.md` 与 `docs/acceptance.md`。
