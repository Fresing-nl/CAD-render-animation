<#
.SYNOPSIS
  Removes Fresing Render (its Blender, settings and shortcuts). Projects and renders are kept.

.DESCRIPTION
  Started by Uninstall.bat next to the installer, from Settings > Apps > Installed apps (task 0265): the entry's
  Uninstall runs the copy in the install's Tools folder with -Pause - or by the shortcut "Uninstall Fresing Render" in
  the install folder and next to Fresing Render.exe (task 0329), which runs the same command. That copy lives in the folder it removes, so it
  first starts a copy of itself in %TEMP% and waits for it. The entry in Installed apps goes last, and only when the
  folder is gone.

  -Ask (task 0339): first asks "Remove Fresing Render from this PC? ... (Y/N)" - only Y goes on; N, Esc, no answer
  (no keyboard: the end of the input) or closing the window removes nothing. The shortcut "Uninstall Fresing Render" and
  Uninstall.bat pass it. Settings > Installed apps (Windows asks there itself) and the quiet command
  (QuietUninstallString, unattended runs) do not: without -Ask it never waits for an answer.

  The Fresing assets pack (task 0358) lies in the install folder and goes with it. Files someone put into its folder
  themselves (not in the pack's own list) are asked about with -Ask: Y removes them too, anything else keeps them -
  moved to Documents\Fresing Render\Own files from Fresing Assets before anything is removed. Without -Ask (Settings,
  the quiet command) they are kept the same way, without a question. -OwnFiles keep|remove is that answer, handed to the copy in %TEMP%.
#>
param([string]$InstallDir = (Join-Path $env:LOCALAPPDATA "FresingRender"), [switch]$Pause, [switch]$FromTemp, [switch]$Ask,
      [string]$OwnFiles = "")

$InstallDir = [IO.Path]::GetFullPath($InstallDir.TrimEnd('\', '/'))
$AppsKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FresingRender"

function Finish([int]$code) {
    if ($Pause) {
        Write-Host ""
        Write-Host "Press any key to close this window..."
        try { [void][Console]::ReadKey($true) } catch { Start-Sleep -Seconds 5 }
    }
    exit $code
}

# What stays outside the folder once it is gone: Windows' graphics preference of its programs (task 0296: the installer
# and the app set it) and, last, the entry in Settings > Apps > Installed apps - only the one that belongs to this folder
function Remove-Traces {
    try {
        $GpuKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Software\Microsoft\DirectX\UserGpuPreferences", $true)
        if ($GpuKey) {
            try {
                foreach ($name in $GpuKey.GetValueNames()) {
                    if ($name.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase)) { $GpuKey.DeleteValue($name, $false) }
                }
            } finally { $GpuKey.Close() }
        }
    } catch { }
    try {
        $entry = Get-ItemProperty -LiteralPath $AppsKey -ErrorAction Stop
        $where = [string]$entry.InstallLocation
        if ($where -and ([IO.Path]::GetFullPath($where.TrimEnd('\', '/')) -ieq $InstallDir)) {
            Remove-Item -LiteralPath $AppsKey -Force -ErrorAction SilentlyContinue
        }
    } catch { }
}

# Never run from inside the folder that is removed (the temp copy would hold it too): PowerShell's folder and the
# process' own working folder (a program started from a shortcut in that folder may have been given it)
try { Set-Location -LiteralPath ([IO.Path]::GetTempPath()) } catch { }
try { [Environment]::CurrentDirectory = [IO.Path]::GetTempPath() } catch { }
if (-not (Test-Path -LiteralPath $InstallDir)) {
    # (a folder deleted by hand: its leftover entry in Installed apps goes too, so the list is right again)
    Remove-Traces
    Write-Host "Fresing Render is not installed in $InstallDir any more (the folder is gone). Nothing to remove." -ForegroundColor Yellow
    Finish 0
}
# Only an install made by Install.bat is removed (a wrong -InstallDir must never delete another folder)
if (-not (Test-Path -LiteralPath (Join-Path $InstallDir "installed.txt"))) {
    Write-Host "No Fresing Render installation found in $InstallDir (installed.txt is missing). Nothing was removed." -ForegroundColor Yellow
    Finish 1
}

# Task 0339: ask once, before anything is touched (the copy in %TEMP% below is started without -Ask)
if ($Ask -and -not $FromTemp) {
    Write-Host ""
    Write-Host "Remove Fresing Render from this PC? Your projects, renders and backups are kept. (Y/N) " -NoNewline
    $answer = ""
    try {
        if ([Console]::IsInputRedirected) {
            $line = [Console]::In.ReadLine()
            if ($line) { $answer = $line.Trim() }
        } else {
            while ($true) {
                $k = [Console]::ReadKey($true)
                if ($k.Key -eq [ConsoleKey]::Y) { $answer = "y"; break }
                if ($k.Key -eq [ConsoleKey]::N -or $k.Key -eq [ConsoleKey]::Escape) { $answer = "n"; break }
            }
        }
    } catch { $answer = "" }
    Write-Host $answer
    if ($answer -notmatch '^(y|yes)$') {
        Write-Host "Nothing was removed. Fresing Render stays installed." -ForegroundColor Yellow
        Finish 2
    }
}

# Task 0358: files someone put into the Fresing assets pack's folder (not in its pack.json's list; an unreadable
# pack.json: none) - the same rule as the installer and the app (core/assets_install.py own_files)
$PackDir = Join-Path $InstallDir "Fresing Assets"
$OldPackDir = Join-Path $InstallDir "Fresing Assets.old"     # an older pack the installer or the app kept for own files
function Own-PackFiles([string]$root) {
    if (-not (Test-Path -LiteralPath (Join-Path $root "pack.json"))) { return @() }
    $listed = @{}
    try {
        $j = Get-Content -LiteralPath (Join-Path $root "pack.json") -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($p in $j.files.PSObject.Properties) { $listed[$p.Name.Replace('\', '/')] = $true }
    } catch { return @() }
    $listed["pack.json"] = $true
    $listed["fresing_ready.json"] = $true
    $base = (Get-Item -LiteralPath $root).FullName.TrimEnd('\') + '\'
    return @(Get-ChildItem -LiteralPath $root -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object {
        $rel = $_.FullName.Substring($base.Length).Replace('\', '/')
        if (-not $listed.ContainsKey($rel)) { $rel }
    })
}
# every own file: (its folder, its path in it, where it goes under the kept folder)
function All-OwnFiles {
    foreach ($rel in @(Own-PackFiles $PackDir)) { [pscustomobject]@{ Dir = $PackDir; Rel = $rel; To = $rel } }
    foreach ($rel in @(Own-PackFiles $OldPackDir)) { [pscustomobject]@{ Dir = $OldPackDir; Rel = $rel; To = "from the older pack/$rel" } }
}
if (-not $OwnFiles) {
    $own = @(All-OwnFiles)
    $OwnFiles = "keep"
    if ($own.Count -and $Ask) {
        Write-Host ""
        Write-Host "You put $($own.Count) file(s) of your own into $PackDir (for example $($own[0].Rel))."
        Write-Host "Remove them too? Y removes them; N keeps them in Documents\Fresing Render\Own files from Fresing Assets. (Y/N) " -NoNewline
        $answer = ""
        try {
            if ([Console]::IsInputRedirected) {
                $line = [Console]::In.ReadLine()
                if ($line) { $answer = $line.Trim() }
            } else {
                while ($true) {
                    $k = [Console]::ReadKey($true)
                    if ($k.Key -eq [ConsoleKey]::Y) { $answer = "y"; break }
                    if ($k.Key -eq [ConsoleKey]::N -or $k.Key -eq [ConsoleKey]::Escape) { $answer = "n"; break }
                }
            }
        } catch { $answer = "" }
        Write-Host $answer
        if ($answer -match '^(y|yes)$') { $OwnFiles = "remove" }
    }
}

# Inside the folder it removes: run a copy from %TEMP% (a running script's folder cannot be deleted from under it)
$me = $MyInvocation.MyCommand.Path
if (-not $FromTemp -and $me -and $me.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase)) {
    $copy = Join-Path ([IO.Path]::GetTempPath()) ("Uninstall-FresingRender-" + [guid]::NewGuid().ToString("N") + ".ps1")
    Copy-Item -LiteralPath $me -Destination $copy -Force
    $argList = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $copy, "-InstallDir", $InstallDir, "-FromTemp",
                 "-OwnFiles", $OwnFiles)
    if ($Pause) { $argList += "-Pause" }
    & powershell.exe @argList
    $code = $LASTEXITCODE
    Remove-Item -LiteralPath $copy -Force -ErrorAction SilentlyContinue
    exit $code
}

Write-Host "Removing Fresing Render from $InstallDir" -ForegroundColor Cyan
Write-Host "Your projects (.blend files), renders and backups are kept."

$running = Get-Process -Name blender, blender-launcher, "Fresing Render" -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -and $_.Path.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase) }
if ($running) {
    Write-Host "Fresing Render is still open. Close it first, then run Uninstall again." -ForegroundColor Yellow
    Finish 1
}

# task 0358: own files in the assets pack's folder are kept unless the answer was Y - copied to Documents (and each copy
# checked) BEFORE anything is removed; a copy that fails stops here with nothing removed
if ($OwnFiles -ne "remove") {
    $own = @(All-OwnFiles)
    if ($own.Count) {
        $docs = [Environment]::GetFolderPath("MyDocuments")
        $keepDir = Join-Path (Join-Path $docs "Fresing Render") "Own files from Fresing Assets"
        if (Test-Path -LiteralPath $keepDir) { $keepDir = "$keepDir $(Get-Date -Format 'yyyy-MM-dd HHmmss')" }
        try {
            foreach ($f in $own) {
                $to = Join-Path $keepDir ($f.To.Replace('/', '\'))
                New-Item -ItemType Directory -Force -Path (Split-Path -Parent $to) -ErrorAction Stop | Out-Null
                Copy-Item -LiteralPath (Join-Path $f.Dir ($f.Rel.Replace('/', '\'))) -Destination $to -Force -ErrorAction Stop
                if (-not (Test-Path -LiteralPath $to)) { throw "$($f.Rel) was not copied" }
            }
            Write-Host "Your own files from the Fresing assets folder were kept: $keepDir"
        } catch {
            Write-Host "Your own files in $PackDir could not be copied to Documents ($($_.Exception.Message)): nothing was removed. Copy them out by hand, then run Uninstall again." -ForegroundColor Yellow
            Finish 1
        }
    }
}

$Desktop = [Environment]::GetFolderPath("Desktop")
$Programs = [Environment]::GetFolderPath("Programs")
# task 0212: "Fresing Render" on the Desktop and in the Start menu (the Tools folder goes with the install folder),
# and what installs before 0212 made: two more on the Desktop and the Start-menu folder "Fresing Render"
foreach ($n in @("Fresing Render.lnk", "Fresing Render - PC check.lnk", "Fresing Render - PC check (heavy).lnk")) {
    Remove-Item -LiteralPath (Join-Path $Desktop $n) -Force -ErrorAction SilentlyContinue
}
Remove-Item -LiteralPath (Join-Path $Programs "Fresing Render.lnk") -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath (Join-Path $Programs "Fresing Render") -Recurse -Force -ErrorAction SilentlyContinue
# task 0217: the app's own folder in the Toolbox folder (only that one; never through a link or junction)
$ToolboxHome = if ($env:TOOLBOX_HOME) { $env:TOOLBOX_HOME } elseif ($env:USERPROFILE) { Join-Path $env:USERPROFILE "Toolbox" } else { "" }
if ($ToolboxHome -and [IO.Path]::IsPathRooted($ToolboxHome)) {
    $ToolboxMine = Join-Path (Join-Path $ToolboxHome "tools") "nl.fresing.render"
    $linked = $false
    foreach ($p in @($ToolboxHome, (Join-Path $ToolboxHome "tools"), $ToolboxMine)) {
        $item = Get-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue
        if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { $linked = $true }
    }
    if ((Test-Path -LiteralPath $ToolboxMine -PathType Container) -and -not $linked) {
        try {
            # links and junctions inside go first, one by one and deepest first, as links only (never followed)
            Get-ChildItem -LiteralPath $ToolboxMine -Recurse -Force -Attributes ReparsePoint -ErrorAction SilentlyContinue |
                Sort-Object { $_.FullName.Length } -Descending | ForEach-Object {
                    if ($_.PSIsContainer) { [IO.Directory]::Delete($_.FullName) } else { [IO.File]::Delete($_.FullName) }
                }
            # task 0437 (toolbox format 0.2, 7.4): each job folder's job.json first - a folder left half deleted is then
            # no job; a job.json that cannot go now stops here, and every job stays whole
            $ToolboxInbox = Join-Path $ToolboxMine "inbox"
            if (Test-Path -LiteralPath $ToolboxInbox -PathType Container) {
                Get-ChildItem -LiteralPath $ToolboxInbox -Directory -Force -ErrorAction SilentlyContinue | ForEach-Object {
                    $jobFile = Join-Path $_.FullName "job.json"
                    $it = Get-Item -LiteralPath $jobFile -Force -ErrorAction SilentlyContinue
                    if ($it -and -not $it.PSIsContainer -and -not ($it.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                        [IO.File]::Delete($jobFile)
                    }
                }
            }
            [IO.Directory]::Delete($ToolboxMine, $true)
        } catch {
            Write-Host "   (Fresing Render's part of the Toolbox folder could not be removed - in use or read-only: delete $ToolboxMine by hand)"
        }
    }
}
# task 0329: Explorer or a virus scan may hold a file a moment longer (the shortcut that started this): a few tries
for ($try = 0; $try -lt 4 -and (Test-Path -LiteralPath $InstallDir); $try++) {
    if ($try) { Start-Sleep -Seconds 1 }
    Remove-Item -LiteralPath $InstallDir -Recurse -Force -ErrorAction SilentlyContinue
}
if (Test-Path -LiteralPath $InstallDir) {
    # the uninstaller itself may be gone by now: put it back, so Uninstall in Settings still works for the second try,
    # and installed.txt with it (task 0329: without it the second try refuses the folder)
    if ($FromTemp -and $me) {
        $back = Join-Path $InstallDir "Tools"
        try { New-Item -ItemType Directory -Force -Path $back | Out-Null; Copy-Item -LiteralPath $me -Destination (Join-Path $back "Uninstall-FresingRender.ps1") -Force } catch { }
    }
    $marker = Join-Path $InstallDir "installed.txt"
    if (-not (Test-Path -LiteralPath $marker)) {
        try { Set-Content -LiteralPath $marker -Value "Fresing Render (partly removed: run Uninstall again)" } catch { }
    }
    Write-Host "Some files in $InstallDir could not be removed (in use?). Restart the PC and run Uninstall again." -ForegroundColor Yellow
    Finish 1
}
Remove-Traces
Write-Host "Fresing Render removed. Your .blend projects and renders were not touched." -ForegroundColor Green
Finish 0
