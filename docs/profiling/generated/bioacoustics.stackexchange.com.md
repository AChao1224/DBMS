# C1 剖析报告：查找字典与派生输入

- 生成时间：2026-12-31 14:53:30
- 站点目录：`data\bioacoustics.stackexchange.com`
- 说明：由 `tools/profile_c_inputs.py` 生成；只读 XML、不连接数据库。
- 口径：公开 dump 的文件清单随版本而变；缺失文件以“实际清单”为准，不按 SEDE 全量 schema 推断。

## 1  文件清单

| 文件 | 是否存在 | 大小（字节） | 角色 |
|---|---:|---:|---|
| `Badges.xml` | 是 | 531041 | 核心 8 文件 |
| `CloseReasonTypes.xml` | 否 |  | 查找表 |
| `Comments.xml` | 是 | 598780 | 核心 8 文件 |
| `HistoryTypes.xml` | 否 |  | 查找表 |
| `LinkTypes.xml` | 否 |  | 查找表 |
| `PostHistory.xml` | 是 | 4408526 | 核心 8 文件 |
| `PostLinks.xml` | 是 | 12404 | 核心 8 文件 |
| `PostNoticeTypes.xml` | 否 |  | 查找表 |
| `PostNotices.xml` | 否 |  | 枚举来源 |
| `PostTypes.xml` | 否 |  | 查找表 |
| `Posts.xml` | 是 | 2688920 | 核心 8 文件 |
| `ReviewTaskTypes.xml` | 否 |  | 查找表 |
| `ReviewTasks.xml` | 否 |  | 枚举来源 |
| `Tags.xml` | 是 | 11507 | 核心 8 文件 |
| `Users.xml` | 是 | 1749435 | 核心 8 文件 |
| `VoteTypes.xml` | 否 |  | 查找表 |
| `Votes.xml` | 是 | 977903 | 核心 8 文件 |

实际找到 8 / 17 个候选文件；若核心文件缺失，A/B 的表建库与导入范围需同步缩减，C 的派生表只基于现存文件计算。

## 2  查找表剖析

| 查找表 | 存在 | 行数 | 字段 | 重复 ID 数 | 缺 Name 行数 | 解析错误 |
|---|---:|---:|---|---:|---:|---|
| `PostTypes.xml` | 否 | 0 | — |  |  |  |
| `LinkTypes.xml` | 否 | 0 | — |  |  |  |
| `HistoryTypes.xml` | 否 | 0 | — |  |  |  |
| `VoteTypes.xml` | 否 | 0 | — |  |  |  |
| `CloseReasonTypes.xml` | 否 | 0 | — |  |  |  |
| `PostNoticeTypes.xml` | 否 | 0 | — |  |  |  |
| `ReviewTaskTypes.xml` | 否 | 0 | — |  |  |  |

> 若上述文件在真实 dump 中不存在（评审提示可能只提供 8 个核心 XML），按 docs/decisions.md 的 D-001：查找表由核心文件枚举值 + 官方 schema 名称种子化，或保留为空字典并记录。

## 3  枚举引用与查找表对账

| 来源文件 | 属性 | 文件存在 | 行数 | 缺该属性行数 | 不同取值数 | 对账结果（查找表缺失时列实际取值） | 查找表定义但未用到 | 备注 |
|---|---|---|---:|---:|---:|---|---|---|
| `Posts.xml` | PostTypeId | 是 | 1859 | 0 | 5 | （查找表缺失，无法对账）实际取值：2(n=1228), 1(n=583), 4(n=18), 5(n=18), 6(n=12) | — | 缺少 `PostTypes.xml` |
| `PostHistory.xml` | PostHistoryTypeId | 是 | 4688 | 0 | 18 | （查找表缺失，无法对账）实际取值：2(n=1859), 5(n=1082), 1(n=619), 3(n=583), 4(n=137), 24(n=111), 6(n=104), 50(n=63), 52(n=54), 16(n=24), 33(n=11), 12(n=10), 13(n=10), 10(n=8), 34(n=7), 14(n=4), 15(n=1), 8(n=1) | — | 缺少 `HistoryTypes.xml` |
| `PostLinks.xml` | LinkTypeId | 是 | 112 | 0 | 2 | （查找表缺失，无法对账）实际取值：1(n=111), 3(n=1) | — | 缺少 `LinkTypes.xml` |
| `Votes.xml` | VoteTypeId | 是 | 11069 | 0 | 12 | （查找表缺失，无法对账）实际取值：2(n=10372), 1(n=228), 3(n=201), 16(n=105), 10(n=64), 15(n=59), 11(n=11), 12(n=11), 8(n=6), 9(n=6), 4(n=4), 5(n=2) | — | 缺少 `VoteTypes.xml` |
| `PostNotices.xml` | PostNoticeTypeId | 否 | | | | | | 跳过 |
| `ReviewTasks.xml` | ReviewTaskTypeId | 否 | | | | | | 跳过 |

说明：`CloseReasonTypes.xml` 在公开 dump 中可能没有对应的核心引用列（属于字典表），单独保留为字典；不作为枚举对账行。

## 4  ContentLicense 取值分布（派生输入：content_license）

| 文件 | 存在 | 行数 | 含 ContentLicense 属性的行 | 空值行 | 取值种数 | Top 取值（次数） |
|---|---:|---:|---:|---:|---:|---|
| `Posts.xml` | 是 | 1859 | 1859 | 0 | 1 | CC BY-SA 4.0 (1859) |
| `Comments.xml` | 是 | 1700 | 1700 | 0 | 1 | CC BY-SA 4.0 (1700) |
| `PostHistory.xml` | 是 | 4688 | 4496 | 0 | 1 | CC BY-SA 4.0 (4496) |

派生规则：三个文件的 ContentLicense 去重后写入 `content_license`；`Posts`、`Comments`、`PostHistory` 各自以外键引用。若某文件没有该属性，则其内容许可列按 NULL 处理并在字典中说明。

## 5  标签频次与问答输入（派生输入：tag_stats / tag_cooccurrence / user_activity_summary）

- Posts 行数：1859；问题：583；回答：1228；有问题采纳答案引用的问题：227
- 创建时间范围（按 ISO 字符串比较）：2022-06-22T01:17:59.667 ~ 2026-03-31T11:34:54.967
- 带 Tags 的帖子：583；空 Tags：0；标签标记总数：1596（去空后 1596）；不同标签：206
- Tags 编码（Posts.xml 中含 Tags 的帖子数）：angle=583；`angle` 表示 `<tag1><tag2>`，`pipe` 表示 `tag1|tag2`（兼容两种格式）

### 5.1 标签频次 Top-20
| 排名 | 标签 | 出现次数（问题数，按 Posts.Tags 统计） |
|---:|---|---:|
| 1 | pamguard | 69 |
| 2 | recording | 50 |
| 3 | analysis | 42 |
| 4 | soundtrap | 41 |
| 5 | r | 41 |
| 6 | pam | 35 |
| 7 | hydrophone | 30 |
| 8 | noise | 30 |
| 9 | soundscape | 28 |
| 10 | raven | 27 |
| 11 | equipment | 26 |
| 12 | calibration | 25 |
| 13 | microphone | 23 |
| 14 | fieldwork | 21 |
| 15 | hardware | 19 |
| 16 | machine-learning | 18 |
| 17 | bird | 18 |
| 18 | underwater | 17 |
| 19 | automated-detection | 17 |
| 20 | spectrogram | 17 |

> 说明：该统计来自 `Posts.Tags` 字符串拆分，不依赖 `Tags.xml` 的 `Count`；`Tags.Count` 与拆分结果不一致应写入数据质量记录（A/B 复核）。

### 5.2 按年份的问答数量（问题 / 回答 / 带 AcceptedAnswerId 的问题）
| 年份 | 问题 | 回答 | 带 AcceptedAnswerId 的问题 |
|---|---:|---:|---:|
| 2022 | 348 | 846 | 155 |
| 2023 | 111 | 191 | 32 |
| 2024 | 66 | 108 | 22 |
| 2025 | 48 | 74 | 17 |
| 2026 | 10 | 9 | 1 |

说明：带 AcceptedAnswerId 的问题总数 227 / 问题总数 583；该属性只表示源数据中存在采纳引用，是否指向同题回答由 B 的触发器与数据质量检查验证。

### 5.3 问题回答数分布（AnswerCount 属性，仅作派生输入观察）
| AnswerCount | 问题数 |
|---|---:|
| 0 | 41 |
| 1 | 201 |
| 2 | 183 |
| 3 | 84 |
| 4 | 33 |
| 5 | 18 |
| 6 | 8 |
| 7 | 5 |
| 8 | 2 |
| 9 | 1 |
| 10 | 1 |
| 11 | 1 |
| 12 | 4 |
| 13 | 1 |

> 注意：Posts.AnswerCount 是源数据计数，可能与被采纳/被删除的答案不一致；派生表 `tag_stats`、`user_activity_summary` 一律按实际行聚合，不采用源计数字段（除非 RQ 明确要求对比）。

### 5.4 标签名与 Tags.xml 对账（A/B 复核项）
- `Tags.xml`：206 行，206 个不同 TagName，重复 TagName 0 个，缺 TagName 或解析错误需看原始文件
- Posts.Tags 中用到、但 Tags.xml 未定义的标签：0 个
- Tags.xml 有、但 Posts.Tags 未使用的标签：0 个
- Tags.Count 与 Posts.Tags 拆分频次不一致：0 个

> 说明：`Tags.xml` 的 Count 可能包含已删除内容或历史口径，与当前 Posts.Tags 拆分频次不一致不等于错误；“标签名孤儿”（Posts 用到但 Tags.xml 无定义）应优先在 A/B 的数据质量报告中核实。

## 6  与 C 派生表的关系与后续动作

- **Tags 编码**：2026-03-31 社区镜像实测为 `<tag1><tag2>`（旧 dump / 旧文档为 `tag1|tag2`）；A/B 的 `post_tag` 拆分与 B 的导入器必须同时兼容两种格式（见 docs/decisions.md D-014）。
- `tag_stats` / `tag_cooccurrence` 的输入：`Posts`（post_type_id、score、creation_date）、`Tags`、`post_tag`（由 Posts.Tags 拆分）。
- `user_activity_summary` 的输入：`Users`、`Posts`、`Comments`、`Votes`、`Badges`。
- `content_license` 的输入：Posts/Comments/PostHistory 的 `ContentLicense`；若文件/属性缺失，按 NULL 处理。
- `analysis_job` / `analysis_result` / `import_batch` / `audit_log` 不来自 dump 值频次，由过程与 ETL 写入。
- 真实 dump 实测（bioacoustics，2026-03-31 社区镜像）：只有 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`，没有独立的查找表 / 审核公告 XML；查找表需 A/B 用官方 schema 名称 + 本报告的实际枚举值种子化。
- 待办：若改用其他站点或官方 archive.org 版本，先在真实 dump 目录上重跑本工具，并核对文件清单与 Tags 编码；把生成的报告替换/补充 `docs/profiling/lookups.md` 与 `docs/profiling/derived_inputs.md` 的结论。

