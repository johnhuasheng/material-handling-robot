# -*- coding: utf-8 -*-
"""查询 Crossref, 记录参考文献元数据原始返回 -> 03_支撑材料/06_参考文献核实/crossref_raw.txt
有 DOI 的直接按 DOI 查询; 中文期刊多数未在 Crossref 注册, 改为到期刊官网/国家科技期刊平台核对(见核实表)。"""
import json, os, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "03_支撑材料", "06_参考文献核实", "crossref_raw.txt")
DOIS = {4: "10.12404/j.issn.1671-1815.2302862", 5: "10.3969/j.issn.1005-2895.2024.03.005", 6: "10.3969/j.issn.1672-9722.2024.10.057",
        8: "10.7652/xjtuxb201310018", 9: "10.20965/ijat.2015.p0765", 10: "10.1017/S0263574714000538", 11: "10.1115/1.4011045",
        12: "10.1007/978-1-84628-642-1", 14: "10.1017/9781316661239", 15: "10.1523/JNEUROSCI.05-07-01688.1985",
        16: "10.1007/978-3-319-54413-7"}
with open(OUT, "w", encoding="utf-8") as f:
    f.write("Crossref API 查询记录 (https://api.crossref.org/works/<DOI>), 查询日期 " + time.strftime("%Y-%m-%d") + "\n\n")
    for n, doi in DOIS.items():
        req = urllib.request.Request("https://api.crossref.org/works/" + doi, headers={"User-Agent": "course-paper-refcheck/1.0"})
        for attempt in range(4):
            try:
                it = json.load(urllib.request.urlopen(req, timeout=60))["message"]
                au = "; ".join((a.get("family", "") + ", " + a.get("given", "")).strip(", ") for a in it.get("author", []))
                yr = (it.get("published-print") or it.get("issued", {})).get("date-parts", [[None]])[0][0]
                f.write(f"[{n}] DOI {it.get('DOI')}\n  题名: {(it.get('title') or [''])[0]}\n  作者: {au}\n  刊名/丛书: {(it.get('container-title') or [''])[0]}\n"
                        f"  年: {yr}  卷: {it.get('volume')}  期: {it.get('issue')}  页: {it.get('page')}\n\n")
                break
            except Exception as e:
                if attempt == 3:
                    f.write(f"[{n}] DOI {doi}: Crossref 无记录或查询失败 ({e})，已改为在期刊官网核对\n\n")
                time.sleep(3)
        time.sleep(1.5)
print(open(OUT, encoding="utf-8").read())
