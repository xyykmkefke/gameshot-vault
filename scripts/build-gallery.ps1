<#
.SYNOPSIS
  GameShot Vault · 封面相册生成（M2：可选 OCR，相册内可按台词/游戏名搜索）。
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1 -Ocr
#>
[CmdletBinding()]
param(
    [string]$Out = "gallery",
    [string]$Install = "",
    [string[]]$ExtraDir = @(),
    [switch]$Ocr
)
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = (Resolve-Path (Join-Path $ScriptDir '..')).Path
Push-Location $Root
try {
    python -c "import PIL" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "缺少 Pillow，请先: pip install pillow"
        exit 1
    }
    $argv = @("src/gameshot.py", "--out", $Out)
    if ($Install) { $argv += @("--install", $Install) }
    if ($Ocr) { $argv += @("--ocr") }
    python @argv
    Write-Host ("打开相册: " + (Join-Path $Root (Join-Path $Out 'index.html')))
}
finally {
    Pop-Location
}