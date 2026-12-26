function [robot, vis] = build_robot5(P, mload, meshDir)
%BUILD_ROBOT5 建立 Robotics System Toolbox 刚体树模型 (含质量特性与可视化外形)
%   mload  : 末端附加负载质量 (kg), 默认 0
%   meshDir: 若给出且含 SolidWorks 导出的 STL (<连杆>_<材质>.stl), 则用其作为外形
%   vis    : 网格外形信息 (材质组、三角面数), 供 colorize_robot 按材质上色
if nargin < 2, mload = 0; end
if nargin < 3, meshDir = ''; end
robot = rigidBodyTree('DataFormat','row','MaxNumBodies',6);
robot.Gravity = [0 0 -P.g];
useMesh = ~isempty(meshDir) && ~isempty(dir(fullfile(meshDir, 'link1*.stl')));
vis = struct('group', {}, 'nf', {});
parent = robot.BaseName;
for i = 1:5
    b = rigidBody(sprintf('link%d', i));
    j = rigidBodyJoint(sprintf('j%d', i), 'revolute');
    setFixedTransform(j, [P.a(i) P.alpha(i) P.d(i) 0], 'dh');
    j.PositionLimits = [P.qmin(i) P.qmax(i)] + P.off(i);
    j.HomePosition = P.off(i) + min(max(0, P.qmin(i)), P.qmax(i));
    b.Joint = j;
    m = P.m(i); c = P.com(i,:);
    if i == 5 && mload > 0                       % 负载并入末端连杆
        c = (m*c + mload*[0 0 0]) / (m + mload);
        m = m + mload;
    end
    b.Mass = m; b.CenterOfMass = c;
    b.Inertia = box_inertia(P.m(i), P.box(i,:), P.com(i,:)) + ...
                (i==5) * box_inertia(mload, [P.cargo P.cargo P.cargo], [0 0 0]);
    addBody(robot, b, parent);
    parent = b.Name;
end
if useMesh
    vis = add_mesh_visuals(robot, P, meshDir);
else
    add_primitive_visuals(robot, P);
end
end

function I = box_inertia(m, s, c)
% 长方体对连杆坐标系原点的惯量 [Ixx Iyy Izz Iyz Ixz Ixy]
Ic = m/12 * diag([s(2)^2+s(3)^2, s(1)^2+s(3)^2, s(1)^2+s(2)^2]);
c = c(:);
Io = Ic + m * (dot(c,c)*eye(3) - c*c');
I = [Io(1,1) Io(2,2) Io(3,3) Io(2,3) Io(1,3) Io(1,2)];
end

function add_primitive_visuals(robot, P)
T = @(x,y,z) trvec2tform([x y z]);
% 基座: 控制腔 + 回转台
addVisual(robot.Base, "Box", [0.22 0.18 0.07], T(0,0,0.035));
addVisual(robot.Base, "Cylinder", [0.06 0.03], T(0,0,0.085));
% link1: 立柱 + 肩关节模块(轴线 z1)
b = robot.Bodies{1};
addVisual(b, "Cylinder", [0.045 0.05], T(0,-P.d1+0.125,0)*axang2tform([1 0 0 pi/2]));
addVisual(b, "Box", [0.07 0.06 0.10], T(0,-0.035,0));
addVisual(b, "Cylinder", [0.040 0.13], eye(4));
% link2: 大臂 + 肘关节模块
b = robot.Bodies{2};
addVisual(b, "Box", [P.a2 0.035 0.03], T(-P.a2/2,0, 0.045));
addVisual(b, "Box", [P.a2 0.035 0.03], T(-P.a2/2,0,-0.045));
addVisual(b, "Cylinder", [0.032 0.11], eye(4));
% link3: 小臂 + 腕关节模块
b = robot.Bodies{3};
addVisual(b, "Box", [P.a3 0.032 0.036], T(-P.a3/2,0,0));
addVisual(b, "Cylinder", [0.028 0.09], eye(4));
% link4: 腕部回转模块 (沿 z4)
b = robot.Bodies{4};
addVisual(b, "Cylinder", [0.026 0.06], T(0,0,0.045));
% link5: 夹爪 (TCP 在原点, z5 为接近方向)
b = robot.Bodies{5};
addVisual(b, "Box", [0.04 0.09 0.03], T(0,0,-0.055));
addVisual(b, "Box", [0.018 0.010 0.055], T(0, 0.034,-0.015));
addVisual(b, "Box", [0.018 0.010 0.055], T(0,-0.034,-0.015));
end

function vis = add_mesh_visuals(robot, P, meshDir)
% SolidWorks 网格在运动学零位 q=0 下以基座坐标导出 (单位 mm), 按材质分组, 转换到各连杆坐标系
[~, Ts] = fk5(zeros(1,5), P);
names = ["base" "link1" "link2" "link3" "link4" "link5"];
vis = struct('group', {}, 'nf', {});
for i = 0:5
    fl = dir(fullfile(meshDir, names(i+1) + "*.stl"));
    for kf = 1:numel(fl)
        f = fullfile(fl(kf).folder, fl(kf).name);
        [~, stem] = fileparts(f);
        grp = "dark"; us = strfind(stem, "_");
        if ~isempty(us), grp = string(stem(us(end)+1:end)); end
        tr = stlread(f);
        v = tr.Points(:, [1 3 2]) .* [1 -1 1] * 1e-3;       % SolidWorks(X,Y,Z) -> 基座(x=X, y=-Z, z=Y), mm -> m
        Tl = Ts(:,:,i+1) \ eye(4);                          % 基座 -> 连杆坐标系
        v = (Tl(1:3,1:3) * v' + Tl(1:3,4))';
        g = fullfile(tempdir, "arm5_" + stem + ".stl");
        stlwrite(triangulation(tr.ConnectivityList, v), g);
        if i == 0
            addVisual(robot.Base, "Mesh", g, eye(4));
        else
            addVisual(robot.Bodies{i}, "Mesh", g, eye(4));
        end
        vis(end+1) = struct('group', grp, 'nf', size(tr.ConnectivityList, 1)); %#ok<AGROW>
    end
end
end
