# -*- coding: utf-8 -*-
"""五轴 STM32 控制系统硬件框图与程序流程图 (黑白, 六号字); 坐标单位 cm"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "图片")
plt.rcParams.update({"font.family": ["Times New Roman", "SimSun"], "font.size": 6.3,
                     "savefig.dpi": 600, "axes.unicode_minus": False})
CM = 1 / 2.54
FS = 6.3


def canvas(w, h):
    fig = plt.figure(figsize=(w * CM, h * CM))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, lw=0.6, round_=False, fs=FS, ls="-"):
    style = "round,pad=0,rounding_size=0.2" if round_ else "square,pad=0"
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style, lw=lw, ec="k", fc="white", ls=ls))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, linespacing=1.2)


def diamond(ax, x, y, w, h, text):
    ax.add_patch(Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)], closed=True,
                         lw=0.6, ec="k", fc="white"))
    ax.text(x, y, text, ha="center", va="center", fontsize=FS, linespacing=1.15)


def arrow(ax, p0, p1, both=False):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", lw=0.5,
                                                      color="k", shrinkA=0, shrinkB=0, mutation_scale=5))


def line(ax, pts, ls="-"):
    xs, ys = zip(*pts); ax.plot(xs, ys, "k", ls=ls, lw=0.5)


def label(ax, x, y, s, ha="center", va="bottom", fs=5.6):
    ax.text(x, y, s, ha=ha, va=va, fontsize=fs)


# ======================= 硬件框图 (8 x 6.8 cm) =======================
fig, ax = canvas(8.0, 6.85)
LX, CX, RX = 1.05, 3.55, 6.4
box(ax, LX, 6.25, 1.9, 0.55, "24 V/10 A 开关电源")
box(ax, LX, 5.25, 1.9, 0.75, "电源管理板\nDC-DC 5 V/3.3 V")
box(ax, LX, 4.05, 1.9, 0.5, "急停按钮")
box(ax, LX, 3.25, 1.9, 0.5, "限位开关 ×5")
box(ax, LX, 2.45, 1.9, 0.5, "来料光电传感器")
box(ax, LX, 1.65, 1.9, 0.5, "状态指示灯")
box(ax, CX, 3.45, 1.9, 1.5, "STM32F407VET6\n主控板\n(168 MHz, FPU)", lw=0.9)
box(ax, CX, 6.25, 1.9, 0.55, "PC 上位机")
ys = [5.75, 4.95, 4.15, 3.35, 2.55]
for k, y in enumerate(ys):
    box(ax, RX, y, 2.3, 0.55, ["J1 驱动器+42 步进", "J2 驱动器+57 步进", "J3 驱动器+42 步进",
                               "J4 驱动器+42 步进", "J5 驱动器+42 步进"][k])
box(ax, RX, 1.6, 2.3, 0.55, "夹爪舵机 MG996R")
arrow(ax, (CX, 5.97), (CX, 4.2), both=True); label(ax, CX + 0.07, 5.0, "USART1\n(USB)", ha="left", va="center")
arrow(ax, (LX, 5.97), (LX, 5.63)); label(ax, LX + 0.07, 5.72, "24 V", ha="left", va="center")
arrow(ax, (2.0, 5.25), (CX - 0.4, 5.25)); line(ax, [(CX - 0.4, 5.25), (CX - 0.4, 4.2)])
arrow(ax, (CX - 0.4, 4.4), (CX - 0.4, 4.2)); label(ax, 2.72, 5.28, "5 V/3.3 V")
arrow(ax, (2.0, 4.05), (2.6, 3.95)); label(ax, 2.3, 4.05, "PB0")
arrow(ax, (2.0, 3.25), (2.6, 3.4)); label(ax, 2.3, 3.33, "PC0~4")
arrow(ax, (2.0, 2.45), (2.6, 2.95)); label(ax, 2.25, 2.72, "PC5")
arrow(ax, (2.6, 2.85), (2.0, 1.75)); label(ax, 2.62, 2.3, "PB1", ha="left")
# 控制信号总线
line(ax, [(4.5, 3.45), (4.85, 3.45)])
line(ax, [(4.85, ys[0]), (4.85, 1.6)])
for y in ys + [1.6]:
    arrow(ax, (4.85, y), (5.25, y))
label(ax, CX, 0.95, "STEP: TIM1/8/2/4/5   DIR、EN: PD0~PD5   舵机 PWM: TIM3(PA6)", fs=5.4)
# 24 V 动力母线
line(ax, [(LX, 6.525), (LX, 6.7), (7.85, 6.7), (7.85, ys[-1])])
for y in ys:
    arrow(ax, (7.85, y), (7.55, y))
label(ax, 6.4, 6.62, "24 V 动力母线", va="top", fs=5.6)
fig.savefig(os.path.join(FIG, "fig_hardware.png"), pad_inches=0.0)
plt.close(fig)

# ======================= 程序流程图 (8 x 8.6 cm) =======================
fig, ax = canvas(8.0, 8.6)
L, R, Wd, H = 2.15, 5.95, 3.3, 0.62
box(ax, L, 8.2, 1.6, 0.46, "开始", round_=True)
box(ax, L, 7.35, Wd, H, "系统初始化: 时钟、定时器、\n串口、外部中断")
box(ax, L, 6.35, Wd, H, "各轴依次低速回零\n(限位开关) 并移至 Home")
diamond(ax, L, 5.2, 2.6, 0.9, "来料检测\n(光电传感器)")
box(ax, L, 4.05, Wd, H, "解析逆解求 A′、A、B′、B\n关节角并检查限位")
box(ax, L, 3.0, Wd, H, "五次多项式关节插补\n运动至 A′")
box(ax, L, 1.95, Wd, H, "直线降至 A → 夹紧\n→ 直线升至 A′")
box(ax, R, 7.35, Wd, H, "关节插补转运至 B′\nJ5 同步旋转对正货箱")
box(ax, R, 6.35, Wd, H, "直线降至 B → 松开\n→ 直线升至 B′")
box(ax, R, 5.35, Wd, H, "关节插补返回 Home\n串口上报状态")
box(ax, R, 3.7, Wd, 1.0, "急停中断 (EXTI0):\n停止全部脉冲输出,\n禁用驱动器, 指示灯闪烁", ls="--")
arrow(ax, (L, 7.97), (L, 7.66)); arrow(ax, (L, 7.04), (L, 6.66)); arrow(ax, (L, 6.04), (L, 5.65))
arrow(ax, (L, 4.75), (L, 4.36)); label(ax, L + 0.08, 4.45, "有", ha="left")
arrow(ax, (L, 3.74), (L, 3.31)); arrow(ax, (L, 2.69), (L, 2.26))
line(ax, [(L - 1.3, 5.2), (0.3, 5.2), (0.3, 5.82)]); arrow(ax, (0.3, 5.82), (L - 0.02, 5.82))
label(ax, 0.4, 5.23, "无", ha="left")
line(ax, [(L, 1.64), (L, 1.3), (4.05, 1.3), (4.05, 7.95), (R, 7.95)]); arrow(ax, (R, 7.95), (R, 7.66))
arrow(ax, (R, 7.04), (R, 6.66)); arrow(ax, (R, 6.04), (R, 5.66))
line(ax, [(R, 5.04), (R, 4.6), (7.85, 4.6), (7.85, 0.75), (0.15, 0.75), (0.15, 5.82), (0.3, 5.82)])
label(ax, 6.9, 0.78, "循环下一件货物")
fig.savefig(os.path.join(FIG, "fig_flowchart.png"), pad_inches=0.0)
plt.close(fig)
print("ok")
