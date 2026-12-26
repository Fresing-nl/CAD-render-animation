@echo off
rem Fresing Render M0 test (task 0775): starts the installed Fresing Render with the M0 test link loaded.
rem Nothing is installed into the app. Close Fresing Render first if it is open.
setlocal
cd /d "%~dp0"
title Fresing Render - M0 test link (leave this window open)
set "BL="
for /d %%D in ("%LOCALAPPDATA%\FresingRender\blender-*-windows-x64") do set "BL=%%D\blender.exe"
if not defined BL (
  echo.
  echo Fresing Render is not installed on this PC ^(its Install.bat first^).
  echo.
  pause
  exit /b 1
)
echo.
echo Starting Fresing Render with the M0 test link ...
echo Leave this black window open while you test; it closes by itself when Fresing Render closes.
echo.
"%BL%" --app-template fresing_render --python "%~dp0m0_link.py"
echo.
echo Fresing Render was closed.
timeout /t 5 >nul
exit /b 0
