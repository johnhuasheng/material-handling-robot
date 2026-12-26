# -*- coding: utf-8 -*-
"""生成五轴版论文草稿 _draft.docx (版式函数见 _paper_helpers.py, 正文见 paper5_content.py)"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
g = {"__file__": os.path.join(HERE, "_paper_helpers.py"), "__name__": "__main__"}
exec(open(os.path.join(HERE, "_paper_helpers.py"), encoding="utf-8").read(), g)
exec(open(os.path.join(HERE, "paper5_content.py"), encoding="utf-8").read(), g)
