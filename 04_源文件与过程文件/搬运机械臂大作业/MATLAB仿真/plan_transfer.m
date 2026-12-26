function S = plan_transfer(P)
%PLAN_TRANSFER 货箱搬运任务的轨迹规划 (与 sim_main 第 4 节相同)
%   返回结构体 S: t, Q(运动学关节角), LOAD(是否夹持), bnd(段边界时刻), name(段名称),
%                 pA, psiA, pB, psiB, Tbox0(货箱初始位姿), Tg2b(夹爪->货箱), TCP
S.pA = [0.28 -0.16 0.025]; S.psiA = deg2rad(30);
S.pB = [0.05  0.30 0.100]; S.psiB = deg2rad(90);
lift = 0.10;
Tg = @(p, psi) [[cos(psi); sin(psi); 0], [sin(psi); -cos(psi); 0], [0; 0; -1], p(:); 0 0 0 1];
qHome = deg2rad([0 90 -90 -90 0]);
Au = S.pA + [0 0 lift]; Bu = S.pB + [0 0 lift];
ikA = ik5(Tg(Au, S.psiA), P); ikB = ik5(Tg(Bu, S.psiB), P);
seg = { 'J', qHome, ikA,  2.0, '移至取货点上方', 0, 0
        'C', Au,    S.pA, 1.2, '竖直下降',       0, S.psiA
        'W', [],    [],   0.6, '夹紧货箱',       0, 0
        'C', S.pA,  Au,   1.2, '竖直提升',       1, S.psiA
        'J', ikA,   ikB,  2.5, '转运并旋转对正', 1, 0
        'C', Bu,    S.pB, 1.2, '竖直下降',       1, S.psiB
        'W', [],    [],   0.6, '松开货箱',       1, 0
        'C', S.pB,  Bu,   1.2, '竖直提升',       0, S.psiB
        'J', ikB,   qHome,2.0, '返回初始位姿',   0, 0 };
dt = 0.01; t = []; Q = []; LOAD = []; bnd = 0; qlast = qHome; t0 = 0;
for s = 1:size(seg,1)
    [ty, a, b, T, ~, ld, psi] = seg{s,:};
    tt = (0:dt:T-dt)'; tau = tt / T; sp = 10*tau.^3 - 15*tau.^4 + 6*tau.^5;
    switch ty
        case 'J', q = a + sp .* atan2(sin(b - a), cos(b - a));
        case 'C', q = zeros(numel(tt), 5);
            for k = 1:numel(tt), q(k,:) = ik5(Tg(a + sp(k)*(b - a), psi), P); end
        case 'W', q = repmat(qlast, numel(tt), 1);
    end
    t = [t; t0 + tt]; Q = [Q; q]; LOAD = [LOAD; ld*ones(numel(tt),1)]; %#ok<AGROW>
    qlast = q(end,:); t0 = t0 + T; bnd(end+1) = t0; %#ok<AGROW>
end
S.t = t; S.Q = Q; S.LOAD = LOAD; S.bnd = bnd; S.name = seg(:,5);
S.TCP = zeros(numel(t), 3);
for k = 1:numel(t), T = fk5(Q(k,:), P); S.TCP(k,:) = T(1:3,4)'; end
S.Tbox0 = [axang2rotm([0 0 1 S.psiA]) S.pA'; 0 0 0 1];
kG = find(t >= bnd(4) - 1e-9, 1);
S.Tg2b = fk5(Q(kG,:), P) \ S.Tbox0;
end
