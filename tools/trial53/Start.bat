@echo off
setlocal
cd /d "%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0trial.ps1"
if errorlevel 1 (
  echo Trial stopped. Keep this window open to read the message.
  pause
  exit /b 1
)
