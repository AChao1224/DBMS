# C 本地联调夹具（tests/fixtures）

这些文件**只用于 C 分支（`c-deliver`）的本地验证**，不是 A/B 的交付物，也不是最终的数据库初始化脚本。
合并 A/B 的正式 `010/020/050/060/070` 后，应改用正式脚本，删除或停用本目录的占位夹具。

## 文件

| 文件 | 作用 | 运行顺序 |
|---|---|---|
| `c_base_stub.sql` | 建 15 张基表占位 + 2 张 `stg_*` 占位 + 合成样例数据；**会 `DROP SCHEMA public CASCADE`** | 1 |
| `sql/030_derived_governance_schema.sql` | C 的派生与治理层 7 张表（正式脚本） | 2 |
| `c_b_objects_stub.sql` | B 的 4 个视图 + 4 个过程/函数 + `fn_orphan_report` 占位（`SECURITY DEFINER`） | 3 |
| `sql/080_security.sql` | C 的角色、授权、脱敏视图、审计触发器（正式脚本） | 4 |
| `run_c_local.sh` | 串联以上步骤 + 刷新 + `tests/security_tests.sql` + RQ1–RQ3 | 一键 |

## 警告

- `c_base_stub.sql` 与 `run_c_local.sh` **只能用于一次性测试库**（默认 `sedb_test`），绝不能对共享库/真实数据库执行；
- 夹具的 `users`/表列是 C 脚本与前端联调所需的最小结构，不代表 A/B 的最终 DDL；`c_b_objects_stub.sql` 中的视图/过程也不是 B 的实现；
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

1. C 的 `030` 依赖 A 的 `tags`、`posts`、`posts(score/creation_date/post_type_id/owner_user_id)`、`post_tag`、`comments`、`badges`、`votes` 与 B 的 `users`；夹具只保留这些列；
2. C 的 `080` 依赖 B 的 `v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc` 与 4 个过程（`sp_refresh_tag_stats`、`sp_refresh_tag_cooccurrence`、`sp_refresh_user_activity`、`sp_run_analysis`）；名称/签名变化时先改 080 与文档，再联调；
3. `stg_*` 表由 B 的 `005_staging.sql` 创建，本夹具只建两个占位用于验证 080 的前缀授权；正式环境应以 B 的暂存表为准；
4. 本地验证环境为 PostgreSQL 14.25；目标为 PostgreSQL 16，合并前重跑（详见 `docs/test-results/c-local-validation.md`）。
