- 状态：已收尾 · 已封存（2026-12-21）
- 创建日期：2026-12-20
- 最后更新：2026-12-25（**release.yml 首次真跑成功**：打 tag `v0.1.1` 触发 Release 工作流 run `51790448567` → 成功构建并发布 Release `v0.1.1`，附件 `gameshot-vault.exe` **28,309,372 字节**；CI 环境 winsdk/PyInstaller 与本地演练 37,413,332 B 不同属正常；打包 + softprops 上传全链路已验证）
- 一句话说明：把 Steam / Xbox / NVIDIA / 自定义目录的游戏截图与 Clips 统一归档为封面相册，并用离线 OCR（Windows.Media.Ocr）按台词 / 画面文字搜图的 Windows 单机工具。
- 归档原因：M0–M5 完成并发布 v0.1.0，功能闭环后暂时封存；真实游戏花体字 OCR 命中率未量化，作为已知限制留档。

## 封存时状态（2026-12-21）

- 版本：v0.1.0（GitHub Release 附 `gameshot-vault.exe`，37,412,831 字节）
- 里程碑：M0 探针 → M1 封面相册 → M2 OCR 索引 + 搜索 → M3 多来源 + 封面 + 桌面外壳 → M4 Clips → M5 SteamGridDB + PyInstaller 单 exe
- 验证：
  - M0 合成样本基线：整体 CER 0.086、2-gram 召回 0.911、单张召回 ≥0.9 占比 87.5%（`docs/M0-ocr-probe.md`、`docs/research/m0-ocr-report.json`）
  - 验证手段为脚本 + 人工（`scripts/build-gallery.ps1`、`scripts/ocr-probe.ps1`）
  - ~~**无自动化测试**（`tests/` 为空）~~ → 2026-12-25 已补 pytest 离线测试 31 项 + `ci.yml`（见下节）；`.github/workflows/release.yml` 已于 2026-12-25 打 tag `v0.1.1` **首次真跑成功**（Release 附件 `gameshot-vault.exe` 28,309,372 字节，run `51790448567`）

## 已知限制与后续方向

- **真实游戏样本 OCR 命中率未量化**（唯一生死线，目标 top-5 ≥85%）：合成基线中 `en_style`（impact 花体）CER 0.344 / 2-gram 召回 0.643，明显弱于中文正文（CER 0.000）；需用 `scripts\ocr-probe.ps1 -RealDir <样本目录>` 跑真实截图补测。
- 其余生死线：Steam 760 解析已由 M1/M3 实跑；批量 OCR 性能、竞品 roadmap 见 `docs/research/` 尽调存档（部分为【推断】/【UNKNOWN】）。
- 运行前提：桌面外壳需 `pip install pywebview`；OCR 需系统已装中文/日文 OCR 语言包；Clips 抽帧需可选 ffmpeg（缺则用 SVG 占位）。
- 本地相册/探针产物（`gallery/`、`assets/samples/synthetic/`、`build/`、`dist/`）均在 `.gitignore` 内，可重新生成。
## 当前状态（2026-12-25 补测试门禁）

- **动机**：封存遗留里「无自动化测试（`tests/` 为空）」与「`release.yml` 未运行验证」是纯离线可补项。本轮补前者的测试侧，后者仍如实记未验证（需要新 tag 才能首次实跑，本轮不发版）。
- **落了什么**：`tests/` 31 项 pytest（`test_gameshot.py` 20、`test_steam_scan.py` 6、`test_ocr_probe.py` 5）+ `pytest.ini` + `.github/workflows/ci.yml`（windows-latest + Python 3.12，`pip install pytest pillow` → `python -m pytest`）；README 目录结构 / 新增「测试」节。
- **覆盖**：`src/gameshot.py` 的 `kind_of`、`libraries`（多库 / 转义反斜杠 / 重复去重 / 缺文件）、`app_names`（跨库 / 缺 name 回退 `App <id>` / 无 appid 跳过）、`steam_media`（截图 / clips / `gamerecordings` / 未登记 appid / 非媒体忽略）、`add_dir`、`collect_sources`（extra 目录 + Xbox + 假 home）、`to_uri`、`build()` 端到端（SQLite 行数 / 缩略图尺寸 / HTML 转义 / Steam header 回退 / `data-kind`）、`find()`（命中 / 0 命中 / 缺库 exit 2）；`scripts/steam_scan.py` 的 `steamid64s` / `libraries` / `count_screenshots`（示例上限 8）；`scripts/ocr_probe.py` 的 `norm` / `bigrams` / `lev` 与 CER / 2-gram 召回复算口径。
- **测试暴露并修复的真实 bug**：`steam_media()` 的 `gamerecordings` 分支对整条路径 `re.search(r"[\\/](\d{3,})[\\/]")`，先命中 `userdata/<accountid>/` 的账号 ID（8 位），导致**所有 Steam Game Recordings 被归到 `App <账号ID>` 而不是真实游戏**（封面、分组、搜索全部错组）。改为取 `gamerecordings` 之下第一个纯数字目录段。
- **未覆盖（需 Windows 专有依赖，故意不测）**：WinRT OCR（`_ocr_one` / `_ocr_all`，需 `winsdk` + 系统语言包）、ffmpeg 抽帧（`video_poster`）、`sgdb_cover` 网络调用、`steam_install()` 注册表探测、`app/gameshot_app.py`（pywebview 桌面外壳）。
- **门禁**：本机 `python -m pytest` → **31 passed**（Python 3.13，约 1 s）；CI 见 PR 结果。
- **`release.yml`**：已于 2026-12-25 打 tag `v0.1.1` **首次真跑成功**（run `51790448567`：tag → windows-latest PyInstaller → softprops 上传），Release `v0.1.1` 附件 `gameshot-vault.exe` 28,309,372 字节；打包 + 上传链路验证通过。

## 当前状态（2026-12-25 补测试门禁）

- **动机**：封存遗留里「无自动化测试（`tests/` 为空）」与「`release.yml` 未运行验证」是纯离线可补项。本轮补前者的测试侧，后者仍如实记未验证（需要新 tag 才能首次实跑，本轮不发版）。
- **落了什么**：`tests/` 31 项 pytest（`test_gameshot.py` 20、`test_steam_scan.py` 6、`test_ocr_probe.py` 5）+ `pytest.ini` + `.github/workflows/ci.yml`（windows-latest + Python 3.12，`pip install pytest pillow` → `python -m pytest`）；README 目录结构 / 新增「测试」节。
- **覆盖**：`src/gameshot.py` 的 `kind_of`、`libraries`（多库 / 转义反斜杠 / 重复去重 / 缺文件）、`app_names`（跨库 / 缺 name 回退 `App <id>` / 无 appid 跳过）、`steam_media`（截图 / clips / `gamerecordings` / 未登记 appid / 非媒体忽略）、`add_dir`、`collect_sources`（extra 目录 + Xbox + 假 home）、`to_uri`、`build()` 端到端（SQLite 行数 / 缩略图尺寸 / HTML 转义 / Steam header 回退 / `data-kind`）、`find()`（命中 / 0 命中 / 缺库 exit 2）；`scripts/steam_scan.py` 的 `steamid64s` / `libraries` / `count_screenshots`（示例上限 8）；`scripts/ocr_probe.py` 的 `norm` / `bigrams` / `lev` 与 CER / 2-gram 召回复算口径。
- **测试暴露并修复的真实 bug**：`steam_media()` 的 `gamerecordings` 分支对整条路径 `re.search(r"[\\/](\d{3,})[\\/]")`，先命中 `userdata/<accountid>/` 的账号 ID（8 位），导致**所有 Steam Game Recordings 被归到 `App <账号ID>` 而不是真实游戏**（封面、分组、搜索全部错组）。改为取 `gamerecordings` 之下第一个纯数字目录段。
- **未覆盖（需 Windows 专有依赖，故意不测）**：WinRT OCR（`_ocr_one` / `_ocr_all`，需 `winsdk` + 系统语言包）、ffmpeg 抽帧（`video_poster`）、`sgdb_cover` 网络调用、`steam_install()` 注册表探测、`app/gameshot_app.py`（pywebview 桌面外壳）。
- **门禁**：本机 `python -m pytest` → **31 passed**（Python 3.13，约 1 s）；CI 见 PR 结果。
- **`release.yml`**：已于 2026-12-25 打 tag `v0.1.1` **首次真跑成功**（run `51790448567`：tag → windows-latest PyInstaller → softprops 上传），Release `v0.1.1` 附件 `gameshot-vault.exe` 28,309,372 字节；打包 + 上传链路验证通过。
