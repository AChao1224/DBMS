# 决策记录（docs/decisions.md）

- 维护人：A（本文件由 A 维护；C 在 `c-deliver` 分支先记录了 D-001～D-015，A 复核后在本分支合并维护）
- 记录规则：问题—选项—决定—理由—影响文件；状态取值：`已定（A 域）` / `已定（全员）` / `待 B/C` / `待全员`
- 版本：2026-12-31（A 分支初版）
- 说明：未标“已定（全员）”的条目仍需 B/C 确认；A 不代替 B/C 改其脚本。

## 1 已有决策（D-001～D-015）的 A 复核

| 编号 | 事项 | A 复核结论 / 状态 | 影响文件 |
|---|---|---|---|
| D-001 | 表数基线 | **已定（A 域）**：22 张基线 = 8 核心 XML 表 + `post_tag` + `content_license` + 5 个种子查找表 + C 的 7 派生表；审核/公告 5 表文件缺失时不建空表，文件存在时扩展到 27。依据 A2/C1 实测。README/Word 中旧“27”需全员确认后同步。 | README、Word、ER、字典、010/020/030 |
| D-002 | 脚本编号 | **已定（A 域）**：采用 005–080；A 新增 015 作为跨域外键集成文件，B 的 `run_all.sql` 需包含 015。 | `sql/`、README、报告 |
| D-003 | `web_ro` 权限案 A | **A 同意**：内容域非敏感基表给 `web_ro`，`users` 走 `v_users_public`，`audit_log` 走 `v_audit_public`；B 需确认 | `080`、`web/`、`security.md` |
| D-004 | 对象总账 | **A 无异议**：C 新增 `v_audit_public`，视图暂为 6（B 4 + `v_users_public` + `v_audit_public`）；最终总账待全员确认 | `080`、报告、验收表 |
| D-005 | 孤儿策略 | **已定（A 域）+ 待 B/C**：A2 实测内容域 12 组引用孤儿为 0；`Id=-1` 是 Users 哨兵，不视为孤儿、不删除；核心行保留，4 个 users 外键由 015 正常建立；不级联删除。换站点若出现孤儿，按评审 §5 再决策。 | 010、015、B 的 ETL/020 |
| D-006 | RQ 分工 | **待全员**：评审建议 RQ1→A、RQ2→B、RQ3→C；C 已实现三个 SQL。A 不擅自接手文件；当前 `analysis/RQ*.sql` 仍由 C 维护。 | `analysis/`、报告 |
| D-007 | DBMS 与环境 | **已定（验证口径）**：目标 PostgreSQL 16；A 在 PG 16.16 本地 Docker 上验证 010/015；C 的本地记录是 PG14；最终需在 B 的 PG16 环境从零复跑。 | 测试记录、README |
| D-008 | 敏感字段与审计 | **待 B/C（A 发现冲突）**：真实 `Users.xml` 没有 `EmailHash`、`ProfileImageUrl`；C 的 080 目前引用这两列。A 不擅自为 B 加列，B/C 必须决定“不建列并改 080”或“建可空列并说明源无值”。A 认可 `AccountId` 不进 `v_users_public`。 | `020`、`080`、`security.md` |
| D-009 | C 派生层局部索引 | **A 无异议**：C 的 030 自带 5 个局部索引；B 的 040 不重复。 | `030`、`040` |
| D-010 | 与 B 的接口 | **A 同意方向，待 B 实现**：4 个 `sp_*` 需 `SECURITY DEFINER`；`sp_run_analysis.requested_by=session_user`；A 的 015 依赖 B 的 020。 | `060`、`080`、`015` |
| D-011 | C1 真实 dump 剖析 | **A 已复核**：真实 dump 8 核心 XML、查找表/审核文件缺失、Tags 为 `<a><b>`；A2 独立复核一致（583 个 angle、5 个 PostTypeId、18 个 HistoryTypeId、2 个 LinkTypeId）。 | C1 profiling、A2 |
| D-012 | 前端“所有表”口径 | **A 认可前提**：在 B 的 4 个视图等对象存在时，`web_ro` 可见 20 基表 + 6 视图；A 的 10 张内容表在 20 张内。 | `web/`、`080` |
| D-013 | `tag_stats.avg_score` 生成列 | **A 已复核 C 的 030**：生成列由 `score_sum/post_count` 计算；B 的刷新过程/触发器不得写入；C 可重建。 | C 的 030、B 的 060/070 |
| D-014 | Tags 编码差异 | **已定（A 域）**：真实数据 583/583 为 `<tag1><tag2>`，旧 dump 可为 `tag1|tag2`；A 的字典/BR-03 已按双格式写；B 的 ETL 必须兼容；`post_tag` 拆分由此而来。 | 字典、requirements、B 的 ETL、C 的分析 |
| D-015 | 数据来源与版本 | **A 按当前社区镜像推进，最终待全员**：bioacoustics 2026-03-31、SHA256 已核对；不是 Archive.org 官方原包。A2 发现少量活动时间晚于“20260331”（Posts 6 行 LastActivity/1 行 LastEdit、Users 44 行 LastAccess，最晚 2026-04-20），版本描述应精确化或向课程确认。若课程要求官方原包，需重跑 A2/C1。 | data.md、profile、报告 |

## 2 本次 A 新增决策（D-016～D-021）

### D-016 内容表 → users 的 4 个外键单独放 015

- **问题**：任务书的 005→010→020→030 顺序下，010 的 `posts.owner_user_id` 等 4 列要引用 users，但 users 在 020 才创建；B 的 votes 又引用 A 的 posts，两个文件不能互相先建表。
- **选项**：(a) 把 users 临时建进 010；(b) 改 020 先于 010；(c) 010 只建内容域内键，跨域 users 外键放到 020 之后的 `015_content_user_fks.sql`。
- **决定**：选 (c)。010 空库可先执行；020 建 users/B 表；015 补 4 个 users 外键；`run_all.sql` 采用 `005→010→020→015→030`。
- **理由**：不复制/不重建 users，不越权改 B；不把跨域键硬塞进 010 造成空库失败；015 显式报错（users 不存在时），可重复执行。
- **影响**：新增 `sql/015_content_user_fks.sql`；B 的 `run_all.sql`/README 需纳入；A 的 010 注释与报告已同步。
- **状态**：已定（A 域）；**待 B 合入 run_all**。

### D-017 以实际 XML 为准，不建“文档有、数据没有”的列

- **问题**：官方 schema/旧方案提到 `Posts.FavoriteCount`、`Posts.DeletionDate`、`Tags.IsModeratorOnly`、`Tags.IsRequired`，但真实 dump 的 Posts/Tags 均无这些属性；C 的联调夹具还出现 `favorite_count` 且省略 `comments.user_display_name`。
- **选项**：(a) 照文档建空列；(b) 照真实 XML 建列并改掉夹具假设。
- **决定**：选 (b)。正式 010 不建 `favorite_count`/`deletion_date`/`is_moderator_only`/`is_required`；保留实际存在的 `comments.user_display_name`。
- **理由**：A2 逐字段核对；建空列会误导 ETL/前端，违反“不要凭文档臆造列”；C 的查询/视图未依赖 `favorite_count`，但 C 夹具需知悉。
- **影响**：A 的 010/字典/ER/剖析；C 的 `tests/fixtures/c_base_stub.sql` 仅作占位、不是正式口径。
- **状态**：已定（A 域）；**待 C 复核夹具/合并**。

### D-018 保留 Users.Id=-1 哨兵，不把 -1 当孤儿

- **问题**：A2 最初按“Users 中没有 = 孤儿”曾高估孤儿，复查发现 Users 本身含 `Id=-1`；内容表 18/22/8/149 个 -1 引用都指向该行。
- **选项**：(a) 把 -1 当无效、置 NULL/删除；(b) 保留源值 + 保留 Users 的 -1 行；(c) 加额外哨兵映射。
- **决定**：选 (b)。A 的 010/015 保留 -1；B 的 ETL 必须导入 `Users.Id=-1`；不得把 -1 一律替换/删除。
- **理由**：源 schema 与真实数据都包含 -1；替换会改变原值，删除会让 015 外键失败；保留可追溯。
- **影响**：A 的字典/剖析/015；B 的 Users 导入、020；C 的派生统计不要把 -1 当普通作者（若要区分，需 A/B/C 另立规则）。
- **状态**：已定（A 域）；**待 B 的 020/ETL 落实**。

### D-019 查找表种子覆盖实际值并保留官方已定义超集

- **问题**：查找 XML 全缺失；实际枚举只出现部分 Id，是否只种子实际值，还是包含官方已定义的其他 Id？
- **选项**：(a) 只种子实际值（post_types 5/link 2/history 18/license 1）；(b) 种子覆盖实际值 + 随包 schema 文档的现代定义超集。
- **决定**：选 (b)。`post_types` 15 行（Id 1、2、3、4、5、6、7、8、9、10、12、13、14、15、17）；`link_types` 2（1、3）；`history_types` 35 行（含实际 18 个）；`content_license` 3（2.5/3.0/4.0）。
- **理由**：查找表是语义字典，官方定义超集可校验其他站点/版本；实际值已全部覆盖。文档明确标为 older dumps/猜测的旧 Id 不入库。
- **影响**：A 的 010/字典；B 的 ETL 枚举校验；C 的 C1 参考。
- **状态**：已定（A 域）。

### D-020 不建 `UNIQUE(revision_guid)`

- **问题**：旧方案曾考虑对 `PostHistory.RevisionGUID` 建唯一约束。
- **选项**：(a) 建 UK；(b) 不建，按分组字段使用。
- **决定**：选 (b)。实测 4,688 行/3,291 个 GUID，803 个 GUID 多次出现（同一次操作的多个事件可共享 GUID）。
- **理由**：UK 会拒绝真实数据；源的 GUID 语义是分组而不是 1:1。
- **影响**：A 的 010/字典/规范化论证；B 的 070 触发器不得假设 GUID 唯一。
- **状态**：已定（A 域）。

### D-021 标签名区分大小写唯一，不做 lower() 归一化

- **问题**：BR-03 需要标签大小写处理；是否用 `lower(tag_name)` 统一？
- **选项**：(a) 小写唯一并合并；(b) 保留原大小写，`UNIQUE(tag_name)`，仅去首尾空白/空标签。
- **决定**：选 (b)。本数据 206 个名称无仅大小写不同的组，但规则保留为区分大小写；未来出现时另行记录，不擅自合并。
- **理由**：标签名是社区标识符，大小写可能承载语义；合并会改变源数据，且会与 Tags.xml 精确名称对不上。
- **影响**：A 的 010 tags UK、BR-03、字典；B 的 post_tag 拆分/校验；C 的 RQ1 标签名展示。
- **状态**：已定（A 域）。

## 3 仍需小组拍板的事项

1. D-001 的 22 张基线是否正式替换两份 Word/生成脚本中的“27 张”；`close_reason_types` 去留（若去，基线 21，仍 ≥20；但 C 的 22 口径/验收需同步）。
2. D-006 RQ1/RQ2 是否移交 A/B；A 不在未确认前搬动 C 的 `analysis/` 文件。
3. D-008 `users.email_hash`/`profile_image_url` 的实际列冲突；C 的 080 与 B 的 020 谁改。
4. D-015 是否必须换官方 Archive.org 原包；换则重跑 A2/C1，A 的字典/种子/ER 需同步。
5. D-004/D-012 对象总账：是否接受 `v_audit_public`（6 视图）。
6. B 的 `run_all.sql` 是否接受新增 015 与 `005→010→020→015→030` 顺序。
7. `Users.Id=-1` 在 C 的派生统计中如何处理（当前 user_activity 只按 users 左连接；A 不把它当孤儿，但 C/B 可决定是否单独标注/剔除）。

以上变更遵循“先改 A 的字典/ER，再改脚本，再更新测试/报告”的流程；G1/G3 后的结构变更只记录，不擅自改架构。
