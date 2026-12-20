# GameShot Vault · M2 OCR 索引 + 搜索

## 目标
在 M1 相册基础上接 **OCR**，实现「按台词 / 画面文字搜截图」。

## 方案（为何不用 FTS5 trigram 做前端搜索）
- 二轮尽调实测：SQLite FTS5 的 **trigram 分词仅匹配 ≥3 字符**，**2 字中文查询（如“蒂法”“法环”）返回 0**，须 LIKE 回退。
- M2 前端搜索用 **JS `String.includes` 子串匹配**（任意长度中文、游戏名、OCR 文本都命中），零依赖、零服务器、离线可用，规避 trigram 坑。
- 同时提供 **CLI `--find`** 用 SQL `LIKE` 搜索（供脚本/后续 FTS5 增强）。

## 用法
```bash
# 生成带 OCR 的相册（扫描 + WinRT OCR + 相册内搜索）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1 -Ocr
# 相册页顶部搜索框输入台词/游戏名，实时过滤
# CLI 搜索
python src/gameshot.py --find 蒂法
```

## 数据
- `gallery/gallery.db` 的 `screenshots` 表新增 `ocr_text` 列（WinRT OCR 双引擎 zh+ja 合并结果）。
- 相册卡片 `data-q` = 游戏名 + OCR 文本（小写），供前端 `includes` 过滤。

## 依赖
- `winsdk`（WinRT OCR）、`Pillow`（缩略图）。OCR 语言包本机已有 `zh-Hans-CN`、`ja`。

## 已知边界
- 前端搜索是**朴素子串匹配**（无排序/高亮）；大数据量可后续换 FTS5 + 分词。
- OCR 真实命中率仍待真实游戏截图验证（M0 探针，见 `docs/M0-ocr-probe.md`）。