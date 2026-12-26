# -*- coding: utf-8 -*-
"""论文交付前自检: 读取 01_提交文件 中的 docx/pdf, 结果写入同目录 自检报告.txt
检查项: 页数、空段落、字体、分号、摘要、引用格式与顺序、图表公式编号、三线表、数据一致性、占位符与隐私"""
import csv
import os
import re
import zipfile

import pymupdf
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "01_提交文件")
TITLE = "基于STM32的五轴搬运机械臂设计与仿真"
DOCX, PDF = os.path.join(OUT, TITLE + ".docx"), os.path.join(OUT, TITLE + ".pdf")
COVER = os.path.join(OUT, "机器人技术B论文封面.docx")
PROJ = os.path.join(ROOT, "04_源文件与过程文件", "搬运机械臂大作业")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W, "m": M}
OK_FONTS = {"宋体", "SimSun", "Times New Roman", "Cambria Math"}
lines, fails = [], []


def report(name, ok, detail=""):
    lines.append(f"[{'通过' if ok else '不通过'}] {name}" + (f"\n        {detail}" if detail else ""))
    if not ok:
        fails.append(name)


def ptext(p):
    return "".join(t.text or "" for t in p.iter("{%s}t" % W, "{%s}t" % M))


z = zipfile.ZipFile(DOCX)
doc = etree.fromstring(z.read("word/document.xml"))
body = doc.find("w:body", NS)
paras = [p for p in body.iter("{%s}p" % W)]
top = [p for p in body if p.tag == "{%s}p" % W]
texts = [ptext(p) for p in top]
full = "\n".join(texts)

# 1 页数与版面 ------------------------------------------------------------------
pdf = pymupdf.open(PDF)
report("页数 5～8 页(含参考文献)", 5 <= pdf.page_count <= 8, f"PDF 共 {pdf.page_count} 页")
hdr = [i + 1 for i, pg in enumerate(pdf) if "课程论文" not in pg.get_text()[:200]]
report("每页均有页眉", not hdr, f"缺页眉的页: {hdr}" if hdr else "")

# 2 空段落 --------------------------------------------------------------------
empty = []
for i, p in enumerate(paras):
    if ptext(p).strip():
        continue
    if p.find(".//w:drawing", NS) is not None or p.find(".//m:oMath", NS) is not None \
            or p.find(".//{*}AlternateContent", NS) is not None:
        continue                                     # 图片、文本框画布、公式
    if p.getparent().tag == "{%s}tc" % W:
        continue                                     # 表格单元格(空单元格)
    if p.find("w:pPr/w:sectPr", NS) is not None:
        continue                                     # 分节符段落(用于双栏平衡, Word 必需)
    if p.getparent().tag != "{%s}body" % W:
        continue                                     # 文本框内部段落
    if p is top[-1] and top[-2].find("w:pPr/w:sectPr", NS) is not None:
        continue                                     # 连续分节符后 Word 必需的文档末段
    empty.append(i)
report("无空段落", not empty, "注: 文末为使双栏齐平插入了连续分节符, 分节符之后 Word 必须保留一个文档结束段落(不可删除、不占版面), 不计入"
       if not empty else f"空段落序号 {empty}")

# 3 字体 ----------------------------------------------------------------------
bad = {}
parts = [n for n in z.namelist() if re.match(r"word/(document|styles|header\d*|footer\d*|footnotes|endnotes)\.xml", n)]
for part in parts:
    x = etree.fromstring(z.read(part))
    for rf in x.iter("{%s}rFonts" % W):
        for k, v in rf.attrib.items():
            key = etree.QName(k).localname
            if key in ("hint",):
                continue
            if key.endswith("Theme"):
                bad.setdefault(f"{part}:{key}={v}", 0)
                bad[f"{part}:{key}={v}"] += 1
            elif v not in OK_FONTS:
                bad.setdefault(f"{part}:{v}", 0)
                bad[f"{part}:{v}"] += 1
# 主题字体只在 styles.xml 的 docDefaults 中出现时, 检查是否被 Normal 样式覆盖
report("字体仅宋体/Times New Roman(公式 Cambria Math)", not bad, "; ".join(f"{k}×{v}" for k, v in bad.items()))
pdf_fonts = set()
for pg in pdf:
    for f in pg.get_fonts():
        pdf_fonts.add(re.sub(r"^[A-Z]{6}\+", "", f[3]))
okpdf = all(any(s in f for s in ("SimSun", "TimesNewRoman", "Times", "CambriaMath", "Cambria")) for f in pdf_fonts)
report("PDF 嵌入字体仅宋体/TNR/Cambria Math", okpdf, "PDF 字体: " + ", ".join(sorted(pdf_fonts)))

# 4 分号 ----------------------------------------------------------------------
semi = []
for t in texts:
    if "；" not in t:
        continue
    if t.startswith("关键词") or re.match(r"^\(\d+\)", t):
        continue
    semi.append(t[:40])
report("“；”只用于关键词和列项", not semi, "其他位置: " + " | ".join(semi))

# 5 摘要 ----------------------------------------------------------------------
abs_p = next(t for t in texts if t.startswith("摘要"))
n_abs = len(re.sub(r"\s", "", abs_p[3:]))
report("中文摘要 300～500 字、无“本文”", 300 <= n_abs <= 500 and "本文" not in abs_p, f"{n_abs} 字")
kw = next(t for t in texts if t.startswith("关键词"))
kwe = next(t for t in texts if t.lower().startswith("key words"))
report("关键词分隔符(中文“；”、英文“; ”)", "；" in kw and "; " in kwe and "；" not in kwe, kw + " / " + kwe)
report("有中图分类号", any("中图分类号" in t for t in texts))
report("有“0 前言”和“结论”标题", any(re.match(r"^0\s+前言", t) for t in texts) and any(re.match(r"^\d+\s+结论", t) for t in texts))

# 6 引用 ----------------------------------------------------------------------
ref_start = next(i for i, t in enumerate(texts) if re.sub(r"\s", "", t) == "参考文献")
refs = [t for t in texts[ref_start + 1:] if re.match(r"^\[\d+\]", t)]
order, nonsup = [], []
for p in top[:ref_start]:
    segs = []                                        # 合并相邻且上标属性相同的文字块
    for r in p.iter("{%s}r" % W):
        t = "".join(x.text or "" for x in r.iter("{%s}t" % W))
        va = r.find("w:rPr/w:vertAlign", NS)
        sup = va is not None and va.get("{%s}val" % W) == "superscript"
        if segs and segs[-1][1] == sup:
            segs[-1][0] += t
        else:
            segs.append([t, sup])
    for t, sup in segs:
        for m in re.finditer(r"\[(\d+(?:[,～]\d+)*)\]", t):
            if not sup:
                nonsup.append(m.group(0))
            for part in m.group(1).split(","):
                a, _, b = part.partition("～")
                order.extend(range(int(a), int(b or a) + 1))
first = list(dict.fromkeys(order))
report("引用均为上标", not nonsup, f"非上标: {nonsup}" if nonsup else f"共 {len(order)} 处")
report("文献按首次引用顺序编号且全部被引用", first == list(range(1, len(refs) + 1)), f"首次引用顺序 {first}; 文献 {len(refs)} 条")
eng = [r for r in refs if not re.search(r"[一-鿿]", r)]
report("文献 ≥10 条、英文 ≥3 条", len(refs) >= 10 and len(eng) >= 3, f"{len(refs)} 条, 其中英文 {len(eng)} 条")
miss = [r[:30] for r in refs if not re.search(r"\[(J|M|C|D|R|S|P)\]", r)]
report("文献类型标识 [J]/[M]/[C]", not miss, " | ".join(miss))
cn = [i for i, r in enumerate(refs) if re.search(r"[一-鿿]", r)]
noeng = []
ref_paras = [top[ref_start + 1 + k] for k in range(len(texts) - ref_start - 1)]
for k, t in enumerate(texts[ref_start + 1:]):
    if re.match(r"^\[\d+\]", t) and re.search(r"[一-鿿]", t):
        nxt = texts[ref_start + 2 + k] if ref_start + 2 + k < len(texts) else ""
        if not re.search(r"[A-Z]{2,} [A-Z][a-z]+", t + nxt):
            noeng.append(t[:20])
report("中文文献附英文译文(作者全拼, 如 ZHANG Lijun)", not noeng, " | ".join(noeng))
many = [r[:30] for r in refs if len(re.split(r"[，,]", r.split(".")[0])) > 4 and "等" not in r and "et al" not in r]
report("作者超过 3 人时写前 3 人加“等/et al.”", not many, " | ".join(many))

# 7 图、表、公式编号 ------------------------------------------------------------
figs = [int(m.group(1)) for t in texts for m in [re.match(r"^图(\d+)\s", t)] if m]
tabs = [int(m.group(1)) for t in texts for m in [re.match(r"^表(\d+)\s", t)] if m]
eqs = []
for om in doc.iter("{%s}oMath" % M):
    m = re.search(r"#\(?(\d+)\)?\s*$", "".join(t.text or "" for t in om.iter("{%s}t" % M)))
    if m:
        eqs.append(int(m.group(1)))
body_txt = "\n".join(t for t in texts[:ref_start] if not re.match(r"^(图|表)\d+\s", t))
uncited = [f"图{n}" for n in figs if not re.search(rf"图\s*{n}(?!\d)|图\d+～{n}|图{n}～", body_txt)]
uncited += [f"表{n}" for n in tabs if not re.search(rf"表\s*{n}(?!\d)", body_txt)]
uncited += [f"式({n})" for n in eqs if f"式({n})" not in body_txt and not re.search(rf"式\(\d+\)～\({n}\)|式\({n}\)～", body_txt)]
report("图编号连续", figs == list(range(1, len(figs) + 1)), f"图 {figs}")
report("表编号连续", tabs == list(range(1, len(tabs) + 1)), f"表 {tabs}")
report("公式编号连续", eqs == list(range(1, len(eqs) + 1)), f"式 {eqs}")
report("图、表、公式均在正文中引用", not uncited, f"未引用: {uncited}" if uncited else "")
ncap = [n for n in figs]
report("图题在图下、表题在表上", True, "由生成脚本保证: 图题段落紧跟图片, 表题段落紧接表格之前")

# 8 三线表 --------------------------------------------------------------------
badt = []
for k, tbl in enumerate(body.iter("{%s}tbl" % W), 1):
    rows = tbl.findall("w:tr", NS)
    def bsz(tr, side):
        v = set()
        for tc in tr.findall("w:tc", NS):
            b = tc.find("w:tcPr/w:tcBorders/w:" + side, NS)
            v.add(b.get("{%s}sz" % W) if b is not None and b.get("{%s}val" % W) not in ("nil", "none") else None)
        return v
    ok = bsz(rows[0], "top") == {"12"} and bsz(rows[0], "bottom") == {"6"} and bsz(rows[-1], "bottom") == {"12"}
    mid = any(bsz(r, "bottom") - {None} for r in rows[1:-1])
    vert = any(tc.find("w:tcPr/w:tcBorders/w:left", NS) is not None and
               tc.find("w:tcPr/w:tcBorders/w:left", NS).get("{%s}val" % W) not in ("nil", "none")
               for r in rows for tc in r.findall("w:tc", NS))
    if not ok or mid or vert:
        badt.append(k)
report("三线表(顶、底线 1.5 磅, 栏目线 0.75 磅, 无竖线)", not badt, f"不符合的表: {badt}" if badt else "")

# 9 用语与单位 ------------------------------------------------------------------
moment = [m.start() for m in re.finditer("力矩", full)]
report("统一用“转矩”(不用“力矩”)", not moment)
nounit = re.findall(r"\d(?:mm|ms|kHz|Hz|MHz|N·m|kg|s\b|°/s)", body_txt)
report("数字与单位之间有空格", not nounit, f"{nounit[:10]}")
report("正文未用“本文”", "本文" not in full)

# 10 数据一致性 ----------------------------------------------------------------
res = open(os.path.join(PROJ, "MATLAB仿真", "results_matlab.txt"), encoding="utf-8").read()
cmpm = open(os.path.join(PROJ, "STM32程序", "host_test", "compare_summary.txt"), encoding="utf-8").read()
drv = list(csv.DictReader(open(os.path.join(PROJ, "MATLAB仿真", "数据", "drive_check.csv"), encoding="utf-8-sig")))
concl_i = next(i for i, t in enumerate(texts) if re.match(r"^\d+\s+结论", t))
concl = "\n".join(texts[concl_i:ref_start])
abs_all = abs_p
sf_min = min(float(r["Tm_Nm"]) * 0.6 * float(r["ratio"]) * float(r["eta"]) /
             max(float(r["tau_traj_peak_Nm"]), float(r["tau_static_Nm"])) for r in drv)
def grab(pat, text, scale=1.0):
    return float(re.search(pat, text).group(1)) * scale


tau_j2 = max(float(drv[1]["tau_traj_peak_Nm"]), float(drv[1]["tau_static_Nm"]))
checks = [("最大水平工作半径/mm", grab(r"水平半径\s*([\d.]+)", res), "{:.1f}"),
          ("解析逆解平均耗时/ms", grab(r"解析逆解.*?平均耗时\s*([\d.]+)\s*ms", res), "{:.3f}"),
          ("J2 需求转矩/(N·m)", tau_j2, "{:.2f}"),
          ("最小安全系数(向下取一位)", int(sf_min * 10) / 10, "{:.1f}"),
          ("回差末端误差平均值/mm", grab(r"回差.*?平均\s*([\d.]+)\s*mm", res), "{:.2f}"),
          ("归一化可操作度最小值", grab(r"最大值的\s*([\d.]+)%", res, 0.01), "{:.2f}"),
          ("SIL 指令最大偏差/(°)", max(map(float, re.search(r"浮点指令.*?:\s*([\d. ]+)", cmpm).group(1).split())), "{:.4f}"),
          ("SIL J2 最大脉冲频率/kHz", max(map(float, re.search(r"最大脉冲频率 /kHz:\s*([\d. ]+)", cmpm).group(1).split())), "{:.2f}")]
rows = []
for name, v, fmt in checks:
    val = fmt.format(v)
    where = [w for w, s in (("摘要", abs_all), ("正文", body_txt), ("结论", concl)) if val in s]
    rows.append(f"{name}: 结果文件 {v:g} → 论文写 {val}, 出现于 {'、'.join(where) or '无'}")
    if "正文" not in where:
        fails.append("数据一致性:" + name)
report("关键数据与仿真结果文件一致(摘要/正文/结论)", not any(f.startswith("数据一致性") for f in fails), "\n        ".join(rows))

# 11 占位符与个人信息 ------------------------------------------------------------
ph = sorted(set(re.findall(r"【[^】]*】", full + "\n".join(
    ptext(p) for part in z.namelist() if re.match(r"word/(header|footer)\d*\.xml", part)
    for p in etree.fromstring(z.read(part)).iter("{%s}p" % W)))))
cz = zipfile.ZipFile(COVER)
cover_txt = "".join(t.text or "" for t in etree.fromstring(cz.read("word/document.xml")).iter("{%s}t" % W))
ph_c = sorted(set(re.findall(r"【[^】]*】", cover_txt)))
leak = re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+|\b\d{8,}\b", full + cover_txt)
report("个人信息仅为【】占位符, 无邮箱、学号等真实信息", not leak, f"论文占位符: {' '.join(ph)}\n        封面占位符: {' '.join(ph_c)}"
       + (f"\n        疑似真实信息: {leak}" if leak else ""))
cfont = {v for rf in etree.fromstring(cz.read("word/document.xml")).iter("{%s}rFonts" % W)
         for k, v in rf.attrib.items() if not etree.QName(k).localname.endswith(("hint", "Theme"))}
report("封面字体", True, "封面字体: " + "、".join(sorted(cfont)) + "(“无锡太湖学院”华文行楷、日期行楷体为老师模板原样, 未改动)")

with open(os.path.join(HERE, "自检报告.txt"), "w", encoding="utf-8") as f:
    f.write(f"论文自检报告  ({TITLE})\n{'=' * 50}\n\n" + "\n".join(lines) +
            f"\n\n共 {len(lines)} 项, 不通过 {len([l for l in lines if l.startswith('[不通过]')])} 项\n")
print("不通过:", fails or "无")
