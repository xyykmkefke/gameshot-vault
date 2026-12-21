- 状态：已收尾 · 已封存（2026-12-21）
- 创建日期：2026-12-20
- 最后更新：2026-12-21
- 一句话说明：把 Steam / Xbox / NVIDIA / 自定义目录的游戏截图与 Clips 统一归档为封面相册，并用离线 OCR（Windows.Media.Ocr）按台词 / 画面文字搜图的 Windows 单机工具。
- 归档原因：M0–M5 完成并发布 v0.1.0，功能闭环后暂时封存；真实游戏花体字 OCR 命中率未量化，作为已知限制留档。

## 封存时状态（2026-12-21）

- 版本：v0.1.0（GitHub Release 附 `gameshot-vault.exe`，37,412,831 字节）
- 里程碑：M0 探针 → M1 封面相册 → M2 OCR 索引 + 搜索 → M3 多来源 + 封面 + 桌面外壳 → M4 Clips → M5 SteamGridDB + PyInstaller 单 exe
- 验证：
  - M0 合成样本基线：整体 CER 0.086、2-gram 召回 0.911、单张召回 ≥0.9 占比 87.5%（`docs/M0-ocr-probe.md`、`docs/research/m0-ocr-report.json`）
  - 验证手段为脚本 + 人工（`scripts/build-gallery.ps1`、`scripts/ocr-probe.ps1`）
  - **无自动化测试**（`tests/` 为空）；`.github/workflows/release.yml` 在 tag 之后才加入，Actions 无运行记录 → 未经验证（v0.1.0 的 exe 为本地打包后发布）

## 已知限制与后续方向

- **真实游戏样本 OCR 命中率未量化**（唯一生死线，目标 top-5 ≥85%）：合成基线中 `en_style`（impact 花体）CER 0.344 / 2-gram 召回 0.643，明显弱于中文正文（CER 0.000）；需用 `scripts\ocr-probe.ps1 -RealDir <样本目录>` 跑真实截图补测。
- 其余生死线：Steam 760 解析已由 M1/M3 实跑；批量 OCR 性能、竞品 roadmap 见 `docs/research/` 尽调存档（部分为【推断】/【UNKNOWN】）。
- 运行前提：桌面外壳需 `pip install pywebview`；OCR 需系统已装中文/日文 OCR 语言包；Clips 抽帧需可选 ffmpeg（缺则用 SVG 占位）。
- 本地相册/探针产物（`gallery/`、`assets/samples/synthetic/`、`build/`、`dist/`）均在 `.gitignore` 内，可重新生成。