# 2 数据源与逆向分析

- 撰写：张惜惟（汇总殷启超/刘子城剖析）；版本：2026-12-29
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`flymin/stackexchange_20260331`）
- 本章张惜惟的原始剖析：`docs/profiling/content.md`；刘子城的查找/派生输入：查找与派生输入剖析（`docs/profiling/lookups.md`、`docs/profiling/derived_inputs.md`）；殷启超的完整用户互动剖析：用户互动域剖析（`docs/profiling/user_interaction.md`，已合入 `main`）。
- 数据版本、文件清单与 SHA256 见 `docs/data.md`。

## 2.1 数据来源与版本

- 来源：Hugging Face 社区镜像 `flymin/stackexchange_20260331`，通过 `hf-mirror.com` 下载；**不是** Archive.org 官方原包。本机访问 archive.org / huggingface.co 超时；该镜像的 content 是 Stack Exchange Data Dump 的社区替代。
- 文件：`data/bioacoustics.stackexchange.com.7z`，1,893,635 字节；SHA-256 `8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000`。
- 解压目录：10 个文件——8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`；原始数据不入 Git。
- 许可：内容按 CC BY-SA 系列；随包 `license.txt` 指向 CC BY-SA 4.0。个人资料只用于本地课程研究，不传播原始数据、不做重识别。

### 版本命名的小异常（内容域剖析发现，待小组确认）

文件名/资料把数据记为 2026-03-31，但 XML 中存在少量晚于该日期的活动时间：Posts 有 6 行 `LastActivityDate`、1 行 `LastEditDate` 晚于 2026-03-31（最大 2026-04-19）；Users 有 44 行 `LastAccessDate` 晚于该日（最大 2026-04-20）。所有 `CreationDate` 最大值为 2026-03-31。说明“20260331”更像发布标签而非严格的数据截止时刻。张惜惟不据此改数据，只记录；若报告需要精确“数据截至”，应与殷启超/刘子城/课程确认，必要时把版本描述改为“20260331 发布，活动记录最晚 2026-04-20”。

## 2.2 文件构成与目标表

| 文件 | 行数 | 目标表 | 观察 |
|---|---:|---|---|
| `Posts.xml` | 1,859 | `posts`、`post_tag`、`content_license` | 问题 583 / 回答 1,228 / 其他类型 48；21 个实际属性 |
| `Comments.xml` | 1,700 | `comments`、`content_license` | 8 个实际属性；含 `UserDisplayName` |
| `PostHistory.xml` | 4,688 | `post_history`、`content_license` | 10 个实际属性；含修订类型 18 种 |
| `PostLinks.xml` | 112 | `post_links` | 5 个实际属性；链接类型 2 种 |
| `Tags.xml` | 206 | `tags` | 5 个实际属性；206 个名称 |
| `Users.xml` | 3,874 | `users` | 12 个实际属性；含 `Id=-1`；无 `EmailHash`/`ProfileImageUrl` |
| `Votes.xml` | 11,069 | `votes` | 12 个 VoteTypeId |
| `Badges.xml` | 4,786 | `badges` | 用户互动域剖析：`(user_id,name,date)` 19 组重复，不建 UK |
| `PostTypes/LinkTypes/HistoryTypes/VoteTypes/CloseReasonTypes.xml` | 不存在 | 5 个查找表 | 只能按实际枚举 + 官方 schema 种子化 |
| `PostNotices/PostNoticeTypes/ReviewTasks/ReviewTaskTypes/ReviewTaskResults.xml` | 不存在 | 可选扩展表 | 当前不建空表 |

> 结论：按 **22 张基线**推进；审核/公告 5 张作为可选扩展。若换用含这些文件的 dump，再扩展并重跑内容域剖析、查找与派生输入剖析。

## 2.3 字段结构与逆向要点

### 2.3.1 内容域

- `Posts.PostTypeId` 实际为 1（问题 583）、2（回答 1,228）、4（tag wiki excerpt 18）、5（tag wiki 18）、6（moderator nomination 12）；不能只建“问题/回答”两种。
- `Posts.ParentId` 只在回答出现（1,228 行）；`AcceptedAnswerId` 只对 227 个问题出现；它们都是自引用，必须用可延迟外键或两阶段导入。
- `Posts.Tags` 是 `<tag1><tag2>`（583/583），不是旧文档的 `tag1|tag2`；拆分 1,596 个标记、206 个不同标签。
- `Comments.UserDisplayName`（65 行）与 `PostHistory.UserDisplayName`（83 行）是历史快照；`OwnerDisplayName` 45 行。
- `PostHistory.RevisionGUID` 不是 1:1：4,688 行 / 3,291 个 GUID，803 个 GUID 重复。
- `PostHistory.ContentLicense` 缺 192 行；Posts/Comments 均有许可。
- 官方文档提到的 `FavoriteCount`、`DeletionDate`、`IsModeratorOnly`、`IsRequired` 在本 dump 中不存在；正式模式不建这些列。

### 2.3.2 用户互动域剖析

用户互动域剖析已完成 `docs/profiling/user_interaction.md` 并合入 `main`（以下为张惜惟的摘要/复核）：

- `Users.xml` 3,874 行、12 个实际属性（`Id, Reputation, CreationDate, DisplayName, LastAccessDate, WebsiteUrl, Location, AboutMe, Views, UpVotes, DownVotes, AccountId`）；无 `EmailHash`、`ProfileImageUrl`、`Age`。`Id` 无重复；`Id=-1`/`AccountId=-1` 是 Community；`AccountId` 3,874 个不同值、无空值、无重复，可建 UK；`DisplayName` 52 个重复，不能当唯一键。
- `Badges.xml` 4,786 行；`Id` 无重复；`UserId` 无孤儿；`Class` 1/2/3；`TagBased` 全 False；`(UserId,Name,Date)` 19 组/49 行重复，**不建 UK**。
- `Votes.xml` 11,069 行；`Id` 无重复；`PostId` 有 **242 行（2.2%）** 不在 Posts（DownMod 117、Deletion 63、ApprovedByCommunity 24、UpMod 21、Spam 11、Offensive 4、Undeletion 1、Accepted 1）；`UserId` 仅 8 行有值（6 BountyStart、2 Favorite），其余 11,061 行 NULL；`BountyAmount` 9 行（50×8、25×1）；`VoteTypeId` 12 个实际值（含 16）。`votes.post_id` 不能直接建严格 FK，需先定孤儿策略；`votes.user_id` 可建可空 FK，但 RQ3 用户投票行为很弱（仅 8 行有用户 ID）。
- 刘子城的 080 已按真实 Users 字段删除 `email_hash`/`profile_image_url` 的审计引用并合入 `main`；`v_users_public` 保持 7 个公开列。张惜惟的 010 不建不存在的列。

### 2.3.3 查找与派生输入

- 查找 XML 全部缺失；核心文件实际出现的枚举：
  - PostTypeId：5 个（1、2、4、5、6）；
  - PostHistoryTypeId：18 个（1、2、3、4、5、6、8、10、12、13、14、15、16、24、33、34、50、52）；
  - LinkTypeId：2 个（1、3）；
  - VoteTypeId：12 个（1、2、3、4、5、8、9、10、11、12、15、16）。
- `CloseReasonTypes` 无独立文件/无独立引用列，是否保留由张惜惟/殷启超决定。
- `Tags.xml` 206 行与 Posts 拆分结果双向一致；`Tags.Count` 与拆分频次 206/206 一致。
- `content_license` 来自 Posts/Comments/PostHistory 的 `ContentLicense` 去重；实际只出现 CC BY-SA 4.0。

## 2.4 数据剖析结果（张惜惟的内容域）

| 文件 | 行数 | 主键重复 | 关键空值 | 主要结论 |
|---|---:|---:|---|---|
| Posts | 1,859 | 0 | OwnerUserId 2.42%；ParentId 33.94%；AcceptedAnswerId 87.79%；Title/Tags 68.64%；ClosedDate 99.57% | 21 属性；类型 5 种；Tags 583 行 |
| Comments | 1,700 | 0 | UserId 3.82%；UserDisplayName 96.18% | 8 属性；文本 1,700 行全有 |
| PostHistory | 4,688 | 0 | UserId 5.29%；ContentLicense 4.10%；Text 6.53% | 18 个类型；RevisionGUID 非唯一；192 行缺许可 |
| PostLinks | 112 | 0 | 无必填空值 | 5 属性；链接类型 2 种 |
| Tags | 206 | 0 | Excerpt/WikiPostId 91.26% | 5 属性；名称与拆分 206/206 一致 |

### 2.4.1 完整性/孤儿

内容域 12 组隐含引用（posts owner/editor/parent/accepted、comments post/user、post_history post/user、post_links post/related、tags excerpt/wiki）在把 `Users.Id=-1` 计入后**孤儿均为 0**。`-1` 是 Users 的真实哨兵行，不是无效值；`comments` 8 行、`posts.owner_user_id` 18 行、`last_editor_user_id` 22 行、`post_history.user_id` 149 行为 -1，必须保留。

- `AcceptedAnswerId` 227 个：目标全部存在、全部是回答、全部与问题同父；普通外键只保证“存在”，BR-02 的同题校验仍由殷启超的触发器实现。
- `Tags`：名称孤儿 0、未使用标签 0、Count 不一致 0；仅大小写不同的标签组 0。
- `PostHistory.RevisionGUID`：不建 UK。
- `Body` 空串 18 行、`PostHistory.Text` 空串 36 行；保留空串，不擅自改 NULL。

### 2.4.2 查找表与许可

- 3 个类型查找表无 XML；张惜惟的 `010` 以实际值 + 随包 schema 官方名称种子化：`post_types` 15 行、`link_types` 2 行、`history_types` 35 行（覆盖实际 18 个）、`content_license` 3 行（覆盖 4.0/3.0/2.5）。
- 当前内容表实际只用：PostType 1/2/4/5/6、LinkType 1/3、HistoryType 18 个、License 4.0。

## 2.5 逆向映射方法

按字段映射字典执行：

1. **源属性**：逐文件列出实际属性（内容域剖析的字段表）。
2. **目标列**：保留源 Id；类型按语义（bigint/smallint/integer/text/varchar/timestamptz/uuid）。
3. **可空**：属性在部分行不存在 → 目标可空；用 NULL，不用 0/空串替代。
4. **转换**：时间 ISO 8601→UTC `timestamptz`；代码/枚举转整型；长文本原样；Tags 拆分。
5. **约束**：PK/FK/UK/CHECK；跨行规则由殷启超的触发器/过程实现。
6. **验证**：3 个字段抽样回查；张惜惟的 010 在 PG16 空库执行；12 个负例约束测试。

示例（完整见 `docs/data_dictionary_content.md`）：

| 源 | 目标 | 类型 | 可空 | 转换 |
|---|---|---|---|---|
| `Posts.OwnerUserId` | `posts.owner_user_id` | bigint | 是 | 缺失→NULL；-1 保留为哨兵 |
| `Posts.Tags` | `post_tag.post_id / tag_id` | bigint ×2 | 否 | 双格式拆分；按 tag_name 精确匹配 |
| `PostHistory.RevisionGUID` | `post_history.revision_guid` | uuid | 是 | 不建唯一；同 GUID 分组 |
| `Comments.ContentLicense` | `comments.content_license` | varchar(64) | 是 | 原值；FK |

## 2.6 数据质量与待确认

1. **Tags 编码**：本镜像为 angle 格式（583/583）；殷启超的 ETL 必须兼容旧 pipe 格式。
2. **被删用户**：源缺 user id → NULL；显示名快照保留；`-1` 保留（Users 有该行）。
3. **版本命名**：少量活动时间晚于“20260331”；版本描述需精确化。
4. **Users 实际列**：无 `EmailHash`/`ProfileImageUrl`/`Age`；刘子城的 080 的 `trg_users_audit` 原引用前两列，已按真实 Users 字段修正并合入 `main`；`v_users_public` 只选 7 个公开列。
5. **审核公告 5 表**：无文件，不建；若课程要求 27 张并给文件，再扩展。
6. **用户互动域剖析已合入 main**：真实 `Users.xml` 的字段级空值、唯一约束与孤儿统计已记录在 `docs/profiling/user_interaction.md`。`votes.post_id` 的 242 个孤儿在 ETL 导入中采用“保留 + 导入后 NOT VALID 外键”策略；`votes.user_id` 仅 8 行有值，RQ3 已按最小口径处理。真实数据导入在独立测试库完成，主库 `sedb`/最终验收仍待确认。
7. **是否使用官方 Archive.org 原包**：当前是社区镜像；若课程要求，需重新下载、核对 SHA256/文件清单并重跑内容域剖析、查找与派生输入剖析。

## 2.7 本章结论

1. 真实 dump 是“8 核心 XML + 2 辅助文件”，没有查找/审核文件；因此 22 张基线是数据驱动的结论，不是偷懒裁表。
2. 内容域结构的主要复杂性不在字段数量，而在：问题/回答共表的自引用、多值 Tags 双格式、被删用户与 -1 哨兵、历史快照、RevisionGUID 分组语义、许可字段三处引用。
3. 内容域 5 表主键无重复、12 组引用无孤儿（含 -1）；张惜惟的 010 可以保留源 Id、全部源行并建立域内约束。
4. 4 个 users 外键受 010→020 顺序约束，张惜惟用 015 显式补；该顺序已纳入殷启超的 `run_all.sql`，用户互动域建表 `020`、005 暂存层与 ETL 导入、索引与性能、视图、过程与触发器、从零重建均已合入 `main`；真实导入已在独立测试库完成，主库 `sedb`/最终验收仍待确认。
5. 查找表 XML 缺失不影响 22 张基线，但必须在模式/字典中留下种子和实际值覆盖证据。
