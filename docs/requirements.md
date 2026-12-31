# 需求分析（A3）

- owner：A；任务：A3；版本：v1.0（2026-12-31）
- 依据：课程任务书（第二大类第 2 题）、`docs/review/plan-alignment-review.md`、真实 dump 剖析 `docs/profiling/content.md`、`docs/data.md`
- 评审状态：**A 已完成自检；C 已补接口核对结论（通过）；B 的逐条书面评审待补**（见 `docs/reviews.md` §4）。评审后如有变更，按 `docs/decisions.md` 的流程同步。
- 范围口径：以实际 dump 为准，采用 **22 张基线**（内容域 10 + 用户互动域 5 + 派生/治理域 7）；审核/公告 5 张表是可选扩展，文件存在时扩展到 27 张。表中 8 个核心 XML 全部存在，但 3 个类型查找 XML 与 5 个审核/公告 XML 不存在，详见 `docs/profiling/content.md`。

## 1 目标与范围

### 1.1 建设目标

把 Stack Exchange 公开 Data Dump 的 XML 还原为可重复构建的本地关系数据库，支撑“标签主题演化、回答质量与采纳、用户成长与参与”三个研究问题（RQ1–RQ3）。数据库需具备：

1. 可追溯的源到目标字段映射；
2. 主键、外键、唯一、检查与可延迟自引用约束；
3. 多值标签拆分、历史快照、被删用户与哨兵用户等复杂语义的明确处理；
4. 可复现的导入、校验、刷新与只读展示；
5. 最小权限、脱敏视图与审计，满足课程对安全与隐私的要求。

### 1.2 范围内

- 一个 Stack Exchange 站点的公开 dump（当前：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像，详见 `docs/data.md`）；
- 22 张基线表的模式、约束、文档与报告；审核/公告 5 表作为可选扩展；
- 导入、校验、索引、视图、过程、触发器、安全、只读前端由 B/C 在各自文件中实现，A 提供字段口径、ER 与复核；
- 原始数据、连接串和密码不入 Git。

### 1.3 范围外

- 爬虫采集；自然语言处理/机器学习模型本身；高并发在线服务；复杂可视化前端；
- 用空表凑表数。审核/公告 XML 不存在时，不建空表，改为 22 张基线并在 ER 中标注可选扩展。

### 1.4 数据质量前提（A2 实测）

| 事实 | 数值 | 对需求/模式的影响 |
|---|---:|---|
| Posts / Comments / PostHistory / PostLinks / Tags | 1,859 / 1,700 / 4,688 / 112 / 206 行 | 内容域五表；主键均无重复 |
| Posts 类型 | 1(583), 2(1,228), 4(18), 5(18), 6(12) | 不能假设只有问题/回答；保留 PostTypeId 与 post_types 查找 |
| Tags 编码 | 583/583 为 `<tag1><tag2>` | 必须兼容 `<a><b>` 与旧式 `a|b`（D-014） |
| Tags.xml 名称核对 | 206/206 一致；标签名孤儿 0；Count 不一致 0 | `post_tag` 从 Posts.Tags 拆分；保留 `tags.tag_name` 唯一 |
| 负用户 Id | Users 存在 `Id=-1` | -1 是哨兵用户，不是孤儿；不要删除或一律置 NULL |
| 内容域 12 组隐含引用 | 孤儿均为 0（含 -1 哨兵） | 可建正常外键；4 个 users 外键由 A 的 015 在 B 的 020 之后补齐，已合入 main |
| AcceptedAnswerId | 227 个问题；目标均为回答且同父 | 普通外键不足，需 BR-02 的跨行校验 |
| PostHistory.RevisionGUID | 4,688 行 / 3,291 个 GUID；803 个 GUID 多次出现 | 不能建 `UNIQUE(revision_guid)` |
| ContentLicense | Posts/Comments 全有；PostHistory 缺 192 行 | `content_license` 覆盖三表，PostHistory 缺失按 NULL |
| 查找表 XML | PostTypes/LinkTypes/HistoryTypes 不存在 | 三张查找表由实际枚举 + 官方 schema 名称种子化 |
| 审核/公告 XML | 5 个文件均不存在 | 22 张基线，不建空的可选表 |

## 2 使用者与典型场景

### 2.1 研究分析者（只读）

按标签、时间、用户检索与统计：需要 `tags`、`post_tag`、`posts`、`comments`、`post_history`、`post_links` 及派生表；用户相关字段只读脱敏视图 `v_users_public`。典型场景：RQ1 统计热门标签与共现；RQ2 比较被采纳/未采纳回答的得分与投票；RQ3 按注册年份比较贡献。

### 2.2 ETL 管理员

执行“校验文件 → 创建批次 → 解析 → 暂存 → 按依赖装载 → 校验 → 刷新”的导入流程。需要内容域的字段映射、枚举查找、标签拆分规则、日期/布尔/空值转换规则；失败后能重跑且不翻倍。A 交付的映射见 `docs/data_dictionary_content.md`，B 的导入器按此实现。

### 2.3 数据库管理员

维护模式、索引、权限、备份与恢复；需要知道每个约束为何存在、哪些字段可空、哪些是历史快照或受控冗余；变更遵循 `docs/decisions.md` 流程。

### 2.4 展示用户

通过只读前端浏览各业务表，分页、按主键排序，无写入口；`users` 走脱敏视图。A 的内容表只读展示，`post_tag` 等由导入产生。

## 3 功能需求（FR）

| 编号 | 需求 | 验收/落点 |
|---|---|---|
| FR-01 | 批次导入：从站点 XML 导入 8 个核心文件；记录批次、行数、耗时、校验值；失败可重跑且不翻倍 | B 的 ETL、`import_batch`、`docs/etl.md`；A 的映射与 A2 结论 |
| FR-02 | 逆向映射可追溯：每个目标列有“源属性→列→类型→可空→转换→约束/备注” | `docs/data_dictionary_content.md`；A4；随机抽 3 字段回查 XML |
| FR-03 | 完整性与一致性：PK/FK/UK/CHECK；跨行规则用触发器/过程校验；异常有记录 | A 的 `sql/010_content_schema.sql`、A 的 `sql/015_content_user_fks.sql`；B 的 020/025；C 的 050/060/070；BR-01/02 |
| FR-04 | 标签规范化与热点查询：Posts.Tags 拆成 `post_tag`；支持 `<a><b>` 与 `a|b`；可在标签上回查帖子与共现 | `post_tag`、`tags`、`post_types`；RQ1 验收查询 |
| FR-05 | 研究问题支撑：RQ1–RQ3 能在小站点返回结果；查询使用明确表/列与索引 | 第 6 节；B 的 040/060；C 的 `analysis/RQ*.sql` |
| FR-06 | 分析结果留存：分析任务与结果可保存参数、行号与 JSON 结果 | C 的 `analysis_job` / `analysis_result`；B 的 `sp_run_analysis` |
| FR-07 | 只读展示：分页列出业务表；`users` 不暴露敏感列；无写接口 | C 的 `web/`、`docs/security.md`、`docs/frontend.md` |
| FR-08 | 审计与运维：导入血缘和敏感字段变更可追溯；提供校验/重建入口 | C 的 `audit_log`、`import_batch`；B 的 `tests/verify_*`；C 的 `tests/security_tests.sql` |

## 4 非功能需求（NFR）

| 编号 | 类别 | 要求 | 验收 |
|---|---|---|---|
| NFR-01 | 性能 | 开发样例上导入在分钟级；典型研究查询尽量秒级；以 EXPLAIN (ANALYZE, BUFFERS) 对比 | B 的 `docs/performance.md`；至少 3 组前后对比 |
| NFR-02 | 可复现 | 固定 dump 版本/URL/SHA256；按编号脚本从空库重建；脚本 UTF-8；文件头写 owner/task | `README.md`、`docs/data.md`、`sql/run_all.sql`、`docs/rebuild_log.md` |
| NFR-03 | 可靠性 | 批次可失败-重试；幂等重跑；约束不可被绕过；失败有批次记录 | `import_batch`、`stg_error`、B 的 ETL |
| NFR-04 | 安全 | 最小权限、敏感字段脱敏、审计；防 SQL 注入、XXE、存储型 XSS | C 的 `080`、`tests/security_tests.sql`、`docs/security.md` |
| NFR-05 | 可维护性 | 小写下划线命名；数据字典/ER/DDL/报告同源；G1/G3 后变更受控 | 本文件、`docs/design_notes.md`、`docs/decisions.md` |
| NFR-06 | 容量 | 长文本用 text；按实际行数/长度估算；预留原始解压 2–3 倍空间 | 报告 1–4 章的容量估算；B 的 ETL/运行记录 |
| NFR-07 | 数据保真 | 缺失属性→NULL；空串保留其“存在但为空”的语义（不擅自改 NULL）；时间按 UTC 存 `timestamptz`；不凭文档臆造列 | A2 章节；A4 映射；A6 DDL 与源属性对照 |
| NFR-08 | 可审计 | 每个变更记问题—选项—决定—理由—影响文件；复核意见有结论 | `docs/decisions.md`、`docs/reviews.md` |

## 5 研究问题（RQ1–RQ3）

### 5.1 RQ1 技术主题演化与标签共现

- **问题**：站点中哪些标签最热？哪些标签经常共同出现？热门标签的问题量随年份如何变化？
- **输入**：`posts`（`id, post_type_id, score, creation_date`）、`tags`（`id, tag_name`）、`post_tag`（`post_id, tag_id`）；派生 `tag_stats`、`tag_cooccurrence`。
- **输出**：标签热度 Top-N（`post_count, question_count, avg_score, last_post_date`）；共现对 Top-N（`tag_a, tag_b, cooccurrence_count`，阈值≥2）；Top 10 标签的年度问题数。
- **口径**：标签共现按“同一帖子的不同标签对、无序、`tag_a_id < tag_b_id`”；年度按 UTC 的 `date_trunc('year')`；只统计 `post_type_id=1` 的年度问题。
- **验收查询**：`analysis/RQ1_tag_cooccurrence.sql`（C 已实现，当前在 `c-deliver` 分支）；执行前需 B 的刷新过程。索引需求见 `docs/design_notes.md` 第 5 节：`post_tag(tag_id, post_id)`、`posts(post_type_id, creation_date)`、`tag_cooccurrence(tag_b_id, tag_a_id)`。

### 5.2 RQ2 回答质量与采纳行为

- **问题**：回答数量与采纳率、平均得分有何关系？被采纳回答的得分/投票是否更高？被采纳回答是否通常为最高分？
- **输入**：`posts`（自引用 `parent_id`、`accepted_answer_id`、`score`、`answer_count`）、`votes`（`post_id, vote_type_id`）、`comments`（`post_id, user_id`）、`users`（只读公开列）。
- **输出**：按回答数分桶的问题数/采纳率/平均分；被采纳 vs 未采纳回答的得分与赞成/反对票；被采纳回答是否最高分（并列第一算最高分）。
- **口径**：VoteTypeId 2 = UpMod、3 = DownMod；采纳以 `posts.accepted_answer_id` 为准，不以 VoteType AcceptedByOriginator 代替；同题合法性由 BR-02 校验。
- **验收查询**：`analysis/RQ2_answer_quality.sql`（C 已实现）。索引需求：`posts(parent_id)`、`posts(accepted_answer_id)`、`votes(post_id, vote_type_id)`、`comments(post_id)`。

### 5.3 RQ3 用户成长与社区参与

- **问题**：用户注册时长、声望、徽章与发帖/回答/投票贡献有什么关系？
- **输入**：`users`（`creation_date, reputation`）、`posts`（`owner_user_id, post_type_id, creation_date`）、`comments`（`user_id`）、`badges`（`user_id`）、`votes`（`user_id`）、`post_history`（`user_id`）；派生 `user_activity_summary`。
- **输出**：按注册年份/声望分段/徽章分段的用户数、人均问题/回答/徽章/投票；高贡献用户样例（只输出公开字段）。
- **口径**：按 `users` 左连接，保留零活跃用户；不把 `posts.AnswerCount` 等源计数字段当作重算结果；敏感字段只能用 `v_users_public`。
- **数据限制（B2 实测）**：Votes 11,069 行中只有 8 行有 `UserId`（6 BountyStart、2 Favorite），其余 11,061 行为 NULL；因此 RQ3 的主指标是注册年份/声望/徽章与问题/回答/评论贡献，`vote_given_count` 只作最小口径，报告必须注明；不得把仅 8 行有归属的票当作全站投票行为（D-017）。
- **验收查询**：`analysis/RQ3_user_growth.sql`（C 已实现）。索引需求：`posts(owner_user_id)`、`comments(user_id)`、`badges(user_id)`、`votes(user_id, creation_date)`、`post_history(user_id)`。

## 6 业务规则（BR）

| 编号 | 业务规则 | 落点/校验 |
|---|---|---|
| BR-01 | 帖子类型与父子关系：`PostTypeId=1` 为问题，`parent_id` 为空；`2` 为回答，必须有 `parent_id`；其他类型按查找表枚举处理 | `posts` 的 CHECK；`post_types` FK；B 的导入校验 |
| BR-02 | 采纳答案合法性：`accepted_answer_id` 必须指向同一问题下的回答（`post_type_id=2` 且该回答的 `parent_id=问题.id`） | 普通 FK 只保证存在；同题/类型由 `trg_accept_answer_check`（B 的 070）校验 |
| BR-03 | 标签多值拆分：兼容 `Posts.Tags` 的 `<tag1><tag2>` 与 `tag1|tag2`，去首尾空白、忽略空标签，写入 `post_tag`；标签名保留原大小写，不做 lower() 归一化 | B 的 ETL；`post_tag`、`tags.tag_name` 的区分大小写 `UNIQUE` 约束 |
| BR-04 | 被删用户与匿名内容：源 XML 缺 `OwnerUserId`/`UserId` 时存 NULL；保留 `OwnerDisplayName`/`UserDisplayName` 快照；负 Id `-1` 是 Users 中的哨兵用户，不能一律当孤儿或删除 | 可空外键；`owner_display_name`/`user_display_name`；A2 孤儿统计 |
| BR-05 | 历史快照：`posts.owner_display_name`、`comments.user_display_name`、`post_history.user_display_name` 是事件发生时的显示名，不随 `users.display_name` 更新 | 数据字典备注；不得用 users 当前值覆盖 |
| BR-06 | 许可与归属：`posts`、`comments`、`post_history` 的 `content_license` 引用 `content_license.code`；源缺失按 NULL；`content_license` 由三处去重；报告/页面保留 CC BY-SA 归属 | A 的 010；C 的视图/前端；B 的 ETL |
| BR-07 | 审核/公告关系：文件存在时保留 5 张审核/公告表及外键；当前文件不存在，按 22 张基线不建空表，并在 ER/字典中标注可选扩展 | `docs/data.md`、A 的 ER/字典、B 的 020/040、C 的 050/060/070、C 的 README |
| BR-08 | 隐私最小化：`users` 的 `about_me`、`location`、`website_url`、`last_access_date` 等不进入只读前端；研究输出只用聚合或公开字段。真实 `Users.xml` 没有 `email_hash`/`profile_image_url`（B2），安全脚本按实际列实现，不造空列 | C 的 `v_users_public`、`docs/security.md`、`tests/security_tests.sql`（c-b6 已按 B2 修正触发器） |

> BR-01/02 与总体方案一致；BR-03 按 D-014 从“仅竖线”修正为“双格式”；BR-04 增加对本数据 `Users.Id=-1` 的说明；BR-07 按实际 22 张基线表述。以上修订已由 C 做接口核对；**B 的逐条书面评审仍待补**，记入 `docs/reviews.md` 与 `docs/decisions.md`。

## 7 需求追溯矩阵

| 需求/规则 | 主要表 | 主要列 | 责任 |
|---|---|---|---|
| FR-01 / NFR-03 | `import_batch`、全部核心表 | 批次、行数、`source_sha256` | B 实现，A 审映射 |
| FR-02 / A4 | 内容域 10 表 | 源属性→列映射 | A |
| FR-03 / BR-01 | `posts`、`post_types` | `post_type_id, parent_id` | A DDL，B 导入/触发 |
| BR-02 / FR-03 | `posts` | `accepted_answer_id, parent_id, post_type_id` | B 触发器，A 复核 |
| FR-04 / BR-03 | `post_tag`、`tags` | `post_id, tag_id` | A 模式，B ETL，C 分析 |
| BR-04/05 | `posts`、`comments`、`post_history`、`users` | `*_user_id`、`*_display_name` | A 字典，B 导入 |
| BR-06 | `content_license`、`posts`、`comments`、`post_history` | `content_license` | A DDL，B ETL |
| BR-07 | 可选 5 表 | 公告/审核外键 | A 口径，B 条件扩展 |
| BR-08 | `users` 敏感列 | `about_me` 等 | C 安全，A/B 复核 |
| RQ1 | `tags`、`post_tag`、`posts` | `tag_name, post_id, creation_date` | C SQL，B 索引 |
| RQ2 | `posts`、`votes`、`comments` | `parent_id, accepted_answer_id, score` | C SQL，B 索引/触发 |
| RQ3 | `users`、`badges`、`votes`、`comments` | `creation_date, user_id` | C SQL，B 索引 |

## 8 假设、约束与待确认项

1. **表数口径**：采用实际数据决定的 22 张基线；若课程/指导教师要求 27 张且能提供审核/公告 XML，则按 BR-07 扩展。A 不擅自把缺失表建成空表。
2. **脚本顺序**：任务书要求 `005→010→020→030`。但 `010` 的 4 个 users 外键（`posts.owner_user_id`、`posts.last_editor_user_id`、`comments.user_id`、`post_history.user_id`）指向 B 的 `users`，`010` 先执行时 users 尚不存在；同时 B 的 `votes` 又引用 A 的 `posts`。A 的 `010` 先建内容表及域内外键，跨域 users 外键放到单独的 `sql/015_content_user_fks.sql`，在 `020` 之后执行。B 的 `run_all.sql` 已按 `005→010→020→015→030→...` 合入（D-022）。
3. **站点/数据来源**：当前为社区镜像，不是 Archive.org 官方原包；若最终要求官方包，需重跑 A2 并更新版本/SHA256（D-015）。
4. **孤儿策略**：A2 内容域 12 组引用孤儿为 0（-1 为哨兵）；B2 发现 Votes.PostId 有 242 个孤儿（2.2%），B4 已采用“保留全部行 + 导入后 `NOT VALID` 外键”（D-018），新写入仍受检查；如换站点出现其他孤儿，按评审 §5 记录，不静默删行/改 NULL。
5. **Users 实际列**：B2 确认 12 个实际字段（无 EmailHash/ProfileImageUrl/Age）、`AccountId` 无重复可唯一、`Id=-1` 为 Community；B3 `020` 已按此落地，C 的 080 已删除不存在的审计列并合入 `main`（D-008/D-016）。B4 的真实导入在独立测试库通过，主库 `sedb`/最终验收仍待确认。
6. **Posts.FavoriteCount**：真实 Posts 无此属性；A 的 010 不建列；C 的 B6 050 已从 `v_question_detail` 移除 `q.favorite_count`，并合入 `main`（D-023/D-028）。如果全员要保留该字段，必须改数据版本/口径，不能只在 A 的表里加空列。
7. **评审**：B/C 的实现已使用并合并 A 的 requirements/ER；C 已在 `c-finish` 补接口核对结论（通过，`docs/reviews.md` §4）；**B 的逐条书面评审记录仍待 B 本人补**，本文件不伪造 B 的签收。

## 9 评审与变更

- A 自检：FR-01–FR-08、BR-01–BR-08、RQ1–RQ3 与表/列追溯到第 6/7 节；C 接口核对通过；B 的逐条书面评审待补。
- 任何需求/结构变更：问题→选项→决定→理由→影响文件，记入 `docs/decisions.md`；G1 后只记录待办，G3 后只修错。
