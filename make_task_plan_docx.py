# -*- coding: utf-8 -*-
"""生成《Stack Exchange 数据库项目 三人具体任务分工方案》Word 文档。"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "StackExchange项目_三人具体任务分工方案.docx")

NAVY = "1F3864"
INK = "222222"
GRAY = "595959"
LIGHT = "F2F6FC"
HEAD_FILL = "1F3864"
GROUP_FILL = "D9E2F3"

doc = Document()

# --------------------------------------------------------------------------
# 基础工具（与总体方案同一套排版风格）
# --------------------------------------------------------------------------

def set_run_font(run, size=10.5, bold=False, color=None, east="宋体", latin="Times New Roman"):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)
    rFonts.set(qn("w:eastAsia"), east)


def _rich(p, text, size=10.5, bold=False, color=None, east="宋体", latin="Times New Roman"):
    for li, line in enumerate(str(text).split("\n")):
        if li:
            p.add_run().add_break()
        for k, seg in enumerate(line.split("**")):
            if not seg:
                continue
            r = p.add_run(seg)
            set_run_font(r, size=size, bold=(bold or k % 2 == 1), color=color, east=east, latin=latin)


_PBDR_SUCCESSORS = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
    "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
    "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
    "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
)


def _bottom_border(p, color=NAVY, sz=8, space=3):
    pPr = p._p.get_or_add_pPr()
    old = pPr.find(qn("w:pBdr"))
    if old is not None:
        pPr.remove(old)
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.insert_element_before(pBdr, *_PBDR_SUCCESSORS)


def P(text, indent=True, size=10.5, align=None, space_before=0, space_after=4, color=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    pf.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    _rich(p, text, size=size, color=color)
    return p


def H1(text):
    p = doc.add_paragraph(style="Heading 1")
    r = p.add_run(text)
    set_run_font(r, size=15.5, bold=True, color=NAVY, east="黑体", latin="Arial")
    _bottom_border(p, color="8EA9DB", sz=6, space=3)
    return p


def H2(text):
    p = doc.add_paragraph(style="Heading 2")
    r = p.add_run(text)
    set_run_font(r, size=12.5, bold=True, color=NAVY, east="黑体", latin="Arial")
    return p


def H3(text):
    p = doc.add_paragraph(style="Heading 3")
    r = p.add_run(text)
    set_run_font(r, size=11, bold=True, color="2E4F7A", east="黑体", latin="Arial")
    return p


def caption(text, keep=True):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(8)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.15
    pf.keep_with_next = keep
    r = p.add_run(text)
    set_run_font(r, size=9, bold=True, color=NAVY, east="黑体", latin="Arial")
    return p


def N(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(3)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.2
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _rich(p, text, size=8.5, color=GRAY)
    return p


def _shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:shd"))
    if old is not None:
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.insert_element_before(
        shd, "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText",
        "w:vAlign", "w:hideMark", "w:headers", "w:cellIns", "w:cellDel",
        "w:cellMerge", "w:tcPrChange",
    )


def _set_table_borders(table, color="A6B7D4", sz=4):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + side)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.insert_element_before(
        borders, "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook",
        "w:tblCaption", "w:tblDescription", "w:tblPrChange",
    )


def _set_table_cellmar(table, top=45, left=90, bottom=45, right=90):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblCellMar"))
    if old is not None:
        tblPr.remove(old)
    mar = OxmlElement("w:tblCellMar")
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement("w:" + side)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.insert_element_before(mar, "w:tblLook", "w:tblCaption", "w:tblDescription", "w:tblPrChange")


def _set_grid(table, widths_cm):
    for gc, w in zip(table._tbl.tblGrid.gridCol_lst, widths_cm):
        gc.set(qn("w:w"), str(int(Cm(w).twips)))


def _row_no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def _row_repeat(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def _write_cell(cell, text, size=9, bold=False, color="000000", align="left",
                east="宋体", latin="Times New Roman"):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.15
    pf.first_line_indent = Pt(0)
    pf.alignment = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
    }[align]
    _rich(p, text, size=size, bold=bold, color=color, east=east, latin=latin)


def TBL(cap, headers, rows, widths, font_size=9.0, header_size=9.0,
        center_cols=(), header_east="黑体"):
    caption(cap)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _set_table_borders(table)
    _set_table_cellmar(table)
    _set_grid(table, widths)
    hdr = table.rows[0]
    _row_no_split(hdr)
    _row_repeat(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.width = Cm(widths[i])
        _shade_cell(c, HEAD_FILL)
        _write_cell(c, h, size=header_size, bold=True, color="FFFFFF", align="center", east=header_east)
    data_idx = 0
    for row in rows:
        tr = table.add_row()
        _row_no_split(tr)
        if isinstance(row, tuple) and len(row) == 2 and row[0] == "__GROUP__":
            merged = tr.cells[0].merge(tr.cells[len(headers) - 1])
            merged.width = Cm(sum(widths))
            _shade_cell(merged, GROUP_FILL)
            _write_cell(merged, row[1], size=font_size + 0.3, bold=True, color=NAVY, align="left", east="黑体")
            continue
        for i, val in enumerate(row):
            c = tr.cells[i]
            c.width = Cm(widths[i])
            if data_idx % 2 == 1:
                _shade_cell(c, LIGHT)
            _write_cell(c, str(val), size=font_size,
                        align="center" if i in center_cols else "left")
        data_idx += 1
    return table


def CODE(text, size=8.2):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _set_table_borders(t, color="BFBFBF", sz=4)
    _set_grid(t, [16.0])
    c = t.rows[0].cells[0]
    c.width = Cm(16.0)
    _shade_cell(c, "F5F5F5")
    _write_cell(c, text, size=size, align="left", east="宋体", latin="Consolas")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# --------------------------------------------------------------------------
# 页面与样式
# --------------------------------------------------------------------------
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.4)
sec.left_margin = Cm(2.5)
sec.right_margin = Cm(2.5)
sec.header_distance = Cm(1.2)
sec.footer_distance = Cm(1.2)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(10.5)
_nr = normal.element.get_or_add_rPr()
_nrf = _nr.find(qn("w:rFonts"))
if _nrf is None:
    _nrf = OxmlElement("w:rFonts")
    _nr.append(_nrf)
_nrf.set(qn("w:ascii"), "Times New Roman")
_nrf.set(qn("w:hAnsi"), "Times New Roman")
_nrf.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(4)

for lvl, size, before, after in ((1, 15.5, 16, 6), (2, 12.5, 10, 4), (3, 11, 8, 3)):
    st = doc.styles["Heading %d" % lvl]
    st.font.name = "Arial"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = RGBColor.from_string(NAVY)
    sr = st.element.get_or_add_rPr()
    srf = sr.find(qn("w:rFonts"))
    if srf is None:
        srf = OxmlElement("w:rFonts")
        sr.append(srf)
    srf.set(qn("w:ascii"), "Arial")
    srf.set(qn("w:hAnsi"), "Arial")
    srf.set(qn("w:eastAsia"), "黑体")
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(after)
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.line_spacing = 1.2
    st.paragraph_format.first_line_indent = Pt(0)

sec.different_first_page_header_footer = True
hp = sec.header.paragraphs[0]
hp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("数据库实践课程设计 · 三人具体任务分工方案（可执行版）")
set_run_font(hr, size=8, color="808080")

fp = sec.footer.paragraphs[0]
fp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
r1 = fp.add_run("第 ")
set_run_font(r1, size=9, color=GRAY)
fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
fld_end = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")
rf = fp.add_run()
rf._r.append(fld_begin); rf._r.append(instr); rf._r.append(fld_end)
r2 = fp.add_run(" 页")
set_run_font(r2, size=9, color=GRAY)

# --------------------------------------------------------------------------
# 封面
# --------------------------------------------------------------------------
doc.core_properties.title = "Stack Exchange 数据库项目 三人具体任务分工方案"
doc.core_properties.author = "数据库实践课程设计小组"
doc.core_properties.subject = "数据库实践课程设计·分工落地手册"
doc.core_properties.keywords = "分工; 任务清单; 交付物; 交接; 验收"
doc.core_properties.comments = "与《StackExchange逆向工程与本地数据库设计方案》配套使用。"

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(64)
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("数据库实践 · 课程设计")
set_run_font(r, size=12, bold=True, color=NAVY, east="黑体", latin="Arial")
p.paragraph_format.space_after = Pt(6)

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(24)
r = p.add_run("────────────────────────")
set_run_font(r, size=10, color="8EA9DB", east="宋体")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = 1.25
r = p.add_run("Stack Exchange 数据库项目")
set_run_font(r, size=24, bold=True, color=NAVY, east="黑体", latin="Arial")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(12); p.paragraph_format.line_spacing = 1.25
r = p.add_run("三人具体任务分工方案")
set_run_font(r, size=30, bold=True, color=NAVY, east="黑体", latin="Arial")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(64)
r = p.add_run("——谁在什么时间做什么、交什么、怎么算完成（可执行版）")
set_run_font(r, size=14, color="404040", east="黑体", latin="Arial")

info_lines = [
    ("题目类别", "第二大类  数据库设计（第 2 题）"),
    ("小组人数", "3 人"),
    ("小组成员", "A ____________　B ____________　C ____________"),
    ("指导教师", "____________"),
    ("版本", "V1.1（2026-12-31 更新：B6 归 C、22/27 表口径）"),
    ("日期", "________ 年 ____ 月 ____ 日"),
]
for label, value in info_lines:
    p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(5); p.paragraph_format.line_spacing = 1.35
    r = p.add_run(label + "：")
    set_run_font(r, size=11, bold=True, color="404040", east="黑体", latin="Arial")
    r = p.add_run(value)
    set_run_font(r, size=11, color="000000")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(78)
r = p.add_run("配套文档：《StackExchange逆向工程与本地数据库设计方案》（总体方案）")
set_run_font(r, size=9, color="7F7F7F")
p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("默认角色：A 建模与需求 · B 物理实现与性能 · C 数据治理与交付；姓名请在封面与表 1-1 中替换。")
set_run_font(r, size=9, color="7F7F7F")

doc.add_page_break()

# --------------------------------------------------------------------------
# 目录
# --------------------------------------------------------------------------
p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(14)
r = p.add_run("目　录")
set_run_font(r, size=18, bold=True, color=NAVY, east="黑体", latin="Arial")
_bottom_border(p, color="8EA9DB", sz=6, space=6)

toc = [
    ("使用说明", "这份文件怎么用、编号规则、先看哪里"),
    ("1  分工总览", "一分钟看懂三个人各自负责什么、交什么"),
    ("2  开工前的约定", "仓库与文件所有权、冻结检查点、完成定义、互备规则"),
    ("3  成员 A：建模与需求", "A1–A9 任务表、完成标准、易错点"),
    ("4  成员 B：物理实现与性能", "B1–B8 任务表、完成标准、易错点"),
    ("5  成员 C：数据治理与交付", "C1–C8 任务表 + 接管的 B6、完成标准、易错点"),
    ("6  交接表与接口约定", "谁交给谁、何时交、接收标准；改名/改结构的流程"),
    ("7  六周周计划", "T-6 到 T-1 每人每周的具体动作与周末检查"),
    ("8  验收对照", "课程要求的每条证据由谁提供、谁复核"),
    ("9  待确认事项", "需要小组先拍板的 7 件事"),
    ("附录 A  打印用检查清单", "每人一页，完成一项勾一项"),
    ("附录 B  命令速查（接口约定）", "建库、导入、校验、安全测试、前端启动"),
]
for title, desc in toc:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(8)
    pf.space_before = Pt(0)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.35
    r = p.add_run(title)
    set_run_font(r, size=11, bold=True, color="1F3864", east="黑体", latin="Arial")
    r = p.add_run("　" + desc)
    set_run_font(r, size=9, color="7F7F7F")

doc.add_page_break()

# ==========================================================================
# 使用说明
# ==========================================================================
H1("使用说明")
P("这份文件只回答一件事：**三个人各自具体做什么**。总体设计、表设计、评分对照等内容见配套的《StackExchange逆向工程与本地数据库设计方案》；本文件不再重复。建议用法：")
P("（1）全员先读“使用说明 + 第 1 章 + 第 2 章”（约 5 分钟）；")
P("（2）每个人重点读自己那一章（A 看第 3 章，B 看第 4 章，C 看第 5 章），把“任务表”和“完成标准”当作自己的待办清单；")
P("（3）每周站会对照第 7 章的周计划，只看“本周动作”和“周末硬检查”；")
P("（4）交接时对照第 6 章交接表；提交前对照第 8 章验收对照和附录 A 的勾选清单。")
P("**编号规则**：A1–A9、B1–B8、C1–C8 是任务编号（见各自任务表）；按《B/C 剩余任务分配方案》，**B6（050/060/070 视图、过程、触发器）已转由 C 接管**，计入 C 的任务表（标识 B6）；G1–G5 是阶段检查点（第 2.2 节）；T 为答辩周，T-6 表示答辩前第 6 周。")
P("**时间默认**：以答辩周为 T 倒排；如果你们现在已晚于 T-6，按第 7 章的顺序压缩，但 G1（ER 冻结）→ G2（小站点导入跑通）→ G3（DDL 冻结）的顺序不能省。")
P("**默认假设**（待确认项见第 9 章）：3 人组；DBMS 默认 PostgreSQL 16；数据先用中小站点验证；按实际 dump 定为 **22 张基线表**：A 负责内容域 10 张，B 负责用户互动域 5 张，C 负责派生与治理域 7 张；审核/公告 5 张因 XML 缺失不建，有文件时扩展为 27 张。")

# ==========================================================================
# 1 分工总览
# ==========================================================================
H1("1  分工总览")
P("先看这一页：三个人不是“设计 / 写代码 / 写文档”三分，而是**每人负责一块领域表组的完整落地**（表结构、约束、文档、答辩），再各自认领一件跨领域任务。")
TBL("表 1-1  三人分工总览",
    ["维度", "A（建模与需求）", "B（物理实现与性能）", "C（数据治理与交付）"],
    [
        ["一句话职责",
         "定“做什么、长什么样”：需求、逆向映射、ER、内容域表",
         "做“跑起来、快起来”：用户互动域表（基线 5 张）、导入器、物理约束、索引与性能",
         "做“管得住、交得出”：派生表、B6 视图/过程/触发器（接管）、安全、前端、报告/PPT/打包"],
        ["负责的表（主责）",
         "内容域 10 张：posts、comments、post_history、post_links、tags、post_tag、post_types、link_types、history_types、content_license",
         "用户互动域基线 5 张：users、badges、votes、vote_types、close_reason_types；审核/公告 5 张为可选扩展（当前 XML 缺失，不建）",
         "派生与治理域 7 张：tag_stats、tag_cooccurrence、user_activity_summary、analysis_job、analysis_result、import_batch、audit_log；另负责 B6 的 4 个查询视图、4 个过程 + 1 个函数、2 个业务触发器"],
        ["必交文件",
         "sql/010_content_schema.sql、sql/015_content_user_fks.sql；docs/requirements.md；docs/er_model.*；docs/data_dictionary_content.md；docs/design_notes.md；docs/profiling/content.md",
         "sql/005、020、040、run_all.sql；etl/import_dump.py；tests/verify_*.sql；docs/profiling/user_interaction.md、etl.md、performance.md、rebuild_log.md",
         "sql/030、050、060、070、080；analysis/RQ1–3.sql；web/；tests/security_tests.sql、b6_objects_tests.sql；docs/derived_design.md、security.md、frontend.md、analysis_results.md、report/06 与 09–11；README.md"],
        ["必须拿出的硬证据",
         "3 个研究问题、8 条业务规则；覆盖 22 张基线（+5 可选）的 ER；10 表 DDL 空库可建；内容域字段 100% 有来源映射",
         "小站点导入成功且重跑不翻倍；约束齐全；至少 3 组 EXPLAIN 前后对比；从零重建通过",
         "7 表可刷新；B6 在真实数据复跑通过；3 个研究问题有结果；5 个角色权限测试含拒绝证据；前端列出所有业务表；报告+PPT+代码包齐全"],
        ["报告章节",
         "第 1–4 章（需求、数据源与逆向、概念、逻辑设计）",
         "第 5、7、8 章（物理设计、ETL、性能测试）",
         "第 6、9–11 章（视图/过程/触发器、安全与隐私、前端、分工与 AI 贡献声明）+ 全稿统稿"],
        ["答辩 PPT",
         "第 2–4、6 页",
         "第 5、7 页",
         "第 8–11 页 + 统稿（12 页）"],
        ["T-6 周就能开始",
         "建 requirements.md 与数据字典模板；与全员敲定 3 个研究问题",
         "建空库、装依赖、写好 etl --help 骨架",
         "建 AI 台账；列出敏感字段初稿；收报告模板与答辩要求"],
    ],
    [2.1, 4.6, 4.7, 4.6], font_size=8.0, header_size=8.4)

# ==========================================================================
# 2 开工前的约定
# ==========================================================================
H1("2  开工前的约定")
P("分工能不能落地，取决于文件放在哪、什么时候冻结、什么算完成。以下约定在 T-6 周第一次站会上确认一次，之后不再反复讨论。")

H2("2.1  仓库与文件所有权")
P("所有工作在一个 Git 仓库完成；**只改自己名下的文件**。需要改别人的文件，先在群里说明，由主责人修改或确认后再合并。原始 dump 与解压数据不进入 Git，放在本地 data/ 目录。")
CODE("""stackexchange-db/
├─ README.md                                C（A/B 提供技术段落）
├─ docs/
│  ├─ requirements.md                      A
│  ├─ er_model.drawio / er_model.png       A
│  ├─ data_dictionary_content.md           A
│  ├─ data_dictionary.md                   A 汇总（B/C 提供领域字典）
│  ├─ design_notes.md                      A
│  ├─ profiling/content.md                 A
│  ├─ profiling/user_interaction.md        B
│  ├─ profiling/lookups.md                 C
│  ├─ derived_design.md                    C
│  ├─ etl.md / performance.md              B
│  ├─ security.md / frontend.md            C
│  ├─ analysis_results.md                  C
│  ├─ decisions.md                         A 维护，所有人可提
│  ├─ reviews.md                           C 记录复核（或 PR 评论）
│  └─ report/01..11.md                     01–04 A，05–08 B，09–11 C
├─ sql/
│  ├─ 005_staging.sql                      B
│  ├─ 010_content_schema.sql               A
│  ├─ 020_users_review_schema.sql          B
│  ├─ 030_derived_governance_schema.sql    C
│  ├─ 040_indexes.sql                      B
│  ├─ 050_views_query.sql                  C（接管 B6）
│  ├─ 060_procedures.sql                   C（接管 B6）
│  ├─ 070_triggers.sql                     C（接管 B6）
│  ├─ 080_security.sql                     C
│  └─ run_all.sql                          B
├─ etl/import_dump.py                      B
├─ analysis/RQ1..RQ3 *.sql                 C
├─ web/app.py + templates/                 C
├─ tests/verify_*.sql                      B
├─ tests/security_tests.sql                C
├─ ai-log/A.md, B.md, C.md, summary.md     各自 / C 汇总
└─ data/（不入库）                          B 管理本地""")
N("注：表名、列名采用小写下划线命名；与总体方案 7.1 节清单一致。实测审核/公告文件缺失：基线 22 张（A 10 + B 5 + C 7），相关 5 表不建，有文件时扩展为 27 张；A 已同步 ER/字典，C 已同步 README 与两份 Word 的表数口径。")

H2("2.2  五个冻结 / 检查点")
P("**G1（T-4 周末）ER 冻结**：22 张基线表（有审核/公告文件时为 27 张）的表名、主键、核心外键、基数确定；之后不再改结构，只能记录待办。")
P("**G2（T-3 周末）小站点导入跑通**：核心 8 文件（及存在的查找表）导入成功，行数核对、孤儿统计、重跑不翻倍。")
P("**G3（T-2 周末）DDL 冻结**：表、约束、索引、视图、触发器、存储过程定稿；之后只修错，不改架构。")
P("**G4（T-1 周中）全新环境复跑通过**：按 README 从空库重建、导入、刷新、校验全部通过。")
P("**G5（T-1 周末）交付物定稿**：报告、PPT、AI 声明、源代码包完成。")

H2("2.3  完成定义（DoD）")
P("一个任务只有同时满足以下五条才算“完成”，否则站会上只能报“未完成”：")
P("（1）文件在仓库正确路径，且已提交；")
P("（2）能按 README 或任务表中的命令运行 / 打开；")
P("（3）有复核人确认（docs/reviews.md 或 PR 评论里有结论）；")
P("（4）有证据：命令输出、截图、行数核对、EXPLAIN 结果或测试记录——**没有证据 = 没完成**；")
P("（5）用了 AI 的，ai-log 里有对应记录（见附录 B 模板）。")

H2("2.4  三条硬规则")
P("（1）**表 / 列名以 A 的映射与 ER 为准**。B 写 DDL、C 写派生 / 安全 / 前端时不得自行改名；确需修改时走“A 改字典与 ER → 通知 B、C → 改 DDL / 导入 / 测试 → 记 docs/decisions.md 的同步流程；")
P("（2）**任何结构相关变更都要记录**：表、列、约束、索引、权限的增删改，写明问题—选项—决定—理由—影响文件，由 A 或 C 记录，主责人执行；")
P("（3）**数据与凭据不入库**：原始 dump、解压目录、连接串、密码都不提交；README 用环境变量或 .env.example 说明。")

H2("2.5  复核与互备")
P("复核响应时间 2 天：复核人给出“通过 / 修改后通过 / 不通过”三种结论之一；逾期由主责人催办并在站会说明。")
P("为避免单点：A 在 T-2 前按 docs/etl.md 独立复跑一次导入；B 在 T-2 前独立启动一次前端并跑一遍安全测试；C 在 T-2 前用过程重算一次派生表并核对行数。这样答辩时任何一人都能应对跨领域提问。")

# ==========================================================================
# 3 A
# ==========================================================================
H1("3  成员 A：建模与需求")
P("A 的产出决定全组“表怎么定义”。他一半时间在数据与需求，一半时间在 ER、DDL 与复核；**不是只写文档，必须交付可执行的建表脚本**。A 同时负责维护 docs/decisions.md，保证每次变更可追溯。")

H2("3.1  A 的任务清单")
TBL("表 3-1  A 的任务表（内容域 10 张表：posts、comments、post_history、post_links、tags、post_tag、post_types、link_types、history_types、content_license）",
    ["编号", "任务", "具体做什么（范围 / 做法）", "交付物（路径）", "完成标准", "截止"],
    [
        ["A1", "开题对齐与模板",
         "与全员确定站点与 dump 版本、DBMS、3 个研究问题、答辩日期；收集并保存官方 schema 文档；建 requirements.md 与数据字典模板；建 decisions.md；确认“以官方 dump 为准（不是爬虫）”的口径",
         "docs/requirements.md（骨架）、docs/data_dictionary_content.md（模板）、docs/decisions.md、docs/data.md（版本记录，B 填 SHA256）",
         "决策清单前 6 项有结论；全员知道 3 个研究问题；模板可直接填写", "T-6"],
        ["A2", "内容域数据剖析",
         "剖析 Posts、Comments、PostHistory、PostLinks、Tags 及 post_types / link_types / history_types：行数、每列空值率、主键重复、日期范围、枚举覆盖；统计隐含外键孤儿（owner_user_id、parent_id、accepted_answer_id、comment.post_id、post_history.post_id、post_links 两个外键）；Tags 分隔符、空标签、大小写；每文件留 3 行样例",
         "docs/profiling/content.md",
         "每个字段有“空 / 非空 / 样例”；每个外键有孤儿计数；结论后附查询或命令", "T-5"],
        ["A3", "需求分析文档",
         "写清 4 类使用者与场景；FR-01～FR-08；非功能需求；RQ1–RQ3 的输入、输出、验收查询；BR-01～BR-08；每条需求追溯到表 / 列",
         "docs/requirements.md",
         "3 个研究问题、8 条业务规则编号完整；B、C 各审一次并在 reviews.md 留意见", "T-5"],
        ["A4", "字段映射与数据字典",
         "为 A 的 10 张表逐列写：源文件.属性 → 目标表.列 → 类型 → 可空 → 转换规则 → 约束 / 备注；写清多值标签拆分、NULL 语义（被删用户）、历史快照、许可去重；汇总 B/C 的领域字典形成全库字典",
         "docs/data_dictionary_content.md（10 表逐列）、docs/data_dictionary.md（全库汇总）",
         "10 表字段覆盖 100%；随机抽 3 个字段回查 XML 一致；T-5 末把映射规则交给 B；B 能照此写导入器", "T-5 初稿 / T-3 定稿"],
        ["A5", "ER 图与概念说明",
         "画全库 ER 图：22 张基线表（审核/公告 5 张可选，虚线表示）；实体、PK/FK、基数、自引用、双角色外键、可空；基础表与派生表视觉区分；写概念取舍（Posts 单表、历史快照保留、PostTag 拆分、派生表受控冗余）",
         "docs/er_model.drawio、docs/er_model.png、docs/design_notes.md",
         "22 张基线表（+5 可选）全部出现；自引用与双角色外键有标注；B/C 评审通过；G1 后不再改结构", "T-4（G1）"],
        ["A6", "内容域 DDL",
         "写 sql/010_content_schema.sql：10 张表的 CREATE TABLE、PK、FK、UK（tags.tag_name）、CHECK、自引用可延迟约束；users 跨域外键放 sql/015（D-022）；不写索引 / 视图 / 过程 / 触发器（索引 B 负责，B6 视图/过程/触发器由 C 接管）",
         "sql/010_content_schema.sql",
         "空库按 005→010→020→030 顺序执行无错；表 / 列名与数据字典完全一致；\\d 输出留档", "T-3 周二"],
        ["A7", "规范化与设计论证",
         "写 1NF/2NF/3NF/BCNF 论证（含受控冗余说明）；给出 3 个研究问题的索引建议交 B；复核 B 的索引与过程是否与模式一致",
         "docs/design_notes.md（规范化与取舍章节）、docs/reviews.md（对 B 的复核意见）",
         "报告第 4 章可直接采用；每个规范化结论对应到具体表 / 列；建议索引有查询依据", "T-3 至 T-2"],
        ["A8", "复核与变更管理",
         "复核 B 的 020 DDL、C 的 030 / 080 DDL 与 ER / 数据字典一致；复核 B 的索引 / 过程命名；每次变更记 decisions.md（问题—选项—决定—理由—影响文件）；G3 后冻结，只修错",
         "docs/reviews.md、docs/decisions.md、更新后的 ER / 字典",
         "每次交接有复核记录；ER、字典、DDL、报告四处一致；没有“改了字段但 A 不知道”", "T-3 至 T-1"],
        ["A9", "报告与答辩",
         "写 docs/report/01..04.md（需求、数据源与逆向、概念、逻辑设计；第 2 章汇总 B/C 的剖析文件但由 A 统稿）；整理 PPT 第 2–4、6 页与讲稿；准备跨领域 3 问；参加两轮模拟答辩",
         "docs/report/01..04.md、PPT 2–4 / 6 页、ai-log/A.md",
         "T-2 末交四章初稿；T-1 定稿；能讲清全库架构并回答非主责问题；AI 台账完整", "T-2 → T-1"],
    ],
    [0.8, 2.0, 4.8, 3.4, 3.4, 1.6], font_size=7.9, header_size=8.2, center_cols=(0, 5))

H2("3.2  A 的完成判定")
P("□ 10 张表 DDL 在空库执行通过，PK/FK/UK/CHECK 与数据字典逐列一致；")
P("□ ER 覆盖 22 张基线表（+5 可选），G1 评审通过并留有记录；")
P("□ requirements.md 含 3 个研究问题、8 条业务规则，B/C 已审；")
P("□ 内容域每个字段都有“源属性 → 列 → 类型 → 可空 → 转换”的映射；")
P("□ 报告第 1–4 章、PPT 2–4 / 6 页、AI 台账按时齐全。")

H2("3.3  A 容易踩的坑")
P("（1）**不要先写 DDL 再补 ER**：评分反馈明确要求“先分析 → ER → 表 → 索引 / 触发器 / 存储过程”；")
P("（2）**不要凭文档臆造列**：任何字段先回查实际 XML；文档说有、实际没有的字段不得写入模式；")
P("（3）**不要独自改 B/C 的脚本**：改名 / 改类型必须走同步流程，否则导入器、派生表、前端会一起坏；")
P("（4）**答辩高频问题准备**：为什么 Posts 不拆成问题表和回答表？为什么要保留 OwnerDisplayName？被删用户的 NULL 怎么处理？标签大小写为什么不合并且怎么避免误合并？这些都要能指着 ER 和字典回答。")

# ==========================================================================
# 4 B
# ==========================================================================
H1("4  成员 B：物理实现与性能")
P("B 的产出决定“能不能跑、跑得多快”。他不只是写 SQL，还要交付可重复执行的导入器和可复查的实测数据。优先级：**先小站点跑通，再谈索引优化**；性能数据要能复现，不靠印象。")

H2("4.1  B 的任务清单")
TBL("表 4-1  B 的任务表（用户互动域基线 5 张表：users、badges、votes、vote_types、close_reason_types；审核/公告 5 张为可选扩展，B6 已转 C）",
    ["编号", "任务", "具体做什么（范围 / 做法）", "交付物（路径）", "完成标准", "截止"],
    [
        ["B1", "环境与脚手架",
         "安装 PostgreSQL 16（或确认的 DBMS）并创建 sedb 库；安装 Python 3.13 + lxml + psycopg；验证 COPY 可用；建 sql/、etl/、tests/ 目录骨架；登记环境版本与可用磁盘；写 etl/import_dump.py 的 --help 骨架",
         "docs/env.md、etl/import_dump.py（骨架）、sql/ 目录",
         "空库可连；`python etl/import_dump.py --help` 可运行；版本、磁盘信息写入 env.md", "T-6"],
        ["B2", "用户互动域数据剖析",
         "剖析 Users、Badges、Votes，并检查 VoteTypes、CloseReasonTypes 及 5 个审核/公告文件是否存在：行数、空值率（about_me / website_url 等，真实 Users 无 email_hash/profile_image_url/age）、主键重复、负 ID（-1）出现情况、account_id 是否唯一；孤儿检查（badges.user_id、votes.user_id / post_id）；列出实际不存在的查找/审核类文件",
         "docs/profiling/user_interaction.md",
         "有文件缺失清单并抄送 A、C；有孤儿统计（votes.post_id 242、votes.user_id 仅 8 行有值）；有“哪些唯一约束能建”的结论", "T-5"],
        ["B3", "用户互动域 DDL",
         "写 sql/020_users_review_schema.sql：基线 5 张（users、badges、votes、vote_types、close_reason_types）+ 可选审核/公告 5 张按实际文件裁剪（当前不建空表）；PK/FK/CHECK；users.account_id 实测唯一建 UK；votes.bounty_amount CHECK ≥ 0；命名与 A 的映射一致",
         "sql/020_users_review_schema.sql、docs/decisions.md 相关条目",
         "与 010、030 一起可在空库执行；\\d 输出留档；A 复核通过", "T-3 周二"],
        ["B4", "导入程序与数据校验",
         "写 etl/import_dump.py：参数 --site-dir、--dsn、--batch-size、--dry-run、--files；lxml iterparse 流式解析；禁用 DTD / 外部实体；写 stg_*；字段校验（日期 / 数字 / 枚举 / 必填）；按依赖顺序 COPY 到核心库；posts 两阶段或可延迟；孤儿进 stg_error；按 import_batch 幂等重跑；记录行数、耗时、异常；用中小站点跑一次",
         "sql/005_staging.sql、etl/import_dump.py、docs/etl.md、tests/verify_counts.sql、tests/verify_constraints.sql",
         "小站点从零导入成功；核心 8 文件行数与源 XML 一致；二次重跑行数不翻倍；孤儿数与剖析一致；A 能按 etl.md 在另一环境复跑", "T-3 周五（G2）"],
        ["B5", "索引与查询性能",
         "写 sql/040_indexes.sql：FK 覆盖索引、复合索引、部分索引（如仅问题的时间线）；可选 GIN 标为 P2；导入时先装载后建索引；对 3 个研究问题的典型查询做 EXPLAIN (ANALYZE, BUFFERS) 前后对比（同一数据、同一查询、多次取中位数）；删掉无收益索引",
         "sql/040_indexes.sql、docs/performance.md（含 SQL、执行计划、耗时、结论、复现命令）",
         "至少 3 组对比表；每个保留索引都写明支撑的查询；导入吞吐有记录；A 复核通过", "T-2"],
        ["B6", "查询视图、存储过程、约束触发器（已转 C 接管）",
         "按《B/C 剩余任务分配方案》转由 C 接管：sql/050_views_query.sql（v_question_detail、v_tag_usage、v_user_activity、v_import_qc）、sql/060_procedures.sql（3 个刷新过程 + sp_run_analysis + fn_orphan_report）、sql/070_triggers.sql（trg_accept_answer_check、trg_tag_stats_inc）及对应测试；B 负责接口确认（020 列名 / ETL 顺序）并在 PG16 上复跑",
         "见 C 任务表 B6 行（C 交付）；B 的复核记录见 docs/test-results/b-b6-pg16-integration.md",
         "C 的 B6 在合成夹具与真实数据通过；B 确认接口与 PG16 复跑", "T-2"],
        ["B7", "从零重建与回归",
         "与 C 一起在全新 schema 按 README 执行：005→010→020→015→030→040→050→060→070→080→导入→刷新→校验；记录耗时与行数；对比 T-2 的性能数据；修回归问题；把 README 技术段落交 C 合入",
         "docs/rebuild_log.md、更新后的脚本",
         "一次通过无手工修库；行数 / 孤儿 / 约束检查全绿；A、C 在场确认", "T-1（G4）"],
        ["B8", "报告、PPT 与 AI 台账",
         "写 docs/report/05、07、08.md（物理设计、ETL、性能测试）；做 PPT 第 5、7 页与讲稿；提交 ai-log/B.md；第 6 章与第 8 页由 C 提供",
         "docs/report/05、07、08.md、PPT 5 / 7 页、ai-log/B.md",
         "T-2 末交负责章节初稿；T-1 定稿；PPT 能讲“为什么这样设计、实测提升多少”；AI 台账完整", "T-2 → T-1"],
    ],
    [0.8, 2.0, 4.8, 3.4, 3.4, 1.6], font_size=7.9, header_size=8.2, center_cols=(0, 5))

H2("4.2  B 的完成判定")
P("□ 020 / 005 DDL 空库可执行，基线 5 张用户互动表 + 可选审核/公告 5 表按实际裁剪，缺失文件有记录；")
P("□ 导入器在小站点跑通，重跑不翻倍，行数核对与孤儿统计有记录（G2）；")
P("□ 至少 3 组 EXPLAIN 前后对比，保留索引都有明确用途；")
P("□ B6（050/060/070）由 C 交付并在 PG16 上复跑通过，B 已确认 020 接口与 ETL 顺序；")
P("□ T-1 全新环境复跑一次通过；报告 5、7、8 章、PPT 5 / 7 页、AI 台账齐全。")

H2("4.3  B 容易踩的坑")
P("（1）**行级触发器拖慢导入**：大批量装入时先延迟 / 禁用非必要触发器，导入后统一刷新；报告里要说明这个取舍；")
P("（2）**posts 自引用顺序**：回答可能先于被引用的问题出现，使用可延迟约束或两阶段导入，不能靠文件顺序碰运气；")
P("（3）**不要为了“跑通”私自删外键**：如遇孤儿，走“剖析孤儿率 → 隔离表 → 决策（删约束 / 置 NULL / 弱引用）→ 记录理由”的流程；")
P("（4）**性能数据必须可复查**：同一数据、同一查询、多次取中位数；把 SQL、计划、耗时一起写入 performance.md，别只留一句“变快了”；")
P("（5）**不要承担全部工作**：C 需要 import_batch 与派生表；T-3 周三 C 的 030 没出时，先把 005 与核心导入调通，不空等。")

# ==========================================================================
# 5 C
# ==========================================================================
H1("5  成员 C：数据治理与交付")
P("C 的产出决定“数据能不能安全地用、最终能不能交出去”。派生表、B6 视图/过程/触发器、分析 SQL、安全、前端和交付整合都在他这里；**前端和文档不是边角料**：前端要证明每张表可访问且敏感字段不可见，报告和 PPT 是评分的直接依据。")

H2("5.1  C 的任务清单")
TBL("表 5-1  C 的任务表（派生与治理域 7 张表 + 接管的 B6：视图/过程/触发器）",
    ["编号", "任务", "具体做什么（范围 / 做法）", "交付物（路径）", "完成标准", "截止"],
    [
        ["C1", "查找字典与派生输入剖析",
         "剖析 PostTypes、LinkTypes、HistoryTypes、VoteTypes、CloseReasonTypes、PostNoticeTypes、ReviewTaskTypes：行数、ID–Name 对照、重复 / 缺失；从核心文件统计 ContentLicense 取值分布、Tags 频次 Top-N、每日问答量样例；列出 RQ1–3 所需派生输入字段",
         "docs/profiling/lookups.md、docs/profiling/derived_inputs.md",
         "每个枚举有 ID 列表；核心文件出现但查找表缺失的值有清单并交 A / B 复核；派生字段与 RQ 一一对应", "T-5"],
        ["C2", "派生与治理域设计 + DDL",
         "写 docs/derived_design.md：7 张表的粒度、主键、外键、字段、刷新时机、与 RQ 的对应、保留策略；写 sql/030_derived_governance_schema.sql：tag_stats、tag_cooccurrence、user_activity_summary、analysis_job、analysis_result、import_batch、audit_log；依赖 A / B 的 tags、users、posts 等表",
         "docs/derived_design.md、sql/030_derived_governance_schema.sql",
         "030 在 010 / 020 之后可执行；每张派生表写明“为什么建、何时刷新、如何重建”；字段与 B 的刷新过程 / 触发器一致；A 复核通过", "T-3 周三"],
        ["C3", "研究问题分析 SQL",
         "写 analysis/RQ1_tag_cooccurrence.sql（热点标签、共现对、阈值）、RQ2_answer_quality.sql（回答数、采纳、得分 / 投票关系）、RQ3_user_growth.sql（注册时长与发帖 / 回答 / 徽章 / 声望）；先用小站点跑通；保存样例输出与一句结论；优先使用派生表 / 视图并确认命中索引",
         "analysis/RQ1..RQ3.sql、docs/analysis_results.md",
         "3 个文件可执行且有结果；与 RQ 定义一致；样例结果进报告；B 复核执行计划", "T-2"],
        ["C4", "安全与隐私",
         "写 docs/security.md：敏感字段清单、威胁（越权 / 注入 / XXE / 误删 / 结果泄露）、5 个角色与最小权限、脱敏视图、审计、许可与隐私合规；写 sql/080_security.sql：角色创建（db_owner、etl_writer、analyst_ro、web_ro、auditor，按 DBMS 调整）、GRANT、v_users_public、trg_users_audit（写 audit_log）、可选 RLS 说明；写 tests/security_tests.sql 并贴测试输出（web_ro 读 users 敏感列必须失败）",
         "docs/security.md、sql/080_security.sql、tests/security_tests.sql",
         "测试脚本可重复运行；拒绝访问有明确报错 / 证据；权限矩阵与数据字典敏感字段一致；不影响 B 的导入与 C 的分析", "T-4 方案 / T-2 实现"],
        ["C5", "前端只读列表页",
         "写 web/app.py + 模板：连接 web_ro 只读账号；首页列出所有业务表（users 通过 v_users_public，其余基表；从 information_schema 取清单并按白名单排序）；每表分页 50 行、按主键排序；表头取列名；标识符白名单 / 引用转义；查询参数化；无写操作；出错有友好提示；写启动命令与端口说明；截图至少 3 张",
         "web/、docs/frontend.md、docs/screenshots/",
         "能打开每张业务表页面；分页正常；users 页无敏感列；注入测试无异常；B 按说明能启动；截图齐全", "T-3 骨架 / T-2 完成"],
        ["B6", "查询视图、存储过程、约束触发器（接管）",
         "写 sql/050_views_query.sql（v_question_detail、v_tag_usage、v_user_activity、v_import_qc）；sql/060_procedures.sql（3 个刷新过程 + sp_run_analysis + fn_orphan_report）；sql/070_triggers.sql（trg_accept_answer_check、trg_tag_stats_inc）；说明导入期间跳过增量触发器、导入后统一刷新；与 080 安全对象合计 6 视图 + 4 过程 + 3 触发器 + 1 函数；写 tests/b6_objects_tests.sql、报告第 6 章、PPT 第 8 页",
         "sql/050、060、070；tests/b6_objects_tests.sql；docs/report/06_views_triggers_procedures.md；docs/report/ppt_slide_08.md",
         "对象在空库可建；4 视图有结果；4 过程可执行且幂等；2 个业务触发器按预期拦截/维护；6 视图 + 4 过程 + 3 触发器 + 1 函数总账通过夹具与真实数据测试", "T-2"],
        ["C6", "交付整合",
         "写 README.md（数据来源 / 版本 / SHA256、环境、从零重建步骤、目录说明、前端启动命令）；按 B 的 rebuild_log 校对；把 docs/report/01..11 合并为最终 Word / PDF；统稿 12 页 PPT；写 ai-log/summary.md 汇总三人 AI 贡献（日期、工具、去向、采纳 / 修改）；打包 zip 时排除原始 dump、数据文件、密码；按课程要求命名与提交",
         "README.md、最终报告、PPT、ai-log/summary.md、源代码包 zip",
         "另一环境按 README 复跑通过（与 B 一起；G4 主库导入由小组确认）；报告结构与课程要求一致；PPT 页数与分工一致；zip 可解压可重建；A、B 确认各自章节", "T-1"],
        ["C7", "报告 6、9–11 章与答辩组织",
         "写 docs/report/06_views_triggers_procedures.md 与 09..11.md（安全与隐私、前端展示、分工与总结含 AI 贡献声明）；做 PPT 第 8–11 页；组织两轮模拟答辩（问题清单、时间控制）；确保每人讲自己高光页；跟踪 AI 记录完整",
         "docs/report/06、09..11.md、PPT 8–11 页、模拟答辩记录",
         "T-2 末交初稿；T-1 定稿；PPT 统稿完成；两轮模拟答辩有记录且改进项关闭", "T-2 → T-1"],
        ["C8", "验收清单与人工核验",
         "建 docs/acceptance.md：按第 8 章验收对照逐条勾选（表数、约束、索引、对象、导入、安全、前端、报告、PPT、代码包）；把每项证据链接到文件 / 截图；发现缺项当天派单",
         "docs/acceptance.md",
         "每条验收项有“证据链接 + 负责人 + 状态”；无空项；提交前全员确认", "T-1"],
    ],
    [0.8, 2.0, 4.8, 3.4, 3.4, 1.6], font_size=7.9, header_size=8.2, center_cols=(0, 5))

H2("5.2  C 的完成判定")
P("□ 7 张派生与治理表 DDL 可建，刷新后与全量重算一致；")
P("□ B6（050/060/070）与 080 合计 6 视图 + 4 过程 + 3 触发器 + 1 函数，在夹具与真实数据上测试通过；")
P("□ 3 个研究问题都有可执行 SQL、样例结果与执行耗时；")
P("□ 5 个角色的权限矩阵与测试记录齐全，包含拒绝访问的证据；")
P("□ 前端能分页列出所有业务表（users 走脱敏视图），无写入口；")
P("□ T-1 交付 README、报告、PPT、AI 汇总、代码包；G4 主库复跑由 B/小组确认后闭环。")

H2("5.3  C 容易踩的坑")
P("（1）**前端不要硬编码列名**：从 information_schema 读表 / 列，配合白名单；users 只展示 v_users_public；否则字段一改页面就坏；")
P("（2）**不要用 web_ro 直接查 users 敏感列**：安全测试必须证明它查不到；如果为了演示方便给了权限，安全章节就得零分；")
P("（3）**统稿不等于重写**：各章内容归作者，C 只统一格式、术语和图表编号；要改内容先征得作者同意；")
P("（4）**不要把原始 dump、密码、连接串打进 zip**：打包前用目录清单检查；README 写重建命令，不写个人口令；")
P("（5）**不要等所有表冻结才动手**：T-4 前先把派生设计、安全方案、前端空壳做出来；否则 T-2 会挤在一起。")

# ==========================================================================
# 6 交接表与接口约定
# ==========================================================================
H1("6  交接表与接口约定")
P("这一章是分工的“接口”。卡住通常不是不会做，而是交接物不合格。每一项交接都要满足“接收标准”，接收人当天确认或提出缺口。")

H2("6.1  交接清单")
TBL("表 6-1  交接表",
    ["序号", "交接物", "从 → 到", "截止", "接收标准", "不交的后果"],
    [
        ["1", "数据版本记录与站点清单", "B / A → 全员", "T-6", "URL、发布日期、SHA256、文件清单写入 docs/data.md", "全部设计无依据"],
        ["2", "内容域映射规则（10 表）", "A → B、C", "T-5 周五", "每字段有源属性 / 类型 / 可空 / 转换；3 个字段回查样例", "B 无法写导入器"],
        ["3", "三份剖析报告", "A / B / C → A 汇总", "T-5 周五", "行数、空值、孤儿、枚举结论；附查询或命令", "ER / 约束缺乏依据"],
        ["4", "需求（3 RQ + 8 BR）", "A → 全员", "T-5 周五", "编号完整、可追溯；B、C 审阅意见", "派生表 / 索引无依据"],
        ["5", "ER v1 + 设计取舍", "A → B、C", "T-4 周五（G1）", "22 张基线表全部出现（可选审核/公告 5 张按文件启用）；自引用 / NULL 有说明；B、C 评审通过", "不能写最终 DDL"],
        ["6", "内容域 DDL", "A → B", "T-3 周二", "空库可建 10 表；PK/FK/CHECK 齐全；与字典一致", "导入器无法启动"],
        ["7", "用户互动域 DDL（基线 5 张；审核/公告 5 张可选）", "B → A（复核）、C", "T-3 周二", "基线 5 表可建（缺失审核文件有记录）；PK/FK/CHECK 齐全", "ER 与表清单无法定稿"],
        ["8", "派生 / 治理域 DDL", "C → A（复核）、B", "T-3 周三", "7 表可建；字段与刷新策略一致", "导入无法记录批次；过程 / 索引缺对象"],
        ["9", "小站点导入结果与校验", "B → C、A", "T-3 周五（G2）", "导入命令、行数核对、孤儿统计、运行日志", "C 无法做统计与 RQ"],
        ["10", "视图/过程/触发器（B6，C 接管）", "C → A（复核）、B", "T-2 周三", "4 视图 + 4 过程 + 2 业务触发器 + fn_orphan_report 可执行、幂等；测试通过", "分析/前端与安全对象无法闭环"],
        ["11", "安全脚本与测试证据", "C → A、B", "T-2 周五", "5 角色权限矩阵、拒绝访问日志、可重复运行", "安全章节无证据；A 无法签核字典"],
        ["12", "索引与性能报告", "B → A、C", "T-2 周五", "3 组 EXPLAIN 对比 + 保留索引清单 + 复现命令", "报告性能章节空缺"],
        ["13", "报告章节与 PPT 页", "A / B / C 各自", "T-2 初稿 / T-1 定稿", "docs/report/01..11.md 与 PPT 各页提交", "统稿无法进行"],
        ["14", "AI 台账", "每人 → C", "持续，T-1 汇总", "每次使用一条：日期、工具、去向、采纳 / 修改", "贡献声明缺失"],
        ["15", "README / 报告 / PPT / 代码包", "C → 全员", "T-1 周五（G5）", "全新环境复跑通过；docs/acceptance.md 全绿", "无法提交"],
    ],
    [0.7, 3.2, 2.4, 1.6, 5.6, 2.5], font_size=7.9, header_size=8.2, center_cols=(0, 3))

H2("6.2  接口约定")
P("（1）**命名与格式**：表 / 列名以 A 的数据字典和 ER 为准；时间统一 timestamptz、按 UTC 存储；空值按数据字典语义，不用 0 或空串替代 NULL；所有脚本 UTF-8 编码，文件头注释写明 owner 与任务编号（如 `-- owner: A; task: A6`）；")
P("（2）**脚本顺序**：`sql/run_all.sql` 按 005 → 010 → 020 → 015 → 030 → 040 → 050 → 060 → 070 → 080 执行（015 为 A 追加的 content→users 外键脚本）；080 需要具备 CREATEROLE 权限的账号（或由 C 单独执行）；导入后由 060 的过程刷新派生层，并以 `025`/ETL 等价逻辑构建 `fk_votes_post`（NOT VALID）；")
P("（3）**导入命令**：`python etl/import_dump.py --site-dir <解压目录> --dsn <连接串> [--batch-size 5000] [--dump-release YYYY-MM-DD] [--source-sha256 <sha>] [--dry-run]`；README 必须给出同一条命令与预期输出；")
P("（4）**变更流程**：任何表 / 列 / 约束 / 权限改动，先由 A 改字典与 ER，再修改 scripts，最后更新 tests 与报告；改动记入 docs/decisions.md；G3 后只修错，不改架构；")
P("（5）**命名冲突与归口**：设计问题归 A 决策；实现与性能问题归 B；安全策略归 C（涉及可用列的调整需 A、B 同意）；报告内容归各章作者，C 只做格式与统稿；")
P("（6）**复核响应**：交接物交付后 2 天内给出“通过 / 修改后通过 / 不通过”；逾期由主责人催办，站会记录。")

# ==========================================================================
# 7 周计划
# ==========================================================================
H1("7  六周周计划")
P("按周照做即可。周末硬检查没通过时，周会只讨论补救方案，不讨论新需求；必要时压缩功能，但保留“表结构、导入、约束、安全证据、报告”这条最小主线。")
TBL("表 7-1  周计划（T 为答辩周）",
    ["周", "A：建模与需求", "B：实现与性能", "C：治理与交付", "周末硬检查（Gate）"],
    [
        ["T-6",
         "A1 定需求 / 模板 / 决策记录；全员定站点、DBMS、3 个 RQ",
         "B1 建库 / 装依赖 / etl --help 骨架",
         "建 AI 台账；敏感字段初稿；收报告与答辩要求",
         "决策清单前 6 项闭合；空库能建；模板 / 骨架入库"],
        ["T-5",
         "A2 剖析内容域；A3 需求；A4 映射 v1",
         "B2 剖析用户互动域；B3 DDL 草稿；确定 staging 与导入接口",
         "C1 查找表与派生输入剖析；C4 安全需求初稿",
         "三份 profiling；requirements v1；映射 v1；文件缺失清单"],
        ["T-4",
         "A5 ER 定稿与设计取舍；G1 评审",
         "复核 ER；staging / 导入数据流设计；DDL 细修",
         "C2 派生设计；C4 安全方案 v1；C5 前端页型（空库）",
         "**G1：ER 冻结**；22 张基线表清单确认（审核/公告 5 张可选）"],
        ["T-3",
         "A6 010 DDL（周二）；字典定稿；报告 1–4 章初稿",
         "B3 020 DDL（周二）；B4 导入器（周五跑通）",
         "C2 030 DDL（周三）；C5 前端骨架",
         "**G2：小站点导入成功（周五）**；行数 / 孤儿报告"],
        ["T-2",
         "A7 论证定稿；A8 复核 B / C；A9 报告 1–4 定稿",
         "B5 索引与性能；复核 C 的 B6 接口并在 PG16 复跑",
         "C3 RQ 分析；C4 安全实现与测试；C5 前端完成；B6 视图/过程/触发器（050/060/070）",
         "**G3：DDL 冻结**；3 组 EXPLAIN；安全测试证据；RQ 结果"],
        ["T-1",
         "A9 报告 / PPT 定稿；准备跨领域问答；AI 记录补齐",
         "B7 全新环境重建；B8 报告 5/7/8 章与 PPT 5/7 页",
         "C6 README / 统稿 / PPT / AI 汇总 / 打包；C7 报告 6、9–11 章与 PPT 8–11 页；C8 验收；两轮模拟答辩",
         "**G4：全新环境复跑通过（周中）**；**G5：报告 / PPT / 包定稿（周五）**"],
        ["T（答辩周）", "提交与答辩；回答需求 / 建模问题", "提交与答辩；回答实现 / 性能问题", "提交与答辩；回答安全 / 前端 / AI 贡献问题", "全员按分工答辩；记录老师反馈"],
    ],
    [1.15, 3.15, 3.55, 3.55, 4.6], font_size=7.8, header_size=8.2, center_cols=(0,))

# ==========================================================================
# 8 验收对照
# ==========================================================================
H1("8  验收对照")
P("每条课程要求都要落到“谁提供证据、谁复核”。C 把这些条目搬进 docs/acceptance.md，提交前逐项勾选；没有证据链接的条目视为未完成。")
TBL("表 8-1  验收对照",
    ["验收项", "主责 / 协作", "证据（文件 / 命令）", "复核", "最晚"],
    [
        ["表不少于 20 张（22 张基线；审核/公告 5 张可选时为 27）", "A 口径，B 用户互动域/ETL，C 派生", "docs/data_dictionary.md；sql/*.sql；\\dt 清单", "C", "T-2"],
        ["PK / FK / UK / CHECK 约束", "A（内容域）、B（互动域）", "sql/010、020；约束查询结果 docs/schema_evidence.md", "交叉复核", "T-3"],
        ["ER 图与规范化论证", "A", "docs/er_model.*；docs/design_notes.md；报告第 3–4 章", "B", "T-4"],
        ["数据字典与映射", "A 统稿，B / C 提供领域", "docs/data_dictionary*.md；docs/profiling/*.md", "B、C", "T-3"],
        ["ETL 可复现", "B", "etl/import_dump.py；docs/etl.md；docs/rebuild_log.md；tests/verify_counts.sql", "A、C", "T-1"],
        ["索引与性能", "B", "sql/040_indexes.sql；docs/performance.md；3 组 EXPLAIN", "A", "T-2"],
        ["视图 / 过程 / 触发器", "C（B6 接管 050/060/070 + 安全对象 080）", "sql/050、060、070、080；tests/b6_objects_tests.sql、security_tests.sql；测试输出", "A、B", "T-2"],
        ["派生表与研究问题结果", "C", "sql/030；analysis/RQ1..3.sql；docs/analysis_results.md", "B", "T-2"],
        ["安全与隐私", "C", "docs/security.md；sql/080；tests/security_tests.sql；权限测试记录", "A、B", "T-2"],
        ["前端 list 各表", "C", "web/；docs/frontend.md；docs/screenshots/", "B", "T-2"],
        ["设计文档", "各章作者（01–04 A；05/07/08 B；06/09–11 C），C 统稿", "docs/report/01..11.md；最终 Word / PDF", "全员", "T-1"],
        ["PPT 与模拟答辩", "C 统稿", "PPT；两轮模拟答辩记录", "全员", "T-1"],
        ["AI 贡献声明", "每人记录，C 汇总", "ai-log/A、B、C.md；ai-log/summary.md；报告第 11 章 / 附录", "全员", "T-1"],
        ["源代码包与 README", "C", "zip；README；全新环境复跑记录", "B 验证", "T-1"],
    ],
    [3.7, 2.5, 6.0, 2.2, 1.6], font_size=7.9, header_size=8.2, center_cols=(3, 4))

# ==========================================================================
# 9 待确认事项
# ==========================================================================
H1("9  待确认事项")
P("以下 7 件事在 T-6 周第一次站会上拍板；未确认前按“默认 / 建议”推进，确认后把本表状态改为“已定”并记入 docs/decisions.md。")
TBL("表 9-1  待确认事项",
    ["事项", "默认 / 建议", "负责人", "最晚", "状态"],
    [
        ["三人的真实姓名", "在封面与表 1-1 替换 A / B / C", "全员", "T-6", "待确认"],
        ["DBMS", "PostgreSQL 16；若课程要求信创库则 openGauss", "B", "T-6", "待确认"],
        ["站点与 dump 版本", "bioacoustics.stackexchange.com，2026-03-31 社区镜像，SHA256 已记录；是否换官方包/中等站点待小组确认", "B", "T-6", "部分完成"],
        ["审核 / 公告文件是否存在", "已确认缺失，不建相关 5 表（基线 22 张）；有文件时扩展为 27 张", "B", "T-5", "已定"],
        ["研究问题终版", "已采用 RQ1 标签共现、RQ2 回答质量、RQ3 用户成长", "A", "T-6", "已定"],
        ["“爬取数据”还是官方 dump", "按官方 Data Dump 执行；若老师要求爬虫，需另加采集任务并重排", "A", "T-6", "已定（按 dump）"],
        ["报告模板、答辩日期与时长", "以课程通知为准；C 收集后写入 README 与周计划", "C", "T-6", "待确认"],
    ],
    [4.0, 6.6, 1.6, 1.6, 2.2], font_size=8.6, center_cols=(2, 3, 4))

# ==========================================================================
# 附录 A 检查清单
# ==========================================================================
H1("附录 A  打印用检查清单")
P("每人打印自己的一页，完成一项勾一项；周末站会只核对勾选项。", indent=False, size=9.5, color=GRAY)

H2("A 的检查清单")
for line in [
    "□ T-6　站点 / DBMS / 3 个研究问题有结论；requirements 与字典模板建好；decisions.md 已开",
    "□ T-5　内容域剖析完成；requirements v1；映射 v1 交给 B、C；三份 profiling 汇总到 A",
    "□ T-4　ER 冻结（G1），覆盖 22 张基线表（+5 可选）；B、C 评审通过并留记录",
    "□ T-3　010 DDL 空库执行通过；数据字典定稿；报告 1–4 章初稿",
    "□ T-2　完成对 B / C DDL、索引、B6 视图/过程/触发器（C 接管）的复核；报告 1–4 章定稿；规范化论证定稿",
    "□ T-1　报告与 PPT 2–4 / 6 页定稿；跨领域 3 问准备好；AI 台账补齐",
]:
    P(line, indent=False, size=10, space_after=5)

H2("B 的检查清单")
for line in [
    "□ T-6　空库可建；etl --help 可运行；docs/env.md 完成",
    "□ T-5　用户互动域剖析完成；缺失文件清单已交 A、C；唯一约束结论明确",
    "□ T-4　ER 复核完毕；staging 表与导入接口确定；DDL 细修完成",
    "□ T-3　020 DDL 空库执行；小站点导入成功（G2）；行数核对与孤儿统计留档",
    "□ T-2　4 索引组 / 至少 3 组 EXPLAIN 对比完成；复核 C 的 B6 接口并在 PG16 复跑通过",
    "□ T-1　全新环境复跑通过（G4）；报告 5、7、8 章与 PPT 5 / 7 页定稿；AI 台账补齐",
]:
    P(line, indent=False, size=10, space_after=5)

H2("C 的检查清单")
for line in [
    "□ T-6　AI 台账模板建好；敏感字段初稿完成；收齐报告与答辩要求",
    "□ T-5　查找表与派生输入剖析完成；缺失枚举清单已交 A、B",
    "□ T-4　派生表设计完成；安全方案 v1；前端页型确定（空库）",
    "□ T-3　030 DDL 可建；前端骨架可运行；安全脚本草稿",
    "□ T-2　RQ1–3 有结果；权限测试有允许 / 拒绝证据；前端完成并截图；B6 050/060/070 与 B6 测试通过",
    "□ T-1　README / 报告 / PPT / AI 汇总 / 代码包完成；真实数据复跑通过（G4 主库由小组确认）；两轮模拟答辩；acceptance.md 全绿",
]:
    P(line, indent=False, size=10, space_after=5)

# ==========================================================================
# 附录 B 命令速查
# ==========================================================================
H1("附录 B  命令速查（接口约定）")
P("下列命令用于把“各自为战”的产出串起来；实现时以脚本为准，README 必须给出同样的命令与预期输出。")
CODE("""# 0. 环境自检（B，T-6）
psql --version
python --version
psql -d sedb -c "select current_database(), version();"

# 1. 建库后按序执行（B 维护 run_all.sql；C 的 080 需要 CREATEROLE 权限）
psql -d sedb -f sql/run_all.sql

# 2. 导入（B；site-dir 为解压后的站点目录）
python etl/import_dump.py --site-dir data/<site> --dsn "$SEDB_DSN" --batch-size 5000
python etl/import_dump.py --site-dir data/<site> --dsn "$SEDB_DSN" --dry-run

# 3. 校验（B）
psql -d sedb -f tests/verify_counts.sql
psql -d sedb -f tests/verify_constraints.sql

# 4. 刷新派生层（C，或 B 在导入后执行）
psql -d sedb -c "CALL sp_refresh_tag_stats();"
psql -d sedb -c "CALL sp_refresh_tag_cooccurrence();"
psql -d sedb -c "CALL sp_refresh_user_activity();"

# 5. 分析查询（C）
psql -d sedb -f analysis/RQ1_tag_cooccurrence.sql
psql -d sedb -f analysis/RQ2_answer_quality.sql
psql -d sedb -f analysis/RQ3_user_growth.sql

# 6. 安全测试（C）
psql -d sedb -f tests/security_tests.sql

# 7. 启动前端（C；web_ro 只读账号，连接信息用环境变量）
python web/app.py""", size=8.0)
N("注：以上为接口约定，函数 / 过程名以最终 DDL 为准；密码与连接串不得写入仓库。")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(16)
r = p.add_run("（分工方案完 · 与《StackExchange逆向工程与本地数据库设计方案》配套使用）")
set_run_font(r, size=9, color="7F7F7F")

doc.save(OUT)
print("saved:", OUT)
