# -*- coding: utf-8 -*-
# 五轴搬运机械臂论文正文 (由 build_paper5.py 与 _paper_helpers.py 拼接执行)

# =====================================================================
#                              题 名 区
# =====================================================================
P("基于STM32的五轴搬运机械臂设计与仿真*", cn=HEI, size=22, indent=False, ls=None,
  sb=12, sa=6, align=WD_ALIGN_PARAGRAPH.CENTER)
P("×××", cn=FANG, size=14, indent=False, ls=None, sa=2, align=WD_ALIGN_PARAGRAPH.CENTER)
P("(无锡太湖学院 ××学院  江苏 无锡  ××××××)", size=9, indent=False, ls=None, sa=8,
  align=WD_ALIGN_PARAGRAPH.CENTER)
label_para("摘要：", (
    "针对小件货物的桌面级搬运需求，设计一种基于STM32的五轴关节型搬运机械臂。机械臂由底座回转、肩、肘、腕俯仰及腕部回转5个关节和舵机驱动的平行四连杆夹爪组成，"
    "各关节采用闭环步进电机配合行星减速器、谐波减速器或同步带的模块化传动方案，并利用SOLIDWORKS完成三维结构建模。采用标准D-H法建立运动学模型，"
    "推导五轴构型的几何法解析逆解，2 000组随机位形的验证误差小于3×10^{-16} m，单次求解耗时0.012 ms，约为数值迭代解的千分之一；蒙特卡洛法求得最大水平工作半径为509.5 mm。"
    "将三维模型导入MATLAB Robotics System Toolbox建立刚体树，以抓取偏转30°的0.5 kg货箱并旋转对正放置到托盘上为任务，"
    "采用“关节空间五次多项式转运+笛卡尔空间直线升降”的轨迹规划方法，完成了12.5 s搬运过程的运动学、逆动力学与可操作度仿真。"
    "结果表明，各关节运动平稳且全程不超限，归一化可操作度不低于0.31，肩关节最大驱动力矩为8.42 N·m，各关节驱动安全系数不低于2.1，最大步进脉冲频率为19.43 kHz；"
    "减速器回差引起的末端平均定位误差为0.47 mm。在此基础上设计了STM32F407控制系统硬件与有限状态机控制程序，可为同类搬运机械臂的设计提供参考。"))
label_para("关键词：", "搬运机器人；五轴机械臂；STM32；逆运动学；轨迹规划；MATLAB仿真")
label_para("中图分类号：", "TP242", ls=Pt(14.5))
P("", indent=False, ls=Pt(8))
P("Design and Simulation of a Five-axis Transfer Manipulator Based on STM32",
  size=15, bold=True, indent=False, ls=None, sa=6, align=WD_ALIGN_PARAGRAPH.CENTER)
P("×××", size=12, indent=False, ls=None, sa=2, align=WD_ALIGN_PARAGRAPH.CENTER)
P("(School of ×××, Wuxi Taihu University, Wuxi ××××××, China)", size=10.5, indent=False,
  ls=None, sa=8, align=WD_ALIGN_PARAGRAPH.CENTER)
label_para("Abstract：", (
    "A five-axis articulated transfer manipulator based on STM32 is designed for desktop handling of small goods. The manipulator consists of "
    "base rotation, shoulder, elbow and wrist pitch, and wrist roll joints together with a servo-driven parallel-linkage gripper. Each joint is "
    "driven by a closed-loop stepper motor combined with a planetary reducer, a harmonic reducer or a timing belt, and the three-dimensional "
    "structure is modeled in SOLIDWORKS. The kinematic model is established with the standard D-H convention and a closed-form geometric inverse "
    "solution is derived for the five-axis configuration. Verification over 2 000 random configurations gives errors below 3×10^{-16} m, and one "
    "solution takes 0.012 ms, about one thousandth of the time of a numerical iterative solver. A maximum horizontal reach of 509.5 mm is obtained "
    "by the Monte Carlo method. The CAD model is imported into the MATLAB Robotics System Toolbox as a rigid body tree. Taking the task of picking a "
    "0.5 kg box rotated by 30°, rotating it into alignment and placing it on a pallet, a trajectory combining quintic polynomials in joint space with "
    "straight lines in Cartesian space is planned, and a 12.5 s kinematic, inverse-dynamic and manipulability simulation is carried out. The results show that all "
    "joints move smoothly within their limits, the normalized manipulability stays above 0.31, the maximum shoulder torque is 8.42 N·m, the drive safety factors are no less than 2.1, and the highest "
    "step frequency is 19.43 kHz. The mean end-effector error caused by reducer backlash is 0.47 mm. The STM32F407 control hardware and a "
    "finite-state-machine program are then designed."), label_cn=SONG, en=True)
label_para("Key words：", "transfer robot；five-axis manipulator；STM32；inverse kinematics；trajectory planning；MATLAB simulation",
           label_cn=SONG, en=True)
last = d.paragraphs[-1]._element
last.get_or_add_pPr().append(sect1)

# =====================================================================
#                               正  文
# =====================================================================
H1("0  前言")
P("搬运机器人是从事自动化搬运作业的工业机器人，其任务是利用末端执行器握持工件并将其从一个位置移送到另一个位置，"
  "广泛用于机床上下料、物流仓储和码垛等场合[1-2]。自1960年Versatran和Unimate机器人首次用于搬运作业以来，搬运机器人已形成直角坐标型、"
  "平面关节型和空间关节型等主流构型[2]。围绕搬运码垛机器人的轨迹规划，国内学者开展了大量研究：徐尤南等[3]采用3-5-3次多项式插值并以粒子群算法求解时间最优轨迹；"
  "汤兆平等[4]利用改进鲸鱼优化算法缩短了多项式轨迹的运行时间；徐志祥等[5]提出基于傅里叶级数展开的码垛轨迹规划方法以减小冲击；"
  "李学博等[6]和戴小标等[7]分别借助MATLAB对码垛机械臂进行建模仿真，比较了多项式与S形加减速曲线的平滑性。")
P("上述研究多面向四轴码垛机器人，末端姿态仅能绕竖直轴变化，难以在抓取时适应货物的任意偏转。在教学实验、小件分拣等轻载场景中，"
  "以闭环步进电机驱动的桌面五轴机械臂成本低、定位可靠，并可借助腕部回转关节使货物在搬运过程中旋转对正。针对五自由度机械臂，张晓艳等[8]提出了运算量小的运动学解算方法并设计了时滞控制器，"
  "GUO等[9]完成了一种新型五自由度混联机械臂的运动学分析，SHIMIZU[10]推导了末端姿态任意给定时五自由度机械臂的解析逆解，表明五轴构型能够兼顾结构简单与逆解实时性。"
  "为此，以货箱的抓取、旋转对正与放置为任务，设计一种基于STM32的五轴搬运机械臂：利用SOLIDWORKS完成模块化三维结构设计，基于D-H法[11-12]建立运动学模型并推导解析逆解，"
  "采用五次多项式[13-15]规划搬运轨迹，在MATLAB Robotics System Toolbox[16]中完成逆动力学、可操作度与搬运过程仿真，并据此完成驱动选型与STM32控制系统设计。")

H1("1  总体方案设计")
H2("1.1  作业任务与设计指标")
P("设定典型作业任务为：边长50 mm、质量0.5 kg的货箱放置在取货点A，其边线相对基座坐标系偏转30°；机械臂检测到来料后将其抓取、提升，"
  "转运过程中通过腕部回转使货箱对正托盘边线，最后放置到放货点B的托盘上。据此确定的主要设计指标见表1。")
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
P("文献[1-2]将搬运机器人归纳为直角坐标型、平面关节型和空间关节型三种型式。其中空间关节型结构紧凑、机动性好，适合在有限桌面空间内完成多方位的取放动作，故选用之。"
  "由底座回转与肩、肘俯仰组成的3自由度结构可确定末端位置，再增加腕部俯仰关节保证夹爪竖直进出货物，增加腕部回转关节使夹爪与货箱边线对齐，"
  "形成“RPPP-R”型五轴机械臂。与六轴机械臂相比，五轴构型省去一个腕部关节，结构更简单，且可存在解析逆解，满足自上而下取放类搬运任务的需要。")

H1("2  机械结构设计")
H2("2.1  整机结构")
P("利用SOLIDWORKS 2025建立的机械臂三维模型如图1所示，其爆炸视图如图2所示。整机自下而上分为底座控制腔、回转部件、臂部和末端执行器四部分。"
  "底座控制腔由支脚、八边形底座外壳、带散热格栅的前面板和顶盖组成，内部分层安装电源管理板、步进电机驱动板和STM32主控板，兼作配重以提高机械臂伸展时的抗倾覆能力，"
  "顶盖上设有急停按钮与状态指示灯；其上方依次为J1回转立柱、交叉滚子轴承和回转盘，轴承承受臂部的倾覆力矩，使底座电机只承担回转转矩。")
P("肩、肘、腕关节均采用由回转体关节壳体、减速器、轴承端盖、阶梯输出法兰和闭环步进电机组成的模块化设计，便于拆装和更换；壳体外圈设密封槽和绿色装饰环，"
  "步进电机按实际外形建模为带倒角的方形机身、后端编码器罩和接线盒，各零件棱边均作圆角处理。肩关节负载最大，采用57步进电机与谐波减速器；"
  "肘关节电机安装在大臂根部，经同步带驱动肘关节，以减小臂部转动惯量；大臂采用双侧板夹持肘关节模块，小臂为单板结构，二者均开设腰形减重孔；"
  "腕部回转模块沿夹爪接近方向布置，末端为舵机驱动的平行四连杆夹爪，两指平动开合，内侧配齿形防滑夹持垫。")
FIGURE("fig_model3d.png", "机械臂三维模型(装配状态)", 7.6)
FIGURE("fig_explode.png", "机械臂三维模型爆炸视图", 7.8)
H2("2.2  关节驱动方案与校核")
P("各关节驱动方案见表2。闭环步进电机内置编码器，兼具步进电机开环控制简单和伺服电机不丢步的优点。关节可用输出力矩按下式估算")
EQ("T_(out,i)=0.6 T_(m,i) i_i η_i")
P("式中，*T*_{m,i}为电机保持转矩，*i*_{i}为总减速比，*η*_{i}为传动效率，系数0.6考虑步进电机矩频特性下降的影响。"
  "需求力矩取第4节逆动力学仿真得到的轨迹峰值与“臂部水平伸展并夹持货箱”这一最不利静态工况两者中的较大值。由表2可知，"
  "各关节安全系数均不低于2.1；腕部回转关节的负载仅为夹爪与货箱绕自身轴线的惯性力矩，裕量很大。")
TABLE("关节驱动方案与力矩校核", [
    ["关节", "闭环步进电机", "传动(减速比)", "输出力矩/(N·m)", "需求力矩/(N·m)", "安全系数"],
    ["J1", "42", "行星(10)", "2.97", "0.33", "8.9"],
    ["J2", "57", "谐波(50)", "27.00", "8.42", "3.2"],
    ["J3", "42", "带+行星(30)", "8.41", "4.10", "2.1"],
    ["J4", "42", "行星(10)", "2.16", "1.01", "2.1"],
    ["J5", "42短体", "行星(5)", "0.67", "<0.01", ">50"],
], [0.7, 1.3, 1.6, 1.4, 1.4, 1.05])

H1("3  运动学建模")
H2("3.1  D-H参数与正运动学")
P("按标准D-H约定[11-12]在各关节建立坐标系，如图3所示，D-H参数见表3。其中关节4的D-H转角含+90°偏置，使关节角全为零时臂部水平伸直、夹爪沿*x*_{0}方向；"
  "末端坐标系原点取在夹爪中心点(TCP)，*z*_{5}轴为夹爪接近方向。")
TABLE("机械臂D-H参数", [
    ["连杆 *i*", "*a*_{i}/mm", "*α*_{i}/(°)", "*d*_{i}/mm", "*θ*_{i}偏置/(°)", "关节范围/(°)"],
    ["1", "0", "90", "150", "0", "−170 ~ 170"],
    ["2", "200", "0", "0", "0", "0 ~ 180"],
    ["3", "180", "0", "0", "0", "−160 ~ 20"],
    ["4", "0", "90", "0", "90", "−135 ~ 135"],
    ["5", "0", "0", "130", "0", "−180 ~ 180"],
], [1.0, 1.0, 1.0, 1.0, 1.25, 1.75])
FIGURE("m_dh_frames.png", "机械臂D-H坐标系", 7.0)
P("记 *c*_{i}=cos*θ*_{i}，*s*_{i}=sin*θ*_{i}，c*α*_{i}=cos*α*_{i}，s*α*_{i}=sin*α*_{i}，相邻连杆坐标系间的齐次变换矩阵为")
EQ("A_i=(■(c_i&-s_i cα_i&s_i sα_i&a_i c_i@s_i&c_i cα_i&-c_i sα_i&a_i s_i@0&sα_i&cα_i&d_i@0&0&0&1))")
P("末端位姿 ^{0}*T*_{5}=*A*_{1}*A*_{2}*A*_{3}*A*_{4}*A*_{5}。记 *c*_{23}=cos(*θ*_{2}+*θ*_{3})，*φ*=*θ*_{2}+*θ*_{3}+*θ*_{4}为夹爪俯仰角，展开可得TCP位置")
EQ("█(r=a_2 c_2+a_3 c_23+d_5 cos φ@p_x=c_1 r,  p_y=s_1 r@p_z=d_1+a_2 s_2+a_3 s_23+d_5 sin φ)")
P("同时，*θ*_{5}只改变夹爪绕接近轴的转角而不影响TCP位置，这正是五轴构型可以分离求解的基础。")
H2("3.2  几何法解析逆解")
P("由于五轴机械臂只有5个自由度，可达目标位姿要求夹爪接近方向 *a* 位于过基座轴线的竖直平面内。给定目标位姿(*p*, *R*)，先由TCP沿接近方向回退得到腕心 *p*_{w}=*p*−*d*_{5}*a*，则")
EQ("█(θ_1=\"atan2\"⁡(p_(wy),p_(wx))@φ=\"atan2\"⁡(a_z,a_x c_1+a_y s_1))")
EQ("█(r_w=p_(wx) c_1+p_(wy) s_1@z_w=p_(wz)-d_1 )")
P("腕心与肩关节、肘关节构成三角形，由余弦定理得")
EQ("θ_3=-arccos((r_w^2+z_w^2-a_2^2-a_3^2)/(2a_2 a_3 ))")
EQ("█(θ_2=\"atan2\"⁡(z_w,r_w )-\"atan2\"⁡(a_3 s_3,a_2+a_3 c_3 )@θ_4=φ-θ_2-θ_3 )")
P("最后由前4个关节确定 ^{0}*R*_{4}，计算剩余旋转 ^{4}*R*_{5}=(^{0}*R*_{4})^{T}*R*，得腕部回转角")
EQ("θ_5=\"atan2\"⁡(r_21,r_11)")
P("式中，*s*_{3}=sin*θ*_{3}，*c*_{3}=cos*θ*_{3}；*r*_{11}、*r*_{21}为 ^{4}*R*_{5}的元素。式(6)取负号对应“肘部向上”构型，可避免小臂与桌面干涉；当反余弦自变量绝对值大于1或关节角超出表3范围时判为不可达。"
  "在关节范围内随机生成2 000组肘部向上、腕心位于基座前方的位形，经正解得到末端位姿后代入式(4)~(8)求逆解并重新正解，位置误差最大为2.6×10^{-16} m，"
  "姿态矩阵误差最大为2.5×10^{-15}，说明解析解正确；其平均耗时0.012 ms，而MATLAB inverseKinematics数值迭代求解器平均耗时11.64 ms，"
  "解析解的效率约为其1 000倍，适合在单片机上实时计算。")
H2("3.3  工作空间分析")
P("采用蒙特卡洛法在关节范围内均匀采样30 000组关节角，由式(3)计算TCP位置，得到工作空间点云(图4)。机械臂最大水平工作半径为509.5 mm，"
  "竖直方向覆盖−158.2~659.8 mm，满足表1指标；取货点与放货点均位于工作空间内部，距边界留有足够裕量。")
FIGURE("m_workspace.png", "机械臂工作空间点云", 7.8)

H1("4  轨迹规划与MATLAB搬运仿真")
H2("4.1  五次多项式插值")
P("为避免步进电机启停冲击导致失步，对每段运动采用五次多项式插值[13-15]。设某关节在时间 *T* 内由 *θ*_{0}运动到 *θ*_{f}，起止速度、加速度均为零，令 *τ*=*t*/*T*，则")
EQ("θ(t)=θ_0+(θ_f-θ_0 )(10τ^3-15τ^4+6τ^5 )")
P("其角速度、角加速度在起止时刻均为零且全程连续，避免了三次多项式在段间衔接处的加速度阶跃。")
P("以转运段底座关节为例(转角110.3°，时间2.5 s)，三次多项式与五次多项式的对比如图5所示。三次多项式的峰值角速度较低，为66.2 (°)/s，"
  "但起止时刻角加速度由零突变为±105.9 (°)/s^{2}，加加速度为冲激，会对传动链产生冲击并易使步进电机失步；五次多项式的峰值角速度为82.7 (°)/s，"
  "最大角加速度101.9 (°)/s^{2}与三次多项式相当，且起止时刻角加速度为零、加加速度有界(最大423.5 (°)/s^{3})，运动更加平稳，故本文选用五次多项式。")
FIGURE("m_poly.png", "三次与五次多项式插值对比(转运段关节1)", 7.0)
H2("4.2  搬运任务设计")
P("取货点A=(280, −160, 25) mm，货箱偏转角30°；放货点B=(50, 300, 100) mm，托盘边线方向为90°；A′、B′分别为A、B正上方100 mm处的过渡点。"
  "一次搬运分为9段：Home→A′(2.0 s)、A′→A(1.2 s)、夹紧(0.6 s)、A→A′(1.2 s)、A′→B′(2.5 s)、B′→B(1.2 s)、松开(0.6 s)、B→B′(1.2 s)、B′→Home(2.0 s)。"
  "大范围转运段在关节空间按式(9)插值，计算量小且不经过奇异位形；竖直升降段在笛卡尔空间沿直线插值")
EQ("p(t)=p_s+(p_e-p_s ) s(τ)")
P("式中，*p*_{s}、*p*_{e}为直线段起点和终点，*s*(*τ*)取与式(9)相同的五次时间律；每个插补点在线调用解析逆解，保证夹爪竖直进出货物。由式(8)，A点夹爪回转角 *θ*_{5}=−59.7°，B点 *θ*_{5}=−9.5°，"
  "转运段中J5转过50.2°即可使货箱由30°转为与托盘对正。")
P("各任务关键点的位置及由解析逆解求得的关节角见表4，各点夹爪俯仰角 *φ*=*θ*_{2}+*θ*_{3}+*θ*_{4}均为−90°，即夹爪竖直向下，且全部关节角均在表3限位范围内。")
TABLE("任务关键点及其逆解", [
    ["关键点", "TCP位置/mm", "*θ*_{1}/(°)", "*θ*_{2}/(°)", "*θ*_{3}/(°)", "*θ*_{4}/(°)", "*θ*_{5}/(°)"],
    ["A", "(280, −160, 25)", "−29.7", "31.0", "−63.9", "−57.0", "−59.7"],
    ["A′", "(280, −160, 125)", "−29.7", "43.4", "−53.7", "−79.7", "−59.7"],
    ["B", "(50, 300, 100)", "80.5", "46.9", "−68.4", "−68.5", "−9.5"],
    ["B′", "(50, 300, 200)", "80.5", "51.0", "−43.2", "−97.8", "−9.5"],
], [1.05, 2.25, 0.78, 0.78, 0.78, 0.78, 0.78])
H2("4.3  运动仿真结果")
P("在MATLAB中由表3参数建立rigidBodyTree刚体树模型，将SOLIDWORKS各连杆模型在零位按材质分组导出为30个STL网格(共约22.5万个三角面片)，变换到对应连杆坐标系作为外形并按材质着色，"
  "自编正解与刚体树模型的位姿偏差为4.6×10^{-16}，二者一致。搬运过程的关键帧如图6所示，机械臂依次完成移至取货点上方、竖直下降夹紧、提升转运并旋转对正、"
  "竖直下降放置和返回初始位姿等动作，货箱在夹持阶段随夹爪运动，放下后保持在托盘上，整个过程无碰撞。")
FIGURE("m_keyframes.png", "MATLAB货物搬运仿真关键帧", 7.9)
P("为便于观察和演示，利用MATLAB的uicontrol控件与定时器开发了搬运仿真控制界面，如图7所示。界面左侧为三维场景，可用鼠标旋转、缩放视角；"
  "右上为运行控制区，设有开始/继续、暂停、停止、复位按钮和0.25~4倍速选择，其中停止用于结束本次搬运、使机械臂停在当前位置，复位则使机械臂回到初始位姿、货箱回到取货点；"
  "右下实时显示当前动作阶段、5个关节角、TCP坐标和货箱状态；底部进度条可拖动至任意时刻查看对应姿态。动画由定时器以30 ms周期驱动并按实际流逝时间推进，"
  "保证1倍速下与规划时间一致，播放过程中MATLAB命令行仍可正常使用。图7为转运阶段t=6.48 s时的界面，此时货箱处于夹持状态，J5正转动使货箱逐步对正托盘。")
FIGURE("fig_gui.png", "MATLAB搬运仿真控制界面", 7.9)
P("各关节角、角速度和角加速度曲线如图8所示。单次搬运周期为12.5 s，关节1~5的最大角速度分别为82.7、43.7、43.9、45.6、56.0 (°)/s，"
  "最大角加速度为142.2 (°)/s^{2}；各段衔接处速度和加速度连续，全程关节角均在限位范围内，直线段TCP偏离理想直线的最大值为1.3×10^{-13} mm。")
FIGURE("m_joint_traj.png", "关节角、角速度与角加速度曲线", 7.4)
H2("4.4  逆动力学分析")
P("为各连杆赋予质量与惯量参数(连杆1~5质量分别为1.00、0.60、0.75、0.35、0.30 kg)，夹持阶段将货箱质量并入末端连杆，"
  "利用inverseDynamics函数按牛顿-欧拉法求解关节驱动力矩")
EQ("τ=M(θ) θ̈+C(θ,θ̇) θ̇+G(θ)")
P("结果如图9所示。肩关节(J2)力矩最大，夹持货箱后由4.7 N·m跃升至6.5 N·m，肘关节(J3)约为3.1 N·m，其余关节力矩均小于0.4 N·m，"
  "说明桌面机械臂的驱动力矩以重力矩为主、惯性力矩较小。将其与水平伸展静态工况比较后用于表2的驱动校核。")
FIGURE("m_torque.png", "搬运过程关节驱动力矩", 7.4)
H2("4.5  可操作度分析")
P("为检验搬运轨迹是否远离奇异位形，由几何雅可比矩阵的线速度部分 *J*_{v}计算Yoshikawa可操作度")
EQ("w=√(det⁡(J_v J_v^T ))")
P("并以关节范围内5 000组随机位形中的最大值进行归一化，结果如图10所示。搬运过程中归一化可操作度最小值为0.31，出现在机械臂收拢的初始位姿处；"
  "取货、转运和放货阶段均保持在0.65~0.81之间，远离奇异位形，末端在各方向上均有良好的运动能力，从而保证直线升降段的逆解连续、关节速度不会突增。")
FIGURE("m_manip.png", "搬运过程归一化可操作度", 7.2)

H1("5  STM32控制系统设计")
H2("5.1  硬件设计")
P("控制系统硬件框图如图11所示。主控选用STM32F407VET6，其Cortex-M4内核主频168 MHz并带硬件浮点单元，可在10 ms插补周期内完成解析逆解。"
  "5个闭环步进驱动器的STEP信号分别由TIM1、TIM8、TIM2、TIM4、TIM5的比较输出产生，DIR与EN由PD0~PD5控制；夹爪舵机由TIM3产生50 Hz PWM信号；"
  "5个限位开关用于上电回零，光电传感器检测来料，急停按钮接外部中断。24 V开关电源直接为驱动器供电，经DC-DC降压为主控板与舵机提供5 V/3.3 V。")
FIGURE("fig_hardware.png", "控制系统硬件框图", 7.8)
P("步进电机为200步/转，驱动器设为16细分，关节 *i* 所需步进脉冲频率为")
EQ("f_i=(200×16×i_i)/(2π) |θ̇_i |")
P("将图8中各关节最大角速度代入，得J1~J5最大脉冲频率分别为7.35、19.43、11.70、4.05、2.49 kHz，均远低于闭环步进驱动器的输入脉冲频率上限(一般为200 kHz)；"
  "单个微步对应的关节分辨率为0.002 25°~0.022 5°。由于J2脉冲频率较高，采用定时器硬件比较输出产生脉冲，而不用软件翻转IO。")
H2("5.2  控制程序")
P("控制程序采用有限状态机结构(图12)。上电后各轴依次低速运动至限位开关完成回零并移至Home位姿；检测到来料后调用解析逆解求得A′、A、B′、B的关节角，"
  "按第4节方法完成抓取、转运和放置。每个10 ms插补周期内，程序根据五次多项式计算各轴目标步数 *n*_{i}，按 *n*_{i}/10 ms 设置对应定时器的脉冲频率，"
  "并在比较中断中计数，到达目标后停止输出；急停中断立即停止全部脉冲并禁用驱动器。程序中的逆解与插值算法与MATLAB仿真模型完全一致，"
  "可直接将仿真验证过的轨迹移植到控制器中。")
FIGURE("fig_flowchart.png", "控制程序流程图", 7.8)

H1("6  定位误差分析")
P("步进电机的微步分辨率很高，末端定位误差主要来自减速器回差。由微分运动关系 δ*p*=*J*(*θ*)δ*θ*，在关节范围内随机抽取20 000个位于桌面以上的位形，"
  "按行星减速器15′、谐波减速器1′、同步带加行星减速器18′的回差，对各关节施加均匀分布的角度误差，计算末端位置误差分布，结果如图13所示。"
  "末端平均误差为0.47 mm，95%分位数为0.89 mm，最大值为1.39 mm，满足表1提出的1.5 mm要求；在取货点附近平均误差为0.41 mm，"
  "对边长50 mm的货箱可以可靠对中。若需进一步提高精度，可将J1、J3的行星减速器更换为谐波减速器，或在闭环驱动器中加入回差补偿。")
FIGURE("m_error.png", "减速器回差引起的末端定位误差分布", 7.4)

H1("7  结论")
P("(1) 设计了由底座回转、肩肘腕俯仰与腕部回转组成的五轴搬运机械臂，采用闭环步进电机配合行星减速器、谐波减速器和同步带的模块化关节，"
  "完成了SOLIDWORKS三维建模，各关节驱动安全系数不低于2.1，最大水平工作半径为509.5 mm。")
P("(2) 建立了D-H运动学模型并推导了五轴构型的几何法解析逆解，验证误差小于3×10^{-16} m，求解效率约为数值迭代法的1 000倍。")
P("(3) 在MATLAB Robotics System Toolbox中导入三维模型完成了货箱抓取、旋转对正与放置的搬运仿真，周期12.5 s，各关节运动平稳、不超限，五次多项式消除了三次多项式起止时刻的加速度突变，搬运过程归一化可操作度不低于0.31，"
  "肩关节最大驱动力矩为8.42 N·m，减速器回差引起的末端平均定位误差为0.47 mm；并开发了具有启停、复位、调速和进度回放功能的仿真控制界面。")
P("(4) 设计了基于STM32F407的控制系统硬件与有限状态机控制程序，各轴最大脉冲频率不超过19.43 kHz，仿真算法可直接移植到控制器中。")
P("本文工作以仿真验证为主，后续将制作实物样机，测试实际重复定位精度，并引入视觉识别实现货物位置与姿态的自适应抓取。")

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
    ["张晓艳，孙建桥，丁千. 五自由度机械臂的运动学分析及时滞控制[J]. 西安交通大学学报，2013，47(10)：103-108.",
     "ZHANG Xiaoyan，SUN Jianqiao，DING Qian. Kinematics analysis and time delayed control of a five-degree of freedom manipulator[J]. "
     "Journal of Xi'an Jiaotong University，2013，47(10)：103-108."],
    ["GUO W，LI R，CAO C，et al. Kinematics analysis of a novel 5-DOF hybrid manipulator[J]. International Journal of Automation "
     "Technology，2015，9(6)：765-774."],
    ["SHIMIZU M. Analytical inverse kinematics for 5-DOF humanoid manipulator under arbitrarily specified unconstrained orientation "
     "of end-effector[J]. Robotica，2015，33(4)：747-767."],
    ["DENAVIT J，HARTENBERG R S. A kinematic notation for lower-pair mechanisms based on matrices[J]. Journal of Applied Mechanics，"
     "1955，22(2)：215-221."],
    ["SICILIANO B，SCIAVICCO L，VILLANI L，et al. Robotics: modelling，planning and control[M]. London：Springer，2009."],
    ["SPONG M W，HUTCHINSON S，VIDYASAGAR M. Robot modeling and control[M]. 2nd ed. Hoboken：Wiley，2020."],
    ["LYNCH K M，PARK F C. Modern robotics: mechanics，planning，and control[M]. Cambridge：Cambridge University Press，2017."],
    ["FLASH T，HOGAN N. The coordination of arm movements: an experimentally confirmed mathematical model[J]. "
     "Journal of Neuroscience，1985，5(7)：1688-1703."],
    ["CORKE P. Robotics，vision and control: fundamental algorithms in MATLAB[M]. 2nd ed. Cham：Springer，2017."],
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
