# sql/

SQL 按分工方案在 T-3 / T-2 落地，编号统一采用 `005–080`。**2026-12-31：B6（050/060/070）由 C 接管**（见 `docs/planning/b-c-split.md`）。

| 文件 | 主责 | 状态 | 内容 |
|---|---|---|---|
| `005_staging.sql` | B | 已实现 | 暂存表 `stg_*`、异常隔离表 `stg_error` |
| `010_content_schema.sql` | A | 已实现 | 内容域表（posts、comments、post_history、post_links、tags、post_tag、查找表等） |
| `020_users_review_schema.sql` | B | 已实现 | 用户互动域表（users、badges、votes、vote_types、close_reason_types）；按 B2 真实字段 |
| `030_derived_governance_schema.sql` | C | 已实现 | 派生与治理表（tag_stats、tag_cooccurrence、user_activity_summary、analysis_job、analysis_result、import_batch、audit_log） |
| `015_content_user_fks.sql` | A | 已实现 | 020 之后补 4 个内容表 → users 外键 |
| `025_votes_post_fk_not_valid.sql` | B | 已实现 | 导入后补 `votes.post_id` 的 NOT VALID FK（242 个历史孤儿；D-018） |
| `040_indexes.sql` | B | 已实现 | 19 个 B-tree 索引（不要重复 030 的局部索引，见 D-009） |
| `050_views_query.sql` | **C（B6）** | 已实现 | 4 个查询视图：v_question_detail、v_tag_usage、v_user_activity、v_import_qc |
| `060_procedures.sql` | **C（B6）** | 已实现 | 4 个过程 + `fn_orphan_report()`（SECURITY DEFINER；PUBLIC EXECUTE 已收回） |
| `070_triggers.sql` | **C（B6）** | 已实现 | `trg_accept_answer_check`、`trg_tag_stats_inc`（含支撑函数） |
| `080_security.sql` | C | 已实现（已按 D-016 修正） | 角色、权限、`v_users_public`、`v_audit_public`、`trg_users_audit`、例程授权 |
| `run_all.sql` | B | 已实现 | 按 005 → 010 → 020 → 015 → 030 → 040 → 050 → 060 → 070 → 080 顺序执行；025 在导入后执行 |

注意事项：

- 表名、列名以 A 的数据字典和 ER 为准，B/C 不自行改名；`050/060/070` 目前按 A 的预期列名 + B2 的 users 实际字段实现，A 的 010 落地后需核对。
- `080_security.sql` 需要 `CREATEROLE` 权限（或由具备权限的账号单独执行）；且需要 `050/060/070` 的例程已存在。
- 数据、连接串、密码不写入本目录。
- 真实 dump 实测只有 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`，无查找表/审核公告 XML（见 `docs/data.md`）；22 张基线 + 查找表种子化。
