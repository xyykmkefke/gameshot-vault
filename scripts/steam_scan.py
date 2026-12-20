#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Steam 760 截图目录探测（第二生死线验证）。

检测 Steam 安装 → 解析 loginusers.vdf(SteamID64) / libraryfolders.vdf(库路径)
→ 统计 userdata/<accountid>/760/remote/<appid>/screenshots 的截图数量。
用法: python scripts/steam_scan.py
"""
import glob
import os
import re


def steam_install():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        val, _ = winreg.QueryValueEx(key, "SteamPath")
        if val and os.path.isdir(val):
            return val
    except Exception:
        pass
    for p in (r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"):
        if os.path.isdir(p):
            return p
    return None


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as fp:
            return fp.read()
    except Exception:
        return ""


def steamid64s(install):
    txt = read_text(os.path.join(install, "config", "loginusers.vdf"))
    return sorted(set(re.findall(r'"(7656\d{13})"', txt)))


def libraries(install):
    libs = {install}
    txt = read_text(os.path.join(install, "steamapps", "libraryfolders.vdf"))
    for m in re.findall(r'"path"\s*"([^"]+)"', txt):
        libs.add(m.replace("\\\\", "\\"))
    return sorted(libs)


def count_screenshots(install):
    total, games, examples = 0, 0, []
    ud = os.path.join(install, "userdata")
    if not os.path.isdir(ud):
        return total, games, examples
    for acct in os.listdir(ud):
        remote = os.path.join(ud, acct, "760", "remote")
        if not os.path.isdir(remote):
            continue
        for appid in os.listdir(remote):
            ss = os.path.join(remote, appid, "screenshots")
            if os.path.isdir(ss):
                files = [f for f in glob.glob(os.path.join(ss, "*"))
                         if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp"))]
                if files:
                    games += 1
                    total += len(files)
                    if len(examples) < 8:
                        examples.append((appid, len(files)))
    return total, games, examples


def main():
    install = steam_install()
    print("Steam 安装路径:", install)
    if not install:
        print("未检测到 Steam（本机可能未安装，或安装在非默认位置）。")
        return
    ids = steamid64s(install)
    print("SteamID64:", ids[:5], " 共", len(ids))
    libs = libraries(install)
    print("库路径:", libs)
    total, games, examples = count_screenshots(install)
    print("截图: 共 %d 张，来自 %d 个游戏" % (total, games))
    if examples:
        print("示例(appid, 张数):", examples)


if __name__ == "__main__":
    main()