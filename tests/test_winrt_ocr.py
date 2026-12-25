# -*- coding: utf-8 -*-
"""WinRT OCR（Windows.Media.Ocr，经 winsdk 调用）的真机测试。

补的是旧「故意不测」里的 OCR 侧：`gameshot._ocr_one` / `_ocr_all` 对真实图片
能否识别出中/英文字。依赖 winsdk + 系统 OCR 语言包；CI（ubuntu，无 winsdk）
在收集期即整体 skip，不会红。
"""
import asyncio
import importlib.util
import os

import pytest
from PIL import Image, ImageDraw, ImageFont

import gameshot

HAS_WINSDK = importlib.util.find_spec("winsdk") is not None


def _available_langs():
    """返回系统可用 OCR 语言 tag 集合；winsdk 不可用或探测异常时返回空集。"""
    if not HAS_WINSDK:
        return set()
    try:
        from winsdk.windows.media.ocr import OcrEngine
        return {l.language_tag for l in OcrEngine.available_recognizer_languages}
    except Exception:
        return set()


AVAILABLE_LANGS = _available_langs()


def _find_font():
    """找一个能渲染中英文的 TTF/TTC 字体（Windows 自带）。"""
    fonts_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for name in ("msyh.ttc", "msyhbd.ttc", "simhei.ttf", "simsun.ttc", "arial.ttf"):
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            return p
    return None


FONT = _find_font()

requires_winsdk = pytest.mark.skipif(
    not HAS_WINSDK, reason="需要 winsdk（Windows SDK 的 Python 投影），CI 无则跳过")
requires_font = pytest.mark.skipif(
    FONT is None, reason="未找到可渲染文字的 TTF 字体")


def _make_image(path, text, size=72, box=(760, 220)):
    img = Image.new("RGB", box, "white")
    ImageDraw.Draw(img).text((24, 50), text, font=ImageFont.truetype(FONT, size), fill="black")
    img.save(str(path))
    return path


@requires_winsdk
@requires_font
@pytest.mark.skipif("zh-Hans-CN" not in AVAILABLE_LANGS,
                    reason="系统缺中文 OCR 语言包 zh-Hans-CN")
def test_ocr_one_recognizes_chinese_text(tmp_path):
    p = _make_image(tmp_path / "cn.png", "欢迎来到夜之城")
    text = asyncio.run(gameshot._ocr_one(str(p), ["zh-Hans-CN"]))
    assert text, "中文图片未识别出任何文字"
    assert "夜之城" in text.replace(" ", ""), "识别结果缺少关键词：%r" % text


@requires_winsdk
@requires_font
@pytest.mark.skipif("en-GB" not in AVAILABLE_LANGS,
                    reason="系统缺英文 OCR 语言包 en-GB")
def test_ocr_one_recognizes_english_text(tmp_path):
    p = _make_image(tmp_path / "en.png", "Night City")
    text = asyncio.run(gameshot._ocr_one(str(p), ["en-GB"]))
    assert text, "英文图片未识别出任何文字"
    low = text.lower().replace(" ", "")
    assert "night" in low and "city" in low, "识别结果缺少关键词：%r" % text


@requires_winsdk
@requires_font
@pytest.mark.skipif(not ({"zh-Hans-CN", "en-GB"} & AVAILABLE_LANGS),
                    reason="系统无可用 OCR 语言包")
def test_ocr_all_returns_text_per_path(tmp_path):
    cn = _make_image(tmp_path / "a.png", "欢迎来到夜之城")
    en = _make_image(tmp_path / "b.png", "Night City")
    res = asyncio.run(gameshot._ocr_all([str(cn), str(en)], ["zh-Hans-CN", "en-GB"]))
    assert set(res.keys()) == {str(cn), str(en)}
    assert all(isinstance(v, str) for v in res.values())
    assert any(v.strip() for v in res.values()), "两张图均未识别出文字"


@requires_winsdk
def test_ocr_one_missing_file_returns_empty(tmp_path):
    res = asyncio.run(gameshot._ocr_one(str(tmp_path / "missing.png"), ["zh-Hans-CN"]))
    assert res == ""