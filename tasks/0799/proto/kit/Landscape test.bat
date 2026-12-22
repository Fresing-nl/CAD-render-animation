@echo off
rem Fresing Render - study 0799: how fast is a big landscape on this PC. Double-click.
rem Uses the installed Fresing Render; writes only to the "output" folder next to this file.
setlocal EnableExtensions
title Fresing landscape test
set "KIT=%~dp0"
set "OUT=%KIT%output"
if not exist "%KIT%run.py" (
    echo Unzip the kit first: right-click the zip, Extract All..., then double-click this file in the new folder.
    pause
    exit /b 1
)
set "BLENDER="
for /d %%D in ("%LOCALAPPDATA%\FresingRender\blender-*-windows-x64") do (
    if exist "%%~fD\blender.exe" set "BLENDER=%%~fD\blender.exe"
)
if not defined BLENDER (
    echo Fresing Render is not installed on this PC: no blender.exe in "%LOCALAPPDATA%\FresingRender".
    pause
    exit /b 1
)
set "FRESING_NO_WELCOME=1"
set "FRESING_NO_USAGE=1"
set "FRESING_WORKSPACE_START=All functions"
if not exist "%OUT%\" mkdir "%OUT%"
echo.
echo Step 1 of 4: making a test machine of 11,000 parts...
"%BLENDER%" --background --app-template fresing_render --python-exit-code 3 --python "%KIT%make_model.py" -- "%OUT%" > "%OUT%\log_model.txt" 2>&1
if not exist "%OUT%\machine.blend" (
    echo The test machine could not be made. Send the file output\log_model.txt back.
    start "" explorer "%OUT%"
    pause
    exit /b 2
)
echo Step 2 of 4: 2 km, 1 million plants. A Fresing window opens and closes by itself: leave it on top.
call :case 2000 1000000 a
echo Step 3 of 4: 2 km, 100,000 plants.
call :case 2000 100000 b
echo Step 4 of 4: 260 m, 100,000 plants.
call :case 260 100000 c
"%BLENDER%" --background --factory-startup --python "%KIT%pack.py" -- "%OUT%" > "%OUT%\log_pack.txt" 2>&1
if not exist "%OUT%\results.txt" (
    echo No result was written. Send the log files in the output folder back.
    start "" explorer "%OUT%"
    pause
    exit /b 3
)
echo.
type "%OUT%\results.txt"
echo.
echo Done. Send back: output\fresing_landscape_results.zip
start "" explorer "%OUT%"
pause
exit /b 0

:case
"%BLENDER%" -p 0 0 1920 1080 --app-template fresing_render "%OUT%\machine.blend" --python "%KIT%run.py" -- "%OUT%" %1 %2 quick eevee kit > "%OUT%\log_%3.txt" 2>&1
exit /b 0
