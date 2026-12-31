# 成员 A 交付说明（历史快照，给 B/C / 后续整合者）

> **历史交付快照**：本文件记录 A 在 `a-deliver` 分支合并前的交付状态（基线 `e1a1ca3`）。文中“B 的 020/005/ETL/040/run_all 未交付”“A 分支未合并”“B2 未合入”等是**当时**的状态，不是当前状态。当前状态以 `docs/reviews.md`（A 对 B3–B8 的复核）、`main` 上的 README/CHANGELOG 与 `a-sync` 的 A 报告/字典为准。

- 分支：`a-deliver`（从 `e1a1ca3` 新建；**未自动合并 `origin/main` / `c-deliver` / `c-b6`**；未修改 B/C 专属文件）
- 完成人：A（建模与需求）；日期：2026-12-31
- 范围：A1–A9 中可由 A 独立完成的内容；依赖 B/C 的评审与复核项明确列出，未伪造通过
- 适用数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像，SHA256 `8cfd761b…57000`（见 `docs/data.md`）
- 交付时观察到的远端：`origin/main` 已到 `badac61`（合入 C、B2 剖析）；`origin/c-b6` 为 `438cf8c`（C 接管 B6）。本文档对 B2/B6 的复核写于该观察，不改变本分支“仅 A 交付”的定位；合并请以主线手头最新文件为准。

## 1 这个分支新增/修改了什么

### 1.1 A 的必交物

| 文件 | 内容 |
|---|---|
| `sql/010_content_schema.sql` | A 的 10 张内容表 + 域内 PK/FK/UK/CHECK + 种子；无索引/视图/过程/触发器 |
| `sql/015_content_user_fks.sql` | **新增的集成文件**：4 个内容表→users 的外键；必须在 B 的 020 之后执行 |
| `docs/requirements.md` | 4 类使用者、FR-01–08、NFR、RQ1–3、BR-01–08、追溯矩阵、假设/待确认 |
| `docs/profiling/content.md` | A2 真实 dump 剖析；每字段空值/样例、主键、日期、枚举、孤儿、Tags 双格式、ContentLicense |
| `docs/data_dictionary_content.md` | A 的 10 张表逐列映射（源属性→列→类型→可空→源缺失→转换→约束）+ 种子/抽样回查 |
| `docs/data_dictionary.md` | 全库 22 表汇总；C 的 7 表已汇总，B 的 5 表已按 B2 更新，但 B 的 020 仍是最终列/约束的依据 |
| `docs/design_notes.md` | 概念取舍（Posts 单表、快照、Tags、-1 哨兵、许可、派生冗余）+ 1NF/2NF/3NF/BCNF + 索引建议 |
| `docs/er_model.drawio` / `docs/er_model.png` | 22 张基线 + 5 张可选审核/公告（灰虚线）；PK/FK/自引用/双角色/基数 |
| `docs/report/01_requirements.md` | 报告第 1 章（需求） |
| `docs/report/02_data_reverse.md` | 报告第 2 章（数据源与逆向，A 汇总） |
| `docs/report/03_conceptual.md` | 报告第 3 章（概念结构，含 ER 图） |
| `docs/report/04_logical.md` | 报告第 4 章（逻辑设计/规范化/索引建议） |
| `docs/decisions.md` | A 维护的决策记录：D-001～D-015 A 复核 + D-016～D-021（B2/B6）+ D-022～D-028（A 新增） |
| `docs/reviews.md` | A 的复核记录：C 的 030/080、C 的 B6 050（favorite_count 冲突）、B2；B 的 020/ETL 未交付不能评审 |
| `ai-log/A.md` | A 的 AI 贡献台账 |

### 1.2 新增的工具/证据（非 B/C 专属文件）

| 文件 | 用途 |
|---|---|
| `tools/profile_content.py` | 可复现 A2（只读 XML，不连库） |
| `tools/make_er.py` | 生成可编辑 `er_model.drawio`（22+5） |
| `docs/test-results/a-content-schema-pg16.txt` | 010 的 `\d+`、种子、约束清单 |
| `docs/test-results/a-content-constraint-tests-pg16.txt` | 12 个约束正/负例原始输出 |
| `docs/test-results/a-content-ddl-validation.md` | A6 测试记录与命令 |
| `docs/test-results/a-c030-compat-pg16.txt` | C 的 030 与 A 的 010/users 接口兼容性验证 |
| `docs/test-results/a-b6-050-interface-check.md` | A 的 010 与 C 的 B6 050 接口检查：原版因 `q.favorite_count` 失败，仅删该列后 4 视图通过 |

> 没有改动：`etl/import_dump.py`、`sql/run_all.sql`、B 的 020/040~070、C 的 030/080/analysis/web、两份课程 Word 方案、原始数据。代码/其他文档未自动合入 C 的 `c-deliver`/`c-b6`；只有 `docs/decisions.md` 按 A 的维护职责合并了 C/B 已记录的决策条目（D-001～D-021）并加 A 的新决策 D-022～D-028。B2 的剖析位于 `origin/main`，本分支未合并其文件。

## 2 怎么验证

### 2.1 看 A 的剖析

```bash
python tools/profile_content.py \
  --site-dir data/bioacoustics.stackexchange.com \
  --out docs/profiling/content.md
```

当前数据需要先按 `docs/data.md` 下载/解压；原始数据不入 Git。

### 2.2 看 A 的 DDL（需要 PostgreSQL 16）

集成顺序应为：

```text
005_staging
  → 010_content_schema
  → 020_users_review_schema     （B，待合入）
  → 015_content_user_fks        （A，新增）
  → 030_derived_governance      （C）
  → 040_indexes / 050_views / 060_procedures / 070_triggers / 080_security
```

验证记录：本分支在 PostgreSQL 16.16（WSL Ubuntu 20.04 + Docker 临时库）上执行了 010、最小 users 占位、015、12 个约束负例、C 的 030，以及 C 的 B6 050 接口检查；结果见 `docs/test-results/`。**users 占位不是 B 的 020**；正式要由 B 的 020 替换后从空库复跑。

### 2.3 看 ER

- 可编辑：`docs/er_model.drawio`
- 导出：`docs/er_model.png`（22 基线彩色 + 5 可选用灰色虚线；当前 dump 没有 5 个审核/公告 XML，所以不建空表）
- 生成：`python tools/make_er.py`；PNG 由 draw.io/评审的导出工具从该文件导出。

## 3 关键结论（改代码/合并前请先看）

1. **表数：22 基线，不是 27**。真实 dump 只有 8 个核心 XML + 2 辅助文件；5 个审核/公告 XML 不存在。22 = 8 核心 + `post_tag` + `content_license` + 5 个种子查找表 + C 的 7 派生表。审核/公告 5 表只在文件存在时扩展（见 ER 灰色虚线）。
2. **010→020 顺序有硬冲突**：010 的 `posts.owner_user_id`、`last_editor_user_id`、`comments.user_id`、`post_history.user_id` 要引用 users，但 users 由 020 创建；B 的 votes 又引用 posts。A 的 010 只建内容域内键，跨域 4 个外键放 `015`，在 020 后执行。B 的 `run_all.sql` 需要加入 015（D-022）。
3. **真实 Users.xml 有 `Id=-1`**。`-1` 不是孤儿，是哨兵用户；B 的 ETL/020 必须保留该行，否则 A 的 015 会使 18/22/8/149 个 -1 引用变成孤儿（D-024）。B2 已确认 `Users.Id=-1`/`AccountId=-1` 是 Community。
4. **真实 Users.xml 没有 `EmailHash`、`ProfileImageUrl`、`Age`**（A2 与 B2 一致）。C 的 080 原 `trg_users_audit`/`UPDATE OF` 引用前两列；C 已在 `c-b6` 改掉（`v_users_public` 保持 7 个公开列，D-008/D-016）。**main 合并必须带上这个修正**，不要在 main 旧 080 上跑。
5. **真实字段取舍**：`Posts` 无 `FavoriteCount`/`DeletionDate`，`Tags` 无 `IsModeratorOnly`/`IsRequired`，正式 010 不建这些列；`Comments.UserDisplayName` 实际存在，010 保留了；C 的 `c_base_stub` 有 `favorite_count` 且没有 `comments.user_display_name`，那是占位，不是最终口径（D-023）。**新发现**：C 的 B6 050 `v_question_detail` 仍选择 `q.favorite_count`，会在 A 的 010 上报错；A 已开 D-028，C 需删除该列（仅删该列后 4 视图可建，见测试证据）。
6. **Tags 双格式**：实测 583/583 为 `<tag1><tag2>`；B 的 ETL 必须同时兼容 `a|b`；`tags.tag_name` 区分大小写唯一，不做 lower() 合并（D-014/D-027）。
7. **不建 `UNIQUE(revision_guid)`**：4,688 行 / 3,291 个 GUID，803 个 GUID 重复（D-026）。
8. **数据版本小幅异常**：文件名/资料记 2026-03-31，但 Posts 有 6 行 LastActivityDate、1 行 LastEditDate 晚于该日，Users 有 44 行 LastAccessDate 晚于该日（最大 2026-04-20）；B2 也确认 LastAccess 最大 2026-04-20。建议报告把版本描述成“20260331 发布，活动记录最晚 2026-04-20”，或向课程确认。未影响模式。
9. **C 的 030 接口兼容**：A 的 010 + users 占位 + A 的 015 后，C 的 030 创建 7 表成功；这不是 B 的 020 的替代验证。
10. **C 的 080（c-b6）已按 B2 修正 users 列**：A 域接口通过；仍需 B 的 020/050/060/070 做全量执行验证。B6 050 的 `favorite_count` 是当前唯一已知的 A 列冲突。
11. **B2 已交付（`origin/main`）**：Users 3,874 行/12 列、`AccountId` 无重复可 UK；Badges 4,786 行、`(UserId,Name,Date)` 19 组重复不建 UK；Votes 11,069 行、`PostId` 242 个孤儿、`UserId` 仅 8 行有值。B 的 020 仍待，`votes.post_id` 孤儿策略待 B 定（D-018）；RQ3 的投票口径已按 D-017 限定。

## 4 需要 B/C 接手的事项

### B

- B2 已在 `origin/main`（`docs/profiling/user_interaction.md`），A 已复核关键结论；仍需 `sql/020_users_review_schema.sql`、`sql/005_staging.sql`、完整 `etl/import_dump.py`、`sql/040_indexes.sql`、`run_all.sql`。
- 020 保留 `users.id=-1`（Community）；按 B2 的 12 个实际列建 users，`account_id` 可 UK，不造 `email_hash`/`profile_image_url`/`age`；给 020 补表级字典后交 A 复核。
- B2 的 `votes.post_id` 242 个孤儿必须在 020/ETL 中先定策略（隔离 / 保留 + `NOT VALID` / 弱引用）；不要直接建严格 FK。`votes.user_id` 可建可空 FK，但仅 8 行有值，RQ3 已按 D-017 限权。`badges` 不建 `(user_id,name,date)` UK。
- `run_all.sql` 采用 `005→010→020→015→030→040→...(050/060/070)→080`。
- ETL：`comments.user_display_name` 要写；不写 `posts.favorite_count`；`posts.tags` 不落列；Tags 双格式；PostHistory 缺失许可 → NULL；`users.id=-1` 保留。
- 040 索引按 A 的建议实现/实测；`tags.tag_name` 的 UNIQUE 已由 010 建，不重复。

### C

- 接收 A 的复核意见（`docs/reviews.md`）：`030` 通过；`080` c-b6 已按 B2 修正 users 审计列，A 域接口通过；**B6 050 需删除 `posts.favorite_count`（D-028）**，否则 A 的 010 上无法建 `v_question_detail`。
- 仅删 `q.favorite_count` 后，4 个视图在 A 的 010 + 最小 users 占位 + C 的 030 上创建成功；证据 `docs/test-results/a-b6-050-interface-check.md`（临时副本，未改 C 文件）。
- 合并时注意 `c_base_stub` 的字段差异不影响 C 的现有查询（除 favorite_count），但不要把它当正式 DDL；正式 010 以 A 的为准。
- `docs/decisions.md`：本分支已把 D-001～D-021（含 B2/B6）与 A 新增 D-022～D-028 合并；C 合并时请保留 A 的复核状态，再叠加 C 后续更新。

### A/B/C 共同

- B/C 对 `docs/requirements.md`、ER、A 的数据字典给“通过/修改后通过/不通过”（2 天内）。
- 决定 D-006（RQ1/RQ2 是否移交 A/B）、`close_reason_types` 去留、22/27 两份 Word/生成脚本是否同步。
- 决定是否换 Archive.org 官方原包；若换，重跑 A2/C1 并更新 ER/字典/种子。

## 5 还没做完/不能由 A 单独完成

- B2 已交付；但 B 的 020/005/ETL/040/run_all 未交付，A 无法做 B 的 020 复核、真实数据导入验证。
- C 的 030 已做接口验证；C 的 080/B6 050/060/070 全量测试需 B 的 020 与真实数据。当前只验证到 030 与 B6 050 的 A 列兼容性（并发现 favorite_count 冲突）。
- 两份课程 Word 方案和生成脚本仍写“27 张”；A 没有擅自改（属于全员/生成脚本口径，需确认后统一），当前 22 的落地在 README/ER/字典/决策中指出。
- 真实 dump 的 A 数据尚未由 B 的正式 ETL 导入 A/B 正式表；A 只验证了空库 DDL/约束，没有伪造导入结果。
- 没有进行 G4 全库复跑（需要 B 的 020、005、040~070 与 C 的 080 等全部）。
- 没有合并 `c-deliver`/`main`/`c-b6`；没有修改 B/C 的文件；没有使用/提交原始数据或连接串。

## 6 设计文件索引

- 需求：`docs/requirements.md`
- 内容剖析：`docs/profiling/content.md`
- 内容字典：`docs/data_dictionary_content.md`；全库字典：`docs/data_dictionary.md`
- 概念/规范化：`docs/design_notes.md`；ER：`docs/er_model.*`
- 内容 DDL：`sql/010_content_schema.sql`；跨域外键：`sql/015_content_user_fks.sql`
- 复核：`docs/reviews.md`；决策：`docs/decisions.md`
- 报告 1–4：`docs/report/01_requirements.md` ～ `04_logical.md`
- AI：`ai-log/A.md`
- 测试：`docs/test-results/a-content-ddl-validation.md`、`a-b6-050-interface-check.md` 及同目录原始输出
- B2/B6 复核：`docs/reviews.md` §3/§4；`docs/decisions.md` D-016～D-028
