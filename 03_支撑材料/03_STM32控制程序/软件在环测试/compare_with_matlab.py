# -*- coding: utf-8 -*-
"""对比 STM32 控制程序主机测试输出 (stm32_host_log.csv) 与 MATLAB 轨迹 (trajectory_100Hz.csv).
STM32 第 s 个运动段第 k 个插补点 (k=1..n) 对应 MATLAB 时刻 t = t_s + k*0.01 s."""
import csv, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "..", "MATLAB仿真", "数据", "trajectory_100Hz.csv")
STM = os.path.join(HERE, "stm32_host_log.csv")
SPR = [200 * 16 * r / (2 * math.pi) for r in (10, 50, 30, 10, 5)]
QH = [0.0, 1.5708, -1.5708, -1.5708, 0.0]
QH_EXACT = [0.0, math.pi / 2, -math.pi / 2, -math.pi / 2, 0.0]
mat = list(csv.DictReader(open(MAT, encoding="utf-8-sig")))
qm = [[math.radians(float(r[f"q{i}_deg"])) for i in range(1, 6)] for r in mat]
stm = list(csv.DictReader(open(STM, encoding="utf-8")))[1:]          # 去掉第 1 行 (初始 Home 状态)
segs = [(0.0, 2.0), (2.0, 1.2), (3.8, 1.2), (5.0, 2.5), (7.5, 1.2), (9.3, 1.2), (10.5, 2.0)]   # 运动段 (起始时刻, 时长)
times = [t0 + k * 0.01 for t0, T in segs for k in range(1, round(T / 0.01) + 1)]
assert len(times) == len(stm), (len(times), len(stm))
err_cmd = [0.0] * 5; err_step = [0.0] * 5; fmax = [0.0] * 5; prev = [0] * 5
rows = []
for t, r in zip(times, stm):
    j = round(t / 0.01)
    ref = qm[j] if j < len(qm) else QH_EXACT                         # t = 12.5 s 为回到 Home
    qc = [float(r[f"q{i}"]) for i in range(1, 6)]
    st = [int(r[f"step{i}"]) for i in range(1, 6)]
    qs = [QH[i] + st[i] / SPR[i] for i in range(5)]                    # 输出步数折算的关节角
    for i in range(5):
        err_cmd[i] = max(err_cmd[i], abs(qc[i] - ref[i]))
        err_step[i] = max(err_step[i], abs(qs[i] - ref[i]))
        fmax[i] = max(fmax[i], abs(st[i] - prev[i]) / 0.01)
    prev = st
    rows.append([f"{t:.2f}"] + [f"{math.degrees(x):.5f}" for x in ref + qc + qs])
with open(os.path.join(HERE, "compare_result.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["t_s"] + [f"matlab_q{i}_deg" for i in range(1, 6)] + [f"stm32_cmd_q{i}_deg" for i in range(1, 6)]
               + [f"stm32_step_q{i}_deg" for i in range(1, 6)])
    w.writerows(rows)
summ = os.path.join(HERE, "compare_summary.txt")
with open(summ, "w", encoding="utf-8") as f:
    f.write(f"对比点数: {len(stm)} (7 个运动段, 插补周期 10 ms)\n")
    f.write("STM32 浮点指令与 MATLAB 双精度轨迹最大偏差 /(°): " + " ".join(f"{math.degrees(e):.4f}" for e in err_cmd) + "\n")
    f.write("STM32 实际输出步数折算角度与 MATLAB 轨迹最大偏差 /(°): " + " ".join(f"{math.degrees(e):.4f}" for e in err_step) + "\n")
    f.write("单个微步对应关节角 /(°): " + " ".join(f"{360 / (2 * math.pi * s) * 1:.5f}" for s in SPR) + "\n")
    f.write("STM32 各轴最大脉冲频率 /kHz: " + " ".join(f"{x / 1e3:.2f}" for x in fmax) + "\n")
print(open(summ, encoding="utf-8").read())
