<#
.SYNOPSIS
  GameShot Vault · 打包引擎为单 exe（PyInstaller onefile）。
.DESCRIPTION
  打包 src\gameshot.py 为 dist\gameshot-vault.exe（命令行工具：生成相册）。
  依赖: pip install pyinstaller（已存在 6.x）。winsdk/Pillow 会被打入。
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\package.ps1
#>
[CmdletBinding()]
param(
    [string]$Name = "gameshot-vault"
)
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = (Resolve-Path (Join-Path $ScriptDir '..')).Path
Push-Location $Root
try {
    python -c "import PyInstaller" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "缺少 PyInstaller，请先: pip install pyinstaller"
        exit 1
    }
    Write-Host "PyInstaller 打包中（winsdk/Pillow 体积较大，首次较慢）..."
    python -m PyInstaller --noconfirm --onefile --console --name $Name `
        --paths src --collect-submodules winsdk src/gameshot.py
    if ($LASTEXITCODE -eq 0) {
        $exe = Join-Path $Root ("dist\" + $Name + ".exe")
        $mb = [math]::Round((Get-Item $exe).Length / 1MB, 1)
        Write-Host ("打包完成: {0} ({1} MB)" -f $exe, $mb)
    }
    else {
        Write-Host "打包失败，请检查上面的报错"
    }
}
finally {
    Pop-Location
}