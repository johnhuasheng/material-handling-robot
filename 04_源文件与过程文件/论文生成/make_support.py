# -*- coding: utf-8 -*-
"""
整理 03_支撑材料 并打包为 01_提交文件/支撑材料.zip
  01_三维模型      SOLIDWORKS 模型、渲染图、仿真用 STL 网格
  02_MATLAB仿真    仿真源程序、结果汇总、原始数据 CSV、动画
  03_STM32控制程序 控制程序源文件与软件在环测试 (含对比结果)
  04_计算表        驱动校核与脉冲频率计算表 (xlsx, 含公式)
  05_论文图表      论文中的全部图片 (框图与流程图由脚本在 Word 中用文本框绘制, 见说明)
  06_参考文献核实  核实表与 Crossref 原始返回
  论文结论—证据文件.docx, 00_支撑材料说明.docx
用法: python make_support.py
"""
import csv
import math
import os
import shutil
import zipfile

import docx
import openpyxl
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from openpyxl.styles import Alignment, Font

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PROJ = os.path.join(ROOT, "04_源文件与过程文件", "搬运机械臂大作业")
SUP = os.path.join(ROOT, "03_支撑材料")
SUB = ["01_三维模型", "02_MATLAB仿真", "03_STM32控制程序", "04_计算表", "05_论文图表"]


def fresh(path):
    if os.path.isdir(path):
        shutil.rmtree(path)
    os.makedirs(path)
    return path


def cp(src, dst_dir, name=None):
    shutil.copy2(src, os.path.join(dst_dir, name or os.path.basename(src)))


# ---------------------------------------------------------------- 复制文件 ----
d1 = fresh(os.path.join(SUP, SUB[0]))
for f in ("搬运机械臂5轴_装配.SLDPRT", "搬运机械臂5轴_爆炸.SLDPRT", "搬运机械臂5轴_装配_渲染.png",
          "搬运机械臂5轴_爆炸_渲染.png", "搬运机械臂5轴_装配_线图.png", "搬运机械臂5轴_爆炸_线图.png"):
    cp(os.path.join(PROJ, "三维模型", f), d1)
shutil.copytree(os.path.join(PROJ, "三维模型", "STL"), os.path.join(d1, "STL"))

d2 = fresh(os.path.join(SUP, SUB[1]))
for f in sorted(os.listdir(os.path.join(PROJ, "MATLAB仿真"))):
    if f.endswith(".m") or f in ("results_matlab.txt", "搬运仿真动画.mp4", "搬运仿真动画.gif"):
        cp(os.path.join(PROJ, "MATLAB仿真", f), d2)
cp(os.path.join(PROJ, "MATLAB仿真", "run_log.txt"), d2, "run_log_命令行输出.txt")
shutil.copytree(os.path.join(PROJ, "MATLAB仿真", "数据"), os.path.join(d2, "数据"))
cp(os.path.join(PROJ, "仿真代码", "tighten_keyframes.py"), d2)

d3 = fresh(os.path.join(SUP, SUB[2]))
cp(os.path.join(PROJ, "STM32程序", "arm5_control.c"), d3)
ht = os.path.join(d3, "软件在环测试")
os.makedirs(ht)
for f in ("main.h", "host_test.c", "compare_with_matlab.py", "stm32_host_log.csv", "stm32_uart_log.txt",
          "compare_result.csv", "compare_summary.txt"):
    cp(os.path.join(PROJ, "STM32程序", "host_test", f), ht)

d5 = fresh(os.path.join(SUP, SUB[4]))
for f in sorted(os.listdir(os.path.join(PROJ, "图片"))):
    if f.endswith(".png") and f not in ("fig_hardware.png", "fig_flowchart.png", "m_tcp_path.png"):
        cp(os.path.join(PROJ, "图片", f), d5)
with open(os.path.join(d5, "图11、图12说明.txt"), "w", encoding="utf-8") as fp:
    fp.write("图11 控制系统硬件框图和图12 控制程序流程图按老师要求用 Word 文本框绘制(线条0.5磅, 燕尾形箭头, 六号字),\n"
             "直接在论文 docx 中, 不是图片文件, 在 Word 中可直接查看和编辑。\n")

d6 = os.path.join(SUP, "06_参考文献核实")                      # 核实表由检索时手工整理, 不重建
if os.path.isdir(os.path.join(d6, "参考文献原文")):
    shutil.rmtree(os.path.join(d6, "参考文献原文"))
shutil.copytree(os.path.join(ROOT, "05_参考文献原文"), os.path.join(d6, "参考文献原文"))

# ---------------------------------------------------------------- 计算表 ----
d4 = fresh(os.path.join(SUP, SUB[3]))
drv = list(csv.DictReader(open(os.path.join(PROJ, "MATLAB仿真", "数据", "drive_check.csv"), encoding="utf-8-sig")))
trj = list(csv.DictReader(open(os.path.join(PROJ, "MATLAB仿真", "数据", "trajectory_100Hz.csv"), encoding="utf-8-sig")))
vmax = [max(abs(float(r[f"dq{i}_deg_s"])) for r in trj) for i in range(1, 6)]
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "驱动校核"
head = ["关节", "电机保持转矩Tm/(N·m)", "减速比i", "传动效率η", "可用输出转矩/(N·m)=0.6·Tm·i·η",
        "轨迹峰值转矩/(N·m)", "水平伸展静态转矩/(N·m)", "需求转矩/(N·m)", "安全系数"]
ws.append(head)
for k, r in enumerate(drv, start=2):
    ws.append([f"J{r['joint']}", float(r["Tm_Nm"]), float(r["ratio"]), float(r["eta"]), f"=0.6*B{k}*C{k}*D{k}",
               float(r["tau_traj_peak_Nm"]), float(r["tau_static_Nm"]), f"=MAX(F{k},G{k})", f"=E{k}/H{k}"])
ws.append([])
ws.append(["说明：转矩数据来自 02_MATLAB仿真/数据/drive_check.csv 与 trajectory_100Hz.csv (MATLAB inverseDynamics / gravityTorque 计算)。"])
ws2 = wb.create_sheet("脉冲频率")
ws2.append(["关节", "减速比i", "最大角速度/(°/s)", "步距角数/转", "细分", "最大脉冲频率/kHz=200·16·i/(2π)·|ω|", "单微步关节转角/(°)"])
for k, (r, v) in enumerate(zip(drv, vmax), start=2):
    ws2.append([f"J{r['joint']}", float(r["ratio"]), round(v, 3), 200, 16,
                f"=D{k}*E{k}*B{k}/(2*PI())*C{k}*PI()/180/1000", f"=360/(D{k}*E{k}*B{k})"])
ws2.append([])
ws2.append(["说明：最大角速度取自 trajectory_100Hz.csv；与 STM32 软件在环测试结果 (03_STM32控制程序/软件在环测试/compare_summary.txt) 对照。"])
ws3 = wb.create_sheet("任务关键点")
for row in csv.reader(open(os.path.join(PROJ, "MATLAB仿真", "数据", "keypoints.csv"), encoding="utf-8-sig")):
    ws3.append(row if row[0] == "point" else [row[0]] + [round(float(x), 3) for x in row[1:]])
for sh in (ws, ws2, ws3):
    for c in sh[1]:
        c.font = Font(name="宋体", bold=True)
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
    for col in "ABCDEFGHI":
        sh.column_dimensions[col].width = 16
wb.save(os.path.join(d4, "驱动校核与脉冲频率计算表.xlsx"))


# ---------------------------------------------------------------- docx 工具 ----
def new_doc():
    doc = docx.Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2)
    return doc


def para(doc, text, bold=False, size=10.5, center=False, sb=0, sa=3):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after = Pt(sa)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def table(doc, rows, widths):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths[j])
            c.paragraphs[0].text = ""
            r = c.paragraphs[0].add_run(str(val))
            r.font.size = Pt(9)
            r.bold = i == 0
            r.font.name = "Times New Roman"
            r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
    return t


# ------------------------------------------------------- 论文结论—证据文件 ----
RES = open(os.path.join(PROJ, "MATLAB仿真", "results_matlab.txt"), encoding="utf-8").read()
CMP = open(os.path.join(PROJ, "STM32程序", "host_test", "compare_summary.txt"), encoding="utf-8").read()
M = "02_MATLAB仿真/"
ev = new_doc()
para(ev, "论文结论—证据文件对照表", bold=True, size=14, center=True, sa=6)
para(ev, "论文：基于STM32的五轴搬运机械臂设计与仿真。下表列出论文中的主要结论和数据，以及支撑它们的文件和位置，路径均相对于“03_支撑材料”文件夹。"
         "表中数值由程序运行结果自动读取后写入论文，重新运行程序可复现。", sa=6)
rows = [["论文中的结论或数据", "论文位置", "证据文件", "文件中的位置/说明"],
        ["机械臂三维结构(五轴、模块化关节、底座控制腔)", "2.1节，图1、图2", "01_三维模型/*.SLDPRT，渲染图", "SOLIDWORKS 模型，可直接打开查看"],
        ["D-H参数与关节范围", "表3", M + "params5.m；results_matlab.txt", "results_matlab.txt 开头“D-H 参数”段"],
        ["自编正解与刚体树模型偏差", "4.3节", M + "results_matlab.txt", "“自编 D-H 正解与刚体树模型最大偏差”一行"],
        ["解析逆解误差、耗时及与数值解的对比", "摘要，3.2节，结论(2)", M + "ik5.m，sim_main.m 第2节，results_matlab.txt", "“解析逆解 2000 组”“数值逆解”两行"],
        ["最大水平工作半径与高度范围", "3.3节，图4，结论(1)", M + "sim_main.m 第3节；数据/workspace_samples.csv", "“工作空间”一行，CSV 为 30 000 个采样点"],
        ["三次与五次多项式对比数据", "4.1节，图5", M + "sim_main.m 第6b节；results_matlab.txt", "“转运段底座关节”一行"],
        ["任务关键点逆解(表4)", "4.2节，表4", M + "数据/keypoints.csv；results_matlab.txt", "A、A′、B、B′ 四行"],
        ["搬运周期、关节最大角速度与角加速度、直线度", "4.3节，图6～图8", M + "数据/trajectory_100Hz.csv；results_matlab.txt", "“搬运周期”“笛卡尔直线段最大偏离”两行"],
        ["仿真控制界面", "4.3节，图7", M + "arm_gui.m", "运行 arm_gui 打开界面，arm_gui(6.5) 生成截图"],
        ["关节驱动转矩、安全系数(表2)", "2.2节，4.4节，图9，摘要", M + "数据/drive_check.csv；04_计算表/驱动校核与脉冲频率计算表.xlsx", "“驱动校核”工作表含计算公式"],
        ["归一化可操作度最小值与任务段范围", "4.5节，图10，摘要", M + "数据/trajectory_100Hz.csv 的 manip_norm 列", "results_matlab.txt“可操作度”一行"],
        ["各轴最大步进脉冲频率、单微步转角", "5.1节，式(13)", M + "results_matlab.txt；04_计算表(“脉冲频率”工作表)", "“各轴最大步进脉冲频率”一行"],
        ["STM32程序软件在环测试：指令偏差、步数偏差、脉冲频率、周期", "5.2节，摘要，结论(4)", "03_STM32控制程序/软件在环测试/compare_summary.txt，compare_result.csv", "测试程序 host_test.c，对比程序 compare_with_matlab.py"],
        ["回差引起的末端定位误差分布", "6节，图13，摘要", M + "数据/backlash_error_samples.csv；results_matlab.txt", "“回差引起末端误差”一行"],
        ["参考文献真实性", "参考文献", "06_参考文献核实/参考文献核实表.md，crossref_raw.txt", "逐条列出核实来源与 DOI"]]
table(ev, rows, [5.0, 2.6, 5.2, 4.2])
para(ev, "关键数值摘录（自动从结果文件读取）", bold=True, sb=8)
for line in RES.splitlines():
    if any(k in line for k in ("解析逆解", "数值逆解", "工作空间", "搬运周期", "回差", "可操作度", "最大步进脉冲", "转运段")):
        para(ev, line, size=9, sa=1)
for line in CMP.splitlines():
    para(ev, line, size=9, sa=1)
ev.save(os.path.join(SUP, "论文结论—证据文件.docx"))

# ------------------------------------------------------------ 支撑材料说明 ----
sm = new_doc()
para(sm, "《机器人技术B》期末大作业支撑材料说明", bold=True, size=14, center=True, sa=6)
para(sm, "论文题目：基于STM32的五轴搬运机械臂设计与仿真")
para(sm, "学生姓名：【姓名】        学号：【学号】        专业：【专业】", sa=8)
para(sm, "一、文件夹内容", bold=True)
for t in ["01_三维模型：SOLIDWORKS 零件模型(装配状态与爆炸状态)、渲染图和线图，以及按材质分组导出、供 MATLAB 显示用的 STL 网格。",
          "02_MATLAB仿真：MATLAB R2024b 仿真程序。sim_main.m 为主程序(建模校验、逆解验证、工作空间、轨迹规划、逆动力学、可操作度、误差分析、动画和全部曲线图)，"
          "arm_gui.m 为带开始/暂停/停止/复位按钮的仿真控制界面，results_matlab.txt 为结果汇总，数据文件夹为原始数据 CSV，另有搬运仿真动画。",
          "03_STM32控制程序：arm5_control.c 为基于 STM32 HAL 库的控制程序。软件在环测试文件夹中，host_test.c 与 main.h 在计算机上模拟 HAL 函数和定时器，"
          "与未修改的 arm5_control.c 一起编译运行一个搬运周期，compare_with_matlab.py 将结果与 MATLAB 轨迹逐点对比。",
          "04_计算表：驱动校核与脉冲频率计算表(Excel，含公式)。",
          "05_论文图表：论文中使用的全部图片。图11、图12 按要求用 Word 文本框绘制，在论文文件中。",
          "06_参考文献核实：参考文献核实表、Crossref 查询原始返回，以及可公开下载的 3 篇参考文献原文和其余文献的获取清单(参考文献原文 文件夹)。",
          "论文结论—证据文件.docx：论文中每项结论和数据对应的证据文件与位置。"]:
    para(sm, t, sa=2)
para(sm, "二、复现方法", bold=True, sb=6)
for t in ["MATLAB：在 02_MATLAB仿真 文件夹中运行 sim_main(需要 Robotics System Toolbox)，约需数分钟，结果写入 results_matlab.txt 和 数据 文件夹，"
          "图片写入上一级 图片 文件夹，STL 网格需与 01_三维模型/STL 放在原工程的相对位置(见 sim_main.m 第 7 行)。",
          "STM32 软件在环测试：用 gcc 编译 host_test.c(gcc -std=c99 -O2 -I. host_test.c -o host_test.exe -lm)，运行后输出 stm32_host_log.csv，"
          "再运行 python compare_with_matlab.py 生成对比结果。",
          "测试只验证控制程序的算法和时序逻辑，没有包含驱动器、电机和机械传动的真实动态，也没有制作实物样机。"]:
    para(sm, t, sa=2)
para(sm, "三、AI 工具使用说明", bold=True, sb=6)
para(sm, "本作业使用了 AI 编程助手(Anthropic 公司的 Claude，在 Claude Code 中使用)辅助完成以下工作：MATLAB、Python、C 程序的编写与调试，"
         "SOLIDWORKS 建模脚本编写，参考文献检索与核对，论文排版脚本的编写，以及论文文字的组织与修改。论文中的全部数据和图表均由附带的程序实际运行得到，"
         "参考文献已逐条到 Crossref 或期刊官网核对。", sa=2)
sm.save(os.path.join(SUP, "00_支撑材料说明.docx"))

# ------------------------------------------------------------------- 打包 ----
zpath = os.path.join(ROOT, "01_提交文件", "支撑材料.zip")
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for base, _, files in os.walk(SUP):
        for f in files:
            full = os.path.join(base, f)
            z.write(full, os.path.join("支撑材料", os.path.relpath(full, SUP)))
print("zip", zpath, round(os.path.getsize(zpath) / 1e6, 1), "MB")
