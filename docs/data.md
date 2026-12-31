# 数据版本记录（T6 模板，待确认）

> 状态：待确认。负责人：B（下载、SHA256、文件/行数核对）；A（站点与范围口径）。
> 本文件只记录元数据，不记录原始数据、连接串或密码；原始数据放在仓库外。

## 1. 站点与版本

| 项目 | 值 |
|---|---|
| 站点 | 待确认（候选：`dba.stackexchange.com`，数据库主题、规模适中） |
| Dump 发布日期/版本 | 待确认 |
| 下载 URL | 待确认 |
| 压缩包文件名 | 待确认 |
| 压缩包大小 | 待确认 |
| SHA256 | 待确认 |
| 解压目录 | `D:/data/stackexchange/<site>/` |
| 许可/归属 | Stack Exchange 内容按 CC BY-SA 等许可使用，报告保留来源说明 |

## 2. 文件清单（下载解压后填写）

核心 8 文件（公开 dump 通常都有）：

| 文件 | 存在 | 大小 | 行数 | 备注 |
|---|---|---|---|---|
| `Posts.xml` | 待核对 | 待核对 | 待核对 | 问题/回答/其他帖子 |
| `Users.xml` | 待核对 | 待核对 | 待核对 | 用户 |
| `Comments.xml` | 待核对 | 待核对 | 待核对 | 评论 |
| `Votes.xml` | 待核对 | 待核对 | 待核对 | 投票 |
| `Badges.xml` | 待核对 | 待核对 | 待核对 | 徽章 |
| `PostHistory.xml` | 待核对 | 待核对 | 待核对 | 修订历史 |
| `PostLinks.xml` | 待核对 | 待核对 | 待核对 | 相关/重复链接 |
| `Tags.xml` | 待核对 | 待核对 | 待核对 | 标签 |

可选/通常缺失文件（存在则扩展表数）：

| 文件 | 是否存在 | 对应表 |
|---|---|---|
| `PostNotices.xml` | 待核对 | `post_notices` |
| `PostNoticeTypes.xml` | 待核对 | `post_notice_types` |
| `ReviewTasks.xml` | 待核对 | `review_tasks` |
| `ReviewTaskTypes.xml` | 待核对 | `review_task_types` |
| `ReviewTaskResults.xml` | 待核对 | `review_task_results` |
| `CloseReasonTypes.xml` | 待核对 | `close_reason_types` |
| `PostTypes.xml` | 待核对 | `post_types`（通常无独立文件，由类型 ID 推导） |
| `LinkTypes.xml` | 待核对 | `link_types`（同上） |
| `HistoryTypes.xml` | 待核对 | `history_types`（同上） |
| `VoteTypes.xml` | 待核对 | `vote_types`（同上） |

## 3. 表数口径

- 若实际只有 8 个核心 XML：按 **22 张基线**（A10 + B5 + C7），审核/公告 5 张不建。
- 若审核/公告文件确实存在：再扩展到 27 张。
- 类型查找表不是独立文件时，由核心文件的类型 ID + 官方 schema 名称种子化；`close_reason_types` 若找不到来源，要明确是手工种子还是放弃。
- 最终表数写入本文件并在 `docs/decisions.md` 记录。

## 4. 下载与校验命令（PowerShell 示例）

```powershell
# 列出 7z 内容
& 'D:\tools\7zr.exe' l 'D:\data\stackexchange\<site>.7z'

# 解压到 D 盘
& 'D:\tools\7zr.exe' x 'D:\data\stackexchange\<site>.7z' -o'D:\data\stackexchange\<site>'

# 计算压缩包 SHA256
Get-FileHash -Algorithm SHA256 'D:\data\stackexchange\<site>.7z'

# 列出 XML 文件和大小
Get-ChildItem 'D:\data\stackexchange\<site>' -Filter *.xml |
  Select-Object Name, Length
```

## 5. 待办

- [ ] 小组确认站点与 dump 日期
- [ ] 下载并解压到 D 盘
- [ ] 填写 SHA256、文件清单、大小、行数
- [ ] 确认 8 个核心 XML / 审核公告文件是否存在
- [ ] 把最终口径同步到 `docs/decisions.md`、ER、DDL 和验收表
