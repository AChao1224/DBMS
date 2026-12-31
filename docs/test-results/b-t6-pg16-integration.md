# B T6：C 脚本在 PostgreSQL 16 上的联调验证

- 日期：2026-12-31
- 执行人：B
- 数据库：PostgreSQL 16.10（Windows 便携版，端口 5432）
- 测试库：`sedb_c_test`（独立测试库，合成夹具数据；不影响空库 `sedb`）
- 命令：`bash tests/fixtures/run_c_local.sh sedb_c_test`
- 结果：**exit 0，脚本输出 `C local SQL validation passed`**

## 验证范围

1. `tests/fixtures/c_base_stub.sql`：基表占位 + 合成样例
2. `sql/030_derived_governance_schema.sql`：C 的派生与治理层 7 张表
3. `tests/fixtures/c_b_objects_stub.sql`：B 的视图/过程占位
4. `sql/080_security.sql`：角色、授权、脱敏视图、审计触发器
5. `CALL sp_refresh_tag_stats(); CALL sp_refresh_tag_cooccurrence(); CALL sp_refresh_user_activity();`
6. `tests/security_tests.sql`：静态权限矩阵、脱敏视图、web_ro 拒绝访问、审计触发器
7. `analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`

## 关键输出

- `ALL SECURITY TESTS PASSED`
- `web_ro` 读取 `users` / `audit_log` 被拒绝
- `web_ro` 可读 `posts` / `v_users_public` / `v_question_detail`
- `etl_writer` 敏感更新触发审计，只记录变更列名，不记录原值
- RQ1–RQ3 均返回结果

## 说明

- 这是**合成夹具**上的联调，不是 A/B 正式 `010/020/050/060/070` 脚本和真实 bioacoustics 数据入库后的最终验证；C 原验证环境为 WSL PostgreSQL 14.25，本次是在 Windows PostgreSQL 16.10 上复跑。
- 测试过程中创建了集群级角色 `db_owner`、`etl_writer`、`analyst_ro`、`web_ro`、`auditor`（`080` 使用 `IF NOT EXISTS`，后续正式初始化可复用）。
- `sedb` 主库仍为空库；测试数据只在 `sedb_c_test`。
