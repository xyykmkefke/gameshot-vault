# -*- coding: utf-8 -*-
"""`gameshot.video_poster` 的 ffmpeg 抽帧测试。

video_poster 直接接收 ffmpeg 可执行文件路径参数，因此测试把
imageio-ffmpeg 自带的静态 ffmpeg 传进去即可，无需改产品逻辑、也不依赖系统 PATH。
CI（ubuntu，不装 imageio-ffmpeg）在收集期整体 skip。
"""
import importlib.util
import os
import subprocess

import pytest
from PIL import Image

import gameshot

HAS_IMAGEIO_FFMPEG = importlib.util.find_spec("imageio_ffmpeg") is not None


def _resolve_ffmpeg():
    if not HAS_IMAGEIO_FFMPEG:
        return None
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        return exe if exe and os.path.exists(exe) else None
    except Exception:
        return None


FFMPEG = _resolve_ffmpeg()

requires_ffmpeg = pytest.mark.skipif(
    not FFMPEG, reason="需要 imageio-ffmpeg 提供的 ffmpeg 二进制，CI 无则跳过")


def _make_video(path, seconds=2, size="320x240"):
    """用 ffmpeg 的 lavfi testsrc 合成一段小视频（默认 2 秒，覆盖 -ss 1 抽帧点）。"""
    cmd = [FFMPEG, "-y", "-f", "lavfi", "-i",
           "testsrc=duration=%d:size=%s:rate=10" % (seconds, size),
           "-pix_fmt", "yuv420p", "-c:v", "libx264", str(path)]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   timeout=60, check=True)
    return path


def test_video_poster_without_ffmpeg_returns_false(tmp_path):
    """无 ffmpeg 路径时直接短路返回 False（纯逻辑，本机与 CI 都会执行）。"""
    video = tmp_path / "whatever.mp4"
    video.write_bytes(b"\x00")
    assert gameshot.video_poster(str(video), str(tmp_path / "o.jpg"), None) is False


@requires_ffmpeg
def test_video_poster_produces_thumbnail(tmp_path):
    video = _make_video(tmp_path / "clip.mp4")
    out = tmp_path / "poster.jpg"
    assert gameshot.video_poster(str(video), str(out), FFMPEG) is True
    assert out.exists() and out.stat().st_size > 0
    with Image.open(out) as im:
        assert im.width == 400          # video_poster 内用 -vf scale=400:-1
        assert im.height > 0


@requires_ffmpeg
def test_video_poster_bad_input_returns_false(tmp_path):
    out = tmp_path / "nope.jpg"
    assert gameshot.video_poster(str(tmp_path / "missing.mp4"), str(out), FFMPEG) is False
    assert not out.exists()