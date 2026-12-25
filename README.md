# GameShot Vault

> 把 Steam / Xbox / NVIDIA / OBS 等来源的游戏截图统一归档为封面相册，并用**离线 OCR** 按台词 / 画面文字搜图的 Windows 单机工具。

## 是什么

Steam 截图藏在 `userdata/<id>/760/...` 深层目录、各平台截图散落，想找「某张带某句台词的截图」要翻半天。GameShot Vault 自动汇总成封面优先的相册，并支持离线 OCR 全文检索。

## 目标用户

多平台 / Steam 玩家，尤其是想按画面文字回找截图的用户。

## 核心价值与护城河

- **离线 OCR 按台词 / 画面文字搜截图** —— 现存竞品（gaming-memories、adiuv0/gamevault、Playnite 插件）均无 OCR。
- 叠加 **纯单机 Windows 免 Docker + 封面优先「3 秒看懂」**。

## 生死线（动手前必验 Kill-Switch）

1. **OCR top-5 命中 ≥ 85%**（游戏花体字 / 中日 CJK / 暗底白字）—— 卖点的唯一生死线；并确认目标语言包可离线安装。
2. Steam 760 结构可稳定解析（`loginusers.vdf` → SteamID64、`libraryfolders.vdf` → 库路径）。
3. 单机纯 CPU 批量 1000–5000 张 OCR 的耗时 / 内存与 FTS5 检索延迟。
4. 确认 gaming-memories / adiuv0/gamevault / Playnite 插件的 roadmap 无 OCR 计划。

## 技术栈（已落地）

Python 3（`src/gameshot.py` 引擎）+ `Windows.Media.Ocr`（winsdk，zh-Hans-CN + ja 双引擎）+ SQLite 索引；相册内搜索用 JS 子串匹配（不用 FTS5 trigram，见 M2 文档）；桌面外壳为 pywebview；PyInstaller 单 exe 打包；Clips 抽帧用可选 ffmpeg；封面用 SteamGridDB（设 key）或 Steam CDN header。决策与取舍见 `docs/decisions/0001-tech-stack.md`。

## 目录结构

```
docs/
  decisions/     架构决策记录 (ADR)
  research/      选题尽调报告（存档）
  M0–M5 文档    各里程碑的目标、用法与验证记录
app/             桌面外壳（pywebview）
src/             引擎源码（gameshot.py）
scripts/         构建 / 探针脚本（kebab-case .ps1 + .py）
assets/          资源目录（synthetic 合成样本为探针生成物，已 gitignore）
tests/           pytest 离线测试（31 项，不依赖 Windows OCR 语言包 / 真实 Steam）
```

## 里程碑

- **M0 OCR 探针 + 760 解析验证**：验证 OCR 命中率与目录可解析性，决定 Go/No-Go（`docs/M0-ocr-probe.md`）
- **M1**：Steam 扫描 + 封面相册（`docs/M1-gallery.md`）
- **M2**：OCR 索引 + 相册内按台词搜索（`docs/M2-search.md`）
- **M3**：多来源（Xbox/NVIDIA/自定义）+ 封面 + 桌面外壳（`docs/M3-sources-cover-shell.md`）
- **M4**：视频 Clips 支持（ffmpeg 抽帧海报 + 内嵌播放器）（`docs/M4-clips.md`）
- **M5**：SteamGridDB 封面 + PyInstaller 单 exe 打包（`docs/M5-package-sgdb.md`）

## 状态

选题独立尽调完成（均衡 6.9）· **M0–M5 完成**：多来源(截图+录像)扫描 → OCR 索引 → 封面相册(SteamGridDB 或 Steam CDN header) → 相册内按台词搜 → pywebview 桌面外壳 → PyInstaller 单 exe（35.7MB）。真实游戏花体字 OCR 命中率仍待真实样本量化（`scripts\ocr-probe.ps1 -RealDir`）。

**已收尾 · 已封存（2026-12-21）**：v0.1.0 已发布；真实样本 OCR 命中率为唯一未量化生死线，作为已知限制留档。详见 [STATUS.md](STATUS.md)。
## 快速开始

```bash
powershell -File scripts\build-gallery.ps1 -Ocr   # 扫描+OCR+生成相册 gallery\index.html
powershell -File scripts\run-gameshot.ps1          # 桌面外壳（需 pip install pywebview）
powershell -File scripts\package.ps1               # 打包单 exe（PyInstaller）
```

## 测试

```bash
pip install pytest pillow
python -m pytest
```

离线纯逻辑测试 31 项（`tests/`）：Steam `libraryfolders.vdf` / `appmanifest` 解析、760 截图与 clips 收集、`gamerecordings` appid 归属、自定义目录采集、`to_uri`、`build()` 建库 + 缩略图 + HTML 转义、`find()` 搜索、OCR 探针的归一化 / 2-gram / 编辑距离口径。不调用 WinRT OCR、不依赖真实 Steam 目录与本机语言包；CI 见 `.github/workflows/ci.yml`。

## 测试

```bash
pip install pytest pillow
python -m pytest
```

离线纯逻辑测试 31 项（`tests/`）：Steam `libraryfolders.vdf` / `appmanifest` 解析、760 截图与 clips 收集、`gamerecordings` appid 归属、自定义目录采集、`to_uri`、`build()` 建库 + 缩略图 + HTML 转义、`find()` 搜索、OCR 探针的归一化 / 2-gram / 编辑距离口径。不调用 WinRT OCR、不依赖真实 Steam 目录与本机语言包；CI 见 `.github/workflows/ci.yml`。

## 发布

- **v0.1.0**：https://github.com/xyykmkefke/gameshot-vault/releases/tag/v0.1.0 （附 `gameshot-vault.exe`）
- 打 tag 后由 `.github/workflows/release.yml` 自动打包并上传 exe。