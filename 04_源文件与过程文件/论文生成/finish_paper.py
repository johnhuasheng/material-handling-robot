# -*- coding: utf-8 -*-
"""
用 Word 完成论文: (1) 把 [[EQ]]..[[/EQ]] 占位符构建为 Word 公式 (Cambria Math, 右侧编号);
(2) 在 [[DIAG:key:h]] 处用绘图画布 + 文本框绘制硬件框图和程序流程图 (线条 0.5 磅, 燕尾形箭头, 六号宋体/Times New Roman);
(3) 文末加连续分节符使两栏齐平; (4) 另存为最终 docx 并导出 PDF。
用法: python finish_paper.py
"""
import os
import re
import subprocess
import sys

import win32com.client

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "_draft.docx")
OUTDIR = os.path.join(HERE, "..", "..", "01_提交文件")
NAME = "基于STM32的五轴搬运机械臂设计与仿真"
DOCX = os.path.abspath(os.path.join(OUTDIR, NAME + ".docx"))
PDF = os.path.abspath(os.path.join(OUTDIR, NAME + ".pdf"))

FS = 7.5            # 六号
LW = 0.5            # 线宽 0.5 磅
STEALTH = 4         # msoArrowheadStealth (燕尾形)
RECT, ROUND, DIAMOND = 1, 5, 4


def fmt_text(shp, text, align=1):
    tf = shp.TextFrame
    tf.MarginLeft = tf.MarginRight = 1.5
    tf.MarginTop = tf.MarginBottom = 0.5
    tf.WordWrap = True
    tf.VerticalAnchor = 3                     # 垂直居中
    try:
        shp.TextFrame2.VerticalAnchor = 3
    except Exception:
        pass
    r = tf.TextRange
    r.Text = text
    r.Font.Name = "Times New Roman"
    r.Font.NameAscii = "Times New Roman"
    r.Font.NameOther = "Times New Roman"
    r.Font.NameFarEast = "宋体"
    r.Font.Size = FS
    r.Font.Bold = False
    pf = r.ParagraphFormat
    pf.Alignment = align
    pf.CharacterUnitFirstLineIndent = 0
    pf.FirstLineIndent = 0
    pf.LeftIndent = 0
    pf.RightIndent = 0
    pf.SpaceBefore = 0
    pf.SpaceAfter = 0
    pf.LineSpacingRule = 4                    # 固定行距 9 磅, 不受文档网格影响
    pf.LineSpacing = 9
    pf.DisableLineHeightGrid = True


def box(cv, x, y, w, h, text, kind=RECT, dash=False):
    items = cv.CanvasItems
    shp = items.AddTextbox(1, x, y, w, h) if kind == RECT else items.AddShape(kind, x, y, w, h)
    shp.Fill.Visible = True
    shp.Fill.ForeColor.RGB = 0xFFFFFF
    shp.Line.Visible = True
    shp.Line.ForeColor.RGB = 0
    shp.Line.Weight = LW
    if dash:
        shp.Line.DashStyle = 4
    fmt_text(shp, text)
    if kind == RECT:                          # 文本框按行数计算上边距, 使文字垂直居中
        shp.TextFrame.MarginTop = max(0.5, (h - 9 * (text.count("\n") + 1)) / 2 - 1)
    return shp


def label(cv, x, y, text, w=14, h=11):
    shp = cv.CanvasItems.AddTextbox(1, x, y, w, h)
    shp.Fill.Visible = False
    shp.Line.Visible = False
    fmt_text(shp, text)
    shp.TextFrame.MarginLeft = shp.TextFrame.MarginRight = 0
    return shp


def path(cv, pts, arrow_end=True, arrow_start=False, dash=False):
    n = len(pts) - 1
    for k in range(n):
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        ln = cv.CanvasItems.AddLine(x0, y0, x1, y1)
        ln.Line.Visible = True
        ln.Line.DashStyle = 1                 # 实线
        ln.Line.ForeColor.RGB = 0
        ln.Line.Weight = LW
        if dash:
            ln.Line.DashStyle = 4             # 虚线
        if arrow_end and k == n - 1:
            ln.Line.EndArrowheadStyle = STEALTH
        if arrow_start and k == 0:
            ln.Line.BeginArrowheadStyle = STEALTH


def draw_hw(cv):
    box(cv, 0, 4, 64, 24, "限位开关×5\n(PC0～PC4)")
    box(cv, 0, 40, 64, 24, "来料光电传感器\n(PC5)")
    box(cv, 0, 76, 64, 24, "急停按钮\n(PB0，EXTI0)")
    box(cv, 0, 118, 64, 26, "24 V开关电源\nDC-DC 5 V/3.3 V")
    box(cv, 76, 4, 70, 106, "STM32F407VET6\n主控制器\nCortex-M4\n168 MHz")
    box(cv, 76, 120, 70, 24, "上位机\n(USART1)")
    box(cv, 158, 4, 70, 32, "闭环步进\n驱动器×5\n(STEP/DIR/EN)")
    box(cv, 158, 46, 70, 24, "步进电机+减速器\n(J1～J5)")
    box(cv, 158, 84, 70, 24, "夹爪舵机\n(PA6，TIM3)")
    path(cv, [(64, 16), (76, 16)])
    path(cv, [(64, 52), (76, 52)])
    path(cv, [(64, 88), (76, 88)])
    path(cv, [(64, 131), (70, 131), (70, 104), (76, 104)])
    path(cv, [(146, 20), (158, 20)])
    path(cv, [(193, 36), (193, 46)])
    path(cv, [(146, 96), (158, 96)])
    path(cv, [(111, 110), (111, 120)], arrow_start=True)
    path(cv, [(32, 144), (32, 150), (222, 150), (222, 36)], dash=True)
    label(cv, 196, 138, "24 V", w=22)


def draw_flow(cv):
    xl, wl, cl = 4, 100, 54
    xr, wr, cr = 122, 92, 168
    h, step = 18, 26
    box(cv, xl, 4, wl, h, "开始", kind=ROUND)
    box(cv, xl, 4 + step, wl, h, "系统初始化")
    box(cv, xl, 4 + 2 * step, wl, h, "各轴回零并移至Home")
    box(cv, xl, 4 + 3 * step, wl, h, "逆解求A′、B′关节角")
    box(cv, 14, 108, 80, 30, "目标可达？", kind=DIAMOND)
    box(cv, xl, 154, wl, h, "串口报警并停止", kind=ROUND)
    box(cv, xl, 182, wl, 24, "急停中断：停止全部\n脉冲并禁用驱动器", dash=True)
    for k in range(3):
        path(cv, [(cl, 4 + k * step + h), (cl, 4 + (k + 1) * step)])
    path(cv, [(cl, 4 + 3 * step + h), (cl, 108)])
    path(cv, [(cl, 138), (cl, 154)])
    label(cv, cl + 2, 139, "否")
    names = ["等待来料信号", "关节插补至A′", "直线下降，夹紧货箱", "直线提升至A′",
             "关节插补至B′并对正", "直线下降，松开货箱", "提升至B′，返回Home"]
    for k, t in enumerate(names):
        box(cv, xr, 4 + k * step, wr, h, t)
        if k:
            path(cv, [(cr, 4 + (k - 1) * step + h), (cr, 4 + k * step)])
    path(cv, [(94, 123), (113, 123), (113, 13), (xr, 13)])
    label(cv, 96, 111, "是")
    yb = 4 + 6 * step + h
    path(cv, [(cr, yb), (cr, yb + 8), (222, yb + 8), (222, 13), (xr + wr, 13)])


DRAW = {"hw": draw_hw, "flow": draw_flow}

w = win32com.client.DispatchEx("Word.Application")
w.Visible = False
w.DisplayAlerts = 0
def balance_last_page(doc):
    """末页两栏齐平: 不用连续分节符 (其后 Word 必须保留一个空段落), 而在末页左栏约一半高度处的段落前插入分栏符"""
    doc.Repaginate()
    n = doc.ComputeStatistics(2)
    ps = doc.Sections(doc.Sections.Count).PageSetup
    top, bottom, mid = ps.TopMargin, ps.PageHeight - ps.BottomMargin, ps.PageWidth / 2
    end = doc.Range(doc.Content.End - 1, doc.Content.End - 1)
    y_end = end.Information(6) + 11           # 末行底 (参考文献 9 磅字, 行高约 11 磅)
    in_right = end.Information(5) > mid
    total = (bottom - top) + (y_end - top) if in_right else (y_end - top)
    cands = []
    for k in range(doc.Paragraphs.Count, 0, -1):
        p = doc.Paragraphs(k)
        r = doc.Range(p.Range.Start, p.Range.Start)
        if r.Information(3) != n:
            break
        if r.Information(5) < mid and p.Range.Text.strip():
            cands.append((r.Information(6) - top, p))
    cands.sort(key=lambda c: c[0])
    pick = next((p for h, p in cands if h >= total / 2 - 6), None)
    if pick is None or total < 40:
        print("balance: skipped")
        return
    doc.Range(pick.Range.Start, pick.Range.Start).InsertBreak(8)      # wdColumnBreak
    doc.Repaginate()
    print("balance: column break before", repr(pick.Range.Text[:12]), "pages", doc.ComputeStatistics(2))


try:
    doc = w.Documents.Open(os.path.abspath(SRC))
    n = 0
    while True:
        rng = doc.Content
        f = rng.Find
        f.ClearFormatting()
        if not f.Execute(FindText="[[EQ]]", MatchWildcards=False):
            break
        start = rng.Start
        rng2 = doc.Range(start, doc.Content.End)
        rng2.Find.Execute(FindText="[[/EQ]]")
        end = rng2.End
        whole = doc.Range(start, end)
        txt = whole.Text[len("[[EQ]]"):-len("[[/EQ]]")]
        whole.Text = txt
        eq = doc.Range(start, start + len(txt.encode("utf-16-le")) // 2)    # Word 按 UTF-16 计位置 (粗斜体字母占 2 位)
        om = doc.OMaths.Add(eq)
        om.OMaths(1).BuildUp()
        n += 1
    for k in range(1, doc.OMaths.Count + 1):
        r = doc.OMaths(k).Range
        r.Font.Name = "Cambria Math"
        r.Font.Size = 10.5
    print("equations built:", n)

    nd = 0
    while True:
        rng = doc.Content
        f = rng.Find
        f.ClearFormatting()
        f.MatchWildcards = False
        if not f.Execute(FindText="[[DIAG:"):
            break
        para = rng.Paragraphs(1).Range
        m = re.search(r"\[\[DIAG:(\w+):(\d+)\]\]", para.Text)
        key, hgt = m.group(1), float(m.group(2))
        tr = doc.Range(para.Start, para.Start + len(m.group(0)))
        tr.Text = ""
        anchor = doc.Range(para.Start, para.Start)
        cv = doc.Shapes.AddCanvas(0, 0, 230, hgt, anchor)
        cv.Line.Visible = False
        cv.Fill.Visible = False
        DRAW[key](cv)
        cv.WrapFormat.Type = 7               # 嵌入型
        nd += 1
    print("diagrams drawn:", nd)

    os.makedirs(OUTDIR, exist_ok=True)
    doc.SaveAs2(DOCX, FileFormat=16)
    doc.Close(False)
    res = subprocess.run([sys.executable, "-I", os.path.join(HERE, "math_fonts.py"), DOCX],
                         capture_output=True, text=True)              # 公式改为 Times New Roman, 矩阵向量粗斜体
    print(res.stdout.strip(), res.stderr.strip())
    doc = w.Documents.Open(DOCX)
    balance_last_page(doc)                    # 末页两栏齐平 (分栏符, 不留空段落)
    doc.Save()
    doc.ExportAsFixedFormat(PDF, 17)
    print("pages:", doc.ComputeStatistics(2))
    doc.Close(False)
finally:
    w.Quit(0)                                 # 不保存直接退出, 出错时也不残留 Word 进程
print("saved", DOCX)
