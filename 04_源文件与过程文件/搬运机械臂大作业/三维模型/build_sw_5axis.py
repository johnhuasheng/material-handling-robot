# -*- coding: utf-8 -*-
"""
SolidWorks API 建模: 基于 STM32 的五轴搬运机械臂
  J1 底座回转 | J2 肩俯仰(57步进+谐波减速器) | J3 肘俯仰(42步进+同步带+行星减速器)
  J4 腕俯仰(42步进+行星) | J5 腕回转(42短体步进+行星) | 舵机驱动平行四连杆夹爪
运动学: d1=150, a2=200, a3=180, d5=130 mm (与 MATLAB 模型一致)
输出:
  搬运机械臂5轴_装配.SLDPRT / _爆炸.SLDPRT 及渲染图
  STL/base.stl, link1~5.stl  (运动学零位 q=0, 供 MATLAB 刚体树可视化)
"""
import math
import os
import sys
import time
import pythoncom
from win32com.client import VARIANT

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_sw_detailed import (Builder, W, sw, MM, ALU, STEEL, DARK, BLACK, GREEN, PCB, BLUE, ORANGE,
                               unit, add, along, dirv, bolt_ring, chamf_rect)

HERE = os.path.dirname(os.path.abspath(__file__))
RED = (0.80, 0.08, 0.08)
YELLOW = (0.95, 0.80, 0.10)
d1, a2, a3, d5 = 150, 200, 180, 130


class B5(Builder):
    def revolve(self, prof, ax0, ax1, color):
        """在前视面绘制闭合轮廓 prof 与中心线 ax0-ax1, 绕中心线旋转 360°"""
        dx, dy, _ = self.off
        tf = lambda p: (p[0] + dx, p[1] + dy)
        self.m.ClearSelection2(True)
        self.FRONT.Select2(False, 0)
        self.sm.InsertSketch(True)
        a, b = tf(ax0), tf(ax1)
        self.sm.CreateCenterLine(a[0] * MM, a[1] * MM, 0, b[0] * MM, b[1] * MM, 0)
        self._draw(("poly", prof), tf)
        self.sm.InsertSketch(True)
        self.m.ClearSelection2(True)
        W("IFeature", self.m.FeatureByPositionReverse(0)).Select2(False, 0)
        feat = self.fm.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 2 * math.pi, 0,
                                       False, False, 0, 0, 0, 0, 0, False, True, True)
        if feat is None:
            print("  !! 旋转失败", flush=True)
            return
        self._paint_feat(feat, color)

    def _paint_feat(self, feat, color):
        seen = set()
        for fc in (W("IFeature", feat).GetFaces() or []):
            body = W("IBody2", W("IFace2", fc).GetBody())
            if body.Name in seen:
                continue
            seen.add(body.Name)
            vals = [color[0], color[1], color[2], 0.5, 0.75, 0.45, 0.35, 0.0, 0.0]
            body.MaterialPropertyValues2 = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, vals)


def cyl_along(P, U, s0, s1, r):
    """沿轴 U 从 s0 到 s1 半径 r 的回转轮廓(半截面, 位于 +N 侧)"""
    N = (-U[1], U[0])
    a, b = add(P, U, s0), add(P, U, s1)
    return [a, b, add(b, N, r), add(a, N, r)]


def stepper(B, P, s, z0, z1):
    """方形步进电机: 机身 + 绿色分隔环 + 编码器端盖 + 安装法兰"""
    sgn = 1 if z1 > z0 else -1
    L = abs(z1 - z0)
    sq = lambda e: [(P[0] - e, P[1] - e), (P[0] + e, P[1] - e), (P[0] + e, P[1] + e), (P[0] - e, P[1] + e)]
    B.prism([("circle", P, s * 0.38)], z0, z0 + sgn * 4, STEEL)
    B.prism([("poly", sq(s / 2))], z0 + sgn * 4, z0 + sgn * (4 + L * 0.42), BLACK)
    B.prism([("poly", sq(s / 2 + 0.8))], z0 + sgn * (4 + L * 0.42), z0 + sgn * (6 + L * 0.42), GREEN)
    B.prism([("poly", sq(s / 2))], z0 + sgn * (6 + L * 0.42), z0 + sgn * L, BLACK)
    B.prism([("circle", P, s * 0.33)], z0 + sgn * L, z0 + sgn * (L + 8), DARK)


def joint_module(B, P, rh, w, rf, motor_s, motor_len, lift, nbolt=6, motor=True):
    """关节模块: 减速器壳体 + 装饰环 + 输出法兰(-z) + 步进电机(+z)"""
    B.group(dy=lift)
    B.prism([("circle", P, rh)], -w, w, DARK)
    B.prism([("circle", P, rh + 1.5)], -3, 3, GREEN)
    B.prism([("circle", P, rh + 1.0)], w - 6, w - 3, STEEL)
    B.group(dy=lift, dz=-35)
    B.prism([("circle", P, rf)], -w - 6, -w, STEEL)
    B.prism(bolt_ring(P, rf - 5, nbolt, 2.0), -w - 8, -w - 6, STEEL)
    B.prism([("circle", P, rh * 0.4)], -w - 10, -w - 6, BLACK)
    if motor:
        B.group(dy=lift, dz=40)
        stepper(B, P, motor_s, w + 2, w + 2 + motor_len)


def pose_points(t2, t3, t4):
    P1 = (0.0, d1)
    P2 = along(P1, t2, a2)
    P3 = along(P2, t2 + t3, a3)
    phi = t2 + t3 + t4
    return P1, P2, P3, phi


def build_base(B):
    B.group(dy=-55)
    B.prism_top([("circle", (x, z), 9) for x in (-86, 86) for z in (-66, 66)], -14, 0, BLACK)
    B.prism_top([("circle", (x, z), 4) for x in (-86, 86) for z in (-66, 66)], -20, -14, STEEL)
    B.group(dy=0)
    B.prism_top([("poly", chamf_rect(-105, 105, -85, 85, 18))], 0, 3, DARK)
    outer = [(87, 85), (105, 67), (105, -67), (87, -85), (-87, -85), (-105, -67), (-105, 67), (-87, 85)]
    inner = [(-81, 79), (-99, 61), (-99, -61), (-81, -79), (81, -79), (99, -61), (99, 61), (81, 79)]
    B.prism_top([("poly", outer + inner)], 3, 62, DARK)
    # 前面板: 两排散热格栅 + 绿色装饰条 + 电源接口
    B.group(dz=50)
    slots = [("stadium", (x, 14), (x, 26), 2.3) for x in range(22, 80, 9)] + \
            [("stadium", (x, 38), (x, 50), 2.3) for x in range(22, 80, 9)]
    B.prism([("poly", [(-87, 3), (87, 3), (87, 62), (-87, 62)])] + slots, 79, 85, DARK)
    B.prism([("poly", [(-80, 6), (-66, 6), (-26, 58), (-40, 58)])], 85, 86.3, GREEN)
    B.prism([("poly", [(-12, 20), (8, 20), (8, 40), (-12, 40)])], 85, 90, BLACK)        # 电源插座
    # 电源管理板
    B.group(dy=70)
    B.prism_top([("poly", [(-90, -70), (60, -70), (60, 70), (-90, 70)])], 8, 9.6, PCB)
    B.prism_top([("circle", (x, z), 6) for x, z in [(-70, -45), (-70, -25), (-52, -45), (-52, -25), (-34, -45)]], 9.6, 24, BLUE)
    B.prism_top([("poly", [(-10, 20), (30, 20), (30, 55), (-10, 55)])], 9.6, 22, BLACK)      # DC-DC 降压模块
    B.prism_top([("poly", [(40, -60), (56, -60), (56, -20), (40, -20)])], 9.6, 18, GREEN)    # 接线端子
    # 步进电机驱动板 + 散热片
    B.group(dy=120)
    B.prism_top([("poly", [(-90, -70), (90, -70), (90, 70), (-90, 70)])], 27, 28.6, PCB)
    fins = [("poly", [(x, -55), (x + 2.2, -55), (x + 2.2, 50), (x, 50)]) for x in range(-70, 60, 8)]
    B.prism_top([("poly", [(-72, -55), (62, -55), (62, 50), (-72, 50)])], 28.6, 31, DARK)
    B.prism_top(fins, 31, 42, DARK)
    B.prism_top([("poly", [(70, -60), (86, -60), (86, 60), (70, 60)])], 28.6, 36, GREEN)     # 电机接线端子
    # STM32 主控板
    B.group(dy=175)
    B.prism_top([("poly", [(-60, -45), (60, -45), (60, 45), (-60, 45)])], 46, 47.6, PCB)
    B.prism_top([("poly", [(-14, -14), (14, -14), (14, 14), (-14, 14)])], 47.6, 50, BLACK)    # STM32F407
    B.prism_top([("poly", [(-55, 36), (40, 36), (40, 41), (-55, 41)]),
                 ("poly", [(-55, -41), (40, -41), (40, -36), (-55, -36)])], 47.6, 56, BLACK)  # 排针
    B.prism_top([("poly", [(44, -12), (58, -12), (58, 12), (44, 12)])], 47.6, 54, STEEL)     # USB/通讯口
    # 顶盖 + 急停按钮 + 状态指示灯
    B.group(dy=225)
    B.prism_top([("poly", chamf_rect(-104, 104, -84, 84, 17)), ("circle", (0, 0), 40)], 62, 66, DARK)
    B.prism_top(bolt_ring((0, 0), 60, 8, 3, 22.5), 66, 69, STEEL)
    B.prism_top([("circle", (x, z), 3) for x in (-95, 95) for z in (-75, 75)], 66, 68.5, STEEL)
    B.prism_top([("circle", (-78, 58), 13)], 66, 74, YELLOW)
    B.prism_top([("circle", (-78, 58), 9)], 74, 84, RED)
    B.prism_top([("circle", (-78, 30), 5)], 66, 71, GREEN)
    # J1 回转立柱(步进电机+行星减速器) + 交叉滚子轴承
    B.group(dy=265)
    B.prism_top([("circle", (0, 0), 48)], 66, 98, BLACK)
    B.prism_top([("circle", (0, 0), 49.5)], 78, 82, GREEN)
    B.prism_top([("circle", (0, 0), 52), ("circle", (0, 0), 40)], 98, 103, GREEN)


def build_link1(B, P1):
    B.group(dy=300)
    B.prism_top([("circle", (0, 0), 46)], 103, 110, STEEL)
    B.prism_top(bolt_ring((0, 0), 38, 8, 2.4), 110, 112.5, STEEL)
    ear = [("archtop", P1, 36, 110), ("circle", P1, 14)]
    B.group(dy=330)
    B.prism(ear, 48, 56, ALU)
    B.prism(ear, -56, -48, ALU)
    joint_module(B, P1, 34, 46, 40, 57, 62, 360)          # J2: 谐波减速器 + 57 步进


def build_link2(B, P1, P2):
    u = unit(P1, P2)
    B.group(dy=395)
    holes = [("stadium", add(P1, u, 40), add(P1, u, 85), 9), ("stadium", add(P1, u, 115), add(P1, u, 160), 9)]
    plate = [("stadium", P1, P2, 26)] + holes
    B.prism(plate, 48, 55, ALU)
    B.prism(plate, -55, -48, ALU)
    B.prism([("stadium", add(P1, u, 95), add(P1, u, 105), 9)], -48, 48, ALU)         # 加强横梁
    # J3 同步带传动: 电机安装在大臂根部外侧, 经同步带驱动肘关节
    Pm = add(P1, u, 62)
    B.group(dy=420, dz=-30)
    B.prism([("stadium", Pm, P2, 17), ("stadium", Pm, P2, 13.5)], -64, -59, BLACK)  # 同步带
    B.prism([("circle", Pm, 13), ("circle", P2, 13)], -66, -57, STEEL)               # 同步带轮
    B.prism([("circle", add(add(Pm, u, 60), (-u[1], u[0]), 17), 5)], -65, -58, STEEL)  # 张紧轮
    B.group(dy=420, dz=-60)
    stepper(B, Pm, 42, -66, -110)
    joint_module(B, P2, 27, 44, 31, 42, 0, 445, motor=False)  # J3 关节(行星减速器)


def build_link3(B, P2, P3):
    u = unit(P2, P3)
    B.group(dy=475)
    tri = [("stadium", add(P2, u, 38), add(P2, u, 78), 7.5), ("stadium", add(P2, u, 102), add(P2, u, 142), 7.5)]
    B.prism([("stadium", P2, P3, 20)] + tri, -16, 16, ALU)
    joint_module(B, P3, 22, 30, 26, 42, 48, 505)            # J4 腕俯仰


def build_link4(B, P3, phi):
    U = dirv(phi)
    B.group(dy=540)
    B.revolve(cyl_along(P3, U, 0, 22, 21), add(P3, U, -5), add(P3, U, 70), DARK)
    B.revolve(cyl_along(P3, U, 22, 54, 20), add(P3, U, -5), add(P3, U, 70), BLACK)   # J5 步进+行星
    B.revolve(cyl_along(P3, U, 50, 54, 21.5), add(P3, U, -5), add(P3, U, 70), GREEN)


def build_link5(B, P3, phi, cargo=True):
    U = dirv(phi); N = (-U[1], U[0])
    B.group(dy=570)
    B.revolve(cyl_along(P3, U, 54, 62, 24), add(P3, U, -5), add(P3, U, 90), STEEL)  # 输出法兰
    c0 = add(P3, U, 75)
    box = [add(add(c0, U, -13), N, -30), add(add(c0, U, 13), N, -30),
           add(add(c0, U, 13), N, 30), add(add(c0, U, -13), N, 30)]
    B.prism([("poly", box)], -19, 19, BLACK)                                         # 夹爪舵机座
    B.prism([("circle", add(c0, N, 12), 7)], 19, 23, STEEL)
    W0 = add(P3, U, 88)
    for s in (1, -1):
        dvec = (U[0] * 0.55 + N[0] * s * 0.83, U[1] * 0.55 + N[1] * s * 0.83)
        a1 = add(W0, N, s * 8); a2_ = add(a1, U, 13)
        b1, b2 = add(a1, dvec, 22), add(a2_, dvec, 22)
        for z0, z1 in [(10, 14), (-14, -10)]:
            B.prism([("stadium", a1, b1, 4.2), ("stadium", a2_, b2, 4.2)], z0, z1, BLACK)
        B.prism([("circle", p, 2.0) for p in (a1, a2_, b1, b2)], -15.5, 15.5, STEEL)
        j0, j1 = add(b1, U, -5), add(b2, U, 30)
        jaw = [add(j0, N, -5), add(j1, N, -5), add(j1, N, 5), add(j0, N, 5)]
        B.prism([("poly", jaw)], -14, 14, BLACK)
        inner_n = -s
        base0, base1 = add(add(j0, U, 14), N, inner_n * 5), add(j1, N, inner_n * 5)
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
        B.group(dy=600)
        B.prism([("poly", sq)], -h, h, ORANGE)


def build_all(B, t2, t3, t4, cargo=True):
    P1, P2, P3, phi = pose_points(t2, t3, t4)
    build_base(B); build_link1(B, P1); build_link2(B, P1, P2); build_link3(B, P2, P3)
    build_link4(B, P3, phi); build_link5(B, P3, phi, cargo)


def render(m, png_shaded, png_lines):
    m.ClearSelection2(True)
    m.ShowNamedView2("", 8)
    m.ViewZoomtofit2()
    mv = W("IModelView", m.ActiveView)
    mv.DisplayMode = 5
    m.GraphicsRedraw2(); time.sleep(1.5)
    print("  上色图:", m.SaveAs3(png_shaded, 0, 1), flush=True)
    mv.DisplayMode = 2
    m.GraphicsRedraw2(); time.sleep(1.0)
    print("  线图:", m.SaveAs3(png_lines, 0, 1), flush=True)
    mv.DisplayMode = 5


def export_stl():
    """运动学零位 (θ2=θ3=θ4=0) 分连杆导出 STL"""
    outdir = os.path.join(HERE, "STL"); os.makedirs(outdir, exist_ok=True)
    P1, P2, P3, phi = pose_points(0, 0, 0)
    parts = {"base": lambda B: build_base(B), "link1": lambda B: build_link1(B, P1),
             "link2": lambda B: build_link2(B, P1, P2), "link3": lambda B: build_link3(B, P2, P3),
             "link4": lambda B: build_link4(B, P3, phi), "link5": lambda B: build_link5(B, P3, phi, cargo=False)}
    for name, fn in parts.items():
        B = B5(False); fn(B)
        B.m.ClearSelection2(True)          # 有选中实体时 STL 只导出选中部分
        f = os.path.join(outdir, name + ".stl")
        print(" STL", name, B.m.SaveAs3(f, 0, 1), flush=True)
        sw.CloseDoc(B.m.GetTitle())


if __name__ == "__main__":
    for d in (sw.GetDocuments() or []):
        t = W("IModelDoc2", d).GetTitle()
        if t.startswith("零件") or t.startswith("搬运机械臂"):
            sw.CloseDoc(t)
    keepT = {k: sw.GetUserPreferenceToggle(k) for k in (69, 71, 72)}
    keepQ = sw.GetUserPreferenceIntegerValue(78)
    try:
        sw.SetUserPreferenceIntegerValue(305, 0)
        sw.SetUserPreferenceIntegerValue(99, 0xFFFFFF)
        sw.SetUserPreferenceToggle(131, False)
        sw.SetUserPreferenceToggle(69, True)    # 二进制 STL
        sw.SetUserPreferenceToggle(71, True)    # 不平移到正空间 (保留模型坐标)
        sw.SetUserPreferenceToggle(72, True)    # 所有实体存为一个文件
        sw.SetUserPreferenceIntegerValue(78, 1) # 粗糙品质, 减小文件
        POSE = (65, -100, -55)
        for explode, name in [(False, "搬运机械臂5轴_装配"), (True, "搬运机械臂5轴_爆炸")]:
            t = time.time()
            B = B5(explode); build_all(B, *POSE)
            print(name, "实体数", len(B._bodies()), "%.0fs" % (time.time() - t), flush=True)
            print(name, "save:", B.m.SaveAs3(os.path.join(HERE, name + ".SLDPRT"), 0, 1), flush=True)
            render(B.m, os.path.join(HERE, name + "_渲染.png"), os.path.join(HERE, name + "_线图.png"))
        export_stl()
    finally:
        sw.SetUserPreferenceIntegerValue(305, 3)
        sw.SetUserPreferenceIntegerValue(99, 13813955)
        sw.SetUserPreferenceToggle(131, True)
        for k, v in keepT.items():
            sw.SetUserPreferenceToggle(k, v)
        sw.SetUserPreferenceIntegerValue(78, keepQ)
        print("已恢复 SolidWorks 设置", flush=True)
