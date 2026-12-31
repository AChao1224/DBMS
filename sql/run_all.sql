-- ============================================================================
-- owner : B
-- task  : B7（从零重建）
-- file  : sql/run_all.sql
-- usage : psql -d <db> -f sql/run_all.sql   （在仓库根目录执行）
-- notes:
--   1. 建库顺序已包含 A 的 015（内容表 → users 外键），必须在 020 之后。
--   2. 025_votes_post_fk_not_valid.sql 是导入后脚本，不能在这里提前执行：
--      提前加 NOT VALID FK 后，242 个历史孤儿票在导入时仍会被 FK 拦截。
--      由 etl/import_dump.py 在导入完成后自动执行等价逻辑。
--   3. 080 需要 CREATEROLE；建议用 db_owner/superuser 执行。
-- ============================================================================

\set ON_ERROR_STOP on

\echo '=== 005_staging.sql ==='
\i sql/005_staging.sql

\echo '=== 010_content_schema.sql ==='
\i sql/010_content_schema.sql

\echo '=== 020_users_review_schema.sql ==='
\i sql/020_users_review_schema.sql

\echo '=== 015_content_user_fks.sql ==='
\i sql/015_content_user_fks.sql

\echo '=== 030_derived_governance_schema.sql ==='
\i sql/030_derived_governance_schema.sql

\echo '=== 040_indexes.sql ==='
\i sql/040_indexes.sql

\echo '=== 050_views_query.sql ==='
\i sql/050_views_query.sql

\echo '=== 060_procedures.sql ==='
\i sql/060_procedures.sql

\echo '=== 070_triggers.sql ==='
\i sql/070_triggers.sql

\echo '=== 080_security.sql ==='
\i sql/080_security.sql

\echo '=== 建库完成；下一步：etl/import_dump.py -> 025 (由 ETL 自动执行) ==='
