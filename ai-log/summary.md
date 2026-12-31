# AI 贡献汇总（ai-log/summary.md）

- 汇总人：C（任务 C6/C7，交付整合）
- 日期：2026-12-31
- 工具 / 模型：DeepSeek Harness 编程代理，模型 `deepseek-flash`
- 原始台账：`ai-log/A.md`（A，9 条）、`ai-log/B.md`（B，9 条）、`ai-log/C.md`（C，11 条）
- 状态：**汇总完成**；AI 不是最终签字人，逐条人工复核清单仍保留在各分册中

## 1  记录口径

每条记录包含：日期、成员、工具/模型、任务/问题、提示摘要、输出去向、采纳情况、人工修改/自动验证、备注。原始记录中没有写入密码、连接串或 SSH 私钥；测试口令只存在于本机测试环境。

本项目 AI 参与的方式主要是：生成初稿（需求、DDL、ETL、测试、报告与幻灯片）、执行本地自动验证（PostgreSQL 与前端冒烟）、根据真实数据与接口复核结果修正。AI 输出均不直接等同于最终结论；本汇总单列已经自动验证的事实与仍需人工确认的决策。

## 2  三人 AI 贡献概览

| 成员 | 条目数 | 主要任务 | 主要去向 | 采纳与验证 |
|---|---:|---|---|---|
| A（建模与需求） | 9 | 任务书解读、A2 内容域剖析、需求/ER/数据字典、010/015、评审 C 的 030/080/B6、A9 交接 | `docs/requirements.md`、`docs/profiling/content.md`、`docs/er_model.*`、`docs/data_dictionary*.md`、`sql/010`、`sql/015`、`docs/reviews.md`、`docs/decisions.md` D-022–D-028、报告 1–4 章 | A 的输出作为初稿/部分采纳；A 在真实数据上完成内容域剖析、PG16 空库建表与 12 个约束负例；A 对 C 的 080/B6 接口复核发现 `favorite_count` 与用户列冲突；B/C 复核意见保留 |
| B（物理实现与性能） | 9 | T6 环境与数据获取、B2 剖析、B3/B4/B5/B7/B8、合并 A/C 分支、对 C 的 B6 做 PG16 合成夹具复跑 | `sql/005`、`020`、`040`、`run_all.sql`、`etl/import_dump.py`、`docs/profiling/user_interaction.md`、`docs/etl.md`、`docs/performance.md`、`docs/rebuild_log.md`、报告 5/7/8 章、PPT 5/7 页 | 真实导入 28,294 行（0 拒收，post_tag 1,596）、幂等重跑、4 组 EXPLAIN、`sedb_rebuild_test` 从零重建、PG16 真实数据 security/RQ/web 通过；B6 合成夹具 5 节通过；B2 结论进入 D-016–D-018 |
| C（数据治理与交付） | 11 | C1 剖析、C2 派生层、C3 分析、C4 安全、C5 前端、B6 接管、真实数据全链路复跑、C6/C7/C8 收尾、Word/PPT 合稿与 Word 分工方案更新、代码复核与缺陷修复 | `sql/030`、`050`、`060`、`070`、`080`、`analysis/RQ*.sql`、`web/`、`tests/security_tests.sql`、`tests/b6_objects_tests.sql`、报告 6 章与 9–11 章、PPT 8–11 页、最终 Word/PPT、`docs/acceptance.md`、`ai-log/summary.md` | 合成夹具与真实 bioacoustics（独立库 `sedb_c_real`，PG14.25）上安全 5 节、B6 5 节（真实数据孤儿注入 SKIP）、RQ1–RQ3、web 18 项通过；真实结果已回填 `docs/analysis_results.md`；修复 RQ2 NULL 分组（D-029）；完成真实页面截图 |

## 3  AI 输出被否决或修正的典型例子

这些例子说明“AI 初稿必须被核验”，也是本项目 AI 贡献声明中最重要的部分：

| 问题 | 谁发现 / 怎么发现 | 最终处理 | 依据 |
|---|---|---|---|
| `v_question_detail` 引用 `posts.favorite_count`，但真实 Posts 没有该属性 | A 对 C 的 B6 与 A 的 010 做接口复核；B 的 005/B6 联调 | 删除该列，视图使用真实列；夹具同步 | D-023、D-028 |
| 080 审计触发器引用 `users.email_hash`、`profile_image_url`，真实 Users 无这两列 | B2 真实字段剖析（D-016）；A 复核 | 删除引用，仅审计 `about_me/location/website_url/last_access_date` | D-008、D-016 |
| 旧文档/工具按 `a|b` 拆 Tags，真实数据全是 `<a><b>` | C1/A2 真实数据剖析 | ETL 与 C1 工具兼容两种格式；583/583 正确拆分 | D-014 |
| 预想为 27 张表，但查找/审核 XML 全缺失 | C1/B2/A2 实际文件清单 | 改为 22 张基线（+5 可选），不建空表；Word/README/报告同步 | D-001 |
| `votes.post_id` 242 个历史孤儿，普通 FK 导入失败 | B2 剖析、B4 真实导入 | 保留全部票 + `fk_votes_post` NOT VALID + `fn_orphan_report` | D-018 |
| RQ2 `is_accepted` 出现 NULL 分组，三组与回答总数不符 | C 在真实数据复跑（合成夹具未覆盖） | 显式处理“未采纳问题”，修复后 `false=1,001`、`true=227` 两组 | D-029 |
| B6 的固定期望测试只在合成夹具通过 | C 在真实数据上复跑 | B6 5 节真实数据 PASS；唯一 SKIP 是 FK 阻止孤儿注入，函数已报告 242 条存量 | `c-real-b6.log`、`c-real-data-validation.md` |
| RQ3 的投票行为指标很弱 | B2 发现 `Votes.UserId` 仅 8 行有值 | 报告限制中说明，改用徽章/发帖等主指标 | D-017 |

## 4  验证状态与剩余人工决策

### 已自动验证（截至 `c-finish`）

- 合成夹具：`run_c_local.sh` 全流程、安全 5 节、B6 5 节、RQ1–RQ3、前端 18 项；
- 真实数据（C，WSL PG14.25 独立库 `sedb_c_real`）：A/B/C 正式建库脚本、B4 ETL 导入 28,294 行、security 5 节、B6 5 节、RQ1–RQ3、前端 18 项、`verify_counts/constraints`；
- 真实数据（B，Windows PG16.10 `sedb_b4_test` / `sedb_rebuild_test`）：建库、导入、security、RQ、web、从零重建；B6 在 PG16 合成夹具 `sedb_c_test` 通过；
- 文档与展示：最终 Word 报告 42 页、12 页 PPT 经 PowerPoint 渲染检查、两份 Word 分工方案由脚本重新生成。
- 收尾代码复核：真实库与合成夹具重跑 security/B6/verify/RQ/web；BR-02 触发器加固后新增“已采纳回答改 parent/type 被拒”回归通过；`v_question_detail` 回退快照后 8 个被删用户显示名恢复；前端 HTML 转义断言改为基于真实单元格。

### 仍需人工确认

1. 空主库 `sedb` 的 G4 最终导入验收（PG16，由 B/小组决定）；
2. 是否在 PG16 真实库上再跑一遍 `tests/b6_objects_tests.sql`；
3. D-006（RQ1/RQ2 是否移交 A/B）、D-015（是否换官方包/中等站点）、D-018（242 孤儿是否清理后 VALIDATE）、`close_reason_types` 去留；
4. 各成员 `ai-log/*.md` 末尾的“人工复核清单”签字；
5. 报告/PPT 中 A、B 所写章节与最终统稿的确认；B8 等的初稿均为历史版本，C 仅统一格式与状态、不改写事实结论。

## 5  结论

AI 在本项目中承担了“高产出初稿 + 自动化验证 + 反复修订”的角色，而不是替代组员做最终判断。三位成员的原始台账逐条记录了提示、去向与采纳情况；被真实数据和接口复核推翻的设计（如 `favorite_count`、`email_hash`、27 表假设）都留下了修正记录。课程要求的 AI 贡献披露可引用本文件与各分册。
