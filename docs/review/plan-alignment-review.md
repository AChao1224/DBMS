# 开工前评审意见：方案口径对齐与待确认事项

- 评审日期：2026-12-31
- 评审对象：`StackExchange逆向工程与本地数据库设计方案.docx`、`StackExchange项目_三人具体任务分工方案.docx`、`README.md`、`figures/`、三个生成脚本
- 评审目的：在写 SQL / ETL / 前端之前，把两份文档中会影响实现的口径对齐，并明确分工落地前需要拍板的事项
- 性质：评审意见，不替代总体方案和分工方案；结论需小组确认后再改源生成脚本

## 0. 结论摘要

方案整体可用，不需要推翻重来。当前最主要的问题不是“设计不够”，而是两份文档和生成脚本之间存在口径不一致；如果直接开始实现，B 的导入器、A 的 DDL、C 的前端/安全会互相打架。

建议先统一以下 5 件事：

1. **表数基线**：22 张；审核/公告文件存在时再扩展到 27 张。
2. **脚本编号**：统一采用 `005–080`。
3. **`web_ro` 权限**：在“仅视图”与“基表 + 脱敏视图”之间二选一，并写进两份文档。
4. **对象总账**：全组 5 视图 + 4 过程 + 3 触发器 + 1 函数（`fn_orphan_report`）。
5. **孤儿策略与行数口径**：先量化，再按外键定策略；明确“核心 + 隔离 = 源”还是“核心保留全部行、孤儿记质量表”。

详细见下文。

## 1. 表数：建议 22 张为基线，27 张为可选扩展

### 现状

- 总体方案 3.2、7.1 把 `PostTypes`、`LinkTypes`、`HistoryTypes`、`VoteTypes`、`CloseReasonTypes` 写成独立 XML 文件，并计划审核/公告 5 表。
- 总体方案 7.1 的表清单按 27 张写；架构图写“核心库 20 张”；分工方案写 A 10 + B 10 + C 7；README 写“计划规模 27 张”。
- 公开 dump 每个站点通常只有 8 个核心 XML：`Badges.xml`、`Comments.xml`、`PostHistory.xml`、`PostLinks.xml`、`Posts.xml`、`Tags.xml`、`Users.xml`、`Votes.xml`（[文件结构示例](https://pkg.go.dev/github.com/SkobelevIgor/stackexchange-xml-to-csv@v0.0.0-20201214225645-ba6b3976afc3)）。审核/公告文件通常不在其中；类型查找表也通常不是独立文件。
- 官方 schema 文档同时覆盖 SEDE 和公开 dump；SEDE 的表比公开 dump 多。不能把 SEDE 的完整表清单直接当成 dump 文件清单。

### 影响

- 若按 27 张写 ER / DDL / 验收，但实际文件只有 8 个，会出现 5 张表无数据、类型查找表无来源的情况。
- B 的“10 张表”实际会变成 5 张左右（`users`、`badges`、`votes`、`vote_types`、`close_reason_types`），但 B 的 ETL / 性能任务不变；分工描述、报告和答辩口径会不一致。
- 如果为了凑 27 张而建空表，容易被认为是在凑表数，和老师反馈的“不要浮于表面”相违背。

### 建议

1. 以实际下载的 dump 清单为准，先确认是否只有 8 个核心 XML。
2. 若确认，按 22 张基线推进：
   - 8 个核心 XML → `posts`、`comments`、`post_history`、`post_links`、`tags`、`users`、`badges`、`votes`；
   - `Posts.Tags` 拆出 `post_tag`，`ContentLicense` 去重出 `content_license`；
   - `post_types`、`link_types`、`history_types`、`vote_types` 由核心文件的类型 ID + 官方 schema 名称种子化；`close_reason_types` 若找不到来源，明确是手工种子还是放弃；
   - 审核/公告 5 表默认不建，下载后发现文件存在再扩展。
3. 把“27”改为“可选扩展”：总体方案 2.1/7.1/7.4/8.1/11.4、README、架构图、分工方案 1/3/4/5/6/7/8/9 章、PPT 第 5 页、验收表、G1 的“27 表”都要同步。
4. B 的表组描述改为“基线 5 张；若审核/公告文件存在则 10 张”，避免看起来 B 突然少干活。
5. 注意：本文件写“通常只有 8 个”，最终以 `7z l` 或解压后的文件清单为准。

### 验证方法

下载一个站点的 7z 后，先列文件：

```bash
7z l <site>.7z
# 或解压后
ls <site>/*.xml
```

重点确认是否存在：`PostNotices.xml`、`PostNoticeTypes.xml`、`ReviewTasks.xml`、`ReviewTaskTypes.xml`、`ReviewTaskResults.xml`、`CloseReasonTypes.xml` 等。

## 2. 脚本编号：统一为 005–080

### 现状

- 总体方案 11.2：`001_schema.sql` → `002_constraints.sql` → `003_indexes.sql` → `004_views.sql` → `005_triggers.sql` → `006_procedures.sql` → `007_security.sql` → `008_verify.sql`。
- 分工方案 / README：`005_staging.sql` → `010_content_schema.sql` → `020_users_review_schema.sql` → `030_derived_governance_schema.sql` → `040_indexes.sql` → `050_views_query.sql` → `060_procedures.sql` → `070_triggers.sql` → `080_security.sql` + `run_all.sql`。

### 影响

- 两套编号不仅不同，`005` 还撞名（一套是 triggers，一套是 staging）。
- B 的 `run_all.sql`、A 的 010、C 的 030/080、README 命令、交接表会全部对不上。

### 建议

- 采用分工方案 / README 的 `005–080`，因为任务表、命令、交接都按它写。
- 总体方案 11.2、附录 B 示例、README 中的 `001` 引用统一改掉。
- 若最终选择 001–008，则反过来改分工方案 / README；不要在实现时两套混用。

## 3. 前端与安全：web_ro 权限需要二选一

### 现状

- 总体方案 7.7：`web_ro`“仅 v_* 视图 SELECT（含 v_users_public）；不可访问基表”。
- 分工方案 C5：`web_ro`“users 通过 v_users_public，其余基表；从 information_schema 取清单并按白名单排序”。

### 影响

- 若 `web_ro` 不能读基表，前端列不出 `posts`、`tags` 等；若读基表，又违反总体方案的安全口径。
- `information_schema` 只显示当前角色有权限的对象；如果 `web_ro` 对 `audit_log`、`analysis_job`、`import_batch` 无权限，前端也列不出它们。
- 验收时“前端能列所有表”和“`web_ro` 不能读基表”必有一项不成立。

### 建议

二选一，并把 7.7 与 C5 改成同一个说法：

**方案 A（推荐，工作量小）**

- 非敏感基表给 `web_ro` SELECT；
- `users` 走 `v_users_public`；
- `audit_log` 等敏感治理表走脱敏视图；
- 前端按白名单列“22 张业务表 + 治理表”，明确哪些表用视图替代；
- 需要同步修改总体方案 7.7 的“仅 v_* 视图”表述。

**方案 B（严格）**

- `web_ro` 只读视图；
- 为每张要展示的表建只读视图；
- 前端列视图；
- 安全更强，但视图数量多、工作量大。

无论选哪个，都要明确：

- “所有表”是 22 张业务表，还是包括 `audit_log`、`import_batch`、`analysis_job`；
- `users` 的页面只使用 `v_users_public`；
- 是否给 `audit_log` 建脱敏视图（如 `v_audit_public`）。

## 4. 对象总账：5 视图 + 4 过程 + 3 触发器 + 1 函数

### 现状

- 总体方案 7.6：`v_question_detail`、`v_tag_usage`、`v_user_activity`、`v_users_public`、`v_import_qc`（5 视图）；`sp_refresh_tag_stats`、`sp_refresh_tag_cooccurrence`、`sp_refresh_user_activity`、`sp_run_analysis`（4 过程）；`trg_accept_answer_check`、`trg_tag_stats_inc`、`trg_users_audit`（3 触发器）；`fn_orphan_report`（1 函数）。
- 分工方案 B6 只写 4 视图 / 4 过程 / 2 触发器；C4 再补 `v_users_public`、`trg_users_audit`；`fn_orphan_report` 没有落任务和验收。

### 建议

- 保留 `fn_orphan_report`（支撑孤儿质检）。
- B 的任务表写 B 负责的 4 视图 / 4 过程 / 2 触发器，C 的任务表写 `v_users_public` / `trg_users_audit`；但验收表和报告写“全组总账 5 视图 + 4 过程 + 3 触发器 + 1 函数”。
- 如果最终不实现 `fn_orphan_report`，从总体方案 7.6 删除，避免文档与实现不一致。

## 5. 孤儿策略与行数口径：B4 内部需要统一

### 现状

- 分工方案 B4：孤儿进 `stg_error`；同时要求“核心 8 文件行数与源 XML 一致”。
- 总体方案 7.3：对“被删用户”类孤儿“可保留行并记入隔离报告，再在删除外键 / 置 NULL / 弱引用中决策”。

### 影响

- 进了 `stg_error` 就不在核心表，核心行数与源文件不可能完全一致；两个验收指标自相矛盾。
- 若一刀切隔离，会丢失归档数据；若全部保留，又可能无法建立严格外键。

### 建议

先量化孤儿率，再按外键分别定策略，并在 G1 前写进 `docs/decisions.md`：

- 被删用户类（`owner_user_id` 等）：核心表保留行，FK 置 NULL 或保留原值 + 质量表记录；是否建哨兵用户按实际数据定。
- `accepted_answer_id` 指向已删答案、`comment.post_id` 指向已删帖：确定保留 + `NOT VALID` 外键，还是隔离。
- 验收口径写死一种：
  - “核心表 + 隔离表 = 源文件行数”；或
  - “核心表保留全部行，孤儿记质量表”。
- `stg_error` 只放格式错误 / 无法解析的行，还是也放孤儿，要在 `005_staging.sql` 设计前定。

## 6. 其他检查项

- **索引覆盖**：7.5 说“每个外键列有索引覆盖”，但 `last_editor_user_id`、`comments.user_id`、`post_links` 两个 FK、`tags.excerpt_post_id/wiki_post_id`、`votes.vote_type_id` 等不在索引表中。要么补齐，要么把原则改成“高频查询 / 删除检查需要的 FK 索引”，并解释哪些故意不建。
- **标签名孤儿**：`Posts.Tags` 里的标签名是否能都在 `Tags` 表找到？A2 目前只写了分隔符 / 空标签 / 大小写，建议加“标签名孤儿”。
- **许可字段**：`ContentLicense` 不只 `Posts`，`Comments`、`PostHistory` 也有；ER / DDL / 数据字典要覆盖三处。
- **敏感字段**：按实际 `Users` 属性核对，别忘了 `age`、`last_access_date` 等可能的个人活动字段。
- **源计数**：`Tags.Count`、`Posts.AnswerCount/CommentCount/FavoriteCount/Score` 与重算结果可能不一致；建议在 profiling 中量化，作为“受控冗余 / 数据质量”的亮点。
- **AI 台账引用**：AI 贡献记录模板在总体方案附录 B；分工方案里“见附录 B 模板”应改为“见《总体设计方案》附录 B”。（分工方案自己的附录 B 是命令速查。）

## 7. 分工建议（待小组确认）

仓库中目前只有 A/B/C 角色，尚未填真实姓名。建议先定 B，再定 A/C：

- **B**：ETL + 索引 / 性能 + 过程 / 触发器，是全组技术瓶颈。给 Python / PostgreSQL 环境最熟、愿意啃硬骨头的人。B 的表组从 10 张变 5 张，但任务不轻。
- **A**：需求 / ER / 字典 / 报告 1–4 章，给细心、能写、愿意在前两周投入的人。
- **C**：派生 / 分析 / 安全 / 前端 / 整合，给对前端或数据库安全有兴趣、组织能力强的人。
- 水平接近时：编程最强→B，文档最细→A，组织最强→C；避免 A 只写文档、B 只写代码、C 只做杂活。
- RQ 可按数据域拆分：RQ1 给 A、RQ2 给 B、RQ3 给 C，C 仍负责 `analysis_results` 汇总与复核，避免 T-2 全挤在 C。

## 8. 下一步

1. 下载一个站点的 7z 并列出文件，确认 8 个核心 XML 与缺失清单。
2. 小组拍板：22 张基线、005–080 编号、`web_ro` 方案、孤儿策略、保留 `fn_orphan_report`。
3. 改源生成脚本 + README，重新生成两份 docx 和架构图；不要直接改 docx（会被下次生成覆盖）。

## 9. 待确认决策清单

| 序号 | 决策项 | 建议默认 | 负责人 | 状态 |
|---|---|---|---|---|
| 1 | 表数基线 | 22 张；审核/公告文件存在则扩展 27 | A/B | 待定 |
| 2 | 脚本编号 | 005–080 | B | 待定 |
| 3 | web_ro 权限 | 方案 A（基表 + 脱敏视图） | C | 待定 |
| 4 | 对象总账 | 5 视图 + 4 过程 + 3 触发器 + 1 函数 | B/C | 待定 |
| 5 | 孤儿策略 | 先保留 + 质量表；按外键决定 NULL / NOT VALID / 隔离 | B/A | 待定 |
| 6 | RQ 分工 | RQ1→A、RQ2→B、RQ3→C | 全员 | 待定 |
| 7 | 三人姓名 / 角色 | 按强项与时间确定 | 全员 | 待定 |
| 8 | 站点 / DBMS | 中等站点；PostgreSQL 16 | B | 待定 |

## 10. AI 贡献说明

本文件由 AI 辅助整理，依据当前仓库中的总体方案、分工方案、README、图件和生成脚本进行交叉核对。按照第二大类题目“可以 AI 辅助但必须注明 AI 贡献”的要求，建议由 C 在 `ai-log/` 中补一条记录，并在最终报告的 AI 贡献声明中说明：本评审用于发现文档口径冲突和待确认事项，最终结论由小组人工确认；涉及的表数、文件清单、权限和孤儿策略需以实际 dump 与小组决定为准。

## 参考文件

- [总体设计方案](../../StackExchange逆向工程与本地数据库设计方案.docx)
- [三人具体任务分工方案](../../StackExchange项目_三人具体任务分工方案.docx)
- [README](../../README.md)
- [架构图](../../figures/fig_architecture.png)
- [ER 简图](../../figures/fig_er_core.png)
- [generate_plan_docx.py](../../generate_plan_docx.py)
- [make_task_plan_docx.py](../../make_task_plan_docx.py)
- [make_figures.py](../../make_figures.py)

外部参考：

- [公开 dump 文件结构示例](https://pkg.go.dev/github.com/SkobelevIgor/stackexchange-xml-to-csv@v0.0.0-20201214225645-ba6b3976afc3)
- [Stack Exchange 官方 schema 文档](https://meta.stackexchange.com/questions/2677)
