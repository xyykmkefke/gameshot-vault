#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成合成「游戏风」OCR 测试样本（渐变背景 + 模糊 + 描边文字），带 manifest 作为 ground-truth。
用途：在拿不到真实游戏截图前，为 ocr_probe.py 提供可复现的基线样本。"""
import os
import json
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

WINDIR = os.environ.get("WINDIR", r"C:\Windows")
FONTS = os.path.join(WINDIR, "Fonts")


def font(name, size):
    p = os.path.join(FONTS, name)
    if os.path.exists(p):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


# 类别 -> (字体文件, 句子列表)
SAMPLES = {
    "cn_dark": ("msyh.ttc", [
        "前方高能反应，注意闪避",
        "任务目标已更新，前往安全屋",
        "这把武器伤害很高但后坐力大",
        "你已进入敌方控制区域",
    ]),
    "cn_stroke": ("simhei.ttf", [
        "Boss 战即将开始，请做好准备",
        "弹药不足，请及时补充",
        "你获得了一件传奇装备",
        "生命值过低，立即治疗",
    ]),
    "en_outline": ("arialbd.ttf", [
        "Mission failed, retry the checkpoint",
        "Low ammo, reload now",
        "You found a legendary weapon",
        "Enemy approaching from the north",
    ]),
    "en_style": ("impact.ttf", [
        "FINAL BOSS",
        "GAME OVER",
        "LEVEL UP",
        "CRITICAL HIT",
    ]),
}


def gradient(w, h, top, bot):
    strip = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[k] * (1 - t) + bot[k] * t) for k in range(3))
        strip.putpixel((0, y), c)
    return strip.resize((w, h))


def make(outdir):
    os.makedirs(outdir, exist_ok=True)
    manifest = []
    random.seed(42)
    for cat, (fname, sents) in SAMPLES.items():
        f = font(fname, 64)
        for i, txt in enumerate(sents):
            w, h = 1280, 720
            top = (random.randint(8, 50),) * 3
            bot = (random.randint(60, 140),) * 3
            img = gradient(w, h, top, bot).filter(ImageFilter.GaussianBlur(3))
            d = ImageDraw.Draw(img)
            bbox = d.textbbox((0, 0), txt, font=f)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x, y = (w - tw) // 2, (h - th) // 2
            stroke = 0 if cat == "en_style" else 3
            d.text((x, y), txt, font=f, fill=(240, 240, 240),
                   stroke_width=stroke, stroke_fill=(0, 0, 0))
            name = "%s_%d.png" % (cat, i)
            img.save(os.path.join(outdir, name))
            manifest.append({"image": name, "category": cat, "text": txt})
    with open(os.path.join(outdir, "manifest.jsonl"), "w", encoding="utf-8") as fp:
        for m in manifest:
            fp.write(json.dumps(m, ensure_ascii=False) + "\n")
    print("generated %d samples -> %s" % (len(manifest), outdir))


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join("assets", "samples", "synthetic")
    make(out)