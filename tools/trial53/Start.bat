@echo off
setlocal
cd /d "%~dp0"
if /I "%~1"=="--check" goto check
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0trial.ps1"
if errorlevel 1 (
  echo Trial stopped. Keep this window open to read the message.
  pause
  exit /b 1
)
exit /b 0

:check
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0trial.ps1" -Check -Cache52 "%FR53_CHECK_CACHE%"
exit /b %errorlevel%
