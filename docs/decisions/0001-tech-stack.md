# ADR 0001 · 技术栈选型

- 状态：已采纳并落地（Accepted；初稿 2026-12-20，落地见文末「落地记录」）
- 日期：2026-12-20

## 背景

GameShot Vault 需满足：单台 Windows 可运行、离线 OCR、封面相册、全文检索、免 Docker、Windows 优先。

## 初始决策（拟）

- 外壳：**Tauri v2**（Rust 后端 + TS/React 前端）。
- OCR：**Windows.Media.Ocr**（WinRT；Rust 经 `windows` crate 调用；中文需预装 OCR 语言包）。
- 存储 / 检索：SQLite + FTS5（中文用 trigram 分词）。
- 缩略图 / 封面：图像库生成缩略图；封面可取自 Steam CDN / SteamGridDB。

## 待定 / 风险

- OCR 引擎：WinRT 原生 vs 打包 PaddleOCR(chi)/Tesseract-chi —— 由 M0 命中率探针决定。
- Clips（视频）支持是否纳入首版（需 ffmpeg，成本较高）。
- 免 Docker 下的纯 CPU 批量 OCR 性能。

## 落地记录（2026-12-20，M1–M5 实测）

- 外壳：实际用 **Python + pywebview**（复用系统 WebView2，无需 Node/Rust 工具链），未采用 Tauri v2；见 `app/gameshot_app.py`、`docs/M3-sources-cover-shell.md`。
- OCR：**`Windows.Media.Ocr`（winsdk）+ zh-Hans-CN / ja 双引擎合并**，M0 探针已跑通（`docs/M0-ocr-probe.md`）；真实游戏花体字命中率仍待量化。
- 存储 / 检索：**SQLite 存索引**；相册内搜索用 **JS `String.includes` 子串匹配**，CLI 用 SQL `LIKE`；**未用 FTS5 trigram**（实测 trigram 对 2 字中文查询返回 0，见 `docs/M2-search.md`）。
- 缩略图 / 封面：Pillow 生成缩略图；封面用 **SteamGridDB 竖版 grid（设 key 时）→ 否则 Steam CDN header**；视频用 ffmpeg 抽帧，缺 ffmpeg 时用内联 SVG 占位（`docs/M4-clips.md`）。
- 打包：**PyInstaller onefile**（单 exe 约 35.7MB），见 `docs/M5-package-sgdb.md`。
- Clips：**已纳入**（M4，见 `docs/M4-clips.md`）。