# C / B6 本地验证记录（合成数据）

- 日期：2026-12-31
- 分支：`c-b6`（基于最新 `main`；B6 已由 C 接管）
- 范围：C2–C5（DDL、分析 SQL、安全、前端）与 **B6（050 视图 / 060 过程 / 070 触发器）** 的本地联调；C1 真实 dump 剖析
- 性质：C2–C5、B6 的验证数据是**合成夹具**，不是真实 dump 入库后的结果；C1 使用真实站点 bioacoustics（2026-03-31 社区镜像）
- **后续状态（c-finish）**：真实数据的全链路复跑已完成（`sedb_c_real`，PG14.25；正式 A/B/C 脚本 + B4 ETL），含 security 5 节、B6 5 节、RQ、web 18 项；本文保留为合成夹具的边界/权限记录。真实数据结果见 `docs/test-results/c-real-data-validation.md`
- **收尾代码复核（c-finish）**：`070` 触发器加固（已采纳回答改 parent/type 被拒）与新增回归用例已在合成夹具（本日志，已刷新）和真实数据通过；`050` 显示名回退、`tests/smoke_web.py` 转义断言加固见 `c-real-data-validation.md`。测试库名为 `sedb_code_check`（本次重跑）

## 1  环境

| 组件 | 版本 / 说明 |
|---|---|
| 宿主 | Windows + WSL2 Ubuntu 22.04.5 LTS |
| 数据库 | PostgreSQL 14.25（Ubuntu 14.25-0ubuntu0.22.04.2）；目标版本仍为 PostgreSQL 16，合并前需复跑 |
| Python | 3.13.3（`.venv` 虚拟环境） |
| 前端依赖 | Flask 3.1.3、psycopg 3.3.11（psycopg-binary） |
| 浏览器（截图） | Microsoft Edge 无头模式 |
| 测试库 | `sedb_test`（仅本机临时库） |
| 前端只读登录 | `sedb_web`，`GRANT web_ro TO sedb_web`（口令仅本地测试，不入库） |

## 2  测试数据（合成夹具）

`tests/fixtures/c_base_stub.sql`（会 `DROP SCHEMA public CASCADE`，只能用于一次性测试库）：

- 15 张基线基表（A 10 + B 5）+ 2 张暂存占位（`stg_posts`、`stg_error`）；
- `users` 按 B2 的真实字段构造（`id, account_id, reputation, creation_date, display_name, last_access_date, website_url, location, about_me, views, up_votes, down_votes`），**不含** `email_hash / profile_image_url / age`（D-016）；
- 合成样例：5 个用户（含 1 个零活跃用户）、5 个标签、5 个问题、5 个回答、11 条 `post_tag`、3 条评论、4 条徽章、10 条投票、1 条修订、1 条链接；
- 查询/分析相关字段均填充（`ContentLicense`、`PostTypeId`、`AcceptedAnswerId`、`VoteTypeId` 等）。

`tests/fixtures/c_b_objects_stub.sql` 已删除；`050_views_query.sql`、`060_procedures.sql`、`070_triggers.sql` 为 C 接管的**正式实现**（B6），不再使用占位对象。

## 3  执行的命令

```bash
# 在测试库 sedb_test 上；以 postgres 用户运行（需要建角色 / 超级用户权限）
cd <repo-root>
bash tests/fixtures/run_c_local.sh sedb_test
```

脚本顺序（9 步）：基表占位 → `030` → `050` → `060` → `070` → `080` → 刷新派生层 → `tests/security_tests.sql` + `tests/b6_objects_tests.sql` → `analysis/RQ1..RQ3`（`SET ROLE analyst_ro`）。
完整输出保存在 [`c-local-validation.log`](c-local-validation.log)；最后一次完整运行以 `C/B6 local SQL validation passed` 结束。

前端：

```powershell
$env:SEDB_DSN = "host=127.0.0.1 port=5432 dbname=sedb_test user=sedb_web password=<local-test>"
$env:SEDB_PAGE_SIZE = "3"
python tests/smoke_web.py
```

输出见 [`web-smoke-output.txt`](web-smoke-output.txt)：**18 项断言全部 PASS**（5 个真实敏感列检查，已移除不存在的 email_hash/profile_image_url）。

## 4  结果

### 4.1  对象与权限

- `030` 在空库 + 基表占位之后一次执行通过，创建 C 的 7 张表及其局部索引；
- `050` / `060` / `070` 一次执行通过：4 个查询视图、4 个过程（`sp_refresh_tag_stats`、`sp_refresh_tag_cooccurrence`、`sp_refresh_user_activity`、`sp_run_analysis`）、1 个函数（`fn_orphan_report`）、2 个触发器（`trg_accept_answer_check`、`trg_tag_stats_inc`）及 2 个触发器支撑函数；
- `080` 一次执行通过：5 个 NOLOGIN 角色、2 个脱敏视图（`v_users_public`、`v_audit_public`）、`trg_users_audit` 及其支撑函数；**已按 D-016 移除 `email_hash` / `profile_image_url` 引用**；收回例程的 PUBLIC 默认 EXECUTE 后按角色授权；
- 夹具库对象统计：表 24 张（17 基表/暂存占位 + 7 C 派生/治理）、视图 6 个、角色 5 个、**触发器 3 个（users / posts / post_tag）**、**过程 4 个 + 函数 1 个（fn_orphan_report）+ 3 个触发器支撑函数**；
- 全组对象总账：**6 视图 + 4 过程 + 3 触发器 + 1 函数**（B6 已由 C 完成；支撑函数不计入）。

权限抽查（`has_table_privilege`）：

| 角色 | posts SELECT | users SELECT | audit_log SELECT | v_users_public | v_audit_public | stg_posts INSERT |
|---|---:|---:|---:|---:|---:|---:|
| web_ro | true | false | false | true | true | false |
| analyst_ro | true | false | false | true | false | false |
| etl_writer | true | true | false | false | false | true |
| auditor | false | false | true | true | true | false |

### 4.2  派生层刷新（夹具）

- `tag_stats`：5 行；`python` 3 题、`score_sum=30`、`avg_score=10.00`；`sql` 3 题、`avg 5.67`；`database` 2 题、`avg 6.50`；`performance` 2 题、`avg 4.50`；`pandas` 1 题、`avg 20.00`；
- `tag_cooccurrence`：6 个无序标签对；`sql–database` 共同出现 2 次；其余 5 对各 1 次；
- `user_activity_summary`：5 行（含零活跃用户 `eve`）：`alice` 2 问题 / 1 评论 / 4 票 / 2 徽章；`bob` 2 问题 / 2 回答 / 1 评论 / 2 票 / 1 徽章；`carol` 3 回答 / 4 票 / 1 徽章；`dave` 1 问题 / 1 评论；`eve` 全 0；
- 重复调用三个刷新过程后，`b6_objects_tests.sql` 以“与重算结果一致”的方式验证通过；
- 审计触发器：`etl_writer` 更新 `users.location` 后 `audit_log` 产生 1 条 `UPDATE_SENSITIVE`，`detail` 仅含 `changed_columns`；非敏感列（`reputation`）更新不写审计；事务回滚后无残留。

### 4.3  安全测试

`tests/security_tests.sql` 5 节全部通过（见日志）：

- 静态权限矩阵（4 个角色的表权限、过程 EXECUTE；`web_ro` 不能执行刷新/分析/质检例程；`etl_writer` 不能调用 `sp_run_analysis`）；
- `v_users_public` 不含 `account_id / about_me / location / website_url / last_access_date`（并且只暴露约定的 7 列）；`v_audit_public` 不含 `detail`；
- `web_ro` 实际读取 `users` / `audit_log` 均被 `insufficient_privilege` 拒绝；可读 `posts` / `v_users_public` / `v_question_detail`；
- `etl_writer` 更新 `users.location` 成功并触发审计；
- 非敏感更新不写审计、敏感更新写审计且不含原值。

### 4.4  B6 对象测试

`tests/b6_objects_tests.sql` 5 节全部通过：

- 对象清单与 `SECURITY DEFINER`：6 视图 / 4 过程 / 3 触发器 / 1 函数存在；
- 查询视图：4 个查询视图行数正确；无敏感列；`accepted_answer_score` 正确；`v_import_qc.rejected_pct` 计算正确；
- 过程幂等与一致性：3 个刷新过程重复执行；`tag_stats` / `tag_cooccurrence` / `user_activity_summary` 与重算一致；`avg_score` 生成列公式正确；
- `sp_run_analysis`：RQ1（Top 3 共现对，按 `tag_cooccurrence` 行数取上限）、RQ2 回答数分桶、RQ3 注册年份平均贡献三类结果的成功运行与 payload 字段检查；ADHOC 只建任务；参数错误时任务保留 `failed` + `error_message` 且无结果；全部在事务内回滚；
- 触发器：`trg_accept_answer_check` 拒绝“别的问题的回答 / 指向问题 / 回答行设置 accepted_answer_id”；合法同题回答通过；`trg_tag_stats_inc` 在 `post_tag` 增删后立即更新 `tag_stats`；`fn_orphan_report` 能报告 `votes.post_id` 孤儿（事务回滚）。

### 4.5  RQ 查询（`analyst_ro` 身份）

三个文件均执行成功，结果为合成样例（详见 [`../analysis_results.md`](../analysis_results.md)）：

- RQ1：标签热度 5 行、共现 1 行（阈值 ≥2）、年度趋势 10 行；
- RQ2：回答数分桶 2 行、采纳对比 2 行、最高分采纳检验 1 行；
- RQ3：注册年份 5 行、声望分段 3 行、徽章分段 2 行、高贡献用户 4 行。

### 4.6  前端

- `GET /` 返回 200，列出 **26 个对象**（20 基表 + 6 视图；4 个查询视图来自 050，2 个脱敏视图来自 080）；`users`、`audit_log` 基表链接不存在；
- `/object/users`、`/object/audit_log` 返回 404；
- `/object/posts?page=1/2` 返回 200；正文中的 `<p>` 被转义为 `&lt;p&gt;`；
- `/object/v_users_public` 返回 200 且不出现 5 个实际敏感列名；`/object/v_question_detail` 等 4 个新视图可访问；
- 带注入样式字符的对象名返回 404；`/healthz` 返回 `{"status":"ok"}`；
- 截图（合成数据，`SEDB_PAGE_SIZE=5`）：[`../screenshots/index.png`](../screenshots/index.png)、[`../screenshots/object_posts.png`](../screenshots/object_posts.png)、[`../screenshots/object_v_users_public.png`](../screenshots/object_v_users_public.png)。

### 4.7  C1 剖析（真实数据）

C1 已基于 `bioacoustics.stackexchange.com`（2026-03-31 社区镜像）完成，详见 [`../profiling/generated/bioacoustics.stackexchange.com.md`](../profiling/generated/bioacoustics.stackexchange.com.md) 与 `docs/data.md`；关键结论：8 核心 XML、无查找表/审核 XML、Tags 为 `<tag1><tag2>`、Posts 1,859（问题 583 / 回答 1,228）、Tags 206、`Tags.xml` 双向一致。

## 5  复现步骤（本机）

```bash
# 1) 确保 PostgreSQL 运行。若在 WSL 中：
wsl -d Ubuntu-22.04 -u root -- bash -lc "pg_ctlcluster 14 main start || true"

# 2) 仅对一次性测试库执行（会清空 public schema）：
wsl -d Ubuntu-22.04 -u root -- runuser -u postgres -- bash /mnt/c/<repo>/tests/fixtures/run_c_local.sh sedb_test

# 3) 前端冒烟（Windows 上执行）
$env:SEDB_DSN="host=127.0.0.1 port=5432 dbname=sedb_test user=sedb_web password=<local-test>"
$env:SEDB_PAGE_SIZE="3"
.venv\Scripts\python tests\smoke_web.py
```

## 6  当时的限制（均已在 c-finish 解除）

1. ~~不是 PostgreSQL 16~~：本记录环境为 PG14.25；B 已在 PG16.10 上复跑 B6/安全夹具与真实数据 security/RQ/web；C 也在 PG14.25 真实数据完成复跑（`c-real-data-validation.md`）。最后的 G4 主库验收仍待确认；
2. ~~A 的 010/015 与 B 的 020 未合入~~：均已合入并在真实数据上验证；050 的 `favorite_count` 已删除（D-028）；
3. ~~B6 只在合成夹具验证~~：C 在真实 bioacoustics 数据上复跑 B6 5 节通过；孤儿注入 SKIP 并记录（`c-real-b6.log`）；
4. ~~B 的 ETL 未实现~~：B4 ETL 已实现，真实导入 28,294 行、post_tag 1,596、重跑不翻倍；
5. **数据源仍为社区镜像**（D-015 待确认）：若换官方包/站点，重跑 C1/A2/B2 并核对字段；
6. 本目录夹具的合成数据只作边界/权限验证；真实截图见 `docs/screenshots/real_*.png`。
