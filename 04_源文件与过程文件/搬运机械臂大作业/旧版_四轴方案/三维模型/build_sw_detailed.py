# -*- coding: utf-8 -*-
"""
SolidWorks API 精细化建模: 四自由度桌面搬运机械臂 (参考模块化关节机械臂外观)
  - 带散热格栅与支脚的底座控制腔, 内置电源板 / Arduino 主控板
  - 回转台 + 交叉滚子轴承环 + 肩部 U 形支座
  - 模块化关节: 关节壳体 + 输出法兰(螺钉) + 舵机/电机本体 + 编码器端盖
  - 镂空减重的大臂双侧板、小臂桁架连杆
  - 平行四连杆夹爪 + 防滑齿形夹持垫 + 被搬运物块
运动学尺寸与论文一致: d1=75, a2=a3=120, a4=90 mm; 位姿 θ2=60°, θ3=-70°, θ4=-50° (θ1=0)
用法: python build_sw_detailed.py          -> 装配状态 + 爆炸状态两个零件及渲染图
"""
import math
import os
import sys
import time
import pythoncom
import win32com.client
from win32com.client import gencache, VARIANT

HERE = os.path.dirname(os.path.abspath(__file__))
mod = gencache.EnsureModule('{83A33D31-27C5-11CE-BFD4-00400513BB57}', 0, 33, 0)


def W(cls, obj):
    return getattr(mod, cls)(obj._oleobj_ if hasattr(obj, "_oleobj_") else obj)


sw = W("ISldWorks", win32com.client.Dispatch("SldWorks.Application"))
sw.Visible = True
MM = 1e-3

# ------------------------------- 颜色 -------------------------------
ALU = (0.80, 0.81, 0.83)
STEEL = (0.60, 0.61, 0.64)
DARK = (0.22, 0.23, 0.25)
BLACK = (0.07, 0.07, 0.08)
GREEN = (0.45, 0.80, 0.12)
PCB = (0.08, 0.40, 0.20)
BLUE = (0.10, 0.25, 0.55)
ORANGE = (0.90, 0.55, 0.20)


# ------------------------------- 几何工具 -------------------------------
def unit(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    return dx / L, dy / L


def add(p, v, s=1.0):
    return (p[0] + v[0] * s, p[1] + v[1] * s)


def along(p, ang, d):
    a = math.radians(ang)
    return (p[0] + d * math.cos(a), p[1] + d * math.sin(a))


def dirv(ang):
    a = math.radians(ang)
    return (math.cos(a), math.sin(a))


class Builder:
    def __init__(self, explode=False):
        self.explode = explode
        tpl = sw.GetUserPreferenceStringValue(8)
        self.m = W("IModelDoc2", sw.NewDocument(tpl, 0, 0, 0))
        self.sm = W("ISketchManager", self.m.SketchManager)
        self.fm = W("IFeatureManager", self.m.FeatureManager)
        self.sm.AddToDB = True
        self.m.SetUserPreferenceToggle(198, True)  # 隐藏基准面/原点等
        planes = []
        f = self.m.FirstFeature()
        while f is not None and len(planes) < 3:
            f = W("IFeature", f)
            if f.GetTypeName2() == "RefPlane":
                planes.append(f)
            f = f.GetNextFeature()
        self.FRONT, self.TOP = planes[0], planes[1]
        self.colors = []   # 与实体创建顺序对应
        self.off = (0, 0, 0)

    # ---- 分组爆炸偏移 ----
    def group(self, dx=0, dy=0, dz=0):
        self.off = (dx, dy, dz) if self.explode else (0, 0, 0)

    # ---- 草图图元 (Front 平面坐标 x,y) ----
    def _line(self, a, b):
        self.sm.CreateLine(a[0] * MM, a[1] * MM, 0, b[0] * MM, b[1] * MM, 0)

    def _arc(self, c, a, b, d):
        self.sm.CreateArc(c[0] * MM, c[1] * MM, 0, a[0] * MM, a[1] * MM, 0, b[0] * MM, b[1] * MM, 0, d)

    def _draw(self, shape, tf):
        kind = shape[0]
        if kind == "circle":
            _, c, r = shape
            c = tf(c)
            self.sm.CreateCircle(c[0] * MM, c[1] * MM, 0, (c[0] + r) * MM, c[1] * MM, 0)
        elif kind == "poly":
            pts = [tf(p) for p in shape[1]]
            for i in range(len(pts)):
                self._line(pts[i], pts[(i + 1) % len(pts)])
        elif kind == "stadium":           # p0 -> p1, 半径 r
            _, p0, p1, r = shape
            p0, p1 = tf(p0), tf(p1)
            u = unit(p0, p1); n = (-u[1], u[0])
            A, B = add(p0, n, r), add(p1, n, r)
            C, D = add(p1, n, -r), add(p0, n, -r)
            self._line(A, B); self._arc(p1, B, C, -1); self._line(C, D); self._arc(p0, D, A, -1)
        elif kind == "archtop":           # 底部矩形 + 顶部半圆 (支座耳板)
            _, c, r, ybot = shape
            c = tf(c); yb = tf((0, ybot))[1]
            L, R = (c[0] - r, c[1]), (c[0] + r, c[1])
            self._line((L[0], yb), (R[0], yb)); self._line((R[0], yb), R)
            self._arc(c, R, L, 1); self._line(L, (L[0], yb))

    # ---- 拉伸: Front 平面草图, 沿 z 从 z0 到 z1 ----
    def prism(self, shapes, z0, z1, color):
        dx, dy, dz = self.off
        z0, z1 = z0 + dz, z1 + dz
        self._sketch(self.FRONT, shapes, lambda p: (p[0] + dx, p[1] + dy))
        self._extrude(z0, z1, color)

    # ---- 拉伸: Top 平面草图 (坐标 x,z), 沿 y 从 y0 到 y1 ----
    def prism_top(self, shapes, y0, y1, color):
        dx, dy, dz = self.off
        y0, y1 = y0 + dy, y1 + dy
        self._sketch(self.TOP, shapes, lambda p: (p[0] + dx, -(p[1] + dz)))
        self._extrude(y0, y1, color)

    def _sketch(self, plane, shapes, tf):
        self.m.ClearSelection2(True)
        plane.Select2(False, 0)
        self.sm.InsertSketch(True)
        for s in shapes:
            self._draw(s, tf)
        self.sm.InsertSketch(True)

    def _extrude(self, a0, a1, color):
        if a1 < a0:
            a0, a1 = a1, a0
        self.m.ClearSelection2(True)
        W("IFeature", self.m.FeatureByPositionReverse(0)).Select2(False, 0)
        T0 = 0 if abs(a0) < 1e-9 else 3
        feat = self.fm.FeatureExtrusion2(True, False, False, 0, 0, (a1 - a0) * MM, 0,
                                         False, False, False, False, 0, 0, False, False, False, False,
                                         False, True, True, T0, abs(a0) * MM, a0 < 0)
        if feat is None:
            print("  !! 拉伸失败", a0, a1)
            return
        # 按特征直接给其生成的实体上色 (实体列表顺序与创建顺序不一致)
        seen = set()
        for fc in (W("IFeature", feat).GetFaces() or []):
            body = W("IBody2", W("IFace2", fc).GetBody())
            key = body.Name
            if key in seen:
                continue
            seen.add(key)
            vals = [color[0], color[1], color[2], 0.5, 0.75, 0.45, 0.35, 0.0, 0.0]
            body.MaterialPropertyValues2 = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vals)
        self.colors.append(color)

    def _bodies(self):
        b = W("IPartDoc", self.m).GetBodies2(0, False)
        return list(b) if b else []

    def paint(self):
        print("  上色已在建模时完成, 实体数", len(self._bodies()), flush=True)


# =====================================================================
#                            模型几何定义
# =====================================================================
d1, a2, a3, a4 = 75, 120, 120, 90
t2, t3, t4 = 60, -70, -50
P1 = (0.0, d1)
P2 = along(P1, t2, a2)
P3 = along(P2, t2 + t3, a3)
phi = t2 + t3 + t4
U = dirv(phi); N = (-U[1], U[0])
WP = along(P3, phi, 38)


def bolt_ring(c, rr, n, r=1.8, start=0):
    return [("circle", along(c, start + 360 * k / n, rr), r) for k in range(n)]


def chamf_rect(x0, x1, z0, z1, ch):
    return [(x0 + ch, z1), (x0, z1 - ch), (x0, z0 + ch), (x0 + ch, z0),
            (x1 - ch, z0), (x1, z0 + ch), (x1, z1 - ch), (x1 - ch, z1)]


def build(B):
    # ---------------- 1 支脚与紧固螺钉 ----------------
    B.group(dy=-45)
    feet = [("circle", (x, z), 8) for x in (-64, 64) for z in (-48, 48)]
    B.prism_top(feet, -12, 0, BLACK)
    B.prism_top([("circle", (x, z), 3.5) for x in (-64, 64) for z in (-48, 48)], -16, -12, STEEL)
    # ---------------- 2 底座控制腔: 底板 + C 形围壁 ----------------
    B.group(dy=0)
    B.prism_top([("poly", chamf_rect(-80, 80, -62, 62, 14))], 0, 3, DARK)
    outer = [(66, 62), (80, 48), (80, -48), (66, -62), (-66, -62), (-80, -48), (-80, 48), (-66, 62)]
    inner = [(-61, 56), (-74, 43), (-74, -43), (-61, -56), (61, -56), (74, -43), (74, 43), (61, 56)]
    B.prism_top([("poly", outer + inner)], 3, 30, DARK)
    # 前面板 (带散热格栅) 与绿色装饰条
    B.group(dz=40)
    slots = [("stadium", (x, 9), (x, 23), 2.2) for x in range(14, 60, 8)]
    B.prism([("poly", [(-66, 3), (66, 3), (66, 30), (-66, 30)])] + slots, 56, 62, DARK)
    B.prism([("poly", [(-58, 5), (-48, 5), (-18, 28), (-28, 28)])], 62, 63.2, GREEN)
    # 侧面接口: 电源插座与 USB
    B.group(dx=40)
    B.prism([("poly", [(78, 10), (78, 22), (79.5, 22), (79.5, 10)])], -20, 0, BLACK) if False else None
    # ---------------- 3 电源管理板 ----------------
    B.group(dy=55)
    B.prism_top([("poly", [(-66, -48), (40, -48), (40, 48), (-66, 48)])], 6, 7.6, PCB)
    caps = [("circle", (x, z), 5) for x, z in [(-50, -30), (-50, -14), (-36, -30), (-36, -14)]]
    B.prism_top(caps, 7.6, 20, BLUE)
    B.prism_top([("poly", [(-10, 10), (20, 10), (20, 38), (-10, 38)])], 7.6, 19, BLACK)      # 变压/DC-DC 模块
    B.prism_top([("poly", [(22, -40), (36, -40), (36, -20), (22, -20)])], 7.6, 15, GREEN)    # 接线端子
    # ---------------- 4 Arduino 主控板 ----------------
    B.group(dy=100)
    B.prism_top([("poly", [(-34, -27), (34, -27), (34, 27), (-34, 27)])], 20, 21.6, BLUE)
    B.prism_top([("poly", [(-28, 22), (20, 22), (20, 25), (-28, 25)]),
                 ("poly", [(-10, -25), (28, -25), (28, -22), (-10, -22)])], 21.6, 30, BLACK)  # 排针
    B.prism_top([("poly", [(-36, -18), (-22, -18), (-22, -6), (-36, -6)])], 21.6, 32, STEEL)  # USB 口
    B.prism_top([("poly", [(0, -6), (20, -6), (20, 2), (0, 2)])], 21.6, 24, BLACK)             # MCU
    # ---------------- 5 顶盖 ----------------
    B.group(dy=145)
    B.prism_top([("poly", chamf_rect(-79, 79, -61, 61, 13)), ("circle", (0, 0), 30)], 30, 33, DARK)
    B.prism_top(bolt_ring((0, 0), 48, 8, 2.6, 22.5), 33, 35.5, STEEL)
    B.prism_top([("circle", (x, z), 2.6) for x in (-72, 72) for z in (-54, 54)], 33, 35, STEEL)
    # ---------------- 6 第一轴: 舵机座 + 交叉滚子轴承 + 回转盘 ----------------
    B.group(dy=185)
    B.prism_top([("circle", (0, 0), 37)], 33, 45, BLACK)
    B.prism_top([("circle", (0, 0), 40), ("circle", (0, 0), 30)], 45, 48, GREEN)
    B.group(dy=215)
    B.prism_top([("circle", (0, 0), 36)], 48, 53, STEEL)
    B.prism_top(bolt_ring((0, 0), 29, 6, 2.2), 53, 55, STEEL)
    # ---------------- 7 肩部 U 形支座 (两侧耳板) ----------------
    B.group(dy=245)
    ear = [("archtop", P1, 25, 53), ("circle", P1, 11)]
    B.prism(ear, 28, 34, ALU)
    B.prism(ear, -34, -28, ALU)
    # ---------------- 8 第二轴关节模块 (肩) ----------------
    def joint(P, rh, w, rf, motor, lift, nbolt=6):
        B.group(dy=lift)
        B.prism([("circle", P, rh)], -w, w, DARK)                       # 关节壳体(减速器)
        B.prism([("circle", P, rh + 1.5)], -2.5, 2.5, GREEN)            # 装饰环
        B.group(dy=lift, dz=-30)
        B.prism([("circle", P, rf)], -w - 5, -w, STEEL)                 # 输出法兰
        B.prism(bolt_ring(P, rf - 4.5, nbolt, 1.7), -w - 7, -w - 5, STEEL)
        B.prism([("circle", P, rh * 0.45)], -w - 9, -w - 5, BLACK)      # 输出轴端
        B.group(dy=lift, dz=35)
        s = motor
        sq = [(P[0] - s / 2, P[1] - s / 2), (P[0] + s / 2, P[1] - s / 2),
              (P[0] + s / 2, P[1] + s / 2), (P[0] - s / 2, P[1] + s / 2)]
        B.prism([("poly", sq)], w + 6, w + 6 + s * 0.9, BLACK)           # 舵机/电机本体
        B.prism([("circle", P, s * 0.42)], w + 2, w + 6, STEEL)          # 安装法兰
        B.prism([("poly", [(P[0] - s / 2 - 0.6, P[1] - s / 2 - 0.6), (P[0] + s / 2 + 0.6, P[1] - s / 2 - 0.6),
                           (P[0] + s / 2 + 0.6, P[1] + s / 2 + 0.6), (P[0] - s / 2 - 0.6, P[1] + s / 2 + 0.6)])],
                w + 6 + s * 0.35, w + 6 + s * 0.42, GREEN)               # 电机绿色分隔环
        B.prism([("circle", P, s * 0.32)], w + 6 + s * 0.9, w + 12 + s * 0.9, DARK)  # 编码器端盖
    joint(P1, 22, 20, 26, 40, 275)
    # ---------------- 9 大臂: 双侧镂空连杆板 ----------------
    B.group(dy=305)
    u12 = unit(P1, P2)
    holes = [("stadium", add(P1, u12, 28), add(P1, u12, 52), 7),
             ("stadium", add(P1, u12, 68), add(P1, u12, 92), 7)]
    plate = [("stadium", P1, P2, 17)] + holes
    B.prism(plate, 20, 25, ALU)
    B.prism(plate, -25, -20, ALU)
    B.prism([("stadium", add(P1, u12, 55), add(P1, u12, 65), 6)], -20, 20, ALU)    # 中间加强筋
    # ---------------- 10 第三轴关节模块 (肘) ----------------
    joint(P2, 17, 18, 21, 32, 335)
    # ---------------- 11 小臂: 桁架连杆 ----------------
    B.group(dy=365)
    u23 = unit(P2, P3)
    tri = [("stadium", add(P2, u23, 24), add(P2, u23, 50), 6.5),
           ("stadium", add(P2, u23, 66), add(P2, u23, 94), 6.5)]
    B.prism([("stadium", P2, P3, 14)] + tri, -9, 9, ALU)
    B.prism([("circle", P2, 6), ("circle", P3, 5)], -20, 20, STEEL)                  # 销轴
    # ---------------- 12 第四轴关节模块 (腕) ----------------
    joint(P3, 13, 15, 16, 24, 395, nbolt=4)
    # ---------------- 13 腕部安装座 ----------------
    B.group(dy=425)
    B.prism([("stadium", P3, WP, 11), ("circle", add(P3, U, 22), 4)], -12, 12, ALU)
    # ---------------- 14 夹爪舵机座 ----------------
    B.group(dy=450)
    c0 = add(WP, U, 10)
    box = [add(add(c0, U, -10), N, -24), add(add(c0, U, 10), N, -24),
           add(add(c0, U, 10), N, 24), add(add(c0, U, -10), N, 24)]
    B.prism([("poly", box)], -14, 14, BLACK)
    B.prism([("circle", add(c0, N, 10), 6)], 14, 18, STEEL)                          # 舵盘
    B.prism([("poly", [add(add(c0, U, -10), N, -26), add(add(c0, U, -6), N, -26),
                       add(add(c0, U, -6), N, 26), add(add(c0, U, -10), N, 26)])], -15, 15, STEEL)
    # ---------------- 15 平行四连杆手指 + 齿形夹持垫 ----------------
    B.group(dy=475)
    for s in (1, -1):
        dvec = (U[0] * 0.55 + N[0] * s * 0.83, U[1] * 0.55 + N[1] * s * 0.83)
        a1 = add(add(WP, U, 20), N, s * 6)
        a2 = add(a1, U, 12)
        b1, b2 = add(a1, dvec, 18), add(a2, dvec, 18)
        for z0, z1 in [(8, 12), (-12, -8)]:
            B.prism([("stadium", a1, b1, 3.6), ("stadium", a2, b2, 3.6)], z0, z1, BLACK)
        B.prism([("circle", p, 1.8) for p in (a1, a2, b1, b2)], -13.5, 13.5, STEEL)  # 关节销
        # 指爪: 沿 U 方向的长块
        jaw_c = b1
        j0, j1 = add(jaw_c, U, -5), add(add(b2, U, 0), U, 30)
        jaw = [add(j0, N, -4), add(j1, N, -4), add(j1, N, 4), add(j0, N, 4)]
        B.prism([("poly", jaw)], -12, 12, BLACK)
        # 齿形防滑垫 (朝向内侧)
        inner_n = -s
        base0, base1 = add(add(j0, U, 14), N, inner_n * 4), add(j1, N, inner_n * 4)
        L = math.hypot(base1[0] - base0[0], base1[1] - base0[1]); nt = 6
        teeth = [base1, base0]
        for k in range(nt):
            teeth.append(add(add(base0, U, L * k / nt), N, inner_n * 1.2))
            teeth.append(add(add(base0, U, L * (k + 0.5) / nt), N, inner_n * 2.6))
        teeth.append(add(base1, N, inner_n * 1.2))
        B.prism([("poly", teeth)], -9, 9, GREEN)
    # ---------------- 16 被搬运物块 ----------------
    B.group(dy=505)
    C = add(WP, U, 52)
    half = 13.5
    sq = [add(add(C, U, a), N, b) for a, b in [(half, half), (half, -half), (-half, -half), (-half, half)]]
    B.prism([("poly", sq)], -13.5, 13.5, ORANGE)


def render(B, png_shaded, png_lines):
    m = B.m
    B.paint()
    m.ClearSelection2(True)
    m.ShowNamedView2("", 8)  # 不等轴测
    m.ViewZoomtofit2()
    mv = W("IModelView", m.ActiveView)
    mv.DisplayMode = 5       # 带边线上色
    m.GraphicsRedraw2(); time.sleep(1.5)
    print("  导出上色图:", m.SaveAs3(png_shaded, 0, 1), flush=True)
    mv.DisplayMode = 2       # 消隐线
    m.GraphicsRedraw2(); time.sleep(1.0)
    print("  导出线图:", m.SaveAs3(png_lines, 0, 1), flush=True)
    mv.DisplayMode = 5


if __name__ == "__main__":
    # 临时切换为白色纯色背景、关闭阴影; 结束后恢复为用户原设置(文档场景背景/阴影开)
    ORIG = {305: 3, 99: 13813955}
    # 关闭本脚本之前生成的同名/未命名零件, 避免另存失败 (仅关闭"零件*"与"搬运机械臂*")
    docs = sw.GetDocuments() or []
    for d in docs:
        t = W("IModelDoc2", d).GetTitle()
        if t.startswith("零件") or t.startswith("搬运机械臂"):
            sw.CloseDoc(t)
    try:
        sw.SetUserPreferenceIntegerValue(305, 0)
        sw.SetUserPreferenceIntegerValue(99, 0xFFFFFF)
        sw.SetUserPreferenceToggle(131, False)
        for explode, name in [(False, "搬运机械臂_装配"), (True, "搬运机械臂_爆炸")]:
            t = time.time()
            B = Builder(explode)
            build(B)
            print(name, "建模完成, 实体数", len(B._bodies()), "%.0fs" % (time.time() - t), flush=True)
            print(name, "save:", B.m.SaveAs3(os.path.join(HERE, name + ".SLDPRT"), 0, 1), flush=True)
            render(B, os.path.join(HERE, name + "_渲染.png"), os.path.join(HERE, name + "_线图.png"))
            print(name, "渲染完成 %.0fs" % (time.time() - t), flush=True)
    finally:
        for k, v in ORIG.items():
            sw.SetUserPreferenceIntegerValue(k, v)
        sw.SetUserPreferenceToggle(131, True)
        print("已恢复 SolidWorks 背景/阴影设置", flush=True)
