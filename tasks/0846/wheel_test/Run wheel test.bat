@echo off
rem Fresing wheel test (task 0846f): what does this PC show of a steering wheel with pedals?
rem Uses the Blender that is already inside Fresing Render. Installs nothing, changes nothing, sends nothing.
setlocal
cd /d "%~dp0"
title Fresing wheel test
if not exist "%~dp0in_blender.py" (
  echo.
  echo Unpack the zip first: right-click it, Extract All..., then start this file from the unpacked folder.
  echo.
  pause
  exit /b 1
)
set "DIR="
set "PY="
set "TOP=%LOCALAPPDATA%\FresingRender"
for /f "delims=" %%D in ('dir /b /ad "%TOP%\blender-*-windows-x64" 2^>nul') do if exist "%TOP%\%%D\blender.exe" set "DIR=%TOP%\%%D"
if defined DIR for /f "delims=" %%V in ('dir /b /ad "%DIR%\5.*" 2^>nul') do if exist "%DIR%\%%V\python\bin\python.exe" set "PY=%DIR%\%%V\python\bin\python.exe"
if not defined PY (
  echo.
  echo Fresing Render was not found on this PC. Install it first, then start this again.
  echo.
  pause
  exit /b 1
)
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "PYTHONDONTWRITEBYTECODE=1"
set "BLENDER_USER_RESOURCES=%TEMP%\FresingWheelTest"
echo.
echo Step 1 of 2: looking for the wheel, about half a minute ...
echo.
"%PY%" -s "%~dp0probe.py" "%~dp0results"
if not exist "%~dp0results\ways.json" goto failed
echo.
echo Step 2 of 2: a window opens and says what to do.
echo.
"%DIR%\blender.exe" --factory-startup --window-maximized --python "%~dp0in_blender.py" -- "%~dp0results"
start "" notepad "%~dp0results\Wheel result.txt"
start "" explorer "%~dp0results"
echo.
echo Finished. Send "Wheel result.txt" from the results folder to the chat.
pause
exit /b 0
:failed
echo.
echo The first step stopped. Please send a picture of this window to the chat.
pause
exit /b 1
