@echo off
rem Task 0775 fallback: only when Claude Desktop will not install the extension (.mcpb).
setlocal
set "PY="
for /d %%D in ("%LOCALAPPDATA%\FresingRender\blender-*-windows-x64") do for /d %%P in ("%%D\*") do if exist "%%P\python\bin\python.exe" set "PY=%%P\python\bin\python.exe"
if not defined PY (
  echo Fresing Render's Python was not found.
  pause
  exit /b 1
)
echo.
echo Copy everything between the lines into Claude Desktop's config file
echo ^(Claude Desktop: Settings - Developer - Edit Config^), save it and quit and restart Claude Desktop.
echo ------------------------------------------------------------------
"%PY%" "%~dp0show_config.py"
echo ------------------------------------------------------------------
pause
