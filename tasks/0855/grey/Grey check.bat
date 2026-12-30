@echo off
rem Fresing Render, task 0855c: double-click, pick a project or a STEP file, get a text file with numbers only.
if not exist "%~dp0grey_check.ps1" (
  echo Please unzip the whole folder first ^(right-click the zip, Extract All^), then double-click "Grey check.bat" there.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0grey_check.ps1"
echo.
pause
