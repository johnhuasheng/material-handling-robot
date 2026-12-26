function colorize_robot(ax, vis)
%COLORIZE_ROBOT 按 SolidWorks 材质分组给 show() 生成的机械臂网格上色
%   通过三角面数将 patch 与导出的各 STL 对应
if isempty(vis), return; end
pal = struct('alu', [0.80 0.82 0.85], 'steel', [0.62 0.64 0.67], 'dark', [0.24 0.25 0.27], ...
    'black', [0.10 0.10 0.11], 'green', [0.46 0.80 0.10], 'pcb', [0.06 0.38 0.18], ...
    'blue', [0.10 0.25 0.55], 'orange', [0.88 0.55 0.22], 'red', [0.82 0.07 0.07], 'yellow', [0.96 0.78 0.08]);
nf = [vis.nf];
for p = findobj(ax, 'Type', 'patch')'
    k = find(nf == size(p.Faces, 1), 1);
    if isempty(k), continue; end
    g = char(vis(k).group);
    if isfield(pal, g)
        set(p, 'FaceColor', pal.(g), 'EdgeColor', 'none', 'FaceLighting', 'gouraud', ...
            'AmbientStrength', 0.35, 'DiffuseStrength', 0.75, 'SpecularStrength', 0.5, 'SpecularExponent', 12);
    end
end
end
