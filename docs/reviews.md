# 复核记录（docs/reviews.md）

- 记录人：A（本文件应由 C 汇总；A 先记录 A 负责的复核项）
- 记录日期：2026-12-31
- 评审依据：分工方案第 2.3 节（结论只写“通过 / 修改后通过 / 不通过”）、第 6 章接口约定、评审准备 `docs/review/plan-alignment-review.md`
- 说明：C 的当前实现来自 `c-deliver` 分支（`sql/030`、`sql/080` 等）；B 的 `020`/`040`/`050`/`060`/`070` 尚未合入，无法伪造通过结论。

## 1 A 自检（requirements / 内容域）

| 检查项 | 结论 | 证据 / 缺口 |
|---|---|---|
| 内容域 10 表 010 在空库执行 | 通过 | 本地 PostgreSQL 16.10 空 schema 执行成功；`docs/test-results/a-content-schema-pg16.txt` |
| `010` 的 10 表、PK/FK/UK/CHECK 与字典一致 | 通过（A 自检） | 逐列映射见 `docs/data_dictionary_content.md`；PG16 约束测试 12 项负例全部被拒 |
| 内容域字段映射 100% | 通过（A 自检） | 5 个核心 XML 的实际属性全部有目标；3 个字段抽样回查 XML；`docs/data_dictionary_content.md` §10 |
| 3 个 RQ、8 条 BR | 通过（A 自检） | `docs/requirements.md` 第 5、6 节；RQ 验收 SQL 由 C 的 `analysis/RQ*.sql` 实现 |
| 22 表 ER + 可选 5 表 | 通过（A 自检） | `docs/er_model.drawio` / `er_model.png`；22 基线彩色 + 5 可选灰虚线 |
| 规范化论证 1NF/2NF/3NF/BCNF | 通过（A 自检） | `docs/design_notes.md` §5 |
| B/C 对 requirements、ER 的复核意见 | **待 B/C** | 本文件第 2–4 节；请 B/C 在收到后 2 天内给结论 |

**A 自检结论：通过（A 域）**；B/C 评审与 B 的 DDL 复核尚未闭合。

## 2 C2 派生/治理域 DDL：`sql/030_derived_governance_schema.sql`

- 评审对象：`c-deliver` 分支 `7ddb1c5`（以合并时的实际文件为准）
- A 的复核结论：**通过（就 A 域接口）**
- 已核对：
  - `tag_stats.tag_id → tags.id`、`user_activity_summary.user_id → users.id`：A 的 010 已有 `tags.id`；`users.id` 由 B 的 020 提供。
  - `tag_stats` 的 `avg_score` 是生成列，B 的 `sp_refresh_tag_stats` 不应写该列（D-013）。
  - `tag_cooccurrence` 的复合 PK 与 `tag_a_id < tag_b_id` CHECK 与 RQ1 的无序对口径一致。
  - `analysis_result(job_id, row_no)` UK、`import_batch`、`audit_log` 字段与 C 的派生设计一致。
  - 在本地 PostgreSQL 16 上，将 C 的 030 应用于 A 的 010 + 一个最小 `users` 占位后创建成功（7 张表，COMMIT）；这不是 B 的正式 020，只用于接口兼容性验证。证据：`docs/test-results/a-c030-compat-pg16.txt`。
- 观察/要求：
  - C 的 030 对 `tags`/`users` 的 `ON DELETE CASCADE` 只用于派生表，可接受；A 的源内容表坚持 `NO ACTION`，不因 C 的派生层改变归档语义。
  - C 的 030 目前不能在 B 的 020 缺席时独立完整验证（`users` 是占位）；最终以 B 的 020 合入后复跑为准。

## 3 C4 安全域 DDL：`sql/080_security.sql`

- 评审对象：`c-deliver` 分支 `7ddb1c5`
- A 的复核结论：**修改后通过（前提：B 的 020 与 users 实际列问题闭合）**
- 已核对：
  - 080 的 `etl_writer` / `analyst_ro` / `web_ro` 授权表清单包含 A 的 10 张内容表，与 A 的表名一致。
  - 采用 `web_ro` 方案 A（非敏感基表 + 脱敏视图），A 对内容域被授权无异议；`users` 走 `v_users_public`，`audit_log` 走 `v_audit_public`。
  - A 的 010 不授予任何角色权限；角色/授权全部在 080，符合分工边界。
  - `v_audit_public` 使视图总账暂为 6（B 的 4 + `v_users_public` + `v_audit_public`）；A 无异议，需在最终对象总账统一（D-004）。
- 阻塞/修改项：
  1. **真实 Users.xml 没有 `EmailHash`、`ProfileImageUrl` 两列**（A2 实测）。C 的 080 在 `v_users_public` 与 `trg_users_audit` / `UPDATE OF` 列表中引用 `email_hash`、`profile_image_url`；B 的 020 尚未提供。B/C 必须决定：不建列并修改 080，或由 B 建可空列并在字典解释“源无值”。在该决定前，080 在新环境不可执行/不可签核。
  2. C 的 080 依赖 B 的 `v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc` 与 4 个过程；这些文件尚未合入，本次无法做全量空库执行验证。
  3. `Users` 的 `AccountId` 在真实数据中存在；C 的 080 通过 `v_users_public` 不暴露它，符合 D-008。A 无异议。
- 验收建议：B 的 020 落地后，用真实 dump + 020 + 015 + 030 + 080 在 PG16 复跑；A 复核 `v_users_public` 列与 020 的 `\d users` 对齐。

## 4 B 用户互动域（待交付，无法给出通过/不通过）

- 未收到：`sql/020_users_review_schema.sql`、B2 `docs/profiling/user_interaction.md`、`sql/040~070`、`run_all.sql`。
- A 不能评审“不存在的文件”；按 DoD 视为未完成，待 B 合入后 2 天内补评。
- 给 B 的接口要求（A 的上下文）：
  1. **`users` 必须保留 `Id=-1` 的哨兵行**。A2 实测 12 组内容引用的孤儿为 0，但 `-1` 是 Users 中真实存在的一行；若 ETL 丢掉它，18/22/8/149 个引用会变成孤儿，A 的 015 外键会失败。
  2. **020 建好 `users` 后执行 015**，并在 `run_all.sql` 中采用 `005 → 010 → 020 → 015 → 030 → ...`；015 已有 `users` 存在性检查与可重复执行。
  3. 020 的 `votes` 引用 A 的 `posts`；A 的 010 已先建 `posts`，不会因顺序阻塞 B。
  4. ETL 映射须遵守 A 的字典：`comments.user_display_name` 要写（C 的夹具省略了它，正式表有）；不写 `posts.favorite_count`（源不存在）；`posts.tags` 不落列；Tags 双格式拆分；`-1` 哨兵保留；PostHistory 缺失许可写 NULL。
  5. `users` 实际没有 `email_hash`、`profile_image_url`；与 C 的 080 联动处理（见第 3 节）。
  6. 索引：A 的建议见 `docs/design_notes.md` §6.2；注意 `tags.tag_name` 的 UNIQUE 已由 010 建立，040 不重复。
- 复核结论：**未评审（B 文件未交付）**；不代替 B/C 做决定。

## 5 C1 / C3 / C5 的 A 侧意见（非 A 主责）

| 项 | A 意见 | 依据 |
|---|---|---|
| C1 查找表剖析 | 认可真实数据结论：3 个查找 XML 缺失；actual PostTypes 5 个、HistoryTypes 18 个、LinkTypes 2 个；Tags 为 angle 格式 | A2 独立复核一致：Posts 583 个 angle、5 个 PostTypeId、112 链接/2 个 LinkTypeId、4,688 历史/18 个类型 |
| C1 的 CloseReasonTypes | 当前数据没有独立引用列，是否保留由 A/B 定；A 不把它当作 27 表基线的一部分 | 评审 §1；C 的 lookups.md |
| C3 分析 SQL | RQ 定义与 A 的 requirements 一致；但 RQ1/RQ2 是否移交 A/B 是 D-006，需全员决定；A 不擅自挪文件 | `docs/requirements.md` §5、`docs/decisions.md` D-006 |
| C5 前端 | A 不作前端评审；`web_ro` 不能直接读 users 敏感列的口径已由 C 的 080 设计，验收看安全测试 | `c-deliver` 的 C4/C5 |

## 6 关闭条件（G1/G3 前）

1. B 交付 020 与 B2 剖析；A 复核 `users` 的 12 个实际列、`Id=-1`、`votes` 外键、`vote_types`/`close_reason_types` 种子；B/C 解决 `email_hash`/`profile_image_url` 的实际列冲突。
2. B 的 `run_all.sql` 纳入 010→020→015 顺序；A 在 PG16 复跑 `005→010→020→015→030`。
3. C 接收 A 对本文件 §2/§3 的意见，更新 080 或由 B 补列；`docs/decisions.md` 记录 D-004/D-008/D-014 的最终状态。
4. B/C 对 `docs/requirements.md` 的 FR/BR/RQ 评审给出“通过/修改后通过/不通过”；A 据此修 requirements/ER/字典。
5. A 的 G1 ER 冻结版本以本次 `docs/er_model.drawio` 为准；之后结构变更只记录待办。
