# -*- coding: utf-8 -*-
"""
SolidWorks API 精细化建模 (v2): 基于 STM32 的五轴搬运机械臂
  - 关节模块: 车削式回转体 (倒角、退刀槽、轴承端盖、阶梯输出法兰、螺钉)
  - 闭环步进电机: 倒角方形机身、前后端盖、后盖螺钉、编码器罩、接线盒
  - 连杆/底座/夹爪/货箱: 棱边倒圆; J1 回转立柱与交叉滚子轴承为多台阶回转体
  - 按材质颜色分组导出各连杆 STL (MATLAB 分色显示)
运动学尺寸: d1=150, a2=200, a3=180, d5=130 mm (与 MATLAB 模型一致)
"""
import math
import os
import sys
import time
import pythoncom
from win32com.client import VARIANT

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_sw_detailed import (Builder, W, sw, MM, unit, add, along, dirv, bolt_ring, chamf_rect)

HERE = os.path.dirname(os.path.abspath(__file__))
d1, a2, a3, d5 = 150, 200, 180, 130
# ---------------- 材质颜色 (组名 -> RGB) ----------------
PAL = {
    "alu":    (0.78, 0.80, 0.83),
    "steel":  (0.58, 0.60, 0.63),
    "dark":   (0.20, 0.21, 0.23),
    "black":  (0.06, 0.06, 0.07),
    "green":  (0.46, 0.80, 0.10),
    "pcb":    (0.06, 0.38, 0.18),
    "blue":   (0.10, 0.25, 0.55),
    "orange": (0.88, 0.55, 0.22),
    "red":    (0.82, 0.07, 0.07),
    "yellow": (0.96, 0.78, 0.08),
}
ALU, STEEL, DARK, BLACK, GREEN = (PAL[k] for k in ("alu", "steel", "dark", "black", "green"))
PCB, BLUE, ORANGE, RED, YELLOW = (PAL[k] for k in ("pcb", "blue", "orange", "red", "yellow"))


def group_of(rgb):
    best, dmin = None, 9
    for k, v in PAL.items():
        dd = sum((a - b) ** 2 for a, b in zip(rgb, v))
        if dd < dmin:
            best, dmin = k, dd
    return best


class B6(Builder):
    def __init__(self, explode=False, fillet=True):
        super().__init__(explode)
        planes = []
        f = self.m.FirstFeature()
        while f is not None and len(planes) < 3:
            f = W("IFeature", f)
            if f.GetTypeName2() == "RefPlane":
                planes.append(f)
            f = f.GetNextFeature()
        self.RIGHT = planes[2]
        self.xplanes = {}
        self.fillet_on = fillet
        self.nfail = 0

    # ---------- 实体上色与倒圆 ----------
    def _bodies_of(self, feat):
        out, seen = [], set()
        for fc in (W("IFeature", feat).GetFaces() or []):
            b = W("IBody2", W("IFace2", fc).GetBody())
            if b.Name not in seen:
                seen.add(b.Name); out.append(b)
        return out

    def _finish(self, feat, color, fillet):
        if feat is None:
            self.nfail += 1
            print("  !! 特征失败", flush=True)
            return
        bodies = self._bodies_of(feat)
        if fillet > 0 and self.fillet_on:
            self.m.ClearSelection2(True)
            for b in bodies:
                for e in (b.GetEdges() or []):
                    W("IEntity", e).Select2(True, 1)
            r = self.m.FeatureFillet(fillet * MM, False, 0, 0, 0)
            self.m.ClearSelection2(True)
            if r is None:
                print("  (倒圆跳过 r=%.1f)" % fillet, flush=True)
            bodies = self._bodies_of(feat) or bodies
        vals = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                       [color[0], color[1], color[2], 0.5, 0.75, 0.55, 0.45, 0.0, 0.0])
        for b in bodies:
            b.MaterialPropertyValues2 = vals

    def _select_last(self):
        self.m.ClearSelection2(True)
        W("IFeature", self.m.FeatureByPositionReverse(0)).Select2(False, 0)

    def _extr(self, a0, a1):
        if a1 < a0:
            a0, a1 = a1, a0
        self._select_last()
        T0 = 0 if abs(a0) < 1e-9 else 3
        return self.fm.FeatureExtrusion2(True, False, False, 0, 0, (a1 - a0) * MM, 0, False, False, False, False,
                                         0, 0, False, False, False, False, False, True, True, T0, abs(a0) * MM, a0 < 0)

    def prism(self, shapes, z0, z1, color, fillet=0.0):
        dx, dy, dz = self.off
        self._sketch(self.FRONT, shapes, lambda p: (p[0] + dx, p[1] + dy))
        self._finish(self._extr(z0 + dz, z1 + dz), color, fillet)

    def prism_top(self, shapes, y0, y1, color, fillet=0.0):
        dx, dy, dz = self.off
        self._sketch(self.TOP, shapes, lambda p: (p[0] + dx, -(p[1] + dz)))
        self._finish(self._extr(y0 + dy, y1 + dy), color, fillet)

    def _revolve_feat(self):
        self._select_last()
        return self.fm.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 2 * math.pi, 0,
                                       False, False, 0, 0, 0, 0, 0, False, True, True)

    def _poly_uv(self, pts):
        n = len(pts)
        for i in range(n):
            (u1, v1), (u2, v2) = pts[i], pts[(i + 1) % n]
            self.sm.CreateLine(u1 * MM, v1 * MM, 0, u2 * MM, v2 * MM, 0)

    def _xplane(self, x):
        if abs(x) < 1e-6:
            return self.RIGHT
        key = round(x, 3)
        if key not in self.xplanes:
            self.m.ClearSelection2(True); self.RIGHT.Select2(False, 0)
            self.fm.InsertRefPlane(8, abs(x) * MM, 0, 0, 0, 0)
            self.xplanes[key] = W("IFeature", self.m.FeatureByPositionReverse(0))
        return self.xplanes[key]

    def revolve_z(self, P, prof, color, fillet=0.0):
        """绕过点 P(x,y) 平行于 Z 的轴回转; prof = [(r, z), ...] 闭合半截面"""
        dx, dy, dz = self.off
        py = P[1] + dy
        plane = self._xplane(P[0])
        zs = [z for _, z in prof]
        self.m.ClearSelection2(True); plane.Select2(False, 0); self.sm.InsertSketch(True)
        self.sm.CreateCenterLine(-(max(zs) + 5 + dz) * MM, py * MM, 0, -(min(zs) - 5 + dz) * MM, py * MM, 0)
        self._poly_uv([(-(z + dz), py + r) for r, z in prof])
        self.sm.InsertSketch(True)
        self._finish(self._revolve_feat(), color, fillet)

    def revolve_y(self, prof, color, fillet=0.0):
        """绕基座竖直轴 (x=0, z=0) 回转; prof = [(r, y), ...]"""
        dx, dy, dz = self.off
        ys = [y for _, y in prof]
        self.m.ClearSelection2(True); self.FRONT.Select2(False, 0); self.sm.InsertSketch(True)
        self.sm.CreateCenterLine(dx * MM, (min(ys) - 5 + dy) * MM, 0, dx * MM, (max(ys) + 5 + dy) * MM, 0)
        self._poly_uv([(dx + r, y + dy) for r, y in prof])
        self.sm.InsertSketch(True)
        self._finish(self._revolve_feat(), color, fillet)

    def revolve_u(self, P, U, prof, color, fillet=0.0):
        """绕前视面内过 P、方向 U 的轴回转; prof = [(r, s), ...] (s 沿 U)"""
        dx, dy, _ = self.off
        N = (-U[1], U[0])
        ss = [s for _, s in prof]
        pt = lambda r, s: (P[0] + U[0] * s + N[0] * r + dx, P[1] + U[1] * s + N[1] * r + dy)
        self.m.ClearSelection2(True); self.FRONT.Select2(False, 0); self.sm.InsertSketch(True)
        a, b = pt(0, min(ss) - 5), pt(0, max(ss) + 5)
        self.sm.CreateCenterLine(a[0] * MM, a[1] * MM, 0, b[0] * MM, b[1] * MM, 0)
        self._poly_uv([pt(r, s) for r, s in prof])
        self.sm.InsertSketch(True)
        self._finish(self._revolve_feat(), color, fillet)


# ---------------- 轮廓工具 ----------------
def cyl(r, z0, z1, c=1.0, r0=0.0):
    """带两端倒角 c 的圆柱(或内径 r0 的圆环)半截面"""
    if r0 <= 0:
        return [(0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)]
    return [(r0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (r0, z1)]


def octagon(P, s, ch):
    h = s / 2
    x, y = P
    return [(x - h + ch, y - h), (x + h - ch, y - h), (x + h, y - h + ch), (x + h, y + h - ch),
            (x + h - ch, y + h), (x - h + ch, y + h), (x - h, y + h - ch), (x - h, y - h + ch)]


def stepper(B, P, s, z0, length, lift, dz):
    """闭环步进电机 (沿 +z 或 -z): 前盖 + 定子 + 分隔环 + 后盖 + 螺钉 + 编码器罩 + 接线盒"""
    g = 1 if length > 0 else -1
    L = abs(length)
    Z = lambda t: z0 + g * t
    ch = s * 0.12
    B.group(dy=lift, dz=dz)
    B.revolve_z(P, cyl(s * 0.39, min(Z(0), Z(4)), max(Z(0), Z(4)), 0.8), STEEL)                     # 止口法兰
    B.prism([("poly", octagon(P, s, ch))], Z(4), Z(4 + L * 0.14), DARK, 1.0)                        # 前端盖
    B.prism([("poly", octagon(P, s - 1.2, ch))], Z(4 + L * 0.14), Z(4 + L * 0.80), BLACK)           # 定子
    B.prism([("poly", octagon(P, s + 1.4, ch))], Z(4 + L * 0.45), Z(6 + L * 0.45), GREEN)           # 分隔环
    B.prism([("poly", octagon(P, s, ch))], Z(4 + L * 0.80), Z(4 + L), DARK, 1.0)                    # 后端盖
    e = s * 0.41
    B.prism([("circle", (P[0] + a * e, P[1] + b * e), s * 0.05) for a in (-1, 1) for b in (-1, 1)],
            Z(4 + L), Z(6.5 + L), STEEL, 0.4)                                                        # 后盖螺钉
    B.revolve_z(P, cyl(s * 0.36, min(Z(4 + L), Z(18 + L)), max(Z(4 + L), Z(18 + L)), 2.0), DARK)    # 编码器罩
    B.revolve_z(P, cyl(s * 0.37, min(Z(10 + L), Z(12 + L)), max(Z(10 + L), Z(12 + L)), 0.3), GREEN)
    hx = s * 0.16
    B.prism([("poly", [(P[0] - hx, P[1] + s / 2), (P[0] + hx, P[1] + s / 2),
                       (P[0] + hx, P[1] + s / 2 + 9), (P[0] - hx, P[1] + s / 2 + 9)])],
            Z(4 + L * 0.55), Z(4 + L * 0.78), BLACK, 1.0)                                            # 接线盒


def joint(B, P, rh, w, rf, lift, motor_s=None, motor_len=0, ear=None, nb=8):
    """关节模块: 减速器壳体(两条退刀槽) + 装饰环 + 两侧轴承端盖 + -z 阶梯输出法兰 + 螺钉 + 电机"""
    B.group(dy=lift)
    g = 1.2
    prof = [(0, -w), (rh - 2, -w), (rh, -w + 2), (rh, -w + 6), (rh - g, -w + 6), (rh - g, -w + 8),
            (rh, -w + 8), (rh, w - 8), (rh - g, w - 8), (rh - g, w - 6), (rh, w - 6), (rh, w - 2), (rh - 2, w), (0, w)]
    B.revolve_z(P, prof, DARK)
    B.revolve_z(P, cyl(rh + 1.6, -3, 3, 0.6, rh - 2), GREEN)
    B.revolve_z(P, cyl(rh * 0.82, w, w + 4, 1.0), STEEL)                                    # +z 轴承端盖
    B.group(dy=lift, dz=-38)
    B.revolve_z(P, cyl(rf, -w - 7, -w, 1.2), STEEL, 0)                                      # 输出法兰
    B.revolve_z(P, cyl(rf * 0.55, -w - 11, -w - 7, 1.0), STEEL)                              # 轴毂
    B.revolve_z(P, cyl(rf * 0.28, -w - 13, -w - 11, 0.6), BLACK)                             # 中心盖
    B.prism(bolt_ring(P, rf - 5.5, nb, 2.2, 22.5), -w - 9.5, -w - 7, STEEL, 0.5)             # 螺钉
    if motor_s:
        stepper(B, P, motor_s, w + 4, motor_len, lift, 45)


def pose_points(t2, t3, t4):
    P1 = (0.0, d1)
    P2 = along(P1, t2, a2)
    P3 = along(P2, t2 + t3, a3)
    return P1, P2, P3, t2 + t3 + t4


# =====================================================================
def build_base(B):
    B.group(dy=-60)
    B.prism_top([("circle", (x, z), 10) for x in (-88, 88) for z in (-68, 68)], -14, 0, BLACK, 2.0)  # 橡胶支脚
    B.prism_top([("circle", (x, z), 4.5) for x in (-88, 88) for z in (-68, 68)], -21, -14, STEEL, 0.5)
    B.group()
    B.prism_top([("poly", chamf_rect(-110, 110, -88, 88, 20))], 0, 4, DARK, 1.0)
    outer = [(90, 88), (110, 68), (110, -68), (90, -88), (-90, -88), (-110, -68), (-110, 68), (-90, 88)]
    inner = [(-85, 82), (-104, 63), (-104, -63), (-85, -82), (85, -82), (104, -63), (104, 63), (85, 82)]
    B.prism_top([("poly", outer + inner)], 4, 64, DARK, 1.5)
    # 前面板: 双排格栅 + 装饰条 + 电源插座 + USB/通讯口
    B.group(dz=55)
    slots = [("stadium", (x, 15), (x, 27), 2.4) for x in range(24, 84, 9)] + \
            [("stadium", (x, 39), (x, 51), 2.4) for x in range(24, 84, 9)]
    B.prism([("poly", [(-90, 4), (90, 4), (90, 64), (-90, 64)])] + slots, 82, 88, DARK, 1.0)
    B.prism([("poly", [(-84, 7), (-70, 7), (-28, 61), (-42, 61)])], 88, 89.4, GREEN, 0.4)
    B.prism([("poly", [(-14, 22), (8, 22), (8, 42), (-14, 42)])], 88, 93, BLACK, 1.2)
    B.prism([("poly", [(-10, 27), (4, 27), (4, 37), (-10, 37)])], 93, 94, STEEL)
    B.prism([("stadium", (-8, 52), (2, 52), 3)], 88, 91, STEEL, 0.5)
    # 电源管理板
    B.group(dy=75)
    B.prism_top([("poly", [(-92, -72), (62, -72), (62, 72), (-92, 72)])], 9, 10.6, PCB)
    B.prism_top([("circle", (x, z), 6) for x, z in [(-72, -46), (-72, -26), (-54, -46), (-54, -26), (-36, -46)]],
                10.6, 25, BLUE, 1.0)
    B.prism_top([("poly", [(-12, 20), (30, 20), (30, 56), (-12, 56)])], 10.6, 23, BLACK, 1.5)
    B.prism_top([("poly", [(40, -62), (58, -62), (58, -20), (40, -20)])], 10.6, 19, GREEN, 0.8)
    # 步进电机驱动板 + 散热片
    B.group(dy=125)
    B.prism_top([("poly", [(-92, -72), (92, -72), (92, 72), (-92, 72)])], 28, 29.6, PCB)
    B.prism_top([("poly", [(-74, -56), (64, -56), (64, 52), (-74, 52)])], 29.6, 32, DARK, 0.6)
    B.prism_top([("poly", [(x, -56), (x + 2.2, -56), (x + 2.2, 52), (x, 52)]) for x in range(-72, 62, 8)],
                32, 43, DARK)
    B.prism_top([("poly", [(72, -62), (88, -62), (88, 62), (72, 62)])], 29.6, 37, GREEN, 0.8)
    # STM32 主控板
    B.group(dy=180)
    B.prism_top([("poly", [(-62, -46), (62, -46), (62, 46), (-62, 46)])], 47, 48.6, PCB)
    B.prism_top([("poly", [(-14, -14), (14, -14), (14, 14), (-14, 14)])], 48.6, 51, BLACK, 0.5)
    B.prism_top([("poly", [(-56, 37), (40, 37), (40, 42), (-56, 42)]),
                 ("poly", [(-56, -42), (40, -42), (40, -37), (-56, -37)])], 48.6, 57, BLACK)
    B.prism_top([("poly", [(44, -12), (60, -12), (60, 12), (44, 12)])], 48.6, 55, STEEL, 0.6)
    # 顶盖 + 急停按钮 + 状态灯
    B.group(dy=230)
    B.prism_top([("poly", chamf_rect(-109, 109, -87, 87, 19)), ("circle", (0, 0), 42)], 64, 69, DARK, 1.5)
    B.prism_top(bolt_ring((0, 0), 62, 8, 3, 22.5), 69, 72, STEEL, 0.8)
    B.prism_top([("circle", (x, z), 3) for x in (-99, 99) for z in (-77, 77)], 69, 71.5, STEEL, 0.6)
    B.prism_top([("circle", (-80, 60), 14)], 69, 76, YELLOW, 1.5)
    B.prism_top([("circle", (-80, 60), 8)], 76, 80, DARK, 0.5)
    B.prism_top([("circle", (-80, 60), 11)], 80, 88, RED, 3.5)
    B.prism_top([("circle", (-80, 30), 6)], 69, 75, GREEN, 2.0)
    # J1 回转立柱 (多台阶回转体) + 交叉滚子轴承
    B.group(dy=275)
    B.revolve_y([(0, 69), (55, 69), (57, 71), (57, 74), (0, 74)], STEEL)
    B.revolve_y([(0, 74), (48, 74), (48, 82), (46.8, 82), (46.8, 84), (48, 84), (48, 99), (46.5, 101), (0, 101)], BLACK)
    B.revolve_y([(46, 88), (49.6, 88), (50, 88.4), (50, 91.6), (49.6, 92), (46, 92)], GREEN)
    B.revolve_y([(40, 101), (52, 101), (54, 103), (54, 106), (52, 108), (40, 108)], GREEN)
    B.revolve_y([(31, 101), (39.5, 101), (39.5, 109), (32, 109), (31, 108)], STEEL)


def build_link1(B, P1):
    B.group(dy=310)
    B.revolve_y([(0, 108), (45, 108), (47, 110), (47, 114), (45, 116), (0, 116)], STEEL)
    B.prism_top(bolt_ring((0, 0), 38, 8, 2.6, 0), 116, 118.5, STEEL, 0.6)
    B.group(dy=340)
    ear = [("archtop", P1, 38, 116), ("circle", P1, 15)]
    B.prism(ear, 55, 63, ALU, 1.5)
    B.prism(ear, -63, -55, ALU, 1.5)
    B.revolve_z(P1, cyl(26, 63, 67, 1.0, 15), STEEL)
    B.revolve_z(P1, cyl(26, -67, -63, 1.0, 15), STEEL)
    joint(B, P1, 36, 46, 40, 370, motor_s=57, motor_len=78)          # J2: 谐波减速器 + 57 步进


def build_link2(B, P1, P2):
    u = unit(P1, P2); n = (-u[1], u[0])
    B.group(dy=405)
    holes = [("stadium", add(P1, u, 42), add(P1, u, 86), 9.5), ("stadium", add(P1, u, 114), add(P1, u, 158), 9.5)]
    plate = [("stadium", P1, P2, 27)] + holes
    B.prism(plate, 46, 53, ALU, 1.2)
    B.prism(plate, -53, -46, ALU, 1.2)
    B.prism([("stadium", add(P1, u, 96), add(P1, u, 104), 8.5)], -46, 46, ALU, 1.0)   # 加强横梁
    # J3 同步带传动: 电机在大臂根部外侧, 经同步带驱动肘关节
    Pm = add(P1, u, 64)
    B.group(dy=430, dz=-30)
    B.prism([("stadium", Pm, P2, 17.5), ("stadium", Pm, P2, 14)], -65, -59, BLACK, 0.5)  # 同步带
    for C in (Pm, P2):
        B.revolve_z(C, [(0, -67), (15, -67), (15, -66), (13.2, -66), (13.2, -58), (15, -58), (15, -57), (0, -57)], STEEL)
    B.revolve_z(add(add(Pm, u, 64), n, 18), cyl(6, -66, -58, 0.8), STEEL)               # 张紧轮
    stepper(B, Pm, 42, -67, -44, 430, -70)
    joint(B, P2, 28, 42, 31, 455)                                                       # J3 关节(行星减速器)


def build_link3(B, P2, P3):
    u = unit(P2, P3)
    B.group(dy=485)
    tri = [("stadium", add(P2, u, 40), add(P2, u, 78), 8), ("stadium", add(P2, u, 102), add(P2, u, 140), 8)]
    B.prism([("stadium", P2, P3, 21)] + tri, -17, 17, ALU, 1.5)
    joint(B, P3, 23, 31, 27, 515, motor_s=42, motor_len=50, nb=6)                      # J4 腕俯仰


def build_link4(B, P3, phi):
    U = dirv(phi)
    B.group(dy=550)
    B.revolve_u(P3, U, [(0, 0), (23, 0), (23, 18), (21.8, 20), (0, 20)], DARK)
    B.revolve_u(P3, U, [(0, 20), (21, 20), (21, 30), (20, 30), (20, 32), (21, 32), (21, 54), (20, 56), (0, 56)], BLACK)
    B.revolve_u(P3, U, [(19, 46), (22, 46), (22.4, 46.4), (22.4, 49.6), (22, 50), (19, 50)], GREEN)


def build_link5(B, P3, phi, cargo=True):
    U = dirv(phi); N = (-U[1], U[0])
    B.group(dy=580)
    B.revolve_u(P3, U, [(0, 56), (25, 56), (26, 57), (26, 62), (25, 63), (0, 63)], STEEL)   # 输出法兰
    c0 = add(P3, U, 77)
    box = [add(add(c0, U, -13), N, -31), add(add(c0, U, 13), N, -31), add(add(c0, U, 13), N, 31), add(add(c0, U, -13), N, 31)]
    B.prism([("poly", box)], -20, 20, BLACK, 2.0)                                           # 夹爪舵机座
    B.prism([("circle", add(c0, N, 13), 7.5)], 20, 23, STEEL, 0.8)                          # 舵盘
    W0 = add(P3, U, 90)
    for s in (1, -1):
        dv = (U[0] * 0.55 + N[0] * s * 0.83, U[1] * 0.55 + N[1] * s * 0.83)
        a1 = add(W0, N, s * 8); a2_ = add(a1, U, 13)
        b1, b2 = add(a1, dv, 22), add(a2_, dv, 22)
        for z0, z1 in [(10, 14), (-14, -10)]:
            B.prism([("stadium", a1, b1, 4.3), ("stadium", a2_, b2, 4.3)], z0, z1, DARK, 0.8)
        B.prism([("circle", p, 2.1) for p in (a1, a2_, b1, b2)], -15.5, 15.5, STEEL, 0.4)
        j0, j1 = add(b1, U, -6), add(b2, U, 31)
        jaw = [add(j0, N, -5.5), add(j1, N, -5.5), add(j1, N, 5.5), add(j0, N, 5.5)]
        B.prism([("poly", jaw)], -14, 14, BLACK, 1.5)
        inner_n = -s
        base0, base1 = add(add(j0, U, 15), N, inner_n * 5.5), add(add(j1, U, -1), N, inner_n * 5.5)
        L = math.hypot(base1[0] - base0[0], base1[1] - base0[1]); nt = 6
        teeth = [base1, base0]
        for k in range(nt):
            teeth.append(add(add(base0, U, L * k / nt), N, inner_n * 1.2))
            teeth.append(add(add(base0, U, L * (k + 0.5) / nt), N, inner_n * 2.8))
        teeth.append(add(base1, N, inner_n * 1.2))
        B.prism([("poly", teeth)], -11, 11, GREEN)
    if cargo:
        C = add(P3, U, d5); h = 25
        sq = [add(add(C, U, a), N, b) for a, b in [(h, h), (h, -h), (-h, -h), (-h, h)]]
        B.group(dy=610)
        B.prism([("poly", sq)], -h, h, ORANGE, 3.0)


PARTS = ["base", "link1", "link2", "link3", "link4", "link5"]


def build_all(B, t2, t3, t4, cargo=True, only=None):
    P1, P2, P3, phi = pose_points(t2, t3, t4)
    fns = {"base": lambda: build_base(B), "link1": lambda: build_link1(B, P1),
           "link2": lambda: build_link2(B, P1, P2), "link3": lambda: build_link3(B, P2, P3),
           "link4": lambda: build_link4(B, P3, phi), "link5": lambda: build_link5(B, P3, phi, cargo)}
    for k in (only or PARTS):
        t = time.time(); fns[k](); print("   %-5s %.0fs" % (k, time.time() - t), flush=True)


def render(m, png_shaded, png_edges):
    m.ClearSelection2(True)
    m.ShowNamedView2("", 8)
    m.ViewZoomtofit2()
    mv = W("IModelView", m.ActiveView)
    mv.DisplayMode = 4          # 上色 (无边线)
    m.GraphicsRedraw2(); time.sleep(1.5)
    print("  上色图:", m.SaveAs3(png_shaded, 0, 1), flush=True)
    mv.DisplayMode = 5          # 带边线上色
    m.GraphicsRedraw2(); time.sleep(1.0)
    print("  带边线图:", m.SaveAs3(png_edges, 0, 1), flush=True)


def export_stl_groups(outdir, only=None):
    """零位下每个连杆单独建模, 并按材质颜色分组各存一个 STL: <link>_<group>.stl"""
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        if f.lower().endswith(".stl"):
            os.remove(os.path.join(outdir, f))
    for name in (only or PARTS):
        B = B6(False)
        build_all(B, 0, 0, 0, cargo=False, only=[name])
        groups = {}
        for b in B._bodies():
            b = W("IBody2", b)
            v = b.MaterialPropertyValues2
            groups.setdefault(group_of(v[:3]) if v else "dark", []).append(b)
        allb = [b for bl in groups.values() for b in bl]
        for g, bl in groups.items():
            keep = set(id(b) for b in bl)
            for b in allb:
                b.HideBody(id(b) not in keep)          # 只显示本材质组实体, 无选择时导出可见实体
            B.m.ClearSelection2(True)
            f = os.path.join(outdir, "%s_%s.stl" % (name, g))
            print("  STL %-14s %d 实体 -> %s" % (name + "_" + g, len(bl), B.m.SaveAs3(f, 0, 1)), flush=True)
        for b in allb:
            b.HideBody(False)
        B.m.ClearSelection2(True)
        sw.CloseDoc(B.m.GetTitle())


if __name__ == "__main__":
    for d in (sw.GetDocuments() or []):
        t = W("IModelDoc2", d).GetTitle()
        if t.startswith("零件") or t.startswith("搬运机械臂"):
            sw.CloseDoc(t)
    keepT = {k: sw.GetUserPreferenceToggle(k) for k in (69, 71, 72)}
    keepQ = sw.GetUserPreferenceIntegerValue(78)
    what = sys.argv[1:] or ["model", "stl"]
    try:
        sw.SetUserPreferenceIntegerValue(305, 0)
        sw.SetUserPreferenceIntegerValue(99, 0xFFFFFF)
        sw.SetUserPreferenceToggle(131, False)
        sw.SetUserPreferenceToggle(69, True)
        sw.SetUserPreferenceToggle(71, True)
        sw.SetUserPreferenceToggle(72, True)
        sw.SetUserPreferenceIntegerValue(78, 2)          # 精细 STL
        if "model" in what or "asm" in what:
            todo = [(False, "搬运机械臂5轴_装配")] + ([(True, "搬运机械臂5轴_爆炸")] if "model" in what else [])
            for explode, name in todo:
                t = time.time()
                B = B6(explode); build_all(B, 65, -100, -55)
                print(name, "实体数", len(B._bodies()), "失败特征", B.nfail, "%.0fs" % (time.time() - t), flush=True)
                print(name, "save:", B.m.SaveAs3(os.path.join(HERE, name + ".SLDPRT"), 0, 1), flush=True)
                render(B.m, os.path.join(HERE, name + "_渲染.png"), os.path.join(HERE, name + "_线图.png"))
        if "stl" in what:
            export_stl_groups(os.path.join(HERE, "STL"))
    finally:
        sw.SetUserPreferenceIntegerValue(305, 3)
        sw.SetUserPreferenceIntegerValue(99, 13813955)
        sw.SetUserPreferenceToggle(131, True)
        for k, v in keepT.items():
            sw.SetUserPreferenceToggle(k, v)
        sw.SetUserPreferenceIntegerValue(78, keepQ)
        print("已恢复 SolidWorks 设置", flush=True)
