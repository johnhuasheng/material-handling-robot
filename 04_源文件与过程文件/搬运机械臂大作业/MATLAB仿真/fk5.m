function [T, Ts] = fk5(q, P)
%FK5 五轴机械臂正运动学 (标准 D-H)
%   q  : 1x5 运动学关节角 (rad)
%   T  : 4x4 末端(TCP)位姿;  Ts: 4x4x6 各连杆坐标系 (Ts(:,:,1)=基座)
Ts = zeros(4,4,6); Ts(:,:,1) = eye(4);
T = eye(4);
for i = 1:5
    th = q(i) + P.off(i);
    ca = cos(P.alpha(i)); sa = sin(P.alpha(i)); ct = cos(th); st = sin(th);
    A = [ct -st*ca  st*sa P.a(i)*ct;
         st  ct*ca -ct*sa P.a(i)*st;
         0   sa     ca    P.d(i);
         0   0      0     1];
    T = T * A;
    Ts(:,:,i+1) = T;
end
end
