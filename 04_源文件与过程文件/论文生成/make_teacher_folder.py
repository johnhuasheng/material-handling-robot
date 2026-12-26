# -*- coding: utf-8 -*-
"""生成只含交给老师文件的文件夹:
    交给老师_机器人技术B大作业/
        论文 docx、pdf, 封面 docx、pdf
        证明材料/   (= 03_支撑材料: 三维模型、仿真、程序、计算表、图表、文献核实与原文、证据对照、说明)
并清除复制件中 Word/PDF 文件属性里的作者、最后修改者、公司等隐藏信息 (不改动 01_提交文件 中的原件)。
已存在的目标文件夹默认不覆盖 (防止覆盖已填写个人信息的文件), 需覆盖时加 --force。"""
import glob
import os
import re
import shutil
import sys
import zipfile

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "01_提交文件")
DST = os.path.join(ROOT, "交给老师_机器人技术B大作业")
TITLE = "基于STM32的五轴搬运机械臂设计与仿真"
FILES = [TITLE + ".docx", TITLE + ".pdf", "机器人技术B论文封面.docx", "机器人技术B论文封面.pdf"]


def scrub_docx(path):
    zin = zipfile.ZipFile(path)
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            data = zin.read(it.filename)
            if it.filename == "docProps/core.xml":
                x = data.decode("utf-8")
                for tag in ("dc:creator", "cp:lastModifiedBy", "cp:keywords", "dc:description", "cp:category"):
                    x = re.sub(rf"<{tag}>.*?</{tag}>", f"<{tag}></{tag}>", x, flags=re.S)
                data = x.encode("utf-8")
            elif it.filename == "docProps/app.xml":
                x = data.decode("utf-8")
                for tag in ("Company", "Manager"):
                    x = re.sub(rf"<{tag}>.*?</{tag}>", f"<{tag}></{tag}>", x, flags=re.S)
                data = x.encode("utf-8")
            zout.writestr(it, data)
    zin.close()
    shutil.move(tmp, path)


def scrub_pdf(path):
    d = pymupdf.open(path)
    m = d.metadata
    m.update(author="", creator="", producer="", subject="", keywords="")
    d.set_metadata(m)
    d.del_xml_metadata()
    tmp = path + ".tmp"
    d.save(tmp, garbage=3, deflate=True)
    d.close()
    shutil.move(tmp, path)


def scrub_tree(folder):
    for f in glob.glob(os.path.join(folder, "**", "*.docx"), recursive=True) + \
             glob.glob(os.path.join(folder, "**", "*.xlsx"), recursive=True):
        if not os.path.basename(f).startswith("~$"):
            scrub_docx(f)
    for f in glob.glob(os.path.join(folder, "*.pdf")):          # 只处理自己生成的 PDF, 不动文献原文
        scrub_pdf(f)


if os.path.isdir(DST):
    if "--force" not in sys.argv:
        sys.exit(f"{DST} 已存在, 为防止覆盖已填写的文件未做任何改动; 确认要重建请加 --force")
    shutil.rmtree(DST)
os.makedirs(DST)
for f in FILES:
    shutil.copy2(os.path.join(SRC, f), DST)
shutil.copytree(os.path.join(ROOT, "03_支撑材料"), os.path.join(DST, "证明材料"),
                ignore=shutil.ignore_patterns("~$*"))
scrub_tree(DST)
scrub_tree(os.path.join(DST, "证明材料"))
n = sum(len(fs) for _, _, fs in os.walk(DST))
print("done:", DST, n, "files")
