# 决策记录（docs/decisions.md）

- 维护人：A（本文件原定由 A 维护）；当前 C 分支在实现 C 任务时先记录“实现口径”，待 A 复核后继续维护。
- 状态取值：`已定` / `C 已按此实现（待确认）` / `待定`
- 依据：`docs/review/plan-alignment-review.md`、`docs/derived_design.md`、`docs/security.md`
- 说明：标“待确认”的条目在小组确认前先按当前实现推进；确认后请把状态改为“已定”，并同步相关文档 / 生成脚本 / README。

| 编号 | 日期 | 事项 | 当前结论 / 实现 | 状态 | 影响范围 |
|---|---|---|---|---|---|
| D-001 | 2026-12-31 | 表数基线（评审 §1） | 先按 **22 张基线** 实现：8 张核心 XML 表 + `post_tag` + `content_license` + `post_types` / `link_types` / `history_types` / `vote_types` / `close_reason_types` + C 的 7 张派生/治理表；审核/公告 5 张表作为可选扩展，文件存在再加 | C 已按此实现；2026-12-31 真实 dump（bioacoustics）实测：仅 8 核心 XML + `license.txt` + `sede-and-data-dump-schema.md`，无查找表/审核文件，查找表须种子化（待 A/B 确认） | C 的 `030` / `080`、前端、派生设计文档；`docs/data.md` |
| D-002 | 2026-12-31 | 脚本编号（评审 §2） | 统一采用分工方案 / README 的 `005–080`；C 使用 `sql/030_derived_governance_schema.sql`、`sql/080_security.sql` | C 已按此实现（待 B 对齐 `run_all.sql`） | `sql/`、README、报告 |
| D-003 | 2026-12-31 | `web_ro` 权限与前端口径（评审 §3 方案 A） | `web_ro` 只读非敏感基表；`users` 通过 `v_users_public`、`audit_log` 通过 `v_audit_public` 展示；前端动态列出“当前账号可 SELECT 的表/视图”，不硬编码表名 | C 已按此实现（待确认） | `080_security.sql`、`web/`、`docs/security.md`、`docs/frontend.md` |
| D-004 | 2026-12-31 | 对象总账（评审 §4） | 计划总账保持：视图 5（B 的 4 + `v_users_public`）、过程 4（B）、触发器 3（B 的 2 + `trg_users_audit`）、函数 1（B 的 `fn_orphan_report`）。C 为实现“审计日志脱敏展示”新增 `v_audit_public`，故**视图暂为 6**；`users_audit_fn` 是触发器的支撑函数，不计入上述“1 函数”总账 | C 部分实现；新增视图待确认；B 部分待联调 | 报告对象清单、`080`、验收表 |
| D-005 | 2026-12-31 | 孤儿策略（评审 §5） | C 不改变核心表行；派生表只基于“已入库核心行”聚合；不采用 `Posts.AnswerCount` 等源计数字段做派生统计；孤儿最终策略由 A/B 决定 | C 已按此实现；策略本身待定 | C 的派生过程约定、分析 SQL |
| D-006 | 2026-12-31 | RQ 分工（评审 §7） | 原 C3 仍由 C 实现 RQ1–RQ3 三个分析文件；评审建议 RQ1→A、RQ2→B、RQ3→C，若采纳可直接移交文件，C 保留派生层与 `analysis_result` | 待确认 | `analysis/` |
| D-007 | 2026-12-31 | DBMS 与本地验证环境 | 目标 PostgreSQL 16；本次在 WSL Ubuntu 22.04 + PostgreSQL 14.25 上用合成样例数据完成 C 脚本/安全/前端/分析 SQL 的本地验证；C1 已用真实 dump（bioacoustics）完成，C2–C5 的真实入库验证仍需 A/B 正式脚本 | C 已记录；合并前需 PG16 + A/B 正式脚本复跑 | 测试记录、集成分工 |
| D-008 | 2026-12-31 | 敏感字段与审计触发器 | 审计列：`about_me`、`location`、`website_url`、`email_hash`、`profile_image_url`、`last_access_date`；`users.account_id` 不进入 `v_users_public`；触发器 `trg_users_audit` 只记录 `changed_columns` 与 `session_user`，不记录值；若 B 的 `users` 列名不同需同步 080 | C 已实现；`age` 等字段是否纳入待 A/B 确认 | `080`、`docs/security.md` |
| D-009 | 2026-12-31 | C 派生层局部索引 | `030` 内包含：`tag_cooccurrence(tag_b_id, tag_a_id)`、`import_batch(started_at DESC)`、`import_batch(batch_name, started_at DESC)`、`analysis_job(rq_code, created_at DESC)`、`audit_log(occurred_at DESC)`；B 的 `040_indexes.sql` 不需要重复创建同名索引 | C 已实现；请 B 知悉 | `030`、B 的 `040` |
| D-010 | 2026-12-31 | 与 B 的接口约定 | ① `import_batch` 字段按 `030` 定义写入；② `sp_refresh_tag_stats`、`sp_refresh_tag_cooccurrence`、`sp_refresh_user_activity`、`sp_run_analysis` 需以 `SECURITY DEFINER` 实现（080 只授 EXECUTE，不授派生表写权限），`sp_run_analysis` 的 `requested_by` 写 `session_user`；③ B 的 4 个视图不得暴露 `users` 敏感列；④ `fn_orphan_report` 可选但建议保留 | 待 B 确认 / 联调 | `060_procedures.sql`、`050_views_query.sql`、`080` |
| D-011 | 2026-12-31 | C1 真实 dump 剖析 | 通过 `hf-mirror.com` 下载并剖析真实站点 `bioacoustics.stackexchange.com`（`flymin/stackexchange_20260331` 社区镜像，数据截至 2026-03-31；压缩包 SHA-256 `8cfd761b…57000`）；实测 8 核心 XML + 2 辅助文件，无查找表/审核 XML；真实报告见 `docs/profiling/generated/bioacoustics.stackexchange.com.md` | **C1 已完成（bioacoustics，该版本）**；若换站点/官方包需重跑 | `docs/profiling/`、`docs/data.md` |
| D-012 | 2026-12-31 | 前端“所有表”口径 | 在全部 A/B 基线对象存在时，`web_ro` 可见 **26 个对象**：20 张基表（不含 `users`、`audit_log`）+ 6 个视图（B 的 4 个 + `v_users_public`、`v_audit_public`）；`users` 与 `audit_log` 的基表不出现在页面中，由脱敏视图替代；`web_ro` 应仅用于前端只读连接 | C 已实现并本地验证 | `web/`、`docs/frontend.md` |
| D-013 | 2026-12-31 | `tag_stats.avg_score` 生成列 | `tag_stats.avg_score` 为 `GENERATED ALWAYS AS ... STORED` 列（由 `score_sum / post_count` 生成）；B 的过程/触发器不得向该列写入，只维护 `question_count` / `answer_count` / `post_count` / `score_sum` / `last_post_date` | C 已实现 | B 的刷新过程与触发器 |
| D-014 | 2026-12-31 | **Tags 编码差异（真实数据新发现）** | 2026-03-31 社区镜像实测：`Posts.Tags` 为 `<tag1><tag2>`（583/583 个带 Tags 的帖子），旧文档/旧 dump 为 `tag1|tag2`。**A 的数据字典/ER 与 B 的 `post_tag` 拆分/导入器必须同时兼容两种格式**；C1 工具已修正并支持两种格式 | 需立即同步 A/B | `docs/data.md`、`docs/profiling/*`、B 的 ETL / 拆分逻辑 |
| D-015 | 2026-12-31 | 数据来源与版本 | 因本机无法访问 archive.org / huggingface.co，改用 `hf-mirror.com` 上的 `flymin/stackexchange_20260331` 社区镜像（非官方 Archive.org 原包；README 称其为官方 archive.org release 的非官方替代，数据截至 2026-03-31）；站点 `bioacoustics.stackexchange.com` 作为开发/验证用样本；原始数据不入 Git，见 `docs/data.md` | C1 已使用；最终站点/版本与是否必须官方包待小组确认 | 报告范围与数据来源章节、B 的导入范围 |

| D-016 | 2026-12-31 | Users 实际字段与审计触发器（B2） | 真实 `Users.xml` 字段：Id、Reputation、CreationDate、DisplayName、LastAccessDate、Views、UpVotes、DownVotes、AccountId、AboutMe、Location、WebsiteUrl；无 EmailHash/ProfileImageUrl/Age。`users.account_id` 3,874 个值、无重复、无空值、可建 UK；`Id=-1`/`AccountId=-1` 为 Community。C 的 `trg_users_audit` 的 `UPDATE OF` 与触发器体引用 email_hash/profile_image_url，必须删除或改为实际列；`v_users_public` 当前只选公开列 | B 已发现；待 A/C 确认并修改 080 | `sql/020`、`080`、`docs/security.md`、`docs/decisions.md`、`docs/profiling/user_interaction.md` |
| D-017 | 2026-12-31 | Votes.UserId 稀疏（B2） | `Votes.xml` 11,069 行中仅 8 行有 `UserId`（6 个 BountyStart、2 个 Favorite），其余 11,061 行为 NULL；`BountyAmount` 9 行（50×8、25×1）。`votes.user_id` 可建可空 FK；C 的 `user_activity_summary.vote_given_count` 与 RQ3 用户投票行为会非常弱，需调整 RQ3 口径或改用含 UserId 的官方 dump | B 已发现；待 A/C 确认 | `050/060/080`、`analysis/RQ3`、`docs/analysis_results.md` |
| D-018 | 2026-12-31 | Votes.PostId 孤儿与候选唯一键（B2） | `Votes.PostId` 有 242 行（2.2%）不在 `Posts.xml`（DownMod 117、Deletion 63、ApprovedByCommunity 24、UpMod 21、Spam 11、Offensive 4、Undeletion 1、Accepted 1）；需在隔离/置 NULL/保留+NOT VALID/弱引用中定策略。`badges(user_id,name,date)` 19 组/49 行重复，不建 UK；`votes(post_id,user_id,vote_type_id)` 8 行非空无重复但不可作业务 UK；`badges.user_id`/`votes.user_id` 孤儿 0 | B 已发现；孤儿策略待 A/B 定 | `sql/020`、`sql/040`、ETL、`tests/verify_*`、`docs/profiling/user_interaction.md` |

## 待跟进

1. A/B 确认 D-001、D-003、D-004、D-006、D-010，并由 A 决定是否把 22 张基线、6 视图等口径改入两份 docx 与生成脚本（评审第 8 节）。
2. B 的 `050` / `060` / `070` 合入后，用真实脚本重跑 `tests/security_tests.sql` 与 `web/` 冒烟测试。
3. C1 已用 bioacoustics（2026-03-31 社区镜像）完成并回填 `docs/profiling/lookups.md`、`derived_inputs.md`；若改用其他站点/官方 Archive.org 包，重跑 `tools/profile_c_inputs.py` 并更新结论（尤其先核对 Tags 编码）。
4. RQ 分工（D-006）确认后，更新本文件与各成员任务表；三个分析文件无需修改即可移交。
