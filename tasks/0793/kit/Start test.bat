@echo off
rem Fresing engine test (study 0793): the same three test models in Fresing Render, Godot 4.8 and Unreal Engine 5.9.
rem Nothing leaves this PC and nothing is installed. Close this window to stop; start it again to go on.
setlocal
cd /d "%~dp0"
title Fresing engine test
if not exist "%~dp0kit_run.py" goto unpack
if not exist "%~dp0models\ship\scene.glb" goto unpack
set "PY="
for /d %%D in ("%LOCALAPPDATA%\FresingRender\blender-*-windows-x64") do for /d %%V in ("%%D\5.*") do if exist "%%V\python\bin\python.exe" set "PY=%%V\python\bin\python.exe"
if not defined PY (
  echo.
  echo Fresing Render was not found on this PC ^(its Install.bat first^).
  echo.
  pause
  exit /b 1
)
echo.
echo The test runs by itself. Windows open and close: do not click in them and
echo let the PC be until this window says "Ready".
echo.
"%PY%" -s "%~dp0kit_run.py" %*
if exist "%~dp0results\results.html" start "" "%~dp0results\results.html"
echo.
pause
exit /b 0
:unpack
echo.
echo Please unpack the zip first: right-click the zip, Extract All..., Extract,
echo then start "Start test.bat" in the new folder.
echo.
pause
exit /b 1
