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

## 技术栈（拟）

Tauri v2（Rust + TS）+ SQLite FTS5 + `Windows.Media.Ocr` + 缩略图/封面生成；Clips 视频支持可选 ffmpeg。决策见 `docs/decisions/0001-tech-stack.md`。

## 目录结构

```
docs/
  decisions/     架构决策记录 (ADR)
  research/      选题尽调报告（存档）
src/             源码（前端 + Rust 后端）
tests/           测试
assets/          图标 / 封面模板等资源
scripts/         构建 / 验证脚本（kebab-case .ps1）
```

## 里程碑

- **M0 OCR 探针 + 760 解析验证**：验证 OCR 命中率与目录可解析性，决定 Go/No-Go
- **M1**：Steam 扫描 + 封面相册
- **M2**：OCR 索引 + FTS5 搜索
- **M3**：多平台（Xbox/NVIDIA/OBS）+ 打包

## 状态

选题独立尽调完成（均衡 6.9）· **M0–M5 完成**：多来源(截图+录像)扫描 → OCR 索引 → 封面相册(SteamGridDB 或 Steam CDN header) → 相册内按台词搜 → pywebview 桌面外壳 → PyInstaller 单 exe（35.7MB）。真实游戏花体字 OCR 命中率仍待真实样本量化（`scripts\ocr-probe.ps1 -RealDir`）。
## 快速开始

```bash
powershell -File scripts\build-gallery.ps1 -Ocr   # 扫描+OCR+生成相册 gallery\index.html
powershell -File scripts\run-gameshot.ps1          # 桌面外壳（需 pip install pywebview）
powershell -File scripts\package.ps1               # 打包单 exe（PyInstaller）
```

## 发布

- **v0.1.0**：https://github.com/xyykmkefke/gameshot-vault/releases/tag/v0.1.0 （附 `gameshot-vault.exe`）
- 打 tag 后由 `.github/workflows/release.yml` 自动打包并上传 exe。