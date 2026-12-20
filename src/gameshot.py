#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GameShot Vault · M2 引擎。

build：扫描 Steam 截图 -> 关联游戏名 ->（可选）WinRT OCR -> SQLite 索引 -> 静态封面相册(HTML，带前端搜索)
find ：按关键词在游戏名 / OCR 文本里搜索截图（CLI LIKE 搜索）
用法:
  python src/gameshot.py --out gallery            # 扫描+相册
  python src/gameshot.py --out gallery --ocr      # 扫描+OCR+相册（可按台词搜）
  python src/gameshot.py --find 台词              # 搜索
"""
import argparse
import asyncio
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


# ---------------- Steam 定位与解析 ----------------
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


# ---------------- OCR（WinRT，经 winsdk） ----------------
async def _ocr_one(path, langs):
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.globalization import Language
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile, FileAccessMode
    try:
        f = await StorageFile.get_file_from_path_async(os.path.abspath(path))
        st = await f.open_async(FileAccessMode.READ)
        dec = await BitmapDecoder.create_async(st)
        bmp = await dec.get_software_bitmap_async()
        chunks = []
        for lang in langs:
            eng = OcrEngine.try_create_from_language(Language(lang))
            if eng is None:
                continue
            res = await eng.recognize_async(bmp)
            if res and res.text:
                chunks.append(res.text)
        return " ".join(chunks)
    except Exception:
        return ""


async def _ocr_all(paths, langs):
    res = {}
    for p in paths:
        res[p] = await _ocr_one(p, langs)
    return res


# ---------------- build：扫描 + OCR + 索引 + 相册 ----------------
def build(install, out, thumb_width, do_ocr, langs):
    libs = libraries(install)
    names = app_names(libs)
    shots = screenshots(install)

    ocr_map = {}
    if do_ocr and shots:
        try:
            import winsdk  # noqa: F401
            ocr_map = asyncio.run(_ocr_all([p for _, p in shots], langs))
        except Exception as e:
            print("OCR 跳过（winsdk 不可用）:", e)

    thumbs = os.path.join(out, "thumbs")
    os.makedirs(thumbs, exist_ok=True)
    dbp = os.path.join(out, "gallery.db")
    if os.path.exists(dbp):
        os.remove(dbp)
    conn = sqlite3.connect(dbp)
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE screenshots(id INTEGER PRIMARY KEY, appid TEXT, game TEXT, "
        "path TEXT, mtime REAL, thumb TEXT, ocr_text TEXT)"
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
            if w > thumb_width:
                im = im.resize((thumb_width, int(hh * thumb_width / w)))
            im.save(os.path.join(out, "thumbs", h + ".jpg"), "JPEG", quality=82)
            thumb = "thumbs/" + h + ".jpg"
        except Exception:
            pass
        ocr_text = ocr_map.get(path, "")
        cur.execute(
            "INSERT INTO screenshots(appid,game,path,mtime,thumb,ocr_text) VALUES(?,?,?,?,?,?)",
            (appid, game, path, mtime, thumb, ocr_text),
        )
        rows.append((appid, game, path, mtime, thumb, ocr_text))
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
             "h1{padding:16px 24px 8px;margin:0;font-size:20px}"
             "#bar{padding:0 24px 8px}#q{padding:8px 12px;width:min(420px,80%);border-radius:6px;"
             "border:1px solid #333;background:#1e2229;color:#eee;font-size:14px}"
             "h2{font-size:15px;color:#9ecbff;margin:20px 24px 8px}"
             ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;padding:0 24px}"
             ".card{background:#1e2229;border-radius:8px;overflow:hidden;text-decoration:none;color:#cfd3da;display:block}"
             ".card img{width:100%;display:block}.card span{display:block;padding:6px 8px;font-size:12px;color:#9aa3af}"
             ".card em{display:block;padding:0 8px 8px;font-size:11px;color:#7f8894;font-style:normal;"
             "white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
             "#empty{display:none;padding:24px;color:#888}</style></head><body>",
             '<h1>GameShot Vault · 相册 &nbsp;<small>%d 张 · %d 个游戏</small></h1>'
             % (len(rows), len(groups)),
             '<div id="bar"><input id="q" placeholder="搜台词 / 游戏名 / OCR 文本…" autocomplete="off"></div>',
             '<div id="empty">无匹配结果</div>']

    for game, items in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        parts.append('<h2>%s <small>(%d)</small></h2><div class="grid">' % (esc(game), len(items)))
        for appid, g, path, mtime, thumb, ocr_text in sorted(items, key=lambda x: -x[3]):
            ts = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            src = thumb if thumb else to_uri(path)
            data_q = esc((g + " " + ocr_text).lower())
            snippet = esc(ocr_text[:40]) if ocr_text else ""
            parts.append('<a class="card" data-q="%s" href="%s" target="_blank">'
                         '<img loading="lazy" src="%s" alt=""><span>%s</span><em>%s</em></a>'
                         % (data_q, to_uri(path), src, ts, snippet))
        parts.append("</div>")

    parts.append("<script>"
                 "const q=document.getElementById('q'),em=document.getElementById('empty');"
                 "q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase();let n=0;"
                 "document.querySelectorAll('.card').forEach(c=>{"
                 "const hit=!v||(c.dataset.q||'').includes(v);c.style.display=hit?'':'none';if(hit)n++;});"
                 "em.style.display=n?'none':'block';});"
                 "</script>")
    parts.append("</body></html>")

    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fp:
        fp.write("\n".join(parts))

    print("ok: %d 张 / %d 个游戏 (OCR=%s) -> %s"
          % (len(rows), len(groups), "on" if do_ocr else "off", os.path.join(out, "index.html")))
    print("DB:", dbp)


# ---------------- find：CLI 搜索 ----------------
def find(dbp, query):
    if not os.path.exists(dbp):
        print("未找到索引，请先 build:", dbp)
        sys.exit(2)
    conn = sqlite3.connect(dbp)
    cur = conn.cursor()
    like = "%" + query + "%"
    cur.execute(
        "SELECT game, path, ocr_text FROM screenshots "
        "WHERE game LIKE ? OR ocr_text LIKE ? ORDER BY mtime DESC",
        (like, like),
    )
    rows = cur.fetchall()
    conn.close()
    print("匹配 %d 张：" % len(rows))
    for game, path, text in rows:
        snip = (text or "").replace("\n", " ")[:60]
        print("  [%s] %s | %s" % (game, path, snip))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="gallery")
    ap.add_argument("--install", default="")
    ap.add_argument("--thumb-width", type=int, default=400)
    ap.add_argument("--ocr", action="store_true", help="对截图做 WinRT OCR（可按台词搜）")
    ap.add_argument("--langs", default="zh-Hans-CN,ja")
    ap.add_argument("--find", default="", help="在已有索引中搜索关键词")
    args = ap.parse_args()

    if args.find:
        find(os.path.join(args.out, "gallery.db"), args.find)
        return

    install = args.install or steam_install()
    if not install or not os.path.isdir(install):
        print("未检测到 Steam，可用 --install 指定 Steam 目录")
        sys.exit(2)
    langs = [x.strip() for x in args.langs.split(",") if x.strip()]
    build(install, args.out, args.thumb_width, args.ocr, langs)


if __name__ == "__main__":
    main()