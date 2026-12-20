<#
.SYNOPSIS
  GameShot Vault · M0 OCR 探针（WinRT OCR 命中率验证）。
.DESCRIPTION
  检查 winsdk；无 -RealDir 时先生成合成游戏风样本再跑探针；有 -RealDir 时对真实截图目录跑。
  报告输出到 docs\research\m0-ocr-report.json。
.PARAMETER RealDir
  真实游戏截图目录（含可选 manifest.jsonl）。为空则用合成样本。
.PARAMETER Langs
  OCR 引擎语言，逗号分隔，默认 zh-Hans-CN,ja（双引擎合并）。
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ocr-probe.ps1
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ocr-probe.ps1 -RealDir D:\steam-shots
#>
[CmdletBinding()]
param(
    [string]$RealDir = "",
    [string]$Langs = "zh-Hans-CN,ja"
)

$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = (Resolve-Path (Join-Path $ScriptDir '..')).Path
Push-Location $Root
try {
    python -c "import winsdk" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "缺少 python 包 winsdk，请先: pip install winsdk"
        exit 1
    }
    if ($RealDir) {
        Write-Host "对真实目录跑 OCR 探针: $RealDir"
        python scripts/ocr_probe.py --dir $RealDir --langs $Langs --out docs/research/m0-ocr-report.json
    }
    else {
        Write-Host "生成合成游戏风样本..."
        python scripts/make-synthetic-samples.py
        Write-Host "对合成样本跑 OCR 探针..."
        python scripts/ocr_probe.py --dir assets/samples/synthetic --langs $Langs --out docs/research/m0-ocr-report.json
    }
    Write-Host "报告: docs\research\m0-ocr-report.json"
}
finally {
    Pop-Location
}