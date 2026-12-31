# C3 研究问题分析结果（真实数据：bioacoustics）

- owner：C；任务：C3
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（见 `docs/data.md`）
- 执行环境：WSL PostgreSQL 14.25 + A/B/C 正式脚本（`sql/run_all.sql`）+ B4 ETL 导入的真实数据（测试库 `sedb_c_real`）；B 已在 PostgreSQL 16.10 上独立验证过 ETL、安全、RQ 与前端
- 状态：**真实数据结果**（2026-12-31）；完整原始输出见 `docs/test-results/c-real-rq.log`
- SQL：`analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`
- 相关验证：`docs/test-results/c-real-data-validation.md`

## 运行方式

```sql
-- 导入完成后（B4 ETL 已自动调用刷新过程；也可手动执行）
CALL sp_refresh_tag_stats();
CALL sp_refresh_tag_cooccurrence();
CALL sp_refresh_user_activity();

-- 以 analyst_ro 身份运行；或由数据库所有者执行后只读查看
SET ROLE analyst_ro;
\i analysis/RQ1_tag_cooccurrence.sql
\i analysis/RQ2_answer_quality.sql
\i analysis/RQ3_user_growth.sql
```

真实数据规模：Posts 1,859（问题 583 / 回答 1,228）、Users 3,874、Comments 1,700、Votes 11,069、Badges 4,786、PostHistory 4,688、PostLinks 112、Tags 206；`post_tag` 1,596；派生层 `tag_stats` 206 行、`tag_cooccurrence` 1,273 行、`user_activity_summary` 3,874 行。数据时间范围约 2022-06-22 至 2026-03-31。

## RQ1  技术主题演化与标签共现

### 标签热度 Top 20（按带该标签的帖子数）

| 排名 | 标签 | 帖子数 | 问题数 | 平均分 |
|---:|---|---:|---:|---:|
| 1 | pamguard | 69 | 69 | 4.97 |
| 2 | recording | 50 | 50 | 8.82 |
| 3 | analysis | 42 | 42 | 8.86 |
| 4 | r | 41 | 41 | 6.15 |
| 5 | soundtrap | 41 | 41 | 5.51 |
| 6 | pam | 35 | 35 | 6.91 |
| 7 | hydrophone | 30 | 30 | 6.77 |
| 8 | noise | 30 | 30 | 9.70 |
| 9 | soundscape | 28 | 28 | 8.82 |
| 10 | raven | 27 | 27 | 4.48 |
| 11 | equipment | 26 | 26 | 6.50 |
| 12 | calibration | 25 | 25 | 9.68 |
| 13 | microphone | 23 | 23 | 7.13 |
| 14 | fieldwork | 21 | 21 | 7.71 |
| 15 | hardware | 19 | 19 | 9.05 |
| 16 | bird | 18 | 18 | 10.67 |
| 17 | machine-learning | 18 | 18 | 9.78 |
| 18 | automated-detection | 17 | 17 | 9.82 |
| 19 | spectrogram | 17 | 17 | 5.00 |
| 20 | underwater | 17 | 17 | 6.76 |

> `answer_count` 在本题数据中全为 0（标签只出现在问题帖上）；`last_post_date` 见 `c-real-rq.log`。

**共现对 Top 10（共同出现至少 2 次，节选）**

| tag_a | tag_b | 共现次数 |
|---|---|---:|
| r | spectrogram | 9 |
| recording | microphone | 9 |
| pamguard | echolocation-clicks | 8 |
| soundscape | analysis | 8 |
| hydrophone | equipment | 7 |
| localisation | array | 7 |
| machine-learning | classifier | 7 |
| pamguard | pamguard-viewer-mode | 7 |
| recording | equipment | 7 |
| recording | fieldwork | 7 |

### 年度趋势（Top 10 标签的年度问题数，节选）

| 标签 | 2022 | 2023 | 2024 | 2025 | 2026（至 3 月） |
|---|---:|---:|---:|---:|---:|
| pamguard | 25 | 21 | 11 | 8 | 4 |
| r | 15 | 15 | 5 | 5 | 1 |
| recording | 31 | 14 | 2 | 3 | — |
| analysis | 31 | 2 | 5 | 2 | 2 |
| raven | 6 | 7 | 8 | 4 | 2 |
| soundtrap | 15 | 11 | 9 | 5 | 1 |
| hydrophone | 14 | 6 | 6 | 4 | — |
| noise | 23 | 4 | 1 | 2 | — |
| pam | 21 | 5 | 4 | 4 | 1 |
| soundscape | 16 | 5 | 3 | 4 | — |

> “—”表示该标签在该年没有年度行（不是 0 的推断；年度结果只保留出现过的年份）。完整年度结果共 46 行（见 `c-real-rq.log`）。

**观察（仅描述，不作因果推断）**：站点主题高度集中在被动声学监测（pamguard、recording、hydrophone、soundscape、raven、soundtrap 等）；共现强对集中在工具—分析对象（如 r–spectrogram、recording–microphone、pamguard–echolocation-clicks）。数据为单一垂直站点、样本量小，标签热度不等于技术趋势的普遍结论。

## RQ2  回答质量与采纳行为

### 问题回答数分桶：采纳率与平均得分

| answer_bucket | questions | accepted_questions | acceptance_rate_pct | avg_score |
|---|---:|---:|---:|---:|
| 0 | 41 | 0 | 0.00 | 2.37 |
| 1-2 | 384 | 152 | 39.58 | 6.49 |
| 3-5 | 135 | 64 | 47.41 | 11.52 |
| 6-10 | 17 | 9 | 52.94 | 18.29 |
| 11+ | 6 | 2 | 33.33 | 28.17 |

- 回答数 1–10 的问题，采纳率随回答数增加而上升（39.58% → 47.41% → 52.94%）；11+ 仅 6 个问题，比例不稳；
- 问题 `AnswerCount` 采用源字段（可能与当前未删除的回答数略有差异）；`accepted_answer_id` 的合法性由 `trg_accept_answer_check` 保障，真实数据中 227 个采纳引用均指向同题回答（B4/A 已验证）。

### 被采纳 vs 未被采纳回答

| is_accepted | answers | avg_score | avg_upvotes | avg_downvotes |
|---|---:|---:|---:|---:|
| false | 1,001 | 4.22 | 4.25 | 0.04 |
| true | 227 | 6.27 | 6.29 | 0.02 |

- 被采纳回答的平均得分（6.27）与平均赞成票（6.29）高于未采纳回答（4.22 / 4.25），平均反对票也更低；
- 真实数据修复点：原先 `(a.id = q.accepted_answer_id)` 会把“问题没有采纳答案”的回答归为 NULL 组（684 行）；已改为 `(q.accepted_answer_id IS NOT NULL AND a.id = q.accepted_answer_id)`，现在只有 `true/false` 两组（合计 1,228 = 回答总数）。

### 被采纳回答是否最高分

| accepted_is_top_scored | accepted_answers |
|---|---:|
| true | 190 |
| false | 37 |

- 227 个采纳回答中 190 个（83.7%）是所在问题的最高分回答（并列第一均算最高分）；37 个不是。这为“采纳不仅看得分”的讨论提供了直接对比（37 个反例），但样本仅来自 bioacoustics 站点。

## RQ3  用户成长与社区参与

### 按注册年份的平均贡献

| join_year | users | avg_questions | avg_answers | avg_badges |
|---:|---:|---:|---:|---:|
| 2022 | 1,201 | 0.37 | 0.90 | 2.37 |
| 2023 | 652 | 0.09 | 0.12 | 0.98 |
| 2024 | 856 | 0.05 | 0.02 | 0.71 |
| 2025 | 967 | 0.02 | 0.01 | 0.59 |
| 2026 | 198 | 0.04 | 0.01 | 0.56 |

### 声望分段与平均贡献

| reputation_bucket | users | avg_questions | avg_answers | avg_badges |
|---|---:|---:|---:|---:|
| <100 | 3,341 | 0.05 | 0.03 | 0.70 |
| 100-999 | 510 | 0.38 | 0.73 | 3.26 |
| 1k-5k | 22 | 9.45 | 22.59 | 32.86 |
| 5k-20k | 1 | 0.00 | 221.00 | 47.00 |

### 徽章分段与平均发帖（至少发过一帖的用户）

| badge_bucket | users | avg_posts | avg_answers |
|---|---:|---:|---:|
| 0 | 11 | 1.00 | 0.64 |
| 1-2 | 168 | 1.12 | 0.47 |
| 3-9 | 153 | 2.41 | 1.39 |
| 10+ | 66 | 18.18 | 13.56 |

**观察**：注册越早的账号平均贡献越高（但其中包含资深用户与时间累积效应）；声望 1k 以上用户数量很少但平均回答数显著更高；徽章 10+ 的用户平均发帖 18.18、回答 13.56。用户样本共 3,874（含零活跃用户）。**投票行为指标很弱**：`Votes.UserId` 仅 8 行有值（6 BountyStart + 2 Favorite，D-017），`vote_given_count` 绝大多数为 0；报告限制中必须说明。高贡献用户榜单（RQ3 Q3.4）返回 20 行，因涉及真实用户名，本文不列名，仅保留聚合结果。

## 口径与局限

1. **单一垂直站点**（约 1.86k 帖子、3.87k 用户），所有结论仅适用于该样本；不能直接外推到 Stack Overflow；
2. 数据为 2026-03-31 社区镜像（数据边界可能略有出入，如 LastAccessDate 有晚于名称日期的记录，见 B2）；不是官方 Archive.org 原包（D-015）；
3. `Votes.UserId` 稀疏（仅 8 行有值），RQ3 的投票行为指标不可作为一般结论；`Votes.PostId` 有 242 个历史孤儿（保留 + NOT VALID FK，D-018）；
4. RQ1 的标签频次来自问题帖的 `Posts.Tags`（本数据标签只在问题上）；年度趋势按 UTC 取年份；
5. RQ2 的 `answer_bucket` 使用 `Posts.AnswerCount` 源字段；`is_accepted` 以 `accepted_answer_id` 为准，不依赖 Votes 中的 Accepted 类型；
6. 结果为描述性统计，不代表因果；样本小的分桶（6–10、11+、5k-20k）需谨慎解读。

## 本次真实数据验证的测试证据

- C 的 `tests/security_tests.sql`（5 节）、`tests/b6_objects_tests.sql`（5 节）在真实数据上全部通过；
- 前端 `tests/smoke_web.py`（18 项）在真实数据上全部通过；
- RQ2 的 `is_accepted` NULL 分组问题由本次真实数据暴露并修复；
- 完整日志：`docs/test-results/c-real-rq.log`、`c-real-b6.log`、`c-real-security.log`、`c-real-web-smoke.txt`、`c-real-etl.log`、`c-real-summary.log`；验证记录见 `docs/test-results/c-real-data-validation.md`。
- C2–C5 在合成夹具上的测试仍见 `docs/test-results/c-local-validation.md`（用于验证逻辑边界与权限，不代表真实统计）。
