# A 内容域 DDL 验证记录（本地 PostgreSQL 16）

- 日期：2026-12-31
- owner：A；任务：A6
- 环境：WSL Ubuntu 20.04 中的 Docker 容器，PostgreSQL **16.16 (Debian 16.16-1.pgdg13+1)**；不是 B 的 `D:/pgdata/sedb` 环境
- 说明：为了验证 A 的 010/015，用一个**最小 `users` 占位**代替尚未合入的 B 的 020；占位只含 `id`、`display_name` 和 `-1/1/2` 三行，不是 B 的交付物。B 的正式 020 合入后，必须在真实数据库上按 `005 → 010 → 020 → 015 → 030` 复跑。
- 本次未连接/修改 B 的数据库；`D:/pgdata/sedb` 不在本机（属于 B 的环境记录）。

## 1 复现命令

在 WSL 中执行（数据库 `sedb` 是本容器内的临时测试库）：

```bash
# 1. 在临时库（空 schema）中执行 A 的 10 张内容表
psql -U postgres -d sedb -f sql/010_content_schema.sql
# 2. B 的 users 的最小占位（仅 A 的本地测试用；正式由 B 的 020 提供）
psql -U postgres -d sedb -f docs/test-results/a-content/users_stub_for_a_tests.sql
# 3. A 的 4 个跨域 users 外键
psql -U postgres -d sedb -f sql/015_content_user_fks.sql
# 4. 约束正/负例
psql -U postgres -d sedb -f docs/test-results/a-content/constraint_tests.sql
# 5. 表结构与约束清单
psql -U postgres -d sedb -f docs/test-results/a-content/show_a_schema.sql
```

原始输出：

- 表结构 / `\d+` / 约束清单：[`a-content-schema-pg16.txt`](a-content-schema-pg16.txt)
- 约束正/负例：[`a-content-constraint-tests-pg16.txt`](a-content-constraint-tests-pg16.txt)
- C 的 030 兼容性：[`a-c030-compat-pg16.txt`](a-c030-compat-pg16.txt)

说明：`users_stub_for_a_tests.sql` 只是 A 的测试占位，不是 B 的交付物；B 的 020 合入后，应替换为正式 020 并重跑。

## 2 结果

### 2.1 010 空库执行

- 命令成功，`COMMIT`。
- 10 张内容表全部建立：`post_types`、`link_types`、`history_types`、`content_license`、`tags`、`post_tag`、`posts`、`comments`、`post_history`、`post_links`。
- 种子行数：`post_types` 15、`link_types` 2、`history_types` 35、`content_license` 3。
- `\d+` 对 10 张表的输出、PK/FK/UK/CHECK 清单见 `a-content-schema-pg16.txt`。

### 2.2 015 的执行顺序守卫

- 在没有 `users` 的 `sedb_neg` 库中：010 成功（`rc=0`）；随后 015 以 `rc=3` 失败，错误为：

```text
ERROR: 015_content_user_fks.sql: users 不存在；请先执行 B 的 020_users_review_schema.sql
```

- 在 `users` 占位存在后：015 成功；015 再执行一次也成功（`rc=0`，约束存在则跳过），证明可重复执行；4 个外键为：

```text
fk_comments_user          FOREIGN KEY (user_id) REFERENCES users(id)
fk_post_history_user      FOREIGN KEY (user_id) REFERENCES users(id)
fk_posts_last_editor_user FOREIGN KEY (last_editor_user_id) REFERENCES users(id)
fk_posts_owner_user       FOREIGN KEY (owner_user_id) REFERENCES users(id)
```

- 该测试证明：010 不依赖 users 可独立执行；015 不会静默跳过，也不会在 users 缺失时创建半套外键。

### 2.3 约束正/负例

合法样例：

- 同一事务中先插入 `posts(id=100, type=1, accepted_answer_id=101)`，再插入回答 `101(parent_id=100)`，提交成功 → 自引用外键的 `DEFERRABLE INITIALLY DEFERRED` 生效。
- 插入 tags / post_tag / comments / post_history（`content_license=NULL`）/ post_links 成功。

12 个负例均被拒绝（详见原始输出）：

1. 重复 `tags.tag_name`；
2. `tag_name` 首尾空白；
3. 负 `tags.count`；
4. 问题带 `parent_id`；
5. 回答不带 `parent_id`；
6. 回答设置 `accepted_answer_id`；
7. 非法 `content_license`；
8. 重复 `post_tag` 主键；
9. `comments.user_id` 不存在于 users（015 外键）；
10. `comments.post_id` 不存在；
11. 非法 `post_history_type_id`；
12. 非法 `link_type_id`。

**A6 自检结论：通过（本地 PG16 空库 + 约束测试）**；G4 全库复跑仍需 B 的正式 020 与其余脚本。

## 3 与 C 的兼容性

- 在 A 的 010 + `users` 占位 + A 的 015 之后，C 的 `sql/030_derived_governance_schema.sql` 成功创建 7 张派生/治理表（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log`）；表数 18 = A 10 + users 1 + C 7。证据见 `a-c030-compat-pg16.txt`。
- 该测试只验证 A/C 接口，不代表 B 的 020、050、060、070、080 已通过。

## 4 注意

- `docs/test-results/a-content/users_stub_for_a_tests.sql`、`constraint_tests.sql` 是 A 的测试夹具/证据，**不是生产脚本，不在 run_all.sql 中**；A 的正式交付是 `sql/010_content_schema.sql` 与 `sql/015_content_user_fks.sql`。
- B 的 020 合入后，`users_stub_for_a_tests.sql` 应替换为正式 020；测试数据插入前须清理测试库，不能在共享/生产库执行。
- 本记录不替代 B 的 G4 全新环境复跑。
