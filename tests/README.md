# tests/

测试脚本与本地夹具。B6（050/060/070）在 2026-12-31 由 C 接管后，测试范围相应扩展。

| 文件 | 主责 | 内容 |
|---|---|---|
| `verify_counts.sql` | B | 核心 XML 文件行数与核心表行数核对；重跑不翻倍（待 B4/B7 落地） |
| `verify_constraints.sql` | B | PK / FK / UK / CHECK / 触发器测试（待 B3/B4 落地） |
| `verify_orphan_report.sql` | B | 孤儿引用与隔离行统计（待 B4 落地；C 已提供 `fn_orphan_report()` 函数） |
| `security_tests.sql` | C | 角色权限、拒绝访问、脱敏视图、审计触发器、例程 EXECUTE 权限 |
| `b6_objects_tests.sql` | C（B6） | 视图结果、过程幂等与重算一致、`sp_run_analysis` 行为、两个触发器、`fn_orphan_report` |
| `smoke_web.py` | C | C5 前端冒烟（Flask test_client；需 `SEDB_DSN` 指向 web_ro 登录账号） |
| `fixtures/` | C | 本地合成夹具与一键脚本；**只用于一次性测试库，正式 `010/020` 合入后替换** |

注意事项：

- 行数口径要先统一：核心表 + 隔离表 = 源文件，或核心表保留全部行、孤儿记录在质量表（评审 §5，待 A/B 决定）。
- 安全测试应能重复运行，拒绝访问要有明确报错或输出证据。
- 测试结果与截图/日志保存到 `docs/test-results/` 供报告引用。
- 本机验证环境为 WSL PostgreSQL 14.25；目标版本 PostgreSQL 16，合并前需在 PG16 上重跑（B 的 T6 记录其 Windows PG16 10 可用于复跑）。
