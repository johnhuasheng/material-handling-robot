%% 五轴搬运机械臂 MATLAB 仿真 (Robotics System Toolbox)
%  内容: 建模校验 -> 逆解验证 -> 工作空间 -> 货物搬运轨迹 -> 逆动力学与驱动校核 -> 动画
%  运行: 在本文件夹执行 sim_main ; 输出图片到 ../图片, 动画与数据到本文件夹
clear; close all; clc
here = fileparts(mfilename('fullpath')); cd(here);
figDir = fullfile(here, '..', '图片'); if ~isfolder(figDir), mkdir(figDir); end
meshDir = fullfile(here, '..', '三维模型', 'STL');
global LOG; LOG = fopen(fullfile(here, 'results_matlab.txt'), 'w', 'n', 'UTF-8');
set(groot, 'defaultAxesFontName', 'Times New Roman', 'defaultTextFontName', 'Times New Roman', ...
    'defaultLegendFontName', 'Times New Roman', 'defaultConstantLineFontName', 'Times New Roman', ...
    'defaultAxesFontSize', 7.5, 'defaultTextFontSize', 7.5, 'defaultLineLineWidth', 0.9, ...
    'defaultAxesLineWidth', 0.6, 'defaultAxesTickDir', 'in', 'defaultAxesBox', 'on', ...
    'defaultFigureColor', 'w');
P = params5();
LS = {'-', '--', '-.', ':', '-'};  LC = {'k', 'k', 'k', 'k', [0.55 0.55 0.55]};

%% 1 模型建立与校验
say('=== D-H 参数 (a/m, alpha/deg, d/m, theta偏置/deg) ===\n');
for i = 1:5
    say('%d: a=%.3f alpha=%g d=%.3f off=%g 范围[%g, %g]\n', i, P.a(i), rad2deg(P.alpha(i)), P.d(i), ...
        rad2deg(P.off(i)), rad2deg(P.qmin(i)), rad2deg(P.qmax(i)));
end
[r0, vis] = build_robot5(P, 0, meshDir);     % 空载 (vis: 网格材质信息)
rL = build_robot5(P, P.mload, meshDir);      % 夹持货箱
rng(2026);
e = 0;
for k = 1:200
    q = P.qmin + rand(1,5).*(P.qmax - P.qmin);
    T1 = fk5(q, P); T2 = getTransform(r0, q + P.off, 'link5');
    e = max(e, norm(T1 - T2, 'fro'));
end
say('自编 D-H 正解与刚体树模型最大偏差: %.2e\n', e);

% D-H 坐标系示意图 (q = [0 60 -75 -55 0] deg)
qs = deg2rad([0 60 -75 -55 0]); [~, Ts] = fk5(qs, P);
f = figure('Units','centimeters','Position',[2 2 8 6.6], 'Visible', 'off'); ax = axes(f); hold on
O = squeeze(Ts(1:3,4,:))' * 1e3;
plot3([0 0], [0 0], [0 P.d1*1e3], 'k-', 'LineWidth', 2.2);
plot3(O(2:end,1), O(2:end,2), O(2:end,3), 'k-', 'LineWidth', 2.2);
plot3(O(2:5,1), O(2:5,2), O(2:5,3), 'ko', 'MarkerFaceColor', 'w', 'MarkerSize', 4);
L = 45;
for i = [1 2 3 4 6]
    o = O(i,:); R = Ts(1:3,1:3,i);
    quiver3(o(1), o(2), o(3), R(1,1)*L, R(2,1)*L, R(3,1)*L, 0, 'k-', 'LineWidth', 0.6, 'MaxHeadSize', 0.5);
    quiver3(o(1), o(2), o(3), R(1,3)*L, R(2,3)*L, R(3,3)*L, 0, 'k--', 'LineWidth', 0.6, 'MaxHeadSize', 0.5);
    text(o(1)+R(1,1)*L*1.15, o(2)+R(2,1)*L*1.15, o(3)+R(3,1)*L*1.15, sprintf('x_%d', i-1), 'FontSize', 7);
    text(o(1)+R(1,3)*L*1.15, o(2)+R(2,3)*L*1.15, o(3)+R(3,3)*L*1.15, sprintf('z_%d', i-1), 'FontSize', 7);
end
th = linspace(0, 2*pi, 60); plot3(70*cos(th), 70*sin(th), 0*th, 'k-', 'LineWidth', 0.5);
grid on; axis equal; view(-25, 18); xlabel('x/mm'); ylabel('y/mm'); zlabel('z/mm');
exportgraphics(f, fullfile(figDir, 'm_dh_frames.png'), 'Resolution', 600); close(f);

%% 2 逆运动学验证 (几何解析解 vs 数值迭代解)
N = 2000; ep = zeros(N,1); er = ep; n = 0; tA = 0;
while n < N
    q = P.qmin + rand(1,5).*(P.qmax - P.qmin);
    [~, Ts] = fk5(q, P); pw = Ts(1:3,4,4);
    if q(3) > 0 || hypot(pw(1), pw(2)) < 0.02 || dot(pw(1:2), [cos(q(1)) sin(q(1))]) <= 0, continue; end  % 肘部向上、腕心位于基座前方
    T = fk5(q, P);
    tic; qi = ik5(T, P); tA = tA + toc;
    Ti = fk5(qi, P); n = n + 1;
    ep(n) = norm(Ti(1:3,4) - T(1:3,4)); er(n) = norm(Ti(1:3,1:3) - T(1:3,1:3), 'fro');
end
say('解析逆解 %d 组: 位置误差最大 %.2e m, 姿态误差最大 %.2e, 平均耗时 %.3f ms\n', N, max(ep), max(er), tA/N*1e3);
ikn = inverseKinematics('RigidBodyTree', r0);
wts = [0.25 0.25 0.25 1 1 1]; tN = 0; epn = zeros(50,1);
for k = 1:50
    q = P.qmin + rand(1,5).*(P.qmax - P.qmin); q(3) = -abs(q(3));
    T = fk5(q, P);
    tic; qs = ikn('link5', T, wts, homeConfiguration(r0)); tN = tN + toc;
    Ts = getTransform(r0, qs, 'link5'); epn(k) = norm(Ts(1:3,4) - T(1:3,4));
end
say('数值逆解(inverseKinematics) 50 组: 位置误差中位数 %.2e m, 平均耗时 %.2f ms\n', median(epn), tN/50*1e3);

%% 3 工作空间 (蒙特卡洛)
M = 30000; W = zeros(M,3);
for k = 1:M
    q = P.qmin + rand(1,5).*(P.qmax - P.qmin);
    T = fk5(q, P); W(k,:) = T(1:3,4)';
end
r = hypot(W(:,1), W(:,2));
say('工作空间: 最大水平半径 %.1f mm, 高度范围 [%.1f, %.1f] mm\n', max(r)*1e3, min(W(:,3))*1e3, max(W(:,3))*1e3);
f = figure('Units','centimeters','Position',[2 2 8 3.9]);
subplot(1,2,1); scatter(W(:,1)*1e3, W(:,2)*1e3, 0.3, 'k', 'filled', 'MarkerFaceAlpha', 0.15);
axis equal; xlabel('x/mm'); ylabel('y/mm'); title(zh('(a) 俯视图'), 'FontWeight', 'normal');
subplot(1,2,2); scatter(r*1e3, W(:,3)*1e3, 0.3, 'k', 'filled', 'MarkerFaceAlpha', 0.15); hold on
yline(0, '--k', 'LineWidth', 0.5); axis equal; xlabel('r/mm'); ylabel('z/mm'); title(zh('(b) 径向截面'), 'FontWeight', 'normal');
exportgraphics(f, fullfile(figDir, 'm_workspace.png'), 'Resolution', 600); close(f);

%% 4 货物搬运任务轨迹规划
pA = [0.28 -0.16 0.025]; psiA = deg2rad(30);         % 取货点 (货箱中心) 与货箱偏转角
pB = [0.05  0.30 0.100]; psiB = deg2rad(90);         % 放货点 (托盘上货箱中心), 货箱对正托盘边
lift = 0.10;
Tg = @(p, psi) [[cos(psi); sin(psi); 0], [sin(psi); -cos(psi); 0], [0; 0; -1], p(:); 0 0 0 1];
qHome = deg2rad([0 90 -90 -90 0]);
pts = struct('A', pA, 'Au', pA + [0 0 lift], 'B', pB, 'Bu', pB + [0 0 lift]);
ikA  = ik5(Tg(pts.Au, psiA), P); ikB = ik5(Tg(pts.Bu, psiB), P);
for nm = ["A" "Au" "B" "Bu"]
    psi = psiA; if startsWith(nm, "B"), psi = psiB; end
    [q, ok] = ik5(Tg(pts.(nm), psi), P);
    say('%-3s p=(%5.0f,%5.0f,%5.0f) mm -> q=[%s] deg, 可达=%d\n', nm, pts.(nm)*1e3, ...
        sprintf('%7.1f', rad2deg(q)), ok);
end
dt = 0.01;
% 段: {类型, 起点, 终点, 时长, 名称, 是否夹持}  J=关节五次多项式, C=笛卡尔直线, W=停留
seg = { 'J', qHome,  ikA,   2.0, '移至取货点上方', 0
        'C', pts.Au, pts.A, 1.2, '竖直下降',       0
        'W', [],     [],    0.6, '夹紧货箱',       0
        'C', pts.A,  pts.Au,1.2, '竖直提升',       1
        'J', ikA,    ikB,   2.5, '转运并旋转对正', 1
        'C', pts.Bu, pts.B, 1.2, '竖直下降',       1
        'W', [],     [],    0.6, '松开货箱',       1
        'C', pts.B,  pts.Bu,1.2, '竖直提升',       0
        'J', ikB,    qHome, 2.0, '返回初始位姿',   0 };
t = []; Q = []; LOAD = []; bnd = 0; qlast = qHome; t0 = 0;
for s = 1:size(seg,1)
    [ty, a, b, T, ~, ld] = seg{s,:};
    tt = (0:dt:T-dt)'; tau = tt / T; sp = 10*tau.^3 - 15*tau.^4 + 6*tau.^5;
    switch ty
        case 'J'
            dq = atan2(sin(b - a), cos(b - a));
            q = a + sp .* dq;
        case 'C'
            psi = psiA; if isequal(b, pts.Bu) || isequal(b, pts.B), psi = psiB; end
            q = zeros(numel(tt), 5);
            for k = 1:numel(tt)
                q(k,:) = ik5(Tg(a + sp(k)*(b - a), psi), P);
            end
        case 'W'
            q = repmat(qlast, numel(tt), 1);
    end
    t = [t; t0 + tt]; Q = [Q; q]; LOAD = [LOAD; ld*ones(numel(tt),1)];
    qlast = q(end,:); t0 = t0 + T; bnd(end+1) = t0; %#ok<SAGROW>
end
Qd = gradient(Q', dt)'; Qdd = gradient(Qd', dt)';
say('搬运周期 %.1f s; 关节最大角速度 [%s] deg/s; 最大角加速度 [%s] deg/s^2\n', t0, ...
    sprintf('%6.1f', rad2deg(max(abs(Qd)))), sprintf('%7.1f', rad2deg(max(abs(Qdd)))));
inlim = all(Q >= P.qmin - 1e-6, 'all') && all(Q <= P.qmax + 1e-6, 'all');
say('全程关节角均在限位内: %d\n', inlim);
TCP = zeros(numel(t), 3);
for k = 1:numel(t), T = fk5(Q(k,:), P); TCP(k,:) = T(1:3,4)'; end
% 直线段直线度
dev = 0;
for s = find(strcmp(seg(:,1), 'C'))'
    idx = t >= bnd(s) - 1e-9 & t < bnd(s+1) - 1e-9;
    a = seg{s,2}; b = seg{s,3}; u = (b - a) / norm(b - a);
    v = TCP(idx,:) - a; dev = max(dev, max(vecnorm(v - (v*u').*u, 2, 2)));
end
say('笛卡尔直线段最大偏离 %.2e mm\n', dev*1e3);

%% 5 逆动力学: 关节驱动力矩
TAU = zeros(size(Q));
for k = 1:numel(t)
    rb = r0; if LOAD(k), rb = rL; end
    TAU(k,:) = inverseDynamics(rb, Q(k,:) + P.off, Qd(k,:), Qdd(k,:));
end
tauS = gravityTorque(rL, [0 0 0 0 0] + P.off);           % 最不利静态工况: 臂水平伸展并夹持货箱
say('=== 驱动校核 ===\n');
for i = 1:5
    need = max(max(abs(TAU(:,i))), abs(tauS(i)));
    say('J%d %-22s 轨迹峰值 %.3f N·m, 水平伸展静力矩 %.3f N·m, 可用输出 %.2f N·m, 安全系数 %.1f\n', ...
        i, P.drive.name{i}, max(abs(TAU(:,i))), abs(tauS(i)), P.drive.Tout(i), P.drive.Tout(i)/need);
end

% 步进脉冲频率 (200 步/转, 16 细分)
spr = 200*16*P.drive.ratio/(2*pi);
fmax = spr .* max(abs(Qd));
say('各轴最大步进脉冲频率 [%s] kHz\n', sprintf('%6.2f', fmax/1e3));
say('各轴末端分辨率(1 微步) [%s] deg\n', sprintf('%9.5f', rad2deg(1./spr)));
% 减速器回差引起的末端定位误差 (蒙特卡洛): 行星 15 arcmin, 谐波 1 arcmin, 同步带+行星 18 arcmin
bl = deg2rad([15 1 18 15 15]/60);
Ne = 20000; eTCP = zeros(Ne,1); n = 0;
while n < Ne
    q = P.qmin + rand(1,5).*(P.qmax - P.qmin);
    T = fk5(q, P); if T(3,4) < 0, continue; end
    n = n + 1; Tq = fk5(q + (rand(1,5) - 0.5) .* bl, P);
    eTCP(n) = norm(Tq(1:3,4) - T(1:3,4));
end
Th = fk5(qHome, P); eH = zeros(2000,1);
for k = 1:2000, Tq = fk5(qHome + (rand(1,5) - 0.5).*bl, P); eH(k) = norm(Tq(1:3,4) - Th(1:3,4)); end
say('回差引起末端误差: 平均 %.3f mm, 95%%分位 %.3f mm, 最大 %.3f mm; 取货点附近平均 %.3f mm\n', ...
    mean(eTCP)*1e3, prctile(eTCP,95)*1e3, max(eTCP)*1e3, mean(eH)*1e3);
f = figure('Units','centimeters','Position',[2 2 8 4.2], 'Visible', 'off');
histogram(eTCP*1e3, 50, 'FaceColor', [0.6 0.6 0.6], 'EdgeColor', 'k', 'LineWidth', 0.3);
xline(mean(eTCP)*1e3, 'k--', zh('平均值'), 'LabelVerticalAlignment', 'top', 'FontSize', 7.5, 'Interpreter', 'tex');
xline(prctile(eTCP,95)*1e3, 'k-.', zh('95%分位数'), 'LabelVerticalAlignment', 'top', 'FontSize', 7.5, 'Interpreter', 'tex');
xlabel(zh('末端定位误差/mm')); ylabel(zh('样本数'));
exportgraphics(f, fullfile(figDir, 'm_error.png'), 'Resolution', 600); close(f);

%% 6 曲线图
f = figure('Units','centimeters','Position',[2 2 8 9.2]);
labs = {'\theta_1','\theta_2','\theta_3','\theta_4','\theta_5'};
Y = {rad2deg(Q), rad2deg(Qd), rad2deg(Qdd)}; YL = {'角度/(°)','角速度/(°·s^{-1})','角加速度/(°·s^{-2})'};
for r_ = 1:3
    ax = subplot(3,1,r_); hold on
    for i = 1:5, plot(t, Y{r_}(:,i), 'LineStyle', LS{i}, 'Color', LC{i}); end
    for b = bnd(2:end-1), xline(b, 'Color', [0.75 0.75 0.75], 'LineWidth', 0.4); end
    ylabel(zh(YL{r_})); xlim([0 t0]); if r_ < 3, set(ax, 'XTickLabel', []); end
end
xlabel(zh('时间/s')); subplot(3,1,1);
legend(labs, 'Orientation', 'horizontal', 'Location', 'northoutside', 'Box', 'off');
exportgraphics(f, fullfile(figDir, 'm_joint_traj.png'), 'Resolution', 600); close(f);

f = figure('Units','centimeters','Position',[2 2 8 5.2]); hold on
hl = gobjects(1,5);
for i = 1:5, hl(i) = plot(t, TAU(:,i), 'LineStyle', LS{i}, 'Color', LC{i}); end
yl = ylim; ld = find(diff([0; LOAD; 0]));
hp = patch([t(ld(1)) t(ld(2)-1) t(ld(2)-1) t(ld(1))], [yl(1) yl(1) yl(2) yl(2)], [0.9 0.9 0.9], ...
    'EdgeColor', 'none'); uistack(hp, 'bottom'); ylim(yl);
xlabel(zh('时间/s')); ylabel(zh('关节驱动转矩/(N·m)')); xlim([0 t0]);
legend([hp hl], [zh({'夹持段'}) compose('\\tau_%d', 1:5)], 'Location', 'northoutside', 'Box', 'off', 'NumColumns', 3);
exportgraphics(f, fullfile(figDir, 'm_torque.png'), 'Resolution', 600); close(f);

%% 6b 插值方法对比: 转运段 (A'->B') 底座关节的三次与五次多项式
sT = find(strcmp(seg(:,5), '转运并旋转对正')); Tt = seg{sT,4};
q0 = ikA(1); qf = ikB(1); dQ = atan2(sin(qf - q0), cos(qf - q0));
tc = linspace(0, Tt, 1001)'; tau = tc / Tt; pad = 0.3;
cub.v = dQ/Tt*(6*tau - 6*tau.^2);          cub.a = dQ/Tt^2*(6 - 12*tau);              cub.j = dQ/Tt^3*(-12)*ones(size(tau));
qui.v = dQ/Tt*(30*tau.^2 - 60*tau.^3 + 30*tau.^4); qui.a = dQ/Tt^2*(60*tau - 180*tau.^2 + 120*tau.^3);
qui.j = dQ/Tt^3*(60 - 360*tau + 360*tau.^2);
tp = [-pad; 0; tc; Tt; Tt + pad]; z2 = [0; 0];
f = figure('Units','centimeters','Position',[2 2 8 8.2], 'Visible', 'off');
nm = {'v', 'a', 'j'}; yl = {{'角速度', '/(°·s^{-1})'}, {'角加速度', '/(°·s^{-2})'}, {'加加速度', '/(°·s^{-3})'}};
for r_ = 1:3
    ax = subplot(3,1,r_); hold on
    yc = rad2deg([z2; cub.(nm{r_}); z2]); yq = rad2deg([z2; qui.(nm{r_}); z2]);
    if r_ == 3, yc(2) = NaN; yc(end-1) = NaN; end      % 三次多项式在起止点加加速度为冲激
    plot(tp, yc, 'k--'); plot(tp, yq, 'k-'); ylabel(zh(yl{r_})); xlim([-pad Tt + pad]);
    if r_ < 3, set(ax, 'XTickLabel', []); end
end
xlabel(zh('时间/s')); subplot(3,1,1); legend(zh({'三次多项式', '五次多项式'}), 'Location', 'northoutside', 'Box', 'off', 'Orientation', 'horizontal');
exportgraphics(f, fullfile(figDir, 'm_poly.png'), 'Resolution', 600); close(f);
say('转运段底座关节 (dq=%.1f deg, T=%.1f s): 三次 v_max=%.1f a_max=%.1f(起止阶跃) j=%.1f; 五次 v_max=%.1f a_max=%.1f j_max=%.1f (起止为 0 加速度)\n', ...
    rad2deg(dQ), Tt, rad2deg(max(abs(cub.v))), rad2deg(max(abs(cub.a))), rad2deg(abs(cub.j(1))), ...
    rad2deg(max(abs(qui.v))), rad2deg(max(abs(qui.a))), rad2deg(max(abs(qui.j))));

%% 6c 可操作度 (远离奇异位形的程度)
Wm = zeros(numel(t),1);
for k = 1:numel(t)
    J = geometricJacobian(r0, Q(k,:) + P.off, 'link5'); Jv = J(4:6,:);
    Wm(k) = sqrt(det(Jv*Jv'));
end
Wr = zeros(5000,1);
for k = 1:5000
    q = P.qmin + rand(1,5).*(P.qmax - P.qmin);
    J = geometricJacobian(r0, q + P.off, 'link5'); Jv = J(4:6,:); Wr(k) = sqrt(det(Jv*Jv'));
end
wmax = max(Wr);
say('可操作度: 轨迹最小 %.4g, 平均 %.4g, 工作空间最大 %.4g; 轨迹最小值为最大值的 %.1f%%\n', min(Wm), mean(Wm), wmax, 100*min(Wm)/wmax);
f = figure('Units','centimeters','Position',[2 2 8 4.4], 'Visible', 'off'); hold on
plot(t, Wm/wmax, 'k-');
for b = bnd(2:end-1), xline(b, 'Color', [0.75 0.75 0.75], 'LineWidth', 0.4); end
yline(min(Wm)/wmax, 'k--', zh(sprintf('最小值 %.2f', min(Wm)/wmax)), 'LabelHorizontalAlignment', 'center', 'FontSize', 7.5, 'Interpreter', 'tex');
xlabel(zh('时间/s')); ylabel(zh('归一化可操作度')); xlim([0 t0]); ylim([0 1]);
exportgraphics(f, fullfile(figDir, 'm_manip.png'), 'Resolution', 600); close(f);

%% 6d 原始数据导出 (支撑材料)
dataDir = fullfile(here, '数据'); if ~isfolder(dataDir), mkdir(dataDir); end
segName = strings(numel(t),1); for k = 1:numel(t), segName(k) = seg{find(t(k) >= bnd - 1e-9, 1, 'last'), 5}; end
Ttr = array2table([t rad2deg(Q) rad2deg(Qd) rad2deg(Qdd) TAU TCP*1e3 LOAD Wm/wmax], 'VariableNames', ...
    [{'t_s'}, compose('q%d_deg', 1:5), compose('dq%d_deg_s', 1:5), compose('ddq%d_deg_s2', 1:5), ...
     compose('tau%d_Nm', 1:5), {'x_mm', 'y_mm', 'z_mm', 'load', 'manip_norm'}]);
Ttr.segment = segName;
writetable(Ttr, fullfile(dataDir, 'trajectory_100Hz.csv'), 'Encoding', 'UTF-8');
kp = ["Home"; "A"; "A'"; "B"; "B'"];
qk = [qHome; ik5(Tg(pts.A,psiA),P); ikA; ik5(Tg(pts.B,psiB),P); ikB];
pk = zeros(5,3); for j = 1:5, Tj = fk5(qk(j,:), P); pk(j,:) = Tj(1:3,4)'*1e3; end
writetable([table(kp, 'VariableNames', {'point'}) array2table([pk rad2deg(qk)], 'VariableNames', ...
    [{'x_mm','y_mm','z_mm'}, compose('q%d_deg', 1:5)])], fullfile(dataDir, 'keypoints.csv'), 'Encoding', 'UTF-8');
writetable(array2table(W*1e3, 'VariableNames', {'x_mm','y_mm','z_mm'}), fullfile(dataDir, 'workspace_samples.csv'));
writetable(array2table(eTCP*1e3, 'VariableNames', {'err_mm'}), fullfile(dataDir, 'backlash_error_samples.csv'));
writetable(array2table([(1:5)' P.drive.Tm' P.drive.ratio' P.drive.eta' P.drive.Tout' max(abs(TAU))' abs(tauS(:)) ...
    (max(max(abs(TAU)), abs(tauS(:)'))') (P.drive.Tout ./ max(max(abs(TAU)), abs(tauS(:)')))' (fmax/1e3)'], 'VariableNames', ...
    {'joint','Tm_Nm','ratio','eta','Tout_Nm','tau_traj_peak_Nm','tau_static_Nm','tau_need_Nm','safety','fstep_max_kHz'}), ...
    fullfile(dataDir, 'drive_check.csv'));
say('原始数据已导出到 数据/*.csv\n');

%% 7 搬运过程动画与关键帧
scene = @(ax) draw_scene(ax, pA, psiA, pB, P);
Tbox0 = [axang2rotm([0 0 1 psiA]) pA'; 0 0 0 1];
kG = find(t >= bnd(4) - 1e-9, 1);                    % 夹紧完成时刻
Tg2b = fk5(Q(kG,:), P) \ Tbox0;                      % 夹爪 -> 货箱 相对位姿
boxPose = @(k) box_pose(k, Q, LOAD, t, bnd, Tbox0, Tg2b, P);
% 动画 (GIF + MP4)
f = figure('Units','pixels','Position',[50 50 640 512], 'Visible', 'off');
ax = axes(f); scene(ax); hb = cuboid(ax, Tbox0, P.cargo, [0.85 0.55 0.2]);
htr = plot3(ax, nan, nan, nan, 'Color', [0.2 0.4 0.8], 'LineWidth', 1);
gif = fullfile(here, '搬运仿真动画.gif'); vw = VideoWriter(fullfile(here, '搬运仿真动画.mp4'), 'MPEG-4');
vw.FrameRate = 20; open(vw); step = 5; first = true;
for k = 1:step:numel(t)
    show(rL, Q(k,:) + P.off, 'Parent', ax, 'PreservePlot', false, 'Frames', 'off', 'FastUpdate', true);
    if first, fix_view(ax); camzoom(ax, 1.25); colorize_robot(ax, vis); end
    set_cuboid(hb, boxPose(k), P.cargo);
    set(htr, 'XData', TCP(1:k,1), 'YData', TCP(1:k,2), 'ZData', TCP(1:k,3));
    title(ax, sprintf('t = %.2f s   %s', t(k), seg{find(t(k) >= bnd, 1, 'last'), 5}), 'FontSize', 11);
    drawnow; kill_triad(f, ax); fr = getframe(f); writeVideo(vw, fr);
    [im, cm] = rgb2ind(fr.cdata, 64, 'nodither');
    if first, imwrite(im, cm, gif, 'gif', 'LoopCount', inf, 'DelayTime', step*dt); first = false;
    else, imwrite(im, cm, gif, 'gif', 'WriteMode', 'append', 'DelayTime', step*dt); end
end
close(vw); close(f);
% 关键帧 3x2
keyT = [0, bnd(2), bnd(3)+0.3, bnd(5)+1.25, bnd(7)+0.3, bnd(9)+1.0];
keyN = {'(a) 初始位姿','(b) 到达取货点上方','(c) 下降夹紧货箱','(d) 转运并旋转对正','(e) 放置货箱','(f) 返回初始位姿'};
f = figure('Units','centimeters','Position',[2 2 8.2 11.5], 'Visible', 'off');
tl = tiledlayout(f, 3, 2, 'TileSpacing', 'none', 'Padding', 'none');
for j = 1:6
    k = find(t >= keyT(j) - 1e-9, 1); ax = nexttile(tl); scene(ax);
    show(rL, Q(k,:) + P.off, 'Parent', ax, 'PreservePlot', false, 'Frames', 'off'); fix_view(ax); colorize_robot(ax, vis);
    cuboid(ax, boxPose(k), P.cargo, [0.85 0.55 0.2]);
    plot3(ax, TCP(1:k,1), TCP(1:k,2), TCP(1:k,3), 'Color', [0.2 0.4 0.8], 'LineWidth', 0.8);
    title(ax, zh(keyN{j}), 'FontWeight', 'normal', 'FontSize', 7.5); axis(ax, 'off');
end
kill_triad(f, findall(tl, 'Type', 'axes'));
exportgraphics(f, fullfile(figDir, 'm_keyframes.png'), 'Resolution', 600); close(f);
system(sprintf('python "%s"', fullfile(here, '..', '仿真代码', 'tighten_keyframes.py')));   % 压缩子图间空白
% 末端三维路径
f = figure('Units','centimeters','Position',[2 2 8 6.2], 'Visible', 'off'); ax = axes(f); hold on
plot3(TCP(:,1)*1e3, TCP(:,2)*1e3, TCP(:,3)*1e3, 'k-', 'LineWidth', 0.9);
P0 = fk5(qHome, P); lbl = {P0(1:3,4)', 'Home'; pts.A, 'A'; pts.Au, 'A'''; pts.B, 'B'; pts.Bu, 'B'''};
for j = 1:size(lbl,1)
    p = lbl{j,1}*1e3; plot3(p(1), p(2), p(3), 'ko', 'MarkerFaceColor', 'k', 'MarkerSize', 3);
    text(p(1)+12, p(2)+12, p(3)+12, lbl{j,2});
end
grid on; xlabel('x/mm'); ylabel('y/mm'); zlabel('z/mm'); view(-35, 25); axis equal
exportgraphics(f, fullfile(figDir, 'm_tcp_path.png'), 'Resolution', 600); close(f);
say('输出: 搬运仿真动画.gif / .mp4, 图片 m_*.png\n');
fclose(LOG);

%% ---------------- 局部函数 ----------------
function say(varargin)
global LOG
fprintf(varargin{:}); fprintf(LOG, varargin{:});
end

function T = box_pose(k, Q, LOAD, t, bnd, Tbox0, Tg2b, P)
persistent Tlast
if LOAD(k)
    T = fk5(Q(k,:), P) * Tg2b; Tlast = T;
elseif t(k) < bnd(4)
    T = Tbox0;
else
    if isempty(Tlast), T = Tbox0; else, T = Tlast; end
end
end

function draw_scene(ax, pA, psiA, pB, P)
hold(ax, 'on');
patch(ax, [-0.22 0.45 0.45 -0.22], [-0.30 -0.30 0.42 0.42], [0 0 0 0], [0.90 0.90 0.90], 'EdgeColor', 'none');
cuboid(ax, [eye(3) [pB(1); pB(2); (pB(3)-P.cargo/2)/2]; 0 0 0 1], [0.14 0.14 pB(3)-P.cargo/2], [0.55 0.42 0.30]);
% 取货区标记
c = [pA(1) pA(2)]; R = [cos(psiA) -sin(psiA); sin(psiA) cos(psiA)]; s = 0.045;
sq = (R * [-s s s -s -s; -s -s s s -s])' + c;
plot3(ax, sq(:,1), sq(:,2), 0.001*ones(5,1), 'k--', 'LineWidth', 0.6);
fix_view(ax); camlight(ax, 'headlight'); lighting(ax, 'gouraud');
end

function kill_triad(f, keep)
% 删除 show() 生成的坐标系指示小轴
ax = findall(f, 'Type', 'axes'); delete(setdiff(ax, keep));
end

function fix_view(ax)
axis(ax, 'equal'); xlim(ax, [-0.22 0.45]); ylim(ax, [-0.30 0.42]); zlim(ax, [0 0.52]);
view(ax, 115, 24);
end

function h = cuboid(ax, T, s, col)
[V, F] = cub_vf(T, s);
h = patch(ax, 'Vertices', V, 'Faces', F, 'FaceColor', col, 'EdgeColor', [0.25 0.25 0.25], 'LineWidth', 0.3);
end

function set_cuboid(h, T, s)
V = cub_vf(T, s); set(h, 'Vertices', V);
end

function [V, F] = cub_vf(T, s)
if isscalar(s), s = [s s s]; end
c = [-1 -1 -1; 1 -1 -1; 1 1 -1; -1 1 -1; -1 -1 1; 1 -1 1; 1 1 1; -1 1 1] .* (s/2);
V = (T(1:3,1:3) * c' + T(1:3,4))';
F = [1 2 3 4; 5 6 7 8; 1 2 6 5; 2 3 7 6; 3 4 8 7; 4 1 5 8];
end
