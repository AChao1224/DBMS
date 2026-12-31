# 内容域数据剖析报告（A2）
- owner：A；任务：A2；对应检查点：T-5
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`flymin/stackexchange_20260331`）
- 数据版本、SHA256 与文件清单见 [`docs/data.md`](../data.md)；本报告只读 XML，不连接数据库。
- 复现：
```bash
python tools/profile_content.py \
  --site-dir data/bioacoustics.stackexchange.com \
  --out docs/profiling/content.md
```
口径：XML 中缺失的属性按 NULL 处理；本报告“缺失率”= 该属性未出现的行数 / 文件行数。长文本样例在 160 字符处截断（显示 `……`），完整内容由源文件保存。

## 1. 结论摘要
1. 内容域 5 个核心文件全部存在：Posts 1,859 行、Comments 1,700 行、PostHistory 4,688 行、PostLinks 112 行、Tags 206 行。
2. 5 个文件的主键均无重复（重复 Id 合计 0 个）。查找表 XML 全部缺失（PostTypes.xml, LinkTypes.xml, HistoryTypes.xml），因此 `post_types` / `link_types` / `history_types` 只能由“实际枚举值 + 官方 schema 名称”种子化；审核/公告文件也不存在（PostNotices.xml, PostNoticeTypes.xml, ReviewTasks.xml, ReviewTaskTypes.xml, ReviewTaskResults.xml）。
3. Tags 的实际编码为 `<tag1><tag2>`：有 Tags 的帖子 583 行，编码分布 {'angle': 583}；拆分标签标记 1,596 个、不同标签 206 个。`Tags.xml` 有 206 行；标签名孤儿 0 个，Tags.xml 有而 Posts 未使用 0 个，`Tags.Count` 与拆分频次不一致 0 个。因此 `post_tag` 必须同时兼容 `<a><b>` 与 `a|b`，不能只按竖线拆分（D-014）。
4. 主键与内容完整性：内容域的 12 组隐含引用中，孤儿计数分别为 owner 0、last_editor 0、parent 0、accepted 0、comments.post 0、comments.user 0、post_history.post 0、post_history.user 0、post_links.post 0、post_links.related 0、tags.excerpt 0、tags.wiki 0；`Users.xml` 中存在 Id=-1 的哨兵用户（-1 in users: True），因此不能把负 Id 一律当作孤儿或删除。具体处置仍须按评审 §5 记录，不能为了跑通私自改源值。
5. 采纳引用：227 个问题带 `AcceptedAnswerId`，目标存在 227 个，其中目标是回答 227 个、目标与问题同父 227 个。跨行“同题回答”规则无法用普通外键表达，需由 B 的触发器校验（见 BR-02）。
6. 历史快照：Posts 中有 OwnerDisplayName 但无 OwnerUserId 的行应与删除用户对应；Comments 的 UserDisplayName 出现 65 行，PostHistory 的 UserDisplayName 出现 83 行。这些显示名是历史值，不能用 users 当前值替换。
7. 许可：Posts/Comments/PostHistory 的 ContentLicense 实际取值见第 8 节；PostHistory 有 192 行缺该属性，按 NULL 处理。`content_license` 需覆盖三处内容表。
8. 日期语义：所有源时间戳为 UTC；`PostHistory` 的 `RevisionGUID` 不能设唯一约束，因为同一 GUID 分组多类历史事件（重复 GUID 组 803 个）。

## 2. 文件与行数
| 文件 | 是否 A 内容域 | 行数 | 角色 |
|---|---|---:|---|
| `Posts.xml` | 是 | 1,859 | 目标表 `posts` |
| `Comments.xml` | 是 | 1,700 | 目标表 `comments` |
| `PostHistory.xml` | 是 | 4,688 | 目标表 `post_history` |
| `PostLinks.xml` | 是 | 112 | 目标表 `post_links` |
| `Tags.xml` | 是 | 206 | 目标表 `tags` |
| `PostTypes.xml` | 否（查找表） | — | 缺失，改为种子化 |
| `LinkTypes.xml` | 否（查找表） | — | 缺失，改为种子化 |
| `HistoryTypes.xml` | 否（查找表） | — | 缺失，改为种子化 |
| `PostNotices.xml` | 否（审核/公告） | — | 缺失，不建对应表 |
| `PostNoticeTypes.xml` | 否（审核/公告） | — | 缺失，不建对应表 |
| `ReviewTasks.xml` | 否（审核/公告） | — | 缺失，不建对应表 |
| `ReviewTaskTypes.xml` | 否（审核/公告） | — | 缺失，不建对应表 |
| `ReviewTaskResults.xml` | 否（审核/公告） | — | 缺失，不建对应表 |
## 3. `Posts.xml` 字段剖析
行数 **1,859**；字段 **21** 个；主键重复行 **0** 个。
| 属性 | 出现行数 | 缺失率 | 空串 | 最大长度 | 最小 / 最大（数值） | 样例 |
|---|---:|---:|---:|---:|---|---|
| `AcceptedAnswerId` | 227 | 87.79% | 0 | 4 | 7 / 1921 | `710` |
| `AnswerCount` | 583 | 68.64% | 0 | 2 | 0 / 13 | `2` |
| `Body` | 1859 | 0.00% | 18 | 10031 | — | `&lt;p&gt;&lt;a href=&quot;https://www.oceaninstruments.co.nz/&quot; rel=&quot;noreferrer&quot;&gt;Soun……` |
| `ClosedDate` | 8 | 99.57% | 0 | 23 | — | `` |
| `CommentCount` | 1859 | 0.00% | 0 | 2 | 0 / 21 | `0` |
| `CommunityOwnedDate` | 36 | 98.06% | 0 | 23 | — | `` |
| `ContentLicense` | 1859 | 0.00% | 0 | 12 | — | `CC BY-SA 4.0` |
| `CreationDate` | 1859 | 0.00% | 0 | 23 | — | `2022-07-18T07:53:38.113` |
| `Id` | 1859 | 0.00% | 0 | 4 | 2 / 1934 | `681` |
| `LastActivityDate` | 1859 | 0.00% | 0 | 23 | — | `2023-04-29T14:29:41.587` |
| `LastEditDate` | 778 | 58.15% | 0 | 23 | — | `` |
| `LastEditorDisplayName` | 17 | 99.09% | 0 | 8 | — | `` |
| `LastEditorUserId` | 763 | 58.96% | 0 | 4 | -1 / 4887 | `` |
| `OwnerDisplayName` | 45 | 97.58% | 0 | 8 | — | `user213` |
| `OwnerUserId` | 1814 | 2.42% | 0 | 4 | -1 / 4923 | `` |
| `ParentId` | 1228 | 33.94% | 0 | 4 | 2 / 1929 | `33` |
| `PostTypeId` | 1859 | 0.00% | 0 | 1 | 1 / 6 | `1` |
| `Score` | 1859 | 0.00% | 0 | 2 | -3 / 57 | `19` |
| `Tags` | 583 | 68.64% | 0 | 97 | — | `&lt;calibration&gt;&lt;hardware&gt;&lt;soundtrap&gt;` |
| `Title` | 583 | 68.64% | 0 | 149 | — | `SoundTrap calibration at high frequencies` |
| `ViewCount` | 583 | 68.64% | 0 | 4 | 21 / 8576 | `383` |

### 3.1 日期范围（UTC）
| 属性 | 最小值 | 最大值 | 非法日期 |
|---|---|---|---:|
| `ClosedDate` | 2022-07-09T10:40:20.467000+00:00 | 2023-05-02T12:37:24.670000+00:00 | 0 |
| `CommunityOwnedDate` | 2022-07-05T06:40:50.430000+00:00 | 2025-06-01T16:48:55.813000+00:00 | 0 |
| `CreationDate` | 2022-06-22T01:17:59.667000+00:00 | 2026-03-31T11:34:54.967000+00:00 | 0 |
| `LastActivityDate` | 2022-06-22T05:20:56.620000+00:00 | 2026-04-19T19:45:32.890000+00:00 | 0 |
| `LastEditDate` | 2022-06-22T05:20:56.620000+00:00 | 2026-04-17T02:38:05.190000+00:00 | 0 |
### 3.2 三行样例
| 属性 | 样例 1 | 样例 2 | 样例 3 |
|---|---|---|---|
| `Id` | `681` | `64` | `70` |
| `PostTypeId` | `1` | `2` | `2` |
| `AcceptedAnswerId` | `710` | `NULL` | `NULL` |
| `CreationDate` | `2022-07-18T07:53:38.113` | `2022-06-25T16:10:49.113` | `2022-06-26T08:50:02.153` |
| `Score` | `19` | `15` | `4` |
| `ViewCount` | `383` | `NULL` | `NULL` |
| `Body` | `&lt;p&gt;&lt;a href=&quot;https://www.oceaninstruments.co.nz/&quot; rel=&quot;noreferrer&quot;&gt;SoundTraps&lt;/a&gt;, like all high frequency recorders, are highly unlikely to have a flat frequenc……` | `&lt;p&gt;Comparing dB values in inappropriate ways is likely to be the largest source of error in bioacoustics. Your question can be broken up in several subquestions……` | `&lt;p&gt;If you are only interested in the sound pressure level you can make a third-octave spectrum of the received signal, correct all third-octave bands individual……` |
| `OwnerDisplayName` | `user213` | `user18` | `user18` |
| `LastActivityDate` | `2023-04-29T14:29:41.587` | `2022-06-25T16:10:49.113` | `2022-06-26T08:50:02.153` |
| `Title` | `SoundTrap calibration at high frequencies` | `NULL` | `NULL` |
| `Tags` | `&lt;calibration&gt;&lt;hardware&gt;&lt;soundtrap&gt;` | `NULL` | `NULL` |
| `AnswerCount` | `2` | `NULL` | `NULL` |
| `CommentCount` | `0` | `1` | `2` |
| `ContentLicense` | `CC BY-SA 4.0` | `CC BY-SA 4.0` | `CC BY-SA 4.0` |

## 3. `Comments.xml` 字段剖析
行数 **1,700**；字段 **8** 个；主键重复行 **0** 个。
| 属性 | 出现行数 | 缺失率 | 空串 | 最大长度 | 最小 / 最大（数值） | 样例 |
|---|---:|---:|---:|---:|---|---|
| `ContentLicense` | 1700 | 0.00% | 0 | 12 | — | `CC BY-SA 4.0` |
| `CreationDate` | 1700 | 0.00% | 0 | 23 | — | `2022-06-22T01:22:50.597` |
| `Id` | 1700 | 0.00% | 0 | 4 | 1 / 1922 | `1` |
| `PostId` | 1700 | 0.00% | 0 | 4 | 2 / 1931 | `2` |
| `Score` | 1700 | 0.00% | 0 | 1 | 0 / 9 | `2` |
| `Text` | 1700 | 0.00% | 0 | 600 | — | `Interesting to know dolphins have *names*.` |
| `UserDisplayName` | 65 | 96.18% | 0 | 8 | — | `` |
| `UserId` | 1635 | 3.82% | 0 | 4 | -1 / 4819 | `2` |

### 3.1 日期范围（UTC）
| 属性 | 最小值 | 最大值 | 非法日期 |
|---|---|---|---:|
| `CreationDate` | 2022-06-22T01:22:50.597000+00:00 | 2026-03-10T15:54:27.203000+00:00 | 0 |
### 3.2 三行样例
| 属性 | 样例 1 | 样例 2 | 样例 3 |
|---|---|---|---|
| `Id` | `1` | `2` | `3` |
| `PostId` | `2` | `13` | `7` |
| `Score` | `2` | `1` | `2` |
| `Text` | `Interesting to know dolphins have *names*.` | `Very interesting. In the poster I could not find how did they determine the sound intensity threshold to get the bandwidth. I.e. which intensities were not coun……` | `Having a calibrated microphone is the key here. Calibration means that you know what voltage level (or digital level) you will get out of a microphone for a spe……` |
| `CreationDate` | `2022-06-22T01:22:50.597` | `2022-06-22T13:33:19.590` | `2022-06-22T13:57:32.293` |
| `UserId` | `2` | `49` | `92` |
| `ContentLicense` | `CC BY-SA 4.0` | `CC BY-SA 4.0` | `CC BY-SA 4.0` |

## 3. `PostHistory.xml` 字段剖析
行数 **4,688**；字段 **10** 个；主键重复行 **0** 个。
| 属性 | 出现行数 | 缺失率 | 空串 | 最大长度 | 最小 / 最大（数值） | 样例 |
|---|---:|---:|---:|---:|---|---|
| `Comment` | 1472 | 68.60% | 0 | 300 | — | `` |
| `ContentLicense` | 4496 | 4.10% | 0 | 12 | — | `CC BY-SA 4.0` |
| `CreationDate` | 4688 | 0.00% | 0 | 23 | — | `2022-06-22T01:17:59.667` |
| `Id` | 4688 | 0.00% | 0 | 4 | 6 / 7328 | `6` |
| `PostHistoryTypeId` | 4688 | 0.00% | 0 | 2 | 1 / 52 | `2` |
| `PostId` | 4688 | 0.00% | 0 | 4 | 2 / 1934 | `2` |
| `RevisionGUID` | 4688 | 0.00% | 0 | 36 | — | `6a9800ca-99c4-4563-8af5-4c69fe623899` |
| `Text` | 4382 | 6.53% | 36 | 25265 | — | `[This fascinating article in Science](https://www.science.org/content/……` |
| `UserDisplayName` | 83 | 98.23% | 0 | 8 | — | `` |
| `UserId` | 4440 | 5.29% | 0 | 4 | -1 / 4923 | `33` |

### 3.1 日期范围（UTC）
| 属性 | 最小值 | 最大值 | 非法日期 |
|---|---|---|---:|
| `CreationDate` | 2022-06-22T01:17:59.667000+00:00 | 2026-03-31T11:34:54.967000+00:00 | 0 |
### 3.2 三行样例
| 属性 | 样例 1 | 样例 2 | 样例 3 |
|---|---|---|---|
| `Id` | `6` | `8` | `9` |
| `PostHistoryTypeId` | `2` | `1` | `3` |
| `PostId` | `2` | `2` | `2` |
| `RevisionGUID` | `6a9800ca-99c4-4563-8af5-4c69fe623899` | `6a9800ca-99c4-4563-8af5-4c69fe623899` | `6a9800ca-99c4-4563-8af5-4c69fe623899` |
| `CreationDate` | `2022-06-22T01:17:59.667` | `2022-06-22T01:17:59.667` | `2022-06-22T01:17:59.667` |
| `UserId` | `33` | `33` | `33` |
| `Text` | `[This fascinating article in Science](https://www.science.org/content/article/dolphins-can-call-each-other-not-name-whistle) says that each dolphin has it&#x27;s own……` | `How many names can a dolphin remember?` | `&lt;dolphins&gt;&lt;whistles&gt;` |
| `ContentLicense` | `CC BY-SA 4.0` | `CC BY-SA 4.0` | `CC BY-SA 4.0` |

## 3. `PostLinks.xml` 字段剖析
行数 **112**；字段 **5** 个；主键重复行 **0** 个。
| 属性 | 出现行数 | 缺失率 | 空串 | 最大长度 | 最小 / 最大（数值） | 样例 |
|---|---:|---:|---:|---:|---|---|
| `CreationDate` | 112 | 0.00% | 0 | 23 | — | `2022-06-23T09:13:38.450` |
| `Id` | 112 | 0.00% | 0 | 5 | 5 / 18791 | `5` |
| `LinkTypeId` | 112 | 0.00% | 0 | 1 | 1 / 3 | `1` |
| `PostId` | 112 | 0.00% | 0 | 4 | 4 / 1918 | `4` |
| `RelatedPostId` | 112 | 0.00% | 0 | 4 | 3 / 1765 | `3` |

### 3.1 日期范围（UTC）
| 属性 | 最小值 | 最大值 | 非法日期 |
|---|---|---|---:|
| `CreationDate` | 2022-06-23T09:13:38.450000+00:00 | 2026-01-29T07:49:39.867000+00:00 | 0 |
### 3.2 三行样例
| 属性 | 样例 1 | 样例 2 | 样例 3 |
|---|---|---|---|
| `Id` | `5` | `22` | `31` |
| `CreationDate` | `2022-06-23T09:13:38.450` | `2022-06-27T11:28:19.523` | `2022-06-27T18:33:01.317` |
| `PostId` | `4` | `72` | `74` |
| `RelatedPostId` | `3` | `32` | `72` |
| `LinkTypeId` | `1` | `1` | `1` |

## 3. `Tags.xml` 字段剖析
行数 **206**；字段 **5** 个；主键重复行 **0** 个。
| 属性 | 出现行数 | 缺失率 | 空串 | 最大长度 | 最小 / 最大（数值） | 样例 |
|---|---:|---:|---:|---:|---|---|
| `Count` | 206 | 0.00% | 0 | 2 | 1 / 69 | `4` |
| `ExcerptPostId` | 18 | 91.26% | 0 | 4 | 207 / 1719 | `207` |
| `Id` | 206 | 0.00% | 0 | 3 | 1 / 478 | `1` |
| `TagName` | 206 | 0.00% | 0 | 26 | — | `bats` |
| `WikiPostId` | 18 | 91.26% | 0 | 4 | 206 / 1718 | `206` |

### 3.1 日期范围（UTC）
| 属性 | 最小值 | 最大值 | 非法日期 |
|---|---|---|---:|
| — | — | — | 0 |
### 3.2 三行样例
| 属性 | 样例 1 | 样例 2 | 样例 3 |
|---|---|---|---|
| `Id` | `1` | `2` | `3` |
| `TagName` | `bats` | `echolocation` | `dolphins` |
| `Count` | `4` | `15` | `7` |

## 4. 主键、重复与负 Id
| 文件 | 行数 | 不同 Id | 重复 Id 数 | 负 Id 字段 |
|---|---:|---:|---:|---|
| `Posts.xml` | 1,859 | 1,859 | 0 | `LastEditorUserId`×22, `OwnerUserId`×18 |
| `Comments.xml` | 1,700 | 1,700 | 0 | `UserId`×8 |
| `PostHistory.xml` | 4,688 | 4,688 | 0 | `UserId`×149 |
| `PostLinks.xml` | 112 | 112 | 0 | 无 |
| `Tags.xml` | 206 | 206 | 0 | 无 |
`RevisionGUID` 不是主键：同一 GUID 可对应多条 `PostHistory` 事件。本数据共有 803 个 GUID 出现多次（总行数 4,688，不同 GUID 3,291）。因此不建立 `UNIQUE(revision_guid)`。

## 5. 隐含外键与孤儿统计
| 子表.列 | 父表 | 有值行数 | 父表中找不到的行数 | 孤儿率 |
|---|---|---:|---:|---:|
| `posts.owner_user_id` | `users.id` | 1,814 | 0 | 0.00% |
| `posts.last_editor_user_id` | `users.id` | 763 | 0 | 0.00% |
| `posts.parent_id` | `posts.id` | 1,228 | 0 | 0.00% |
| `posts.accepted_answer_id` | `posts.id` | 227 | 0 | 0.00% |
| `comments.post_id` | `posts.id` | 1,700 | 0 | 0.00% |
| `comments.user_id` | `users.id` | 1,635 | 0 | 0.00% |
| `post_history.post_id` | `posts.id` | 4,688 | 0 | 0.00% |
| `post_history.user_id` | `users.id` | 4,440 | 0 | 0.00% |
| `post_links.post_id` | `posts.id` | 112 | 0 | 0.00% |
| `post_links.related_post_id` | `posts.id` | 112 | 0 | 0.00% |
| `tags.excerpt_post_id` | `posts.id` | 18 | 0 | 0.00% |
| `tags.wiki_post_id` | `posts.id` | 18 | 0 | 0.00% |
说明：上表的“孤儿”只表示父表中找不到同 Id 的行。对 `owner_user_id` / `last_editor_user_id` / `user_id` 而言，源 schema 允许被删除用户或 -1 哨兵；是否保留该行、置 NULL、弱化外键还是建哨兵用户，须按评审 §5 记录到 `docs/decisions.md`，本报告不代为决定。

## 6. 枚举取值与查找表缺口
| 来源属性 | 不同取值 | 实际取值（次数） |
|---|---:|---|
| `Posts.xml.PostTypeId` | 5 | `2`(1228), `1`(583), `4`(18), `5`(18), `6`(12) |
| `PostHistory.xml.PostHistoryTypeId` | 18 | `2`(1859), `5`(1082), `1`(619), `3`(583), `4`(137), `24`(111), `6`(104), `50`(63), `52`(54), `16`(24), `33`(11), `12`(10), `13`(10), `10`(8), `34`(7), `14`(4), `8`(1), `15`(1) |
| `PostLinks.xml.LinkTypeId` | 2 | `1`(111), `3`(1) |
查找表 XML 缺失，无法做“定义 vs 使用”对账。A 的种子表将覆盖实测取值，并补充随包 schema 文档中的官方名称；`history_types` 需覆盖上表全部历史类型 Id。名称来源为随包 `sede-and-data-dump-schema.md`，不是凭记忆生成。

## 7. Tags 专项
| 检查项 | 结果 |
|---|---|
| Tags.xml 行数 / 不同 TagName | 206 / 206 |
| Tags.xml 重复 TagName | 0 |
| 带 Tags 的 Posts | 583 |
| 编码分布（angle / pipe） | 583 / 0 |
| 标签标记总数 / 去重标签数 | 1,596 / 206 |
| Posts 用到但 Tags.xml 没有（标签名孤儿） | 0 |
| Tags.xml 有但 Posts 未使用 | 0 |
| Tags.Count 与拆分频次不一致 | 0 |
| TagName 前后空白 | 0 |
| 空 TagName | 0 |
| 仅大小写不同的标签组 | 0 |
`Tags.TagName` 唯一性应按**区分大小写**的 `UNIQUE(tag_name)` 实现。本数据发现 0 组仅大小写不同的名字；不能为了“看起来一样”做 lower() 归一化，否则会把原数据中不同的标签误合并。若某站点确有仅大小写不同的标签，应保留原样，并在数据质量报告中单独记录。

## 8. ContentLicense 分布
| 取值 | 行数 | 说明 |
|---|---:|---|
| `CC BY-SA 4.0` | 8,055 | 内容许可 |
| `NULL` | 192 | 源属性缺失按 NULL |
`content_license` 必须覆盖 `posts`、`comments`、`post_history` 三处引用；PostHistory 的缺失许可保留 NULL，不用空串或默认值替代。

## 9. 采纳引用与历史快照专项
| 检查项 | 数量 |
|---|---:|
| 带 AcceptedAnswerId 的问题 | 227 |
| AcceptedAnswerId 目标不存在 | 0 |
| AcceptedAnswerId 目标 PostTypeId=2 | 227 |
| AcceptedAnswerId 目标 parent_id=问题 id | 227 |
- Posts：有 OwnerDisplayName 45 行、缺 OwnerUserId 45 行；两者不必然一一对应，需查看原始行，不能把显示名反推成 user id。
- Comments：有 UserDisplayName 65 行、缺 UserId 65 行。
- PostHistory：有 UserDisplayName 83 行、缺 UserId 248 行。

## 10. 仍需小组确认的决策
1. 22 张基线（8 核心 + post_tag + content_license + 5 种子查找 + C 的 7 派生），审核/公告 5 张作为可选扩展；确认后同步两份 Word 方案与生成脚本。
2. 四处“内容表 → users”的外键与 `010 → 020` 执行顺序冲突：010 执行时 B 的 `users` 尚未创建。建议把跨域外键放到 B 建完 users 之后的集成脚本，或明确由 B 的 020 收口；不得在 A 的 010 里重建 users。
3. 孤儿策略：本报告只量化，不删除任何源行；按评审 §5 记录“保留 / 置 NULL / 弱化 / 哨兵”选择。

## 11. 对应交付物
- 字段映射与完整字典：[`docs/data_dictionary_content.md`](../data_dictionary_content.md)
- 建表脚本：[`sql/010_content_schema.sql`](../../sql/010_content_schema.sql)
- 概念模型与规范化：[`docs/design_notes.md`](../design_notes.md)
