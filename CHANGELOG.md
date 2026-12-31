# 更新日志（CHANGELOG）

本文件记录仓库层面的重要更新。完整差异见 Git 提交记录（`git log`），逐条设计决策见 [`docs/decisions.md`](docs/decisions.md)，测试证据见 [`docs/test-results/`](docs/test-results/)。

维护约定：每次提交 / 合并后在**顶部**新增对应分支 / 日期的条目，注明类型（新增 / 变更 / 修复 / 文档 / 数据）与提交短哈希；不要只写“update”。

## 2026-12-31 — `c-deliver`（C 任务实现，未合入 `main`）

包含提交：`1c5f4c1`（C 任务实现）、`a552696`（真实 dump 剖析与 Tags 格式适配），以及本次更新日志提交。

### 新增

- **C2 派生与治理层**：`sql/030_derived_governance_schema.sql`（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`、`analysis_job`、`analysis_result`、`import_batch`、`audit_log` 共 7 张表，含生成列 `avg_score`、约束与局部索引）；设计说明 `docs/derived_design.md`。
- **C4 安全与隐私**：`sql/080_security.sql`（5 个角色、最小权限、`v_users_public`、`v_audit_public`、`trg_users_audit`、过程授权）；测试 `tests/security_tests.sql`；设计说明 `docs/security.md`。
- **C3 分析 SQL**：`analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`；样例结果 `docs/analysis_results.md`。
- **C5 前端**：`web/`（Flask 只读列表页：动态对象发现、权限过滤、分页、参数化）；`tests/smoke_web.py`；`docs/frontend.md`；3 张页面截图 `docs/screenshots/`。
- **C1 剖析工具**：`tools/profile_c_inputs.py`；`docs/profiling/lookups.md`、`derived_inputs.md`。
- **测试夹具与验证记录**：`tests/fixtures/`（合成夹具、B 侧占位对象、一键脚本）；`docs/test-results/`（安全 / RQ 输出、前端冒烟输出、工具冒烟日志）。
- **真实数据记录与剖析**：`docs/data.md`（来源、版本、SHA-256、文件清单、许可）；`docs/profiling/generated/bioacoustics.stackexchange.com.md`。
- **决策记录**：`docs/decisions.md` D-001～D-015（22 张基线、`web_ro` 方案 A、新增 `v_audit_public`、Tags 编码差异、数据来源等）。
- **AI 贡献台账**：`ai-log/C.md`（按总体方案附录模板逐条记录）。

### 变更

- **README**：补充当前状态（22 张基线待确认）、C 分支实现清单与链接；本次加入更新日志入口。
- **`.gitattributes`**：增加 `*.sh text eol=lf`，避免 WSL/Linux 执行脚本时受 CRLF 影响。
- **`tools/profile_c_inputs.py`**：支持 `<tag1><tag2>` 与 `tag1|tag2` 两种 Tags 编码；加入 `Tags.xml` 的标签名 / Count 对账；查找表缺失时输出完整实际枚举取值；同步更新报告说明。
- **`tests/security_tests.sql`**：覆盖静态权限矩阵、脱敏视图列检查、`web_ro` 实际拒绝访问、审计触发器（敏感更新写日志、非敏感更新不写）。

### 修复

- **C1 Tags 解析缺陷**：2026-03-31 社区版 dump 的 `Posts.Tags` 实际为 `<tag1><tag2>`，旧解析只按 `|` 拆分导致整串标签被当成一个标签；已在 `a552696` 修复，并保留旧格式兼容。
- **文档计数笔误**：`docs/derived_design.md` 的合成夹具样例计数由“4 个回答”更正为“5 个回答”。

### 数据 / 主要发现

- 实际获取的真实 dump：`bioacoustics.stackexchange.com`（`flymin/stackexchange_20260331` 社区镜像，数据截至 2026-03-31），经 `hf-mirror.com` 下载；1,893,635 字节，SHA-256 `8cfd761b903981f755742539352c53d401e4b30be177c96ba37f083b83557000`；原始数据在本地 `data/`，不入 Git。
- 8 个核心 XML：Posts 1,859（问题 583 / 回答 1,228 / 其他类型 48）、Users 3,874、Comments 1,700、Votes 11,069、Badges 4,786、PostHistory 4,688、PostLinks 112、Tags 206；另附 `license.txt` 与 `sede-and-data-dump-schema.md`。
- 查找表 / 审核公告类 XML 全部缺失 → 证实评审的 22 张基线口径；查找表需 A/B 用官方 schema 名称 + 实际枚举值种子化；审核公告 5 张表不建。
- `Posts.Tags` 全部为 `<t1><t2>` 格式（583/583 帖）；标签标记 1,596 个、不同标签 206 个；`Tags.xml` 与 Posts 拆分结果双向一致，`Tags.Count` 全部一致。
- `ContentLicense`：三文件均为 CC BY-SA 4.0；PostHistory 有 192 行缺该属性。
- 该数据集为社区镜像，非官方 Archive.org 原包；archive.org / huggingface.co 在本机不可达。来源与限制见 `docs/data.md` 与 D-015。

### 已知限制 / 待办

- A/B 侧正式 `010/020/050/060/070` 尚未合入；C 的本地验证使用占位夹具（合成数据），不是真实入库结果。
- C3 的真实 RQ 结果、C5 的真实页面数据待 B 的 ETL 将 bioacoustics 数据导入 A/B 正式表结构后重跑；本地 PG 为 14.25，合并前需在 PostgreSQL 16 复跑。
- 两份 Word 方案 / 生成脚本中仍保留“27 张表”的旧口径；按评审建议更新为 22 张基线需 A/B 确认后统一修改（不要直接改 docx）。
- 是否必须使用官方 Archive.org 原包、以及最终采用哪个站点，需小组 / 教师确认。

## 2026-12-31 — `main`

- **`d51fa5c` 文档**：新增 [`docs/review/plan-alignment-review.md`](docs/review/plan-alignment-review.md)（开工前评审：表数基线、脚本编号、`web_ro` 权限、对象总账、孤儿策略等），并在 README 的文档表加入链接。
- **`b06820e` 文档**：新增两份课程设计 Word 方案（总体设计方案、三人具体任务分工方案）、生成脚本（`generate_plan_docx.py`、`make_task_plan_docx.py`、`make_figures.py`）、配图 `figures/`、`README.md`、`.gitignore`、`.gitattributes`。
- **`8125745` 初始化**：仓库初始提交（仅 `README.md`）。
