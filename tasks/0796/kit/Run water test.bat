@echo off
rem Fresing water test (study 0796): how fast does the Live water run in Blender's 3D view on this PC?
rem Uses the Blender inside Fresing Render with settings of its own: your own settings and projects are not touched.
rem Part 2 (real 3D water) uses three free tools from pypi.org (about 190 MB, shared with the sand test; downloaded
rem once into %LOCALAPPDATA%\FresingSandTest). Nothing of this PC is sent anywhere.
setlocal
cd /d "%~dp0"
title Fresing water test
if not exist "%~dp0water_kit.py" (
  echo.
  echo Unpack the zip first: right-click it, Extract All..., then start this file from the unpacked folder.
  echo.
  pause
  exit /b 1
)
set "BL="
set "PY="
for /d %%D in ("%LOCALAPPDATA%\FresingRender\blender-*-windows-x64") do (
  if exist "%%D\blender.exe" set "BL=%%D\blender.exe"
  for /d %%V in ("%%D\5.*") do if exist "%%V\python\bin\python.exe" set "PY=%%V\python\bin\python.exe"
)
if not defined BL goto nofresing
if not defined PY goto nofresing
set "FR0796_OUT=%~dp0results"
set "BLENDER_USER_RESOURCES=%~dp0settings"
if not exist "%FR0796_OUT%" mkdir "%FR0796_OUT%"
if not exist "%BLENDER_USER_RESOURCES%" mkdir "%BLENDER_USER_RESOURCES%"
echo.
echo Part 1 of 2: the Live water in Blender (about 5 minutes). A Blender window opens and works by itself.
echo Please leave the mouse and the keyboard alone until it closes.
echo.
"%BL%" -p 60 60 1600 1000 --python "%~dp0water_kit.py" > "%FR0796_OUT%\log.txt" 2>&1
set "LIB=%LOCALAPPDATA%\FresingSandTest"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "WARP_CACHE_PATH=%LIB%\cache"
if exist "%LIB%\ready-1.txt" goto part2
echo.
echo Part 2 of 2: downloading the 3D water solver (about 190 MB, only the first time) ...
echo.
"%PY%" -m pip install --disable-pip-version-check --no-warn-script-location --only-binary=:all: --upgrade --target "%LIB%\lib" newton==1.9.0 warp-lang==1.20.1 imageio-ffmpeg==0.8.2
if errorlevel 1 (
  echo The download did not work. Part 1 is done all the same.
  goto pack
)
echo ok> "%LIB%\ready-1.txt"
:part2
echo.
echo Part 2 of 2: real 3D water (about 5 minutes; the first lines take a few minutes).
echo.
set "PYTHONPATH=%LIB%\lib"
"%PY%" "%~dp0water3d.py" "%FR0796_OUT%"
:pack
set "PYTHONPATH="
"%PY%" "%~dp0pack.py" "%FR0796_OUT%"
start "" explorer "%FR0796_OUT%"
echo.
echo Finished. Send "Water results.zip" from the results folder to the chat.
pause
exit /b 0
:nofresing
echo.
echo Fresing Render was not found on this PC. Install it first, then start this again.
echo.
pause
exit /b 1
