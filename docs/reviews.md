# 复核记录（docs/reviews.md）

- 记录人：A（本文件应由 C 汇总；A 先记录 A 负责的复核项）
- 记录日期：2026-12-31
- 评审依据：分工方案第 2.3 节（结论只写“通过 / 修改后通过 / 不通过”）、第 6 章接口约定、`docs/review/plan-alignment-review.md`
- 评审范围：A 的 010/015/ER/字典 + C 的 030/080 + C 在 `c-b6` 接管的 B6 050/060/070 + B2 剖析与 B 的 020/ETL 接口
- 分支状态：本 A 分支基于 `e1a1ca3`；评审期间观察到 `origin/main` 已前进到 `badac61`（合入 C、B2）、`origin/c-b6` 为 `438cf8c`。A 按“后续统一整合”没有自动合并；以下对 main/c-b6 的评审基于实际读到的文件。
- **后续状态（C 在 `c-finish` 补记，2026-12-31）**：本文是评审当时的记录，其中的“B 的 020 未交付 / 060、070 待 PG16 复跑 / favorite_count 冲突”等阻塞均已解除：A 的 010/015、B 的 020/005/040/ETL 已合入；C 的 050 已移除 favorite_count（D-028），080 已按 B2 修正（D-008/D-016）；真实数据上 security/B6/RQ/web 全部通过，B 在 PG16 上完成真实数据 security/RQ/web 与 B6 合成夹具。当前唯一流程性缺口是 G4 主库导入与 PG16 真实库再跑一次 B6，见 `docs/acceptance.md`、`docs/test-results/c-real-data-validation.md`。评审时点的“修改后通过”意见保留在正文中。

## 1 A 自检（requirements / 内容域）

| 检查项 | 结论 | 证据 / 缺口 |
|---|---|---|
| 内容域 10 表 010 在空库执行 | 通过 | PostgreSQL 16.16 空 schema 执行成功；`docs/test-results/a-content-schema-pg16.txt` |
| `010` 的 10 表、PK/FK/UK/CHECK 与字典一致 | 通过（A 自检） | 逐列映射见 `docs/data_dictionary_content.md`；PG16 约束测试 12 项负例全部被拒 |
| 内容域字段映射 100% | 通过（A 自检） | 5 个核心 XML 的实际属性全部有目标；3 个字段抽样回查 XML；`docs/data_dictionary_content.md` §10 |
| 3 个 RQ、8 条 BR | 通过（A 自检） | `docs/requirements.md` 第 5、6 节；RQ 验收 SQL 由 C 的 `analysis/RQ*.sql` 实现；RQ3 已注明 Votes.UserId 仅 8 行的限制 |
| 22 表 ER + 可选 5 表 | 通过（A 自检） | `docs/er_model.drawio` / `er_model.png`；22 基线彩色 + 5 可选灰虚线 |
| 规范化论证 1NF/2NF/3NF/BCNF | 通过（A 自检） | `docs/design_notes.md` §5 |
| B/C 对 requirements、ER 的正式复核 | **待 B/C 正式结论** | B2/C1/C B6 已可核对；本文件仍需 B/C 明确“通过/修改后通过/不通过” |

**A 自检结论：通过（A 域）**；B/C 的正式评审与 B 的 020/ETL 复核尚未闭合。

## 2 C2 派生/治理域 DDL：`sql/030_derived_governance_schema.sql`

- 评审对象：`c-deliver`/`c-b6` 的 `030`（A 在 `c-b6` 上读过同版本）
- A 的复核结论：**通过（就 A 域接口）**
- 已核对：
  - `tag_stats.tag_id → tags.id`、`user_activity_summary.user_id → users.id`：A 的 010 已有 `tags.id`；`users.id` 由 B 的 020 提供。
  - `tag_stats.avg_score` 是生成列，B 的 `sp_refresh_tag_stats` 不应写该列（D-013）。
  - `tag_cooccurrence` 的复合 PK 与 `tag_a_id < tag_b_id` CHECK 与 RQ1 的无序对口径一致。
  - `analysis_result(job_id, row_no)` UK、`import_batch`、`audit_log` 字段与 C 的派生设计一致。
  - 在 PG16.16 上，将 C 的 030 应用于 A 的 010 + 最小 `users` 占位后创建成功（7 张表，COMMIT）；这不是 B 的正式 020，只用于接口验证。证据：`docs/test-results/a-c030-compat-pg16.txt`。
- 要求：
  - C 的 030 对 `tags`/`users` 的 `ON DELETE CASCADE` 只用于派生表，可接受；A 的源内容表坚持 `NO ACTION`。
  - 最终以 B 的 020 合入后复跑为准。

## 3 C4 安全域 DDL：`sql/080_security.sql`

- 评审对象：`c-deliver` 的 080 与 `c-b6` 的 080。
- A 的复核结论：**修改后通过（A 域接口已核对；前提：B 的 020 落地并整库复跑）**；c-deliver 旧版曾阻塞，c-b6 已按 B2 修正。
- 已核对：
  - 080 的 `etl_writer` / `analyst_ro` / `web_ro` 授权表清单包含 A 的 10 张内容表，与 A 的表名一致。
  - `web_ro` 方案 A（非敏感基表 + 脱敏视图）；`users` 走 `v_users_public`，`audit_log` 走 `v_audit_public`。
  - A 的 010 不授予任何角色权限；角色/授权全在 080。
  - `v_audit_public` 使视图总账为 6（4 个查询视图 + `v_users_public` + `v_audit_public`）；A 接受（D-004）。
  - **c-b6 已按 B2 修正**：`trg_users_audit` 的 `UPDATE OF` 与函数体只使用 `about_me`、`location`、`website_url`、`last_access_date`，不再引用不存在的 `email_hash`/`profile_image_url`；`v_users_public` 保持 7 个公开列。A 确认该修正方向。
- 仍未完成：
  1. c-deliver 旧版（目前仍在 `main`）仍引用 `email_hash`/`profile_image_url`；合并时**必须带上 c-b6 的 080 修正**，否则 080 在新环境会失败（D-008/D-016）。
  2. 080 依赖 B 的 020 与 050/060/070；B 的 020 未交付，无法做全库空库执行。C 的 B6 050 还有 `favorite_count` 冲突（见 §3.1）。
  3. `Users` 的 `AccountId` 实际存在，`v_users_public` 不暴露，符合 D-008；`AccountId` 无重复可 UK（B2），B 的 020 应采纳。

## 3.1 C 接管的 B6：`050_views_query.sql` / `060_procedures.sql` / `070_triggers.sql`

- 评审对象：`origin/c-b6`（`438cf8c`）
- 范围确认：B6 转由 C 接管，A 确认该分工范围（D-019）；B 保留 B3/B4/B5/B7/B8。A 不改 C 的 B6 文件。
- **050 视图**：
  - 4 个视图的名称/列名与 A 的 010/020 接口基本一致；`v_question_detail` 的**唯一 A 侧冲突**是 `q.favorite_count`。
  - 实测（A 的 010 + 最小 users 占位 + A 的 015 + C 的 030）：原版 050 报 `column q.favorite_count does not exist`；仅删除该列后 4 个视图全部创建成功。证据：`docs/test-results/a-b6-050-interface-check.md`。
  - 结论：**修改后通过**；C 需删除 `q.favorite_count`（D-028），其余 A 列兼容。
- **060 过程 / 070 触发器**：
  - A 只做了列级接口检查：未发现除 `posts.favorite_count` 之外的 A 列缺失；`tag_stats.avg_score` 未被写入（D-013）；`trg_accept_answer_check` 使用 `parent_id`/`accepted_answer_id`，A 的 010 有。
  - 尚未在正式 B 的 020 + 真实数据上运行；A 不对“全绿”作结论。
  - B6 的 `sp_run_analysis`/`fn_orphan_report` 与 B 的 ETL/索引接口仍需 B 确认。
- 结论：**B6 050 修改后通过；060/070 待 B 的 020 + PG16 正式复跑**。

## 4 B 的 B2 / 020 / ETL（评审当时的记录；后续已交付）

- B2：`origin/main` 的 `docs/profiling/user_interaction.md` 已完成；A 已读并复核关键结论：
  - Users 3,874 行、12 个实际字段；无 `EmailHash`/`ProfileImageUrl`/`Age`；`AccountId` 3,874 个不同值、无空值/重复，可 UK；`Id=-1`/`AccountId=-1` 是 Community；`DisplayName` 52 个重复不能当唯一键。
  - Badges 4,786 行；`(UserId,Name,Date)` 19 组/49 行重复，不建 UK；`UserId` 无孤儿；`Class` 1/2/3；`TagBased` 全 False。
  - Votes 11,069 行；`PostId` **242 行孤儿**（2.2%）；`UserId` 仅 8 行有值（6 BountyStart、2 Favorite）；`VoteTypeId` 12 个；`BountyAmount` 9 行。
- 未收到：`sql/020_users_review_schema.sql`、`sql/005_staging.sql`、`etl/import_dump.py` 的完整实现、`sql/040_indexes.sql`、`sql/run_all.sql`、B3/B4/B5/B7/B8 正式交付。
- A 不能评审不存在的 020/ETL/040；按 DoD 视为未完成，待 B 合入后 2 天内补评。
- 给 B 的接口要求：
  1. **`users` 必须保留 `Id=-1` 的哨兵行**（A2 的内容表有 18/22/8/149 个 `-1` 引用；B2 确认 Users 含该行）。若 ETL 丢掉它，A 的 015 外键会失败。
  2. **020 建好 `users` 后执行 015**；`run_all.sql` 采用 `005 → 010 → 020 → 015 → 030 → ...`；015 已有 users 存在性检查与可重复执行。
  3. 020 的 `users` 按 B2 的 12 个实际列；`account_id` 可 UK；不造 `email_hash`/`profile_image_url`/`age`（C 的 c-b6 080 已按此修正）；`votes.post_id` 242 孤儿需先定策略（不要直接建严格 FK）；`votes.user_id` 可建可空 FK 但几乎全 NULL；`badges` 不建 `(user_id,name,date)` UK。
  4. 020 的 `votes` 引用 A 的 `posts`；A 的 010 先建 `posts`，不会因顺序阻塞 B。
  5. ETL 映射：`comments.user_display_name` 要写；不写 `posts.favorite_count`（源不存在）；`posts.tags` 不落列；Tags 双格式拆分；`-1` 哨兵保留；PostHistory 缺失许可写 NULL。
  6. 索引：A 的建议见 `docs/design_notes.md` §6.2；`tags.tag_name` 的 UNIQUE 已由 010 建立，040 不重复。
- 复核结论（当时）：**B2 已复核；B3/B4/B5/B7/B8 未评审（文件未交付）**。后续状态：B3/B4/B5/B7/B8 已合入并在真实数据/PG16 上自动验证通过；**B 的正式书面签收/对 requirements、ER 的逐条评审仍待 B 本人补**（A/C 不代签）。

## 5 C1 / C3 / C5 的 A 侧意见（非 A 主责）

| 项 | A 意见 | 依据 |
|---|---|---|
| C1 查找表剖析 | 认可真实数据结论：3 个查找 XML 缺失；actual PostTypes 5 个、HistoryTypes 18 个、LinkTypes 2 个；Tags 为 angle 格式 | A2 独立复核一致 |
| C1 的 CloseReasonTypes | 当前数据没有独立引用列，是否保留由 A/B 定；A 不把它当作 27 表基线的一部分 | 评审 §1；C 的 lookups.md |
| C3 分析 SQL | RQ 定义与 A 的 requirements 一致；但 RQ1/RQ2 是否移交 A/B 是 D-006，需全员决定；A 不擅自挪文件。RQ3 的 Votes.UserId 限制已写入 requirements | `docs/requirements.md` §5、`docs/decisions.md` D-006/D-017 |
| C5 前端 | A 不作前端评审；`web_ro` 不能直接读 users 敏感列的口径已由 C 的 080 设计，验收看安全测试 | C 的 C4/C5 |

## 6 关闭条件（G1/G3 前）

1. C 修改 B6 050 的 `q.favorite_count`（D-028），并在 A 的 010 + B 的 020 下复跑 050/060/070/080；A 复核。
2. B 交付 020/005/ETL/040/run_all；A 复核 `users` 的 12 个实际列、`Id=-1`、`votes.post_id` 242 孤儿策略、`vote_types`/`close_reason_types` 种子。
3. B 的 `run_all.sql` 纳入 010→020→015 顺序；A 在 PG16 复跑 `005→010→020→015→030→...`。
4. C 的 080 c-b6 修正合入 main；`docs/decisions.md` 记录 D-004/D-008/D-014/D-016/D-028 的最终状态。
5. B/C 对 `docs/requirements.md` 的 FR/BR/RQ 与 `docs/er_model.drawio` 给出“通过/修改后通过/不通过”；A 据此修 requirements/ER/字典。
6. A 的 G1 ER 冻结版本以本次 `docs/er_model.drawio` 为准；之后结构变更只记录待办。
