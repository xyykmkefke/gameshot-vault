# GameShot Vault · M5 打包 + SteamGridDB 封面

## 1. SteamGridDB 封面增强
- 设置 API key 后，Steam 游戏组封面改用 **SteamGridDB 竖版 grid（600x900）**；未设 key 则回退 **Steam CDN header**。
- 取 key：SteamGridDB 账号 → Preferences → API。
- 用法：
```bash
# 环境变量
set STEAMGRIDDB_API_KEY=你的key
powershell -File scripts\build-gallery.ps1 -Ocr
# 或直接传参（国内可能需代理）
python src/gameshot.py --out gallery --ocr --sgdb-key <KEY> --sgdb-proxy http://127.0.0.1:7897
```
- 结果统计里会显示 `sgdb封面=N`（命中数）。查询结果按游戏名缓存，避免重复请求。

## 2. 打包单 exe（PyInstaller）
```bash
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\package.ps1
# 产物: dist\gameshot-vault.exe
```
- 打包的是**引擎 CLI**：`gameshot-vault.exe --out gallery --ocr` 生成相册，用浏览器打开 `gallery\index.html`。
- 依赖 `pyinstaller`（已装 6.x）；`winsdk`/`Pillow` 一并打入，体积偏大、首次打包较慢。

### 关于 GUI 外壳的单 exe
- 桌面外壳（`app/gameshot_app.py`，pywebview）也可打包，但需 `pip install pywebview` 且把 `gallery` 作为数据一并打入：
  `python -m PyInstaller --onefile --windowed --add-data "gallery;gallery" app/gameshot_app.py`
- 更简单的工作流：打包引擎 exe 生成相册 → 用默认浏览器/或 pywebview 打开 `index.html`。

## 边界
- SteamGridDB 需联网 + API key（国内可能需代理）；失败自动回退 header 封面。
- 打包 exe 只含引擎；相册数据、ffmpeg（视频抽帧）仍需本机具备或另行分发。