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

# ==== whose file is it (tasks 0943, 0960) ==== the same lines stand in Install- and Uninstall-FresingRender.ps1 (a test compares)
# One rule: what is deleted is a list that is made and checked once. Only what the installer, Blender and the app put into the
# install folder comes on it; whatever is not on it stays. A folder that cannot be read is kept whole and named, a missing or
# unreadable list of names means "keep", and a file goes only when its size and its time are still those the list was made with.
# Task 0990a: a name or a size alone never says whose a file is - its checksum does, or the time it was put there. What is
# copied is read back first, and a copy that is reached through a link is no copy: the link may lead to the file itself.
# Paths inside a folder are written with forward slashes. A link or junction is never entered.
[Threading.Thread]::CurrentThread.CurrentCulture = [Globalization.CultureInfo]::InvariantCulture    # (-match: a Turkish I is an I)
$ProjectKinds = '\.(blend\d*|stp|step|stpz)$'
$WorkKinds = '\.(blend\d*|stp|step|stpz|igs|iges|sat|x_t|ipt|iam|idw|ipj|f3d|sld\w+|dwg|dxf|stl|obj|fbx|glb|gltf|usd\w?|abc|ifc|skp|3mf|3ds|3dm|jt|prt|catpart|catproduct|dae|ply|vdb|mp4|mov|avi|mkv|webm|mp3|wav|m4a|ogg|flac|png|jpe?g|heic|tiff?|exr|hdr|bmp|webp|psd|ai|eps|svg|gif|pdf|docx?|xlsx?|pptx?|od[tsp]|rtf|txt|md|csv|nc|tap|gcode|zip|7z|rar|frsetup|lnk|url)$'
$CodeKinds = '\.(py|pyi|pyc|pyd|dll|so|dylib|exe|toml|json|js|css|html|gz|npz|npy|whl|ps1|bat|typed|ico)$'
$Compiled = '(^|/)__pycache__/[^/]+\.pyc(\.\d+)?$'
$UnpackList = "fresing_unpacking.txt"                        # in a folder that is being unpacked: the names the zip holds
$UnpackPart = "_.fresing-part"                               # ... and the file it is busy with
$ExtensionList = "installer_files/fresing_render.files.txt"  # in the extension: its own files (tools/build_release.py)

function Full-Path([string]$root, [string]$rel) {
    if (-not $rel) { return $root }
    return [IO.Path]::Combine($root, $rel.Replace('/', [string][IO.Path]::DirectorySeparatorChar))
}

function Is-There([string]$path) { return ([IO.File]::Exists($path) -or [IO.Directory]::Exists($path)) }

function Is-LinkItem($i) { return [bool](($i.Attributes -band [IO.FileAttributes]::ReparsePoint) -and (@("Junction", "SymbolicLink") -contains [string]$i.LinkType)) }
function Is-Link([string]$path) {
    try { return (Is-LinkItem (Get-Item -LiteralPath $path -Force -ErrorAction Stop)) } catch { return $false }
}

# Size and time of a file as they are now; $null: no file there
function Stamp-Of([string]$path) {
    try {
        $i = New-Object IO.FileInfo -ArgumentList $path
        if (-not $i.Exists) { return $null }
        return "$($i.Length)|$($i.LastWriteTimeUtc.Ticks)"
    } catch { return $null }
}

# One look at a folder: Files, Folders, Links (to folders) and Unread (folders that cannot be read) under $root, and the
# Stamp of every file. Whoever deletes uses this look, never a second one.
function Walk-Folder([string]$root) {
    $w = @{ Stamp = (New-Object 'System.Collections.Generic.Dictionary[string,string]') }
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
            if ($i -isnot [IO.DirectoryInfo]) {
                $w.Files.Add($rel)
                $s = Stamp-Of $i.FullName
                $w.Stamp[$rel] = if ($null -eq $s) { "?" } else { $s }       # ("?": never the same again, so it stays)
            } elseif (Is-LinkItem $i) { $w.Links.Add($rel) } else { $w.Folders.Add($rel); $todo.Push($rel) }
        }
    }
    return $w
}

# Deletes these files of $root, each only when it is still as in the look $w (one that was saved meanwhile is the user's);
# answers with those that could not go
function Remove-Files([string]$root, $rels, $w) {
    foreach ($rel in $rels) {
        $f = Full-Path $root $rel
        $now = Stamp-Of $f
        if ($null -eq $now -or $now -ne $w.Stamp[$rel]) { continue }
        try {
            if ([IO.File]::GetAttributes($f) -band [IO.FileAttributes]::ReadOnly) { [IO.File]::SetAttributes($f, [IO.FileAttributes]::Normal) }
            [IO.File]::Delete($f)
        } catch { if ([IO.File]::Exists($f)) { $rel } }
    }
}

# Removes the folders of the look $w that hold nothing any more, and $root itself when it is empty
function Remove-EmptyFolders([string]$root, $w) {
    foreach ($rel in (@($w.Folders | Sort-Object -Property Length -Descending) + @(""))) {
        $d = Full-Path $root $rel
        try {
            if ([IO.Directory]::GetFileSystemEntries($d).Length -eq 0) {
                (New-Object IO.DirectoryInfo -ArgumentList $d).Attributes = [IO.FileAttributes]::Directory
                [IO.Directory]::Delete($d)
            }
        } catch { }
    }
}

# A list of names, one a line, with the size, the time in the zip and the SHA-256 behind tabs where they are known ("#": a remark;
# "#sha256", the sum and a name: the extension's list says it so, a script from before 0990a reads the sizes only).
# $null: not there, not readable ($script:Held: it is there and could not be read) or empty
function Read-List([string]$file) {
    $script:Held = $false
    if (-not [IO.File]::Exists($file)) { return $null }
    $names = New-Object 'System.Collections.Generic.Dictionary[string,string]' ([StringComparer]::OrdinalIgnoreCase)
    try {
        foreach ($line in [IO.File]::ReadAllLines($file)) {
            if ($line -match '^#sha256\t([0-9a-f]{64})\t(.+)$' -and $names.ContainsKey($Matches[2])) { $names[$Matches[2]] += "`t`t" + $Matches[1] }
            if (-not $line -or $line[0] -eq '#') { continue }
            $name, $rest = $line.Split([char[]]"`t", 2)
            $names[$name] = [string]$rest
        }
    } catch { $script:Held = $true; return $null }
    if ($names.Count -eq 0) { return $null }
    return $names
}

# The lines of such a list for the files of an open zip whose names begin with $top; -Sums: with their checksums
function List-OfZip($zip, [string]$top, [switch]$Sums) {
    foreach ($e in $zip.Entries) {
        $n = $e.FullName.Replace('\', '/')
        if ($n.EndsWith("/") -or -not $n.StartsWith($top)) { continue }
        $line = "$($n.Substring($top.Length))`t$($e.Length)`t$($e.LastWriteTime.DateTime.ToString('yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture))"
        if ($Sums) {
            $s = $e.Open()
            try { $line += "`t" + (Get-FileHash -Algorithm SHA256 -InputStream $s).Hash.ToLower() } finally { $s.Dispose() }
        }
        $line
    }
}

# Is the file $path with this stamp the one the list names? By its checksum; else by its time: the time in a zip is a clock on a
# wall, a day and a bit is left for time zones (what somebody saved over such a file is years younger than the zip). A list with
# sizes only: when it is not younger than what came with it ($made: ticks). Nothing of these: that cannot be told, so no
function Is-AsListed([string]$entry, [string]$stamp, [string]$path, [string]$made = "") {
    if (-not $entry) { return $false }
    $size, $time, $sha = $entry.Split([char[]]"`t", 3)
    $len, $ticks = $stamp.Split([char[]]'|', 2)
    if ($size -ne $len) { return $false }
    if ($sha) { try { return ((Get-FileHash -Algorithm SHA256 -LiteralPath $path -ErrorAction Stop).Hash -eq $sha) } catch { return $false } }
    if (-not $time) { return (Is-FromThen $stamp $made $path) }
    try {
        $was = [datetime]::ParseExact($time, 'yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)
        return ([math]::Abs(((New-Object DateTime -ArgumentList ([long]$ticks)) - $was).TotalHours) -le 26)
    } catch { return $false }
}

# When this file came to its place, in ticks (a file copied in Explorer keeps the time it was saved, not this one)
function Born-Of([string]$path) { try { return [IO.File]::GetCreationTimeUtc($path).Ticks } catch { return [long]::MaxValue } }
# Was the file with this stamp there, as it is, within ten minutes of $made (ticks)? Later: somebody saved or put it there since
function Is-FromThen([string]$stamp, [string]$made, [string]$path) {
    if (-not $made -or $stamp -notmatch '^\d+\|(\d+)$') { return $false }
    $until = [long]$made + 6000000000
    return ([long]$Matches[1] -le $until -and (Born-Of $path) -le $until)
}
# When $path was put there or saved last, in ticks; "": no file there
function Made-Of([string]$path) {
    $ticks = ([string](Stamp-Of $path)).Split([char[]]'|', 2)[1]
    if (-not $ticks) { return "" }
    return [string][math]::Max([long]$ticks, [long](Born-Of $path))
}

# $rel: a path in the folder $root a zip is unpacked in, $list: what the zip holds
function Is-UnpackFile([string]$root, [string]$rel, $list, [string]$stamp) {
    if ($null -eq $list) { return $false }
    if ($rel -eq $UnpackPart -or ($rel -like "*.fresing-part" -and $list.ContainsKey($rel.Substring(0, $rel.Length - 13)))) { return $true }    # (the one it was busy with)
    return ($list.ContainsKey($rel) -and (Is-AsListed $list[$rel] $stamp (Full-Path $root $rel)))
}

# The files a Blender zip put into its folder: "<folder>.files.txt" beside it, written when it was unpacked; an install from
# before that list has the one that ships with the app (next to this script, or in the extension). $null: no list
function Blender-List([string]$installDir, [string]$name) {
    $file = ($name -replace '\.old\d*$', '') + ".files.txt"
    $plain = $null
    foreach ($dir in $installDir, $PSScriptRoot, (Full-Path $installDir "$name/portable/extensions/user_default/fresing_render/installer_files")) {
        if (-not $dir) { continue }
        $names = Read-List (Full-Path $dir $file)
        if ($null -eq $names) { continue }
        foreach ($v in $names.Values) { if ($v) { return $names }; break }
        if ($null -eq $plain) { $plain = $names }
    }
    return $plain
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

# $rel: a path in Blender's folder, not under portable/. Without the list only the names the app itself makes are ours
function Is-BlenderFile([string]$rel, $list, [string]$stamp) {
    if ($rel -match '^(Fresing Render(\.new|\.old)?\.exe|Fresing Render console\.log|fresing-render-exe\.json|Uninstall Fresing Render\.lnk)$') { return $true }
    if ($rel -match $Compiled -or $rel -match '(^|/)(desktop\.ini|Thumbs\.db)$') { return $true }
    if ($null -eq $list -or -not $list.ContainsKey($rel)) { return $false }
    if (-not $list[$rel]) { return ($rel -notmatch $WorkKinds) }     # (a list of names only, 0943: a picture or a .blend may be saved over)
    return (Is-AsListed $list[$rel] $stamp "")
}

# What is known of the extension in $dir: its list of files; "old" = a version from before that list, or one whose list is
# damaged: then the names of the version next to this script; "held" = the list cannot be read now, "none" = nothing to go by.
# Made: when it was put there (its manifest's time; damaged, without a manifest: its list's)
function Extension-Info([string]$dir) {
    $info = Extension-Kind $dir
    $info.Dir = $dir
    $info.Made = Made-Of (Full-Path $dir "blender_manifest.toml")
    if (-not $info.Made) { $info.Made = Made-Of (Full-Path $dir $ExtensionList) }
    return $info
}
function Extension-Kind([string]$dir) {
    $file = Full-Path $dir $ExtensionList
    $list = Read-List $file
    if ($script:Held) { return @{ Kind = "held"; List = $null } }
    if ($null -ne $list -and $list.ContainsKey("blender_manifest.toml")) { return @{ Kind = "list"; List = $list } }
    $near = if ($PSScriptRoot) { Read-List (Join-Path $PSScriptRoot "fresing_render.files.txt") } else { $null }
    if ([IO.File]::Exists($file)) { return @{ Kind = "old"; List = $near } }
    try {
        $in = [IO.Path]::GetDirectoryName($file)
        if ([IO.Directory]::Exists($in)) { [void][IO.Directory]::GetFileSystemEntries($in) }          # (cannot be read: not "not there")
        if ([IO.File]::Exists((Full-Path $dir "blender_manifest.toml"))) { return @{ Kind = "old"; List = $near } }
    } catch { return @{ Kind = "held"; List = $null } }
    return @{ Kind = "none"; List = $null }
}

# $rel: a path in the extension's folder
function Is-ExtensionFile([string]$rel, $info, [string]$stamp) {
    if ($rel -match $Compiled -or $rel -eq $ExtensionList -or $rel -eq "blender_manifest.toml") { return $true }
    $path = Full-Path $info.Dir $rel
    if ($info.Kind -eq "list") { return ($info.List.ContainsKey($rel) -and (Is-AsListed $info.List[$rel] $stamp $path $info.Made)) }
    if ($info.Kind -eq "old") {
        # (its code goes, unless it was saved since; a picture, a paper or a model only when the newer version has one of that name,
        # a model of that size)
        if (-not (Is-FromThen $stamp $info.Made $path)) { return $false }
        if ($rel -match $CodeKinds -or $rel -eq "licenses/LICENSE") { return $true }
        if ($null -eq $info.List -or -not $info.List.ContainsKey($rel)) { return $false }
        return ($rel -notmatch $ProjectKinds -or $info.List[$rel].Split([char[]]"`t", 2)[0] -eq $stamp.Split([char[]]'|', 2)[0])
    }
    return $false
}

# (a link to a file counts as the file it leads to, so not FileInfo's length)
function Length-Of([string]$file) { $s = [IO.File]::OpenRead($file); try { return $s.Length } finally { $s.Dispose() } }
function Same-File([string]$a, [string]$b) {
    try {
        if (-not ([IO.File]::Exists($a) -and [IO.File]::Exists($b))) { return $false }
        if ((Length-Of $a) -ne (Length-Of $b)) { return $false }
        return ((Get-FileHash -Algorithm SHA256 -LiteralPath $a -ErrorAction Stop).Hash -eq (Get-FileHash -Algorithm SHA256 -LiteralPath $b -ErrorAction Stop).Hash)
    } catch { return $false }
}

# The app's layout holds two files, the start picture and its code: $rel is one of them, or its half copy
$LayoutFiles = '^(__init__\.py|splash\.png)(\.new)?$'
# Is the layout's file $path the app's? It is, byte for byte, the one that came with an extension in one of $dirs (or with a zip:
# its app_template folder). A picture or code of the user's own under that name is his
function Is-LayoutFile([string]$path, $dirs) {
    $name = [IO.Path]::GetFileName($path) -replace '\.new$', ''
    foreach ($d in $dirs) { if ($d -and (Same-File $path (Join-Path $d $name))) { return $true } }
    return $false
}

# Where $src goes in $root as $rel: under that name, or with " (own)", " (own 2)" ... before its ending - never over another
# file, and never through a link: a folder on the way that is a link (or a file) gets " (own)" too. A copy of the same file is
# there already: its path
function Free-Name([string]$src, [string]$root, [string]$rel) {
    $at = $root
    $names = $rel.Split([char[]]'/')
    for ($i = 0; $i -lt $names.Length; $i++) {
        $folder = $i -lt $names.Length - 1
        $stem = if ($folder) { $names[$i] } else { [IO.Path]::GetFileNameWithoutExtension($names[$i]) }
        $to = [IO.Path]::Combine($at, $names[$i])
        for ($n = 1; ; $n++) {
            $link = Is-Link $to
            if (-not $link -and -not (Is-There $to)) { break }
            if (-not $link -and $folder -and [IO.Directory]::Exists($to)) { break }
            if (-not $link -and -not $folder -and $src -and (Same-File $src $to)) { break }
            $to = [IO.Path]::Combine($at, $stem + $(if ($n -eq 1) { " (own)" } else { " (own $n)" }) + $names[$i].Substring($stem.Length))
        }
        $at = $to
    }
    return $at
}

# When the last install was done (installed.txt is written last); "": not known
function Made-Install([string]$installDir) {
    $f = Full-Path $installDir "installed.txt"
    try { if ([IO.File]::ReadAllText($f) -match '^Fresing Render \(partly') { return "" } } catch { return "" }
    $made = Made-Of $f
    if (-not $made) { return "" }
    return [string]([long]$made - 6000000000)                             # (the last file of all: nothing of that install is younger)
}
# Is this licence text ($rel in "licenses") the app's? Nobody touched it since the last install was done, or it is, byte for byte,
# the one in a "licenses" folder of the app's in $dirs. One that was saved over is the user's
function Is-LicenceFile([string]$path, [string]$rel, [string]$stamp, [string]$made, $dirs) {
    if (Is-Link $path) { return $false }
    if (Is-FromThen $stamp $made $path) { return $true }
    foreach ($d in $dirs) { if ($d -and (Same-File $path (Full-Path $d $rel))) { return $true } }
    return $false
}

# The licence texts that "licenses/third-party/SOURCES.txt" names, with it
function Licence-Texts([string]$dir) {
    $names = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    try { foreach ($line in [IO.File]::ReadAllLines((Join-Path $dir "SOURCES.txt"))) { foreach ($m in [regex]::Matches($line.Split([string[]]'   ', 2, 'None')[0], '[\w.+-]+\.(txt|md)\b')) { [void]$names.Add($m.Value) } } } catch { }
    if ($names.Count) { [void]$names.Add("SOURCES.txt") }
    return , $names
}

# Copies a file under the name $to (made whole beside it first, compared, then renamed: a stop leaves no half file). Answers
# with the stamp of what was copied: saved again during the copy, it is copied again.
# A virus scan may hold a fresh file for a moment: a few tries, but not on a full disk (112)
function Copy-Whole([string]$from, [string]$to) {
    $part = "$to.fresing-part"
    for ($try = 1; ; $try++) {
        try {
            $stamp = Stamp-Of $from
            [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
            if ([IO.File]::Exists($part)) { [IO.File]::SetAttributes($part, [IO.FileAttributes]::Normal) }
            [IO.File]::Copy($from, $part, $true)
            if (-not ([IO.File]::GetAttributes($part) -band [IO.FileAttributes]::ReadOnly)) {      # (on the disk before the first one goes)
                $s = [IO.File]::Open($part, "Open", "ReadWrite")
                try { $s.Flush($true) } catch { if (($_.Exception.GetBaseException().HResult -band 0xFFFF) -eq 112) { throw } } finally { $s.Dispose() }
            }
            if (-not (Same-File $from $part) -or $null -eq $stamp -or (Stamp-Of $from) -ne $stamp) { throw "$from was not copied whole" }
            [IO.File]::Move($part, $to)
            return $stamp
        } catch {
            if ($try -ge 5 -or ($_.Exception.GetBaseException().HResult -band 0xFFFF) -eq 112) {
                try { if ([IO.File]::Exists($part)) { [IO.File]::SetAttributes($part, [IO.FileAttributes]::Normal); [IO.File]::Delete($part) } } catch { }
                throw
            }
            Start-Sleep -Milliseconds 300
        }
    }
}

# The files the assets pack in $root lists; $null when its pack.json ($file) is missing or cannot be read
function Pack-List([string]$root, [string]$file = "pack.json") {
    try {
        $j = [IO.File]::ReadAllText((Full-Path $root $file)) | ConvertFrom-Json -ErrorAction Stop
        if ($null -eq $j -or $j.files -isnot [System.Management.Automation.PSCustomObject]) { return $null }
        $listed = New-Object 'System.Collections.Generic.Dictionary[string,object]' ([StringComparer]::OrdinalIgnoreCase)
        foreach ($p in $j.files.PSObject.Properties) { $listed[$p.Name.Replace('\', '/')] = $p.Value }
        return $listed
    } catch { return $null }
}

# What the installer and the app write into a pack folder themselves
function Is-PackMark([string]$rel) { return ($rel -match '^(pack\.json|fresing_ready\.json|fresing_unpacking\.txt)$' -or $rel -like "*.fresing-part") }

# Is this file as its entry in the pack's list says? An entry without a size or a SHA-256 cannot say it: no
function Is-PackFile([string]$path, $entry) {
    try {
        if ([string]$entry.sha256 -notmatch '^[0-9a-fA-F]{64}$' -or [string]$entry.bytes -notmatch '^\d+$') { return $false }
        return ((New-Object IO.FileInfo -ArgumentList $path).Length -eq [long]$entry.bytes -and
                (Get-FileHash -Algorithm SHA256 -LiteralPath $path -ErrorAction Stop).Hash -eq [string]$entry.sha256)
    } catch { return $false }
}

# Files a user put into the pack folder $root ($w: the look at it): not in its pack.json's list, or not as that list says. In a
# pack that waits to be put in place the list stands in fresing_ready.json too. No list to read: every file counts as the
# user's (what the other pack has too is not copied again). The same rule as the app (core/assets_install.py own_files).
function Own-PackFiles([string]$root, $w) {
    $listed = Pack-List $root
    if ($null -eq $listed) { $listed = Pack-List $root "fresing_ready.json" }
    foreach ($rel in $w.Files) {
        if (Is-PackMark $rel) { continue }
        if ($null -eq $listed -or -not $listed.ContainsKey($rel) -or -not (Is-PackFile (Full-Path $root $rel) $listed[$rel])) { $rel }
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

# Task 0990a: a place the installer writes to is never a link: what it leads to is somebody else's. Only the link goes
function Own-Place([string]$path) {
    if (-not (Is-Link $path)) { return }
    if ([IO.File]::GetAttributes($path) -band [IO.FileAttributes]::Directory) { [IO.Directory]::Delete($path) } else { [IO.File]::Delete($path) }
    Write-Host "   $path was a link: what it leads to stays as it is"
}

# Task 0960: a folder a zip is unpacked in ("_unpack", "_assets_unpack"). It says itself which names the zip holds, so only
# those are cleared; when something else is in it, it stays and the next one gets a number ("_unpack2")
function Unpack-Folders([string]$base) {
    return @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force | Where-Object { $_.Name -match "^$base\d*$" -and -not (Is-LinkItem $_) })
}
function New-Unpack([string]$base, [string]$zip, [switch]$Sums) {
    $p = Join-Path $InstallDir $base
    for ($n = 2; Is-There $p; $n++) { $p = Join-Path $InstallDir "$base$n" }
    [void][IO.Directory]::CreateDirectory($p)
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $z = [System.IO.Compression.ZipFile]::OpenRead($zip)
    try { [IO.File]::WriteAllLines((Join-Path $p $UnpackList), [string[]]@(List-OfZip $z "" -Sums:$Sums)) } finally { $z.Dispose() }
    return $p
}
# File by file, each under its name only when it is whole: what is there under a name of the zip and is not as the zip says is
# somebody else's
function Expand-Into([string]$zip, [string]$dir) {
    $root = [IO.Path]::GetFullPath($dir) + [IO.Path]::DirectorySeparatorChar
    $z = [System.IO.Compression.ZipFile]::OpenRead($zip)
    try {
        foreach ($e in $z.Entries) {
            $to = [IO.Path]::GetFullPath((Full-Path $dir $e.FullName.Replace('\', '/')))
            if (-not $to.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) { throw "$zip holds a name that leads out of its folder: $($e.FullName)" }
            if ($e.FullName -match '[/\\]$') { [void][IO.Directory]::CreateDirectory($to); continue }
            [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
            $part = Join-Path $dir $UnpackPart
            [System.IO.Compression.ZipFileExtensions]::ExtractToFile($e, $part, $true)
            [IO.File]::Move($part, $to)
        }
    } finally { $z.Dispose() }
}
# $names: what to go by when the folder does not say it (an installer before 0960 that was stopped)
function Clear-Unpack([string]$base, $names) {
    foreach ($d in (Unpack-Folders $base)) {
        $w = Walk-Folder $d.FullName
        $list = Read-List (Join-Path $d.FullName $UnpackList)
        if ($script:Held) { $list = Read-List (Join-Path $d.FullName $UnpackList) }
        if ($script:Held) {
            Write-Host "   $($d.FullName) stays: its list cannot be read now" -ForegroundColor Yellow
            continue
        }
        if ($null -eq $list) { $list = $names }
        $ours = @($w.Files | Where-Object { $_ -ne $UnpackList -and (Is-UnpackFile $d.FullName $_ $list $w.Stamp[$_]) })
        $held = @(Remove-Files $d.FullName $ours $w)
        if (-not $held.Count -and -not $w.Unread.Count) { $held = @(Remove-Files $d.FullName @($UnpackList | Where-Object { $w.Stamp.ContainsKey($_) }) $w) }
        Remove-EmptyFolders $d.FullName $w
        if (Is-There $d.FullName) { Write-Host "   $($d.FullName) stays: it holds files that are not from the download, or that cannot be read or removed now" -ForegroundColor Yellow }
    }
}

function First-Names($names) { return ((@($names | Select-Object -First 5) -join ", ") + $(if (@($names).Count -gt 5) { " and $(@($names).Count - 5) more" })) }
# (a file that could not keep its name: say what it is called now)
function Say-NewName([string]$rel, [string]$dst) {
    if ([IO.Path]::GetFileName($dst) -ne $rel.Split([char[]]'/')[-1]) { Write-Host "   Your $rel is kept as $dst" }
}

$BlenderDir = Join-Path $InstallDir "blender-$BlenderVersion-windows-x64"
$BlenderExe = Join-Path $BlenderDir "blender.exe"
$Portable   = Join-Path $BlenderDir "portable"

# A start picture (or code) of the user's own in the app's layout is kept beside the new one. The app's are those of the installed
# extension and of this version - asked while the older extension is still there; one that is damaged and has none to compare with
# makes nothing the app's (task 0990a)
$TemplateSrc = Join-Path $Here "app_template\fresing_render"     # the same files ship inside the extension
$TemplateDst = Join-Path $Portable "scripts\startup\bl_app_templates_user\fresing_render"
$LayoutSeen = @{}                                                # (those that were the app's at the first look, as they were then)
function Keep-OwnLayout {
    if (Is-Link $TemplateDst) {                                  # (never through a link: only the link goes)
        [IO.Directory]::Delete($TemplateDst)
        Write-Host "   $TemplateDst was a link: the folder it leads to stays as it is"
    }
    $from = @($TemplateSrc) + @("user_default", "fresing" | ForEach-Object { Join-Path $Portable "extensions/$_/fresing_render/app_template_files" })
    foreach ($name in "splash.png", "__init__.py") {
        $file = Join-Path $TemplateDst $name
        $now = Stamp-Of $file
        if ($null -eq $now -or $now -eq $LayoutSeen[$name]) { continue }
        if (Is-LayoutFile $file $from) { $LayoutSeen[$name] = $now; continue }
        $keep = Free-Name $file $TemplateDst ($name -replace '^(.*)(\.\w+)$', '$1 (own)$2')
        if (Is-There $keep) { [IO.File]::Delete($file) } else { [IO.File]::Move($file, $keep) }          # (there: the same file)
        Write-Host "   The $(if ($name -eq 'splash.png') { 'start picture' } else { 'layout''s __init__.py' }) may be your own: it is kept as $keep"
    }
}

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
# only emptied once the settings are in the new one. "_unpack" never holds settings, so what a zip put there can be cleared.
$ListFile = "$BlenderDir.files.txt"
function New-OldName {
    $p = "$BlenderDir.old"
    for ($n = 2; Is-There $p; $n++) { $p = "$BlenderDir.old$n" }
    return $p
}
function Names-Unpacked {
    $names = New-Object 'System.Collections.Generic.Dictionary[string,string]' ([StringComparer]::OrdinalIgnoreCase)
    $list = Read-List $ListFile
    if ($null -ne $list) { foreach ($n in $list.Keys) { $names["$(Split-Path -Leaf $BlenderDir)/$n"] = $list[$n] } }
    return $names
}
# an installer before 0943 that was stopped may have left the only settings in "_unpack": out of there first. A folder that
# cannot be read may hold them: nothing is done then
foreach ($d in (Unpack-Folders "_unpack")) {
    $w = Walk-Folder $d.FullName
    if ($w.Unread.Count -and -not ((Test-Path -LiteralPath $BlenderExe) -and (Test-Path -LiteralPath $Portable))) {
        throw ("$(Full-Path $d.FullName $w.Unread[0]) cannot be read. An interrupted repair may have left your settings in it, so " +
               "nothing was changed. Restart the PC and run the installer again; if it says the same, look into that folder.")
    }
    foreach ($rel in @($w.Folders | Where-Object { $_ -match '^[^/]+/portable$' })) {
        Step "Taking the settings out of an interrupted repair"
        $safe = New-OldName
        New-Item -ItemType Directory -Force -Path $safe | Out-Null
        Retry { Move-Folder (Full-Path $d.FullName $rel) (Join-Path $safe "portable") } "Keeping the old settings"
    }
}

if (Test-Path -LiteralPath $BlenderExe) {
    Step "Blender $BlenderVersion is already installed"
    # an install from before the list of Blender's files (task 0943), or with names only (0960): the list that ships with the app
    $have = Read-List $ListFile
    $sized = $false
    if ($null -ne $have) { foreach ($v in $have.Values) { $sized = [bool]$v; break } }
    $shipped = Join-Path $Here (Split-Path -Leaf $ListFile)
    if (-not $sized -and (Test-Path -LiteralPath $shipped)) {
        try {
            Copy-Item -LiteralPath $shipped -Destination "$ListFile.new" -Force
            Move-Item -LiteralPath "$ListFile.new" -Destination $ListFile -Force
        } catch { }
    }
    Clear-Unpack "_unpack" (Names-Unpacked)
} else {
    if (Is-Link $BlenderDir) {
        throw ("$BlenderDir is a link to another folder and holds no blender.exe there. Your settings may be in that folder, so nothing was " +
               "changed. Put the folder itself back in place of the link, then run the installer again.")
    }
    $zip = Join-Path $Here $BlenderZipName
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
        }
    }
    # (the one in the install folder is a download; one beside the installer is the user's: task 0960, not by how the path begins)
    $ZipIsOurs = [string]::Equals((Split-Path -Parent $zip), $InstallDir, [StringComparison]::OrdinalIgnoreCase) -and
        -not [string]::Equals($Here, $InstallDir, [StringComparison]::OrdinalIgnoreCase)
    Step "Checking the download"
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash.ToLower()
    if ($hash -ne $BlenderSha256) {
        if ($ZipIsOurs) { Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue }
        if ($ZipIsOurs) {
            throw "The Blender download was damaged (checksum mismatch). Run the installer again."
        }
        throw "The Blender zip next to the installer ($zip) is damaged or the wrong version. Delete or replace it, then run the installer again."
    }
    Step "Unpacking Blender"
    # Unpack into a staging folder first: the Blender folder only appears once it is complete,
    # so an interrupted unpack is redone on the next run instead of looking "installed".
    # which files are Blender's (tasks 0943, 0960: a repair and the uninstaller leave every other file alone)
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $z = [System.IO.Compression.ZipFile]::OpenRead($zip)
    try { $names = @(List-OfZip $z "blender-$BlenderVersion-windows-x64/") } finally { $z.Dispose() }
    [IO.File]::WriteAllLines("$ListFile.new", [string[]]$names)
    Move-Item -LiteralPath "$ListFile.new" -Destination $ListFile -Force
    Clear-Unpack "_unpack" (Names-Unpacked)
    $Staging = New-Unpack "_unpack" $zip
    Expand-Into $zip $Staging
    $unpacked = Join-Path $Staging "blender-$BlenderVersion-windows-x64"
    if (-not (Test-Path -LiteralPath (Join-Path $unpacked "blender.exe"))) { throw "The Blender zip did not contain blender.exe" }
    # damaged earlier install (e.g. blender.exe quarantined): it makes way as it is, settings and all
    if (Test-Path -LiteralPath $BlenderDir) { Retry { Move-Folder $BlenderDir (New-OldName) } "Putting the damaged Blender folder aside" }
    Retry { Move-Folder $unpacked $BlenderDir } "Moving Blender into place"
    Clear-Unpack "_unpack" (Names-Unpacked)
    if (-not (Test-Path -LiteralPath $BlenderExe)) { throw "Blender was not unpacked to $BlenderDir" }
    if ($ZipIsOurs) { Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue }
}

# Portable mode: settings live next to blender.exe, separate from any other Blender.
# The settings (extension, preferences, library paths, cache) come over from a folder that made way: a damaged one
# ("...old") or the previous Blender's. Then what is Blender's own in it goes. Runs at every install, so it
# also ends a repair that was stopped. A Blender folder that is not the app's own is never touched.
$aside = @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force |
    Where-Object { $_.Name -match '^blender-[\d.]+-windows-x64\.old\d*$' -and -not (Is-LinkItem $_) })
$older = @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force |
    Where-Object { $_.Name -match '^blender-[\d.]+-windows-x64$' -and $_.Name -ne (Split-Path -Leaf $BlenderDir) -and -not (Is-LinkItem $_) -and (Is-OurBlender $InstallDir $_.Name) })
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
    if ($null -eq $list) {
        # (task 0960: never a guess by folder and kind)
        Write-Host "   $($old.FullName) stays whole: there is no list of its files, so yours cannot be told from Blender's. Look into it and delete it by hand" -ForegroundColor Yellow
        continue
    }
    $w = Walk-Folder $old.FullName
    $mine = @($w.Files | Where-Object { $_ -notmatch '^portable/' -and (Is-BlenderFile $_ $list $w.Stamp[$_]) })
    if (($old.Name -replace '\.old\d*$', '') -eq (Split-Path -Leaf $BlenderDir)) {
        # this version's folder made way: files of the user's own go back to the place they had
        $went = @()
        foreach ($rel in @($w.Files | Where-Object { $_ -notmatch '^portable/' -and -not (Is-BlenderFile $_ $list $w.Stamp[$_]) })) {
            $to = Full-Path $BlenderDir $rel
            if (Is-There $to) { continue }
            try {
                [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
                [IO.File]::Move((Full-Path $old.FullName $rel), $to)
                $went += $rel
            } catch { }
        }
        if ($went.Count) { Write-Host "   $($went.Count) file(s) of your own are back in their place in ${BlenderDir}: $(First-Names $went)" }
    }
    # (what marks the folder as the app's goes last: a stop here is finished at the next run)
    $marks = '^(Fresing Render\.exe|fresing-render-exe\.json|Uninstall Fresing Render\.lnk)$'
    $held = @(Remove-Files $old.FullName @($mine | Where-Object { $_ -notmatch $marks }) $w)
    if (-not $held.Count -and -not $w.Unread.Count) { $held = @(Remove-Files $old.FullName @($mine | Where-Object { $_ -match $marks }) $w) }
    Remove-EmptyFolders $old.FullName $w
    if (Test-Path -LiteralPath $old.FullName) {
        $what = if ($held.Count) { "files in use" } elseif ($w.Unread.Count) { "a folder that cannot be read: $($w.Unread[0])" } else { "files that are not Blender's, or older settings" }
        Write-Host "   $($old.FullName) stays: it still holds $what" -ForegroundColor Yellow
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

# Task 0960: Blender replaces the extension's folder whole. Files of the user's own in it wait in "_own_files" meanwhile and go
# back to their place (a stop in between: the next run takes them back)
$OwnWait = Join-Path $InstallDir "_own_files"
function Move-Own([string]$from, [string]$to, [string]$rel, [switch]$Link) {
    $src = Full-Path $from $rel
    $dst = Free-Name $(if ($Link) { "" } else { $src }) $to $rel
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dst))
    Say-NewName $rel $dst
    if ($Link) { [IO.Directory]::Move($src, $dst); return }
    if (-not (Is-There $dst)) { [IO.File]::Move($src, $dst); return }
    $dst                                                                     # (there: the same file, byte for byte)
}
# (a link there may lead back to the extension's own folder: the "copy" would be the file itself)
function Own-Waiting {
    foreach ($d in "", "/user_default", "/user_default/fresing_render", "/fresing", "/fresing/fresing_render") { Own-Place (Full-Path $InstallDir "_own_files$d") }
}
function Put-OwnBack {
    Own-Waiting
    if (-not (Is-There $OwnWait)) { return }
    $w = Walk-Folder $OwnWait
    $from = '^(user_default|fresing)/fresing_render/'                        # (what was taken out below; anything else in it stays)
    foreach ($rel in @($w.Files | Where-Object { $_ -match $from })) {
        try {
            if (Move-Own $OwnWait $ExtRoot $rel) { Remove-Files $OwnWait @($rel) $w | Out-Null }
        } catch { }
    }
    foreach ($rel in @($w.Links | Where-Object { $_ -match $from })) { try { Move-Own $OwnWait $ExtRoot $rel -Link } catch { } }
    Remove-EmptyFolders $OwnWait $w
    if (Is-There $OwnWait) { Write-Host "   Files of your own from the extension's folder are in $OwnWait (they could not go back to their place)" -ForegroundColor Yellow }
}
# (asked right before each step in which Blender replaces a folder: a start of Blender lies in between)
function Take-OwnOut {
  Own-Waiting
  foreach ($repo in "user_default", "fresing") {
    $dir = Join-Path $ExtRoot "$repo/fresing_render"
    if (-not (Test-Path -LiteralPath $dir) -or (Is-Link $dir)) { continue }
    # (looked at again until a look finds nothing of the user's: moving some takes time in which others are saved)
    for ($look = 0; $look -lt 5; $look++) {
    $w = Walk-Folder $dir
    if ($w.Unread.Count) { throw "$(Full-Path $dir $w.Unread[0]) cannot be read, and it would go with the older version. Restart the PC and run the installer again; if it says the same, look into that folder." }
    $info = Extension-Info $dir
    if ($info.Kind -eq "held") { throw "$(Full-Path $dir $ExtensionList) cannot be read now, so your own files in that folder cannot be told apart. Restart the PC and run the installer again." }
    $wait = Join-Path $OwnWait "$repo/fresing_render"
    $own = @($w.Files | Where-Object { -not (Is-ExtensionFile $_ $info $w.Stamp[$_]) })
    foreach ($rel in $own) { [void](Move-Own $dir $wait $rel) }
    foreach ($rel in $w.Links) { Move-Own $dir $wait $rel -Link }
    if (-not $own.Count -and -not $w.Links.Count) { break }
    }
  }
}
# Task 0973: an in-app update that was stopped half-way left a note and a safety copy. The update helper (a copy of it lies there
# too) puts a whole version back first, so this install starts from one. It could not: the copy stays, the install goes on.
$UpdateDir = Join-Path $Portable "config\fresing_update"
$StopNote = Join-Path $UpdateDir "backup\not_put_back.json"
$StopHelper = Join-Path $UpdateDir "update_helper.py"
$BlenderPython = Join-Path $BlenderDir "$BlenderSeries\python\bin\python.exe"
if ((Test-Path -LiteralPath $StopNote) -and (Test-Path -LiteralPath $StopHelper) -and (Test-Path -LiteralPath $BlenderPython)) {
    Step "Putting right what a stopped update left (up to two minutes)"
    $old = $ErrorActionPreference; $ErrorActionPreference = "Continue"
    $global:LASTEXITCODE = 1
    & $BlenderPython -I -X utf8 $StopHelper --here $UpdateDir (Join-Path $ExtRoot "user_default\fresing_render") (Join-Path $Portable "scripts\startup\bl_app_templates_user\fresing_render") 2>&1 | Out-Null
    $mended = $LASTEXITCODE
    $ErrorActionPreference = $old
    if ($mended -eq 3) { throw "Fresing Render is installing an update right now. Wait until it is done, then run the installer again." }
    if ($mended -eq 0) { Write-Host "   A whole version stands again" } else { Write-Host "   That did not work; its safety copy stays in $UpdateDir\backup. The install goes on" -ForegroundColor Yellow }
}
# Task 0973: Blender's installer leaves its lock behind when it is ended half-way (a power cut) and then refuses every later
# install ("lock is held by other session"). No Blender of this folder runs now (asked at the start): the lock is nobody's.
foreach ($repo in "user_default", "fresing") {
    Remove-Item -LiteralPath (Join-Path $ExtRoot "$repo\.blender_ext\index.lock") -Force -ErrorAction SilentlyContinue
}
Put-OwnBack
Keep-OwnLayout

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
    Take-OwnOut
    if (Test-Path -LiteralPath (Installed-Manifest "fresing")) {
        Invoke-Blender @("--command", "extension", "remove", "fresing.fresing_render") "Removing the old copy" -AllowFailure | Out-Null
    }
    Invoke-Blender @("--command", "extension", "repo-remove", "fresing") "Removing the old update repository" -AllowFailure | Out-Null
}

Step "Installing $($zipExt.Name)"
Take-OwnOut
Invoke-Blender @("--command", "extension", "install-file", "--repo", "user_default", "--enable", $zipExt.FullName) "Installing the extension" | Out-Null
$Manifest = Installed-Manifest "user_default"
Put-OwnBack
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
if (-not (Test-Path -LiteralPath (Join-Path $TemplateSrc "__init__.py"))) {
    throw "The app_template folder is missing next to the installer: unzip the whole folder and run Install.bat again."
}
# (only the layout's own files are replaced; a file somebody put there stays, task 0960; one of his under such a name was kept
# above, and one he saved since then is kept here)
Keep-OwnLayout
$w = Walk-Folder $TemplateDst
Remove-Files $TemplateDst @($w.Files | Where-Object { $_ -match $LayoutFiles -or $_ -match $Compiled }) $w | Out-Null
New-Item -ItemType Directory -Force -Path $TemplateDst | Out-Null
Get-ChildItem -LiteralPath $TemplateSrc | Copy-Item -Destination $TemplateDst -Recurse -Force

# Licence files next to the app (task 0206): Fresing Render's own licence, the notices and the licence texts of the
# libraries. They also ship inside the extension (the app's About window opens those); this copy is for whoever looks
# in the install folder. Blender's own "license" folder comes with the Blender zip as it is: check it is there.
$LicenceDst = Join-Path $InstallDir "licenses"
if (Test-Path -LiteralPath (Join-Path $Here "LICENSE")) {
    # (the app's licence texts are written over; a file somebody put there or saved over one of them stays: tasks 0943, 0960, 0990a)
    $made = Made-Install $InstallDir
    foreach ($d in $LicenceDst, (Join-Path $LicenceDst "third-party")) { Own-Place $d; New-Item -ItemType Directory -Force -Path $d | Out-Null }
    $texts = @("LICENSE", "THIRD-PARTY-NOTICES.md", "COMPANY-USE.md" | ForEach-Object { @{ Rel = $_; Src = (Join-Path $Here $_) } }) +
             @((Walk-Folder (Join-Path $Here "licenses/third-party")).Files | ForEach-Object { @{ Rel = "third-party/$_"; Src = (Full-Path (Join-Path $Here "licenses/third-party") $_) } })
    # (a text the older version had and this one has not goes: by the older one's own list)
    $now = Licence-Texts (Join-Path $Here "licenses/third-party")
    $dst = Join-Path $LicenceDst "third-party"
    $w = Walk-Folder $dst
    if ($now.Count) {
        Remove-Files $dst @((Licence-Texts $dst) | Where-Object { -not $now.Contains($_) -and $w.Stamp.ContainsKey($_) -and
            (Is-LicenceFile (Full-Path $dst $_) "third-party/$_" $w.Stamp[$_] $made @()) }) $w | Out-Null
    }
    foreach ($t in $texts) {
        if (-not (Test-Path -LiteralPath $t.Src)) { continue }
        $to = Full-Path $LicenceDst $t.Rel
        Own-Place $to
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
        if ((Is-There $to) -and -not (Same-File $t.Src $to) -and -not (Is-LicenceFile $to $t.Rel ([string](Stamp-Of $to)) $made @())) {
            $keep = Free-Name "" $LicenceDst ($t.Rel -replace '^(.*?)(\.\w+)?$', '$1 (own)$2')
            [IO.File]::Move($to, $keep)
            Write-Host "   $to may be your own: it is kept as $keep"
        }
        Copy-Item -LiteralPath $t.Src -Destination $to -Force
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
    Own-Place $UrlFile
    @{ url = $UpdateUrl } | ConvertTo-Json | Set-Content -LiteralPath $UrlFile -Encoding UTF8
}
$UpdateFrom = "GitHub (newest release)"
if (Test-Path -LiteralPath $UrlFile) {
    try { $UpdateFrom = (Get-Content -LiteralPath $UrlFile -Raw | ConvertFrom-Json).url } catch { $UpdateFrom = "?" }
}

Own-Place (Join-Path $InstallDir "set_prefs.py")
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

# The user's own files (and links) of the pack folder $Old into $New, then what is left of $Old goes: the pack's own files as
# they were when they were looked at and the user's as they were when they were copied. Anything else stays, and is named. A
# file that could not be copied or a folder that cannot be read: nothing goes, the next run tries again.
# A pack folder that is a link: its files are copied, only the link goes. Answers True when $Old is gone.
function Carry-PackFiles([string]$Old, [string]$New) {
    if (Is-Link $New) {
        Write-Host "   $Old stays: $New is a link, and it may lead back to it. Put the folder itself in place of the link, then run Install.bat again" -ForegroundColor Yellow
        return $false
    }
    $w = Walk-Folder $Old
    $link = Is-Link $Old
    $lost = @($w.Unread | ForEach-Object { if ($_) { $_ } else { "." } })
    $came = @()
    foreach ($rel in @(Own-PackFiles $Old $w)) {
        try {
            $src = Full-Path $Old $rel
            $w.Stamp[$rel] = [string](Stamp-Of $src)
            $to = Free-Name $src $New $rel
            if (-not (Is-There $to)) { $w.Stamp[$rel] = Copy-Whole $src $to; $came += $rel; Say-NewName $rel $to }
        } catch { $lost += $rel }
    }
    foreach ($rel in $w.Links) {
        if ($link) { $lost += $rel; continue }
        try {
            $to = Free-Name "" $New $rel
            [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($to))
            [IO.Directory]::Move((Full-Path $Old $rel), $to)                      # the link itself, not what it leads to
            $came += $rel
            Say-NewName $rel $to
        } catch { $lost += $rel }
    }
    if ($came.Count) { Write-Host "   $($came.Count) file(s) or folder(s) of your own from $Old are in ${New}: $(First-Names $came)" }
    if ($lost.Count) {
        Write-Host "   $($lost.Count) file(s) or folder(s) of your own stay in $Old (they could not be read or copied, for example $($lost[0])): move them out by hand" -ForegroundColor Yellow
        return $false
    }
    if ($link) {
        [IO.Directory]::Delete($Old)
        Write-Host "   $Old was a link: the folder it leads to stays as it is"
        return $true
    }
    # (pack.json last: a stop in between is still told apart)
    $held = @(Remove-Files $Old @($w.Files | Where-Object { $_ -ne "pack.json" }) $w)
    $more = @((Walk-Folder $Old).Files | Where-Object { $_ -ne "pack.json" })
    if (-not $held.Count -and -not $more.Count) { Remove-Files $Old @($w.Files | Where-Object { $_ -eq "pack.json" }) $w | Out-Null }
    Remove-EmptyFolders $Old $w
    if (-not (Is-There $Old)) { return $true }
    Write-Host "   $Old stays$(if ($more.Count) { " (it holds $($more[0]))" }): the $(if ($Old -like '*.new') { "app's next start" } else { "next Install.bat" }) looks at it again" -ForegroundColor Yellow
    return $false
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
try {
    Clear-Unpack "_assets_unpack" $null                       # (left by a stop)
    # a swap that was stopped (this installer's or the app's): the pack goes back, or its own files go along (task 0943)
    if (Test-Path -LiteralPath $OldPack) {
        if (-not (Test-Path -LiteralPath $AssetsDir)) {
            Retry { Move-Folder $OldPack $AssetsDir } "Putting the older pack back"
        } else {
            Carry-PackFiles $OldPack $AssetsDir | Out-Null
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
            $Stage = New-Unpack "_assets_unpack" $zip -Sums
            Expand-Into $zip $Stage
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
                Carry-PackFiles $OldPack $AssetsDir | Out-Null
            }
            Clear-Unpack "_assets_unpack" $null
            if (-not $fromHere) { Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue }
            # a downloaded pack the app keeps for its next start is not newer than this one any more
            $Staged = Join-Path $InstallDir "Fresing Assets.new"
            if ((Test-Path -LiteralPath $Staged) -and -not ((Pack-Version $Staged) -and ([version](Pack-Version $Staged) -gt [version]$pv))) {
                Carry-PackFiles $Staged $AssetsDir | Out-Null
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
Own-Place $Launcher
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
Own-Place $IconFile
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
Own-Place $Tools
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
    MakeShortcut (Join-Path $Tools "PC check (heavy).lnk") $BlenderExe "--background --python `"$PcCheck`" -- `"$Desktop`" heavy" "Load this PC like real work: a big machine, 4K pictures and a 10 second video (about 10 to 20 minutes). Cancel it in the app: Help > Something is wrong > Cancel beside PC check"
    # Stress (task 0315): a made-up 10,000-part model, every heavy action timed; 10-20 minutes. Started on purpose.
    MakeShortcut (Join-Path $Tools "PC check (stress).lnk") $BlenderExe "--background --python `"$PcCheck`" -- `"$Desktop`" stress" "Stress test with a made-up 10,000-part model: every heavy action timed and compared with the last Stress run (takes long: about 10 to 20 minutes). Cancel it in the app: Help > Something is wrong > Cancel beside PC check"
}

# The user guide lives inside the installed extension (Help > User guide opens the same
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
Own-Place $ShortcutScript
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
    Own-Place $UninstallDst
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
Own-Place (Join-Path $InstallDir "installed.txt")
Set-Content -LiteralPath (Join-Path $InstallDir "installed.txt") -Value "Fresing Render $ver installed $(Get-Date -Format s)`r`nBlender $BlenderVersion`r`nUpdates from: $UpdateFrom$AssetsMark"

Write-Host ""
Write-Host "Done. Start 'Fresing Render' from the Desktop." -ForegroundColor Green
Write-Host "New versions: the app shows 'Update available' at start-up; one click on Update now installs them."
Write-Host "Tip: run the self-test once (in the app: Help > Something is wrong > Self-test); it writes a report on the Desktop."
Write-Host "After an update: Help > Something is wrong > PC check tests every main function on this PC."
Write-Host "Self-test, PC checks, safe start and user guide are also shortcuts in $Tools"
Write-Host "To remove Fresing Render later: Settings > Apps > Installed apps, or 'Uninstall Fresing Render' in $InstallDir"
