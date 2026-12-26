# -*- coding: utf-8 -*-
"""五轴模型论文插图: 装配图(裁剪) + 爆炸图(引线文字标注)"""
import os
import numpy as np
from PIL import Image, ImageChops
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "图片")
plt.rcParams.update({"font.family": ["Times New Roman", "SimSun"], "font.size": 6.3})
CM = 1 / 2.54


def crop_white(path, pad=10):
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bb = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 10 else 0).getbbox()
    return im.crop((bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad))


crop_white(os.path.join(HERE, "搬运机械臂5轴_装配_渲染.png"), 6).save(os.path.join(FIG, "fig_model3d.png"))

img = np.asarray(crop_white(os.path.join(HERE, "搬运机械臂5轴_爆炸_渲染.png"), 10))
h, w = img.shape[:2]
parts = [
    ("肘关节模块(J3)", (262, 100), "L"), ("大臂", (210, 240), "L"), ("肩关节模块(J2)", (100, 420), "L"),
    ("J1 回转立柱", (190, 527), "L"), ("急停按钮", (65, 578), "L"), ("STM32 主控板", (200, 668), "L"),
    ("电源管理板", (105, 818), "L"), ("散热格栅前面板", (150, 945), "L"), ("支脚", (55, 985), "L"),
    ("小臂", (360, 145), "R"), ("腕部回转模块(J5)", (452, 150), "R"), ("腕关节模块(J4)", (375, 245), "R"),
    ("夹爪与货箱", (470, 240), "R"), ("谐波减速器", (238, 330), "R"), ("肩部支座", (258, 368), "R"),
    ("回转盘", (215, 455), "R"), ("交叉滚子轴承", (242, 493), "R"), ("顶盖", (320, 600), "R"),
    ("步进电机驱动板", (292, 730), "R"), ("底座外壳", (335, 870), "R"),
]
M = 330
fig = plt.figure(figsize=(8.0 * CM, 8.0 * CM * (h + 20) / (w + 2 * M)))
ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(img, extent=(0, w, h, 0))
ax.set_xlim(-M, w + M); ax.set_ylim(h + 10, -10); ax.axis("off")
for side in "LR":
    items = sorted([p for p in parts if p[2] == side], key=lambda p: p[1][1])
    last = -1e9
    for name, (x, y), _ in items:
        ty = max(y, last + 50); last = ty
        tx = -30 if side == "L" else w + 30
        ax.plot([x, tx], [y, ty], "k-", lw=0.4)
        ax.plot([x], [y], "ko", ms=1.2)
        ax.text(tx + (-8 if side == "L" else 8), ty, name, ha="right" if side == "L" else "left", va="center")
fig.savefig(os.path.join(FIG, "fig_explode.png"), dpi=600)
print("ok", w, h)
