<#
.SYNOPSIS
  Removes Fresing Render (its Blender, settings and shortcuts). Projects and renders are kept, also those that somebody
  saved inside the install folder (task 0943).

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

  Only what the installer, Blender and the app put into the install folder goes (task 0943). Anything else - a project
  saved there - stays where it is, the folder with it, and one line says what stayed.

  The Fresing assets pack (task 0358) lies in the install folder and goes with it. Files someone put into its folder
  themselves (not in the pack's own list; a list that cannot be read: every file) are asked about with -Ask: Y removes them too, anything else keeps them -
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

# ==== whose file is it (task 0943) ==== the same lines stand in Install- and Uninstall-FresingRender.ps1 (a test compares)
# Only what the installer, Blender and the app put into the install folder is ever removed; every other file is the
# user's. Paths inside a folder are written with forward slashes. A link or junction is never entered, a folder that
# cannot be read is never taken for empty.
$ProjectKinds = '\.(blend\d*|stp|step|stpz)$'
$WorkKinds = '\.(blend\d*|stp|step|stpz|igs|iges|sat|x_t|ipt|iam|idw|ipj|f3d|sld\w+|dwg|dxf|stl|obj|fbx|glb|gltf|usd\w?|abc|mp4|mov|avi|mkv|webm|mp3|wav|png|jpe?g|tiff?|exr|hdr|bmp|webp|psd|svg|gif|pdf|docx?|xlsx?|pptx?|csv|nc|tap|gcode|zip|7z|rar|frsetup|lnk|url)$'

function Full-Path([string]$root, [string]$rel) {
    if (-not $rel) { return $root }
    return [IO.Path]::Combine($root, $rel.Replace('/', [string][IO.Path]::DirectorySeparatorChar))
}

function Is-There([string]$path) { return ([IO.File]::Exists($path) -or [IO.Directory]::Exists($path)) }

# Files, Folders, Links (to folders) and Unread (folders that cannot be read) under $root
function Walk-Folder([string]$root) {
    $w = @{}
    foreach ($k in "Files", "Folders", "Links", "Unread") { $w[$k] = New-Object 'System.Collections.Generic.List[string]' }
    $todo = New-Object 'System.Collections.Generic.Stack[string]'
    if ([IO.Directory]::Exists($root)) { $todo.Push("") }
    while ($todo.Count -gt 0) {
        $at = $todo.Pop()
        $items = $null
        try { $items = (New-Object IO.DirectoryInfo -ArgumentList (Full-Path $root $at)).GetFileSystemInfos() } catch { }
        if ($null -eq $items) { $w.Unread.Add($at); continue }
        foreach ($i in $items) {
            $rel = if ($at) { $at + "/" + $i.Name } else { $i.Name }
            if ($i -isnot [IO.DirectoryInfo]) { $w.Files.Add($rel); continue }
            $link = ($i.Attributes -band [IO.FileAttributes]::ReparsePoint) -and (@("Junction", "SymbolicLink") -contains [string]$i.LinkType)
            if ($link) { $w.Links.Add($rel) } else { $w.Folders.Add($rel); $todo.Push($rel) }
        }
    }
    return $w
}

# Deletes these files of $root; answers with those that could not go
function Remove-Files([string]$root, $rels) {
    foreach ($rel in $rels) {
        $f = Full-Path $root $rel
        try {
            if ([IO.File]::GetAttributes($f) -band [IO.FileAttributes]::ReadOnly) { [IO.File]::SetAttributes($f, [IO.FileAttributes]::Normal) }
            [IO.File]::Delete($f)
        } catch { if ([IO.File]::Exists($f)) { $rel } }
    }
}

# Removes the folders of $root that hold nothing any more, and $root itself when it is empty
function Remove-EmptyFolders([string]$root) {
    $folders = @((Walk-Folder $root).Folders | Sort-Object -Property Length -Descending) + @("")
    foreach ($rel in $folders) {
        $d = Full-Path $root $rel
        try {
            if ([IO.Directory]::GetFileSystemEntries($d).Length -eq 0) {
                (New-Object IO.DirectoryInfo -ArgumentList $d).Attributes = [IO.FileAttributes]::Directory
                [IO.Directory]::Delete($d)
            }
        } catch { }
    }
}

# The files a Blender zip put into its folder: "<folder>.files.txt" beside it, written when it was unpacked. $null: an
# install from before that list - then a file is told by its place and its kind
function Blender-List([string]$installDir, [string]$name) {
    $f = Full-Path $installDir (($name -replace '\.old\d*$', '') + ".files.txt")
    if (-not [IO.File]::Exists($f)) { return $null }
    $names = @{}
    try { foreach ($line in [IO.File]::ReadAllLines($f)) { if ($line) { $names[$line] = $true } } } catch { return $null }
    if ($names.Count -eq 0) { return $null }
    return $names
}

# Is this Blender folder the app's own (never a Blender the user put beside it)?
function Is-OurBlender([string]$installDir, [string]$name) {
    if (Is-There (Full-Path $installDir (($name -replace '\.old\d*$', '') + ".files.txt"))) { return $true }
    $dir = Full-Path $installDir $name
    foreach ($f in "Fresing Render.exe", "fresing-render-exe.json", "Uninstall Fresing Render.lnk") { if ([IO.File]::Exists((Full-Path $dir $f))) { return $true } }
    foreach ($r in "user_default", "fresing") {
        if (Is-There (Full-Path $dir "portable/extensions/$r/fresing_render")) { return $true }
    }
    return $false
}

# $rel: a path in Blender's folder, not under portable/
function Is-BlenderFile([string]$rel, $list) {
    if ($rel -match '^(Fresing Render(\.new|\.old)?\.exe|Fresing Render console\.log|fresing-render-exe\.json|Uninstall Fresing Render\.lnk)$') { return $true }
    if ($rel -match '(^|/)(__pycache__/[^/]+\.pyc(\.\d+)?|desktop\.ini|Thumbs\.db)$') { return $true }
    if ($null -ne $list) { return $list.ContainsKey($rel) }
    if ($rel -notmatch '/') { return ($rel -match '^((blender[^/]*|BlendThumb)\.(exe|dll|lib|pdb|cmd)|[^/]+\.dll|copyright\.txt|readme\.html|oculus\.json)$') }
    if ($rel -notmatch '^(\d+\.\d+|license|blender\.crt|blender\.shared)/') { return $false }
    if ($rel -match $ProjectKinds) { return ($rel -match '^\d+\.\d+/(datafiles/assets|scripts/startup/bl_app_templates_system)/') }
    if ($rel -match $WorkKinds) { return ($rel -match '^(\d+\.\d+/(datafiles|python|scripts)|blender\.shared)/') }
    return $true
}

function Same-File([string]$a, [string]$b) {
    try {
        if (-not ([IO.File]::Exists($a) -and [IO.File]::Exists($b))) { return $false }
        if ((New-Object IO.FileInfo -ArgumentList $a).Length -ne (New-Object IO.FileInfo -ArgumentList $b).Length) { return $false }
        return ((Get-FileHash -Algorithm SHA256 -LiteralPath $a -ErrorAction Stop).Hash -eq (Get-FileHash -Algorithm SHA256 -LiteralPath $b -ErrorAction Stop).Hash)
    } catch { return $false }
}

# Copies a file under the name $to (made whole beside it first, compared, then renamed: a stop leaves no half file).
# A virus scan may hold a fresh file for a moment: a few tries, but not on a full disk (112)
function Copy-Whole([string]$from, [string]$to) {
    $part = "$to.fresing-part"
    for ($try = 1; ; $try++) {
        try {
            [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
            if ([IO.File]::Exists($part)) { [IO.File]::SetAttributes($part, [IO.FileAttributes]::Normal) }
            [IO.File]::Copy($from, $part, $true)
            if (-not (Same-File $from $part)) { throw "$from was not copied whole" }
            [IO.File]::Move($part, $to)
            return
        } catch {
            if ($try -ge 5 -or ($_.Exception.GetBaseException().HResult -band 0xFFFF) -eq 112) {
                try { if ([IO.File]::Exists($part)) { [IO.File]::SetAttributes($part, [IO.FileAttributes]::Normal); [IO.File]::Delete($part) } } catch { }
                throw
            }
            Start-Sleep -Milliseconds 300
        }
    }
}

# The files the assets pack in $root lists; $null when its pack.json is missing or cannot be read
function Pack-List([string]$root) {
    try {
        $j = [IO.File]::ReadAllText((Full-Path $root "pack.json")) | ConvertFrom-Json -ErrorAction Stop
        if ($null -eq $j -or $j.files -isnot [System.Management.Automation.PSCustomObject]) { return $null }
        $listed = @{}
        foreach ($p in $j.files.PSObject.Properties) { $listed[$p.Name.Replace('\', '/')] = $p.Value }
        return $listed
    } catch { return $null }
}

# Files a user put into the pack folder: not in its pack.json's list, or changed (another size or SHA-256 than the list
# says). No list to read: every file counts as the user's (what the new pack has too is not copied again). The same rule
# as the app (core/assets_install.py own_files).
function Own-PackFiles([string]$root) {
    $listed = Pack-List $root
    foreach ($rel in (Walk-Folder $root).Files) {
        if ($rel -match '^(pack\.json|fresing_ready\.json)$' -or $rel -like "*.fresing-part") { continue }
        if ($null -eq $listed -or -not $listed.ContainsKey($rel)) { $rel; continue }
        $is = $listed[$rel]
        if (-not $is.sha256) { continue }
        $f = Full-Path $root $rel
        try {
            if ((New-Object IO.FileInfo -ArgumentList $f).Length -ne [long]$is.bytes -or
                (Get-FileHash -Algorithm SHA256 -LiteralPath $f -ErrorAction Stop).Hash -ne [string]$is.sha256) { $rel }
        } catch { $rel }
    }
}

# The same for a pack that waits to be put in place ("Fresing Assets.new"): a file of it that is damaged is not the user's,
# so its names decide; no list to read: the files the pack in use ($cur) has none of
function Own-WaitingFiles([string]$new, [string]$cur) {
    $listed = Pack-List $new
    foreach ($rel in (Walk-Folder $new).Files) {
        if ($rel -match '^(pack\.json|fresing_ready\.json)$' -or $rel -like "*.fresing-part") { continue }
        if ($null -ne $listed) { if (-not $listed.ContainsKey($rel)) { $rel } }
        elseif (-not (Is-There (Full-Path $cur $rel))) { $rel }
    }
}
# ==== end of whose file is it ====

# Task 0358: files someone put into the Fresing assets pack's folder (Own-PackFiles above)
$PackDir = Join-Path $InstallDir "Fresing Assets"
$OldPackDir = Join-Path $InstallDir "Fresing Assets.old"     # an older pack the installer or the app kept for own files
$NewPackDir = Join-Path $InstallDir "Fresing Assets.new"     # a newer one that waits for the app's next start
# every own file: (its folder, its path in it, where it goes under the kept folder)
function All-OwnFiles {
    foreach ($rel in @(Own-PackFiles $PackDir)) { [pscustomobject]@{ Dir = $PackDir; Rel = $rel; To = $rel } }
    foreach ($rel in @(Own-PackFiles $OldPackDir)) { [pscustomobject]@{ Dir = $OldPackDir; Rel = $rel; To = "from the older pack/$rel" } }
    foreach ($rel in @(Own-WaitingFiles $NewPackDir $PackDir)) { [pscustomobject]@{ Dir = $NewPackDir; Rel = $rel; To = "from the waiting pack/$rel" } }
}
if (-not $OwnFiles) {
    $own = @(All-OwnFiles)
    $OwnFiles = "keep"
    if ($own.Count -and $Ask) {
        Write-Host ""
        if ($null -eq (Pack-List $own[0].Dir)) {
            Write-Host "The list of the Fresing assets pack cannot be read, so your own files in $($own[0].Dir) cannot be told from the pack's ($($own.Count) file(s))."
        } else {
            Write-Host "You put $($own.Count) file(s) of your own into $($own[0].Dir) (for example $($own[0].Rel))."
        }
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
Write-Host "Your projects (.blend files), renders and backups are kept, also those in this folder."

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
        $keepDir = ""
        try {
            $docs = [Environment]::GetFolderPath("MyDocuments")
            if (-not $docs) { throw "Windows names no Documents folder" }
            $keepBase = Join-Path (Join-Path $docs "Fresing Render") "Own files from Fresing Assets"
            $keepTo = $keepBase
            for ($n = 1; Is-There $keepTo; $n++) { $keepTo = "$keepBase $(Get-Date -Format 'yyyy-MM-dd HHmmss')$(if ($n -gt 1) { " $n" })" }
            $keepDir = $keepTo
            foreach ($f in $own) { Copy-Whole (Full-Path $f.Dir $f.Rel) (Full-Path $keepDir $f.To) }
            Write-Host "Your own files from the Fresing assets folder were kept: $keepDir"
        } catch {
            $why = $_.Exception.Message
            # (the folder this run made: the next try starts afresh; every file in it is still where it was)
            if ($keepDir) { Remove-Item -LiteralPath $keepDir -Recurse -Force -ErrorAction SilentlyContinue }
            Write-Host "Your own files in $PackDir could not be copied to Documents (${why}): nothing was removed. Copy them out by hand, then run Uninstall again." -ForegroundColor Yellow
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
$OldMenu = Join-Path $Programs "Fresing Render"
Get-ChildItem -LiteralPath $OldMenu -Filter "Fresing Render*.lnk" -Force -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue
if ((Test-Path -LiteralPath $OldMenu) -and -not (Get-ChildItem -LiteralPath $OldMenu -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne "desktop.ini" })) {
    Remove-Item -LiteralPath $OldMenu -Recurse -Force -ErrorAction SilentlyContinue      # (somebody else's shortcut in it: it stays)
}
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
# Task 0943: what the installer, Blender and the app put into the install folder - everything else is the user's.
# Asked once per Blender folder: is it the app's own, and which files its zip held
$Blenders = @{}
foreach ($d in @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force -ErrorAction SilentlyContinue)) {
    if ($d.Name -match '^blender-[\d.]+-windows-x64(\.old\d*)?$' -and (Is-OurBlender $InstallDir $d.Name)) {
        $Blenders[$d.Name] = @{ List = (Blender-List $InstallDir $d.Name) }
    }
}
$ToolFiles = '^(Self test|PC check \((quick|full|heavy|stress)\)|Safe start|User guide)\.lnk$|^Uninstall-FresingRender\.ps1(\.new)?$'
$TopFiles = '^(installed\.txt|set_prefs\.py|set_shortcuts\.py|selftest_launcher\.py|fresing-render\.ico(\.[\d.]+\.new)?|Uninstall Fresing Render\.lnk|blender-[\d.]+-windows-x64\.(zip(\.part)?|files\.txt(\.new)?)|FresingAssets-[\d.]+\.zip(\.part)?|BIT[0-9A-F]+\.tmp)$'
# (the portable folder: Blender's and the app's settings; $rel is the path in it)
function Is-SettingsFile([string]$rel) {
    if ($rel -match '^cache/') { return ($rel -notmatch $ProjectKinds) }                    # Cycles' kernels
    if ($rel -match '^config/((startup|userpref)\.blend\d*|bookmarks\.txt|recent-files\.txt|recent-searches\.txt|platform_support\.txt|stale-pending)$') { return $true }
    if ($rel -match '^config/fresing_render/') { return ($rel -notmatch $WorkKinds -or $rel -match '^config/fresing_render/(startup|userpref)\.blend\d*$') }
    if ($rel -match '^config/\.?fresing_[^/]+$') { return ($rel -notmatch $WorkKinds) }
    if ($rel -match '^config/fresing_[^/]+/') { return $true }
    if ($rel -match '^datafiles/(fresing_render|studiolights)/') { return $true }
    if ($rel -match '^scripts/(presets|startup/bl_app_templates_user/fresing_render)/') { return ($rel -notmatch $ProjectKinds) }
    if ($rel -match '^extensions/[^/]+/fresing_render/') { return ($rel -notmatch $ProjectKinds -or $rel -match '^extensions/[^/]+/fresing_render/data/') }
    if ($rel -match '^extensions/[^/]+/[^/]+/') { return $true }                            # other extensions
    if ($rel -match '^extensions/') { return ($rel -notmatch $WorkKinds) }
    return $false
}
# (the folders in the install folder that the installer and the app made)
function Is-OurTop([string]$top) {
    return ($top -match '^(Tools|licenses|_unpack|_assets_unpack|Fresing Assets(\.old|\.new|\.part[^/]*)?)$' -or $Blenders.ContainsKey($top))
}
function Is-OurFile([string]$rel) {
    if ($rel -notmatch '/') { return ($rel -match $TopFiles -or $rel -match '^(desktop\.ini|Thumbs\.db)$') }
    $top, $rest = $rel.Split([char[]]'/', 2)
    if ($rest -match '(^|/)(desktop\.ini|Thumbs\.db)$') { return (Is-OurTop $top) }           # Explorer's own
    if ($top -eq "Tools") { return ($rest -match $ToolFiles) }
    if ($top -eq "licenses") { return ($rest -match '^(LICENSE|THIRD-PARTY-NOTICES\.md|COMPANY-USE\.md|third-party/[\w.+-]+\.(txt|md))$') }
    # the assets pack: files of the user's own in it were kept or given up above; the rest is unpacking or waiting
    if ($top -match '^(Fresing Assets(\.old|\.new|\.part[^/]*)?|_assets_unpack)$') { return $true }
    $list = $null
    if ($top -eq "_unpack") {
        if ($rest -notmatch '^blender-[\d.]+-windows-x64/') { return $false }
        $top, $rest = $rest.Split([char[]]'/', 2)
        $list = Blender-UnpackList $top
    } elseif ($Blenders.ContainsKey($top)) { $list = $Blenders[$top].List } else { return $false }
    if ($rest -match '^portable/') { return (Is-SettingsFile $rest.Substring(9)) }
    return (Is-BlenderFile $rest $list)
}
$UnpackLists = @{}
function Blender-UnpackList([string]$name) {
    if (-not $UnpackLists.ContainsKey($name)) { $UnpackLists[$name] = @{ List = (Blender-List $InstallDir $name) } }
    return $UnpackLists[$name].List
}

# task 0329: Explorer or a virus scan may hold a file a moment longer (the shortcut that started this): a few tries.
# What a second Uninstall needs to know the folder again goes last, and only when everything else is gone: installed.txt
# (without it the folder is refused) as the very last one.
$LastFiles = '^(Fresing Assets(\.old|\.new)?/pack\.json|Tools/Uninstall-FresingRender\.ps1|blender-[^/]+\.files\.txt|blender-[^/]+/(Fresing Render\.exe|fresing-render-exe\.json|Uninstall Fresing Render\.lnk|portable/extensions/[^/]+/fresing_render/blender_manifest\.toml))$'
# what is there and is not the app's: files, links, folders that cannot be read, empty folders
function Users-Rest {
    $left = Walk-Folder $InstallDir
    $filled = @{}
    foreach ($k in "Files", "Folders", "Links", "Unread") {
        foreach ($rel in $left[$k]) { if ($rel.Contains("/")) { $filled[$rel.Substring(0, $rel.LastIndexOf("/"))] = $true } }
    }
    foreach ($rel in $left.Files) { if (-not (Is-OurFile $rel)) { $rel } }
    $left.Links
    foreach ($rel in $left.Unread) { if ($rel) { $rel } }
    foreach ($rel in $left.Folders) {
        if (-not $filled.ContainsKey($rel) -and -not $left.Unread.Contains($rel) -and -not (Is-OurTop $rel.Split([char[]]'/', 2)[0])) { $rel }
    }
}
$held = @()
for ($try = 0; $try -lt 4 -and (Test-Path -LiteralPath $InstallDir); $try++) {
    if ($try) { Start-Sleep -Seconds 1 }
    $ours = @((Walk-Folder $InstallDir).Files | Where-Object { Is-OurFile $_ })
    $held = @(Remove-Files $InstallDir @($ours | Where-Object { $_ -notmatch $LastFiles -and $_ -ne "installed.txt" }))
    if (-not $held.Count) { $held = @(Remove-Files $InstallDir @($ours | Where-Object { $_ -match $LastFiles })) }
    if (-not $held.Count) { $held = @(Remove-Files $InstallDir @($ours | Where-Object { $_ -eq "installed.txt" })) }
    foreach ($d in @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force -ErrorAction SilentlyContinue)) {
        if ((Is-OurTop $d.Name) -and -not ($d.Attributes -band [IO.FileAttributes]::ReparsePoint)) { Remove-EmptyFolders $d.FullName }
    }
    try { if ([IO.Directory]::GetFileSystemEntries($InstallDir).Length -eq 0) { [IO.Directory]::Delete($InstallDir) } } catch { }
    if (-not $held.Count -and @(Users-Rest).Count) { break }                                # the user's: they stay
}
$stay = @()
if (Test-Path -LiteralPath $InstallDir) { $stay = @(Users-Rest) }
if ($stay.Count) {
    Write-Host "$($stay.Count) file(s) or folder(s) that Fresing Render did not put there stay in $InstallDir (for example $($stay[0]))."
}
if ($held.Count -or (-not $stay.Count -and (Test-Path -LiteralPath $InstallDir))) {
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
