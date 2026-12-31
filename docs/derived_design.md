# C 派生与治理层设计（docs/derived_design.md）

- owner：C
- 对应任务：C2（派生与治理域设计 + DDL）、C3（分析 SQL）
- 对应 DDL：`sql/030_derived_governance_schema.sql`
- 状态：**设计已定，DDL 已实现**；本文件中的实现口径需 A/B 确认后并入总体设计文档
- 依据：`docs/review/plan-alignment-review.md`（建议先按 22 张基线）、`docs/decisions.md`（D-001～D-021）、`docs/data.md`

## 1  范围与口径

C 主责 **派生与治理域 7 张表**：

| 表 | 角色 | 粒度（一行代表什么） | 主要用途 |
|---|---|---|---|
| `tag_stats` | 派生统计 | 一个 `tags.id` | RQ1 标签热度、平均分、最近活跃 |
| `tag_cooccurrence` | 派生统计 | 一个无序标签对 | RQ1 标签共现 |
| `user_activity_summary` | 派生统计 | 一个 `users.id`（含零活跃用户） | RQ3 用户成长与社区参与 |
| `analysis_job` | 分析任务 | 一次分析任务 | 参数、状态、起止时间 |
| `analysis_result` | 分析结果 | 一个任务的一行结果 | 保存分析查询结果 / 中间数据 |
| `import_batch` | 导入血缘 | 一次导入运行（站点级或文件级） | ETL 批次、行数、校验值 |
| `audit_log` | 安全审计 | 一次审计事件 | 敏感字段变更与关键操作留痕 |

口径说明：

1. 按评审 D-001：**基线 22 张表**（内容域 10 + 用户互动域 5 + 本域 7）；审核/公告 5 张为可选扩展，本域 7 张不变。
2. 派生统计**只基于核心表实际入库的行**计算，不采用 `Posts.AnswerCount` 等源计数字段（评审 §6 已提示源计数可能与实际不一致）；源计数与重算差异属于 A/B 的数据质量报告内容。
3. `tag_stats.avg_score` 是**生成列**（`GENERATED ALWAYS AS ... STORED`，由 `score_sum / post_count` 计算，D-013）；C 的过程/触发器（B6 接管后的 060/070）也不得写该列。
4. 派生表可随时 `TRUNCATE` 重建，不依赖人工输入；`import_batch` 与 `audit_log` 是过程/触发器写入的血缘与审计记录，不参与统计重算。
5. **Tags 编码（真实数据实测，D-014）**：2026-03-31 社区镜像的 `Posts.Tags` 为 `<tag1><tag2>`（旧文档/旧 dump 为 `tag1|tag2`）。`post_tag` 的拆分由 B 的 ETL 负责，必须同时兼容两种格式；C 的派生层只读取已规范化的 `post_tag`，不直接解析原始字符串。若 B 误按 `|` 拆分，`tag_stats` / `tag_cooccurrence` 会把整串标签当成一个标签，派生统计全部失真。

实体关系（只画本域与它直接依赖的基表）：

```mermaid
erDiagram
    tags ||--o| tag_stats : "tag_id"
    tags ||--o{ tag_cooccurrence : "tag_a_id / tag_b_id"
    users ||--o| user_activity_summary : "user_id"
    analysis_job ||--o{ analysis_result : "job_id"
```

> 说明：`import_batch`、`audit_log` 不依赖核心业务表；依赖关系在各自的字段说明中给出。

## 2  逐表设计

### 2.1  `tag_stats`（标签统计，RQ1）

**建表要点**（与 `sql/030` 一致）：

| 字段 | 类型 | 约束 / 默认 | 说明 |
|---|---|---|---|
| `tag_id` | bigint | PK，FK → `tags(id)`，`ON DELETE CASCADE` | 一个标签一行 |
| `question_count` | bigint | NOT NULL DEFAULT 0，≥0 | 带该标签且 `post_type_id = 1` 的帖子数 |
| `answer_count` | bigint | NOT NULL DEFAULT 0，≥0 | 带该标签且 `post_type_id = 2` 的帖子数；通常为 0 |
| `post_count` | bigint | NOT NULL DEFAULT 0，≥0 | 带该标签的全部帖子数 |
| `score_sum` | bigint | NOT NULL DEFAULT 0 | 带该标签帖子得分之和，用于精确重算平均分 |
| `avg_score` | numeric(14,2) | 生成列（STORED） | `round(score_sum / post_count, 2)`；`post_count = 0` 时为 NULL |
| `last_post_date` | timestamptz | 可空 | 带该标签帖子的 `max(creation_date)` |
| `updated_at` | timestamptz | NOT NULL DEFAULT now() | 最近刷新/维护时间 |

约束：`post_count >= question_count + answer_count`。

**为什么存 `score_sum` 而不只存 `avg_score`**：平均值有舍入且不能反推总和；存总和后，`avg_score` 生成列与统计程序都以总和为准，增量更新/全量重算可核对、可复算。

**刷新口径**（`sp_refresh_tag_stats`，C 在 060 实现；B6 接管）：

```sql
-- 以 tags 为左表，保证“零帖子标签”也有行；avg_score 由生成列自动计算，不参与 INSERT/UPDATE
SELECT t.id,
       count(*) FILTER (WHERE p.post_type_id = 1) AS question_count,
       count(*) FILTER (WHERE p.post_type_id = 2) AS answer_count,
       count(p.id) AS post_count,
       COALESCE(sum(p.score), 0)::bigint AS score_sum,
       max(p.creation_date) AS last_post_date,
       now() AS updated_at
FROM tags t
LEFT JOIN post_tag pt ON pt.tag_id = t.id
LEFT JOIN posts p ON p.id = pt.post_id
GROUP BY t.id;
```

写入方式：`INSERT ... ON CONFLICT (tag_id) DO UPDATE`，幂等；批量导入后执行一次全量刷新。

**增量维护**（`trg_tag_stats_inc`，C 在 070 实现；B6 由 C 接管）：

- 触发时机：`post_tag` 的 `INSERT / UPDATE / DELETE`（UPDATE 改 tag_id 时两边都重算）；
- 实现：对受影响的 `tag_id` **按标签整体重算**（复用上述聚合，`WHERE t.id = ...` 后 upsert），而不是逐行加减。原因：`last_post_date`、`avg_score`（基于 `score_sum`）在删除/修改时若逐行加减，`max(creation_date)` 无法 O(1) 恢复，容易产生不一致；
- 批量导入期间：B 的 ETL 可 `SET sedb.skip_tag_stats_trigger = 'on'` 跳过增量维护（触发器支持该会话级开关），导入后统一执行 `sp_refresh_tag_stats()`，避免逐行重算拖慢导入；报告里给出两种方式耗时对比；
- 触发器同样不得写 `avg_score`。

**对外**：RQ1 的 `analysis/RQ1_tag_cooccurrence.sql` 与 C 的 `v_tag_usage`（050）读取本表。

### 2.2  `tag_cooccurrence`（标签共现，RQ1）

| 字段 | 类型 | 约束 / 默认 | 说明 |
|---|---|---|---|
| `tag_a_id` | bigint | PK 组成，FK → `tags(id)`，`ON DELETE CASCADE` | 较小的 tag id |
| `tag_b_id` | bigint | PK 组成，FK → `tags(id)`，`ON DELETE CASCADE` | 较大的 tag id |
| `cooccurrence_count` | bigint | NOT NULL，>0 | 同时带这两个标签的帖子数 |
| `updated_at` | timestamptz | NOT NULL DEFAULT now() | 最近刷新时间 |

- 主键 `(tag_a_id, tag_b_id)`；检查 `tag_a_id < tag_b_id` 防重复无序对；
- 局部索引 `tag_cooccurrence_tag_b_idx (tag_b_id, tag_a_id)`，支持“某标签作为 b 的反向查询”，由 `030` 创建（D-009）；
- 刷新口径（`sp_refresh_tag_cooccurrence`，C 在 060 实现；B6 接管）：`DELETE FROM tag_cooccurrence; INSERT ...` 全量重算：

```sql
SELECT a.tag_id, b.tag_id, count(*), now()
FROM post_tag a
JOIN post_tag b ON a.post_id = b.post_id AND a.tag_id < b.tag_id
GROUP BY a.tag_id, b.tag_id;
```

- 口径：所有出现在 `post_tag` 的帖子都参与（无论 `post_type_id`）；同一帖子内标签不重复（`post_tag` 主键保证），故 `count(*)` 即“同时带两标签的帖子数”。

### 2.3  `user_activity_summary`（用户活跃汇总，RQ3）

| 字段 | 类型 | 约束 / 默认 | 说明 |
|---|---|---|---|
| `user_id` | bigint | PK，FK → `users(id)`，`ON DELETE CASCADE` | 一个用户一行（含零活跃用户） |
| `question_count` | bigint | NOT NULL DEFAULT 0，≥0 | `owner_user_id = user_id` 且 `post_type_id = 1` 的帖子数 |
| `answer_count` | bigint | NOT NULL DEFAULT 0，≥0 | `owner_user_id = user_id` 且 `post_type_id = 2` 的帖子数 |
| `comment_count` | bigint | NOT NULL DEFAULT 0，≥0 | `comments.user_id = user_id` 的评论数 |
| `vote_given_count` | bigint | NOT NULL DEFAULT 0，≥0 | `votes.user_id = user_id` 的投票数（投出的票） |
| `badge_count` | bigint | NOT NULL DEFAULT 0，≥0 | `badges.user_id = user_id` 的徽章数 |
| `last_post_date` | timestamptz | 可空 | 该用户问题/回答的最大 `creation_date` |
| `updated_at` | timestamptz | NOT NULL DEFAULT now() | 最近刷新时间 |

刷新口径（`sp_refresh_user_activity`，C 在 060 实现；B6 接管）：以 `users` 为左表，分别对 `posts`（按 `owner_user_id`）、`comments`、`votes`、`badges` 预聚合后 LEFT JOIN，upsert 全部用户；零活跃用户也有一行（计数为 0，`last_post_date` 为 NULL）。不要用 `Posts.AnswerCount` 等源计数。

**注意**：该表只统计帖子/评论/投票/徽章的数量与最近发帖时间；声望、注册时间、显示名仍从 `users` / `v_users_public` 读取，不在本表重复（避免引入 `users` 当前值的冗余拷贝）。

### 2.4  `analysis_job`（分析任务）

| 字段 | 类型 | 约束 / 默认 | 说明 |
|---|---|---|---|
| `id` | bigint | PK，IDENTITY | 任务号 |
| `job_name` | text | NOT NULL，去空格后非空 | 任务名，例如 `RQ1-top-tags` |
| `rq_code` | text | NOT NULL DEFAULT `ADHOC`，CHECK ∈ {RQ1,RQ2,RQ3,ADHOC} | 对应研究问题 |
| `params` | jsonb | NOT NULL DEFAULT `{}` | 参数（阈值、Top N、时间窗口等） |
| `status` | text | NOT NULL DEFAULT `pending`，CHECK ∈ {pending,running,succeeded,failed,cancelled} | 状态机 |
| `requested_by` | text | NOT NULL DEFAULT current_user | 发起人；过程应显式写 `session_user`（D-010） |
| `created_at` / `started_at` / `finished_at` | timestamptz | 前两者默认 now()，可空 | 时间；`finished_at >= started_at`（若两者非空） |
| `error_message` | text | 可空 | 失败原因 |

索引 `analysis_job_rq_created_idx (rq_code, created_at DESC)`。

状态生命周期（`sp_run_analysis`，C 在 060 实现；B6 接管）：

```
pending → running → succeeded
                  ↘ failed（写 error_message、finished_at）
pending/running → cancelled（人工取消，写 finished_at）
```

- 参数与结果都可复现：`params` 保存阈值；结果行写入 `analysis_result`；同一任务重跑建议新建 job，而不是覆盖历史（保留可追溯性）；
- `sp_run_analysis` 以 `SECURITY DEFINER` 实现（080 只授权 EXECUTE，D-010），PUBLIC 的默认 EXECUTE 已在 060 收回；`requested_by` 用 `session_user`（不是 `current_user`，否则定义者所有者会被记录）；
- 当前实现（D-020）：作为 **PROCEDURE** 提供，RQ1 写“共现对 TopN”、RQ2 写“回答数分桶”、RQ3 写“注册年份平均贡献”三种代表性结果集（完整多条结果见 `analysis/*.sql`）；`ADHOC` 只建任务；分析异常时任务保留 `failed` 并写 `error_message`，不把异常抛给调用方，调用方需查 `analysis_job.status`。

### 2.5  `analysis_result`（分析结果 / 中间数据）

| 字段 | 类型 | 约束 / 默认 | 说明 |
|---|---|---|---|
| `id` | bigint | PK，IDENTITY | 结果行号（代理） |
| `job_id` | bigint | NOT NULL，FK → `analysis_job(id)`，`ON DELETE CASCADE` | 所属任务 |
| `row_no` | integer | NOT NULL，≥1 | 任务内结果序号，从 1 开始 |
| `payload` | jsonb | NOT NULL | 一行结果的字段与值 |
| `created_at` | timestamptz | NOT NULL DEFAULT now() | 写入时间 |

唯一约束 `(job_id, row_no)`；主键与唯一索引覆盖“按任务取全部结果”。

**payload 约定**（与 `analysis/RQ*.sql` 的 SELECT 列一一对应）：

- 结果行按 SELECT 输出顺序写入，`row_no` 从 1 递增；
- `payload` 的键 = SQL 输出的列名；数值保持 JSON 数值；时间用 ISO 8601 字符串（UTC）；NULL 用 JSON null；
- 不写入用户原始个人资料（真实 Users 的敏感列：`about_me`、`location`、`website_url`、`last_access_date`，以及 `account_id`；本数据集没有 `email_hash` / `profile_image_url`，D-016）；只能写聚合值或 `v_users_public` 已公开的字段；
- 示例（RQ1 Q1.2 一行）：`{"tag_a":"sql","tag_b":"database","cooccurrence_count":2}`；
- 各 RQ 的查询定义以 `analysis/*.sql` 为准；`params` 可记录 Top N、阈值等，便于复现。

### 2.6  `import_batch`（导入批次与血缘，B 的 ETL 写入）

| 字段 | 类型 | 约束 / 默认 | 说明 |
|---|---|---|---|
| `id` | bigint | PK，IDENTITY | 批次号 |
| `batch_name` | text | NOT NULL，去空格后非空 | 批次名，建议 `${site}@${dump_release}` 或 `${site}/${file}`（每文件一行时） |
| `site` | text | 可空 | 站点名，例如 `emacs.stackexchange.com` |
| `dump_release` | text | 可空 | dump 发行标识，来自 `docs/data.md` |
| `source_file` | text | 可空 | 源文件名；站点级批次可为 NULL |
| `source_sha256` | text | 可空，CHECK 64 位小写十六进制 | 源文件 SHA-256（按源文件粒度记录时） |
| `status` | text | NOT NULL DEFAULT `running`，CHECK ∈ {running,succeeded,failed,cancelled} | 批次状态 |
| `rows_read` / `rows_loaded` / `rows_rejected` | bigint | NOT NULL DEFAULT 0，≥0 | 读入、入库、拒收/隔离行数 |
| `started_at` / `finished_at` | timestamptz | 前者默认 now()；`finished_at >= started_at`（若非空） | 起止时间 |
| `note` | text | 可空 | 失败原因、异常说明 |

索引 `import_batch_started_idx (started_at DESC)` 与 `import_batch_name_started_idx (batch_name, started_at DESC)`。

**ETL 接口约定**（写入方 B）：

1. 导入开始插入一行，`status='running'`、`started_at=now()`、`rows_read/rows_loaded/rows_rejected=0`；
2. 批次成功：更新 `rows_*`、`status='succeeded'`、`finished_at=now()`；失败：`status='failed'`、写 `note`；
3. 行数口径须与 `stg_error` 一致：`rows_rejected` 建议 = 该批次进入 `stg_error` 的行数；若核心表保留所有行（孤儿只记质量表），则 `rows_loaded` 应等于核心表新增行数，评审 §5 的口径需由 A/B 最终确定后同步到本表说明（D-005）；
4. 幂等重跑：可复用 `batch_name` 前缀 + 删除上次批次数据；本表只记录历史，不承担唯一约束（允许多次运行同名批次）。

### 2.7  `audit_log`（审计日志）

| 字段 | 类型 | 约束 / 默认 | 说明 |
|---|---|---|---|
| `id` | bigint | PK，IDENTITY | 审计事件号 |
| `occurred_at` | timestamptz | NOT NULL DEFAULT now() | 发生时间 |
| `actor` | text | NOT NULL DEFAULT current_user | 数据库用户；触发器写 `session_user`（D-008） |
| `action` | text | NOT NULL，非空 | 操作类型，如 `UPDATE_SENSITIVE` |
| `object_type` | text | NOT NULL，非空 | 如 `users` |
| `object_id` | text | 可空 | 对象标识（文本） |
| `detail` | jsonb | 可空 | 附加信息；**只记变更列名，不记原值/新值** |

索引 `audit_log_occurred_idx (occurred_at DESC)`。

写入方：

- `trg_users_audit`（`users` 的 `AFTER UPDATE OF about_me, location, website_url, last_access_date`）→ `users_audit_fn()`（SECURITY DEFINER）写一行；若一次 UPDATE 改了多个敏感列，`detail.changed_columns` 列出全部变更列名；非敏感列更新不写；真实 Users 不含 `email_hash` / `profile_image_url`（D-016），080 已删除这两个引用；
- `import_batch` 的状态变化与 `analysis_job` 的失败等关键操作可由 B 的过程/ETL 追加审计行（可选；接口见 `docs/security.md`）；
- 权限：仅 `auditor` 可读 `audit_log` 基表；`web_ro` 读脱敏视图 `v_audit_public`（隐藏 `detail`）；`etl_writer`/`analyst_ro` 不可读（D-003）。

## 3  刷新、重建与一致性

1. **全量刷新顺序**（导入完成后，由 B 的 run 流程或运维账号执行）：

   ```sql
   CALL sp_refresh_tag_stats();
   CALL sp_refresh_tag_cooccurrence();
   CALL sp_refresh_user_activity();
   ```

   三条过程各自幂等；可在同一事务中执行，也可以分别执行。刷新完成后的核对方法见 `docs/test-results/c-local-validation.md`、`tests/security_tests.sql` 与 `tests/b6_objects_tests.sql`。

2. **重建**：派生表可 `TRUNCATE tag_stats, tag_cooccurrence, user_activity_summary` 后重跑上述过程；不得影响 `analysis_job/analysis_result` 的历史结果（它们是独立分析记录）。

3. **增量**：导入期间禁用 / 延迟 `trg_tag_stats_inc`，导入后统一刷新；在线小批量变更由该触发器按 tag 重算（第 2.1 节）。其他派生表没有增量触发器，按需重跑过程。

4. **一致性检查**（建议加入 B 的回归脚本 / C 的验收）：

   - `tag_stats` 的 `post_count`、`question_count`、`answer_count`、`score_sum` 与从 `post_tag` + `posts` 重算一致；
   - `tag_cooccurrence` 的行数/次数与 `post_tag` 自连接重算一致；
   - `user_activity_summary` 与 `posts/comments/votes/badges` 的逐用户聚合一致；
   - `analysis_result` 每行 `payload` 与生成它的 `analysis/*.sql` 列名一致；
   - `audit_log` 只追加（无应用角色 UPDATE/DELETE 权限）。

## 4  与 RQ / 分析文件的关系

| RQ | 研究问题 | 主要依赖 | 分析文件 |
|---|---|---|---|
| RQ1 | 技术主题演化与标签共现 | `tag_stats`、`tag_cooccurrence`、`tags`、`posts`、`post_tag` | `analysis/RQ1_tag_cooccurrence.sql` |
| RQ2 | 回答质量与采纳行为 | `posts`、`votes`（不依赖派生表） | `analysis/RQ2_answer_quality.sql` |
| RQ3 | 用户成长与社区参与 | `user_activity_summary`、`v_users_public` | `analysis/RQ3_user_growth.sql` |

说明：评审 §7 建议把 RQ1 交 A、RQ2 交 B、RQ3 留 C；这是分工问题，不影响派生层设计（D-006）。三个文件均由 C 先实现，可直接移交；`analysis_results` 的汇总与结果留存仍由 C 负责。

## 5  与 A/B 的接口（失败联调清单）

| 依赖 | 约定来源 | C 的用法 | 若不一致 |
|---|---|---|---|
| `tags(id)`、`posts(id, post_type_id, score, creation_date, owner_user_id, accepted_answer_id, parent_id)`、`comments(post_id, user_id)`、`post_tag(post_id, tag_id)`、`badges(user_id)`、`votes(user_id, post_id, vote_type_id)` | A 的 `010` / B 的 `020` | 派生表 FK / 刷新过程 / 分析 SQL | 由 A 先改数据字典与 ER，再同步 C 的 030 / 分析 SQL |
| `users` 的敏感列名 | B 的 `020` | `080` 的审计触发器、`v_users_public`、`v_audit_public` | 改列名时同步 080 的 `UPDATE OF` 列表与视图定义（D-008） |
| `sp_refresh_tag_stats()`、`sp_refresh_tag_cooccurrence()`、`sp_refresh_user_activity()`、`sp_run_analysis(...)` | C 的 `060_procedures.sql`（B6 接管） | `080` 按名字/签名动态授权 EXECUTE；`analysis` 前需执行刷新 | 若实现变化：同步改 080 的必需例程列表与 `docs/report/06_*` |
| 4 个查询视图 `v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc` | C 的 `050_views_query.sql`（B6 接管） | `080` 显式授权给 analyst/web；前端动态展示 | 视图名变化需同步 080 与前端文档；视图不得含 users 敏感列 |
| `fn_orphan_report` | C 的 `060_procedures.sql`（B6 接管） | 080 存在时授权；测试/报告可引用 | 若最终不实现，需在对象总账/doc 删除（评审建议）；当前已实现 17 项检查 |
| `stg_*` 表 | B 的 `005_staging.sql`（已实现并合入） | 080 动态授权给 `etl_writer` | 前缀必须为 `stg_`；否则 ETL 无写权限（改 080）；全量重载的 TRUNCATE/ALTER 仍需对象所有者执行 |
| `import_batch` | 本文件 2.6 / 030 | B 的 ETL 写入：字段、状态、行数口径 | 若 B 的 ETL 已有不同结构，请先改 030 与本文件，再改 ETL（不要只改一侧） |

**测试夹具**：`tests/fixtures/c_base_stub.sql` 只用于 C/B6 分支本地联调（带合成样例数据，非 A/B 交付物）；原 `c_b_objects_stub.sql` 已被正式 `050/060/070` 取代并删除。换用 A/B 正式脚本后必须重跑安全测试、B6 对象测试与前端冒烟。

## 6  本地验证（摘要）

- 环境：WSL Ubuntu 22.04 + PostgreSQL 14.25、Python 3.13 + Flask 3.1.3 + psycopg 3.3.11（本机无 PostgreSQL 16，目标版本仍为 PG16，合并前需复跑）；
- 合成样例：5 个用户（按 B2 真实 users 字段，无 email_hash/profile_image_url）、5 个标签、5 个问题、5 个回答、11 条 `post_tag` 等（见 `tests/fixtures/c_base_stub.sql`）；
- 结果：`030/050/060/070/080` 全部执行通过；`tag_stats` / `tag_cooccurrence` / `user_activity_summary` 与重算一致；`tests/security_tests.sql` 5 节、`tests/b6_objects_tests.sql` 5 节全部 PASS；3 个 RQ 查询以 `analyst_ro` 身份执行成功；前端 `tests/smoke_web.py` 18 项 PASS（26 个对象）；审计触发器只记录敏感列变更；
- C1 真实数据剖析已完成：`bioacoustics.stackexchange.com`（2026-03-31 社区镜像，8 核心 XML、无查找表/审核文件、Tags 为 `<tag1><tag2>`）；真实报告见 `docs/profiling/generated/bioacoustics.stackexchange.com.md` 与 `docs/data.md`；
- 详细输出与命令见 `docs/test-results/c-local-validation.md`；B6 目前仍是**合成数据**上的验证，不代表真实站点的执行结果；真实入库与 RQ 需等 A 的 010、B 的 020/ETL 落地后重跑（C1 已不阻塞，D-011；B6 联调阻塞见 D-021）。
