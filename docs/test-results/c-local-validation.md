# C 分支本地验证记录（合成数据）

- 日期：2026-12-31
- 分支：`c-deliver`
- 范围：C 任务 C2–C5（DDL、分析 SQL、安全、前端）的本地联调，以及 C1 的真实 dump 剖析；C2–C5 的验证数据是**合成夹具**，C1 使用真实站点 bioacoustics（2026-03-31 社区镜像）
- 性质：C2–C5 为**合成样例**验证，不是真实 dump 入库后的结果；A/B 的脚本在本轮用占位夹具替代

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

`tests/fixtures/c_base_stub.sql`（会 `DROP SCHEMA public CASCADE`，只能用于一次性测试库）创建：

- 15 张基线基表（A 10 + B 5）+ 2 张暂存占位（`stg_posts`、`stg_error`）；
- 合成样例：5 个用户（含 1 个零活跃用户、3 个带敏感字段）、5 个标签、5 个问题、5 个回答、11 条 `post_tag`、3 条评论、4 条徽章、10 条投票、1 条修订、1 条链接；
- 查询/分析相关字段均填充（`ContentLicense`、`PostTypeId`、`AcceptedAnswerId`、`VoteTypeId` 等）。

`tests/fixtures/c_b_objects_stub.sql` 在 `030` 之后创建 B 的占位对象：4 个查询视图（`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_import_qc`）、4 个过程/函数（`sp_refresh_tag_stats`、`sp_refresh_tag_cooccurrence`、`sp_refresh_user_activity`、`sp_run_analysis`）、`fn_orphan_report`。它们以 `SECURITY DEFINER` 实现，用于模拟 D-010 的接口约定；**不是 B 的交付物**。

## 3  执行的命令

```bash
# 在测试库 sedb_test 上；以 postgres 用户运行（需要建角色 / 超级用户权限）
cd stackexchange/project/root
bash tests/fixtures/run_c_local.sh sedb_test
```

脚本顺序：基表占位 → `sql/030_derived_governance_schema.sql` → B 对象占位 → `sql/080_security.sql` → 刷新派生层 → `tests/security_tests.sql` → `analysis/RQ1..RQ3`（`SET ROLE analyst_ro`）。
完整输出已保存在 [`c-local-validation.log`](c-local-validation.log)；退出码 0（最后一次完整运行为准）。

前端：

```powershell
# 先在测试库中创建 sedb_web 并授权 web_ro（口令为本地测试值）
$env:SEDB_DSN = "host=127.0.0.1 port=5432 dbname=sedb_test user=sedb_web password=<local-test>"
$env:SEDB_PAGE_SIZE = "3"
python tests/smoke_web.py
```

输出见 [`web-smoke-output.txt`](web-smoke-output.txt)：**20 项断言全部 PASS**。

## 4  结果

### 4.1  对象与权限

- `030` 在空库 + 基表占位之后一次执行通过，创建 C 的 7 张表及其局部索引；
- `080` 一次执行通过，创建 5 个 NOLOGIN 角色（`db_owner`、`etl_writer`、`analyst_ro`、`web_ro`、`auditor`）、2 个脱敏视图（`v_users_public`、`v_audit_public`）、触发器 `trg_users_audit` 及支撑函数 `users_audit_fn`，并按角色授予对象权限与过程 EXECUTE；
- 统计（夹具库）：表 24 张（17 基表/暂存占位 + 7 C 派生/治理）、视图 6 个、角色 5 个、`users` 上触发器 1 个、过程/函数 4 + 1 个（B 占位）+ 1 个支撑函数；
- 权限抽查（`has_table_privilege`）：

  | 角色 | posts SELECT | users SELECT | audit_log SELECT | v_users_public | v_audit_public | stg_posts INSERT |
  |---|---:|---:|---:|---:|---:|---:|
  | web_ro | true | false | false | true | true | false |
  | analyst_ro | true | false | false | true | false | false |
  | etl_writer | true | true | false | false | false | true |
  | auditor | false | false | true | true | true | false |

### 4.2  派生层刷新（夹具）

- `tag_stats`：5 行；`python` 3 题、`score_sum=30`、`avg_score=10.00`；`sql` 3 题、`avg 5.67`；`database` 2 题、`avg 6.50`；`performance` 2 题、`avg 4.50`；`pandas` 1 题、`avg 20.00`；
- `tag_cooccurrence`：6 个无序标签对；`sql–database` 共同出现 2 次；其余 5 对各 1 次（`python–sql`、`python–pandas`、`python–performance`、`sql–performance`、`database–performance`）；
- `user_activity_summary`：5 行（含零活跃用户 `eve`）：`alice` 2 问题 / 1 评论 / 4 票 / 2 徽章；`bob` 2 问题 / 2 回答 / 1 评论 / 2 票 / 1 徽章；`carol` 3 回答 / 4 票 / 1 徽章；`dave` 1 问题 / 1 评论；`eve` 全 0；
- 审计触发器：`etl_writer` 更新 `users.location` 后 `audit_log` 产生 1 条 `UPDATE_SENSITIVE`，`detail` 仅含 `changed_columns`；非敏感列（`reputation`）更新不写审计；事务回滚后无残留。

### 4.3  安全测试

`tests/security_tests.sql` 5 节全部通过（见日志第 45–61 行）：

- 静态权限矩阵（4 个角色的表权限、过程 EXECUTE）；
- `v_users_public` 不含 `account_id / about_me / location / website_url / email_hash / profile_image_url / last_access_date`；`v_audit_public` 不含 `detail`；
- `web_ro` 实际读取 `users` / `audit_log` 均被 `insufficient_privilege` 拒绝；可读 `posts` / `v_users_public` / `v_question_detail`；
- `etl_writer` 更新 `users.location` 成功并触发审计；
- 非敏感更新不写审计、敏感更新写审计且不含原值。

### 4.4  RQ 查询（`analyst_ro` 身份）

三个文件均执行成功，结果为合成样例（详见 [`../analysis_results.md`](../analysis_results.md)）：

- RQ1：标签热度 5 行、共现 1 行（阈值 ≥2）、年度趋势 10 行；
- RQ2：回答数分桶 2 行、采纳对比 2 行、最高分采纳检验 1 行；
- RQ3：注册年份 5 行、声望分段 3 行、徽章分段 2 行、高贡献用户 4 行。

### 4.5  前端

- `GET /` 返回 200，列出 **26 个对象**（20 基表 + 6 视图）；`users`、`audit_log` 基表链接不存在；
- `/object/users`、`/object/audit_log` 返回 404；
- `/object/posts?page=1/2` 返回 200；正文中的 `<p>` 被转义为 `&lt;p&gt;`；
- `/object/v_users_public` 返回 200 且不出现 7 个敏感列名；
- 带注入样式字符的对象名返回 404；
- `/healthz` 返回 `{"status":"ok"}`；
- 截图（合成数据，`SEDB_PAGE_SIZE=5`）：[`../screenshots/index.png`](../screenshots/index.png)、[`../screenshots/object_posts.png`](../screenshots/object_posts.png)、[`../screenshots/object_v_users_public.png`](../screenshots/object_v_users_public.png)。

### 4.6  C1 剖析工具冒烟

`tools/profile_c_inputs.py` 在 9 个合成 XML（8 核心 + `PostTypes.xml`）上运行通过：文件清单 9/17、`PostTypes` 2 行、`Posts.PostTypeId` 对账无缺失、`ContentLicense` 分布与标签 Top 输出正常；其余缺失查找表显示“无法对账”。工具输出日志见 [`profile-tool-smoke.log`](profile-tool-smoke.log)（合成样例，不是真实站点结论）。

### 4.7  C1 真实 dump 剖析（bioacoustics，2026-03-31 社区镜像）

真实数据已下载并解压（1,893,635 字节 7z，SHA-256 `8cfd761b…57000`），用同一工具生成完整报告：[`../profiling/generated/bioacoustics.stackexchange.com.md`](../profiling/generated/bioacoustics.stackexchange.com.md)。关键实测：

- 压缩包只有 **8 个核心 XML** + `license.txt` + `sede-and-data-dump-schema.md`；**所有查找表 / 审核公告 XML 都不存在**（证实评审建议的 22 张基线：查找表须 A/B 种子化，审核公告 5 表不建）。
- 行数：Posts 1,859（问题 583 / 回答 1,228 / 其他类型 48）、Users 3,874、Comments 1,700、Votes 11,069、Badges 4,786、PostHistory 4,688、PostLinks 112、Tags 206。
- `ContentLicense`：三文件均为 CC BY-SA 4.0；PostHistory 有 192 行缺该属性。
- **Tags 编码是 `<tag1><tag2>`**（583/583 帖），不是 `tag1|tag2`；工具已修复为兼容两种格式。`Tags.xml` 206 个 TagName 与 Posts.Tags 拆分结果双向一致、`Tags.Count` 全部一致（0 个孤儿 / 0 个未使用 / 0 个不一致）。
- 枚举实际值（PostTypeId 5 个、PostHistoryTypeId 18 个、LinkTypeId 2 个、VoteTypeId 12 个）已记录在 `docs/profiling/lookups.md`，供 A/B 种子化。

> 该节是**真实数据**的 C1 剖析；C2–C5 的本地验证仍是合成数据上的测试（见 4.1–4.5）。C3 的真实 RQ 结果与 C5 的真实页面数据需等 B 的 ETL 将这批数据导入 A/B 正式表结构后重跑。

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

## 6  已知限制与合并前必做

1. **不是 PostgreSQL 16**：本地只有 PG 14.25；`GENERATED ... STORED`、`CREATE ROLE` in DO、`GRANT EXECUTE ON ROUTINE`、`security_barrier` 等在 14 与 16 语法兼容，但合并前应在 PG16 重跑 `030`、`080`、安全测试与 RQ 查询；
2. **A/B 为占位夹具**：真实 `010/020/050/060/070` 落地后，需要用正式脚本替换夹具；尤其核对 users 列名、B 视图/过程名与签名、`stg_*` 前缀、`import_batch` 字段；
3. **B 的过程必须 SECURITY DEFINER**（D-010）；若 B 用别的实现，需更新 080 的授权方式或给角色补对象级权限，并重跑安全测试；
4. **C2–C5 仍为合成样例**：真实 dump（bioacoustics）的 C1 剖析已完成，但真实入库后的派生统计、RQ 结果、性能（导入 / 刷新 / 查询耗时）与真实页面展示仍需等 B 的 ETL 导入 A/B 正式表结构后验证；
5. 页面截图基于合成数据与 PG14 环境，仅用于证明界面与脱敏行为。
