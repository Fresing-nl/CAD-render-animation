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

  Only what the installer, Blender and the app put into the install folder goes (tasks 0943, 0960): a list made once, before
  anything is touched. Anything else - a project saved there, also in Blender's or the settings folders - stays where it is,
  the folder with it, and it is named. A folder that cannot be read stays whole; Uninstall can then be run again.

  The Fresing assets pack (task 0358) lies in the install folder and goes with it. Files someone put into its folder
  themselves (not in the pack's own list; a list that cannot be read: every file) are asked about with -Ask: Y removes them too, anything else keeps them -
  moved to Documents\Fresing Render\Own files from Fresing Assets before anything is removed. Without -Ask (Settings,
  the quiet command) they are kept the same way, without a question. -OwnFiles keep|remove is that answer, handed to the copy in %TEMP%
  with -OwnList, the list of the files that were asked about: only those go.
#>
param([string]$InstallDir = (Join-Path $env:LOCALAPPDATA "FresingRender"), [switch]$Pause, [switch]$FromTemp, [switch]$Ask,
      [string]$OwnFiles = "", [string]$OwnList = "")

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

# Task 0358: files someone put into the Fresing assets pack's folder (Own-PackFiles above): the pack, an older one the
# installer or the app kept for own files, a newer one that waits for the app's next start. Each with the one look at it
$Packs = @()
foreach ($p in @(@("Fresing Assets", ""), @("Fresing Assets.old", "from the older pack/"), @("Fresing Assets.new", "from the waiting pack/"))) {
    $dir = Join-Path $InstallDir $p[0]
    if ([IO.Directory]::Exists($dir) -and -not (Is-Link $dir)) {
        $w = Walk-Folder $dir
        $Packs += @{ Name = $p[0]; Dir = $dir; To = $p[1]; Look = $w; Own = @(Own-PackFiles $dir $w) }
    }
}
# a folder in which the app was preparing a pack when it was stopped, without the zip's list (or one with sizes only, before task
# 0990a: a size does not say whose a file is): a pack like the others
foreach ($d in @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force -ErrorAction SilentlyContinue)) {
    if ($d.Name -notmatch '^Fresing Assets\.part(-\d+)?$' -or (Is-LinkItem $d)) { continue }
    if (Is-There (Join-Path $d.FullName $UnpackList)) {
        $list = Read-List (Join-Path $d.FullName $UnpackList)
        if ($null -eq $list -or @($list.Values | Where-Object { $_ -match "`t" }).Count) { continue }
    }
    $w = Walk-Folder $d.FullName
    $Packs += @{ Name = $d.Name; Dir = $d.FullName; To = "from the unpacked pack/"; Look = $w; Own = @(Own-PackFiles $d.FullName $w) }
}
# what goes with a Y: the files that were shown, as they were then - never one that is found later (task 0960)
$Yes = @{}
if ($OwnList) {
    try { foreach ($line in [IO.File]::ReadAllLines($OwnList)) { $n, $s = $line.Split([char[]]"`t", 2); $Yes[$n] = $s } } catch { $Yes = @{} }
} else { foreach ($p in $Packs) { foreach ($rel in $p.Own) { $Yes["$($p.Name)/$rel"] = $p.Look.Stamp[$rel] } } }
$OwnCount = 0
foreach ($p in $Packs) { $OwnCount += $p.Own.Count }
if (-not $OwnFiles) {
    $OwnFiles = "keep"
    if ($OwnCount -and $Ask) {
        $p = @($Packs | Where-Object { $_.Own.Count })[0]
        Write-Host ""
        if ($null -eq (Pack-List $p.Dir)) {
            Write-Host "The list of the Fresing assets pack cannot be read, so your own files in $($p.Dir) cannot be told from the pack's ($OwnCount file(s))."
        } else {
            Write-Host "You put $OwnCount file(s) of your own into $($p.Dir) (for example $($p.Own[0]))."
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
    if ($OwnFiles -eq "remove") {
        [IO.File]::WriteAllLines("$copy.txt", [string[]]@($Yes.Keys | ForEach-Object { "$_`t$($Yes[$_])" }))
        $argList += @("-OwnList", "$copy.txt")
    }
    & powershell.exe @argList
    $code = $LASTEXITCODE
    Remove-Item -LiteralPath "$copy.txt" -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $copy -Force -ErrorAction SilentlyContinue
    exit $code
}

if ($OwnFiles -eq "remove") {
    $OwnCount = 0
    foreach ($p in $Packs) {
        $p.Own = @($p.Own | Where-Object { $Yes["$($p.Name)/$_"] -ne $p.Look.Stamp[$_] })
        $OwnCount += $p.Own.Count
    }
}

Write-Host "Removing Fresing Render from $InstallDir" -ForegroundColor Cyan
Write-Host "Your projects (.blend files), renders and backups are kept, also those in this folder."
Write-Host "The app's settings go, with the set-ups and presets saved in it. Other add-ons in its Blender stay."

$running = Get-Process -Name blender, blender-launcher, "Fresing Render" -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -and $_.Path.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase) }
if ($running) {
    Write-Host "Fresing Render is still open. Close it first, then run Uninstall again." -ForegroundColor Yellow
    Finish 1
}

# Task 0960: the list of what goes, made once and here, before anything is copied or removed. What the installer, Blender and
# the app put into the install folder; everything else is the user's.
# An install from before the list of Blender's files gets the one that ships with the app, so a second Uninstall has it too
$Blenders = @{}
$Locked = @()                                                # lists that are there and cannot be read now: whose files these are is not known
function Has-Sizes($list) { if ($null -ne $list) { foreach ($v in $list.Values) { return [bool]$v } }; return $false }
foreach ($d in @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force -ErrorAction SilentlyContinue)) {
    if ($d.Name -match '^blender-[\d.]+-windows-x64(\.old\d*)?$' -and -not (Is-LinkItem $d) -and (Is-OurBlender $InstallDir $d.Name)) {
        $list = Blender-List $InstallDir $d.Name
        $Blenders[$d.Name] = @{ Name = $d.Name; List = $list; Extensions = @{}; Backups = @{} }
        $file = Full-Path $InstallDir (($d.Name -replace '\.old\d*$', '') + ".files.txt")
        if ($null -eq $list) {
            # (refused for a moment only: the next look has it)
            $list = Blender-List $InstallDir $d.Name
            $Blenders[$d.Name].List = $list
            if ($null -eq $list) { [void](Read-List $file); if ($script:Held) { $Locked += [IO.Path]::GetFileName($file) } }
        }
        if ((Has-Sizes $list) -and -not (Has-Sizes (Read-List $file))) {
            try { [IO.File]::WriteAllLines($file, [string[]]@($list.Keys | ForEach-Object { "$_`t$($list[$_])" })) } catch { }
        }
        foreach ($e in @(Get-ChildItem -LiteralPath (Join-Path $d.FullName "portable/extensions") -Directory -Force -ErrorAction SilentlyContinue)) {
            $info = Extension-Info (Join-Path $e.FullName "fresing_render")
            $Blenders[$d.Name].Extensions[$e.Name] = $info
            if ($info.Kind -eq "held") { $Locked += "$($d.Name)/portable/extensions/$($e.Name)/fresing_render/$ExtensionList" }
        }
        # the safety copy of an update (update_helper.py): an extension like the installed one
        foreach ($e in @(Get-ChildItem -LiteralPath (Join-Path $d.FullName "portable/config/fresing_update/backup") -Directory -Force -ErrorAction SilentlyContinue)) {
            $Blenders[$d.Name].Backups[$e.Name] = Extension-Info $e.FullName
        }
    }
}
$Look = Walk-Folder $InstallDir
$UnpackLists = @{}
foreach ($d in @($Look.Folders | Where-Object { $_ -match '^(_unpack\d*|_assets_unpack\d*|Fresing Assets\.part(-\d+)?)$' })) {
    $UnpackLists[$d] = Read-List (Full-Path $InstallDir "$d/$UnpackList")
    if ($script:Held) { $UnpackLists[$d] = Read-List (Full-Path $InstallDir "$d/$UnpackList") }
    if ($script:Held) { $Locked += "$d/$UnpackList" }
}
$ToolFiles = '^(Self test|PC check \((quick|full|heavy|stress)\)|Safe start|User guide)\.lnk$|^Uninstall-FresingRender\.ps1(\.new)?$'
$TopFiles = '^(installed\.txt|set_prefs\.py|set_shortcuts\.py|selftest_launcher\.py|fresing-render\.ico(\.[\d.]+\.new)?|Uninstall Fresing Render\.lnk|blender-[\d.]+-windows-x64\.(zip(\.part)?|files\.txt(\.new)?)|FresingAssets-[\d.]+\.zip(\.part)?|BIT[0-9A-F]+\.tmp)$'
# The portable folder: Blender's and the app's settings. Task 0990a: each file by the name Blender or the app gives it, or - where
# names are free (a cache, a kit, a preset) - by a kind that only they write there. Never "everything in this folder": a folder
# or the beginning of a name does not say whose a file is. (-cmatch: they write their names in small letters.)
# $rel: the path in the portable folder, $b: the Blender it belongs to
$Half = '(\.[\w-]+)*\.(tmp|part|new|partial)'                     # what a file is called while it is written
$SettingsNames = @(
    '^config/(fresing_render/)?((startup|userpref)\.blend(\d+|@)?|bookmarks\.txt|recent-files\.txt|recent-searches\.txt|platform_support\.txt|stale-pending)$',
    "^config/fresing_[a-z0-9_]+\.(json|log)(\.old|\.bak|\.broken|\.newer|$Half)?$", '^config/\.fresing_locations-\w+\.tmp$',
    "^config/fresing_update/((status|progress|installing|plan|mend)\.json($Half)?|update\.log(\.old|$Half)?|update example\.log|update_helper\.py($Half)?|update_window\.(py|ico)($Half)?|backup/not_put_back\.json($Half)?)$",
    '^config/(fresing_update/(p\d+-)?fresing_render-|fresing_assets_update/(p\d+-)?FresingAssets-)[\d.]+(-\d+)?\.zip(\.part)?$',
    "^config/fresing_pccheck/((history|running)\.json($Half)?|last_run\.txt($Half)?|cancel\.flag|pictures/[^/]+/[a-z0-9_. -]+\.png)$",
    "^config/fresing_queue/(queue\.json(\.bak|\.lock|$Half)?|open_apps/app_\d+\.json($Half)?)$",
    "^config/fresing_queue/runs/[^/]+/((log|fingerprint)\.txt|(queue|status|done_\w+)\.json($Half)?|(stop|stop_now|(stop|skip|again)_\w+))$",
    '^config/fresing_demo_kits/[^/]+/.+\.(py|json|toml)$', "^config/fresing_setups/.+\.json($Half)?$",
    '^cache/(kernels|cycles)/.+\.(cubin|ptx|optixir|hipfb|spv|bin|zst|log|lock)$',
    "^(datafiles/fresing_render|extensions/\.user/[^/]+/fresing_render)/cache/.+\.(npz|npy|json|log)($Half)?$",
    "^(datafiles/fresing_render|extensions/\.user/[^/]+/fresing_render)/cache/[^/]+_[0-9a-f]{12}/textures/\d{3,}_[\w.-]+\.(png|jpe?g|webp|gif|bmp|tga|tiff?|exr|hdr|dds|ktx2?)$",
    # (the pictures the app keeps there, each kind in its own folder: shore and wake maps, the baked sea, gear, looks, vehicles)
    "^(datafiles/fresing_render|extensions/\.user/[^/]+/fresing_render)/cache/(shore/[0-9a-f]{8,}_\d+(_\w+)?\.exr|wake/wake_[0-9a-f]{8,}_(last|first|wide)\.exr|sea/[^/]+/([^/]+/t\d+_\d{4,}\.exr|projects\.txt)|(gear|asset)_pictures/v[\w.]+/(\.used|[^/]+_\d{2,4}\.png)|vehicle_pictures/o?[0-9a-f]{8,}\.png)($Half)?$",
    '^scripts/presets/.+\.(py|xml)$',
    "^extensions/(\.cache/compat\.dat|[^/]+/\.blender_ext/index\.(json|lock))($Half)?$",
    '^extensions/\.local/lib/[^/]+/site-packages/[^/]+\.dist-info/(RECORD|INSTALLER|REQUESTED)$')
function Is-SettingsFile([string]$rel, $b, [string]$stamp) {
    if ($rel -match $Compiled) { return ($rel -match '^(scripts/startup/bl_app_templates_user/fresing_render|config/fresing_(update|demo_kits/.+)|extensions/(\.local|[^/]+/fresing_render)(/.+)?)/__pycache__/[^/]+$') }
    foreach ($name in $SettingsNames) { if ($rel -cmatch $name) { return $true } }
    if ($rel -match '^(scripts/startup/bl_app_templates_user/fresing_render|config/fresing_update/backup/app_template[^/]*)/[^/]+$') { return $AppLayout.ContainsKey("$($b.Name)/portable/$rel") }
    # the safety copy of an update, the extension, and the libraries Blender unpacked for it: each by its own list
    if ($rel -match '^config/fresing_update/backup/(fresing_render[^/]*|kept)/(.+)$') {
        $copy, $in = $Matches[1], $Matches[2]
        return ($b.Backups.ContainsKey($copy) -and (Is-ExtensionFile $in $b.Backups[$copy] $stamp))
    }
    if ($rel -match '^extensions/([^/.][^/]*)/fresing_render/(.+)$') {
        $repo, $in = $Matches[1], $Matches[2]
        return ($b.Extensions.ContainsKey($repo) -and (Is-ExtensionFile $in $b.Extensions[$repo] $stamp))
    }
    if ($rel -match '^extensions/\.local/') {
        $at = "$($b.Name)/portable/$rel"
        return ($Wheels.ContainsKey($at) -and (Is-AsListed $Wheels[$at] $stamp (Full-Path $InstallDir $at)))
    }
    return $false                                                                          # (other add-ons: this app did not make them)
}
# (the libraries of the extensions, as each one's own RECORD lists them: a name, sha256=<base64>, a size)
$Wheels = New-Object 'System.Collections.Generic.Dictionary[string,string]' ([StringComparer]::OrdinalIgnoreCase)
foreach ($rel in $Look.Files) {
    if ($rel -notmatch '^(blender-[^/]+/portable/extensions/\.local/lib/[^/]+/site-packages/)[^/]+\.dist-info/RECORD$') { continue }
    $base = $Matches[1]
    try {
        foreach ($line in [IO.File]::ReadAllLines((Full-Path $InstallDir $rel))) {
            # (a file Blender 5.2.3 moved out of the library's "<name>.data/platlib": it writes the old path there letter by letter,
            # "x.dll,m,a,n,...", and the sum is lost. A name with the start of the file's own SHA-256 in it says it too)
            if ($line -match '^([^",/\\]+-([0-9a-f]{32})\.dll)((,.)+)$') {
                $name, $start, $was = $Matches[1], $Matches[2], $Matches[3]
                $dll = Full-Path $InstallDir ($base + $name)
                if ((($was -replace ',(.)', '$1') -replace '^[^/]+\.data/(platlib|purelib)/', '') -ne $name -or -not [IO.File]::Exists($dll)) { continue }
                $sum = (Get-FileHash -Algorithm SHA256 -LiteralPath $dll -ErrorAction SilentlyContinue).Hash
                if ($sum -and $sum.StartsWith($start, [StringComparison]::OrdinalIgnoreCase)) { $Wheels[$base + $name] = "$((New-Object IO.FileInfo -ArgumentList $dll).Length)`t`t$sum" }
                continue
            }
            if ($line -notmatch '^"?(.+?)"?,sha256=([\w-]{43}),(\d+)$') { continue }
            $sum = [BitConverter]::ToString([Convert]::FromBase64String($Matches[2].Replace('-', '+').Replace('_', '/') + "=")).Replace("-", "")
            $size, $name = $Matches[3], $Matches[1].Replace('\', '/')
            $Wheels[$base + $name] = "$size`t`t$sum"
        }
    } catch { }
}
# (the two files of the app's layout, also in an update's safety copy: the app's when an extension here brought them)
$AppLayout = @{}
$Brought = @($(if ($PSScriptRoot) { Join-Path $PSScriptRoot "app_template/fresing_render" }))
foreach ($b in $Blenders.Values) { foreach ($i in (@($b.Extensions.Values) + @($b.Backups.Values))) { $Brought += Join-Path $i.Dir "app_template_files" } }
foreach ($rel in $Look.Files) {
    if ($rel -match '^blender-[^/]+/portable/(scripts/startup/bl_app_templates_user/fresing_render|config/fresing_update/backup/app_template[^/]*)/([^/]+)$' -and
        $Matches[2] -match $LayoutFiles -and (Is-LayoutFile (Full-Path $InstallDir $rel) $Brought)) { $AppLayout[$rel] = $true }
}
# (the folders in the install folder that the installer and the app made)
function Is-OurTop([string]$top) {
    return ($top -match '^(Tools|licenses|_own_files|_unpack\d*|_assets_unpack\d*|Fresing Assets(\.old|\.new|\.part(-\d+)?)?)$' -or $Blenders.ContainsKey($top))
}
# the licence texts in "licenses/third-party" are those its own list names, and those the extension has too
$Texts = @{}
foreach ($n in (Licence-Texts (Join-Path $InstallDir "licenses/third-party"))) { $Texts[$n] = $true }
foreach ($rel in $Look.Files) { if ($rel -match '^blender-[^/]+/portable/extensions/[^/]+/fresing_render/licenses/third-party/([^/]+)$') { $Texts[$Matches[1]] = $true } }
$TextDirs = @(foreach ($b in $Blenders.Values) { foreach ($i in $b.Extensions.Values) { Join-Path $i.Dir "licenses" } })
$MadeTop = Made-Install $InstallDir
# a Blender zip the installer loaded: of a version it installed or was installing
function Is-OurZip([string]$name) {
    return ($Blenders.ContainsKey($name) -or [IO.File]::Exists((Join-Path $InstallDir "$name.files.txt")) -or
            ($PSScriptRoot -and [IO.File]::Exists((Join-Path $PSScriptRoot "$name.files.txt"))))
}
function Is-OurFile([string]$rel) {
    if ($rel -match '^(blender-[\d.]+-windows-x64)\.zip(\.part)?$') { return (Is-OurZip $Matches[1]) }
    if ($rel -match '^(set_prefs|set_shortcuts|selftest_launcher)\.py$') { return (Is-FromThen $Look.Stamp[$rel] $MadeTop (Full-Path $InstallDir $rel)) }
    if ($rel -notmatch '/') { return ($rel -match $TopFiles -or $rel -match '^(desktop\.ini|Thumbs\.db)$') }
    $top, $rest = $rel.Split([char[]]'/', 2)
    $stamp = $Look.Stamp[$rel]
    if ($rest -match '(^|/)(desktop\.ini|Thumbs\.db)$') { return (Is-OurTop $top) }           # Explorer's own
    if ($top -eq "Tools") { return ($rest -match $ToolFiles) }
    if ($top -eq "licenses") {
        if ($rest -match '^third-party/([^/]+)$') { if (-not $Texts.ContainsKey($Matches[1])) { return $false } }
        elseif ($rest -notmatch '^(LICENSE|THIRD-PARTY-NOTICES\.md|COMPANY-USE\.md)$') { return $false }
        return (Is-LicenceFile (Full-Path $InstallDir $rel) $rest $stamp $MadeTop $TextDirs)
    }
    if ($top -match '^Fresing Assets(\.old|\.new)?$') { return $false }                       # the packs: their own list, below
    if ($UnpackLists.ContainsKey($top)) {
        if ($rest -eq $UnpackList -or ($rest -eq "fresing_ready.json" -and $null -ne $UnpackLists[$top])) { return $true }
        if ($null -ne $UnpackLists[$top]) { return (Is-UnpackFile (Full-Path $InstallDir $top) $rest $UnpackLists[$top] $stamp) }
        if ($top -notmatch '^_unpack' -or $rest -notmatch '^blender-[\d.]+-windows-x64/') { return $false }
        $in = Full-Path $InstallDir $rel.Substring(0, $rel.Length - $rest.Length + $rest.IndexOf('/'))
        $top, $rest = $rest.Split([char[]]'/', 2)                                              # an installer before 0960
        if (-not $OldUnpacks.ContainsKey($top)) { $OldUnpacks[$top] = Blender-List $InstallDir $top }
        return ($rest -notmatch '^portable/' -and (Is-UnpackFile $in $rest $OldUnpacks[$top] $stamp))
    }
    if (-not $Blenders.ContainsKey($top)) { return $false }
    if ($rest -match '^portable/') { return (Is-SettingsFile $rest.Substring(9) $Blenders[$top] $stamp) }
    return (Is-BlenderFile $rest $Blenders[$top].List $stamp)
}
$OldUnpacks = @{}
$Goes = New-Object 'System.Collections.Generic.HashSet[string]'
foreach ($rel in $Look.Files) { if (Is-OurFile $rel) { [void]$Goes.Add($rel) } }
foreach ($p in $Packs) {
    $own = New-Object 'System.Collections.Generic.HashSet[string]'
    foreach ($rel in $p.Own) { [void]$own.Add($rel) }
    foreach ($rel in $p.Look.Files) {
        $at = "$($p.Name)/$rel"
        $Look.Stamp[$at] = $p.Look.Stamp[$rel]                       # (as they were when they were compared with the pack's list)
        if (-not $own.Contains($rel)) { [void]$Goes.Add($at) }
    }
    foreach ($rel in $p.Look.Unread) { $at = "$($p.Name)/$rel".TrimEnd('/'); if (-not $Look.Unread.Contains($at)) { $Look.Unread.Add($at) } }
}

# task 0358: own files in the assets pack's folder are kept unless the answer was Y - copied to Documents (and each copy
# checked) BEFORE anything is removed; a copy that fails stops here with nothing removed
if ($OwnCount) {
    $keepDir = ""
    $copied = New-Object 'System.Collections.Generic.List[string]'
    try {
        $docs = [Environment]::GetFolderPath("MyDocuments")
        if (-not $docs) { throw "Windows names no Documents folder" }
        $keepBase = Join-Path (Join-Path $docs "Fresing Render") "Own files from Fresing Assets"
        $keepTo = $keepBase
        for ($n = 1; Is-There $keepTo; $n++) { $keepTo = "$keepBase $(Get-Date -Format 'yyyy-MM-dd HHmmss')$(if ($n -gt 1) { " $n" })" }
        $keepDir = $keepTo
        foreach ($p in $Packs) {
            foreach ($rel in $p.Own) {
                # (it goes as it was when it was copied: saved after that, it stays where it is)
                $src = Full-Path $p.Dir $rel
                $stamp = [string](Stamp-Of $src)
                $to = Free-Name $src $keepDir ($p.To + $rel)
                if (-not (Is-There $to)) {
                    $stamp = Copy-Whole $src $to
                    $copied.Add($to.Substring($keepDir.Length + 1).Replace('\', '/'))
                }
                $Look.Stamp["$($p.Name)/$rel"] = $stamp
            }
        }
        foreach ($p in $Packs) { foreach ($rel in $p.Own) { [void]$Goes.Add("$($p.Name)/$rel") } }
        Write-Host "Your own files from the Fresing assets folder were kept: $keepDir"
    } catch {
        $why = $_.Exception.Message
        # (the copies this run made: the next try starts afresh; every file is still where it was)
        if ($keepDir) {
            $w = Walk-Folder $keepDir
            Remove-Files $keepDir @($copied | Where-Object { $w.Stamp.ContainsKey($_) }) $w | Out-Null
            Remove-EmptyFolders $keepDir $w
        }
        Write-Host "Your own files in $(Join-Path $InstallDir 'Fresing Assets') could not be copied to Documents (${why}): nothing was removed. Copy them out by hand, then run Uninstall again." -ForegroundColor Yellow
        Finish 1
    }
}

$Desktop = [Environment]::GetFolderPath("Desktop")
$Programs = [Environment]::GetFolderPath("Programs")
# task 0212: "Fresing Render" on the Desktop and in the Start menu (the Tools folder goes with the install folder),
# and what installs before 0212 made: two more on the Desktop and the Start-menu folder "Fresing Render"
# Task 0990a: each only when it starts a program of this install - never another install's, or one of the user's own
$Shell = $null
try { $Shell = New-Object -ComObject WScript.Shell } catch { }
$Inside = $InstallDir + [IO.Path]::DirectorySeparatorChar
function Remove-Shortcut([string]$path) {
    if (-not [IO.File]::Exists($path)) { return }
    $to = ""
    try { $to = [string]$Shell.CreateShortcut($path).TargetPath } catch { }
    if (-not $to) {
        try {                                                                  # (its folder stands in it in plain UTF-16)
            $bytes = [IO.File]::ReadAllBytes($path)
            foreach ($at in 0, 1) { if ($bytes.Length -gt $at -and [Text.Encoding]::Unicode.GetString($bytes, $at, $bytes.Length - $at).IndexOf($Inside, [StringComparison]::OrdinalIgnoreCase) -ge 0) { $to = $Inside } }
        } catch { }
    }
    if ($to.StartsWith($Inside, [StringComparison]::OrdinalIgnoreCase)) { Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue }
    if ([IO.File]::Exists($path)) { Write-Host "   The shortcut $path stays: it does not start this install$(if ($to) { " but $to" })" }
}
foreach ($n in @("Fresing Render.lnk", "Fresing Render - PC check.lnk", "Fresing Render - PC check (heavy).lnk")) { Remove-Shortcut (Join-Path $Desktop $n) }
Remove-Shortcut (Join-Path $Programs "Fresing Render.lnk")
$OldMenu = Join-Path $Programs "Fresing Render"
foreach ($n in @("Fresing Render.lnk", "Fresing Render - safe start.lnk", "Fresing Render - Self test.lnk",
                 "Fresing Render - PC check (quick).lnk", "Fresing Render - PC check (full).lnk",
                 "Fresing Render - PC check (heavy).lnk", "Fresing Render - User guide.lnk")) { Remove-Shortcut (Join-Path $OldMenu $n) }
if ([IO.Directory]::Exists($OldMenu) -and -not (Is-Link $OldMenu)) {
    $w = Walk-Folder $OldMenu
    if (-not $w.Unread.Count -and -not $w.Links.Count -and -not @($w.Files | Where-Object { $_ -ne "desktop.ini" }).Count) {
        Remove-Files $OldMenu $w.Files $w | Out-Null                           # (somebody else's shortcut in it: it stays)
        Remove-EmptyFolders $OldMenu $w
    }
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
        # Task 0990a: what the Toolbox format puts there - the app's own files and, of each job, job.json, its status and the
        # files job.json names, in the size it names. job.json goes first (task 0437, format 0.2, 7.4): a folder left half
        # deleted is then no job, and a job whose job.json cannot go now stays whole. Anything else stays and is named
        $w = Walk-Folder $ToolboxMine
        $held = @(Remove-Files $ToolboxMine @($w.Files | Where-Object { $_ -match '^(toolbox|alive)\.json$|^\.(toolbox|alive)\.json\.[0-9a-f]+\.tmp$|^([^/]+/)*(desktop\.ini|Thumbs\.db)$' }) $w)
        foreach ($d in @($w.Folders | Where-Object { $_ -match '^inbox/\d{8}-\d{6}-\w+$' })) {
            $ofJob = @($w.Files | Where-Object { $_ -match ('^' + [regex]::Escape($d) + '/((status|cancel)\.json|\.taking-up|\.(status|job|cancel)\.json\.[0-9a-f]+\.tmp)$') })
            $job = "$d/job.json"
            if ($w.Stamp.ContainsKey($job)) {
                $jobFile = Full-Path $ToolboxMine $job
                $made = Made-Of $jobFile                                       # (written last: a file of the job is not younger)
                try {
                    foreach ($f in @((([IO.File]::ReadAllText($jobFile)) | ConvertFrom-Json -ErrorAction Stop).files)) {
                        $rel = "$d/$($f.name)"
                        if ($w.Stamp.ContainsKey($rel) -and $w.Stamp[$rel].Split([char[]]'|', 2)[0] -eq [string]$f.size -and
                            (Is-FromThen $w.Stamp[$rel] $made (Full-Path $ToolboxMine $rel))) { $ofJob += $rel }
                    }
                } catch { }
                $no = @(Remove-Files $ToolboxMine @($job) $w)
                if ($no.Count) { $held += $no; continue }
            }
            $held += @(Remove-Files $ToolboxMine $ofJob $w)
        }
        Remove-EmptyFolders $ToolboxMine $w
        if ($held.Count) {
            Write-Host "   (Fresing Render's part of the Toolbox folder could not be removed - in use or read-only: delete $ToolboxMine by hand)"
        } elseif (Is-There $ToolboxMine) {
            $w = Walk-Folder $ToolboxMine
            $left = @($w.Files) + @($w.Links) + @($w.Unread)
            Write-Host "   $($left.Count) file(s) that may be yours stay in $ToolboxMine$(if ($left.Count) { " (for example $($left[0]))" })"
        }
    }
}

# task 0329: Explorer or a virus scan may hold a file a moment longer (the shortcut that started this): a few tries.
# What a second Uninstall needs to tell whose file is whose goes last, and only when everything else of ours is gone and every
# folder could be read: the lists after what they are the lists of, installed.txt (without it the folder is refused) last.
$LastFiles = @('^Fresing Assets(\.old|\.new|\.part(-\d+)?)?/(pack|fresing_ready)\.json$|^licenses/third-party/SOURCES\.txt$|^[^/]+/fresing_unpacking\.txt$|^Tools/Uninstall-FresingRender\.ps1$|/fresing_render/app_template_files/|^blender-[^/]+/portable/extensions/[^/]+/fresing_render/blender_manifest\.toml$|^blender-[^/]+/portable/extensions/\.local/lib/[^/]+/site-packages/[^/]+\.dist-info/RECORD$',
               '^blender-[^/]+/portable/extensions/[^/]+/fresing_render/installer_files/fresing_render\.files\.txt$|^blender-[^/]+/(Fresing Render\.exe|fresing-render-exe\.json|Uninstall Fresing Render\.lnk)$',
               '^blender-[^/]+\.files\.txt$', '^installed\.txt$')
$Mine = @($Goes | Where-Object { $_ -notmatch ($LastFiles -join '|') })
$Early = '^licenses/|/bl_app_templates_user/fresing_render/'           # (what is told by comparing it with the extension: before it)
$First = @($Mine | Where-Object { $_ -match $Early }) + @($Mine | Where-Object { $_ -notmatch $Early })
$Unread = @($Look.Unread | Where-Object { -not $_ -or (Is-OurTop $_.Split([char[]]'/', 2)[0]) })     # ours may be in there: a second Uninstall
$Unread += $Locked
$held = @()
for ($try = 0; $try -lt 4 -and (Test-Path -LiteralPath $InstallDir); $try++) {
    if ($try) { Start-Sleep -Seconds 1 }
    $held = @(Remove-Files $InstallDir $(if ($try) { $held } else { $First }) $Look)
    if ($held.Count) { continue }
    if (-not $Unread.Count) {
        foreach ($last in $LastFiles) {
            $held = @(Remove-Files $InstallDir @($Goes | Where-Object { $_ -match $last }) $Look)
            if ($held.Count) { break }
        }
    }
    foreach ($d in @(Get-ChildItem -LiteralPath $InstallDir -Directory -Force -ErrorAction SilentlyContinue)) {
        if ((Is-OurTop $d.Name) -and -not (Is-LinkItem $d)) {
            $in = "$($d.Name)/"
            Remove-EmptyFolders $d.FullName @{ Folders = @($Look.Folders | Where-Object { $_.StartsWith($in) } | ForEach-Object { $_.Substring($in.Length) }) }
        }
    }
    try { if ([IO.Directory]::GetFileSystemEntries($InstallDir).Length -eq 0) { [IO.Directory]::Delete($InstallDir) } } catch { }
    if (-not $held.Count) { break }
}
# what is there now and was not to go: files, links, folders that cannot be read, empty folders of the user's
$stay = @()
if (Test-Path -LiteralPath $InstallDir) {
    $left = Walk-Folder $InstallDir
    $filled = @{}
    foreach ($k in "Files", "Folders", "Links", "Unread") {
        foreach ($rel in $left[$k]) { if ($rel.Contains("/")) { $filled[$rel.Substring(0, $rel.LastIndexOf("/"))] = $true } }
    }
    $stay = @($left.Files | Where-Object { -not $Goes.Contains($_) -or $left.Stamp[$_] -ne $Look.Stamp[$_] }) + @($left.Links) +
        @($left.Unread | Where-Object { $_ }) +
        @($left.Folders | Where-Object { -not $filled.ContainsKey($_) -and -not $left.Unread.Contains($_) -and -not (Is-OurTop $_.Split([char[]]'/', 2)[0]) })
}
if ($stay.Count) {
    Write-Host "$($stay.Count) file(s) or folder(s) that Fresing Render did not put there stay in $InstallDir (for example $($stay[0]))."
    if ($stay.Count -gt 1) {
        foreach ($rel in ($stay | Select-Object -First 20)) { Write-Host "   $rel" }
        if ($stay.Count -gt 20) { Write-Host "   ... and $($stay.Count - 20) more" }
    }
}
foreach ($rel in $Unread) { Write-Host "$(Full-Path $InstallDir $rel) could not be read: it stays whole." -ForegroundColor Yellow }
if ($held.Count -or $Unread.Count -or (-not $stay.Count -and (Test-Path -LiteralPath $InstallDir))) {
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
    if ($held.Count -or -not $Unread.Count) {
        Write-Host "Some files in $InstallDir could not be removed (in use?). Restart the PC and run Uninstall again." -ForegroundColor Yellow
    } else {
        Write-Host "Restart the PC and run Uninstall again. If it says the same, look into that folder yourself and delete $InstallDir by hand." -ForegroundColor Yellow
    }
    Finish 1
}
Remove-Traces
Write-Host "Fresing Render removed. Your .blend projects and renders were not touched." -ForegroundColor Green
Finish 0
