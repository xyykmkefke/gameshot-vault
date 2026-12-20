# ADR 0001 · 技术栈选型（草案）

- 状态：提议（Proposed）
- 日期：2026-12-20

## 背景

GameShot Vault 需满足：单台 Windows 可运行、离线 OCR、封面相册、全文检索、免 Docker、Windows 优先。

## 决策（拟）

- 外壳：**Tauri v2**（Rust 后端 + TS/React 前端）。
- OCR：**Windows.Media.Ocr**（WinRT；Rust 经 `windows` crate 调用；中文需预装 OCR 语言包）。
- 存储 / 检索：SQLite + FTS5（中文用 trigram 分词）。
- 缩略图 / 封面：图像库生成缩略图；封面可取自 Steam CDN / SteamGridDB。

## 待定 / 风险

- OCR 引擎：WinRT 原生 vs 打包 PaddleOCR(chi)/Tesseract-chi —— 由 M0 命中率探针决定。
- Clips（视频）支持是否纳入首版（需 ffmpeg，成本较高）。
- 免 Docker 下的纯 CPU 批量 OCR 性能。