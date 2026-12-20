#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GameShot Vault · M1 引擎。

扫描 Steam 截图 -> 关联游戏名 -> 写入 SQLite 索引 -> 生成静态封面相册(HTML)。
用法: python src/gameshot.py --out gallery
"""
import argparse
import datetime
import glob
import hashlib
import os
import re
import sqlite3
import sys
from collections import defaultdict

from PIL import Image

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp")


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


def libraries(install):
    libs = {install}
    txt = read_text(os.path.join(install, "steamapps", "libraryfolders.vdf"))
    for m in re.findall(r'"path"\s*"([^"]+)"', txt):
        libs.add(m.replace("\\\\", "\\"))
    return sorted(libs)


def app_names(libs):
    names = {}
    for lib in libs:
        for acf in glob.glob(os.path.join(lib, "steamapps", "appmanifest_*.acf")):
            txt = read_text(acf)
            m = re.search(r'"appid"\s*"(\d+)"', txt)
            n = re.search(r'"name"\s*"([^"]*)"', txt)
            if m:
                names[m.group(1)] = n.group(1) if n else ("App " + m.group(1))
    return names


def screenshots(install):
    out = []
    ud = os.path.join(install, "userdata")
    if not os.path.isdir(ud):
        return out
    for acct in os.listdir(ud):
        remote = os.path.join(ud, acct, "760", "remote")
        if not os.path.isdir(remote):
            continue
        for appid in os.listdir(remote):
            ss = os.path.join(remote, appid, "screenshots")
            if not os.path.isdir(ss):
                continue
            for f in glob.glob(os.path.join(ss, "*")):
                if f.lower().endswith(IMG_EXT) and os.path.isfile(f):
                    out.append((appid, f))
    return out


def to_uri(path):
    p = os.path.abspath(path).replace("\\", "/")
    if not p.startswith("/"):
        p = "/" + p
    return "file://" + p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="gallery")
    ap.add_argument("--install", default="")
    ap.add_argument("--thumb-width", type=int, default=400)
    args = ap.parse_args()

    install = args.install or steam_install()
    if not install or not os.path.isdir(install):
        print("未检测到 Steam，可用 --install 指定 Steam 目录")
        sys.exit(2)

    libs = libraries(install)
    names = app_names(libs)
    shots = screenshots(install)

    out = args.out
    thumbs = os.path.join(out, "thumbs")
    os.makedirs(thumbs, exist_ok=True)
    dbp = os.path.join(out, "gallery.db")
    if os.path.exists(dbp):
        os.remove(dbp)
    conn = sqlite3.connect(dbp)
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE screenshots(id INTEGER PRIMARY KEY, appid TEXT, game TEXT, "
        "path TEXT, mtime REAL, thumb TEXT)"
    )

    rows = []
    for appid, path in shots:
        game = names.get(appid, "App " + appid)
        mtime = os.path.getmtime(path)
        h = hashlib.md5(path.encode("utf-8")).hexdigest()[:16]
        thumb = ""
        try:
            im = Image.open(path).convert("RGB")
            w, hh = im.size
            if w > args.thumb_width:
                im = im.resize((args.thumb_width, int(hh * args.thumb_width / w)))
            im.save(os.path.join(out, "thumbs", h + ".jpg"), "JPEG", quality=82)
            thumb = "thumbs/" + h + ".jpg"
        except Exception:
            pass
        cur.execute(
            "INSERT INTO screenshots(appid,game,path,mtime,thumb) VALUES(?,?,?,?,?)",
            (appid, game, path, mtime, thumb),
        )
        rows.append((appid, game, path, mtime, thumb))
    conn.commit()
    conn.close()

    groups = defaultdict(list)
    for r in rows:
        groups[r[1]].append(r)

    def esc(s):
        return (s.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))

    parts = ['<!doctype html><html lang="zh"><head><meta charset="utf-8">',
             "<title>GameShot Vault</title>",
             "<style>body{font-family:system-ui,'Segoe UI',Arial;margin:0;background:#14161a;color:#e8e8e8}"
             "h1{padding:16px 24px;margin:0;font-size:20px}"
             "h2{font-size:15px;color:#9ecbff;margin:22px 24px 8px}"
             ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;padding:0 24px}"
             ".card{background:#1e2229;border-radius:8px;overflow:hidden;text-decoration:none;color:#cfd3da;display:block}"
             ".card img{width:100%;display:block}.card span{display:block;padding:6px 8px;font-size:12px;color:#9aa3af}"
             "</style></head><body>",
             '<h1>GameShot Vault · 相册 &nbsp;<small>%d 张 · %d 个游戏</small></h1>'
             % (len(rows), len(groups))]

    for game, items in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        parts.append('<h2>%s <small>(%d)</small></h2><div class="grid">' % (esc(game), len(items)))
        for appid, g, path, mtime, thumb in sorted(items, key=lambda x: -x[3]):
            ts = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            src = thumb if thumb else to_uri(path)
            parts.append('<a class="card" href="%s" target="_blank"><img loading="lazy" '
                         'src="%s" alt=""><span>%s</span></a>' % (to_uri(path), src, ts))
        parts.append("</div>")
    parts.append("</body></html>")

    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fp:
        fp.write("\n".join(parts))

    print("ok: %d 张 / %d 个游戏 -> %s" % (len(rows), len(groups), os.path.join(out, "index.html")))
    print("DB:", dbp)


if __name__ == "__main__":
    main()