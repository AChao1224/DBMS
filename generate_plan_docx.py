# -*- coding: utf-8 -*-
"""
生成《Stack Exchange Data Dump 逆向工程与本地数据库设计方案》Word 文档。
依赖：python-docx、matplotlib（图片由 make_figures.py 生成）。
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "StackExchange逆向工程与本地数据库设计方案.docx")
FIG_ARCH = os.path.join(BASE, "figures", "fig_architecture.png")
FIG_ER = os.path.join(BASE, "figures", "fig_er_core.png")

NAVY = "1F3864"
INK = "222222"
GRAY = "595959"
LIGHT = "F2F6FC"
HEAD_FILL = "1F3864"
GROUP_FILL = "D9E2F3"

doc = Document()

# --------------------------------------------------------------------------
# 基础工具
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
    """支持 **加粗** 与换行的行内写法。"""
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


def _top_border(p, color=NAVY, sz=8, space=3):
    pPr = p._p.get_or_add_pPr()
    old = pPr.find(qn("w:pBdr"))
    if old is not None:
        pPr.remove(old)
    pBdr = OxmlElement("w:pBdr")
    top = OxmlElement("w:top")
    top.set(qn("w:val"), "single")
    top.set(qn("w:sz"), str(sz))
    top.set(qn("w:space"), str(space))
    top.set(qn("w:color"), color)
    pBdr.append(top)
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


def FIG(path, cap, width_cm=15.2):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(6)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(cap, keep=False)


def CODE(text):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _set_table_borders(t, color="BFBFBF", sz=4)
    _set_grid(t, [16.0])
    c = t.rows[0].cells[0]
    c.width = Cm(16.0)
    _shade_cell(c, "F5F5F5")
    _write_cell(c, text, size=8.5, align="left", east="宋体", latin="Consolas")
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

# 页眉页脚（首页即封面不显示）
sec.different_first_page_header_footer = True
hp = sec.header.paragraphs[0]
hp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run("数据库实践课程设计 · Stack Exchange 数据逆向工程与本地数据库设计方案")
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

doc.core_properties.title = "Stack Exchange Data Dump 逆向工程与本地数据库设计方案"
doc.core_properties.author = "数据库实践课程设计小组"
doc.core_properties.subject = "数据库实践课程设计·第二大类·方案稿"
doc.core_properties.keywords = "Stack Exchange; Data Dump; 数据库设计; ER; ETL; 课程设计"
doc.core_properties.comments = "方案稿 V1.0，供小组讨论与填报使用。"

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(66)
p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("数据库实践 · 课程设计")
set_run_font(r, size=12, bold=True, color=NAVY, east="黑体", latin="Arial")
p.paragraph_format.space_after = Pt(6)

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(26)
r = p.add_run("────────────────────────")
set_run_font(r, size=10, color="8EA9DB", east="宋体")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1.25
r = p.add_run("Stack Exchange Data Dump")
set_run_font(r, size=26, bold=True, color=NAVY, east="黑体", latin="Arial")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(14); p.paragraph_format.line_spacing = 1.25
r = p.add_run("逆向工程与本地数据库设计方案")
set_run_font(r, size=26, bold=True, color=NAVY, east="黑体", latin="Arial")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(70)
r = p.add_run("——面向问答数据挖掘的本地关系数据库设计（方案稿）")
set_run_font(r, size=16, color="404040", east="黑体", latin="Arial")

info_lines = [
    ("题目类别", "第二大类  数据库设计（第 2 题）"),
    ("小组人数", "3 人"),
    ("小组成员", "____________　　____________　　____________"),
    ("指导教师", "____________"),
    ("版本", "V1.0（方案稿）"),
    ("日期", "________ 年 ____ 月 ____ 日"),
]
for label, value in info_lines:
    p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(5); p.paragraph_format.line_spacing = 1.35
    r = p.add_run(label + "：" )
    set_run_font(r, size=11, bold=True, color="404040", east="黑体", latin="Arial")
    r = p.add_run(value)
    set_run_font(r, size=11, color="000000")

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(96)
r = p.add_run("本方案依据课程任务书与评分反馈编制；带“待确认”的内容需小组讨论后定稿。")
set_run_font(r, size=9, color="7F7F7F")
p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("方案稿用于明确范围、技术路线、分工与进度；正式设计文档按第 11.3 节结构展开。")
set_run_font(r, size=9, color="7F7F7F")

doc.add_page_break()

# --------------------------------------------------------------------------
# 目录（章节 + 摘要说明，不含页码）
# --------------------------------------------------------------------------
p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(16)
r = p.add_run("目　录")
set_run_font(r, size=18, bold=True, color=NAVY, east="黑体", latin="Arial")
_bottom_border(p, color="8EA9DB", sz=6, space=6)

toc = [
    ("1  项目概述", "选题背景、建设目标、范围边界与编制依据"),
    ("2  任务要求与验收对照", "硬性约束、评分关注点与本方案的响应"),
    ("3  数据来源与前期准备", "版本锁定、文件构成、采样策略、数据剖析与材料清单"),
    ("4  需求分析", "使用者、功能/非功能需求、研究问题与业务规则"),
    ("5  总体技术路线", "设计方法、技术架构、选型与部署假设"),
    ("6  概念结构设计", "实体簇、核心联系、ER 取舍与关键约定"),
    ("7  逻辑与物理设计初步方案", "表清单、映射规则、键与约束、规范化、索引、视图/触发器/存储过程、安全、ETL"),
    ("8  工作分解与人员分工", "三个角色、领域与横切职责、交付物责任矩阵、协作规范"),
    ("9  进度安排与检查点", "倒排里程碑与阶段冻结（Gates）"),
    ("10  风险与应对", "数据、完整性、性能、进度与合规风险"),
    ("11  交付物清单与文档结构", "报告目录、PPT 结构、源代码包目录"),
    ("附录 A  待确认决策清单", "需要小组尽快拍板的事项"),
    ("附录 B  AI 贡献记录模板", "逐条记录 AI 使用、采纳与人工修改"),
    ("附录 C  术语表", "常用术语与缩写"),
    ("参考依据", "任务书、官方 schema 文档与数据来源"),
]
for title, desc in toc:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(8)
    pf.space_before = Pt(0)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.35
    pf.tab_stops.add_tab_stop(Cm(4.9))
    r = p.add_run(title)
    set_run_font(r, size=11, bold=True, color="1F3864", east="黑体", latin="Arial")
    r = p.add_run("\t" + desc)
    set_run_font(r, size=9, color="7F7F7F")

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(16)
r = p.add_run("说明：本文档为方案稿，不替代最终设计文档；表号为“表 章-序”，图号为“图 章-序”。"
              "文中 [待确认] 事项汇总于附录 A。")
set_run_font(r, size=8.5, color="7F7F7F")

doc.add_page_break()

# ==========================================================================
# 1 项目概述
# ==========================================================================
H1("1  项目概述")

H2("1.1  选题与背景")
P("数据库实践课程设计以小组为单位，面向一个真实的数据库应用场景完成需求分析、结构设计、实现与验收。"
  "本组选择第二大类第 2 题：以 Stack Exchange Data Dump 为研究对象，对其数据结构进行逆向工程，"
  "设计并实现一个面向代码分析与数据挖掘研究的本地关系数据库。")
P("Stack Exchange 旗下站点（含 Stack Overflow）的公开数据转储以 XML 文件发布。"
  "转储字段为批量导出的扁平结构，实体关系隐含在命名与取值之中，并包含多值属性（如帖子的标签串）、"
  "自引用（问题与回答）、历史快照（编辑者显示名）以及可空引用（被删除用户）等复杂情形。"
  "把这些结构还原为规范化的本地关系模式，并支撑后续查询与挖掘，是本题的核心工作。")

H2("1.2  建设目标")
P("本方案计划交付一个可重复构建、可验证的本地数据库，具体目标如下：")
P("（1）完成 8 个核心数据文件及随版本提供的查找/审核类文件的逆向分析，形成需求分析、ER 图、关系模式与数据字典；")
P("（2）设计不少于 20 张表（本方案以 22 张为基线，审核/公告文件存在时扩展为 27 张），具备主键、外键、唯一与检查约束，体现自引用、多值拆分、历史快照等复杂结构；")
P("（3）实现可复现的 ETL 导入与数据校验，能够从原始 XML 重建核心库，并记录批次与校验信息；")
P("（4）围绕 3 个研究问题设计索引、视图、触发器与存储过程，以 EXPLAIN 执行计划与耗时数据说明优化效果；")
P("（5）设计基于角色的访问控制、脱敏视图与审计机制，给出隐私保护与许可合规方案；")
P("（6）实现只读前端，能够 list 各表数据，满足课程对前端的最低要求；")
P("（7）形成设计文档、答辩 PPT 与源代码包，并如实记录 AI 辅助部分及其人工修改。")

H2("1.3  范围与边界")
P("**范围内**：一个 Stack Exchange 站点的公开数据转储（本次使用 bioacoustics.stackexchange.com 2026-03-31 社区镜像，最终范围按数据获取条件确定）；"
  "本地关系数据库的需求、概念、逻辑与物理设计；ETL 导入与校验；索引与存储过程优化；安全与隐私设计；只读展示。")
P("**不在范围内**：爬虫实现（以官方 Data Dump 为准）；自然语言处理或机器学习模型本身（仅设计其结果存储与查询支撑）；"
  "高并发在线服务；复杂的交互式可视化前端。")
P("需要说明的是，任务书题面出现“从 Stack Overflow 网站爬取的数据”，而括号中的题目要求“对 Stack Exchange Data Dump 进行逆向工程”。"
  "本方案按后者执行，即数据来源为官方公开转储；若任课教师另有明确要求，需在开题时确认并调整第 3 章。")

H2("1.4  编制依据")
P("（1）课程任务书《数据库实践 课程设计任务书》及题目列表（第二大类第 2 题）；")
P("（2）课程反馈《各位同学》关于条理性、工作量、复杂性与难度的说明及评分标准；")
P("（3）Stack Exchange 官方 schema 文档（SEDE / Data Dump）；")
P("（4）Internet Archive 上的 Stack Exchange Data Dump 发布页。")
P("文中带“待确认”的内容为方案初稿假设，需小组讨论后在附录 A 的决策清单中闭合。")

# ==========================================================================
# 2 任务要求与验收对照
# ==========================================================================
H1("2  任务要求与验收对照")
P("本章把任务书与评分反馈中的硬性约束、评分关注点逐条转化为本方案的响应，并指明验收证据。"
  "评分反馈特别强调：必须遵循“需求分析 → ER 图 → 表 → 索引/触发器/存储过程”的阶段顺序；"
  "实体之间的复杂关联、规范化程度以及优化与安全的深度思考是得高分的关键，而不是堆砌彼此孤立的表。")

TBL("表 2-1  任务要求与方案响应对照",
    ["任务要求 / 评分关注点", "本方案响应", "验收证据"],
    [
        ["后台数据库设计为主，前端只需能 list 各表数据",
         "以模式、约束、索引、视图、触发器、存储过程与 ETL 为核心；前端只做通用只读列表页",
         "DDL/脚本、性能报告；现场演示"],
        ["3–4 人小组，分工明确",
         "3 人组，按“领域竖切 + 横切职责认领”分工（第 8 章）",
         "分工表、提交记录、答辩分工"],
        ["数据库不少于 20 张表，体现键、外键",
         "22 张基线：8 核心 XML 表 + post_tag + content_license + 5 种子查找表 + 7 派生/治理表；审核/公告 5 张可选（有文件时 27 张）；暂存表另行设置且不计数",
         "表 7-1、DDL、数据字典"],
        ["尽可能体现工作量、复杂度、新颖性",
         "多值标签拆分、自引用问答、双角色外键、历史快照、派生分析表、导入批次血缘与审计",
         "ER 图、规范化论证、触发器/存储过程、实验数据"],
        ["先分析、再 ER、再表、再索引/触发器/存储过程",
         "报告按此顺序组织，各阶段产物独立成节并相互追溯",
         "第 11.3 节报告目录；各章产物"],
        ["规范化到什么程度；索引、视图、存储过程对性能与安全的影响分析",
         "专节论证 1NF–BCNF 取舍；给出索引与对象清单、EXPLAIN 前后对比、角色权限矩阵",
         "7.4–7.7 节、性能测试记录、DCL 脚本"],
        ["优化/性能提升、安全性与隐私保护",
         "批量导入与幂等重跑、可延迟自引用外键、索引裁剪；角色分权、脱敏视图、审计日志、XXE 防护、许可合规",
         "性能对比数据、安全设计节与测试记录"],
        ["交付汇报 PPT + 设计文档 + 源代码包",
         "第 11 章给出交付物结构；源代码包可按 README 从零重建",
         "提交物"],
        ["第二类题目允许 AI 辅助，但必须注明 AI 贡献",
         "建立 AI 贡献台账（附录 B），逐条记录采纳与人工修改，汇总进报告",
         "AI 贡献声明、交互记录"],
        ["同题目小组同时汇报，需要比较",
         "以设计深度与实测数据形成差异：派生层、触发器校验、EXPLAIN 对比、可复现 ETL",
         "PPT 高光页、第 8/11 章"],
    ],
    [4.4, 6.2, 5.4], font_size=8.6, center_cols=())

# ==========================================================================
# 3 数据来源与前期准备
# ==========================================================================
H1("3  数据来源与前期准备")
P("数据是逆向工程的对象与依据。本章明确数据源、文件构成、获取与采样策略、数据剖析计划及需要提前落实的材料。"
  "所有判断以实际解压后的 XML 为准，官方文档仅作为初始参考。")

H2("3.1  数据源与版本锁定")
P("数据来源于 Stack Exchange 公开数据转储（Internet Archive 的 stackexchange 合集，按日期发布）。"
  "每个站点对应一个目录，目录内为若干 XML 文件，通常打包为 7z。方案要求：")
P("（1）记录并锁定 dump 的发布日期、站点名称、下载 URL 与校验值（SHA256），写入仓库 README；")
P("（2）以实际 XML 的属性、取值和空值写法为准，不凭记忆或旧版文档臆测字段；")
P("（3）不同版本可能新增或缺失部分文件与字段；导入脚本对缺失文件给出显式提示，而不是静默跳过；")
P("（4）原始数据与解压文件不纳入 Git，仓库只保留元数据、脚本与文档。")

H2("3.2  文件构成与处理方式")
TBL("表 3-1  数据文件构成与目标表",
    ["类别", "文件（示例）", "内容与用途", "目标表 / 处理"],
    [
        ["核心内容", "Posts.xml", "问题/回答等帖子：类型、父子关系、得分、正文、标签串、许可", "posts、post_tag、content_license"],
        ["核心内容", "Users.xml", "用户、声望、注册与访问时间、个人资料字段", "users"],
        ["核心内容", "Comments.xml", "帖子评论", "comments"],
        ["核心内容", "Votes.xml", "投票类型与赏金", "votes"],
        ["核心内容", "Badges.xml", "用户徽章", "badges"],
        ["核心内容", "PostHistory.xml", "修订历史（含编辑者与历史显示名）", "post_history"],
        ["核心内容", "PostLinks.xml", "相关/重复链接", "post_links"],
        ["核心内容", "Tags.xml", "标签、计数、摘要/Wiki 帖引用", "tags"],
        ["查找/类型", "PostTypes、LinkTypes、HistoryTypes、VoteTypes、CloseReasonTypes 等",
         "各类枚举的 ID–Name 映射", "对应查找表"],
        ["审核/公告", "PostNotices、PostNoticeTypes、ReviewTasks、ReviewTaskTypes、ReviewTaskResults",
         "帖子公告与审核流程（随版本提供情况不同）", "post_notices 等"],
    ],
    [1.8, 4.0, 6.2, 4.0], font_size=8.6, center_cols=(0,))
N("注：最终以实际解压清单为准。审核/公告类文件若缺失，相关表不建，表数仍不低于 20 张（见 7.1 节说明）。"
  "官方 schema 文档可在 Meta Stack Exchange 的“Database schema documentation for the public data dump and SEDE”中查阅。")

H2("3.3  获取与采样策略")
P("（1）**开发阶段**：下载一个中小型站点（压缩包通常为数百 MB 量级）用于打通解析、导入、约束与性能测试，不直接上全量；")
P("（2）**验证阶段**：必要时增大到更大站点评估代表性；最终是否导入 Stack Overflow 全量由磁盘与时间决定"
  "（全量压缩包为数十 GB 量级，解压与导入后占用更大，需按实际情况预留磁盘）；")
P("（3）抽样仅用于性能与流程验证，不改变表结构验证结论；结构与全量保持一致；")
P("（4）若课程要求“爬虫数据”，则需另行设计采集与清洗流程——本方案默认以官方 dump 为准，该点列入附录 A 待确认。")

H2("3.4  数据剖析与质量检查")
P("A、B、C 三人各自负责领域内文件的剖析，结果输出到 docs/profiling/，内容包括：")
P("（1）基本信息：记录数、字段列表与样例、日期范围、字符编码；")
P("（2）空值与异常：各属性缺失率、非法日期或负数、重复主键；")
P("（3）关联完整性：按 7.3 节的隐含外键逐条统计“孤儿”行（子表引用不存在的父行），并记录原因（被删用户、版本差异、解析错误等）；")
P("（4）枚举一致性：PostTypeId、VoteTypeId、LinkTypeId 等取值能否在查找表中找到；")
P("（5）多值属性：Tags 的分隔符、空标签、大小写与前后空格分布。")
P("剖析结果形成数据字典与数据质量报告，是约束设计（哪些外键可以建立、哪些需要隔离）的直接依据。")

H2("3.5  官方 Schema 文档与版本差异")
P("Stack Exchange 官方 schema 文档提供初始字段定义。需重点核对：ContentLicense 等字段是否存在、"
  "审核/公告类文件是否随 dump 提供、字段可空性是否与文档一致。发现差异时记入数据字典备注并通知全员；"
  "任何“文档说有、实际没有”的字段都不得写入最终模式。")

H2("3.6  前期材料与待办")
TBL("表 3-2  前期材料与待办事项",
    ["序号", "材料 / 事项", "用途", "负责人", "状态"],
    [
        ["1", "中小站点 dump（含解压）", "开发、导入与性能验证", "B", "待办"],
        ["2", "完整 dump 或明确的最终范围", "最终导入与答辩演示", "B", "待确认"],
        ["3", "官方 schema 文档（保存版本）", "字段核对与逆向依据", "A", "待办"],
        ["4", "本地 DBMS 环境", "建库、导入与安全实验", "B", "待确认"],
        ["5", "报告模板与答辩要求", "文档格式与 PPT 安排", "C", "待确认"],
        ["6", "研究问题定稿（2–3 个）", "派生表与索引设计依据", "全员", "待办"],
        ["7", "AI 贡献台账（模板见附录 B）", "合规披露", "C", "待办"],
        ["8", "分工表与时间确认", "第 8、9 章落定", "A 牵头", "待办"],
    ],
    [1.0, 5.2, 5.2, 1.6, 3.0], font_size=8.8, center_cols=(0, 3, 4))

# ==========================================================================
# 4 需求分析
# ==========================================================================
H1("4  需求分析")
P("需求分析位于设计的起点。本章先明确使用者与典型场景，再给出功能与非功能需求、研究问题及业务规则。"
  "研究问题不是附加内容，而是派生表、索引与验收查询的来源；评分要求的“复杂性”正来自这些规则与关联。")

H2("4.1  使用者与典型场景")
P("（1）**研究分析者**（只读账号）：按标签、时间、用户检索问答，开展统计与挖掘；读取脱敏后的用户视图；")
P("（2）**ETL 管理员**：执行导入、失败重跑、查看批次与校验结果；")
P("（3）**数据库管理员**：维护模式、索引、权限与备份；")
P("（4）**展示用户**：通过前端浏览各表数据，不进行写操作。")

H2("4.2  功能需求")
TBL("表 4-1  功能需求",
    ["编号", "功能需求", "说明 / 验收"],
    [
        ["FR-01", "批次导入", "从站点 XML 导入核心表与查找表；记录批次行数、耗时、文件校验值；失败可重跑且不产生重复数据"],
        ["FR-02", "逆向映射可追溯", "每个目标列在数据字典中记录源文件.属性、转换规则、数据类型与可空性；抽样核对一致率"],
        ["FR-03", "完整性与一致性", "主键、外键、唯一与检查约束；转储无法保证的跨行规则用触发器校验并记录隔离行"],
        ["FR-04", "标签规范化与热点查询", "Posts.Tags 拆分为 post_tag；标签计数与共现可查询"],
        ["FR-05", "研究问题支撑", "第 4.4 节 3 个研究问题的查询可在合理时间返回（以实测基线为准）"],
        ["FR-06", "分析结果留存", "analysis_job / analysis_result 保存参数与中间结果，便于复现"],
        ["FR-07", "只读展示", "前端能列出每张表的数据（分页），不提供写操作"],
        ["FR-08", "审计与运维", "导入批次与关键字段变更可追溯；提供校验 SQL 与重建脚本"],
    ],
    [1.5, 3.4, 11.1], font_size=8.8, center_cols=(0,))

H2("4.3  非功能需求")
P("（1）**性能**：开发样例上导入在分钟级完成；研究问题涉及的典型查询尽量在秒级返回；索引调整前后以 EXPLAIN 对比；")
P("（2）**可复现**：全新环境按 README 顺序执行脚本即可重建；dump 版本、参数与脚本版本均有记录；")
P("（3）**可靠性**：导入按批次完成或回滚并标记失败；支持断点续跑与幂等重跑；")
P("（4）**安全性**：最小权限、敏感字段脱敏、审计、防注入与防 XXE；")
P("（5）**可维护性**：统一命名、迁移脚本化、文档与模式同步；")
P("（6）**容量**：以实际数据量估算；正文、修订文本等大字段采用可变长存储，避免行溢出（如 PostgreSQL 的 TOAST 机制自动处理）。")

H2("4.4  研究问题与数据支撑")
TBL("表 4-2  研究问题与数据支撑",
    ["编号", "研究问题", "依赖表", "派生 / 索引支撑"],
    [
        ["RQ1", "技术主题演化与标签共现", "tags、post_tag、posts、post_history",
         "tag_stats、tag_cooccurrence；post_tag(tag_id)、posts(creation_date)"],
        ["RQ2", "回答质量与采纳行为", "posts（自引用）、votes、comments、users",
         "user_activity_summary；posts(parent_id)、votes(post_id, vote_type_id)、accepted_answer_id"],
        ["RQ3", "用户成长与社区参与", "users、badges、votes、post_history",
         "user_activity_summary；badges(user_id)、votes(user_id, creation_date)、post_history(user_id)"],
    ],
    [1.3, 4.2, 5.3, 5.2], font_size=8.8, center_cols=(0,))
N("说明：三个问题覆盖内容、质量、用户三条主线，派生表与索引均由此推导；若研究问题调整，须同步更新派生层与验收查询。")

H2("4.5  关键业务规则（初稿）")
P("业务规则是对数据语义的约束，也是“复杂度”的直接载体。以下规则将在数据剖析后逐条验证。")
TBL("表 4-3  关键业务规则",
    ["编号", "规则", "说明 / 落点"],
    [
        ["BR-01", "帖子类型与父子关系", "PostTypeId=1 为问题（ParentId 为空）；回答必须带 ParentId；其他类型按枚举处理。落点：CHECK 与 ETL 校验"],
        ["BR-02", "采纳答案合法性", "AcceptedAnswerId 必须指向同一问题下的回答。落点：触发器（普通外键无法表达同题约束）"],
        ["BR-03", "标签多值拆分", "Posts.Tags 以竖线分隔，去空格后写入 post_tag；标签大小写按原样保留，不自动合并"],
        ["BR-04", "被删用户与匿名内容", "OwnerUserId 可空，保留 OwnerDisplayName 快照；负 ID（如 Community 用户）是否出现以剖析为准"],
        ["BR-05", "历史快照属性", "PostHistory.UserDisplayName、Posts.OwnerDisplayName 是历史值，不随用户改名变化，保留为快照"],
        ["BR-06", "许可与归属", "各内容表记录 ContentLicense；报告与页面保持 CC BY-SA 等归属说明，不删除许可字段"],
        ["BR-07", "审核与公告关系", "若文件存在，post_notices、review_tasks、review_task_results 以外键关联；缺失则降级并记录"],
        ["BR-08", "隐私最小化", "个人资料字段仅在受控角色可查；对外视图脱敏；研究结果只输出聚合信息"],
    ],
    [1.4, 3.3, 11.3], font_size=8.8, center_cols=(0,))

# ==========================================================================
# 5 总体技术路线
# ==========================================================================
H1("5  总体技术路线")
P("本章给出从源数据到可分析数据库的总体路线与技术选型。路线遵循“先分析、再概念、后逻辑与物理”，"
  "避免先写 DDL 再补 ER 的逆向过程；每一步有明确产物与冻结检查点。")

H2("5.1  设计方法")
P("采用分阶段逆向工程方法：")
P("（1）**源结构识别**：字段、取值、空值、枚举与隐含关系；")
P("（2）**概念模型**：实体、联系、基数，形成 ER 图；")
P("（3）**逻辑模型**：关系模式、主外键、规范化论证；")
P("（4）**物理模型**：数据类型、约束、索引、视图、触发器、存储过程与权限；")
P("（5）**ETL 实现**：从小站点开始跑通导入与校验；")
P("（6）**测试与迭代**：性能与安全实验，回到设计修订；")
P("（7）**文档化与答辩**：报告、PPT、源代码包与 AI 贡献声明。")
P("阶段冻结规则：ER 冻结（G1）后才写最终 DDL；DDL 冻结（G3）后只修错不改架构；所有变更记入 docs/decisions.md。")

H2("5.2  技术架构")
P("系统分成五层：数据源、暂存与校验、核心库、派生与治理层、服务与展示。ETL 以 Python 流式解析 XML 并写入暂存表，"
  "完成字段校验与异常隔离后再按依赖顺序装载核心库；核心库由 SQL 过程与触发器维护派生层；"
  "只读视图与分析 SQL 供研究使用，前端以只读账号列出各表数据。安全与审计贯穿导入、存储与访问全过程。")
FIG(FIG_ARCH, "图 5-1  数据分层与技术架构")

H2("5.3  技术选型")
TBL("表 5-1  技术选型",
    ["组件", "选型（推荐）", "备选", "选择理由 / 备注"],
    [
        ["DBMS", "PostgreSQL 16", "MySQL 8.0、openGauss（信创）",
         "支持可延迟约束（便于 posts 自引用批量导入）、部分索引、GIN/全文检索、物化视图、PL/pgSQL 触发器与存储过程、角色与行级安全；若课程要求信创库，先验证 openGauss 对上述特性的兼容性"],
        ["ETL", "Python 3 + lxml + psycopg", "纯 SQL 导入、其他语言",
         "iterparse 流式解析大 XML，边读边清空节点；分批提交；脚本可版本化与续跑"],
        ["前端", "Flask + Bootstrap（只读）", "Streamlit",
         "通用“表清单 → 分页数据”页面，简单可控，完全满足“list 各表数据”"],
        ["版本管理", "Git + 编号迁移脚本", "—",
         "可复现、可追溯；数据文件不入库"],
        ["测试与分析", "psql + EXPLAIN (ANALYZE, BUFFERS) + 校验 SQL", "DBeaver / pgAdmin",
         "以执行计划与耗时作为性能证据；校验 SQL 可回归执行"],
        ["文档", "Markdown 源稿 + Word 定稿", "—",
         "报告与代码同仓管理，图表可追溯"],
    ],
    [1.8, 3.2, 3.4, 7.6], font_size=8.6, center_cols=(0,))

H2("5.4  部署与运行假设")
P("假设可在本地或实验室机器安装 PostgreSQL 与 Python；具备存放 dump 的磁盘空间（全量需较大空间）；"
  "不要求 7×24 在线服务；如允许 Docker 则用容器固化版本，否则本地安装并在 README 记录版本。"
  "实际环境、DBMS 版本与最终数据范围在附录 A 中确认。")

H2("5.5  路线可行性")
P("核心 8 个文件的属性结构清晰，查找表与自引用是主要难点，但均有成熟处理方式：枚举外键、可延迟约束、分阶段导入与触发器校验。"
  "开发阶段以中小站点控风险，性能测试则尽量在大站点上验证可扩展性。路线在 3 人、约 6 周的准备周期内可控。")

# ==========================================================================
# 6 概念结构设计
# ==========================================================================
H1("6  概念结构设计")
P("概念设计聚焦“有哪些实体、实体之间怎样关联”。本章给出实体簇、核心联系与关键取舍；完整的表级外键在 7.1 节展开。")

H2("6.1  实体簇识别")
P("将源数据与设计产物归纳为六个实体簇：")
P("（1）**内容核心**：Posts（问题/回答/其他帖子）、Comments、PostHistory、PostLinks；")
P("（2）**标签**：Tags，以及由 Posts.Tags 拆分出的联系表 PostTag；")
P("（3）**用户**：Users、Badges、Votes；")
P("（4）**元数据/类型**：PostTypes、LinkTypes、HistoryTypes、VoteTypes、CloseReasonTypes、ContentLicense；")
P("（5）**审核与公告**：PostNotices、PostNoticeTypes、ReviewTasks、ReviewTaskTypes、ReviewTaskResults；")
P("（6）**派生与治理**：TagStats、TagCooccurrence、UserActivitySummary、AnalysisJob、AnalysisResult、ImportBatch、AuditLog。")
P("其中第（6）簇并非源数据，而是为研究问题、ETL 溯源与安全审计服务的设计产物，这也是本方案在“照猫画虎”之外体现设计思考的部分。")

H2("6.2  核心联系")
FIG(FIG_ER, "图 6-1  核心实体联系简图（完整外键见 7.1 节）")
TBL("表 6-1  核心联系与基数",
    ["联系", "基数", "实现（外键 / 约束）"],
    [
        ["用户—帖子（拥有）", "1:N", "posts.owner_user_id → users.id（可空：被删用户）"],
        ["用户—帖子（最后编辑）", "1:N", "posts.last_editor_user_id → users.id（与上一行是两种角色）"],
        ["问题—回答", "1:N", "posts.parent_id → posts.id（自引用；问题为空）"],
        ["问题—采纳答案", "0..1 : 1", "posts.accepted_answer_id → posts.id，触发器校验同题且为回答"],
        ["帖子—评论", "1:N", "comments.post_id → posts.id"],
        ["帖子—标签", "M:N", "post_tag(post_id, tag_id)，复合主键"],
        ["帖子—投票", "1:N", "votes.post_id → posts.id"],
        ["用户—投票", "1:N", "votes.user_id → users.id"],
        ["用户—徽章", "1:N", "badges.user_id → users.id"],
        ["帖子—修订", "1:N", "post_history.post_id → posts.id"],
        ["用户—修订", "1:N", "post_history.user_id → users.id（编辑者）"],
        ["帖子—链接", "1:N ×2", "post_links.post_id、related_post_id → posts.id（双角色）"],
        ["帖子—公告/审核", "1:N", "post_notices.post_id、review_tasks.post_id → posts.id（文件存在时）"],
        ["分析任务—分析结果", "1:N", "analysis_result.job_id → analysis_job.id"],
    ],
    [4.6, 1.8, 9.6], font_size=8.7, center_cols=(1,))

H2("6.3  概念模型的关键取舍")
P("（1）**Posts 保持单表 + PostTypeId 判别类型**，不拆成 Questions 与 Answers 两张表。理由：转储本身为单表；"
  "保持源标识与查询简洁；问答关系用自引用外键表达；拆分虽可减少空列，但会引入大量跨表连接并割裂自引用关系。"
  "复杂度因此落在约束与触发器上，这也为后续设计留出深度。")
P("（2）**保留 OwnerDisplayName、UserDisplayName 等历史快照**。这些字段记录“在编辑当时显示名是什么”，"
  "不能由 users 的当前值推导，因此不是冗余，反而是回答历史问题的必要语义。")
P("（3）**Tags 多值属性拆为 post_tag 桥接表**，既满足第一范式，也支持标签反查与共现统计；核心表不再保留标签串。")
P("（4）**派生统计不回写基础表**。TagStats、TagCooccurrence、UserActivitySummary 等独立建表并由过程/触发器维护，"
  "基础表保持规范化，统计结果可重算。")
P("（5）**时间语义统一**：所有日期时间转换为带时区的 timestamptz，统一按 UTC 存储与比较；"
  "查询展示时再按本地时区转换（只在应用层或视图层做）。")

# ==========================================================================
# 7 逻辑与物理设计初步方案
# ==========================================================================
H1("7  逻辑与物理设计初步方案")
P("本章给出初步的关系模式、映射规则、约束、规范化论证、索引与数据库对象计划，以及安全隐私与 ETL 设计。"
  "所有设计需在 L1、L2 剖析后修正；表名与列名统一采用小写下划线命名。")

H2("7.1  表清单（22 张基线 + 5 张可选扩展）")
P("表 7-1 为实际建库口径。基线 22 张 = 8 个核心 XML 表 + post_tag + content_license + 5 张种子查找表 + 派生与治理层 7 张；"
  "审核/公告 5 张当前 dump 无对应 XML，不建空表，仅在文件存在时扩展为 27 张。暂存表 stg_* 与异常隔离表 stg_error 不计入表数。")
TBL("表 7-1  表清单与领域分工",
    ["表名", "说明", "主键", "主要外键 / 约束", "来源", "负责人"],
    [
        ("__GROUP__", "内容域（10 张，A 主责）"),
        ["posts", "问答与其他帖子（正文、得分等）", "id",
         "post_type_id→post_types；parent_id→posts；accepted_answer_id→posts；owner_user_id→users；last_editor_user_id→users",
         "Posts.xml", "A"],
        ["comments", "帖子评论", "id", "post_id→posts；user_id→users", "Comments.xml", "A"],
        ["post_history", "帖子修订历史", "id",
         "post_id→posts；user_id→users；post_history_type_id→history_types", "PostHistory.xml", "A"],
        ["post_links", "相关/重复链接", "id",
         "post_id、related_post_id→posts；link_type_id→link_types", "PostLinks.xml", "A"],
        ["tags", "标签与计数", "id",
         "UK(tag_name)；excerpt_post_id、wiki_post_id→posts", "Tags.xml", "A"],
        ["post_tag", "帖子-标签桥接（多值拆分）", "(post_id, tag_id)",
         "post_id→posts；tag_id→tags", "派生自 Posts.Tags", "A"],
        ["post_types", "帖子类型查找", "id", "—", "PostTypes.xml", "A"],
        ["link_types", "链接类型查找", "id", "—", "LinkTypes.xml", "A"],
        ["history_types", "修订类型查找", "id", "—", "HistoryTypes.xml", "A"],
        ["content_license", "内容许可字典", "code", "—", "ContentLicense 属性去重", "A"],
        ("__GROUP__", "用户互动域（基线 5 张，B 主责）"),
        ["users", "用户与个人资料", "id", "account_id UNIQUE；真实字段 12 列（无 email_hash/profile_image_url/age）", "Users.xml", "B"],
        ["badges", "用户徽章", "id", "user_id→users（同一用户/徽章/日期可重复，不建 UK）", "Badges.xml", "B"],
        ["votes", "投票与赏金", "id",
         "post_id→posts（NOT VALID，保留 242 个历史孤儿）；user_id→users；vote_type_id→vote_types；CHECK(bounty_amount≥0)", "Votes.xml", "B"],
        ["vote_types", "投票类型查找", "id", "—", "种子（实际值 + 官方 schema 超集）", "B"],
        ["close_reason_types", "关闭原因字典", "id", "—（无直接引用列，作为字典保留）", "种子（官方 schema 超集）", "B"],
        ("__GROUP__", "可选审核/公告扩展（5 张，当前 XML 缺失，不建；有文件时启用，B 主责）"),
        ["post_notices", "帖子公告", "id",
         "post_id→posts；post_notice_type_id→post_notice_types", "PostNotices.xml（可选）", "B"],
        ["post_notice_types", "公告类型查找", "id", "—", "PostNoticeTypes.xml（可选）", "B"],
        ["review_tasks", "审核任务", "id",
         "post_id→posts；review_task_type_id→review_task_types", "ReviewTasks.xml（可选）", "B"],
        ["review_task_types", "审核类型查找", "id", "—", "ReviewTaskTypes.xml（可选）", "B"],
        ["review_task_results", "审核结果", "id",
         "review_task_id→review_tasks；user_id→users", "ReviewTaskResults.xml（可选）", "B"],
        ("__GROUP__", "派生分析与治理域（7 张，C 主责）"),
        ["tag_stats", "标签统计（问题/回答数、均分等）", "tag_id", "tag_id→tags", "聚合派生", "C"],
        ["tag_cooccurrence", "标签共现对与次数", "(tag_a_id, tag_b_id)",
         "tag_a_id、tag_b_id→tags；CHECK(tag_a_id < tag_b_id)", "聚合派生", "C"],
        ["user_activity_summary", "用户活跃汇总（发帖/回答/投票/徽章）", "user_id", "user_id→users", "聚合派生", "C"],
        ["analysis_job", "分析任务（参数、状态、时间）", "id", "—", "设计产物", "C"],
        ["analysis_result", "分析中间/结果数据", "id", "job_id→analysis_job", "设计产物", "C"],
        ["import_batch", "导入批次与血缘", "id", "—", "设计产物", "C"],
        ["audit_log", "审计日志（操作、对象、时间、操作者）", "id", "—（操作者为数据库角色）", "设计产物", "C"],
    ],
    [2.6, 4.2, 1.8, 5.0, 1.6, 0.8], font_size=8.0, header_size=8.5, center_cols=(2, 5))
N("注：基线合计 22 张（A 内容 10 + B 用户互动 5 + C 派生/治理 7），满足 ≥20 张要求；"
  "审核/公告 5 张当前无 XML，不建空表，仅在文件存在时扩展为 27 张。查找表实际 XML 也缺失，按 C1 剖析与 A 的决策种子化，"
  "覆盖实际值并保留官方 schema 已定义超集；真实数据无 email_hash/profile_image_url/age（D-016）。")

H2("7.2  逆向映射与装载规则")
P("映射规则如下：")
P("（1）**标识列**：所有 Id 保留源值作为主键（bigint），不用自增代理键替代，便于与原始数据核对；")
P("（2）**数据类型**：Id→bigint；计数值→integer/smallint；日期（ISO 8601）→timestamptz；"
  "长文本（body、post_history.text、about_me）→text；布尔/标记按需→boolean/smallint；")
P("（3）**空值**：XML 中缺失或空串→NULL（先统计空串与缺省差异，避免把空串误当 NULL）；")
P("（4）**枚举**：PostTypeId、VoteTypeId 等存外键，不允许在业务表存中文名；")
P("（5）**多值**：Tags 经暂存拆分写入 post_tag，核心表不保留标签串；")
P("（6）**装载顺序**：查找表 → users → posts（自引用）→ comments/votes/badges/post_history/post_links → tags → post_tag；"
  "posts 的 parent_id、accepted_answer_id 使用可延迟约束或“先装载后校验”的两阶段方式；无法满足约束的行进入隔离表并记录原因；")
P("（7）**幂等**：import_batch 记录文件、行数、校验值与状态；重跑时按批次清理或按主键 upsert；")
P("（8）**安全**：XML 解析关闭 DTD 与外部实体（防 XXE）；文本原样入库，不执行源数据中的任何内容；SQL 一律参数化；"
  "前端输出正文时转义 HTML，防存储型 XSS。")

TBL("表 7-2  关键字段逆向映射示例",
    ["源文件.属性", "目标表.列", "类型", "可空", "转换 / 说明"],
    [
        ["Posts.Id", "posts.id", "bigint", "否", "主键，保留源值"],
        ["Posts.PostTypeId", "posts.post_type_id", "smallint", "否", "外键 → post_types.id"],
        ["Posts.AcceptedAnswerId", "posts.accepted_answer_id", "bigint", "是", "自引用 posts.id；触发器校验同题"],
        ["Posts.ParentId", "posts.parent_id", "bigint", "是", "自引用 posts.id；回答非空"],
        ["Posts.OwnerUserId", "posts.owner_user_id", "bigint", "是", "外键 → users.id；被删用户 → NULL"],
        ["Posts.Tags", "post_tag(post_id, tag_id)", "—", "—", "同时兼容 `<a><b>`（本包实测）与旧格式 `a|b`；去空格，空串不产生行"],
        ["Posts.Body", "posts.body", "text", "是", "保留 HTML；不解释内容"],
        ["Posts.ContentLicense", "posts.content_license", "varchar(64)", "是", "外键 → content_license.code"],
        ["Posts.CreationDate", "posts.creation_date", "timestamptz", "否", "ISO 8601 → UTC"],
        ["Users.Id", "users.id", "bigint", "否", "主键"],
        ["Users.AccountId", "users.account_id", "bigint", "否", "UNIQUE；跨站点账号标识，不进入 v_users_public"],
        ["Users.AboutMe", "users.about_me", "text", "是", "敏感字段；脱敏视图不暴露"],
        ["Votes.VoteTypeId", "votes.vote_type_id", "smallint", "否", "外键 → vote_types.id"],
        ["Votes.BountyAmount", "votes.bounty_amount", "integer", "是", "CHECK ≥ 0"],
        ["Badges.Date", "badges.date", "timestamptz", "否", "ISO 8601 → UTC"],
        ["PostHistory.RevisionGUID", "post_history.revision_guid", "uuid", "是", "不建 UK：4,688 行 / 3,291 个 GUID，803 组重复（D-026）"],
        ["PostHistory.UserDisplayName", "post_history.user_display_name", "varchar(150)", "是", "历史快照，不随 users 更新"],
        ["PostLinks.RelatedPostId", "post_links.related_post_id", "bigint", "否", "外键 → posts.id"],
    ],
    [4.5, 4.0, 1.9, 0.9, 4.7], font_size=8.3, center_cols=(2, 3))
N("注：完整映射（含全部字段）由数据字典承载；本表仅列示范字段。类型可按 DBMS 调整，但源 ID 一律保留。")

H2("7.3  键、约束与完整性")
P("（1）**主键与唯一**：源 Id 作主键；tags.tag_name 唯一（区分大小写）；post_tag、tag_cooccurrence 用复合主键；"
  "B2 已实测 users.account_id 3,874 个值无重复、无空值，建 UNIQUE；badges 存在重复组，不建 UK，均以实际数据为准；")
P("（2）**多角色外键**：posts.owner_user_id 与 last_editor_user_id 均指向 users；post_links.post_id 与 related_post_id 均指向 posts；"
  "post_history.user_id 是编辑者而非作者；这些语义必须在数据字典中写明，避免误用；")
P("（3）**引用动作**：转储是历史归档数据，外键采用 NO ACTION / RESTRICT，不做级联删除；清理按依赖逆序显式执行；"
  "导入阶段允许可延迟约束或分阶段校验，避免装载顺序问题；")
P("（4）**NULL 语义**：posts.parent_id 对问题为空、owner_user_id 对被删用户为空，这些 NULL 有业务含义，"
  "不能用 0 或空串替代；owner_display_name 保存快照；Users 中存在 Id=-1 的 Community 哨兵行，内容表对 -1 的引用不是孤儿，保留不删（D-024）；")
P("（5）**检查约束示例**：votes.bounty_amount ≥ 0；tag_cooccurrence 要求 tag_a_id < tag_b_id 防重复对；"
  "post_history.revision_guid 实测不唯一（803 组重复），不建唯一约束（D-026）；")
P("（6）**跨行约束**：accepted_answer_id 必须指向同一问题（同 parent_id）且 post_type_id 为回答；普通外键无法表达，"
  "使用 BEFORE INSERT/UPDATE 触发器校验，违规行进入隔离表或报错；触发器逻辑写入设计文档并测试；")
P("（7）**对转储完整性的保守处理**：不假设源数据完全满足引用完整性。ETL 统计孤儿率；对“被删用户”类孤儿"
  "（子表 owner_user_id 有值但 users 无记录）可保留行并记入隔离报告，再在“删除外键约束 / 置为 NULL / 改为弱引用”中决策，"
  "理由写入决定日志。这属于有依据的设计取舍，而不是回避问题。")

H2("7.4  规范化论证")
P("（1）**第一范式（1NF）**：Posts.Tags 为多值属性，拆为 post_tag；post_history 的文本与备注保持单值；"
  "暂存表中的原始标签串属于导入中间态，不进入最终模式。")
P("（2）**第二范式（2NF）**：复合主键表 post_tag、tag_cooccurrence 不存在非主属性对主键一部分的依赖；其他表主键均为单列。")
P("（3）**第三范式（3NF）**：类型名称放查找表，posts 只存外键；content_license 独立；问答关系用外键，"
  "不把问题标题或回答正文冗余到其他表。")
P("（4）**BCNF**：核心表在消除上述传递依赖后检查函数依赖；如发现例外（例如某枚举表存在多个候选键），在设计文档中说明。")
P("（5）**有意的受控冗余**：posts.owner_display_name、post_history.user_display_name 是历史快照；"
  "tag_stats、tag_cooccurrence、user_activity_summary 是分析性能的预计算表。前者不参与基础实体事实定义，"
  "后者可重算，均不破坏核心模式的 3NF/BCNF；派生表须写明“为何保留—如何刷新—何时重建”。")
P("（6）**结论**：基线中 15 张核心表（8 核心 XML + post_tag + content_license + 5 种子查找）按 3NF/BCNF 设计，"
  "派生 7 表作为受控冗余；可选审核/公告 5 表在有文件时按同一原则扩展，报告中给出论证与一致性窗口说明。")

H2("7.5  索引设计（计划）")
P("原则：每个外键列有索引覆盖；查询驱动而非全列建索引；导入时先装载后建索引，最后 ANALYZE；"
  "用 EXPLAIN (ANALYZE, BUFFERS) 对比前后计划与耗时，删除无收益索引。")
TBL("表 7-3  索引设计计划",
    ["表", "索引列 / 定义", "类型", "支撑的查询", "备注 / 验证"],
    [
        ["posts", "(post_type_id, creation_date)", "btree", "按类型+时间的问答趋势（RQ1）", "优先"],
        ["posts", "(parent_id)", "btree", "某问题的回答列表（RQ2）", "外键覆盖"],
        ["posts", "(owner_user_id)", "btree", "用户发帖列表（RQ2/RQ3）", "外键覆盖"],
        ["posts", "(last_activity_date)", "btree", "活跃度排序", "附加；实测决定"],
        ["posts", "(accepted_answer_id)", "btree", "采纳答案反查（RQ2）", "可选，视查询"],
        ["comments", "(post_id)", "btree", "帖子评论（RQ2）", "外键覆盖"],
        ["post_history", "(post_id, creation_date)", "btree", "修订时间线（RQ3/审计）", "优先"],
        ["post_history", "(user_id)", "btree", "用户编辑贡献（RQ3）", "外键覆盖"],
        ["post_tag", "(tag_id, post_id)", "btree", "标签反查帖子（RQ1）", "与复合主键互补"],
        ["votes", "(post_id, vote_type_id)", "btree", "帖子投票统计（RQ2）", "覆盖统计"],
        ["votes", "(user_id, creation_date)", "btree", "用户投票行为（RQ3）", "优先"],
        ["badges", "(user_id)", "btree", "用户徽章（RQ3）", "外键覆盖"],
        ["tags", "UNIQUE (tag_name)", "btree 唯一", "标签精确匹配", "约束兼索引"],
        ["posts", "GIN (to_tsvector(title) 或 (body)) 或 pg_trgm", "GIN", "关键词检索", "P2 可选；评估存储与导入耗时"],
        ["posts", "部分索引 (creation_date) WHERE post_type_id=1", "btree 部分", "仅问题的时间线", "与第 1 项二选一，实测决定"],
    ],
    [2.2, 4.0, 1.5, 5.1, 3.2], font_size=8.2, center_cols=(2,))

H2("7.6  视图、触发器与存储过程")
TBL("表 7-4  数据库对象设计（对象总账 6 视图 + 4 过程 + 3 触发器 + 1 函数）",
    ["对象", "类型", "功能 / 用途", "主责"],
    [
        ["v_question_detail", "视图", "问题 + 用户 + 采纳答案摘要（不含不存在的 favorite_count）", "C（B6）"],
        ["v_tag_usage", "视图", "标签的帖子数与得分汇总（RQ1）", "C（B6）"],
        ["v_user_activity", "视图", "用户发帖/回答/投票/徽章汇总（RQ3；仅公开字段）", "C（B6）"],
        ["v_users_public", "视图（脱敏）", "7 个公开列；隐藏 about_me、location、website_url、last_access_date、account_id", "C（080）"],
        ["v_audit_public", "视图（脱敏）", "审计日志公开列，隐藏 detail", "C（080）"],
        ["v_import_qc", "视图", "批次行数核对与孤儿统计（隐藏 note/source_file）", "C（B6）"],
        ["sp_refresh_tag_stats", "存储过程", "重算 tag_stats（不写生成列 avg_score）", "C（B6）"],
        ["sp_refresh_tag_cooccurrence", "存储过程", "全量重建 tag_cooccurrence，重复执行结果一致", "C（B6）"],
        ["sp_refresh_user_activity", "存储过程", "重算 user_activity_summary（含零活跃用户）", "C（B6）"],
        ["sp_run_analysis", "存储过程", "创建分析任务并把代表性结果写入 analysis_result；失败保留 failed", "C（B6）"],
        ["trg_accept_answer_check", "触发器", "校验 accepted_answer_id 指向同题回答", "C（B6）"],
        ["trg_tag_stats_inc", "触发器", "post_tag 增删后按标签重算 tag_stats（支持导入跳过）", "C（B6）"],
        ["trg_users_audit", "触发器（审计）", "users 敏感字段变更写入 audit_log（不记值）", "C（080）"],
        ["fn_orphan_report", "函数", "统计 17 项孤儿引用，供质检调用", "C（B6）"],
    ],
    [4.5, 2.0, 7.9, 1.6], font_size=8.3, center_cols=(3,))
N("说明：B6（050/060/070）已由 C 接管；全部例程 SECURITY DEFINER、PUBLIC 默认 EXECUTE 已收回并按角色授权。"
  "批量导入使用 sedb.skip_tag_stats_trigger 跳过增量触发器，导入后统一刷新；`fn_orphan_report` 在真实数据上报告 votes.post_id 存量孤儿 242 行（D-018）。")

H2("7.7  安全与隐私设计")
P("本地研究环境的主要风险为越权读取个人信息、SQL 注入、恶意 XML、误删误改归档数据以及结果泄露。设计如下：")
P("（1）**角色与最小权限**（见表 7-5）：建库、导入、分析、展示分开授权；高危 DDL 只由 db_owner 执行；")
P("（2）**列级权限与脱敏视图**：users 的 about_me、location、website_url、last_access_date、account_id 不对前端开放（真实数据无 email_hash/profile_image_url）；"
  "对外使用 v_users_public；研究分析同样不能直接读 users 基表，只能通过 v_users_public 取公开列；")
P("（3）**行级安全（可选，PostgreSQL RLS）**：对敏感表加基于角色的策略，仅允许特定角色读取；"
  "作为“进一步安全设计”写入报告并附测试；")
P("（4）**防注入**：前端与脚本全部参数化查询；只读连接；不拼接用户输入；存储过程权限最小化；")
P("（5）**导入安全**：XML 解析禁用 DTD/外部实体（XXE）；限制单文件/单批次大小；校验数值与日期；"
  "不执行正文中的脚本；前端转义输出（防存储型 XSS）；")
P("（6）**审计与备份**：audit_log 记录敏感字段变更与关键操作；import_batch 记录导入；"
  "定期备份（如 pg_dump）并在报告中说明保留策略；")
P("（7）**许可与隐私合规**：Stack Exchange 内容按 CC BY-SA 等许可使用，保留 content_license 并注明来源；"
  "个人资料仅用于课程研究，不尝试重新识别、不对外传播原始数据；报告中的案例尽量聚合或脱敏；数据仅本地保存。")
TBL("表 7-5  数据库角色与权限",
    ["角色", "用途", "权限（最小必要）"],
    [
        ["db_owner", "建库、迁移", "全部 DDL；日常查询不使用该账号"],
        ["etl_writer", "增量导入与刷新", "暂存表与核心表导入所需 DML；import_batch 读写；调用 3 个刷新过程与 fn_orphan_report；无 DDL，不能读写 audit_log；全量重载 ETL 需对象所有者（TRUNCATE/ALTER）"],
        ["analyst_ro", "研究分析", "20 张非敏感基表与 6 视图 SELECT；3 个刷新过程 + sp_run_analysis 可执行；不能直读 users/audit_log 基表"],
        ["web_ro", "前端展示", "20 张非敏感基表 + 6 视图 SELECT（含 v_users_public/v_audit_public）；不能访问 users/audit_log 基表；不能执行任何例程"],
        ["auditor", "审计与质检", "audit_log、import_batch、v_import_qc、v_users_public、v_audit_public SELECT；可执行 fn_orphan_report"],
    ],
    [2.6, 3.2, 10.2], font_size=8.7, center_cols=(0,))
P("**安全测试**：越权查询测试（web_ro 访问敏感列应失败）、SQL 注入尝试、XXE 样例、触发器约束验证，"
  "结果与截图写入设计文档。")

H2("7.8  ETL 与容量规划")
P("（1）**流程**：校验文件 → 创建批次（import_batch）→ 流式解析 → 暂存表 → 字段校验/去重 → 异常隔离 → "
  "按依赖顺序 COPY 入库 → 行数与孤儿校验 → 刷新派生层 → 记录耗时与状态；")
P("（2）**事务与续跑**：按文件或每 N 行提交；失败批次回滚并标记；支持续跑；导入期间延迟非必要触发器，导入后统一刷新；")
P("（3）**运行观测**：记录吞吐（行/秒）、内存峰值与各表耗时；在大站点上做一次压力估计，外推全量耗时；")
P("（4）**容量**：行数与文本字段长度来自剖析；长文本用 text 存储；预估表与索引大小；"
  "磁盘预留原始解压体积的 2–3 倍（含临时空间与索引），以实测为准；")
P("（5）**可复现**：dump 版本与 SHA256 写入 README；提供备份与重建脚本；T-1 周在全新环境从零复跑一次。")

# ==========================================================================
# 8 工作分解与人员分工
# ==========================================================================
H1("8  工作分解与人员分工")
P("三人组采用“领域竖切 + 横切职责认领”：每人负责一块领域表组（含 DDL、约束、视图与报告章节），"
  "同时各自认领一件跨领域任务；不按“设计 / 代码 / 文档”切割，避免文档在最后一周集中到一人身上。")

H2("8.1  角色、领域与横切职责")
TBL("表 8-1  三人分工",
    ["成员", "领域（表组）", "横切职责", "亮点 / 答辩重点"],
    [
        ["A（建模与需求）", "内容域 10 张表",
         "需求分析、逆向映射、全库 ER 与规范化论证、数据字典",
         "多值拆分与规范化论证"],
        ["B（物理实现与性能）", "用户互动域 5 张表（审核/公告 5 张为可选扩展）",
         "导入程序与 ETL、物理约束、索引与性能（B5）、性能与 EXPLAIN 实验、从零重建（B7）、报告 5/7/8 章与 PPT 5/7 页（B8）",
         "实测性能对比与优化"],
        ["C（数据治理与交付）", "派生分析与治理域 7 张表 + B6 视图/过程/触发器（接管）",
         "B6 的 050/060/070 与测试、安全与隐私、前端、真实数据复跑、报告 6 章与 9–11 章、PPT 8–11 页、统稿与 AI 贡献台账",
         "安全隐私、B6 闭环与可复现交付"],
    ],
    [2.6, 3.4, 6.2, 3.8], font_size=8.8, center_cols=())

H2("8.2  交付物责任矩阵")
P("每个交付物有且只有一个第一责任人，另设复核人；主责人暂离时由复核人接替。")
TBL("表 8-2  交付物责任矩阵",
    ["交付物", "主责", "复核", "参与"],
    [
        ["需求分析（用例、规则、研究问题）", "A", "B、C", "全员讨论"],
        ["逆向映射与数据字典", "A", "B", "C"],
        ["ER 图与规范化论证", "A", "B", "C"],
        ["内容域 DDL", "A", "B", "—"],
        ["用户互动域 DDL（基线 5 张；审核/公告 5 张可选）", "B", "A", "C"],
        ["派生/治理域 DDL", "C", "A", "B"],
        ["导入程序与校验", "B", "C", "A（提供映射规则）"],
        ["索引与性能（B5）", "B", "A", "C"],
        ["视图/触发器/存储过程（B6，C 接管）", "C", "A、B", "—"],
        ["性能测试与优化", "B", "A", "C"],
        ["安全与隐私", "C", "A", "B"],
        ["前端", "C", "B", "A"],
        ["报告", "各写负责章节", "C 统稿", "全员审阅"],
        ["PPT 与答辩", "C 统稿", "全员", "全员"],
        ["AI 贡献台账", "每人记录自己的", "C 汇总", "—"],
    ],
    [6.2, 1.8, 1.8, 6.2], font_size=8.8, center_cols=(1, 2))

H2("8.3  协作与答辩规范")
P("（1）**一个真相源**：统一 Git 仓库与目录（sql/、etl/、web/、analysis/、tests/、docs/、ai-log/）；"
  "DDL 只通过编号迁移脚本修改，禁止直接在库中改结构；连接串与原始数据不入库；")
P("（2）**阶段冻结**：ER 冻结（G1）前不写最终 DDL；DDL 冻结（G3）后只修错不改架构；"
  "任何变更记入 docs/decisions.md（问题—选项—决定—理由）；")
P("（3）**站会与阻塞**：每周一次 15 分钟站会（上周产出、阻塞、本周承诺）；同一阻塞持续两次站会即升级全员处理；")
P("（4）**AI 台账**：每次使用 AI 记录日期、工具、提示、输出去向、采纳与修改（模板见附录 B）；C 汇总为报告附录与 AI 贡献声明；")
P("（5）**答辩准备**：两轮模拟答辩；每人至少被问一次非主责领域问题；每人准备 3 个跨领域问答；"
  "PPT 每人有高光页（A：规范化与多值拆分；B：索引与性能实验；C：B6 视图/过程/触发器闭环、安全隐私与 AI 迭代）。")
P("（6）**报告随做随写**：各章在 G2 前完成初稿；C 只统稿不改内容；T-1 周完成全稿与 PPT。")

# ==========================================================================
# 9 进度安排与检查点
# ==========================================================================
H1("9  进度安排与检查点")
P("以答辩周为 T 倒排，按实际周数压缩或拉伸。当前若已晚于 T-6，优先保“ER → DDL → 小站导入 → 报告”主线，"
  "性能与前端采用最低可接受版本，再迭代。")
TBL("表 9-1  里程碑计划",
    ["时间", "阶段目标", "主要任务", "产出物", "主责"],
    [
        ["T-6", "开题与范围", "确认数据范围、DBMS、研究问题；材料就绪；分工确认", "决策清单闭合、数据清单", "A 牵头（全员）"],
        ["T-5", "数据剖析", "各自 profiling；映射表初稿；需求分析初稿", "profiling 报告、数据字典 v1、需求文档", "A（内容）、B（互动）、C（查找/派生+隐私约束）"],
        ["T-4", "ER 冻结（G1）", "实体、联系、基数定稿；规范化说明；表清单冻结", "ER 图、模式说明", "A 主，B/C 复核"],
        ["T-3", "DDL 与小站导入（G2）", "DDL v1；导入脚本；小站点跑通；报告各章动笔", "sql/、etl/、导入记录", "B 主（A/C 复核）"],
        ["T-2", "优化与安全（G3）", "索引/视图/触发器/存储过程；性能实验；安全方案与前端；DDL 冻结", "性能对比、安全脚本、前端", "B、C 并行"],
        ["T-1", "集成与交付", "从零复跑；全面测试；报告统稿；PPT；两轮模拟答辩", "报告定稿、PPT、源代码包", "C 统稿，全员"],
        ["T（答辩周）", "提交与答辩", "提交；答辩；记录反馈", "最终版本", "全员"],
    ],
    [1.5, 2.6, 5.5, 4.6, 1.8], font_size=8.4, center_cols=(0, 4))
P("**检查点（Gates）**：G1（T-4）ER 冻结，表清单、主键、核心外键与基数确定；G2（T-3 末）小站点全流程导入跑通并核对行数；"
  "G3（T-2）DDL 冻结，表、约束、索引、视图、触发器、存储过程定稿；G4（T-1 中）全新环境复跑通过；"
  "G5（T-1 末）报告与 PPT 定稿。")

# ==========================================================================
# 10 风险与应对
# ==========================================================================
H1("10  风险与应对")
TBL("表 10-1  风险与应对",
    ["风险", "表现", "影响", "应对", "负责人"],
    [
        ["数据量过大/下载慢", "全量 dump 数十 GB；磁盘不足", "无法全量导入，进度拖延", "小站点先行；决定是否全量；预留磁盘；数据不入库；必要时抽样验证性能", "B"],
        ["版本/文件差异", "审核类文件缺失；字段与文档不一致", "表数、映射返工", "锁定版本；以实际 XML 为准；先剖析；设计留 22 张底线", "A/B"],
        ["引用完整性问题", "owner_user_id 等存在孤儿", "外键无法建立或导入失败", "剖析孤儿率；隔离表；决策删约束/置 NULL/弱引用并记录理由", "B/A"],
        ["XML 解析与编码问题", "实体转义、大文件内存溢出", "导入中断", "iterparse 流式；lxml 禁用外部实体；样例回归；分批提交续跑", "B"],
        ["导入性能差", "行级触发器/索引拖慢", "性能数据难产", "COPY 后建索引；延迟触发器；导入后统一刷新；记录吞吐", "B"],
        ["范围膨胀", "想做的分析太多", "设计不聚焦、时间不够", "只保 3 个研究问题；派生表以验收查询为限", "A"],
        ["文档与答辩滞后", "最后一周赶报告", "质量下降、分工失衡", "随做随写；G4 前完成报告初稿；两轮模拟答辩", "C"],
        ["成员投入不均/缺席", "进度阻塞", "交付风险", "备份责任人；站会暴露阻塞；关键产物提前入库", "全员"],
        ["AI 贡献合规", "无法说明哪些由 AI 生成", "扣分", "台账逐条记录；AI 方案须人工评审与实测验证", "C"],
        ["隐私/安全风险", "个人信息暴露、注入、XXE", "合规与评分风险", "最小权限、脱敏视图、审计、参数化、禁用 DTD；测试", "C"],
    ],
    [2.6, 2.8, 2.4, 6.4, 1.8], font_size=8.2, center_cols=(4,))

# ==========================================================================
# 11 交付物清单与文档结构
# ==========================================================================
H1("11  交付物清单与文档结构")
H2("11.1  最终交付物")
TBL("表 11-1  最终交付物",
    ["交付物", "内容", "格式", "负责人 / 时间"],
    [
        ["设计文档", "需求、逆向、ER、逻辑/物理、导入与性能、安全、前端、总结", "Word / PDF", "各章作者，C 统稿（T-1）"],
        ["汇报 PPT", "12 页以内，见 11.4", "PPTX", "C 统稿，全员（T-1）"],
        ["源代码包", "sql/、etl/、web/、analysis/、tests/、docs/、README", "ZIP / Git 仓库", "B 维护集成，全员（T-1）"],
        ["数据说明与许可", "数据来源、版本、SHA256、许可归属说明", "README / DATA_LICENSE", "C（T-2）"],
        ["AI 贡献声明", "台账汇总、采纳与修改说明、交互记录", "报告章节 / 附录", "C 汇总（T-1）"],
    ],
    [2.8, 6.2, 2.6, 4.4], font_size=8.7, center_cols=())

H2("11.2  源代码包目录结构")
CODE("""stackexchange-db/
├─ README.md               # 数据版本、许可、重建步骤、环境要求
├─ docs/                   # 需求、ER、数据字典、性能、安全、AI 贡献声明、报告 01–11
├─ sql/
│  ├─ 005_staging.sql                  # 暂存层
│  ├─ 010_content_schema.sql           # A 内容域 10 表 + 种子
│  ├─ 015_content_user_fks.sql         # A 内容→users 的 4 个外键（D-022）
│  ├─ 020_users_review_schema.sql      # B 用户互动域（+可选审核表）
│  ├─ 025_votes_post_fk_not_valid.sql  # 导入后建 NOT VALID FK（保留 242 孤儿）
│  ├─ 030_derived_governance_schema.sql# C 派生/治理 7 表
│  ├─ 040_indexes.sql                  # B5 索引
│  ├─ 050_views_query.sql              # C 接管 B6：4 查询视图
│  ├─ 060_procedures.sql               # C 接管 B6：4 过程 + fn_orphan_report
│  ├─ 070_triggers.sql                 # C 接管 B6：2 业务触发器
│  ├─ 080_security.sql                 # C 角色/脱敏视图/审计触发器
│  └─ run_all.sql                      # 005→010→020→015→030→040→050→060→070→080
├─ etl/import_dump.py                  # XML 流式解析与装载（禁用 DTD/XXE）
├─ web/                                # Flask 只读列表页（动态对象发现）
├─ analysis/                           # RQ1–RQ3 查询
├─ tests/                              # verify_*、security_tests、b6_objects_tests、smoke_web
└─ ai-log/                             # AI 贡献台账（A/B/C + summary）""")
N("注：README 已写明“从零重建”顺序：建库 → `run_all.sql`（005→010→020→015→030→040→050→060→070→080）→ 导入真实数据（ETL 末尾刷新派生层并按 025 等价逻辑建 `fk_votes_post` NOT VALID）→ 校验；"
  "并注明 dump 版本与 SHA256。`025` 不在 `run_all` 中，必须等真实数据导入后再建立 NOT VALID FK。")

H2("11.3  设计文档建议目录")
P("1  需求分析（背景、使用者、功能/非功能需求、研究问题、业务规则）；")
P("2  数据源与逆向分析（文件构成、字段映射、数据质量报告）；")
P("3  概念结构设计（ER 图、联系与基数、关键取舍）；")
P("4  逻辑结构设计（关系模式、规范化论证）；")
P("5  物理结构设计（数据类型、约束、索引）；")
P("6  视图、触发器与存储过程（含对性能与安全的影响分析）；")
P("7  数据导入与校验（ETL、批次、可复现）；")
P("8  性能测试与优化（EXPLAIN 前后对比、导入吞吐）；")
P("9  安全与隐私设计（角色、脱敏、审计、合规）；")
P("10  前端展示；")
P("11  分工、总结与 AI 贡献声明。")
P("附录：数据字典、校验报告、AI 交互记录。")

H2("11.4  PPT 结构（12 页，定稿）")
P("1 封面与题目；2 数据源与逆向思路（A）；3 需求分析与 3 个研究问题（A）；4 ER 图与核心联系（A）；"
  "5 表清单（22 张基线 + 5 张可选）、派生层与真实规模（B）；6 规范化与关键约束（A）；7 索引与查询优化（B，EXPLAIN 对比）；"
  "8 视图/过程/触发器与对象总账 6+4+3+1（C，B6）；9 安全与隐私（C，角色/脱敏/审计）；10 前端展示（C，只读列表）；"
  "11 AI 贡献与迭代（C，采纳/否决/人工修改）；12 分工、验证与总结（C）。")
P("答辩分工：A 讲 2–4、6；B 讲 5、7；C 讲 8–11 与总结；全员参与问答。")

# ==========================================================================
# 附录
# ==========================================================================
H1("附录 A  待确认决策清单")
P("以下事项需在 T-6 前由小组拍板；未确认时按“建议默认”先行推进。")
TBL("表 A-1  待确认决策清单",
    ["序号", "决策项", "选项 / 说明", "建议默认", "负责人", "截止", "状态"],
    [
        ["1", "DBMS", "PostgreSQL / MySQL / openGauss", "PostgreSQL 16（或按课程信创要求 openGauss）", "B", "T-6", "待定"],
        ["2", "站点与 dump 版本", "站点名称、发布日期、下载 URL、SHA256", "先用中小站点，锁定发布日期", "B", "T-5", "待定"],
        ["3", "全量还是抽样", "Stack Overflow 全量 / 分层抽样", "先小站点跑通，全量取决于磁盘与时间", "B", "T-5", "待定"],
        ["4", "审核/公告文件是否存在", "实际解压清单", "实测缺失 → 22 张基线，不建空表；有文件时扩展为 27 张", "B", "T-5", "已定"],
        ["5", "前端技术", "Flask / Streamlit", "Flask + Bootstrap 只读列表", "C", "T-3", "待定"],
        ["6", "报告模板与答辩安排", "学校模板、时长、是否每人答辩", "按通用模板，按课程通知", "C", "T-6", "待确认"],
        ["7", "研究问题最终版", "表 4-2 的三个候选", "采纳 RQ1–RQ3", "全员", "T-5", "待定"],
        ["8", "AI 台账与披露形式", "附录 + 报告声明 + 交互记录", "按附录 B 逐条记录", "C", "T-6", "待确认"],
        ["9", "数据存放与备份", "本地盘 / 移动盘 / 实验室机器", "本地且容量足够，原始数据不入库", "B", "T-5", "待定"],
    ],
    [0.9, 2.8, 3.8, 3.6, 1.3, 1.6, 2.0], font_size=7.9, header_size=8.3, center_cols=(0, 4, 5, 6))

H1("附录 B  AI 贡献记录模板")
P("每次使用 AI 后当日填写；不得把 AI 输出直接作为定稿。对 AI 生成的字段、约束、SQL 与结论，必须回到源数据或官方文档核实，"
  "并记录人工修改。原始提示与关键回复保存在 ai-log/ 下，作为设计文档附录的交互记录。")
TBL("表 B-1  AI 贡献记录模板",
    ["日期", "成员", "工具/模型", "任务/问题", "提示摘要", "输出去向", "采纳情况", "人工修改/验证"],
    [
        ["（示例）", "A", "—", "生成 posts 表 DDL 初稿", "列出字段与约束", "sql/010_content_schema.sql", "部分采纳",
         "逐字段核对 XML，删除臆造列，补充可空性"],
        ["", "", "", "", "", "", "", ""],
        ["", "", "", "", "", "", "", ""],
        ["", "", "", "", "", "", "", ""],
    ],
    [1.4, 0.9, 1.5, 2.4, 2.8, 2.8, 1.7, 2.5], font_size=7.8, header_size=8.0, center_cols=(0, 1, 6))
N("注：示例行提交前可删除；正式记录应覆盖需求、映射、DDL、索引、触发器、存储过程、报告与 PPT 等所有 AI 参与环节。")

H1("附录 C  术语表")
TBL("表 C-1  术语与缩写",
    ["术语", "含义"],
    [
        ["Stack Exchange / SE", "Stack Overflow 等问答站点所属的问答社区平台"],
        ["Data Dump", "Stack Exchange 官方发布的站点数据转储（XML 文件集合，通常打包为 7z）"],
        ["SEDE", "Stack Exchange Data Explorer，官方在线查询工具；其 schema 文档与 dump 结构基本一致"],
        ["暂存表（stg_*）", "导入中间表：先落原样数据，再校验、去重、转换后加载核心库；不计入 22 张基线表"],
        ["ETL", "抽取—转换—装载（Extract-Transform-Load）"],
        ["PK / FK / UK / CHECK", "主键 / 外键 / 唯一约束 / 检查约束"],
        ["3NF / BCNF", "第三范式 / BCNF 范式"],
        ["自引用外键", "外键指向同一张表的主键，如 posts.parent_id → posts.id"],
        ["可延迟约束", "可在事务提交时才检查的约束（PostgreSQL DEFERRABLE），便于自引用批量导入"],
        ["EXPLAIN", "查询执行计划；配合 ANALYZE、BUFFERS 评估索引与查询性能"],
        ["RLS", "行级安全（Row-Level Security）"],
        ["XXE", "XML 外部实体注入；解析外部 XML 时必须禁用 DTD 与外部实体"],
        ["AI 贡献声明", "说明哪些内容由 AI 生成、如何人工验证与修改的合规记录"],
    ],
    [3.4, 12.6], font_size=8.7)

H1("参考依据")
P("（1）《数据库实践 课程设计任务书》及题目列表，附件 1。", indent=False, size=10)
P("（2）《各位同学》课程反馈，附件 2。", indent=False, size=10)
P("（3）Stack Exchange Data Dump，Internet Archive：https://archive.org/details/stackexchange", indent=False, size=10)
P("（4）Database schema documentation for the public data dump and SEDE，Meta Stack Exchange："
  "https://meta.stackexchange.com/questions/2677", indent=False, size=10)
P("（5）PostgreSQL 16 Documentation：https://www.postgresql.org/docs/16/", indent=False, size=10)

p = doc.add_paragraph(); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(18)
r = p.add_run("（方案稿完 · 待小组讨论确认后进入正式设计文档）")
set_run_font(r, size=9, color="7F7F7F")

doc.save(OUT)
print("saved:", OUT)
