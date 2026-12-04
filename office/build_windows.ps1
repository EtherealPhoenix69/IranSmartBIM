$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

Write-Host 'Installing build dependencies...' -ForegroundColor Cyan
python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
python -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }

if (Test-Path 'dist\ProjectBIMManagementSystem.exe') { Remove-Item 'dist\ProjectBIMManagementSystem.exe' -Force }
Write-Host 'Building ProjectBIMManagementSystem.exe...' -ForegroundColor Cyan
python -m PyInstaller --noconfirm --clean pyinstaller.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller returned a non-zero exit code.' }
if (-not (Test-Path 'dist\ProjectBIMManagementSystem.exe')) { throw 'Build reported success but dist\ProjectBIMManagementSystem.exe was not created.' }
Write-Host "`nBuild successful: $((Resolve-Path 'dist\ProjectBIMManagementSystem.exe').Path)" -ForegroundColor Green
