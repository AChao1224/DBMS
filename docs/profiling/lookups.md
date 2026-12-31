# C1 剖析：查找字典（查找表 / 枚举）

- owner：C
- 对应任务：C1（查找字典与派生输入剖析）
- 工具：`tools/profile_c_inputs.py`
- 状态：**方法、工具、判定口径已完成；真实 dump 的计数待补**（D-011）
- 依据：`docs/review/plan-alignment-review.md` §1、§6；`docs/decisions.md` D-001 / D-011

## 0  结论摘要与阻塞说明

- 本次执行环境（2026-12-31）**没有可用的 Stack Exchange dump**：仓库与本机目录均无站点 XML；Archive.org 在本地环境连接超时，无法下载站点 7z。
- 评审提示：公开 dump 每个站点通常只有 8 个核心 XML（`Badges`、`Comments`、`PostHistory`、`PostLinks`、`Posts`、`Tags`、`Users`、`Votes`），查找表与审核/公告类文件通常不是独立文件；**以实际解压清单为准**，不能把 SEDE 全量 schema 当 dump 文件清单。
- 为避免“编造剖析数字”，本文先给出可执行的剖析工具与判定口径；真实数据到位后运行工具生成报告并回填本文件，同时更新 D-011 状态。合成样例仅用于验证工具可用，不能作为真实结论。

## 1  要回答的问题

| 编号 | 问题 | 工具输出位置 | 后续动作 |
|---|---|---|---|
| Q1 | 站点目录里实际有哪些 XML？8 个核心文件是否齐全？ | 报告 §1 文件清单 | 缺失核心文件 → 通知 A/B 缩减表范围；更新 D-001 |
| Q2 | 查找表文件是否存在？行数、字段、ID→Name、重复 ID、缺 Name？ | 报告 §2 | 存在的查找表直接可用；缺失的交给 A/B 种子化 / 决定是否保留 |
| Q3 | 核心文件中的枚举值是否都能在查找表中找到？ | 报告 §3 对账表 | “用到但无定义”的值：核对官方 schema；必要时补种子或记录异常 |
| Q4 | 查找表中是否有从未出现的值？ | 报告 §3 | 说明来源（历史值 / 保留枚举），不视为错误 |
| Q5 | `CloseReasonTypes` 是否有独立来源？ | 报告 §2 | 无直接引用列时作为字典保留（评审 §6） |

## 2  工具与运行

`tools/profile_c_inputs.py` 只读 XML、不连接数据库、仅用 Python 标准库（在 Python 3.13 自测通过）。

```bash
# 输入必须是“解压后的站点目录”；不处理 7z
python tools/profile_c_inputs.py \
  --site-dir D:\data\emacs.stackexchange.com \
  --top 20 \
  --out docs/profiling/generated/emacs.md
```

若只有 7z 压缩包，先用 `7z l <site>.7z` 看文件清单（或解压后 `ls <site>/*.xml`），确认评审 §1 的关键文件是否存在：`PostNotices.xml`、`PostNoticeTypes.xml`、`ReviewTasks.xml`、`ReviewTaskTypes.xml`、`ReviewTaskResults.xml`、`CloseReasonTypes.xml` 等。

工具检查的查找表：`PostTypes.xml`、`LinkTypes.xml`、`HistoryTypes.xml`、`VoteTypes.xml`、`CloseReasonTypes.xml`、`PostNoticeTypes.xml`、`ReviewTaskTypes.xml`；
检查的枚举来源：`Posts.PostTypeId`、`PostHistory.PostHistoryTypeId`、`PostLinks.LinkTypeId`、`Votes.VoteTypeId`、`PostNotices.PostNoticeTypeId`、`ReviewTasks.ReviewTaskTypeId`。

## 3  判定口径

| 检查 | 正常 | 异常 / 处理 |
|---|---|---|
| 核心 8 文件 | 全部存在 | 缺失 → 通知 A/B；对应表不建或按实际扣减，并在 `docs/decisions.md` 记录 |
| 查找表文件 | 存在且行数 > 0、无重复 ID、Name 非空 | 缺失 → 按评审：由核心枚举值 + 官方 schema 种子化；重复/缺名 → 写入数据质量报告 |
| 枚举对账 | 用到值 ⊆ 查找表 ID | 出现未定义值 → 记录次数与来源文件，交 A/B 核对官方 schema；不要静默丢弃 |
| 查找表未使用值 | 可为空 | 记录但通常不视为错误（历史值 / 保留枚举） |
| `CloseReasonTypes` | 文件存在或明确缺失 | 无引用列时作为字典保留；删除与否由 A/B 决策 |

## 4  合成样例自测（只验证工具，不是真实数据）

为避免用真实数据前工具带病工作，用 9 个合成 XML（8 个核心文件 + `PostTypes.xml`）跑过一遍：

- 工具报告“实际找到 9 / 17 个候选文件”；
- `PostTypes.xml`：2 行，字段 `Id, Name`，无重复 ID、无缺名；`Id→Name` 为 `1=Question；2=Answer`；
- 枚举对账：`Posts.PostTypeId` 的取值全部在查找表中（用到 2 个 ID），无缺失、无未使用；其余来源因 `HistoryTypes.xml` 等缺失显示“无法对账”；
- `ContentLicense`：`Posts.xml` 2 种取值（CC BY-SA 4.0 2 次、3.0 1 次）；`Comments.xml`、`PostHistory.xml` 各 1 种（4.0）；
- 标签：3 个帖子（2 问题 / 1 回答），`Posts.Tags` 拆分得到 3 个不同标签，Top 为 `sql=2`；按年问题/回答/带 `AcceptedAnswerId` 的问题数量均能输出；
- 说明：以上数量只来自合成样例，**不可**当作真实站点结论；它验证了工具能正确读取属性、拆分与对账。完整输出见 `docs/test-results/profile-tool-smoke.log`。

## 5  真实数据到位后的步骤

- [ ] 取得一个中小站点的 dump 压缩包；记录站点、发布日期、下载 URL 与 SHA256 到 `docs/data.md`（B/A）；
- [ ] 用 `7z l` 核对压缩包内文件；解压；
- [ ] 运行 `tools/profile_c_inputs.py --site-dir ... --out docs/profiling/generated/<site>.md`；
- [ ] 把生成的报告加入仓库，并回填本文件“真实数据结论”小节（Top 标签、License 分布、枚举缺失清单、文件存在性）；
- [ ] 如确认只有 8 个核心 XML、没有查找表文件：把 D-001 结论更新为“已确认”，并通知 A/B 按“枚举值 + 官方 schema 种子化”建 `post_types` / `link_types` / `history_types` / `vote_types` / `close_reason_types`；
- [ ] 若出现“用到但无定义”的枚举值，单独列清单给 A/B，由 A 更新数据字典与种子；
- [ ] 把 D-011 状态改为完成。

## 6  与 A/B 的接口

- **A**：负责 `post_types` / `link_types` / `history_types` / `content_license` 等表的结构与数据字典；用本文件输出的“缺失/未使用/异常”清单决定种子数据与枚举说明；
- **B**：负责核心文件的完整数据质量剖析（字段、空值、孤儿等）；C 的枚举使用计数可与 B 的字段剖析交叉核对；
- **C**：派生层（`tag_stats`、`tag_cooccurrence`、`user_activity_summary`）的输入来自 `post_tag`、`posts`、`users`、`comments`、`votes`、`badges`；本文件的标签频次、问答年度分布、License 分布就是这些输入的可视化前验。
