# -*- coding: utf-8 -*-
"""scripts/steam_scan.py 的离线纯逻辑测试（不碰注册表、不依赖本机 Steam）。"""
import steam_scan


def write(p, text=""):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def touch(p, data=b"x"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def test_steamid64s_parses_loginusers_dedupes_and_sorts(tmp_path):
    inst = tmp_path / "Steam"
    write(inst / "config" / "loginusers.vdf", '''
"users"
{
	"76561198000000002"
	{
		"AccountName"		"bob"
		"MostRecent"		"1"
	}
	"76561198000000001"
	{
		"AccountName"		"alice"
	}
	"76561198000000002"
	{
		"AccountName"		"bob-dup"
	}
	"not-a-steamid"
	{
	}
	"7656119800000000"   /* 16 位：不够 7656+13 位，应忽略 */
	{
	}
}
''')
    assert steam_scan.steamid64s(str(inst)) == ["76561198000000001", "76561198000000002"]


def test_steamid64s_missing_file_is_empty(tmp_path):
    assert steam_scan.steamid64s(str(tmp_path / "Steam")) == []


def test_libraries_parses_vdf_and_dedupes(tmp_path):
    inst = tmp_path / "Steam"
    lib2 = tmp_path / "SteamLibrary"
    write(inst / "steamapps" / "libraryfolders.vdf", r'''
"libraryfolders"
{
	"0" { "path" "%s" }
	"1" { "path" "%s" }
	"2" { "path" "%s" }
}
''' % (str(inst).replace("\\", "\\\\"), str(lib2).replace("\\", "\\\\"),
       str(inst).replace("\\", "\\\\")))
    assert steam_scan.libraries(str(inst)) == sorted([str(inst), str(lib2)])


def test_count_screenshots_counts_only_images_per_app(tmp_path):
    inst = tmp_path / "Steam"
    ud = inst / "userdata"
    # 账号 1：appid 730 三张图 + 一个 txt（不算）与一个 clip 目录（不算）；appid 570 一张
    touch(ud / "1" / "760" / "remote" / "730" / "screenshots" / "a.jpg")
    touch(ud / "1" / "760" / "remote" / "730" / "screenshots" / "b.PNG")
    touch(ud / "1" / "760" / "remote" / "730" / "screenshots" / "c.bmp")
    touch(ud / "1" / "760" / "remote" / "730" / "screenshots" / "note.txt")
    touch(ud / "1" / "760" / "remote" / "730" / "clips" / "clip.mp4")
    touch(ud / "1" / "760" / "remote" / "570" / "screenshots" / "d.jpg")
    # 账号 2：只有空 screenshots 目录 → 不计
    (ud / "2" / "760" / "remote" / "999" / "screenshots").mkdir(parents=True)
    total, games, examples = steam_scan.count_screenshots(str(inst))
    assert total == 4 and games == 2
    assert sorted(examples) == [("570", 1), ("730", 3)]


def test_count_screenshots_caps_examples_at_eight(tmp_path):
    inst = tmp_path / "Steam"
    ud = inst / "userdata" / "1" / "760" / "remote"
    for i in range(10):
        touch(ud / ("%d" % (100 + i)) / "screenshots" / "a.jpg")
    total, games, examples = steam_scan.count_screenshots(str(inst))
    assert total == 10 and games == 10 and len(examples) == 8


def test_count_screenshots_no_userdata_returns_zero(tmp_path):
    assert steam_scan.count_screenshots(str(tmp_path / "Steam")) == (0, 0, [])
