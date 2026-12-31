# 第 7 章  ETL 与数据导入（草稿）

- 负责人：殷启超
- 对应任务：B4
- 代码：`etl/import_dump.py`、`sql/005_staging.sql`、`sql/025_votes_post_fk_not_valid.sql`
- 数据：bioacoustics 2026-03-31 社区镜像

## 7.1 数据源与规模

8 个核心 XML 共 28,294 行：

| 文件 | 行数 |
|---|---:|
| Posts | 1,859 |
| Users | 3,874 |
| Comments | 1,700 |
| Votes | 11,069 |
| Badges | 4,786 |
| PostHistory | 4,688 |
| PostLinks | 112 |
| Tags | 206 |

查找表/审核公告 XML 均缺失（见 `docs/data.md`）；`post_tag` 由 Posts.Tags 派生 1,596 行。

## 7.2 导入流程

1. `import_batch` 写入 `running` 批次（站点、dump 版本、SHA256）；
2. 数据事务内：关闭增量触发器 → 删除旧 `fk_votes_post` → `TRUNCATE users CASCADE` → 清空 `stg_*`；
3. 用 lxml `iterparse` 流式解析 8 个 XML，`COPY` 到暂存表（禁用 DTD/外部实体）；
4. 按依赖顺序转换：`users → posts → tags → post_links → comments → votes → badges → post_history`；
5. `posts.accepted_answer_id` 全部 posts 到位后再更新；
6. `post_tag` 由 `stg_posts.tags` 解析（兼容 `<t1><t2>` 与 `t1|t2`）；
7. 补 `fk_votes_post`（NOT VALID）；
8. 调用 `sp_refresh_tag_stats()`、`sp_refresh_tag_cooccurrence()`、`sp_refresh_user_activity()`；
9. 写入行数/耗时，批次置 `succeeded`；失败则回滚数据、批次置 `failed`。

## 7.3 字段与数据质量处理

| 源字段/问题 | 处理 |
|---|---|
| `Users.Id=-1` | 保留 Community 哨兵；`account_id=-1` |
| `Users` 缺 `EmailHash`/`ProfileImageUrl`/`Age` | 不建列；刘子城的 080 已同步（D-008/D-016） |
| `Posts.Tags` | 583/583 为 `<t1><t2>`，兼容旧 `t1|t2` |
| `Posts.AcceptedAnswerId` | 227 个均合法；先 NULL 后更新 |
| `Votes.UserId` | 仅 8 行有值（6 BountyStart、2 Favorite），其余 NULL |
| `Votes.PostId` 242 个孤儿 | 保留全部票；导入后 `NOT VALID` FK（D-018） |
| `Badges.(user_id,name,date)` 重复 | 不建唯一约束；只建 Id PK |
| `PostHistory.RevisionGUID` | 空串→NULL；不建唯一约束（803 组重复） |
| `PostHistory.ContentLicense` 缺失 | NULL；其余值来自张惜惟的 `content_license` 种子 |
| 枚举值 | `post_types`/`link_types`/`history_types`/`vote_types`/`content_license` 由张惜惟/殷启超种子覆盖；`close_reason_types` 为参考字典 |

## 7.4 幂等、批次与可复现

- 默认是**全量重载**：每次先清空核心/派生统计再导入；连续两次导入，核心表行数不变（28,294），`post_tag` 1,596。
- 重跑前删除 `fk_votes_post`，导入后以 NOT VALID 重建；历史 242 个孤儿不会阻塞。
- `import_batch` 保留成功/失败历史；当前开发库有失败记录（iterparse 参数、FK 重跑），最新批次为 succeeded；重建库是干净成功批次。
- 命令与字段映射见 `docs/etl.md`；从零重建见 `docs/rebuild_log.md`。

## 7.5 验证结果

- `verify_counts.sql`：ALL COUNT CHECKS PASSED。
- `verify_constraints.sql`：ALL CONSTRAINT CHECKS PASSED。
- `tests/security_tests.sql`：ALL SECURITY TESTS PASSED。
- RQ1–RQ3 在 `analyst_ro` 下执行成功；前端 `smoke_web.py`：ALL WEB SMOKE TESTS PASSED。
- 首次导入耗时约 2.42 秒；重建库约 1.42 秒（1.86k 帖子，数据量小）。

## 7.6 限制

- 只支持全量重载；`--files` 仅用于 `--dry-run`。
- 当前是社区镜像；换官方 Archive.org 包需重新核对 Users 字段、Votes.UserId、Votes.PostId 孤儿与 Tags 编码。
- `Votes.UserId` 稀疏，RQ3 的“用户投票行为”无法代表全站；报告需在 limitation 中注明。
- 当前站点小；大数据量下的导入性能、事务/内存与磁盘占用需另测。
