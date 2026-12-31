#!/usr/bin/env python3
"""Build the editable ER diagram (A5).

Output: docs/er_model.drawio (single page, 22 baseline tables + 5 optional
review/notice tables).  The optional tables are drawn with a dashed border
because they are not built from the current dump.  The PNG next to it is
exported from this file by the reviewer's draw.io / diagram exporter.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

WIDTH = 380
COL_X = [60 + i * 440 for i in range(7)]

COLORS = {
    "content": ("#E8F1FB", "#2F5597"),
    "lookup": ("#F3F6FB", "#6C8EBF"),
    "user": ("#FFF2CC", "#B45F06"),
    "derived": ("#E2EFDA", "#548235"),
    "optional": ("#F2F2F2", "#666666"),
}

TABLES: dict[str, dict[str, Any]] = {
    # A content domain
    "post_types": {"kind": "lookup", "fields": ["PK id : smallint", "name : text (UK)"], "pos": (1, 0), "title": "post_types"},
    "link_types": {"kind": "lookup", "fields": ["PK id : smallint", "name : text (UK)"], "pos": (2, 0), "title": "link_types"},
    "history_types": {"kind": "lookup", "fields": ["PK id : smallint", "name : text (UK)"], "pos": (3, 0), "title": "history_types"},
    "content_license": {"kind": "lookup", "fields": ["PK code : varchar(64)", "name : text", "url : text"], "pos": (4, 0), "title": "content_license"},
    "tags": {"kind": "content", "fields": ["PK id : bigint", "UK tag_name : varchar(35)", "count : integer", "FK excerpt_post_id : bigint NULL", "FK wiki_post_id : bigint NULL"], "pos": (0, 0), "title": "tags"},
    "post_tag": {"kind": "content", "fields": ["PK/FK post_id : bigint", "PK/FK tag_id : bigint"], "pos": (0, 1), "title": "post_tag"},
    "posts": {"kind": "content", "fields": ["PK id : bigint", "FK post_type_id : smallint", "FK accepted_answer_id : bigint NULL (self)", "FK parent_id : bigint NULL (self)", "FK owner_user_id : bigint NULL", "FK last_editor_user_id : bigint NULL", "FK content_license : varchar(64) NULL", "score : integer", "creation_date : timestamptz", "body : text", "title : varchar(300) NULL"], "pos": (1, 1), "title": "posts"},
    "post_links": {"kind": "content", "fields": ["PK id : bigint", "FK post_id : bigint", "FK related_post_id : bigint", "FK link_type_id : smallint", "creation_date : timestamptz"], "pos": (2, 1), "title": "post_links"},
    "post_history": {"kind": "content", "fields": ["PK id : bigint", "FK post_id : bigint", "FK post_history_type_id : smallint", "revision_guid : uuid", "FK user_id : bigint NULL", "user_display_name : varchar(150) NULL", "comment : text NULL", "text : text NULL", "FK content_license : varchar(64) NULL"], "pos": (3, 1), "title": "post_history"},
    "comments": {"kind": "content", "fields": ["PK id : bigint", "FK post_id : bigint", "FK user_id : bigint NULL", "score : integer", "creation_date : timestamptz", "user_display_name : varchar(150) NULL", "FK content_license : varchar(64) NULL"], "pos": (4, 1), "title": "comments"},
    # B user interaction domain
    "users": {"kind": "user", "fields": ["PK id : bigint", "UK account_id : bigint NOT NULL", "display_name : varchar(150)", "reputation : integer", "creation_date : timestamptz", "row id=-1 : sentinel"], "pos": (0, 2), "title": "users"},
    "badges": {"kind": "user", "fields": ["PK id : bigint", "FK user_id : bigint", "name : text", "date : timestamptz", "class : smallint", "tag_based : boolean"], "pos": (1, 2), "title": "badges"},
    "votes": {"kind": "user", "fields": ["PK id : bigint", "FK post_id : bigint", "FK user_id : bigint NULL", "FK vote_type_id : smallint", "bounty_amount : integer NULL"], "pos": (2, 2), "title": "votes"},
    "vote_types": {"kind": "lookup", "fields": ["PK id : smallint", "name : text"], "pos": (3, 2), "title": "vote_types"},
    "close_reason_types": {"kind": "lookup", "fields": ["PK id : smallint", "name : text", "note : dictionary only"], "pos": (4, 2), "title": "close_reason_types"},
    # C derived/governance domain
    "import_batch": {"kind": "derived", "fields": ["PK id : bigint", "batch_name : text", "status : text", "rows_loaded : bigint", "source_sha256 : text NULL"], "pos": (0, 3), "title": "import_batch"},
    "audit_log": {"kind": "derived", "fields": ["PK id : bigint", "occurred_at : timestamptz", "actor : text", "action : text", "object_type : text"], "pos": (1, 3), "title": "audit_log"},
    "analysis_job": {"kind": "derived", "fields": ["PK id : bigint", "job_name : text", "rq_code : text", "status : text", "params : jsonb"], "pos": (2, 3), "title": "analysis_job"},
    "analysis_result": {"kind": "derived", "fields": ["PK id : bigint", "FK job_id : bigint", "row_no : integer", "payload : jsonb"], "pos": (3, 3), "title": "analysis_result"},
    "tag_stats": {"kind": "derived", "fields": ["PK/FK tag_id : bigint", "question_count : bigint", "answer_count : bigint", "post_count : bigint", "avg_score : numeric (generated)"], "pos": (4, 3), "title": "tag_stats"},
    "tag_cooccurrence": {"kind": "derived", "fields": ["PK/FK tag_a_id : bigint", "PK/FK tag_b_id : bigint", "cooccurrence_count : bigint", "CHECK tag_a_id < tag_b_id"], "pos": (5, 3), "title": "tag_cooccurrence"},
    "user_activity_summary": {"kind": "derived", "fields": ["PK/FK user_id : bigint", "question_count : bigint", "answer_count : bigint", "comment_count : bigint", "vote_given_count : bigint", "badge_count : bigint"], "pos": (6, 3), "title": "user_activity_summary"},
    # Optional review/notice domain (not built from current dump)
    "post_notice_types": {"kind": "optional", "fields": ["PK id : smallint", "name : text (UK)"], "pos": (0, 4), "title": "post_notice_types"},
    "post_notices": {"kind": "optional", "fields": ["PK id : bigint", "FK post_id : bigint", "FK post_notice_type_id : smallint", "FK owner_user_id : bigint NULL"], "pos": (1, 4), "title": "post_notices"},
    "review_task_types": {"kind": "optional", "fields": ["PK id : smallint", "name : text (UK)"], "pos": (2, 4), "title": "review_task_types"},
    "review_tasks": {"kind": "optional", "fields": ["PK id : bigint", "FK post_id : bigint", "FK review_task_type_id : smallint", "state : smallint"], "pos": (3, 4), "title": "review_tasks"},
    "review_task_results": {"kind": "optional", "fields": ["PK id : bigint", "FK review_task_id : bigint", "FK user_id : bigint NULL", "result_type_id : smallint"], "pos": (4, 4), "title": "review_task_results"},
}

# (source, target, label, kind).  Source is the N side unless the label says
# otherwise; the draw.io edge carries the cardinality text and ER arrowheads.
EDGES: list[tuple[str, str, str, str]] = [
    # content domain
    ("posts", "post_types", "N:1", "lookup"),
    ("posts", "content_license", "N:0..1", "lookup"),
    ("comments", "posts", "N:1", "content"),
    ("comments", "content_license", "N:0..1", "lookup"),
    ("comments", "users", "N:0..1", "user"),
    ("post_history", "posts", "N:1", "content"),
    ("post_history", "history_types", "N:1", "lookup"),
    ("post_history", "content_license", "N:0..1", "lookup"),
    ("post_history", "users", "N:0..1", "user"),
    ("post_links", "posts", "N:1 (post_id)", "content"),
    ("post_links", "posts", "N:1 (related)", "content"),
    ("post_links", "link_types", "N:1", "lookup"),
    ("tags", "posts", "0..1:1 (excerpt)", "content"),
    ("tags", "posts", "0..1:1 (wiki)", "content"),
    ("post_tag", "posts", "N:1", "content"),
    ("post_tag", "tags", "N:1", "content"),
    # The two self-referencing FKs are marked "(self)" inside the posts box;
    # drawing them as loops in this dense grid adds more overlap than clarity.
    ("posts", "users", "N:0..1 (owner)", "user"),
    ("posts", "users", "N:0..1 (editor)", "user"),
    # B domain
    ("badges", "users", "N:1", "user"),
    ("votes", "posts", "N:1", "user"),
    ("votes", "users", "N:0..1", "user"),
    ("votes", "vote_types", "N:1", "lookup"),
    # C domain
    ("analysis_result", "analysis_job", "N:1", "derived"),
    ("tag_stats", "tags", "1:1", "derived"),
    ("tag_cooccurrence", "tags", "N:1 (a)", "derived"),
    ("tag_cooccurrence", "tags", "N:1 (b)", "derived"),
    ("user_activity_summary", "users", "1:1", "derived"),
    # optional review/notice domain
    ("post_notices", "posts", "N:1 (opt)", "optional"),
    ("post_notices", "post_notice_types", "N:1 (opt)", "optional"),
    ("post_notices", "users", "N:0..1 (opt)", "optional"),
    ("review_tasks", "posts", "N:1 (opt)", "optional"),
    ("review_tasks", "review_task_types", "N:1 (opt)", "optional"),
    ("review_task_results", "review_tasks", "N:1 (opt)", "optional"),
    ("review_task_results", "users", "N:0..1 (opt)", "optional"),
]

ROW_Y = {0: 78, 1: 250, 2: 620, 3: 880, 4: 1120}


def table_height(fields: list[str]) -> int:
    return 34 + 22 * len(fields) + 8


def label_for(name: str) -> str:
    table = TABLES[name]
    lines = [f"<b>{html.escape(table['title'])}</b>"]
    lines.extend(html.escape(line) for line in table["fields"])
    return "<br>".join(lines)


def build() -> str:
    cells: list[str] = []
    for name, table in TABLES.items():
        col, row = table["pos"]
        x, y = COL_X[col], ROW_Y[row]
        h = table_height(table["fields"])
        fill, stroke = COLORS[table["kind"]]
        extra = "dashed=1;dashPattern=8 4;" if table["kind"] == "optional" else ""
        style = (
            "rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;"
            "spacingLeft=8;spacingTop=6;fillColor=%s;strokeColor=%s;strokeWidth=2;"
            "fontSize=13;fontFamily=Microsoft YaHei;%s" % (fill, stroke, extra)
        )
        cells.append(
            f'<mxCell id="{name}" value="{html.escape(label_for(name), quote=True)}" '
            f'style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{WIDTH}" height="{h}" as="geometry"/></mxCell>'
        )

    for index, (source, target, label, kind) in enumerate(EDGES, 1):
        fill, stroke = COLORS[kind]
        extra = "dashed=1;dashPattern=6 3;" if kind in {"optional", "lookup"} else ""
        style = (
            "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=ERmandOne;"
            "startArrow=ERzeroToMany;strokeColor=%s;fontSize=11;fontFamily=Microsoft YaHei;%s"
            % (stroke, extra)
        )
        cells.append(
            f'<mxCell id="e{index}" value="{html.escape(label, quote=True)}" style="{style}" '
            f'edge="1" parent="1" source="{source}" target="{target}">'
            '<mxGeometry relative="1" as="geometry"/></mxCell>'
        )

    title = (
        "Stack Exchange 本地数据库 ER（A5） | 22 张基线（彩色）+ 5 张可选审核/公告（灰虚线） | "
        "当前 dump 的审核/公告 XML 缺失，不建空表 | PK/FK/UK 见实体，联系标 N:1 / 0..1 / 1:1"
    )
    cells.append(
        '<mxCell id="title" value="%s" style="text;html=1;align=left;verticalAlign=middle;'
        'fontSize=16;fontStyle=1;fontFamily=Microsoft YaHei;" vertex="1" parent="1">'
        '<mxGeometry x="60" y="18" width="3050" height="30" as="geometry"/></mxCell>'
        % html.escape(title, quote=True)
    )
    legend = (
        "图例：蓝色 = A 内容域（10）；米色 = B 用户互动域（5，B3 已合入 main）；绿色 = C 派生/治理域（7）；"
        "灰色虚线 = 可选审核/公告（5）。自引用：posts.parent_id / posts.accepted_answer_id；"
        "双角色外键：posts.owner_user_id 与 last_editor_user_id、post_links.post_id 与 related_post_id。"
    )
    cells.append(
        '<mxCell id="legend" value="%s" style="text;html=1;align=left;verticalAlign=middle;'
        'fontSize=12;fontFamily=Microsoft YaHei;whiteSpace=wrap;" vertex="1" parent="1">'
        '<mxGeometry x="60" y="1280" width="3050" height="44" as="geometry"/></mxCell>'
        % html.escape(legend, quote=True)
    )
    body = "".join(cells)
    return (
        '<mxfile host="app.diagrams.net" modified="2026-12-31T00:00:00.000Z" '
        'agent="A (A5)" version="24.7.17" type="device">'
        '<diagram id="er-baseline-optional" name="ER 22+5">'
        '<mxGraphModel dx="2400" dy="1500" grid="1" gridSize="10" guides="1" '
        'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
        'pageWidth="3180" pageHeight="1360" math="0" shadow="0">'
        '<root><mxCell id="0"/><mxCell id="1" parent="0"/>'
        + body
        + "</root></mxGraphModel></diagram></mxfile>"
    )


def main() -> None:
    out = Path("docs/er_model.drawio")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
