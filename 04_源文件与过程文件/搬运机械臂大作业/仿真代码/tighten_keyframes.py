# -*- coding: utf-8 -*-
"""压缩 MATLAB 关键帧图 m_keyframes.png 中各行之间的大片空白 (3D 子图等比例显示造成)"""
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "图片", "m_keyframes.png")
GAP_TITLE, GAP_ROW = 25, 70          # 标题与图之间 / 两行之间保留的空白 (像素, 600 dpi)

im = Image.open(path).convert("RGB")
a = np.asarray(im)
blank = (a.min(axis=2) > 245).all(axis=1)          # 整行为白
rows, i, n = [], 0, len(blank)
title_next = True                                    # 交替: 标题 -> 图像 -> 标题 ...
segs = []
while i < n:
    j = i
    while j < n and blank[j] == blank[i]:
        j += 1
    segs.append((blank[i], i, j)); i = j
# 内容段交替为 [标题, 图像, 标题, 图像, ...]; 空白段按其后是图像还是标题决定保留高度
content_idx = 0
for k, (b, s, e) in enumerate(segs):
    if not b:
        rows.append(a[s:e]); content_idx += 1
        continue
    if k == 0 or k == len(segs) - 1:
        keep = 10
    else:
        keep = GAP_TITLE if content_idx % 2 == 1 else GAP_ROW   # 标题之后 -> 紧贴图像
    rows.append(a[s:s + min(keep, e - s)])
out = np.concatenate(rows, axis=0)
Image.fromarray(out).save(path)
print("m_keyframes:", a.shape[:2], "->", out.shape[:2])
