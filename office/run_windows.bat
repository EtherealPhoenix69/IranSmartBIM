@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0dist\ProjectBIMManagementSystem.exe" (
  start "" "%~dp0dist\ProjectBIMManagementSystem.exe"
  exit /b 0
)
echo ProjectBIMManagementSystem.exe is not built yet.
echo Run build_windows.ps1 once in PowerShell, then launch the EXE.
pause
