# B4 联调记录：真实 bioacoustics 数据导入 PostgreSQL 16

- 日期：2026-12-31
- 执行人：B
- 环境：Windows + PostgreSQL 16.10 便携版（端口 5432）
- 测试库：`sedb_b4_test`（独立库，不污染空库 `sedb`）
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像
- 建库顺序：`005 → 010 → 020 → 015 → 030 → 050 → 060 → 070 → 080`
- 导入后脚本：`025_votes_post_fk_not_valid.sql`（ETL 自动执行等价逻辑）

## 1  建库

```text
005_staging.sql                    OK
010_content_schema.sql             OK
020_users_review_schema.sql        OK
015_content_user_fks.sql           OK
030_derived_governance_schema.sql  OK
050_views_query.sql                OK
060_procedures.sql                 OK
070_triggers.sql                   OK
080_security.sql                   OK
```

注：`080` 需要 `CREATEROLE`；本机 `sedb` 为 superuser，且角色创建使用 `IF NOT EXISTS`。

## 2  导入

```powershell
python etl/import_dump.py `
  --site-dir data/bioacoustics.stackexchange.com `
  --dsn $env:SEDB_DSN `
  --dump-release 2026-03-31 `
  --source-sha256 8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000
```

最终结果：

```text
files=8; post_tag=1596; rows_read=28294; rows_loaded=28294;
rows_rejected=0; elapsed=2.42s
```

导入过程中遇到并修复的两个问题：

1. `lxml.etree.iterparse` 不接受 `parser=` 参数；改为直接传入 `resolve_entities=False`、`no_network=True`、`load_dtd=False` 等安全选项。
2. 重跑时，`fk_votes_post`（NOT VALID）仍会检查新插入行，242 个历史孤儿票导致失败；修复为“重载前 DROP，导入后以 NOT VALID 重建”。

## 3  行数与批次

| 表 | 行数 |
|---|---:|
| users | 3,874 |
| posts | 1,859 |
| comments | 1,700 |
| votes | 11,069 |
| badges | 4,786 |
| post_history | 4,688 |
| post_links | 112 |
| tags | 206 |
| post_tag（派生） | 1,596 |

- 最新成功 `import_batch`：`rows_read=28,294`、`rows_loaded=28,294`、`rows_rejected=0`。
- 连续第二次导入后核心表行数不变；`post_tag` 仍为 1,596；`import_batch` 记录成功批次。
- `import_batch` 保留了两个开发期失败批次（iterparse 参数、FK 重跑），最新批次为 `succeeded`。

## 4  约束与孤儿

- `fk_votes_post` 存在且 `convalidated=false`（NOT VALID）。
- `votes.post_id` 历史孤儿：242（2.2%）；`votes.user_id` 为 NULL：11,061；`users.id=-1` Community 存在。
- `badges.user_id`、`votes.user_id` 孤儿：0。
- `users.account_id` 无重复。
- `verify_counts.sql`：**ALL COUNT CHECKS PASSED**。
- `verify_constraints.sql`：**ALL CONSTRAINT CHECKS PASSED**。

## 5  安全、RQ 与前端

- `tests/security_tests.sql`：**ALL SECURITY TESTS PASSED**（5 节）。
- RQ1–RQ3 以 `analyst_ro` 执行成功，返回真实 bioacoustics 结果（例如 RQ1 年度趋势 46 行、RQ2 回答数分桶 5 行、RQ3 注册年份 5 行）。
- 前端 `tests/smoke_web.py`：**ALL WEB SMOKE TESTS PASSED**（首页 26 个对象；`users`/`audit_log` 基表不可见；`v_users_public` 不含敏感列）。
- 派生层：`tag_stats` 206 行、`tag_cooccurrence` 1,273 行、`user_activity_summary` 3,874 行。
- 视图：`v_question_detail` 583 行、`v_tag_usage` 206 行、`v_user_activity` 3,874 行、`v_import_qc` 4 行。

## 6  已知限制

- 本次是**真实数据 + 合成夹具之外**的第一次全链路验证；C 的 `b6_objects_tests.sql` 仍主要是合成夹具断言，未在真实数据上重跑其全部固定期望。
- `votes.post_id` 的 242 个历史孤儿保留；`fn_orphan_report` 会持续报告，`VALIDATE CONSTRAINT` 前必须先清理/隔离。
- `Votes.UserId` 只有 8 行有值，RQ3 投票行为结论受数据限制（D-017）。
- 站点仅 1.86k 帖子；B5 的 EXPLAIN 对比可能需要补中等站点或写成样本案例分析。
- `040_indexes.sql` 尚未落地；当前测试未包含 B5 索引/性能。
