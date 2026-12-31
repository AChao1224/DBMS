# tests/

测试脚本与本地夹具。B6（050/060/070）在 2026-12-31 由 C 接管后，测试范围相应扩展。

| 文件 | 主责 | 内容 |
|---|---|---|
| `verify_counts.sql` | B | 核心 XML 文件行数与核心表行数核对；重跑不翻倍（B4 已实现） |
| `verify_constraints.sql` | B | PK / FK / UK / CHECK / 触发器与孤儿核对（B4 已实现） |
| `verify_orphan_report.sql` | B | 孤儿引用与隔离行统计（可选；C 已提供 `fn_orphan_report()` 函数） |
| `security_tests.sql` | C | 角色权限、拒绝访问、脱敏视图、审计触发器、例程 EXECUTE 权限 |
| `b6_objects_tests.sql` | C（B6） | 视图结果、过程幂等与重算一致、`sp_run_analysis` 行为、两个触发器、`fn_orphan_report` |
| `smoke_web.py` | C | C5 前端冒烟（Flask test_client；需 `SEDB_DSN` 指向 web_ro 登录账号） |
| `fixtures/` | C | 本地合成夹具与一键脚本；**只用于一次性测试库，正式 `010/020` 合入后替换** |

注意事项：

- 行数口径已按 B4 联调执行：核心表保留全部行（`votes.post_id` 242 个历史孤儿保留，`fk_votes_post` 为 NOT VALID）；`verify_counts.sql` / `verify_constraints.sql` 已在 PG16 真实数据上通过。
- 安全测试应能重复运行，拒绝访问要有明确报错或输出证据。
- 测试结果与截图/日志保存到 `docs/test-results/` 供报告引用。
- 本机当前验证：Windows PostgreSQL 16.10（B 的 `sedb_b4_test` 已完成真实 bioacoustics 数据建库/导入/安全/RQ/前端）；C 的早期夹具验证为 WSL PostgreSQL 14.25。
