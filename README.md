# DBMS — Stack Exchange 数据逆向工程与本地数据库设计

《数据库实践》课程设计（第二大类第 2 题）。目标：对 **Stack Exchange Data Dump** 进行逆向工程，设计并实现一个面向代码分析与数据挖掘的本地关系数据库。

## 当前状态

- 阶段：C 任务的实现已在分支 `c-deliver` 落地（派生与治理层、安全、前端、分析 SQL）；C1 已用真实 dump（bioacoustics，2026-03-31 社区镜像）完成剖析；A/B 侧与总体文档口径待合入。
- 计划规模：**22 张基线**（评审建议，待小组确认）：内容域 10 + 用户互动域 5 + 派生与治理域 7；审核/公告文件存在时可扩展为 27 张（见 `docs/review/plan-alignment-review.md` 与 `docs/decisions.md`）。
- 三人分工：A 建模与需求、B 物理实现与性能、C 数据治理与交付；每人一块领域表组 + 一件跨领域任务。

## 当前文档与脚本

| 路径 | 说明 |
|---|---|
| `StackExchange逆向工程与本地数据库设计方案.docx` | 总体设计方案：题目理解、验收对照、数据准备、需求分析、技术路线、ER 与表设计、索引/触发器/存储过程与安全、分工、进度与风险、附录 |
| `StackExchange项目_三人具体任务分工方案.docx` | 分工落地手册：A/B/C 任务表、交接表与接口、六周周计划、验收对照、打印清单、命令速查 |
| [`docs/review/plan-alignment-review.md`](docs/review/plan-alignment-review.md) | 开工前评审意见：表数基线、脚本编号、web_ro 权限、对象总账、孤儿策略等待确认事项 |
| [`CHANGELOG.md`](CHANGELOG.md) | 更新日志：按分支 / 日期记录仓库的重要新增、变更、修复与待办 |
| `generate_plan_docx.py` | 生成总体设计方案 Word |
| `make_task_plan_docx.py` | 生成三人具体任务分工方案 Word |
| `make_figures.py` | 生成总体方案中的技术架构图与核心 ER 简图 |
| `figures/` | 方案配图（`fig_architecture.png`、`fig_er_core.png`） |

## C 分支实现（`c-deliver`，按评审建议的默认口径）

| 任务 | 实现 / 文档 | 状态 |
|---|---|---|
| C1 剖析 | `tools/profile_c_inputs.py`；[docs/profiling/lookups.md](docs/profiling/lookups.md)、[derived_inputs.md](docs/profiling/derived_inputs.md)；[真实报告](docs/profiling/generated/bioacoustics.stackexchange.com.md) | **已完成真实站点剖析**（bioacoustics，2026-03-31 社区镜像；8 核心 XML、无查找表/审核文件、Tags 为 `<tag1><tag2>`）；见 [docs/data.md](docs/data.md) |
| C2 派生层 | [docs/derived_design.md](docs/derived_design.md)；`sql/030_derived_governance_schema.sql` | 已实现并本地验证（合成数据） |
| C3 分析 SQL | `analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`；[docs/analysis_results.md](docs/analysis_results.md) | SQL 已实现；样例为合成数据 |
| C4 安全 | [docs/security.md](docs/security.md)；`sql/080_security.sql`；`tests/security_tests.sql` | 已实现并本地验证 |
| C5 前端 | [docs/frontend.md](docs/frontend.md)；`web/`；`docs/screenshots/` | 已实现并本地验证 |
| 决策与验证 | [docs/decisions.md](docs/decisions.md)；[docs/test-results/c-local-validation.md](docs/test-results/c-local-validation.md)；`tests/fixtures/` | 待小组确认 / 与 A/B 正式脚本联调 |

本地合成验证：`bash tests/fixtures/run_c_local.sh sedb_test`（**会清空测试库 public schema，仅用于一次性测试库**）；前端 `python tests/smoke_web.py`。说明见 `tests/fixtures/README.md`。

重新生成文档（需要 Python 3.13，`python-docx`、`matplotlib`）：

```bash
py make_figures.py
py generate_plan_docx.py
py make_task_plan_docx.py
```

## 数据来源

- Stack Exchange Data Dump（Internet Archive 的 `stackexchange` 合集，按日期发布，XML 文件，通常打包为 7z）。
- 本次实际用于 C1 的真实数据：`bioacoustics.stackexchange.com`，来自 `flymin/stackexchange_20260331` 社区镜像（数据截至 2026-03-31），经 `hf-mirror.com` 下载；来源、SHA-256、文件清单与许可说明见 [docs/data.md](docs/data.md)。本机无法访问 archive.org / huggingface.co，正式验收如要求官方原包需另行确认。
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
