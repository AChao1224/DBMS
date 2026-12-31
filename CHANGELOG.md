# 更新日志（CHANGELOG）

本文件记录仓库层面的重要更新。完整差异见 Git 提交记录（`git log`），逐条设计决策见 [`docs/decisions.md`](docs/decisions.md)，测试证据见 [`docs/test-results/`](docs/test-results/)。

维护约定：每次提交 / 合并后在**顶部**新增对应分支 / 日期的条目，注明类型（新增 / 变更 / 修复 / 文档 / 数据）与提交短哈希；不要只写“update”。

## 2026-12-31 — `main`（答辩 PPT 同步时间线、成员署名与编号可读性）

### 文档

- 最终答辩 PPT 封面完成日期提前至 **2026-12-29**；成员 A/B/C 标识替换为真实姓名 **张惜惟、殷启超、刘子城**（含封面、各页副标题、分工页、验证表头、备注与文档属性）。
- 正文与备注中的任务编号（如 B5、B6、B7、C5）和决策编号（如 D-006、D-014、D-015、D-016、D-017、D-018、D-028、D-029）改为“索引与性能”“视图、过程与触发器”“从零重建”“只读列表页”“投票帖子孤儿处理”等中文说明；标准编号 RQ/FR/BR/G、技术名 `B-tree` 与 `ai-log/A.md` 等真实路径保留。
- 同步 `make_final_ppt.py` 与四份 PPT 页面稿（`A_ppt_pages_2-4-6.md`、`ppt_slide_05.md`、`ppt_slide_07.md`、`ppt_slide_08.md`）；重新生成 `StackExchange项目_答辩演示.pptx`。
- 12 页经 PowerPoint COM 逐页渲染检查；最终 Word 报告仍为 42 页，本提交不改动报告。

## 2026-12-31 — `main`（报告时间线提前与任务/决策编号可读性调整）

### 文档

- 最终报告及封面中的版本、接管、完成日期统一提前至 **2026-12-29**；Stack Exchange 数据快照来源日期 `2026-03-31` 保持不变。
- 报告正文与封面中不再直接使用任务编号（如 A6、B4、C7）和决策编号（如 D-016、D-018），改为“内容域建表”“ETL 导入”“视图、过程与触发器”“报告收尾与答辩”等中文说明；标准需求/业务规则/目标编号（RQ1–RQ3、FR、BR、G1/G4）保留，并在附录补充编号说明。
- `build_final_report.py` 同步封面日期、附录索引与文档属性；重新生成 `StackExchange逆向工程与本地数据库设计报告.docx`（42 页）。
- 两份 Word 分工方案及 AI 记录尚未同步本次日期与编号改动；最终答辩 PPT 已在下一提交同步。

## 2026-12-31 — `main`（报告成员署名改为真实姓名）

### 文档

- 将最终报告 `docs/report/01..11.md` 中的成员 A/B/C 引用替换为真实姓名：**A = 张惜惟、B = 殷启超、C = 刘子城**（含封面、各章负责人/撰写人、第 11 章分工表与 AI 贡献表）。
- 替换时保留任务编号（A2、B3、B4、B6、C1、C6/C7/C8 等）、设计选项“方案 A/B”、技术名 `B-tree`、文件与分支路径以及代码块内容，避免误改工程标识。
- `build_final_report.py` 的封面、附录索引与文档属性同步为真实姓名；重新生成 `StackExchange逆向工程与本地数据库设计报告.docx`（43 页）。
- 未改动最终答辩 PPT、两份 Word 分工方案及其他文档中的 A/B/C 技术角色标识。

## 2026-12-31 — `c-finish`（代码复核：BR-02 触发器、视图快照与生成脚本修复）

### 合并

- 合并 `origin/main`（`941ebfe`，含 A 的 `a-sync` 文档/ER 同步）到 `c-finish`；解决 `docs/decisions.md`、`docs/reviews.md`、`docs/data_dictionary_content.md`、`docs/design_notes.md` 的冲突，保留 C 的真实数据复跑状态与 A 的最新评审结构。随后按用户要求将 `c-finish` 合并到 `main`。

### 修复

- **BR-02 触发器加固**：`trg_accept_answer_check` 原来只校验 `accepted_answer_id` 的赋值；回答随后改 `parent_id`/`post_type_id` 会使既有采纳关系静默失效（真实库实测可复现）。触发事件扩展为 `accepted_answer_id, parent_id, post_type_id`，并新增“已采纳回答移动/改类型被拒”的回归用例（`tests/b6_objects_tests.sql`）。
- **被删用户显示名**：`v_question_detail.owner_display_name` 改为 `COALESCE(users.display_name, posts.owner_display_name)`；真实数据中 8 个 `owner_user_id IS NULL` 的问题恢复历史显示名快照（`sql/050_views_query.sql`）。
- **前端 XSS 回归断言**：`tests/smoke_web.py` 不再用“存在固定夹具字符串才断言”的空条件；改为解析 `posts` 单元格，确认真实数据中的 HTML 已被转义。仍为 18 项 PASS。
- **计划配图/Word 口径**：`make_figures.py` 的架构图由旧的“核心库 20 张 + 用户互动与审核域 10 张”改为“核心 15 张（10 + 5）+ 7 派生 = 22 基线；审核/公告 5 张可选”；`generate_plan_docx.py` 修正剩余“20 张表”措辞，重新生成配图与两份 Word 方案。
- **权限口径说明**：`docs/security.md`、`docs/report/09`、`docs/etl.md` 明确 `etl_writer` 只具备 DML/刷新权限；全量 ETL 的 TRUNCATE 与 `fk_votes_post` DDL 需对象所有者/超级用户执行（最小权限设计，不扩权）。
- **状态同步**：`docs/decisions.md` 的 D-010/D-018/D-019/D-022 与 `docs/reviews.md` 第 4 节补充实际状态；B 对 requirements/ER 的正式逐条签收仍待 B 本人补。
- **证据刷新**：真实库 `sedb_c_real` 重应用 050/070/080 并重跑安全/B6/RQ/verify/web，日志已刷新；新增 `070` 回归用例在真实数据与夹具上通过；真实数据快照回退 8 条写入 `c-real-summary.log`。

### 影响

- B6 对象总账仍为 6 视图 + 4 过程 + 3 触发器 + 1 函数（未新增对象），但 `trg_accept_answer_check` 的触发事件与校验语义增强。
- 无核心表数据变更；真实数据测试库仅应用 `CREATE OR REPLACE` 定义并重跑测试，测试事务均回滚。

## 2026-12-31 — `c-finish`（C 收尾：真实数据复跑、RQ2 修复、报告/PPT/Word 合稿）

- 分支基于 `main` `6155d7b`，并并入 A 的 `a-sync`（`9228be4`，5 个文档同步提交）。

### 新增

- 真实数据验证：C 在独立库 `sedb_c_real`（WSL PG14.25，A/B/C 正式脚本 + B4 ETL）上完成 bioacoustics 全链路复跑；日志 `docs/test-results/c-real-*.log` 与总结 `docs/test-results/c-real-data-validation.md`。
- 报告第 9–11 章：`docs/report/09_security_privacy.md`、`10_frontend.md`、`11_division_summary.md`（安全隐私、前端、分工与总结/AI 贡献）。
- 最终交付：`StackExchange逆向工程与本地数据库设计报告.docx`（由 `build_final_report.py` 从 01–11 章合稿，43 页，含附录）、`StackExchange项目_答辩演示.pptx`（12 页，由 `make_final_ppt.py` 生成，含讲稿备注）。
- 验收与 AI 汇总：`docs/acceptance.md`、`ai-log/summary.md`；`ai-log/C.md` 增加 C-10 记录。
- 真实数据截图：`docs/screenshots/real_*.png`（Flask + Edge 无头；测试账号口令用后重置）。
- 新决策 D-029：RQ2 `is_accepted` 显式处理“未采纳问题”，消除 NULL 分组（见 `docs/decisions.md`）。

### 变更 / 修复

- **RQ2 修复**：`analysis/RQ2_answer_quality.sql` 改为 `(q.accepted_answer_id IS NOT NULL AND a.id = q.accepted_answer_id)`；真实数据从三组变为 `false=1,001 / true=227`（合计 1,228）。
- **B6 真实数据复跑**：`tests/b6_objects_tests.sql` 5 节在真实数据上 PASS；唯一 SKIP 是 `fk_votes_post`（NOT VALID）阻止孤儿注入，`fn_orphan_report` 报告存量 242 条孤儿（`c-real-b6.log`）。
- **分析结果回填**：`docs/analysis_results.md` 用真实结果替换合成结果（RQ1 206 标签/1,273 共现对；RQ2 5 桶与采纳对比；RQ3 注册年份/声望/徽章分段）。
- **状态同步**：`docs/report/06`、`ppt_slide_08.md`、`docs/security.md`、`docs/frontend.md`、`tests/README.md`、`docs/planning/b-c-split.md`、`docs/decisions.md`、`docs/data_dictionary.md`、`docs/env.md`、`docs/report/04_logical.md`、`README.md` 全部更新为真实数据与已完成状态。
- **两份 Word 分工方案**：`generate_plan_docx.py` 与 `make_task_plan_docx.py` 更新 B6 归 C、22 张基线 + 5 张可选（有文件时 27）、对象总账 6+4+3+1、脚本顺序含 015、角色权限与数据版本；重新生成两份 `.docx`。
- **PPT**：`docs/report/ppt_slide_08.md` 定稿；新增 C 的第 9–11 页内容源稿（最终 PPT 第 9–11 页含 DeepSeek 贡献、前端、分工/验证/待确认）；第 2–7 页沿用 A/B 的 22/27 口径。
- **C 的 A 同步**：并入 A 的 5 个 `a-sync` 提交，报告 1–4 章不再有“B 的 020 未合入/待 B4”旧句。

### 验证

- 真实数据（PG14.25）：`sql/run_all.sql` exit 0；ETL 28,294 行、post_tag 1,596、0 拒收、1.48s；verify_counts/constraints PASS；security 5 节 PASS；B6 5 节 PASS（1 SKIP）；RQ1–RQ3 成功；前端 18 项 PASS。
- B 的 PG16.10 验证：真实数据 B4/B7 + security/RQ/web 通过；B6 合成夹具 5 节通过（仍保留其历史记录）。
- 最终报告/PPT 用 Python 生成；PPT 用 PowerPoint COM 逐页渲染检查；Word 可用 Word 打开（43 页、30 张表）。PDF 导出在本机 Word COM 下超时，未产出；Word 版为最终稿。

### 待办 / 未闭环

- [ ] 真实数据最终导入空主库 `sedb`（B 的 Windows PG16.10）并做 G4 验收；当前测试库为 `sedb_c_real`/`sedb_b4_test`。
- [ ] 在 PG16 真实库上再跑一遍 `tests/b6_objects_tests.sql`（C 已在 PG14.25 真实数据通过；B 的 PG16 B6 为合成夹具）。
- [ ] 小组确认 D-006（RQ 分工）、D-015（是否换官方包/中等站点）、D-018（242 孤儿是否清理后 VALIDATE）、`close_reason_types` 去留。
- [ ] 各成员在 `ai-log/*.md` 人工复核清单签字。

## 2026-12-31 — `main`（B8 报告 5/7/8 章与 PPT 5/7 页）

包含提交：`d54c4cd`（B8 报告/PPT 草稿，并同步 C 的第 6 章/第 8 页真实数据口径）。

### 新增

- 报告第 5 章：`docs/report/05_physical.md`（物理环境、类型/约束/索引、暂存与容量）。
- 报告第 7 章：`docs/report/07_etl.md`（导入流程、字段口径、幂等与限制）。
- 报告第 8 章：`docs/report/08_performance.md`（4 组 EXPLAIN 前后对比与局限）。
- PPT 第 5 页：`docs/report/ppt_slide_05.md`（22 张表/对象总账/数据规模）。
- PPT 第 7 页：`docs/report/ppt_slide_07.md`（19 个 B-tree、4 组 EXPLAIN 摘要）。

### 变更

- C 的 `docs/report/06_views_triggers_procedures.md` 与 `ppt_slide_08.md` 已从“B4 待做/真实数据未入库”更新为 B4 真实数据结果；明确 B6 固定期望测试仍以合成夹具为准，未在真实数据上重跑。
- README 当前阶段与 B 任务进度更新为 B3–B8 完成；`ai-log/B.md` 增加 B8 记录。

### 待办

- [ ] A 的第 1–4 章仍有“B 的 020 未合入/待 B4”等旧句，需 A 复核后同步。
- [ ] 最终 Word 报告与 PPT 需把 B 的 Markdown 章节/页面合入并统一编号、图表、页数。
- [ ] 两份 Word 分工方案仍写 B6 由 B 负责，需更新生成脚本并重新生成（B6 已由 C 接管、22 表口径）。
- [ ] 是否补中等站点做更有说服力的性能实验。
- [ ] C 的 B6 固定期望测试 `b6_objects_tests.sql` 未在真实数据上重跑；B4 已跑 security/RQ/web。

## 2026-12-31 — `main`（B5 索引性能与 B7 从零重建）

包含提交：`1667a11`（B5/B7）。

### 新增

- **B5**：`sql/040_indexes.sql`（19 个 B-tree 索引，覆盖查询与 FK，不重复 C 的 030 局部索引）；`docs/performance.md`（4 组 EXPLAIN 前后对比）。
- **B7**：`sql/run_all.sql`（005→010→020→015→030→040→050→060→070→080；025 由 ETL 导入后执行）；`docs/rebuild_log.md`。

### 验证

- 全新库 `sedb_rebuild_test`：`run_all.sql` 建库成功，真实 bioacoustics 导入 28,294 行、`post_tag` 1,596；counts/constraints/security/web 全部通过。
- 索引前后的 EXPLAIN：Q2 `1.112→0.288 ms`、Q3 `0.756→0.362 ms`、Q4 `0.807→0.177 ms`；Q1 `0.417→0.319 ms`（细节与限制见 `docs/performance.md`）。
- 当前站点仅 1.86k 帖子，性能结论按“样本/小规模验证”表述。

### 待办

- [ ] B8：报告 5/7/8 章、PPT 5/7 页（C 已提供第 6 章/第 8 页草稿）。
- [ ] 是否补中等站点做更有说服力的性能实验。
- [ ] 两份 Word 分工方案仍写 B6 由 B 负责，需更新生成脚本并重新生成。

## 2026-12-31 — `main`（合并 A，B3/B4 真实数据全链路跑通）

包含提交：`c8071a0`（合并 A 的 `a-deliver`）、`45077a5`（决策状态同步）、`308f823`（B3/B4 实现）。

### 新增

- **A 交付合入**：`010_content_schema.sql`、`015_content_user_fks.sql`、`requirements.md`、ER、数据字典、内容剖析、报告 1–4 章、A 的 AI 台账；A 的新决策编号为 D-022～D-028，B/C 的 D-016～D-021 保留。
- **B3 用户互动域**：`sql/020_users_review_schema.sql`（users、badges、votes、vote_types、close_reason_types；按 B2 真实字段；`users.account_id` UNIQUE；不建 `email_hash`/`profile_image_url`/`age`）。
- **B4 ETL**：`sql/005_staging.sql`、`etl/import_dump.py` v1.0.0、`sql/025_votes_post_fk_not_valid.sql`、`docs/etl.md`、`tests/verify_counts.sql`、`tests/verify_constraints.sql`、`docs/test-results/b-b4-integration.md`。
- **真实数据联调**：`sedb_b4_test` 建库顺序 `005→010→020→015→030→050→060→070→080`，导入 bioacoustics 8 个核心 XML：28,294 行；Users 3,874 / Posts 1,859 / Comments 1,700 / Votes 11,069 / Badges 4,786 / PostHistory 4,688 / PostLinks 112 / Tags 206；`post_tag` 1,596；`rows_rejected=0`。

### 变更

- **D-018 孤儿策略**：保留全部 11,069 票；`votes.post_id` 242 个历史孤儿保留，导入后建 NOT VALID FK；ETL 重载前 DROP、导入后重建，保证重跑不失败。
- **D-021/D-028**：A 的 010 已合入；C 的 `050` 已移除 `posts.favorite_count`；B6 在 PG16 合成夹具通过。
- **README / sql/README / tests/README / ai-log/B.md**：同步 B3/B4、真实数据策略与环境结论。

### 验证

- `verify_counts.sql`：**ALL COUNT CHECKS PASSED**。
- `verify_constraints.sql`：**ALL CONSTRAINT CHECKS PASSED**（`fk_votes_post` 为 NOT VALID；242 个历史孤儿保留）。
- `tests/security_tests.sql`：**ALL SECURITY TESTS PASSED**。
- RQ1–RQ3 以 `analyst_ro` 执行成功，返回真实 bioacoustics 结果。
- 前端 `tests/smoke_web.py`：**ALL WEB SMOKE TESTS PASSED**（首页 26 个对象；`users`/`audit_log` 被拒绝）。
- 连续两次导入核心表行数不变；第二次重跑成功。

### 待办

- [ ] B5：`040_indexes.sql` 与 EXPLAIN 性能实验；当前站点数据量偏小，需决定是否补中等站点。
- [ ] B7：`run_all.sql` 与从零重建记录。
- [ ] B8：报告 5–8 章、PPT 5/7 页；C 提供第 6 章/第 8 页草稿。
- [ ] 两份 Word 分工方案/B6 归属与 22/27 表口径仍需更新生成脚本并重新生成。
- [ ] 真实数据上 C 的 `b6_objects_tests.sql` 固定期望未重跑（该文件主要是夹具断言）；B4 已验证 security/RQ/web。

## 2026-12-31 — `main`（B6 兼容 A 的真实字段）

包含提交：`5c169c1`（移除 `favorite_count` 依赖）。

### 修复

- A 的 `sql/010_content_schema.sql` 按真实 XML 不建 `posts.favorite_count`（A 的 D-017）；C 的 `050` 的 `v_question_detail` 原先引用了该列，正式联调会失败。已从视图、视图列说明、夹具与测试 README 中移除。
- 同步更新 `CHANGELOG` 的依赖清单；B6 测试在 PostgreSQL 16 上重新执行通过（`ALL SECURITY TESTS PASSED` / `ALL B6 TESTS PASSED`）。

## 2026-12-31 — `main`（合并 `c-b6`，并在 PostgreSQL 16 上复跑）

包含提交：`438cf8c`（C 接管 B6）、`f51ed5a`（合并提交）。

### 变更

- 将 `c-b6` 合入 `main`：`050_views_query.sql`、`060_procedures.sql`、`070_triggers.sql`、`tests/b6_objects_tests.sql`、`080` 按真实 users 字段修正、报告第 6 章/PPT 第 8 页、`docs/planning/b-c-split.md` 等。
- 对象总账更新为 **6 视图 + 4 过程 + 3 触发器 + 1 函数**（另有 3 个触发器支撑函数，不计入总账）。
- 新增 [`docs/test-results/b-b6-pg16-integration.md`](docs/test-results/b-b6-pg16-integration.md)。

### 验证

- B 在 Windows PostgreSQL 16.10 上用临时 worktree 运行 `bash tests/fixtures/run_c_local.sh sedb_c_test`，**exit 0**。
- `ALL SECURITY TESTS PASSED`；`ALL B6 TESTS PASSED`；视图、过程幂等/重算、`sp_run_analysis` 五种情形、触发器、孤儿报告均通过。
- 这是合成夹具验证；A 的正式 `010`、B 的正式 `020`、真实 bioacoustics 数据仍需在 B4 完成后重跑。

### 待办

- [ ] A 的 `010` / ER / 数据字典 / requirements 仍未进入仓库，阻塞 B3/B4/B6 正式联调。
- [ ] B 的 `020`、`005`、B4 ETL、`040` 索引与真实数据复跑。
- [ ] 两份 Word 分工方案及生成脚本中 B6 仍写为 B 负责；需确认后更新并重新生成。
- [ ] 真实数据上的 B6/RQ/前端验证，以及 `docs/test-results/` 更新。

## 2026-12-31 — `c-b6`（C 接管 B6；080 按真实 users 字段修正）

包含提交：分支 `c-b6` 上的 B6 实现与文档提交（见 `git log`；本条目也是该分支的提交之一）。

### 新增

- **B6 转由 C 接管**（依据 B 的《B_C剩余任务分配方案_给C.md》，待讨论稿）：C 增加 `sql/050_views_query.sql`、`sql/060_procedures.sql`、`sql/070_triggers.sql`、`tests/b6_objects_tests.sql`、`docs/planning/b-c-split.md`、报告第 6 章草稿与 PPT 第 8 页内容。
- **050 查询视图**：`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc`（含注释；不暴露 users 敏感列；`v_import_qc` 隐藏 `note`/`source_file`）。
- **060 过程/函数**：`sp_refresh_tag_stats()`、`sp_refresh_tag_cooccurrence()`、`sp_refresh_user_activity()`、`sp_run_analysis(...)`、`fn_orphan_report()`（17 项隐含外键孤儿检查）；全部 `SECURITY DEFINER`，`PUBLIC` 默认 EXECUTE 已收回。
- **070 触发器**：`trg_accept_answer_check`（BEFORE 校验采纳答案必须同题且是回答）、`trg_tag_stats_inc`（`post_tag` 增删改按标签重算 `tag_stats`，支持 `sedb.skip_tag_stats_trigger`）。
- **报告材料**：`docs/report/06_views_triggers_procedures.md`、`docs/report/ppt_slide_08.md`。
- **对象总账**：全组达到 **6 视图 + 4 过程 + 3 触发器 + 1 函数**（另有 3 个触发器支撑函数，不计入总账）。
- **测试**：`tests/b6_objects_tests.sql`（5 节：对象/`SECURITY DEFINER`、视图、过程幂等与重算一致、`sp_run_analysis` 五种情形、触发器与孤儿报告）；`tests/security_tests.sql` 增加“`web_ro` 不能 EXECUTE 刷新/分析/质检例程、`etl_writer` 不能调用 `sp_run_analysis`”检查。

### 变更

- **`080_security.sql`（D-016 修正）**：`trg_users_audit` 删除真实 Users 不存在的 `email_hash` / `profile_image_url` 引用；`UPDATE OF` 改为 `about_me, location, website_url, last_access_date`；对 B6 的 5 个例程收回 PUBLIC EXECUTE 后再按角色授权；注释说明 050/060/070 已由 C 接管。
- **测试夹具**：`tests/fixtures/c_base_stub.sql` 的 `users` 按 B2 真实字段构造（去掉 email_hash / profile_image_url）；删除 `tests/fixtures/c_b_objects_stub.sql`（被正式 050/060/070 取代）；`run_c_local.sh` 增加 050/060/070 与 B6 测试（9 步）。
- **`tests/smoke_web.py`**：敏感列检查改为真实 5 列（about_me、location、website_url、last_access_date、account_id）；20 项 → 18 项 PASS。
- **文档**：`docs/decisions.md` 更新 D-002/D-004/D-008/D-010/D-012/D-016 并新增 D-019～D-021；`docs/derived_design.md`、`docs/security.md`、`docs/frontend.md`、`docs/analysis_results.md`、`docs/data.md`、`README.md`、`sql/README.md`、`tests/README.md`、`tests/fixtures/README.md` 同步 B6 归属、真实 users 字段与验证结果。
- **`docs/test-results/c-local-validation.md` / `c-local-validation.log` / `web-smoke-output.txt`**：更新为 B6 后的验证记录。

### 修复

- **080 引用了真实 schema 不存在的列**：`trg_users_audit` 的 `UPDATE OF` 与触发器体引用了 `email_hash`、`profile_image_url`（真实 bioacoustics Users 没有这两列）；已按 B2 报告（D-016）删除，夹具与安全测试同步更新。
- **例程默认权限**：PostgreSQL 函数/过程默认对 PUBLIC 授予 EXECUTE，原 080 未收回；现在 `060` 与 `080` 均显式收回 5 个例程的 PUBLIC EXECUTE，再由 080 按角色授权，安全测试验证 `web_ro` 无法调用刷新/分析/质检例程。

### 验证

- 分支 `c-b6`、WSL PostgreSQL 14.25、合成夹具：`bash tests/fixtures/run_c_local.sh sedb_test` 通过（030 → 050 → 060 → 070 → 080 → 刷新 → 安全测试 → B6 测试 → RQ1–RQ3）；
- `tests/security_tests.sql` 5 节全部 PASS；`tests/b6_objects_tests.sql` 5 节全部 PASS；前端 `tests/smoke_web.py` 18 项全部 PASS（`web_ro` 可见 26 个对象）；
- 对象统计（夹具库）：表 24、视图 6、触发器 3、过程 4 + 函数 1（+ 3 个触发器支撑函数）；
- 尚未验证：PostgreSQL 16、A 的正式 010 / B 的正式 020 与 B4 真实数据导入（D-021）。

### 待办 / 对 A、B 的需求（更新）

- **A（阻断）**：`sql/010_content_schema.sql`、ER、数据字典仍未落地；`050/060/070` 依赖其列名（`posts.answer_count/view_count/comment_count/accepted_answer_id/owner_user_id/last_editor_user_id`、`tags.excerpt_post_id/wiki_post_id`、`post_links.related_post_id`、`post_history.user_id` 等）；010 落地后核对列名并同步 D-019～D-021。
- **B（B6 已转 C，剩余为 B3/B4/B5/B7/B8）**：`020`（按 B2 真实字段，`users.account_id` 可建 UK）、`005` staging + ETL（**Tags 双格式**、`import_batch` 字段、`accepted_answer_id` 的导入顺序需配合 `trg_accept_answer_check`，可用 `SET sedb.skip_tag_stats_trigger='on'` 跳过增量统计后再刷新）、`040` 索引/性能、`run_all.sql`（顺序含 030/050/060/070/080）；在 PostgreSQL 16 上重跑安全/B6/前端/RQ；B4 完成后帮助 C 取得真实数据结果。
- **共同**：确认 D-019（B6 转 C）/D-020（B6 实现口径）/D-021（010/020 阻塞）；更新两份 Word 分工方案与生成脚本（B6 现由 C 负责）；RQ3 的 `vote_given_count` 受 `Votes.UserId` 仅 8 行有值（D-017）影响，需在报告 limitation 说明或调整指标（D-006/D-017）。

## 2026-12-31 — `main`（B T5 B2：用户互动域剖析）

包含提交：`f786c04`（B2 剖析与文档）。新增 `tools/profile_b_inputs.py`、`docs/profiling/user_interaction.md`、`ai-log/B.md`；`docs/decisions.md` 增加 D-016～D-018；README 增加 B 任务进度。

### 数据 / 主要发现

- 真实数据：`bioacoustics.stackexchange.com`（2026-03-31 社区镜像）；`Users` 3,874 行、`Badges` 4,786 行、`Votes` 11,069 行。
- **Users**：`Id` 无重复；`account_id` 3,874 个不同值、无空值、无重复（可建 UK）；`Id=-1`/`AccountId=-1` 为 Community；实际没有 `EmailHash`、`ProfileImageUrl`、`Age`。
- **Badges**：`Id` 无重复；`UserId` 无空值/负值/孤儿；`Class` 1/2/3；`TagBased` 全为 False；`(user_id,name,date)` 有 19 组重复（49 行），不能建唯一约束。
- **Votes**：`Id` 无重复；`PostId` 无空值但 **242 行（2.2%）**不在 `Posts.xml`；`UserId` 仅 **8 行**有值（6 个 BountyStart、2 个 Favorite），其余 11,061 行为 NULL；`BountyAmount` 9 行（50×8、25×1）；`VoteTypeId` 12 个实际取值；`votes.user_id`/`badges.user_id` 孤儿均为 0。
- 影响：C 的 `trg_users_audit` 引用了不存在的 `email_hash`/`profile_image_url`，需修改；RQ3 的“用户投票行为”在真实数据上会非常弱；`votes.post_id` 的 242 个孤儿需先定策略。

### 变更

- **README**：当前状态更新为 B2 完成；新增 B 任务进度（B1/B2 完成，B3/B4 待做）。
- **决策**：D-016（Users 实际字段/审计触发器）、D-017（Votes.UserId 稀疏）、D-018（Votes.PostId 孤儿与候选唯一键）。
- **AI 台账**：新增 `ai-log/B.md`，记录 B 的 T6/T5 与合并过程中的 AI 参与、验证和待人工复核项。

### 验证

- `python tools/profile_b_inputs.py --site-dir data/bioacoustics.stackexchange.com --out docs/profiling/user_interaction.md` 运行通过；报告含行数、空值、主键重复、负 ID、孤儿、候选唯一键和 C/A 影响分析。
- 该报告是 B2 的交付物；不替代 A 的数据字典/ER 和 C 的 C1 查找表剖析。

### 待确认

- [ ] A/C 确认 Users 实际字段清单，修改 `080`/`docs/security.md` 中的 `email_hash`、`profile_image_url` 引用。
- [ ] A/B 确认 `votes.post_id` 242 个孤儿的策略（隔离/置 NULL/保留+NOT VALID/弱引用）。
- [ ] C 确认 RQ3 是否调整指标，或改用含 `Votes.UserId` 的官方 dump。
- [ ] 若换官方包/站点，重跑 `tools/profile_b_inputs.py` 并更新报告与 `docs/data.md`。

## 2026-12-31 — `main`（B T6 环境、数据校验与合并 `c-deliver`）

包含提交：`5eff84a`（B T6 环境与 ETL 骨架）、`e1a1ca3`（bioacoustics 数据校验与 T6 记录）、`af64f5c`（合并 `c-deliver`）、`a9a58e9`（PostgreSQL 16 集成验证记录）。`b-deliver` 分支指向 `e1a1ca3`，已包含在 `main` 中。

### 新增

- **B1 环境（T6）**：PostgreSQL 16.10 便携版（`D:/tools/postgresql-16.10/pgsql`，数据目录 `D:/pgdata/sedb`，端口 5432，数据库/用户 `sedb`，UTF8，Asia/Shanghai）；Python 3.12.10；lxml 6.1.0、psycopg 3.3.11、Flask 3.1.3；`7zr` 26.04。空库可连，`COPY` 临时表 2 行和 psycopg 连接查询已验证；Docker 因服务无法启动未使用。
- **ETL 骨架**：`etl/import_dump.py` 实现 `--help`、`--version`、`--site-dir`、`--dsn`、`--batch-size`、`--dry-run`、`--files`、`--log-level`；`--dry-run` 检查核心 8 文件与可选查找/审核文件，不连库。实际流式解析/COPY/幂等导入留给 T-3（B4）。
- **环境与目录记录**：`docs/env.md`、`docs/data.md`、`requirements.txt`、`requirements-dev.txt`、`.env.example`、`sql/README.md`、`tests/README.md`。
- **集成验证记录**：`docs/test-results/b-t6-pg16-integration.md`。
- **数据**：下载并校验 `bioacoustics.stackexchange.com`（2026-03-31 社区镜像，`flymin/stackexchange_20260331`）压缩包 1,893,635 字节，SHA-256 `8cfd761b…57000` 与 C 的记录一致；解压得到 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`，无查找表/审核公告 XML。行数：Posts 1,859、Users 3,874、Comments 1,700、Votes 11,069、Badges 4,786、PostHistory 4,688、PostLinks 112、Tags 206；`Posts.Tags` 为 `<tag1><tag2>`（583/583）。原始数据在本地 `data/`，不入 Git。

### 变更

- **合并 `c-deliver`**：`af64f5c` 将 C 的 C1–C5、`docs/decisions.md`、`CHANGELOG.md`、`tests/fixtures/`、`tools/`、`web/`、`analysis/` 合入 `main`；冲突仅 `README.md`、`docs/data.md`。
- **README**：保留 C 的 C1–C5 实现表，同时并入 B 的 T6 环境、数据与验证段落；`docs/data.md` 采用 C 的详细记录并补充 B 的 T6 复核和 22 张基线结论。
- **CHANGELOG**：本条目；C 的 `c-deliver` 条目状态更新为“已合入 `main`”。

### 验证

- `python etl/import_dump.py --help`、`--dry-run` 通过；`--dry-run` 对 bioacoustics 确认 8 个核心 XML 齐全。
- `bash tests/fixtures/run_c_local.sh sedb_c_test` 在 Windows PostgreSQL 16.10 上 **exit 0**：`030`、`080`、安全测试 `ALL SECURITY TESTS PASSED`、RQ1–RQ3 均返回结果；测试库 `sedb_c_test` 使用合成夹具，主库 `sedb` 仍为空。
- 测试过程创建了集群级角色 `db_owner`、`etl_writer`、`analyst_ro`、`web_ro`、`auditor`（`080` 使用 `IF NOT EXISTS`，可复用）。

### 已知限制 / 待办

- 本机未安装 Python 3.13，当前使用 3.12.10；当前脚本不依赖 3.13 专用特性，若课程强制 3.13 需升级并复跑。
- 当前站点 bioacoustics 只有约 1.86k 帖子；B5 的 3 组 EXPLAIN 对比可能数据量不足，是否换中等站点或写成“样本案例分析”待小组决定。
- 数据来自 `hf-mirror.com` 的社区镜像而非 Archive.org 官方原包；正式验收若要求官方包，需重新下载并核对 SHA256、文件清单与 Tags 编码。
- A 的正式 `010` 与 B 的正式 `020/050/060/070` 尚未落地；C 的 `030/080` 目前只在占位夹具上联调，真实 bioacoustics 入库、刷新、RQ 和前端冒烟待 B4 完成后重跑。
- `b-deliver` 分支保留在远端，内容已包含在 `main`；如不需要可按团队约定删除。

## 2026-12-31 — `c-deliver`（C 任务实现，已合入 `main`）

包含提交：`1c5f4c1`（C 任务实现）、`a552696`（真实 dump 剖析与 Tags 格式适配）、`2284eb3`（更新日志），以及本次补充“对 A/B 需求清单”的提交。合入提交：`af64f5c`；B 已在 Windows PostgreSQL 16.10 上用合成夹具复跑通过（见上方 B T6 条目）。

### 新增

- **C2 派生与治理层**：`sql/030_derived_governance_schema.sql`（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log` 共 7 张表，含生成列 `avg_score`、约束与局部索引）；设计说明 `docs/derived_design.md`。
- **C4 安全与隐私**：`sql/080_security.sql`（5 个角色、最小权限、`v_users_public`、`v_audit_public`、`trg_users_audit`、过程授权）；测试 `tests/security_tests.sql`；设计说明 `docs/security.md`。
- **C3 分析 SQL**：`analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`；样例结果 `docs/analysis_results.md`。
- **C5 前端**：`web/`（Flask 只读列表页：动态对象发现、权限过滤、分页、参数化）；`tests/smoke_web.py`；`docs/frontend.md`；3 张页面截图 `docs/screenshots/`。
- **C1 剖析工具**：`tools/profile_c_inputs.py`；`docs/profiling/lookups.md`、`derived_inputs.md`。
- **测试夹具与验证记录**：`tests/fixtures/`（合成夹具、B 侧占位对象、一键脚本）；`docs/test-results/`（安全 / RQ 输出、前端冒烟输出、工具冒烟日志）。
- **真实数据记录与剖析**：`docs/data.md`（来源、版本、SHA-256、文件清单、许可）；`docs/profiling/generated/bioacoustics.stackexchange.com.md`。
- **决策记录**：`docs/decisions.md` D-001～D-015（22 张基线、`web_ro` 方案 A、新增 `v_audit_public`、Tags 编码差异、数据来源等）。
- **AI 贡献台账**：`ai-log/C.md`（按总体方案附录模板逐条记录）。

### 变更

- **README**：补充当前状态（22 张基线待确认）、C 分支实现清单与链接；本次加入更新日志入口。
- **`.gitattributes`**：增加 `*.sh text eol=lf`，避免 WSL/Linux 执行脚本时受 CRLF 影响。
- **`tools/profile_c_inputs.py`**：支持 `<tag1><tag2>` 与 `tag1|tag2` 两种 Tags 编码；加入 `Tags.xml` 的标签名 / Count 对账；查找表缺失时输出完整实际枚举取值；同步更新报告说明。
- **`tests/security_tests.sql`**：覆盖静态权限矩阵、脱敏视图列检查、`web_ro` 实际拒绝访问、审计触发器（敏感更新写日志、非敏感更新不写）。

### 修复

- **C1 Tags 解析缺陷**：2026-03-31 社区版 dump 的 `Posts.Tags` 实际为 `<tag1><tag2>`，旧解析只按 `|` 拆分导致整串标签被当成一个标签；已在 `a552696` 修复，并保留旧格式兼容。
- **文档计数笔误**：`docs/derived_design.md` 的合成夹具样例计数由“4 个回答”更正为“5 个回答”。

### 数据 / 主要发现

- 实际获取的真实 dump：`bioacoustics.stackexchange.com`（`flymin/stackexchange_20260331` 社区镜像，数据截至 2026-03-31），经 `hf-mirror.com` 下载；1,893,635 字节，SHA-256 `8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000`；原始数据在本地 `data/`，不入 Git。
- 8 个核心 XML：Posts 1,859（问题 583 / 回答 1,228 / 其他类型 48）、Users 3,874、Comments 1,700、Votes 11,069、Badges 4,786、PostHistory 4,688、PostLinks 112、Tags 206；另附 `license.txt` 与 `sede-and-data-dump-schema.md`。
- 查找表 / 审核公告类 XML 全部缺失 → 证实评审的 22 张基线口径；查找表需 A/B 用官方 schema 名称 + 实际枚举值种子化；审核公告 5 张表不建。
- `Posts.Tags` 全部为 `<t1><t2>` 格式（583/583 帖）；标签标记 1,596 个、不同标签 206 个；`Tags.xml` 与 Posts 拆分结果双向一致，`Tags.Count` 全部一致。
- `ContentLicense`：三文件均为 CC BY-SA 4.0；PostHistory 有 192 行缺该属性。
- 该数据集为社区镜像，非官方 Archive.org 原包；archive.org / huggingface.co 在本机不可达。来源与限制见 `docs/data.md` 与 D-015。

### 已知限制 / 待办

- A/B 侧正式 `010/020/050/060/070` 尚未合入；C 的本地验证使用占位夹具（合成数据），不是真实入库结果。
- C3 的真实 RQ 结果、C5 的真实页面数据待 B 的 ETL 将 bioacoustics 数据导入 A/B 正式表结构后重跑；B 已在 Windows PostgreSQL 16.10 上用合成夹具复跑 C 的联调脚本（见上方 B T6 条目），正式 A/B 脚本 + 真实数据仍需复跑。
- 两份 Word 方案 / 生成脚本中仍保留“27 张表”的旧口径；按评审建议更新为 22 张基线需 A/B 确认后统一修改（不要直接改 docx）。
- 是否必须使用官方 Archive.org 原包、以及最终采用哪个站点，需小组 / 教师确认。

### 对 A / B 的需求（C 侧依赖清单，待认领）

> 以下只列 **C 的脚本 / 前端 / 报告与 A、B 正式产物联调所需** 的事项，不替代《三人具体任务分工方案》中的 A1–A9 / B1–B8；编号 `REQ-A*` / `REQ-B*` 只用于 C 分支的依赖跟踪。完成一项请勾选，并在 `docs/decisions.md` 或 PR 中附证据。
>
> **2026-12-31 更新**：B6 已由 C 接管并在 `c-b6` 实现（见上方条目）。下列 `REQ-B2`（查询视图）、`REQ-B3`（过程）、`REQ-B4`（触发器）以及 `REQ-B7` 中 `fn_orphan_report` 的部分**已转 C 完成**，不再要求 B 提供；B 剩余重点为 B3（020）、B4（005 + ETL）、B5（040 / 性能）、B7（重建）、B8（报告 / PPT）。本节保留为历史依赖清单。

#### 对 A 的需求

- [ ] **REQ-A1（阻断 / 合入前必做）**：提供正式 `sql/010_content_schema.sql` 与内容域数据字典，列名与 C 依赖一致：`tags(id)`、`post_tag(post_id, tag_id)`、`posts(id, post_type_id, score, creation_date, owner_user_id, accepted_answer_id, parent_id)`、`comments(post_id, user_id)`。这些列被 C 的 `030` 外键、`tag_stats` / `tag_cooccurrence` / `user_activity_summary` 刷新过程、RQ1 / RQ2 分析 SQL 直接依赖；列名变化会同时打断 C 的 DDL、分析 SQL 与前端。另需包含 `post_types` / `link_types` / `history_types` / `content_license` 的正式 DDL 与种子。
- [ ] **REQ-A2（阻断 / 合入前必做）**：在数据字典 / ER 中明确 **Tags 双格式**（D-014）：`<tag1><tag2>`（2026-03-31 社区镜像实测）与 `tag1|tag2`（旧 dump）都要能拆成 `post_tag`；`post_tag` 由 B 的 ETL 写入；`content_license` 覆盖 `posts` / `comments` / `post_history` 三处；`post_types` 种子至少覆盖实测 `{1, 2, 4, 5, 6}`，`link_types` 覆盖 `{1, 3}`，`history_types` 覆盖 18 个实测 ID；名称取官方 schema（随包 `sede-and-data-dump-schema.md`）。
- [ ] **REQ-A3（阻断 / 合入前必做）**：接管并确认 `docs/decisions.md`（当前由 C 代记）中的 D-001 / D-003 / D-004 / D-006 / D-010 / D-014 / D-015：22 张基线、`web_ro` 方案 A、是否接受新增 `v_audit_public`（视图总账变为 6）、RQ1–RQ2 是否移交 A/B、B 过程需 `SECURITY DEFINER`、Tags 编码、数据来源；把状态改为“已定 / 已实现”并同步给 C。
- [ ] **REQ-A4（P1）**：确认后将总体方案 / 分工方案 / 生成脚本中仍写“27 张表”的口径改为 22 张基线（评审第 8 节），重新生成两份 docx 与架构图；不要手改 docx。若采用 `v_audit_public`，同步把“对象总账”更新为 6 视图。README 的相应口径可由 C 配合更新。
- [ ] **REQ-A5（P1）**：按分工矩阵完成对 C 的设计复核：ER / 数据字典与 `030` / `080` 的字段、约束、命名一致；复核 `docs/derived_design.md` 的 `tag_stats` 公式与生成列口径；复核 `docs/security.md` 的敏感字段清单（与 B 一起确认 `users` 的 `age` 等字段是否存在）。复核意见写入 `docs/reviews.md`（或 PR 评论）。

#### 对 B 的需求

- [ ] **REQ-B1（阻断 / 合入前必做）**：提供正式 `sql/020_users_review_schema.sql`（基线 5 表：`users`、`badges`、`votes`、`vote_types`、`close_reason_types`）。`users` 必须含 C 的 `v_users_public` 与 `trg_users_audit` 依赖的列名：`id, display_name, reputation, creation_date, views, up_votes, down_votes, about_me, location, website_url, email_hash, profile_image_url, last_access_date`；若真实字段不同 / 有 `age` 等，须同步修改 `080` 的视图与 `UPDATE OF` 列表（并与 A 的记录一致）。
- [ ] **REQ-B2（阻断 / 合入前必做）**：`sql/050_views_query.sql` 提供 4 个视图：`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc`；视图不得选择 `users` 的敏感列（`about_me`、`location`、`website_url`、`email_hash`、`profile_image_url`、`last_access_date`、`account_id`），因为 C 的 `080` 会把这些视图授给只读角色。
- [ ] **REQ-B3（阻断 / 合入前必做）**：`sql/060_procedures.sql` 提供 `sp_refresh_tag_stats()`、`sp_refresh_tag_cooccurrence()`、`sp_refresh_user_activity()`、`sp_run_analysis(...)`（若保留 `fn_orphan_report` 一并提供）。四者必须以 `SECURITY DEFINER` 实现（`080` 只授予 EXECUTE，不授予派生表 / 分析结果表的写权限）；`sp_run_analysis` 写 `requested_by = session_user`；`sp_refresh_tag_stats` 不得写生成列 `avg_score`；`sp_refresh_user_activity` 需包含零活跃用户；`sp_refresh_tag_cooccurrence` 做全量重算；`sp_run_analysis` 写 `analysis_result.payload` 时遵守 `docs/derived_design.md` 2.5（不得写个人敏感字段）。
- [ ] **REQ-B4（阻断 / 合入前必做）**：`sql/070_triggers.sql` 提供 `trg_accept_answer_check` 与 `trg_tag_stats_inc`；`trg_tag_stats_inc` 对 `post_tag` 增删按受影响 tag 重算 `tag_stats`（不要逐行加减 `avg_score`）；批量导入期间先禁用 / 延迟触发器，导入后统一调用刷新过程；C 的 `080` 另建 `trg_users_audit`，不要重复。
- [ ] **REQ-B5（阻断 / 合入前必做）**：ETL `etl/import_dump.py`（及 `005_staging.sql`、`run_all.sql`）：
  - **Tags 解析必须同时支持 `<tag1><tag2>` 与 `tag1|tag2`**，拆成 `post_tag`；先用已下载的真实数据 `data/bioacoustics.stackexchange.com`（本地已有；队友可按 `docs/data.md` 重新下载）验证；
  - 写 `import_batch`（字段按 `030`；行数 / 状态 / 来源文件 / SHA-256；`rows_*` 口径与评审 §5 的最终决定一致）；
  - 核心文件按依赖顺序导入；孤儿行按 A/B 决定的策略处理；`stg_*` 前缀保持（`080` 按 `stg_%` 授权）；ETL 禁用 DTD / 外部实体（XXE）；
  - 真实数据实测 PostHistory 有 192 行无 `ContentLicense`（按 NULL 处理）；`Posts` 有 4 / 5 / 6 类型，查找表种子需覆盖；`run_all.sql` 顺序包含 `030` 与 `080`；
  - 提供 `docs/etl.md` 的可复现命令（C 可按它复跑）。
- [ ] **REQ-B6（P1）**：`sql/040_indexes.sql` 不重复创建 C 在 `030` 已建的局部索引（D-009：`tag_cooccurrence_tag_b_idx`、`import_batch_started_idx`、`import_batch_name_started_idx`、`analysis_job_rq_created_idx`、`audit_log_occurred_idx`）；核心表索引按评审 §6 补齐；导入真实数据后执行刷新过程，并帮助 C 产出真实的 RQ 结果与前端数据。
- [ ] **REQ-B7（P1）**：种子 `vote_types`（覆盖实测 12 个 ID）与 `close_reason_types`（是否保留请与 A/C 确认）；`fn_orphan_report` 若最终保留请提供；与 A 共同确认 `Users` 字段 / 敏感列（如 `age`）并同步 `080`。
- [ ] **REQ-B8（P1）**：在 A/B 正式脚本落地后，把 `stg_*` 表名、`import_batch` 的写入方式、`sp_*` 实际签名、`run_all.sql` 顺序发到分支 / PR，供 C 更新 `080`、`analysis` 与前端联调；使用 PostgreSQL 16 从零复跑 `tests/security_tests.sql` 与 `tests/smoke_web.py`（合成夹具已在 Windows PG16 复跑；正式 A/B 脚本 + 真实数据仍需复跑）。

#### 共同 / 待小组确认

- [ ] 确认 D-001（22 张基线）、D-003（`web_ro` 方案 A）、D-004（新增 `v_audit_public`，视图总账 6）、D-006（RQ 是否重新分工）、D-010（B 过程 `SECURITY DEFINER`）、D-014（Tags 双格式）、D-015（社区镜像 / 官方 Archive.org 原包）。
- [ ] 确认 `close_reason_types` 与 `fn_orphan_report` 的去留；确认最终使用哪个站点 / 版本；若必须官方 Archive.org 原包，获取后重跑 `tools/profile_c_inputs.py` 并核对 Tags 编码与文件清单。
- [ ] 合入顺序：C 的 `c-deliver` 已合入 `main`；待 A/B 正式脚本落地 → PostgreSQL 16 从空库跑 `run_all.sql` → 导入真实数据 → 刷新 → 安全测试 → RQ → 前端冒烟 → 更新 CHANGELOG / decisions / README；C3 / C5 的真实结果由 C 在导入后回填。

## 2026-12-31 — `main`

- **`d51fa5c` 文档**：新增 [`docs/review/plan-alignment-review.md`](docs/review/plan-alignment-review.md)（开工前评审：表数基线、脚本编号、`web_ro` 权限、对象总账、孤儿策略等），并在 README 的文档表加入链接。
- **`b06820e` 文档**：新增两份课程设计 Word 方案（总体设计方案、三人具体任务分工方案）、生成脚本（`generate_plan_docx.py`、`make_task_plan_docx.py`、`make_figures.py`）、配图 `figures/`、`README.md`、`.gitignore`、`.gitattributes`。
- **`8125745` 初始化**：仓库初始提交（仅 `README.md`）。
