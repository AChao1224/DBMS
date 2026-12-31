# sql/

T6: 目录骨架。实际 SQL 按分工方案在 T-3 / T-2 落地，编号统一采用 `005–080`。

| 文件 | 主责 | 内容 |
|---|---|---|
| `005_staging.sql` | B | 暂存表 `stg_*`、异常隔离表 `stg_error` |
| `010_content_schema.sql` | A | 内容域表（posts、comments、post_history、post_links、tags、post_tag 等） |
| `020_users_review_schema.sql` | B | 用户互动域表（users、badges、votes 等）；若审核/公告文件存在再扩展 |
| `030_derived_governance_schema.sql` | C | 派生与治理表（tag_stats、tag_cooccurrence、import_batch、audit_log 等） |
| `040_indexes.sql` | B | 索引 |
| `050_views_query.sql` | B | 查询视图 |
| `060_procedures.sql` | B | 存储过程 |
| `070_triggers.sql` | B | 业务触发器 |
| `080_security.sql` | C | 角色、权限、脱敏视图、审计触发器 |
| `run_all.sql` | B | 按 005 → 010 → 020 → 030 → 040 → 050 → 060 → 070 → 080 顺序执行 |

注意事项：

- 表名、列名以 A 的数据字典和 ER 为准，B/C 不自行改名。
- `080_security.sql` 需要 `CREATEROLE` 权限（或由具备权限的账号单独执行）。
- 数据、连接串、密码不写入本目录。
- 先确认实际 dump 文件清单，再确定 22 张基线 / 27 张扩展的最终表数。
