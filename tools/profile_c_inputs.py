#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C1：从解压后的 Stack Exchange Data Dump 站点目录剖析查找字典与派生输入。

本工具只读 XML 文件，不连接数据库，也不依赖第三方包。它回答 C1 关心的四件事：
  1. 站点目录里实际有哪些 XML（核心 8 文件 / 查找表 / 审核公告表是否存在）；
  2. 查找表（PostTypes、LinkTypes、HistoryTypes、VoteTypes、CloseReasonTypes 等）的行数、
     字段、重复 ID、缺名情况；
  3. 核心文件里枚举值的实际使用情况，以及与查找表的对账（用到但无定义 / 定义了但未用到）；
  4. 派生输入样例：ContentLicense 取值分布、Tags 频次 Top-N、按年份的问答数量与采纳数。

用法：
    python tools/profile_c_inputs.py --site-dir D:\\data\\emacs.stackexchange.com --top 20 \\
        --out docs/profiling/generated/emacs.md

注意：
    * 仅接受解压后的 XML 目录（不处理 7z）；文件名按 Stack Exchange 命名约定匹配。
    * 仅做“值频次/存在性”级别的剖析，不解析 HTML、不做实体解析；因此对海量文件也可流式处理。
    * 输出是 C 任务的资料，不替代 A/B 的完整数据质量报告；判定以实际 dump 文件为准。
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter

# 查找表文件：列名约定用于取 ID/Name；其他列作为“字段列表”展示
LOOKUP_FILES = [
    "PostTypes.xml",
    "LinkTypes.xml",
    "HistoryTypes.xml",
    "VoteTypes.xml",
    "CloseReasonTypes.xml",
    "PostNoticeTypes.xml",
    "ReviewTaskTypes.xml",
]

# 核心枚举列 -> 对应查找表
ENUM_SOURCES = [
    ("Posts.xml", "PostTypeId", "PostTypes.xml"),
    ("PostHistory.xml", "PostHistoryTypeId", "HistoryTypes.xml"),
    ("PostLinks.xml", "LinkTypeId", "LinkTypes.xml"),
    ("Votes.xml", "VoteTypeId", "VoteTypes.xml"),
    ("PostNotices.xml", "PostNoticeTypeId", "PostNoticeTypes.xml"),
    ("ReviewTasks.xml", "ReviewTaskTypeId", "ReviewTaskTypes.xml"),
]

LICENSE_FILES = ["Posts.xml", "Comments.xml", "PostHistory.xml"]
CORE_FILES = ["Posts.xml", "Users.xml", "Comments.xml", "Votes.xml",
              "Badges.xml", "PostHistory.xml", "PostLinks.xml", "Tags.xml"]
TYPE_LABELS = {"1": "问题", "2": "回答"}


def split_tags(value: str):
    """拆分 Posts.Tags：兼容旧版 'a|b' 与 2026 社区版 '<a><b>' 两种编码。

    返回 (tokens, format)，format ∈ {'angle', 'pipe', 'plain', 'empty'}。
    依据：2026-03-31 社区镜像的 bioacoustics 站点 dump 全部为 '<tag1><tag2>'；
    旧文档 / 旧 dump 为 'tag1|tag2'。导入器与 ETL 必须同时兼容两种格式。
    """
    s = value or ""
    if "<" in s and ">" in s:
        tokens = [m.strip() for m in re.findall(r"<([^<>]+)>", s)]
        tokens = [t for t in tokens if t]
        if tokens:
            return tokens, "angle"
    if "|" in s:
        tokens = [t.strip() for t in s.split("|") if t.strip()]
        return tokens, "pipe"
    s = s.strip()
    return ([s], "plain") if s else ([], "empty")


def iter_rows(path: str):
    """流式遍历 <row .../> 属性；边读边清空节点，避免整文件入内存。"""
    context = ET.iterparse(path, events=("start", "end"))
    _, root = next(context)  # root start
    for event, elem in context:
        if event == "end" and elem.tag == "row":
            yield dict(elem.attrib)
            elem.clear()
            root.clear()
    del context


def md(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def profile_lookup(path: str, max_sample: int = 5) -> dict:
    info = {"exists": os.path.isfile(path), "rows": 0, "columns": [], "dup_ids": Counter(),
            "missing_name": 0, "ids": {}, "names": {}, "sample": [], "parse_error": None}
    if not info["exists"]:
        return info
    seen_cols = []
    try:
        for attrs in iter_rows(path):
            info["rows"] += 1
            for key in attrs:
                if key not in seen_cols:
                    seen_cols.append(key)
            idv = (attrs.get("Id") or "").strip()
            namev = (attrs.get("Name") or "").strip()
            if idv:
                info["dup_ids"][idv] += 1
                info["ids"][idv] = namev
            if namev:
                info["names"][idv] = namev
            else:
                info["missing_name"] += 1
            if len(info["sample"]) < max_sample:
                info["sample"].append(attrs)
    except ET.ParseError as exc:  # 损坏文件：给出错误但不中断整个报告
        info["parse_error"] = str(exc)
    info["columns"] = seen_cols
    return info


def enum_usage(path: str, attr: str) -> dict:
    info = {"exists": os.path.isfile(path), "rows": 0, "missing_attr": 0, "used": Counter()}
    if not info["exists"]:
        return info
    try:
        for attrs in iter_rows(path):
            info["rows"] += 1
            if attr not in attrs:
                info["missing_attr"] += 1
                continue
            value = (attrs.get(attr) or "").strip()
            info["used"][value] += 1
    except ET.ParseError as exc:
        info["parse_error"] = str(exc)
    return info


def license_profile(path: str) -> dict:
    info = {"exists": os.path.isfile(path), "rows": 0, "has_attr": 0, "blank": 0,
            "values": Counter()}
    if not info["exists"]:
        return info
    try:
        for attrs in iter_rows(path):
            info["rows"] += 1
            if "ContentLicense" in attrs:
                info["has_attr"] += 1
                value = (attrs.get("ContentLicense") or "").strip()
                if value:
                    info["values"][value] += 1
                else:
                    info["blank"] += 1
    except ET.ParseError as exc:
        info["parse_error"] = str(exc)
    return info


def posts_profile(path: str, top_n: int) -> dict:
    info = {"exists": os.path.isfile(path), "rows": 0, "by_year": Counter(),
            "accepted_by_year": Counter(),
            "questions": 0, "answers": 0, "with_accepted": 0, "answers_per_q": Counter(),
            "tag_freq": Counter(), "tag_format": Counter(), "tagged_posts": 0,
            "blank_tags": 0, "tags_total": 0,
            "tag_tokens": 0, "date_min": None, "date_max": None, "parse_error": None}
    if not info["exists"]:
        return info
    try:
        for attrs in iter_rows(path):
            info["rows"] += 1
            ptype = (attrs.get("PostTypeId") or "").strip()
            date = (attrs.get("CreationDate") or "").strip()
            year = date[:4] if len(date) >= 4 and date[:4].isdigit() else "未知"
            if date:
                info["date_min"] = date if info["date_min"] is None or date < info["date_min"] else info["date_min"]
                info["date_max"] = date if info["date_max"] is None or date > info["date_max"] else info["date_max"]
            if ptype in TYPE_LABELS:
                info["by_year"][(year, ptype)] += 1
            if ptype == "1":
                info["questions"] += 1
                if (attrs.get("AcceptedAnswerId") or "").strip():
                    info["with_accepted"] += 1
                    info["accepted_by_year"][year] += 1
                underflow = (attrs.get("AnswerCount") or "").strip() or "0"
                info["answers_per_q"][underflow] += 1
            elif ptype == "2":
                info["answers"] += 1
            tags = attrs.get("Tags")
            if tags is None:
                continue
            if not tags.strip():
                info["blank_tags"] += 1
                continue
            tokens, fmt = split_tags(tags)
            if not tokens:
                info["blank_tags"] += 1
                continue
            info["tagged_posts"] += 1
            info["tag_format"][fmt] += 1
            info["tags_total"] += len(tokens)
            for part in tokens:
                info["tag_freq"][part] += 1
                info["tag_tokens"] += 1
    except ET.ParseError as exc:
        info["parse_error"] = str(exc)
    info["top_tags"] = info["tag_freq"].most_common(top_n)
    return info


def tags_table_profile(path: str) -> dict:
    """Tags.xml 的 TagName / Count 概况，用于和 Posts.Tags 对账（标签名孤儿 / Count 差异）。"""
    info = {"exists": os.path.isfile(path), "rows": 0, "names": set(), "counts": {},
            "dup_names": Counter(), "parse_error": None}
    if not info["exists"]:
        return info
    try:
        for attrs in iter_rows(path):
            info["rows"] += 1
            name = (attrs.get("TagName") or "").strip()
            if not name:
                continue
            if name in info["names"]:
                info["dup_names"][name] += 1
            info["names"].add(name)
            try:
                info["counts"][name] = int((attrs.get("Count") or "0").strip() or 0)
            except ValueError:
                info["counts"][name] = None
    except ET.ParseError as exc:
        info["parse_error"] = str(exc)
    return info


def markdown_report(site_dir: str, top_n: int, lookups: dict, enums: list, licenses: dict,
                    posts: dict, tags_table: dict) -> str:
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines: list[str] = []
    add = lines.append

    add("# C1 剖析报告：查找字典与派生输入\n")
    add(f"- 生成时间：{now}")
    add(f"- 站点目录：`{site_dir}`")
    add(f"- 说明：由 `tools/profile_c_inputs.py` 生成；只读 XML、不连接数据库。")
    add("- 口径：公开 dump 的文件清单随版本而变；缺失文件以“实际清单”为准，不按 SEDE 全量 schema 推断。\n")

    add("## 1  文件清单\n")
    add("| 文件 | 是否存在 | 大小（字节） | 角色 |")
    add("|---|---:|---:|---|")
    all_files = set(CORE_FILES) | set(LOOKUP_FILES) | {f for f, _, _ in ENUM_SOURCES}
    for name in sorted(all_files):
        p = os.path.join(site_dir, name)
        exists = os.path.isfile(p)
        size = os.path.getsize(p) if exists else ""
        role = "核心 8 文件" if name in CORE_FILES else ("查找表" if name in LOOKUP_FILES else "枚举来源")
        add(f"| `{name}` | {'是' if exists else '否'} | {size} | {role} |")
    add("")
    existing = [n for n in all_files if os.path.isfile(os.path.join(site_dir, n))]
    add(f"实际找到 {len(existing)} / {len(all_files)} 个候选文件；"
        "若核心文件缺失，A/B 的表建库与导入范围需同步缩减，C 的派生表只基于现存文件计算。\n")

    add("## 2  查找表剖析\n")
    add("| 查找表 | 存在 | 行数 | 字段 | 重复 ID 数 | 缺 Name 行数 | 解析错误 |")
    add("|---|---:|---:|---|---:|---:|---|")
    for fname in LOOKUP_FILES:
        info = lookups[fname]
        dup = sum(1 for n in info["dup_ids"].values() if n > 1) if info["exists"] else ""
        cols = ", ".join(info["columns"]) if info["exists"] else "—"
        add(f"| `{fname}` | {'是' if info['exists'] else '否'} | {info['rows']} | {md(cols)} | "
            f"{dup} | {info['missing_name'] if info['exists'] else ''} | {md(info['parse_error'] or '')} |")
    add("")
    for fname in LOOKUP_FILES:
        info = lookups[fname]
        if not info["exists"]:
            continue
        add(f"### {fname}")
        add(f"- 行数 {info['rows']}，ID 数 {len(info['ids'])}；"
            f"ID→Name 样例：" + ("；".join(f"{k}={v}" for k, v in list(info["ids"].items())[:8]) or "（Name 列为空）"))
        if info["sample"]:
            add("- 前几行样例：")
            for row in info["sample"]:
                add("  - `" + md("; ".join(f"{k}={v}" for k, v in row.items()))[:500] + "`")
        add("")
    add("> 若上述文件在真实 dump 中不存在（评审提示可能只提供 8 个核心 XML），"
        "按 docs/decisions.md 的 D-001：查找表由核心文件枚举值 + 官方 schema 名称种子化，或保留为空字典并记录。\n")

    add("## 3  枚举引用与查找表对账\n")
    add("| 来源文件 | 属性 | 文件存在 | 行数 | 缺该属性行数 | 不同取值数 | 对账结果（查找表缺失时列实际取值） | 查找表定义但未用到 | 备注 |")
    add("|---|---|---|---:|---:|---:|---|---|---|")
    for src_file, attr, lookup_file in ENUM_SOURCES:
        info = enums[(src_file, attr)]
        lookup = lookups.get(lookup_file)
        if not info["exists"]:
            add(f"| `{src_file}` | {attr} | 否 | | | | | | 跳过 |")
            continue
        used = set(info["used"].keys())
        if lookup and lookup["exists"] and lookup["ids"]:
            defined = set(lookup["ids"].keys())
            miss = sorted(used - defined)
            unused = sorted(defined - used)
            miss_text = ", ".join(f"{x} (n={info['used'][x]})" for x in miss[:12]) or "无"
            unused_text = ", ".join(unused[:12]) or "无"
            note = f"对账 `{lookup_file}`"
            if info.get("parse_error"):
                note += "；解析错误"
        else:
            used_items = ", ".join(f"{k or '(空)'}(n={v})" for k, v in info["used"].most_common())
            miss_text = "（查找表缺失，无法对账）实际取值：" + (used_items or "无")
            unused_text = "—"
            note = f"缺少 `{lookup_file}`"
        add(f"| `{src_file}` | {attr} | 是 | {info['rows']} | {info['missing_attr']} | {len(used)} | "
            f"{md(miss_text)} | {md(unused_text)} | {note} |")
    add("")
    add("说明：`CloseReasonTypes.xml` 在公开 dump 中可能没有对应的核心引用列（属于字典表），"
        "单独保留为字典；不作为枚举对账行。\n")

    add("## 4  ContentLicense 取值分布（派生输入：content_license）\n")
    add("| 文件 | 存在 | 行数 | 含 ContentLicense 属性的行 | 空值行 | 取值种数 | Top 取值（次数） |")
    add("|---|---:|---:|---:|---:|---:|---|")
    for fname in LICENSE_FILES:
        info = licenses[fname]
        top = "; ".join(f"{md(k)} ({v})" for k, v in info["values"].most_common(8))
        add(f"| `{fname}` | {'是' if info['exists'] else '否'} | {info['rows']} | {info['has_attr']} | "
            f"{info['blank']} | {len(info['values'])} | {md(top) or '—'} |")
    add("")
    add("派生规则：三个文件的 ContentLicense 去重后写入 `content_license`；"
        "`Posts`、`Comments`、`PostHistory` 各自以外键引用。若某文件没有该属性，则其内容许可列按 NULL 处理并在字典中说明。\n")

    add("## 5  标签频次与问答输入（派生输入：tag_stats / tag_cooccurrence / user_activity_summary）\n")
    if not posts["exists"]:
        add("`Posts.xml` 不存在，跳过本节。\n")
    else:
        add(f"- Posts 行数：{posts['rows']}；问题：{posts['questions']}；回答：{posts['answers']}；"
            f"有问题采纳答案引用的问题：{posts['with_accepted']}")
        add(f"- 创建时间范围（按 ISO 字符串比较）：{posts['date_min'] or '—'} ~ {posts['date_max'] or '—'}")
        add(f"- 带 Tags 的帖子：{posts['tagged_posts']}；空 Tags：{posts['blank_tags']}；"
            f"标签标记总数：{posts['tags_total']}（去空后 {posts['tag_tokens']}）；不同标签：{len(posts['tag_freq'])}")
        fmt_text = ", ".join(f"{k}={v}" for k, v in posts["tag_format"].items()) or "—"
        add(f"- Tags 编码（Posts.xml 中含 Tags 的帖子数）：{fmt_text}；"
            "`angle` 表示 `<tag1><tag2>`，`pipe` 表示 `tag1|tag2`（兼容两种格式）")
        add("")
        add("### 5.1 标签频次 Top-" + str(top_n))
        add("| 排名 | 标签 | 出现次数（问题数，按 Posts.Tags 统计） |")
        add("|---:|---|---:|")
        for i, (tag, count) in enumerate(posts["top_tags"], 1):
            add(f"| {i} | {md(tag)} | {count} |")
        add("")
        add("> 说明：该统计来自 `Posts.Tags` 字符串拆分，不依赖 `Tags.xml` 的 `Count`；"
            "`Tags.Count` 与拆分结果不一致应写入数据质量记录（A/B 复核）。\n")
        add("### 5.2 按年份的问答数量（问题 / 回答 / 带 AcceptedAnswerId 的问题）")
        years = sorted({y for (y, _t) in posts["by_year"].keys()})
        add("| 年份 | 问题 | 回答 | 带 AcceptedAnswerId 的问题 |")
        add("|---|---:|---:|---:|")
        for y in years:
            add(f"| {md(y)} | {posts['by_year'].get((y, '1'), 0)} | {posts['by_year'].get((y, '2'), 0)} | "
                f"{posts['accepted_by_year'].get(y, 0)} |")
        add("")
        add(f"说明：带 AcceptedAnswerId 的问题总数 {posts['with_accepted']} / 问题总数 {posts['questions']}；"
            "该属性只表示源数据中存在采纳引用，是否指向同题回答由 B 的触发器与数据质量检查验证。\n")
        add("### 5.3 问题回答数分布（AnswerCount 属性，仅作派生输入观察）")
        add("| AnswerCount | 问题数 |")
        add("|---|---:|")
        for k in sorted(posts["answers_per_q"].keys(), key=lambda x: (int(x) if x.isdigit() else 10**9)):
            add(f"| {md(k)} | {posts['answers_per_q'][k]} |")
        add("")
        add("> 注意：Posts.AnswerCount 是源数据计数，可能与被采纳/被删除的答案不一致；"
            "派生表 `tag_stats`、`user_activity_summary` 一律按实际行聚合，不采用源计数字段（除非 RQ 明确要求对比）。\n")

        add("### 5.4 标签名与 Tags.xml 对账（A/B 复核项）")
        if not tags_table["exists"]:
            add("`Tags.xml` 不存在，无法对账。\n")
        else:
            post_names = set(posts["tag_freq"].keys())
            defined = tags_table["names"]
            unknown = sorted(post_names - defined)
            unused = sorted(defined - post_names)
            mism = [(n, posts["tag_freq"].get(n), tags_table["counts"].get(n))
                    for n in sorted(post_names & defined)
                    if posts["tag_freq"].get(n) != tags_table["counts"].get(n)]
            add(f"- `Tags.xml`：{tags_table['rows']} 行，{len(defined)} 个不同 TagName，"
                f"重复 TagName {len(tags_table['dup_names'])} 个，缺 TagName 或解析错误需看原始文件"
                + (f"（解析错误：{md(tags_table['parse_error'])}）" if tags_table["parse_error"] else ""))
            add(f"- Posts.Tags 中用到、但 Tags.xml 未定义的标签：{len(unknown)} 个"
                + (f"；示例：{md(', '.join(unknown[:12]))}" if unknown else ""))
            add(f"- Tags.xml 有、但 Posts.Tags 未使用的标签：{len(unused)} 个"
                + (f"；示例：{md(', '.join(unused[:12]))}" if unused else ""))
            add(f"- Tags.Count 与 Posts.Tags 拆分频次不一致：{len(mism)} 个"
                + (f"；示例：" + "; ".join(f"{n}(Posts={a}, Tags.Count={b})" for n, a, b in mism[:8]) if mism else ""))
            add("")
            add("> 说明：`Tags.xml` 的 Count 可能包含已删除内容或历史口径，与当前 Posts.Tags 拆分频次不一致不等于错误；"
                "“标签名孤儿”（Posts 用到但 Tags.xml 无定义）应优先在 A/B 的数据质量报告中核实。\n")

    add("## 6  与 C 派生表的关系与后续动作\n")
    add("- **Tags 编码**：2026-03-31 社区镜像实测为 `<tag1><tag2>`（旧 dump / 旧文档为 `tag1|tag2`）；"
        "A/B 的 `post_tag` 拆分与 B 的导入器必须同时兼容两种格式（见 docs/decisions.md D-014）。")
    add("- `tag_stats` / `tag_cooccurrence` 的输入：`Posts`（post_type_id、score、creation_date）、`Tags`、`post_tag`（由 Posts.Tags 拆分）。")
    add("- `user_activity_summary` 的输入：`Users`、`Posts`、`Comments`、`Votes`、`Badges`。")
    add("- `content_license` 的输入：Posts/Comments/PostHistory 的 `ContentLicense`；若文件/属性缺失，按 NULL 处理。")
    add("- `analysis_job` / `analysis_result` / `import_batch` / `audit_log` 不来自 dump 值频次，由过程与 ETL 写入。")
    add("- 真实 dump 实测（bioacoustics，2026-03-31 社区镜像）：只有 8 个核心 XML + `license.txt` + `sede-and-data-dump-schema.md`，"
        "没有独立的查找表 / 审核公告 XML；查找表需 A/B 用官方 schema 名称 + 本报告的实际枚举值种子化。")
    add("- 待办：若改用其他站点或官方 archive.org 版本，先在真实 dump 目录上重跑本工具，并核对文件清单与 Tags 编码；"
        "把生成的报告替换/补充 `docs/profiling/lookups.md` 与 `docs/profiling/derived_inputs.md` 的结论。\n")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="C1：Stack Exchange dump 查找字典与派生输入剖析（只读 XML）")
    parser.add_argument("--site-dir", required=True, help="解压后的站点目录（含 *.xml）")
    parser.add_argument("--top", type=int, default=20, help="标签频次 Top-N（默认 20）")
    parser.add_argument("--out", help="输出 Markdown 文件路径（默认只打印到 stdout）")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.site_dir):
        print(f"ERROR: site-dir 不存在或不是目录：{args.site_dir}", file=sys.stderr)
        return 2

    lookups = {fname: profile_lookup(os.path.join(args.site_dir, fname)) for fname in LOOKUP_FILES}
    enums = {(src, attr): enum_usage(os.path.join(args.site_dir, src), attr)
             for src, attr, _ in ENUM_SOURCES}
    licenses = {fname: license_profile(os.path.join(args.site_dir, fname)) for fname in LICENSE_FILES}
    posts = posts_profile(os.path.join(args.site_dir, "Posts.xml"), args.top)
    tags_table = tags_table_profile(os.path.join(args.site_dir, "Tags.xml"))

    report = markdown_report(args.site_dir, args.top, lookups, enums, licenses, posts, tags_table)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(report)
        print(f"written: {args.out}")
    else:
        sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
