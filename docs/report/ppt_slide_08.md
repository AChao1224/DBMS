# PPT 第 8 页内容——视图 / 过程 / 触发器：把派生、质检与安全闭环

- owner：刘子城；任务：视图、过程与触发器（2026-12-29 由刘子城接管）
- 状态：已定稿；最终 12 页统稿见仓库根目录 `StackExchange项目_答辩演示.pptx`（由刘子城统稿）
- 用途：12 页统稿 PPT 第 8 页；建议由刘子城主讲该页（约 60–75 秒）

## 页面标题

**视图、过程、触发器：让派生统计与约束“住在数据库里”**

副标题：全组对象总账 = **6 视图 + 4 过程 + 3 触发器 + 1 函数**（刘子城接管视图、过程与触发器后闭环）

## 页面要点（建议 3 列）

| 视图（4+2） | 过程 / 函数 | 触发器 |
|---|---|---|
| `v_question_detail`：问题 + 采纳答案摘要 | `sp_refresh_tag_stats` / `sp_refresh_tag_cooccurrence` / `sp_refresh_user_activity`：全量重算、幂等 | `trg_accept_answer_check`：采纳答案必须同题且是回答 |
| `v_tag_usage`：标签源计数 + 派生统计 | `sp_run_analysis`：建任务 → 写 `analysis_result` → 状态流转；RQ1/RQ2/RQ3 各一种结果集；失败保留 `failed` | `trg_tag_stats_inc`：`post_tag` 增删按标签重算，支持批量导入跳过 |
| `v_user_activity`：公开用户字段 + 活跃汇总 | `fn_orphan_report`：17 项隐含外键孤儿检查 | `trg_users_audit`（080）：只记录敏感列“变了哪些”，不记值 |
| `v_import_qc`：行数 / 拒收率（隐藏 note） | 5 个例程全部 `SECURITY DEFINER`，`PUBLIC` EXECUTE 已收回，按角色授权 | 真实 Users 无 `email_hash/profile_image_url`，已按用户互动域剖析的真实字段修正 |

底部一行硬证据：

> **验证**：`tests/b6_objects_tests.sql` 5 节在**真实 bioacoustics 数据**（张惜惟、殷启超、刘子城的正式脚本 + ETL 导入，独立库 `sedb_c_real`，PG14.25）上全部 PASS；`tests/security_tests.sql` 5 节、`tests/smoke_web.py` 18 项同库 PASS；PG16 上的 ETL 导入/security/RQ/web 与视图、过程与触发器合成夹具复跑由殷启超验证。存量孤儿 `votes.post_id = 242` 由 `fn_orphan_report` 如实报告（真实库 FK 阻止孤儿注入，故该注入用例 SKIP）。

## 建议口播（约 60 秒）

> “刘子城接管视图、过程与触发器后，把原来分散在殷启超/刘子城接口里的视图、过程和触发器补齐了。四个查询视图负责把常用查询封装成只读入口，并且不暴露 users 的敏感列；三个刷新过程都是可重复执行的，`tag_stats.avg_score` 是生成列，所以过程只维护分子分母，不会写错；`sp_run_analysis` 把分析任务和 `analysis_result` 串起来，失败任务也会保留 failed 状态。两个触发器分别守住‘采纳答案必须同题且是回答’和‘标签统计的增量维护’；第三个触发器 `trg_users_audit` 是 080 的安全审计，按真实 Users 字段删掉了不存在的列。对象总账现在是 6 视图 + 4 过程 + 3 触发器 + 1 函数；所有例程都收回了 PUBLIC 默认 EXECUTE，只按角色授权。这些在合成夹具和真实 bioacoustics 数据上都全部测过；真实数据上 ETL 导入也跑通了 security/RQ/web，唯一 SKIP 是库里已有外键阻止孤儿注入，而函数已经正确报告了 242 条存量孤儿。”

## 现场演示顺序（可选，30 秒）

```sql
-- 1) 刷新派生层，再跑一遍验证幂等
CALL sp_refresh_tag_stats();
CALL sp_refresh_tag_cooccurrence();
CALL sp_refresh_user_activity();

-- 2) 看视图（不暴露敏感列）
SELECT * FROM v_tag_usage LIMIT 5;
SELECT * FROM v_user_activity LIMIT 5;

-- 3) 分析任务（analyst_ro 可执行；任务与结果落库）
CALL sp_run_analysis('demo-rq1', 'RQ1', '{"top_n": 5}');
SELECT id, status, requested_by FROM analysis_job ORDER BY id DESC LIMIT 1;
SELECT row_no, payload FROM analysis_result ORDER BY id DESC LIMIT 3;

-- 4) 孤儿报告（只读质检）
SELECT source_table, source_column, orphan_rows
FROM fn_orphan_report() WHERE orphan_rows > 0;
```

## 备注（讲稿备查）

- 演示可用 `tests/fixtures/run_c_local.sh` 建好的夹具库或真实库 `sedb_c_real`（刘子城的 WSL PG14.25）；真实数据测试结论以 `c-real-b6.log` 为准，合成夹具只补充孤儿注入等边界；
- 关键设计取舍：为什么用触发器而不是外键（同题约束）；为什么要 `sedb.skip_tag_stats_trigger`（批量导入性能）；为什么 `avg_score` 用生成列（避免过程写平均分导致不一致）；
- 未决/边界：`fn_orphan_report` 在真实数据上报告 242 个 `votes.post_id` 历史孤儿（投票帖子孤儿处理）；`sp_run_analysis` 仅存每种 RQ 的代表性结果集；主库 `sedb` 的最终 G4 导入由殷启超/小组确认；
- 若被问“RQ3 投票指标”：用户互动域剖析发现 `Votes.UserId` 仅 8 行有值（6 BountyStart + 2 Favorite），故 RQ3 的 `vote_given_count` 在真实数据上会很弱，报告 limitation 已说明（投票用户字段稀疏）。
