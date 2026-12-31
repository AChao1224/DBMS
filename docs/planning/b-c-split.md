# B / C 剩余任务分配方案（执行记录）

- 日期：2026-12-31
- 来源：B 的《B_C剩余任务分配方案_给C.md》（2026-12-31，待讨论稿）
- 状态：**已执行完毕**。C 接管的 B6 已合入 `main`；A 的 010/015、B 的 020/005/040/ETL 已合入；真实数据全链路复跑与 C6/C7/C8 收尾在 `c-finish` 分支完成
- 关联：`CHANGELOG.md`、`docs/decisions.md`、`sql/README.md`、`tests/README.md`、`docs/test-results/c-real-data-validation.md`

## 1  分配结论

**C 接手 B6（`050_views_query.sql`、`060_procedures.sql`、`070_triggers.sql` 及对应测试、报告第 6 章草稿、PPT 第 8 页内容）**；B 保留 B3（020）、B4（005 + ETL）、B5（040 + 性能）、B7（从零重建）、B8（报告 5/7/8 章与 PPT 5/7 页）。A 的 A1–A9 不变。

| 任务 | 原属 | 主责 | 主要交付 | 依赖 / 备注 |
|---|---|---|---|---|
| B3 用户域 DDL | B | **B** | `sql/020_users_review_schema.sql` | B2 已确认 users 实际字段；A 的 010 / 字典 |
| B4 staging + ETL | B | **B**（C 协助 Tags / `import_batch` / 校验） | `sql/005_staging.sql`、`etl/import_dump.py`、`docs/etl.md`、`run_all.sql` | A 的 010 / 字典；C 的 030 `import_batch` |
| B5 索引与性能 | B | **B**（C 复核 RQ 的 EXPLAIN） | `sql/040_indexes.sql`、`docs/performance.md` | 需要 B4 数据；不要重复 C 的 030 局部索引 |
| **B6 视图 / 过程 / 触发器** | B | **C** | `050_views_query.sql`、`060_procedures.sql`、`070_triggers.sql`、B6 测试、报告第 6 章草稿、PPT 第 8 页 | A 的 010（待）；B 的 020（待）；C 的 030 / 080 |
| B7 从零重建 | B | **B**（C 验证 C 脚本） | `docs/rebuild_log.md`、README 技术段 | B4/B5/B6 完成后 |
| B8 报告 / PPT | B | **B**（C 统稿） | 报告 5–8 章、PPT 5/7 页 | 第 6 章由 C 提供，B 整合 |
| C3 / C5 真实数据复跑 | C | **C** | 真实 RQ 结果、前端真实数据 | 依赖 B4 |
| C6 / C7 / C8 交付收尾 | C | **C** | 报告 / PPT / 验收 / 打包 | 依赖全组 |
| A1–A9 | A | **A** | 需求 / ER / 010 / 字典 / 报告 1–4 | 不在本次 B/C 分配范围 |

粗估与讨论要点（来自原方案）：B 在 B3/B4/B5/B7/B8 约 5–7 人日；C 在 C3/C5 真实数据复跑与 C6/C7/C8 之外增加 B6 后约 5–6.5 人日。B4 的 C 协助范围建议为 Tags 拆分 / `import_batch` / 校验，不改 ETL 主责。

## 2  C 接管 B6 的范围与实现状态

C 负责并已在 `c-b6` 分支实现：

- `sql/050_views_query.sql`：`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc`；
- `sql/060_procedures.sql`：`sp_refresh_tag_stats()`、`sp_refresh_tag_cooccurrence()`、`sp_refresh_user_activity()`、`sp_run_analysis(...)`、`fn_orphan_report()`；
- `sql/070_triggers.sql`：`trg_accept_answer_check`、`trg_tag_stats_inc`（另含 2 个触发器支撑函数）；
- 测试：`tests/b6_objects_tests.sql`（视图、过程幂等、`sp_run_analysis`、2 个触发器、孤儿报告）；
- 报告第 6 章草稿：`docs/report/06_views_triggers_procedures.md`；PPT 第 8 页内容：`docs/report/ppt_slide_08.md`；
- 对象总账：**6 视图 + 4 过程 + 3 触发器 + 1 函数**；
- 按 D-010 用 `SECURITY DEFINER` 实现过程（PUBLIC 默认 EXECUTE 已收回）；`sp_run_analysis.requested_by = session_user`；
- 按 D-013 不写 `tag_stats.avg_score` 生成列；
- 不重复创建 D-009 已列出的局部索引；
- 安全修正（原方案第 49 行）：`080` 的 `trg_users_audit` 已按 B2 真实字段（D-016）删除 `email_hash`、`profile_image_url` 引用；`v_users_public` 复核为 7 个公开列；夹具与安全测试同步更新。

## 3  已解除的阻塞（原状态）

以下为 2026-12-31 早期记录的阻塞，均已在后续提交中解除：

1. **A 的 010/015 已合入**（`c8071a0`，含 `docs/requirements.md`、ER、数据字典）；B6 的列名已与正式 010 对齐（`v_question_detail` 删除 `favorite_count`），A 的 `a-sync` 已把报告 1–4 的旧状态句同步（并入 `c-finish` 的 9228be4）。
2. **B 的 020 已合入**（`308f823`）；`050/060/070/080` 与 B2/020 的真实字段一致，测试同步更新。
3. **B4 已实现并合入**（`308f823`）；真实 bioacoustics 数据已在 B 的 PG16 测试库与 C 的 PG14.25 独立库 `sedb_c_real` 导入；C 的 security/B6/RQ/web 已在真实数据上重跑（见 `docs/test-results/c-real-data-validation.md`）。
4. **C6/C7/C8 已完成**：报告 9–11 章与 PPT 9–11 页、README、`ai-log/summary.md`、最终 Word/PPT、两份 Word 分工方案更新在 `c-finish`；最终验收与证据索引见 `docs/acceptance.md`、`docs/report/11_division_summary.md` 与 `ai-log/summary.md`。
5. **B5 性能实验站点**：维持 bioacoustics 小站点“样本案例分析”口径（D-015 待小组最终确认是否换中等站点）；B5 的 4 组 EXPLAIN 已合入。
6. **Word 分工文档**：`generate_plan_docx.py`、`make_task_plan_docx.py` 已更新（B6 归 C；22 张基线 + 5 张可选扩展 = 有文件时 27 张），并重新生成两份 `.docx`。

## 4  最终状态

1. 建库顺序以 `sql/run_all.sql` 为准：`005 → 010 → 020 → 015 → 030 → 040 → 050 → 060 → 070 → 080`；B4 ETL 末尾刷新派生层并构建 `fk_votes_post`（NOT VALID）。
2. 已在 PostgreSQL 16.10（B，测试库 `sedb_b4_test`/`sedb_c_test`）与 PostgreSQL 14.25（C，独立库 `sedb_c_real`）完成：建库、真实数据导入、security/RQ/web、B6 对象测试（C 在真实数据、B 在合成夹具）。
3. **唯一未闭环项**：主库 `sedb` 的最终导入/G4 验收（PG16）由 B/小组决定；本方案不修改空主库。B6 的真实数据复跑已在 C 的 PG14.25 独立库完成，未在 PG16 真实库上单独再跑一次 B6（B 的 PG16 真实库已通过 security/RQ/web 与 B4 验证）。
4. 报告与 PPT 已统稿：`docs/report/01..11`、最终 Word/PPT（见 README）；`ai-log/summary.md` 汇总三人 AI 贡献；两份 Word 分工方案已按真实归属与 22/27 表口径重新生成。
