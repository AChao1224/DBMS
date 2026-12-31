# B：B6 在 PostgreSQL 16 上的复跑验证

- 日期：2026-12-31
- 执行人：B
- 数据：C 的 `c-b6` 分支（基于 `main`），合并前在临时 worktree 中执行
- 环境：Windows + PostgreSQL 16.10 便携版（端口 5432）
- 测试库：`sedb_c_test`（合成夹具；`run_c_local.sh` 会清空该库 public schema）
- 命令：`bash tests/fixtures/run_c_local.sh sedb_c_test`
- 结果：**exit 0**；脚本输出 `C/B6 local SQL validation passed`

## 验证内容

1. 基表占位与合成样例（按 B2 真实 `users` 字段）
2. `sql/030_derived_governance_schema.sql`
3. `sql/050_views_query.sql`（4 个查询视图）
4. `sql/060_procedures.sql`（4 个过程 + `fn_orphan_report`）
5. `sql/070_triggers.sql`（2 个业务触发器）
6. `sql/080_security.sql`（按真实 users 字段修正）
7. `tests/security_tests.sql`
8. `tests/b6_objects_tests.sql`
9. 刷新过程 + RQ1–RQ3

## 关键输出

- `ALL SECURITY TESTS PASSED`
- `ALL B6 TESTS PASSED`
- `PASS: 6 视图 / 4 过程 / 3 触发器 / 1 函数（+ 支撑函数）存在；例程均为 SECURITY DEFINER`
- `PASS: 4 个查询视图行数正确；无敏感列；采纳答案摘要正确；导入质检 rejected_pct 正确`
- `PASS: 三个刷新过程重复执行结果一致；tag_stats / tag_cooccurrence / user_activity_summary`
- `PASS: sp_run_analysis 的 RQ1/RQ2/RQ3/ADHOC/失败任务行为符合约定`
- `PASS: 其他问题的回答被 trg_accept_answer_check 拒绝`
- `PASS: trg_tag_stats_inc 在 post_tag 增删后按标签重算 tag_stats`
- `PASS: fn_orphan_report 能统计 votes.post_id 孤儿`

## 说明

- 这是**合成夹具**上的 PG16 复跑，不是 A 的正式 `010` + B 的正式 `020` + 真实 bioacoustics 数据入库后的最终验证；真实数据仍需 B4 ETL 完成后重跑。
- C 原验证环境为 WSL PostgreSQL 14.25；本次在 Windows PostgreSQL 16.10 上确认 B6/安全测试通过。
- 本次复跑后已把 `c-b6` 合入 `main`（合并提交 `f51ed5a`）。
