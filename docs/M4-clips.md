# GameShot Vault · M4 视频 Clips 支持

## 目标
把游戏**录制片段（Clips / 视频）**也纳入相册，与截图统一浏览、搜索。

## 实现
- **媒体类型**：图片（`.jpg/.jpeg/.png/.bmp`）+ 视频（`.mp4/.webm/.mov/.mkv/.avi`）。
- **来源扫描**（在 M3 多来源基础上）：
  - Steam：`760/remote/<appid>/screenshots`（图）+ `760/remote/<appid>/clips`（视频）+ `userdata/<acct>/gamerecordings/**`（Steam 新版游戏录制，按路径中的 appid 归组）。
  - Xbox Game Bar：`%USERPROFILE%\Videos\Captures`（含 mp4 录像）。
  - NVIDIA：`Videos\NVIDIA`、`Pictures\NVIDIA`。
  - 自定义：`--extra-dir`（递归，图片+视频）。
- **视频封面**：用 **ffmpeg** 抽第 1 秒一帧生成缩略图（`-ss 1 -frames:v 1 -vf scale=400:-1`）；无 ffmpeg 时用内联 SVG ▶ 占位。
- **展示**：视频卡片为**页内内嵌播放器**（`<video controls poster>`，点击即可播放，`preload=metadata` 轻量）；相册顶部提供「全部 / 仅图片 / 仅视频」筛选（与搜索叠加生效）。
- **OCR**：只对图片；视频跳过。
- **索引**：表改名 `media(kind, source, appid, game, path, mtime, thumb, ocr_text)`，`kind` 区分 image/video。

## 依赖
- `ffmpeg`（PATH 或 `FFMPEG` 环境变量；本机 `E:\tools\ffmpeg`）。缺失则视频无封面，仍可列出/播放。

## 用法
```bash
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1 -Ocr
python src/gameshot.py --out gallery --ocr --extra-dir "D:\MyClips"
python src/gameshot.py --find 视频
```

## 边界
- Steam Clips 目录结构随版本可能变化（`clips` / `gamerecordings` 都尝试）；本机若无 Clips 则以 `--extra-dir` 放视频验证。
- 视频只在相册中**链接打开**，不做转码/剪辑。