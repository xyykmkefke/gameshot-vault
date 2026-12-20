# GameShot Vault · M0 OCR 探针报告

> 目标：验证「离线 OCR 按台词/画面文字搜截图」这条唯一生死线。真实样本是最终依据；本报告先给出**可复现的探针工具 + 合成基线**。

## 一、结论（合成游戏风基线，本机实测）

- **探针链路已跑通**：`winsdk` 调 `Windows.Media.Ocr`，**双引擎 zh-Hans-CN + ja 合并**。
- 合成样本 16 张（渐变背景+模糊+描边文字的 6 类游戏风场景中 4 类）：
  - **整体**：CER **0.086**、2-gram 召回 **0.911**、单张召回≥0.9 占比 **87.5%**

| 类别 | n | 平均 CER | 2-gram 召回 |
|---|---|---|---|
| cn_dark（中文暗底） | 4 | 0.000 | 1.000 |
| cn_stroke（中文描边） | 4 | 0.000 | 1.000 |
| en_outline（英文描边） | 4 | 0.000 | 1.000 |
| **en_style（impact 花体）** | 4 | **0.344** | **0.643** |

- **与二轮技术尽调一致**：CJK / 描边 / 常规英文表现优秀；**花体/艺术字（impact 类）是明确短板**。
- 含义：真实游戏若以正文/字幕/UI 文字为主，OCR 可行；若核心是**大字号艺术花体标题**，命中率会明显下降——需真实样本定量。

## 二、Go / No-Go 阈值（M0）

| 指标 | Go | 观察 | No-Go |
|---|---|---|---|
| 真实样本 2-gram 召回 | ≥ 90% | 70%–90% | < 70% |
| 单图 top 命中率 | ≥ 85% | — | 明显更低 |

- 未达 Go 但 ≥70%：转 **RapidOCR 增强档**（尽调实测其对花体 CER=1.00，代价体积/速度）或收窄到「中文主流游戏」。
- < 70%：重定位为「游戏截图封面相册（按游戏/时间整理）」，OCR 降为可选增强。

## 三、真实样本接入（关键，待提供）

1. 把真实游戏截图放到一个目录（如 `D:\steam-shots`）。
2. （可选）放 `manifest.jsonl`，每行 `{"image":"x.png","text":"该图字幕/台词"}` 以计算命中率；无 manifest 则仅输出 OCR 文本。
3. 运行：`powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ocr-probe.ps1 -RealDir D:\steam-shots`
4. 结果：`docs/research/m0-ocr-report.json`。

## 四、脚本说明

- `scripts/make-synthetic-samples.py`：生成合成游戏风样本（渐变/模糊/描边）+ manifest。
- `scripts/ocr_probe.py`：WinRT OCR（双引擎）+ 评估（CER / 2-gram 召回），输出 JSON。
- `scripts/ocr-probe.ps1`：一键编排（环境检查 + 合成/真实目录）。
- 本次结果：`docs/research/m0-ocr-report.json`。

## 五、第二生死线：Steam 760 解析

见 `scripts/steam_scan.py`：检测 Steam 安装 → 解析 `loginusers.vdf`(SteamID64) / `libraryfolders.vdf`(库路径) → 统计 `userdata/<accountid>/760/remote/<appid>/screenshots` 截图量。运行：`python scripts/steam_scan.py`。

**本机实测（2026-12-20）**：Steam 安装 `e:/steam`；解析出 2 个 SteamID64、3 个库路径、**3 张截图来自 2 个游戏**（appid `1293830`=1 张、`527230`=2 张）→ **760 结构解析可行（实测通过）**。

## 六、待补

- **真实游戏（尤其花体字）命中率** —— 唯一未决项，决定 Go/No-Go。