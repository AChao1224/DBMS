# 3 概念结构设计

- 撰写：张惜惟；版本：2026-12-29
- 配套：`docs/er_model.drawio`（可编辑）、`docs/er_model.png`（导出图）、`docs/design_notes.md`（论证）
- 口径：当前 dump 建 **22 张基线**；审核/公告 5 张以灰色虚线画在图下方，当前不建；文件存在时可扩展到 27 张
- 评审状态：ER 结构已随张惜惟的交付合入 `main`；殷启超/刘子城的正式复核结论仍以 `docs/reviews.md` 为准；当前未发现需要修改 ER 的结构变更

## 3.1 设计方法

采用“先分析 → 再概念 → 后逻辑/物理”的逆向方法：内容域剖析先核对真实 XML 的属性、空值、枚举与隐含引用；然后在概念层识别实体、联系与基数；再决定哪些关系拆成表、哪些属性是快照/受控冗余；最后才写 `010` 的列、类型与约束。ER 与数据字典是表结构的依据，表结构不是凭空先写再补图。

## 3.2 实体簇与表清单

| 簇 | 基线表 | 当前数量 | 说明 |
|---|---|---:|---|
| 内容核心 | `posts`、`comments`、`post_history`、`post_links` | 4 | 问答、评论、修订、链接 |
| 标签 | `tags`、`post_tag` | 2 | 标签字典 + 多值桥接 |
| 类型/许可 | `post_types`、`link_types`、`history_types`、`content_license` | 4 | 张惜惟负责的 3 个类型查找 + 许可字典 |
| 用户互动 | `users`、`badges`、`votes`、`vote_types`、`close_reason_types` | 5 | 殷启超负责；`users` 含 -1 哨兵 |
| 派生/治理 | `tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log` | 7 | 刘子城负责；可重算/血缘/审计 |
| **基线合计** | | **22** | 满足不少于 20 张 |
| 可选审核/公告 | `post_notices`、`post_notice_types`、`review_tasks`、`review_task_types`、`review_task_results` | 5（不建） | 当前文件缺失；存在时到 27 |

## 3.3 核心联系与基数

| 联系 | 基数 | 实现/约束 | 语义 |
|---|---|---|---|
| 用户—帖子（拥有） | 1:N | `posts.owner_user_id → users.id`，可空 | 被删用户为 NULL；-1 为哨兵 |
| 用户—帖子（最后编辑） | 1:N | `posts.last_editor_user_id → users.id`，可空 | 与 owner 是两种角色 |
| 问题—回答 | 1:N | `posts.parent_id → posts.id`，可延迟，可空 | 问题为空，回答必有 |
| 问题—采纳回答 | 0..1 : 1 | `posts.accepted_answer_id → posts.id`，可延迟，可空 | 同题/回答类型由 BR-02 触发器校验 |
| 帖子—评论 | 1:N | `comments.post_id → posts.id` | 评论作者可空 |
| 帖子—标签 | M:N | `post_tag(post_id, tag_id)` | 复合 PK；Tags 多值拆分的落点 |
| 帖子—修订 | 1:N | `post_history.post_id → posts.id` | 修订类型查 history_types |
| 帖子—链接（源/目标） | 1:N ×2 | `post_links.post_id`、`related_post_id → posts.id` | 双角色外键 |
| 标签—摘要/Wiki 帖 | 0..1 : 0..1 | `tags.excerpt_post_id`、`wiki_post_id → posts.id` | 可空 |
| 内容—许可 | N:1 | 三张内容表的 `content_license → content_license.code` | 可空；PostHistory 实测缺 192 |
| 标签—派生统计 | 1:0..1 / 1:N | `tag_stats.tag_id`、`tag_cooccurrence` | 派生表；刘子城的 030 |
| 用户—派生活跃 | 1:0..1 | `user_activity_summary.user_id` | 含零活跃用户 |
| 分析任务—结果 | 1:N | `analysis_result.job_id` | `(job_id, row_no)` 唯一 |
| 审核任务—结果（可选） | 1:N | `review_task_results.review_task_id` | 当前不建 |

## 3.4 图与读图约定

![ER 图：22 张基线 + 5 张可选扩展](../er_model.png)

读图：

- **颜色**：蓝色 = 张惜惟负责的内容域（10）；米色 = 殷启超负责的用户互动域（5）；绿色 = 刘子城负责的派生/治理域（7）；灰色虚线 = 可选审核/公告（5）。
- **方框内**：`PK` 主键、`FK` 外键、`UK` 唯一；`NULL` 是可空；`(self)` 是自引用。
- **联系标签**：`N:1` / `N:0..1` / `0..1:1` / `1:1`；联系方向由从子表到父表绘制，图注的标签以节点中的 FK 列为准。
- **双角色**：`posts.owner_user_id` 与 `last_editor_user_id` 都 → users；`post_links.post_id` 与 `related_post_id` 都 → posts。两条边在可编辑 drawio 中分开，节点属性中也能看到字段角色。
- **自引用**：`posts.parent_id` / `accepted_answer_id` 在 posts 方框内以 `(self)` 标注；为避免密集网格中回环边压住其他边，PNG 没有画回环线，但 drawio 的 posts 节点字段和图注都明确标注；BR-02 是独立语义校验。
- **可选 5 表**：灰色虚线，当前 dump 的 5 个审核/公告 XML 不存在，不建；文件存在时再建并扩展至 27。

可编辑文件：`docs/er_model.drawio`（由 `tools/make_er.py` 生成）；导出 PNG 为 `docs/er_model.png`。

## 3.5 关键取舍

### 3.5.1 Posts 单表 + PostTypeId，不拆问题/回答

源结构是单表；拆问题/回答会破坏 `parent_id` / `accepted_answer_id` 的自引用表达，并需为 tag wiki、moderation 等其他类型另开表。`PostTypeId` 作为判别列，类型名称放 `post_types`；代价是 `title/tags` 等列对回答可空，但空列由可空性承担。问题是 BR-01 的跨列 CHECK、同题采纳的触发器校验，而不是多表连接。

### 3.5.2 为什么保留 OwnerDisplayName / UserDisplayName

显示名是**事件当时的快照**，不是 `users.display_name` 的普通副本。用户改名/被删除后，旧帖/旧修订仍保留旧名；源缺 user id 时，快照可能是唯一线索。内容域剖析实测：Posts 有 OwnerDisplayName 45 行、缺 OwnerUserId 45 行；Comments 有 UserDisplayName 65 行；PostHistory 有 UserDisplayName 83 行。它们保留为事件事实，不能用 users 当前值覆盖。

### 3.5.3 被删用户、NULL 与 `-1`

- 源属性缺失 → NULL（例如 `OwnerUserId`、`UserId`）；不写 0/空串。
- 保留 `OwnerDisplayName` / `UserDisplayName` 快照。
- 真实 `Users.xml` 存在 `Id=-1`；内容表的 -1 是有效引用（18/22/8/149 行），不是孤儿。**不把 -1 全部置 NULL 或删除**；殷启超的 ETL 必须导入 Users 的 -1 行。
- 这解决了评审 §5 “被删用户策略”的常见误解：本数据没有真正的 users 孤儿，不能因为负值就删行。

### 3.5.4 标签：M:N 与大小写

Tags 是单列多值；拆 `post_tag` 满足 1NF，支持标签反查/共现。实际是 `<tag1><tag2>`，旧格式是 `tag1|tag2`；殷启超的 ETL 双格式兼容（标签双格式）。`tag_name` 使用**区分大小写**的 `UNIQUE`，不做 lower() 合并；当前 206 个名称互不相同、0 组仅大小写不同。源 `Tags.Count` 是缓存值，与拆分频次 206/206 一致；不把它作为 RQ1 的统计口径。

### 3.5.5 许可与三处引用

`content_license` 由三张内容表的 `ContentLicense` 去重；`code` 为 PK，附 name/url。`posts`/`comments`/`post_history` 各有可空外键；本数据只有 `CC BY-SA 4.0`，PostHistory 缺 192 行。许可不放在业务表重复存名称/URL。

### 3.5.6 不建 RevisionGUID 唯一约束

`RevisionGUID` 在源 schema 中用于把同一次操作的多个事件分组；本数据 803 个 GUID 重复。因此 `post_history.revision_guid` 不做 UK；若误建会导致真实数据无法导入。

### 3.5.7 派生表作为受控冗余

`tag_stats`、`tag_cooccurrence`、`user_activity_summary` 是为 RQ1/RQ3 预计算的分析表，可全量重算；`analysis_job/result` 保存参数/结果；`import_batch` 记录导入血缘；`audit_log` 记录敏感变更。它们不参与基础表规范化结论，而是“为何保留—如何刷新—何时重建”的独立一层。

### 3.5.8 可选审核/公告 5 表

当前 dump 无 5 个 XML；不建空表。若使用含这些文件的 dump，按 ER 下方虚线块加 5 表及 `post_notices.post_id`、`review_tasks.post_id`、`review_task_results.review_task_id` 等联系；表数 27。`close_reason_types` 是另一个独立问题：它无独立引用列，保留与否由张惜惟/殷启超决定（若删除，22 基线变为 21，仍 ≥20，但需同步全部口径）。

## 3.6 概念层与 RQ 的对应

- RQ1：`tags` ↔ `post_tag` ↔ `posts`；派生 `tag_stats`/`tag_cooccurrence`。这也是 Tags 拆分为什么是 M:N 而不是在 posts 上存标签串的直接原因。
- RQ2：`posts` 自引用（问题—回答—采纳）+ `votes`/`comments`/`users`；`accepted_answer_id` 与 `parent_id` 是概念联系，不是普通列。
- RQ3：`users` 为中心，`posts`/`comments`/`badges`/`votes`/`post_history` 围绕；`user_activity_summary` 是分析冗余。
- 三个 RQ 的验收 SQL 与索引建议见 `docs/requirements.md` 第 5 节、`docs/design_notes.md` 第 6 节。

## 3.7 G1 状态

- 22 张基线的表名、PK、核心 FK/基数已确定；可选 5 表单独标注。
- 内容域剖析的真实剖面对 ER 的修正：PostTypes 5 个实际值、Tags angle 编码、Users 含 -1、Users 无 EmailHash/ProfileImageUrl、Posts 无 FavoriteCount、Tags 无 IsModeratorOnly/IsRequired、RevisionGUID 不唯一。
- **G1 当前状态**：用户互动域剖析、用户互动域建表、ETL 导入、索引与性能、视图、过程与触发器、从零重建与刘子城的 030/080 均已合入 `main`；刘子城的 080 已按用户互动域剖析删除不存在的 `email_hash`/`profile_image_url` 审计引用，视图、过程与触发器 `050` 已移除 `posts.favorite_count`（移除 favorite_count）。张惜惟的 22+5 ER 结构已落地；若后续评审提出结构变更，按 `docs/decisions.md` 记录，不静默改表。
