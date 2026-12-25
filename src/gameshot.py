#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GameShot Vault · M5 引擎。

build：扫描 Steam + Xbox Game Bar + NVIDIA + 自定义目录的截图与视频(Clips) ->
       关联游戏/来源 ->（图片可选 OCR）-> 视频 ffmpeg 抽帧 ->
       封面（SteamGridDB 有 key 则用，否则 Steam CDN header）-> SQLite -> 静态相册(HTML)
find ：按关键词搜索媒体
用法:
  python src/gameshot.py --out gallery --ocr
  python src/gameshot.py --out gallery --ocr --sgdb-key <KEY> --sgdb-proxy http://127.0.0.1:7897
  python src/gameshot.py --find 台词
"""
import argparse
import asyncio
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import urllib.parse
import urllib.request
from collections import defaultdict

from PIL import Image

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp")
VIDEO_EXT = (".mp4", ".webm", ".mov", ".mkv", ".avi")
MEDIA_EXT = IMG_EXT + VIDEO_EXT
STEAM_HEADER = "https://cdn.cloudflare.steamstatic.com/steam/apps/{}/header.jpg"
VID_PLACEHOLDER = ("data:image/svg+xml;utf8,"
                   "<svg xmlns='http://www.w3.org/2000/svg' width='400' height='225'>"
                   "<rect width='100%25' height='100%25' fill='%23222a33'/>"
                   "<text x='50%25' y='50%25' fill='%237f8894' font-size='48' "
                   "text-anchor='middle' dominant-baseline='middle'>&#9654;</text></svg>")


def kind_of(path):
    return "video" if path.lower().endswith(VIDEO_EXT) else "image"


def find_ffmpeg():
    p = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if p and os.path.exists(p):
        return p
    for cand in (r"E:\tools\ffmpeg\bin\ffmpeg.exe", r"C:\ffmpeg\bin\ffmpeg.exe"):
        if os.path.exists(cand):
            return cand
    return None


def video_poster(video, outjpg, ffmpeg):
    if not ffmpeg:
        return False
    try:
        subprocess.run(
            [ffmpeg, "-y", "-ss", "1", "-i", video, "-frames:v", "1",
             "-vf", "scale=400:-1", outjpg],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25)
        return os.path.exists(outjpg)
    except Exception:
        return False


def sgdb_cover(game, api_key, proxy, cache):
    """SteamGridDB 封面（600x900 grid）。无 key 返回 None，由调用方回退 Steam header。"""
    if not api_key:
        return None
    if game in cache:
        return cache[game]
    url = None
    try:
        handlers = []
        if proxy:
            handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
        opener = urllib.request.build_opener(*handlers)
        headers = {"Authorization": "Bearer " + api_key, "User-Agent": "GameShotVault/0.1"}
        q = urllib.parse.quote(game)
        req = urllib.request.Request(
            "https://www.steamgriddb.com/api/v2/search/autocomplete/" + q, headers=headers)
        data = json.loads(opener.open(req, timeout=10).read())
        if data.get("success") and data.get("data"):
            gid = data["data"][0]["id"]
            req2 = urllib.request.Request(
                "https://www.steamgriddb.com/api/v2/grids/game/%d?dimensions=600x900" % gid,
                headers=headers)
            data2 = json.loads(opener.open(req2, timeout=10).read())
            if data2.get("success") and data2.get("data"):
                url = data2["data"][0]["url"]
    except Exception:
        url = None
    cache[game] = url
    return url


# ---------------- Steam ----------------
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


def steam_media(install, names):
    items = []
    ud = os.path.join(install, "userdata")
    if not os.path.isdir(ud):
        return items

    def game_of(appid):
        return names.get(appid, "App " + appid)

    for acct in os.listdir(ud):
        remote = os.path.join(ud, acct, "760", "remote")
        if os.path.isdir(remote):
            for appid in os.listdir(remote):
                for sub in ("screenshots", "clips"):
                    d = os.path.join(remote, appid, sub)
                    if os.path.isdir(d):
                        for f in glob.glob(os.path.join(d, "*")):
                            if f.lower().endswith(MEDIA_EXT) and os.path.isfile(f):
                                items.append({"source": "Steam", "appid": appid,
                                              "game": game_of(appid), "path": f})
        gr = os.path.join(ud, acct, "gamerecordings")
        if os.path.isdir(gr):
            for f in glob.glob(os.path.join(gr, "**", "*"), recursive=True):
                if f.lower().endswith(VIDEO_EXT) and os.path.isfile(f):
                    # appid 取 gamerecordings 之下的第一个纯数字目录段。
                    # 旧写法对整条路径做 re.search，先撞上 userdata/<accountid>/ 的账号 ID（8 位数字），
                    # 所有 Game Recordings 都被归到 "App <账号ID>" 而不是真实游戏。
                    rel = os.path.relpath(f, gr).replace("\\", "/").split("/")
                    appid = next((seg for seg in rel[:-1]
                                  if seg.isdigit() and len(seg) >= 3), "0")
                    items.append({"source": "Steam", "appid": appid,
                                  "game": game_of(appid), "path": f})
    return items


def add_dir(items, d, source):
    if not d or not os.path.isdir(d):
        return
    for f in glob.glob(os.path.join(d, "**", "*"), recursive=True):
        if f.lower().endswith(MEDIA_EXT) and os.path.isfile(f):
            items.append({"source": source, "appid": None, "game": source, "path": f})


def collect_sources(install, extra_dirs):
    items = []
    if install and os.path.isdir(install):
        items += steam_media(install, app_names(libraries(install)))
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


# ---------------- OCR（仅图片） ----------------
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
def build(install, out, thumb_width, do_ocr, langs, extra_dirs, sgdb_key, sgdb_proxy):
    items = collect_sources(install, extra_dirs)
    ffmpeg = find_ffmpeg()

    imgs = [it["path"] for it in items if kind_of(it["path"]) == "image"]
    ocr_map = {}
    if do_ocr and imgs:
        try:
            import winsdk  # noqa: F401
            ocr_map = asyncio.run(_ocr_all(imgs, langs))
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
        "CREATE TABLE media(id INTEGER PRIMARY KEY, kind TEXT, source TEXT, appid TEXT, "
        "game TEXT, path TEXT, mtime REAL, thumb TEXT, ocr_text TEXT)"
    )

    rows = []
    for it in items:
        path = it["path"]
        kind = kind_of(path)
        mtime = os.path.getmtime(path)
        h = hashlib.md5(path.encode("utf-8")).hexdigest()[:16]
        thumb = ""
        if kind == "image":
            try:
                im = Image.open(path).convert("RGB")
                w, hh = im.size
                if w > thumb_width:
                    im = im.resize((thumb_width, int(hh * thumb_width / w)))
                im.save(os.path.join(out, "thumbs", h + ".jpg"), "JPEG", quality=82)
                thumb = "thumbs/" + h + ".jpg"
            except Exception:
                pass
        else:
            if video_poster(path, os.path.join(out, "thumbs", h + ".jpg"), ffmpeg):
                thumb = "thumbs/" + h + ".jpg"
        ocr_text = ocr_map.get(path, "") if kind == "image" else ""
        cur.execute(
            "INSERT INTO media(kind,source,appid,game,path,mtime,thumb,ocr_text) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (kind, it["source"], it["appid"], it["game"], path, mtime, thumb, ocr_text),
        )
        rows.append({"kind": kind, "source": it["source"], "appid": it["appid"],
                     "game": it["game"], "path": path, "mtime": mtime,
                     "thumb": thumb, "ocr": ocr_text})
    conn.commit()
    conn.close()

    groups = defaultdict(list)
    for r in rows:
        groups[r["game"]].append(r)

    sgdb_cache = {}
    sgdb_used = 0

    def esc(s):
        return (s.replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace('"', "&quot;"))

    nvid = sum(1 for r in rows if r["kind"] == "video")
    parts = ['<!doctype html><html lang="zh"><head><meta charset="utf-8">',
             "<title>GameShot Vault</title>",
             "<style>body{font-family:system-ui,'Segoe UI',Arial;margin:0;background:#14161a;color:#e8e8e8}"
             "h1{padding:16px 24px 8px;margin:0;font-size:20px}"
             "#bar{padding:0 24px 8px}#q{padding:8px 12px;width:min(420px,80%);border-radius:6px;"
             "border:1px solid #333;background:#1e2229;color:#eee;font-size:14px}"
             ".ghead{display:flex;align-items:center;gap:12px;margin:20px 24px 8px}"
             ".ghead img.cover{height:60px;border-radius:4px}"
             ".ghead h2{font-size:15px;color:#9ecbff;margin:0}"
             ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;padding:0 24px}"
             ".card{background:#1e2229;border-radius:8px;overflow:hidden;text-decoration:none;color:#cfd3da;display:block;position:relative}"
             ".card img{width:100%;display:block}.card span{display:block;padding:6px 8px;font-size:12px;color:#9aa3af}"
             ".card em{display:block;padding:0 8px 8px;font-size:11px;color:#7f8894;font-style:normal;"
             "white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
             ".badge{position:absolute;top:6px;right:6px;background:#000a;color:#fff;font-size:11px;padding:2px 6px;border-radius:4px}"
             ".fbtn{margin-left:8px;padding:6px 10px;border-radius:6px;border:1px solid #333;"
             "background:#1e2229;color:#bbb;cursor:pointer}.fbtn.on{background:#2b6cb0;color:#fff}"
             ".card video{width:100%;display:block;background:#000}"
             "#empty{display:none;padding:24px;color:#888}</style></head><body>",
             '<h1>GameShot Vault · 相册 &nbsp;<small>%d 图 · %d 视频 · %d 组</small></h1>'
             % (len(rows) - nvid, nvid, len(groups)),
             '<div id="bar"><input id="q" placeholder="搜台词 / 游戏名 / 来源…" autocomplete="off">'
             '<button class="fbtn" data-f="all">全部</button>'
             '<button class="fbtn" data-f="image">仅图片</button>'
             '<button class="fbtn" data-f="video">仅视频</button></div>',
             '<div id="empty">无匹配结果</div>']

    for game, its in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        appid = next((r["appid"] for r in its if r["appid"] and r["appid"] != "0"), None)
        cover = None
        if appid:
            cover = sgdb_cover(game, sgdb_key, sgdb_proxy, sgdb_cache)
            if cover:
                sgdb_used += 1
            else:
                cover = STEAM_HEADER.format(appid)
        covimg = ('<img class="cover" src="%s" alt="" onerror="this.style.display=\'none\'">'
                  % esc(cover)) if cover else ""
        parts.append('<div class="ghead">%s<h2>%s <small>(%d)</small></h2></div><div class="grid">'
                     % (covimg, esc(game), len(its)))
        for r in sorted(its, key=lambda x: -x["mtime"]):
            ts = datetime.datetime.fromtimestamp(r["mtime"]).strftime("%Y-%m-%d %H:%M")
            data_q = esc((r["game"] + " " + r["source"] + " " + r["ocr"] + " " + r["kind"]).lower())
            snip = esc(r["ocr"][:40]) if r["ocr"] else ""
            if r["kind"] == "video":
                poster = r["thumb"] if r["thumb"] else VID_PLACEHOLDER
                parts.append('<div class="card" data-q="%s" data-kind="video">'
                             '<video controls preload="metadata" poster="%s" src="%s"></video>'
                             '<span>▶ 视频 · %s · %s</span><em>%s</em></div>'
                             % (data_q, poster, to_uri(r["path"]), esc(r["source"]), ts, snip))
            else:
                src = r["thumb"] if r["thumb"] else to_uri(r["path"])
                parts.append('<a class="card" data-q="%s" data-kind="image" href="%s" target="_blank">'
                             '<img loading="lazy" src="%s" alt="">'
                             '<span>%s · %s</span><em>%s</em></a>'
                             % (data_q, to_uri(r["path"]), src, esc(r["source"]), ts, snip))
        parts.append("</div>")

    parts.append("<script>let f='all';const q=document.getElementById('q'),em=document.getElementById('empty');"
                 "function apply(){const v=q.value.trim().toLowerCase();let n=0;"
                 "document.querySelectorAll('.card').forEach(c=>{"
                 "const okKind=(f==='all')||(c.dataset.kind===f);"
                 "const okQ=!v||(c.dataset.q||'').includes(v);"
                 "const hit=okKind&&okQ;c.style.display=hit?'':'none';if(hit)n++;});"
                 "em.style.display=n?'none':'block';}"
                 "q.addEventListener('input',apply);"
                 "document.querySelectorAll('.fbtn').forEach(b=>b.addEventListener('click',()=>{"
                 "f=b.dataset.f;document.querySelectorAll('.fbtn').forEach(x=>x.classList.remove('on'));"
                 "b.classList.add('on');apply();}));"
                 "apply();</script>")
    parts.append("</body></html>")

    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fp:
        fp.write("\n".join(parts))

    srcs = defaultdict(int)
    for r in rows:
        srcs[r["source"]] += 1
    print("ok: %d 图 / %d 视频 / %d 组 (OCR=%s, ffmpeg=%s, sgdb封面=%d) 来源=%s -> %s"
          % (len(rows) - nvid, nvid, len(groups), "on" if do_ocr else "off",
             "yes" if ffmpeg else "no", sgdb_used, dict(srcs), os.path.join(out, "index.html")))
    print("DB:", dbp)


def find(dbp, query):
    if not os.path.exists(dbp):
        print("未找到索引，请先 build:", dbp)
        sys.exit(2)
    conn = sqlite3.connect(dbp)
    cur = conn.cursor()
    like = "%" + query + "%"
    cur.execute(
        "SELECT kind, source, game, path, ocr_text FROM media "
        "WHERE game LIKE ? OR ocr_text LIKE ? OR source LIKE ? ORDER BY mtime DESC",
        (like, like, like),
    )
    rows = cur.fetchall()
    conn.close()
    print("匹配 %d 项：" % len(rows))
    for kind, source, game, path, text in rows:
        snip = (text or "").replace("\n", " ")[:50]
        print("  [%s/%s/%s] %s | %s" % (kind, source, game, path, snip))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="gallery")
    ap.add_argument("--install", default="")
    ap.add_argument("--thumb-width", type=int, default=400)
    ap.add_argument("--ocr", action="store_true")
    ap.add_argument("--langs", default="zh-Hans-CN,ja")
    ap.add_argument("--extra-dir", action="append", default=[])
    ap.add_argument("--sgdb-key", default=os.environ.get("STEAMGRIDDB_API_KEY", ""))
    ap.add_argument("--sgdb-proxy", default=os.environ.get("SGDB_PROXY", ""))
    ap.add_argument("--find", default="")
    args = ap.parse_args()

    if args.find:
        find(os.path.join(args.out, "gallery.db"), args.find)
        return

    install = args.install or steam_install()
    langs = [x.strip() for x in args.langs.split(",") if x.strip()]
    build(install, args.out, args.thumb_width, args.ocr, langs,
          args.extra_dir, args.sgdb_key, args.sgdb_proxy)


if __name__ == "__main__":
    main()