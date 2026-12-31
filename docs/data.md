# 数据来源与版本记录（docs/data.md）

- 维护：B/A 负责数据版本；C 在实现 C1 时先补充本次实际使用的站点记录（A/B 可继续修订）。
- 记录日期：2026-12-31
- B T6 复核（2026-12-31）：按同一 URL 重新下载，SHA-256 与下表一致；`7zr` 解压得到 10 个文件；`python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com --dry-run` 确认 8 个核心 XML 齐全、无查找表/审核公告 XML。

## 1  本次实际使用的数据

| 项 | 内容 |
|---|---|
| 站点 | `bioacoustics.stackexchange.com`（Stack Exchange · Bioacoustics，真实站点） |
| 数据截至 | **2026-03-31**（社区版 dump） |
| 数据集 | `flymin/stackexchange_20260331`（Hugging Face 社区镜像，Stack Exchange data dump · community release） |
| 数据集 revision | `0965a54ad5f70f5cca3a63512dfd0e530527b8b8`（2026-12-31 查询 hf-mirror API 得到） |
| 下载入口（本次使用） | <https://hf-mirror.com/datasets/flymin/stackexchange_20260331/resolve/main/bioacoustics.stackexchange.com.7z> |
| 数据集主页（canonical） | <https://huggingface.co/datasets/flymin/stackexchange_20260331> |
| 原始压缩包大小 | 1,893,635 字节（约 1.81 MiB） |
| 原始压缩包 SHA-256 | `8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000` |
| 本地路径（不入 Git） | `data/bioacoustics.stackexchange.com.7z`；解压目录 `data/bioacoustics.stackexchange.com/` |

### 为什么用社区镜像而不是 Archive.org 官方页

1. 2026-12-31 在本机执行环境，`archive.org`、`huggingface.co` 均连接超时；`hf-mirror.com` 可访问。
2. 该数据集 README 明确说明：这是 Stack Exchange 数据的 **community release**，数据截至 2026-03-31，是“已停止的官方 Archive.org release”的非官方替代镜像；`windowsphone.stackexchange.com` 不包含在内（站点已关闭）。
3. 因此本仓库记录的是**社区镜像上的真实 Stack Exchange dump**，不是官方 Archive.org 原包。若课程验收要求必须来自官方 Archive.org，需要另行取得官方包并重新核对文件清单与 Tags 编码；结论（尤其 Tags 格式）不能直接假设一致。
4. 原始数据未进入 Git（`.gitignore` 已忽略 `data/` 与 `*.7z`）；可用上面的 URL + SHA-256 复核后重新下载。

## 2  压缩包内容（实测清单）

解压后共 10 个文件：**8 个核心内容 XML** + `license.txt` + `sede-and-data-dump-schema.md`。

| 文件 | 字节数 | `<row>` 行数 | 说明 |
|---|---:|---:|---|
| `Posts.xml` | 2,688,920 | 1,859 | 问题 / 回答 / 其他帖子（含 Tags、ContentLicense） |
| `Users.xml` | 1,749,435 | 3,874 | 用户与个人资料 |
| `Comments.xml` | 598,780 | 1,700 | 帖子评论 |
| `Votes.xml` | 977,903 | 11,069 | 投票 |
| `Badges.xml` | 531,041 | 4,786 | 用户徽章 |
| `PostHistory.xml` | 4,408,526 | 4,688 | 修订历史（其中 4,496 行带 ContentLicense） |
| `PostLinks.xml` | 12,404 | 112 | 相关 / 重复链接 |
| `Tags.xml` | 11,507 | 206 | 标签及 Count（206 行、206 个 TagName） |
| `license.txt` | 1,782 | — | CC BY-SA 许可说明 |
| `sede-and-data-dump-schema.md` | 26,439 | — | 官方 SEDE / Data Dump schema 文档（随包附带） |

**关键事实（证实评审意见）**：

- 没有 `PostTypes.xml`、`LinkTypes.xml`、`HistoryTypes.xml`、`VoteTypes.xml`、`CloseReasonTypes.xml`、`PostNotices.xml`、`PostNoticeTypes.xml`、`ReviewTasks.xml`、`ReviewTaskTypes.xml`、`ReviewTaskResults.xml` 等文件；
- 因此查找表需要 A/B 用“官方 schema 名称 + 核心文件实际枚举值”种子化（见 `docs/profiling/lookups.md`）；
- 审核/公告 5 张表在本题数据中无来源，按评审建议不建（或等文件存在再扩展）；
- 因此表数基线为 **22 张**：8 张核心 XML 表 + `post_tag` + `content_license` + 5 张种子化查找表 + C 的 7 张派生/治理表；
- **`Posts.Tags` 的编码是 `<tag1><tag2>`，不是旧文档的 `tag1|tag2`**（583 个带 Tags 的帖子全部是 angle 格式）。导入器与设计文档必须兼容两种格式（`docs/decisions.md` D-014）。

## 3  许可与归属

`license.txt`（随包）要点：

- Stack Exchange 站点内容按 **CC BY-SA** 系列许可（2.5 / 3.0 / 4.0）提供；本 dump 整体按 **CC BY-SA 4.0** 许可；
- 重新发布内容需要：注明来源 Stack Exchange 站点；直接链接到原问题；显示作者名并链接到原作者主页；不得使用 nofollow / 短链 / 重定向绕过；
- 课程内部研究与报告引用时应注明“数据来自 Stack Exchange Data Dump（bioacoustics 站点，2026-03-31 社区镜像）”，并保留许可说明；
- 个人资料（本数据集实际含 AboutMe、Location、WebsiteURL、LastAccessDate、AccountId；**不含** EmailHash / ProfileImageUrl / Age，见 B2 报告）只用于本地课程研究，不对外传播原始数据，不尝试重识别（与 `docs/security.md` 一致）。

> 说明：`license.txt` 与 `sede-and-data-dump-schema.md` 保留在本地解压目录中，不随 Git 提交；`docs/` 中记录了来源与许可要点。

## 4  复现步骤

```bash
# 1. 下载（约 1.9 MB）
curl -L -o data/bioacoustics.stackexchange.com.7z \
  "https://hf-mirror.com/datasets/flymin/stackexchange_20260331/resolve/main/bioacoustics.stackexchange.com.7z"

# 2. 校验（应与本文件记录的 SHA-256 一致）
sha256sum data/bioacoustics.stackexchange.com.7z

# 3. 解压（Windows 需安装 7-Zip；本机测试用 py7zr）
7z x data/bioacoustics.stackexchange.com.7z -odata/bioacoustics.stackexchange.com

# 4. 运行 C1 剖析
python tools/profile_c_inputs.py \
  --site-dir data/bioacoustics.stackexchange.com \
  --top 20 \
  --out docs/profiling/generated/bioacoustics.stackexchange.com.md
```

本机实际使用 `py7zr` 解压（`pip install py7zr`），命令与 7z 等价。

## 5  使用范围说明

- 该站点是**开发 / 验证用的小站点**（1.86k 帖子、3.87k 用户），不是 Stack Overflow 全量；适合 C1 剖析、C2 DDL 联调、C3 分析 SQL 语法/口径验证和 C5 前端展示。
- 最终报告若需要 Stack Overflow 级结论，应另取 `stackoverflow.com.7z`（较大）或明确写“以 bioacoustics 站点为样本的案例分析”；具体由小组决定并写入报告范围章节。
- 当前状态：C1 已基于该数据完成（`docs/profiling/generated/bioacoustics.stackexchange.com.md`）；C3 的真实结果与 C5 的真实页面数据仍需 B 的 ETL 将数据导入 A/B 正式表结构后得到（见 `docs/decisions.md` D-011）。
