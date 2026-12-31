#!/usr/bin/env bash
# ============================================================================
# C 分支本地 SQL 验证（合成夹具 + C 脚本 + B 对象占位 + 安全测试 + RQ 查询）
# 注意：c_base_stub.sql 会 DROP SCHEMA public CASCADE；只能用于一次性测试库！
# 用法（在仓库根目录；需要 psql 可用，且当前用户有建角色/超级用户权限）：
#   bash tests/fixtures/run_c_local.sh [测试库名，默认 sedb_test]
# 合并 A/B 正式脚本后，请用正式 005/010/020/050/060/070/080 流程替换本脚本的夹具部分。
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")/../.."

DB="${1:-sedb_test}"
PSQL=(psql -X -d "$DB" -v ON_ERROR_STOP=1 -q -P pager=off)

echo "== 1/6 基表占位 + 合成样例（含 B 侧对象占位） =="
"${PSQL[@]}" -f tests/fixtures/c_base_stub.sql
echo "== 2/6 C 派生与治理层 DDL（030） =="
"${PSQL[@]}" -f sql/030_derived_governance_schema.sql
echo "== 3/6 B 的视图/过程占位（仅本地联调） =="
"${PSQL[@]}" -f tests/fixtures/c_b_objects_stub.sql
echo "== 4/6 C 安全脚本（080） =="
"${PSQL[@]}" -f sql/080_security.sql
echo "== 5/6 刷新派生层 =="
"${PSQL[@]}" -c "CALL sp_refresh_tag_stats(); CALL sp_refresh_tag_cooccurrence(); CALL sp_refresh_user_activity();"
echo "== 6/6 安全测试 + RQ1–RQ3（analyst_ro 身份） =="
"${PSQL[@]}" -f tests/security_tests.sql
for f in analysis/RQ1_tag_cooccurrence.sql analysis/RQ2_answer_quality.sql analysis/RQ3_user_growth.sql; do
    echo "---- $f ----"
    "${PSQL[@]}" -c "SET ROLE analyst_ro" -f "$f"
done
echo "== C local SQL validation passed =="
