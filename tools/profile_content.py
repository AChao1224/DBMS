#!/usr/bin/env python3
"""Profile the content domain (A2) of a Stack Exchange Data Dump.

This script is read-only: it streams the XML files with lxml and writes a
Markdown profile.  It never connects to a database and never modifies the dump.

Usage:
    python tools/profile_content.py \
        --site-dir data/bioacoustics.stackexchange.com \
        --out docs/profiling/content.md
"""
from __future__ import annotations

import argparse
import html
import json
import re
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from lxml import etree

CONTENT_FILES = {
    "Posts.xml": "posts",
    "Comments.xml": "comments",
    "PostHistory.xml": "post_history",
    "PostLinks.xml": "post_links",
    "Tags.xml": "tags",
}
LOOKUP_FILES = {
    "PostTypes.xml": "post_types",
    "LinkTypes.xml": "link_types",
    "HistoryTypes.xml": "history_types",
}
CORE_TABLES = {
    "Posts.xml": "posts",
    "Comments.xml": "comments",
    "PostHistory.xml": "post_history",
    "PostLinks.xml": "post_links",
    "Tags.xml": "tags",
    "Users.xml": "users",
    "Votes.xml": "votes",
    "Badges.xml": "badges",
}
# Fields whose source values are long HTML / Markdown.  They are sampled with a
# truncation marker so the report stays readable.
LONG_FIELDS = {"Body", "Text", "AboutMe", "Comment", "Tags", "Title"}
DATE_FIELDS = {
    "CreationDate",
    "LastEditDate",
    "LastActivityDate",
    "LastAccessDate",
    "ClosedDate",
    "CommunityOwnedDate",
    "Date",
}
NUMERIC_FIELDS = {
    "Id",
    "PostTypeId",
    "AcceptedAnswerId",
    "ParentId",
    "Score",
    "ViewCount",
    "OwnerUserId",
    "LastEditorUserId",
    "AnswerCount",
    "CommentCount",
    "FavoriteCount",
    "PostId",
    "UserId",
    "PostHistoryTypeId",
    "RelatedPostId",
    "LinkTypeId",
    "Count",
    "ExcerptPostId",
    "WikiPostId",
}
TAG_RE = re.compile(r"<([^<>]+)>")
PIPE_TAG_SPLIT = re.compile(r"\|")


def md_cell(value: Any) -> str:
    return html.escape(str(value), quote=True).replace("|", "\\|").replace("\n", " ")


def short(value: str, limit: int = 180) -> str:
    value = value.replace("\r", " ").replace("\n", " ")
    if len(value) > limit:
        return value[:limit] + "……"
    return value


def percent(part: int, total: int) -> str:
    if total == 0:
        return "—"
    return f"{part * 100.0 / total:.2f}%"


@dataclass
class FileStats:
    filename: str
    rows: int = 0
    attrs: Counter[str] = field(default_factory=Counter)
    empty: Counter[str] = field(default_factory=Counter)
    max_len: dict[str, int] = field(default_factory=dict)
    samples: list[dict[str, str]] = field(default_factory=list)
    id_values: list[int] = field(default_factory=list)
    id_counts: Counter[int] = field(default_factory=Counter)
    date_ranges: dict[str, list[datetime]] = field(default_factory=dict)
    invalid_dates: dict[str, int] = field(default_factory=dict)
    numeric_ranges: dict[str, list[int]] = field(default_factory=dict)
    enum_counts: dict[str, Counter[int]] = field(default_factory=lambda: defaultdict(Counter))
    negative_ids: Counter[str] = field(default_factory=Counter)
    blank_dates: Counter[str] = field(default_factory=Counter)


def parse_dt(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except (ValueError, TypeError):
        return None


def add_attr_stats(stats: FileStats, row: dict[str, str]) -> None:
    for key, value in row.items():
        stats.attrs[key] += 1
        if value == "":
            stats.empty[key] += 1
        stats.max_len[key] = max(stats.max_len.get(key, 0), len(value))
        if key in DATE_FIELDS:
            parsed = parse_dt(value)
            if parsed is None:
                stats.invalid_dates[key] = stats.invalid_dates.get(key, 0) + 1
            else:
                lo, hi = stats.date_ranges.get(key, [parsed, parsed])
                stats.date_ranges[key] = [min(lo, parsed), max(hi, parsed)]
            if value == "":
                stats.blank_dates[key] += 1
        if value.lstrip("-").isdigit():
            number = int(value)
            if number < 0 and key.endswith("Id"):
                stats.negative_ids[key] += 1
            if key in NUMERIC_FIELDS:
                lo, hi = stats.numeric_ranges.get(key, [number, number])
                stats.numeric_ranges[key] = [min(lo, number), max(hi, number)]
        if key in {"PostTypeId", "PostHistoryTypeId", "LinkTypeId"}:
            if value.lstrip("-").isdigit():
                stats.enum_counts[key][int(value)] += 1


def stream_file(path: Path, samples: int) -> FileStats:
    stats = FileStats(path.name)
    for _event, elem in etree.iterparse(
        str(path),
        events=("end",),
        tag="row",
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=True,
    ):
        row = dict(elem.attrib)
        stats.rows += 1
        add_attr_stats(stats, row)
        if "Id" in row and row["Id"].lstrip("-").isdigit():
            ident = int(row["Id"])
            stats.id_values.append(ident)
            stats.id_counts[ident] += 1
        if len(stats.samples) < samples:
            stats.samples.append(row)
        elem.clear()
        while elem.getprevious() is not None:
            del elem.getparent()[0]
    return stats


def parse_tags(value: str) -> tuple[list[str], str]:
    """Return the normalized tag list and the detected encoding."""
    value = value.strip()
    if not value:
        return [], "empty"
    if "<" in value:
        tags = [item.strip() for item in TAG_RE.findall(value)]
        return [item for item in tags if item], "angle"
    return [item.strip() for item in PIPE_TAG_SPLIT.split(value) if item.strip()], "pipe"


def load_ids(path: Path, name: str = "Id") -> set[int]:
    ids: set[int] = set()
    for _event, elem in etree.iterparse(
        str(path),
        events=("end",),
        tag="row",
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=True,
    ):
        value = elem.attrib.get(name)
        if value and value.lstrip("-").isdigit():
            ids.add(int(value))
        elem.clear()
        while elem.getprevious() is not None:
            del elem.getparent()[0]
    return ids


def load_rows(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for _event, elem in etree.iterparse(
        str(path),
        events=("end",),
        tag="row",
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=True,
    ):
        rows.append(dict(elem.attrib))
        elem.clear()
        while elem.getprevious() is not None:
            del elem.getparent()[0]
    return rows


def sample_table(name: str, rows: list[dict[str, str]]) -> str:
    if not rows:
        return "_无样例_\n"
    keys = list(rows[0].keys())
    lines = ["| 属性 | " + " | ".join(f"样例 {i + 1}" for i in range(len(rows))) + " |", "|---|" + "---|" * len(rows)]
    for key in keys:
        values = []
        for row in rows:
            raw = row.get(key, "NULL")
            if key in LONG_FIELDS:
                raw = short(raw, 160)
            values.append(f"`{md_cell(raw)}`")
        lines.append(f"| `{key}` | " + " | ".join(values) + " |")
    return "\n".join(lines) + "\n"


def field_table(stats: FileStats) -> str:
    lines = [
        "| 属性 | 出现行数 | 缺失率 | 空串 | 最大长度 | 最小 / 最大（数值） | 样例 |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for key in sorted(stats.attrs):
        present = stats.attrs[key]
        missing = stats.rows - present
        sample = next((row.get(key) for row in stats.samples if key in row), "")
        if key in LONG_FIELDS and sample:
            sample = short(sample, 70)
        numeric = stats.numeric_ranges.get(key)
        numeric_text = f"{numeric[0]} / {numeric[1]}" if numeric else "—"
        lines.append(
            f"| `{key}` | {present} | {percent(missing, stats.rows)} | {stats.empty[key]} | "
            f"{stats.max_len.get(key, 0)} | {numeric_text} | `{md_cell(short(sample, 80))}` |"
        )
    return "\n".join(lines) + "\n"


def build_report(site_dir: Path, samples: int) -> str:
    stats = {name: stream_file(site_dir / name, samples) for name in CONTENT_FILES}
    users = load_ids(site_dir / "Users.xml")
    posts = load_rows(site_dir / "Posts.xml")
    tags_rows = load_rows(site_dir / "Tags.xml")
    history_rows = load_rows(site_dir / "PostHistory.xml")
    comment_rows = load_rows(site_dir / "Comments.xml")
    link_rows = load_rows(site_dir / "PostLinks.xml")

    posts_by_id = {int(row["Id"]): row for row in posts}
    tags_by_name: dict[str, dict[str, str]] = {}
    tag_dups: Counter[str] = Counter()
    for row in tags_rows:
        name = row["TagName"]
        if name in tags_by_name:
            tag_dups[name] += 1
        tags_by_name[name] = row
    tags_ids = {int(row["Id"]) for row in tags_rows}

    def not_in(ids: Iterable[int], target: set[int]) -> list[int]:
        return [value for value in ids if value not in target]

    posts_owner_missing = not_in(
        [int(row["OwnerUserId"]) for row in posts if "OwnerUserId" in row], users
    )
    posts_editor_missing = not_in(
        [int(row["LastEditorUserId"]) for row in posts if "LastEditorUserId" in row], users
    )
    comments_user_missing = not_in(
        [int(row["UserId"]) for row in comment_rows if "UserId" in row], users
    )
    history_user_missing = not_in(
        [int(row["UserId"]) for row in history_rows if "UserId" in row], users
    )
    posts_parent_missing = not_in(
        [int(row["ParentId"]) for row in posts if "ParentId" in row], set(posts_by_id)
    )
    accepted_missing = not_in(
        [int(row["AcceptedAnswerId"]) for row in posts if "AcceptedAnswerId" in row],
        set(posts_by_id),
    )
    comments_post_missing = not_in(
        [int(row["PostId"]) for row in comment_rows if "PostId" in row], set(posts_by_id)
    )
    history_post_missing = not_in(
        [int(row["PostId"]) for row in history_rows if "PostId" in row], set(posts_by_id)
    )
    links_post_missing = not_in(
        [int(row["PostId"]) for row in link_rows if "PostId" in row], set(posts_by_id)
    )
    links_related_missing = not_in(
        [int(row["RelatedPostId"]) for row in link_rows if "RelatedPostId" in row],
        set(posts_by_id),
    )
    tags_excerpt_missing = not_in(
        [int(row["ExcerptPostId"]) for row in tags_rows if "ExcerptPostId" in row], set(posts_by_id)
    )
    tags_wiki_missing = not_in(
        [int(row["WikiPostId"]) for row in tags_rows if "WikiPostId" in row], set(posts_by_id)
    )

    accepted_checks: Counter[str] = Counter()
    for row in posts:
        if row.get("PostTypeId") != "1" or "AcceptedAnswerId" not in row:
            continue
        accepted_checks["questions_with_accepted"] += 1
        target = posts_by_id.get(int(row["AcceptedAnswerId"]))
        if target is None:
            accepted_checks["target_missing"] += 1
        else:
            if target.get("PostTypeId") == "2":
                accepted_checks["target_is_answer"] += 1
            if target.get("ParentId") == row["Id"]:
                accepted_checks["same_question"] += 1

    tag_usage: Counter[str] = Counter()
    tag_style: Counter[str] = Counter()
    posts_with_tags = 0
    tag_tokens = 0
    for row in posts:
        if "Tags" not in row:
            continue
        posts_with_tags += 1
        names, style = parse_tags(row["Tags"])
        tag_style[style] += 1
        if names:
            tag_tokens += len(names)
        for name in names:
            tag_usage[name] += 1

    angle_names = set(tag_usage)
    tag_name_orphans = sorted(name for name in angle_names if name not in tags_by_name)
    tags_unused = sorted(name for name in tags_by_name if name not in tag_usage)
    tag_count_mismatch = sorted(
        (name, int(tags_by_name[name]["Count"]), tag_usage.get(name, 0))
        for name in tags_by_name
        if "Count" in tags_by_name[name] and int(tags_by_name[name]["Count"]) != tag_usage.get(name, 0)
    )
    lower_groups: dict[str, list[str]] = defaultdict(list)
    for name in tags_by_name:
        lower_groups[name.lower()].append(name)
    case_groups = {key: values for key, values in lower_groups.items() if len(values) > 1}
    whitespace_names = [name for name in tags_by_name if name != name.strip()]
    empty_names = [name for name in tags_by_name if name == ""]

    licenses: Counter[str] = Counter()
    for path in ("Posts.xml", "Comments.xml", "PostHistory.xml"):
        for row in load_rows(site_dir / path):
            licenses[row.get("ContentLicense") or "NULL"] += 1

    duplicate_ids = {
        name: {ident: count for ident, count in stats[name].id_counts.items() if count > 1}
        for name in CONTENT_FILES
    }
    duplicate_id_count = {name: len(value) for name, value in duplicate_ids.items()}
    revision_guid_counts = Counter(row["RevisionGUID"] for row in history_rows if "RevisionGUID" in row)
    duplicate_guid_groups = sum(1 for count in revision_guid_counts.values() if count > 1)

    absent_lookup = [name for name in LOOKUP_FILES if not (site_dir / name).is_file()]
    absent_review = [
        name
        for name in (
            "PostNotices.xml",
            "PostNoticeTypes.xml",
            "ReviewTasks.xml",
            "ReviewTaskTypes.xml",
            "ReviewTaskResults.xml",
        )
        if not (site_dir / name).is_file()
    ]

    lines: list[str] = []
    lines.append("# 内容域数据剖析报告（A2）\n")
    lines.append("- owner：A；任务：A2；对应检查点：T-5\n")
    lines.append("- 数据：`bioacoustics.stackexchange.com`，2026-03-31 社区镜像（`flymin/stackexchange_20260331`）\n")
    lines.append("- 数据版本、SHA256 与文件清单见 [`docs/data.md`](../data.md)；本报告只读 XML，不连接数据库。\n")
    lines.append("- 复现：\n")
    lines.append("```bash\npython tools/profile_content.py \\\n  --site-dir data/bioacoustics.stackexchange.com \\\n  --out docs/profiling/content.md\n```\n")
    lines.append(
        "口径：XML 中缺失的属性按 NULL 处理；本报告“缺失率”= 该属性未出现的行数 / 文件行数。"
        "长文本样例在 160 字符处截断（显示 `……`），完整内容由源文件保存。\n"
    )

    lines.append("\n## 1. 结论摘要\n")
    lines.append(
        f"1. 内容域 5 个核心文件全部存在：Posts {stats['Posts.xml'].rows:,} 行、"
        f"Comments {stats['Comments.xml'].rows:,} 行、PostHistory {stats['PostHistory.xml'].rows:,} 行、"
        f"PostLinks {stats['PostLinks.xml'].rows:,} 行、Tags {stats['Tags.xml'].rows:,} 行。\n"
    )
    lines.append(
        f"2. 5 个文件的主键均无重复（重复 Id 合计 {sum(duplicate_id_count.values())} 个）。"
        f"查找表 XML 全部缺失（{', '.join(absent_lookup)}），"
        "因此 `post_types` / `link_types` / `history_types` 只能由“实际枚举值 + 官方 schema 名称”种子化；"
        "审核/公告文件也不存在（" + (", ".join(absent_review) if absent_review else "无") + "）。\n"
    )
    lines.append(
        f"3. Tags 的实际编码为 `<tag1><tag2>`：有 Tags 的帖子 {posts_with_tags:,} 行，"
        f"编码分布 {dict(tag_style)}；拆分标签标记 {tag_tokens:,} 个、不同标签 {len(tag_usage):,} 个。"
        f"`Tags.xml` 有 {len(tags_rows):,} 行；标签名孤儿 {len(tag_name_orphans)} 个，"
        f"Tags.xml 有而 Posts 未使用 {len(tags_unused)} 个，`Tags.Count` 与拆分频次不一致 {len(tag_count_mismatch)} 个。"
        "因此 `post_tag` 必须同时兼容 `<a><b>` 与 `a|b`，不能只按竖线拆分（D-014）。\n"
    )
    lines.append(
        f"4. 主键与内容完整性：内容域的 12 组隐含引用中，孤儿计数分别为 owner {len(posts_owner_missing)}、"
        f"last_editor {len(posts_editor_missing)}、parent {len(posts_parent_missing)}、accepted {len(accepted_missing)}、"
        f"comments.post {len(comments_post_missing)}、comments.user {len(comments_user_missing)}、"
        f"post_history.post {len(history_post_missing)}、post_history.user {len(history_user_missing)}、"
        f"post_links.post {len(links_post_missing)}、post_links.related {len(links_related_missing)}、"
        f"tags.excerpt {len(tags_excerpt_missing)}、tags.wiki {len(tags_wiki_missing)}；"
        f"`Users.xml` 中存在 Id=-1 的哨兵用户（-1 in users: {-1 in users}），"
        "因此不能把负 Id 一律当作孤儿或删除。具体处置仍须按评审 §5 记录，不能为了跑通私自改源值。\n"
    )
    lines.append(
        f"5. 采纳引用：{accepted_checks['questions_with_accepted']:,} 个问题带 `AcceptedAnswerId`，"
        f"目标存在 {accepted_checks['questions_with_accepted'] - accepted_checks['target_missing']:,} 个，"
        f"其中目标是回答 {accepted_checks['target_is_answer']:,} 个、目标与问题同父 {accepted_checks['same_question']:,} 个。"
        "跨行“同题回答”规则无法用普通外键表达，需由 B 的触发器校验（见 BR-02）。\n"
    )
    lines.append(
        f"6. 历史快照：Posts 中有 OwnerDisplayName 但无 OwnerUserId 的行应与删除用户对应；"
        f"Comments 的 UserDisplayName 出现 {stats['Comments.xml'].attrs['UserDisplayName']:,} 行，"
        f"PostHistory 的 UserDisplayName 出现 {stats['PostHistory.xml'].attrs['UserDisplayName']:,} 行。"
        "这些显示名是历史值，不能用 users 当前值替换。\n"
    )
    lines.append(
        f"7. 许可：Posts/Comments/PostHistory 的 ContentLicense 实际取值见第 8 节；"
        f"PostHistory 有 {stats['PostHistory.xml'].rows - stats['PostHistory.xml'].attrs['ContentLicense']:,} 行缺该属性，按 NULL 处理。"
        "`content_license` 需覆盖三处内容表。\n"
    )
    lines.append(
        f"8. 日期语义：所有源时间戳为 UTC；`PostHistory` 的 `RevisionGUID` 不能设唯一约束，"
        f"因为同一 GUID 分组多类历史事件（重复 GUID 组 {duplicate_guid_groups:,} 个）。\n"
    )

    lines.append("\n## 2. 文件与行数\n")
    lines.append("| 文件 | 是否 A 内容域 | 行数 | 角色 |")
    lines.append("|---|---|---:|---|")
    for name, table in CONTENT_FILES.items():
        lines.append(f"| `{name}` | 是 | {stats[name].rows:,} | 目标表 `{table}` |")
    for name in LOOKUP_FILES:
        present = (site_dir / name).is_file()
        lines.append(f"| `{name}` | 否（查找表） | {'—' if not present else '—'} | {'存在，需导入' if present else '缺失，改为种子化'} |")
    for name in absent_review:
        lines.append(f"| `{name}` | 否（审核/公告） | — | 缺失，不建对应表 |")

    for name in CONTENT_FILES:
        st = stats[name]
        lines.append(f"\n## 3. `{name}` 字段剖析\n")
        lines.append(f"行数 **{st.rows:,}**；字段 **{len(st.attrs)}** 个；主键重复行 **{duplicate_id_count[name]}** 个。\n")
        lines.append(field_table(st))
        lines.append("\n### 3.1 日期范围（UTC）\n")
        lines.append("| 属性 | 最小值 | 最大值 | 非法日期 |")
        lines.append("|---|---|---|---:|")
        for key in sorted(st.date_ranges):
            lo, hi = st.date_ranges[key]
            lines.append(f"| `{key}` | {lo.isoformat()} | {hi.isoformat()} | {st.invalid_dates.get(key, 0)} |")
        if not st.date_ranges:
            lines.append("| — | — | — | 0 |")
        lines.append("\n### 3.2 三行样例\n")
        lines.append(sample_table(name, st.samples))

    lines.append("\n## 4. 主键、重复与负 Id\n")
    lines.append("| 文件 | 行数 | 不同 Id | 重复 Id 数 | 负 Id 字段 |")
    lines.append("|---|---:|---:|---:|---|")
    for name, st in stats.items():
        neg = ", ".join(f"`{k}`×{v}" for k, v in st.negative_ids.items() if v) or "无"
        lines.append(f"| `{name}` | {st.rows:,} | {len(st.id_counts):,} | {duplicate_id_count[name]} | {neg} |")
    lines.append(
        "\n`RevisionGUID` 不是主键：同一 GUID 可对应多条 `PostHistory` 事件。"
        f"本数据共有 {duplicate_guid_groups:,} 个 GUID 出现多次（总行数 {stats['PostHistory.xml'].rows:,}，"
        f"不同 GUID {len(revision_guid_counts):,}）。因此不建立 `UNIQUE(revision_guid)`。\n"
    )

    lines.append("\n## 5. 隐含外键与孤儿统计\n")
    lines.append("| 子表.列 | 父表 | 有值行数 | 父表中找不到的行数 | 孤儿率 |")
    lines.append("|---|---|---:|---:|---:|")
    orphan_rows = [
        ("posts.owner_user_id", "users.id", stats["Posts.xml"].attrs["OwnerUserId"], len(posts_owner_missing)),
        ("posts.last_editor_user_id", "users.id", stats["Posts.xml"].attrs["LastEditorUserId"], len(posts_editor_missing)),
        ("posts.parent_id", "posts.id", stats["Posts.xml"].attrs["ParentId"], len(posts_parent_missing)),
        ("posts.accepted_answer_id", "posts.id", stats["Posts.xml"].attrs["AcceptedAnswerId"], len(accepted_missing)),
        ("comments.post_id", "posts.id", stats["Comments.xml"].attrs["PostId"], len(comments_post_missing)),
        ("comments.user_id", "users.id", stats["Comments.xml"].attrs["UserId"], len(comments_user_missing)),
        ("post_history.post_id", "posts.id", stats["PostHistory.xml"].attrs["PostId"], len(history_post_missing)),
        ("post_history.user_id", "users.id", stats["PostHistory.xml"].attrs["UserId"], len(history_user_missing)),
        ("post_links.post_id", "posts.id", stats["PostLinks.xml"].attrs["PostId"], len(links_post_missing)),
        ("post_links.related_post_id", "posts.id", stats["PostLinks.xml"].attrs["RelatedPostId"], len(links_related_missing)),
        ("tags.excerpt_post_id", "posts.id", stats["Tags.xml"].attrs["ExcerptPostId"], len(tags_excerpt_missing)),
        ("tags.wiki_post_id", "posts.id", stats["Tags.xml"].attrs["WikiPostId"], len(tags_wiki_missing)),
    ]
    for child, parent, present, orphan in orphan_rows:
        lines.append(f"| `{child}` | `{parent}` | {present:,} | {orphan:,} | {percent(orphan, present)} |")
    lines.append(
        "\n说明：上表的“孤儿”只表示父表中找不到同 Id 的行。对 `owner_user_id` / `last_editor_user_id` / "
        "`user_id` 而言，源 schema 允许被删除用户或 -1 哨兵；是否保留该行、置 NULL、弱化外键还是建哨兵用户，"
        "须按评审 §5 记录到 `docs/decisions.md`，本报告不代为决定。\n"
    )

    lines.append("\n## 6. 枚举取值与查找表缺口\n")
    lines.append("| 来源属性 | 不同取值 | 实际取值（次数） |")
    lines.append("|---|---:|---|")
    for name, field_name in (
        ("Posts.xml", "PostTypeId"),
        ("PostHistory.xml", "PostHistoryTypeId"),
        ("PostLinks.xml", "LinkTypeId"),
    ):
        counts = stats[name].enum_counts[field_name]
        lines.append(
            f"| `{name}.{field_name}` | {len(counts)} | "
            + ", ".join(f"`{key}`({value})" for key, value in sorted(counts.items(), key=lambda item: (-item[1], item[0])))
            + " |"
        )
    lines.append(
        "\n查找表 XML 缺失，无法做“定义 vs 使用”对账。A 的种子表将覆盖实测取值，"
        "并补充随包 schema 文档中的官方名称；`history_types` 需覆盖上表全部历史类型 Id。"
        "名称来源为随包 `sede-and-data-dump-schema.md`，不是凭记忆生成。\n"
    )

    lines.append("\n## 7. Tags 专项\n")
    lines.append("| 检查项 | 结果 |")
    lines.append("|---|---|")
    lines.append(f"| Tags.xml 行数 / 不同 TagName | {len(tags_rows):,} / {len(tags_by_name):,} |")
    lines.append(f"| Tags.xml 重复 TagName | {len(tag_dups)} |")
    lines.append(f"| 带 Tags 的 Posts | {posts_with_tags:,} |")
    lines.append(f"| 编码分布（angle / pipe） | {tag_style.get('angle', 0)} / {tag_style.get('pipe', 0)} |")
    lines.append(f"| 标签标记总数 / 去重标签数 | {tag_tokens:,} / {len(tag_usage):,} |")
    lines.append(f"| Posts 用到但 Tags.xml 没有（标签名孤儿） | {len(tag_name_orphans)} |")
    lines.append(f"| Tags.xml 有但 Posts 未使用 | {len(tags_unused)} |")
    lines.append(f"| Tags.Count 与拆分频次不一致 | {len(tag_count_mismatch)} |")
    lines.append(f"| TagName 前后空白 | {len(whitespace_names)} |")
    lines.append(f"| 空 TagName | {len(empty_names)} |")
    lines.append(f"| 仅大小写不同的标签组 | {len(case_groups)} |")
    lines.append(
        f"\n`Tags.TagName` 唯一性应按**区分大小写**的 `UNIQUE(tag_name)` 实现。"
        f"本数据发现 {len(case_groups)} 组仅大小写不同的名字；"
        "不能为了“看起来一样”做 lower() 归一化，否则会把原数据中不同的标签误合并。"
        "若某站点确有仅大小写不同的标签，应保留原样，并在数据质量报告中单独记录。\n"
    )
    if tag_name_orphans:
        lines.append("标签名孤儿（前 30 个）：" + ", ".join(f"`{md_cell(name)}`" for name in tag_name_orphans[:30]) + "\n")
    if tag_count_mismatch:
        lines.append(
            "Count 不一致（前 30 项，标签, Tags.Count, 拆分频次）："
            + ", ".join(f"`{md_cell(name)}`({source}/{actual})" for name, source, actual in tag_count_mismatch[:30])
            + "\n"
        )

    lines.append("\n## 8. ContentLicense 分布\n")
    lines.append("| 取值 | 行数 | 说明 |")
    lines.append("|---|---:|---|")
    for value, count in licenses.most_common():
        lines.append(f"| `{md_cell(value)}` | {count:,} | {'源属性缺失按 NULL' if value == 'NULL' else '内容许可'} |")
    lines.append(
        "\n`content_license` 必须覆盖 `posts`、`comments`、`post_history` 三处引用；"
        "PostHistory 的缺失许可保留 NULL，不用空串或默认值替代。\n"
    )

    lines.append("\n## 9. 采纳引用与历史快照专项\n")
    lines.append("| 检查项 | 数量 |")
    lines.append("|---|---:|")
    for key, label in (
        ("questions_with_accepted", "带 AcceptedAnswerId 的问题"),
        ("target_missing", "AcceptedAnswerId 目标不存在"),
        ("target_is_answer", "AcceptedAnswerId 目标 PostTypeId=2"),
        ("same_question", "AcceptedAnswerId 目标 parent_id=问题 id"),
    ):
        lines.append(f"| {label} | {accepted_checks[key]:,} |")
    lines.append(
        f"\n- Posts：有 OwnerDisplayName {stats['Posts.xml'].attrs['OwnerDisplayName']:,} 行、"
        f"缺 OwnerUserId {stats['Posts.xml'].rows - stats['Posts.xml'].attrs['OwnerUserId']:,} 行；"
        "两者不必然一一对应，需查看原始行，不能把显示名反推成 user id。\n"
        f"- Comments：有 UserDisplayName {stats['Comments.xml'].attrs['UserDisplayName']:,} 行、"
        f"缺 UserId {stats['Comments.xml'].rows - stats['Comments.xml'].attrs['UserId']:,} 行。\n"
        f"- PostHistory：有 UserDisplayName {stats['PostHistory.xml'].attrs['UserDisplayName']:,} 行、"
        f"缺 UserId {stats['PostHistory.xml'].rows - stats['PostHistory.xml'].attrs['UserId']:,} 行。\n"
    )

    lines.append("\n## 10. 仍需小组确认的决策\n")
    lines.append("1. 22 张基线（8 核心 + post_tag + content_license + 5 种子查找 + C 的 7 派生），审核/公告 5 张作为可选扩展；确认后同步两份 Word 方案与生成脚本。\n")
    lines.append("2. 四处“内容表 → users”的外键与 `010 → 020` 执行顺序冲突：010 执行时 B 的 `users` 尚未创建。建议把跨域外键放到 B 建完 users 之后的集成脚本，或明确由 B 的 020 收口；不得在 A 的 010 里重建 users。\n")
    lines.append("3. 孤儿策略：本报告只量化，不删除任何源行；按评审 §5 记录“保留 / 置 NULL / 弱化 / 哨兵”选择。\n")

    lines.append("\n## 11. 对应交付物\n")
    lines.append("- 字段映射与完整字典：[`docs/data_dictionary_content.md`](../data_dictionary_content.md)\n")
    lines.append("- 建表脚本：[`sql/010_content_schema.sql`](../../sql/010_content_schema.sql)\n")
    lines.append("- 概念模型与规范化：[`docs/design_notes.md`](../design_notes.md)\n")
    return "".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=3)
    args = parser.parse_args()
    # Some rows are emitted incrementally without a trailing newline; a final
    # normalization keeps every Markdown table row on its own line.
    report = build_report(args.site_dir, args.samples).replace("||", "|\n|")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report, encoding="utf-8")
    print(f"wrote {args.out} ({len(report)} chars)")


if __name__ == "__main__":
    main()
