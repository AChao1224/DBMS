# 从零重建记录（B7）

- owner：B
- 日期：2026-12-31
- 环境：Windows + PostgreSQL 16.10（`D:/tools/postgresql-16.10/pgsql`）
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像
- 源包 SHA-256：`8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000`

## 1  新建数据库

```powershell
$env:PGPASSWORD = ...
& 'D:\tools\postgresql-16.10\pgsql\bin\dropdb.exe' --if-exists sedb_rebuild_test
& 'D:\tools\postgresql-16.10\pgsql\bin\createdb.exe' sedb_rebuild_test
```

## 2  建库（单命令复跑）

```powershell
cd <repo>
& 'D:\tools\postgresql-16.10\pgsql\bin\psql.exe' -d sedb_rebuild_test -f .\sql\run_all.sql
```

`sql/run_all.sql` 的实际顺序：

```text
005_staging
010_content_schema
020_users_review_schema
015_content_user_fks
030_derived_governance_schema
040_indexes
050_views_query
060_procedures
070_triggers
080_security
```

`025_votes_post_fk_not_valid.sql` 不在 `run_all` 中：它必须在真实数据导入后执行，否则 242 个历史孤儿票会被 NOT VALID FK 拦截。ETL 末尾会自动执行等价逻辑。

## 3  导入

```powershell
$env:SEDB_DSN = 'postgresql://sedb:<password>@localhost:5432/sedb_rebuild_test'
python etl/import_dump.py `
  --site-dir data/bioacoustics.stackexchange.com `
  --dsn $env:SEDB_DSN `
  --dump-release 2026-03-31 `
  --source-sha256 8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000
```

结果：

```text
files=8; post_tag=1596; rows_read=28294; rows_loaded=28294;
rows_rejected=0; elapsed=1.42s
```

## 4  重建后验证

| 检查 | 结果 |
|---|---|
| 核心表行数 | Users 3,874 / Posts 1,859 / Comments 1,700 / Votes 11,069 / Badges 4,786 / PostHistory 4,688 / PostLinks 112 / Tags 206；`post_tag` 1,596 |
| `verify_counts.sql` | ALL COUNT CHECKS PASSED |
| `verify_constraints.sql` | ALL CONSTRAINT CHECKS PASSED |
| `tests/security_tests.sql` | ALL SECURITY TESTS PASSED |
| `tests/smoke_web.py` | ALL WEB SMOKE TESTS PASSED（26 个对象；users/audit_log 被拒绝） |
| `import_batch` | 1 个 succeeded 批次；rows_read/loaded=28,294；rejected=0 |

## 5  备注

- 本次重建与 `sedb_b4_test` 的第一轮全链路结果一致；可重复执行。
- 站点很小（1.86k 帖子）；重建耗时约 1.4–2.4 秒，不能外推到大型站点。
- `040_indexes.sql` 的 EXPLAIN 对比见 `docs/performance.md`。
- 旧库 `sedb_b4_test` 仍保留开发期失败批次记录；重建库 `sedb_rebuild_test` 是干净成功批次。
