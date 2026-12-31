# C5 前端只读列表页（docs/frontend.md）

- owner：C
- 对应任务：C5（前端只读列表页）
- 对应代码：`web/app.py`、`web/templates/`、`web/static/`、`tests/smoke_web.py`
- 状态：**已完成并在合成夹具与真实 bioacoustics 数据上验证**。`tests/smoke_web.py` 18 项在真实数据独立库 `sedb_c_real` 上全部通过（`docs/test-results/c-real-web-smoke.txt`），B 也在 PG16.10 真实测试库上通过（`b-b4-integration.md`）。页面无需改代码即可展示真实数据；`docs/screenshots/real_*.png` 是真实数据测试库的页面截图，`index.png`、`object_posts.png`、`object_v_users_public.png` 为早期合成样例截图（保留作布局对照）
- 依赖：`sql/080_security.sql` 已执行；连接账号为 `web_ro` 角色的成员（见 `docs/security.md`）

## 1  目标与边界

课程任务书对前端的要求是“仅需要能 list 各个表的数据”。本页面的目标：

1. 列出当前只读账号可访问的**全部表与视图**，逐表分页浏览数据；
2. 不提供任何写操作；连接强制只读；
3. 敏感数据只通过数据库视图暴露：`users` → `v_users_public`，`audit_log` → `v_audit_public`；
4. 不写死表名/列名：对象清单与列清单来自数据库系统表 + 当前账号权限，表结构变化后页面自动跟随；
5. 所有标识符来自数据库元数据（白名单），值全部参数化；正文按文本转义输出。

不在范围：搜索、排序控件、筛选、导出、登录认证、复杂可视化、大屏。需要看某个对象的完整内容时，可用 `psql` 或数据库客户端查询。

## 2  前置条件与启动

### 2.1  数据库

1. 已按顺序执行 A/B/C 的建表、视图、过程、触发器、安全脚本（至少 `010`、`020`、`030`、`050`、`060`、`070`、`080`；本地验证用 `tests/fixtures/run_c_local.sh` 的占位夹具）；
2. 已创建登录账号并授予 `web_ro`（示例，口令由 DBA 替换）：

   ```sql
   CREATE USER sedb_web LOGIN PASSWORD '<change-me>';
   GRANT web_ro TO sedb_web;
   ```

3. 连接串只放环境变量 `SEDB_DSN`，不要提交到仓库。

### 2.2  Python 依赖与启动

```bash
python -m venv .venv

# Windows
.venv\Scripts\pip install -r web\requirements.txt

# Linux / macOS
.venv/bin/pip install -r web/requirements.txt
```

设置环境变量并启动（Windows PowerShell 示例）：

```powershell
$env:SEDB_DSN = "host=127.0.0.1 port=5432 dbname=sedb user=sedb_web password=<change-me>"
$env:SEDB_SCHEMA = "public"          # 可选，默认 public
$env:SEDB_PAGE_SIZE = "50"           # 可选，5–200，默认 50
$env:SEDB_WEB_HOST = "127.0.0.1"     # 默认 127.0.0.1，仅本机访问
$env:SEDB_WEB_PORT = "5000"          # 默认 5000
.venv\Scripts\python web\app.py
```

打开 <http://127.0.0.1:5000/>。可用 `GET /healthz` 做存活检查（返回 `{"status":"ok"}` 或 503）。

| 环境变量 | 必需 | 默认 | 说明 |
|---|---:|---|---|
| `SEDB_DSN` | 是 | 无 | libpq 连接串，使用 `web_ro` 成员的登录账号；请勿写入仓库 |
| `SEDB_SCHEMA` | 否 | `public` | 发现对象的 schema |
| `SEDB_PAGE_SIZE` | 否 | 50 | 每页行数，限制在 5–200 |
| `SEDB_WEB_HOST` | 否 | `127.0.0.1` | 监听地址；课程演示保持本机 |
| `SEDB_WEB_PORT` | 否 | 5000 | 监听端口 |

## 3  页面与交互

页面截图（真实测试库 `sedb_c_real`，2026-12-31；`SEDB_PAGE_SIZE=20`）：

![首页：可访问的 26 个对象](screenshots/real_index.png)

*首页：表 20 个 + 视图 6 个；`users` 与 `audit_log` 基表不在清单中，由脱敏视图替代。*

![posts 表：分页列表](screenshots/real_object_posts.png)

*posts 表第 1 页（真实数据）：宽表横向滚动；长文本截断显示（240 字符），正文 HTML 被转义为文本。*

![v_users_public：脱敏用户视图](screenshots/real_object_v_users_public.png)

*v_users_public（真实数据）：仅 id、display_name、reputation、creation_date、views、up_votes、down_votes 七列。*

> 早期合成样例截图（`index.png`、`object_posts.png`、`object_v_users_public.png`）保留作布局对照；页面结构相同。真实截图由本地 Flask + Edge 无头模式抓取；截图中的公开显示名不作为报告统计结论。

路由：

| 路由 | 说明 |
|---|---|
| `GET /` | 对象清单：按“表 / 视图”分组，显示对象名、类型、数据库注释（如有） |
| `GET /object/<name>?page=N` | 某对象的分页数据；`N ≥ 1`，按主键排序（无主键时按首列） |
| `GET /healthz` | 存活检查；数据库不可用时返回 503 |

行为细节：

- **对象发现**：`pg_class` + `has_table_privilege(current_user, oid, 'SELECT')`，只显示当前账号有 SELECT 权限的表 / 视图 / 物化视图；
- **列发现**：`pg_attribute` + `has_column_privilege(...)`，按物理顺序输出列名与类型（类型显示在表头小字）；
- **分页**：`LIMIT PAGE_SIZE + 1 OFFSET ...`，多取一行判断“下一页”是否存在，不做 `COUNT(*)`；上 / 下一页链接保留对象名；
- **排序**：优先使用该对象的主键列（多列主键按序），视图或无主键对象按第一列；保证翻页稳定；
- **单元格显示**：NULL 显示为“—”；JSON/数组转 JSON 文本；超过 240 字符截断并加“…”；全部经 Jinja2 自动转义；
- **空表**：显示“本页没有数据”；不报错；
- **错误**：未知对象或当前账号无权限的对象统一 404；数据库连接 / 查询失败返回 503 友好页面，连接串不会出现在页面或日志消息中。

## 4  实现要点（安全相关）

| 要点 | 实现 |
|---|---|
| 只读连接 | `psycopg.connect(..., options="-c default_transaction_read_only=on")`；应用没有 POST/PUT/DELETE 路由 |
| 最小权限 | 只使用 `web_ro` 成员账号；该角色无 `users` / `audit_log` 基表 SELECT 权限，无派生表写权限、无过程 EXECUTE |
| 防 SQL 注入 | 对象名必须精确匹配“当前账号可见对象清单”；标识符用 `psycopg.sql.Identifier`；`LIMIT/OFFSET` 用参数绑定；不把 URL 参数拼进 SQL |
| 防 XSS | Jinja2 自动转义；模板不使用 `| safe`；帖子正文中的 HTML 以文本展示 |
| 信息最小化 | 前端不读取 / 不展示 `users` 敏感列；`audit_log.detail` 不在 `v_audit_public` 中 |
| 凭据 | 只从环境变量 `SEDB_DSN` 读取；仓库 `.gitignore` 排除 `.env*`；错误页面不回显 DSN |
| 大表保护 | 分页不 `COUNT(*)`；单页行数有上限；查询使用数据库索引（见 B 的索引设计）；可在 DSN 或数据库层另加 `statement_timeout` |

> 说明：本应用不做“对象名白名单文件”，白名单就是数据库返回的“当前账号有权限的对象”。如果 DBA 误给 `web_ro` 授权 `users` 基表，页面会如实显示——这是数据库授权问题，应由安全测试（`tests/security_tests.sql`）拦截，而不是在应用里硬编码隐藏。换句话说，**权限边界在数据库，应用只负责按权限展示**。

## 5  本地验证结果（真实数据）

环境：Windows Python 3.13 + WSL Ubuntu 22.04 + PostgreSQL 14.25；Flask 3.1.3；psycopg 3.3.11；测试库 `sedb_c_real`（A/B/C 正式脚本 + B4 导入的真实 bioacoustics 数据）；前端账号为 `web_ro` 成员。

真实数据命令与输出：

```text
$ $env:SEDB_DSN = "host=127.0.0.1 port=5432 dbname=sedb_c_real user=... password=..."
$ python tests/smoke_web.py
PASS: GET / 返回 200
PASS: 首页列出可访问对象（26 个）
...
ALL WEB SMOKE TESTS PASSED
```

完整输出见 `docs/test-results/c-real-web-smoke.txt`（18 项）；真实数据首页为 20 张基表 + 6 个视图，`users`/`audit_log` 基表不可见，`posts` 共 1,859 行、`v_users_public` 可正常展示。

合成夹具上的同一组断言也全部通过（`docs/test-results/c-local-validation.md`）；以下保留当时的命令输出作为对照：

```text
$ python tests/smoke_web.py        # SEDB_DSN 指向 sedb_web（web_ro 成员），SEDB_PAGE_SIZE=3
PASS: GET / 返回 200
PASS: 首页列出可访问对象（26 个）
PASS: 首页存在 v_users_public（脱敏用户视图）
PASS: 首页不直接列出 users 基表
PASS: 首页不直接列出 audit_log 基表
PASS: GET /healthz 返回 ok
PASS: /object/users 返回 404（web_ro 无权限）
PASS: /object/audit_log 返回 404（web_ro 无权限）
PASS: GET /object/posts?page=1 返回 200
PASS: posts.body 的 HTML 被转义（未以原始标签输出）
PASS: GET /object/posts?page=2 返回 200
PASS: GET /object/v_users_public 返回 200
PASS: v_users_public 页面不出现敏感列名 about_me / location / website_url /
      last_access_date / account_id（共 5 个真实敏感列）
PASS: 带注入样式字符的对象名返回 404
ALL WEB SMOKE TESTS PASSED
```

合成样例输出见 `docs/test-results/web-smoke-output.txt`（文本与上面同构）；截图命令与数据库验证见 `docs/test-results/c-local-validation.md`。真实数据日志见 `docs/test-results/c-real-web-smoke.txt`。

**对象数口径（完整基线 + C 的 4 个查询视图（050）都存在时）**：

- `web_ro` 可见 20 张基表：A 的 10 张内容域表 + B 的 4 张（`badges`、`votes`、`vote_types`、`close_reason_types`）+ C 的 6 张（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`）；
- 6 个视图：`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc`（C 的 050，B6 接管）+ `v_users_public`、`v_audit_public`（C 的 080）；
- 合计 **26 个对象**；`users` 与 `audit_log` 的基表不出现在页面；若 4 个查询视图未建，数量相应减少（页面自动跟随，不需改代码）。

## 6  局限与后续

- 只做“列表 + 分页”，没有搜索、排序、筛选、导出；如需，另开任务；
- 长文本（如 `posts.body`）在列表页截断显示，**不改写数据库内容**；完整正文可用 `psql` 或后续详情页查看；
- 宽表（posts 21 列）横向滚动，窄屏体验一般；这是“每个表列数据”的直接呈现，未做字段级隐藏（隐藏由视图负责）；
- 未做登录认证与多用户会话；默认绑定 `127.0.0.1`，课程演示用；不要直接暴露到公网；
- 使用 Flask 开发服务器；如要长期运行可改用 waitress/gunicorn（不在本次任务范围）；
- 若采用评审建议的方案 B（`web_ro` 仅视图），需要为每张待展示表建只读视图并更新 `web/` 的发现逻辑说明——当前实现是方案 A（见 `docs/security.md` 第 7 节与 `docs/decisions.md` D-003）。
