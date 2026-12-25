# -*- coding: utf-8 -*-
"""src/gameshot.py 的离线纯逻辑测试（不依赖 Windows OCR / winsdk / ffmpeg / 真实 Steam）。"""
import sqlite3

import pytest
from PIL import Image

import gameshot


# ---------------- 夹具：在 tmp_path 下造一棵最小 Steam 目录 ----------------
def write(p, text=""):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def touch(p, data=b"x"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def make_steam(root, acct="12345678"):
    """造一个最小 Steam 安装：两个库、两个 manifest、若干截图 / clip。"""
    inst = root / "Steam"
    lib2 = root / "SteamLibrary"
    write(inst / "steamapps" / "libraryfolders.vdf", r'''
"libraryfolders"
{
	"0"
	{
		"path"		"%s"
	}
	"1"
	{
		"path"		"%s"
	}
	"2"
	{
		"path"		"%s"
	}
}
''' % (str(inst).replace("\\", "\\\\"), str(lib2).replace("\\", "\\\\"),
      str(inst).replace("\\", "\\\\")))  # 与第 0 条重复，应被去重
    write(inst / "steamapps" / "appmanifest_730.acf",
          '"AppState"\n{\n\t"appid"\t\t"730"\n\t"name"\t\t"Counter-Strike 2"\n}\n')
    write(lib2 / "steamapps" / "appmanifest_999.acf",
          '"AppState"\n{\n\t"appid"\t\t"999"\n\t"name"\t\t"A & B <demo>"\n}\n')
    write(lib2 / "steamapps" / "appmanifest_777.acf", '"AppState"\n{\n\t"appid"\t\t"777"\n}\n')
    write(lib2 / "steamapps" / "appmanifest_bad.acf", '"AppState"\n{\n\t"name"\t\t"no appid"\n}\n')
    remote = inst / "userdata" / acct / "760" / "remote"
    touch(remote / "730" / "screenshots" / "20260101_1.jpg")
    touch(remote / "730" / "screenshots" / "note.txt")          # 非媒体，应忽略
    touch(remote / "730" / "clips" / "20260101_1.mp4")
    touch(remote / "424242" / "screenshots" / "x.PNG")          # 未登记 appid
    touch(remote / "999" / "screenshots" / "demo.png")          # 游戏名带 & < >
    gr = inst / "userdata" / acct / "gamerecordings"
    touch(gr / "730" / "sub" / "rec.mp4")                       # 路径含 /730/ → 归到 730
    touch(gr / "misc" / "readme.md")                            # 非视频，跳过
    return inst, lib2


# ---------------- kind_of ----------------
@pytest.mark.parametrize("name,kind", [
    ("a.jpg", "image"), ("a.JPEG", "image"), ("a.png", "image"), ("a.bmp", "image"),
    ("a.mp4", "video"), ("a.WEBM", "video"), ("a.mov", "video"), ("a.mkv", "video"), ("a.avi", "video"),
    ("noext", "image"),           # 既有约定：非视频一律按图片处理（由 PIL 打开失败兜底）
])
def test_kind_of(name, kind):
    assert gameshot.kind_of(name) == kind
    assert gameshot.kind_of("/x/y/" + name) == kind


# ---------------- libraries / app_names ----------------
def test_libraries_parses_vdf_dedupes_and_sorts(tmp_path):
    inst, lib2 = make_steam(tmp_path)
    libs = gameshot.libraries(str(inst))
    assert libs == sorted([str(inst), str(lib2)])
    assert libs == gameshot.libraries(str(inst))  # 确定性


def test_libraries_missing_vdf_returns_install_only(tmp_path):
    inst = tmp_path / "Steam"
    inst.mkdir()
    assert gameshot.libraries(str(inst)) == [str(inst)]


def test_app_names_reads_all_libraries_and_falls_back(tmp_path):
    inst, lib2 = make_steam(tmp_path)
    names = gameshot.app_names(gameshot.libraries(str(inst)))
    assert names == {"730": "Counter-Strike 2", "999": "A & B <demo>", "777": "App 777"}
    assert "bad" not in "".join(names)  # 无 appid 的 manifest 不进表


# ---------------- steam_media ----------------
def test_steam_media_collects_screenshots_clips_and_gamerecordings(tmp_path):
    inst, _ = make_steam(tmp_path)
    names = gameshot.app_names(gameshot.libraries(str(inst)))
    items = gameshot.steam_media(str(inst), names)
    got = sorted((it["appid"], it["game"], it["path"].replace("\\", "/")) for it in items)
    # 5 条：730 截图 + 730 clip + 424242 截图（未登记 → "App 424242"）+ 999 截图 + gamerecordings/730/rec.mp4
    assert len(items) == 5
    assert all(it["source"] == "Steam" for it in items)
    flat = [(a, g, p.rsplit("/", 1)[-1]) for a, g, p in got]
    assert ("730", "Counter-Strike 2", "20260101_1.jpg") in flat
    assert ("730", "Counter-Strike 2", "20260101_1.mp4") in flat   # clips 目录同样按 appid 归游戏
    assert ("999", "A & B <demo>", "demo.png") in flat              # 带 & < > 的游戏名原样保留
    assert any(a == "424242" and g == "App 424242" and p.endswith("x.PNG") for a, g, p in got)
    assert any(a == "730" and g == "Counter-Strike 2" and p.endswith("rec.mp4") for a, g, p in got)


def test_steam_media_no_userdata_returns_empty(tmp_path):
    (tmp_path / "Steam").mkdir()
    assert gameshot.steam_media(str(tmp_path / "Steam"), {}) == []


# ---------------- add_dir / collect_sources ----------------
def test_add_dir_labels_by_source_and_skips_non_media(tmp_path):
    d = tmp_path / "我的截图"
    touch(d / "a.png")
    touch(d / "子目录" / "b.mp4")
    touch(d / "c.txt")
    items = []
    gameshot.add_dir(items, str(d), "自定义/我的截图")
    assert sorted(it["path"].rsplit("\\", 1)[-1].rsplit("/", 1)[-1] for it in items) == ["a.png", "b.mp4"]
    assert all(it["source"] == "自定义/我的截图" and it["game"] == "自定义/我的截图"
               and it["appid"] is None for it in items)
    # 不存在的目录是 no-op
    before = list(items)
    gameshot.add_dir(items, str(tmp_path / "nope"), "x")
    gameshot.add_dir(items, "", "x")
    assert items == before


def test_collect_sources_extra_dir_and_steam(tmp_path, monkeypatch):
    inst, _ = make_steam(tmp_path)
    fake_home = tmp_path / "home"
    (fake_home / "Videos" / "Captures").mkdir(parents=True)
    touch(fake_home / "Videos" / "Captures" / "xbox.png")
    monkeypatch.setattr(gameshot.os.path, "expanduser", lambda p: str(fake_home))
    extra = tmp_path / "自定义目录" / "E盘"
    touch(extra / "s1.jpg")
    items = gameshot.collect_sources(str(inst), [str(extra)])
    by_src = {}
    for it in items:
        by_src.setdefault(it["source"], []).append(it["path"])
    assert len(by_src["Steam"]) == 5
    assert len(by_src["Xbox Game Bar"]) == 1 and by_src["Xbox Game Bar"][0].endswith("xbox.png")
    assert list(by_src["自定义/E盘"])[0].endswith("s1.jpg")
    assert "NVIDIA" not in by_src


# ---------------- to_uri ----------------
def test_to_uri_is_absolute_file_uri_with_forward_slashes(tmp_path):
    p = tmp_path / "sub" / "a.png"
    touch(p)
    u = gameshot.to_uri(str(p))
    assert u.startswith("file:///") or u.startswith("file://")
    assert "\\" not in u
    assert u.endswith("/sub/a.png")
    assert gameshot.to_uri(str(p)) == u  # 幂等


# ---------------- build + find 端到端（不 OCR、不走网络） ----------------
def _make_build_fixture(tmp_path, monkeypatch):
    inst, _ = make_steam(tmp_path)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setattr(gameshot.os.path, "expanduser", lambda p: str(fake_home))
    extra = tmp_path / "自定义" / "图库"
    for name, size, color in (("big.jpg", (200, 100), (200, 30, 30)),
                              ("small.png", (40, 20), (30, 30, 200))):
        p = extra / name
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size, color).save(p)
    # 夹具里的三个 Steam 截图是 1 字节占位文件，build 会让 PIL 打开它们，这里换成真图
    remote = inst / "userdata" / "12345678" / "760" / "remote"
    for rel in (("730", "screenshots", "20260101_1.jpg"),
                ("424242", "screenshots", "x.PNG"),
                ("999", "screenshots", "demo.png")):
        Image.new("RGB", (120, 80), (9, 9, 9)).save(remote.joinpath(*rel))
    return inst, extra


def test_build_creates_db_thumbs_and_escaped_html(tmp_path, monkeypatch):
    inst, extra = _make_build_fixture(tmp_path, monkeypatch)
    out = tmp_path / "out"
    gameshot.build(str(inst), str(out), 64, False, [], [str(extra)], "", "")
    dbp = out / "gallery.db"
    assert dbp.exists() and (out / "index.html").exists()
    con = sqlite3.connect(str(dbp))
    rows = con.execute("SELECT kind, source, appid, game, path, thumb, ocr_text FROM media").fetchall()
    con.close()
    assert len(rows) == 7  # Steam 5 条（3 图 + 2 视频）+ 自定义 2 图
    assert sum(1 for r in rows if r[0] == "image") == 5 and sum(1 for r in rows if r[0] == "video") == 2
    assert all(r[6] == "" for r in rows)          # 未开 --ocr
    thumbs = [r[5] for r in rows if r[0] == "image"]
    assert all(t.startswith("thumbs/") and (out / t).exists() for t in thumbs)
    # 缩略图被压到 thumb_width=64 以内，并保持纵横比
    big = next(r for r in rows if r[4].endswith("big.jpg"))
    with Image.open(out / big[5]) as im:
        assert im.size == (64, 32)
    small = next(r for r in rows if r[4].endswith("small.png"))
    with Image.open(out / small[5]) as im:
        assert im.size == (40, 20)                 # 小于阈值不放大
    # 未登记 appid 的游戏名回退到 "App <id>"
    assert any(r[3] == "App 424242" for r in rows)
    html = (out / "index.html").read_text(encoding="utf-8")
    assert "A &amp; B &lt;demo&gt;" in html          # 游戏名做了 HTML 转义
    assert "https://cdn.cloudflare.steamstatic.com/steam/apps/730/header.jpg" in html  # 无 sgdb key → 回退 Steam header
    assert 'data-kind="video"' in html and 'data-kind="image"' in html
    assert 'src="thumbs/' in html
    assert "无匹配结果" in html


def test_find_matches_game_and_reports_zero(tmp_path, monkeypatch, capsys):
    inst, extra = _make_build_fixture(tmp_path, monkeypatch)
    out = tmp_path / "out"
    gameshot.build(str(inst), str(out), 64, False, [], [str(extra)], "", "")
    dbp = str(out / "gallery.db")
    capsys.readouterr()
    gameshot.find(dbp, "demo")                     # 命中 "A & B <demo>"
    o = capsys.readouterr().out
    assert "匹配 1 项" in o and "[image/Steam/A & B <demo>]" in o
    gameshot.find(dbp, "不存在的关键词")
    assert "匹配 0 项" in capsys.readouterr().out


def test_find_missing_db_exits_2(tmp_path, capsys):
    with pytest.raises(SystemExit) as ex:
        gameshot.find(str(tmp_path / "nope.db"), "x")
    assert ex.value.code == 2
    assert "未找到索引" in capsys.readouterr().out
