# GameShot Vault · M3 多来源 + 封面 + 桌面外壳

## 目标
把相册从「仅 Steam」扩展到**多平台来源**，给游戏加**封面**，并提供**桌面外壳**。

## 1. 多来源（自动 + 自定义）
引擎按来源扫描并分组：
| 来源 | 默认目录 |
|---|---|
| Steam | `userdata/<acct>/760/remote/<appid>/screenshots` |
| Xbox Game Bar | `%USERPROFILE%\Videos\Captures` |
| NVIDIA | `%USERPROFILE%\Videos\NVIDIA`、`%USERPROFILE%\Pictures\NVIDIA` |
| 自定义 | `--extra-dir <目录>`（可多次，递归扫描） |

非 Steam 图片按来源分组（`Xbox Game Bar` / `NVIDIA` / `自定义/<目录名>`）。

## 2. 游戏封面
- Steam 游戏组自动用 **Steam CDN header 封面**：`https://cdn.cloudflare.steamstatic.com/steam/apps/<appid>/header.jpg`，**无需 API key**。
- 无 appid 的组不显示封面（回退为首图缩略图）。`onerror` 隐藏失败封面。

## 3. 桌面外壳（pywebview）
- `app/gameshot_app.py`：用系统 WebView2 把 `gallery/index.html` 包成桌面窗口（无需 Node/Tauri）。
- 启动：`powershell -File scripts\run-gameshot.ps1`（依赖 `pip install pywebview`）。

## 用法
```bash
# 扫描 Steam + Xbox + NVIDIA + 自定义目录，带 OCR，生成相册
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1 -Ocr
python src/gameshot.py --out gallery --ocr --extra-dir "D:\MyShots"
# 桌面外壳
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run-gameshot.ps1
```

## 边界
- Xbox/NVIDIA 目录若不存在则跳过（0 张）。
- OBS 录制目录因人而异，用 `--extra-dir` 指定。
- 封面需联网加载（相册主体离线）。