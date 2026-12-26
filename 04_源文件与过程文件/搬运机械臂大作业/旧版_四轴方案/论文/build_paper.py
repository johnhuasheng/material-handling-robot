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


# =====================================================================
#                              题 名 区
# =====================================================================
p = P("四自由度桌面搬运机械臂设计与运动控制仿真*", cn=HEI, size=22, indent=False, ls=None,
      sb=12, sa=6, align=WD_ALIGN_PARAGRAPH.CENTER)
P("×××", cn=FANG, size=14, indent=False, ls=None, sa=2, align=WD_ALIGN_PARAGRAPH.CENTER)
P("(无锡太湖学院 ××学院  江苏 无锡  ××××××)", size=9, indent=False, ls=None, sa=8,
  align=WD_ALIGN_PARAGRAPH.CENTER)

label_para("摘要：", (
    "针对轻载物料的桌面级搬运与码垛需求，设计一种以Arduino为控制核心的四自由度关节型搬运机械臂。"
    "在比较直角坐标型、平面关节型和空间关节型三类搬运机器人构型的基础上，确定“底座回转+肩、肘、腕三俯仰关节+舵机夹爪”的机构方案，"
    "连杆参数取 *d*_{1}=75 mm、*a*_{2}=*a*_{3}=120 mm、*a*_{4}=90 mm，并按水平伸展最不利工况完成舵机静力矩校核，各关节安全系数不低于2.0。"
    "采用标准D-H法建立运动学模型，推导正运动学方程及末端竖直向下约束下的几何法逆解，2 000组随机位形的正逆解闭环验证最大位置误差为1.2×10^{-13} mm；"
    "蒙特卡洛法求得最大水平工作半径为329.7 mm。轨迹规划采用“关节空间五次多项式转运+笛卡尔空间直线升降”的混合策略，"
    "单次搬运周期10 s，各关节最大角速度不超过75.3 (°)/s；与三次多项式相比，五次多项式消除了起止时刻约120 (°)/s^{2}的角加速度突变。"
    "设计了硬件电路与有限状态机控制程序，并在velxio平台完成3层码垛的软硬件联合仿真。误差分析表明，以脉宽指令代替角度指令，"
    "可使舵机量化引起的末端平均定位误差由1.52 mm降至0.15 mm。结果表明该方案结构简单、成本低、运动平稳，可为教学实验和轻载搬运应用提供参考。"))
label_para("关键词：", "搬运机器人；机械臂；D-H建模；逆运动学；五次多项式；轨迹规划；Arduino")
label_para("中图分类号：", "TP242", ls=Pt(14.5))

P("", indent=False, ls=Pt(8))
P("Design and Motion Control Simulation of a Four-DOF Desktop Transfer Manipulator",
  size=15, bold=True, indent=False, ls=None, sa=6, align=WD_ALIGN_PARAGRAPH.CENTER)
P("×××", size=12, indent=False, ls=None, sa=2, align=WD_ALIGN_PARAGRAPH.CENTER)
P("(School of ×××, Wuxi Taihu University, Wuxi ××××××, China)", size=10.5, indent=False,
  ls=None, sa=8, align=WD_ALIGN_PARAGRAPH.CENTER)
label_para("Abstract：", (
    "A four-degree-of-freedom (DOF) articulated transfer manipulator controlled by an Arduino board is designed for "
    "light-load desktop handling and palletizing. After the Cartesian, SCARA and articulated configurations of transfer robots "
    "are compared, a mechanism consisting of a rotating base, three pitch joints (shoulder, elbow and wrist) and a servo gripper is adopted. "
    "The link parameters are set to *d*_{1}=75 mm, *a*_{2}=*a*_{3}=120 mm and *a*_{4}=90 mm, and the static servo torques are checked under the "
    "fully stretched horizontal posture, giving a safety factor of no less than 2.0 for every joint. The kinematic model is established "
    "with the standard D-H convention, and a closed-form geometric inverse solution is derived under the constraint that the gripper points "
    "vertically downward. A forward-inverse closed-loop check over 2 000 random configurations gives a maximum position error of 1.2×10^{-13} mm, "
    "and a maximum horizontal reach of 329.7 mm is obtained by the Monte Carlo method. A hybrid trajectory strategy, in which quintic polynomials "
    "are used in joint space for transfer motions and straight lines are used in Cartesian space for approach and retreat, is applied. "
    "One handling cycle takes 10 s, and the joint angular velocities stay below 75.3 (°)/s. Compared with the cubic polynomial, the quintic "
    "polynomial removes an acceleration jump of about 120 (°)/s^{2} at the start and end of a segment. The hardware circuit and a finite-state-machine "
    "program are designed, and a three-layer palletizing task is verified in the velxio simulator. Error analysis shows that the mean end-effector "
    "error caused by servo quantization is reduced from 1.52 mm to 0.15 mm when pulse-width commands are used instead of angle commands."),
    label_cn=SONG, en=True)
label_para("Key words：", "transfer robot；manipulator；D-H modeling；inverse kinematics；quintic polynomial；trajectory planning；Arduino",
           label_cn=SONG, en=True)
# 第一节结束 (单栏) -> 连续分节, 后续双栏
last = d.paragraphs[-1]._element
pPr = last.get_or_add_pPr()
pPr.append(sect1)

# =====================================================================
#                               正  文
# =====================================================================
H1("0  前言")
P("搬运机器人是从事自动化搬运作业的工业机器人，其任务是利用末端执行器握持工件并将其从一个位置移送到另一个位置，"
  "广泛用于机床上下料、冲压生产线、物流仓储和码垛等场合[1-2]。自1960年Versatran和Unimate机器人首次用于搬运作业以来，"
  "搬运机器人已形成直角坐标型、平面关节型和空间关节型等主流构型，并向高速、高精度和智能化方向发展[2]。"
  "近年来，围绕码垛机器人的轨迹规划问题，国内学者开展了大量研究：徐尤南等[3]采用3-5-3次多项式插值并以粒子群算法求解时间最优轨迹；"
  "汤兆平等[4]利用改进鲸鱼优化算法缩短了多项式轨迹的运行时间；徐志祥等[5]提出基于傅里叶级数展开的码垛轨迹规划方法以减小冲击；"
  "李学博等[6]和戴小标等[7]分别借助MATLAB对码垛机械臂进行建模仿真，并比较了多项式与S形加减速曲线的平滑性。")
P("上述研究多面向大负载工业码垛机器人，而在教学实验、实验室样品转移和小件分拣等轻载场景中，以低成本舵机驱动的桌面机械臂更具实用价值。"
  "该类机械臂受舵机力矩、角度分辨率和单片机算力的限制，其构型参数、逆解算法和轨迹规划方法需要与硬件能力相匹配。"
  "为此，以3层码垛搬运任务为对象，设计一种四自由度桌面搬运机械臂：利用SOLIDWORKS完成三维结构建模，基于D-H法[8]建立运动学模型并给出解析逆解，"
  "采用五次多项式[9-12]完成轨迹规划，设计基于Arduino的硬件电路和状态机控制程序，并通过Python数值仿真与velxio单片机仿真对方案进行验证。")

H1("1  总体方案设计")
H2("1.1  作业任务与设计指标")
P("设定典型作业任务如下：边长30 mm、质量不超过100 g的立方体物块由传送带输送至取料点A，超声波传感器检测到来料后，"
  "机械臂将其抓取并转运至放料点B，按每层30 mm的高度依次码放3层。据此确定的主要设计指标见表1。")
TABLE("机械臂主要设计指标", [
    ["项目", "指标"],
    ["自由度", "4个旋转关节+1个夹爪"],
    ["额定负载/g", "100"],
    ["最大水平工作半径/mm", "≥300"],
    ["单次搬运周期/s", "≤10"],
    ["码垛层数", "3 (层高30 mm)"],
    ["控制器", "Arduino Uno (ATmega328P)"],
], [3.4, 3.8])
H2("1.2  构型选择")
P("文献[1-2]将搬运码垛机器人归纳为三种型式：直角坐标型结构刚度好、易于产品化，但占用空间大；平面关节型结构紧凑、占用空间最小，"
  "但受力条件差、竖直方向运动能力有限；空间关节型结构紧凑、机动性好，适合在有限桌面空间内完成多方位的取放动作。"
  "桌面搬运场景对空间占用和灵活性要求较高，而对负载能力要求较低，故选用空间关节型构型。"
  "为使末端在取放时保持竖直姿态，在“底座回转+肩、肘俯仰”的3自由度定位结构之后增加1个腕部俯仰关节，用于调整末端俯仰角，形成4自由度机械臂。")

H1("2  机械结构设计")
H2("2.1  机构组成与连杆参数")
P("利用SOLIDWORKS 2025建立的机械臂三维模型如图1所示，其爆炸视图如图2所示，对应的结构简图及D-H坐标系如图3所示。"
  "整机自下而上分为底座控制腔、回转部件、臂部和末端执行器四部分。底座控制腔由支脚、八边形底座外壳、带散热格栅的前面板和顶盖组成，"
  "内部分层安装电源管理板与Arduino主控板，兼作配重以提高机械臂伸展时的抗倾覆能力；顶盖上方依次为J1舵机座、交叉滚子轴承和回转盘，"
  "轴承承受臂部的倾覆力矩，使底座舵机只承担回转转矩。肩、肘、腕3个关节均采用模块化设计，由关节壳体、输出法兰和舵机本体组成，"
  "舵机经输出法兰用螺钉与连杆连接，便于拆装和更换。大臂采用双侧板夹持肘关节模块，小臂为单板结构，二者均开设腰形减重孔，"
  "在保证刚度的同时减小关节负载；末端为平行四连杆夹爪，两指平动开合，内侧配齿形防滑夹持垫。")
P("关节1驱动回转盘绕竖直轴回转，关节2~4分别驱动大臂、小臂和腕部在竖直平面内俯仰，夹爪由独立舵机驱动实现开合。连杆采用2 mm厚铝合金板加工，"
  "大臂与小臂长度相等，可使肘关节两侧载荷均衡并获得较对称的工作空间。综合桌面尺寸和舵机力矩，取底座高度 *d*_{1}=75 mm，大臂长 *a*_{2}=120 mm，"
  "小臂长 *a*_{3}=120 mm，腕部至夹爪中心点(TCP)距离 *a*_{4}=90 mm。")
FIGURE("fig_model3d.png", "机械臂三维模型(装配状态)", 7.6)
FIGURE("fig_explode.png", "机械臂三维模型爆炸视图", 7.8)
FIGURE("fig_structure.png", "机械臂结构简图与D-H坐标系", 6.4)
H2("2.2  舵机选型与静力矩校核")
P("舵机力矩由重力矩和惯性力矩组成。桌面机械臂运动速度较低，重力矩占主导，故以臂部完全水平伸展并夹持额定负载的位姿为最不利工况，"
  "对关节 *j* 计算所需静力矩")
EQ("M_j=g∑_k▒〖m_k l_(k,j)〗≤M_(r,j)/S_j")
P("式中，*m*_{k}为关节 *j* 外侧第 *k* 个构件(连杆、舵机、夹爪及负载)的质量；*l*_{k,j}为其质心到关节 *j* 的水平距离；*M*_{r,j}为舵机额定力矩；"
  "*S*_{j}为安全系数。取连杆质量35 g、30 g，夹爪组件45 g，负载100 g，校核结果见表2。底座关节主要克服惯性力矩，"
  "按臂部水平伸展时的转动惯量1.72×10^{-2} kg·m^{2}和轨迹最大角加速度137.9 (°)/s^{2}计算，所需力矩仅0.041 N·m。"
  "由表2可知，肩部关节受力最大，选用20 kgf·cm级的DS3218数字舵机，其余关节选用MG996R和MG90S，各关节安全系数均不低于2.0。")
TABLE("舵机静力矩校核结果", [
    ["关节", "舵机型号", "需求力矩/(N·m)", "额定力矩/(N·m)", "安全系数"],
    ["J1 底座", "MG996R", "0.041*", "1.08", "26.3"],
    ["J2 肩部", "DS3218", "0.619", "1.96", "3.17"],
    ["J3 肘部", "MG996R", "0.312", "1.08", "3.46"],
    ["J4 腕部", "MG90S", "0.108", "0.216", "2.00"],
], [1.25, 1.35, 1.7, 1.7, 1.35])
P("注：*为惯性力矩，其余为水平伸展工况下的静力矩；额定力矩为6 V供电时的堵转力矩。", size=7.5, indent=False, ls=None, sa=4)

H1("3  运动学建模")
H2("3.1  D-H参数与正运动学")
P("按标准D-H约定[8-9]在各关节建立坐标系(图3)，得到D-H参数如表3所示，其中关节角范围由舵机180°行程和安装零位决定。")
TABLE("机械臂D-H参数", [
    ["连杆 *i*", "*θ*_{i}", "*d*_{i}/mm", "*a*_{i}/mm", "*α*_{i}/(°)", "关节范围/(°)"],
    ["1", "*θ*_{1}", "75", "0", "90", "−90 ~ 90"],
    ["2", "*θ*_{2}", "0", "120", "0", "0 ~ 180"],
    ["3", "*θ*_{3}", "0", "120", "0", "−150 ~ 30"],
    ["4", "*θ*_{4}", "0", "90", "0", "−135 ~ 45"],
], [1.05, 0.9, 1.0, 1.0, 1.05, 1.9])
P("记 *c*_{i}=cos*θ*_{i}，*s*_{i}=sin*θ*_{i}，c*α*_{i}=cos*α*_{i}，s*α*_{i}=sin*α*_{i}，相邻连杆坐标系间的齐次变换矩阵为")
EQ("A_i=(■(c_i&-s_i cα_i&s_i sα_i&a_i c_i@s_i&c_i cα_i&-c_i sα_i&a_i s_i@0&sα_i&cα_i&d_i@0&0&0&1))")
P("末端位姿 ^{0}*T*_{4}=*A*_{1}*A*_{2}*A*_{3}*A*_{4}。记 *c*_{23}=cos(*θ*_{2}+*θ*_{3})，*s*_{23}=sin(*θ*_{2}+*θ*_{3})，其余类推，展开可得TCP位置与末端俯仰角")
EQ("█(p_x=c_1 (a_2 c_2+a_3 c_23+a_4 c_234 )@p_y=s_1 (a_2 c_2+a_3 c_23+a_4 c_234 )@p_z=d_1+a_2 s_2+a_3 s_23+a_4 s_234@φ=θ_2+θ_3+θ_4 )")
H2("3.2  几何法逆运动学")
P("4自由度机械臂只能实现3个位置分量和1个俯仰姿态的独立控制，因此逆解以(*p*_{x}, *p*_{y}, *p*_{z}, *φ*)为输入。"
  "搬运取放时要求夹爪竖直向下，取 *φ*=−90°。由式(3)可直接得到底座转角")
EQ("θ_1=\"atan2\"⁡(p_y,p_x)")
P("在臂部所在竖直平面内，先由末端位置减去腕部连杆得到腕心坐标")
EQ("█(r=√(p_x^2+p_y^2 )@r_w=r-a_4 cos φ@z_w=p_z-d_1-a_4 sin φ)")
P("腕心与肩关节、肘关节构成三角形，由余弦定理得")
EQ("θ_3=-arccos((r_w^2+z_w^2-a_2^2-a_3^2)/(2a_2 a_3 ))")
EQ("█(θ_2=β-γ@β=\"atan2\"⁡(z_w,r_w )@γ=\"atan2\"⁡(a_3 sin θ_3,a_2+a_3 cos θ_3 ))")
P("腕部转角则由俯仰约束直接得到：*θ*_{4}=*φ*−*θ*_{2}−*θ*_{3}。式(6)取负号对应“肘部向上”构型，可避免小臂与桌面干涉。当式(6)中反余弦函数自变量的绝对值大于1时目标点不可达，"
  "当求得关节角超出表3范围时判为超限，控制程序据此拒绝执行该指令。"
  "为验证逆解的正确性，在关节范围内随机生成2 000组肘部向上位形，经正解得到末端位姿后再代入逆解并重新正解，"
  "末端位置的最大误差为1.2×10^{-13} mm，仅为浮点舍入误差，说明式(4)~(7)正确。")
H2("3.3  工作空间分析")
P("采用蒙特卡洛法在关节范围内均匀采样30 000组关节角，由式(3)计算末端位置，得到工作空间点云(图4)。"
  "机械臂在俯视平面内的最大工作半径为329.7 mm，竖直方向覆盖−131.6~404.7 mm，取料点A(180, −90, 15) mm与放料点B(110, 150, 15) mm"
  "及其上方各层放置点均位于工作空间内部，且全程关节角不超限，满足表1指标。")
FIGURE("fig_workspace.png", "机械臂工作空间点云", 7.8)

H1("4  轨迹规划")
H2("4.1  五次多项式插值")
P("舵机驱动的机械臂若采用阶跃式角度指令，将引起较大冲击和抖动。为保证运动平稳，对每段运动采用五次多项式插值[9-12]。"
  "设某关节在时间 *T* 内由 *θ*_{0} 运动到 *θ*_{f}，且起止点速度、加速度均为零，令归一化时间 *τ*=*t*/*T*，则")
EQ("θ(t)=θ_0+(θ_f-θ_0 )(10τ^3-15τ^4+6τ^5 )")
EQ("█(θ̇(t)=(θ_f-θ_0)/T (30τ^2-60τ^3+30τ^4 )@θ̈(t)=(θ_f-θ_0)/T^2  (60τ-180τ^2+120τ^3 ))")
P("作为对比，满足起止速度为零的三次多项式 *θ*(*t*)=*θ*_{0}+(*θ*_{f}−*θ*_{0})(3*τ*^{2}−2*τ*^{3}) 在起止时刻的角加速度为6(*θ*_{f}−*θ*_{0})/*T*^{2}，"
  "与静止段相接时存在加速度阶跃，即理论上的无穷大冲击(jerk)。")
H2("4.2  搬运任务轨迹仿真")
P("一次搬运循环划分为9段：Home→A′(1.5 s)、A′→A(1.0 s)、夹紧(0.5 s)、A→A′(1.0 s)、A′→B′(2.0 s)、B′→B(1.0 s)、松开(0.5 s)、B→B′(1.0 s)、B′→Home(1.5 s)，"
  "其中A′、B′分别为A、B正上方60 mm处的过渡点。大范围转运段在关节空间插值，计算量小且不经过奇异位形；"
  "竖直升降段在笛卡尔空间沿直线插值，即")
EQ("p(t)=p_s+(p_e-p_s ) s(τ)")
P("式中，*p*_{s}、*p*_{e}为直线段起点和终点的位置矢量，*s*(*τ*)取与式(8)相同的五次时间律，每个插补点在线调用式(4)~(7)求逆解，保证夹爪竖直进出物块，避免碰撞相邻物料。"
  "仿真得到的末端空间路径如图5所示，各关节角、角速度和角加速度曲线如图6所示。单次搬运周期为10 s，"
  "关节1~4的最大角速度分别为75.3、53.3、54.3、45.8 (°)/s，最大角加速度为155.9 (°)/s^{2}，均远低于舵机空载转速(约300 (°)/s)；"
  "各段衔接处速度和加速度连续，全程关节角均在限位范围内。")
FIGURE("fig_path3d.png", "搬运任务末端空间路径", 6.6)
FIGURE("fig_joint_traj.png", "关节角、角速度与角加速度曲线", 7.4)
H2("4.3  三次与五次多项式对比")
P("以转运段(A′→B′，*T*=2 s)的底座关节为例，比较两种插值的角速度与角加速度，结果如图7所示。"
  "三次多项式在起止时刻的角加速度由0突变为±120.5 (°)/s^{2}，会激发舵机齿轮间隙和连杆弹性引起的抖动；"
  "五次多项式的角加速度从零连续过渡，峰值为115.9 (°)/s^{2}，与三次多项式相当，代价仅是峰值角速度略高。"
  "可见在不增加运动时间的前提下，五次多项式能明显改善运动平稳性，更适合刚度较低的舵机机械臂。")
FIGURE("fig_cubic_vs_quintic.png", "三次与五次多项式插值对比", 7.4)

H1("5  硬件电路与控制程序设计")
H2("5.1  硬件电路")
P("控制系统硬件框图如图8所示。主控选用Arduino Uno，其ATmega328P单片机工作频率16 MHz，可满足100 Hz插补周期内的浮点逆解计算。"
  "5路舵机信号分别接D3、D5、D6、D9、D10，利用Servo库以定时器1产生50 Hz PWM信号；HC-SR04超声波传感器的Trig、Echo分别接D7、D8，"
  "用于检测取料点是否有物料；启停按键接外部中断引脚D2并启用内部上拉；D13驱动运行指示灯；USB串口用于向上位机报告运行状态。"
  "5个舵机满载电流可达数安培，若由开发板供电会导致电压跌落和单片机复位，因此舵机由6 V/5 A开关电源经独立母线供电，"
  "母线并联1 000 μF电解电容吸收电流冲击，电源地与控制板地相连以保证PWM信号参考电平一致。")
FIGURE("fig_hardware.png", "控制系统硬件框图", 7.8)
H2("5.2  控制程序")
P("控制程序采用有限状态机结构(图9)，依次包括待机(IDLE)、等待来料(WAIT_PART)、抓取(PICK)、转运(TRANSFER)、放置(PLACE)、复位(RETURN_HOME)和完成(DONE)7个状态。"
  "程序启动后各舵机回到Home位姿(*θ*=[0°, 90°, −90°, −90°])；按键中断翻转运行标志，进入等待来料状态后每50 ms测距一次，距离小于60 mm即判定来料；"
  "随后按第4节所述方法完成抓取与码放，放料点高度按已码层数 *n* 自动增加30 mm，码满3层后停止并上报完成信息。"
  "关节角到舵机指令的映射为舵机角 *θ*_{s}=*θ*+*θ*_{off}，其中零位补偿 *θ*_{off}=[90°, 0°, 150°, 135°]；"
  "为提高分辨率，不使用Servo.write()的整数角度接口，而按下式直接写入脉宽")
EQ("u=544+(θ_s/180)(2400-544)  μs")
P("由于Servo库的脉宽分辨率为1 μs，对应角度分辨率约为0.097°，比整数角度指令提高约10倍。编译后程序占用Flash 9 158 B(28%)、SRAM 361 B(17%)，资源占用较低。")
FIGURE("fig_flowchart.png", "控制程序流程图", 7.8)
H2("5.3  velxio联合仿真")
P("在velxio网页仿真平台中搭建与图8一致的电路：Arduino Uno、5个舵机、HC-SR04超声波模块和按键，舵机电源与信号线按实际接法连接，"
  "并将控制程序编译下载至虚拟单片机运行，仿真界面如图10所示。将超声波模块的测量距离设为2 cm以模拟来料，按下按键后，"
  "串口依次输出IDLE→WAIT_PART→PICK→TRANSFER→PLACE→RETURN_HOME的状态序列，各舵机摇臂按插补指令连续转动；"
  "层数 *n* 由0递增至3后输出“码垛完成”并停止，与设计的工作流程一致，验证了硬件接线和控制逻辑的正确性。")
FIGURE("fig_velxio.png", "velxio平台3层码垛联合仿真", 7.6)

H1("6  定位误差分析")
P("舵机的角度分辨率是影响末端定位精度的主要因素之一。由微分运动关系，末端位置误差 δ*p* 与关节角误差 δ*θ* 满足")
EQ("δp=J(θ)δθ")
P("式中，*J*(*θ*)为速度雅可比矩阵，臂部伸展越远，其元素越大，误差放大越明显。为定量评估量化误差，在关节范围内随机抽取20 000个位于桌面以上的位形，"
  "对各关节施加均匀分布于±0.5个量化步长内的角度误差，计算末端位置误差的分布，结果如图11所示。"
  "采用Servo.write()整数角度指令(量化步长1°)时，末端平均误差为1.52 mm，95%分位数为3.24 mm，最大值为5.20 mm；"
  "改用脉宽指令(量化步长0.097°)后，平均误差降为0.15 mm，最大值为0.54 mm，误差约降低一个数量级。"
  "对于边长30 mm的物块，后者已能满足抓取和码放的对中要求。实际系统中舵机死区、齿轮间隙和连杆变形还会引入附加误差，"
  "可通过零位标定和末端视觉反馈进一步补偿。")
FIGURE("fig_error_hist.png", "舵机量化引起的末端定位误差分布", 7.4)

H1("7  结论")
P("(1) 针对桌面轻载搬运与码垛任务，设计了由底座回转和肩、肘、腕3个俯仰关节组成的四自由度关节型机械臂，"
  "确定了连杆参数，建立了SOLIDWORKS三维模型并完成舵机静力矩校核，各关节安全系数不低于2.0，最大水平工作半径达329.7 mm。")
P("(2) 基于标准D-H法建立了运动学模型，推导了末端竖直向下约束下的几何法闭式逆解，"
  "2 000组随机位形的正逆解闭环误差仅为1.2×10^{-13} mm，计算量小，适合在8位单片机上实时求解。")
P("(3) 采用“关节空间五次多项式转运+笛卡尔空间直线升降”的混合轨迹规划方法，单次搬运周期为10 s，"
  "消除了三次多项式起止时刻约120 (°)/s^{2}的加速度突变，同时保证了夹爪竖直进出物料。")
P("(4) 设计了基于Arduino Uno的硬件电路与有限状态机控制程序，在velxio平台上完成了3层码垛联合仿真；"
  "以脉宽指令替代角度指令可使末端平均定位误差由1.52 mm降至0.15 mm。")
P("本文工作以仿真验证为主，后续将制作实物样机，测试实际重复定位精度，并引入视觉识别实现物料位置自适应抓取。")

# =====================================================================
#                              参考文献
# =====================================================================
P("参  考  文  献", cn=HEI, size=10.5, indent=False, ls=None, sb=8, sa=4, align=WD_ALIGN_PARAGRAPH.CENTER)
REFS = [
    ["CRAIG J J. Introduction to robotics: mechanics and control[M]. 4th ed. New York: Pearson, 2018."],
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
    ["DENAVIT J，HARTENBERG R S. A kinematic notation for lower-pair mechanisms based on matrices[J]. Journal of Applied Mechanics，"
     "1955，22(2)：215-221."],
    ["SICILIANO B，SCIAVICCO L，VILLANI L，et al. Robotics: modelling，planning and control[M]. London：Springer，2009."],
    ["SPONG M W，HUTCHINSON S，VIDYASAGAR M. Robot modeling and control[M]. 2nd ed. Hoboken：Wiley，2020."],
    ["LYNCH K M，PARK F C. Modern robotics: mechanics，planning，and control[M]. Cambridge：Cambridge University Press，2017."],
    ["FLASH T，HOGAN N. The coordination of arm movements: an experimentally confirmed mathematical model[J]. "
     "Journal of Neuroscience，1985，5(7)：1688-1703."],
]
for i, ref in enumerate(REFS, 1):
    for k, line in enumerate(ref):
        tag = f"[{i}]" if k == 0 else ""
        p = P(indent=False, ls=Pt(11.5), sa=0)
        pf = p.paragraph_format
        pf.left_indent = Cm(0.75); pf.first_line_indent = Cm(-0.75)
        pf.tab_stops.add_tab_stop(Cm(0.75))
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(f"{tag}\t{line}"); set_font(r, size=8)

P("", indent=False, ls=Pt(8))
p = P(indent=False, ls=None)
r = p.add_run("作者简介："); set_font(r, HEI, size=7.5)
r = p.add_run("×××，××××年出生，无锡太湖学院××专业本科生。主要研究方向为机器人技术。"); set_font(r, size=7.5)
p = P(indent=False, ls=None)
r = p.add_run("E-mail：××××××"); set_font(r, size=7.5)

d.save(OUT)
print("saved", OUT, "equations:", EQN[0], "figures:", FIGN[0], "tables:", TABN[0])
