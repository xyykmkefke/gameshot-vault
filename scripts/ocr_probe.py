#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WinRT OCR 探针（Windows.Media.Ocr，经 winsdk 调用）。

- 对目录内图片做 OCR，默认双引擎 zh-Hans-CN + ja 合并。
- 若存在 manifest.jsonl（每行 {"image","category","text"}）则计算 CER、2-gram 召回。
- 输出 JSON 报告（可选 --out）。

指标定义：
- CER：字符级编辑距离 / ground-truth 长度（越低越好），取两引擎中较优者。
- 2-gram 召回：gt 的字符 2-gram 中出现在任一引擎 OCR 文本里的比例（越高越好）。
"""
import argparse
import asyncio
import json
import os
import re
import time


def norm(s):
    s = s.lower()
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[^0-9a-z\u4e00-\u9fff\u3040-\u30ff]", "", s)
    return s


def bigrams(s):
    if len(s) < 2:
        return set([s]) if s else set()
    return set(s[i:i + 2] for i in range(len(s) - 1))


def lev(a, b):
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb]


async def ocr_one(path, lang):
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.globalization import Language
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile, FileAccessMode
    try:
        f = await StorageFile.get_file_from_path_async(os.path.abspath(path))
        st = await f.open_async(FileAccessMode.READ)
        dec = await BitmapDecoder.create_async(st)
        bmp = await dec.get_software_bitmap_async()
        eng = OcrEngine.try_create_from_language(Language(lang))
        if eng is None:
            return ""
        res = await eng.recognize_async(bmp)
        return res.text or ""
    except Exception:
        return ""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--langs", default="zh-Hans-CN,ja")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    langs = [x.strip() for x in args.langs.split(",") if x.strip()]
    manifest_path = args.manifest or os.path.join(args.dir, "manifest.jsonl")

    entries = []
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as fp:
            for line in fp:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
    else:
        for n in sorted(os.listdir(args.dir)):
            if n.lower().endswith((".png", ".jpg", ".jpeg", ".bmp")):
                entries.append({"image": n, "category": "-", "text": ""})

    rows = []
    for e in entries:
        p = os.path.join(args.dir, e["image"])
        t0 = time.time()
        texts = [await ocr_one(p, lang) for lang in langs]
        dt = time.time() - t0
        gt = e.get("text", "")
        if gt:
            gtn = norm(gt)
            gtbig = bigrams(gtn)
            merged = set()
            for t in texts:
                merged |= bigrams(norm(t))
            recall = len(gtbig & merged) / len(gtbig) if gtbig else 1.0
            cers = [lev(gtn, norm(t)) / max(1, len(gtn)) for t in texts]
            best_cer = min(cers) if cers else 1.0
            rows.append({"image": e["image"], "category": e.get("category", "-"),
                         "cer": round(best_cer, 3), "recall2": round(recall, 3),
                         "sec": round(dt, 3),
                         "ocr": " || ".join(x.replace("\n", " ") for x in texts if x)})
        else:
            rows.append({"image": e["image"], "category": e.get("category", "-"),
                         "cer": None, "recall2": None, "sec": round(dt, 3),
                         "ocr": " || ".join(x.replace("\n", " ") for x in texts if x)})

    from collections import defaultdict
    agg = defaultdict(lambda: {"n": 0, "cer": 0.0, "rec": 0.0})
    for r in rows:
        if r["recall2"] is not None:
            a = agg[r["category"]]
            a["n"] += 1
            a["cer"] += r["cer"]
            a["rec"] += r["recall2"]
    per_cat = {k: {"n": a["n"], "avg_cer": round(a["cer"] / a["n"], 3),
                   "avg_recall2": round(a["rec"] / a["n"], 3)}
               for k, a in agg.items() if a["n"] > 0}

    tot = [r for r in rows if r["recall2"] is not None]
    overall = None
    if tot:
        overall = {
            "n": len(tot),
            "avg_cer": round(sum(r["cer"] for r in tot) / len(tot), 3),
            "avg_recall2": round(sum(r["recall2"] for r in tot) / len(tot), 3),
            "pass_rate_recall_ge_0_9": round(
                sum(1 for r in tot if r["recall2"] >= 0.9) / len(tot), 3),
        }

    report = {"langs": langs, "per_category": per_cat, "overall": overall, "rows": rows}
    print(json.dumps({"langs": langs, "per_category": per_cat, "overall": overall},
                     ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fp:
            json.dump(report, fp, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    asyncio.run(main())