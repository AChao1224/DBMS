# 张惜惟的 PPT 第 2–4、6 页与讲稿（交接给刘子城统稿）

- 负责人：张惜惟；任务：PPT 页面与讲稿；版本：2026-12-29
- 用法：刘子城在 12 页统稿 PPT 中保留/合并以下 4 页；图可复用 `docs/er_model.png`、`figures/fig_architecture.png`、`docs/profiling/content.md` 的数字。
- 讲稿按每页约 60–90 秒写，答辩时可压缩到 40 秒；数字以最终导入结果为准。

---

## 第 2 页：数据源与逆向思路

**标题**：从 XML 转储到本地关系库：先分析，再建模

**页面要点**

- 数据：Stack Exchange Data Dump，站点 `bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`flymin/stackexchange_20260331`）；压缩包 1.89 MB，SHA256 `8cfd761b…57000`；原始数据不入库。
- 实际文件：8 个核心 XML（Posts 1,859 / Users 3,874 / Comments 1,700 / Votes 11,069 / Badges 4,786 / PostHistory 4,688 / PostLinks 112 / Tags 206）+ `license.txt` + 随包 schema 文档。
- 没有：PostTypes/LinkTypes/HistoryTypes/VoteTypes/CloseReasonTypes/VoteNotice 等查找 XML；没有 5 个审核/公告 XML。
- 结论：**22 张基线** = 8 核心 + `post_tag` + `content_license` + 5 个种子查找表 + 7 个派生/治理表；审核/公告 5 张作为可选扩展，文件存在时到 27。
- 逆向路线：字段剖析 → 隐含外键/枚举/Tags 格式 → ER → 表/约束 → 索引/过程 → 导入/校验。先分析后建模，不先写 DDL 再补 ER。
- 关键发现：Tags 583/583 为 `<a><b>`（旧格式 `a|b` 也要兼容）；Users 含 `Id=-1` 哨兵；PostHistory `RevisionGUID` 一组多行；PostHistory 192 行缺 ContentLicense；Posts 无 FavoriteCount、Tags 无 IsModeratorOnly/IsRequired。

**视觉**：`figures/fig_architecture.png`（五层架构）或一张"数据文件 → 22 表"的映射图；右下角可放 22/27 表数口径。

**讲稿**

> 我们的数据不是网站爬虫，而是 Stack Exchange 的 Data Dump。先看实际文件：8 个核心 XML 全部存在，但查找表和审核公告 XML 全部缺失。因此我们没有为了凑 27 张建空表，而是按实际数据做 22 张基线：8 张核心表、post_tag、content_license、5 张种子查找表，加上刘子城的 7 张派生/治理表。审核/公告 5 张只在有文件时扩展。为什么先分析？因为源数据有几处会直接决定模式：Tags 实际是 `<a><b>` 而不是旧文档的竖线格式；Users 里有 `Id=-1` 这一行，不能把 -1 当孤儿；PostHistory 的 RevisionGUID 一组对应多条事件，不能建唯一约束。我们把这些事实先量化，再进入 ER 和 DDL，避免“先写表、后补图”。

**可能被问**

- *为什么不用爬虫？* 任务书题面同时出现“爬取”和“对 Data Dump 逆向”，本方案按后者执行；如教师要求爬虫，需另设计采集并重排任务。
- *为什么是社区镜像？* 本机访问 Archive.org/Hugging Face 超时，使用了同一站点的社区镜像；版本、SHA256、限制已记录，最终是否换官方原包待确认。
- *22 张够课程要求吗？* 课程不少于 20 张；22 是实际可建、数据可验证的表，不是为了凑数。若换含审核 XML 的 dump 可到 27。

---

## 第 3 页：需求分析与 3 个研究问题

**标题**：四类使用者、八个功能需求、三个研究问题

**页面要点**

- 4 类使用者：研究分析者（只读）、ETL 管理员、DBA、展示用户。
- 8 条功能需求：批次导入、字段可追溯、完整性/约束、标签规范化、RQ 支撑、结果留存、只读展示、审计/运维。
- 非功能：性能（EXPLAIN 对比）、可复现（固定 SHA/脚本重建）、可靠性（幂等/失败重试）、安全（最小权限/脱敏/审计/XXE）、可维护（G1/G3 冻结）、数据保真（NULL vs 空串）。
- 3 个研究问题：
  - RQ1 技术主题演化与标签共现：热门标签、共现对、Top 标签年度问题数；
  - RQ2 回答质量与采纳行为：回答数–采纳率–得分；被采纳/未采纳的投票；采纳是否最高分；
  - RQ3 用户成长与社区参与：注册年份/声望/徽章与问题、回答、评论、投票的关系。
- 每条 RQ 都有输入表、输出指标、验收 SQL（`analysis/RQ1..3.sql`，刘子城实现）和索引建议。
- 8 条业务规则：帖子类型/父子（BR-01）、采纳同题回答（BR-02）、标签拆分/大小写（BR-03）、被删用户/显示名（BR-04/05）、许可（BR-06）、审核/公告可选（BR-07）、隐私（BR-08）。

**视觉**：三个 RQ 的三列卡片；底部用箭头把 RQ 指到对应的派生表/索引（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`accepted_answer_id`）。

**讲稿**

> 需求分四类使用者：研究者只读、ETL 管理员导入、DBA 维护、展示用户浏览。功能上八条，从导入、字段映射、约束、标签拆分到 RQ 支撑、结果留存、只读展示和审计。三个研究问题是设计的核心，不是 PPT 的装饰：RQ1 标签共现直接决定 `post_tag` 桥接表和 `tag_stats`/`tag_cooccurrence`；RQ2 采纳质量依赖 `posts` 的自引用 `parent_id`/`accepted_answer_id` 和 votes；RQ3 用户成长以 users 为中心聚合，派生 `user_activity_summary`。业务规则里最复杂的是三条：问题/回答父子关系、采纳答案必须同题回答、标签大小写原样保留。前者可以用 CHECK，同题采纳必须用触发器，标签合并不能擅自 lower()。这些规则在后面的约束和索引页都有落点。

**可能被问**

- *为什么不把回答拆成独立表？* 源数据同表，拆表会破坏自引用 parent/accepted；用 PostTypeId 判别 + CHECK/触发器更贴近源结构。
- *三个 RQ 的验收标准？* 见 `docs/requirements.md` §5 和刘子城的 `analysis/RQ*.sql`；导入真实数据后由殷启超/刘子城跑并记录耗时/结果。
- *隐私与许可怎么体现？* users 敏感字段只通过 `v_users_public`/受控角色；`content_license` 保留三处引用，报告/页面保留 CC BY-SA 归属。

---

## 第 4 页：ER 图与核心联系

**标题**：22 张基线 + 5 张可选的 ER 骨架

**页面要点**

- 展示 `docs/er_model.png`（或局部放大版）；颜色：蓝=内容域（张惜惟）、米=用户互动域（殷启超）、绿=派生/治理域（刘子城）、灰虚线=可选审核/公告。
- 三条主链：
  - 内容：`posts` ↔ `comments` / `post_history` / `post_links`；`posts` 自引用（parent/accepted）；`posts` → `post_types`/`content_license`。
  - 标签：`posts` ↔ `post_tag` ↔ `tags`（M:N）；`tags.excerpt/wiki_post_id → posts`。
  - 用户：`users` ← `posts.owner_user_id` / `last_editor_user_id`；`comments.user_id`；`post_history.user_id`；`badges/votes`。
- 重点标注：
  - **自引用**：`posts.parent_id`（问题为空、回答必有）、`accepted_answer_id`（可延迟 FK + 殷启超的触发器）；
  - **双角色**：owner/editor 两个都 → users；post_links 的 post_id/related_post_id 两个都 → posts；
  - **-1 哨兵**：users 有 `Id=-1`，不是孤儿；
  - **可选 5 表**：灰色虚线，当前不建；有文件时 27 表。
- 表数：22 基线（张惜惟 10 + 殷启超 5 + 刘子城 7）；可选 5 = 27。

**视觉**：ER 全图；建议在图上用三个高亮框分别圈出“内容/标签/用户派生”三块；用红/橙色箭头强调自引用与双角色。

**讲稿**

> 这张图是 22 张基线表加 5 张可选的 ER。蓝色是张惜惟的内容域，米色是殷启超的用户互动，绿色是刘子城的派生/治理；灰色虚线是审核/公告 5 表——当前 dump 没有文件，所以不建空表。重点看三处：第一，posts 是问题/回答共表，`parent_id` 和 `accepted_answer_id` 是自引用，用可延迟外键支持导入顺序，`accepted_answer_id` 的同题校验靠殷启超的触发器；第二，标签是 M:N，`posts` 不存标签串，拆到 `post_tag`；第三，users 与内容有四个引用，`owner`/`last_editor` 是两种角色，`post_links` 的源帖/目标帖也是双角色，不能因为都指向 posts 就合并。另外 `Users` 里有 `Id=-1` 的哨兵行，所以 -1 引用不是孤儿，这个在分析阶段很容易误判。22 张基线中张惜惟 10 张、殷启超 5 张、刘子城 7 张；有审核/公告文件再加 5 张到 27。

**可能被问**

- *为什么 tags 和 users 的派生表用 1:1？* `tag_stats` 一标签一行、`user_activity_summary` 一用户一行；可 0 行（未刷新）也可 1 行，故图上是 1:0..1。
- *为什么有 `post_links` 两个 FK？* 语义不同：源帖与相关/目标帖；删/查时要区分方向。
- *为什么没有画自引用回环？* 图下方 `posts` 框内用 `(self)` 标注，drawio 文件中也有字段；密集网格中回环会压住其他边。正文/图注已说明。

---

## 第 6 页：规范化与关键约束

**标题**：1NF–BCNF：把复杂度放在正确的位置

**页面要点**

- **1NF**：`Posts.Tags` 多值 → `post_tag`；最终不保留标签串。`post_tag` 复合 PK。
- **2NF**：张惜惟、殷启超、刘子城各自表单列 PK 无部分依赖；`post_tag`、`tag_cooccurrence`、`analysis_result` 的复合键属性依赖完整键。
- **3NF**：类型名放 `post_types`/`link_types`/`history_types`；许可名/URL 放 `content_license`；posts 只存 FK；不把帖子标题/当前用户名冗余进评论/历史。
- **BCNF**：候选键与决定因素检查；`tags(id)` + `tag_name` 都是候选键；core 无受控冗余的关系满足 BCNF。
- **受控冗余**（单独列，不混淆）：
  - 历史快照：`owner_display_name`、`user_display_name`（事件当时显示名，不能由当前 users 推导）；
  - 源计数缓存：`posts.answer_count/comment_count/view_count/score`、`tags.count`（保留源站点信息；派生统计不用它们）；
  - 派生表：`tag_stats`/`tag_cooccurrence`/`user_activity_summary`（可全量重算；`tag_stats.avg_score` 是生成列）。
- **关键约束**：
  - `posts`：`post_type_id` FK；问题 parent 为空、回答 parent 非空 CHECK；`accepted_answer_id` 只对问题；两个自引用可延迟 FK；`content_license` FK；
  - `tags`：`UNIQUE(tag_name)` 区分大小写 + 非空/去首尾空白 + `count >= 0`；
  - `post_tag`：复合 PK；不允许 `RevisionGUID` 唯一（803 个重复组）；
  - 跨域 users 外键放 `015`（020 后执行）。
- 结论：**核心基表 1NF–3NF、无受控冗余部分满足 BCNF；派生层是有意的分析冗余**。不是“为了范范式而范式”。

**视觉**：左侧 1NF→2NF→3NF→BCNF 递进箭头；右侧约束/受控冗余对照表。可放一张 `posts` 与 `post_tag` 的拆分手绘小图。

**讲稿**

> 规范化不是把所有表都拆到最细，而是把依赖放对地方。1NF 的直接落点是 Tags：帖子上的标签串拆成 `post_tag`，最终 `posts` 不保留 `tags` 列。2NF 看复合键：`post_tag` 的两个列就是主键，没有非主属性只依赖一半；刘子城的 `tag_cooccurrence` 也类似。3NF 是把类型名、许可名、URL 放到字典表，posts 只存外键，避免传递依赖。BCNF 我们按候选键逐表检查；`tags` 的 id 和唯一 tag_name 都是候选键；`RevisionGUID` 不能当候选键，因为一组 GUID 对应多条历史事件。真正需要单独说明的是受控冗余：显示名是历史快照，源计数是站点缓存，`tag_stats` 等是分析层；它们不是规范化失败，而是不同语义/性能层，且 `avg_score` 用生成列保证口径统一。约束上，posts 的类型/父子用 CHECK，自引用用可延迟 FK，采纳同题用触发器，标签用大小写敏感的 UK，users 的四个 FK 放到 020 后面，避免 010 空库执行时 users 不存在。

**可能被问**

- *为什么不用 `lower(tag_name)` 唯一？* 会把源数据中仅大小写不同的标签误合并；当前 206 个名称无此情况，规则保留为区分大小写；需要合并时应另建同义词映射并保留原值。
- *为什么 `RevisionGUID` 不唯一？* 4,688 行/3,291 个 GUID，803 个重复组；它用于把同一次操作的多个事件分组。
- *为什么 `answer_count` 等保留？* 源站点快照有对照价值；派生统计按实际行重算，避免源计数与真实行数不一致；它们是受控冗余，不是 RQ 的统计来源。
- *刘子城的视图 `v_question_detail` 为什么不能有 `favorite_count`？* 真实 `Posts.xml` 没有该属性；张惜惟按任务书不造空列。刘子城的 `050` 曾引用它，张惜惟已在接口复核中记录，刘子城删除该引用；仅删该列后 4 个视图可建（测试见 `docs/test-results/a-b6-050-interface-check.md`）。如果最终换用含 `FavoriteCount` 的官方 dump，再按变更流程纳入。

---

## 张惜惟的跨领域 3 问（答辩备用）

1. **殷启超的 ETL 如果只按 `|` 拆 Tags，会发生什么？** 会把 `<a><b>` 整串当一个标签，`post_tag` 约 206 个标签变成错误的一串，`tag_stats`/`tag_cooccurrence` 全部失真；标签格式约定要求同时兼容 `<a><b>` 与 `a|b`。
2. **为什么 `users` 的 `Id=-1` 不能删？** 内容表有 18/22/8/149 个 -1 引用；Users 本身有 -1 行。删掉会让 FK 失败/孤儿；不删且不替换才能保留源值。
3. **刘子城的 `080` 如果直接查 users 敏感列会怎样？** 违反 BR-08/最小权限；`web_ro` 必须走 `v_users_public`；`audit_log` 通过 `v_audit_public`，原始日志只给 auditor；安全测试必须有拒绝证据。
