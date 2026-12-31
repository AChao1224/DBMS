# 复核记录（docs/reviews.md）

- 记录人：A
- 记录日期：2026-12-31
- 评审依据：分工方案第 2.3 节（结论只写“通过 / 修改后通过 / 不通过”）、第 6 章接口约定、`docs/review/plan-alignment-review.md`
- 当前基线：A 的 `a-deliver` 已合入 `main`；B2/B3/B4/B5/B7/B8 与 C 的 030/080/B6 均已在 `main`。本文件由 A 按加入 `a-sync` 时的 `main` 状态更新。
- 复核方式：A 阅读 B/C 的正式文件与 B4/B6/B7 的测试记录；A 没有在 B 的 Windows PostgreSQL 16.10 环境中重新执行 B 的测试。A 的本地 PG16.16 只用于 A 域 010/015 与接口检查。

## 1 A 自检（requirements / 内容域）

| 检查项 | 结论 | 证据 / 缺口 |
|---|---|---|
| 内容域 10 表 010 在空库执行 | 通过 | PostgreSQL 16.16 空 schema；`docs/test-results/a-content-schema-pg16.txt`；B4 真实库也使用 010 |
| 010 的 PK/FK/UK/CHECK 与字典一致 | 通过（A 自检） | `docs/data_dictionary_content.md`；12 个负例测试通过 |
| 内容域字段映射 100% | 通过（A 自检） | 5 个核心 XML 全部实际属性有目标；3 个字段抽样回查 |
| 3 个 RQ、8 条 BR | 通过（A 自检） | `docs/requirements.md` §5/§6；RQ3 已注明 Votes.UserId 限制 |
| 22 表 ER + 可选 5 表 | 通过（A 自检） | ER 已按 B3 实际列更新；`docs/er_model.drawio` / `.png` |
| 规范化论证 1NF/2NF/3NF/BCNF | 通过（A 自检） | `docs/design_notes.md` §5 |
| A 的 010/015 在真实 ETL 中使用 | 通过 | B4 `docs/test-results/b-b4-integration.md`：8 文件/28,294 行、post_tag 1,596、重跑不翻倍 |
| B/C 对 A 的 requirements/ER 的逐条书面评审 | **待 B/C 正式记录** | 代码已合并；A 未把合并等同于逐条文字评审，不伪造“通过” |

**A 自检结论：A 域通过；A 对 B3–B8 的正式复核见 §3。**

## 2 C 的派生/治理、安全与 B6

### 2.1 C2 `030_derived_governance_schema.sql`

- 复核结论：**通过**。
- `tag_stats.tag_id → tags.id`、`user_activity_summary.user_id → users.id` 与 A 的 010、B 的 020 一致；`tag_stats.avg_score` 是生成列，B 的刷新过程/触发器不写入。
- `tag_cooccurrence` 复合并 PK + `tag_a_id < tag_b_id`、`analysis_result(job_id,row_no)` UK、`import_batch`、`audit_log` 与 C 的派生设计一致。
- A 的本地 PG16 测试（010 + users 占位 + 015 + C 030）创建成功；见 `docs/test-results/a-c030-compat-pg16.txt`。B4 的真实库也有 030。

### 2.2 C4 `080_security.sql`

- 复核结论：**通过（A 域接口）**。
- 080 已按 B2 删除 Users 不存在的 `email_hash`/`profile_image_url` 审计引用；`v_users_public` 保持 7 个公开列。B2 的 12 个实际列与 B3 一致。
- 080 授予 A 的 10 张内容表给 `etl_writer`/`analyst_ro`/`web_ro`，与 A 的表名一致；A 的 010 不授予权限。
- 视图总账 6（4 个查询视图 + `v_users_public`/`v_audit_public`）、过程 4、触发器 3、函数 1（D-004）。
- 旧 `c-deliver` 的 080 阻塞已在 main 中修复，不再是待办。

### 2.3 C 接管的 B6 `050/060/070`

- 复核结论：**通过（合成夹具 + A 域接口）；真实数据复跑仍待补**。
- 050 已从 `v_question_detail` 删除 `posts.favorite_count`；A 的 010 与之兼容。A 的接口测试见 `docs/test-results/a-b6-050-interface-check.md`。
- 060 的刷新过程不写 `tag_stats.avg_score`（D-013）；`sp_run_analysis` 使用 `session_user`；070 的 `trg_accept_answer_check` 使用 A 的 `parent_id`/`accepted_answer_id`。B6 在 B 的 PG16.10 合成夹具上通过（`docs/test-results/b-b6-pg16-integration.md`）。
- **未完成**：`tests/b6_objects_tests.sql` 的固定断言仍以合成夹具为主，未在 B4 的真实 bioacoustics 数据上重跑（与截图第 4 项一致）。因此不能写“B6 在真实数据上全绿”。

## 3 A 对 B3–B8 的正式复核

| 任务 | 交付物 | A 复核结论 | 复核依据 / 备注 |
|---|---|---|---|
| B3 | `sql/020_users_review_schema.sql` | **通过** | `users` 12 个实际字段、`Id=-1`、`account_id NOT NULL UNIQUE`；`badges.name text`、`class IN (1,2,3)`、`tag_based boolean`、不建 `(user_id,name,date)` UK；`votes` 的 `post_id` 先不建 FK、`025` 后建 `NOT VALID`；`vote_types`/`close_reason_types` 种子，名称不建 UK。与 B2、A 的 010/015 一致。 |
| B4 | `005_staging.sql`、`etl/import_dump.py`、`025_votes_post_fk_not_valid.sql`、`docs/etl.md` | **通过（独立测试库）** | `b-b4-integration.md`：真实导入 28,294 行、`post_tag` 1,596、`rows_rejected=0`、重跑不翻倍；安全/RQ/前端均过；242 个 `votes.post_id` 历史孤儿用 `NOT VALID` FK + `fn_orphan_report`。主库 `sedb`/G4 最终验收仍待确认。 |
| B5 | `sql/040_indexes.sql`、`docs/performance.md` | **通过（样本）** | 19 个 B 的 B-tree 索引；4 组 EXPLAIN 前后对比；不重复 C 的 030 局部索引、不重复 `tags.tag_name` 唯一索引；已注明 1.86k 帖子的样本局限。 |
| B7 | `sql/run_all.sql`、`docs/rebuild_log.md` | **通过（测试库）** | `run_all.sql` 顺序为 005→010→020→015→030→040→050→060→070→080；025 由导入流程在导入后执行；全新 `sedb_rebuild_test` 重建验证。主库 `sedb` 是否最终导入待定。 |
| B8 | `docs/report/05_physical.md`、`07_etl.md`、`08_performance.md`、`docs/report/ppt_slide_05.md`、`ppt_slide_07.md` | **通过（草稿）** | 与 A 的 010/015、B3/B4/B5 实际交付一致；最终 Word/PPT 合稿仍由 C/全员完成。 |
| C1/C2/C3/C4/C5 | C 的交付 | **通过（A 域接口）** | 详见 §2；C5 前端与 C3 真实 RQ 结果由 B/C 的正式验证记录支撑，A 不代替其性能/安全签字。 |

> B3–B8 的正式复核结论均为“通过（或注明测试库/草稿）”；不再使用“B3/B4/B5/B7/B8 未交付、无法评审”。真实主库导入、B6 真实数据重跑、最终合稿是剩余收尾，不是 A 对 B 文件的未复核。

## 4 A 的 requirements/ER 的 B/C 评审状态

- B/C 的代码/文档已使用并合并 A 的 010/ER/requirements；但未看到 B/C 对 `docs/requirements.md`、`docs/er_model.drawio` 的逐条书面“通过/修改后通过/不通过”记录。
- A 不把“已合并”冒充“逐条评审”；该条仍列待办；如 B/C 确认无异议，请在本文件补一行结论。
- A 的 010/015 已被 B4 真实数据导入使用，ER 已按 B3 实际列修正；这不是 B/C 的 formal sign-off，但证据在 B4 测试记录中。

## 5 关闭条件（当前收尾）

1. **主库/G4**：是否把真实数据最终导入空库 `sedb` 并确认为最终验收库（B4 目前用 `sedb_b4_test`/`sedb_rebuild_test`）。
2. **B6 真实数据**：C 的 `tests/b6_objects_tests.sql` 固定断言仍以合成夹具为主，需在真实 bioacoustics 数据上重跑并留证据。
3. **Word/PPT**：最终 Word/PPT 合稿，以及两份 Word 分工方案中的 B6 归属、22/27 表口径同步（当前主文档仍待更新）。
4. **B/C 对 A 的书面评审**：补一条通过/修改后通过/不通过的记录（§4）。
5. `close_reason_types` 去留、官方 Archive.org 原包与否，仍按 `docs/decisions.md` 的全员决策处理。
