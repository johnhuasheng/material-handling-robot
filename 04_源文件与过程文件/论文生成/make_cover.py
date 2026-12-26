# -*- coding: utf-8 -*-
"""由老师发的封面模板 (02_作业要求与模板/机器人技术B论文封面.doc, 不修改原文件) 生成封面:
填入论文题目, 个人信息一律用【】占位符; 另存为 01_提交文件/机器人技术B论文封面.docx/.pdf,
并合并生成 预览_封面+论文.pdf"""
import os
import shutil

import pymupdf
import win32com.client

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", "..", "02_作业要求与模板", "机器人技术B论文封面.doc"))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "01_提交文件"))
TITLE = "基于STM32的五轴搬运机械臂设计与仿真"
FILL = {3: "题目：" + TITLE, 5: "【学院】  【专业】专业", 7: "学    号：【学号】", 8: "学生姓名：【姓名】", 13: "【日期】"}

tmp = os.path.join(HERE, "_cover_tmp.doc")
shutil.copyfile(SRC, tmp)
w = win32com.client.DispatchEx("Word.Application")
w.Visible = False
w.DisplayAlerts = 0
try:
    d = w.Documents.Open(tmp)
    for i, text in FILL.items():
        r = d.Paragraphs(i).Range
        r = d.Range(r.Start, r.End - 1)          # 不含段落标记
        size = r.Font.Size
        r.Text = text
        r.Font.Name = "Times New Roman"
        r.Font.NameAscii = "Times New Roman"
        r.Font.NameOther = "Times New Roman"
        r.Font.NameFarEast = "宋体"
        r.Font.Size = 18 if i == 3 else size
    docx = os.path.join(OUT, "机器人技术B论文封面.docx")
    pdf = os.path.join(OUT, "机器人技术B论文封面.pdf")
    d.SaveAs2(docx, FileFormat=16)
    d.ExportAsFixedFormat(pdf, 17)
    print("cover pages:", d.ComputeStatistics(2))
    d.Close(False)
finally:
    w.Quit(0)
os.remove(tmp)
merged = pymupdf.open()
for f in (pdf, os.path.join(OUT, TITLE + ".pdf")):
    merged.insert_pdf(pymupdf.open(f))
merged.save(os.path.join(OUT, "预览_封面+论文.pdf"))
print("preview pages:", merged.page_count)
