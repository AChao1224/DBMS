# ETL 说明（B4）

- owner：B
- 任务：B4（`005_staging.sql` + `etl/import_dump.py`）
- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（见 `docs/data.md`）
- 环境：Windows + PostgreSQL 16.10；本机开发库 `sedb`，联调库 `sedb_b4_test`
- ETL CLI：`etl/import_dump.py` v1.0.0

## 1  前提与执行顺序

正式建库顺序（当前）：

```text
005_staging
010_content_schema            (A)
020_users_review_schema       (B)
015_content_user_fks          (A；必须在 020 之后)
030_derived_governance_schema (C)
040_indexes                   (B5；已实现，见 docs/performance.md)
050_views_query               (C, B6)
060_procedures                (C, B6)
070_triggers                  (C, B6)
080_security                  (C；需要 CREATEROLE)
```

`025_votes_post_fk_not_valid.sql` 是**导入后**脚本，不放入建库顺序；ETL 在 `votes` 导入完成后自动执行等价的 NOT VALID 外键创建，并在重跑前删除旧 FK 以便重新装载 242 个历史孤儿票。

## 2  运行命令

> **运行账号要求**：ETL 全量重载会执行 `TRUNCATE ... CASCADE`，并在重跑前后 DROP/ADD `fk_votes_post`，因此需要核心表的 TRUNCATE 权限与表所有权（或超级用户）。`docs/security.md` 中的 `etl_writer` 角色只具备 DML 与刷新过程权限，不能单独完成全量重载；这一点是有意的最小权限划分，不是权限缺失 bug。

```powershell
# 环境变量（本机 .env 中已有，密码不入库）
# SEDB_DSN=postgresql://sedb:<password>@localhost:5432/sedb_b4_test

python etl/import_dump.py `
  --site-dir data/bioacoustics.stackexchange.com `
  --dsn $env:SEDB_DSN `
  --dump-release 2026-03-31 `
  --source-sha256 8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000
```

只检查目录、不连库：

```powershell
python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com --dry-run
```

## 3  导入流程

1. 在 `import_batch` 写入 `running` 行（批次名、站点、dump 版本、SHA256）；
2. 数据事务内：
   - `SET LOCAL sedb.skip_tag_stats_trigger='on'`；
   - 删除旧 `fk_votes_post`（NOT VALID 外键仍会检查新行）；
   - `TRUNCATE TABLE users CASCADE`，清空核心/派生统计与旧数据；
   - `TRUNCATE` 全部 `stg_*`；
   - 按 `FILE_SPECS` 逐个解析 8 个 XML，`COPY` 到 `stg_*`；
   - `INSERT` 到核心表：`users → posts → tags → post_links → comments → votes → badges → post_history`；
   - `posts.accepted_answer_id` 先置 NULL，全部 posts 插入后再批量更新（配合 C 的 `trg_accept_answer_check`）；
   - `PostTag` 由 `stg_posts.tags` 解析（同时兼容 `<t1><t2>` 与 `t1|t2`）；
   - 补 `fk_votes_post`（NOT VALID）；
   - 关闭 skip 设置，调用 `sp_refresh_tag_stats()`、`sp_refresh_tag_cooccurrence()`、`sp_refresh_user_activity()`；
   - 汇总行数与耗时，写入 `import_batch` 的 `note`；
3. 数据事务成功后，更新 `import_batch` 为 `succeeded`；
4. 失败时回滚数据事务、更新批次为 `failed` 并保留原因。

## 4  关键数据口径

| 项 | 处理 |
|---|---|
| `Users` 字段 | 按 B2 真实 12 列；不写 `email_hash`/`profile_image_url`/`age` |
| `Users.Id=-1` | 保留 Community 哨兵；`account_id=-1` |
| `Users.AccountId` | 无重复、无空值；`020` 建 UNIQUE |
| `Posts.Tags` | 兼容 `<t1><t2>`（583/583）与旧 `t1|t2`；拆到 `post_tag` |
| `Posts.AcceptedAnswerId` | 先插入 NULL，posts 全部到位后更新；真实 227 个均合法（A2） |
| `Votes.UserId` | 仅 8 行有值，其余 NULL；保留可空 FK |
| `Votes.PostId` | 242 行（2.2%）指向已删帖；**保留全部行**，导入后建 `NOT VALID` FK |
| `Badges` | `(user_id,name,date)` 不唯一；只建 Id PK/UserId FK/Class CHECK/TagBased boolean |
| `PostHistory.RevisionGUID` | 空串→NULL；不建 UNIQUE（同 GUID 可对应多条事件） |
| `PostHistory.ContentLicense` | 缺失→NULL；其余内容许可值均来自 A 的 `content_license` 种子 |
| 负 ID | 除 Users 的 `-1` 哨兵外，Badges/Votes 无负值（B2） |
| 孤儿 | `badges.user_id`、`votes.user_id` 孤儿 0；`votes.post_id` 242 个历史孤儿保留 |

## 5  幂等与重跑

- 默认是**全量重载**：每次先 `TRUNCATE users CASCADE` 并清空 `stg_*`，再导入；不会翻倍。
- `TRUNCATE users CASCADE` 会级联清空 content/users 相关表及 `tag_stats`、`tag_cooccurrence`、`user_activity_summary`；`import_batch`、`audit_log` 保留。
- 重跑前删除 `fk_votes_post`，导入后以 `NOT VALID` 重建；因此 242 个历史孤儿不会阻塞重跑。
- 2026-12-31 已实测连续两次导入：核心表行数不变（28,294），`post_tag` 仍为 1,596。

## 6  验证结果（`sedb_b4_test`）

- 行数：Users 3,874 / Posts 1,859 / Comments 1,700 / Votes 11,069 / Badges 4,786 / PostHistory 4,688 / PostLinks 112 / Tags 206；`post_tag` 1,596。
- `import_batch` 最新成功批次：`rows_read=28,294`、`rows_loaded=28,294`、`rows_rejected=0`；耗时约 2.42 秒。
- `verify_counts.sql`：ALL COUNT CHECKS PASSED。
- `verify_constraints.sql`：ALL CONSTRAINT CHECKS PASSED；`fk_votes_post` 为 NOT VALID，242 个历史孤儿保留。
- `tests/security_tests.sql`：ALL SECURITY TESTS PASSED。
- RQ1–RQ3：以 `analyst_ro` 执行均返回真实结果。
- 前端 `tests/smoke_web.py`：ALL WEB SMOKE TESTS PASSED（首页 26 个对象，users/audit_log 不可见）。

## 7  已知限制

- 只支持全量重载；`--files` 目前仅用于 `--dry-run`，正式导入要求 8 个核心文件齐全。
- 本次数据为社区镜像；若换官方 Archive.org 包或站点，需重新核对 Users 字段、`Votes.UserId`、`Votes.PostId` 孤儿与 Tags 编码。
- `Votes.UserId` 只有 8 行有值，RQ3 的“用户投票行为”很弱（D-017）；报告需注明数据限制。
- `votes.post_id` 的 242 个历史孤儿保留，`fn_orphan_report` 会持续报告；若要 `VALIDATE CONSTRAINT`，必须先清理/隔离这 242 行。
- `040_indexes.sql` 与 4 组 EXPLAIN 对比属于 B5，已完成，见 `docs/performance.md`。
