# -*- coding: utf-8 -*-
"""硬件系统框图 与 控制程序流程图 (黑白, 六号字); 坐标单位: cm"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "图片")
plt.rcParams.update({"font.family": ["Times New Roman", "SimSun"], "font.size": 6.5,
                     "savefig.dpi": 600, "axes.unicode_minus": False})
CM = 1 / 2.54
FS = 6.5


def canvas(w, h):
    fig = plt.figure(figsize=(w * CM, h * CM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, lw=0.6, round_=False, fs=FS):
    style = "round,pad=0,rounding_size=0.2" if round_ else "square,pad=0"
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style, lw=lw, ec="k", fc="white"))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, linespacing=1.2)


def diamond(ax, x, y, w, h, text):
    ax.add_patch(Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)],
                         closed=True, lw=0.6, ec="k", fc="white"))
    ax.text(x, y, text, ha="center", va="center", fontsize=FS, linespacing=1.15)


def arrow(ax, p0, p1, both=False):
    ax.annotate("", xy=p1, xytext=p0,
                arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", lw=0.5, color="k",
                                shrinkA=0, shrinkB=0, mutation_scale=5))


def line(ax, pts):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, "k-", lw=0.5)


def label(ax, x, y, s, ha="center", va="bottom", fs=6):
    ax.text(x, y, s, ha=ha, va=va, fontsize=fs)


# ======================= 硬件系统框图 (8 x 6 cm) =======================
fig, ax = canvas(8.0, 6.3)
# 左列
box(ax, 1.05, 5.45, 1.9, 0.6, "6 V/5 A 电源")
box(ax, 1.05, 3.75, 1.9, 0.6, "HC-SR04 测距")
box(ax, 1.05, 2.65, 1.9, 0.6, "启停按键")
box(ax, 1.05, 1.55, 1.9, 0.6, "运行指示 LED")
# 中间
box(ax, 3.55, 3.2, 1.9, 1.3, "Arduino Uno\nATmega328P", lw=0.9)
box(ax, 3.55, 5.45, 1.9, 0.6, "PC 上位机")
# 右列舵机
ys = [5.15, 4.2, 3.25, 2.3, 1.35]
names = ["J1 底座 MG996R", "J2 肩部 DS3218", "J3 肘部 MG996R", "J4 腕部 MG90S", "夹爪 MG90S"]
for y, n in zip(ys, names):
    box(ax, 6.35, y, 2.1, 0.6, n)
# USB
arrow(ax, (3.55, 5.15), (3.55, 3.85), both=True); label(ax, 3.62, 4.45, "USB 串口", ha="left", va="center")
# 传感器/按键/LED
arrow(ax, (2.0, 3.75), (2.6, 3.75), both=True); label(ax, 2.3, 3.78, "D7/D8")
arrow(ax, (2.0, 2.65), (2.6, 2.65)); label(ax, 2.3, 2.68, "D2")
line(ax, [(2.6, 2.75), (2.3, 2.75)]) if False else None
arrow(ax, (3.0, 2.55), (3.0, 1.55)); line(ax, [(3.0, 1.55), (2.0, 1.55)])
arrow(ax, (2.3, 1.55), (2.0, 1.55)); label(ax, 2.55, 1.58, "D13")
# PWM 总线
line(ax, [(4.5, 3.2), (4.85, 3.2)])
line(ax, [(4.85, ys[0]), (4.85, ys[-1])])
for y in ys:
    arrow(ax, (4.85, y), (5.3, y))
label(ax, 3.6, 0.75, "舵机 PWM 信号: D3/D5/D6/D9/D10", ha="center", va="center", fs=5.6)
# 动力母线 (右侧)
line(ax, [(1.05, 5.75), (1.05, 5.92), (7.75, 5.92), (7.75, ys[-1])])
for y in ys:
    arrow(ax, (7.75, y), (7.4, y))
label(ax, 4.4, 5.94, "6 V 舵机动力母线 (与控制板共地)", fs=5.8)
fig.savefig(os.path.join(FIG, "fig_hardware.png"), pad_inches=0.0)
plt.close(fig)

# ======================= 控制程序流程图 (8 x 8.4 cm) =======================
fig, ax = canvas(8.0, 8.4)
L, R, W, H = 2.15, 5.95, 3.3, 0.62
box(ax, L, 8.0, 1.6, 0.48, "开始", round_=True)
box(ax, L, 7.15, W, H, "初始化: 舵机回 Home,\n串口与中断, n = 0")
diamond(ax, L, 6.08, 2.4, 0.8, "按键启动?")
diamond(ax, L, 4.93, 2.6, 0.92, "来料检测\nd < 60 mm?")
box(ax, L, 3.8, W, H, "逆解求 A′、A、B′、B\n(B 点按层数 n 修正)")
box(ax, L, 2.8, W, H, "五次多项式关节插补\n运动至 A′")
box(ax, L, 1.8, W, H, "直线降至 A → 夹紧\n→ 直线升至 A′")
box(ax, R, 7.15, W, H, "五次多项式关节插补\n转运至 B′")
box(ax, R, 6.15, W, H, "直线降至 B → 松开\n→ 直线升至 B′")
box(ax, R, 5.15, W, H, "关节插补回 Home\nn = n + 1")
diamond(ax, R, 4.05, 2.2, 0.8, "n ≥ 3 ?")
box(ax, R, 2.95, W, H, "码垛完成\n串口上报状态")
box(ax, R, 2.05, 1.6, 0.48, "结束", round_=True)
# 左列连线
arrow(ax, (L, 7.76), (L, 7.46))
arrow(ax, (L, 6.84), (L, 6.48))
arrow(ax, (L, 5.68), (L, 5.39)); label(ax, L + 0.08, 5.45, "是", ha="left", va="bottom")
arrow(ax, (L, 4.47), (L, 4.11)); label(ax, L + 0.08, 4.2, "是", ha="left", va="bottom")
arrow(ax, (L, 3.49), (L, 3.11))
arrow(ax, (L, 2.49), (L, 2.11))
# 否 回路
line(ax, [(L - 1.2, 6.08), (0.2, 6.08), (0.2, 6.65)]); arrow(ax, (0.2, 6.65), (L, 6.65)) if False else None
line(ax, [(0.2, 6.65), (L - 0.02, 6.65)])
label(ax, 0.3, 6.1, "否", ha="left")
line(ax, [(L - 1.3, 4.93), (0.35, 4.93), (0.35, 5.53)]); arrow(ax, (0.35, 5.53), (L - 0.02, 5.53))
label(ax, 0.45, 4.95, "否", ha="left")
# 左底 -> 右顶
line(ax, [(L, 1.49), (L, 1.2), (4.05, 1.2), (4.05, 7.75), (R, 7.75)]); arrow(ax, (R, 7.75), (R, 7.46))
arrow(ax, (R, 6.84), (R, 6.46))
arrow(ax, (R, 5.84), (R, 5.46))
arrow(ax, (R, 4.84), (R, 4.45))
arrow(ax, (R, 3.65), (R, 3.26)); label(ax, R + 0.08, 3.35, "是", ha="left")
arrow(ax, (R, 2.64), (R, 2.29))
# n<3 -> 返回来料检测
line(ax, [(R + 1.1, 4.05), (7.85, 4.05), (7.85, 0.75), (0.35, 0.75), (0.35, 4.93)])
label(ax, 7.2, 4.08, "否")
fig.savefig(os.path.join(FIG, "fig_flowchart.png"), pad_inches=0.0)
plt.close(fig)
print("ok")
