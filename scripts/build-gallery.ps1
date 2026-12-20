<#
.SYNOPSIS
  GameShot Vault · M1 封面相册生成（扫描 Steam 截图 -> SQLite -> 静态相册 HTML）。
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build-gallery.ps1 -Out gallery -Install "E:\Steam"
#>
[CmdletBinding()]
param(
    [string]$Out = "gallery",
    [string]$Install = ""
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
    python @argv
    Write-Host ("打开相册: " + (Join-Path $Root (Join-Path $Out 'index.html')))
}
finally {
    Pop-Location
}