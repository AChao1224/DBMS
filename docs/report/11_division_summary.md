# 第 11 章  分工、总结与 AI 贡献声明

- owner：C；任务：C6/C7/C8（交付整合、总结、验收）
- 状态：**交付收尾完成**；仅剩主库 `sedb` 的 G4 最终导入验收与若干小组决策（见 11.7）
- 相关：`docs/planning/b-c-split.md`、`CHANGELOG.md`、`ai-log/summary.md`、`docs/acceptance.md`

## 11.1  三人分工与执行结果

本项目为 3 人组，采用“领域竖切 + 横切职责认领”：每人负责一块领域表组，同时承担跨领域任务；报告与 PPT 由各章作者提交，C 统一格式与合稿。

| 成员 | 领域（基线） | 横切职责 | 实际完成 |
|---|---|---|---|
| A（建模与需求） | 内容域 10 张表 | 需求、逆向剖析、ER、数据字典、010/015 | 需求与 8 条业务规则、3 个 RQ、内容域剖析、ER/规范化论证、010/015、报告 1–4 章、PPT 2–4/6 页；A2 发现 Tags `<a><b>`、`Users.Id=-1`、无 `FavoriteCount` 等关键事实 |
| B（物理实现与性能） | 用户互动域基线 5 张表（+ 可选审核/公告 5 张） | 020、005+ETL、040+性能、B7 重建、报告 5/7/8 与 PPT 5/7 | 020 按真实 Users 字段、005/ETL 导入 28,294 行（post_tag 1,596）、4 组 EXPLAIN、`run_all` 从零重建、报告 5/7/8 与 PPT 5/7；PG16 真实数据全链路与 C 的 B6 合成夹具复跑 |
| C（数据治理与交付） | 派生/治理域 7 张表 + **接管 B6**（视图/过程/触发器） | 030、050/060/070、分析 SQL、安全、前端、真实数据复跑、报告 6/9–11、PPT 8–11、统稿与验收 | C1 真实剖析、030 派生层、3 个 RQ 分析、080 安全角色/脱敏/审计、只读前端、B6 的 4 查询视图 + 4 过程 + 2 业务触发器 + `fn_orphan_report` 与测试、真实数据安全/B6/RQ/前端复跑、最终 Word/PPT/验收/打包 |

**B6 转交记录**：按 B 的《B_C 剩余任务分配方案》，C 接管 B6 的 `050/060/070`、测试、报告第 6 章与 PPT 第 8 页；B 保留 B3/B4/B5/B7/B8，并负责接口确认与 PG16 复跑。转交后全组对象总账为 **6 视图 + 4 过程 + 3 触发器 + 1 函数**。A 的 010/015、B 的 020/005/040/ETL 均已合入，A 的 a-sync 同步了报告 1–4 章的旧状态句；两份 Word 分工方案的 B6 归属与 22/27 表口径已更新并重新生成。

## 11.2  交付物清单

| 交付物 | 内容 / 位置 | 状态 |
|---|---|---|
| 数据库脚本 | `sql/005`–`080`、`run_all.sql`；顺序 `005→010→020→015→030→040→050→060→070→080` | 真实数据全链路通过（PG14.25 C）与 PG16 测试库通过（B） |
| ETL | `etl/import_dump.py`；README、`docs/etl.md` | 真实导入 28,294 行，幂等重跑，防 XXE，失败批次保留 |
| 派生与分析 | `sql/030`、`analysis/RQ1..3.sql`、`docs/analysis_results.md` | 真实数据结果已回填（RQ1 206 标签/1,273 共现对；RQ2 5 桶/采纳对比；RQ3 注册年份与声望/徽章分段） |
| B6 对象 | `sql/050/060/070`；`tests/b6_objects_tests.sql` | 合成夹具与真实数据均 PASS（真实数据孤儿注入因 FK 被拒 SKIP，函数报告 242 条存量孤儿） |
| 安全 | `sql/080_security.sql`、`tests/security_tests.sql`、`docs/security.md` | 5 节 PASS（真实数据 + PG16）；4 个查询视图 + 2 个脱敏视图；5 个 NOLOGIN 角色 |
| 前端 | `web/`、`tests/smoke_web.py`、`docs/frontend.md` | 18 项 PASS；真实数据可见 26 个对象，`users`/`audit_log` 基表 404 |
| 报告 | `docs/report/01..11.md`；最终 Word `StackExchange逆向工程与本地数据库设计报告.docx` | 11 章合稿；C 统稿 |
| PPT | `docs/report/ppt_slide_*.md`、A 的页面稿；最终 `StackExchange项目_答辩演示.pptx` | 12 页；A 2–4/6、B 5/7、C 8–11 |
| 分工方案 | `StackExchange逆向工程与本地数据库设计方案.docx`、`StackExchange项目_三人具体任务分工方案.docx` 及生成脚本 | 已更新 B6 归 C、22 张基线 + 5 可选（27）并重新生成 |
| AI 贡献 | `ai-log/A.md`、`B.md`、`C.md`、`summary.md` | 汇总见 11.6 |
| 验收与交付 | `docs/acceptance.md`、`CHANGELOG.md`、`README.md`、源代码包 zip | 验收逐项有证据；zip 排除原始数据、`.venv`、`.git`、口令 |

## 11.3  关键设计结果回顾

1. **表数口径**：以实际 dump 为准，8 核心 XML 表 + `post_tag` + `content_license` + 5 张种子查找表 + 7 张派生/治理表 = **22 张基线**；审核/公告 5 张因无 XML 不建空表，有文件时到 27 张。
2. **数据发现**：Tags 为 `<tag1><tag2>`（ETL 同时兼容 `|`），Users 无 `email_hash`/`profile_image_url`/`age`、有 `Id=-1` 哨兵，`Votes.UserId` 仅 8 行有值，`votes.post_id` 有 242 个历史孤儿。
3. **完整性策略**：自引用可延迟 FK、采纳同题触发器、标签大小写敏感 UK、`RevisionGUID` 不建 UK、`votes.post_id` 保留并建 NOT VALID FK + 孤儿报告；`Tags` 多值拆到 `post_tag`。
4. **派生层**：`tag_stats`/`tag_cooccurrence`/`user_activity_summary` 全量重算、过程幂等；`avg_score` 为生成列；`sp_run_analysis` 落库任务/结果/失败状态；`fn_orphan_report` 17 项孤儿检查。
5. **安全与展示**：5 角色最小权限、`PUBLIC` 默认权限收回、2 个脱敏视图、审计不记值；前端动态发现当前账号可读对象，数据边界由数据库授权决定。
6. **性能**：B5 在真实数据上做了 4 组 EXPLAIN（Q2–Q4 从 Seq Scan 变为 Index/Bitmap/Index Only Scan），索引总数 53（含 PK/UK/C 的局部索引/B 的 19 个）；站点仅 1.86k 帖子，结论按“小规模样本验证”表述。

## 11.4  验证矩阵

| 验证项 | C（WSL PG14.25，`sedb_c_real`，真实数据 + 正式 A/B/C 脚本 + B4 ETL） | B（Windows PG16.10，测试库） |
|---|---|---|
| 建库 `run_all` | exit 0 | `sedb_b4_test`/`sedb_rebuild_test` 通过 |
| 真实导入 28,294 行 / post_tag 1,596 | 通过（1.48s） | 通过（1.42–2.42s） |
| `verify_counts` / `verify_constraints` | ALL PASSED | ALL PASSED |
| `tests/security_tests.sql` | 5 节 PASS | 5 节 PASS |
| `tests/b6_objects_tests.sql` | 5 节 PASS（SKIP 孤儿注入，FK 阻止） | 5 节 PASS（合成夹具，`sedb_c_test`） |
| RQ1–RQ3 | 执行成功并出真实结果 | 执行成功 |
| `tests/smoke_web.py` | 18 项 PASS | 18 项 PASS |
| 前端真实对象数 | 26 | 26 |

补充说明：C 在真实数据上完成了 B6 对象测试（此前唯一缺口）；B 在 PG16 真实库上完成 B4/security/RQ/web，并在 PG16 合成夹具上复跑 B6。**尚未完成**：把真实数据最终导入空主库 `sedb`（PG16）并做 G4 最终验收；B6 的真实数据版本未在 PG16 真实库上单独再跑一次。两者均由 B/小组确认，属于环境与流程收尾，不是代码缺口。

## 11.5  工作过程中的关键修正

| 问题 | 暴露方式 | 处理 |
|---|---|---|
| `v_question_detail` 引用不存在的 `posts.favorite_count` | A 的 010 与 B6 接口核对（A 复核） | C/B 删除该列，视图按真实列重建（D-028） |
| `080` 审计触发器引用不存在的 `users.email_hash`/`profile_image_url` | B2 真实字段剖析（D-016） | 删除引用，审计列改为真实存在的 4 列，测试与夹具同步 |
| 审核/公告 5 张表与查找 XML 缺失 | C1/B2/A2 剖析 | 22 张基线，不建空表；查找表种子化并覆盖实际值 |
| `votes.post_id` 242 个孤儿 | B2 剖析（D-018） | 保留 + NOT VALID FK + `fn_orphan_report` 报告 |
| ETL 重跑被历史孤儿阻断 | B4 真实导入 | 重载前 DROP，导入后以 NOT VALID 重建；失败批次保留 |
| RQ2 `is_accepted` 产生 NULL 组 | C 真实数据复跑 | 改用 `q.accepted_answer_id IS NOT NULL AND a.id = ...`，重跑为 false=1,001/true=227（D-029） |
| 报告 1–4 章的“B 的 020 未合入/待 B4”旧句 | 仓库检查 | A 的 `a-sync` 5 个提交已并入 C 的 `c-finish` |
| 固定期望测试只在合成夹具跑 | C 的真实数据复跑 | B6 5 节真实数据 PASS；孤儿注入 SKIP 已有解释与日志 |
| BR-02 触发器可被“移动已采纳回答 / 改回答类型”绕过 | 代码复核（构造事务复现：问题 1412 的采纳回答被移到问题 236 后仍成功） | 扩展触发事件到 `accepted_answer_id, parent_id, post_type_id`，在函数中拒绝破坏既有采纳关系的改动；新增回归用例（真实数据 + 夹具通过） |
| `v_question_detail` 对被删用户丢失显示名快照（真实数据 8 个问题） | 代码复核与真实库查询 | 显示名改为 `COALESCE(users.display_name, posts.owner_display_name)`；真实库验证 8 个问题的快照恢复 |
| 计划配图仍写“核心库 20 张 + 用户互动与审核域 10 张” | 生成脚本复核 | `make_figures.py` 改为 15 核心（10 + 5，另 5 张可选）；重新生成配图与 Word 方案；修正剩余“20 张表”措辞 |

## 11.6  AI 贡献声明

本项目在需求梳理、代码编写、测试执行、文档与幻灯片的生成/校对中使用了 AI 编程代理（DeepSeek Harness，模型 `deepseek-flash`）。三位成员的逐条记录见 `ai-log/A.md`、`ai-log/B.md`、`ai-log/C.md`，汇总见 `ai-log/summary.md`。统计（截至 `c-finish`）：A 9 条、B 9 条、C 11 条（含收尾后的代码复核）。

| 成员 | AI 参与的主要工作 | 采纳与人工/自动核验 |
|---|---|---|
| A | 任务书解读与范围、内容域剖析脚本、需求/ER/数据字典/010/015、对 C 的 B6 与 080 的接口复核 | 输出作为初稿/部分采纳；真实数据剖析与 PG16 建库/约束负例已执行；B/C 评审意见与决策队列保留 |
| B | 环境与数据获取、B2 剖析、020/005/ETL、040/性能、B7 重建、B8 报告/PPT、合并 A/C 分支并对 C 的 B6 做 PG16 复跑 | 真实导入、重跑不翻倍、EXPLAIN、重建与测试均已本地验证；B2 结论进入 D-016–D-018 |
| C | C1 真实剖析、030、RQ1–3、080 安全、前端、B6 接管（050/060/070/测试）、真实数据全链路复跑、C6/C7/C8 统稿与 Word/PPT、收尾后的代码复核 | 合成夹具 + 真实数据自动测试通过；人工发现的接口冲突、真实字段差异、RQ2 逻辑缺陷、BR-02 触发器绕过与视图快照丢失均落实到代码/测试/文档 |

AI 不是最终责任人：所有结论须由小组人工复核并签字。AI 生成内容中与事实不符的部分（如旧文档的 `email_hash`、`favorite_count`、仅 `|` 标签格式）已通过真实数据剖析、接口核对和真实复跑被发现并修正；需要教师或组员确认的事项保留在 11.7。

## 11.7  未决事项与已知限制

1. **G4 主库最终导入验收**：空主库 `sedb`（B 的 PG16.10）尚未导入真实数据；C 的 `sedb_c_real` 与 B 的 `sedb_b4_test` 均为独立测试库。主库是否导入真实数据、由谁执行需小组/教师确认。
2. **B6 的 PG16 真实库复跑**：C 已完成 PG14.25 真实数据 B6 5 节；B 已完成 PG16 真实数据 security/RQ/web 与 PG16 合成夹具 B6。建议在 PG16 真实库上再跑一次 `tests/b6_objects_tests.sql`，时间成本很低。
3. **D-006（RQ 分工）**：C 已实现并跑通 RQ1–RQ3；是否把 RQ1/RQ2 移交 A/B 仍待小组确认。
4. **D-015（数据版本）**：当前为社区镜像 bioacoustics（2026-03-31，数据最晚活动有 2026-04-20 的小异常）；是否换官方 Archive.org 原包或中等站点待确认。换包会改变 RQ3 的 `Votes.UserId` 稀疏程度与孤儿数，需重跑 A2/B2/C1 与 080 列清单。
5. **D-018（242 个孤儿）**：当前保留 + NOT VALID FK；是否清理/隔离后 VALIDATE 由 A/B 决定。
6. **站点规模**：约 1.86k 帖子、3.87k 用户，性能与 RQ 结论只适用于该样本，不能外推大型站点。
7. **`Votes.UserId` 仅 8 行有值**：RQ3 的投票行为指标很弱，本报告只作限制说明，不据此下结论。
8. **人工复核**：`ai-log/` 中的“人工复核清单”仍需对应成员勾选；C 已在 `docs/reviews.md` §4 补接口核对结论，**B 对 requirements/ER 的逐条正式签收仍待 B 本人补**；本报告不代替组员签字。
9. **`close_reason_types` 去留**：当前保留在 22 张基线中；若删除则基线 21（仍 ≥20），需同步 README/报告/验收（D-001）。
10. **`sp_run_analysis` 的结果集范围**：只保存每种 RQ 的代表性结果集；完整分析由 `analysis/RQ*.sql` 执行。

## 11.8  结论

项目完成了从 Stack Exchange Data Dump 逆向往本地关系数据库的完整链路：以实际数据为依据确定 22 张基线表（+5 可选）、完成需求/ER/逻辑/物理设计与规范化论证，实现可重复的 ETL、派生层、分析 SQL、视图/过程/触发器、最小权限安全方案与只读前端，并在真实 bioacoustics 数据上完成 PG14.25 与 PG16.10 两套环境的多轮验证。课程要求下的核心交付（数据库设计与实现、测试证据、报告、PPT、AI 声明）已齐备；剩余事项集中在主库 G4 导入、数据版本与少量小组决策，均已明确记录、可追踪。
