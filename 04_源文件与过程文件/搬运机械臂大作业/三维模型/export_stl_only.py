# -*- coding: utf-8 -*-
"""仅重新导出各连杆 STL (运动学零位), 供 MATLAB 刚体树可视化"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_sw_5axis import export_stl, sw, W

for d in (sw.GetDocuments() or []):
    t = W("IModelDoc2", d).GetTitle()
    if t.startswith("零件"):
        sw.CloseDoc(t)
keepT = {k: sw.GetUserPreferenceToggle(k) for k in (69, 71, 72)}
keepQ = sw.GetUserPreferenceIntegerValue(78)
try:
    sw.SetUserPreferenceToggle(69, True); sw.SetUserPreferenceToggle(71, True); sw.SetUserPreferenceToggle(72, True)
    sw.SetUserPreferenceIntegerValue(78, 1)
    export_stl()
finally:
    for k, v in keepT.items():
        sw.SetUserPreferenceToggle(k, v)
    sw.SetUserPreferenceIntegerValue(78, keepQ)
    print("done", flush=True)
