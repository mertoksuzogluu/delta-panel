# Mertsis PLC Panel — Windows EXE build (PyInstaller)
# Çalıştır: .\scripts\build_exe.ps1  (proje kökünden)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $ProjectRoot

Write-Host "Proje: $ProjectRoot"
Write-Host "Python ve pip kontrol..."
python --version
pip install -r requirements.txt
pip install pyinstaller

Write-Host "EXE derleniyor..."
pyinstaller --noconfirm MertsisPLCPanel.spec

Write-Host ""
Write-Host "Tamamlandi. EXE: dist\MertsisPLCPanel.exe"
Write-Host "Configs EXE ile birlikte paketlenir (datas)."
