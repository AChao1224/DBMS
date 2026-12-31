# A 的 010 与 C 的 B6 `050_views_query.sql` 接口检查

- 日期：2026-12-31；环境：PostgreSQL 16.16（WSL/Docker 临时库）
- 对象：A 的 `sql/010_content_schema.sql` + 最小 `users` 测试占位（不是 B 的 020）+ A 的 `015` + C 的 `030`；再执行 C 在 **`c-b6`** 分支的 `sql/050_views_query.sql`。
- 目的：检查 A 的 010 是否满足 B6 的 4 个查询视图；只用于接口验证，不代表 B 的 020/正式联调。

## 结果

### 1. 原版 C 的 050（c-b6）

```text
BEGIN
psql:<stdin>:42: ERROR:  column q.favorite_count does not exist
LINE 9:     q.favorite_count,
            ^
```

原因：`v_question_detail` 选择了 `q.favorite_count`；A 的 010 按真实 `Posts.xml` 不建该列（A2：本 dump 无 `FavoriteCount`；D-023/D-028）。

### 2. 临时去掉 050 的 `q.favorite_count` 后

仅为了验证“是否还有别的 A 列冲突”，在工作区临时副本中删除 `q.favorite_count,` 这一行后重跑：

```text
CREATE VIEW        -- v_question_detail
COMMENT
CREATE VIEW        -- v_tag_usage
COMMENT
CREATE VIEW        -- v_user_activity
COMMENT
CREATE VIEW        -- v_import_qc
COMMENT
REVOKE
COMMIT
```

4 个视图均创建成功。

## 结论

- A 的 010 与 C 的 B6 050 的**唯一 A 侧列冲突**是 `posts.favorite_count`。
- A 不建该列（任务书要求“文档有、实际没有的字段不得写入模式”）；C 应从 050 的 `v_question_detail` 删除该列，或全员明确改用含 `FavoriteCount` 的 dump 后重新走变更流程（D-028）。
- 这项检查没有修改 C 的文件；临时副本未提交。B 的 020 正式落地后，仍需用正式脚本 + 真实数据重跑 B6 全套测试。
- C 的 050 除该列外，所引用的 A 列（`posts.title/score/view_count/answer_count/comment_count/accepted_answer_id/owner_user_id/creation_date/last_activity_date`、`tags.id/tag_name/count` 等）均能通过该临时验证。
