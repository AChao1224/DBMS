"""Build the final 12-page defense deck.

Usage: python make_final_ppt.py
Output: StackExchange项目_答辩演示.pptx
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

BASE = Path(__file__).resolve().parent
OUT = BASE / "StackExchange项目_答辩演示.pptx"
ER = BASE / "docs" / "er_model.png"
SHOTS = BASE / "docs" / "screenshots"

NAVY = RGBColor(0x1F, 0x38, 0x64)
NAVY2 = RGBColor(0x2E, 0x55, 0x8C)
ACCENT = RGBColor(0x2F, 0x8F, 0x7E)
ORANGE = RGBColor(0xD9, 0x6B, 0x3A)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
LIGHT2 = RGBColor(0xE8, 0xEF, 0xF7)
GRAY = RGBColor(0x59, 0x59, 0x59)
DARK = RGBColor(0x22, 0x22, 0x22)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Microsoft YaHei"

W, H = 13.333, 7.5
prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


def rect(slide, x, y, w, h, fill, line=None, radius=True, transparency=0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if transparency:
        s.fill.transparency = transparency
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def textbox(slide, x, y, w, h, paragraphs, size=14, color=DARK, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=4, line_spacing=1.05,
            margins=(0.08, 0.04, 0.08, 0.04)):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    items = paragraphs if isinstance(paragraphs, list) else [paragraphs]
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(spacing)
        p.line_spacing = line_spacing
        if isinstance(item, tuple):
            txt, opts = item
        else:
            txt, opts = item, {}
        r = p.add_run()
        r.text = txt
        r.font.name = FONT
        r.font.size = Pt(opts.get("size", size))
        r.font.bold = opts.get("bold", bold)
        r.font.italic = opts.get("italic", False)
        r.font.color.rgb = opts.get("color", color)
    return tb


def add_slide_base(title, num, subtitle=None):
    slide = prs.slides.add_slide(BLANK)
    rect(slide, 0, 0, W, 0.9, NAVY, radius=False)
    rect(slide, 0, 0.9, W, 0.06, ACCENT, radius=False)
    textbox(slide, 0.55, 0.17, 10.9, 0.58, [title], size=22, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    if subtitle:
        textbox(slide, 0.55, 1.04, 12.2, 0.4, [subtitle], size=12, color=GRAY)
    # page number + footer
    textbox(slide, 12.0, 7.03, 0.8, 0.3, [f"{num:02d} / 12"], size=9, color=GRAY, align=PP_ALIGN.RIGHT)
    textbox(slide, 0.55, 7.03, 7.0, 0.3, ["Stack Exchange 逆向工程与本地数据库设计"], size=9, color=GRAY)
    return slide


def bullets(slide, x, y, w, h, items, size=14, color=DARK, bullet="• ", spacing=7, line_spacing=1.12):
    paras = []
    for item in items:
        if isinstance(item, tuple):
            txt, opts = item
        else:
            txt, opts = item, {}
        prefix = "" if opts.get("no_bullet") else bullet
        paras.append((prefix + txt, opts))
    return textbox(slide, x, y, w, h, paras, size=size, color=color, spacing=spacing, line_spacing=line_spacing)


def card(slide, x, y, w, h, heading, body_items, head_color=NAVY, fill=LIGHT, head_size=15, body_size=12, body_color=DARK, gap_bullet=True):
    rect(slide, x, y, w, h, fill)
    textbox(slide, x + 0.16, y + 0.12, w - 0.32, 0.4, [heading], size=head_size, color=head_color, bold=True)
    paras = [(("• " if gap_bullet else "") + it, {}) for it in body_items]
    textbox(slide, x + 0.16, y + 0.58, w - 0.32, h - 0.66, paras, size=body_size, color=body_color, spacing=4, line_spacing=1.08)


def add_table(slide, x, y, w, h, rows, col_widths=None, font_size=10.5, header_fill=NAVY, band=LIGHT2):
    table_shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    table = table_shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            cell.text = ""
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(val)
            run.font.name = FONT
            run.font.size = Pt(font_size)
            run.font.bold = (r == 0)
            run.font.color.rgb = WHITE if r == 0 else DARK
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if r == 0 else (band if r % 2 == 0 else WHITE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return table


def add_picture_fit(slide, path, x, y, max_w, max_h):
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    left = x + (max_w - w) / 2
    top = y + (max_h - h) / 2
    return slide.shapes.add_picture(str(path), Inches(left), Inches(top), Inches(w), Inches(h))


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_big_stat(slide, x, y, w, h, number, label, color=NAVY, fill=LIGHT):
    rect(slide, x, y, w, h, fill)
    textbox(slide, x + 0.08, y + 0.12, w - 0.16, 0.55, [number], size=26, color=color, bold=True, align=PP_ALIGN.CENTER)
    textbox(slide, x + 0.08, y + 0.72, w - 0.16, 0.4, [label], size=11, color=GRAY, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------------------
# Slide 1 cover
# ---------------------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, W, H, NAVY, radius=False)
rect(s, 0, 0, 0.16, H, ACCENT, radius=False)
textbox(s, 0.9, 1.15, 11.5, 0.4, ["《数据库实践》课程设计 · 第二大类第 2 题"], size=15, color=RGBColor(0xC9, 0xD6, 0xE8))
textbox(s, 0.9, 1.7, 11.6, 1.4, ["Stack Exchange 逆向工程", "与本地数据库设计"], size=40, color=WHITE, bold=True, spacing=6, line_spacing=1.0)
rect(s, 0.95, 3.65, 2.2, 0.05, ACCENT, radius=False)
textbox(s, 0.95, 3.85, 11.5, 0.5, ["从 Data Dump 到可复现的本地关系数据库"], size=18, color=RGBColor(0xD9, 0xE2, 0xF0))
textbox(s, 0.95, 4.75, 11.5, 1.2, [
    "数据：bioacoustics.stackexchange.com · 2026-03-31 社区镜像",
    "成员：张惜惟（建模与需求）　殷启超（物理实现与性能）　刘子城（数据治理与交付）",
    "完成日期：2026-12-29",
], size=13, color=RGBColor(0xD9, 0xE2, 0xF0), spacing=6)
textbox(s, 0.95, 6.55, 11.5, 0.4, ["22 张基线表 · 6 视图 + 4 过程 + 3 触发器 + 1 函数 · 真实数据全链路验证"], size=12, color=RGBColor(0xA9, 0xBC, 0xD6))
notes(s, "开场：本项目的目标是对 Stack Exchange Data Dump 做逆向工程，设计并实现一个可复现的本地关系数据库。数据用 bioacoustics 站点，最终形成 22 张基线表，并完成真实数据上的建库、导入、分析与安全测试。")

# ---------------------------------------------------------------------------
# Slide 2 data source & reverse
# ---------------------------------------------------------------------------
s = add_slide_base("从 XML 转储到本地关系库：先分析，再建模", 2, "数据源与逆向思路（张惜惟）")
add_big_stat(s, 0.55, 1.55, 2.85, 1.35, "1,859", "Posts（583 问题 / 1,228 回答）")
add_big_stat(s, 3.55, 1.55, 2.85, 1.35, "3,874", "Users（含 Id=-1 哨兵）", color=ACCENT)
add_big_stat(s, 6.55, 1.55, 2.85, 1.35, "28,294", "ETL 装载行数（0 拒收）", color=ORANGE)
add_big_stat(s, 9.55, 1.55, 3.2, 1.35, "8", "核心 XML（无查找/审核 XML）", color=NAVY2)

bullets(s, 0.65, 3.25, 6.0, 3.25, [
    ("8 个核心文件：Posts、Users、Comments、Votes、Badges、PostHistory、PostLinks、Tags；无查找表/审核公告 XML", {}),
    ("查表缺失 → 种子化并覆盖实际值；审核/公告 5 表不建空表（22 张基线，有文件时 27 张）", {}),
    ("实际数据修正了旧文档：Tags 为 `<tag1><tag2>`，不是 `tag1|tag2`", {}),
    ("Users 只有 12 个真实字段，没有 email_hash / profile_image_url / age", {}),
], size=13, spacing=8)
card(s, 7.0, 3.25, 5.75, 3.25, "三条关键逆向发现", [
    "Tags：583/583 为 `<a><b>`，ETL 同时兼容旧 `a|b`",
    "Users.Id=-1 是 Community 哨兵行，内容表的 -1 引用不是孤儿",
    "Posts 无 FavoriteCount、Tags 无 IsModeratorOnly/IsRequired；RevisionGUID 一组多行（803 组重复）",
], body_size=12, head_color=ACCENT)
notes(s, "先看数据再建模：8 个核心 XML 全部存在，但查找表和审核公告 XML 缺失。由此确定 22 张基线而不是为了 27 建空表。数据本身还纠正了几处旧文档：Tags 实际是尖括号格式；Users 有 -1 哨兵行；真实 Users 没有 EmailHash 等字段。")

# ---------------------------------------------------------------------------
# Slide 3 requirements & RQs
# ---------------------------------------------------------------------------
s = add_slide_base("四类使用者、八个功能需求、三个研究问题", 3, "需求分析与 RQ（张惜惟）")
card(s, 0.55, 1.45, 4.0, 2.85, "RQ1  技术主题演化与标签共现", [
    "热门标签 Top 20、标签共现对、年度趋势",
    "落点：post_tag、tag_stats、tag_cooccurrence",
    "真实结果：206 标签 / 1,273 共现对",
], head_color=NAVY, body_size=11.5)
card(s, 4.67, 1.45, 4.0, 2.85, "RQ2  回答质量与采纳行为", [
    "回答数–采纳率–得分；被采纳 vs 未采纳；是否最高分",
    "落点：posts.accepted_answer_id、votes、触发器",
    "真实结果：false=1,001 / true=227",
], head_color=ACCENT, body_size=11.5)
card(s, 8.79, 1.45, 4.0, 2.85, "RQ3  用户成长与社区参与", [
    "注册年份/声望/徽章与问题、回答、徽章等关系",
    "落点：user_activity_summary",
    "限制：Votes.UserId 仅 8 行有值",
], head_color=ORANGE, body_size=11.5)
card(s, 0.55, 4.55, 12.25, 2.0, "需求与规则", [
    "4 类使用者：研究分析者（只读）、ETL 管理员、DBA、展示用户；8 条功能需求覆盖导入、可追溯、完整性、标签规范化、RQ 支撑、结果留存、只读展示、审计/运维",
    "8 条业务规则：帖子类型/父子、采纳同题回答、标签大小写、被删用户显示名、许可、审核/公告可选、隐私最小化",
    "设计顺序严格遵循：需求分析 → ER → 表 → 索引/触发器/存储过程；数据保真（NULL vs 空串、真实字段优先）",
], fill=LIGHT, head_size=14, body_size=11.5)
notes(s, "需求分四类使用者、八条功能需求和三个研究问题。三个 RQ 不是 PPT 装饰：RQ1 直接决定标签桥接表与共现表；RQ2 依赖采纳自引用、投票与触发器；RQ3 落在用户活跃汇总表。所有需求随后在 ER、约束和派生层有落点。")

# ---------------------------------------------------------------------------
# Slide 4 ER
# ---------------------------------------------------------------------------
s = add_slide_base("22 张基线 + 5 张可选的 ER 骨架", 4, "概念结构设计（张惜惟）")
bullets(s, 0.55, 1.45, 4.3, 5.0, [
    ("内容域（蓝）10 张：posts / comments / post_history / post_links / tags / post_tag / 5 类查找/许可", {}),
    ("用户互动域（米）5 张：users / badges / votes / vote_types / close_reason_types", {}),
    ("派生治理域（绿）7 张：tag_stats / tag_cooccurrence / user_activity_summary / analysis_job / analysis_result / import_batch / audit_log", {}),
    ("可选审核/公告 5 张（灰虚线）：post_notices、post_notice_types、review_tasks、review_task_types、review_task_results", {}),
    ("重点：posts 自引用（parent/accepted）、双角色外键（owner/editor、post_links 两端）、Id=-1 哨兵", {}),
], size=12, spacing=7)
add_picture_fit(s, BASE / "figures" / "fig_er_core.png", 5.05, 1.4, 7.8, 5.05)
textbox(s, 5.05, 6.48, 7.8, 0.5, ["核心 ER 骨架（图：figures/fig_er_core.png；完整 22+5 图见 docs/er_model.png）"], size=9, color=GRAY, align=PP_ALIGN.CENTER)
notes(s, "这张 ER 图是 22 张基线加 5 张可选。重点看三处：posts 是问答共表，parent_id 与 accepted_answer_id 是自引用；标签是 M:N，拆到 post_tag；users 有四个内容引用，但 owner 与 last_editor 是两种角色，不能合并。Users 的 -1 是哨兵行，不是孤儿。")

# ---------------------------------------------------------------------------
# Slide 5 tables & derived
# ---------------------------------------------------------------------------
s = add_slide_base("22 张基线 + 5 张可选：把复杂度放在正确的位置", 5, "表清单、派生层与真实规模（殷启超）")
add_big_stat(s, 0.55, 1.45, 2.5, 1.25, "22", "基线表", color=NAVY)
add_big_stat(s, 3.2, 1.45, 2.5, 1.25, "5", "可选审核/公告（不建）", color=GRAY)
add_big_stat(s, 5.85, 1.45, 2.5, 1.25, "7", "派生/治理表", color=ACCENT)
add_big_stat(s, 8.5, 1.45, 2.3, 1.25, "1,596", "post_tag 行数", color=ORANGE)
add_big_stat(s, 10.95, 1.45, 1.85, 1.25, "53", "索引（含 PK/UK）", color=NAVY2)

add_table(s, 0.55, 2.95, 6.25, 3.5, [
    ["组成", "张数", "代表表"],
    ["核心 XML 表", "8", "posts, users, comments, votes, badges, post_history, post_links, tags"],
    ["桥接 / 许可", "2", "post_tag, content_license"],
    ["种子查找表", "5", "post_types, link_types, history_types, vote_types, close_reason_types"],
    ["派生 / 治理", "7", "tag_stats, tag_cooccurrence, user_activity_summary, analysis_job, analysis_result, import_batch, audit_log"],
], col_widths=[1.45, 0.7, 4.1], font_size=9.5)
card(s, 7.05, 2.95, 5.75, 3.5, "真实规模（bioacoustics）", [
    "核心：Posts 1,859（583 问 / 1,228 答）、Users 3,874、Comments 1,700、Votes 11,069",
    "Badges 4,786、PostHistory 4,688、PostLinks 112、Tags 206",
    "ETL：8 文件、28,294 行、0 拒收；post_tag 1,596；导入约 1.4–2.4s（小站点，仅样本结论）",
    "派生刷新后：tag_stats 206、tag_cooccurrence 1,273、user_activity_summary 3,874",
], head_color=ACCENT, body_size=11)
textbox(s, 0.55, 6.6, 12.2, 0.3, ["口径：当前 dump 无审核/公告 XML → 22 张基线；若文件存在则扩展为 27 张。派生表是可重算的受控冗余。"], size=10, color=GRAY)
notes(s, "表清单按实际数据裁剪：8 张核心表 + post_tag + content_license + 5 张种子查找 + 7 张派生治理表 = 22 张；审核公告 5 张文件缺失不建。真实导入 28,294 行、post_tag 1,596，派生层刷新后 tag_stats 206、共现 1,273、用户汇总 3,874。")

# ---------------------------------------------------------------------------
# Slide 6 normalization & constraints
# ---------------------------------------------------------------------------
s = add_slide_base("规范化：把复杂度放在正确的位置", 6, "1NF–BCNF、受控冗余与关键约束（张惜惟）")
card(s, 0.55, 1.45, 2.9, 2.5, "1NF", ["Posts.Tags 多值拆到 post_tag；最终不保留标签串；post_tag 复合主键"], body_size=11.5)
card(s, 3.6, 1.45, 2.9, 2.5, "2NF", ["post_tag、tag_cooccurrence 等复合键表的非主属性依赖完整键，无部分依赖"], head_color=NAVY2, body_size=11.5)
card(s, 6.65, 1.45, 2.9, 2.5, "3NF", ["类型名放查找表，posts 只存 FK；许可放 content_license；不把标题/用户冗余进评论/历史"], head_color=ACCENT, body_size=11.5)
card(s, 9.7, 1.45, 3.1, 2.5, "BCNF", ["按候选键检查函数依赖；tags(id) 与 tag_name 均为候选键；core 满足 BCNF，例外另论证"], head_color=ORANGE, body_size=11.5)

card(s, 0.55, 4.2, 6.1, 2.45, "受控冗余（有意保留）", [
    "历史快照：owner_display_name、user_display_name（事件当时显示名）",
    "源计数缓存：posts.answer_count/comment_count/view_count/score，tags.count",
    "派生统计：tag_stats / tag_cooccurrence / user_activity_summary（可全量重算；avg_score 为生成列）",
], body_size=11)
card(s, 6.85, 4.2, 5.95, 2.45, "关键约束（真实数据验证）", [
    "posts：类型 FK、问题/回答 CHECK、可延迟自引用 FK；采纳同题由触发器校验",
    "users.account_id UNIQUE；tags.tag_name 区分大小写 UNIQUE",
    "post_history.revision_guid 不建 UK（803 组重复）；votes.post_id 保留 242 个历史孤儿",
], head_color=ACCENT, body_size=11)
notes(s, "规范化不是把表拆得越细越好。1NF 的直接落点是 Tags 拆分；2NF 看复合键；3NF 把类型和许可放字典表；BCNF 检查候选键。真正要说清的是受控冗余：历史快照、源计数缓存与派生统计各有语义，不是规范化失败。约束上，RevisionGUID 不建唯一，采纳同题用触发器。")

# ---------------------------------------------------------------------------
# Slide 7 indexes & performance
# ---------------------------------------------------------------------------
s = add_slide_base("索引与性能：让规划器用上正确的访问路径", 7, "索引设计与 4 组 EXPLAIN（PG16.10，bioacoustics）")
add_table(s, 0.55, 1.45, 8.3, 3.35, [
    ["查询", "基线（未建 040）", "加索引后", "访问路径变化"],
    ["Q1 标签 pam 最近问题", "0.417 ms", "0.319 ms", "post_tag 全扫 → Index Only Scan"],
    ["Q2 问题 121 的回答", "1.112 ms", "0.288 ms", "Seq Scan → Bitmap Index Scan"],
    ["Q3 帖子 2 投票类型", "0.756 ms", "0.362 ms", "Seq Scan → Index Only Scan"],
    ["Q4 用户 1053 投票时间线", "0.807 ms", "0.177 ms", "Seq Scan → Index Scan Backward"],
], col_widths=[2.75, 1.55, 1.35, 2.65], font_size=10)
card(s, 9.1, 1.45, 3.7, 3.35, "设计要点", [
    "19 个 B-tree 索引；总数 53（含 PK/UK、刘子城的局部索引）",
    "遵循查询驱动 + 外键覆盖；不重复刘子城的 030 索引；不加 GIN/全文",
    "先装载后建索引；用 EXPLAIN (ANALYZE, BUFFERS) 对比",
], head_color=NAVY2, body_size=11)

card(s, 0.55, 5.0, 12.25, 1.65, "结论与边界", [
    "Q2–Q4 从 Seq Scan 变为 Index/Bitmap/Index Only Scan，buffer 也明显下降；Q1 的 tags 仅 206 行，规划器仍选 Seq Scan（预期）",
    "当前站点只有 1.86k 帖子、绝对耗时 0.1–1.1 ms：只能说明“索引可被规划器使用”，不能外推大型站点；是否换中等站点待小组确认",
], head_color=ORANGE, body_size=11.5)
notes(s, "索引与性能部分做了 4 组 EXPLAIN 前后对比。Q2–Q4 的访问路径从全表扫描变为索引/位图/仅索引扫描；Q1 的 tags 太小，规划器仍选 Seq Scan 是合理的。站点很小，绝对时间在毫秒级，所以结论是样本级验证，不夸大性能提升。")

# ---------------------------------------------------------------------------
# Slide 8 views, procedures and triggers
# ---------------------------------------------------------------------------
s = add_slide_base("视图、过程、触发器：让派生与约束“住在数据库里”", 8, "视图、过程与触发器（刘子城接管）：对象总账 = 6 视图 + 4 过程 + 3 触发器 + 1 函数")
card(s, 0.55, 1.45, 4.0, 4.05, "6 个视图", [
    "4 个查询视图（050）：v_question_detail、v_tag_usage、v_user_activity、v_import_qc",
    "2 个脱敏视图（080）：v_users_public（7 公开列）、v_audit_public（隐藏 detail）",
    "对外只读入口；不暴露 users 敏感列；v_import_qc 隐藏 note/source_file",
], head_color=NAVY, body_size=11)
card(s, 4.67, 1.45, 4.0, 4.05, "4 个过程 + 1 个函数（060）", [
    "sp_refresh_tag_stats / sp_refresh_tag_cooccurrence / sp_refresh_user_activity：全量重算、幂等",
    "sp_run_analysis：建任务→写 analysis_result→状态流转；失败保留 failed",
    "fn_orphan_report：17 项孤儿检查；真实数据报告 votes.post_id = 242",
], head_color=ACCENT, body_size=11)
card(s, 8.79, 1.45, 4.0, 4.05, "3 个触发器", [
    "trg_accept_answer_check（070）：采纳答案必须同题且是回答（BEFORE INSERT/UPDATE）",
    "trg_tag_stats_inc（070）：post_tag 增删按标签重算；支持 sedb.skip_tag_stats_trigger",
    "trg_users_audit（080）：只记录敏感列“变了哪些”，不记录值",
], head_color=ORANGE, body_size=11)

rect(s, 0.55, 5.7, 12.25, 1.05, LIGHT)
textbox(s, 0.75, 5.8, 11.9, 0.85, [
    "验证：视图、过程与触发器 5 节在真实 bioacoustics 数据（独立库 sedb_c_real，PG14.25；张惜惟、殷启超、刘子城的正式脚本 + ETL 导入）全部 PASS；security 5 节、web 18 项同库 PASS；殷启超在 PG16 合成夹具复跑通过。",
    "唯一 SKIP：真实库已有 fk_votes_post（NOT VALID）阻止注入孤儿；fn_orphan_report 已如实报告 242 条存量孤儿。",
], size=10.5, color=DARK, spacing=3)
notes(s, "刘子城接管视图、过程与触发器后补齐了相关对象。关键点：三个刷新过程幂等；avg_score 是生成列；sp_run_analysis 失败也保留任务；两个业务触发器守同题采纳和标签增量；080 的审计触发器按真实字段修正。真实数据上 b6_objects_tests 5 节全部通过，唯一 SKIP 是外键阻止注入孤儿，函数已经报告 242 条存量。")

# ---------------------------------------------------------------------------
# Slide 9 security
# ---------------------------------------------------------------------------
s = add_slide_base("安全与隐私：权限边界在数据库，不在应用里", 9, "5 个角色、2 个脱敏视图、1 个审计触发器、真实测试证据")
add_table(s, 0.55, 1.45, 7.5, 3.05, [
    ["角色", "读", "写 / 例程"],
    ["db_owner", "全部对象", "DDL / 运维；日常不用于查询"],
    ["etl_writer", "导入所需表与 import_batch", "DML；刷新过程；无 DDL；全量重载需所有者"],
    ["analyst_ro", "20 张非敏感基表 + 6 视图", "不能直读 users/audit_log；可执行刷新与 sp_run_analysis"],
    ["web_ro", "20 张非敏感基表 + 6 视图", "不能读 users/audit_log 基表；不能执行任何例程"],
    ["auditor", "audit_log、import_batch、v_import_qc 等", "只读 + fn_orphan_report"],
], col_widths=[1.15, 2.75, 3.6], font_size=9.5)
card(s, 8.3, 1.45, 4.5, 3.05, "脱敏与审计", [
    "v_users_public：只暴露 id / display_name / reputation / creation_date / views / up_votes / down_votes",
    "v_audit_public：隐藏 detail；完整日志仅 auditor 可读",
    "trg_users_audit：审计 about_me / location / website_url / last_access_date；只记 changed_columns",
    "真实 Users 无 email_hash / profile_image_url / age，不造空列",
], head_color=ACCENT, body_size=10.5)

card(s, 0.55, 4.75, 6.05, 1.95, "应用与导入防护", [
    "只读连接 + 无写路由；Identifier 白名单 + 参数绑定 + Jinja2 自动转义",
    "ETL：lxml iterparse，resolve_entities=False、no_network=True、load_dtd=False（防 XXE）",
    "凭据只放环境变量；.env* / data/ / .venv 不入 Git",
], body_size=10.5)
card(s, 6.8, 4.75, 6.0, 1.95, "测试证据", [
    "security_tests 5 节 PASS（真实数据 + PG16）；web smoke 18 项 PASS",
    "web_ro 读 users/audit_log 被拒；敏感列名不出现在页面",
    "4 个查询视图 + 2 个脱敏视图的全部例程收回 PUBLIC EXECUTE，按角色授权",
], head_color=ORANGE, body_size=10.5)
notes(s, "角色分权是最核心的控制：web_ro 和 analyst_ro 都不能直接读 users 基表；前端只能通过 v_users_public 和 v_audit_public 看脱敏列。审计触发器只记录改了哪些列，不记录值。安全测试在真实数据和 PG16 上都 5 节通过，前端冒烟 18 项通过。")

# ---------------------------------------------------------------------------
# Slide 10 frontend
# ---------------------------------------------------------------------------
s = add_slide_base("前端：用最小代码证明数据库权限真的生效", 10, "只读列表页（Flask）")
# crop screenshots to make them readable on the slide
try:
    idx = Image.open(SHOTS / "real_index.png")
    top_crop = idx.crop((0, 0, idx.width, 720))
    top_crop.save(SHOTS / "real_index_top.png")
    bottom_crop = idx.crop((0, 1450, idx.width, idx.height))
    bottom_crop.save(SHOTS / "real_index_views.png")
    add_picture_fit(s, SHOTS / "real_index_top.png", 6.55, 1.4, 6.25, 2.5)
    add_picture_fit(s, SHOTS / "real_index_views.png", 6.55, 4.05, 6.25, 2.5)
    textbox(s, 6.55, 6.65, 6.25, 0.3, ["真实数据首页：20 张基表 + 6 个脱敏/查询视图（左滑查看完整列表）"], size=8.5, color=GRAY, align=PP_ALIGN.CENTER)
except Exception as exc:  # pragma: no cover
    print("screenshot prepare failed:", exc)

card(s, 0.55, 1.45, 5.7, 2.05, "能力", [
    "GET / 对象清单；GET /object/<name>?page=N 分页；GET /healthz 存活检查",
    "动态对象发现：pg_class + has_table_privilege；列来自 pg_attribute",
    "按主键排序、LIMIT PAGE_SIZE+1 判断下一页、不做 COUNT(*)；NULL 显示“—”；长文本截断 240 字符",
], head_size=15, body_size=10.5)
card(s, 0.55, 3.65, 5.7, 2.0, "安全", [
    "连接默认只读；web_ro 无 users/audit_log 基表权限；无写路由",
    "对象/列名只取自元数据白名单；标识符 Identifier、值参数化",
    "Jinja2 自动转义；模板不用 |safe；错误页不回显 DSN",
], head_color=ACCENT, body_size=10.5)
card(s, 0.55, 5.8, 5.7, 1.15, "真实数据冒烟 18 项 PASS", [
    "26 个对象；users/audit_log 返回 404；5 个敏感列名不出现",
], head_color=ORANGE, head_size=14, body_size=10)
notes(s, "前端定位是课程要求的只读列表页。它没有硬编码表名，而是根据数据库权限动态发现对象。真实数据上首页正好 26 个对象：20 张基表 + 6 个视图；users 和 audit_log 基表返回 404；v_users_public 不出现任何敏感列。截图是真实数据测试库的页面。")

# ---------------------------------------------------------------------------
# Slide 11 AI
# ---------------------------------------------------------------------------
s = add_slide_base("AI 贡献：把“生成”变成“可核验的迭代”", 11, "DeepSeek Harness · deepseek-flash · 逐条记录见 ai-log/")
add_big_stat(s, 0.55, 1.45, 2.55, 1.3, "9", "张惜惟的记录条目", color=NAVY)
add_big_stat(s, 3.25, 1.45, 2.55, 1.3, "9", "殷启超的记录条目", color=ACCENT)
add_big_stat(s, 5.95, 1.45, 2.55, 1.3, "11", "刘子城的记录条目", color=ORANGE)
card(s, 8.8, 1.45, 4.0, 1.3, "人工复核", ["AI 不是签字人：人工复核清单仍保留在 ai-log/；本页只报告已执行的自动验证与已落库的修正"], head_color=NAVY2, body_size=10.5, head_size=13)

card(s, 0.55, 3.05, 12.25, 3.3, "真实数据暴露并修正的问题（比“AI 初稿”更有说服力的部分）", [
    "favorite_count：刘子城的 v_question_detail 曾引用不存在的 posts.favorite_count；张惜惟接口复核发现 → 刘子城/殷启超删除该列并重建视图",
    "email_hash / profile_image_url：旧安全脚本引用了真实 Users 不存在的列；用户互动域剖析发现 → 080 审计列改为真实 4 列",
    "Tags 格式：旧文档/工具按 a|b 拆分；真实剖析是 <a><b> → ETL 与查找/派生输入剖析工具兼容两种格式",
    "votes.post_id 孤儿：242 条历史孤儿 → 保留 + NOT VALID FK + 孤儿报告",
    "RQ2 NULL 分组：真实数据出现 third group → 显式处理“未采纳问题”，修复后 false=1,001 / true=227",
], head_color=ORANGE, body_size=11.5)
textbox(s, 0.55, 6.55, 12.2, 0.35, ["记录维度：日期 / 工具模型 / 提示摘要 / 输出去向 / 采纳情况 / 人工修改与自动验证；原始台账见 ai-log/A.md、B.md、C.md，汇总见 ai-log/summary.md。"], size=9.5, color=GRAY)
notes(s, "AI 参与了很多生成工作，但价值不在“生成了多少”，而在发现和修正了什么。真实数据暴露出 favorite_count 不存在、email_hash 不存在、Tags 格式不同、242 个孤儿和 RQ2 的 NULL 分组，这些都被记录、修复并重跑验证。AI 不是最终签字人，人工复核清单还在 ai-log 里。")

# ---------------------------------------------------------------------------
# Slide 12 division & summary
# ---------------------------------------------------------------------------
s = add_slide_base("分工、验证与交付：把“能跑”变成“可复现”", 12, "12 页收束：三个人各守一块，两套环境相互印证")
card(s, 0.55, 1.45, 3.95, 2.55, "张惜惟：建模与需求", [
    "需求、8 条业务规则、3 个 RQ、ER/规范化、010/015、报告 1–4 章、PPT 2–4/6 页",
    "高光：Tags 多值拆分、ER 与数据字典",
], head_color=NAVY, body_size=10.5)
card(s, 4.6, 1.45, 3.95, 2.55, "殷启超：物理实现与性能", [
    "020 / 005 / 040 / ETL、从零重建、报告 5/7/8 章、PPT 5/7 页",
    "高光：真实导入 28,294 行、4 组 EXPLAIN；并在 PG16 合成夹具复跑刘子城的视图、过程与触发器",
], head_color=ACCENT, body_size=10.5)
card(s, 8.65, 1.45, 4.15, 2.55, "刘子城：数据治理与交付", [
    "030 / 视图、过程与触发器（050/060/070）/ 080 / RQ / 前端、真实数据复跑、报告 6/9–11 章、PPT 8–11 页、统稿",
    "高光：6 视图 + 4 过程 + 3 触发器 + 1 函数闭环",
], head_color=ORANGE, body_size=10.5)

add_table(s, 0.55, 4.25, 7.7, 2.15, [
    ["验证", "刘子城（PG14.25 独立库）", "殷启超（PG16.10 测试库）"],
    ["建库 + 真实导入 28,294 行", "通过", "通过"],
    ["security / 视图、过程与触发器 / RQ / web", "全部通过（真实数据 5 节）", "security / RQ / web 通过；对象测试 5 节"],
    ["run_all 从零重建", "—", "通过"],
], col_widths=[2.95, 2.65, 2.1], font_size=9.5)
card(s, 8.5, 4.25, 4.3, 2.15, "尚未闭环（不隐藏）", [
    "主库 sedb 的 G4 最终导入验收待殷启超/小组确认",
    "视图、过程与触发器真实数据版本未在 PG16 真实库单独再跑一次",
    "研究问题分工与数据版本待确认",
], head_color=ORANGE, body_size=9.5, head_size=13)
textbox(s, 0.55, 6.6, 12.2, 0.35, ["谢谢！请老师、同学批评指正 · 数据与代码：github.com/AChao1224/DBMS（分支 c-finish）"], size=11, color=NAVY, bold=True)
notes(s, "最后收束：张惜惟负责建模与需求，殷启超负责物理实现与性能，刘子城负责数据治理与交付，视图、过程与触发器已转交刘子城。两套环境相互印证：刘子城在 PG14.25 真实库完成建库、导入、安全、视图、过程与触发器、RQ 和前端；殷启超在 PG16 真实库完成导入、安全、RQ、前端，并在合成夹具上完成视图、过程与触发器测试。仍有两项未闭环：主库 G4 最终导入和 PG16 真实库上的视图、过程与触发器复跑，均已如实记录。")

# ---------------------------------------------------------------------------
prs.core_properties.title = "Stack Exchange 逆向工程与本地数据库设计——答辩演示"
prs.core_properties.author = "张惜惟、殷启超、刘子城（3 人组）"
prs.core_properties.subject = "数据库实践课程设计"
prs.save(OUT)
print(f"written: {OUT}")
