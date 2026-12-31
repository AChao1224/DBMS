# C3 研究问题分析 SQL：样例结果（docs/analysis_results.md）

- owner：C；任务：C3
- 文件：`analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`
- 状态：**SQL 已实现并在本地合成样例上验证**；真实 dump 已取得（bioacoustics，2026-03-31 社区镜像），但尚未由 B 的 ETL 导入 A/B 正式表结构，故本文件仍为合成样例结果；真实 RQ 结果待导入后重跑（D-011 / D-015）
- 环境：WSL Ubuntu 22.04 + PostgreSQL 14.25，合成夹具 `tests/fixtures/c_base_stub.sql`
- 数据说明：**以下数字全部来自合成样例（5 用户、5 标签、5 问题、5 回答、11 条 post_tag、10 条投票等），不是真实 Stack Exchange 数据，不能作为研究结论引用**。真实数据到位后的更新方式见文末。

## 运行方式

```sql
-- 先执行刷新过程（C 在 060 实现；B6 已由 C 接管）
CALL sp_refresh_tag_stats();
CALL sp_refresh_tag_cooccurrence();
CALL sp_refresh_user_activity();

-- 以 analyst_ro 身份运行（或数据库所有者）
SET ROLE analyst_ro;
\i analysis/RQ1_tag_cooccurrence.sql
\i analysis/RQ2_answer_quality.sql
\i analysis/RQ3_user_growth.sql
```

本地完整输出见 `docs/test-results/c-local-validation.log` 第 63–139 行。

## RQ1  技术主题演化与标签共现（样例）

**标签热度（Top 5，样例仅 5 个标签）**

| tag_name | post_count | question_count | answer_count | avg_score | last_post_date |
|---|---:|---:|---:|---:|---|
| python | 3 | 3 | 0 | 10.00 | 2024-06-01 |
| sql | 3 | 3 | 0 | 5.67 | 2024-02-20 |
| database | 2 | 2 | 0 | 6.50 | 2024-02-20 |
| performance | 2 | 2 | 0 | 4.50 | 2024-06-01 |
| pandas | 1 | 1 | 0 | 20.00 | 2023-03-05 |

**标签共现（阈值 ≥ 2）**：`sql — database` 出现 2 次（样例中其余标签对均 < 2 次，被阈值过滤）。

**Top 10 标签的年度问题数（节选）**

| tag_name | year | question_count |
|---|---|---:|
| python | 2021 / 2023 / 2024 | 各 1 |
| sql | 2021 / 2022 / 2024 | 各 1 |
| database | 2022 / 2024 | 各 1 |
| pandas | 2023 | 1 |
| performance | 2024 | 2 |

> 在合成数据上验证了：`tag_stats` / `tag_cooccurrence` 可重算；年度趋势通过 `post_tag` 与 `posts.creation_date` 联表，按 UTC 年归一。真实数据上拟观察：热门标签对数量、冷门标签长尾、年度上升/下降标签。

## RQ2  回答质量与采纳行为（样例）

**问题回答数分桶：采纳率与平均得分**

| answer_bucket | questions | accepted_questions | acceptance_rate_pct | avg_score |
|---|---:|---:|---:|---:|
| 0 | 1 | 0 | 0.00 | 3.00 |
| 1-2 | 4 | 4 | 100.00 | 10.00 |

**被采纳 vs 非采纳回答：得分与投票**

| is_accepted | answers | avg_score | avg_upvotes | avg_downvotes |
|---|---:|---:|---:|---:|
| false | 1 | 5.00 | 1.00 | 1.00 |
| true | 4 | 11.75 | 0.75 | 0.00 |

**被采纳回答是否最高分（并列第一算最高分）**：4 个被采纳回答全部为最高分（`accepted_is_top_scored = true`）。

> 在合成数据上验证了 `VoteTypeId` 的 2/3 口径（UpMod / DownMod）、`accepted_answer_id` 的采纳口径，以及窗口函数 `rank()` 的并列处理。真实数据上可进一步观察：接受率与回答数关系、被采纳答案得分分布、最高分与采纳不一致的比例。

## RQ3  用户成长与社区参与（样例）

**按注册年份的平均贡献**

| join_year | users | avg_questions | avg_answers | avg_badges |
|---:|---:|---:|---:|---:|
| 2019 | 1 | 0.00 | 3.00 | 1.00 |
| 2020 | 1 | 2.00 | 0.00 | 2.00 |
| 2021 | 1 | 2.00 | 2.00 | 1.00 |
| 2023 | 1 | 1.00 | 0.00 | 0.00 |
| 2024 | 1 | 0.00 | 0.00 | 0.00 |

**声望分段与平均贡献**

| reputation_bucket | users | avg_questions | avg_answers | avg_badges |
|---|---:|---:|---:|---:|
| <100 | 2 | 0.50 | 0.00 | 0.00 |
| 100-999 | 2 | 2.00 | 1.00 | 1.50 |
| 1k-5k | 1 | 0.00 | 3.00 | 1.00 |

**徽章分段与平均发帖（仅统计至少发过一帖的用户）**

| badge_bucket | users | avg_posts | avg_answers |
|---|---:|---:|---:|
| 0 | 1 | 1.00 | 0.00 |
| 1-2 | 3 | 3.00 | 1.67 |

**高贡献用户样例（按回答数、问题数、声望排序；只展示公开字段）**：103 carol（3 回答）、102 bob（2 问题 / 2 回答）、101 alice（2 问题）、104 dave（1 问题）。

> 在合成数据上验证了 `v_users_public` 与 `user_activity_summary` 的关联、零活跃用户处理（`eve` 在 2024 年组中计入用户数但贡献为 0）、声望/徽章分段。真实数据上拟观察：新老用户贡献差异、声望与活跃的关系、徽章与回答量的相关性。

## 结果留存的约定

- 三个 `analysis/RQ*.sql` 目前是只读查询脚本，每条 `SELECT` 对应一个结果集；将其批量入库时，按 `docs/derived_design.md` 2.4 / 2.5 的约定写入 `analysis_job` 与 `analysis_result`（一行结果一条 `payload`，键 = SELECT 列名，`row_no` 从 1 递增）；
- 建议由 B 的 `sp_run_analysis(...)`（`SECURITY DEFINER`）承载“创建任务—执行 SQL—写结果—更新状态”，或由 C 在后续任务中加一个薄的包装过程；`requested_by` 使用 `session_user`；
- 结果中的用户字段只允许 `v_users_public` 公开列；禁止写真实 Users 敏感列 `about_me`、`location`、`website_url`、`last_access_date`、`account_id`（本数据集无 `email_hash` / `profile_image_url`，D-016）。另：B2 实测 `Votes.UserId` 仅 8 行有值（D-017），RQ3 的 `vote_given_count` 在真实数据上会很弱，须在报告 limitation 中说明。

## 待办（真实数据到位后）

- [ ] 在真实 dump 上执行刷新过程，再运行三个 SQL；
- [ ] 把本文件的“样例”替换为真实结果（或另建 `analysis_results_real.md` 并保留本文件为合成验证）；
- [ ] 评估执行计划与耗时，必要时把发现交给 B 调整索引（例如 `post_tag`、`votes`、`posts`）；
- [ ] 对 RQ 结果作一段面向课程报告的解释（每个 RQ 2–3 条发现 + 局限）；
- [ ] 按 D-006 确认后的 RQ 分工，把对应文件移交给 A / B；C 保留汇总与 `analysis_result` 的约定。
