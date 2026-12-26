function [q, ok] = ik5(T, P)
%IK5 五轴机械臂几何法逆解 (肘部向上构型)
%   T : 4x4 目标位姿, 其 z 轴为夹爪接近方向, 需位于过基座轴线的竖直平面内(五轴可达姿态)
p = T(1:3,4); a = T(1:3,3);
pw = p - P.d5 * a;                                  % 腕心
q1 = atan2(pw(2), pw(1));
er = [cos(q1); sin(q1); 0];                         % 臂平面内水平单位向量
phi = atan2(a(3), dot(a, er));                      % 末端俯仰角 = q2+q3+q4
rw = dot(pw, er);  zw = pw(3) - P.d1;
D = (rw^2 + zw^2 - P.a2^2 - P.a3^2) / (2*P.a2*P.a3);
ok = abs(D) <= 1 + 1e-12;
D = max(min(D, 1), -1);
q3 = -acos(D);
q2 = atan2(zw, rw) - atan2(P.a3*sin(q3), P.a2 + P.a3*cos(q3));
q4 = phi - q2 - q3;
% 腕部回转角由剩余旋转确定
[~, Ts] = fk5([q1 q2 q3 q4 0], P);
R45 = Ts(1:3,1:3,5)' * T(1:3,1:3);
q5 = atan2(R45(2,1), R45(1,1));
q = [q1 q2 q3 q4 q5];
q = atan2(sin(q), cos(q));
ok = ok && all(q >= P.qmin - 1e-9) && all(q <= P.qmax + 1e-9);
end
