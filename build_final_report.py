"""Build the final Word report from docs/report/01..11.md.

Usage: python build_final_report.py
Output: StackExchange逆向工程与本地数据库设计报告.docx
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

BASE = Path(__file__).resolve().parent
REPORT = BASE / "docs" / "report"
OUT = BASE / "StackExchange逆向工程与本地数据库设计报告.docx"

CHAPTERS = [
    "01_requirements.md",
    "02_data_reverse.md",
    "03_conceptual.md",
    "04_logical.md",
    "05_physical.md",
    "06_views_triggers_procedures.md",
    "07_etl.md",
    "08_performance.md",
    "09_security_privacy.md",
    "10_frontend.md",
    "11_division_summary.md",
]

NAVY = RGBColor(0x1F, 0x38, 0x64)
GRAY = RGBColor(0x59, 0x59, 0x59)
LINK_RE = re.compile(r"(\*\*.*?\*\*|`[^`]*`|\[[^\]]+\]\([^)]+\))")
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def set_run_font(run, name="Times New Roman", east="宋体", size=10.5, bold=None, color=None, italic=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


PPR_AFTER_SHD = (
    "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
    "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
    "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
    "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
    "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr",
    "w:sectPr", "w:pPrChange",
)
TCPR_AFTER_SHD = (
    "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign",
    "w:hideMark", "w:headers", "w:cellIns", "w:cellDel", "w:cellMerge",
    "w:tcPrChange",
)


def shade(paragraph, fill: str):
    """Apply paragraph shading in schema-correct child order."""
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.insert_element_before(shd, *PPR_AFTER_SHD)


def set_cell_shading(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.insert_element_before(shd, *TCPR_AFTER_SHD)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("— ")
    set_run_font(run, size=9, color=GRAY)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run = p.add_run()
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, size=9, color=GRAY)
    run = p.add_run(" —")
    set_run_font(run, size=9, color=GRAY)


def add_runs(p, text, size=10.5, bold=False, color=None, italic=False):
    """Render a restricted markdown inline syntax: bold, code, links."""
    text = text.replace("\u00a0", " ")
    for token in LINK_RE.split(text):
        if not token:
            continue
        if token.startswith("**") and token.endswith("**") and len(token) >= 4:
            r = p.add_run(token[2:-2])
            set_run_font(r, size=size, bold=True, color=color, italic=italic)
        elif token.startswith("`") and token.endswith("`") and len(token) >= 2:
            r = p.add_run(token[1:-1])
            set_run_font(r, name="Consolas", east="微软雅黑", size=max(8.0, size - 1.0), bold=bold, color=color, italic=italic)
        elif token.startswith("[") and "](" in token and token.endswith(")"):
            label = token[1 : token.index("](")]
            r = p.add_run(label)
            set_run_font(r, size=size, bold=bold, color=color, italic=italic)
        else:
            r = p.add_run(token)
            set_run_font(r, size=size, bold=bold, color=color, italic=italic)


def add_paragraph(doc, text="", style=None, size=10.5, bold=False, color=None, indent=True, before=0, after=4, align=None):
    p = doc.add_paragraph(style=style)
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.3
    if indent:
        pf.first_line_indent = Cm(0.74)
    if align is not None:
        p.alignment = align
    add_runs(p, text, size=size, bold=bold, color=color)
    return p


def split_table_row(line: str):
    # protect escaped pipes
    marker = "\u0001"
    s = line.strip().replace("\\|", marker)
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells = [c.strip().replace(marker, "|") for c in s.split("|")]
    return cells


def add_table(doc, rows, source_line=None):
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for i, row in enumerate(rows):
        row = row + [""] * (ncols - len(row))
        for j, text in enumerate(row[:ncols]):
            cell = table.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            add_runs(p, text, size=8.2, bold=(i == 0))
            if i == 0:
                set_cell_shading(cell, "DCE6F1")
    # caption if preceding paragraph was a table caption line
    add_paragraph(doc, "", after=2, indent=False)


def add_image(doc, caption, path):
    if not path.exists():
        add_paragraph(doc, f"[图片缺失：{path}]", indent=False, color=GRAY)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    # width limit: 15.5cm landscape? report portrait A4 content ~16cm
    run.add_picture(str(path), width=Cm(15.5))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(8)
    add_runs(cap, caption, size=8.8, color=GRAY)


def add_code_block(doc, lines):
    text = "\n".join(lines)
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.5)
    pf.right_indent = Cm(0.3)
    pf.space_before = Pt(3)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.0
    r = p.add_run(text)
    set_run_font(r, name="Consolas", east="微软雅黑", size=8.0)
    # border + shading (schema order: pBdr before shd)
    pPr = p._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "4")
        b.set(qn("w:color"), "BFBFBF")
        borders.append(b)
    pPr.insert_element_before(borders, "w:shd", *PPR_AFTER_SHD)
    shade(p, "F2F2F2")


def add_markdown(doc, text):
    lines = text.splitlines()
    i = 0
    pending_table_caption = None
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        # code fence
        if stripped.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            i += 1
            add_code_block(doc, code)
            continue

        # image
        m = re.match(r"^!\[(.*?)\]\((.*?)\)\s*$", stripped)
        if m:
            alt, rel = m.groups()
            path = (REPORT / rel).resolve()
            add_image(doc, alt or "图", path)
            i += 1
            continue

        # heading
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[level:].strip()
            if level == 1:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(14)
                p.paragraph_format.keep_with_next = True
                add_runs(p, title, size=20, bold=True, color=NAVY)
            elif level == 2:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.keep_with_next = True
                add_runs(p, title, size=14, bold=True, color=NAVY)
            else:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.keep_with_next = True
                add_runs(p, title, size=11.5, bold=True, color=RGBColor(0x33, 0x33, 0x33))
            i += 1
            continue

        # horizontal rule
        if re.match(r"^-{3,}\s*$", stripped):
            i += 1
            continue

        # blockquote
        if stripped.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.line_spacing = 1.25
            shade(p, "F7F7F7")
            add_runs(p, " ".join(buf), size=9.8, color=GRAY)
            continue

        # table
        if stripped.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].rstrip())
                i += 1
            rows = []
            for tl in table_lines:
                if TABLE_SEP_RE.match(tl.strip()):
                    continue
                rows.append(split_table_row(tl))
            add_table(doc, rows)
            continue

        # bullet / numbered list
        m = re.match(r"^(\s*)([-*])\s+(.*)$", line)
        if m:
            indent_level = len(m.group(1)) // 2
            p = doc.add_paragraph(style="List Bullet" if indent_level == 0 else "List Bullet 3")
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.2
            add_runs(p, m.group(3), size=10.0)
            i += 1
            continue
        m = re.match(r"^(\s*)(\d+)\.\s+(.*)$", line)
        if m:
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.2
            add_runs(p, m.group(3), size=10.0)
            i += 1
            continue

        # normal paragraph: accumulate contiguous plain lines
        buf = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith(("#", "|", "```", ">", "!["))
                or re.match(r"^([-*]|\d+\.)\s+", nxt)
                or re.match(r"^-{3,}\s*$", nxt)
            ):
                break
            buf.append(nxt)
            i += 1
        add_paragraph(doc, " ".join(buf), size=10.5)


def add_cover(doc):
    for _ in range(5):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run("《数据库实践》课程设计")
    set_run_font(r, name="微软雅黑", east="微软雅黑", size=16, color=GRAY)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("Stack Exchange 逆向工程\n与本地数据库设计")
    set_run_font(r, name="微软雅黑", east="微软雅黑", size=28, bold=True, color=NAVY)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(40)
    r = p.add_run("——从 Data Dump 到可复现的本地关系数据库")
    set_run_font(r, name="微软雅黑", east="微软雅黑", size=13, color=RGBColor(0x40, 0x40, 0x40))

    lines = [
        ("题目类别", "第二大类  数据库设计（第 2 题）"),
        ("数据来源", "bioacoustics.stackexchange.com，2026-03-31 社区镜像"),
        ("小组成员", "张惜惟（建模与需求）　殷启超（物理实现与性能）　刘子城（数据治理与交付）"),
        ("指导教师", "________________"),
        ("完成日期", "2026-12-29"),
    ]
    for label, value in lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(label + "：")
        set_run_font(r, name="微软雅黑", east="微软雅黑", size=11, bold=True, color=GRAY)
        r = p.add_run(value)
        set_run_font(r, size=11)

    doc.add_page_break()


def add_toc(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("目　录")
    set_run_font(r, name="微软雅黑", east="微软雅黑", size=18, bold=True, color=NAVY)

    titles = [
        "第 1 章  需求分析",
        "第 2 章  数据源与逆向分析",
        "第 3 章  概念结构设计",
        "第 4 章  逻辑结构设计",
        "第 5 章  物理结构设计",
        "第 6 章  视图、触发器与存储过程",
        "第 7 章  ETL 与数据导入",
        "第 8 章  索引与性能测试",
        "第 9 章  安全与隐私设计",
        "第 10 章  前端展示（只读列表）",
        "第 11 章  分工、总结与 AI 贡献声明",
        "附录 A  交付物与验证证据索引",
    ]
    for t in titles:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.left_indent = Cm(1.0)
        r = p.add_run(t)
        set_run_font(r, size=11)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("说明：本报告由 docs/report/01..11 合稿；完整证据链见 docs/test-results/、docs/decisions.md 与 ai-log/。")
    set_run_font(r, size=9, color=GRAY)
    doc.add_page_break()


def add_appendix(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(12)
    add_runs(p, "附录 A  交付物与验证证据索引", size=20, bold=True, color=NAVY)

    add_paragraph(doc, "本附录汇总最终交付物与关键验证证据的路径，便于评阅时按图索骥。所有路径均相对仓库根目录。", indent=True)
    add_paragraph(doc, "编号说明：正文中的任务与决策均用名称表述；RQ1–RQ3 为研究问题编号，FR/BR 为功能需求/业务规则编号，G1/G4 为阶段检查点。完整任务编号与技术角色见 docs/planning/，决策记录见 docs/decisions.md。", size=9.2, color=GRAY)

    rows = [
        ["类别", "关键文件 / 证据", "说明"],
        ["建库与 ETL", "sql/run_all.sql、sql/005–080、etl/import_dump.py、docs/rebuild_log.md", "张惜惟、殷启超、刘子城的正式脚本；真实导入 28,294 行，post_tag 1,596，重跑不翻倍；防 XXE"],
        ["数据剖析", "docs/profiling/content.md、user_interaction.md、lookups.md、derived_inputs.md、docs/data.md", "8 核心 XML；无查找/审核 XML；Tags `<a><b>`；Users 无 email_hash/profile_image_url/age；votes.post_id 孤儿 242"],
        ["派生与分析", "sql/030、analysis/RQ1..3.sql、docs/analysis_results.md", "真实结果；RQ2 修复 NULL 分组后 false=1,001/true=227"],
        ["视图/过程/触发器对象", "sql/050/060/070、tests/b6_objects_tests.sql、docs/report/06", "6 视图 + 4 过程 + 3 触发器 + 1 函数（含 080 对象）；真实数据 5 节 PASS"],
        ["安全", "sql/080、tests/security_tests.sql、docs/security.md", "5 个 NOLOGIN 角色；v_users_public 7 列；v_audit_public 隐藏 detail；敏感更新审计不记值"],
        ["前端", "web/、tests/smoke_web.py、docs/screenshots/real_*.png", "动态对象发现；真实数据 26 个对象；18 项冒烟 PASS"],
        ["性能", "sql/040、docs/performance.md、docs/report/08", "19 个 B-tree；4 组 EXPLAIN；53 个索引（含 PK/UK/030 局部索引/殷启超的 19 个）"],
        ["分工/决策", "docs/planning/b-c-split.md、docs/decisions.md、CHANGELOG.md", "视图、过程与触发器任务转交刘子城；22/27 表口径；真实数据验证与 RQ2 采纳状态空值处理"],
        ["AI 贡献", "ai-log/A.md、B.md、C.md、summary.md", "逐条记录工具、提示、去向、采纳与验证；详见第 11 章"],
        ["验收", "docs/acceptance.md、README.md", "逐条验收证据；两套独立环境验证矩阵；G4 主库待确认"],
        ["数据许可", "docs/data.md、随包 license.txt（不随仓库分发原始数据）", "社区镜像；SHA-256 8cfd761b…57000；CC BY-SA 归属；原始数据不入 Git"],
    ]
    add_table(doc, rows)
    add_paragraph(doc, "版本与来源说明：本报告依据 2026-03-31 社区镜像 bioacoustics 数据编写；数据最晚活动时间存在略晚于发布日期的记录（内容域与用户互动域剖析发现），因此版本描述以压缩包名称为准并保留异常说明。", size=9.2, color=GRAY)


def main():
    doc = Document()
    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.2)
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.0)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = 1.3

    add_page_number_footer(section)
    add_cover(doc)
    add_toc(doc)

    for idx, name in enumerate(CHAPTERS):
        path = REPORT / name
        text = path.read_text(encoding="utf-8")
        if idx > 0:
            doc.add_page_break()
        add_markdown(doc, text)

    doc.add_page_break()
    add_appendix(doc)

    doc.core_properties.title = "Stack Exchange 逆向工程与本地数据库设计报告"
    doc.core_properties.subject = "数据库实践课程设计（第二大类第 2 题）"
    doc.core_properties.author = "张惜惟、殷启超、刘子城（3 人组）"
    doc.core_properties.keywords = "Stack Exchange; PostgreSQL; Data Dump; 数据库设计; ETL; 安全"
    doc.save(OUT)
    print(f"written: {OUT}")


if __name__ == "__main__":
    main()
