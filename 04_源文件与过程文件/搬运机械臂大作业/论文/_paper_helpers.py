# -*- coding: utf-8 -*-
"""按《机械工程学报》模板生成论文 docx (公式先放占位符, 由 fix_equations.py 用 Word 转为公式对象)"""
import copy
import os
import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "图片")
TEMPLATE = os.path.join(HERE, "template.docx")
OUT = os.path.join(HERE, "_draft.docx")

d = docx.Document(TEMPLATE)
body = d.element.body
sect1 = None
for p in body.iter(qn("w:sectPr")):
    if p.getparent().tag == qn("w:pPr"):
        sect1 = copy.deepcopy(p)
        break
final_sect = body.find(qn("w:sectPr"))
for child in list(body):
    if child is not final_sect:
        body.remove(child)

# ---- 页眉: 中性课程论文页眉 ----
for s in d.sections:
    for hdr in (s.header,):
        for p in hdr.paragraphs:
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            for el in list(p._element):
                if el.tag in (qn("w:fldSimple"), qn("w:hyperlink")):
                    p._element.remove(el)
        if hdr.paragraphs:
            hp = hdr.paragraphs[0]
            hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = hp.add_run("无锡太湖学院《机器人技术B》课程论文")
            r.font.size = Pt(9)
            r.font.name = "Times New Roman"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

SONG, HEI, FANG = "宋体", "黑体", "仿宋"
EXACT = Pt(15.75)


def set_font(run, cn=SONG, en="Times New Roman", size=10.5, bold=None, italic=None):
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    rf.set(qn("w:ascii"), en); rf.set(qn("w:hAnsi"), en); rf.set(qn("w:eastAsia"), cn)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def P(text="", cn=SONG, size=10.5, bold=None, align=None, indent=True, ls=EXACT,
      sb=0, sa=0, style=None, keep=False):
    p = d.add_paragraph(style=style) if style else d.add_paragraph()
    pf = p.paragraph_format
    if ls is not None:
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = ls
    pf.space_before = Pt(sb); pf.space_after = Pt(sa)
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    if align is not None:
        p.alignment = align
    if keep:
        pf.keep_with_next = True
    if text:
        add_rich(p, text, cn=cn, size=size, bold=bold)
    return p


def add_rich(p, text, cn=SONG, size=10.5, bold=None):
    """支持 *斜体* 片段 和 ^上标^ _{下标} 的简易标记"""
    import re
    tokens = re.split(r"(\*[^*]+\*|\^\{[^}]+\}|_\{[^}]+\})", text)
    for t in tokens:
        if not t:
            continue
        if t.startswith("*") and t.endswith("*"):
            r = p.add_run(t[1:-1]); set_font(r, cn, size=size, bold=bold, italic=True)
        elif t.startswith("^{"):
            r = p.add_run(t[2:-1]); set_font(r, cn, size=size, bold=bold); r.font.superscript = True
        elif t.startswith("_{"):
            r = p.add_run(t[2:-1]); set_font(r, cn, size=size, bold=bold); r.font.subscript = True
        else:
            r = p.add_run(t); set_font(r, cn, size=size, bold=bold)
    return p


def label_para(label, text, label_cn=HEI, size=9, en=False, ls=Pt(14.5)):
    p = P(indent=False, ls=ls)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(label)
    set_font(r, label_cn, size=size, bold=True if en else None)
    add_rich(p, text, cn=SONG, size=size)
    return p


def H1(text):
    p = P(text, cn=HEI, size=14, indent=False, ls=None, sb=6, sa=3, keep=True)
    return p


def H2(text):
    p = P(text, cn=HEI, size=10.5, indent=False, keep=True)
    return p


EQN = [0]


def EQ(unicodemath):
    """公式占位符: 后续由 Word 构建为公式 (UnicodeMath, 末尾 #(n) 自动编号)"""
    EQN[0] += 1
    p = P(indent=False, ls=None, sb=2, sa=2, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("[[EQ]]" + unicodemath + "#(" + str(EQN[0]) + ")[[/EQ]]")
    set_font(r, size=10.5)
    return EQN[0]


FIGN = [0]


def FIGURE(fname, caption, width_cm=7.6):
    FIGN[0] += 1
    p = P(indent=False, ls=None, sb=4, align=WD_ALIGN_PARAGRAPH.CENTER, keep=True)
    p.add_run().add_picture(os.path.join(FIG, fname), width=Cm(width_cm))
    c = P(f"图{FIGN[0]}  {caption}", size=9, indent=False, ls=None, sa=4,
          align=WD_ALIGN_PARAGRAPH.CENTER)
    return FIGN[0]


TABN = [0]


def set_cell_border(cell, **kw):
    tcPr = cell._element.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for edge, val in kw.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single" if val else "nil")
        if val:
            el.set(qn("w:sz"), str(val)); el.set(qn("w:color"), "000000")
        b.append(el)


def TABLE(caption, rows, widths_cm, unit=""):
    TABN[0] += 1
    cap = P("", indent=False, ls=None, sb=4, sa=2, align=WD_ALIGN_PARAGRAPH.CENTER, keep=True)
    r = cap.add_run(f"表{TABN[0]}  {caption}"); set_font(r, HEI, size=9)
    if unit:
        r = cap.add_run("    " + unit); set_font(r, SONG, size=9)
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._element.tblPr
    borders = OxmlElement("w:tblBorders")
    for e in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{e}"); el.set(qn("w:val"), "nil"); borders.append(el)
    tblPr.append(borders)
    mar = OxmlElement("w:tblCellMar")
    for e in ("left", "right"):
        el = OxmlElement(f"w:{e}"); el.set(qn("w:w"), "40"); el.set(qn("w:type"), "dxa"); mar.append(el)
    tblPr.append(mar)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths_cm[j])
            para = c.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_before = Pt(1); para.paragraph_format.space_after = Pt(1)
            if i < len(rows) - 1:
                para.paragraph_format.keep_with_next = True
            add_rich(para, str(val), size=7.5)
            kw = {}
            if i == 0:
                kw["top"] = 12; kw["bottom"] = 6
            if i == len(rows) - 1:
                kw["bottom"] = 12
            if kw:
                set_cell_border(c, **kw)
    for j, wcm in enumerate(widths_cm):
        t.columns[j].width = Cm(wcm)
    grid = t._element.find(qn("w:tblGrid"))
    for j, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths_cm[j] * 567)))
    P("", indent=False, ls=Pt(6))
    return TABN[0]


