# 第 9 章  安全与隐私设计

- owner：刘子城；任务：C4（安全与隐私）、C7（报告第 9 章）
- 对应实现：`sql/080_security.sql`、`tests/security_tests.sql`
- 对应验证：`docs/test-results/c-real-security.log`、`docs/test-results/c-real-web-smoke.txt`、`docs/test-results/c-local-validation.log`、`docs/test-results/b-b4-integration.md`
- 状态：**已完成**（真实 bioacoustics 数据在刘子城的 PG14.25 独立库 `sedb_c_real` 与殷启超的 PG16.10 测试库均通过；G4 主库导入验收待小组确认）

## 9.1  目标与威胁模型

本系统是课程研究环境中的单机数据库，不承担 7×24 在线服务，但仍按“最小权限、默认不暴露、可追溯、可复跑验证”的原则设计。需要保护的主要资产是 `users` 中的个人资料与 `audit_log` 中的审计信息，威胁包括：

1. **越权读取**：前端或分析账号直接读取 `users` 敏感列、`audit_log` 明细；
2. **越权写入与误删**：应用账号改写或删除核心数据；
3. **注入类攻击**：前端拼接 SQL、对象名来自 URL、正文 HTML 造成 XSS；
4. **恶意 XML**：ETL 解析时触发外部实体（XXE）或读取本地文件；
5. **结果与日志泄露**：分析结果保存个人数据、审计日志保存敏感原值；
6. **凭据泄露**：连接串、口令、SSH 私钥进入仓库。

不在本章范围：操作系统与磁盘加密、网络边界防护、企业级密钥管理、面向公网的高可用部署；这些在“残余风险”中说明。

## 9.2  资产与真实字段

B2 对真实 `Users.xml` 的剖析确认：该 dump 的 Users 只有 12 个字段，**不存在** `EmailHash`、`ProfileImageUrl`、`Age`（D-016）。因此安全设计以真实字段为准，不照旧文档造列：

| 资产 | 位置 | 敏感原因 | 处理 |
|---|---|---|---|
| 用户个人资料 | `about_me`、`location`、`website_url`、`last_access_date`、`account_id` | 简介/地理/外链可识别个人；账号 ID 可关联其他站点；最近访问时间属于活动轨迹 | 不进入 `v_users_public`；`web_ro`/`analyst_ro` 均无 `users` 基表 SELECT；审计前四列的变更 |
| 显示名、声望、注册时间、浏览/投票计数 | `display_name`、`reputation`、`creation_date`、`views`、`up_votes`、`down_votes` | 公开资料，但仍可能被组合识别 | 通过 `v_users_public` 的 7 个公开列只读提供 |
| 帖子、评论、修订历史 | `posts.body`、`comments.text`、`post_history.*` | 内容公开，但可能含他人隐私或恶意 HTML | 原样入库、只读；前端转义输出，不改写源内容 |
| 审计日志 | `audit_log.detail` | 可推断资料修改时间与列名 | 仅 `auditor` 可读基表；前端读 `v_audit_public`（隐藏 `detail`）；不记录原值 |
| 导入批次 | `import_batch`（文件、哈希、行数） | 可能暴露本机路径/文件名 | `web_ro`/`analyst_ro`/`auditor` 只读；`v_import_qc` 隐藏 `note` 与 `source_file` |
| 凭据 | 连接串、口令、SSH 私钥 | 高 | 不入库、不入 Git；环境变量/本地文件；`.gitignore` 排除 `.env*`、`data/` |

## 9.3  角色与最小权限

`080_security.sql` 创建 5 个 **NOLOGIN 权限角色**，登录账号由 DBA 按环境创建并授予角色成员关系，口令不写入脚本或仓库。对象所有者不在 080 中转移；`db_owner` 是权限角色而非对象 OWNER，若要用其执行 DDL，需按 080 说明由 DBA 处理。

| 角色 | 定位 | 核心权限 | 明确禁止 |
|---|---|---|---|
| `db_owner` | 建库/迁移/运维 | schema `public` 的 USAGE+CREATE；现有表/序列/函数的全部权限 | 不作为前端或分析日常账号 |
| `etl_writer` | 增量导入与刷新 | 15 张核心表与暂存表所需 DML；`import_batch` 读写；刷新过程与 `fn_orphan_report` EXECUTE | 无 DDL，不能 TRUNCATE 核心表或 ALTER 约束；**全量重载 ETL 需由对象所有者/超级用户执行**；不能读写 `audit_log`；不能调用 `sp_run_analysis` |
| `analyst_ro` | 研究分析 | 20 张非敏感基表与 6 个视图 SELECT；3 个刷新过程与 `sp_run_analysis` EXECUTE | 不能直接读 `users`/`audit_log` 基表、`v_audit_public`；不能直接写任何表 |
| `web_ro` | 前端展示 | 20 张非敏感基表 + 6 个视图 SELECT | 不能读 `users`/`audit_log` 基表；不能写；不能 EXECUTE 任何刷新/分析/质检例程 |
| `auditor` | 审计与质检 | `audit_log`、`import_batch`、`v_import_qc`、`v_users_public`、`v_audit_public` SELECT；`fn_orphan_report` EXECUTE | 不能读业务表；不能写 |

补充约定：

- `REVOKE ALL ON SCHEMA public FROM PUBLIC` 后仅上述角色与超级用户可使用 `public`，`public` 不再是“人人可建表”的 schema；
- 20 张非敏感基表 = 张惜惟负责的内容域 10 张 + 殷启超负责的用户互动域 4 张（`badges`、`votes`、`vote_types`、`close_reason_types`，排除 `users`）+ 刘子城负责的派生/治理 6 张（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`，排除 `audit_log`）；
- 6 个视图 = 4 个查询视图（`050`）+ 2 个脱敏视图（`080`，`v_users_public`、`v_audit_public`）；
- 权限的最终裁判是数据库：前端按 `has_table_privilege` 动态发现对象（见第 10 章），授权变化会自动反映到页面，应用不做“隐藏表名”的硬编码；
- 4 个过程 + 1 个函数均由刘子城以 `SECURITY DEFINER` 实现，同时 `060` 与 `080` 收回 `PUBLIC` 默认 EXECUTE，再按角色授权；`sp_run_analysis.requested_by` 记录 `session_user`，避免在 SECURITY DEFINER 下记成过程所有者。

## 9.4  脱敏视图与审计触发器

### 9.4.1  `v_users_public`

```sql
CREATE OR REPLACE VIEW v_users_public WITH (security_barrier = true) AS
SELECT u.id, u.display_name, u.reputation, u.creation_date,
       u.views, u.up_votes, u.down_votes
FROM users AS u;
```

只暴露 7 个公开列；隐藏 `account_id`、`about_me`、`location`、`website_url`、`last_access_date`。由于真实数据没有 `email_hash` / `profile_image_url`，视图定义中也不引用这两列（D-016）。`web_ro`、`analyst_ro` 均不能直接读 `users`，只能经此视图读取公开字段。

### 9.4.2  `v_audit_public`

```sql
CREATE OR REPLACE VIEW v_audit_public AS
SELECT a.id, a.occurred_at, a.actor, a.action,
       a.object_type, a.object_id
FROM audit_log AS a;
```

隐藏 `detail` 列（变更列名等细节），供 `web_ro` 展示、`auditor` 使用；完整日志仅 `auditor` 读基表。该视图是评审方案 A 的落地，计入 6 个视图总账（D-004）。

### 9.4.3  审计触发器

`trg_users_audit` 定义在 `080`，其触发函数 `users_audit_fn()` 为 `SECURITY DEFINER` 且收回 PUBLIC 权限：

- 时机：`AFTER UPDATE OF about_me, location, website_url, last_access_date ON users`；
- 写入：`audit_log(actor=session_user, action='UPDATE_SENSITIVE', object_type='users', object_id=NEW.id::text, detail='{"changed_columns":[...]}')`；
- 仅在敏感列值实际发生变化时写入；不记录旧值/新值；
- 测试验证：非敏感更新不写审计；敏感更新写审计且 `detail` 只含 `changed_columns`；`etl_writer` 更新 `users.location` 会触发（事务内验证后回滚）。

追溯限制：`actor` 取 `session_user`（登录角色），不是 SECURITY DEFINER 下的 `current_user`；共享登录账号时审计粒度只能到会话级。生产化应为每个使用者分配独立登录角色。

## 9.5  应用、导入与查询安全

| 威胁 | 控制 | 位置 / 验证 |
|---|---|---|
| 越权读取个人资料 | 最小权限 + 脱敏视图；`users`/`audit_log` 基表不授 web/analyst | `080`；`security_tests.sql` 第 1–3 节 |
| SQL 注入 | 对象名/列名只取数据库元数据并精确匹配可见对象，使用 `psycopg.sql.Identifier`；值全部参数化；不拼接 URL 参数 | `web/app.py` |
| 存储型 XSS | Jinja2 自动转义；模板不使用 `\|safe`；帖子正文 HTML 以文本显示 | `web/templates/`；冒烟测试断言 `<p>` 被转义 |
| 应用误写/误删 | 无 POST/PUT/DELETE 路由；连接 `default_transaction_read_only=on`；`web_ro` | `web/app.py` |
| XXE / 恶意 XML | 殷启超的 ETL 用 lxml `iterparse(..., resolve_entities=False, no_network=True, load_dtd=False)`，不加载 DTD/外部实体；C1 工具只用标准库 ElementTree 且不解析外部实体 | `etl/import_dump.py`；ETL 文档与实测 |
| 审计日志被应用篡改 | web/analyst/etl 无 `audit_log` 读写权限；`auditor` 只读 | `080`；安全测试第 1 节 |
| 凭据泄露 | 连接串/口令只放环境变量；`.env*`、`data/`、`.venv` 等被忽略；仓库无私钥 | `.gitignore`、README |
| 大查询/慢查询 | 前端分页 `LIMIT`，不 `COUNT(*)`；单页行数上限；可在连接层配 `statement_timeout` | `web/app.py` |
| 分析结果泄露 | 分析结果只存聚合值/公开字段；本报告不列真实用户名榜单 | `analysis/RQ*.sql`、`docs/analysis_results.md` |
| 许可与合规 | 保留 `content_license`；报告/页面注明来源与 CC BY-SA；不重新识别个人、不传播原始个人资料 | 第 9.6 节与数据来源章节 |

## 9.6  合规与隐私

1. Stack Exchange 内容按其许可（常见 CC BY-SA）使用；内容表保留 `content_license` 字段，报告/页面注明数据来源与许可，不删除许可字段。
2. 个人资料仅用于课程研究，不做重新识别、不对外传播原始 `users` 数据；报告中的用户示例只用聚合统计，真实用户名榜单不写入正文。
3. 原始 dump/解压文件只保存在本地 `data/`（不进入 Git）；提交包不包含原始数据与个人资料导出。
4. 研究结果（报告、PPT）以聚合结果为主；若需具体用户案例，只用 `v_users_public` 的公开字段并说明来源。
5. AI 辅助生成的文件与代码已记录在 `ai-log/`；最终安全结论需小组人工确认。

## 9.7  测试证据

### 9.7.1  覆盖内容（`tests/security_tests.sql` 5 节）

1. 静态权限矩阵：`web_ro`/`analyst_ro`/`etl_writer`/`auditor` 的 schema、表、例程 EXECUTE 检查；验证 `web_ro` 不能执行刷新/分析/质检例程，`etl_writer` 不能调用 `sp_run_analysis`，以及 PUBLIC 默认权限已收回；
2. 脱敏视图列：`v_users_public` 不含真实敏感列且只暴露 7 列；`v_audit_public` 不含 `detail`；
3. `web_ro` 实际访问：读 `users`/`audit_log` 被拒（`insufficient_privilege`），读 `posts`/`v_users_public`/`v_question_detail` 成功；
4. `etl_writer` 更新 `users.location` 成功并触发审计（事务内验证后回滚）；
5. 非敏感更新不写审计，敏感更新写审计且不含原值。

### 9.7.2  结果

| 环境 | security_tests | 说明 | 证据 |
|---|---|---|---|
| 合成夹具，PG14.25（刘子城） | 5 节 PASS | 含孤儿注入等边界用例 | `c-local-validation.log` |
| 真实 bioacoustics，PG14.25 独立库（刘子城） | 5 节 PASS | 张惜惟、殷启超、刘子城的正式脚本 + B4 ETL；`web_ro` 不能读用户基表 | `c-real-security.log` |
| 真实 bioacoustics，PG16.10 测试库（殷启超） | 5 节 PASS | `sedb_b4_test`；B6 合成夹具在 `sedb_c_test` 通过 | `b-b4-integration.md`、`b-b6-pg16-integration.md` |
| 前端冒烟（真实数据，刘子城） | 18 项 PASS | `/object/users`、`/object/audit_log` 返回 404；敏感列名不出现 | `c-real-web-smoke.txt` |

真实数据额外验证：`fn_orphan_report` 如实报告 `votes.post_id` 存量孤儿 242 行（NOT VALID FK 阻止测试插入孤儿，故注入用例 SKIP）；`v_import_qc` 只读且隐藏 `note`/`source_file`。

## 9.8  残余风险与后续

- **未启用 RLS**：当前用视图 + 列权限实现列级最小化（方案 A）；若以后需要按项目/行限制，再为 `users` 等表启用 RLS 并补策略与测试。
- **登录账号与口令管理**：080 只创建 NOLOGIN 角色；演示用本机账号口令应一人一号、强口令，并限制 `pg_hba.conf`，不要把口令写入仓库。
- **审计 actor 粒度**：取 `session_user`；共享账号时粒度有限。
- **`db_owner` 仅权限角色**：对象 OWNER 未转移；执行迁移需用对象所有者或另行 `ALTER ... OWNER`。
- **备份**：课程环境未配置自动备份；生产化前需定期 `pg_dump` 并保护备份中的个人资料。
- **数据版本**：若换成官方 Archive.org 原包或中等站点，`Users` 可能出现 `EmailHash`/`ProfileImageUrl` 等列，必须同步更新 080 的审计列、`v_users_public` 排除清单与安全测试（D-015）。
- **G4 主库**：真实数据最终导入空主库 `sedb`（PG16）与再跑一次安全验收由殷启超/小组确认；刘子城不修改主库。
