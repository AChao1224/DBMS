# 数据版本记录（T6，已下载并校验）

- 维护：B（下载、SHA256、文件/行数核对）；C 已用同一份数据完成 C1 剖析。
- 记录日期：2026-12-31
- 状态：**已下载、SHA256 校验通过、已解压**；正式验收是否必须使用 Archive.org 官方原包待小组确认。

## 1. 本次使用的数据

| 项目 | 值 |
|---|---|
| 站点 | `bioacoustics.stackexchange.com`（Stack Exchange · Bioacoustics） |
| 数据截至 | 2026-03-31 |
| 数据集 | `flymin/stackexchange_20260331`（Hugging Face 社区镜像，Stack Exchange data dump 社区版） |
| 数据集 revision | `0965a54ad5f70f5cca3a63512dfd0e530527b8b8`（C 在 2026-12-31 查询） |
| 下载入口 | <https://hf-mirror.com/datasets/flymin/stackexchange_20260331/resolve/main/bioacoustics.stackexchange.com.7z> |
| 数据集主页 | <https://huggingface.co/datasets/flymin/stackexchange_20260331> |
| 压缩包大小 | 1,893,635 字节（约 1.81 MiB） |
| 压缩包 SHA256 | `8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000` |
| 本地压缩包 | `data/bioacoustics.stackexchange.com.7z`（不入 Git） |
| 解压目录 | `data/bioacoustics.stackexchange.com/`（不入 Git） |

说明：本机访问 `archive.org` / `huggingface.co` 超时，实际通过 `hf-mirror.com` 下载该社区镜像；它是非官方 Archive.org 原包的社区替代。若课程要求必须使用 Archive.org 官方原包，需要重新下载、核对 SHA256 和文件清单（尤其 Tags 编码），并更新本文件。

## 2. 解压后的文件（实测）

共 10 个文件：8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`。

| 文件 | 字节数 | `<row>` 行数 | 说明 |
|---|---:|---:|---|
| `Posts.xml` | 2,688,920 | 1,859 | 问题 / 回答 / 其他帖子 |
| `Users.xml` | 1,749,435 | 3,874 | 用户 |
| `Comments.xml` | 598,780 | 1,700 | 评论 |
| `Votes.xml` | 977,903 | 11,069 | 投票 |
| `Badges.xml` | 531,041 | 4,786 | 徽章 |
| `PostHistory.xml` | 4,408,526 | 4,688 | 修订历史 |
| `PostLinks.xml` | 12,404 | 112 | 相关 / 重复链接 |
| `Tags.xml` | 11,507 | 206 | 标签 |
| `license.txt` | 1,782 | — | CC BY-SA 许可说明 |
| `sede-and-data-dump-schema.md` | 26,439 | — | 随包官方 schema 文档 |

**没有** `PostTypes.xml`、`LinkTypes.xml`、`HistoryTypes.xml`、`VoteTypes.xml`、`CloseReasonTypes.xml`、`PostNotices.xml`、`PostNoticeTypes.xml`、`ReviewTasks.xml`、`ReviewTaskTypes.xml`、`ReviewTaskResults.xml`。

## 3. 对表数口径的影响

- 实测只有 8 个核心 XML，没有查找表/审核公告 XML。因此按 **22 张基线**：8 张核心表 + `post_tag` + `content_license` + 5 张种子化查找表 + 7 张派生/治理表。
- 审核/公告 5 张表无来源，不建；若换用包含这些文件的 dump，再扩展至 27 张。
- 类型查找表由核心文件的类型 ID + 随包 `sede-and-data-dump-schema.md` 中的名称种子化；`close_reason_types` 是否保留由 A/B 决定。
- **Tags 编码**：实测 `Posts.Tags` 为 `<tag1><tag2>`（583 个带 Tags 的帖子全部是 angle 格式），不是旧文档的 `tag1|tag2`。B 的 `post_tag` 拆分/导入器必须同时兼容两种格式（见 `docs/decisions.md` D-014，C 分支已记录）。
- 该站点只有约 1.86k 帖子、3.87k 用户，适合开发/验证和 C1 剖析；性能实验（B5 的 EXPLAIN 对比）数据量偏小，最终是否换一个中等站点或明确写成“样本案例分析”需小组决定。

## 4. 复现步骤

```powershell
# 1. 下载
curl.exe -L -o data/bioacoustics.stackexchange.com.7z `
  "https://hf-mirror.com/datasets/flymin/stackexchange_20260331/resolve/main/bioacoustics.stackexchange.com.7z"

# 2. 校验（应与上面的 SHA256 一致）
Get-FileHash -Algorithm SHA256 data/bioacoustics.stackexchange.com.7z

# 3. 解压（本机使用 D:/tools/7zr.exe）
& 'D:\tools\7zr.exe' x data/bioacoustics.stackexchange.com.7z -odata/bioacoustics.stackexchange.com

# 4. 用 B 的 T6 骨架检查文件
python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com --dry-run
```

## 5. 许可与使用范围

- Stack Exchange 内容按 CC BY-SA 系列许可；本 dump 随包 `license.txt` 指向 CC BY-SA 4.0。报告/页面需注明来源并保留许可说明。
- 个人资料（`AboutMe`、`Location`、`WebsiteURL`、`EmailHash`、`LastAccessDate` 等）只用于本地课程研究，不对外传播原始数据，不尝试重识别。
- `license.txt` 和 `sede-and-data-dump-schema.md` 保留在本地解压目录，不随 Git 提交；Git 只记录本文件中的元数据与结论。

## 6. 与团队其他分支的关系

- C 的 `c-deliver` 分支已基于同一站点完成 C1 真实剖析：`docs/profiling/generated/bioacoustics.stackexchange.com.md`，以及 `lookups.md`、`derived_inputs.md`。
- C 的 `docs/decisions.md` 已记录 D-014（Tags 编码）、D-011（站点/版本）等；合并时以该分支的真实数据结论为准，并保留 B 的 SHA256/文件清单核对。
