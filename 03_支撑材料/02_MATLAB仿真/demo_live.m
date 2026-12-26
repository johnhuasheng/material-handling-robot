function demo_live(speed, nloop)
%DEMO_LIVE 弹出窗口实时播放五轴机械臂搬运货箱仿真 (机械臂外形为 SolidWorks 模型)
%   demo_live          % 1 倍速播放一遍
%   demo_live(0.5)     % 0.5 倍速 (慢放)
%   demo_live(1, 3)    % 循环播放 3 遍
%   播放中可用鼠标旋转/缩放视角; 关闭窗口即停止
if nargin < 1 || isempty(speed), speed = 1; end
if nargin < 2, nloop = 1; end
here = fileparts(mfilename('fullpath'));
P = params5();
meshDir = fullfile(here, '..', '三维模型', 'STL');
[robot, vis] = build_robot5(P, P.mload, meshDir);
S = plan_transfer(P);
fprintf('机械臂模型: %s\n', ternary(~isempty(vis), 'SolidWorks 网格(按材质分色)', '简化几何体'));

f = figure('Name', '五轴搬运机械臂 - 货箱搬运仿真', 'NumberTitle', 'off', 'Color', 'w', ...
           'Position', [100 80 1000 760]);
ax = axes(f); hold(ax, 'on');
% 场景: 桌面、托盘、取货区标记
patch(ax, [-0.22 0.45 0.45 -0.22], [-0.30 -0.30 0.42 0.42], [0 0 0 0], [0.90 0.90 0.90], 'EdgeColor', 'none');
hP = S.pB(3) - P.cargo/2;
cuboid(ax, [eye(3) [S.pB(1); S.pB(2); hP/2]; 0 0 0 1], [0.14 0.14 hP], [0.55 0.42 0.30]);
R = [cos(S.psiA) -sin(S.psiA); sin(S.psiA) cos(S.psiA)]; s = 0.045;
sq = (R * [-s s s -s -s; -s -s s s -s])' + S.pA(1:2);
plot3(ax, sq(:,1), sq(:,2), 0.001*ones(5,1), 'k--');
hb = cuboid(ax, S.Tbox0, P.cargo, [0.85 0.55 0.2]);
htr = plot3(ax, nan, nan, nan, 'Color', [0.2 0.4 0.8], 'LineWidth', 1.5);
show(robot, S.Q(1,:) + P.off, 'Parent', ax, 'PreservePlot', false, 'Frames', 'off', 'FastUpdate', true);
axis(ax, 'equal'); xlim(ax, [-0.22 0.45]); ylim(ax, [-0.30 0.42]); zlim(ax, [0 0.52]);
view(ax, 115, 24); camlight(ax, 'headlight'); lighting(ax, 'gouraud');
xlabel(ax, 'x/m'); ylabel(ax, 'y/m'); zlabel(ax, 'z/m'); grid(ax, 'on');
colorize_robot(ax, vis);

for loop = 1:nloop
    Tlast = S.Tbox0; set_cuboid(hb, S.Tbox0, P.cargo);
    tic; k = 1; N = numel(S.t);
    while k <= N && isvalid(f)
        show(robot, S.Q(k,:) + P.off, 'Parent', ax, 'PreservePlot', false, 'Frames', 'off', 'FastUpdate', true);
        if S.LOAD(k)
            T = fk5(S.Q(k,:), P) * S.Tg2b; Tlast = T;
        elseif S.t(k) < S.bnd(4)
            T = S.Tbox0;
        else
            T = Tlast;
        end
        set_cuboid(hb, T, P.cargo);
        set(htr, 'XData', S.TCP(1:k,1), 'YData', S.TCP(1:k,2), 'ZData', S.TCP(1:k,3));
        seg = find(S.t(k) >= S.bnd, 1, 'last');
        q = rad2deg(S.Q(k,:));
        title(ax, sprintf('t = %5.2f s   %s\n\\theta = [%6.1f %6.1f %6.1f %6.1f %6.1f]°', ...
            S.t(k), S.name{seg}, q), 'FontSize', 12);
        drawnow limitrate;
        k = max(k + 1, find(S.t >= toc * speed, 1));      % 按实际时间推进, 保证实时
        if isempty(k), k = N + 1; end
    end
    if ~isvalid(f), return; end
end
end

function colorize(ax)
% 给机械臂网格上色 (show 生成的 patch)
ps = findobj(ax, 'Type', 'patch', '-regexp', 'Tag', '.+');
for p = ps'
    set(p, 'FaceColor', [0.45 0.47 0.50], 'EdgeColor', 'none', 'FaceLighting', 'gouraud');
end
end

function out = ternary(c, a, b)
if c, out = a; else, out = b; end
end

function h = cuboid(ax, T, s, col)
[V, F] = cub_vf(T, s);
h = patch(ax, 'Vertices', V, 'Faces', F, 'FaceColor', col, 'EdgeColor', [0.25 0.25 0.25]);
end

function set_cuboid(h, T, s)
set(h, 'Vertices', cub_vf(T, s));
end

function [V, F] = cub_vf(T, s)
if isscalar(s), s = [s s s]; end
c = [-1 -1 -1; 1 -1 -1; 1 1 -1; -1 1 -1; -1 -1 1; 1 -1 1; 1 1 1; -1 1 1] .* (s/2);
V = (T(1:3,1:3) * c' + T(1:3,4))';
F = [1 2 3 4; 5 6 7 8; 1 2 6 5; 2 3 7 6; 3 4 8 7; 4 1 5 8];
end
