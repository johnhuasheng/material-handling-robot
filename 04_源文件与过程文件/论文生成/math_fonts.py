# -*- coding: utf-8 -*-
"""公式字体后处理 (按老师批改意见: 公式显示为 Times New Roman)
先由 bold_math.fix 把矩阵、向量设为粗斜体, 再把每个公式文字块 m:r 改为“普通文本”(m:nor) + Times New Roman:
  变量 (拉丁、希腊字母) 斜体; 矩阵、向量粗斜体; 数字、运算符、函数名 (sin、cos、atan2 等)、
  描述性下标 (out、m、w、v、s、e、f、T 等, 公式源中用引号写出) 与常数 π 为正体。
普通文本不再有数学排版的运算符间距, 因此在二元运算符两侧加细空格, 减号改为 U+2212。"""
import re
import shutil
import sys
import zipfile

from lxml import etree

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import bold_math  # noqa: E402

M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
TNR, SONG = "Times New Roman", "宋体"
THIN = " "
LETTER = re.compile(r"[A-Za-zͰ-Ͽ\U0001D400-\U0001D7FF]")
UPRIGHT_SYMBOLS = {"π"}


def m(tag):
    return "{%s}%s" % (M, tag)


def w(tag):
    return "{%s}%s" % (W, tag)


def w_rpr(italic, bold):
    rpr = etree.Element(w("rPr"))
    rf = etree.SubElement(rpr, w("rFonts"))
    for a in ("ascii", "hAnsi", "cs"):
        rf.set(w(a), TNR)
    rf.set(w("eastAsia"), SONG)
    if bold:
        etree.SubElement(rpr, w("b"))
    if italic:
        etree.SubElement(rpr, w("i"))
    return rpr


def first_in_cell(r):
    """该文字块是否位于所在 m:e 的开头 (用于判断负号是否为一元负号)"""
    e = r.getparent()
    return e is not None and e.tag == m("e") and e.index(r) == 0


def space_ops(text, unary_start):
    out = []
    for k, ch in enumerate(text):
        if ch == "-":
            ch = "−"
        if ch in "=+−×":
            prev = text[:k].rstrip()
            unary = ch == "−" and ((k == 0 and unary_start) or prev.endswith(("=", "(", ",")))
            if not unary:
                out.append(THIN + ch + THIN)
                continue
        out.append(ch)
    s = "".join(out)
    s = re.sub(r",(?!\s)", "," + THIN, s)                # 逗号后加细空格
    return re.sub(THIN + "{2,}", THIN, s)


TALL = ("f", "m", "eqArr", "rad", "nary")


def plain_run(text, italic=False):
    nr = etree.Element(m("r"))
    etree.SubElement(etree.SubElement(nr, m("rPr")), m("nor"))
    nr.append(w_rpr(italic, False))
    nt = etree.SubElement(nr, m("t"))
    nt.text = text
    nt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    return nr


def unwrap_delims(om):
    """内容只有一行高的括号对象 (函数自变量、公式编号等) 改为普通文本括号, 这样括号也是 Times New Roman;
    矩阵、分式、根号外的可伸缩括号仍由公式编辑器绘制"""
    n = 0
    for d in list(om.iter(m("d"))):
        es = d.findall(m("e"))
        if len(es) != 1 or any(next(es[0].iter(m(t)), None) is not None for t in TALL):
            continue
        dpr = d.find(m("dPr"))
        beg = dpr.find(m("begChr")) if dpr is not None else None
        end = dpr.find(m("endChr")) if dpr is not None else None
        b = beg.get(m("val")) if beg is not None else "("
        e_ = end.get(m("val")) if end is not None else ")"
        parent, idx = d.getparent(), d.getparent().index(d)
        parent.remove(d)
        items = [plain_run(b)] + [c for c in es[0] if c.tag != m("ctrlPr")] + [plain_run(e_)]
        for k, it in enumerate(items):
            parent.insert(idx + k, it)
        n += 1
    return n


def unwrap_funcs(om):
    """函数对象 (atan2、cos 等) 改为普通文本, 函数名与括号之间不留空; 自变量不带括号时 (cos φ) 留细空格"""
    for f in list(om.iter(m("func"))):
        fname, e = f.find(m("fName")), f.find(m("e"))
        body = [c for c in e if c.tag != m("ctrlPr")]
        first = next((t.text for t in e.iter(m("t")) if t.text), "")
        items = [c for c in fname if c.tag != m("ctrlPr")]
        if not first.startswith("("):
            items.append(plain_run(THIN))
        parent, idx = f.getparent(), f.getparent().index(f)
        parent.remove(f)
        for k, it in enumerate(items + body):
            parent.insert(idx + k, it)


def fix(path):
    bold_math.fix(path)
    zin = zipfile.ZipFile(path)
    root = etree.fromstring(zin.read("word/document.xml"))
    n_runs = 0
    for om in root.iter(m("oMath")):
        for r in list(om.iter(m("r"))):
            t = r.find(m("t"))
            if t is None or t.text is None or t.text == "#":
                continue                                   # “#” 为公式编号分隔符, 不改
            rpr = r.find(m("rPr"))
            nor = rpr is not None and rpr.find(m("nor")) is not None
            sty = rpr.find(m("sty")).get(m("val")) if rpr is not None and rpr.find(m("sty")) is not None else None
            if nor or sty == "p":                            # 函数名、描述性下标: 正体
                segs = [(t.text, False, False)]
            elif sty == "bi":
                segs = [(t.text, True, True)]
            else:                                            # 逐字符: 字母斜体, 其余正体
                segs = []
                for ch in t.text:
                    it = bool(LETTER.match(ch)) and ch not in UPRIGHT_SYMBOLS
                    if segs and segs[-1][1] == it:
                        segs[-1] = (segs[-1][0] + ch, it, False)
                    else:
                        segs.append((ch, it, False))
            parent, idx = r.getparent(), r.getparent().index(r)
            parent.remove(r)
            for k, (txt, it, bd) in enumerate(segs):
                if not it:
                    txt = space_ops(txt, k == 0 and idx == 0 and parent.tag == m("e"))
                nr = etree.Element(m("r"))
                mrpr = etree.SubElement(nr, m("rPr"))
                etree.SubElement(mrpr, m("nor"))
                nr.append(w_rpr(it, bd))
                nt = etree.SubElement(nr, m("t"))
                nt.text = txt
                nt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                parent.insert(idx + k, nr)
                n_runs += 1
        unwrap_delims(om)
        unwrap_funcs(om)
        for c in om.iter(m("ctrlPr")):                       # 括号、分数线、根号、重音等控制符
            for old in c.findall(w("rPr")):
                c.remove(old)
            c.append(w_rpr(False, False))
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True) \
                if item.filename == "word/document.xml" else zin.read(item.filename)
            zout.writestr(item, data)
    zin.close()
    shutil.move(tmp, path)
    return n_runs


if __name__ == "__main__":
    print("math runs set to Times New Roman:", fix(sys.argv[1]))
