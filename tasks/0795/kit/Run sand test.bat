@echo off
rem Fresing sand test (study 0795): how fast does real sand run on this PC's graphics card?
rem Uses the Python that is already inside Fresing Render. Downloads three free tools from pypi.org (about 190 MB)
rem into one folder of its own: %LOCALAPPDATA%\FresingSandTest. Nothing of this PC is sent anywhere.
setlocal
cd /d "%~dp0"
title Fresing sand test
if not exist "%~dp0run_kit.py" (
  echo.
  echo Unpack the zip first: right-click it, Extract All..., then start this file from the unpacked folder.
  echo.
  pause
  exit /b 1
)
set "PY="
for /d %%D in ("%LOCALAPPDATA%\FresingRender\blender-*-windows-x64") do for /d %%V in ("%%D\5.*") do if exist "%%V\python\bin\python.exe" set "PY=%%V\python\bin\python.exe"
if not defined PY (
  echo.
  echo Fresing Render was not found on this PC. Install it first, then start this again.
  echo.
  pause
  exit /b 1
)
set "LIB=%LOCALAPPDATA%\FresingSandTest"
set "PYTHONNOUSERSITE=1"
set "PYTHONPATH="
set "WARP_CACHE_PATH=%LIB%\cache"
if exist "%LIB%\ready-1.txt" goto run
echo.
echo Step 1 of 2: downloading the sand solver ^(about 190 MB, only the first time^) ...
echo.
"%PY%" -m pip install --disable-pip-version-check --no-warn-script-location --only-binary=:all: --upgrade --target "%LIB%\lib" newton==1.9.0 warp-lang==1.20.1 imageio-ffmpeg==0.8.2
if errorlevel 1 goto failed
echo ok> "%LIB%\ready-1.txt"
:run
echo.
echo Step 2 of 2: the test ^(about 10 minutes^). Please leave the PC alone meanwhile. The first lines take a
echo few minutes: the card prepares its programs.
echo.
set "PYTHONPATH=%LIB%\lib;%~dp0"
"%PY%" "%~dp0run_kit.py" "%~dp0results"
if exist "%~dp0results\results.txt" start "" notepad "%~dp0results\results.txt"
if exist "%~dp0results" start "" explorer "%~dp0results"
echo.
echo Finished. Send "Sand results.zip" from the results folder to the chat.
pause
exit /b 0
:failed
echo.
echo The download did not work. Check the internet connection and start this again.
pause
exit /b 1
