#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GameShot Vault · M3 引擎。

build：扫描 Steam + Xbox Game Bar + NVIDIA + 自定义目录截图 -> 关联游戏/来源 ->
       （可选）WinRT OCR -> SQLite -> 静态封面相册(HTML，Steam 游戏用 CDN 封面，带前端搜索)
find ：按关键词搜索截图
用法:
  python src/gameshot.py --out gallery --ocr
  python src/gameshot.py --out gallery --ocr --extra-dir D:/MyShots
  python src/gameshot.py --find 台词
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
STEAM_HEADER = "https://cdn.cloudflare.steamstatic.com/steam/apps/{}/header.jpg"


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


def steam_screenshots(install):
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


# ---------------- 多来源收集 ----------------
def add_dir(items, d, source):
    if not d or not os.path.isdir(d):
        return
    for f in glob.glob(os.path.join(d, "**", "*"), recursive=True):
        if f.lower().endswith(IMG_EXT) and os.path.isfile(f):
            items.append({"source": source, "appid": None, "game": source, "path": f})


def collect_sources(install, extra_dirs):
    items = []
    if install and os.path.isdir(install):
        names = app_names(libraries(install))
        for appid, path in steam_screenshots(install):
            items.append({"source": "Steam", "appid": appid,
                          "game": names.get(appid, "App " + appid), "path": path})
    up = os.path.expanduser("~")
    add_dir(items, os.path.join(up, "Videos", "Captures"), "Xbox Game Bar")
    add_dir(items, os.path.join(up, "Videos", "NVIDIA"), "NVIDIA")
    add_dir(items, os.path.join(up, "Pictures", "NVIDIA"), "NVIDIA")
    for d in extra_dirs:
        name = os.path.basename(os.path.normpath(d)) or "自定义"
        add_dir(items, d, "自定义/" + name)
    return items


def to_uri(path):
    p = os.path.abspath(path).replace("\\", "/")
    if not p.startswith("/"):
        p = "/" + p
    return "file://" + p


# ---------------- OCR ----------------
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


# ---------------- build ----------------
def build(install, out, thumb_width, do_ocr, langs, extra_dirs):
    items = collect_sources(install, extra_dirs)

    ocr_map = {}
    if do_ocr and items:
        try:
            import winsdk  # noqa: F401
            ocr_map = asyncio.run(_ocr_all([it["path"] for it in items], langs))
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
        "CREATE TABLE screenshots(id INTEGER PRIMARY KEY, source TEXT, appid TEXT, "
        "game TEXT, path TEXT, mtime REAL, thumb TEXT, ocr_text TEXT)"
    )

    rows = []
    for it in items:
        path = it["path"]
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
            "INSERT INTO screenshots(source,appid,game,path,mtime,thumb,ocr_text) "
            "VALUES(?,?,?,?,?,?,?)",
            (it["source"], it["appid"], it["game"], path, mtime, thumb, ocr_text),
        )
        rows.append({"source": it["source"], "appid": it["appid"], "game": it["game"],
                     "path": path, "mtime": mtime, "thumb": thumb, "ocr": ocr_text})
    conn.commit()
    conn.close()

    groups = defaultdict(list)
    for r in rows:
        groups[r["game"]].append(r)

    def esc(s):
        return (s.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))

    parts = ['<!doctype html><html lang="zh"><head><meta charset="utf-8">',
             "<title>GameShot Vault</title>",
             "<style>body{font-family:system-ui,'Segoe UI',Arial;margin:0;background:#14161a;color:#e8e8e8}"
             "h1{padding:16px 24px 8px;margin:0;font-size:20px}"
             "#bar{padding:0 24px 8px}#q{padding:8px 12px;width:min(420px,80%);border-radius:6px;"
             "border:1px solid #333;background:#1e2229;color:#eee;font-size:14px}"
             ".ghead{display:flex;align-items:center;gap:12px;margin:20px 24px 8px}"
             ".ghead img.cover{height:44px;border-radius:4px}"
             ".ghead h2{font-size:15px;color:#9ecbff;margin:0}"
             ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;padding:0 24px}"
             ".card{background:#1e2229;border-radius:8px;overflow:hidden;text-decoration:none;color:#cfd3da;display:block}"
             ".card img{width:100%;display:block}.card span{display:block;padding:6px 8px;font-size:12px;color:#9aa3af}"
             ".card em{display:block;padding:0 8px 8px;font-size:11px;color:#7f8894;font-style:normal;"
             "white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
             "#empty{display:none;padding:24px;color:#888}</style></head><body>",
             '<h1>GameShot Vault · 相册 &nbsp;<small>%d 张 · %d 组</small></h1>'
             % (len(rows), len(groups)),
             '<div id="bar"><input id="q" placeholder="搜台词 / 游戏名 / OCR 文本…" autocomplete="off"></div>',
             '<div id="empty">无匹配结果</div>']

    for game, its in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        cover = ""
        for r in its:
            if r["appid"]:
                cover = STEAM_HEADER.format(r["appid"])
                break
        covimg = ('<img class="cover" src="%s" alt="" onerror="this.style.display=\'none\'">'
                  % cover) if cover else ""
        parts.append('<div class="ghead">%s<h2>%s <small>(%d)</small></h2></div><div class="grid">'
                     % (covimg, esc(game), len(its)))
        for r in sorted(its, key=lambda x: -x["mtime"]):
            ts = datetime.datetime.fromtimestamp(r["mtime"]).strftime("%Y-%m-%d %H:%M")
            src = r["thumb"] if r["thumb"] else to_uri(r["path"])
            data_q = esc((r["game"] + " " + r["source"] + " " + r["ocr"]).lower())
            snip = esc(r["ocr"][:40]) if r["ocr"] else ""
            parts.append('<a class="card" data-q="%s" href="%s" target="_blank">'
                         '<img loading="lazy" src="%s" alt=""><span>%s · %s</span><em>%s</em></a>'
                         % (data_q, to_uri(r["path"]), src, esc(r["source"]), ts, snip))
        parts.append("</div>")

    parts.append("<script>const q=document.getElementById('q'),em=document.getElementById('empty');"
                 "q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase();let n=0;"
                 "document.querySelectorAll('.card').forEach(c=>{const hit=!v||(c.dataset.q||'').includes(v);"
                 "c.style.display=hit?'':'none';if(hit)n++;});em.style.display=n?'none':'block';});</script>")
    parts.append("</body></html>")

    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fp:
        fp.write("\n".join(parts))

    srcs = defaultdict(int)
    for r in rows:
        srcs[r["source"]] += 1
    print("ok: %d 张 / %d 组 (OCR=%s) 来源=%s -> %s"
          % (len(rows), len(groups), "on" if do_ocr else "off",
             dict(srcs), os.path.join(out, "index.html")))
    print("DB:", dbp)


def find(dbp, query):
    if not os.path.exists(dbp):
        print("未找到索引，请先 build:", dbp)
        sys.exit(2)
    conn = sqlite3.connect(dbp)
    cur = conn.cursor()
    like = "%" + query + "%"
    cur.execute(
        "SELECT source, game, path, ocr_text FROM screenshots "
        "WHERE game LIKE ? OR ocr_text LIKE ? OR source LIKE ? ORDER BY mtime DESC",
        (like, like, like),
    )
    rows = cur.fetchall()
    conn.close()
    print("匹配 %d 张：" % len(rows))
    for source, game, path, text in rows:
        snip = (text or "").replace("\n", " ")[:60]
        print("  [%s / %s] %s | %s" % (source, game, path, snip))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="gallery")
    ap.add_argument("--install", default="")
    ap.add_argument("--thumb-width", type=int, default=400)
    ap.add_argument("--ocr", action="store_true")
    ap.add_argument("--langs", default="zh-Hans-CN,ja")
    ap.add_argument("--extra-dir", action="append", default=[], help="额外截图目录（可多次）")
    ap.add_argument("--find", default="")
    args = ap.parse_args()

    if args.find:
        find(os.path.join(args.out, "gallery.db"), args.find)
        return

    install = args.install or steam_install()
    langs = [x.strip() for x in args.langs.split(",") if x.strip()]
    build(install, args.out, args.thumb_width, args.ocr, langs, args.extra_dir)


if __name__ == "__main__":
    main()