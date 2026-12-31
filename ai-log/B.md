# AI 贡献记录 — B 成员/任务

- 记录人：B（AI 辅助）
- 工具 / 模型：DeepSeek Harness（deepseek-flash）
- 说明：按总体方案附录 B 的模板逐条记录；**以下是 AI 生成的初稿/自动化产出**，已做本地自动化验证，但**尚未经 B 成员人工复核**；最终采纳与修改由 B / 小组确认后在“人工修改/验证”列更新。

| 日期 | 成员 | 工具/模型 | 任务/问题 | 提示摘要 | 输出去向 | 采纳情况 | 人工修改/验证 | 备注 |
|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | 开始 B 的 T6：环境、目录骨架、ETL `--help` | “你开始做吧，时间紧任务重，先做T6” | `etl/import_dump.py`；`docs/env.md`；`requirements*.txt`；`.env.example`；`sql/README.md`、`tests/README.md`；`README.md` | 初稿 | 自动化：PostgreSQL 16.10 便携版初始化并连接；`COPY` 临时表 2 行；psycopg 连接；`import_dump.py --help`/`--dry-run`；`run_c_local.sh` 在 PG16 上 exit 0 | Python 使用本机 3.12.10（非 3.13）；PostgreSQL 便携版非 Windows 服务；`.env`/口令不入库 |
| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | 获取并校验 bioacoustics dump | 用户询问 U 盘/下载，后明确不用 U 盘 | `docs/data.md`；`docs/env.md`；本地 `data/bioacoustics.stackexchange.com`（不入 Git） | 已采纳 | 自动化：重新下载 1,893,635 字节 7z，SHA-256 与 C 记录一致；`7zr` 解压 10 个文件；`--dry-run` 确认 8 核心 XML；独立复核行数 | 社区镜像（hf-mirror），非 Archive.org 官方原包；Tags 为 `<tag1><tag2>` |
| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | 合并 C 的 `c-deliver` 分支并解决冲突 | 用户与 C 讨论后确认“可以合并” | `README.md`、`docs/data.md` 冲突解决；合并提交 `af64f5c`；CHANGELOG | 已采纳 | 自动化：合并后 `run_c_local.sh sedb_c_test` 在 PG16 上 exit 0；安全测试/RQ1–RQ3 通过 | 采用 C 的详细 data.md + B 的 T6 复核；`sedb` 主库仍为空，测试库为 `sedb_c_test` |
| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | 更新公共日志 CHANGELOG | “记得更新公共日志，你应该能看到” | `CHANGELOG.md`（B T6 + merge 条目；C 条目状态更新） | 已采纳 | 人工复核待 B；提交 `d99280f` | 记录 B T6、数据、合并、PG16 验证与已知限制 |
| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | T5 B2：Users / Badges / Votes 数据剖析 | “然后做T5” | `tools/profile_b_inputs.py`；`docs/profiling/user_interaction.md`；`docs/decisions.md` D-016～D-018 | 初稿 + 真实数据回填 | 自动化：工具在真实 bioacoustics dump 上运行；完整行数/空值/重复/负 ID/孤儿/候选唯一键统计；`Users` 字段/`Votes.UserId`/`Votes.PostId` 发现已写入报告 | 结论待 A/C 确认；B2 报告不替代 A 的数据字典/ER；若换官方包/站点需重跑 |
| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | 合并 A/C 分支并处理冲突 | 用户确认“可以合并”、“接着做吧” | 合并提交 `f51ed5a`（C B6）、`c8071a0`（A）；`sql/050` 移除 `favorite_count`；B6/A 决策同步 | 已采纳 | 自动化：`run_c_local.sh` 在 PG16 通过（security + B6）；A 的 010/015 已合入 | A 的新决策重编号为 D-022～D-028；B/C 的 D-016～D-021 保留 |
| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | B3/B4：020 用户域、005 staging、真实 ETL | “接着做吧” | `sql/020_users_review_schema.sql`、`sql/005_staging.sql`、`sql/025_votes_post_fk_not_valid.sql`、`etl/import_dump.py`、`docs/etl.md`、`tests/verify_counts.sql`、`tests/verify_constraints.sql`、`docs/test-results/b-b4-integration.md` | 已采纳（本地真实数据验证） | 自动化：PG16 建库 005→010→020→015→030→050→060→070→080；真实 bioacoustics 导入 28,294 行、post_tag 1,596、重跑不翻倍；security。RQ1–RQ3 与 web smoke 通过 | `votes.post_id` 242 个历史孤儿保留 + NOT VALID FK；`votes.user_id` 仅 8 行有值；D-018 已更新 |

| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | B5/B7：索引性能、run_all、从零重建 | “接着做吧” | `sql/040_indexes.sql`、`docs/performance.md`、`sql/run_all.sql`、`docs/rebuild_log.md` | 已采纳（本地真实数据验证） | 自动化：4 组 EXPLAIN 前后对比；全新 `sedb_rebuild_test` 从 `run_all` 建库并导入 28,294 行；counts/constraints/security/web 通过 | `votes.post_id` 242 孤儿保留；当前站点小，性能结论仅作样本 |

| 2026-12-31 | B（AI 辅助） | DeepSeek Harness（deepseek-flash） | B8：报告 5/7/8 章、PPT 5/7 页，并同步 C 的 6/8 章真实数据口径 | “接着做吧” | `docs/report/05_physical.md`、`07_etl.md`、`08_performance.md`、`ppt_slide_05.md`、`ppt_slide_07.md`；C 的 `06`/`ppt_slide_08` 更新 | 初稿（待 B/A/C 复核） | 基于 A/C/B 代码与 B4/B5/B7 真实数据记录；写入 28,294 行、22 表、6 视图、53 索引、4 组 EXPLAIN | A 的 1–4 章仍有“020 未合入/待 B4”旧句；C 的 B6 固定期望测试未在真实数据重跑，已注明 |

## 人工复核清单（B 成员填写）

- [ ] 是否接受 PostgreSQL 16.10 便携版 + 数据目录 `D:/pgdata/sedb` 的环境方案；是否需要升级 Python 3.13？
- [ ] 是否接受用 bioacoustics 小站点作为开发/验证数据；B5 性能实验是否补中等站点？
- [ ] `users.account_id` 唯一约束、`badges` 不建 `(user_id,name,date)` UK、`votes.post_id` 孤儿策略是否与 A/C 一致？
- [ ] `Users` 无 `EmailHash`/`ProfileImageUrl`/`Age` 的结论是否同步到 A 的数据字典和 C 的 `080`/`docs/security.md`？
- [ ] `Votes.UserId` 仅 8 行、`Votes.PostId` 242 行孤儿的处理是否写入 `docs/decisions.md` 并同步 ETL/测试？
- [ ] 是否接受社区镜像的数据来源，或课程要求必须换 Archive.org 官方包？

## 说明

- 本记录只覆盖 B 任务中 AI 参与的部分；A/C 的产出与后续人工修改由各自记录；
- 密码 / 连接串不在本文件或仓库中；
- AI 生成的 SQL/设计仍需按课程要求由小组人工审阅并承担最终责任。
