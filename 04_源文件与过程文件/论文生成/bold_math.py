# -*- coding: utf-8 -*-
"""Word 由 UnicodeMath 构建公式时会丢掉数学粗斜体字母, 本脚本在 docx 中把各公式里的矩阵、向量符号
设为粗斜体 (OMML m:sty="bi")。键为公式编号, 值为该公式中应为粗斜体的字符。"""
import copy
import re
import shutil
import sys
import zipfile

from lxml import etree

M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"m": M}
BOLD = {2: "A", 10: "p", 11: "τMθCG", 12: "J", 14: "pJθ"}


def q(tag):
    return "{%s}%s" % (M, tag)


def eq_number(om):
    ts = [t.text or "" for t in om.iter(q("t"))]
    s = "".join(ts)
    m = re.search(r"#\(?(\d+)\)?\s*$", s)
    return int(m.group(1)) if m else None


def fix(path):
    zin = zipfile.ZipFile(path)
    xml = zin.read("word/document.xml")
    root = etree.fromstring(xml)
    done = {}
    for om in root.iter(q("oMath")):
        n = eq_number(om)
        if n not in BOLD:
            continue
        chars = BOLD[n]
        for r in list(om.iter(q("r"))):
            t = r.find(q("t"))
            if t is None or not t.text or not any(c in chars for c in t.text):
                continue
            if r.find(q("rPr")) is not None and r.find(q("rPr")).find(q("nor")) is not None:
                continue                                         # 正体文字 (如 "w")
            segs = re.findall("[%s]|[^%s]+" % (re.escape(chars), re.escape(chars)), t.text)
            parent, idx = r.getparent(), r.getparent().index(r)
            parent.remove(r)
            for k, sgm in enumerate(segs):
                nr = copy.deepcopy(r)
                nr.find(q("t")).text = sgm
                if sgm in chars:
                    rpr = nr.find(q("rPr"))
                    if rpr is None:
                        rpr = etree.SubElement(nr, q("rPr")); nr.remove(rpr); nr.insert(0, rpr)
                    for old in rpr.findall(q("sty")):
                        rpr.remove(old)
                    sty = etree.SubElement(rpr, q("sty")); sty.set(q("val"), "bi")
                    done[n] = done.get(n, 0) + 1
                parent.insert(idx + k, nr)
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True) \
                if item.filename == "word/document.xml" else zin.read(item.filename)
            zout.writestr(item, data)
    zin.close()
    shutil.move(tmp, path)
    return done


if __name__ == "__main__":
    print("bold symbols set:", fix(sys.argv[1]))
