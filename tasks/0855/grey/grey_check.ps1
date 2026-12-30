# Fresing Render, task 0855c: the grey CAD colours check. Reads one model, writes numbers only, changes nothing.
$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path

# ---- where Fresing Render is installed ----
$dirs = @()
try { $dirs += (Get-ItemProperty -LiteralPath "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FresingRender").InstallLocation } catch { }
$dirs += (Join-Path $env:LOCALAPPDATA "FresingRender")
$Blender = $null
foreach ($d in $dirs) {
    if ($d -and (Test-Path -LiteralPath $d)) {
        $hit = Get-ChildItem -LiteralPath $d -Directory -Filter "blender-*" | Where-Object { $_.Name -match "^blender-[\d.]+-windows-x64$" } | Sort-Object Name -Descending |
            ForEach-Object { Join-Path $_.FullName "blender.exe" } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if ($hit) { $Blender = $hit; break }
    }
}
if (-not $Blender) {
    Write-Host "Fresing Render was not found on this PC. Install it first, then try again." -ForegroundColor Yellow
    exit 1
}

# ---- which model ----
Add-Type -AssemblyName System.Windows.Forms
Write-Host "Pick the model to look at: a saved project (.blend) or a STEP file."
$pick = New-Object System.Windows.Forms.OpenFileDialog
$pick.Title = "Grey check: pick a saved project or a STEP file"
$pick.Filter = "Project or STEP file (*.blend;*.step;*.stp)|*.blend;*.step;*.stp"
$front = New-Object System.Windows.Forms.Form -Property @{ TopMost = $true }
if ($pick.ShowDialog($front) -ne [System.Windows.Forms.DialogResult]::OK) {
    Write-Host "Nothing picked. Nothing was done."
    exit 1
}

# ---- measure ----
$Out = Join-Path $Here "grey_check_numbers.txt"
if (Test-Path -LiteralPath $Out) { Remove-Item -LiteralPath $Out -Force }
Write-Host ""
Write-Host "Reading the model. A big STEP file takes as long as an import in the app. Please wait..."
$ErrorActionPreference = "Continue"
$Screen = Join-Path $env:TEMP "fresing_grey_check_screen.txt"
& $Blender --background --app-template fresing_render --python-exit-code 1 --python (Join-Path $Here "grey_check.py") -- --file $pick.FileName --out $Out 2>&1 |
    ForEach-Object { "$_" } | Set-Content -LiteralPath $Screen
$code = $LASTEXITCODE
if ($code -ne 0 -or -not (Test-Path -LiteralPath $Out)) {
    Write-Host ""
    Write-Host "It did not work. The last lines of what happened:" -ForegroundColor Yellow
    Get-Content -LiteralPath $Screen -Tail 15
    Remove-Item -LiteralPath $Screen -Force -ErrorAction SilentlyContinue
    Write-Host ""
    Write-Host "Send a picture of this window (it may show names from your file or folders - cover them if you like)."
    exit 1
}

Remove-Item -LiteralPath $Screen -Force -ErrorAction SilentlyContinue

# ---- show what he would send ----
Write-Host ""
Write-Host "Done. The numbers are in this file, and it now opens so you can read all of it before you send it:" -ForegroundColor Green
Write-Host "  $Out"
Write-Host ""
Write-Host "It holds numbers about the grey parts only: how many, how light, what shape, what material family,"
Write-Host "and which look the app gave them. No part name, no file name, no folder, no person, no picture."
Start-Process notepad.exe -ArgumentList ('"' + $Out + '"')
