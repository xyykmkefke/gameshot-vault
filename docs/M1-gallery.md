# GameShot Vault · M1 封面相册

## 目标
把本机 Steam 的截图扫描出来，关联游戏名，建 SQLite 索引，并生成一个**静态封面相册 HTML**（按游戏分组、缩略图网格、点击看原图）。

## 为什么先用「Python 引擎 + 静态 HTML」而非直接 Tauri GUI
- 可**端到端自动化验证**（扫描真实 Steam → 生成 HTML → 检查内容），不依赖人工看窗口。
- 复用已有 `steam_scan.py` 的解析逻辑，迭代快。
- Tauri / pywebview 桌面外壳在 M1 之后再包（见 ADR 0001）。

## 用法
```bash
# 默认扫描本机 Steam，输出到 gallery/
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1
# 指定输出目录 / Steam 安装目录
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1 -Out gallery -Install "E:\Steam"
```

## 产物
- `gallery/index.html`：封面相册（按游戏分组、缩略图、点击新标签打开原图）。
- `gallery/thumbs/*.jpg`：缩略图（宽 400，JPEG q82）。
- `gallery/gallery.db`：SQLite 索引表 `screenshots(id, appid, game, path, mtime, thumb)`。

## 流程
1. 定位 Steam（注册表 / 默认路径）→ 读 `libraryfolders.vdf` 得库路径。
2. 遍历各库 `steamapps/appmanifest_*.acf` 建立 `appid → 游戏名`。
3. 扫 `userdata/<accountid>/760/remote/<appid>/screenshots/*` 找截图。
4. 生成缩略图；写 SQLite；按游戏名分组渲染 HTML。

## 后续（M2）
- 接 OCR：对每张图跑 WinRT OCR，文本入 FTS5，支持「按台词搜截图」。
- 封面：用 SteamGridDB/首图做游戏封面卡。
- 外壳：Tauri 或 pywebview 打包成桌面应用。