# C 真实数据复跑验证记录（bioacoustics，A/B/C 正式脚本）

- 日期：2026-12-31
- 分支：`c-finish`（基于 `main` 6155d7b + A 的 `a-sync` 9228be4；新增真实数据复跑、RQ2 修复与收尾文档）
- 数据：`bioacoustics.stackexchange.com`（2026-03-31 社区镜像，见 `docs/data.md`）
- 性质：**A 的 010/015 + B 的 020/040 + C 的 030/050/060/070/080 + B4 的 ETL 的真实全链路**，在独立测试库中执行；不修改主库 `sedb`
- 本机环境：WSL2 Ubuntu 22.04 + PostgreSQL 14.25；Windows Python 3.13 `.venv`（psycopg 3.3.11，lxml 6.2.1）
- 注意：目标版本是 PostgreSQL 16（B 已在 Windows PG16.10 上完成 B4、安全/RQ/前端与 B6 合成夹具验证）；本记录是 C 在自己的 PG14.25 环境上的**真实数据独立复跑**，最终 G4 仍建议在主库 PG16 再跑一次

## 1  执行的步骤

```bash
# 1) 新建独立测试库，执行 A/B/C 全部建库脚本（B 的 run_all：005→010→020→015→030→040→050→060→070→080）
runuser -u postgres -- createdb sedb_c_real
runuser -u postgres -- psql -X -d sedb_c_real -v ON_ERROR_STOP=1 -f sql/run_all.sql
# 结果：exit 0，无 ERROR（日志 c-real-schema.log）

# 2) 用 B4 的 ETL 导入真实数据（Windows Python，连接 WSL 的 sedb_c_real）
python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com \
  --dsn "host=127.0.0.1 port=5432 dbname=sedb_c_real user=<admin>" \
  --dump-release 2026-03-31 \
  --source-sha256 8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000
# 结果：files=8; post_tag=1596; rows_read=28294; rows_loaded=28294; rows_rejected=0; elapsed=1.48s

# 3) C 的测试（真实数据）
psql -X -d sedb_c_real -v ON_ERROR_STOP=1 -f tests/security_tests.sql
psql -X -d sedb_c_real -v ON_ERROR_STOP=1 -f tests/b6_objects_tests.sql
psql -X -d sedb_c_real -c "SET ROLE analyst_ro" -f analysis/RQ1_tag_cooccurrence.sql \
  -f analysis/RQ2_answer_quality.sql -f analysis/RQ3_user_growth.sql
python tests/smoke_web.py        # SEDB_DSN 使用 web_ro 登录账号
```

> DSN 的管理员口令为本地测试值，不写入仓库。完整输出见本目录的 `c-real-*.log`。

## 2  结果

| 检查 | 结果 | 日志 |
|---|---|---|
| `sql/run_all.sql`（A/B/C 正式脚本） | 通过，exit 0 | [`c-real-schema.log`](c-real-schema.log) |
| B4 ETL 导入真实数据 | 通过：28,294 行、post_tag 1,596、rejected 0、1.48s | [`c-real-etl.log`](c-real-etl.log) |
| B 的 verify_counts / verify_constraints | ALL COUNT CHECKS PASSED；ALL CONSTRAINT CHECKS PASSED（`fk_votes_post` NOT VALID） | [`c-real-verify.log`](c-real-verify.log) |
| C 的 `tests/security_tests.sql` | **ALL SECURITY TESTS PASSED**（5 节） | [`c-real-security.log`](c-real-security.log) |
| C 的 `tests/b6_objects_tests.sql` | **ALL B6 TESTS PASSED**（5 节；`fn_orphan_report` 注入孤儿因真实 `fk_votes_post` 被拒，按测试约定 SKIP） | [`c-real-b6.log`](c-real-b6.log) |
| RQ1–RQ3（`analyst_ro`） | 全部执行成功，返回真实结果（见 `docs/analysis_results.md`） | [`c-real-rq.log`](c-real-rq.log) |
| 前端 `tests/smoke_web.py` | **ALL WEB SMOKE TESTS PASSED**（18 项；`web_ro` 可见 26 对象，`users`/`audit_log` 被拒） | [`c-real-web-smoke.txt`](c-real-web-smoke.txt) |
| 前端真实数据截图 | `docs/screenshots/real_index.png`、`real_object_posts.png`、`real_object_v_users_public.png`、`real_object_v_question_detail.png`（Flask `127.0.0.1:5055` + Edge 无头模式；测试账号口令用后重置） | `docs/screenshots/` |
| 派生层 / 视图统计 | tag_stats 206；tag_cooccurrence 1,273；user_activity_summary 3,874；v_question_detail 583（被删用户显示名回退快照 8 条）；最新批次 succeeded 28,294/28,294/0 | [`c-real-summary.log`](c-real-summary.log) |

**B6 在真实数据上的说明**：`tests/b6_objects_tests.sql` 本身采用“与重算结果一致 / 与对象定义一致”的断言，不含写死的夹具行数；本次在真实数据上完整通过。唯一 SKIP 是 `votes.post_id` 孤儿注入：真实 schema 已建 `fk_votes_post`（NOT VALID），无法插入孤儿来测试 `fn_orphan_report` 的增量注入路径；`fn_orphan_report` 已正确返回 `votes.post_id = 242` 的存量孤儿（见 `c-real-summary.log`）。在合成夹具上（无 FK）该注入测试已通过（`c-local-validation.log`）。

### 2.1  收尾代码复核后的回归（2026-12-31）

在真实库 `sedb_c_real` 上重新应用更新后的 `050/070/080` 后重跑：

- **BR-02 触发器加固**：触发事件扩展到 `accepted_answer_id, parent_id, post_type_id`；把已被某问题采纳的回答移到别的问题、或将回答改为问题类型，均被 `trg_accept_answer_check` 以 23514 拒绝。`c-real-b6.log` 中新增两条 PASS；合成夹具同样通过（`c-local-validation.log`）。
- **`v_question_detail` 显示名回退**：`owner_display_name = COALESCE(users.display_name, posts.owner_display_name)`；真实库中 8 个被删用户问题的历史显示名恢复（`c-real-summary.log`）。
- **前端冒烟加固**：`tests/smoke_web.py` 改为从页面数据单元格验证 HTML 已转义（真实数据不再是空断言）；18 项 PASS（`c-real-web-smoke.txt`）。
- **安全/约束**：`security_tests.sql` 5 节、`b6_objects_tests.sql` 5 节、`verify_counts`、`verify_constraints`、`RQ1–RQ3` 全部通过。

## 3  真实数据发现并修复的问题（C 侧）

- **RQ2 的 `is_accepted` NULL 分组**：真实数据中，部分回答所属问题没有 `accepted_answer_id`，`(a.id = q.accepted_answer_id)` 会得到 NULL，导致 `GROUP BY is_accepted` 出现第三组 NULL；`analysis/RQ2_answer_quality.sql` 已改为 `(q.accepted_answer_id IS NOT NULL AND a.id = q.accepted_answer_id)`，重跑后为 `false = 1,001`、`true = 227` 两组（不再有 NULL 组）。合成夹具上无此情形，因此是真实数据暴露的逻辑缺陷。
- **`tests/b6_objects_tests.sql` 真实数据通过**：此前待办（“固定期望仍为合成夹具断言，未在真实数据重跑”）已关闭；测试断言为数据无关的一致性检查，真实数据 + `fn_orphan_report` 的 SKIP 行为已记录。
- **BR-02 既有采纳关系的后续变更**：代码复核发现原触发器只在设置/修改 `accepted_answer_id` 时校验，回答随后改 `parent_id`/`post_type_id` 会使已存在的采纳关系静默失效（实测原问题 1412 的采纳回答可被移到问题 236）。已扩展触发事件与函数并新增回归；`sql/070_triggers.sql`、`tests/b6_objects_tests.sql`。
- **`v_question_detail` 的被删用户显示名**：原视图只用 `users.display_name`，真实数据中 8 个 `owner_user_id IS NULL` 的问题丢失 `posts.owner_display_name` 快照；已改为回退快照（`sql/050_views_query.sql`）。
- **`v_question_detail` 不选 `posts.favorite_count`**：A 的真实 010 不建该列，B 已在 main 的 050 修正；本次真实数据建库确认通过。

## 4  与 B 的 PG16 验证的关系

- B 已在 Windows PostgreSQL 16.10 上验证：`run_all` 建库、B4 真实导入、`security_tests.sql`、RQ1–RQ3、`smoke_web.py`、B6 合成夹具（`sedb_c_test`），记录见 `b-b4-integration.md`、`b-b6-pg16-integration.md`、`b-t6-pg16-integration.md`。
- 本次 C 在 PG 14.25 上用 A/B/C 正式脚本 + 真实数据完成了 **B6 对象测试** 的亲自复跑（此前 B6 真实数据复跑是唯一缺口）；两边的结果相互印证。
- **仍未做**：在 B 的 Windows PG16 主库 `sedb` 上执行最终 G4 导入验收（主库当前保持为空；是否导入主库由小组/教师确认）。本记录不修改主库，也不代替 G4。

## 5  已知限制

- 本机只有 PostgreSQL 14.25；G4 需要在 PostgreSQL 16 上复跑一遍（B 的环境可用）。
- 数据来自社区镜像而非官方 Archive.org 原包（D-015）；只有 8 个核心 XML，查找表为种子化。
- `Votes.UserId` 仅 8 行有值（D-017），RQ3 的 `vote_given_count` 很弱；报告已在 limitation 中说明。
- 站点规模约 1.86k 帖子；性能结论按“小规模样本验证”表述。
- 原始数据、测试库与本地口令不进入 Git。
