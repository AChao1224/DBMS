# DBMS — Stack Exchange 数据逆向工程与本地数据库设计

《数据库实践》课程设计（第二大类第 2 题）。目标：对 **Stack Exchange Data Dump** 进行逆向工程，设计并实现一个面向代码分析与数据挖掘的本地关系数据库。

## 当前状态

- 阶段：方案设计完成，待进入实现（需求 → ER → 逻辑/物理设计 → ETL → 优化 → 安全 → 前端 → 报告）。
- 计划规模：**27 张表**（内容域 10 + 用户互动与审核域 10 + 派生与治理域 7）；若审核/公告类文件缺失则为 22 张，仍满足 ≥ 20 张要求。
- 三人分工：A 建模与需求、B 物理实现与性能、C 数据治理与交付；每人一块领域表组 + 一件跨领域任务。

## 当前文档与脚本

| 路径 | 说明 |
|---|---|
| `StackExchange逆向工程与本地数据库设计方案.docx` | 总体设计方案：题目理解、验收对照、数据准备、需求分析、技术路线、ER 与表设计、索引/触发器/存储过程与安全、分工、进度与风险、附录 |
| `StackExchange项目_三人具体任务分工方案.docx` | 分工落地手册：A/B/C 任务表、交接表与接口、六周周计划、验收对照、打印清单、命令速查 |
| [`docs/review/plan-alignment-review.md`](docs/review/plan-alignment-review.md) | 开工前评审意见：表数基线、脚本编号、web_ro 权限、对象总账、孤儿策略等待确认事项 |
| `generate_plan_docx.py` | 生成总体设计方案 Word |
| `make_task_plan_docx.py` | 生成三人具体任务分工方案 Word |
| `make_figures.py` | 生成总体方案中的技术架构图与核心 ER 简图 |
| `figures/` | 方案配图（`fig_architecture.png`、`fig_er_core.png`） |

重新生成文档（需要 Python 3.13，`python-docx`、`matplotlib`）：

```bash
py make_figures.py
py generate_plan_docx.py
py make_task_plan_docx.py
```

## 数据来源

- Stack Exchange Data Dump（Internet Archive 的 `stackexchange` 合集，按日期发布，XML 文件，通常打包为 7z）。
- 官方 schema 文档：<https://meta.stackexchange.com/questions/2677>。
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
