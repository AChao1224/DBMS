# AI 贡献记录 — C 成员/任务

- 记录人：C 任务分支（`c-deliver`、`c-b6` 已合入 `main`；当前收尾分支 `c-finish`）
- 工具 / 模型：DeepSeek Harness（deepseek-flash）
- 说明：按总体方案附录 B 的模板逐条记录；**以下均为 AI 生成的初稿**，已做自动化本地验证（合成数据），但**尚未经小组成员人工复核**；采纳与最终修改情况由 C / 小组确认后在“人工修改/验证”列更新。

| 日期 | 成员 | 工具/模型 | 任务/问题 | 提示摘要 | 输出去向 | 采纳情况 | 人工修改/验证 | 备注 |
|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | 读取仓库新增评审并开始实现 C 任务、单开分支 | “读一下仓库里的新增文件，然后开始实现 C 的任务”；“做的时候自己单开一个分支方便区别” | 分支 `c-deliver`；`docs/decisions.md` D-001～D-013；`docs/derived_design.md` | 初稿 | 自动化：030 在 PG14.25 合成夹具上执行通过；人工复核待 C 成员 | 依据 `docs/review/plan-alignment-review.md` 的默认口径：22 张基线、005–080 编号、web_ro 方案 A |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | C2 派生与治理层设计 + DDL | “实现 C 任务” | `sql/030_derived_governance_schema.sql`；`docs/derived_design.md` | 初稿 | 自动化：建表/刷新/一致性核对通过（合成数据） | 7 表：tag_stats、tag_cooccurrence、user_activity_summary、analysis_job、analysis_result、import_batch、audit_log；`avg_score` 为生成列 |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | C3 研究问题分析 SQL + 样例结果 | “实现 C 任务” | `analysis/RQ1_tag_cooccurrence.sql`、`RQ2_answer_quality.sql`、`RQ3_user_growth.sql`；`docs/analysis_results.md` | 初稿 | 自动化：以 analyst_ro 在合成夹具上执行成功；结果为合成样例，非真实 dump | 真实结果待数据；RQ 分工（D-006）待确认 |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | C4 安全与隐私设计 / 脚本 / 测试 | “实现 C 任务” | `sql/080_security.sql`；`tests/security_tests.sql`；`docs/security.md` | 初稿 | 自动化：安全测试 5 节全部 PASS（合成数据）；待 PG16 + 正式 B 脚本复跑 | 采用评审方案 A；新增 `v_audit_public`（D-004）；B 过程需 SECURITY DEFINER（D-010） |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | C5 前端只读列表页 | “实现 C 任务” | `web/app.py`、`web/templates/`、`web/static/`、`web/requirements.txt`、`docs/frontend.md` | 初稿 | 自动化：`tests/smoke_web.py` 18 项 PASS（B2 字段修正后；原 20 项见旧记录）；无头 Edge 截图 3 张（合成数据） | 动态对象发现 + 分页；`web_ro` 只读；敏感字段仅通过脱敏视图展示 |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | C1 查找字典与派生输入剖析 | “实现 C 任务” | `tools/profile_c_inputs.py`；`docs/profiling/lookups.md`；`docs/profiling/derived_inputs.md`；`docs/profiling/generated/bioacoustics.stackexchange.com.md` | 初稿 + 真实数据回填 | 自动化：工具在 9 个合成 XML 上冒烟通过；**真实 dump 剖析已完成**（bioacoustics，2026-03-31 社区镜像）；查到 8 核心 XML、无查找表 XML；Tags 为 `<...>` 格式，工具已修复 | 见 `docs/data.md` 与 D-011；原始数据未入 Git |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | C1 真实 dump 获取（用户问“dump 你能解决吗”） | “dump你能解决吗” | `docs/data.md`；`docs/profiling/generated/bioacoustics.stackexchange.com.md`；`tools/profile_c_inputs.py`（Tags 双格式解析、Tags.xml 对账、枚举完整取值） | 已采纳 | 自动化：经 `hf-mirror.com` 下载 1,893,635 字节 7z（SHA-256 `8cfd761b…`）；`py7zr` 解压；真实剖析运行通过；实测 Tags 全为 `<tag1><tag2>` 并修正工具 | archive.org / huggingface.co 在本机不可达；该数据集为社区镜像（非官方 Archive.org 原包），来源与限制已记录；C3/C5 真实入库结果仍待 B 的 ETL |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | 本地验证记录与测试夹具 | “实现 C 任务” | `tests/fixtures/*`；`docs/test-results/c-local-validation.md`、`.log`、`web-smoke-output.txt`；`docs/screenshots/*.png` | 初稿 | 自动化：整套脚本退出码 0；日志与截图已留档 | 合成验收夹具，合并前由 A/B 正式脚本替换 |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | B6 接管：050 视图 / 060 过程 / 070 触发器；080 按真实 users 字段修正 | 用户转发 B 的《B_C剩余任务分配方案_给C.md》并说“继续” | `sql/050_views_query.sql`、`060_procedures.sql`、`070_triggers.sql`；`tests/b6_objects_tests.sql`；`docs/planning/b-c-split.md`；`docs/report/06_views_triggers_procedures.md`、`ppt_slide_08.md`；`080_security.sql`（删除 email_hash/profile_image_url 引用、收回 PUBLIC EXECUTE） | 已采纳（待人工复核） | 自动化：PG14.25 合成夹具上 `run_c_local.sh` 通过；安全测试 5 节、B6 测试 5 节全部 PASS；前端 18 项 PASS；080 修正后夹具/测试同步 | 依据 B2（D-016～D-018）；A 的 010 / B 的 020 仍未落地（D-021）；真实数据与 PG16 复跑待做 |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | 检查仓库更新并完成 C 收尾：真实数据复跑、RQ2 修复、报告/PPT/Word 合稿、两份 Word 分工方案同步 | “检查仓库里的更新内容，把c的任务完成，该改的地方改” | `analysis/RQ2_answer_quality.sql`（NULL 分组修复）；`docs/analysis_results.md`（真实结果）；`docs/test-results/c-real-*`；`docs/report/09–11`；`docs/report/06`、`ppt_slide_08.md`；`build_final_report.py`、`make_final_ppt.py`；`generate_plan_docx.py`、`make_task_plan_docx.py`；最终 Word/PPT；`docs/screenshots/real_*`；`docs/decisions.md` D-029 | 已采纳（自动验证） | 自动化：独立库 `sedb_c_real`（WSL PG14.25，A/B/C 正式脚本 + B4 ETL，bioacoustics 真实数据）上 security 5 节、B6 5 节、RQ1–RQ3、web 18 项全部通过（B6 孤儿注入因真实 FK SKIP）；重新抓取真实页面截图；A 的 `a-sync` 并入本分支；Word/PPT 重新生成并用 PowerPoint 渲染检查 | B6 真实数据复跑关闭；尚余主库 `sedb` 的 G4 导入验收与 PG16 真实库 B6 复跑待小组/B 确认；报告、PPT 与两份 Word 均已更新 |
| 2026-12-31 | C（AI 辅助） | DeepSeek Harness（deepseek-flash） | 全库代码复核并修复发现的问题 | “检查库中代码是否还有错误” | `sql/070_triggers.sql`、`sql/050_views_query.sql`、`sql/080_security.sql`（注释）；`tests/b6_objects_tests.sql`、`tests/smoke_web.py`；`make_figures.py`、`generate_plan_docx.py`、`make_final_ppt.py`；`docs/report/06`、`09`、`11`；`docs/security.md`、`docs/etl.md`、`docs/derived_design.md` | 已采纳（自动验证） | 自动化：在真实数据（PG14.25）与合成夹具上重跑 B6 5 节、安全 5 节、verify、前端冒烟；新增“已采纳回答改 parent/type 被拒”回归；真实数据 8 个被删用户的 `owner_display_name` 回退快照恢复；修复架构图 20/10→15 核心表与计划文档旧口径 | 发现并修复 BR-02 触发器可绕过、`v_question_detail` 丢显示名快照、生成脚本旧表数；`etl_writer` 不能执行全量 ETL 的问题按最小权限设计补文档说明 |

## 人工复核清单（C 成员填写）

- [ ] 是否同意 D-001 / D-003 / D-004 / D-006 / D-010（与 A、B 确认）？
- [ ] `docs/derived_design.md` 的 7 张表字段、刷新口径、`avg_score` 生成列与 B 的实现是否一致？
- [ ] `docs/security.md` 的敏感字段清单是否与真实 `Users.xml` 字段一致（如 `age`）？
- [ ] 是否接受新增 `v_audit_public`（D-004），或改回“不展示审计日志”的口径？
- [ ] `analysis/*.sql` 与三个 RQ 的定义是否一致；是否按 D-006 移交？
- [ ] B6 接管：确认 C 接管 050/060/070 与报告第 6 章/PPT 第 8 页（D-019）；确认 080 删除 `email_hash` / `profile_image_url`（D-016/D-008）；
- [ ] 确认 B6 实现口径（D-020）：`sp_run_analysis` 代表性结果集、`trg_accept_answer_check` 的 ETL 顺序要求、`fn_orphan_report` 17 项检查；
- [ ] 取得真实 dump 后运行 `tools/profile_c_inputs.py` 并回填 C1 文档（已完成一次，换站点/版本时重跑）；
- [ ] 用 A 的正式 010、B 的正式 020/ETL + C 的 050/060/070/080，在 PostgreSQL 16 上重跑 `tests/security_tests.sql`、`tests/b6_objects_tests.sql`、`tests/smoke_web.py` 与 RQ1–RQ3。（C 已在 PG14.25 真实数据复跑；B 的 PG16 真实库完成了 security/RQ/web，B6 为合成夹具；G4 主库待确认）
- [ ] 确认 C 在 `c-finish` 中关闭的旧状态句、D-029（RQ2 `is_accepted` 修复）与最终交付物（Word/PPT/验收）；逐条见 `docs/acceptance.md`。

## 说明

- 本记录只覆盖 C 任务分支中 AI 参与的部分；A/B 的产出与后续人工修改由各自记录；
- 密码 / 连接串不在本文件或仓库中；本地测试口令仅为一次性测试环境所用；
- AI 生成的 SQL/设计仍需按课程要求由小组人工审阅并承担最终责任。
