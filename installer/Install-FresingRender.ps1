<#
.SYNOPSIS
  Installs Fresing Render: a pinned, portable Blender + the Fresing Render extension,
  the app layout, and shortcuts. No admin rights needed.

.DESCRIPTION
  Run "Install.bat" (double-click) next to this script. It:
    1. downloads Blender (pinned version) from download.blender.org, or uses a Blender zip
       placed next to this script, and checks its SHA-256 checksum
    2. unpacks it to %LOCALAPPDATA%\FresingRender in portable mode (separate from any
       other Blender on this PC); settings of an earlier version are carried over
    3. installs the Fresing Render extension from the zip next to this script
    4. installs the app layout (application template) and sets a few preferences, among them
       Blender's online access: the app looks for updates on GitHub at start-up and installs
       them with one click (Update now); see docs/UPDATES.md
    5. puts the Fresing assets pack (Fresing's own looks) beside the app: the version this app was tested with
     (assets_pin.json next to this script), from a FresingAssets-<version>.zip placed next to this script, or
     downloaded from GitHub and checked by its SHA-256 checksum (task 0358). Fresing Render works without it: when
     the pack cannot be had, the install goes on and the app offers it in Fresing Settings > Updates
  6. creates the "Fresing Render" shortcut on the Desktop and in the Start menu (the only ones, task 0212) and,
       in the Tools folder of the install folder, "Self test", "PC check (quick)" / "(full)" / "(heavy)" / "(stress)",
       "Safe start" and "User guide"; an older install's extra shortcuts are removed

  Running it again repairs or upgrades an installation; projects and renders are not touched, also those that somebody
  saved inside the install folder, and the settings are never only in a folder that the next run clears (task 0943).

.PARAMETER InstallDir
  Where to install. Default: %LOCALAPPDATA%\FresingRender

.PARAMETER UpdateUrl
  Optional: another update address for the app (an index.json made by tools/build_release.py),
  e.g. file://SERVER/share/fresing/index.json. Without it the app uses GitHub (the newest release
  of github.com/Fresing-nl/CAD-render-animation); an address set earlier is kept.
  "-UpdateUrl default" goes back to GitHub. A plain network path works too:
  \\SERVER\share\fresing\index.json

.PARAMETER AccessToken
  No longer used (updates come from the public GitHub releases); accepted so old command lines still run.
#>
[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "FresingRender"),
    [string]$UpdateUrl = "",
    [string]$AccessToken = ""
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # Invoke-WebRequest is very slow with its progress bar
if ($AccessToken) { Write-Host "Note: -AccessToken is no longer used and is ignored." -ForegroundColor Yellow }
# Full path without a trailing slash, so folder comparisons below are reliable.
$InstallDir = [IO.Path]::GetFullPath($InstallDir.TrimEnd('\', '/'))

# ---- pinned Blender -----------------------------------------------------------
$BlenderVersion = "5.2.3"
$BlenderSeries  = "5.2"
$BlenderZipName = "blender-$BlenderVersion-windows-x64.zip"
$BlenderUrl     = "https://download.blender.org/release/Blender$BlenderSeries/$BlenderZipName"
# from https://download.blender.org/release/Blender5.2/blender-5.2.3.sha256
$BlenderSha256  = "723f08a4401502561eb763cdeacf8745b31e5f3f154d287d3830d97cf75dc2fb"

$Here = Split-Path -Parent $MyInvocation.MyCommand.Path

# The licence in one line, first (task 0206). Fresing Render is free software under the GPL, which asks for no "I agree".
$LicenceFile = Join-Path $Here "LICENSE"
$ShownVersion = ""
$zipFirst = Get-ChildItem -LiteralPath $Here -Filter "fresing_render-*.zip" -ErrorAction SilentlyContinue | Select-Object -Last 1
if ($zipFirst -and $zipFirst.Name -match '^fresing_render-(\d+(\.\d+)*)') { $ShownVersion = $Matches[1] }
Write-Host "Fresing Render $ShownVersion - GPL-3.0-or-later, no warranty. Licence: $LicenceFile" -ForegroundColor Cyan

# Older Windows 10 PowerShell may default to TLS 1.0; download.blender.org needs TLS 1.2+.
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
# Company proxies: use the Windows login.
try { [Net.WebRequest]::DefaultWebProxy.Credentials = [Net.CredentialCache]::DefaultNetworkCredentials } catch { }

function Step($text) { Write-Host ""; Write-Host "==> $text" -ForegroundColor Cyan }

# Virus scanners briefly lock freshly unpacked files: retry moves/deletes for a few seconds.
function Retry([scriptblock]$Action, [string]$What) {
    for ($i = 1; $i -le 15; $i++) {
        try { & $Action; return } catch {
            if ($i -eq 15) {
                throw "$What failed: $($_.Exception.Message) Close Explorer windows on the install folder and run the installer again."
            }
            Start-Sleep -Seconds 1
        }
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

# Renames a folder on the same drive: it is whole at the old place or whole at the new one, never half. (Move-Item would
# put it INTO a folder that has the new name already.) CI only (task 0943): FRESING_INSTALL_STOP_AFTER=<n> ends the
# installer hard right after its n-th move, as a power cut would.
$script:Moves = 0
function Move-Folder([string]$from, [string]$to) {
    [IO.Directory]::Move($from, $to)
    $script:Moves++
    if ($env:FRESING_INSTALL_STOP_AFTER -and $script:Moves -ge [int]$env:FRESING_INSTALL_STOP_AFTER) {
        Write-Host "   (stopped after move $($script:Moves): $to)"
        [Environment]::Exit(99)
    }
}

$BlenderDir = Join-Path $InstallDir "blender-$BlenderVersion-windows-x64"
$BlenderExe = Join-Path $BlenderDir "blender.exe"
$Portable   = Join-Path $BlenderDir "portable"

# Run Blender's command line. Blender writes warnings to stderr; in Windows PowerShell that
# counts as an error under "Stop", so success is judged by the exit code instead.
function Invoke-Blender([string[]]$BlenderArgs, [string]$What, [switch]$AllowFailure) {
    $old = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $BlenderExe @BlenderArgs 2>&1 | ForEach-Object { Write-Host "   $_" }
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $old
    }
    if ($code -ne 0 -and -not $AllowFailure) { throw "$What failed (Blender exit code $code). See the messages above." }
    return ($code -eq 0)
}

# ---- 0. Fresing Render must not be running ------------------------------------------
$running = Get-Process -Name blender, blender-launcher, "Fresing Render" -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -and $_.Path.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase) }
if ($running) {
    throw ("Fresing Render is still open, or a render queue is still running in the background. " +
           "Close Fresing Render (save your work first); a running render queue can be stopped in the app " +
           "(panel 7) or ended in Task Manager (Fresing Render or blender.exe). Then run the installer again.")
}

# ---- 1. Blender -----------------------------------------------------------------
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

# Task 0943: a Blender folder that has to make way (damaged) is renamed to "<name>.old" - with the settings in it - and
# only emptied once the settings are in the new one. "_unpack" never holds settings, so it can be cleared at any time.
$Staging = Join-Path $InstallDir "_unpack"
function New-OldName {
    $p = "$BlenderDir.old"
    for ($n = 2; Is-There $p; $n++) { $p = "$BlenderDir.old$n" }
    return $p
}
# an installer before 0943 that was stopped may have left the only settings in "_unpack": out of there first
foreach ($d in @(Get-ChildItem -LiteralPath $Staging -Directory -Force -ErrorAction SilentlyContinue)) {
    $left = Join-Path $d.FullName "portable"
    if (Test-Path -LiteralPath $left) {
        Step "Taking the settings out of an interrupted repair"
        $safe = New-OldName
        New-Item -ItemType Directory -Force -Path $safe | Out-Null
        Retry { Move-Folder $left (Join-Path $safe "portable") } "Keeping the old settings"
    }
}

if (Test-Path -LiteralPath $BlenderExe) {
    Step "Blender $BlenderVersion is already installed"
} else {
    $zip = Join-Path $Here $BlenderZipName
    $downloaded = $false
    if (-not (Test-Path -LiteralPath $zip)) {
        $zip = Join-Path $InstallDir $BlenderZipName
        if (-not (Test-Path -LiteralPath $zip)) {
            Step "Downloading Blender $BlenderVersion (about 400 MB, this can take a few minutes)"
            $part = "$zip.part"
            $ok = $false
            try {
                Import-Module BitsTransfer -ErrorAction Stop
                Start-BitsTransfer -Source $BlenderUrl -Destination $part -Description "Blender $BlenderVersion" -ErrorAction Stop
                $ok = $true
            } catch {
                Write-Host "   (BITS download not available, using a plain download)"
            }
            if (-not $ok) { Invoke-WebRequest -Uri $BlenderUrl -OutFile $part -UseBasicParsing }
            Move-Item -LiteralPath $part -Destination $zip -Force
            $downloaded = $true
        }
    }
    Step "Checking the download"
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash.ToLower()
    if ($hash -ne $BlenderSha256) {
        if ($downloaded -or $zip.StartsWith($InstallDir)) { Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue }
        if ($downloaded -or $zip.StartsWith($InstallDir)) {
            throw "The Blender download was damaged (checksum mismatch). Run the installer again."
        }
        throw "The Blender zip next to the installer ($zip) is damaged or the wrong version. Delete or replace it, then run the installer again."
    }
    Step "Unpacking Blender"
    # Unpack into a staging folder first: the Blender folder only appears once it is complete,
    # so an interrupted unpack is redone on the next run instead of looking "installed".
    if (Test-Path -LiteralPath $Staging) { Retry { Remove-Item -LiteralPath $Staging -Recurse -Force } "Removing an old unpack folder" }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $Staging)
    $unpacked = Join-Path $Staging "blender-$BlenderVersion-windows-x64"
    if (-not (Test-Path -LiteralPath (Join-Path $unpacked "blender.exe"))) { throw "The Blender zip did not contain blender.exe" }
    # which files are Blender's (task 0943: a repair and the uninstaller leave every other file alone)
    $ListFile = "$BlenderDir.files.txt"
    $top = "blender-$BlenderVersion-windows-x64/"
    $z = [System.IO.Compression.ZipFile]::OpenRead($zip)
    try {
        $names = @($z.Entries | ForEach-Object { $_.FullName.Replace('\', '/') } |
            Where-Object { $_.StartsWith($top) -and -not $_.EndsWith("/") } | ForEach-Object { $_.Substring($top.Length) })
    } finally { $z.Dispose() }
    [IO.File]::WriteAllLines("$ListFile.new", [string[]]$names)
    Move-Item -LiteralPath "$ListFile.new" -Destination $ListFile -Force
    # damaged earlier install (e.g. blender.exe quarantined): it makes way as it is, settings and all
    if (Test-Path -LiteralPath $BlenderDir) { Retry { Move-Folder $BlenderDir (New-OldName) } "Putting the damaged Blender folder aside" }
    Retry { Move-Folder $unpacked $BlenderDir } "Moving Blender into place"
    Remove-Item -LiteralPath $Staging -Recurse -Force -ErrorAction SilentlyContinue
    if (-not (Test-Path -LiteralPath $BlenderExe)) { throw "Blender was not unpacked to $BlenderDir" }
    if ($zip.StartsWith($InstallDir)) { Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue }
}

if (Test-Path -LiteralPath $Staging) { Remove-Item -LiteralPath $Staging -Recurse -Force -ErrorAction SilentlyContinue }

# Portable mode: settings live next to blender.exe, separate from any other Blender.
# The settings (extension, preferences, library paths, cache) come over from a folder that made way: a damaged one
# ("...old") or the previous Blender's. Then what is Blender's own in it goes. Runs at every install, so it
# also ends a repair that was stopped. A Blender folder that is not the app's own is never touched.
$aside = @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force |
    Where-Object { $_.Name -match '^blender-[\d.]+-windows-x64\.old\d*$' })
$older = @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force |
    Where-Object { $_.Name -match '^blender-[\d.]+-windows-x64$' -and $_.Name -ne (Split-Path -Leaf $BlenderDir) -and (Is-OurBlender $InstallDir $_.Name) })
if (-not (Test-Path -LiteralPath $Portable)) {
    # several: the one used last
    $from = @(@($aside) + @($older) | Where-Object { $_ -and (Test-Path -LiteralPath (Join-Path $_.FullName "portable")) } | Sort-Object -Descending {
        $prefs = Join-Path $_.FullName "portable\config\userpref.blend"
        if (Test-Path -LiteralPath $prefs) { (Get-Item -LiteralPath $prefs -Force).LastWriteTimeUtc } else { [datetime]::MinValue }
    }) | Select-Object -First 1
    if ($from) {
        Step "Moving settings from $($from.Name)"
        Retry { Move-Folder (Join-Path $from.FullName "portable") $Portable } "Moving the settings"
    }
}
foreach ($old in (@($aside) + @($older))) {
    if (-not $old) { continue }
    Step "Removing the previous Blender ($($old.Name))"
    $list = Blender-List $InstallDir $old.Name
    $w = Walk-Folder $old.FullName
    $mine = @($w.Files | Where-Object { $_ -notmatch '^portable/' -and (Is-BlenderFile $_ $list) })
    if (($old.Name -replace '\.old\d*$', '') -eq (Split-Path -Leaf $BlenderDir)) {
        # this version's folder made way: files of the user's own go back to the place they had
        foreach ($rel in @($w.Files | Where-Object { $_ -notmatch '^portable/' -and -not (Is-BlenderFile $_ $list) })) {
            $to = Full-Path $BlenderDir $rel
            if (Is-There $to) { continue }
            try {
                [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
                [IO.File]::Move((Full-Path $old.FullName $rel), $to)
            } catch { }
        }
    }
    # (what marks the folder as the app's goes last: a stop here is finished at the next run)
    $marks = '^(Fresing Render\.exe|fresing-render-exe\.json|Uninstall Fresing Render\.lnk)$'
    $held = @(Remove-Files $old.FullName @($mine | Where-Object { $_ -notmatch $marks }))
    if (-not $held.Count) { $held = @(Remove-Files $old.FullName @($mine | Where-Object { $_ -match $marks })) }
    Remove-EmptyFolders $old.FullName
    if (Test-Path -LiteralPath $old.FullName) {
        Write-Host "   $($old.FullName) stays: it still holds $(if ($held.Count) { 'files in use' } else { 'files that are not Blender''s, or older settings' })" -ForegroundColor Yellow
    } elseif ($old.Name -notmatch '\.old\d*$') {
        Remove-Item -LiteralPath "$($old.FullName).files.txt" -Force -ErrorAction SilentlyContinue
    }
}
New-Item -ItemType Directory -Force -Path $Portable | Out-Null

# ---- 2. Extension -----------------------------------------------------------------
$ExtRoot = Join-Path $Portable "extensions"
function Installed-Manifest([string]$repo) { Join-Path $ExtRoot "$repo\fresing_render\blender_manifest.toml" }

# The zip next to this script (newest version if there are several)
$zipExt = Get-ChildItem -LiteralPath $Here -Filter "fresing_render-*.zip" |
    Where-Object { $_.Name -match '^fresing_render-(\d+(\.\d+)*)' } |
    Sort-Object { [version]([regex]::Match($_.Name, '^fresing_render-(\d+(\.\d+)*)').Groups[1].Value) } |
    Select-Object -Last 1
if (-not $zipExt) { throw "fresing_render-<version>.zip not found next to the installer" }

# Before 0.2.16 an install with -UpdateUrl used a Blender extension repository called "fresing".
# The app now updates itself (Update now), always from the copy in "user_default": remove the old one.
$old = $ErrorActionPreference; $ErrorActionPreference = "Continue"
$repoList = (& $BlenderExe --command extension repo-list 2>&1) -join "`n"
$ErrorActionPreference = $old
$OldRepoUrl = ""
if ($repoList -match "(?m)^fresing:") {
    # keep its address: the app asks there instead of GitHub (unless -UpdateUrl says otherwise)
    $inRepo = $false
    foreach ($line in ($repoList -split "`n")) {
        if ($line -match '^\S') { $inRepo = ($line -match '^fresing:') ; continue }
        if ($inRepo -and $line -match '^\s+url:\s*"([^"]+)"') { $OldRepoUrl = $Matches[1] }
    }
    Step "Removing the old update repository (the app now updates itself)"
    if (Test-Path -LiteralPath (Installed-Manifest "fresing")) {
        Invoke-Blender @("--command", "extension", "remove", "fresing.fresing_render") "Removing the old copy" -AllowFailure | Out-Null
    }
    Invoke-Blender @("--command", "extension", "repo-remove", "fresing") "Removing the old update repository" -AllowFailure | Out-Null
}

Step "Installing $($zipExt.Name)"
Invoke-Blender @("--command", "extension", "install-file", "--repo", "user_default", "--enable", $zipExt.FullName) "Installing the extension" | Out-Null
$Manifest = Installed-Manifest "user_default"
$Expected = [regex]::Match($zipExt.Name, '^fresing_render-(\d+(\.\d+)*)').Groups[1].Value

# Blender can report success even when the install failed: check the files.
if (-not (Test-Path -LiteralPath $Manifest)) { throw "The extension was not installed (missing $Manifest)." }
$m = Select-String -LiteralPath $Manifest -Pattern '^version\s*=\s*"([^"]+)"' | Select-Object -First 1
if (-not $m) { throw "The installed extension looks damaged (no version in $Manifest)." }
$ver = $m.Matches[0].Groups[1].Value
if ($Expected -and $ver -ne $Expected) { throw "Installed version is $ver, expected $Expected." }
Write-Host "   Fresing Render $ver installed"

# ---- 3. App template + preferences -----------------------------------------------------
Step "Installing the Fresing Render app layout"
$TemplateSrc = Join-Path $Here "app_template\fresing_render"     # the same files ship inside the extension
$TemplateDst = Join-Path $Portable "scripts\startup\bl_app_templates_user\fresing_render"
if (-not (Test-Path -LiteralPath (Join-Path $TemplateSrc "__init__.py"))) {
    throw "The app_template folder is missing next to the installer: unzip the whole folder and run Install.bat again."
}
if (Test-Path -LiteralPath $TemplateDst) { Retry { Remove-Item -LiteralPath $TemplateDst -Recurse -Force } "Replacing the app layout" }
New-Item -ItemType Directory -Force -Path $TemplateDst | Out-Null
Get-ChildItem -LiteralPath $TemplateSrc | Copy-Item -Destination $TemplateDst -Recurse -Force

# Licence files next to the app (task 0206): Fresing Render's own licence, the notices and the licence texts of the
# libraries. They also ship inside the extension (the app's About window opens those); this copy is for whoever looks
# in the install folder. Blender's own "license" folder comes with the Blender zip as it is: check it is there.
$LicenceDst = Join-Path $InstallDir "licenses"
if (Test-Path -LiteralPath (Join-Path $Here "LICENSE")) {
    # (only the licence texts are replaced; a file somebody put there stays, task 0943)
    New-Item -ItemType Directory -Force -Path $LicenceDst | Out-Null
    Remove-Files $LicenceDst @((Walk-Folder $LicenceDst).Files | Where-Object { $_ -match '^third-party/[\w.+-]+\.(txt|md)$' }) | Out-Null
    foreach ($f in "LICENSE", "THIRD-PARTY-NOTICES.md", "COMPANY-USE.md") {
        if (Test-Path -LiteralPath (Join-Path $Here $f)) { Copy-Item -LiteralPath (Join-Path $Here $f) -Destination $LicenceDst -Force }
    }
    if (Test-Path -LiteralPath (Join-Path $Here "licenses\third-party")) {
        Copy-Item -LiteralPath (Join-Path $Here "licenses\third-party") -Destination $LicenceDst -Recurse -Force
    }
    Write-Host "   Licence files: $LicenceDst"
} else {
    Write-Host "   (no licence files next to the installer - the extension carries its own copy)" -ForegroundColor Yellow
}
if (-not (Test-Path -LiteralPath (Join-Path $BlenderDir "license"))) {
    Write-Host "   (Blender's own license folder is missing from $BlenderDir - Blender's licence texts are on https://www.blender.org/about/license/)" -ForegroundColor Yellow
}

# Update address for the app (core/updates.py reads <portable>\config\fresing_update.json).
$ConfigDir = Join-Path $Portable "config"
New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
$UrlFile = Join-Path $ConfigDir "fresing_update.json"
if (-not $UpdateUrl -and $OldRepoUrl -and -not (Test-Path -LiteralPath $UrlFile)) {
    $UpdateUrl = $OldRepoUrl                    # the address of the old update repository
}
if ($UpdateUrl -eq "default") {
    Remove-Item -LiteralPath $UrlFile -Force -ErrorAction SilentlyContinue
} elseif ($UpdateUrl) {
    Step "Update address: $UpdateUrl"
    @{ url = $UpdateUrl } | ConvertTo-Json | Set-Content -LiteralPath $UrlFile -Encoding UTF8
}
$UpdateFrom = "GitHub (newest release)"
if (Test-Path -LiteralPath $UrlFile) {
    try { $UpdateFrom = (Get-Content -LiteralPath $UrlFile -Raw | ConvertFrom-Json).url } catch { $UpdateFrom = "?" }
}

$PrefsScript = Join-Path $InstallDir "set_prefs.py"
@"
import bpy
p = bpy.context.preferences
p.filepaths.use_relative_paths = True
p.view.show_tooltips_python = False
p.system.use_online_access = True          # the app looks for updates at start-up (Update now)
for repo in p.extensions.repos:            # Blender's own extension repositories do not sync at start (task 0206)
    if repo.use_remote_url:
        repo.use_sync_on_startup = False
import os
if not os.path.isfile(os.path.join(bpy.utils.user_resource("CONFIG"), "fresing_libraries.json")):
    p.asset_libraries.use_online_essentials = False   # Blender's Online Essentials off for a new user (task 0506)
import addon_utils
names = [m.__name__ for m in addon_utils.modules() if m.__name__.endswith(".fresing_render")]
for name in names:
    addon_utils.enable(name, default_set=True)   # repairs a disabled extension
bpy.ops.wm.save_userpref()
"@ | Set-Content -LiteralPath $PrefsScript -Encoding ASCII
Invoke-Blender @("--background", "--python-exit-code", "1", "--python", $PrefsScript) "Setting preferences" | Out-Null

# ---- 3b. The Fresing assets pack (task 0358) ------------------------------------------------------
# Fresing's own looks, a download of their own (study 0344, owner's pick 3): assets_pin.json next to this script names
# the pack this app version was tested with (version, file, address, size, SHA-256). A FresingAssets-<version>.zip next
# to Install.bat is used as it is (a PC without internet, as for Blender); else it is downloaded (an interrupted download
# goes on where it stopped at the next try). It is unpacked into a staging folder and only then moved in place; a pack
# of the same or a newer version stays (a repair, or a pack the app already updated). Fresing Render works without the
# pack: whatever goes wrong here, the install goes on with one line, and the app offers the pack under Updates.
$AssetsDir = Join-Path $InstallDir "Fresing Assets"
$AssetsLine = ""

function Pack-Version([string]$root) {
    $f = Join-Path $root "pack.json"
    if (-not (Test-Path -LiteralPath $f)) { return "" }
    try { $v = [string](Get-Content -LiteralPath $f -Raw -Encoding UTF8 | ConvertFrom-Json).version } catch { return "" }
    if ($v -match '^\d+\.\d+\.\d+$') { return $v }
    return ""
}

# The user's own files (and links) of the pack folder $Old into $New: a name $New uses gets " (own)", " (own 2)" ... before its
# ending, never overwritten; the same file under one of these names is there already. Answers how many could not go.
# $Waiting: $Old is a pack that never was in use.
function Carry-PackFiles([string]$Old, [string]$New, [switch]$Waiting) {
    $w = Walk-Folder $Old
    $lost = $w.Unread.Count
    $own = if ($Waiting) { @(Own-WaitingFiles $Old $New) } else { @(Own-PackFiles $Old) }
    foreach ($rel in (@($own) + @($w.Links))) {
        if (-not $rel) { continue }
        try {
            $src = Full-Path $Old $rel
            $want = Full-Path $New $rel
            $to = $want
            for ($n = 1; (Is-There $to) -and -not (Same-File $src $to); $n++) {
                $to = Join-Path ([IO.Path]::GetDirectoryName($want)) ([IO.Path]::GetFileNameWithoutExtension($want) +
                    $(if ($n -eq 1) { " (own)" } else { " (own $n)" }) + [IO.Path]::GetExtension($want))
            }
            if (Is-There $to) { continue }
            if ($w.Links.Contains($rel)) {
                [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
                [IO.Directory]::Move($src, $to)                                  # the link itself, not what it leads to
            } else { Copy-Whole $src $to }
        } catch { $lost++ }
    }
    return $lost
}

# An older pack folder whose own files are carried over: gone, its pack.json last (a stop in between: still told apart)
function Remove-PackFolder([string]$Root) {
    $files = (Walk-Folder $Root).Files
    $held = @(Remove-Files $Root @($files | Where-Object { $_ -ne "pack.json" }))
    if (-not $held.Count) { Remove-Files $Root @($files | Where-Object { $_ -eq "pack.json" }) | Out-Null }
    Remove-EmptyFolders $Root
}

# HTTP download into $Part; a $Part left by an earlier try is continued (HTTP Range). Three tries.
function Get-WithResume([string]$Url, [string]$Part, [long]$Size) {
    for ($try = 1; $try -le 3; $try++) {
        try {
            $have = [long]0
            if (Test-Path -LiteralPath $Part) { $have = (Get-Item -LiteralPath $Part).Length }
            if ($Size -gt 0 -and $have -ge $Size) {
                if ($have -eq $Size) { return }
                Remove-Item -LiteralPath $Part -Force
                $have = 0
            }
            $req = [Net.HttpWebRequest][Net.WebRequest]::Create($Url)
            $req.UserAgent = "FresingRender-Installer"
            $req.Timeout = 60000
            $req.ReadWriteTimeout = 120000
            if ($have -gt 0) { $req.AddRange([long]$have) }
            $resp = $req.GetResponse()
            try {
                $append = ($have -gt 0) -and ([int]$resp.StatusCode -eq 206)
                $mode = if ($append) { [IO.FileMode]::Append } else { [IO.FileMode]::Create }
                $out = New-Object IO.FileStream($Part, $mode, [IO.FileAccess]::Write)
                try {
                    $src = $resp.GetResponseStream()
                    $buf = New-Object byte[] 1048576
                    while (($n = $src.Read($buf, 0, $buf.Length)) -gt 0) { $out.Write($buf, 0, $n) }
                } finally { $out.Close() }
            } finally { $resp.Close() }
            return
        } catch {
            if ($try -eq 3) { throw }
            Write-Host "   (the download stopped: $($_.Exception.Message) - trying again)"
            Start-Sleep -Seconds (5 * $try)
        }
    }
}

Step "The Fresing assets pack"
$OldPack = Join-Path $InstallDir "Fresing Assets.old"
$Stage = Join-Path $InstallDir "_assets_unpack"             # only ever holds a zip being unpacked
if (Test-Path -LiteralPath $Stage) { Remove-Item -LiteralPath $Stage -Recurse -Force -ErrorAction SilentlyContinue }     # (left by a stop)
try {
    # a swap that was stopped (this installer's or the app's): the pack goes back, or its own files go along (task 0943)
    if (Test-Path -LiteralPath $OldPack) {
        if (-not (Test-Path -LiteralPath $AssetsDir)) {
            Retry { Move-Folder $OldPack $AssetsDir } "Putting the older pack back"
        } else {
            $lost = Carry-PackFiles $OldPack $AssetsDir
            if (-not $lost) { Remove-PackFolder $OldPack }
            else { Write-Host "   $lost file(s) of your own stay in $OldPack (they could not be copied): move them out by hand" -ForegroundColor Yellow }
        }
    }
    $PinFile = Join-Path $Here "assets_pin.json"
    if (-not (Test-Path -LiteralPath $PinFile)) {
        Write-Host "   (this version names no Fresing assets pack yet: the app uses its built-in looks)"
    } else {
        $pin = Get-Content -LiteralPath $PinFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $pv = [string]$pin.version
        $pfile = [string]$pin.file
        $psha = ([string]$pin.sha256).ToLower()
        $psize = [long]$pin.bytes
        if ($pv -notmatch '^\d+\.\d+\.\d+$' -or $pfile -ne "FresingAssets-$pv.zip" -or $psha -notmatch '^[0-9a-f]{64}$' -or $psize -le 0) {
            throw "assets_pin.json next to the installer is damaged"
        }
        $have = Pack-Version $AssetsDir
        if ($have -and ([version]$have -ge [version]$pv)) {
            Write-Host "   Fresing assets $have is already installed in $AssetsDir"
            $AssetsLine = "Fresing assets $have"
        } elseif (Test-Path -LiteralPath $OldPack) {
            throw "$OldPack is still there (in use, or it holds files of your own: move them out), then run Install.bat again"
        } else {
            $zip = Join-Path $Here $pfile
            $fromHere = Test-Path -LiteralPath $zip
            if ($fromHere) {
                Write-Host "   Using $pfile next to the installer"
            } elseif (Test-Path -LiteralPath (Join-Path $InstallDir $pfile)) {
                $zip = Join-Path $InstallDir $pfile          # downloaded at an earlier try (checked below)
                Write-Host "   Using the download of an earlier try"
            } else {
                $zip = Join-Path $InstallDir $pfile
                $url = [string]$pin.url
                # CI only (task 0358): another address for the pack - an unreachable one, or a local test server
                if ($env:FRESING_INSTALL_ASSETS_URL) { $url = $env:FRESING_INSTALL_ASSETS_URL }
                Write-Host "   Downloading Fresing assets $pv (about $([math]::Ceiling($psize / 1MB)) MB, this can take a few minutes)"
                Get-WithResume $url "$zip.part" $psize
                Retry { Move-Item -LiteralPath "$zip.part" -Destination $zip -Force } "Keeping the download"
            }
            $len = (Get-Item -LiteralPath $zip).Length
            $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash.ToLower()
            if ($len -ne $psize -or $hash -ne $psha) {
                if ($fromHere) { throw "$pfile next to the installer is damaged or another version (size or checksum): delete or replace it" }
                Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
                throw "the download was damaged (size or checksum)"
            }
            Write-Host "   Checked: $len bytes, SHA-256 as pinned"
            if (Test-Path -LiteralPath $Stage) { Retry { Remove-Item -LiteralPath $Stage -Recurse -Force } "Removing an old unpack folder" }
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $Stage)
            $NewPack = Join-Path $Stage "Fresing Assets"
            if ((Pack-Version $NewPack) -ne $pv) { throw "$pfile holds no Fresing assets pack $pv" }
            if (Test-Path -LiteralPath $AssetsDir) { Retry { Move-Folder $AssetsDir $OldPack } "Putting the older pack aside" }
            $placed = $false
            try {
                Retry { Move-Folder $NewPack $AssetsDir } "Moving the Fresing assets pack into place"
                $placed = $true
            } finally {
                # the older pack goes back where it was when the new one could not be put in place
                if (-not $placed -and (Test-Path -LiteralPath $OldPack) -and -not (Test-Path -LiteralPath $AssetsDir)) {
                    [IO.Directory]::Move($OldPack, $AssetsDir)
                }
            }
            if (Test-Path -LiteralPath $OldPack) {
                # files the user put in the older pack go along; the older folder goes only when every one of them arrived
                $lost = Carry-PackFiles $OldPack $AssetsDir
                if ($lost) {
                    Write-Host "   $lost file(s) of your own stay in $OldPack (they could not be copied): move them out by hand" -ForegroundColor Yellow
                } else { Remove-PackFolder $OldPack }
            }
            Remove-Item -LiteralPath $Stage -Recurse -Force -ErrorAction SilentlyContinue
            if (-not $fromHere) { Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue }
            # a downloaded pack the app keeps for its next start is not newer than this one any more
            $Staged = Join-Path $InstallDir "Fresing Assets.new"
            if ((Test-Path -LiteralPath $Staged) -and -not ((Pack-Version $Staged) -and ([version](Pack-Version $Staged) -gt [version]$pv))) {
                if (-not (Carry-PackFiles $Staged $AssetsDir -Waiting)) { Remove-Item -LiteralPath $Staged -Recurse -Force -ErrorAction SilentlyContinue }
            }
            Write-Host "   Fresing assets $pv installed in $AssetsDir"
            $AssetsLine = "Fresing assets $pv"
        }
    }
} catch {
    Write-Host ("   The Fresing assets pack was not installed: $($_.Exception.Message). Fresing Render works without it " +
                "(its built-in looks); the app offers the pack in Fresing Settings > Updates.") -ForegroundColor Yellow
    $there = Pack-Version $AssetsDir
    $AssetsLine = if ($there) { "Fresing assets $there" } else { "Fresing assets: not installed" }
}

# ---- 4. Self-test launcher + shortcuts ------------------------------------------------
$Desktop = [Environment]::GetFolderPath("Desktop")
$Launcher = Join-Path $InstallDir "selftest_launcher.py"
@"
import importlib, addon_utils
for mod in addon_utils.modules():
    if mod.__name__.endswith("fresing_render"):
        addon_utils.enable(mod.__name__, default_set=True)
        importlib.import_module(mod.__name__ + ".selftest").main()
        break
else:
    print("Fresing Render is not installed in this Blender")
"@ | Set-Content -LiteralPath $Launcher -Encoding ASCII

# The Fresing icon (task 0169): it ships inside the extension; a copy in the install folder does not move when an
# update replaces the extension, so every shortcut points there (the app copies it again at start when it changed).
$IconFile = Join-Path $InstallDir "fresing-render.ico"
$ShippedIcon = Join-Path (Split-Path -Parent $Manifest) "brand\fresing-render.ico"
if (Test-Path -LiteralPath $ShippedIcon) { Copy-Item -LiteralPath $ShippedIcon -Destination $IconFile -Force }
$IconLoc = if (Test-Path -LiteralPath $IconFile) { "$IconFile,0" } else { "$BlenderExe,0" }

$Shell = New-Object -ComObject WScript.Shell
function MakeShortcut($path, $target, $arguments, $description) {
    $lnk = $Shell.CreateShortcut($path)
    $lnk.TargetPath = $target
    $lnk.Arguments = $arguments
    $lnk.WorkingDirectory = $BlenderDir
    $lnk.IconLocation = $IconLoc
    $lnk.Description = $description
    $lnk.Save()
}
# blender-launcher.exe starts Blender without a console window
$GuiExe = Join-Path $BlenderDir "blender-launcher.exe"
if (-not (Test-Path -LiteralPath $GuiExe)) { $GuiExe = $BlenderExe }
# Task 0212: only "Fresing Render" on the Desktop and in the Start menu (directly in Programs, one entry); the extras
# (self-test, PC checks, safe start, user guide) in the Tools folder of the install folder and in the app's Fresing menu.
$Programs = [Environment]::GetFolderPath("Programs")
$OldMenu = Join-Path $Programs "Fresing Render"
$Tools = Join-Path $InstallDir "Tools"
New-Item -ItemType Directory -Force -Path $Tools | Out-Null

Step "Creating shortcuts"
# An install before 0212 had the extras on the Desktop and in a Start-menu folder "Fresing Render": remove them by
# name, and only when their target lies inside the install folder (never someone else's shortcut).
function Remove-OldLink([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return }
    try { $t = $Shell.CreateShortcut($path).TargetPath } catch { $t = "" }
    if ($t -and $t.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase)) {
        Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
        Write-Host "   removed the old shortcut '$(Split-Path -Leaf $path)' (now in the Tools folder)"
    }
}
foreach ($n in @("Fresing Render - PC check.lnk", "Fresing Render - PC check (heavy).lnk")) { Remove-OldLink (Join-Path $Desktop $n) }
# the app's own old Start-menu shortcut is moved, not made again: a "Pin to Start" made from it stays (as the app does)
$OldApp = Join-Path $OldMenu "Fresing Render.lnk"
$NewApp = Join-Path $Programs "Fresing Render.lnk"
if ((Test-Path -LiteralPath $OldApp) -and -not (Test-Path -LiteralPath $NewApp)) {
    try { $t = $Shell.CreateShortcut($OldApp).TargetPath } catch { $t = "" }
    if ($t -and $t.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase)) {
        Move-Item -LiteralPath $OldApp -Destination $NewApp -Force -ErrorAction SilentlyContinue
    }
}
foreach ($n in @("Fresing Render.lnk", "Fresing Render - safe start.lnk", "Fresing Render - Self test.lnk",
                 "Fresing Render - PC check (quick).lnk", "Fresing Render - PC check (full).lnk",
                 "Fresing Render - PC check (heavy).lnk", "Fresing Render - User guide.lnk")) { Remove-OldLink (Join-Path $OldMenu $n) }
# empty apart from Explorer's own desktop.ini: the folder goes
if ((Test-Path -LiteralPath $OldMenu) -and -not (Get-ChildItem -LiteralPath $OldMenu -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne "desktop.ini" })) {
    Remove-Item -LiteralPath $OldMenu -Recurse -Force -ErrorAction SilentlyContinue
}

MakeShortcut (Join-Path $Desktop "Fresing Render.lnk") $GuiExe "--app-template fresing_render" "Render STEP models"
MakeShortcut (Join-Path $Programs "Fresing Render.lnk") $GuiExe "--app-template fresing_render" "Render STEP models"
# task 0177: the app's shortcuts are pointed at "Fresing Render.exe" below; this one always starts Blender's own launcher
MakeShortcut (Join-Path $Tools "Safe start.lnk") $GuiExe "--app-template fresing_render" "Starts Fresing Render with Blender's own program. Use it only if Fresing Render does not start from its usual shortcut"
MakeShortcut (Join-Path $Tools "Self test.lnk") $BlenderExe "--background --python `"$Launcher`" -- `"$Desktop`"" "Check this PC and write a report on the Desktop"

# PC check (task 0032): every main function with the test models; the launcher lives inside the installed
# extension, so an update brings the new check along. A STEP file dropped on a shortcut is tested too.
# (An app updated with Update now makes the Tools folder's shortcuts itself when they are missing: appicon.py.)
$PcCheck = Join-Path (Split-Path -Parent $Manifest) "pccheck\launcher.py"
if (Test-Path -LiteralPath $PcCheck) {
    MakeShortcut (Join-Path $Tools "PC check (quick).lnk") $BlenderExe "--background --python `"$PcCheck`" -- `"$Desktop`" quick" "Check every main function quickly (about 3 minutes). Drop a STEP file on it to test your own model too"
    MakeShortcut (Join-Path $Tools "PC check (full).lnk") $BlenderExe "--background --python `"$PcCheck`" -- `"$Desktop`" full" "Check every function of the app on this PC (about 15 minutes). Drop a STEP file on it to test your own model too"
    # Heavy (task 0033): a big generated machine, 4K pictures and a 10 s video; 10-20 minutes. Started on purpose.
    MakeShortcut (Join-Path $Tools "PC check (heavy).lnk") $BlenderExe "--background --python `"$PcCheck`" -- `"$Desktop`" heavy" "Load this PC like real work: a big machine, 4K pictures and a 10 second video (about 10 to 20 minutes). Cancel it in the app: Help > Cancel Fresing Render PC check"
    # Stress (task 0315): a made-up 10,000-part model, every heavy action timed; 10-20 minutes. Started on purpose.
    MakeShortcut (Join-Path $Tools "PC check (stress).lnk") $BlenderExe "--background --python `"$PcCheck`" -- `"$Desktop`" stress" "Stress test with a made-up 10,000-part model: every heavy action timed and compared with the last Stress run (takes long: about 10 to 20 minutes). Cancel it in the app: Help > Cancel Fresing Render PC check"
}

# The user guide lives inside the installed extension (Help > Fresing Render user guide opens the same
# file), so it always matches the installed version. The shortcut opens it in the web browser.
$Guide = Join-Path (Split-Path -Parent $Manifest) "guide\user_guide.html"
$GuideLnk = Join-Path $Tools "User guide.lnk"
if (Test-Path -LiteralPath $Guide) {
    $lnk = $Shell.CreateShortcut($GuideLnk)
    $lnk.TargetPath = $Guide
    $lnk.IconLocation = $IconLoc
    $lnk.Description = "How to use Fresing Render, step by step"
    $lnk.Save()
} else {
    Write-Host "   (no user guide in this version)"
    Remove-Item -LiteralPath $GuideLnk -Force -ErrorAction SilentlyContinue
}

# The app's ID on the shortcuts that start the app (task 0169): the running app sets the same ID, so the taskbar
# groups its window under the Fresing icon and a pinned Fresing Render stays Fresing. WScript.Shell cannot set it:
# the extension's own code does (fresing_render/appicon.py), the same that refreshes older installs at start.
# Task 0177: the same step makes "Fresing Render.exe" (blender.exe under the app's name and icon, winexe.py; checked
# by starting it once) and points the app's shortcuts at it, so Task Manager says "Fresing Render". When the copy
# cannot be used (Smart App Control on, or it did not start) they stay on blender-launcher.exe.
$ShortcutScript = Join-Path $InstallDir "set_shortcuts.py"
@"
import importlib, sys, addon_utils
folder, desktop, programs, appdata = (sys.argv[sys.argv.index("--") + 1:] + ["", "", "", ""])[:4]
for mod in addon_utils.modules():
    if mod.__name__.endswith("fresing_render"):
        icon = importlib.import_module(mod.__name__ + ".appicon")
        ico = icon.ensure_icon(folder)
        import bpy
        target = icon.app_target_for(bpy.app.binary_path, ico)
        print("The app starts: " + (target or "(Blender's own programs)"))
        paths = icon.shortcut_paths(desktop, programs, appdata, icon.tools_dir(folder))
        done = icon.refresh_shortcuts(folder, ico, paths, target)
        print("Shortcuts: " + ("; ".join(done) if done else "already right"))
        # task 0217: the Toolbox folder and the app's manifest (start = what the shortcuts start); the app writes it
        # again at every start, so an update keeps it right
        try:
            tb = importlib.import_module(mod.__name__ + ".core.toolbox")
            ver = importlib.import_module(mod.__name__).__version__
            exe = importlib.import_module(mod.__name__ + ".winexe").app_exe(bpy.app.binary_path)
            path = tb.install(tb.home(), str(ver), exe or target, ["--app-template", "fresing_render"])
            print("Toolbox folder: " + str(path))
        except Exception as exc:
            if type(exc).__name__ == "NewerFolder":      # task 0437: the other Toolbox tools are newer (format 0.2)
                print("Toolbox folder: " + str(exc))
            else:
                print("Toolbox folder: not made (" + str(exc) + "); the app tries again at its start")
        break
else:
    sys.exit("Fresing Render is not installed in this Blender")
"@ | Set-Content -LiteralPath $ShortcutScript -Encoding ASCII
$ok = Invoke-Blender @("--background", "--python-exit-code", "1", "--python", $ShortcutScript, "--",
                       $InstallDir, $Desktop, $Programs, $env:APPDATA) "Setting the app's name, ID and program on the shortcuts" -AllowFailure
if (-not $ok) { Write-Host "   (the shortcuts keep their icon; the app sets their ID at its next start)" -ForegroundColor Yellow }

# ---- 4b. The graphics card (task 0296) ------------------------------------------------------------
# Windows' per-user graphics preference "High performance" for the app's programs - what Settings > System > Display >
# Graphics writes (HKCU\Software\Microsoft\DirectX\UserGpuPreferences, value name = the program's full path). Only
# where the user has not chosen (no value, or "Let Windows decide"); other settings in the value are kept. The app does
# the same at its start (wingpu.py), Update now too, and the uninstaller removes the values of this install folder.
Step "Asking Windows to run Fresing Render on the graphics card"
try {
    $GpuKey = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey("Software\Microsoft\DirectX\UserGpuPreferences")
    try {
        foreach ($exe in @($BlenderExe, (Join-Path $BlenderDir "Fresing Render.exe"))) {
            if (-not (Test-Path -LiteralPath $exe)) { continue }
            $old = [string]$GpuKey.GetValue($exe, "")
            $parts = @($old -split ";" | Where-Object { $_.Trim() })
            $pref = @($parts | Where-Object { $_ -match "^\s*GpuPreference\s*=" })
            $chosen = if ($pref) { ($pref[0] -split "=", 2)[1].Trim() } else { "" }
            if ($chosen -and $chosen -ne "0") {
                Write-Host "   $([IO.Path]::GetFileName($exe)): kept the choice made in Windows' Graphics settings ($old)"
                continue
            }
            $keep = @($parts | Where-Object { $_ -notmatch "^\s*GpuPreference\s*=" } | ForEach-Object { $_.Trim() + ";" })
            $new = ($keep -join "") + "GpuPreference=2;"
            $GpuKey.SetValue($exe, $new, [Microsoft.Win32.RegistryValueKind]::String)
            Write-Host "   $([IO.Path]::GetFileName($exe)): High performance"
        }
    } finally { $GpuKey.Close() }
} catch {
    Write-Host "   (could not set Windows' graphics preference: $($_.Exception.Message); the app tries again at its start)" -ForegroundColor Yellow
}

# ---- 5. Settings > Apps > Installed apps (task 0265) ---------------------------------------------
# One per-user key (no admin rights). Its Uninstall runs the uninstaller kept in the Tools folder; a copy of that file
# ships inside the extension too, so Update now and the app's start keep it and the entry right (core/installed_apps.py).
Step "Adding Fresing Render to Windows' Installed apps"
try {
    $UninstallDst = Join-Path $Tools "Uninstall-FresingRender.ps1"
    $UninstallSrc = Join-Path $Here "Uninstall-FresingRender.ps1"
    if (Test-Path -LiteralPath $UninstallSrc) { Copy-Item -LiteralPath $UninstallSrc -Destination $UninstallDst -Force }
    if (Test-Path -LiteralPath $UninstallDst) {
        $sizeKb = [int][math]::Max(1, [math]::Round(((Get-ChildItem -LiteralPath $InstallDir -Recurse -File -Force -ErrorAction SilentlyContinue |
            Measure-Object -Property Length -Sum).Sum) / 1KB))
        $uninstallArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$UninstallDst`" -InstallDir `"$InstallDir`""
        $uninstallCmd = "powershell.exe $uninstallArgs"
        $AppsKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FresingRender"
        $oldDate = ""
        if (Test-Path -LiteralPath $AppsKey) { $oldDate = [string](Get-ItemProperty -LiteralPath $AppsKey).InstallDate }
        New-Item -Path $AppsKey -Force | Out-Null
        $values = [ordered]@{
            DisplayName = "Fresing Render"; DisplayVersion = "$ver"; Publisher = "Fresing"
            DisplayIcon = $(if (Test-Path -LiteralPath $IconFile) { $IconFile } else { $BlenderExe })
            InstallLocation = $InstallDir
            InstallDate = $(if ($oldDate) { $oldDate } else { (Get-Date).ToString("yyyyMMdd") })
            URLInfoAbout = "https://github.com/Fresing-nl/CAD-render-animation"
            HelpLink = "https://fresing-nl.github.io/CAD-render-animation/"
            UninstallString = "$uninstallCmd -Pause"
            QuietUninstallString = $uninstallCmd
        }
        foreach ($k in $values.Keys) { New-ItemProperty -LiteralPath $AppsKey -Name $k -Value $values[$k] -PropertyType String -Force | Out-Null }
        foreach ($k in "NoModify", "NoRepair") { New-ItemProperty -LiteralPath $AppsKey -Name $k -Value 1 -PropertyType DWord -Force | Out-Null }
        New-ItemProperty -LiteralPath $AppsKey -Name "EstimatedSize" -Value $sizeKb -PropertyType DWord -Force | Out-Null
        Write-Host "   Installed apps: Fresing Render $ver ($sizeKb KB)"
        # task 0329: the same command (+ -Ask, task 0339) as a shortcut where the app is - the install folder and the folder of
        # "Fresing Render.exe" (the app also makes them at its start: appicon.ensure_uninstall_shortcuts)
        $PsExe = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
        foreach ($dir in @($InstallDir, $BlenderDir)) {
            $lnk = $Shell.CreateShortcut((Join-Path $dir "Uninstall Fresing Render.lnk"))
            $lnk.TargetPath = $PsExe
            $lnk.Arguments = "$uninstallArgs -Pause -Ask"   # task 0339: asks Y/N first (Settings does not)
            $lnk.WorkingDirectory = Split-Path -Parent $PsExe
            $lnk.IconLocation = $IconLoc
            $lnk.Description = "Removes Fresing Render from this PC. Your projects, renders and backups are kept"
            $lnk.Save()
        }
        Write-Host "   'Uninstall Fresing Render' in $InstallDir and in $BlenderDir"
    } else {
        Write-Host "   (Uninstall-FresingRender.ps1 is not next to the installer - no entry in Installed apps)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "   (could not add the entry to Installed apps: $($_.Exception.Message); the app tries again at its start)" -ForegroundColor Yellow
}

$AssetsMark = if ($AssetsLine) { "`r`n$AssetsLine" } else { "" }
Set-Content -LiteralPath (Join-Path $InstallDir "installed.txt") -Value "Fresing Render $ver installed $(Get-Date -Format s)`r`nBlender $BlenderVersion`r`nUpdates from: $UpdateFrom$AssetsMark"

Write-Host ""
Write-Host "Done. Start 'Fresing Render' from the Desktop." -ForegroundColor Green
Write-Host "New versions: the app shows 'Update available' at start-up; one click on Update now installs them."
Write-Host "Tip: run the self-test once (in the app: Fresing > Tools and checks > Run the self-test); it writes a report on the Desktop."
Write-Host "After an update: Fresing > Tools and checks > PC check tests every main function on this PC."
Write-Host "Self-test, PC checks, safe start and user guide are also shortcuts in $Tools"
Write-Host "To remove Fresing Render later: Settings > Apps > Installed apps, or 'Uninstall Fresing Render' in $InstallDir"
