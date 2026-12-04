$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (Test-Path '.\dist\ProjectBIMManagementSystem.exe') { Start-Process '.\dist\ProjectBIMManagementSystem.exe' } else { Write-Host 'ابتدا build_windows.ps1 را اجرا کنید.' -ForegroundColor Yellow }
