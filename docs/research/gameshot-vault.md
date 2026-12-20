# GameShot Vault — 独立选题尽调报告

> 尽调对象：把 Steam / Xbox / NVIDIA / 模拟器 / OBS 等来源的游戏截图与片段统一归档、封面化展示，并用**离线 OCR** 支持"按台词/画面文字搜截图"的 Windows 单机工具。
> 硬约束：单台 Windows 笔记本可独立开发运行（无集群 / 无 A100 / 无强制驱动签名 / 非 POSIX 独占）；须"3 秒看懂"。
> 调研日期：2026-12-20 ｜ 方法：`gh` CLI 实测 + webfetch（Bing / StackExchange） ｜ **只读**，本文件为唯一写入物。
> 证据分级：全文用【实测】=本次直接拉取到的数据/原文；【推断】=基于已知事实的合理推导；【UNKNOWN】=本次未能核实。

---

## 0. 结论速览

- **四维评分**：D 需求 6.0 ｜ N 竞争真空度 6.0 ｜ C 差异化 7.5 ｜ F 单机可行性 8.0
- **均衡分（各 25%）**：**6.9 / 10**
- **一句话结论**：方向成立，但"统一归档图库"本身已是红海商品；**唯一清晰真空是"离线 OCR 按画面文字/台词检索"**，必须以它为楔子，否则易沦为 gaming-memories / gamevault 的重复品。
- **最大风险**："按台词搜截图"是**假设性高频需求**，且游戏花体字幕 + 中日文（CJK）的离线 OCR 准确率未验证；一旦命中率低，核心卖点即崩塌。

---

## 1. 需求真实性 D — 证据与原文

### 1.1 强证据（真实痛点，带原文引用）【实测：StackExchange/Arqade 页面】

1. **找不到 Steam 截图 / 760 深层目录** — 高热度问答
   - 链接：https://gaming.stackexchange.com/questions/30051/where-did-my-screenshots-go （53 票，≈411,925 浏览）
   - 原文："I was playing a Steam game yesterday and remember taking a Steam screenshot with the F12 key. … I've checked the regular screenshot folder for the game … but it didn't contain any recent screenshots."
   - 链接：https://gaming.stackexchange.com/questions/155469/change-the-location-of-the-steam-screenshots-folder （15 票，≈30,557 浏览）
   - 原文："I took a screenshot after changing the location through the settings and the screenshot still went to **userdata/id/760/remote**."

2. **多来源截图散落、希望"集中到一处"** — 直接印证"多平台汇总"痛点
   - 链接：https://gaming.stackexchange.com/questions/418052/is-there-a-way-to-add-photos-from-elsewhere-on-my-computer-to-the-steam-screensh
   - 原文："these games, rather than saving screenshots to Steam, save them to a subfolder of my Pictures folder. … Is there any way that I can somehow add these screenshots to the Steam screenshots tab, so everything's **consolidated in one place**?"
   - 同页答案实测确认 Steam 路径结构：`C:\Program Files (x86)\Steam\userdata\<userid>\760\remote\<gameid>\screenshots`。

3. **竞品仓库 issue 侧证**（用户主动提需求）【实测：GitHub Issues】
   - fmartingr #17 Xbox Game Bar（含默认路径）："Path: `C:/Users/<username>/OneDrive/Videos/Captures/<game name>_<datetime>.png`" — https://github.com/fmartingr/games-screenshot-manager/issues/17
   - fmartingr #7/#18（PS4/PS5）、#10（RetroArch）：用户持续要求新增平台 provider，反映**多平台聚合**刚需 — https://github.com/fmartingr/games-screenshot-manager/issues/18
   - The-Noah #2 "Find screenshots folder based on Steam setting"、#10 "Steam Deck support"：反映**目录定位**与**掌机**痛点 — https://github.com/The-Noah/steam-screenshot-organizer/issues/2

### 1.2 弱证据 / 未坐实
- **"按台词/画面文字搜截图"无直接用户原声**。唯一相关佐证是通用项目 issue：`isomorphisms/ib#31 "Automatically OCR screenshots at ingest"`（"Treat screenshots as clipboard-like input … Make recognized text searchable"）—— 说明 **OCR-at-ingest 模式被认可**，但不是游戏玩家对"搜台词"的显式诉求。【推断】
- **Reddit r/Steam、r/SteamDeck、Steam 社区论坛直连取证失败**：webfetch 返回 `403`（反爬/登录墙），Bing 结果泛化，**未能取到 Reddit 原帖链接与原文**。【UNKNOWN】已改用 StackExchange 取同类证据替代。

### 1.3 D 判定
"截图中找到 / 多源汇总到一处"的痛点是**真实且被高浏览问答反复佐证**的；但"用 OCR 按台词搜截图"目前是**合理论断而非已证实的高频需求**。
→ **D = 6.0**（真实痛点存在但偏小众；核心卖点需求强度待验证）。

---

## 2. 竞品全景与差异 N/C — 对账表

### 2.1 竞品对账表（均已 gh 实测）

| 项目 | ★ | License | 语言 | 最新 release | 最近 push | 支持来源 | 桌面 GUI | 全文/OCR 检索 | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| **fmartingr/games-screenshot-manager**（基线） | 15 | GPL-3.0 | Go | v1.7.1 (2026-09-23) | 2026-11-01 | Steam/Xbox/Switch2/PS4/PS5/Diablo/GW2/Minecraft/Hytale/WoW | 否（CLI+config.toml，静态HTML图库） | 否 | Steam **Clips:No**、Xbox **Clips:No**；**已宣布停更，转向 Gaming Memories** |
| **fmartingr/gaming-memories**（新发现·最近邻） | 1 | GPL-3.0 | Dart(Flutter) | v0.2.4 (2026-10-28) | 2026-11-01 | Steam + 多PC游戏 + 主机导出 | **是**（Flutter，Win/mac/Linux） | 否（无 OCR、无全文检索） | 统一时间线**截图+Clips**、封面相册、静态HTML发布；未代码签名(SmartScreen) |
| **The-Noah/steam-screenshot-organizer**（基线） | 6 | MIT | Rust | v0.7.2 (2026-06-20) | 2026-06-20 | 仅 Steam | 否（脚本/CLI） | 否 | 仅按游戏分文件夹 |
| **Kawai-Senpai/GameVault**（基线） | 0 | 无 | TypeScript | v2.1.0 (2026-02-13) | 2026-02-13 | 录屏悬浮窗/存档 | 有（overlay） | 否 | 偏录屏/存档，非截图归档 |
| **adiuv0/gamevault**（新发现·强重叠） | 0 | MIT | Python(FastAPI+React) | v1.5.0 (2026-11-26) | 2026-11-26 | Steam + Special K/HDR(JXR) | Web GUI（**Docker/Unraid 自托管**）+ Windows 托盘同步 | **FTS5**（仅文件名/元数据/标注，**非 OCR**） | 时间线/封面/分享；**需 Docker，非纯单机** |
| **Lacro59/playnite-screenshotsvisualizer-plugin** | 39 | MIT | C# | v3.6.1 (2026-11-10) | 2026-12-07 | 截图+录像、多文件夹扫描 | 插件GUI（依赖 Playnite） | 否 | 无 OCR |
| **Wanlinj1/playnite-screenshots** | 0 | 无 | C# | v1.2.0 (2026-12-12) | 2026-12-12 | 仅捕获(PNG)/按游戏分文件夹 | 插件GUI（依赖 Playnite） | 否 | 仅捕获 |
| 单平台 Steam 工具群（实测★） | — | — | — | — | — | 仅 Steam | 多为 CLI | 否 | garrynewman/SteamScreenshotDownloader 58★、ScienceDiscoverer/steamscrd 39★、ticky/lnshot 37★、kikones34/steam-screenshot-utils 9★、wavebeem/screenhive 8★、c0d3v1b3r/steam-screenshot-manager-app 5★ |
| 通用截图 OCR 工具群 | — | — | — | — | — | — | 有 | OCR（通用，无游戏归档） | xiaoxiao-screenshots-ocr 48★、Dango-ocr 52★ 等 |

### 2.2 "真空档"判定
四要素组合 =「**多平台统一归档** ＋ **封面优先(3秒看懂)** ＋ **离线 OCR 按画面文字/台词检索** ＋ **纯单机 Windows 免 Docker**」。

- gaming-memories：覆盖 ①统一归档 ②GUI ③封面相册（并含 Clips），**缺 OCR/检索**，且早期仅 1★。
- adiuv0/gamevault：覆盖 ①统一归档 ③封面/时间线 ④FTS5 检索，但**检索不含 OCR**、且**需 Docker/Unraid**（违反单机约束）。
- Playnite 生态：覆盖"统一库+截图浏览"，**无 OCR**。
- 单平台 Steam 工具群：仅整理/下载/备份，**无多平台、无 OCR**。

→ **真空点 1（核心）**：**离线 OCR 画面文字/台词检索** —— 全场无人做。
→ **真空点 2（体验）**：**纯单机原生 Windows 免 Docker 的"3秒看懂"封面优先** —— gamevault 需 Docker，gaming-memories 未签名且是相册式，二者都未把"最快讲清一屏"做成第一性设计。
→ 风险：gaming-memories 已占据"统一 GUI 图库"生态位，**"只做图库"的空间被压缩**；本项目价值必须靠 OCR 承载。

### 2.3 N/C 判定
- **N 竞争真空度 = 6.0**：低端单点竞品密集、核心组合无人做（利于进入）；但"统一图库"生态位已被 gaming-memories 挤占（不利）。
- **C 差异化 = 7.5**：OCR 画面文字检索是唯一硬差异且叙事清晰（"3秒看懂 + 按台词找回截图"），叠加"多平台+封面优先+免Docker"形成组合壁垒。

---

## 3. 单机 Windows 可行性 F — 技术点与风险

| 技术点 | 结论 | 依据 |
|---|---|---|
| **Windows.Media.Ocr**（系统原生离线 OCR） | 可行 | Win10/11 内置 WinRT `Windows.Media.Ocr.OcrEngine`，离线运行；Python 可经 `winrt`/`winsdk` 调用，或 C#/PowerShell。【推断】需目标语言包（可选功能）已安装 |
| **Steam 760 目录解析** | 可行 | 结构 `Steam\userdata\<SteamID64>\760\remote\<appid>\screenshots`（+`thumbnails`）；经 `loginusers.vdf` 取 SteamID64、`libraryfolders.vdf` 取库路径可自动定位。【实测：StackExchange 多源确认路径】 |
| **Xbox Game Bar 默认路径** | 可行 | `C:\Users\<user>\OneDrive\Videos\Captures\<game>_<datetime>.png`。【实测：fmartingr#17】 |
| **NVIDIA / OBS 默认路径** | 可行（需可配置） | NVIDIA GeForce Experience 截图常在 `%USERPROFILE%\Videos\NVIDIA\`；OBS 输出目录用户可配（常 `Videos`）。【推断：因版本/用户设置而异，须做成可配置】 |
| **SQLite FTS5 全文检索** | 可行 | Windows 官方 Python 内置 sqlite3 一般含 FTS5；中文检索需 `trigram` 分词器（默认分词对 CJK 不友好）。【推断】 |
| **缩略图 / 封面生成** | 可行 | Pillow 生成缩略图；封面可用 Steam CDN header / SteamGridDB。【推断】 |
| **Clips（视频）** | 可行但成本高 | 缩略图/时长需 ffmpeg；HDR/JXR 与 16-bit PNG 解码复杂。【推断】 |

### 技术风险与不确定点
1. **OCR 准确率（最大不确定）**：游戏花体字幕、描边字、暗底白字、动态背景、CJK（中/日）识别率未经实测，可能远低于通用 OCR 预期。
2. **语言包缺失**：`OcrEngine.AvailableRecognizerLanguages` 缺目标语言时需用户装系统语言包，影响开箱即用。
3. **760 结构稳定性**：Steam 客户端 / Steam Deck 变体、云存档、`--` 多库场景是否稳定，需实测。
4. **批量性能**：数千张纯 CPU OCR 的耗时与内存（无独显），检索交互延迟需压到可接受。
5. **HDR/JXR / Clips**：如需支持，解码与转码显著抬高复杂度。

→ **F = 8.0**（核心链路全部单机可行；主要不确定性集中在 OCR 质量而非架构可行性）。

---

## 4. Kill-Switch（动手前必须验证的前置点）

- **KS1【致命】成熟工具是否已实现 OCR 检索？**
  已确认 gaming-memories、adiuv0/gamevault、Playnite 插件**均无 OCR**；需再确认三者 roadmap 未计划上线 OCR。若已存在 → 项目核心价值归零。
- **KS2 OCR 命中率与语言包**：用真实游戏截图（中日文、花体字幕、暗底白字）测 `Windows.Media.Ocr`，设定如 **top-5 命中 ≥ 85%** 的通过线；同时确认目标语言包可离线安装。**这是整个卖点的生死线。**
- **KS3 Steam 760 可解析性**：验证当前客户端 / Steam Deck 下 `loginusers.vdf→SteamID64`、`libraryfolders.vdf→库路径`、`760/remote/<appid>/screenshots(+thumbnails)` 均能稳定定位，并确认 HDR/JXR/Clips 是否可读。
- **KS4 单机性能**：1000~5000 张批量 OCR 的耗时/内存（纯 CPU）与 FTS5 检索延迟（应毫秒级），确认"3秒看懂"不因索引慢而破功。

---

## 5. 四维评分与均衡分

| 维度 | 分值 | 依据摘要 |
|---|---|---|
| **D 需求真实性** | **6.0** | "找得到/汇总到一处"痛点真实（StackExchange 高浏览问答+竞品 issue）；但"OCR 搜台词"为假设性需求，缺直接原声，Reddit 未取到证。 |
| **N 竞争真空度** | **6.0** | 核心组合无人做（利于进入），但低端竞品密集且"统一图库"生态位已被 gaming-memories 挤占。 |
| **C 差异化** | **7.5** | OCR 画面文字检索为唯一硬差异，叙事清晰；叠加多平台+封面优先+免Docker的组合壁垒。 |
| **F 单机可行性** | **8.0** | 原生离线 OCR、760 解析、FTS5、缩略图/封面均单机可行；不确定性主要在 OCR 质量而非架构。 |
| **均衡分（25%×4）** | **6.9** | (6.0+6.0+7.5+8.0)/4 = 6.875 ≈ **6.9** |

---

## 6. 严谨性声明（证据分级台账）

**【实测】**（本次直接拉取，可复核）
- 全部竞品 star/license/语言/最新 release/最近 push/归档状态/平台支持/README 功能宣称（Steam Clips:No、Xbox Clips:No、gaming-memories 无 OCR、gamevault 需 Docker 等）。
- 竞品 issue 标题与原文（fmartingr #17/#7/#18/#10、The-Noah #2/#10 等）。
- StackExchange 问答标题、票数、浏览量、原文引用及 760 路径确认。
- 检索受限事实：GitHub 搜索 API 30/min 曾触顶一次（已 `sleep 0.8` 规避）；Reddit 直连与 DuckDuckGo 均 `403/验证码`。

**【推断】**（基于已确认事实推导，未逐一实测）
- Windows.Media.Ocr 的可用性与调用方式；NVIDIA/OBS 默认路径；SQLite FTS5 中文 trigram 分词；OCR 在游戏花体字/CJK 上的准确率；"OCR 搜台词"的需求强度。

**【UNKNOWN】**（本次未能核实）
- Reddit r/Steam、r/SteamDeck、Steam 论坛的**具体帖子链接与原文**（反爬 403）。
- gaming-memories / gamevault 是否计划上线 OCR。
- 760 结构在全部客户端/Steam Deck 变体下的稳定性。
- 任何具体游戏的离线 OCR 实测准确率（无样本环境）。

---

## 附录：本次检索命令与要点
- `gh repo view <repo> --json ...`：复核 3 个基线 + 5 个新发现竞品元数据。【实测】
- `gh api repos/<repo>/readme`：核验功能宣称（Clips/GUI/OCR/Docker）。【实测】
- `gh search repos`：发现 gaming-memories、adiuv0/gamevault、Playnite 插件、单平台 Steam 工具群、通用 OCR 工具群。【实测，搜索 API 30/min】
- `gh search issues` / `gh api repos/<repo>/issues`：取痛点原文。【实测】
- `webfetch` StackExchange(Arqade)：取"找截图/多源汇总/760 路径"直接证据。【实测】
- `webfetch` Reddit / DuckDuckGo：`403/验证码`，未取到。【UNKNOWN】