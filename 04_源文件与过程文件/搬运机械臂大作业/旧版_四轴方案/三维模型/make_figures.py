# -*- coding: utf-8 -*-
"""由 SolidWorks 渲染图生成论文插图: 装配图(裁剪) + 爆炸图(引线文字标注)"""
import os
import numpy as np
from PIL import Image, ImageChops
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "图片")
plt.rcParams.update({"font.family": ["Times New Roman", "SimSun"], "font.size": 6.5})
CM = 1 / 2.54


def crop_white(path, pad=10):
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bb = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 10 else 0).getbbox()
    bb = (bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad)
    return im.crop(bb)


# ---------------- 装配图 ----------------
crop_white(os.path.join(HERE, "搬运机械臂_装配_渲染.png"), 6).save(os.path.join(FIG, "fig_model3d.png"))

# ---------------- 爆炸图 + 标注 ----------------
img = np.asarray(crop_white(os.path.join(HERE, "搬运机械臂_爆炸_渲染.png"), 10))
h, w = img.shape[:2]
# (名称, 部件上的点(裁剪图像素), 标注侧)
parts = [
    ("小臂", (360, 85), "R"), ("夹爪与物块", (560, 105), "R"), ("腕关节模块(J4)", (415, 140), "R"),
    ("肘关节模块(J3)", (230, 150), "L"), ("大臂", (215, 240), "L"),
    ("肩部支座", (255, 360), "R"), ("肩关节模块(J2)", (125, 370), "L"),
    ("回转盘", (225, 425), "R"), ("交叉滚子轴承", (255, 480), "R"), ("J1 舵机座", (205, 515), "L"),
    ("顶盖", (320, 572), "R"), ("Arduino 主控板", (245, 660), "R"), ("电源管理板", (90, 742), "L"),
    ("底座外壳", (330, 820), "R"), ("散热格栅面板", (175, 915), "R"), ("支脚", (58, 930), "L"),
]
M = 300  # 左右标注区宽度(px)
fig_w = 8.0
fig = plt.figure(figsize=(fig_w * CM, fig_w * CM * (h + 20) / (w + 2 * M)))
ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(img, extent=(0, w, h, 0))
ax.set_xlim(-M, w + M); ax.set_ylim(h + 10, -10); ax.axis("off")
for side in "LR":
    items = sorted([p for p in parts if p[2] == side], key=lambda p: p[1][1])
    last = -1e9
    for name, (x, y), _ in items:
        ty = max(y, last + 52)
        last = ty
        tx = -40 if side == "L" else w + 40
        ax.plot([x, tx], [y, ty], "k-", lw=0.4)
        ax.plot([x], [y], "ko", ms=1.3)
        ax.text(tx + (-8 if side == "L" else 8), ty, name, ha="right" if side == "L" else "left",
                va="center", fontsize=6.3)
fig.savefig(os.path.join(FIG, "fig_explode.png"), dpi=600)
print("ok", w, h)
