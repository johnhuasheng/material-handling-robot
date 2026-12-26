function arm_gui(testMode)
%ARM_GUI 五轴搬运机械臂货箱搬运仿真控制界面
%   按钮: 开始/继续 | 暂停 | 停止 | 复位;  倍速选择;  进度条(拖动查看任意时刻姿态)
%   右侧实时显示: 当前动作、5 个关节角、末端坐标、货箱状态
%   用法: 在 MATLAB仿真 文件夹下输入  arm_gui
if nargin < 1, testMode = false; end
here = fileparts(mfilename('fullpath'));
P = params5();
meshDir = fullfile(here, '..', '三维模型', 'STL');
[robot, vis] = build_robot5(P, P.mload, meshDir);
S = plan_transfer(P);
N = numel(S.t); T_END = S.t(end);

% ------------------------------ 状态 ------------------------------
st.simT = 0; st.running = false; st.speed = 1; st.lastTic = []; st.Tlast = S.Tbox0;
st.stopped = false;

% ------------------------------ 界面 ------------------------------
f = figure('Name', '五轴搬运机械臂 - 货箱搬运仿真控制界面', 'NumberTitle', 'off', 'Color', 'w', ...
           'Position', [60 60 1180 760], 'DefaultUicontrolFontName', 'SimSun', 'DefaultUipanelFontName', 'SimSun', 'CloseRequestFcn', @onClose, 'Visible', ternary(testMode ~= 0, 'off', 'on'));
ax = axes(f, 'Position', [0.04 0.20 0.66 0.76], 'FontName', 'Times New Roman'); hold(ax, 'on');
draw_scene(ax, S, P);
hb = cuboid(ax, S.Tbox0, P.cargo, [0.85 0.55 0.2]);
htr = plot3(ax, nan, nan, nan, 'Color', [0.2 0.4 0.8], 'LineWidth', 1.5);
show(robot, S.Q(1,:) + P.off, 'Parent', ax, 'PreservePlot', false, 'Frames', 'off', 'FastUpdate', true);
colorize_robot(ax, vis);
axis(ax, 'equal'); xlim(ax, [-0.22 0.45]); ylim(ax, [-0.30 0.42]); zlim(ax, [0 0.52]);
view(ax, 115, 24); camlight(ax, 'headlight'); lighting(ax, 'gouraud'); grid(ax, 'on');
xlabel(ax, 'x/m'); ylabel(ax, 'y/m'); zlabel(ax, 'z/m');
hTitle = title(ax, '', 'FontSize', 13);

% 控制面板
pnl = uipanel(f, 'Title', '运行控制', 'FontSize', 11, 'Position', [0.72 0.52 0.26 0.44], 'BackgroundColor', 'w');
mkbtn = @(txt, y, col, cb) uicontrol(pnl, 'Style', 'pushbutton', 'String', txt, 'FontSize', 13, ...
    'FontWeight', 'bold', 'Units', 'normalized', 'Position', [0.08 y 0.84 0.15], ...
    'BackgroundColor', col, 'ForegroundColor', 'w', 'Callback', cb);
hStart = mkbtn('▶  开始', 0.78, [0.20 0.62 0.25], @onStart);
hPause = mkbtn('❚❚  暂停', 0.60, [0.90 0.60 0.10], @onPause);
hStop  = mkbtn('■  停止', 0.42, [0.80 0.18 0.18], @onStop);
hReset = mkbtn('⟲  复位', 0.24, [0.15 0.40 0.75], @onReset);
uicontrol(pnl, 'Style', 'text', 'String', '倍速', 'FontSize', 11, 'Units', 'normalized', ...
    'Position', [0.08 0.07 0.25 0.09], 'BackgroundColor', 'w', 'HorizontalAlignment', 'left');
hSpeed = uicontrol(pnl, 'Style', 'popupmenu', 'String', {'0.25×', '0.5×', '1×', '2×', '4×'}, 'Value', 3, ...
    'FontSize', 11, 'Units', 'normalized', 'Position', [0.35 0.07 0.57 0.10], 'Callback', @onSpeed);
% 状态显示
pnl2 = uipanel(f, 'Title', '实时状态', 'FontSize', 11, 'Position', [0.72 0.04 0.26 0.46], 'BackgroundColor', 'w');
hInfo = uicontrol(pnl2, 'Style', 'text', 'String', '', 'FontSize', 11, 'FontName', 'NSimSun', ...
    'Units', 'normalized', 'Position', [0.05 0.03 0.92 0.94], 'BackgroundColor', 'w', 'HorizontalAlignment', 'left');
% 进度条
hSlider = uicontrol(f, 'Style', 'slider', 'Min', 0, 'Max', T_END, 'Value', 0, 'Units', 'normalized', ...
    'Position', [0.06 0.06 0.58 0.035], 'SliderStep', [0.01 0.1], 'Callback', @onSlider);
hTime = uicontrol(f, 'Style', 'text', 'String', '', 'FontSize', 11, 'Units', 'normalized', ...
    'Position', [0.06 0.095 0.58 0.035], 'BackgroundColor', 'w');

tmr = timer('ExecutionMode', 'fixedSpacing', 'Period', 0.03, 'BusyMode', 'drop', 'TimerFcn', @onTick);
render(1); setButtons();

if isnumeric(testMode) && testMode > 0   % 论文截图: 跳到指定时刻并处于运行状态
    onSlider(struct('Value', testMode)); stop(tmr); st.running = true; setButtons(); drawnow;   % 固定时刻, 按钮呈运行状态
    fr = getframe(f); imwrite(fr.cdata, fullfile(here, '..', '图片', 'fig_gui.png'));
    fprintf('GUI_SNAPSHOT t=%.2f\n', st.simT); onClose(); return
end
if testMode          % 自检: 开始 -> 运行 3 s -> 暂停 -> 截图 -> 复位 -> 关闭
    onStart(); pause(3); onPause(); drawnow;
    fr = getframe(f); imwrite(fr.cdata, fullfile(tempdir, 'arm_gui_test.png'));
    fprintf('GUI_TEST simT=%.2f running=%d\n', st.simT, st.running);
    onReset(); fprintf('GUI_TEST after reset simT=%.2f\n', st.simT);
    onClose();
end

% ============================ 回调函数 ============================
    function onStart(~, ~)
        if st.simT >= T_END - 1e-6 || st.stopped      % 已结束或已停止: 从头开始
            st.simT = 0; st.Tlast = S.Tbox0; st.stopped = false; set(htr, 'XData', nan, 'YData', nan, 'ZData', nan);
        end
        st.running = true; st.lastTic = tic;
        if strcmp(tmr.Running, 'off'), start(tmr); end
        setButtons();
    end
    function onPause(~, ~)
        st.running = false; setButtons();
    end
    function onStop(~, ~)          % 停止: 结束本次搬运, 机械臂停在当前位置, 再按开始从头执行
        st.running = false; st.stopped = true; setButtons();
        set(hTitle, 'String', zh(sprintf('已停止 (t = %.2f s)', st.simT)));
    end
    function onReset(~, ~)         % 复位: 机械臂回到初始位姿, 货箱回到取货点
        st.running = false; st.stopped = false; st.simT = 0; st.Tlast = S.Tbox0;
        set(htr, 'XData', nan, 'YData', nan, 'ZData', nan);
        render(1); setButtons();
    end
    function onSpeed(src, ~)
        v = [0.25 0.5 1 2 4]; st.speed = v(src.Value);
    end
    function onSlider(src, ~)
        st.running = false; st.stopped = false; st.simT = src.Value;
        render(idx(st.simT)); setButtons();
    end
    function onTick(~, ~)
        if ~st.running || ~isvalid(f), return; end
        st.simT = st.simT + toc(st.lastTic) * st.speed; st.lastTic = tic;
        if st.simT >= T_END
            st.simT = T_END; st.running = false; render(N); setButtons();
            set(hTitle, 'String', zh('搬运完成')); return;
        end
        render(idx(st.simT));
    end
    function onClose(~, ~)
        try, stop(tmr); delete(tmr); catch, end
        delete(f);
    end

% ============================ 绘制 ============================
    function k = idx(tm)
        k = min(N, max(1, find(S.t <= tm + 1e-9, 1, 'last')));
    end
    function render(k)
        q = S.Q(k,:);
        show(robot, q + P.off, 'Parent', ax, 'PreservePlot', false, 'Frames', 'off', 'FastUpdate', true);
        if S.LOAD(k)
            Tb = fk5(q, P) * S.Tg2b; st.Tlast = Tb; box = '夹持中';
        elseif S.t(k) < S.bnd(4)
            Tb = S.Tbox0; box = '在取货点 A';
        else
            Tb = fk5(S.Q(find(S.LOAD, 1, 'last'),:), P) * S.Tg2b; box = '已放到托盘 B';
        end
        set_cuboid(hb, Tb, P.cargo);
        set(htr, 'XData', S.TCP(1:k,1), 'YData', S.TCP(1:k,2), 'ZData', S.TCP(1:k,3));
        seg = find(S.t(k) >= S.bnd, 1, 'last');
        set(hTitle, 'String', zh(sprintf('第 %d 步: %s', seg, S.name{seg})));
        qd = rad2deg(q); p = S.TCP(k,:) * 1e3;
        set(hInfo, 'String', {sprintf('时间   %6.2f / %.1f s', S.t(k), T_END), '', ...
            sprintf('J1 底座回转 %8.1f°', qd(1)), sprintf('J2 肩部俯仰 %8.1f°', qd(2)), ...
            sprintf('J3 肘部俯仰 %8.1f°', qd(3)), sprintf('J4 腕部俯仰 %8.1f°', qd(4)), ...
            sprintf('J5 腕部回转 %8.1f°', qd(5)), '', '末端 TCP (mm)', ...
            sprintf('  x=%6.1f y=%6.1f', p(1), p(2)), sprintf('  z=%6.1f', p(3)), '', ['货箱: ' box]});
        set(hSlider, 'Value', min(S.t(k), T_END));
        set(hTime, 'String', sprintf('进度 %.2f s / %.1f s', S.t(k), T_END));
        drawnow limitrate;
    end
    function setButtons()
        set(hStart, 'String', ternary(st.simT > 0 && ~st.stopped && st.simT < T_END, '▶  继续', '▶  开始'));
        set(hPause, 'Enable', ternary(st.running, 'on', 'off'));
        set(hStop,  'Enable', ternary(st.running || (st.simT > 0 && ~st.stopped && st.simT < T_END), 'on', 'off'));
        set(hStart, 'Enable', ternary(st.running, 'off', 'on'));
    end
end

% ============================ 局部函数 ============================
function draw_scene(ax, S, P)
patch(ax, [-0.22 0.45 0.45 -0.22], [-0.30 -0.30 0.42 0.42], [0 0 0 0], [0.90 0.90 0.90], 'EdgeColor', 'none');
hP = S.pB(3) - P.cargo/2;
cuboid(ax, [eye(3) [S.pB(1); S.pB(2); hP/2]; 0 0 0 1], [0.14 0.14 hP], [0.55 0.42 0.30]);
R = [cos(S.psiA) -sin(S.psiA); sin(S.psiA) cos(S.psiA)]; s = 0.045;
sq = (R * [-s s s -s -s; -s -s s s -s])' + S.pA(1:2);
plot3(ax, sq(:,1), sq(:,2), 0.001*ones(5,1), 'k--');
text(ax, S.pA(1), S.pA(2) - 0.12, 0.005, zh('A 取货点'), 'FontSize', 10, 'FontName', 'Times New Roman');
text(ax, S.pB(1), S.pB(2) + 0.09, 0.085, zh('B 托盘'), 'FontSize', 10, 'FontName', 'Times New Roman');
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
