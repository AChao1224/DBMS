# C1 剖析：派生输入清单与统计口径 —— 真实数据结果

- owner：C；任务：C1
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`docs/data.md`）
- 完整报告：`docs/profiling/generated/bioacoustics.stackexchange.com.md`
- 状态：**已完成（该站点该版本）**；C2 的派生表公式、C3 的分析 SQL 口径以此为准；真实入库结果待 B 的 ETL

## 1  派生输入与真实统计

| 派生对象 | 来源 / 口径 | 本次真实数据 |
|---|---|---|
| `content_license` | Posts / Comments / PostHistory 的 `ContentLicense` 去重 | 3 个文件全部出现且只有 **CC BY-SA 4.0**；Posts 1,859/1,859 行、Comments 1,700/1,700 行带该属性；PostHistory 4,496/4,688 行带该属性（192 行无该属性→按 NULL 处理） |
| `tag_stats` | `tags` × `post_tag` × `posts(post_type_id, score, creation_date)` | 标签 206 个；583 个带标签帖子（全部 PostTypeId=1）、1,596 个标签标记；Top 标签见 §3；`tag_stats` 行数应为 206（零帖子标签若存在则计 0） |
| `tag_cooccurrence` | `post_tag` 自连接，`tag_a_id < tag_b_id`，`count(*)` | 工具未直接算共现对（由 B 的 `sp_refresh_tag_cooccurrence` 入库时计算）；可预期的共现来源是 583 个问题的 1,596 个标签标记 |
| `user_activity_summary` | users 左表 + posts / comments / votes / badges | `Users.xml` **3,874** 行；零活跃用户数需入库后统计（工具不做 SQL 级聚合） |
| `analysis_job` / `analysis_result` | 过程写入 | 不来自 dump 值频次 |
| `import_batch` | ETL 写入 | 不来自 dump 值频次；按 `docs/derived_design.md` 2.6 的字段记录 |
| `audit_log` | `trg_users_audit` 等写入 | 不来自 dump 值频次 |

### 1.1 帖子与时间

| 指标 | 实测值 |
|---|---:|
| `Posts` 行数 | 1,859 |
| 问题（PostTypeId=1） | 583 |
| 回答（PostTypeId=2） | 1,228 |
| 其他类型（4 / 5 / 6） | 48（18 / 18 / 12） |
| 带 `AcceptedAnswerId` 的问题 | 227 / 583（38.94%） |
| 创建时间范围 | 2022-06-22T01:17:59.667 ~ 2026-03-31T11:34:54.967（UTC） |

按年份的问答数（来自报告 §5.2）：

| 年份 | 问题 | 回答 | 带 AcceptedAnswerId 的问题 |
|---:|---:|---:|---:|
| 2022 | 348 | 846 | 155 |
| 2023 | 111 | 191 | 32 |
| 2024 | 66 | 108 | 22 |
| 2025 | 48 | 74 | 17 |
| 2026 | 10 | 9 | 1 |

`Posts.AnswerCount` 分布（源字段，仅作对照）：0 分 41 题、1 分 201 题、2 分 183 题、3 分 84 题、4 分 33 题、5 分 18 题、6 分 8 题、7 分 5 题、8 分 2 题、9–11 分各 1 题、12 分 4 题、13 分 1 题（合计 583 个问题）。派生表不采用源 `AnswerCount`，一律按实际入库的回答行聚合。

### 1.2 标签

| 指标 | 实测值 |
|---|---:|
| 带 Tags 的帖子 | 583（全部为问题） |
| 空 Tags | 0 |
| 标签标记总数 | 1,596 |
| 不同标签 | 206 |
| Tags 编码 | `angle` = 583 帖；`pipe` = 0 帖；`plain` = 0 帖 |
| `Tags.xml` | 206 行 / 206 个不同 TagName / 重复 0 |
| Posts 用到但 Tags.xml 无定义 | 0 个 |
| Tags.xml 有但 Posts.Tags 未使用 | 0 个 |
| `Tags.Count` 与拆分频次不一致 | 0 / 206 |

**Tags 编码说明（重要）**：真实数据中 `Posts.Tags` 形如 `<pamguard><pamguard-viewer-mode>`（每个标签用 `<...>` 包裹、无分隔符），而非旧文档/旧 dump 的 `pamguard|pamguard-viewer-mode`。`tools/profile_c_inputs.py` 已同时支持两种格式（D-014）；B 的 `post_tag` 拆分与导入器必须同步支持；否则会把整个字符串当成一个标签名（本次工具在修复前就复现了这个问题）。

**Top 20 标签（按 Posts.Tags 拆分频次）**：

| 排名 | 标签 | 次数 | 排名 | 标签 | 次数 |
|---:|---|---:|---:|---|---:|
| 1 | pamguard | 69 | 11 | equipment | 26 |
| 2 | recording | 50 | 12 | calibration | 25 |
| 3 | analysis | 42 | 13 | microphone | 23 |
| 4 | soundtrap | 41 | 14 | fieldwork | 21 |
| 5 | r | 41 | 15 | hardware | 19 |
| 6 | pam | 35 | 16 | machine-learning | 18 |
| 7 | hydrophone | 30 | 17 | bird | 18 |
| 8 | noise | 30 | 18 | underwater | 17 |
| 9 | soundscape | 28 | 19 | automated-detection | 17 |
| 10 | raven | 27 | 20 | spectrogram | 17 |

## 2  C1 剖析工具实际给出的输入统计

| 工具报告章节 | 提供的数 | 用到的派生 / 分析 |
|---|---|---|
| §1 文件清单 | 候选文件是否存在、大小 | 判断可建表范围（A/B 基线） |
| §2 查找表剖析 | 行数、字段、重复 ID、缺 Name、ID→Name | 查找表种子与字典（本次全部缺失→A/B 种子化） |
| §3 枚举对账 | 每个枚举属性：行数、缺属性、不同取值数、实际取值；有查找表时给出缺失/未用 | A/B 种子与导入校验 |
| §4 ContentLicense | 三个内容表的取值种数、空值/缺属性行 | `content_license` 表内容与三处外键 |
| §5 标签/问答 | `Posts` 行数、问题/回答、带 `AcceptedAnswerId` 的问题、`Tags` 频次、按年问题/回答/采纳引用、`AnswerCount` 分布、Tags 编码、Tags.xml 对账 | `tag_stats` / `tag_cooccurrence` 的输入规模预估；RQ1–RQ3 的合理性检查 |

## 3  统计口径（针对真实数据更新）

1. **问题 / 回答 / 其他**：问题 = `PostTypeId=1`，回答 = `PostTypeId=2`，其他（4/5/6）既不计入问题也不计入回答；它们若带标签仍会进入 `tag_stats.post_count` 与 `tag_cooccurrence`（本数据其他类型不带 Tags）；
2. **标签拆分**：同时支持 `<tag1><tag2>` 与 `tag1|tag2`；去首尾空格、空片段跳过；大小写原样保留；标签名解析后与 `Tags.xml` 对账（本次 0 差异）；
3. **源计数不采信**：`Posts.AnswerCount` 等源字段与重算差异由 A/B 记录；派生表按实际行聚合；
4. **时间**：`timestamptz` UTC；“按年”统计用 `AT TIME ZONE 'UTC'`；
5. **许可**：三个内容表都含 `ContentLicense`；PostHistory 192 行无该属性→NULL，并在数据字典中说明；
6. **用户活跃**：以 `users` 为左表（含零活跃用户）；`owner_user_id` 为 NULL 的帖子不归属任何用户；孤儿引用不进派生统计；
7. **共现**：所有 `post_tag` 行都参与（不限定 post_type）；标签对无序去重；次数 = 同时带两标签的帖子数。

## 4  仍需 B 的 ETL 入库后才能得到的数

工具只读 XML，不做 SQL 聚合；以下需导入后在数据库中验证：

- `tag_stats` 206 行的 `question_count / answer_count / post_count / score_sum / avg_score / last_post_date` 与从核心表重算一致；
- `tag_cooccurrence` 的实际对数与 Top 共现对（本次数据 583 问题、1,596 标签标记）；
- `user_activity_summary` 3,874 行中零活跃用户比例、各计数与徽章/投票/评论聚合一致；
- `Posts.AnswerCount` 与按实际回答行重算的差异比例；
- `Posts.AcceptedAnswerId` 是否都指向同题回答（B 的触发器/数据质量检查）。

## 5  与 A/B 的接口 / 待办

- **A**：`post_tag` 的拆分规则写入数据字典/ER：兼容 `<tag1><tag2>` 与 `tag1|tag2`；`content_license` 覆盖 Posts/Comments/PostHistory；`Users` 字段以真实 Users.xml 为准（C 的抽样见 `docs/data.md` 与 `docs/security.md`）；
- **B**：导入器必须支持两种 Tags 编码；ContentLicense 缺属性行按 NULL；`post_type_id` 4/5/6 的查找表种子由 A 提供；导入后运行 `sp_refresh_*` 并回填本节 §4 的真实数；
- **C**：C2/C3 的 SQL 已按本文件口径实现；C1 在换用其他站点/官方 Archive.org 包时，重跑 `tools/profile_c_inputs.py` 并更新本文件与 `lookups.md`。
