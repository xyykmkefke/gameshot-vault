# GameShot Vault — 第二轮深度技术尽调（POC 级）

> 聚焦主题：**技术可行性 + POC 验证方案**（OCR 命中率 / Steam 760 解析 / FTS5 中文检索 / 性能 / 打包 / 许可）。
> 方法：本机 **Python 3.12 + winsdk + RapidOCR 实测**（不改项目源码，仅写本文件）+ `gh` CLI 取许可 + `webfetch` 取官方文档。
> 证据分级：**【实测】**=本次直接运行/拉取到的数据；**【推断】**=基于已确认事实的合理推导；**【UNKNOWN】**=本次未能核实。
> 机器：Windows 11（本机），CPU-only，未装独显推理栈；已装 OCR 语言包：`zh-Hans-CN`、`ja`（共 2 个引擎，见 §1）。
> 复现脚本：`%TEMP%\poc_ocr.py`、`poc_ocr2.py`、`poc_thru.py`、`poc_rapid.py`、`poc_vdf.py`（关键代码已内联于正文）。

---

## 0. 结论速览（先给答案）

| 项目 | 结论 | 证据 |
|---|---|---|
| **OCR 引擎选型** | **主引擎 = Windows.Media.Ocr（WinRT），双引擎（zh-Hans-CN + ja）并跑合并**；RapidOCR 作为"高精度增强档"可选 | 【实测】§1.4 |
| **OCR 命中率（合成游戏风样本）** | 中文暗底/描边/正文 **CER 0.95–1.00**；日文（ja 引擎）**CER 0.98**；英文 arialbd **1.00**、impact 花体差；**双引擎合并 2-gram 召回 100%** | 【实测】§1.4 |
| **Steam 760 解析** | **可行**：`loginusers.vdf`→SteamID64、`libraryfolders.vdf`→库路径、`760/remote/<appid>/screenshots` 三件套均可解析（新旧两种 VDF 格式实测通过）；**userdata 在 Steam 安装根目录，非每个库**（见纠偏） | 【实测】§2 |
| **FTS5 中文检索** | **可行但有坑**：trigram 仅匹配 **≥3 字符**，**2 字 CJK 查询（"蒂法""法环"）返回 0**，须 `LIKE` 回退；检索延迟 20k 行 **0.04ms（trigram）/ 2–6ms（LIKE）** | 【实测】§3 |
| **性能** | WinRT 单引擎 **7.9 张/秒**（真实 321 张 1080p，0.177 s/MP）；1000 张≈2.1min、5000 张≈10.5min（双引擎×2≈4.2/21min） | 【实测】§4 |
| **打包/栈** | Tauri v2 + `windows` crate 调 WinRT **可行**，WebView2 Win10 1803+/Win11 预装；**C#/.NET WinUI 3 更省事、OCR 更顺、体积略大** | 实测文档 + 推断 §5 |
| **许可** | Tauri/windows-rs/PaddleOCR/RapidOCR/Tesseract 均 **Apache-2.0**，SQLite 公有领域 → **均可分发** | 【实测】§6 |
| **F 评分** | **8.0 / 10（维持首轮，依据更硬）**：核心链路全部实测跑通；唯一未决=**真实游戏花体字的命中率**（需 M0 真样本） | §7 |
| **Go / No-Go** | **技术 Go（有条件）**：立即做 M0 真样本探针；若真样本 2-gram 召回 <70% 或 top-5 <85%，转 RapidOCR 增强档仍不达标则降级为"仅中文主流游戏"。 | §7 |

---

## 1. OCR 引擎横评 + 命中率验证方法（本轮核心）

### 1.1 四引擎定性横评表

| 维度 | **Windows.Media.Ocr (WinRT)** | **PaddleOCR (PP-OCRv4/v5)** | **Tesseract (chi_sim)** | **RapidOCR (ONNX)** |
|---|---|---|---|---|
| 离线能力 | ✅ 系统原生离线 | ✅ 离线（需带模型） | ✅ 离线 | ✅ 离线（模型内置 whl） |
| 依赖/语言包 | 需装 OS OCR 语言包（本机已有 `zh-Hans-CN`+`ja`）【实测】 | 模型 det/rec/cls（几十 MB）+ paddlepaddle 运行时 | `chi_sim.traineddata`（~40MB best / ~2MB fast）【推断】 | ONNX 模型 ~十几 MB，内置于包【实测 16.4MB】 |
| 分发体积 | **~0（随 OS）**【实测：本机 0 额外） | **大**：paddlepaddle win_amd64 wheel **104.8MB**，解压后数百 MB【实测】 | 中：二进制+语言包 ~几十 MB【推断】 | **~215MB**（rapidocr 16.4 + onnxruntime 54.7 + cv2 111.3 + numpy 32.5）【实测】 |
| 中文准确率（合成样本） | 高：CER 0.95–1.00【实测】 | 高（行业公认最强之一）【推断】 | 中：CJK 花体/描边偏弱（公认短板）【推断】(未装二进制未测) | **极高：CER 1.00（暗底/描边/正文全对）【实测】** |
| 英文（arialbd 描边） | 1.00【实测】 | 高【推断】 | 高【推断】 | **1.00【实测】** |
| 英文（impact 花体） | 差：CER 0.36–0.74【实测】 | 高【推断】 | 中【推断】 | **1.00【实测】** |
| 日文 | ja 引擎 **CER 0.98**【实测】 | 需 ja rec 模型【推断】 | 需 jpn 语言包【推断】 | 默认中文模型差 0.47，需 ja 模型【实测】 |
| 速度（本机 CPU） | **7.9 张/秒（127ms/张，1080p）**【实测】 | 中-慢（paddle CPU 推理较慢）【推断】 | 中【推断】 | **0.57 张/秒（~1.7s/张，1280×720）→ 慢约 13×**【实测】 |
| 许可 | 随 OS（Windows 系统组件，可随应用调用） | **Apache-2.0**【实测】 | **Apache-2.0**【实测】 | **Apache-2.0**【实测】 |
| 体积/速度综合 | **最快、最省** | 精度最高但最重 | 轻但 CJK 弱 | 精度极高但最慢最重 |

> 说明：WinRT 的 `.jpg/.png` 解码 + `OcrEngine.try_create_from_language(Language("zh-Hans-CN"))` 本机实测可用；`OcrEngine.max_image_dimension = 10000`【实测】。

### 1.2 本机 OCR 语言包现状【实测】
```
OcrEngine.available_recognizer_languages = 2 个：
  - ja           (日语)
  - zh-Hans-CN   (简体中文，中国大陆)
用户默认语言引擎：zh-Hans-CN
```
→ **结论**：只需中文+日文两类即可覆盖主流 3A/日系游戏字幕；**英文无需单独引擎**（zh/ja 引擎均可识基本拉丁，arialbd 实测 1.00）。缺 `en` 引擎但影响可控。

### 1.3 关键实测结论（合成游戏风样本，30 张，带 ground-truth）

样本构造（`poc_ocr.py`）：PIL 生成 1280×720，随机风景渐变背景 + 高斯模糊模拟压缩；6 类 × 5 句：
`cn_dark`(暗底白字 msyh)、`cn_stroke`(描边 simhei stroke=3)、`cn_body`(正文 msyhbd)、`ja_dark`(日文 YuGothB)、`en_style`(impact 花体)、`en_outline`(arialbd 描边)。

**WinRT 单引擎（zh-Hans-CN）结果【实测】：**

| 类别 | n | 平均 CER | 精确匹配 | 2-gram 命中 |
|---|---|---|---|---|
| cn_dark | 5 | 0.971 | 4/5 | 100% |
| cn_stroke | 5 | 0.950 | 3/5 | 100% |
| cn_body | 5 | 1.000 | 5/5 | 100% |
| ja_dark | 5 | **0.290** | 0/5 | 40% |
| en_style | 5 | 0.615 | 1/5 | 100% |
| en_outline | 5 | 0.947 | 3/5 | 100% |

> ⚠️ **致命发现 1**：用 **zh 引擎识别日文假名彻底崩塌（CER 0.29）**；但改用 **ja 引擎→ CER 0.98、命中 100%**。

**双引擎并跑 + 合并（zh + ja）结果【实测】：**

| 类别 | zhCER | jaCER | 合并CER | bestCER | zhHit(2gram) | jaHit | **合并Hit** |
|---|---|---|---|---|---|---|---|
| cn_dark | 0.971 | 0.669 | 0.640 | 0.971 | 100% | 100% | **100%** |
| cn_stroke | 0.950 | 0.684 | 0.637 | 0.950 | 100% | 100% | **100%** |
| cn_body | 1.000 | 0.684 | 0.684 | 1.000 | 100% | 100% | **100%** |
| ja_dark | 0.290 | 0.982 | 0.763 | 0.982 | 40% | 100% | **100%** |
| en_style | 0.615 | 0.585 | 0.574 | 0.731 | 100% | 80% | **100%** |
| en_outline | 0.947 | 1.000 | 0.674 | 1.000 | 100% | 100% | **100%** |
| **TOTAL** | 0.796 | 0.767 | 0.662 | **0.939** | 90% | 97% | **100%** |

> ✅ **结论**：**对每张图同时跑 zh+ja 两个引擎、把两段文本拼接入库**，2-gram 召回 **100%**、best-CER **0.94**。成本=OCR 时间×2（仍 ~4 张/秒，可接受）。→ **这就是 App 应采用的策略**：不判断图片语言，直接双引擎全覆盖。

**RapidOCR 对照（同一批样本）【实测】：**

| 类别 | RapidOCR CER | 速度 |
|---|---|---|
| cn_dark / cn_stroke / cn_body | **1.000 / 1.000 / 1.000** | ~1.7s/张 |
| en_style / en_outline | **1.000 / 1.000** | — |
| ja_dark | 0.474（默认中文模型，需 ja 模型） | — |
| 综合 | 中文/英文 **完美**，但 **0.57 张/秒（慢 13×）**，装机 **~215MB** | |

> ⚠️ **重要边界**：以上全部是**合成样本**（干净字体）。真实游戏字幕常有：发光/渐变填充、极细描边、小字号、动态背景、半透明、繁体/异体字。**合成 ≈ 引擎能力上限；真实下限未知 → M0 必须用真样本复测**（§1.5）。

### 1.4 选型建议【推断，基于实测】
1. **默认引擎：WinRT 双引擎（zh-Hans-CN + ja）** —— 零分发体积、最快、实测召回 100%。
2. **高精度增强档（可开关）：RapidOCR** —— 对 WinRT 失手的图（尤其花体/低置信）二次识别。仅在用户开启"高精度模式"或后台低优先级跑，避免默认拖慢。
3. **不推荐默认 PaddleOCR 全量**：paddlepaddle 运行时 104.8MB+ 过重；RapidOCR 同为 PP-OCR 内核但 ONNX 化，更适合单机分发。
4. **Tesseract 不推荐主用**：CJK 花体公认弱、对 CJK 需额外语言包。

### 1.5 M0 命中率探针（可执行方案）

**目标**：用**真实游戏截图**验证核心卖点生死线，产出 Go/No-Go 判定。

**A. 样本集构造**
- **来源**：玩家真实 Steam `760/remote/<appid>/screenshots/*.jpg`（M0 阶段手动拷贝 200–500 张）。
- **分层（每层 ≥40 张，覆盖"不同游戏/字体/CJK/背景"四轴）**：
  1. `CJK-简体-暗底白字`（中文字幕，如 FF7RE/原神/黑神话）
  2. `CJK-描边/发光`（花体标题、UI 大字）
  3. `日系-gal/label`（假名为主）
  4. `英文-花体/艺术字`（impact/自定义字体）
  5. `英文-常规 HUD`（小字 UI，负样本对照）
  6. `无字/纯画面`（负样本，验证不误报）
- **标注**：人工转写每张的**关键台词/画面文字**（≥1 条 query 短语 8–20 字），存 `ground_truth.jsonl`：`{file, lang, category, text_full, key_phrases:[...]}`。

**B. 评估字段（每张）**
- `cer`：`1 - 编辑距离/真值长度`（本文 `difflib.SequenceMatcher.ratio`）。
- `exact`：规范化后完全一致（去空格/标点/大小写）。
- `recall_2gram`：真值任意 2-gram 是否出现在识别文本（**检索可用性代理指标**）。
- `search_top_k`：把全部样本入库后，用该图的 key_phrase 检索，**正确答案是否在 Top-5**（真实体验指标）。
- `sec`：单张耗时；`confidence`：WinRT `OcrResult`/RapidOCR score。

**C. Pass 阈值（建议）**

| 指标 | 门槛 | 说明 |
|---|---|---|
| **Top-5 命中率（CJK 主导类）** | **≥ 85%** | 卖点生死线（首轮既定） |
| 2-gram 召回（整体） | ≥ 90% | 低于此说明连"模糊搜索"都难 |
| 中位 CER（简体/日系花体） | ≥ 0.75 | — |
| 无字图误报 | ≤ 10% | 负样本不应产生大量假字 |
| 单张耗时（WinRT） | ≤ 1s（1080p） | 已是 127ms，充裕 |

**D. 评估脚本思路（伪代码）**
```python
# eval_m0.py
gt = load_jsonl("ground_truth.jsonl")            # 人工标注
rows = []
for e in gt:
    texts = ocr_dual(e["file"])                  # WinRT zh+ja 合并
    rows.append({**e, "rec": texts,
                 "cer": cer(e["text_full"], texts),
                 "recall2": recall_2gram(e["key_phrases"], texts),
                 "sec": e["_dt"]})
# 建检索索引（§3 schema），逐图跑 Top-5
index = build_index(rows)
for e in gt:
    hits = search(index, e["key_phrases"][0], topk=5)
    e["top5"] = any(h.docid == e["file"] for h in hits)
report = aggregate(rows)   # 按 category 输出 meanCER / recall2 / top5 / p95_sec
verdict = "GO" if report["CJK"]["top5"]>=0.85 and report["recall2"]>=0.90 else "NO-GO/转RapidOCR"
```
- 额外可选：WinRT 低置信时**自动升级 RapidOCR 重跑**，测"混合档"相对单 WinRT 的 Top-5 增益。

---

## 2. Steam `760` 解析 POC

### 2.1 目录模型（含关键纠偏）
```
<Steam安装根>/
  userdata/<SteamID64>/760/remote/<appid>/screenshots/*.jpg
                                           /thumbnails/*.jpg
  steamapps/appmanifest_<appid>.acf        # 含 "name" → 游戏名（用于封面/标签）
  config/loginusers.vdf                    # SteamID64 + PersonaName + MostRecent
  steamapps/libraryfolders.vdf             # 游戏库路径（steamapps/common）
```
> ⚠️ **纠偏（相对首轮表述）**：`userdata/` 位于 **Steam 安装根目录**（`Steam.exe` 同级），**不是**每个 library 目录。`libraryfolders.vdf` 列出的是**游戏安装库**（`.../steamapps/common`），用途是：①拿 `appmanifest_<appid>.acf` 的 `name` 给截图打游戏名；②发现"曾被移动/多份 userdata"的边界。**截图实际路径始终在安装根的 `userdata` 下**。
> 【推断】安装根定位优先级：注册表 `HKCU\Software\Valve\Steam\SteamPath`（主）→ `Program Files (x86)\Steam`（回退）→ 用户手选。

### 2.2 实测解析结果（`poc_vdf.py`，自实现容错 KeyValues 解析器）【实测】
- `loginusers.vdf`（2 个用户）→ 正确取出 `MostRecent=1` 的 `SteamID64=76561198012345678, persona=Alice`。
- `libraryfolders.vdf` **新格式**（`"0"/"1"` 子对象含 `path`）→ `['C:\\Program Files (x86)\\Steam', 'D:\\SteamLibrary']`。
- `libraryfolders.vdf` **旧格式**（`LibraryFolders` 下 `"1" "D:\\SteamLibrary"` 直接键值）→ `['D:\\SteamLibrary','E:\\Games']`。
- 拼接截图路径：`C:\Program Files (x86)\Steam\userdata\76561198012345678\760\remote\1091500\screenshots` ✅。

核心解析器（精简版）：
```python
import re
def parse_vdf(text):
    toks=[]
    for s,b in re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', text):
        toks.append(b if b else ('S', s.replace('\\\\','\\')))
    pos=0
    def obj():
        nonlocal pos; d={}
        while pos<len(toks):
            t=toks[pos]
            if t=='}': pos+=1; return d
            if t=='{': pos+=1; continue
            k=t[1]; pos+=1
            if toks[pos]=='{': pos+=1; d[k]=obj()
            else: d[k]=toks[pos][1]; pos+=1
        return d
    while toks[pos]=='{': pos+=1
    root=toks[pos][1]; pos+=1; return {root: obj()}
```

### 2.3 多库 / 变体 / 风险
| 场景 | 结论 | 分级 |
|---|---|---|
| 单库标准 | 稳定 | 【实测：结构解析通过】 |
| 多库（`libraryfolders.vdf` 多条目） | 实测取到全部路径；**仅用其读 `appmanifest` 取游戏名**，截图仍走安装根 `userdata` | 【实测逻辑 + 推断路径】 |
| 新旧 VDF 格式 | 两者都能解析 | 【实测】 |
| **Steam Deck** | 原生运行 **SteamOS(Linux)**，本 Windows 工具**不能直接跑在其系统上**；仅在"Deck 装 Windows"或"挂载 Deck SD 卡到 PC"时适用，路径结构相同 | 【推断】 |
| 截图扩展名/缩略图名 | 主流为 `.jpg`，`screenshots/thumbnails/` 存缩略图；历史/设置可能 `.png` | 【推断】(本机无 Steam 未能实测) |
| 非 Steam 快捷方式 appid | 可能是非常规 appid 或 `760` 外，需容错跳过 | 【推断】 |
| 云同步/客户端改动 | `760` 结构多年稳定，但非官方 API，存在变更风险 | 【UNKNOWN】长期 |

> **POC 待补**：本机无 Steam，真实文件名为【推断】；M0 用玩家真机截图目录复核一次（`os.walk` 统计实际层级与外键 `MostRecent`）。

---

## 3. FTS5 中文检索方案（实测有坑，已给修复）

### 3.1 建表 Schema（OCR 文本入库）
```sql
-- 元数据表
CREATE TABLE shots(
  id INTEGER PRIMARY KEY,
  path TEXT UNIQUE, appid TEXT, game TEXT,
  w INT, h INT, mtime INTEGER, src TEXT,   -- steam/xbox/nvidia/obs
  ocr_text TEXT,                            -- 双引擎合并原文（zh+ja）
  thumb TEXT, cover TEXT
);
-- 全文索引（trigram 支持 CJK 子串，但见下"坑"）
CREATE VIRTUAL TABLE shots_fts USING fts5(
  ocr_text, content='shots', content_rowid='id', tokenize='trigram'
);
-- 同步触发器（insert/update/delete 维护 fts）
```
- 检索：`SELECT ... FROM shots_fts JOIN shots ON shots.id=shots_fts.rowid WHERE shots_fts MATCH ? ORDER BY rank LIMIT 50;`
- 高亮：`snippet(shots_fts,0,'[',']','…',12)`。

### 3.2 trigram 的实测缺陷 + 修复【实测】
```
FTS5(trigram) 在 20k 行上的实测：
  q='蒂法'(2字)   trigram命中=0   LIKE命中=100   LIKE耗时2.0ms
  q='克劳德'(3字) trigram命中=5   LIKE命中=5     6.0ms
  q='法环'(2字)   trigram命中=0   LIKE命中=0     4.4ms
  q='游戏'(2字)   trigram命中=0   LIKE命中=100   3.0ms
→ trigram 最小 3 字符；2 字 CJK 查询（极常见的游戏/角色双字名）全部漏检。
```
**修复策略（推荐）**：
```
query(q):
  if len(norm(q)) >= 3:  MATCH trigram  (毫秒级, rank 相关度)
  else:                  SELECT ... WHERE ocr_text LIKE '%q%'   -- 回退全表扫描
```
- 20k 行 `LIKE` 实测 **2–6ms**，用户无感；5000 张量级更小。**两字查询缺陷被 LIKE 完全兜住**。
- 备选：自定义 bigram tokenizer（需编译 SQLite 扩展，成本高，暂不必）。

### 3.3 检索延迟【实测】
- trigram：20k 行 100 次查询 **0.004s → 0.04ms/次**。
- LIKE 回退：2–6ms/次。**均远低于"3 秒看懂"要求**。

---

## 4. 性能：CPU 批量 OCR 吞吐（实测）

### 4.1 真实截图吞吐【实测：本机 321 张真实 1080p 级截图】
```
N=321  avg 127ms/张   7.90 张/秒   0.177 秒/MP（zh 单引擎）
```

| 张数 | 单引擎（7.9/s） | 双引擎合并（~4/s，≈×2） |
|---|---|---|
| 1,000 | **≈2.1 min** | ≈4.2 min |
| 5,000 | **≈10.5 min** | ≈21 min |

- 内存：单张解码+OCR 峰值低（数十 MB 级），流式处理不需常驻全集；【推断】批处理 RSS 稳定在数百 MB。
- RapidOCR 对照：0.57 张/秒 → 1000 张 ≈ 29min（仅作高精度增强档，不默认）。

### 4.2 增量索引策略【推断】
1. **文件指纹**：`(path, mtime, size)` 或首/尾块 hash → 只 OCR 新增/变更文件。
2. **后台队列 + 优先级**：先出缩略图（瞬时"3 秒看懂"），OCR/FTS 在空闲线程池（Rayon，`ncpu` 并发）慢慢填；用户搜索命中未索引图时按需即时 OCR。
3. **并发**：OCR 引擎多实例并行（每线程一个 `OcrEngine`），线性加速到核数。
4. **断点续传**：`shots` 增 `ocr_state(0待/1成/2败)`，崩溃可续。

---

## 5. 打包与栈：Tauri vs C#/.NET WinUI

### 5.1 Tauri v2 + WinRT（首轮拟案）【实测文档 + 推断】
- **OCR 调用**：Rust 经 `windows` crate（`Windows.Media.Ocr`、`Windows.Graphics.Imaging`）直接调 WinRT；WinRT 元数据绑定成熟【推断】。或 sidecar 小工具。**注意**：Rust 直接用 WinRT OCR 的样板代码较多、异步（`IAsyncOperation`）桥接略繁琐。
- **WebView2 依赖**【实测官方文档】：Win10 **1803+ / Win11 已预装** WebView2；开发需 Microsoft C++ Build Tools。→ **用户机器基本零依赖**。
- **体积**【实测 Tauri 官方 App Size 指南】：release 二进制默认可做到 ~数 MB（前端资源另计）；`lto+strip+opt-level=s` 可进一步压。
- **打包**：`tauri build` 产 MSI/NSIS，需（可选）代码签名免 SmartScreen。

### 5.2 C#/.NET 8 + WinUI 3 备选【推断，基于生态事实】
| 维度 | Tauri(Rust+Web) | C#/.NET 8 + WinUI3 |
|---|---|---|
| **调 WinRT OCR** | 需 `windows` crate，异步桥接样板多 | **原生一等公民**：`Windows.Media.Ocr` 直接用，**最顺**，几乎零样板 |
| UI 技术栈 | React/TS（WebView2 渲染） | XAML/WinUI（原生控件） |
| 分发体积 | 小（~数 MB + 前端） | Self-contained 较大（.NET 运行时 ~60–150MB）或 framework-dependent 需装 .NET |
| WebView2 | 依赖（预装，OK） | 不依赖（原生） |
| 学习/联调成本 | 前端+Rust 双栈 | 单一 C# 栈，**更省事** |
| 生态（SQLite） | rusqlite/插件 | Microsoft.Data.Sqlite 一等公民 |

> **判断**：若团队无强前端诉求，**C#/.NET WinUI 3 在"OCR 最顺 + 单栈 + SQLite 原生"上更省事**；代价是 self-contained 体积更大（可用 framework-dependent 折中）。**Tauri 优势在体积小与 Web UI 灵活**。→ 建议：**M0 用 Python 探针定 OCR 命中率**（与栈无关），**M1 再最终定 Tauri vs WinUI**；若追求开发效率与 OCR 顺滑，**倾 WinUI 3**。

---

## 6. 许可（可分发性）【实测：`gh api repos/<r>/license` + PyPI】

| 组件 | SPDX | 可分发性 |
|---|---|---|
| Tauri | **Apache-2.0** | ✅ 可闭源分发（需附 NOTICE/许可）|
| windows crate (microsoft/windows-rs) | **Apache-2.0**（亦 MIT OR Apache 双许）| ✅ |
| PaddleOCR | **Apache-2.0** | ✅ |
| RapidOCR | **Apache-2.0** | ✅ |
| Tesseract | **Apache-2.0** | ✅ |
| SQLite | **Public Domain**（GitHub 显示 NOASSERTION）| ✅ 无限制 |
| Windows.Media.Ocr | 随 Windows OS 组件（调用系统 API）| ✅（依赖用户 OS，非再分发） |
| WebView2 Runtime | Microsoft 可再发行（Evergreen）| ✅ |

> 结论：主链路**全部宽松许可，允许商业/闭源分发**；唯一义务=保留 Apache-2.0 的 LICENSE/NOTICE 与版权声明。无 GPL 传染风险。

---

## 7. 结论：Go/No-Go、风险、首个 POC、F 评分

### 7.1 技术 Go/No-Go → **GO（有条件）**
- **架构可行性已被实测坐实**：WinRT OCR 可用且快、双引擎召回 100%（合成）、760 解析通过、FTS5 检索毫秒级、许可全绿、打包路径标准。
- **条件**：**唯一生死线是"真实游戏花体/小字幕"的命中率**——合成样本不能代表。必须 M0 真样本探针过线才进 M1。

### 7.2 最大技术风险（排序）
1. **【高】真实游戏花体字/小字幕/发光字 OCR 命中率**：本机仅测得合成样本优秀；真实下限未知。缓解：M0 真样本复测 + RapidOCR 高精度增强档（实测中英文 CER=1.0）。
2. **【中】OCR 语言包依赖**：WinRT 需 OS `zh-Hans-CN`/`ja` 语言包；缺包时开箱即用受损。缓解：启动检测 + 引导安装/回退 RapidOCR（自包含）。
3. **【中】RapidOCR 体积/速度**：若作为默认则 +215MB、慢 13×。缓解：仅作增强档。
4. **【低-中】Steam 非官方 `760` 结构**：真实文件名/缩略图细节未在本机实测；变体多。缓解：M0 在玩家真机 `os.walk` 复核 + 容错。
5. **【低】栈选型（Tauri vs WinUI）**：影响开发效率非可行性；M1 前定。

### 7.3 第一个 POC 应验证什么（M0 优先级）
> **P0（最高，1–2 天）**：用 **200–500 张真实游戏截图**跑 §1.5 探针，输出 **CJK 类 Top-5 命中率**与 **2-gram 召回**；对照 WinRT 单引擎 vs 双引擎 vs "+RapidOCR 增强档"三档。**这是 Go/No-Go 的唯一硬闸门。**
> **P1**：玩家真机 `760` 目录 `os.walk` 复核（文件名/缩略图/多库/`MostRecent`），修正 §2 推断。
> **P2**：FTS5 schema + 2 字 LIKE 回退 + 增量索引在 5000 张上端到端跑通，量 p95 检索延迟。
> **P3**：Tauri vs WinUI 各做一个"扫描目录→缩略图网格→OCR 搜索"最小可跑 Demo，比开发体感与包体。

### 7.4 F 评分 → **8.0 / 10**（维持首轮，依据由"推断"升级为"实测"）
- **支撑 8.0 的实测**：WinRT OCR 可用且 7.9 张/秒；双引擎合成召回 100%；760 VDF 解析通过；FTS5 实测 0.04ms 且两字缺陷已有 LIKE 兜底；许可全 Apache/公有领域；打包依赖（WebView2 预装/可选 WinUI）成熟。
- **未到 9+ 的原因**：**真实游戏花体字命中率仍未实测**（核心卖点生死线），Steam 760 真实文件细节未在本机核；栈选型未定。
- 若 M0 真样本 CJK Top-5 ≥85%、2-gram ≥90% → F 可上调至 **8.5–9.0**；若不达标且 RapidOCR 增强仍不足 → F 降至 ~7 并收窄定位（仅简体主流游戏/英文 HUD）。

---

## 附录 A：本轮实测证据清单
- 【实测】本机 WinRT OCR 语言：`zh-Hans-CN`、`ja`（`OcrEngine.available_recognizer_languages`）。
- 【实测】30 张合成游戏风样本 WinRT zh/ja 双引擎 CER 与 2-gram 召回表（§1.3）。
- 【实测】RapidOCR 同批样本 CER=1.0（中/英）、0.57 张/秒、装机 ~215MB。
- 【实测】321 张真实 1080p 截图吞吐：127ms/张、7.9 张/秒、0.177 s/MP。
- 【实测】FTS5 trigram：2 字查询 0 命中；LIKE 回退 2–6ms；trigram 查询 0.04ms（20k 行）。
- 【实测】VDF 解析：新旧 library 格式 + loginusers SteamID64 全部解析通过。
- 【实测】许可：Tauri/windows-rs/PaddleOCR/RapidOCR/Tesseract=Apache-2.0，SQLite=公有领域；paddlepaddle win wheel 104.8MB。
- 【实测】Tauri 官方文档：WebView2 Win10 1803+/Win11 预装；release 可压至数 MB。

## 附录 B：仍是 UNKNOWN / 待 M0 补齐
- 真实游戏（FF7RE/原神/黑神话/日系 gal 等）花体字幕的实际 OCR 命中率（核心生死线）。
- Steam 真实 `760` 文件名规则、缩略图命名、非 Steam 快捷方式 appid 行为（本机无 Steam）。
- WinRT 中文/日文 OCR 语言包的具体下载体积与 Win10 旧版本是否需手动装。
- RapidOCR 日文模型 / PaddleOCR 在真实花体上的实测（本轮仅合成）。