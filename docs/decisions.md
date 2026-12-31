# 决策记录（docs/decisions.md）

- 维护人：A；B 在 B2 追加 D-016～D-018，C 在 `c-b6` 追加 D-019～D-021，C 在 `c-finish` 追加 D-029；A 已复核并把 A 域决策编为 D-022～D-028。A 的 `a-deliver` 已合入 `main`（合并提交 `c8071a0`），A 的 `a-sync` 文档同步已并入 C 的 `c-finish`；本表以 A 的复核状态为准，C 只更新已发生的事实与 C 域记录。
- 状态取值：`已定` / `A 已确认` / `C 已按此实现（待确认）` / `待定`
- 依据：`docs/review/plan-alignment-review.md`、`docs/derived_design.md`、`docs/security.md`
- 说明：标“待确认”的条目在小组确认前先按当前实现推进；确认后请把状态改为“已定”，并同步相关文档 / 生成脚本 / README。

| 编号 | 日期 | 事项 | 当前结论 / 实现 | 状态 | 影响范围 |
|---|---|---|---|---|---|
| D-001 | 2026-12-31 | 表数基线（评审 §1） | 先按 **22 张基线** 实现：8 张核心 XML 表 + `post_tag` + `content_license` + `post_types` / `link_types` / `history_types` / `vote_types` / `close_reason_types` + C 的 7 张派生/治理表；审核/公告 5 张表作为可选扩展，文件存在再加 | A 确认（A2/C1/B2 实测均支持）；C 已实现；**两份 Word 生成脚本与 README 已按“22 基线 + 5 可选 = 27”更新并重新生成**（C，`c-finish`） | C 的 `030` / `080`、前端、派生设计文档；`docs/data.md` |
| D-002 | 2026-12-31 | 脚本编号（评审 §2） | 统一采用分工方案 / README 的 `005–080`；C 当前使用 `030`、`050`、`060`、`070`、`080`（B6 由 C 接管）；**A 新增 015** 作为 010→020 之后的 users 外键集成脚本（D-022） | C 已按此实现；B 的 `run_all.sql` 已纳入 015，顺序为 `005→010→020→015→030→040→050→060→070→080`，真实数据建库验证通过 | `sql/`、README、报告 |
| D-003 | 2026-12-31 | `web_ro` 权限与前端口径（评审 §3 方案 A） | `web_ro` 只读非敏感基表；`users` 通过 `v_users_public`、`audit_log` 通过 `v_audit_public` 展示；前端动态列出“当前账号可 SELECT 的表/视图”，不硬编码表名 | A 同意方案 A（内容域 10 表可只读）；C 已实现；B 确认 | `080_security.sql`、`web/`、`docs/security.md`、`docs/frontend.md` |
| D-004 | 2026-12-31 | 对象总账（评审 §4） | 全组总账：**6 视图 + 4 过程 + 3 触发器 + 1 函数**。视图 6 = 4 个查询视图（C 的 050）+ 2 个脱敏视图（C 的 080：`v_users_public`、`v_audit_public`）；过程 4 = 3 个刷新过程 + `sp_run_analysis`（C 的 060）；触发器 3 = `trg_accept_answer_check`、`trg_tag_stats_inc`（C 的 070）+ `trg_users_audit`（080）；函数 1 = `fn_orphan_report`（060）。3 个触发器支撑函数不计入总账 | A 确认总账口径（6+4+3+1）；C 已实现全部对象；B 已在 PG16 合成夹具复跑通过（`b-b6-pg16-integration.md`）；C 已在真实数据独立库复跑通过（`c-real-b6.log`） | 报告对象清单、`050/060/070/080`、验收表 |
| D-005 | 2026-12-31 | 孤儿策略（评审 §5） | C 不改变核心表行；派生表只基于“已入库核心行”聚合；不采用 `Posts.AnswerCount` 等源计数字段做派生统计；孤儿最终策略由 A/B 决定 | C 已按此实现；D-018 已由 B 实施保留 + NOT VALID FK；是否进一步清理/VALIDATE 待 A/B 最终决定 | C 的派生过程约定、分析 SQL |
| D-006 | 2026-12-31 | RQ 分工（评审 §7） | 原 C3 仍由 C 实现 RQ1–RQ3 三个分析文件；评审建议 RQ1→A、RQ2→B、RQ3→C，若采纳可直接移交文件，C 保留派生层与 `analysis_result` | 待确认 | `analysis/` |
| D-007 | 2026-12-31 | DBMS 与本地验证环境 | 目标 PostgreSQL 16；C 已在 WSL Ubuntu 22.04 + PostgreSQL 14.25 独立库 `sedb_c_real` 上用 A/B/C 正式脚本 + 真实 bioacoustics 数据完成 C 脚本/安全/前端/分析 SQL 复跑；B 已在 Windows PG16.10 测试库完成真实数据建库/导入/security/RQ/web 与 B6 合成夹具复跑 | C 已记录（`docs/test-results/c-real-data-validation.md`）；**G4 最终在主库 `sedb`（PG16）的导入验收由 B/小组决定** | 测试记录、集成分工 |
| D-008 | 2026-12-31 | 敏感字段与审计触发器 | 按 B2 真实 Users 字段（D-016）：审计列为 `about_me`、`location`、`website_url`、`last_access_date`（**删除不存在的 `email_hash`、`profile_image_url`**）；`users.account_id` 不进入 `v_users_public`；触发器 `trg_users_audit` 只记录 `changed_columns` 与 `session_user`，不记录值 | C 已按 B2 字段修正 080（c-b6）；A 确认；main 合并时需带此修正。若换官方包出现 EmailHash/ProfileImageUrl 需重新纳入 | `080`、`docs/security.md`、`tests/security_tests.sql` |
| D-009 | 2026-12-31 | C 派生层局部索引 | `030` 内包含：`tag_cooccurrence(tag_b_id, tag_a_id)`、`import_batch(started_at DESC)`、`import_batch(batch_name, started_at DESC)`、`analysis_job(rq_code, created_at DESC)`、`audit_log(occurred_at DESC)`；B 的 `040_indexes.sql` 不需要重复创建同名索引 | C 已实现；请 B 知悉 | `030`、B 的 `040` |
| D-010 | 2026-12-31 | 与 B 的接口约定 | ① `import_batch` 字段按 `030` 定义由 B 的 ETL 写入；② 4 个过程/函数由 C 在 060 以 `SECURITY DEFINER` 实现（PUBLIC 默认 EXECUTE 已收回，080 只授 EXECUTE），`sp_run_analysis.requested_by = session_user`；③ 4 个查询视图由 C 在 050 实现且不暴露 users 敏感列；④ `fn_orphan_report` 由 C 实现；⑤ B 的 050/060/070 不再需要提供（B6 已转 C），B 保留 020/005/ETL/040 | **已按 B6 转 C 更新**；B 已实现 020/005/ETL/040，接口与 `stg_*` 前缀在真实数据验证中确认 | `010/020/050/060/070/080`、`docs/planning/b-c-split.md` |
| D-011 | 2026-12-31 | C1 真实 dump 剖析 | 通过 `hf-mirror.com` 下载并剖析真实站点 `bioacoustics.stackexchange.com`（`flymin/stackexchange_20260331` 社区镜像，数据截至 2026-03-31；压缩包 SHA-256 `8cfd761b…57000`）；实测 8 核心 XML + 2 辅助文件，无查找表/审核 XML；真实报告见 `docs/profiling/generated/bioacoustics.stackexchange.com.md` | **C1 已完成（bioacoustics，该版本）**；若换站点/官方包需重跑 | `docs/profiling/`、`docs/data.md` |
| D-012 | 2026-12-31 | 前端“所有表”口径 | 在全部基线对象存在时，`web_ro` 可见 **26 个对象**：20 张基表（不含 `users`、`audit_log`）+ 6 个视图（C 的 4 个查询视图 + `v_users_public`、`v_audit_public`）；`users` 与 `audit_log` 的基表不出现在页面中，由脱敏视图替代；`web_ro` 应仅用于前端只读连接 | C 已实现并在真实数据验证（B6 后 26 个对象不变；web 18 项 PASS） | `web/`、`docs/frontend.md` |
| D-013 | 2026-12-31 | `tag_stats.avg_score` 生成列 | `tag_stats.avg_score` 为 `GENERATED ALWAYS AS ... STORED` 列（由 `score_sum / post_count` 生成）；B 的过程/触发器不得向该列写入，只维护 `question_count` / `answer_count` / `post_count` / `score_sum` / `last_post_date` | C 已实现 | B 的刷新过程与触发器 |
| D-014 | 2026-12-31 | **Tags 编码差异（真实数据新发现）** | 2026-03-31 社区镜像实测：`Posts.Tags` 为 `<tag1><tag2>`（583/583 个带 Tags 的帖子），旧文档/旧 dump 为 `tag1|tag2`。**A 的数据字典/ER 与 B 的 `post_tag` 拆分/导入器必须同时兼容两种格式**；C1 工具已修正并支持两种格式 | A 已同步字典/BR-03/requirements；B 的 ETL 已实现双格式并在真实数据导入中生成 1,596 行 `post_tag` | `docs/data.md`、`docs/profiling/*`、B 的 ETL / 拆分逻辑 |
| D-015 | 2026-12-31 | 数据来源与版本 | 因本机无法访问 archive.org / huggingface.co，改用 `hf-mirror.com` 上的 `flymin/stackexchange_20260331` 社区镜像（非官方 Archive.org 原包；README 称其为官方 archive.org release 的非官方替代，数据截至 2026-03-31）；站点 `bioacoustics.stackexchange.com` 作为开发/验证用样本；原始数据不入 Git，见 `docs/data.md`。A2/B2 都发现少量 LastActivity/LastEdit/LastAccess 晚于 2026-03-31（最晚 2026-04-20），版本描述需精确化。 | C1/B2 已使用；最终站点/版本与是否必须官方包待小组确认 | 报告范围与数据来源章节、B 的导入范围 |

| D-016 | 2026-12-31 | Users 实际字段与审计触发器（B2） | 真实 `Users.xml` 字段：Id、Reputation、CreationDate、DisplayName、LastAccessDate、Views、UpVotes、DownVotes、AccountId、AboutMe、Location、WebsiteUrl；无 EmailHash/ProfileImageUrl/Age。`users.account_id` 3,874 个值、无重复、无空值、可建 UK；`Id=-1`/`AccountId=-1` 为 Community。C 的 `trg_users_audit` 的 `UPDATE OF` 与触发器体引用 email_hash/profile_image_url，必须删除或改为实际列；`v_users_public` 当前只选公开列 | **C 已按此修正（c-b6）**：080 删除两列引用，`v_users_public` 保持 7 个公开列；A 确认。夹具/安全测试同步更新 | `sql/020`、`080`、`docs/security.md`、`docs/decisions.md`、`docs/profiling/user_interaction.md` |
| D-017 | 2026-12-31 | Votes.UserId 稀疏（B2） | `Votes.xml` 11,069 行中仅 8 行有 `UserId`（6 个 BountyStart、2 个 Favorite），其余 11,061 行为 NULL；`BountyAmount` 9 行（50×8、25×1）。`votes.user_id` 可建可空 FK；C 的 `user_activity_summary.vote_given_count` 与 RQ3 用户投票行为会非常弱，需调整 RQ3 口径或改用含 UserId 的官方 dump | A 确认：RQ3 以 badges/posts/comments 为主，vote_given_count 只作最小口径；README/报告需注明数据限制 | `050/060/080`、`analysis/RQ3`、`docs/analysis_results.md` |
| D-018 | 2026-12-31 | Votes.PostId 孤儿与候选唯一键（B2） | `Votes.PostId` 有 242 行（2.2%）不在 `Posts.xml`（DownMod 117、Deletion 63、ApprovedByCommunity 24、UpMod 21、Spam 11、Offensive 4、Undeletion 1、Accepted 1）；需在隔离/置 NULL/保留+NOT VALID/弱引用中定策略。`badges(user_id,name,date)` 19 组/49 行重复，不建 UK；`votes(post_id,user_id,vote_type_id)` 8 行非空无重复但不可作业务 UK；`badges.user_id`/`votes.user_id` 孤儿 0 | B 已按评审默认实施：保留全部 11,069 票，导入后建 `NOT VALID` FK（`025` / ETL 重载前 DROP、导入后重建）；242 个历史孤儿保留并由 `fn_orphan_report` 报告；C 在真实数据复跑验证；是否清理/VALIDATE 待 A/B 最终确认 | `sql/020`、`sql/040`、ETL、`tests/verify_*`、`docs/profiling/user_interaction.md` |
| D-019 | 2026-12-31 | **B6 转由 C 接管** | 按 B 的《B_C剩余任务分配方案_给C.md》：C 接管 B6（050 视图、060 过程、070 触发器及测试、报告第 6 章、PPT 第 8 页）；B 保留 B3/B4/B5/B7/B8；详见 `docs/planning/b-c-split.md` | A 确认 C 的接管范围（B6 文件与测试）；C 已实现；B 已在 PG16 合成夹具复跑并在真实数据验证中确认接口；C 完成真实数据复跑 | `sql/050-070`、`tests/b6_objects_tests.sql`、`docs/report/*`、`docs/planning/b-c-split.md` |
| D-020 | 2026-12-31 | B6 实现口径 | 050 提供 4 个查询视图；060 提供 3 个刷新过程 + `sp_run_analysis`（过程）+ `fn_orphan_report`；070 提供 `trg_accept_answer_check`（BEFORE 同题同答校验）与 `trg_tag_stats_inc`（按标签重算，支持 `sedb.skip_tag_stats_trigger`）；全部 SECURITY DEFINER，PUBLIC 默认 EXECUTE 收回；`sp_run_analysis` 的 RQ1/RQ2/RQ3 各写一种代表性结果集，失败任务保留 `failed`；`trg_accept_answer_check` 要求 B4 的 ETL 采用“先回答后采纳 / 先空后更新 / 导入阶段禁用后校验”的顺序 | A 已复核视图/过程与 A 列名的接口；050 的 `posts.favorite_count` 已由 B/C 移除（D-028）；B6 在 Windows PG16 合成夹具上重跑通过；**C 已在真实数据（PG14.25 独立库）复跑通过，B4 真实库的 security/RQ/web 在 PG16 通过** | `050/060/070/080`、`tests/b6_objects_tests.sql`、`docs/derived_design.md`、`docs/report/*` |
| D-021 | 2026-12-31 | B6 正式联调阻塞 | A 的 `010` / ER / 数据字典与 B 的 `020` 仍未进入仓库；C 的 `050/060/070` 按“A 预期列名 + B2 真实 users 字段”在夹具上验证；A 的 `010` / B 的 `020` 落地后必须核对列名并重跑安全 / B6 / RQ / 前端测试 | **已解除**：A 的 010/015/ER/字典已合入 `main`（`c8071a0`）；C 的 050 favorite_count 已移除；B 的 `020`/`005`/ETL/`040` 已落地；真实 bioacoustics 在 B 的 PG16 测试库与 C 的 PG14.25 独立库均完成建库/导入，C 的 security/B6/RQ/web 真实数据复跑通过；仅 G4 主库最终导入待确认 | `050/060/070`、`tests/`、`docs/planning/b-c-split.md` |

## 2 A 的新增决策（D-022～D-028）

### D-022 内容表 → users 的 4 个外键单独放 015

- **问题**：任务书的 005→010→020→030 顺序下，010 的 `posts.owner_user_id` 等 4 列要引用 users，但 users 在 020 才创建；B 的 votes 又引用 A 的 posts，两个文件不能互相先建表。
- **选项**：(a) 把 users 临时建进 010；(b) 改 020 先于 010；(c) 010 只建内容域内键，跨域 users 外键放到 020 之后的 `015_content_user_fks.sql`。
- **决定**：选 (c)。010 空库可先执行；020 建 users/B 表；015 补 4 个 users 外键；`run_all.sql` 采用 `005→010→020→015→030`。
- **理由**：不复制/不重建 users，不越权改 B；不把跨域键硬塞进 010 造成空库失败；015 显式报错（users 不存在时），可重复执行。
- **影响**：新增 `sql/015_content_user_fks.sql`；B 的 `run_all.sql`/README 需纳入；A 的 010 注释与报告已同步。
- **状态**：已定（A 域）；B 已将 015 纳入 `run_all.sql` 并采用 `005→010→020→015→030→040→050→060→070→080`；真实数据建库与约束验证通过。

### D-023 以实际 XML 为准，不建“文档有、数据没有”的列

- **问题**：官方 schema/旧方案提到 `Posts.FavoriteCount`、`Posts.DeletionDate`、`Tags.IsModeratorOnly`、`Tags.IsRequired`，但真实 dump 的 Posts/Tags 均无这些属性；C 的联调夹具还出现 `favorite_count` 且省略 `comments.user_display_name`。
- **选项**：(a) 照文档建空列；(b) 照真实 XML 建列并改掉夹具假设。
- **决定**：选 (b)。正式 010 不建 `favorite_count`/`deletion_date`/`is_moderator_only`/`is_required`；保留实际存在的 `comments.user_display_name`。
- **理由**：A2 逐字段核对；建空列会误导 ETL/前端，违反“不要凭文档臆造列”；C 的 B6 初版曾在 `v_question_detail` 选择 `q.favorite_count`；A 的 010 不建该列，B/C 已删除该引用（D-028）并同步夹具。
- **影响**：A 的 010/字典/ER/剖析；C 的 `tests/fixtures/c_base_stub.sql` 仅作占位、不是正式口径。
- **状态**：已定（A 域）；C/B 已移除 `favorite_count` 并同步夹具；B6 在 PG16 合成夹具与 C 的真实数据（PG14.25）上均通过。

### D-024 保留 Users.Id=-1 哨兵，不把 -1 当孤儿

- **问题**：A2 最初按“Users 中没有 = 孤儿”曾高估孤儿，复查发现 Users 本身含 `Id=-1`；内容表 18/22/8/149 个 -1 引用都指向该行。
- **选项**：(a) 把 -1 当无效、置 NULL/删除；(b) 保留源值 + 保留 Users 的 -1 行；(c) 加额外哨兵映射。
- **决定**：选 (b)。A 的 010/015 保留 -1；B 的 ETL 必须导入 `Users.Id=-1`；不得把 -1 一律替换/删除。
- **理由**：源 schema 与真实数据都包含 -1；替换会改变原值，删除会让 015 外键失败；保留可追溯。
- **影响**：A 的字典/剖析/015；B 的 Users 导入、020；C 的派生统计不要把 -1 当普通作者（若要区分，需 A/B/C 另立规则）。
- **状态**：已定（A 域）；B 的 020/ETL 已落实，真实导入保留 Users.Id=-1 与内容表的 -1 引用并通过约束检查。

### D-025 查找表种子覆盖实际值并保留官方已定义超集

- **问题**：查找 XML 全缺失；实际枚举只出现部分 Id，是否只种子实际值，还是包含官方已定义的其他 Id？
- **选项**：(a) 只种子实际值（post_types 5/link 2/history 18/license 1）；(b) 种子覆盖实际值 + 随包 schema 文档的现代定义超集。
- **决定**：选 (b)。`post_types` 15 行（Id 1、2、3、4、5、6、7、8、9、10、12、13、14、15、17）；`link_types` 2（1、3）；`history_types` 35 行（含实际 18 个）；`content_license` 3（2.5/3.0/4.0）。
- **理由**：查找表是语义字典，官方定义超集可校验其他站点/版本；实际值已全部覆盖。文档明确标为 older dumps/猜测的旧 Id 不入库。
- **影响**：A 的 010/字典；B 的 ETL 枚举校验；C 的 C1 参考。
- **状态**：已定（A 域）。

### D-026 不建 `UNIQUE(revision_guid)`

- **问题**：旧方案曾考虑对 `PostHistory.RevisionGUID` 建唯一约束。
- **选项**：(a) 建 UK；(b) 不建，按分组字段使用。
- **决定**：选 (b)。实测 4,688 行/3,291 个 GUID，803 个 GUID 多次出现（同一次操作的多个事件可共享 GUID）。
- **理由**：UK 会拒绝真实数据；源的 GUID 语义是分组而不是 1:1。
- **影响**：A 的 010/字典/规范化论证；B 的 070 触发器不得假设 GUID 唯一。
- **状态**：已定（A 域）。

### D-027 标签名区分大小写唯一，不做 lower() 归一化

- **问题**：BR-03 需要标签大小写处理；是否用 `lower(tag_name)` 统一？
- **选项**：(a) 小写唯一并合并；(b) 保留原大小写，`UNIQUE(tag_name)`，仅去首尾空白/空标签。
- **决定**：选 (b)。本数据 206 个名称无仅大小写不同的组，但规则保留为区分大小写；未来出现时另行记录，不擅自合并。
- **理由**：标签名是社区标识符，大小写可能承载语义；合并会改变源数据，且会与 Tags.xml 精确名称对不上。
- **影响**：A 的 010 tags UK、BR-03、字典；B 的 post_tag 拆分/校验；C 的 RQ1 标签名展示。
- **状态**：已定（A 域）。

### D-028 C 的 B6 `v_question_detail` 不得依赖 `posts.favorite_count`

- **问题**：C 在 `c-b6` 的 `sql/050_views_query.sql` 中，`v_question_detail` 选择了 `q.favorite_count`；但真实 `Posts.xml` 没有 `FavoriteCount` 属性（A2），A 的 `010` 按“文档有、实际没有的字段不建列”没有该列。
- **选项**：(a) A 在 010 加一个永远为 NULL 的 `favorite_count` 占位列；(b) C 从 050 的视图中删除该列，视图保持真实可用列；(c) 换用含该属性的官方 dump 后再纳入。
- **决定**：选 (b)。A 的 010 保持不建 `favorite_count`；C 的 050 需移除 `q.favorite_count`。如果最终换成含 `FavoriteCount` 的官方 dump，再按变更流程重新纳入（D-023）。
- **理由**：任务书/分工方案要求“文档说有、实际没有的字段不得写入模式”；为满足视图加占位列会误导前端/报告、违反数据保真。C 的其它 B6 视图/过程不使用该列。
- **影响**：C 的 `sql/050_views_query.sql`、`docs/report/06`、`tests/b6_objects_tests.sql`；A 的 010/字典/ER 不需要改。
- **状态**：A 已决定（A 域口径）；C/B 已移除 `q.favorite_count`；B6 在 Windows PG16 合成夹具与 C 的真实数据（PG14.25）上均通过。若全员决定改用官方包且确有该字段，再重开此决策。

## 3 仍需小组拍板的事项（截至 `c-finish`）

1. ~~B 的 `020`/`005`/ETL/`040` 尚未交付~~：均已合入并在真实数据上验证；`votes.post_id` 的 242 个历史孤儿按 D-018 保留 + `fk_votes_post` NOT VALID，**是否清理/隔离后再 VALIDATE 由 A/B 决定**（C 不改变核心行）。
2. **D-006 RQ 分工仍待定**：C 已实现并跑通 RQ1–RQ3；是否把 RQ1/RQ2 移交 A/B 由小组确认。
3. **D-015 数据版本仍待确认**：当前为社区镜像 bioacoustics（2026-03-31）；是否换官方 Archive.org 原包/中等站点未定。换包需重跑 A2/B2/C1、A 的字典/种子/ER 与 C 的 080 审计列；RQ3 的 `Votes.UserId` 稀疏与 242 孤儿也取决于版本。
4. **G4 主库 `sedb` 最终导入验收**：主库保持为空；B 的 PG16.10 测试库（`sedb_b4_test`）与 C 的 PG14.25 独立库（`sedb_c_real`）均完成真实导入。是否把真实数据导入空主库、由谁执行、是否再在 PG16 真实库上跑一次 B6 测试，需小组/教师确认。
5. **D-012 前端“26 个对象”口径**已在真实数据验证（`web_ro` 可见 26 个对象，`users`/`audit_log` 基表不可见）；**对象总账 6+4+3+1** 已在两份 Word 与报告/PPT 统一。
6. `Users.Id=-1` 在 C 的派生统计中按 users 左连接保留（不单独剔除）；A 不把它当孤儿；如小组需要单独标注，可另加分项，不改基线。
7. **性能实验站点**：维持 bioacoustics 小站点“样本案例分析”口径；是否补中等站点仍待小组决定（D-015）。

## 4 C 在 `c-finish` 记录的新决策

### D-029 RQ2 的 `is_accepted` 必须显式处理“未采纳问题”，不产生 NULL 分组

- **问题**：在真实数据上 `(a.id = q.accepted_answer_id)` 对“问题没有采纳答案”的回答求值为 NULL；`GROUP BY is_accepted` 因此出现 `true/false/NULL` 三组（合成夹具未覆盖），结果显示 684 个回答被归入 NULL 组，与答案总数不一致。
- **选项**：(a) 保留 NULL 组并在报告解释；(b) 将 NULL 并到 false；(c) 用 `IS NOT NULL AND` 把布尔表达式变成严格二值。
- **决定**：选 (c)。`analysis/RQ2_answer_quality.sql` 改为 `(q.accepted_answer_id IS NOT NULL AND a.id = q.accepted_answer_id) AS is_accepted`；真实数据重跑为 `false=1,001`、`true=227`（合计 1,228 = 回答总数），无 NULL 组。
- **理由**：分析语义应为“是否被采纳”的二元事实；NULL 组既难解释又会与回答总数对不上。
- **影响**：`analysis/RQ2_answer_quality.sql`、`docs/analysis_results.md`、`docs/test-results/c-real-rq.log`、`docs/test-results/c-real-data-validation.md`；`sp_run_analysis` 的 RQ2 结果集不受影响（它按问题回答数分桶，不使用该表达式）。
- **状态**：**已修复并重跑**（C，`c-finish`）；属于真实数据暴露的逻辑缺陷，不是数据错误。

以上变更遵循“先改 A 的字典/ER，再改脚本，再更新测试/报告”的流程；G1/G3 后的结构变更只记录，不擅自改架构。
