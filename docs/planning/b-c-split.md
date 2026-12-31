# B / C 剩余任务分配方案（执行记录）

- 日期：2026-12-31
- 来源：B 的《B_C剩余任务分配方案_给C.md》（2026-12-31，待讨论稿）
- 状态：**C 已按该方案接管 B6 并开始实现**（分支 `c-b6`）；B 侧的确认与 A 的前置依赖仍待完成
- 关联：`CHANGELOG.md`、`docs/decisions.md`、`sql/README.md`、`tests/README.md`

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

## 3  阻塞与待确认

1. **A 的 `010_content_schema.sql`、`docs/requirements.md`、`docs/er_model.*`、`docs/data_dictionary.md` 尚未进入仓库**：B3/B4/B5/B6/B7 的正式联调都依赖它们。C 的 B6 目前按 A 的预期列名 + B2 的 users 实际字段在合成夹具上验证；A 的 010 落地后须立即核对列名并重跑（见 `docs/decisions.md` D-019/D-020）。
2. **B 的 020 尚未落地**：`050/060/070` 的 users 相关引用以 B2 实际字段为准；若 B 的 020 列名不同，同步更新 050/080 与测试。
3. **B4 尚未实现**：真实数据导入未完成；C3/C5 真实结果、B6 在真实数据上的 `sp_run_analysis` / RQ / 前端数据待 B4 完成后重跑。B 已有 CLI 骨架 `etl/import_dump.py`。
4. **C6/C7/C8 是否因 B6 被挤压**：原方案建议如被挤压可由 B 接 README 技术段或部分统稿/验收；当前 C 已同时交付 B6 的文档草稿，后续以实际进度再议。
5. **B5 性能实验站点**：bioacoustics 约 1.86k 帖子，EXPLAIN 对比可能不明显；是否换中等站点或写成“样本案例分析”待小组决定（D-015 的扩展问题）。
6. **Word 分工文档**：两份 docx 及其生成脚本中 B6 仍记为 B 负责；需要确认后更新 `generate_plan_docx.py` / `make_task_plan_docx.py` 并重新生成（不要手改 docx）。本次未改 Word 生成脚本。

## 4  下一步（B6 完成后的联调顺序）

1. A 给出一版最小可用 `010` + ER + 数据字典（表名/列名/主键/外键）；
2. B 落地 `020`、`005`、ETL 与 `040`；B 的 `run_all.sql` 按 `005 → 010 → 020 → 030 → 040 → 050 → 060 → 070 → 080` 顺序；
3. 在 PostgreSQL 16 上从空库执行 `run_all.sql`，导入 bioacoustics 真实数据，运行 `sp_refresh_*`；
4. 重跑 `tests/security_tests.sql`、`tests/b6_objects_tests.sql`、`tests/smoke_web.py`、RQ1–RQ3，更新 `docs/test-results/`；
5. 更新 CHANGELOG、decisions、README；C 提供报告第 6 章 / PPT 第 8 页定稿材料，B 整合报告 5–8 章与 PPT。
