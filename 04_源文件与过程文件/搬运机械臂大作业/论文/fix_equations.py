# -*- coding: utf-8 -*-
"""用 Word 把 [[EQ]]...[[/EQ]] 占位符构建为公式对象, 另存为最终 docx 并导出 PDF"""
import os
import sys
import win32com.client

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "_draft.docx")
NAME = sys.argv[1] if len(sys.argv) > 1 else "四自由度桌面搬运机械臂设计与运动控制仿真"
DOCX = os.path.join(HERE, NAME + ".docx")
PDF = os.path.join(HERE, NAME + ".pdf")

w = win32com.client.DispatchEx("Word.Application")
w.Visible = False
w.DisplayAlerts = 0
try:
    doc = w.Documents.Open(SRC)
    n = 0
    while True:
        rng = doc.Content
        f = rng.Find
        f.ClearFormatting()
        if not f.Execute(FindText="[[EQ]]", MatchWildcards=False):
            break
        start = rng.Start
        rng2 = doc.Range(start, doc.Content.End)
        f2 = rng2.Find
        f2.Execute(FindText="[[/EQ]]")
        end = rng2.End
        whole = doc.Range(start, end)
        txt = whole.Text[len("[[EQ]]"):-len("[[/EQ]]")]
        whole.Text = txt
        eq_rng = doc.Range(start, start + len(txt))
        om = doc.OMaths.Add(eq_rng)
        om.OMaths(1).BuildUp()
        n += 1
    print("equations built:", n)
    # 文末插入连续分节符, 使最后一页两栏齐平
    end = doc.Content
    end.Collapse(0)
    end.InsertBreak(3)
    doc.SaveAs2(DOCX, FileFormat=16)
    doc.ExportAsFixedFormat(PDF, 17)
    print("pages:", doc.ComputeStatistics(2))
    doc.Close(False)
finally:
    w.Quit()
