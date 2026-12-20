<#
.SYNOPSIS
  GameShot Vault · 启动桌面外壳（pywebview 打开 gallery/index.html）。
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run-gameshot.ps1
#>
[CmdletBinding()]
param()
$ErrorActionPreference = 'Continue'
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = (Resolve-Path (Join-Path $ScriptDir '..')).Path
Push-Location $Root
try {
    python -c "import webview" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "缺少 pywebview，请先: pip install pywebview"
        exit 1
    }
    python app/gameshot_app.py
}
finally {
    Pop-Location
}