# -*- coding: utf-8 -*-
"""
按《机械工程学报》模板与老师板书格式要求生成课程论文草稿 _draft.docx。
用法:  python build_paper.py   (随后运行 finish_paper.py 生成公式、文本框框图并导出 PDF)

数据来源 (数值不在正文中手写, 均由下列文件读出后填入):
  ../搬运机械臂大作业/MATLAB仿真/results_matlab.txt           MATLAB 仿真结果汇总
  ../搬运机械臂大作业/MATLAB仿真/数据/*.csv                    原始数据
  ../搬运机械臂大作业/STM32程序/host_test/compare_summary.txt  STM32 程序主机测试与 MATLAB 对比
文字标记:  [i]..[/i] 斜体  [b]..[/b] 加粗  [sub]..[/sub] 下标  [sup]..[/sup] 上标
           正文中的 [1,2] [3～5] 等引用号自动转为上角标
格式约定:  中文只用宋体, 英文和数字只用 Times New Roman, 公式为 Cambria Math;
           不使用空段落 (间距用段前段后); 表格为三线表 (顶底线 1.5 磅, 栏目线 0.75 磅)
"""
import copy
import csv
import os
import math
import re

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, "..", "搬运机械臂大作业")
FIG = os.path.join(PROJ, "图片")
TEMPLATE = os.path.join(HERE, "template.docx")
OUT = os.path.join(HERE, "_draft.docx")

# ============================================================ 数据 ====
RES = open(os.path.join(PROJ, "MATLAB仿真", "results_matlab.txt"), encoding="utf-8").read()
CMP = open(os.path.join(PROJ, "STM32程序", "host_test", "compare_summary.txt"), encoding="utf-8").read()


def grab(pat, text=RES, n=1):
    m = re.search(pat, text)
    if not m:
        raise SystemExit("结果文件中找不到: " + pat)
    return [m.group(i) for i in range(1, n + 1)] if n > 1 else m.group(1)


def nums(s):
    return [float(x) for x in s.split()]


IK_ERR, IK_RERR, IK_MS = grab(r"位置误差最大 ([\d.e+-]+) m, 姿态误差最大 ([\d.e+-]+), 平均耗时 ([\d.]+) ms", n=3)
NUM_MS = grab(r"平均耗时 ([\d.]+) ms\n工作空间")
FK_DEV = grab(r"最大偏差: ([\d.e+-]+)")
REACH, ZMIN, ZMAX = grab(r"最大水平半径 ([\d.]+) mm, 高度范围 \[([-\d.]+), ([-\d.]+)\]", n=3)
VMAX = nums(grab(r"最大角速度 \[([^\]]+)\]"))
AMAX = nums(grab(r"最大角加速度 \[([^\]]+)\]"))
LINE_DEV = grab(r"直线段最大偏离 ([\d.e+-]+) mm")
FSTEP = nums(grab(r"最大步进脉冲频率 \[([^\]]+)\]"))
RESO = nums(grab(r"末端分辨率\(1 微步\) \[([^\]]+)\]"))
E_MEAN, E_95, E_MAX, E_A = grab(r"平均 ([\d.]+) mm, 95%分位 ([\d.]+) mm, 最大 ([\d.]+) mm; 取货点附近平均 ([\d.]+) mm", n=4)
POLY = grab(r"dq=([\d.]+) deg, T=([\d.]+) s\): 三次 v_max=([\d.]+) a_max=([\d.]+)\(起止阶跃\) j=([\d.]+); "
            r"五次 v_max=([\d.]+) a_max=([\d.]+) j_max=([\d.]+)", n=8)
MAN_MIN = float(grab(r"轨迹最小值为最大值的 ([\d.]+)%")) / 100
KP = {}
for name, q in re.findall(r"^(\S+)\s+p=\(.*?\) mm -> q=\[([^\]]+)\]", RES, re.M):
    KP[name] = nums(q)
DRV = list(csv.DictReader(open(os.path.join(PROJ, "MATLAB仿真", "数据", "drive_check.csv"), encoding="utf-8-sig")))
TRJ = list(csv.DictReader(open(os.path.join(PROJ, "MATLAB仿真", "数据", "trajectory_100Hz.csv"), encoding="utf-8-sig")))
MAN_TASK = [float(r["manip_norm"]) for r in TRJ if r["segment"] not in ("移至取货点上方", "返回初始位姿")]
MAN_LO, MAN_HI = min(MAN_TASK), max(MAN_TASK)
T_CYCLE = float(TRJ[-1]["t_s"]) + 0.01
# 夹持货箱前后肩关节转矩: 取夹紧前最后一个时刻与提升段第一个时刻
k_grip = next(i for i, r in enumerate(TRJ) if r["load"] == "1")
TAU2_BEFORE, TAU2_AFTER = float(TRJ[k_grip - 1]["tau2_Nm"]), float(TRJ[k_grip]["tau2_Nm"])
TAU3_PEAK = float(DRV[2]["tau_traj_peak_Nm"])
TAU_OTHER = max(float(DRV[i]["tau_traj_peak_Nm"]) for i in (0, 3, 4))
SAFE = [float(r["safety"]) for r in DRV]
CMD_ERR = nums(grab(r"MATLAB 双精度轨迹最大偏差 /\(°\): ([\d. ]+)", CMP))
STEP_ERR = nums(grab(r"MATLAB 轨迹最大偏差 /\(°\): ([\d. ]+)\n单个", CMP))
F_STM = nums(grab(r"最大脉冲频率 /kHz: ([\d. ]+)", CMP))
N_CMP = int(grab(r"对比点数: (\d+)", CMP))
GUI_T = float(grab(r"GUI_SNAPSHOT t=([\d.]+)", open(os.path.join(PROJ, "MATLAB仿真", "run_log.txt"), encoding="utf-8", errors="ignore").read()))


def f1(x):
    return f"{x:.1f}"


def f2(x):
    return f"{x:.2f}"


def sci(s, digits=1):
    """'2.59e-16' -> '2.6×10[sup]−16[/sup]'"""
    m, e = f"{float(s):.{digits}e}".split("e")
    return f"{m}×10[sup]−{int(e[1:])}[/sup]" if e.startswith("-") else f"{m}×10[sup]{int(e)}[/sup]"


def neg(x, fmt="{:.1f}"):
    s = fmt.format(x)
    return s.replace("-", "−")


SPEEDUP = float(NUM_MS) / float(IK_MS)

# ============================================================ 文档 ====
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

SONG, TNR = "宋体", "Times New Roman"
EXACT = Pt(15.75)
TOKEN = re.compile(r"\[(/?)(i|b|sub|sup)\]")
CITE = re.compile(r"\[(\d+(?:[,～]\d+)*)\]")


def set_font(run, size=10.5, bold=None, italic=None):
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        rf.set(qn(a), TNR)
    rf.set(qn("w:eastAsia"), SONG)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def fill(p, text, size=10.5, bold=None, cite=True):
    if cite:
        text = CITE.sub(r"[sup][\1][/sup]", text)
    state = {"i": False, "b": False, "sub": False, "sup": False}
    pos = 0
    for m in list(TOKEN.finditer(text)) + [None]:
        seg = text[pos:m.start()] if m else text[pos:]
        if seg:
            r = p.add_run(seg)
            set_font(r, size, True if (bold or state["b"]) else (False if bold is False else None), True if state["i"] else None)
            if state["sub"]:
                r.font.subscript = True
            if state["sup"]:
                r.font.superscript = True
        if m is None:
            break
        state[m.group(2)] = m.group(1) != "/"
        pos = m.end()
    return p


GAP = [0]          # 下一个段落的附加段前距 (代替空段落)


def P(text="", size=10.5, bold=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, ls=EXACT, sb=0, sa=0,
      keep=False, cite=True):
    p = d.add_paragraph()
    pf = p.paragraph_format
    if ls is not None:
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = ls
    else:
        pf.line_spacing = 1.0
    pf.space_before = Pt(sb + GAP[0]); pf.space_after = Pt(sa)
    GAP[0] = 0
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    p.alignment = align
    if keep:
        pf.keep_with_next = True
    if text:
        fill(p, text, size=size, bold=bold, cite=cite)
    return p


def label_para(label, text, size=9, ls=Pt(14.5), sa=0):
    p = P(indent=False, ls=ls, sa=sa)
    fill(p, label, size=size, bold=True)
    fill(p, text, size=size, bold=False, cite=False)
    return p


def H1(text):
    return P(text, size=12, bold=True, indent=False, ls=None, sb=6, sa=3, keep=True, align=WD_ALIGN_PARAGRAPH.LEFT)


def H2(text):
    return P(text, size=10.5, bold=True, indent=False, keep=True, align=WD_ALIGN_PARAGRAPH.LEFT)


def WHERE(text):
    """'式中' 说明写成一句话, 不分项"""
    return P("式中，" + text, indent=False)


EQN = [0]


def EQ(unicodemath):
    """公式占位符, 由 finish_paper.py 用 Word 构建为公式 (UnicodeMath, '#(n)' 右侧编号)"""
    EQN[0] += 1
    p = P(indent=False, ls=None, sb=2, sa=2, align=WD_ALIGN_PARAGRAPH.CENTER, cite=False)
    r = p.add_run("[[EQ]]" + unicodemath + "#(" + str(EQN[0]) + ")[[/EQ]]")
    set_font(r, size=10.5)
    return EQN[0]


FIGN = [0]


def caption_fig(caption):
    FIGN[0] += 1
    return P(f"图{FIGN[0]}  {caption}", size=9, indent=False, ls=None, sa=4, align=WD_ALIGN_PARAGRAPH.CENTER, cite=False)


def FIGURE(fname, caption, width_cm=7.6):
    p = P(indent=False, ls=None, sb=4, align=WD_ALIGN_PARAGRAPH.CENTER, keep=True)
    p.add_run().add_picture(os.path.join(FIG, fname), width=Cm(width_cm))
    caption_fig(caption)
    return FIGN[0]


def DIAGRAM(key, caption, height_pt):
    """文本框框图占位段落: finish_paper.py 在此处用 Word 绘图画布和文本框绘制框图"""
    p = P(indent=False, ls=None, sb=4, align=WD_ALIGN_PARAGRAPH.CENTER, keep=True, cite=False)
    r = p.add_run(f"[[DIAG:{key}:{height_pt}]]"); set_font(r, 9)
    caption_fig(caption)
    return FIGN[0]


TABN = [0]


def set_cell_border(cell, **kw):
    tcPr = cell._element.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        val = kw.get(edge, 0)
        el.set(qn("w:val"), "single" if val else "nil")
        if val:
            el.set(qn("w:sz"), str(val)); el.set(qn("w:space"), "0"); el.set(qn("w:color"), "000000")
        b.append(el)


def TABLE(caption, rows, widths_cm):
    TABN[0] += 1
    P(f"表{TABN[0]}  {caption}", size=9, bold=True, indent=False, ls=None, sb=4, sa=2,
      align=WD_ALIGN_PARAGRAPH.CENTER, keep=True, cite=False)
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._element.tblPr
    for st in tblPr.findall(qn("w:tblStyle")):
        tblPr.remove(st)
    tw = tblPr.find(qn("w:tblW"))
    if tw is None:
        tw = OxmlElement("w:tblW"); tblPr.append(tw)
    tw.set(qn("w:w"), str(int(sum(widths_cm) * 567))); tw.set(qn("w:type"), "dxa")
    borders = OxmlElement("w:tblBorders")
    for e in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{e}"); el.set(qn("w:val"), "nil"); borders.append(el)
    tblPr.append(borders)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    mar = OxmlElement("w:tblCellMar")
    for e in ("left", "right"):
        el = OxmlElement(f"w:{e}"); el.set(qn("w:w"), "40"); el.set(qn("w:type"), "dxa"); mar.append(el)
    tblPr.append(mar)
    order = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc",
             "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook"]
    kids = sorted(list(tblPr), key=lambda c: order.index(c.tag.split("}")[1]) if c.tag.split("}")[1] in order else 99)
    for c in kids:
        tblPr.remove(c)
    for c in kids:
        tblPr.append(c)
    for i, row in enumerate(rows):
        trPr = t.rows[i]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths_cm[j])
            para = c.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf = para.paragraph_format
            pf.space_before = Pt(1); pf.space_after = Pt(1); pf.first_line_indent = Pt(0); pf.line_spacing = 1.0
            if i < len(rows) - 1:
                pf.keep_with_next = True
            fill(para, str(val), size=7.5, cite=False)
            kw = {}
            if i == 0:
                kw["top"] = 12; kw["bottom"] = 6      # 顶线 1.5 磅, 栏目线 0.75 磅
            if i == len(rows) - 1:
                kw["bottom"] = 12                    # 底线 1.5 磅
            set_cell_border(c, **kw)
    grid = t._element.find(qn("w:tblGrid"))
    for j, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths_cm[j] * 567)))
    GAP[0] = 4
    return TABN[0]


SAFE_FLOOR = f"{math.floor(min(SAFE) * 10) / 10:.1f}"   # “不低于”用向下取整, 最小值 J3 为 2.05

# ============================================================ 题名区 ====
P("基于STM32的五轴搬运机械臂设计与仿真", size=22, bold=True, indent=False, ls=None, sb=12, sa=8,
  align=WD_ALIGN_PARAGRAPH.CENTER)
P("【姓名】", size=14, indent=False, ls=None, sa=4, align=WD_ALIGN_PARAGRAPH.CENTER)
P("（无锡太湖学院 【学院】  【学校地址】  【邮编】）", size=9, indent=False, ls=None, sa=10,
  align=WD_ALIGN_PARAGRAPH.CENTER, cite=False)
ABS = (
    "针对小件货物的桌面级搬运需求，设计了一种基于STM32的五轴关节型搬运机械臂。机械臂由底座回转、肩、肘、腕俯仰和腕部回转5个关节及舵机驱动的平行四连杆夹爪组成，"
    "各关节采用闭环步进电机与行星减速器、谐波减速器或同步带组成的模块化传动，并在SOLIDWORKS中完成三维建模。采用标准D-H法建立运动学模型，推导了几何法解析逆解，"
    f"2 000组随机位形的验证误差小于{sci(IK_ERR, 0)} m，单次求解耗时{IK_MS} ms。在MATLAB中，以抓取偏转30°的0.5 kg货箱并旋转对正放置为任务，"
    f"采用关节空间五次多项式与笛卡尔空间直线升降相结合的轨迹规划，完成了{f1(T_CYCLE)} s搬运过程的运动学、逆动力学和可操作度仿真。"
    f"结果表明，各关节运动平稳且不超限，归一化可操作度最小值为{f2(MAN_MIN)}，肩关节最大需求转矩为{f2(float(DRV[1]['tau_need_Nm']))} N·m，各关节驱动安全系数不低于{SAFE_FLOOR}，"
    f"减速器回差引起的末端平均定位误差为{f2(float(E_MEAN))} mm。设计了STM32F407控制系统，并在计算机上对控制程序进行了软件在环测试，"
    f"其关节指令与MATLAB轨迹的最大偏差为{max(CMD_ERR):.4f}°，各轴最大脉冲频率为{max(F_STM):.2f} kHz。")
label_para("摘要：", ABS)
label_para("关键词：", "搬运机器人；五轴机械臂；STM32；逆运动学；轨迹规划；MATLAB仿真")
label_para("中图分类号：", "TP242", sa=10)
P("Design and Simulation of a Five-axis Transfer Manipulator Based on STM32", size=15, bold=True, indent=False, ls=None,
  sa=8, align=WD_ALIGN_PARAGRAPH.CENTER)
P("【Name in pinyin】", size=12, indent=False, ls=None, sa=4, align=WD_ALIGN_PARAGRAPH.CENTER)
P("(【School of ×××】, Wuxi Taihu University, Wuxi 【邮编】)", size=10.5, indent=False, ls=None, sa=10,
  align=WD_ALIGN_PARAGRAPH.CENTER, cite=False)
EN = (
    "A five-axis articulated transfer manipulator based on STM32 is designed for desktop handling of small goods. It consists of base "
    "rotation, shoulder, elbow, wrist pitch and wrist roll joints and a servo-driven parallel-linkage gripper. Each joint is driven by a "
    "closed-loop stepper motor combined with a planetary reducer, a harmonic reducer or a timing belt, and the three-dimensional model is "
    "built in SOLIDWORKS. The kinematic model is established with the standard D-H convention and a closed-form geometric inverse solution is "
    f"derived. Verification over 2 000 random configurations gives errors below {sci(IK_ERR, 0)} m, and one solution takes {IK_MS} ms. "
    "Taking the picking of a 0.5 kg box rotated by 30°, its rotation into alignment and its placement as the task, a trajectory combining "
    "quintic polynomials in joint space with vertical straight lines in Cartesian space is planned in the MATLAB Robotics System Toolbox, and "
    f"a {f1(T_CYCLE)} s kinematic, inverse dynamic and manipulability simulation is carried out. The results show that all joints move smoothly "
    f"within their limits, the minimum normalized manipulability is {f2(MAN_MIN)}, the maximum required shoulder torque is "
    f"{f2(float(DRV[1]['tau_need_Nm']))} N·m, the drive safety factors are not lower than {SAFE_FLOOR}, and the mean end-effector error caused "
    f"by reducer backlash is {f2(float(E_MEAN))} mm. An STM32F407 control system is designed, and the control program is tested in a software-in-the-loop "
    f"manner on a computer. Its joint commands deviate from the MATLAB trajectory by at most {max(CMD_ERR):.4f}°, and the highest step "
    f"frequency is {max(F_STM):.2f} kHz.")
label_para("Abstract：", EN)
label_para("Key words：", "transfer robot; five-axis manipulator; STM32; inverse kinematics; trajectory planning; MATLAB simulation")
last = d.paragraphs[-1]._element
last.get_or_add_pPr().append(sect1)

# ============================================================ 正文 ====
H1("0  前言")
P("搬运机器人是从事自动化搬运作业的工业机器人，利用末端执行器握持工件并将其从一个位置移送到另一个位置，广泛用于机床上下料、物流仓储和码垛等场合[1,2]。"
  "按结构型式，搬运机器人可分为直角坐标型、平面关节型和空间关节型等[2]。围绕搬运码垛机器人的轨迹规划，徐尤南等[3]采用3-5-3次多项式插值并以粒子群算法求解时间最优轨迹，"
  "汤兆平等[4]利用改进鲸鱼优化算法缩短了多项式轨迹的运行时间，徐志祥等[5]提出了基于傅里叶级数展开的码垛轨迹规划方法，"
  "李学博等[6]和戴小标等[7]分别借助MATLAB对码垛机械臂进行建模仿真，并比较了多项式与S形加减速曲线的平滑性。")
P("上述研究多面向四轴码垛机器人，末端姿态只能绕竖直轴变化。在教学实验和小件分拣等轻载场景中，由闭环步进电机驱动的桌面五轴机械臂成本较低，"
  "并可借助腕部回转关节在搬运过程中使货物旋转对正。针对五自由度机械臂，张晓艳等[8]提出了运算量小的运动学解算方法并设计了时滞控制器，"
  "GUO等[9]完成了一种新型五自由度混联机械臂的运动学分析，SHIMIZU[10]推导了末端姿态任意给定时五自由度机械臂的解析逆解。"
  "这些研究侧重运动学建模与求解，较少针对货物旋转对正的搬运任务，完整地开展轨迹规划、驱动校核与控制程序验证。"
  "以货箱的抓取、旋转对正与放置为任务，设计了一种基于STM32的五轴搬运机械臂，基于D-H法[11,12]建立运动学模型并推导解析逆解，"
  "采用五次多项式[13～15]规划搬运轨迹，在MATLAB Robotics System Toolbox[16]中完成逆动力学、可操作度与搬运过程仿真，"
  "据此完成驱动选型与STM32控制系统设计，并在计算机上对控制程序进行软件在环测试。")

H1("1  总体方案设计")
H2("1.1  作业任务与设计指标")
P("设定典型作业任务为：边长50 mm、质量0.5 kg的货箱放在取货点A，其边线相对基座坐标系偏转30°，机械臂检测到来料后将其抓取、提升，"
  "转运过程中通过腕部回转使货箱与托盘边线对正，最后放到放货点B的托盘上。据此确定的主要设计指标见表1。")
TABLE("机械臂主要设计指标", [
    ["项目", "指标"],
    ["自由度", "5个旋转关节+1个夹爪"],
    ["额定负载/kg", "0.5"],
    ["最大水平工作半径/mm", "≥450"],
    ["单次搬运周期/s", "≤15"],
    ["末端定位误差/mm", "≤1.5"],
    ["控制器", "STM32F407VET6"],
], [3.4, 3.8])
H2("1.2  构型选择")
P("搬运机器人的三种结构型式中，空间关节型结构紧凑、动作灵活，适合在有限的桌面空间内完成多方位取放，故选用该型式[1,2]。"
  "底座回转与肩、肘俯仰组成的3自由度结构确定末端位置，腕部俯仰关节保证夹爪竖直进出货物，腕部回转关节使夹爪与货箱边线对齐，"
  "由此形成RPPP-R型五轴机械臂。与六轴机械臂相比，五轴构型少一个腕部关节，结构更简单且存在解析逆解，能够满足自上而下取放类搬运任务的需要。")

H1("2  机械结构设计")
H2("2.1  整机结构")
P("在SOLIDWORKS中建立的机械臂三维模型如图1所示，其爆炸视图如图2所示。整机自下而上分为底座控制腔、回转部件、臂部和末端执行器四部分。"
  "底座控制腔由支脚、八边形外壳、带散热格栅的前面板和顶盖组成，内部分层安装电源板、步进驱动板和STM32主控板，同时作为配重提高臂部伸展时的抗倾覆能力，"
  "顶盖上设有急停按钮和状态指示灯。其上方依次为J1回转立柱、交叉滚子轴承和回转盘，由轴承承受臂部的倾覆载荷，底座电机只承担回转转矩。")
P("肩、肘、腕关节均采用由关节壳体、减速器、轴承端盖、输出法兰和闭环步进电机组成的模块化结构，便于拆装和更换。肩关节负载最大，采用57步进电机与谐波减速器。"
  "肘关节电机安装在大臂根部，经同步带驱动肘关节，以减小臂部转动惯量。大臂采用双侧板夹持肘关节模块，小臂为单板结构，二者均开设腰形减重孔。"
  "腕部回转模块沿夹爪接近方向布置，末端为舵机驱动的平行四连杆夹爪，两指平动开合，内侧配有齿形防滑夹持垫。")
FIGURE("fig_model3d.png", "机械臂三维模型", 7.4)
FIGURE("fig_explode.png", "机械臂三维模型爆炸视图", 7.6)
H2("2.2  关节驱动方案与校核")
P("各关节驱动方案见表2。闭环步进电机内置编码器，兼有步进电机开环控制简单和伺服电机不丢步的优点。关节可用输出转矩按式(1)估算。")
EQ('T_("out",i)=0.6T_("m",i) i_i η_i')
WHERE("[i]T[/i][sub]m,[/sub][sub][i]i[/i][/sub]为电机保持转矩，[i]i[/i][sub][i]i[/i][/sub]为总减速比，[i]η[/i][sub][i]i[/i][/sub]为传动效率，"
      "系数0.6用于考虑步进电机矩频特性下降的影响。")
P("需求转矩取第4节逆动力学仿真得到的轨迹峰值与臂部水平伸展并夹持货箱这一最不利静态工况两者中的较大值。由表2可知，"
  f"各关节安全系数均不低于{SAFE_FLOOR}，腕部回转关节只承受夹爪与货箱绕自身轴线的惯性转矩，裕量很大。")
TABLE("关节驱动方案与转矩校核", [
    ["关节", "步进电机", "传动(减速比)", "输出转矩\n/(N·m)", "需求转矩\n/(N·m)", "安全\n系数"],
    ["J1", "42", "行星(10)", f2(float(DRV[0]["Tout_Nm"])), f2(float(DRV[0]["tau_need_Nm"])), f1(SAFE[0])],
    ["J2", "57", "谐波(50)", f2(float(DRV[1]["Tout_Nm"])), f2(float(DRV[1]["tau_need_Nm"])), f1(SAFE[1])],
    ["J3", "42", "带+行星(30)", f2(float(DRV[2]["Tout_Nm"])), f2(float(DRV[2]["tau_need_Nm"])), f1(SAFE[2])],
    ["J4", "42", "行星(10)", f2(float(DRV[3]["Tout_Nm"])), f2(float(DRV[3]["tau_need_Nm"])), f1(SAFE[3])],
    ["J5", "42短体", "行星(5)", f2(float(DRV[4]["Tout_Nm"])), "<0.01", ">50"],
], [0.65, 1.35, 1.9, 1.4, 1.4, 0.85])

H1("3  运动学建模")
H2("3.1  D-H参数与正运动学")
P("按标准D-H约定[11,12]在各关节建立坐标系，如图3所示，D-H参数见表3。关节4的D-H转角含+90°偏置，使关节角全为零时臂部水平伸直、夹爪沿[i]x[/i][sub]0[/sub]方向，"
  "末端坐标系原点取在夹爪中心点(TCP)，[i]z[/i][sub]5[/sub]轴为夹爪接近方向。")
TABLE("机械臂D-H参数", [
    ["连杆[i]i[/i]", "[i]a[/i][sub][i]i[/i][/sub]/mm", "[i]α[/i][sub][i]i[/i][/sub]/(°)", "[i]d[/i][sub][i]i[/i][/sub]/mm",
     "[i]θ[/i][sub][i]i[/i][/sub]偏置/(°)", "关节范围/(°)"],
    ["1", "0", "90", "150", "0", "−170～170"],
    ["2", "200", "0", "0", "0", "0～180"],
    ["3", "180", "0", "0", "0", "−160～20"],
    ["4", "0", "90", "0", "90", "−135～135"],
    ["5", "0", "0", "130", "0", "−180～180"],
], [1.0, 1.0, 1.0, 1.0, 1.25, 1.75])
FIGURE("m_dh_frames.png", "机械臂D-H坐标系", 6.8)
P("相邻连杆坐标系间的齐次变换矩阵如式(2)所示。")
EQ('𝑨_i=(■(c_i&-s_i cα_i&s_i sα_i&a_i c_i@s_i&c_i cα_i&-c_i sα_i&a_i s_i@0&sα_i&cα_i&d_i@0&0&0&1))')
WHERE("[i]c[/i][sub][i]i[/i][/sub]、[i]s[/i][sub][i]i[/i][/sub]分别为cos[i]θ[/i][sub][i]i[/i][/sub]和sin[i]θ[/i][sub][i]i[/i][/sub]，"
      "[i]cα[/i][sub][i]i[/i][/sub]、[i]sα[/i][sub][i]i[/i][/sub]分别为cos[i]α[/i][sub][i]i[/i][/sub]和sin[i]α[/i][sub][i]i[/i][/sub]。")
P("末端位姿[sup]0[/sup][b][i]T[/i][/b][sub]5[/sub]=[b][i]A[/i][/b][sub]1[/sub][b][i]A[/i][/b][sub]2[/sub][b][i]A[/i][/b][sub]3[/sub][b][i]A[/i][/b][sub]4[/sub][b][i]A[/i][/b][sub]5[/sub]，"
  "展开后TCP位置如式(3)所示。")
EQ('█(r=a_2 c_2+a_3 c_23+d_5 cos φ@p_x=c_1 r,  p_y=s_1 r@p_z=d_1+a_2 s_2+a_3 s_23+d_5 sin φ)')
WHERE("[i]c[/i][sub]23[/sub]、[i]s[/i][sub]23[/sub]分别为cos([i]θ[/i][sub]2[/sub]+[i]θ[/i][sub]3[/sub])和sin([i]θ[/i][sub]2[/sub]+[i]θ[/i][sub]3[/sub])，"
      "[i]φ[/i]=[i]θ[/i][sub]2[/sub]+[i]θ[/i][sub]3[/sub]+[i]θ[/i][sub]4[/sub]为夹爪俯仰角，[i]r[/i]为TCP到基座轴线的水平距离。")
P("由式(3)可知，[i]θ[/i][sub]5[/sub]只改变夹爪绕接近轴的转角而不影响TCP位置，这是五轴构型可以分离求解的基础。")
H2("3.2  几何法解析逆解")
P("五轴机械臂只有5个自由度，可达的目标位姿要求夹爪接近方向[b][i]a[/i][/b]位于过基座轴线的竖直平面内。给定目标位姿([b][i]p[/i][/b]，[b][i]R[/i][/b])，"
  "先由TCP沿接近方向回退得到腕心[b][i]p[/i][/b][sub]w[/sub]=[b][i]p[/i][/b]−[i]d[/i][sub]5[/sub][b][i]a[/i][/b]，再由式(4)和式(5)求出底座转角、夹爪俯仰角和腕心在臂平面内的坐标。")
EQ('█(θ_1="atan2"⁡(p_"w"y,p_"w"x)@φ="atan2"⁡(a_z,a_x c_1+a_y s_1))')
EQ('█(r_"w"=p_"w"x c_1+p_"w"y s_1@z_"w"=p_"w"z-d_1 )')
WHERE("[i]p[/i][sub]w[/sub][sub][i]x[/i][/sub]、[i]p[/i][sub]w[/sub][sub][i]y[/i][/sub]、[i]p[/i][sub]w[/sub][sub][i]z[/i][/sub]为腕心坐标，"
      "[i]a[/i][sub][i]x[/i][/sub]、[i]a[/i][sub][i]y[/i][/sub]、[i]a[/i][sub][i]z[/i][/sub]为接近方向的分量。")
P("腕心与肩关节、肘关节构成三角形，由余弦定理得到式(6)和式(7)。")
EQ('θ_3=-arccos((r_"w"^2+z_"w"^2-a_2^2-a_3^2)/(2a_2 a_3 ))')
EQ('█(θ_2="atan2"⁡(z_"w",r_"w" )-"atan2"⁡(a_3 s_3,a_2+a_3 c_3 )@θ_4=φ-θ_2-θ_3 )')
P("最后由前4个关节求出[sup]0[/sup][b][i]R[/i][/b][sub]4[/sub]，剩余旋转为[sup]4[/sup][b][i]R[/i][/b][sub]5[/sub]=([sup]0[/sup][b][i]R[/i][/b][sub]4[/sub])[sup]T[/sup][b][i]R[/i][/b]，"
  "腕部回转角由式(8)求出。")
EQ('θ_5="atan2"⁡(r_21,r_11)')
WHERE("[i]r[/i][sub]11[/sub]、[i]r[/i][sub]21[/sub]为[sup]4[/sup][b][i]R[/i][/b][sub]5[/sub]的元素。")
P("式(6)取负号对应肘部向上构型，可避免小臂与桌面干涉，当反余弦自变量的绝对值大于1或关节角超出表3范围时判为不可达。"
  "在关节范围内随机生成2 000组肘部向上、腕心位于基座前方的位形，由正解得到末端位姿后代入式(4)～(8)求逆解并重新正解，"
  f"位置误差最大为{sci(IK_ERR)} m，姿态矩阵误差最大为{sci(IK_RERR)}，说明解析解正确。解析解平均耗时{IK_MS} ms，"
  f"MATLAB inverseKinematics数值迭代求解平均耗时{NUM_MS} ms，二者相差约{SPEEDUP:.0f}倍，解析解更适合在单片机上实时计算。")
H2("3.3  工作空间分析")
P("采用蒙特卡洛法在关节范围内均匀采样30 000组关节角，由式(3)计算TCP位置，得到图4所示的工作空间点云。"
  f"机械臂最大水平工作半径为{REACH} mm，竖直方向覆盖{neg(float(ZMIN))}～{ZMAX} mm，满足表1的指标，取货点与放货点均位于工作空间内部。")
FIGURE("m_workspace.png", "机械臂工作空间点云", 7.6)

H1("4  轨迹规划与MATLAB搬运仿真")
H2("4.1  五次多项式插值")
P("为避免步进电机启停冲击导致失步，每段运动均采用五次多项式插值[13～15]。设某关节在时间[i]T[/i]内由[i]θ[/i][sub]0[/sub]运动到[i]θ[/i][sub]f[/sub]，"
  "起止速度和加速度均为零，令[i]τ[/i]=[i]t[/i]/[i]T[/i]，关节角按式(9)变化。")
EQ('θ(t)=θ_0+(θ_"f"-θ_0 )(10τ^3-15τ^4+6τ^5 )')
P(f"以转运段底座关节为例(转角{POLY[0]}°，时间{POLY[1]} s)，三次多项式与五次多项式的对比如图5所示。三次多项式的峰值角速度较低，为{POLY[2]} (°)/s，"
  f"但起止时刻角加速度由零突变为±{POLY[3]} (°)/s[sup]2[/sup]，加加速度为冲激，会对传动链产生冲击。五次多项式的峰值角速度为{POLY[5]} (°)/s，"
  f"最大角加速度{POLY[6]} (°)/s[sup]2[/sup]与三次多项式相当，且起止时刻角加速度为零、加加速度有界(最大{POLY[7]} (°)/s[sup]3[/sup])，运动更平稳，故选用五次多项式。")
FIGURE("m_poly.png", "三次与五次多项式插值对比", 6.8)
H2("4.2  搬运任务设计")
P("取货点A=(280, −160, 25) mm，货箱偏转角30°，放货点B=(50, 300, 100) mm，托盘边线方向为90°，A′、B′分别为A、B正上方100 mm处的过渡点。"
  "一次搬运分为9段，依次为Home→A′(2.0 s)、A′→A(1.2 s)、夹紧(0.6 s)、A→A′(1.2 s)、A′→B′(2.5 s)、B′→B(1.2 s)、松开(0.6 s)、B→B′(1.2 s)和B′→Home(2.0 s)。"
  "大范围转运段在关节空间按式(9)插值，竖直升降段在笛卡尔空间按式(10)沿直线插值。")
EQ('𝒑(t)=𝒑_"s"+(𝒑_"e"-𝒑_"s" ) s(τ)')
WHERE("[b][i]p[/i][/b][sub]s[/sub]、[b][i]p[/i][/b][sub]e[/sub]为直线段起点和终点，[i]s[/i]([i]τ[/i])取与式(9)相同的五次时间律，每个插补点在线调用解析逆解，保证夹爪竖直进出货物。")
P(f"各任务关键点的位置及其逆解见表4。由式(8)，A点夹爪回转角[i]θ[/i][sub]5[/sub]={neg(KP['A'][4])}°，B点为{neg(KP['B'][4])}°，"
  f"转运段中J5转过{KP['B'][4] - KP['A'][4]:.1f}°即可使货箱由30°转为与托盘对正。各点夹爪俯仰角[i]φ[/i]均为−90°，即夹爪竖直向下，全部关节角均在表3的范围内。")
TABLE("任务关键点及其逆解", [
    ["关键点", "TCP位置/mm", "[i]θ[/i][sub]1[/sub]/(°)", "[i]θ[/i][sub]2[/sub]/(°)", "[i]θ[/i][sub]3[/sub]/(°)", "[i]θ[/i][sub]4[/sub]/(°)", "[i]θ[/i][sub]5[/sub]/(°)"],
    ["A", "(280, −160, 25)"] + [neg(x) for x in KP["A"]],
    ["A′", "(280, −160, 125)"] + [neg(x) for x in KP["Au"]],
    ["B", "(50, 300, 100)"] + [neg(x) for x in KP["B"]],
    ["B′", "(50, 300, 200)"] + [neg(x) for x in KP["Bu"]],
], [1.05, 2.25, 0.78, 0.78, 0.78, 0.78, 0.78])
H2("4.3  运动仿真结果")
P("在MATLAB中按表3参数建立rigidBodyTree刚体树模型，将SOLIDWORKS各连杆模型在零位按材质分组导出为STL网格，变换到对应连杆坐标系作为外形，"
  f"自编正解与刚体树模型的位姿偏差为{sci(FK_DEV)}，二者一致。搬运过程的关键帧如图6所示，机械臂依次完成移至取货点上方、竖直下降夹紧、提升转运并旋转对正、"
  "竖直下降放置和返回初始位姿等动作，货箱在夹持阶段随夹爪运动，放下后留在托盘上。仿真只检查了几何运动过程，未做碰撞检测和接触力学计算。")
FIGURE("m_keyframes.png", "MATLAB货物搬运仿真关键帧", 7.6)
P("为便于观察和演示，利用MATLAB的界面控件与定时器开发了搬运仿真控制界面，如图7所示。界面左侧为三维场景，右上为运行控制区，设有开始、暂停、停止、复位按钮和倍速选择，"
  "右下实时显示当前动作、5个关节角、TCP坐标和货箱状态，底部进度条可拖动到任意时刻查看对应姿态。"
  f"图7为转运阶段[i]t[/i]={GUI_T:.2f} s时的界面，此时货箱处于夹持状态，J5正在转动使货箱逐步对正托盘。")
FIGURE("fig_gui.png", "MATLAB搬运仿真控制界面", 7.6)
P(f"各关节角、角速度和角加速度曲线如图8所示。单次搬运周期为{f1(T_CYCLE)} s，关节1～5的最大角速度分别为"
  + "、".join(f1(v) for v in VMAX) + f" (°)/s，最大角加速度为{f1(max(AMAX))} (°)/s[sup]2[/sup]。各段衔接处速度和加速度连续，"
  f"全程关节角均在限位范围内，直线段TCP偏离理想直线的最大值为{sci(LINE_DEV)} mm。")
FIGURE("m_joint_traj.png", "关节角、角速度与角加速度曲线", 7.2)
H2("4.4  逆动力学分析")
P("为各连杆赋予质量和惯量参数(连杆1～5的质量分别为1.00、0.60、0.75、0.35、0.30 kg)，夹持阶段将货箱质量并入末端连杆，"
  "利用inverseDynamics函数按式(11)求解关节驱动转矩。")
EQ('𝝉=𝑴(𝜽) 𝜽̈+𝑪(𝜽,𝜽̇) 𝜽̇+𝑮(𝜽)')
WHERE("[b][i]M[/i][/b]([b][i]θ[/i][/b])为惯性矩阵，[b][i]C[/i][/b]([b][i]θ[/i][/b]，[b][i]θ̇[/i][/b])[b][i]θ̇[/i][/b]为科氏力与离心力项，[b][i]G[/i][/b]([b][i]θ[/i][/b])为重力项。")
P(f"计算结果如图9所示。肩关节(J2)转矩最大，夹持货箱后由{f1(TAU2_BEFORE)} N·m升至{f1(TAU2_AFTER)} N·m，肘关节(J3)峰值约为{f1(TAU3_PEAK)} N·m，"
  f"其余关节转矩均小于{TAU_OTHER + 0.05:.1f} N·m，说明桌面机械臂的驱动转矩以重力项为主。该结果与水平伸展静态工况比较后用于表2的驱动校核。"
  "连杆质量和惯量为按结构估算的参数，并非实测值。")
FIGURE("m_torque.png", "搬运过程关节驱动转矩", 7.2)
H2("4.5  可操作度分析")
P("为检验搬运轨迹是否远离奇异位形，由几何雅可比矩阵的线速度部分[b][i]J[/i][/b][sub]v[/sub]按式(12)计算Yoshikawa可操作度。")
EQ('w=√(det⁡(𝑱_("v") 𝑱_("v")^"T" ))')
P(f"以关节范围内5 000组随机位形中的最大值进行归一化，结果如图10所示。搬运过程中归一化可操作度最小值为{f2(MAN_MIN)}，出现在机械臂收拢的初始位姿处，"
  f"取货、转运和放货阶段保持在{f2(MAN_LO)}～{f2(MAN_HI)}之间，远离奇异位形，从而保证直线升降段的逆解连续，关节速度不会突增。")
FIGURE("m_manip.png", "搬运过程归一化可操作度", 7.0)

H1("5  STM32控制系统设计")
H2("5.1  硬件设计")
P("控制系统硬件框图如图11所示。主控选用STM32F407VET6，其Cortex-M4内核主频168 MHz并带硬件浮点单元。"
  "5个闭环步进驱动器的STEP信号分别由TIM1、TIM8、TIM2、TIM4和TIM5的比较输出产生，DIR和EN由PD0～PD5控制，夹爪舵机由TIM3输出50 Hz PWM信号，"
  "5个限位开关用于上电回零，光电传感器检测来料，急停按钮接外部中断。24 V开关电源直接为驱动器供电，经DC-DC降压后为主控板和舵机提供5 V和3.3 V电源。")
DIAGRAM("hw", "控制系统硬件框图", 154)
P("步进电机为200步/转，驱动器设为16细分，关节[i]i[/i]所需步进脉冲频率按式(13)计算。")
EQ('f_i=(200×16×i_i)/(2π) |θ̇_i |')
P("将图8中各关节最大角速度代入式(13)，得J1～J5最大脉冲频率分别为" + "、".join(f2(v) for v in FSTEP) + " kHz，"
  f"单个微步对应的关节转角为{RESO[1]:.5f}°～{RESO[4]:.4f}°。由于J2脉冲频率较高，采用定时器硬件比较输出产生脉冲，不用软件翻转IO口。")
H2("5.2  控制程序与软件在环测试")
P("控制程序流程如图12所示。上电后各轴依次低速运动至限位开关完成回零并移至Home位姿，检测到来料后按第4节的方法完成抓取、转运和放置。"
  "每个10 ms插补周期内，程序按五次多项式计算各轴目标步数[i]n[/i][sub][i]i[/i][/sub]，按[i]n[/i][sub][i]i[/i][/sub]/10 ms设置对应定时器的脉冲频率，"
  "并在比较中断中计数，到达目标后停止输出，急停中断则立即停止全部脉冲并禁用驱动器。")
DIAGRAM("flow", "控制程序流程图", 210)
P("由于尚未制作实物样机，在计算机上对控制程序进行了软件在环测试，即控制程序源文件不作修改，与模拟HAL库函数、1 MHz定时器比较中断和系统时钟的测试程序一起编译运行一个完整搬运周期，"
  f"记录每个插补周期的关节指令和实际输出步数，并与MATLAB轨迹逐点比较，共{N_CMP}个插补点。结果表明，单精度浮点关节指令与MATLAB双精度轨迹的最大偏差为{max(CMD_ERR):.4f}°，"
  f"由输出步数折算的关节角最大偏差为{max(STEP_ERR):.4f}°，与半个微步相当，每个插补周期的脉冲均在周期内发完，单次搬运周期为{f1(T_CYCLE)} s，"
  "J1～J5最大脉冲频率为" + "、".join(f2(v) for v in F_STM) + " kHz，与式(13)的计算结果一致。该测试验证了程序的算法与时序逻辑，"
  "未包含驱动器、电机和机械传动的真实动态特性。")

H1("6  定位误差分析")
P("步进电机微步分辨率较高，末端定位误差主要来自减速器回差。末端位置误差与关节角误差满足式(14)所示的微分运动关系。")
EQ('δ𝒑=𝑱(𝜽) δ𝜽')
P("在关节范围内随机抽取20 000个位于桌面以上的位形，按行星减速器15′、谐波减速器1′、同步带加行星减速器18′的回差，对各关节施加均匀分布的角度误差，"
  f"计算末端位置误差分布，结果如图13所示。末端平均误差为{f2(float(E_MEAN))} mm，95%分位数为{f2(float(E_95))} mm，最大值为{f2(float(E_MAX))} mm，"
  f"满足表1提出的1.5 mm要求，取货点附近平均误差为{f2(float(E_A))} mm。该分析只计入了回差，未包含连杆变形、装配误差和零位误差，"
  "实际误差需通过样机测量确定。若需进一步提高精度，可将J1、J3的行星减速器更换为谐波减速器，或在闭环驱动器中加入回差补偿。")
FIGURE("m_error.png", "减速器回差引起的末端定位误差分布", 7.2)

H1("7  结论")
P("(1) 设计了由底座回转、肩肘腕俯仰与腕部回转组成的五轴搬运机械臂，采用闭环步进电机与行星减速器、谐波减速器和同步带组成的模块化关节，"
  f"完成了SOLIDWORKS三维建模，各关节驱动安全系数不低于{SAFE_FLOOR}，最大水平工作半径为{REACH} mm；", cite=False)
P(f"(2) 建立了D-H运动学模型并推导了五轴构型的几何法解析逆解，验证误差小于{sci(IK_ERR, 0)} m，平均求解耗时{IK_MS} ms；", cite=False)
P(f"(3) 在MATLAB中完成了货箱抓取、旋转对正与放置的搬运仿真，周期{f1(T_CYCLE)} s，各关节运动平稳且不超限，五次多项式消除了三次多项式起止时刻的加速度突变，"
  f"归一化可操作度最小值为{f2(MAN_MIN)}，肩关节最大需求转矩为{f2(float(DRV[1]['tau_need_Nm']))} N·m，减速器回差引起的末端平均定位误差为{f2(float(E_MEAN))} mm，由于连杆质量为估算值且尚未制作样机，以上结果还需实物验证；", cite=False)
P(f"(4) 设计了基于STM32F407的控制系统，软件在环测试中控制程序的关节指令与MATLAB轨迹最大偏差为{max(CMD_ERR):.4f}°，各轴最大脉冲频率不超过{max(F_STM):.2f} kHz。", cite=False)

# ============================================================ 参考文献 ====
P("参  考  文  献", size=10.5, bold=True, indent=False, ls=None, sb=8, sa=4, align=WD_ALIGN_PARAGRAPH.CENTER, cite=False)
d.paragraphs[-1].paragraph_format.keep_with_next = True      # 标题与文献表不分开
REFS = [
    ["CRAIG J J. Introduction to robotics：mechanics and control[M]. 4th ed. New York：Pearson，2018."],
    ["蔡自兴，谢斌. 机器人学[M]. 4版. 北京：清华大学出版社，2022.",
     "CAI Zixing，XIE Bin. Robotics[M]. 4th ed. Beijing：Tsinghua University Press，2022."],
    ["徐尤南，刘志强，陈洁. 基于粒子群算法的码垛机器人时间轨迹优化研究[J]. 华东交通大学学报，2021，38(3)：75-81.",
     "XU Younan，LIU Zhiqiang，CHEN Jie. Time trajectory optimization of palletizing robot based on particle swarm optimization[J]. "
     "Journal of East China Jiaotong University，2021，38(3)：75-81."],
    ["汤兆平，孟鑫，孙剑萍，等. 基于改进鲸鱼优化算法的码垛机器人时间最优轨迹规划[J]. 科学技术与工程，2024，24(14)：5882-5891.",
     "TANG Zhaoping，MENG Xin，SUN Jianping，et al. Time optimal trajectory planning of palletizing robot based on improved whale "
     "optimization algorithm[J]. Science Technology and Engineering，2024，24(14)：5882-5891."],
    ["徐志祥，卢保良，杨傲，等. 基于傅里叶级数展开的码垛机器人轨迹规划[J]. 轻工机械，2024，42(3)：29-36.",
     "XU Zhixiang，LU Baoliang，YANG Ao，et al. Trajectory planning of palletizing robot based on Fourier series expansion[J]. "
     "Light Industry Machinery，2024，42(3)：29-36."],
    ["李学博，王展旭，邹玉静. 基于Matlab的码垛机械臂建模与仿真实验分析[J]. 计算机与数字工程，2024，52(10)：3179-3184.",
     "LI Xuebo，WANG Zhanxu，ZOU Yujing. Modeling and simulation experiment analysis of palletizing manipulator based on Matlab[J]. "
     "Computer & Digital Engineering，2024，52(10)：3179-3184."],
    ["戴小标，邓正午，祝豪，等. 书籍码垛机械臂运动规划方法研究[J]. 邵阳学院学报(自然科学版)，2024，21(2)：56-63.",
     "DAI Xiaobiao，DENG Zhengwu，ZHU Hao，et al. Research on the motion planning method of book palletizing mechanical arm[J]. "
     "Journal of Shaoyang University (Natural Science Edition)，2024，21(2)：56-63."],
    ["张晓艳，孙建桥，丁千. 五自由度机械臂的运动学分析及时滞控制[J]. 西安交通大学学报，2013，47(10)：103-108.",
     "ZHANG Xiaoyan，SUN Jianqiao，DING Qian. Kinematics analysis and time delayed control of a five-degree of freedom manipulator[J]. "
     "Journal of Xi'an Jiaotong University，2013，47(10)：103-108."],
    ["GUO Wanjin，LI Ruifeng，CAO Chuqing，et al. Kinematics analysis of a novel 5-DOF hybrid manipulator[J]. International Journal of "
     "Automation Technology，2015，9(6)：765-774."],
    ["SHIMIZU M. Analytical inverse kinematics for 5-DOF humanoid manipulator under arbitrarily specified unconstrained orientation "
     "of end-effector[J]. Robotica，2015，33(4)：747-767."],
    ["DENAVIT J，HARTENBERG R S. A kinematic notation for lower-pair mechanisms based on matrices[J]. Journal of Applied Mechanics，"
     "1955，22(2)：215-221."],
    ["SICILIANO B，SCIAVICCO L，VILLANI L，et al. Robotics：modelling，planning and control[M]. London：Springer，2009."],
    ["SPONG M W，HUTCHINSON S，VIDYASAGAR M. Robot modeling and control[M]. 2nd ed. Hoboken：Wiley，2020."],
    ["LYNCH K M，PARK F C. Modern robotics：mechanics，planning，and control[M]. Cambridge：Cambridge University Press，2017."],
    ["FLASH T，HOGAN N. The coordination of arm movements：an experimentally confirmed mathematical model[J]. "
     "Journal of Neuroscience，1985，5(7)：1688-1703."],
    ["CORKE P. Robotics，vision and control：fundamental algorithms in MATLAB[M]. 2nd ed. Cham：Springer，2017."],
]
for i, ref in enumerate(REFS, 1):
    for k, line in enumerate(ref):
        p = P(indent=False, ls=Pt(11.5), cite=False)
        pf = p.paragraph_format
        pf.left_indent = Cm(0.75); pf.first_line_indent = Cm(-0.75)
        pf.tab_stops.add_tab_stop(Cm(0.75))
        fill(p, (f"[{i}]" if k == 0 else "") + "\t" + line, size=8, cite=False)
p = P(indent=False, ls=Pt(12), sb=10, cite=False)
fill(p, "作者简介：", size=7.5, bold=True, cite=False)
fill(p, "【姓名】，【性别】，【出生年】年出生，无锡太湖学院【学院】【专业】专业学生。主要研究方向为机器人技术。", size=7.5, bold=False, cite=False)
p = P(indent=False, ls=Pt(12), cite=False)
fill(p, "E-mail：【邮箱】", size=7.5, cite=False)

# ============================================================ 收尾 ====
def norm_fonts(root):
    for rf in root.iter(qn("w:rFonts")):
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(a)) is not None:
                del rf.attrib[qn(a)]
        for a in ("w:ascii", "w:hAnsi", "w:cs"):
            if rf.get(qn(a)) not in ("Cambria Math", "Wingdings", "Symbol"):
                rf.set(qn(a), TNR)
        rf.set(qn("w:eastAsia"), SONG)


# ---- 页眉 (在全部分节建立之后填写, 各节的默认、偶数页、首页页眉都填) ----
def fill_headers():
    for s in d.sections:
        for hdr in (s.header, s.even_page_header, s.first_page_header):
            hdr.is_linked_to_previous = False
            for p in hdr.paragraphs[1:]:
                p._element.getparent().remove(p._element)
            for t in hdr.tables:
                t._element.getparent().remove(t._element)
            hp = hdr.paragraphs[0]
            for el in list(hp._element):
                if el.tag != qn("w:pPr"):
                    hp._element.remove(el)
            hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            fill(hp, "无锡太湖学院《机器人技术B》课程论文", size=9, cite=False)


fill_headers()
norm_fonts(d.element)
norm_fonts(d.styles.element)
for s in d.sections:
    for part in (s.header, s.even_page_header, s.first_page_header, s.footer, s.even_page_footer, s.first_page_footer):
        norm_fonts(part._element)
dd = d.styles.element.find(qn("w:docDefaults"))
rpr_def = dd.find(qn("w:rPrDefault")).find(qn("w:rPr"))
if rpr_def.find(qn("w:rFonts")) is None:
    rpr_def.insert(0, OxmlElement("w:rFonts"))
norm_fonts(rpr_def)
d.save(OUT)
print("saved", OUT, "| figures", FIGN[0], "tables", TABN[0], "equations", EQN[0], "refs", len(REFS))
print("abstract chars:", len(re.sub(r"\[/?(i|b|sub|sup)\]", "", ABS)))
