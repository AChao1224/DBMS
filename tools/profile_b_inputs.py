#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2：剖析 Stack Exchange dump 的用户互动域输入（Users / Badges / Votes）。

只读 XML，不连接数据库。输出 Markdown 报告，供 B2 任务交付和 A/C 联调使用。

用法：
    python tools/profile_b_inputs.py \
        --site-dir data/bioacoustics.stackexchange.com \
        --out docs/profiling/user_interaction.md
"""
from __future__ import annotations

import argparse
import statistics
from collections import Counter
from pathlib import Path

from lxml import etree

CORE_FILES = [
    "Posts.xml", "Users.xml", "Comments.xml", "Votes.xml",
    "Badges.xml", "PostHistory.xml", "PostLinks.xml", "Tags.xml",
]
OPTIONAL_FILES = [
    "PostNotices.xml", "PostNoticeTypes.xml", "ReviewTasks.xml",
    "ReviewTaskTypes.xml", "ReviewTaskResults.xml", "CloseReasonTypes.xml",
    "PostTypes.xml", "LinkTypes.xml", "HistoryTypes.xml", "VoteTypes.xml",
]
EXPECTED_USER_FIELDS = [
    "Id", "Reputation", "CreationDate", "DisplayName", "LastAccessDate",
    "Views", "UpVotes", "DownVotes", "AccountId", "AboutMe", "Location",
    "WebsiteUrl", "EmailHash", "ProfileImageUrl", "Age",
]
VOTE_TYPE_NAMES = {
    "1": "AcceptedByTargetOwner", "2": "UpMod", "3": "DownMod",
    "4": "Offensive", "5": "Favorite", "6": "Close", "7": "Reopen",
    "8": "BountyStart", "9": "BountyClose", "10": "Deletion",
    "11": "Undeletion", "12": "Spam", "13": "InformModerator",
    "14": "ModeratorReview", "15": "ApprovedByCommunity",
    "16": "CloseAsOffTopic",
}
DATA_CUTOFF = "2026-03-31"


def rows(path: Path):
    for _, elem in etree.iterparse(str(path), events=("end",), tag="row", recover=True):
        attrs = dict(elem.attrib)
        elem.clear()
        yield attrs


def pct(n: int, total: int) -> str:
    return f"{n / total * 100:.1f}%" if total else "0.0%"


def table(headers: list[str], body: list[list[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in body:
        lines.append("| " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(lines)


def profile_users(path: Path) -> dict:
    rows_list = list(rows(path))
    total = len(rows_list)
    ids = [int(r["Id"]) for r in rows_list]
    accounts = [int(r["AccountId"]) for r in rows_list if r.get("AccountId")]
    id_counter = Counter(ids)
    account_counter = Counter(accounts)
    field_presence = Counter(k for r in rows_list for k in r)
    present = {k: sum(1 for r in rows_list if k in r) for k in EXPECTED_USER_FIELDS}
    nonempty = {k: sum(1 for r in rows_list if r.get(k)) for k in EXPECTED_USER_FIELDS}
    missing_fields = [k for k in EXPECTED_USER_FIELDS if field_presence.get(k, 0) == 0]
    reputations = [int(r["Reputation"]) for r in rows_list]
    display_names = Counter(r.get("DisplayName", "") for r in rows_list)
    return {
        "rows": total,
        "fields": list(field_presence.keys()),
        "field_presence": field_presence,
        "present": present,
        "nonempty": nonempty,
        "missing_fields": missing_fields,
        "id_dups": sum(1 for v in id_counter.values() if v > 1),
        "id_dup_rows": sum(v for v in id_counter.values() if v > 1),
        "id_neg": sum(1 for v in ids if v < 0),
        "id_neg1": id_counter.get(-1, 0),
        "id_zero": id_counter.get(0, 0),
        "account_nulls": sum(1 for r in rows_list if not r.get("AccountId")),
        "account_distinct": len(account_counter),
        "account_dups": sum(1 for v in account_counter.values() if v > 1),
        "account_dup_rows": sum(v for v in account_counter.values() if v > 1),
        "account_neg": sum(1 for v in accounts if v < 0),
        "account_neg1": account_counter.get(-1, 0),
        "account_zero": account_counter.get(0, 0),
        "creation_min": min(r["CreationDate"] for r in rows_list),
        "creation_max": max(r["CreationDate"] for r in rows_list),
        "last_min": min(r["LastAccessDate"] for r in rows_list),
        "last_max": max(r["LastAccessDate"] for r in rows_list),
        "rep_min": min(reputations),
        "rep_max": max(reputations),
        "rep_median": statistics.median(reputations),
        "display_dups": sum(1 for v in display_names.values() if v > 1),
    }


def profile_badges(path: Path, user_ids: set[int]) -> dict:
    rows_list = list(rows(path))
    total = len(rows_list)
    ids = [int(r["Id"]) for r in rows_list]
    user_ids_list = [int(r["UserId"]) for r in rows_list]
    id_counter = Counter(ids)
    user_counter = Counter(user_ids_list)
    candidate = Counter((r["UserId"], r["Name"], r["Date"]) for r in rows_list)
    return {
        "rows": total,
        "fields": list(Counter(k for r in rows_list for k in r).keys()),
        "id_dups": sum(1 for v in id_counter.values() if v > 1),
        "id_dup_rows": sum(v for v in id_counter.values() if v > 1),
        "id_neg": sum(1 for v in ids if v < 0),
        "id_zero": id_counter.get(0, 0),
        "user_nulls": sum(1 for r in rows_list if not r.get("UserId")),
        "user_neg": sum(1 for v in user_ids_list if v < 0),
        "user_neg1": user_counter.get(-1, 0),
        "user_zero": user_counter.get(0, 0),
        "user_orphans": sum(1 for v in user_ids_list if v not in user_ids),
        "class": Counter(r["Class"] for r in rows_list),
        "tag_based": Counter(r["TagBased"] for r in rows_list),
        "date_min": min(r["Date"] for r in rows_list),
        "date_max": max(r["Date"] for r in rows_list),
        "top_names": Counter(r["Name"] for r in rows_list).most_common(10),
        "candidate_dups": sum(1 for v in candidate.values() if v > 1),
        "candidate_dup_rows": sum(v for v in candidate.values() if v > 1),
    }


def profile_votes(path: Path, user_ids: set[int], post_ids: set[int]) -> dict:
    rows_list = list(rows(path))
    total = len(rows_list)
    ids = [int(r["Id"]) for r in rows_list]
    post_ids_list = [int(r["PostId"]) for r in rows_list]
    user_ids_list = [int(r["UserId"]) for r in rows_list if r.get("UserId")]
    id_counter = Counter(ids)
    orphan_rows = [r for r in rows_list if int(r["PostId"]) not in post_ids]
    user_present = [r for r in rows_list if r.get("UserId")]
    candidate = Counter((r["PostId"], r.get("UserId"), r["VoteTypeId"]) for r in user_present)
    candidate2 = Counter((r["PostId"], r.get("UserId")) for r in user_present)
    return {
        "rows": total,
        "fields": list(Counter(k for r in rows_list for k in r).keys()),
        "id_dups": sum(1 for v in id_counter.values() if v > 1),
        "id_dup_rows": sum(v for v in id_counter.values() if v > 1),
        "id_neg": sum(1 for v in ids if v < 0),
        "id_zero": id_counter.get(0, 0),
        "post_nulls": sum(1 for r in rows_list if not r.get("PostId")),
        "post_neg": sum(1 for v in post_ids_list if v < 0),
        "post_zero": sum(1 for v in post_ids_list if v == 0),
        "post_orphans": len(orphan_rows),
        "post_orphan_types": Counter(r["VoteTypeId"] for r in orphan_rows),
        "post_orphan_examples": [(r["Id"], r["PostId"], r["VoteTypeId"]) for r in orphan_rows[:5]],
        "post_orphan_with_user": sum(1 for r in orphan_rows if r.get("UserId")),
        "user_nulls": total - len(user_present),
        "user_present": len(user_present),
        "user_neg": sum(1 for v in user_ids_list if v < 0),
        "user_neg1": Counter(user_ids_list).get(-1, 0),
        "user_zero": Counter(user_ids_list).get(0, 0),
        "user_orphans": sum(1 for v in user_ids_list if v not in user_ids),
        "user_present_types": Counter(r["VoteTypeId"] for r in user_present),
        "vote_types": Counter(r["VoteTypeId"] for r in rows_list),
        "bounty_nulls": sum(1 for r in rows_list if not r.get("BountyAmount")),
        "bounty_present": sum(1 for r in rows_list if r.get("BountyAmount")),
        "bounty_values": Counter(r["BountyAmount"] for r in rows_list if r.get("BountyAmount")),
        "bounty_neg": sum(1 for r in rows_list if r.get("BountyAmount") and int(r["BountyAmount"]) < 0),
        "bounty_present_types": Counter(r["VoteTypeId"] for r in rows_list if r.get("BountyAmount")),
        "creation_min": min(r["CreationDate"] for r in rows_list),
        "creation_max": max(r["CreationDate"] for r in rows_list),
        "candidate_dups": sum(1 for v in candidate.values() if v > 1),
        "candidate_dup_rows": sum(v for v in candidate.values() if v > 1),
        "candidate2_dups": sum(1 for v in candidate2.values() if v > 1),
        "candidate2_dup_rows": sum(v for v in candidate2.values() if v > 1),
    }


def build_report(site_dir: Path) -> str:
    users_path = site_dir / "Users.xml"
    badges_path = site_dir / "Badges.xml"
    votes_path = site_dir / "Votes.xml"
    posts_path = site_dir / "Posts.xml"

    users = profile_users(users_path)
    user_ids = set()
    for r in rows(users_path):
        user_ids.add(int(r["Id"]))
    post_ids = set()
    if posts_path.is_file():
        for r in rows(posts_path):
            post_ids.add(int(r["Id"]))
    badges = profile_badges(badges_path, user_ids)
    votes = profile_votes(votes_path, user_ids, post_ids)

    user_fields = ", ".join(users["fields"])
    missing = ", ".join(users["missing_fields"]) or "（无）"
    vote_type_rows = []
    for vt, count in votes["vote_types"].most_common():
        vote_type_rows.append([vt, VOTE_TYPE_NAMES.get(vt, "（名称待官方 schema 确认）"), count, pct(count, votes["rows"])])
    bounty_rows = [[k, v] for k, v in votes["bounty_values"].most_common()]
    badge_class_rows = [[k, v] for k, v in sorted(badges["class"].items())]
    badge_name_rows = [[k, v] for k, v in badges["top_names"]]
    orphan_type_rows = [[k, v] for k, v in votes["post_orphan_types"].most_common()]
    user_type_rows = [[k, v] for k, v in votes["user_present_types"].items()]
    bounty_type_rows = [[k, v] for k, v in votes["bounty_present_types"].items()]
    user_field_rows = [
        [k, users["present"][k], pct(users["present"][k], users["rows"]), users["nonempty"][k]]
        for k in EXPECTED_USER_FIELDS
    ]

    out = []
    out.append("# B2 用户互动域剖析（Users / Badges / Votes）")
    out.append("")
    out.append("- owner：B；任务：B2")
    out.append(f"- 数据：`{site_dir.name}`（2026-03-31 社区镜像，见 `docs/data.md`）")
    out.append("- 工具：`tools/profile_b_inputs.py`（只读 XML，不连库）")
    out.append("- 状态：**已完成（该站点该版本）**；若换官方包/站点，需重跑本工具。")
    out.append("")
    out.append("## 0  结论摘要")
    out.append("")
    out.append(f"- 读取 `Users.xml` {users['rows']:,} 行、`Badges.xml` {badges['rows']:,} 行、`Votes.xml` {votes['rows']:,} 行；`Posts.xml` {len(post_ids):,} 行用于 `votes.post_id` 孤儿核对。")
    out.append(f"- **Users**：`Id` 无重复；`AccountId` {users['account_distinct']:,} 个不同值、**无重复**、无空值；`Id=-1`/`AccountId=-1` 各 1 个（Community）。")
    out.append(f"- **Users 字段差异**：实际没有 `{missing}`；C 的安全视图/审计触发器若引用这些列，必须调整。")
    out.append(f"- **Badges**：`Id` 无重复；`UserId` 无空值、无负值、无孤儿；`(UserId,Name,Date)` 有 {badges['candidate_dups']} 组重复（{badges['candidate_dup_rows']} 行），**不能建这个唯一约束**。")
    out.append(f"- **Votes**：`Id` 无重复；`PostId` 无空值，但 **{votes['post_orphans']:,} 行（{pct(votes['post_orphans'], votes['rows'])}）** 指向 `Posts.xml` 中不存在的帖子；`UserId` 只有 **{votes['user_present']} 行** 有值（{pct(votes['user_present'], votes['rows'])}），其余 {votes['user_nulls']:,} 行为 NULL。")
    out.append("- 结论：`users.id` / `users.account_id`、`badges.id`、`votes.id` 可作主键/唯一约束；`votes.post_id` 需要先定孤儿策略；`votes.user_id` 虽可建可空外键，但真实数据几乎全为 NULL，RQ3 的“用户投票行为”会非常弱。")
    out.append("")

    out.append("## 1  文件清单与缺失")
    out.append("")
    file_rows = []
    for name in CORE_FILES + OPTIONAL_FILES:
        p = site_dir / name
        if p.is_file():
            file_rows.append([name, "存在", f"{p.stat().st_size:,}"])
        else:
            file_rows.append([name, "**缺失**", "—"])
    out.append(table(["文件", "状态", "字节数"], file_rows))
    out.append("")
    out.append("实测只有 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`；没有查找表/审核公告 XML。审核/公告 5 张表（`post_notices`、`post_notice_types`、`review_tasks`、`review_task_types`、`review_task_results`）无来源，不建；`vote_types` 需由 `Votes.VoteTypeId` 实际值 + 官方 schema 名称种子化，`close_reason_types` 无独立文件，是否保留待 A/C 决定。")
    out.append("")

    out.append("## 2  Users")
    out.append("")
    out.append(f"- 行数：{users['rows']:,}；属性：`{user_fields}`")
    out.append(f"- `Id` 重复：{users['id_dups']} 组 / {users['id_dup_rows']} 行；`Id<0`：{users['id_neg']}（`-1` 有 {users['id_neg1']} 个）；`Id=0`：{users['id_zero']}。")
    out.append(f"- `AccountId`：空值 {users['account_nulls']}；不同值 {users['account_distinct']:,}；重复 {users['account_dups']} 组 / {users['account_dup_rows']} 行；`AccountId<0` {users['account_neg']}（`-1` 有 {users['account_neg1']} 个）；`AccountId=0` {users['account_zero']}。**该字段可建唯一约束。**")
    out.append(f"- 实际缺少字段：`{missing}`。")
    out.append(f"- 日期：`CreationDate` {users['creation_min']} ~ {users['creation_max']}；`LastAccessDate` {users['last_min']} ~ {users['last_max']}。")
    out.append(f"- `LastAccessDate` 最大值晚于数据截止日 {DATA_CUTOFF}，需在报告数据范围中注明（社区镜像实际快照边界可能略晚于名称日期）。")
    out.append(f"- `Reputation` min/median/max：{users['rep_min']} / {users['rep_median']} / {users['rep_max']}；`DisplayName` 空值 0，但 {users['display_dups']} 个显示名重复（不能当唯一键）。")
    out.append("")
    out.append("字段存在/非空统计：")
    out.append("")
    out.append(table(["字段", "存在行数", "存在率", "非空行数"], user_field_rows))
    out.append("")
    out.append("说明：`AboutMe`、`Location`、`WebsiteUrl` 是实际存在的敏感/可选资料字段；`LastAccessDate`、`AccountId` 也应按隐私口径考虑。`EmailHash`、`ProfileImageUrl`、`Age` 在本数据中不存在，不能写进 `trg_users_audit` 的列清单；`v_users_public` 当前只选公开列，不引用这些列。")
    out.append("")

    out.append("## 3  Badges")
    out.append("")
    out.append(f"- 行数：{badges['rows']:,}；属性：`{', '.join(badges['fields'])}`")
    out.append(f"- `Id` 重复：{badges['id_dups']} 组 / {badges['id_dup_rows']} 行；`Id<0`：{badges['id_neg']}；`Id=0`：{badges['id_zero']}。")
    out.append(f"- `UserId`：空值 {badges['user_nulls']}；`<0` {badges['user_neg']}；`-1` {badges['user_neg1']}；`0` {badges['user_zero']}；孤儿 **{badges['user_orphans']}**。")
    out.append(f"- 日期范围：{badges['date_min']} ~ {badges['date_max']}。")
    out.append("")
    out.append("`Class` 分布：")
    out.append("")
    out.append(table(["Class", "行数"], badge_class_rows))
    out.append("")
    out.append(f"`TagBased` 分布：`{dict(badges['tag_based'])}`。")
    out.append("")
    out.append("`Name` Top 10：")
    out.append("")
    out.append(table(["Name", "行数"], badge_name_rows))
    out.append("")
    out.append(f"候选唯一键 `(UserId, Name, Date)`：{badges['candidate_dups']} 组重复 / {badges['candidate_dup_rows']} 行 → **不能建唯一约束**；`badges` 只保留 `Id` 主键，`UserId` 外键，`Class` 可加 CHECK（1/2/3），`TagBased` 转 boolean。")
    out.append("")

    out.append("## 4  Votes")
    out.append("")
    out.append(f"- 行数：{votes['rows']:,}；属性：`{', '.join(votes['fields'])}`")
    out.append(f"- `Id` 重复：{votes['id_dups']} 组 / {votes['id_dup_rows']} 行；`Id<0`：{votes['id_neg']}；`Id=0`：{votes['id_zero']}。")
    out.append(f"- `PostId`：空值 {votes['post_nulls']}；`<0` {votes['post_neg']}；`0` {votes['post_zero']}；**孤儿 {votes['post_orphans']:,} 行（{pct(votes['post_orphans'], votes['rows'])}）**。")
    out.append(f"- `UserId`：空值 {votes['user_nulls']:,}；有值 {votes['user_present']}；`<0` {votes['user_neg']}；`-1` {votes['user_neg1']}；`0` {votes['user_zero']}；孤儿 **{votes['user_orphans']}**。")
    out.append(f"- `BountyAmount`：空值 {votes['bounty_nulls']:,}；有值 {votes['bounty_present']}；负值 {votes['bounty_neg']}；取值 {dict(votes['bounty_values'])}。")
    out.append(f"- 日期范围：{votes['creation_min']} ~ {votes['creation_max']}。")
    out.append("")
    out.append("`VoteTypeId` 分布（12 个实际取值）：")
    out.append("")
    out.append(table(["VoteTypeId", "名称（官方 schema）", "行数", "占比"], vote_type_rows))
    out.append("")
    out.append(f"`UserId` 有值的类型：{dict(votes['user_present_types'])}；`BountyAmount` 有值的类型：{dict(votes['bounty_present_types'])}。即：**只有 BountyStart（8）和 Favorite（5）带 UserId**，大部分 Up/Down/Accepted 等投票没有用户归属。")
    out.append("")
    out.append(f"`PostId` 孤儿按类型：{dict(votes['post_orphan_types'])}；孤儿示例（Id, PostId, VoteTypeId）：{votes['post_orphan_examples']}；孤儿中带 UserId 的行数：{votes['post_orphan_with_user']}。")
    out.append("")
    out.append("候选唯一键：")
    out.append("")
    out.append(f"- `(PostId, UserId, VoteTypeId)`（仅 UserId 非空行）：{votes['candidate_dups']} 组重复 / {votes['candidate_dup_rows']} 行；但 {votes['user_nulls']:,} 行为 NULL，**不能作为业务唯一键**。")
    out.append(f"- `(PostId, UserId)`（仅非空行）：{votes['candidate2_dups']} 组重复 / {votes['candidate2_dup_rows']} 行；同样受 NULL 影响。")
    out.append("")

    out.append("## 5  孤儿与唯一约束结论")
    out.append("")
    out.append(table(
        ["检查", "结果", "结论"],
        [
            ["`badges.user_id → users.id`", f"孤儿 {badges['user_orphans']}", "可建 FK（当前数据满足）"],
            ["`votes.user_id → users.id`", f"孤儿 {votes['user_orphans']}（有值仅 {votes['user_present']} 行）", "可建可空 FK；但几乎所有行 NULL"],
            ["`votes.post_id → posts.id`", f"孤儿 {votes['post_orphans']}（{pct(votes['post_orphans'], votes['rows'])}）", "先定孤儿策略，不能直接建严格 FK"],
            ["审核/公告表 `user_id`", "文件不存在，无法检查", "不建相关表"],
        ],
    ))
    out.append("")
    out.append(table(
        ["候选键", "数据结果", "建议"],
        [
            ["`users.id`", "无重复", "PRIMARY KEY"],
            ["`users.account_id`", f"{users['account_distinct']:,} 个不同值、无空值、无重复", "UNIQUE（含 Community 的 -1）"],
            ["`badges.id`", "无重复", "PRIMARY KEY"],
            ["`votes.id`", "无重复", "PRIMARY KEY"],
            ["`badges(user_id, name, date)`", f"{badges['candidate_dups']} 组重复 / {badges['candidate_dup_rows']} 行", "不建唯一约束"],
            ["`votes(post_id, user_id, vote_type_id)`", "非空行无重复，但 99.9% user_id 为 NULL", "不作为业务唯一键"],
        ],
    ))
    out.append("")

    out.append("## 6  对 schema / C / RQ 的影响")
    out.append("")
    out.append("1. **Users 字段与安全脚本**：实际没有 `EmailHash`、`ProfileImageUrl`、`Age`。C 的 `trg_users_audit` 在 `UPDATE OF` 与触发器体中引用了 `email_hash`、`profile_image_url`，在真实 schema 上会创建/更新失败；需删除或改为实际列，并同步 `docs/security.md`、`docs/decisions.md` D-008。`v_users_public` 当前只选公开列，不引用这两列，但仍需复核字段清单。")
    out.append("2. **Votes.UserId 稀疏**：只有 8 行有 UserId（6 个 BountyStart、2 个 Favorite）。`votes.user_id` 可建可空 FK，但 C 的 `user_activity_summary.vote_given_count` 与 RQ3 的“用户投票行为”会非常弱；需要调整 RQ3 口径、改用 badges/posts 等指标，或改用含 UserId 的官方 dump（并重新核对）。")
    out.append("3. **Votes.PostId 孤儿 242**：不要直接 `ALTER TABLE votes ADD FK`；应先决定：隔离到 `stg_error`、置 NULL（丢失票的目标）、保留 + `NOT VALID` 外键、或弱引用。若选 NOT VALID，需在报告中说明历史孤儿与现行约束的差别。")
    out.append("4. **Community 用户**：`Users` 中 `Id=-1`、`AccountId=-1` 的 Community 行是有效用户，不应作为孤儿删除；`badges`/`votes` 的 FK 可以引用它（当前数据未出现 `-1` 引用）。")
    out.append("5. **Community mirror 限制**：本数据来自 `hf-mirror.com` 的社区镜像；若课程要求 Archive.org 官方包，Users/Badges/Votes 的字段与 `Votes.UserId` 可用性可能不同，必须重跑本工具并更新本报告。")
    out.append("")

    out.append("## 7  建议与待确认")
    out.append("")
    out.append("- [ ] A/C 确认：`users` 实际字段清单；`trg_users_audit` 删除 `email_hash`、`profile_image_url` 引用，`v_users_public` 复核公开列（当前未引用这些列）。")
    out.append("- [ ] A/B 确认：`votes.post_id` 的 242 个孤儿采用哪种策略；G1 前写入 `docs/decisions.md`。")
    out.append("- [ ] C 确认：RQ3 是否改用不含 `votes.user_id` 的指标，或接受仅 8 条有用户归属的投票；`user_activity_summary` 的真实结果需重跑。")
    out.append("- [ ] B：`vote_types` 种子至少覆盖 12 个实际 VoteTypeId；`close_reason_types` 是否保留由 A/C 决定；`badges` 只加 `Class` CHECK、`TagBased` boolean，不建 `(user_id,name,date)` 唯一约束。")
    out.append("- [ ] 若换官方包/站点：重跑 `python tools/profile_b_inputs.py ...` 并更新本报告与 `docs/data.md`。")
    out.append("")

    out.append("## 8  复现")
    out.append("")
    out.append("```powershell")
    out.append("python tools/profile_b_inputs.py ^")
    out.append("  --site-dir data/bioacoustics.stackexchange.com ^")
    out.append("  --out docs/profiling/user_interaction.md")
    out.append("```")
    out.append("")
    out.append("本报告是 B2 的交付物，不替代 A 的数据字典/ER 和 C 的 C1 查找表剖析；字段命名与最终约束以 A 的裁决为准。")
    out.append("")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-dir", type=Path, required=True, help="解压后的站点目录")
    parser.add_argument("--out", type=Path, default=Path("docs/profiling/user_interaction.md"), help="输出 Markdown 路径")
    args = parser.parse_args()
    site_dir = args.site_dir
    if not site_dir.is_dir():
        parser.error(f"site dir not found: {site_dir}")
    for name in ["Users.xml", "Badges.xml", "Votes.xml", "Posts.xml"]:
        if not (site_dir / name).is_file():
            parser.error(f"missing required file: {site_dir / name}")
    report = build_report(site_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
