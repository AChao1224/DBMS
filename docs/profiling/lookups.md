# C1 剖析：查找字典（查找表 / 枚举）—— 真实数据结果

- owner：C；任务：C1
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像 dump（详见 `docs/data.md`）
- 完整自动报告：`docs/profiling/generated/bioacoustics.stackexchange.com.md`
- 工具：`tools/profile_c_inputs.py`（只读 XML、不连库）
- 状态：**已完成（该站点该版本）**；若最终改用其他站点或官方 Archive.org 包，需重跑工具核对

## 0  结论摘要

1. **真实 dump 只有 8 个核心 XML**（`Badges`、`Comments`、`PostHistory`、`PostLinks`、`Posts`、`Tags`、`Users`、`Votes`），另附 `license.txt` 和 `sede-and-data-dump-schema.md`；**没有任何查找表 XML**（`PostTypes`、`LinkTypes`、`HistoryTypes`、`VoteTypes`、`CloseReasonTypes`、`PostNoticeTypes`、`ReviewTaskTypes` 均不存在），也没有 `PostNotices`、`ReviewTasks`、`ReviewTaskResults`。
   → 评审建议被证实：**22 张基线**（8 核心 + `post_tag` + `content_license` + 5 张种子化查找表 + C 的 7 张派生/治理表）；审核/公告 5 张表不建。查找表必须由 A/B 用“官方 schema 名称 + 核心文件实际枚举值”种子化。
2. **枚举实际取值**（A/B 种子化清单，报告 §3）：`PostTypeId` 实际出现 5 个值；`PostHistoryTypeId` 18 个值；`LinkTypeId` 2 个值；`VoteTypeId` 12 个值（见第 2 节）。
3. **`Tags.xml` 对账通过**：206 行、206 个不同 `TagName`、无重复；`Posts.Tags` 拆分出的 206 个标签全部能在 `Tags.xml` 找到；`Tags.Count` 与拆分频次 206/206 一致（详见 `derived_inputs.md`）。
4. **Tags 编码是 `<tag1><tag2>`**（2026 社区版），不是旧文档的 `tag1|tag2`；583 个带 Tags 的帖子全部为该格式（D-014）。

## 1  实测文件清单

候选 17 个文件（核心 8 + 查找/审核 9）中实际找到 **8 个**：

| 类别 | 实测结果 |
|---|---|
| 核心 8 文件 | 全部存在：`Badges.xml`、`Comments.xml`、`PostHistory.xml`、`PostLinks.xml`、`Posts.xml`、`Tags.xml`、`Users.xml`、`Votes.xml` |
| 查找表文件 | 全部缺失：`PostTypes.xml`、`LinkTypes.xml`、`HistoryTypes.xml`、`VoteTypes.xml`、`CloseReasonTypes.xml`、`PostNoticeTypes.xml`、`ReviewTaskTypes.xml` |
| 审核/公告文件 | 全部缺失：`PostNotices.xml`、`ReviewTasks.xml`（以及 `ReviewTaskResults` 不存在） |
| 额外文件 | `license.txt`（CC BY-SA 说明）、`sede-and-data-dump-schema.md`（随包官方 schema 文档） |

> `Posts.xml` 行数 1,859（问题 583 / 回答 1,228 / 其他类型 48），`PostHistory` 4,688 行，`Votes` 11,069 行，`Users` 3,874 行，`Badges` 4,786 行，`Comments` 1,700 行，`PostLinks` 112 行，`Tags` 206 行。

## 2  枚举实际取值（A/B 种子化依据）

以下计数来自真实数据（`tools/profile_c_inputs.py` 输出的 §3）。查找表缺失，无法做“定义 vs 使用”对账；这些值就是核心文件中实际出现的集合，A/B 应以此 + `sede-and-data-dump-schema.md` 中的名称建立种子表。

| 来源 | 行数 | 缺属性行 | 不同取值 | 实际取值（次数） |
|---|---:|---:|---:|---|
| `Posts.PostTypeId` | 1,859 | 0 | 5 | `2`(1228), `1`(583), `4`(18), `5`(18), `6`(12) |
| `PostHistory.PostHistoryTypeId` | 4,688 | 0 | 18 | `2`(1859), `5`(1082), `1`(619), `3`(583), `4`(137), `24`(111), `6`(104), `50`(63), `52`(54), `16`(24), `33`(11), `12`(10), `13`(10), `10`(8), `34`(7), `14`(4), `15`(1), `8`(1) |
| `PostLinks.LinkTypeId` | 112 | 0 | 2 | `1`(111), `3`(1) |
| `Votes.VoteTypeId` | 11,069 | 0 | 12 | `2`(10372), `1`(228), `3`(201), `16`(105), `10`(64), `15`(59), `11`(11), `12`(11), `8`(6), `9`(6), `4`(4), `5`(2) |
| `PostNotices` / `ReviewTasks` | — | — | — | 文件不存在，跳过 |

说明与种子建议：

- **名称来源**：随包 `sede-and-data-dump-schema.md` 中列有 PostTypes / HistoryTypes / VoteTypes 等的枚举名称（例如 PostTypes：2=Answer、3=Orphaned tag wiki、4=Tag wiki excerpt、5=Tag wiki、6=Moderator nomination…；1=Question）。A/B 以该官方文档为名称来源，不要凭记忆编造；
- `PostTypeId` 除问题（1）与回答（2）外，还有 4 / 5 / 6（tag wiki excerpt / tag wiki / moderator nomination）。这会进入 A 的 `post_types` 种子和 B 的导入校验；本数据的 `Posts.Tags` 只出现在 583 个问题（PostTypeId=1）上，不带 Tags 的其他类型不影响 `tag_stats.question_count/answer_count`，但会计入 `tag_stats.post_count` 的“带标签帖子”口径（本数据中 0 个——因为其他类型没有 Tags）；
- `PostHistoryTypeId` 出现 50 / 52 等较新类型；A 的 `history_types` 种子需覆盖实际出现的 18 个 ID（至少覆盖已出现的值）；
- `VoteTypeId` 有 12 个取值（含 16）；B 的 `votes.vote_type_id` 外键需要 `vote_types` 覆盖这些 ID；
- `CloseReasonTypes` 无独立文件、无独立引用列（`PostHistory.Comment` 在类型 10.. 时按 schema 文档是 CloseReasonId）；是否种子化由 A/B 决定：建议按官方 schema 列出名称，作为可选的 `close_reason_types` 字典；不建则总数会从 22 减到 21（仍 ≥20，但需更新评审口径）；
- 审核/公告 5 张表：无文件，不建；若未来换用含这些文件的 dump，再扩展。

## 3  判定口径（对后续站点/版本的重跑检查）

| 检查 | 本次实测 | 判定 / 动作 |
|---|---|---|
| 8 核心 XML 齐全 | 齐全 | 通过 |
| 查找表 XML | 全部缺失 | 按 D-001：A/B 种子化；不得把查找表当现有文件导入 |
| 枚举取值 | 见上表 | A/B 种子表至少覆盖实际出现的 ID；名称取官方 schema |
| 标签名孤儿 | 0（Posts 与 Tags.xml 双向一致） | 通过；其他站点用工具 §5.4 复核 |
| `Tags.Count` vs 拆分频次 | 206/206 一致 | 通过；其他站点仍需复核 |
| CloseReasonTypes / 审核公告 | 无来源 | 不建审核表；`close_reason_types` 由 A/B 决定种子或省略 |

## 4  复现

```bash
python tools/profile_c_inputs.py \
  --site-dir data/bioacoustics.stackexchange.com \
  --top 20 \
  --out docs/profiling/generated/bioacoustics.stackexchange.com.md
```

下载与校验步骤见 `docs/data.md`。合成 XML 上的工具自测输出见 `docs/test-results/profile-tool-smoke.log`（仅验证工具）。

## 5  与 A/B 的接口

- **A**：更新数据字典与 `post_types` / `link_types` / `history_types` / `vote_types` / `close_reason_types` 种子；`post_types` 至少包含 1、2、4、5、6；`history_types` 至少包含上表 18 个 ID；`vote_types` 覆盖 12 个 ID；`close_reason_types` 决定是否保留；
- **B**：导入器校验枚举值是否都能在种子表中找到；若发现上表之外的值（换站点/换版本时），记录下来并通知 A；**`Posts.Tags` 必须同时兼容 `<tag1><tag2>` 与 `tag1|tag2`**（D-014），否则会把整串标签当作一个标签写入 `post_tag`（本次真实数据就踩到了这个坑，已修正工具）；
- **C**：`post_tag` 由 B 的 ETL 拆分；C 的派生层不再依赖原始 Tags 字符串；本文件结论用于 A/B 的种子与质量报告。
