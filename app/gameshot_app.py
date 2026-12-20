#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GameShot Vault · 桌面外壳（pywebview）。

用系统 WebView2 把 gallery/index.html 包成桌面窗口（无需 Node/Tauri）。
用法: 先 build 相册，再 python app/gameshot_app.py
依赖: pip install pywebview
"""
import os
import sys


def main():
    try:
        import webview
    except ImportError:
        print("缺少 pywebview，请先: pip install pywebview")
        sys.exit(2)
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    html = os.path.join(base, "gallery", "index.html")
    if not os.path.exists(html):
        print("未找到相册，请先运行: python src/gameshot.py --out gallery --ocr")
        sys.exit(2)
    webview.create_window("GameShot Vault", html, width=1200, height=800)
    webview.start()


if __name__ == "__main__":
    main()