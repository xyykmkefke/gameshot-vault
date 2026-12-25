# -*- coding: utf-8 -*-
"""pytest 共享配置：把 src/ 与 scripts/ 加进 sys.path，让测试能直接 import 被测模块。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for sub in ("src", "scripts"):
    p = str(ROOT / sub)
    if p not in sys.path:
        sys.path.insert(0, p)
