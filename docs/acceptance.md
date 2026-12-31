# 验收清单（docs/acceptance.md）

- owner：C；任务：C8（验收清单与人工核验）
- 日期：2026-12-31；分支：`c-finish`（含 A 的 `a-sync`）
- 口径：课程要求“每条验收项都要有证据链接 + 负责人 + 状态”；本表只列可复核的证据，未完成项不伪造完成。

## 1  总体结论

- **已完成**：A/B/C 正式脚本在真实 bioacoustics 数据上完成建库、导入、约束校验、派生刷新、安全、B6、RQ 与前端验证（C 的 WSL PG14.25 独立库 `sedb_c_real`；B 的 Windows PG16.10 测试库 `sedb_b4_test`/`sedb_rebuild_test`/`sedb_c_test` 交叉验证）；报告 1–11 章、12 页 PPT、两份 Word 分工方案、AI 汇总与 README 已出。
- **未闭环**：真实数据最终导入空主库 `sedb` 的 G4 验收（PG16）；PG16 真实库上的 B6 对象测试再跑一次；D-006/D-015/D-018 等小组决策；`ai-log` 人工签字。
- **数据口径**：22 张基线表（8 核心 XML + `post_tag` + `content_license` + 5 种子查找 + 7 派生/治理）；审核/公告 5 张因 XML 缺失不建，有文件时 27 张。

## 2  验收对照表

| # | 验收项 | 证据 | 负责人 | 状态 |
|---:|---|---|---|---|
| 1 | 表不少于 20 张 | 22 张基线：`docs/data_dictionary.md`、`sql/010/020/030/050`、`docs/er_model.png`、`docs/profiling/generated/bioacoustics.stackexchange.com.md` | A 口径 / B、C 实现 | **通过**（22） |
| 2 | 主键、外键、唯一、检查约束 | `sql/010_content_schema.sql`、`020_users_review_schema.sql`、`015_content_user_fks.sql`、`tests/verify_constraints.sql`；真实数据 ALL CONSTRAINT CHECKS PASSED（`c-real-verify.log`） | A/B | **通过** |
| 3 | ER 图与规范化论证 | `docs/er_model.drawio`、`docs/er_model.png`、`docs/report/03_conceptual.md`、`04_logical.md`；22 基线 + 5 可选 | A | **通过** |
| 4 | 数据字典与字段映射 | `docs/data_dictionary.md`、`docs/data_dictionary_content.md`、`docs/profiling/*`；真实字段（Tags `<a><b>`、Users 12 列、无 email_hash/profile_image_url/age） | A（B/C 提供领域） | **通过** |
| 5 | ETL 可复现与幂等 | `etl/import_dump.py`、`docs/etl.md`、`docs/rebuild_log.md`；C 真实导入 28,294 行 / post_tag 1,596 / rejected 0（`c-real-etl.log`）；B 重建 `sedb_rebuild_test` | B（C 复核） | **通过**（小站点样本） |
| 6 | 数据质量与特殊处理 | `docs/profiling/`、`docs/decisions.md` D-014/D-016～D-018；`votes.post_id` 242 孤儿保留 + NOT VALID FK；`fn_orphan_report` 报告（`c-real-summary.log`） | B/C | **通过**（D-018 最终处置待确认） |
| 7 | 索引与性能 | `sql/040_indexes.sql`、`docs/performance.md`、`docs/report/08_performance.md`；19 个 B-tree、4 组 EXPLAIN；总数 53（含 PK/UK/030/B 索引） | B（C 复核） | **通过**（1.86k 帖子样本；换中等站点待定） |
| 8 | 视图、过程、触发器 | `sql/050/060/070`、`tests/b6_objects_tests.sql`；对象总账 6 视图 + 4 过程 + 3 触发器 + 1 函数；真实数据 5 节 PASS（`c-real-b6.log`）；B 的 PG16 合成夹具 5 节 PASS；收尾回归含“已采纳回答改 parent/type 被拒”，`v_question_detail` 被删用户显示名回退快照 8 条 | C（B6 接管）；B 复核 | **通过**（孤儿注入 SKIP，已在日志说明） |
| 9 | 派生层与刷新幂等 | `sql/030`、`060`；`docs/derived_design.md`；真实刷新：tag_stats 206、tag_cooccurrence 1,273、user_activity_summary 3,874；B6 测试重算一致 | C | **通过** |
| 10 | 三个研究问题结果 | `analysis/RQ1..3.sql`、`docs/analysis_results.md`、`docs/test-results/c-real-rq.log`；真实数据结果；RQ2 NULL 分组修复（D-029） | C（D-006 分工待确认） | **通过**（2 个环境执行成功） |
| 11 | 安全与隐私 | `sql/080_security.sql`、`docs/security.md`、`tests/security_tests.sql`；5 节 PASS（C 真实数据 `c-real-security.log`、B PG16 `b-b4-integration.md`）；5 个 NOLOGIN 角色；2 个脱敏视图；审计不记值 | C | **通过** |
| 12 | 前端 list 各表 | `web/`、`tests/smoke_web.py`、`docs/frontend.md`；真实数据 18 项 PASS（`c-real-web-smoke.txt`；HTML 转义断言已改为基于真实数据单元格）；26 个对象；`users`/`audit_log` 基表 404；真实截图 `docs/screenshots/real_*.png` | C（B 复核） | **通过** |
| 13 | 设计文档（最终 Word） | `docs/report/01..11.md`、最终 `StackExchange逆向工程与本地数据库设计报告.docx`；由 `build_final_report.py` 合稿 | 各章作者，C 统稿 | **通过**（Word；PDF 非必需，未生成） |
| 14 | 汇报 PPT | 最终 `StackExchange项目_答辩演示.pptx`（12 页）；源稿 `docs/report/ppt_slide_*.md`、`A_ppt_pages_2-4-6.md`；C 用 PowerPoint 渲染检查 | A/B/C，C 统稿 | **通过** |
| 15 | AI 贡献声明 | `ai-log/A.md`（9 条）、`B.md`（9 条）、`C.md`（11 条）、`ai-log/summary.md`；报告第 11 章 | 各成员，C 汇总 | **通过**（人工签字待补） |
| 16 | 分工方案更新 | `generate_plan_docx.py` / `make_task_plan_docx.py` 更新 B6 归 C、22/27 口径；两份 `.docx` 已重新生成 | C | **通过** |
| 17 | 决策与变更记录 | `docs/decisions.md`（D-001～D-029，含 D-029 新记录）；`CHANGELOG.md` | A 维护，C 增补 | **通过**（D-006/D-015/D-018 等待确认） |
| 18 | README 与重建说明 | `README.md`；建库顺序 `005→010→020→015→030→040→050→060→070→080`；导入后刷新与 NOT VALID FK 说明 | C（B 技术段） | **通过** |
| 19 | 从零重建（G4） | B 的 `sedb_rebuild_test` 通过（`docs/rebuild_log.md`）；C 的 `sedb_c_real` 建库+导入通过（`c-real-schema.log` 等） | B（C 复核） | **部分**：主库 `sedb` 最终导入待 B/小组确认 |
| 20 | PG16 真实库上 B6 | B 的 PG16 真实库通过 security/RQ/web；B6 在 PG16 合成夹具通过；C 的 B6 真实数据在 PG14.25 通过 | B/C | **部分**：PG16 真实库 B6 再跑一次待做 |
| 21 | AI/组员人工复核签字 | `ai-log/A.md`、`B.md`、`C.md` 末尾清单；报告人工审核 | A/B/C | **待填**（AI 不代替签字） |
| 22 | 报告/PPT 中 A/B 章节最终确认 | A 的 1–4 章由 a-sync 更新；B 的 5/7/8 章和 C 的 6/9–11 章已合稿 | A/B/C | **待确认**（B 的逐条正式签收仍待补） |
| 23 | 收尾代码复核 | BR-02 触发器可绕过 → 已加固并加回归；`v_question_detail` 显示名快照回退；前端转义断言加固；生成脚本 20/10 → 15 核心表与 22/5 口径修正；`etl_writer` 不能执行全量 ETL 的权限口径已补文档 | C（自动验证） | **通过**（真实库 + 夹具复跑；B 的正式签字待补） |

## 3  关键命令（可复跑）

```bash
# 单独测试库执行全部正式脚本（顺序由 run_all.sql 保证）
psql -d <testdb> -v ON_ERROR_STOP=1 -f sql/run_all.sql

# 真实数据导入（ETL 末尾刷新派生层、构建 fk_votes_post NOT VALID）
python etl/import_dump.py --site-dir data/bioacoustics.stackexchange.com \
  --dsn "$SEDB_DSN" --dump-release 2026-03-31 \
  --source-sha256 8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000

# 校验与安全 / B6 / RQ / 前端
psql -d <testdb> -f tests/verify_counts.sql -f tests/verify_constraints.sql
psql -d <testdb> -f tests/security_tests.sql
psql -d <testdb> -f tests/b6_objects_tests.sql
psql -d <testdb> -c "SET ROLE analyst_ro" \
  -f analysis/RQ1_tag_cooccurrence.sql -f analysis/RQ2_answer_quality.sql -f analysis/RQ3_user_growth.sql
python tests/smoke_web.py   # SEDB_DSN 为 web_ro 成员登录
```

## 4  需要小组确认的决定（不阻塞当前交付）

1. **G4**：是否把真实数据导入空主库 `sedb`（B 的 Windows PG16.10）；由谁执行；是否在真实主库上再跑一次 `tests/b6_objects_tests.sql`。
2. **数据版本**：社区镜像 bioacoustics（2026-03-31）是否满足要求；若必须官方 Archive.org 原包或换中等站点，需重跑 A2/B2/C1、A 的字典/ER/010 与 C 的 080 字段清单（D-015）。
3. **RQ 分工**：D-006 是否把 RQ1/RQ2 移交给 A/B；C 已实现并跑通，可继续保留。
4. **`votes.post_id` 242 个孤儿**：保持保留 + NOT VALID FK，还是清理/隔离后 VALIDATE（D-018）。
5. **`close_reason_types`**：保留（22 基线）或删除（21 基线，仍 ≥20）；两份 Word/README/报告需同步（D-001）。
6. **人工复核**：各成员 AI 台账末尾的“人工复核清单”仍需本人确认。

## 5  证据充分性自检

- 每条“通过”都有可执行脚本或日志，而非仅口头描述；
- C 的真实数据复跑与 B 的 PG16 验证是两套独立环境，结果相互印证；
- C 的 B6 真实数据复跑只缺 PG16 真实库的一次重复运行；已在报告、PPT 与 `docs/planning/b-c-split.md` 中如实标明；
- 未用合成结果冒充真实统计：`docs/analysis_results.md` 的真实结果与 `c-local-validation.md` 的合成结果分开记录；截图也已区分真实与合成。
