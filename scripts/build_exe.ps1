# Mertsis PLC Panel — Windows EXE build (PyInstaller)
# Çalıştır: .\scripts\build_exe.ps1  (proje kökünden)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $ProjectRoot

Write-Host "Proje: $ProjectRoot"
Write-Host "Python ve pip kontrol..."
python --version
python -m pip install -r requirements.txt
python -m pip install pyinstaller

Write-Host "EXE derleniyor..."
python -m PyInstaller --noconfirm MertsisPLCPanel.spec

$ExePath = Join-Path $ProjectRoot "dist\MertsisPLCPanel.exe"
$Desktop = [Environment]::GetFolderPath("Desktop")
if (Test-Path $ExePath) {
    Copy-Item -Path $ExePath -Destination $Desktop -Force
    Write-Host ""
    Write-Host "Tamamlandi. EXE: $ExePath"
    Write-Host "Masaustune kopyalandi: $Desktop\MertsisPLCPanel.exe"
} else {
    Write-Host "UYARI: EXE olusturulamadi: $ExePath"
}
Write-Host "Configs EXE ile birlikte paketlenir (datas)."
