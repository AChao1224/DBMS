# B2 用户互动域剖析（Users / Badges / Votes）

- owner：B；任务：B2
- 数据：`bioacoustics.stackexchange.com`（2026-03-31 社区镜像，见 `docs/data.md`）
- 工具：`tools/profile_b_inputs.py`（只读 XML，不连库）
- 状态：**已完成（该站点该版本）**；若换官方包/站点，需重跑本工具。

## 0  结论摘要

- 读取 `Users.xml` 3,874 行、`Badges.xml` 4,786 行、`Votes.xml` 11,069 行；`Posts.xml` 1,859 行用于 `votes.post_id` 孤儿核对。
- **Users**：`Id` 无重复；`AccountId` 3,874 个不同值、**无重复**、无空值；`Id=-1`/`AccountId=-1` 各 1 个（Community）。
- **Users 字段差异**：实际没有 `EmailHash, ProfileImageUrl, Age`；C 的安全视图/审计触发器若引用这些列，必须调整。
- **Badges**：`Id` 无重复；`UserId` 无空值、无负值、无孤儿；`(UserId,Name,Date)` 有 19 组重复（49 行），**不能建这个唯一约束**。
- **Votes**：`Id` 无重复；`PostId` 无空值，但 **242 行（2.2%）** 指向 `Posts.xml` 中不存在的帖子；`UserId` 只有 **8 行** 有值（0.1%），其余 11,061 行为 NULL。
- 结论：`users.id` / `users.account_id`、`badges.id`、`votes.id` 可作主键/唯一约束；`votes.post_id` 需要先定孤儿策略；`votes.user_id` 虽可建可空外键，但真实数据几乎全为 NULL，RQ3 的“用户投票行为”会非常弱。

## 1  文件清单与缺失

| 文件 | 状态 | 字节数 |
|---|---|---|
| Posts.xml | 存在 | 2,688,920 |
| Users.xml | 存在 | 1,749,435 |
| Comments.xml | 存在 | 598,780 |
| Votes.xml | 存在 | 977,903 |
| Badges.xml | 存在 | 531,041 |
| PostHistory.xml | 存在 | 4,408,526 |
| PostLinks.xml | 存在 | 12,404 |
| Tags.xml | 存在 | 11,507 |
| PostNotices.xml | **缺失** | — |
| PostNoticeTypes.xml | **缺失** | — |
| ReviewTasks.xml | **缺失** | — |
| ReviewTaskTypes.xml | **缺失** | — |
| ReviewTaskResults.xml | **缺失** | — |
| CloseReasonTypes.xml | **缺失** | — |
| PostTypes.xml | **缺失** | — |
| LinkTypes.xml | **缺失** | — |
| HistoryTypes.xml | **缺失** | — |
| VoteTypes.xml | **缺失** | — |

实测只有 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`；没有查找表/审核公告 XML。审核/公告 5 张表（`post_notices`、`post_notice_types`、`review_tasks`、`review_task_types`、`review_task_results`）无来源，不建；`vote_types` 需由 `Votes.VoteTypeId` 实际值 + 官方 schema 名称种子化，`close_reason_types` 无独立文件，是否保留待 A/C 决定。

## 2  Users

- 行数：3,874；属性：`Id, Reputation, CreationDate, DisplayName, LastAccessDate, Location, AboutMe, Views, UpVotes, DownVotes, AccountId, WebsiteUrl`
- `Id` 重复：0 组 / 0 行；`Id<0`：1（`-1` 有 1 个）；`Id=0`：0。
- `AccountId`：空值 0；不同值 3,874；重复 0 组 / 0 行；`AccountId<0` 1（`-1` 有 1 个）；`AccountId=0` 0。**该字段可建唯一约束。**
- 实际缺少字段：`EmailHash, ProfileImageUrl, Age`。
- 日期：`CreationDate` 2022-06-21T20:00:00.000 ~ 2026-03-31T11:34:54.967；`LastAccessDate` 2022-06-21T20:00:00.000 ~ 2026-04-20T20:29:13.410。
- `LastAccessDate` 最大值晚于数据截止日 2026-03-31，需在报告数据范围中注明（社区镜像实际快照边界可能略晚于名称日期）。
- `Reputation` min/median/max：1 / 1.0 / 8354；`DisplayName` 空值 0，但 52 个显示名重复（不能当唯一键）。

字段存在/非空统计：

| 字段 | 存在行数 | 存在率 | 非空行数 |
|---|---|---|---|
| Id | 3874 | 100.0% | 3874 |
| Reputation | 3874 | 100.0% | 3874 |
| CreationDate | 3874 | 100.0% | 3874 |
| DisplayName | 3874 | 100.0% | 3874 |
| LastAccessDate | 3874 | 100.0% | 3874 |
| Views | 3874 | 100.0% | 3874 |
| UpVotes | 3874 | 100.0% | 3874 |
| DownVotes | 3874 | 100.0% | 3874 |
| AccountId | 3874 | 100.0% | 3874 |
| AboutMe | 1692 | 43.7% | 1626 |
| Location | 1452 | 37.5% | 1452 |
| WebsiteUrl | 1156 | 29.8% | 1061 |
| EmailHash | 0 | 0.0% | 0 |
| ProfileImageUrl | 0 | 0.0% | 0 |
| Age | 0 | 0.0% | 0 |

说明：`AboutMe`、`Location`、`WebsiteUrl` 是实际存在的敏感/可选资料字段；`LastAccessDate`、`AccountId` 也应按隐私口径考虑。`EmailHash`、`ProfileImageUrl`、`Age` 在本数据中不存在，不能写进 `trg_users_audit` 的列清单；`v_users_public` 当前只选公开列，不引用这些列。

## 3  Badges

- 行数：4,786；属性：`Id, UserId, Name, Date, Class, TagBased`
- `Id` 重复：0 组 / 0 行；`Id<0`：0；`Id=0`：0。
- `UserId`：空值 0；`<0` 0；`-1` 0；`0` 0；孤儿 **0**。
- 日期范围：2022-06-21T23:16:40.113 ~ 2026-03-29T05:30:15.043。

`Class` 分布：

| Class | 行数 |
|---|---|
| 1 | 14 |
| 2 | 428 |
| 3 | 4344 |

`TagBased` 分布：`{'False': 4786}`。

`Name` Top 10：

| Name | 行数 |
|---|---|
| Autobiographer | 1964 |
| Supporter | 370 |
| Informed | 311 |
| Student | 262 |
| Yearling | 221 |
| Teacher | 203 |
| Nice Question | 193 |
| Editor | 163 |
| Caucus | 146 |
| Nice Answer | 119 |

候选唯一键 `(UserId, Name, Date)`：19 组重复 / 49 行 → **不能建唯一约束**；`badges` 只保留 `Id` 主键，`UserId` 外键，`Class` 可加 CHECK（1/2/3），`TagBased` 转 boolean。

## 4  Votes

- 行数：11,069；属性：`Id, PostId, VoteTypeId, CreationDate, UserId, BountyAmount`
- `Id` 重复：0 组 / 0 行；`Id<0`：0；`Id=0`：0。
- `PostId`：空值 0；`<0` 0；`0` 0；**孤儿 242 行（2.2%）**。
- `UserId`：空值 11,061；有值 8；`<0` 0；`-1` 0；`0` 0；孤儿 **0**。
- `BountyAmount`：空值 11,060；有值 9；负值 0；取值 {'50': 8, '25': 1}。
- 日期范围：2022-06-22T00:00:00.000 ~ 2026-03-25T00:00:00.000。

`VoteTypeId` 分布（12 个实际取值）：

| VoteTypeId | 名称（官方 schema） | 行数 | 占比 |
|---|---|---|---|
| 2 | UpMod | 10372 | 93.7% |
| 1 | AcceptedByTargetOwner | 228 | 2.1% |
| 3 | DownMod | 201 | 1.8% |
| 16 | CloseAsOffTopic | 105 | 0.9% |
| 10 | Deletion | 64 | 0.6% |
| 15 | ApprovedByCommunity | 59 | 0.5% |
| 11 | Undeletion | 11 | 0.1% |
| 12 | Spam | 11 | 0.1% |
| 8 | BountyStart | 6 | 0.1% |
| 9 | BountyClose | 6 | 0.1% |
| 4 | Offensive | 4 | 0.0% |
| 5 | Favorite | 2 | 0.0% |

`UserId` 有值的类型：{'5': 2, '8': 6}；`BountyAmount` 有值的类型：{'8': 6, '9': 3}。即：**只有 BountyStart（8）和 Favorite（5）带 UserId**，大部分 Up/Down/Accepted 等投票没有用户归属。

`PostId` 孤儿按类型：{'10': 63, '3': 117, '2': 21, '15': 24, '11': 1, '12': 11, '1': 1, '4': 4}；孤儿示例（Id, PostId, VoteTypeId）：[('211', '1', '10'), ('59', '14', '3'), ('62', '14', '3'), ('72', '14', '3'), ('85', '14', '2')]；孤儿中带 UserId 的行数：0。

候选唯一键：

- `(PostId, UserId, VoteTypeId)`（仅 UserId 非空行）：0 组重复 / 0 行；但 11,061 行为 NULL，**不能作为业务唯一键**。
- `(PostId, UserId)`（仅非空行）：0 组重复 / 0 行；同样受 NULL 影响。

## 5  孤儿与唯一约束结论

| 检查 | 结果 | 结论 |
|---|---|---|
| `badges.user_id → users.id` | 孤儿 0 | 可建 FK（当前数据满足） |
| `votes.user_id → users.id` | 孤儿 0（有值仅 8 行） | 可建可空 FK；但几乎所有行 NULL |
| `votes.post_id → posts.id` | 孤儿 242（2.2%） | 先定孤儿策略，不能直接建严格 FK |
| 审核/公告表 `user_id` | 文件不存在，无法检查 | 不建相关表 |

| 候选键 | 数据结果 | 建议 |
|---|---|---|
| `users.id` | 无重复 | PRIMARY KEY |
| `users.account_id` | 3,874 个不同值、无空值、无重复 | UNIQUE（含 Community 的 -1） |
| `badges.id` | 无重复 | PRIMARY KEY |
| `votes.id` | 无重复 | PRIMARY KEY |
| `badges(user_id, name, date)` | 19 组重复 / 49 行 | 不建唯一约束 |
| `votes(post_id, user_id, vote_type_id)` | 非空行无重复，但 99.9% user_id 为 NULL | 不作为业务唯一键 |

## 6  对 schema / C / RQ 的影响

1. **Users 字段与安全脚本**：实际没有 `EmailHash`、`ProfileImageUrl`、`Age`。C 的 `trg_users_audit` 在 `UPDATE OF` 与触发器体中引用了 `email_hash`、`profile_image_url`，在真实 schema 上会创建/更新失败；需删除或改为实际列，并同步 `docs/security.md`、`docs/decisions.md` D-008。`v_users_public` 当前只选公开列，不引用这两列，但仍需复核字段清单。
2. **Votes.UserId 稀疏**：只有 8 行有 UserId（6 个 BountyStart、2 个 Favorite）。`votes.user_id` 可建可空 FK，但 C 的 `user_activity_summary.vote_given_count` 与 RQ3 的“用户投票行为”会非常弱；需要调整 RQ3 口径、改用 badges/posts 等指标，或改用含 UserId 的官方 dump（并重新核对）。
3. **Votes.PostId 孤儿 242**：不要直接 `ALTER TABLE votes ADD FK`；应先决定：隔离到 `stg_error`、置 NULL（丢失票的目标）、保留 + `NOT VALID` 外键、或弱引用。若选 NOT VALID，需在报告中说明历史孤儿与现行约束的差别。
4. **Community 用户**：`Users` 中 `Id=-1`、`AccountId=-1` 的 Community 行是有效用户，不应作为孤儿删除；`badges`/`votes` 的 FK 可以引用它（当前数据未出现 `-1` 引用）。
5. **Community mirror 限制**：本数据来自 `hf-mirror.com` 的社区镜像；若课程要求 Archive.org 官方包，Users/Badges/Votes 的字段与 `Votes.UserId` 可用性可能不同，必须重跑本工具并更新本报告。

## 7  建议与待确认

- [ ] A/C 确认：`users` 实际字段清单；`trg_users_audit` 删除 `email_hash`、`profile_image_url` 引用，`v_users_public` 复核公开列（当前未引用这些列）。
- [ ] A/B 确认：`votes.post_id` 的 242 个孤儿采用哪种策略；G1 前写入 `docs/decisions.md`。
- [ ] C 确认：RQ3 是否改用不含 `votes.user_id` 的指标，或接受仅 8 条有用户归属的投票；`user_activity_summary` 的真实结果需重跑。
- [ ] B：`vote_types` 种子至少覆盖 12 个实际 VoteTypeId；`close_reason_types` 是否保留由 A/C 决定；`badges` 只加 `Class` CHECK、`TagBased` boolean，不建 `(user_id,name,date)` 唯一约束。
- [ ] 若换官方包/站点：重跑 `python tools/profile_b_inputs.py ...` 并更新本报告与 `docs/data.md`。

## 8  复现

```powershell
python tools/profile_b_inputs.py ^
  --site-dir data/bioacoustics.stackexchange.com ^
  --out docs/profiling/user_interaction.md
```

本报告是 B2 的交付物，不替代 A 的数据字典/ER 和 C 的 C1 查找表剖析；字段命名与最终约束以 A 的裁决为准。
