function s = zh(s)
%ZH 为图中文字指定字体: 汉字用宋体, 英文与数字用 Times New Roman (TeX 解释器 \fontname)
%   s 可为字符向量、字符串或元胞数组
if iscell(s), s = cellfun(@zh, s, 'UniformOutput', false); return; end
s = char(s);
cjk = ['[' char(hex2dec('3000')) '-' char(hex2dec('303F')) char(hex2dec('4E00')) '-' char(hex2dec('9FFF')) ...
       char(hex2dec('FF00')) '-' char(hex2dec('FFEF')) ']+'];
s = regexprep(s, ['(' cjk ')'], '\\fontname{SimSun}$1\\fontname{Times New Roman}');
end
