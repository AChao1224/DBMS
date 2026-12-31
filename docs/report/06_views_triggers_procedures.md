# 第 6 章  视图、触发器与存储过程

- owner：刘子城；任务：B6（2026-12-31 由刘子城接管）
- 状态：**已完成**。张惜惟的 010/015、殷启超的 020/005/040+ETL、刘子城的 030/050/060/070/080 已合入 `main`；`tests/b6_objects_tests.sql` 5 节在真实 bioacoustics 数据（WSL PG14.25 独立测试库 `sedb_c_real`，张惜惟、殷启超、刘子城的正式脚本 + B4 ETL）上全部 PASS；`tests/security_tests.sql` 与 `tests/smoke_web.py` 同步通过。目标版本 PG16 的 B6 合成夹具复跑由殷启超完成；G4 最终在主库 PG16 复跑仍由殷启超/小组确认。
- 对应实现：`sql/050_views_query.sql`、`sql/060_procedures.sql`、`sql/070_triggers.sql`、`sql/080_security.sql`
- 对应测试：`tests/b6_objects_tests.sql`、`tests/security_tests.sql`、`docs/test-results/c-local-validation.md`、`docs/test-results/c-real-data-validation.md`

## 6.1  设计目标与约束

本章把“派生统计—业务约束—安全访问”连成一条线：

1. 视图把常用查询（问题详情、标签使用、用户活跃、导入质检）封装为只读入口，**不重复暴露基表的敏感列**；
2. 存储过程负责**可重复、可审计地重算派生数据**与分析结果，避免分析角色直接写派生表；
3. 触发器把**普通外键无法表达的规则**（采纳答案必须同题且是回答）与**增量统计维护**固化为数据库行为；
4. 与刘子城的 `030`（派生/治理层）和 `080`（角色/脱敏/审计）保持一致：全组 **6 视图 + 4 过程 + 3 触发器 + 1 函数**。

实现口径（`docs/decisions.md`）：

- 过程/函数均 `SECURITY DEFINER`（D-010），`PUBLIC` 默认 `EXECUTE` 已收回，由 `080` 按角色授权；
- `tag_stats.avg_score` 为生成列，过程/触发器**不写**该列（D-013）；
- 不重复创建 `030` 已建的局部索引（D-009）；
- `trg_users_audit` 按真实 Users 字段（B2，D-016）：审计 `about_me`、`location`、`website_url`、`last_access_date`，**不再引用不存在的 `email_hash` / `profile_image_url`**。

## 6.2  查询视图

| 视图 | 用途 | 关键列（摘要） | 只读授权 |
|---|---|---|---|
| `v_question_detail` | 问题 + 提问者公开显示名 + 采纳答案摘要；显示名优先取当前 `users.display_name`，缺失（被删用户）时回退 `posts.owner_display_name` 历史快照 | `question_id, title, score, view_count, answer_count, comment_count, accepted_answer_id, owner_user_id, owner_display_name, creation_date, last_activity_date, accepted_answer_score, accepted_answer_creation_date` | analyst_ro、web_ro |
| `v_tag_usage` | 标签源计数 + 派生统计（RQ1） | `tag_id, tag_name, source_count, post_count, question_count, answer_count, score_sum, avg_score, last_post_date, updated_at` | analyst_ro、web_ro |
| `v_user_activity` | 公开用户字段 + 活跃汇总（RQ3） | `user_id, display_name, reputation, member_since, question_count, answer_count, comment_count, vote_given_count, badge_count, last_post_date, updated_at` | analyst_ro、web_ro |
| `v_import_qc` | 导入批次质检 | `batch_id, batch_name, site, dump_release, status, rows_read, rows_loaded, rows_rejected, rejected_pct, started_at, finished_at` | analyst_ro、web_ro、auditor |

另外 2 个视图在 `080_security.sql`：`v_users_public`（用户脱敏，7 个公开列）和 `v_audit_public`（隐藏 `audit_log.detail`）。

安全与口径说明：

- `v_question_detail` 优先取 `users.display_name`，被删用户时回退 `posts.owner_display_name` 快照（两者均为公开字段）；`v_user_activity` 不取 `about_me`、`location`、`website_url`、`last_access_date`、`account_id`；`v_import_qc` 不包含 `note`、`source_file`（可能含路径 / 错误细节，完整内容留给 `auditor` 读基表）；
- 视图按“视图所有者权限”访问基表，`web_ro` / `analyst_ro` 没有 `users`、`audit_log` 基表 SELECT 权限（`tests/security_tests.sql` 验证）；
- 视图定义依赖张惜惟的 `posts` 列名与 B2 的 users 实际字段；张惜惟的 010 正式落地后需核对（尤其 `comment_count`、`accepted_answer_id` 等）。张惜惟的 010 按真实 XML 不建 `posts.favorite_count`，本视图不选该列。

## 6.3  存储过程与函数

| 例程 | 类型 | 语义 | 幂等 / 失败处理 |
|---|---|---|---|
| `sp_refresh_tag_stats()` | 过程 | 以 `tags` 为左表，按 `post_tag × posts` 聚合，upsert `tag_stats`；**不写生成列 `avg_score`** | 重复调用结果一致 |
| `sp_refresh_tag_cooccurrence()` | 过程 | `DELETE` 后按 `post_tag` 自连接（`tag_a_id < tag_b_id`）全量重建 | 重复调用结果一致 |
| `sp_refresh_user_activity()` | 过程 | 以 `users` 为左表（含零活跃用户），聚合 posts/comments/votes/badges 后 upsert | 重复调用结果一致 |
| `sp_run_analysis(p_job_name, p_rq_code, p_params)` | 过程 | 创建 `analysis_job`（`requested_by = session_user`）→ 执行代表性分析 → 写 `analysis_result` → 更新状态；RQ1 存共现对 TopN、RQ2 存回答数分桶、RQ3 存按注册年份平均贡献；ADHOC 只建任务 | 任务创建后的执行异常（如参数 JSON 类型错误）：任务保留为 `failed` + `error_message`，无结果行；非法 `p_rq_code` 或空 `p_job_name` 在创建前被 CHECK 拒绝，不产生任务 |
| `fn_orphan_report()` | 函数 | 返回 `(source_table, source_column, orphan_rows)`，按隐含外键统计 17 项孤儿引用（如 `votes.post_id → posts`、`posts.owner_user_id → users` 等） | 只读；供 ETL / 质检调用 |

要点：

- 5 个例程全部 `SECURITY DEFINER`，定义 `search_path = public, pg_temp`；`060` 对 `PUBLIC` 收回 EXECUTE，`080` 再按角色授予：
  - `etl_writer` / `analyst_ro`：可调用 3 个刷新过程；
  - `analyst_ro`：可调用 `sp_run_analysis`；
  - `etl_writer` / `analyst_ro` / `auditor`：可调用 `fn_orphan_report`；
  - `web_ro`：不授予任何例程 EXECUTE（安全测试已验证）。
- `sp_run_analysis` 的 `payload` 字段约定（与 `analysis/RQ*.sql` 一致）：
  - RQ1：`tag_a`、`tag_b`、`cooccurrence_count`；参数 `top_n`（1–1000，默认 20）、`min_count`（默认 1）；
  - RQ2：`answer_bucket`、`questions`、`accepted_questions`、`acceptance_rate_pct`、`avg_score`；
  - RQ3：`join_year`、`users`、`avg_questions`、`avg_answers`、`avg_badges`；
  - 不写入个人敏感字段。
- `fn_orphan_report` 当前检查 17 项：posts（owner_user_id、last_editor_user_id、parent_id、accepted_answer_id）、comments（post_id、user_id）、post_history（post_id、user_id）、post_links（post_id、related_post_id）、post_tag（post_id、tag_id）、tags（excerpt_post_id、wiki_post_id）、badges（user_id）、votes（post_id、user_id）。真实数据上 `votes.post_id` 已由 B2 发现 242 行孤儿（D-018）；该函数把差异量化，供张惜惟/殷启超决定约束策略。
- 已知限制：`sp_run_analysis` 只提供每个 RQ 的**一种代表性结果集**，完整 RQ 查询仍在 `analysis/*.sql`（多条 SELECT）；真实数据上的 RQ1–RQ3 已由 B4 跑通；各结果集的解释见 `docs/test-results/b-b4-integration.md`。

## 6.4  触发器

| 触发器 | 时机 | 行为 | 依赖 / 说明 |
|---|---|---|---|
| `trg_accept_answer_check` | `BEFORE INSERT OR UPDATE OF accepted_answer_id, parent_id, post_type_id ON posts` | 仅问题可设 `accepted_answer_id`；目标必须满足 `post_type_id = 2 AND parent_id = NEW.id`（即同一问题的回答）；并阻止把已被采纳的回答移动到别的问题或改为非回答类型（否则原问题会保留失效的采纳引用）；违规抛 `check_violation`（23514） | 普通外键无法表达跨行“同题”约束（BR-02）；**ETL 注意**：批量导入时需先置空、回答入库后再 UPDATE，或在导入阶段禁用触发器、导入后校验；回归测试覆盖“已采纳回答改 parent/type 被拒” |
| `trg_tag_stats_inc` | `AFTER INSERT OR UPDATE OR DELETE ON post_tag` | 对受影响 tag（UPDATE 改 tag_id 时两边）按标签重算 `tag_stats`；支持 `SET sedb.skip_tag_stats_trigger = 'on'` 跳过增量维护 | 批量导入时建议跳过并在导入后调用 `sp_refresh_tag_stats()`；不逐行加减 `avg_score` |
| `trg_users_audit` | `AFTER UPDATE OF about_me, location, website_url, last_access_date ON users`（在 080） | 仅当敏感列值发生变化时写 `audit_log`：`actor=session_user`、`action=UPDATE_SENSITIVE`、`detail={"changed_columns":[...]}`；不记录值 | 真实 Users 无 `email_hash/profile_image_url`（D-016）；非敏感更新不写 |

支撑函数：`trg_accept_answer_check_fn()`、`trg_tag_stats_inc_fn()`、`users_audit_fn()`，均为 `SECURITY DEFINER`，`REVOKE ALL ... FROM PUBLIC`；不计入对象总账的“1 函数”。

## 6.5  性能与安全影响分析

1. **批量导入 vs 增量维护**：`trg_tag_stats_inc` 每行改动都会按 tag 做一次聚合重算，对全量导入会显著拖慢；因此提供会话级开关 `sedb.skip_tag_stats_trigger`，ETL 在装载阶段设置、装载完成后调用 `sp_refresh_tag_stats()` 统一刷新（B4 ETL 已使用该开关并在末尾统一刷新；当前小站点导入总耗时约 1.4–2.4s，未单独分解刷新耗时）；
2. **`trg_accept_answer_check` 的导入顺序约束**：触发器是 `BEFORE` 行级检查，跨行引用要求目标回答已存在；这是为 ETL 明确的操作顺序（先回答后采纳 / 先空后更新 / 禁用后校验），避免“看似导入成功、实则引用错误”；同时，更新回答的 `parent_id`/`post_type_id` 时若会破坏既有采纳关系也会被拒绝；
3. **生成列**：`avg_score` 由 `score_sum / post_count` 计算，过程与触发器只维护 `score_sum`、`post_count`，减少不一致风险（D-013）；测试验证生成列与公式一致；
4. **可审计**：分析/刷新过程 `SECURITY DEFINER`，`080` 仅向 `etl_writer` / `analyst_ro` 授 EXECUTE；`web_ro` 无法调用任何例程；`PUBLIC` 的默认 EXECUTE 已被收回并测试；`sp_run_analysis.requested_by` 记录 `session_user`；
5. **视图安全**：4 个查询视图不暴露 `users` 敏感列；`v_import_qc` 隐藏 `note`/`source_file`；`web_ro` 仅通过视图或非敏感基表读取（D-003）；
6. **测试证据**：`tests/b6_objects_tests.sql` 5 节全部 PASS（对象/`SECURITY DEFINER`、视图、过程幂等与重算一致、`sp_run_analysis` 五种情形、触发器与孤儿报告）；`tests/security_tests.sql` 5 节全部 PASS。
   - **合成夹具（PG14.25）**：完整输出见 `docs/test-results/c-local-validation.log`；该轮验证包含孤儿注入测试；
   - **真实数据（bioacoustics，PG14.25 独立库，张惜惟、殷启超、刘子城的正式脚本 + B4 ETL）**：B6 5 节全部 PASS，security/web 同样通过。唯一 SKIP 是 `fn_orphan_report` 注入 `votes.post_id` 孤儿——真实库已有 `fk_votes_post`（NOT VALID）阻止插入；`fn_orphan_report` 已正确报告存量 242 条孤儿。日志见 `docs/test-results/c-real-b6.log`、`c-real-security.log`、`c-real-web-smoke.txt`，汇总见 `c-real-data-validation.md`。
   - 殷启超已在 Windows PG16.10 上用合成夹具验证同一批 B6 脚本（`docs/test-results/b-b6-pg16-integration.md`）；B4 真实导入与 security/RQ/web 也在 PG16 通过（`b-b4-integration.md`）。刷新耗时未单独分解（小站点导入总耗时约 1.4–2.4s）。

## 6.6  已知限制与后续事项

- 张惜惟的 010/015、殷启超的 020/005/040 已合入；`fn_orphan_report` 的 17 项检查已在真实数据上全部可执行（含 `posts.last_editor_user_id`、`tags.excerpt_post_id/wiki_post_id`、`post_links.related_post_id` 等列）；
- B4 已实现，真实数据（bioacoustics）在独立 PG14.25 库与殷启超的 PG16.10 测试库均入库；**G4 最终在主库 `sedb`（PG16）导入验收待殷启超/小组确认**，刘子城不修改主库；
- `fn_orphan_report` 报告 `votes.post_id` 存量孤儿 242 行（D-018）；`fk_votes_post` 为 NOT VALID，清理/核对后才能 VALIDATE；
- 性能实验：B4/B5 已完成 4 组 EXPLAIN；B6 的刷新耗时未单独分解（站点仅约 1.86k 帖子，绝对耗时毫秒级）；
- 若换官方 Archive.org 包/站点：`Users` 字段可能不同（如 EmailHash/ProfileImageUrl 可能出现），需重新核对 080 审计列与安全测试（D-015/D-016）；
- `sp_run_analysis` 只保存每种 RQ 的代表性结果集，完整分析见 `analysis/RQ*.sql`。
