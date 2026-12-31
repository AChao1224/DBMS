# DBMS — Stack Exchange 数据逆向工程与本地数据库设计

《数据库实践》课程设计（第二大类第 2 题）。目标：对 **Stack Exchange Data Dump** 进行逆向工程，设计并实现一个面向代码分析与数据挖掘的本地关系数据库。

## 当前状态

- 阶段：T6 环境与数据准备完成（bioacoustics 2026-03-31 社区镜像已下载、SHA256 校验、解压）；下一阶段为 T-5 数据剖析。
- 计划规模：**22 张基线**（8 张核心 XML 表 + `post_tag` + `content_license` + 5 张种子化查找表 + 7 张派生/治理表）；审核/公告 5 张作为可选扩展，文件存在时到 27 张。C 的 `c-deliver` 分支已按 22 张基线实现；A 的总体方案 / 生成脚本口径待同步。评审见 [`docs/review/plan-alignment-review.md`](docs/review/plan-alignment-review.md)。
- 协作状态：C 的 `c-deliver` 分支已完成 C1–C5 初版（真实 dump 剖析、`030`/`080`、分析 SQL、前端），尚未合并到 `main`；合并时需处理 `README.md`、`docs/data.md` 等冲突。
- 三人分工：A 建模与需求、B 物理实现与性能、C 数据治理与交付；每人一块领域表组 + 一件跨领域任务。

## T6 环境（2026-12-31）

- 详细环境记录：[`docs/env.md`](docs/env.md)
- 数据版本记录（已下载/校验）：[`docs/data.md`](docs/data.md)
- ETL CLI 骨架：[`etl/import_dump.py`](etl/import_dump.py)
- 运行依赖：[`requirements.txt`](requirements.txt)；文档/图件依赖：[`requirements-dev.txt`](requirements-dev.txt)
- 本地 `.env` 不提交；模板见 [`.env.example`](.env.example)
- PostgreSQL 16.10 便携版已初始化，数据目录 `D:/pgdata/sedb`，端口 5432，空库 `sedb`；`COPY` 与 `psycopg` 连接已验证。
- 当前数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`flymin/stackexchange_20260331`）；压缩包 1.81 MiB，SHA256 已核对，解压后 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`，无查找表/审核公告 XML。
- 该站点约 1.86k 帖子，适合流程验证和 C1 剖析；B5 的性能对比数据量偏小，是否换中等站点或写成“样本案例分析”待小组决定。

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

重新生成文档（需要 Python 3.12+；本机验证为 3.12.10，`python-docx`、`matplotlib`）：

```bash
py make_figures.py
py generate_plan_docx.py
py make_task_plan_docx.py
```

## 数据来源

- Stack Exchange Data Dump（Internet Archive 的 `stackexchange` 合集，按日期发布，XML 文件，通常打包为 7z）。
- 官方 schema 文档：<https://meta.stackexchange.com/questions/2677>。
- 当前实际使用：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像，经 `hf-mirror.com` 下载；来源、SHA256、文件清单与许可说明见 [`docs/data.md`](docs/data.md)。若课程要求必须使用 Archive.org 官方原包，需要重新下载并核对。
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
