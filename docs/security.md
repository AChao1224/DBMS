# C4 安全与隐私设计（docs/security.md）

- owner：C
- 对应任务：C4（安全与隐私）
- 对应实现：`sql/080_security.sql`、`tests/security_tests.sql`
- 状态：**已完成**。A 的 010/015、B 的 020/005/040+ETL、C 的 030/050/060/070/080 已合入 `main`；安全测试在真实 bioacoustics 数据（WSL PG14.25 独立库 `sedb_c_real`，A/B/C 正式脚本 + B4 ETL）与 B 的 PG16.10 测试库均通过；`c-b6` 已按 B2 真实 Users 字段修正 080（删除 `email_hash` / `profile_image_url` 引用，D-016），B6 的例程（050/060/070）已由 C 实现并验证
- 相关：`docs/decisions.md`、`docs/derived_design.md`、`docs/frontend.md`

## 1  目标与边界

本设计保护的对象是本地 Stack Exchange Data Dump 数据库，特别是 `users` 中的个人资料与 `audit_log` 中的审计信息。数据库部署在课程研究环境（单机 / 实验室），不承担 7×24 在线服务；但要求做到：

1. 应用与研究人员**只能读到完成分析所需的字段**；默认不暴露 `users` 的敏感列；
2. 导入、分析、展示的权限**分离**；应用账号不能写库，ETL 不能改审计日志；
3. 敏感字段的变更**可追溯**，且审计日志本身不记录敏感原值；
4. 前端与导入链路具备基本的**注入 / XXE / XSS** 防护；
5. 在报告中能拿出可复跑的**测试证据**（`tests/security_tests.sql` 的 PASS 记录）。

不在本设计范围：操作系统与磁盘加密、网络边界防护（不对外提供服务）、企业级密钥管理系统；这些在“残余风险”中说明。

## 2  资产与敏感字段

| 资产 | 位置 | 敏感级别 / 原因 | 处理 |
|---|---|---|---|
| 用户个人资料 | 真实字段（B2，D-016）：`about_me`、`location`、`website_url`、`last_access_date`、`account_id`；本数据集**没有** `email_hash` / `profile_image_url` / `age` | 高：简介 / 地理位置 / 外链可到个人，账号 ID 可关联到其他站点，最近访问时间属于活动轨迹 | 不进入 `v_users_public`；`web_ro`/`analyst_ro` 不能直接读 `users` 基表；审计其变更（`about_me`、`location`、`website_url`、`last_access_date`；`account_id` 不在审计列表） |
| 用户显示名 / 声望 / 注册时间等 | `users.display_name`、`reputation`、`creation_date`、`views`、`up_votes`、`down_votes` | 中：公开资料，但可与其他数据组合识别个人 | 通过 `v_users_public` 只读视图对 `analyst_ro`/`web_ro` 开放 |
| 帖子正文 / 评论 / 修订历史 | `posts.body`、`comments.text`、`post_history.text`、`post_history.comment` | 中：内容本身公开，但可能含他人隐私或恶意 HTML | 只读；前端转义输出；原样保存不改写 |
| 审计日志 | `audit_log`（含 `detail.changed_columns`） | 中：可推断用户资料何时被修改；不含原值 | `auditor` 可读基表；前端读 `v_audit_public`（隐藏 `detail`）；其他角色不可读 |
| 导入血缘 | `import_batch`（批次、文件、哈希、行数） | 低：暴露本机路径 / 文件名 | 仅 web/analyst/auditor 只读；不暴露连接凭据 |
| 凭据 | 连接串、口令、SSH 私钥 | 高 | 不入库、不入 Git；通过环境变量 / 本地文件管理 |

> 说明：B2 已实测确认（2026-03-31 社区镜像）`Users` 不含 `EmailHash`、`ProfileImageUrl`、`Age`（D-016）。080 的审计触发器已删除前两列的引用；若换官方 Archive.org 包或站点、实际 `users` 出现这些列，应把它们加入 `v_users_public` 的排除清单与审计触发器的 `UPDATE OF` 列表（见第 9 节）。

## 3  角色与权限模型

`080_security.sql` 创建 5 个 **NOLOGIN 权限角色**（不直接带口令）。应用 / 人员使用由 DBA 创建的登录账号，通过角色成员关系继承权限：

| 角色 | 定位 | 核心权限（最小必要） | 明确禁止 |
|---|---|---|---|
| `db_owner` | 建库 / 迁移 / 运维 | schema `public` 的 USAGE + CREATE；现有表 / 序列 / 函数的 ALL PRIVILEGES | 不作为前端或分析的日常连接账号 |
| `etl_writer` | 增量导入与刷新 | 15 张核心表（内容 10 + 用户互动 5，含 `users`）的 `SELECT/INSERT/UPDATE/DELETE`；`stg_*` 表 `SELECT/INSERT/UPDATE/DELETE/TRUNCATE`；`import_batch` 的 `SELECT/INSERT/UPDATE`；序列 USAGE；刷新过程 EXECUTE | 无 DDL；**不能 TRUNCATE 核心表或 ALTER 约束**，因此全量重载 ETL 需由对象所有者/超级用户执行（默认 `sedb`）；不能读 / 写 `audit_log`；不能读派生统计表（导入后由过程刷新）；不能调用 `sp_run_analysis` |
| `analyst_ro` | 研究分析 | 20 张非敏感基表 `SELECT`；`v_users_public` 与 C 的 4 个查询视图（050）`SELECT`；派生统计 / 任务 / 结果表 `SELECT`；3 个刷新过程与 `sp_run_analysis` EXECUTE | 不能读 `users` 基表、`audit_log` 基表、`v_audit_public`；不能直接写任何表（含 `analysis_job` / `analysis_result`）；不能 EXECUTE `web_ro` 不可调用的例程 |
| `web_ro` | 前端只读展示 | 20 张非敏感基表 `SELECT`；`v_users_public`、`v_audit_public` 与 C 的 4 个查询视图（050）`SELECT` | 不能读 `users` / `audit_log` 基表；不能写任何对象；不能 EXECUTE 任何刷新 / 分析 / 质检例程 |
| `auditor` | 审计与质检 | `audit_log`、`import_batch`、`v_import_qc` 的 `SELECT`；`v_users_public`、`v_audit_public` 只读；可 EXECUTE `fn_orphan_report` | 不能读业务表 / 不能写 |

补充约定：

- `REVOKE ALL ON SCHEMA public FROM PUBLIC` 后，只有上述 5 个角色（及超级用户）能使用 `public`；`public` 不再是“人人可建表”的 schema；
- 20 张“非敏感基表”指 A 的 10 张内容域表 + B 的 4 张（`badges`、`votes`、`vote_types`、`close_reason_types`；`users` 除外）+ C 的 6 张（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`；`audit_log` 除外）；
- 权限的**最终裁判是数据库**：前端按 `has_table_privilege(current_user, oid, 'SELECT')` 动态列出可访问对象（D-012）；如果 DB 授权被改，页面会自动跟随，不需要改应用代码；
- `db_owner` 的职责是“运维角色 + 全量对象权限”，但**对象 OWNER 不在 080 中转移**。若希望 `db_owner` 能执行 `ALTER` 等 DDL，需要以该角色的登录账号（或数据库所有者）运行迁移脚本，或由 DBA 另行 `ALTER ... OWNER TO db_owner`。课程环境默认由安装 / 迁移账号持有对象。

### 登录账号（DBA 按环境创建，不写入口令文件）

```sql
-- 示例：名称与口令由 DBA 按环境替换；不要把真实口令写进仓库或 080_security.sql
CREATE USER sedb_web LOGIN PASSWORD '<change-me>';
GRANT web_ro TO sedb_web;

CREATE USER sedb_etl LOGIN PASSWORD '<change-me>';
GRANT etl_writer TO sedb_etl;

CREATE USER sedb_analyst LOGIN PASSWORD '<change-me>';
GRANT analyst_ro TO sedb_analyst;
```

前端连接串放在环境变量 `SEDB_DSN`（示例 `host=127.0.0.1 port=5432 dbname=sedb user=sedb_web password=...`），不要提交到仓库；详见 `docs/frontend.md`。

## 4  脱敏视图

### 4.1  `v_users_public`

```sql
CREATE OR REPLACE VIEW v_users_public WITH (security_barrier = true) AS
SELECT u.id, u.display_name, u.reputation, u.creation_date,
       u.views, u.up_votes, u.down_votes
FROM users AS u;
```

隐藏的列（按真实 Users 字段，D-016）：`account_id`、`about_me`、`location`、`website_url`、`last_access_date`；本数据集不存在 `email_hash` / `profile_image_url`，视图定义中也没有引用它们。`web_ro` 与 `analyst_ro` 均**无 `users` 基表 SELECT 权限**，只能通过该视图读取公开字段；`tests/security_tests.sql` 还检查该视图仅暴露约定的 7 个公开列。

### 4.2  `v_audit_public`

```sql
CREATE OR REPLACE VIEW v_audit_public AS
SELECT a.id, a.occurred_at, a.actor, a.action,
       a.object_type, a.object_id
FROM audit_log AS a;
```

在 `audit_log` 之上隐藏 `detail` 列（变更列名等细节），供 `web_ro`/`auditor` 展示；`analyst_ro` 不授予该视图。完整日志仅 `auditor` 可读。该视图是评审 §3 方案 A 的落地；因计划对象总账原为 5 个视图，C 在实现中新增了它（D-004），如小组不采纳，可删除该视图及 080 中对应的两处 GRANT，前端会自动不再显示该对象。

### 4.3  视图安全说明

- `security_barrier = true` 阻止 PostgreSQL 把谓词下推到视图内部（防止通过谓词观察未公开行），但**列级最小化依靠视图定义本身**；
- 视图按“视图所有者”的权限访问基表（PostgreSQL 默认行为），因此 `web_ro` / `analyst_ro` 无需、也没有 `users` 基表权限；
- 后续若引入 `security_invoker` 视图（PG15+），需要相应调整授权方式，须重新跑安全测试。

## 5  审计：`trg_users_audit`

- 触发时机：`users` 的 `AFTER UPDATE OF about_me, location, website_url, last_access_date`（真实 Users 无 `email_hash` / `profile_image_url`，D-016）；
- 实现：`users_audit_fn()`，`SECURITY DEFINER`，`SET search_path = public, pg_temp`；函数由触发器调用，`REVOKE ALL ... FROM PUBLIC`；
- 写入：`audit_log(actor=session_user, action='UPDATE_SENSITIVE', object_type='users', object_id=NEW.id::text, detail='{"changed_columns":[...]}')`；
- 不写旧值/新值；如果本次 UPDATE 没有实际改变任何敏感列（值相同），函数直接返回，不写日志；
- 测试已验证：非敏感更新（如 `reputation` 不改值）不写审计；敏感更新写审计且 `detail` 只含 `changed_columns`；`etl_writer` 更新 `users.location` 会触发（见 `docs/test-results/c-local-validation.md`）；
- 追溯限制：`actor` 取 `session_user`（登录角色），不是 `current_user`（`SECURITY DEFINER` 下会变成函数所有者）；若连接账号是共享的系统登录账号，审计粒度只能到“登录账号/会话”级，课程环境可接受；生产化可改为“每个应用账号独立登录角色”。

## 6  应用与导入安全

| 威胁 | 控制 | 实现 / 验证位置 |
|---|---|---|
| 越权读取个人资料 | 最小权限 + 视图脱敏；`users` / `audit_log` 基表不给 web/analyst | `080`；`tests/security_tests.sql` 第 1–3 节 |
| SQL 注入 | 前端全部使用 `psycopg.sql.Identifier` + 参数化值；对象名 / 列名只取自数据库元数据（白名单）；不拼接用户输入 | `web/app.py` |
| 存储型 XSS | Jinja2 自动转义；模板不使用 `|safe`；`posts.body` 等 HTML 原样显示为文本 | `web/templates/*.html`；测试中 `<p>` 被转义为 `&lt;p&gt;` |
| 应用误写 / 误删 | 前端仅 GET 路由；连接强制 `default_transaction_read_only=on`；使用 `web_ro` 角色 | `web/app.py` |
| XXE / 恶意 XML | B 的 ETL 使用 lxml `iterparse` 并禁用 DTD / 外部实体（`resolve_entities=False`、`no_network=True`、`load_dtd=False`；`huge_tree` 仅用于大文件）；C1 剖析工具只用标准库 `ElementTree`（不开启外部实体解析） | `etl/import_dump.py`；`tests/security_tests.sql` 不直接测 XML，B 的 ETL 说明与评审记录 |
| 审计日志被应用篡改 | 仅 `auditor` 可读；web/analyst/etl 无写权限；`audit_log` 无 UPDATE/DELETE 授权给应用角色 | `080`；测试第 1 节 |
| 凭据泄露 | 连接串 / 口令只放环境变量；`.env*` 与 `data/` 在 `.gitignore`；仓库不存私钥 | `.gitignore`、`docs/frontend.md` |
| 大文件 / 慢查询拖垮演示 | 导入分批提交；前端分页不 `COUNT(*)`；`LIMIT` 固定上限；可在 DB 连接上另配 `statement_timeout` | `web/app.py`；ETL 说明（B） |
| 结果泄露个人数据 | 分析结果只存聚合值 / `v_users_public` 字段 | `docs/derived_design.md` 2.5；`analysis/RQ*.sql` |
| 许可与合规 | 保留 `content_license`；报告与页面注明来源与 CC BY-SA 等许可；不尝试重识别、不对外传播原始个人资料 | 第 8 节；许可证字段在 A/B 的内容表 |

## 7  数据最小化与“前端列出全部表”的口径

评审 §3 要求二选一并写清楚。C 采用**方案 A**：

- 不建 22 张“一表一视图”全覆盖；`web_ro` 可直接 SELECT 非敏感基表；
- `users`、`audit_log` 两张含敏感字段的表用脱敏视图替代；
- 前端页面展示的“对象”由数据库实际授权决定，不硬编码；在 22 张基线表 + C 的 4 个查询视图（050）全部存在时，`web_ro` 可见 **26 个对象** = 20 张基表 + 6 个视图（`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc`、`v_users_public`、`v_audit_public`）；B6 转 C 后这 4 个查询视图由 C 实现并已在夹具上验证；
- `users` 与 `audit_log` 基表不出现在清单中，分别由 `v_users_public`、`v_audit_public` 展示；`v_audit_public` 隐藏 `detail`；
- 如果后续评审决定不要新增 `v_audit_public`，则 `web_ro` 只剩 25 个对象，且前端不再展示审计数据——需同步更新 `docs/frontend.md` 与报告的口径；**不要**为了让页面“表数变多”而给 `web_ro` 授 `users`/`audit_log` 基表权限。

## 8  合规与隐私

1. Stack Exchange 内容按其许可（常见 CC BY-SA）使用；所有内容表保留 `content_license` 字段，报告 / 页面注明数据来源与许可；不得删除许可字段；
2. 个人资料仅用于课程研究，不做重新识别、不对外传播原始 `users` 数据；报告中的用户示例使用聚合统计或脱敏后的公开字段；
3. 原始 dump / 解压文件只保存在本地 `data/`（不入库 Git）；提交的代码包不包含原始数据与个人资料导出；
4. 研究结果的发布（PPT、报告）以聚合结果为主；若要给出具体用户案例，使用 `v_users_public` 中的公开字段并说明来源；
5. AI 辅助生成的本文件与代码已在 `ai-log/C.md` 记录；最终安全结论需小组人工确认。

## 9  与 B / A 的接口约定（安全相关）

1. C 已在 060 以 `SECURITY DEFINER` 实现 `sp_refresh_tag_stats`、`sp_refresh_tag_cooccurrence`、`sp_refresh_user_activity`、`sp_run_analysis`、`fn_orphan_report`（函数 / 过程所有者 = 对象所有者 / 运维账号）。**原因**：080 只授予 `etl_writer` / `analyst_ro` 这些例程的 `EXECUTE`，没有授予派生表 / `analysis_job` / `analysis_result` 的 INSERT/UPDATE 权限；若例程是 SECURITY INVOKER，调用会因权限不足失败。`060` 与 `080` 都已对所需的 5 个例程收回 `PUBLIC` 的默认 EXECUTE，再按角色授权；
2. `sp_run_analysis` 写 `analysis_job.requested_by` 用 `session_user`（不是 `current_user`），否则审计 / 任务归属会记到过程所有者（已实现）；
3. C 的 4 个查询视图（050）不包含 `users` 的敏感列（已实现并测试）；`v_user_activity` 只取公开字段，`v_question_detail` 的 `owner_display_name` 优先取 `users.display_name`，被删用户时回退 `posts.owner_display_name` 公开快照；`v_import_qc` 不包含 `note` / `source_file`；
4. B 的 ETL 必须：流式解析、禁 DTD / 外部实体、参数化 SQL / COPY、凭据用环境变量、导入脚本不打印连接串；`stg_*` 前缀与 `080` 动态授权约定一致；
5. B 的 `users` 列若增删（例如换用官方 Archive.org 包后出现 `email_hash` / `profile_image_url` / `age`），需同步 080 的审计 `UPDATE OF` 列表、`v_users_public` 列、`tests/security_tests.sql` 的敏感列清单；当前真实数据没有这些列（D-016）；
6. `fn_orphan_report` 已由 C 在 060 实现（17 项隐含外键检查），080 将其 EXECUTE 授予 `etl_writer` / `analyst_ro` / `auditor`；
7. A 的 010/015、B 的 020/005/040+ETL 已合入并在真实数据上验证（D-021 解除）；C 在独立库 `sedb_c_real`（PG14.25）真实数据上重跑安全/B6/RQ/web，B 在 PG16.10 测试库真实数据上重跑 security/RQ/web 与 B6 合成夹具。剩余为 G4 主库 `sedb` 的最终导入验收（由 B/小组确认）。

## 10  安全测试与证据

运行：

```bash
psql -d sedb -v ON_ERROR_STOP=1 -f tests/security_tests.sql
```

覆盖内容：

1. 静态权限矩阵（web_ro / analyst_ro / etl_writer / auditor；含 schema、表、例程 EXECUTE；验证 `web_ro` 不能执行刷新/分析/质检例程、`etl_writer` 不能调用 `sp_run_analysis`，以及 PUBLIC 默认权限已被收回）；
2. 脱敏视图列检查（`v_users_public` 不含真实敏感列且只暴露约定的 7 列；`v_audit_public` 不含 `detail`）；
3. `web_ro` 实际访问：读取 `users` / `audit_log` 被拒（`insufficient_privilege`），读取 `posts` / `v_users_public` / `v_question_detail` 成功；
4. `etl_writer` 更新 `users.location` 成功并触发审计（事务内验证后回滚）；
5. 非敏感更新不写审计，敏感更新写审计且不含原值。

结果：`tests/security_tests.sql` 5 节与 `tests/b6_objects_tests.sql` 5 节**全部通过**。
- 合成夹具（PostgreSQL 14.25）：输出见 `docs/test-results/c-local-validation.md` 与 `c-local-validation.log`；
- 真实 bioacoustics（C 的 PG14.25 独立库，正式 A/B/C 脚本 + B4 ETL）：`c-real-security.log`、`c-real-b6.log`，汇总见 `docs/test-results/c-real-data-validation.md`；
- B 的 PostgreSQL 16.10 测试库：真实数据 security/RQ/web 通过（`b-b4-integration.md`），B6 合成夹具通过（`b-b6-pg16-integration.md`）。
- 剩余：主库 `sedb` 的 G4 最终导入验收由 B/小组确认；是否在 PG16 真实库上再跑一次 B6 对象测试待确认。

## 11  残余风险与后续

- **未启用行级安全（RLS）**：当前用视图 + 列权限实现列级最小化；若以后需要“按行”限制（例如不同研究项目只能看部分数据），再为 `users` 等表启用 RLS 并补策略；评审 §3 的方案 A 已满足本阶段目标；
- **登录账号口令管理**：本方案不自动创建登录账号或口令；课程演示使用本地账户，若迁移到共享机器应改用独立账号 + 强口令 / `pg_hba.conf` 限制；
- **审计 actor 粒度**：取 `session_user`；共享登录账号时审计粒度有限；生产化应一号一人；
- **`db_owner` 仅为权限角色**：对象 OWNER 未转移；若需其执行 DDL，按第 3 节的说明处理；
- **备份**：生产化前需配置定期备份与恢复演练（如 `pg_dump`），并保护备份文件中的个人资料；
- **许可与来源记录**：需 A/B 在内容表保留 `content_license` 并确认 dump 版本（`docs/data.md`），C 的安全 / 合规章节引用该来源。
