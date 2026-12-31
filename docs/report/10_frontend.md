# 第 10 章  前端展示（只读列表）

- owner：刘子城；任务：C5（前端）、C7（报告第 10 章）
- 对应实现：`web/app.py`、`web/templates/`、`web/static/`、`tests/smoke_web.py`
- 对应文档：`docs/frontend.md`
- 状态：**已完成**。真实 bioacoustics 数据独立库上 18 项冒烟全部通过（`docs/test-results/c-real-web-smoke.txt`）；殷启超在 PG16.10 真实测试库上通过（`docs/test-results/b-b4-integration.md`）

## 10.1  定位与边界

课程任务书对前端的要求是“仅需要能 list 各个表的数据”。本项目的定位是**通用只读列表页**，不承担搜索、排序、筛选、导出、登录认证和复杂可视化；这些属于后续可扩展项，不应挤占数据库设计的主线。具体目标：

1. 列出当前只读账号可访问的**全部表与视图**，逐表分页浏览数据；
2. 不提供任何写操作，连接强制只读；
3. 敏感数据只通过数据库视图暴露：`users` → `v_users_public`，`audit_log` → `v_audit_public`；
4. 不写死表名/列名：对象与列清单来自数据库系统表和当前账号权限，结构变化后页面自动跟随；
5. 所有标识符来自数据库元数据（白名单），值全部参数化；正文按文本转义输出。

## 10.2  技术栈与启动

- 运行环境：Python 3.13、Flask 3.1.3、psycopg 3.3.11；
- 连接账号：`web_ro` 角色的成员（本机演示账号由 DBA 按环境创建，口令只在环境变量）；
- 连接串：环境变量 `SEDB_DSN`；schema 默认 `public`，每页行数默认 50（限制 5–200）；
- 启动：`.venv\Scripts\python web\app.py`，默认绑定 `127.0.0.1:5000`；`GET /healthz` 用于存活检查（数据库不可用时 503）；
- 路由：
  - `GET /`：对象清单（按表/视图分组，显示对象名、类型、数据库注释）；
  - `GET /object/<name>?page=N`：分页数据（按主键排序，无主键视图按第一列）；
  - `GET /healthz`：存活检查。

## 10.3  动态对象发现与权限边界

页面不维护静态表名清单。首页通过系统目录查询：

- `pg_class` + `has_table_privilege(current_user, oid, 'SELECT')` 发现当前账号可读的表/视图/物化视图；
- `pg_attribute` + `has_column_privilege(...)` 发现列名与类型，按物理顺序展示。

在 22 张基线表 + 4 个查询视图都存在时，`web_ro` 可见 **26 个对象**：

- 20 张基表：张惜惟的 10 张内容域表 + 殷启超的 4 张非敏感表（`badges`、`votes`、`vote_types`、`close_reason_types`）+ 刘子城的 6 张（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`）；
- 6 个视图：4 个查询视图（`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc`）+ 2 个脱敏视图（`v_users_public`、`v_audit_public`）。

`users` 与 `audit_log` 基表不显示：它们对 `web_ro` 没有 SELECT 权限；页面也不应通过应用层“隐藏”来弥补数据库授权错误——权限边界在数据库，应用只负责按权限展示（方案 A，D-003）。在真实 bioacoustics 数据上冒烟确认：首页列出 26 个对象，`/object/users` 与 `/object/audit_log` 返回 404，`v_users_public` 页面不出现任何敏感列名。

## 10.4  分页、显示与安全实现

| 关注点 | 实现 |
|---|---|
| 只读连接 | `psycopg.connect(..., options="-c default_transaction_read_only=on")`；无写路由 |
| 最小权限 | 仅使用 `web_ro` 成员账号；无 `users`/`audit_log` 基表权限、无派生表写权限、无例程 EXECUTE |
| 对象/列标识符 | 来自当前账号可见对象的元数据；匹配后使用 `psycopg.sql.Identifier` 引用；未知对象/无权限对象统一 404 |
| 值参数 | `LIMIT/OFFSET` 参数绑定；不把 URL 参数拼进 SQL |
| 防 XSS | Jinja2 自动转义；模板不使用 `\|safe`；`posts.body` 等 HTML 以文本显示 |
| 分页 | `LIMIT PAGE_SIZE + 1 OFFSET ...` 多取一行判断下一页，不做 `COUNT(*)`；上下页链接保留对象名 |
| 排序 | 优先使用主键列（多列主键按序）；视图/无主键对象按第一列 |
| 显示 | NULL 显示为“—”；JSON/数组转 JSON 文本；超过 240 字符截断加“…”；全部转义 |
| 错误 | 数据库错误返回 503 友好页面，不泄露连接串；错误页面不回显 DSN |
| 大表保护 | 单页上限 200 行；分页不 `COUNT(*)`；可另加 `statement_timeout` |

## 10.5  页面与真实数据截图

真实数据测试库 `sedb_c_real` 上重新截取的页面见 `docs/screenshots/`：

- `real_index.png`：首页（20 表 + 6 视图；`users`/`audit_log` 基表不出现）；
- `real_object_posts.png`：`posts` 宽表分页（真实 1,859 行）；长文本截断、正文 HTML 转义；
- `real_object_v_users_public.png`：脱敏用户视图 7 列（仅公开字段）；
- `real_object_v_question_detail.png`：问题详情视图（583 个问题，仅公开显示名与采纳摘要）。

真实截图由本地 Flask 服务（`127.0.0.1:5055`）+ Edge 无头模式抓取，数据库为张惜惟、殷启超、刘子城的正式脚本 + B4 ETL 导入的 `sedb_c_real`。另保留合成夹具阶段的 `index.png`、`object_posts.png`、`object_v_users_public.png` 作为界面布局对照。**截图说明**：真实截图中的用户显示名属于 `v_users_public` 的公开列；报告正文不列真实用户名榜单，统计结论以 `docs/analysis_results.md` 与 `docs/test-results/` 为准。

## 10.6  真实数据验证

在真实 bioacoustics 数据独立库 `sedb_c_real`（张惜惟、殷启超、刘子城的正式脚本 + B4 ETL）上，`python tests/smoke_web.py` 18 项全部通过：

- 首页 200，列出 26 个对象；存在 `v_users_public`；不直接列出 `users`/`audit_log` 基表；
- `/healthz` 返回 ok；
- `/object/users`、`/object/audit_log` 返回 404（`web_ro` 无权限）；
- `posts` 第 1/2 页 200；`posts.body` 的 HTML 未以原始标签输出；
- `v_users_public` 页面 200；不出现 `about_me`、`location`、`website_url`、`last_access_date`、`account_id` 五个敏感列名；
- 带注入样式字符的对象名返回 404；
- 首页对象数为 26，`v_question_detail` 在真实数据上返回 583 行（问题数）。

完整输出：`docs/test-results/c-real-web-smoke.txt`；殷启超在 PG16.10 真实测试库上也得到 `ALL WEB SMOKE TESTS PASSED`（`b-b4-integration.md`）。

## 10.7  局限与后续

1. 只做列表 + 分页，无搜索、排序控件、筛选、导出；
2. 长文本（如 `posts.body`）在列表页截断显示，**不改写数据库内容**；完整正文需用 `psql` 或后续详情页；
3. 宽表（`posts` 21 列）横向滚动，窄屏体验一般；字段级隐藏由视图负责，不在应用层做脱敏；
4. 未做登录认证与多用户会话；默认绑定 `127.0.0.1`，仅课程演示；
5. 使用 Flask 开发服务器；长期运行可换 waitress/gunicorn（不在本任务范围）；
6. 若改为评审方案 B（`web_ro` 仅视图），需为每张待展示表建只读视图并调整对象发现说明；当前实现是方案 A（D-003）。

## 10.8  结论

前端用最小代码量证明了三件事：① 数据库中的每个授权对象都能被列出和分页浏览；② 敏感基表确实不可见、敏感列确实不出现；③ 动态对象发现比硬编码更容易在结构演进中保持正确。它满足课程“能 list 各表”的最低要求，并为数据库权限设计提供了可观察的验收界面。
