# PPT 第 5 页内容（草稿）——22 张表怎么落地：物理设计、对象总账与数据规模

- owner：B；任务：B3/B4/B5/B7（与 C 的第 8 页衔接）
- 用途：报告第 5 章（物理结构）配套；建议约 60 秒

## 页面标题

**22 张表、6 个视图、53 个索引：把设计落到 PostgreSQL 16**

副标题：真实 bioacoustics dump 已跑通 **建库 → 导入 → 校验** 全链路

## 页面要点（建议 3 列）

| 表与对象 | 物理设计 | 数据与约束 |
|---|---|---|
| **22 张业务表** = A 内容域 10 + B 用户域 5 + C 派生/治理域 7；审核/公告 5 张可选，不建 | ID 用 `bigint`、时间用 `timestamptz`、枚举用 `smallint`；暂存层全 `text` 先落再转换 | 8 个核心 XML 共 **28,294 行**；`post_tag` 1,596；数据库约 **30 MB** |
| 6 视图 + 4 过程 + 3 触发器 + 1 函数（C 的第 8 页展开） | 32 张物理表 = 22 业务 + 10 暂存/异常；53 个索引（含 PK/UK、C 局部索引、B 的 19 个 B-tree） | `users.account_id` UNIQUE；`posts` 自引用 FK 可延迟；`accepted_answer_id` 由触发器守同题规则 |
| 导入：`005` 暂存 + `etl/import_dump.py`；`025` 导入后补外键 | 全量重载：`TRUNCATE users CASCADE` + `COPY` 暂存 + 事务内转换 | `votes.post_id` **242 个历史孤儿**保留，用 **NOT VALID FK**；`votes.user_id` 仅 8 行有值 |

底部硬证据：

> **验证**：`run_all.sql` 全新库重建成功；`verify_counts.sql` / `verify_constraints.sql` / `security_tests.sql` / `smoke_web.py` 全部 PASS；连续两次导入核心行数不变（28,294）。

## 建议口播（约 60 秒）

> “物理层我们严格按真实 XML 的字段落地：A 负责内容域十张表，B 负责用户域五张表，C 负责派生治理七张表，共 22 张；另有 10 张暂存/异常表不计数。ID 全部 bigint，时间统一 timestamptz，枚举用 smallint。约束上，帖子的 parent 和 accepted_answer 自引用外键是可延迟的，采纳答案的同题规则由 C 的触发器补；`votes.post_id` 有 242 个指向已删帖的历史孤儿，我们保留全部投票并用 NOT VALID 外键，新写入仍然检查。真实数据 28,294 行已经跑通，重建库也能一键复现。”

## 备注（讲稿备查）

- 22 张业务表与 A 的第 4 章、C 的第 6 章同一口径；暂存表 `stg_*` 不计入 22。
- 如果被问“为什么 votes.post_id 不删 242 行”：保留源行、可追溯，且 D-018 已记录；代价是 FK 为 NOT VALID，`fn_orphan_report` 会持续报告。
- 如果被问“为什么没有 GIN/全文索引”：当前 1.86k 帖子、查询模式以标签/回答/投票为主，GIN 维护成本不划算；第 7 页给出 B-tree 的前后对比。
- C 的第 8 页已从“合成夹具待真实数据”更新为 B4 真实数据结果；B6 的固定期望测试仍以夹具为主，口径要说明。
