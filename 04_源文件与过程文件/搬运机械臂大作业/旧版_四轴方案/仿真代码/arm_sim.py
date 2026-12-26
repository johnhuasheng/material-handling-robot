# -*- coding: utf-8 -*-
"""
四自由度桌面搬运机械臂 —— 运动学、轨迹规划与误差分析仿真
运行: python arm_sim.py      (输出图片到 ../图片/, 数据到 results.txt)
依赖: numpy, matplotlib
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "图片")
os.makedirs(FIG, exist_ok=True)
LOG = open(os.path.join(HERE, "results.txt"), "w", encoding="utf-8")


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.write(s + "\n")


# ---------------- 绘图风格: 黑白线型, 六号字(7.5 pt), 宋体 + Times New Roman ----------------
plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"],
    "mathtext.fontset": "stix",
    "font.size": 7.5,
    "axes.linewidth": 0.6,
    "lines.linewidth": 0.9,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.major.width": 0.5,
    "ytick.major.width": 0.5,
    "legend.frameon": False,
    "axes.unicode_minus": False,
    "savefig.dpi": 600,
})
CM = 1 / 2.54
COL_W = 8.0 * CM  # 单栏宽
LS = ["-", "--", "-.", ":"]


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


# ---------------- 机械臂参数 (mm) ----------------
d1, a2, a3, a4 = 75.0, 120.0, 120.0, 90.0
DH = [  # theta_offset, d, a, alpha
    (0.0, d1, 0.0, np.pi / 2),
    (0.0, 0.0, a2, 0.0),
    (0.0, 0.0, a3, 0.0),
    (0.0, 0.0, a4, 0.0),
]
LIM = np.radians([[-90, 90], [0, 180], [-150, 30], [-135, 45]])  # 关节限位
OFFSET = np.array([90, 0, 150, 135])  # 舵机角 = 关节角 + OFFSET (deg)


def dh(theta, d, a, alpha):
    ct, st, ca, sa = np.cos(theta), np.sin(theta), np.cos(alpha), np.sin(alpha)
    return np.array([[ct, -st * ca, st * sa, a * ct],
                     [st, ct * ca, -ct * sa, a * st],
                     [0, sa, ca, d],
                     [0, 0, 0, 1]])


def fk_all(q):
    T = np.eye(4)
    Ts = [T]
    for qi, (off, d, a, al) in zip(q, DH):
        T = T @ dh(qi + off, d, a, al)
        Ts.append(T)
    return Ts


def fk(q):
    return fk_all(q)[-1][:3, 3]


def ik(p, phi=-np.pi / 2, elbow_up=True):
    """几何法逆解. p=(x,y,z) mm, phi 为末端俯仰角(θ2+θ3+θ4)"""
    x, y, z = p
    q1 = np.arctan2(y, x)
    r = np.hypot(x, y)
    rw = r - a4 * np.cos(phi)
    zw = z - d1 - a4 * np.sin(phi)
    D = (rw ** 2 + zw ** 2 - a2 ** 2 - a3 ** 2) / (2 * a2 * a3)
    if abs(D) > 1 + 1e-9:
        raise ValueError("目标点超出工作空间")
    D = np.clip(D, -1.0, 1.0)
    q3 = np.arccos(D) * (-1 if elbow_up else 1)
    q2 = np.arctan2(zw, rw) - np.arctan2(a3 * np.sin(q3), a2 + a3 * np.cos(q3))
    q4 = phi - q2 - q3
    return np.array([q1, q2, q3, q4])


def in_limits(q):
    return np.all(q >= LIM[:, 0] - 1e-9) and np.all(q <= LIM[:, 1] + 1e-9)


# ================= 1. D-H 表与正逆解验证 =================
log("=== D-H 参数 ===")
for i, (off, d, a, al) in enumerate(DH, 1):
    log(f"{i}: theta{i}, d={d}, a={a}, alpha={np.degrees(al):.0f}")

rng = np.random.default_rng(2026)
errs = []
n_ok = 0
while n_ok < 2000:
    q = rng.uniform(LIM[:, 0], LIM[:, 1])
    rp = a2*np.cos(q[1]) + a3*np.cos(q[1]+q[2]) + a4*np.cos(q[1]+q[2]+q[3])
    if q[2] > 0 or rp < 1.0:  # 只取肘部向上、末端位于基座前方的构型
        continue
    p = fk(q)
    phi = q[1] + q[2] + q[3]
    qi = ik(p, phi, elbow_up=True)
    errs.append(np.linalg.norm(fk(qi) - p))
    n_ok += 1
errs = np.array(errs)
log(f"IK 验证 {n_ok} 组: 最大位置误差 {errs.max():.3e} mm, 平均 {errs.mean():.3e} mm")

# ================= 2. 结构简图 (D-H 坐标系) =================
q_home = np.radians([0, 90, -90, -90])
q_show = np.radians([30, 60, -70, -50])
fig = plt.figure(figsize=(COL_W, COL_W * 0.85))
ax = fig.add_subplot(111, projection="3d")
Ts = fk_all(q_show)
P = np.array([T[:3, 3] for T in Ts])
# 底座
th = np.linspace(0, 2 * np.pi, 60)
ax.plot(45 * np.cos(th), 45 * np.sin(th), 0 * th, "k-", lw=0.6)
ax.plot([0, 0], [0, 0], [0, d1], "k-", lw=2.2)
ax.plot(P[1:, 0], P[1:, 1], P[1:, 2], "k-", lw=2.2)
ax.scatter(P[1:-1, 0], P[1:-1, 1], P[1:-1, 2], s=14, c="w", edgecolors="k", depthshade=False, zorder=5)
names = [("关节2", (-60, 0, 5)), ("关节3", (-20, 0, 18)), ("关节4", (10, 0, 12)), ("末端TCP", (10, 0, -25))]
for (x, y, z), (nm, o) in zip(P[1:], names):
    ax.text(x + o[0], y + o[1], z + o[2], nm, fontsize=6.5)
ax.text(-20, -60, 0, "关节1", fontsize=6.5)
# 坐标系
L = 35
for k, T in enumerate([Ts[0], Ts[2], Ts[4]]):
    o = T[:3, 3]
    for j, ls in zip(range(3), ["-", "--", ":"]):
        v = T[:3, j] * L
        ax.plot([o[0], o[0] + v[0]], [o[1], o[1] + v[1]], [o[2], o[2] + v[2]], "k", ls=ls, lw=0.6)
ax.text(40, 0, 0, "$x_0$", fontsize=6.5)
ax.text(0, 0, 38, "$z_0$", fontsize=6.5)
ax.set_xlabel("$x$/mm", labelpad=-6)
ax.set_ylabel("$y$/mm", labelpad=-6)
ax.set_zlabel("$z$/mm", labelpad=-7)
ax.tick_params(pad=-3, labelsize=6)
ax.set_xlim(-50, 250); ax.set_ylim(-50, 250); ax.set_zlim(0, 300)
ax.view_init(22, -60)
for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
    pane.fill = False
save(fig, "fig_structure.png")

# ================= 3. 工作空间 (Monte Carlo) =================
N = 30000
Q = rng.uniform(LIM[:, 0], LIM[:, 1], size=(N, 4))
W = np.array([fk(q) for q in Q])
fig, axs = plt.subplots(1, 2, figsize=(COL_W, COL_W * 0.48))
r = np.hypot(W[:, 0], W[:, 1]) * np.sign(W[:, 0] + 1e-9)
axs[0].scatter(W[:, 0], W[:, 1], s=0.03, c="k", alpha=0.2, rasterized=True)
axs[0].set_xlabel("$x$/mm"); axs[0].set_ylabel("$y$/mm"); axs[0].set_aspect("equal")

rr = np.hypot(W[:, 0], W[:, 1])
axs[1].scatter(rr, W[:, 2], s=0.03, c="k", alpha=0.2, rasterized=True)
axs[1].axhline(0, color="k", lw=0.5, ls="--")
axs[1].set_xlabel("$r$/mm"); axs[1].set_ylabel("$z$/mm"); axs[1].set_aspect("equal")

fig.subplots_adjust(wspace=0.45, bottom=0.28)
fig.text(0.28, 0.0, "(a) 俯视图", ha="center")
fig.text(0.76, 0.0, "(b) 径向截面", ha="center")
save(fig, "fig_workspace.png")
log(f"工作空间: 最大水平半径 {rr.max():.1f} mm, z 范围 [{W[:,2].min():.1f}, {W[:,2].max():.1f}] mm")
mask = W[:, 2] >= 0
log(f"桌面以上(z>=0)最大水平半径 {rr[mask].max():.1f} mm")

# ================= 4. 搬运任务轨迹规划 =================
A = np.array([180.0, -90.0, 15.0]); A_up = A + [0, 0, 60]
B = np.array([110.0, 150.0, 15.0]); B_up = B + [0, 0, 60]
P_home = fk(q_home)
log("Home TCP =", np.round(P_home, 2))
for L in range(3):  # 码垛 3 层可达性校核
    zz = np.linspace(15 + 30 * L, 75 + 30 * L, 30)
    ok = all(in_limits(ik(np.array([B[0], B[1], z]))) for z in zz)
    log(f"码垛第{L+1}层 (z={15+30*L}~{75+30*L} mm) 全程可达且不超限: {ok}")
for nm, p in [("A", A), ("A_up", A_up), ("B", B), ("B_up", B_up)]:
    q = ik(p)
    log(f"{nm} {p} -> 关节角(deg) {np.round(np.degrees(q),2)}, 舵机角 {np.round(np.degrees(q)+OFFSET,1)}, 限位内={in_limits(q)}")


def quintic(q0, q1, T, t):
    s = t / T
    pos = q0 + (q1 - q0) * (10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5)
    vel = (q1 - q0) / T * (30 * s ** 2 - 60 * s ** 3 + 30 * s ** 4)
    acc = (q1 - q0) / T ** 2 * (60 * s - 180 * s ** 2 + 120 * s ** 3)
    return pos, vel, acc


def cubic(q0, q1, T, t):
    s = t / T
    pos = q0 + (q1 - q0) * (3 * s ** 2 - 2 * s ** 3)
    vel = (q1 - q0) / T * (6 * s - 6 * s ** 2)
    acc = (q1 - q0) / T ** 2 * (6 - 12 * s)
    return pos, vel, acc


dt = 0.005
# 段类型: J=关节空间五次多项式, C=笛卡尔直线(五次时间律)+逆解, W=停留(夹爪动作)
segs = [("J", q_home, A_up, 1.5, "移至A上方"),
        ("C", A_up, A, 1.0, "下降"),
        ("W", None, None, 0.5, "夹紧"),
        ("C", A, A_up, 1.0, "提升"),
        ("J", A_up, B_up, 2.0, "转运"),
        ("C", B_up, B, 1.0, "下降"),
        ("W", None, None, 0.5, "松开"),
        ("C", B, B_up, 1.0, "提升"),
        ("J", B_up, q_home, 1.5, "复位")]


tt, QQ, PP = [], [], []
t0 = 0.0
q_last = q_home
bounds = []
for typ, s0, s1, T, nm in segs:
    t = np.arange(0, T, dt)
    if typ == "J":
        qa = q_home if s0 is q_home else ik(s0)
        qb = q_home if s1 is q_home else ik(s1)
        q, _, _ = quintic(qa[None, :], qb[None, :], T, t[:, None])
        q_last = qb
    elif typ == "C":
        sc, _, _ = quintic(0.0, 1.0, T, t)
        q = np.array([ik(s0 + (s1 - s0) * s) for s in sc])
        q_last = ik(s1)
    else:
        q = np.repeat(q_last[None, :], len(t), axis=0)
    tt.append(t + t0); QQ.append(q)
    bounds.append((t0, nm))
    t0 += T
tt = np.concatenate(tt); QQ = np.vstack(QQ)
VV = np.gradient(QQ, dt, axis=0); AA = np.gradient(VV, dt, axis=0)
PP = np.array([fk(q) for q in QQ])
log(f"单次搬运周期 {t0:.1f} s")
log("关节最大角速度(deg/s):", np.round(np.degrees(np.abs(VV).max(0)), 1))
log("关节最大角加速度(deg/s^2):", np.round(np.degrees(np.abs(AA).max(0)), 1))
log("全程关节均在限位内:", all(in_limits(q) for q in QQ))

# 4a 三维路径
fig = plt.figure(figsize=(COL_W, COL_W * 0.8))
ax = fig.add_subplot(111, projection="3d")
ax.plot(PP[:, 0], PP[:, 1], PP[:, 2], "k-", lw=0.9)
lbl = [(P_home, "Home", (-10, -25, 10)), (A, "A", (8, -10, -5)), (B, "B", (8, 5, -5)),
       (A_up, "A′", (8, -12, 6)), (B_up, "B′", (8, 6, 6))]
for p, nm, o in lbl:
    ax.scatter(*p, s=10, c="k", depthshade=False)
    ax.text(p[0] + o[0], p[1] + o[1], p[2] + o[2], nm, fontsize=7)
ax.set_xlabel("$x$/mm", labelpad=-6); ax.set_ylabel("$y$/mm", labelpad=-6); ax.set_zlabel("$z$/mm", labelpad=-7)
ax.tick_params(pad=-3, labelsize=6)
ax.set_xlim(80, 220); ax.set_ylim(-120, 180); ax.set_zlim(0, 120)
ax.set_box_aspect((140, 300, 120)); ax.set_xticks([100, 150, 200])
ax.view_init(28, -125)
for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
    pane.fill = False
save(fig, "fig_path3d.png")

# 4b 关节角/角速度/角加速度
fig, axs = plt.subplots(3, 1, figsize=(COL_W, COL_W * 1.15), sharex=True)
lab = [r"$\theta_1$", r"$\theta_2$", r"$\theta_3$", r"$\theta_4$"]
for j in range(4):
    axs[0].plot(tt, np.degrees(QQ[:, j]), "k", ls=LS[j], label=lab[j])
    axs[1].plot(tt, np.degrees(VV[:, j]), "k", ls=LS[j])
    axs[2].plot(tt, np.degrees(AA[:, j]), "k", ls=LS[j])
axs[0].set_ylabel("角度/(°)"); axs[1].set_ylabel("角速度/(°·s⁻¹)"); axs[2].set_ylabel("角加速度/(°·s⁻²)")
axs[2].set_xlabel("时间/s")
axs[0].legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.28), fontsize=7, handlelength=2.2)
for a_ in axs:
    for b, _ in bounds[1:]:
        a_.axvline(b, color="0.6", lw=0.4)
    a_.set_xlim(0, t0)
fig.align_ylabels(axs)
fig.subplots_adjust(hspace=0.12)
save(fig, "fig_joint_traj.png")

# 4c 三次 vs 五次 (转运段, 关节1)
qa, qb = ik(A_up), ik(B_up); T = 2.0
t = np.linspace(0, T, 801)
tp = np.concatenate([[-0.3, 0], t, [T, T + 0.3]])
fig, axs = plt.subplots(2, 1, figsize=(COL_W, COL_W * 0.72), sharex=True)
for f, ls, nm in [(cubic, "--", "三次多项式"), (quintic, "-", "五次多项式")]:
    p, v, a = f(qa[0], qb[0], T, t)
    v = np.concatenate([[0, 0], v, [0, 0]]); a = np.concatenate([[0, 0], a, [0, 0]])
    axs[0].plot(tp, np.degrees(v), "k", ls=ls, label=nm)
    axs[1].plot(tp, np.degrees(a), "k", ls=ls, label=nm)
axs[0].set_ylabel("角速度/(°·s⁻¹)"); axs[1].set_ylabel("角加速度/(°·s⁻²)")
axs[1].set_xlabel("时间/s"); axs[0].legend(loc="upper right", fontsize=7)
fig.align_ylabels(axs)
save(fig, "fig_cubic_vs_quintic.png")
_, _, ac = cubic(qa[0], qb[0], T, np.array([0.0, T]))
_, _, aq = quintic(qa[0], qb[0], T, np.array([0.0, T]))
log(f"转运段关节1: 三次多项式起止加速度 {np.degrees(ac).round(1)} deg/s^2 (阶跃), 五次 {np.degrees(aq).round(6)}")
_, _, aq_all = quintic(qa[0], qb[0], T, t); _, _, ac_all = cubic(qa[0], qb[0], T, t)
log(f"转运段关节1 峰值加速度: 三次 {np.degrees(abs(ac_all)).max():.1f}, 五次 {np.degrees(abs(aq_all)).max():.1f} deg/s^2")

# ================= 5. 舵机分辨率引起的末端定位误差 =================
def tcp_err(step_deg, n=20000):
    out = []
    while len(out) < n:
        q = rng.uniform(LIM[:, 0], LIM[:, 1])
        p = fk(q)
        if p[2] < 0:
            continue
        dq = rng.uniform(-0.5, 0.5, 4) * np.radians(step_deg)
        out.append(np.linalg.norm(fk(q + dq) - p))
    return np.array(out)


e1 = tcp_err(1.0)          # Servo.write(): 1° 步长
e2 = tcp_err(180 / 1856)   # writeMicroseconds(): 544~2400 µs, 1 µs ≈ 0.097°
log(f"写角度(1°) 末端误差: 平均 {e1.mean():.2f} mm, 95% {np.percentile(e1,95):.2f} mm, 最大 {e1.max():.2f} mm")
log(f"写脉宽(0.09°) 末端误差: 平均 {e2.mean():.3f} mm, 95% {np.percentile(e2,95):.3f} mm, 最大 {e2.max():.3f} mm")
fig, ax = plt.subplots(figsize=(COL_W, COL_W * 0.5))
bins = np.linspace(0, e1.max(), 45)
ax.hist(e1, bins=bins, histtype="step", color="k", ls="--", label="Servo.write(), 1°")
ax.hist(e2, bins=bins, histtype="stepfilled", color="0.55", label="writeMicroseconds(), 0.097°")
ax.set_xlabel("末端定位误差/mm"); ax.set_ylabel("样本数")
ax.legend(fontsize=6.5)
save(fig, "fig_error_hist.png")

# ================= 6. 舵机静力矩校核 =================
g = 9.81
m_l2, m_l3 = 0.035, 0.030          # 连杆(铝合金支架)质量 kg
m_s3, m_s4 = 0.055, 0.0134         # 肘部 MG996R, 腕部 MG90S
m_grip, m_load = 0.045, 0.100      # 夹爪组件(含 MG90S), 额定负载
# 最不利工况: 臂完全水平伸展
items_sh = [(m_l2, a2 / 2), (m_s3, a2), (m_l3, a2 + a3 / 2), (m_s4, a2 + a3), (m_grip, a2 + a3 + a4 / 2), (m_load, a2 + a3 + a4)]
items_el = [(m_l3, a3 / 2), (m_s4, a3), (m_grip, a3 + a4 / 2), (m_load, a3 + a4)]
items_wr = [(m_grip, a4 / 2), (m_load, a4)]
servo = {"肩部 DS3218": 20.0, "肘部 MG996R": 11.0, "腕部 MG90S": 2.2}  # kgf·cm @6V
log("=== 静力矩校核 (水平伸展, 负载 100 g) ===")
for (nm, rated), items in zip(servo.items(), [items_sh, items_el, items_wr]):
    Tq = sum(m * l for m, l in items) / 10  # kg·mm -> kgf·cm
    log(f"{nm}: 需求 {Tq:.2f} kgf·cm = {Tq*g/100:.3f} N·m, 额定 {rated} kgf·cm, 安全系数 {rated/Tq:.2f}")
# 底座: 转动惯量估算 (绕 z 轴, 臂水平伸展)
J = sum(m * (l / 1000) ** 2 for m, l in items_sh)
amax = np.abs(AA[:, 0]).max()
log(f"底座转动惯量 J≈{J*1e4:.2f} kg·cm^2, 最大角加速度 {np.degrees(amax):.1f} deg/s^2, 惯性力矩 {J*amax:.4f} N·m (MG996R 额定 1.08 N·m)")

LOG.close()
