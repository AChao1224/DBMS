#!/usr/bin/env bash
# ============================================================================
# C/B6 本地 SQL 验证（合成基表夹具 + 030 + B6 的 050/060/070 + 080 + 测试 + RQ）
# 注意：c_base_stub.sql 会 DROP SCHEMA public CASCADE；只能用于一次性测试库！
# 用法（在仓库根目录；需要 psql 可用，且当前用户有建角色/超级用户权限）：
#   bash tests/fixtures/run_c_local.sh [测试库名，默认 sedb_test]
# 合并 A 的正式 010 与 B 的正式 020 后，请把 c_base_stub.sql 换成正式脚本，
# 其余 030/050/060/070/080 顺序不变。
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")/../.."

DB="${1:-sedb_test}"
PSQL=(psql -X -d "$DB" -v ON_ERROR_STOP=1 -q -P pager=off)

echo "== 1/9 基表占位 + 合成样例（按 B2 真实 users 字段） =="
"${PSQL[@]}" -f tests/fixtures/c_base_stub.sql
echo "== 2/9 C 派生与治理层 DDL（030） =="
"${PSQL[@]}" -f sql/030_derived_governance_schema.sql
echo "== 3/9 查询视图（050，B6 由 C 接管） =="
"${PSQL[@]}" -f sql/050_views_query.sql
echo "== 4/9 过程/函数（060，B6） =="
"${PSQL[@]}" -f sql/060_procedures.sql
echo "== 5/9 触发器（070，B6） =="
"${PSQL[@]}" -f sql/070_triggers.sql
echo "== 6/9 安全脚本（080） =="
"${PSQL[@]}" -f sql/080_security.sql
echo "== 7/9 刷新派生层 =="
"${PSQL[@]}" -c "CALL sp_refresh_tag_stats(); CALL sp_refresh_tag_cooccurrence(); CALL sp_refresh_user_activity();"
echo "== 8/9 安全测试 + B6 对象测试 =="
"${PSQL[@]}" -f tests/security_tests.sql
"${PSQL[@]}" -f tests/b6_objects_tests.sql
echo "== 9/9 RQ1–RQ3（analyst_ro 身份） =="
for f in analysis/RQ1_tag_cooccurrence.sql analysis/RQ2_answer_quality.sql analysis/RQ3_user_growth.sql; do
    echo "---- $f ----"
    "${PSQL[@]}" -c "SET ROLE analyst_ro" -f "$f"
done
echo "== C/B6 local SQL validation passed =="
