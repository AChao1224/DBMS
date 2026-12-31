# C / B6 本地联调夹具（tests/fixtures）

这些文件**只用于 C/B6 分支的本地验证**，不是 A/B 的交付物，也不是最终的数据库初始化脚本。
合并 A 的正式 `010` 与 B 的正式 `020` 后，应改用正式脚本，停用或删除本目录的占位夹具。

## 文件

| 文件 | 作用 | 运行顺序 |
|---|---|---|
| `c_base_stub.sql` | 建 15 张基表占位 + 2 张 `stg_*` 占位 + 合成样例数据；**会 `DROP SCHEMA public CASCADE`**；`users` 按 B2 真实字段构造（无 email_hash / profile_image_url） | 1 |
| `sql/030_derived_governance_schema.sql` | C 的派生与治理层 7 张表（正式脚本） | 2 |
| `sql/050_views_query.sql` | B6：4 个查询视图（C 已接管） | 3 |
| `sql/060_procedures.sql` | B6：4 个过程 + `fn_orphan_report`（C 已接管） | 4 |
| `sql/070_triggers.sql` | B6：`trg_accept_answer_check`、`trg_tag_stats_inc`（C 已接管） | 5 |
| `sql/080_security.sql` | 角色、授权、脱敏视图、`trg_users_audit`（正式脚本） | 6 |
| `run_c_local.sh` | 串联以上步骤 + 刷新 + 安全测试 + **B6 对象测试** + RQ1–RQ3 | 一键 |

> `c_b_objects_stub.sql` 已在 B6 由 C 接管后删除；原来的占位对象已被正式 `050/060/070` 取代。

## 警告

- `c_base_stub.sql` 与 `run_c_local.sh` **只能用于一次性测试库**（默认 `sedb_test`），绝不能对共享库 / 真实数据库执行；
- 夹具的表 / 列是 C 脚本与前端联调所需的最小结构；A 的正式 `010` 与 B 的正式 `020` 尚未合入，夹具不能替代它们；
- 合成数据（5 用户 / 5 标签 / 5 问题 / 5 回答等）仅用于功能验证，不代表真实 Stack Exchange 数据。

## 快速运行

```bash
# 1. 准备一个空测试库（示例）
createdb sedb_test

# 2. 一键验证（需要超级用户 / CREATEROLE；以 postgres 用户为例）
bash tests/fixtures/run_c_local.sh sedb_test

# 3. 前端冒烟（另开一个终端；库中已有 sedb_web 或自建测试登录账号）
export SEDB_DSN="host=127.0.0.1 port=5432 dbname=sedb_test user=sedb_web password=<local-test>"
export SEDB_PAGE_SIZE=3
python tests/smoke_web.py
```

`sedb_web` 是本地测试登录账号的示例（需自建并 `GRANT web_ro TO sedb_web`）；切勿把测试口令写入仓库。

## 与正式脚本的差异（合并前必查）

1. C/B6 的 `030/050/060/070/080` 依赖 A 的 `tags`、`posts`、`comments`、`post_history`、`post_links`、`post_tag`、`tags` 与 B 的 `users`、`badges`、`votes`/`vote_types` 的列；夹具只保留 C/B6 所需的最小列。**A 的 010 正式落地后要核对列名**（尤其是 `posts.answer_count/view_count/comment_count/favorite_count`、`tags.excerpt_post_id/wiki_post_id`、`post_links.related_post_id` 等）；
2. `stg_*` 表由 B 的 `005_staging.sql` 创建，本夹具只建两个占位用于验证 080 的前缀授权；正式环境应以 B 的暂存表为准；
3. 本地验证环境为 PostgreSQL 14.25；目标为 PostgreSQL 16，合并前需重跑（详见 `docs/test-results/c-local-validation.md`）；
4. 真实数据导入（B 的 B4）尚未实现；`run_c_local.sh` 中的合成数据不能代表真实 bioacoustics 数据上的统计结果。
