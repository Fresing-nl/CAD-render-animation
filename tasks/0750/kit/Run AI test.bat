@echo off
rem Fresing AI test kit (study 0750): three AI models on this PC drive Fresing Render's AI tools.
rem Nothing leaves this PC. Close this window to stop; start it again to go on where it stopped.
setlocal
cd /d "%~dp0"
title Fresing AI test
set "OL=ollama"
where ollama >nul 2>nul || set "OL=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if not exist "%OL%" if not "%OL%"=="ollama" (
  echo.
  echo Ollama is not installed yet. Install it from https://ollama.com/download first, then start this again.
  echo.
  pause
  exit /b 1
)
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
echo Step 1 of 2: downloading the three AI models ^(about 48 GB, only the first time^) ...
echo.
"%OL%" pull qwen3.8:27b || goto failed
"%OL%" pull gpt-oss:20b || goto failed
"%OL%" pull mistral-small3.2:24b || goto failed
echo.
echo Step 2 of 2: the test ^(30 requests x 3 models, about 1 to 3 hours^). You can use the PC meanwhile,
echo but do not render in Fresing Render until it is done.
echo.
"%BL%" --background --factory-startup --python "%~dp0kit_run.py" -- "%~dp0results"
if exist "%~dp0results\results.html" start "" "%~dp0results\results.html"
echo.
echo Done. results.html is open: copy its grey block into the chat.
pause
exit /b 0
:failed
echo.
echo A model did not download. Check the internet connection and that Ollama runs ^(its icon by the clock^),
echo then start this again ^(downloads go on where they stopped^).
pause
exit /b 1
