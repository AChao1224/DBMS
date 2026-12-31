# DBMS — Stack Exchange 数据逆向工程与本地数据库设计

《数据库实践》课程设计（第二大类第 2 题）。目标：对 **Stack Exchange Data Dump** 进行逆向工程，设计并实现一个面向代码分析与数据挖掘的本地关系数据库。

## 当前状态

- 阶段：A/B/C 的正式脚本、真实数据导入、安全/RQ/前端、B6 与 C 的真实数据复跑均已完成；A 的 `a-deliver`、B 的 B3/B4/B5/B7/B8、C 的 `c-deliver`/`c-b6` 已合入 `main`。C 的收尾分支 `c-finish` 已并入 A 的 5 个 `a-sync` 提交，补齐真实数据验证、RQ2 修复、报告 9–11 章、12 页 PPT、最终 Word、验收清单与两份 Word 分工方案更新。**唯一流程性缺口**：真实数据最终导入空主库 `sedb`（B 的 Windows PG16.10）的 G4 验收待 B/小组确认；C 的验证在独立库 `sedb_c_real` 完成。
- 规模：**22 张基线**（8 张核心 XML 表 + `post_tag` + `content_license` + 5 张种子化查找表 + 7 张派生/治理表）；审核/公告 5 张作为可选扩展，文件存在时到 27 张。两份 Word/报告/README 现已统一该口径。评审见 [`docs/review/plan-alignment-review.md`](docs/review/plan-alignment-review.md) 与 [`docs/decisions.md`](docs/decisions.md)。
- 三人分工：A 建模与需求、B 物理实现与性能、C 数据治理与交付；每人一块领域表组 + 一件跨领域任务。

## T6 环境（2026-12-31）

- 详细环境记录：[`docs/env.md`](docs/env.md)
- 数据版本记录（已下载/校验）：[`docs/data.md`](docs/data.md)
- ETL 导入器：[`etl/import_dump.py`](etl/import_dump.py)
- 运行依赖：[`requirements.txt`](requirements.txt)；文档/图件依赖：[`requirements-dev.txt`](requirements-dev.txt)
- 本地 `.env` 不提交；模板见 [`.env.example`](.env.example)
- PostgreSQL 16.10 便携版已初始化，数据目录 `D:/pgdata/sedb`，端口 5432，空库 `sedb`；`COPY` 与 `psycopg` 连接已验证。
- 当前数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`flymin/stackexchange_20260331`）；压缩包 1.81 MiB，SHA256 已核对，解压后 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`，无查找表/审核公告 XML。
- 该站点约 1.86k 帖子，适合流程验证和 C1 剖析；B5 的性能对比数据量偏小，是否换中等站点或写成“样本案例分析”待小组决定。

## B 任务进度

- **B1（T6）**：环境、目录骨架、ETL CLI 骨架、空库/COPY/psycopg 验证——已完成；见 [`docs/env.md`](docs/env.md)。
- **B2（T5）**：`Users` / `Badges` / `Votes` 剖析——已完成；见 [`docs/profiling/user_interaction.md`](docs/profiling/user_interaction.md)，工具 [`tools/profile_b_inputs.py`](tools/profile_b_inputs.py)。
  - 关键发现：`Users` 实际没有 `EmailHash`/`ProfileImageUrl`/`Age`；`account_id` 3,874 个值无重复；`badges.user_id` 孤儿 0；`votes.post_id` 孤儿 242；`votes.user_id` 只有 8 行有值；`(userId,name,date)` 不是唯一键。
  - 相关决策：D-016～D-018（待 A/C 确认）。
- **B3（020）**：`users`、`badges`、`votes`、`vote_types`、`close_reason_types` 已完成；按 B2 真实字段，不建 `email_hash`/`profile_image_url`/`age`；`users.account_id` 建 UNIQUE。
- **B4（005 + ETL）**：`sql/005_staging.sql`、`etl/import_dump.py`、`sql/025_votes_post_fk_not_valid.sql` 已完成；真实 bioacoustics 导入 28,294 行、`post_tag` 1,596，重跑不翻倍；见 [`docs/etl.md`](docs/etl.md) 与 [`docs/test-results/b-b4-integration.md`](docs/test-results/b-b4-integration.md)。
  - 当前策略：`votes.post_id` 242 个历史孤儿保留，导入后建 `NOT VALID` 外键；`votes.user_id` 仅 8 行有值。
- **B5**：`sql/040_indexes.sql` 与 4 组 EXPLAIN 前后对比已完成；见 [`docs/performance.md`](docs/performance.md)。当前站点 1.86k 帖子，绝对耗时在毫秒级；是否补中等站点待小组决定。
- **B6（050/060/070）**：已由 C 接管并合入 `main`；C 在真实数据上复跑 5 节 PASS，B 在 PG16 合成夹具复跑通过；见 [`docs/planning/b-c-split.md`](docs/planning/b-c-split.md)。
- **B7**：`sql/run_all.sql` 与全新库 `sedb_rebuild_test` 从零重建已验证；见 [`docs/rebuild_log.md`](docs/rebuild_log.md)。
- **B8**：报告第 5/7/8 章（[`05_physical.md`](docs/report/05_physical.md)、[`07_etl.md`](docs/report/07_etl.md)、[`08_performance.md`](docs/report/08_performance.md)）与 PPT 第 5/7 页（[`ppt_slide_05.md`](docs/report/ppt_slide_05.md)、[`ppt_slide_07.md`](docs/report/ppt_slide_07.md)）已完成；C 提供第 6 章与第 8 页。

## 当前文档与脚本

| 路径 | 说明 |
|---|---|
| `StackExchange逆向工程与本地数据库设计方案.docx` | 总体设计方案：题目理解、验收对照、数据准备、需求分析、技术路线、ER 与表设计、索引/触发器/存储过程与安全、分工、进度与风险、附录（已更新 B6 归 C、22/27 口径） |
| `StackExchange项目_三人具体任务分工方案.docx` | 分工落地手册：A/B/C 任务表、交接表与接口、六周周计划、验收对照、打印清单、命令速查（V1.1：B6 归 C、22/27 口径） |
| `StackExchange逆向工程与本地数据库设计报告.docx` | **最终报告**：`docs/report/01..11` 合稿 + 附录（由 `build_final_report.py` 生成） |
| `StackExchange项目_答辩演示.pptx` | **最终 12 页答辩 PPT**（由 `make_final_ppt.py` 生成；每页含讲稿备注） |
| [`docs/acceptance.md`](docs/acceptance.md) | C8 验收清单：逐项验收证据、负责人、状态与待确认事项 |
| [`ai-log/summary.md`](ai-log/summary.md) | 三人 AI 贡献汇总（A 9 / B 9 / C 11 条）与人工复核清单 |
| [`docs/review/plan-alignment-review.md`](docs/review/plan-alignment-review.md) | 开工前评审意见：表数基线、脚本编号、web_ro 权限、对象总账、孤儿策略等待确认事项 |
| [`CHANGELOG.md`](CHANGELOG.md) | 更新日志：按分支 / 日期记录仓库的重要新增、变更、修复与待办 |
| `generate_plan_docx.py` | 生成总体设计方案 Word |
| `make_task_plan_docx.py` | 生成三人具体任务分工方案 Word |
| `make_figures.py` | 生成总体方案中的技术架构图与核心 ER 简图 |
| `figures/` | 方案配图（`fig_architecture.png`、`fig_er_core.png`） |

## C 任务实现（已合入 `main`，按评审建议的默认口径）

| 任务 | 实现 / 文档 | 状态 |
|---|---|---|
| C1 剖析 | `tools/profile_c_inputs.py`；[docs/profiling/lookups.md](docs/profiling/lookups.md)、[derived_inputs.md](docs/profiling/derived_inputs.md)；[真实报告](docs/profiling/generated/bioacoustics.stackexchange.com.md) | **已完成真实站点剖析**（bioacoustics，2026-03-31 社区镜像；8 核心 XML、无查找表/审核文件、Tags 为 `<tag1><tag2>`）；见 [docs/data.md](docs/data.md) |
| C2 派生层 | [docs/derived_design.md](docs/derived_design.md)；`sql/030_derived_governance_schema.sql` | 已实现；真实数据刷新与重算一致（tag_stats 206 / cooccurrence 1,273 / user_activity 3,874） |
| C3 分析 SQL | `analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`；[docs/analysis_results.md](docs/analysis_results.md) | **已完成真实数据结果**（bioacoustics；RQ2 修复 NULL 分组，D-029） |
| C4 安全 | [docs/security.md](docs/security.md)；`sql/080_security.sql`；`tests/security_tests.sql` | **真实数据 5 节 PASS**（C 的 PG14.25 独立库 + B 的 PG16 测试库） |
| C5 前端 | [docs/frontend.md](docs/frontend.md)；`web/`；`docs/screenshots/real_*.png` | **真实数据 18 项 PASS**；26 个对象、`users`/`audit_log` 被拒 |
| **B6 视图 / 过程 / 触发器（C 接管）** | `sql/050_views_query.sql`、`sql/060_procedures.sql`、`sql/070_triggers.sql`；`tests/b6_objects_tests.sql`；[第 6 章](docs/report/06_views_triggers_procedures.md)；[PPT 第 8 页](docs/report/ppt_slide_08.md)；[分配记录](docs/planning/b-c-split.md) | **已完成**：6 视图 + 4 过程 + 3 触发器 + 1 函数；真实数据 5 节 PASS（孤儿注入 SKIP 并记录）；PG16 合成夹具复跑通过 |
| 收尾 C6/C7/C8 | [docs/report/09..11](docs/report/09_security_privacy.md)；最终 Word/PPT；[验收清单](docs/acceptance.md)；[AI 汇总](ai-log/summary.md) | **已完成**；仅 G4 主库导入与 D-006/D-015/D-018 等小组决策待确认 |
| 真实数据验证 | [docs/test-results/c-real-data-validation.md](docs/test-results/c-real-data-validation.md)；`c-real-*.log` | 独立库 `sedb_c_real`（PG14.25）全链路通过 |
| 决策与验证 | [docs/decisions.md](docs/decisions.md)；[docs/test-results/c-local-validation.md](docs/test-results/c-local-validation.md)；`tests/fixtures/` | 决策表已更新至 D-029；本地夹具仅作边界验证 |

本地合成验证：`bash tests/fixtures/run_c_local.sh sedb_test`（**会清空测试库 public schema，仅用于一次性测试库**）；前端 `python tests/smoke_web.py`。说明见 `tests/fixtures/README.md`。

此前 `c-deliver` 版本已由 B 在 Windows PostgreSQL 16.10 上用 `bash tests/fixtures/run_c_local.sh sedb_c_test` 复跑通过（exit 0），B6 也在 PG16 合成夹具上复跑通过（[b-b6-pg16-integration.md](docs/test-results/b-b6-pg16-integration.md)）。**本轮 C 已在真实 bioacoustics 数据上完成全链路复跑**（WSL PG14.25 独立库 `sedb_c_real`：A/B/C 正式脚本 + B4 ETL）：security 5 节、B6 5 节、RQ1–RQ3、web 18 项全部通过；B6 唯一 SKIP 为真实 FK 阻止孤儿注入，`fn_orphan_report` 已报告 242 条存量孤儿。详见 [docs/test-results/c-real-data-validation.md](docs/test-results/c-real-data-validation.md)。B 在 PG16 真实库上通过 security/RQ/web 与 B4/B7 重建；G4 主库 `sedb` 的最终导入验收待小组确认。

重新生成文档（需要 Python 3.12+；本机 `.venv` 验证为 3.13.3，`python-docx`、`python-pptx`、`matplotlib`）：

```bash
py make_figures.py
py generate_plan_docx.py
py make_task_plan_docx.py
py build_final_report.py
py make_final_ppt.py

# 可选：用本机 Word / PowerPoint COM 转 PDF 或渲染预览
```

## 数据来源

- Stack Exchange Data Dump（Internet Archive 的 `stackexchange` 合集，按日期发布，XML 文件，通常打包为 7z）。
- 本次实际使用：`bioacoustics.stackexchange.com`，来自 `flymin/stackexchange_20260331` 社区镜像（数据截至 2026-03-31），经 `hf-mirror.com` 下载；来源、SHA-256、文件清单与许可说明见 [docs/data.md](docs/data.md)。本机访问 archive.org / huggingface.co 超时；正式验收如要求 Archive.org 官方原包需另行确认并重新核对。
- 官方 schema 文档：<https://meta.stackexchange.com/questions/2677>（dump 解压目录内也附带 `sede-and-data-dump-schema.md`）。
- 原始数据、解压目录与连接串不进入 Git（见 `.gitignore`）。

## 实现阶段计划结构

```text
stackexchange-db/
├─ docs/        # 需求、ER、数据字典、剖析、性能、安全、报告
├─ sql/         # 005_staging → 010_content → 020_users_review → 030_derived_governance
│               # → 040_indexes → 050_views → 060_procedures → 070_triggers → 080_security
├─ etl/         # import_dump.py（Python + lxml 流式解析，COPY 批量装载）
├─ analysis/    # RQ1–RQ3 分析 SQL
├─ web/         # Flask 只读列表页
├─ tests/       # 行数、约束、安全测试脚本
└─ ai-log/      # AI 贡献台账
```

实现开始后，按《三人具体任务分工方案》中的文件所有权与交接表推进；表、列命名以 A 的数据字典与 ER 为准。
