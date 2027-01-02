<#
.SYNOPSIS
  Windows install test for the automatic tests on GitHub: does what the owner does, unattended.

.DESCRIPTION
  1. Unzips the installer zip into a folder whose name has a space and an accent (like a
     Downloads folder), puts the cached Blender zip next to Install.bat.
  2. Points LOCALAPPDATA at a user folder with a space and an accent, so Install.bat installs to
     its default place (%LOCALAPPDATA%\FresingRender) exactly as on a double-click.
  3. Runs Install.bat twice (install, then repair over the existing install) with no keyboard
     (its "press a key" pause gets an empty input).
  4. Checks what the installer must leave behind: Blender, the extension with the right version,
     the app template, the shortcuts, installed.txt.
  5. Starts the self-test exactly as its shortcut "Self test" in the app's Tools folder does (task 0212)
     and copies its report to -OutDir. The report is judged afterwards by tools/ci_check_selftest.py.
  6. Starts the PC check (Full) exactly as its Tools-folder shortcut does and copies its report and its
     text block (pccheck_last_run.txt) to -OutDir; judged afterwards by tools/ci_check_pccheck.py.
  With -Uninstall it first answers N to the "Uninstall Fresing Render" shortcut's question (task 0339: nothing goes),
  then runs the Installed-apps entry's UninstallString (no question) and checks that everything is gone - except the
  user's own files in the install folder (task 0943: projects, a folder of their own, a junction), which must all be there
  with the same SHA-256; the assets pack's list is made unreadable first: every file of its folder must land in Documents.

  -Part (task 0171: GitHub runs two parts at once, each on its own Windows machine):
    all  everything below (the default; the owner's or a chat's own run)
    a    the in-app update, Install.bat twice, files, icons, Fresing Render.exe, self-test, PC check Full
    b    Install.bat once, files, PC check Heavy (scaled down) - with -PcCheckOnly only those Heavy lines (task 0583a)
  Task 0583a: part a cut into pieces that run at once, each on its own machine:
    u    the in-app update only (U1-U3 below)
    i    Install.bat twice, stopped repairs, kept files, then the separate -Uninstall check
    repair    i followed by -Uninstall on the same runner (GitHub)
    j    Install.bat once, render kit window, icons, Fresing Render.exe, toolbox W2/W3, render server, self-test
    p    Install.bat once (the pack from the zip next to it, as part a), files, the PC check Full's lines -PcCheckOnly

  In-app update (task 0020), before step 2 when -OldReleaseZip is given:
  U1. Install.bat of an old build (the same code as version 0.0.1 with the app template of 0.2.10),
      fresh, with -UpdateUrl pointing at -UpdateRepo (a local copy of the release files, in a folder with
      a space and an accent; -UpdateShare: named as a network share, \\localhost\C$\...) - or, with -UpdateFrom github,
      at the real newest release on GitHub. With -UpdateRepo the app has no network (task 0790): every web address
      goes to a proxy nothing answers at.
  U2. The old app (in the background) runs tools/update_test_blender.py: it must find -Expect, press
      Update now and close; update_helper.py installs the update and starts the app again with "-- after",
      which checks the new version, the message and the app template.
  U3. Checks the files: installed version, app template = the new one, update log, the user-guide shortcut, and
      (task 0212) that the old build's extra shortcuts - put back as an install before 0212 had them - were tidied
      away by what the app runs at start: only "Fresing Render" on the Desktop and in the Start menu.
  Then steps 2-5 run over the updated install (-OnlyUpdate stops after U3: the release check).

  The Fresing assets pack (task 0358): -AssetsPin is put next to Install.bat as its assets_pin.json (the made-up test
  pack's until a real pack is pinned, task 0365); part A also puts -AssetsZip there (the offline install: the zip next to
  Install.bat) and checks the pack after the install and that the repair keeps it; part B starts with NO pack reachable
  (an address nothing answers, no zip): the install goes on and says so; then a repair downloads the pack from a local
  server. -Uninstall puts a file of the user's own into the pack's folder first: it must land in Documents.

  Run with FRESING_SELFTEST_NO_GPU=1 on machines without a graphics card.

.EXAMPLE
  pwsh tools/ci_windows_install.ps1 -ReleaseZip dist\FresingRender-0.2.8-windows.zip -BlenderZip C:\cache\blender-5.2.3-windows-x64.zip -WorkDir C:\t -OutDir C:\t\out
#>
[CmdletBinding()]
param(
    [string]$ReleaseZip,
    [string]$BlenderZip,
    [Parameter(Mandatory)] [string]$WorkDir,
    [Parameter(Mandatory)] [string]$OutDir,
    [int]$SelfTestMinutes = 15,      # measured: about 1.5-2 minutes on GitHub's runner
    [int]$PcCheckMinutes = 30,       # the PC check, Full (task 0032)
    [switch]$Uninstall,
    [string]$OldReleaseZip,          # in-app update test: install this first, then update it in the app
    [string]$UpdateRepo,             # ...from this local update listing (index.json + zip + changelog.json)
    [switch]$UpdateShare,            # ...named as a network share (task 0790)
    [string]$UpdateFrom = "",        # ...or from this address ("github" = the newest release on GitHub)
    [string]$Expect = "",            # the version the update must bring (default: the one in -ReleaseZip)
    [switch]$OnlyUpdate,
    [string]$PcCheckOnly = "",       # run only these lines of the PC check (Full): comma-separated ids (task 0063)
    [ValidateSet("all", "a", "b", "u", "i", "repair", "j", "p")] [string]$Part = "all",  # task 0171 / 0583a: which part (see above)
    [string]$AssetsZip = "",         # task 0358: FresingAssets-<version>.zip the pin below names
    [string]$AssetsPin = ""          # ...and its pin (assets_pin.json)
)

# The workflow's legacy i steps would ask the repair runner for the other runner's report.
$uninstallAfterRepair = $Part -eq "repair"
if ($uninstallAfterRepair) { $Part = "i" }
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
New-Item -ItemType Directory -Force -Path $WorkDir, $OutDir | Out-Null
$WorkDir = (Resolve-Path -LiteralPath $WorkDir).Path
$OutDir = (Resolve-Path -LiteralPath $OutDir).Path

# Folders a real user could have: a space and an accent in both.
$UnzipDir = Join-Path $WorkDir "Mijn downloads é"
$LocalAppData = Join-Path $WorkDir "Users\Sébastien Test\AppData\Local"
$InstallDir = Join-Path $LocalAppData "FresingRender"
$Desktop = [Environment]::GetFolderPath("Desktop")
$Programs = [Environment]::GetFolderPath("Programs")
$Summary = @()
$Problems = @()

function Note([string]$text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Problem([string]$text) {
    $script:Problems += $text
    Write-Host "::error title=Windows install::$text"
}

# Task 0212: only "Fresing Render" on the Desktop and in the Start menu (directly in Programs); the extras in the
# Tools folder of the install folder.
$ToolsDir = Join-Path $InstallDir "Tools"
$ToolNames = @("Self test.lnk", "PC check (quick).lnk", "PC check (full).lnk", "PC check (heavy).lnk", "PC check (stress).lnk", "Safe start.lnk", "User guide.lnk")
$OldMenu = Join-Path $Programs "Fresing Render"
function Check-OneShortcut([string]$when) {
    $desk = @(Get-ChildItem -LiteralPath $Desktop -Filter "Fresing Render*.lnk" -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
    $menu = @(Get-ChildItem -LiteralPath $Programs -Filter "Fresing Render*" -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
    $tools = @(Get-ChildItem -LiteralPath $ToolsDir -Filter "*.lnk" -ErrorAction SilentlyContinue | ForEach-Object { $_.Name } | Sort-Object)
    $bad = @()
    if (($desk -join "|") -ne "Fresing Render.lnk") { $bad += "Desktop: $($desk -join ', ')" }
    if (($menu -join "|") -ne "Fresing Render.lnk") { $bad += "Start menu: $($menu -join ', ')" }
    if (($tools -join "|") -ne (($ToolNames | Sort-Object) -join "|")) { $bad += "Tools folder: $($tools -join ', ')" }
    Write-Host "   ($when) Desktop: $($desk -join ', ') / Start menu: $($menu -join ', ') / Tools: $($tools -join ', ')"
    if ($bad) { Problem "one shortcut only ($when): $($bad -join '; ')" }
    $script:Summary += "| Only Fresing Render on the Desktop and in the Start menu, 7 in the Tools folder ($when) | $(if (-not $bad) { '✅' } else { '❌ ' + ($bad -join '; ') }) | |"
}
# An install before 0212: the extras in a Start-menu folder "Fresing Render" (with the app's own shortcut) and two
# PC-check shortcuts on the Desktop; made from the current ones (same targets), the Tools folder taken away.
# -Foreign: also a shortcut with an old name that points elsewhere (it must be left alone).
function Make-OldLayout([switch]$Foreign) {
    $sh = New-Object -ComObject WScript.Shell
    New-Item -ItemType Directory -Force -Path $OldMenu | Out-Null
    $app = Join-Path $Programs "Fresing Render.lnk"
    if (Test-Path -LiteralPath $app) { Move-Item -LiteralPath $app -Destination (Join-Path $OldMenu "Fresing Render.lnk") -Force }
    $map = [ordered]@{ "Self test.lnk" = "Fresing Render - Self test.lnk"; "PC check (quick).lnk" = "Fresing Render - PC check (quick).lnk"
                       "PC check (full).lnk" = "Fresing Render - PC check (full).lnk"; "PC check (heavy).lnk" = "Fresing Render - PC check (heavy).lnk"
                       "Safe start.lnk" = "Fresing Render - safe start.lnk"; "User guide.lnk" = "Fresing Render - User guide.lnk" }
    foreach ($k in $map.Keys) {
        $src = Join-Path $ToolsDir $k
        if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $OldMenu $map[$k]) -Force }
    }
    foreach ($pair in @(@("PC check (quick).lnk", "Fresing Render - PC check.lnk"), @("PC check (heavy).lnk", "Fresing Render - PC check (heavy).lnk"))) {
        $src = Join-Path $ToolsDir $pair[0]
        if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $Desktop $pair[1]) -Force }
    }
    if ($Foreign) {
        Remove-Item -LiteralPath (Join-Path $Desktop "Fresing Render - PC check (heavy).lnk") -Force -ErrorAction SilentlyContinue
        $l = $sh.CreateShortcut((Join-Path $Desktop "Fresing Render - PC check (heavy).lnk"))
        $l.TargetPath = Join-Path $env:WINDIR "notepad.exe"; $l.Save()
    }
    Remove-Item -LiteralPath $ToolsDir -Recurse -Force -ErrorAction SilentlyContinue
    $n = @(Get-ChildItem -LiteralPath $OldMenu -Filter "*.lnk").Count
    Note "An older install's shortcuts put back: $n in the Start-menu folder, 2 on the Desktop$(if ($Foreign) { ' (one of them someone else''s)' })"
}

# Task 0265: Settings > Apps > Installed apps - the per-user key the installer writes (and Update now keeps right).
$AppsKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FresingRender"
function Check-AppsEntry([string]$when, [string]$expectVersion) {
    $bad = @()
    $e = Get-ItemProperty -LiteralPath $AppsKey -ErrorAction SilentlyContinue
    if (-not $e) {
        $bad += "no Installed-apps entry"
    } else {
        if ($e.DisplayName -ne "Fresing Render") { $bad += "name '$($e.DisplayName)'" }
        if ($e.Publisher -ne "Fresing") { $bad += "publisher '$($e.Publisher)'" }
        if ($expectVersion -and $e.DisplayVersion -ne $expectVersion) { $bad += "version '$($e.DisplayVersion)', expected $expectVersion" }
        if (-not ($e.EstimatedSize -gt 0)) { $bad += "size '$($e.EstimatedSize)'" }
        if ($e.InstallLocation -ne $InstallDir) { $bad += "location '$($e.InstallLocation)'" }
        if ($e.NoModify -ne 1 -or $e.NoRepair -ne 1) { $bad += "NoModify / NoRepair not set" }
        if (-not $e.DisplayIcon -or -not (Test-Path -LiteralPath $e.DisplayIcon)) { $bad += "icon '$($e.DisplayIcon)' missing" }
        $script = Join-Path $InstallDir "Tools\Uninstall-FresingRender.ps1"
        if (-not (Test-Path -LiteralPath $script)) { $bad += "the uninstaller is not in the Tools folder" }
        if (-not $e.UninstallString -or $e.UninstallString -notlike "*`"$script`"*") { $bad += "UninstallString does not point at the uninstaller: '$($e.UninstallString)'" }
        if (-not $e.QuietUninstallString -or $e.QuietUninstallString -like "*-Pause*") { $bad += "QuietUninstallString: '$($e.QuietUninstallString)'" }
        Write-Host "   ($when) Installed apps: $($e.DisplayName) $($e.DisplayVersion), $($e.Publisher), $($e.EstimatedSize) KB"
    }
    foreach ($b in $bad) { Problem "Installed apps ($when): $b" }
    $script:Summary += "| Installed apps entry ($when) | $(if (-not $bad) { '✅' } else { '❌ ' + ($bad -join '; ') }) | |"
}

# Task 0329: "Uninstall Fresing Render" in the install folder and next to Fresing Render.exe (Blender's folder): it runs
# exactly the Installed-apps entry's UninstallString (powershell.exe + its arguments) + -Ask (task 0339: it asks Y/N).
$UninstallLnk = "Uninstall Fresing Render.lnk"
function Uninstall-Links {
    $dirs = @($InstallDir) + @(Get-ChildItem -LiteralPath $InstallDir -Directory -Filter "blender-*-windows-x64" -ErrorAction SilentlyContinue |
        ForEach-Object { $_.FullName })
    return @($dirs | ForEach-Object { Join-Path $_ $UninstallLnk })
}
function Check-UninstallLinks([string]$when) {
    $bad = @()
    $e = Get-ItemProperty -LiteralPath $AppsKey -ErrorAction SilentlyContinue
    $links = Uninstall-Links
    if ($links.Count -ne 2) { $bad += "$($links.Count - 1) Blender folders in $InstallDir" }
    $wsh = New-Object -ComObject WScript.Shell
    foreach ($path in $links) {
        if (-not (Test-Path -LiteralPath $path)) { $bad += "missing: $path"; continue }
        $l = $wsh.CreateShortcut($path)
        $cmd = "powershell.exe " + $l.Arguments
        $where = Split-Path -Leaf (Split-Path -Parent $path)
        if ((Split-Path -Leaf $l.TargetPath) -ne "powershell.exe" -or -not (Test-Path -LiteralPath $l.TargetPath)) { $bad += "${where}: starts '$($l.TargetPath)'" }
        if (-not $e -or $cmd -cne ($e.UninstallString + " -Ask")) { $bad += "${where}: runs '$cmd', the entry '$($e.UninstallString)' + -Ask" }
        if ($l.Arguments -notlike "*-Pause -Ask") { $bad += "${where}: no -Pause -Ask" }
        if ($e -and ($e.UninstallString -like "*-Ask*" -or $e.QuietUninstallString -like "*-Ask*")) { $bad += "the entry asks: '$($e.UninstallString)'" }
        if ($l.Description -cne "Removes Fresing Render from this PC. Your projects, renders and backups are kept") { $bad += "${where}: tooltip '$($l.Description)'" }
        if ($l.WorkingDirectory -and $l.WorkingDirectory.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase)) { $bad += "${where}: works in '$($l.WorkingDirectory)'" }
        Write-Host "   ($when) $where\$UninstallLnk -> `"$($l.TargetPath)`" $($l.Arguments) (icon $($l.IconLocation))"
    }
    foreach ($b in $bad) { Problem "Uninstall shortcut ($when): $b" }
    $script:Summary += "| Uninstall Fresing Render in the install folder and next to Fresing Render.exe ($when) | $(if (-not $bad) { '✅' } else { '❌ ' + ($bad -join '; ') }) | |"
}

# Task 0296: Windows' graphics preference "High performance" for the app's programs (the installer writes it, the
# uninstaller removes it). The runner has no graphics card: the value is only written, never used here.
function Gpu-Prefs {
    $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Software\Microsoft\DirectX\UserGpuPreferences")
    $out = @{}
    if ($k) {
        try { foreach ($n in $k.GetValueNames()) { if ($n.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase)) { $out[$n] = [string]$k.GetValue($n) } } }
        finally { $k.Close() }
    }
    return $out
}
function Check-GpuPref([string]$when) {
    $prefs = Gpu-Prefs
    $bad = @()
    $blender = @($prefs.Keys | Where-Object { $_ -like "*\blender.exe" })
    if (-not $blender) { $bad += "no graphics preference for blender.exe" }
    foreach ($n in $prefs.Keys) {
        if ($prefs[$n] -notmatch "(^|;)GpuPreference=2;") { $bad += "$([IO.Path]::GetFileName($n)): '$($prefs[$n])'" }
        Write-Host "   ($when) graphics preference: $n = $($prefs[$n])"
    }
    foreach ($b in $bad) { Problem "Graphics preference ($when): $b" }
    $script:Summary += "| Graphics preference High performance ($when) | $(if (-not $bad) { '✅ ' + $prefs.Count + ' program(s)' } else { '❌ ' + ($bad -join '; ') }) | |"
}

# Task 0358: the assets pack after an install round. Part A (the zip next to Install.bat): installed, a repair keeps it;
# part B: not reachable at first (installed anyway, said so, no pack), then the repair that downloads it.
function Check-Pack([string]$round, $r) {
    $pin = Get-Content -LiteralPath $AssetsPin -Raw -Encoding utf8 | ConvertFrom-Json
    $packJson = Join-Path $InstallDir "Fresing Assets\pack.json"
    $got = ""
    if (Test-Path -LiteralPath $packJson) { $got = [string](Get-Content -LiteralPath $packJson -Raw -Encoding utf8 | ConvertFrom-Json).version }
    $bad = @()
    if ($Part -eq "b" -and $round -eq "install") {
        if ($got) { $bad += "a pack $got is there although none was reachable" }
        if ($r.Text -notmatch "The Fresing assets pack was not installed") { $bad += "the install did not say that the pack was not installed" }
        if ($r.Text -notmatch "Fresing Settings > Updates") { $bad += "the install did not say where the app offers the pack" }
        $what = "no pack reachable: installed anyway, said so, no pack folder"
    } else {
        if ($got -ne $pin.version) { $bad += "pack.json says '$got', the pin $($pin.version)" }
        $want = switch ($round) { "repair" { "is already installed" } default { "installed in" } }
        if ($r.Text -notmatch [regex]::Escape($want)) { $bad += "the log does not say '$want'" }
        foreach ($left in "_assets_unpack", "Fresing Assets.old", "FresingAssets-$($pin.version).zip", "FresingAssets-$($pin.version).zip.part") {
            if (Test-Path -LiteralPath (Join-Path $InstallDir $left)) { $bad += "$left left in the install folder" }
        }
        $what = switch ($round) { "install" { "from the zip next to Install.bat: in place, checked" }
                                  "repair" { "a repair keeps the pack of the same version" }
                                  default { "downloaded (the pin's size and SHA-256), unpacked, in place" } }
    }
    $mark = Get-Content -LiteralPath (Join-Path $InstallDir "installed.txt") -Raw
    if ($mark -notmatch "Fresing assets") { $bad += "installed.txt does not name the pack" }
    foreach ($b in $bad) { Problem "Assets pack ($round): $b" }
    $script:Summary += "| Assets pack ($round): $what | $(if (-not $bad) { '✅ ' + $(if ($got) { $got } else { 'none' }) } else { '❌ ' + ($bad -join '; ') }) | |"
}

function Run-Bat([string]$Bat, [string]$LogName, [int]$Minutes = 10, [string]$Arguments = "", [string]$Answer = "") {
    # The .bat ends with "pause": an empty file as keyboard input ends the pause at once. $Answer: what is typed
    # (task 0339: the uninstaller's Y/N question reads the first line)
    $empty = Join-Path $WorkDir "no_keyboard.txt"
    if ($Answer) { Set-Content -LiteralPath $empty -Value $Answer } else { Set-Content -LiteralPath $empty -Value "" -NoNewline }
    $log = Join-Path $OutDir "$LogName.log"
    $err = Join-Path $OutDir "$LogName.stderr.log"
    $t0 = Get-Date
    # The .bat starts Windows PowerShell 5.1. A PSModulePath inherited from PowerShell 7 (this
    # script) makes 5.1 load the wrong modules; a double-click from Explorer has none of that.
    $savedModulePath = $env:PSModulePath
    Remove-Item Env:PSModulePath -ErrorAction SilentlyContinue
    try {
        $more = @{}
        if ($Arguments) { $more["ArgumentList"] = $Arguments }
        $p = Start-Process -FilePath $Bat -WorkingDirectory (Split-Path -Parent $Bat) -NoNewWindow -PassThru `
            -RedirectStandardInput $empty -RedirectStandardOutput $log -RedirectStandardError $err @more
    } finally {
        $env:PSModulePath = $savedModulePath
    }
    $null = $p.Handle   # keeps the exit code readable after the process ends
    if (-not $p.WaitForExit($Minutes * 60 * 1000)) {
        & taskkill /T /F /PID $p.Id | Out-Null
        Problem "$LogName did not finish within $Minutes minutes (waiting for input?)"
    }
    $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds)
    Write-Host "----- $LogName output ($secs s) -----"
    Get-Content -LiteralPath $log | ForEach-Object { Write-Host "   $_" }
    Get-Content -LiteralPath $err -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "   (stderr) $_" }
    return @{ Code = $p.ExitCode; Seconds = $secs; Text = (Get-Content -LiteralPath $log -Raw) }
}

# ---- task 0943: the user's own files in the install folder: every one still there afterwards, by its SHA-256
$ElseDir = Join-Path $WorkDir "Elders é"                     # outside the install folder; a junction in it leads here
function My-Files {
    $bl = "blender-*-windows-x64"
    $b = @(Get-ChildItem -LiteralPath $InstallDir -Directory -Filter $bl | Select-Object -First 1)[0].Name
    return [ordered]@{
        "Mijn machine é.blend"         = "a project in the install folder"
        "Mijn map é\deel 1\plan.step"  = "a model in a folder of my own"
        "Tools\notes.txt"              = "notes beside the shortcuts"
        "licenses\my licence.pdf"      = "a paper beside the licences"
        "$b\Mijn machine 2.blend"      = "a project beside blender.exe"
        "$b\renders é\shot 001.png"    = "a render beside blender.exe"
        "$b\5.2\film.mp4"              = "a film in Blender's own folder"
        "$b\portable\config\mine.blend" = "a project in the settings folder"
    }
}
function Text-Sum([string]$text) {
    return [BitConverter]::ToString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($text))).Replace("-", "")
}
function Put-File([string]$path, [string]$text) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $path) | Out-Null
    [IO.File]::WriteAllText($path, $text)
}
# the texts whose SHA-256 no file under $root has (only files of the same length are read: Blender has 7,500 files)
function Lost-Texts([string]$root, $texts) {
    $sizes = @($texts | ForEach-Object { [Text.Encoding]::UTF8.GetByteCount($_) })
    $sums = @(Get-ChildItem -LiteralPath $root -Recurse -File -Force -ErrorAction SilentlyContinue |
        Where-Object { $sizes -contains $_.Length } | ForEach-Object { (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash })
    return @($texts | Where-Object { $sums -notcontains (Text-Sum $_) })
}
# the paths under $root that do not hold what they held
function Changed-Files([string]$root, $files) {
    return @($files.Keys | Where-Object {
        $f = Join-Path $root $_
        -not (Test-Path -LiteralPath $f) -or (Get-FileHash -Algorithm SHA256 -LiteralPath $f).Hash -ne (Text-Sum $files[$_])
    })
}

# A repair (blender.exe gone, the pack's list unreadable) that the PC breaks off right after each of its moves
# (FRESING_INSTALL_STOP_AFTER), one after the other; after every stop all files are still somewhere in the install folder,
# at the end everything is back in its place. Then the state an installer before 0943 left behind when it was stopped:
# the only settings in "_unpack".
function Check-StoppedRepair {
    $watch = [System.Diagnostics.Stopwatch]::StartNew()
    $files = My-Files
    foreach ($k in $files.Keys) { Put-File (Join-Path $InstallDir $k) $files[$k] }
    $blender = @(Get-ChildItem -LiteralPath $InstallDir -Directory -Filter "blender-*-windows-x64")[0].FullName
    $setting = "portable\config\fresing_ci.json"        # stands for every setting: nothing writes it again
    Put-File (Join-Path $blender $setting) "a setting of mine"
    $pack = Join-Path $InstallDir "Fresing Assets"
    $withPack = Test-Path -LiteralPath (Join-Path $pack "pack.json")
    $own = [ordered]@{}
    if ($withPack) {
        $own = [ordered]@{ "Mijn logo é.png" = "my logo"; "Mijn logo é (own).png" = "my other logo"; "map é\x.txt" = "my text" }
        foreach ($k in $own.Keys) { Put-File (Join-Path $pack $k) $own[$k] }
        Put-File (Join-Path $pack "pack.json") "{"
    }
    Remove-Item -LiteralPath (Join-Path $blender "blender.exe") -Force
    $texts = @($files.Values) + @("a setting of mine") + @($own.Values)
    # 1 the damaged folder aside, 2 the new one in place, 3 the settings; 4 the old pack aside, 5 that one back again,
    # 6 (its second move) the new pack in place
    $stops = @(1, 1, 1) + $(if ($withPack) { @(1, 1, 2) } else { @() })
    $n = 0
    $bad = @()
    try {
        foreach ($s in $stops) {
            $n++
            $env:FRESING_INSTALL_STOP_AFTER = "$s"
            Note "Install.bat, a repair stopped ($n of $($stops.Count))"
            $r = Run-Bat $bat.FullName "repair-stop$n"
            if ($r.Text -notmatch "\(stopped after move ${s}:") { $bad += "stop $n did not happen" }
            foreach ($x in (Lost-Texts $InstallDir $texts)) { $bad += "after stop ${n}: '$x' is gone" }
            if (-not @(Get-ChildItem -LiteralPath $InstallDir -Recurse -File -Filter "userpref.blend" -Force).Count) { $bad += "after stop ${n}: no preferences" }
        }
    } finally { Remove-Item Env:FRESING_INSTALL_STOP_AFTER -ErrorAction SilentlyContinue }
    foreach ($round in "after the stops", "after an older installer's stop") {
        if ($round -ne "after the stops") {
            $up = Join-Path $InstallDir "_unpack\$(Split-Path -Leaf $blender)"
            New-Item -ItemType Directory -Force -Path $up | Out-Null
            Move-Item -LiteralPath (Join-Path $blender "portable") -Destination (Join-Path $up "portable")
            Remove-Item -LiteralPath (Join-Path $blender "blender.exe") -Force
        }
        Note "Install.bat, the repair in full ($round)"
        $r = Run-Bat $bat.FullName "repair-$(if ($round -eq 'after the stops') { 'finished' } else { 'unpack' })"
        if ($r.Code -ne 0 -or $r.Text -notmatch "Done\. Start 'Fresing Render' from the Desktop\.") { $bad += "$round the repair failed (exit code $($r.Code))" }
        foreach ($k in (Changed-Files $InstallDir $files)) { $bad += "${round}: $k is not in its place" }
        if (@(Changed-Files $blender @{ $setting = "a setting of mine" }).Count) { $bad += "${round}: the settings are not in their place" }
        foreach ($k in (Changed-Files $pack $own)) { $bad += "${round}: Fresing Assets\$k is not in its place" }
        foreach ($d in (Get-ChildItem -LiteralPath $InstallDir -Force | Where-Object { $_.Name -match '\.old\d*$|^_unpack$|^_assets_unpack$' })) {
            $bad += "${round}: $($d.Name) left in the install folder"
        }
    }
    if ($withPack) {
        $pin = Get-Content -LiteralPath $AssetsPin -Raw -Encoding utf8 | ConvertFrom-Json
        $got = try { [string](Get-Content -LiteralPath (Join-Path $pack "pack.json") -Raw -Encoding utf8 | ConvertFrom-Json).version } catch { "" }
        if ($got -ne $pin.version) { $bad += "the pack with the unreadable list was not replaced ('$got')" }
    }
    foreach ($b in $bad) { Problem "Stopped repair: $b" }
    $script:Summary += "| A repair stopped after each of $($stops.Count) moves, then finished; an older installer's stop: $($texts.Count) files and the settings, by their SHA-256 | $(if (-not $bad) { '✅' } else { '❌ ' + ($bad -join '; ') }) | $([math]::Round($watch.Elapsed.TotalSeconds)) s |"
}

# Task 0960: the hardest cases of tests/test_keeps_files_findings.py and (0990a) test_no_file_lost.py - the installer's and the
# uninstaller's own text on small made-up installs, a folder unreadable for a moment, a list in use, a file saved after its copy,
# a pack folder that is a junction, a junction back to the original, a file saved over with as many bytes - in Windows PowerShell 5.1, what Install.bat and Settings start (the Linux jobs run them in PowerShell 7)
function Check-KeepsFiles {
    $watch = [System.Diagnostics.Stopwatch]::StartNew()
    $root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
    $cases = @(@("test_1_the_uninstaller[2-2]", "test_2_the_repair_with_the_list_held", "test_3_the_repair[/portable$]",
                 "test_4_the_uninstaller", "test_link_the_installer") | ForEach-Object { "tests/test_keeps_files_findings.py::$_" }) +
             @(@("test_1_the_installer[folder]", "test_2_the_uninstaller", "test_6_the_uninstaller[True]",
                 "test_7_the_repair[splash.png-extension]") | ForEach-Object { "tests/test_no_file_lost.py::$_" })
    $log = Join-Path $OutDir "keeps_files.txt"
    Note "The hardest cases of files of the user's own, in Windows PowerShell 5.1"
    $pin = @(Select-String -LiteralPath (Join-Path $root "tools\requirements-dev.txt") -Pattern '^pytest==\S+')[0].Matches[0].Value
    & python -m pip install -q --disable-pip-version-check $pin
    $env:FRESING_PWSH = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
    Push-Location $root
    try {
        & python -m pytest -q --tb=short -p no:cacheprovider --basetemp (Join-Path $WorkDir "keeps") `
            $cases *>&1 | Tee-Object -FilePath $log | ForEach-Object { Write-Host "   $_" }
        $code = $LASTEXITCODE
    } finally {
        Pop-Location
        Remove-Item Env:FRESING_PWSH -ErrorAction SilentlyContinue
    }
    $ok = $code -eq 0 -and (Get-Content -LiteralPath $log -Raw) -match "(?m)^$($cases.Count) passed"
    if (-not $ok) { Problem "Files of the user's own, the hardest cases in Windows PowerShell 5.1: failed (keeps_files.txt)" }
    $script:Summary += "| Files of the user's own: the $($cases.Count) hardest cases in Windows PowerShell 5.1 (tasks 0960, 0990a) | $(if ($ok) { '✅' } else { '❌' }) | $([math]::Round($watch.Elapsed.TotalSeconds)) s |"
}

$env:LOCALAPPDATA = $LocalAppData
# task 0217: the installer writes the Toolbox folder into the user's home folder (the runner's own: changing USERPROFILE
# for the whole test makes Windows answer "" for the Desktop folder and the installer stops); the inbox checks run with
# a user folder with a space and an accent (ci_toolbox_windows.py)
$ToolboxHome = Join-Path $env:USERPROFILE "Toolbox"
$FakeProfile = Join-Path $WorkDir "Users\Sébastien Test"
Remove-Item Env:TOOLBOX_HOME -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $FakeProfile | Out-Null
$env:FRESING_NO_WELCOME = "1"          # task 0199: no welcome / What's new window in the tests
New-Item -ItemType Directory -Force -Path $LocalAppData | Out-Null

# Task 0144: the render kit's window script runs in Windows PowerShell 5.1 (the kit's .bat starts powershell.exe):
# it must parse there, and its expected-time loop must give the numbers of kit_run.wall_seconds (tests/test_kit_window.py).
$KitWindow = Join-Path $PSScriptRoot "..\site\render_kit\kit_window.ps1"
$KitLayoutRuns = @("1.0 1920x1080", "1.25 1920x1080", "1.5 1366x768", "1.5 1920x1080", "1.75 1920x1080", "2.0 1920x1080")
$testApp = $Part -in @("all", "a", "j")
if (-not $Uninstall -and $testApp -and (Test-Path -LiteralPath $KitWindow)) {
    Note "Render kit window: parse and expected time in Windows PowerShell 5.1"
    $probe = Join-Path $WorkDir "kit_window_probe.ps1"
    $kitPath = (Resolve-Path -LiteralPath $KitWindow).Path
    Set-Content -LiteralPath $probe -Encoding utf8BOM -Value @"
`$errs = `$null
[void][System.Management.Automation.Language.Parser]::ParseFile('$kitPath', [ref]`$null, [ref]`$errs)
if (`$errs.Count) { `$errs | ForEach-Object { 'PARSE line ' + `$_.Extent.StartLineNumber + ': ' + `$_.Message }; exit 5 }
. '$kitPath' -Mode lib
'WALL ' + [math]::Round((Get-WallSeconds 3600 600 ([datetime]'2026-11-15T12:00:00') 70 `$false '22:00' '07:00' 60), 0)
'WALL ' + [math]::Round((Get-WallSeconds 14400 0 ([datetime]'2026-11-15T20:00:00') 100 `$true '22:00' '07:00' 50), 0)
'PS ' + `$PSVersionTable.PSVersion.Major
"@
    $savedModulePath = $env:PSModulePath
    Remove-Item Env:PSModulePath -ErrorAction SilentlyContinue
    try {
        $said = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $probe 2>&1 | ForEach-Object { "$_" }
        $code = $LASTEXITCODE
    } finally {
        $env:PSModulePath = $savedModulePath
    }
    $said | ForEach-Object { Write-Host "   $_" }
    $want = @("WALL 5743", "WALL 21600", "PS 5")
    if ($code -ne 0 -or ($want | Where-Object { $said -notcontains $_ })) {
        Problem "the render kit's kit_window.ps1 does not parse or compute in Windows PowerShell 5.1 (exit $code): $($said -join ' / ')"
    }

    # Task 0177: the kit's windows at 100-200 % display scale (fonts and distances as at that scale; the start window must
    # also fit a 1366 x 768 screen at 150 %): every text fits, nothing overlaps; a picture of each in <OutDir>\kit_window.
    Note "Render kit windows: layout at 100-200 % display scale"
    $layout = Join-Path $PSScriptRoot "ci_kit_window_layout.ps1"
    $shots = Join-Path $OutDir "kit_window"
    foreach ($run in $KitLayoutRuns) {
        $scale, $screen = $run.Split(" ")
        Remove-Item Env:PSModulePath -ErrorAction SilentlyContinue
        try {
            $said = & powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File $layout -Scale $scale -Screen $screen -OutDir $shots 2>&1 |
                ForEach-Object { "$_" }
            $code = $LASTEXITCODE
        } finally {
            $env:PSModulePath = $savedModulePath
        }
        $said | ForEach-Object { Write-Host "   $_" }
        if ($code -ne 0) {
            $bad = @($said | Where-Object { $_ -like "LAYOUT PROBLEM*" -or $_ -like "*Exception*" -or $_ -like "*error*" }) | Select-Object -First 6
            Problem "the render kit's windows do not fit at $run (exit $code): $($bad -join ' / ')"
        }
    }
}

if ($Uninstall) {
    # task 0339: a double-click on "Uninstall Fresing Render" in the install folder - the shortcut's own program,
    # arguments and working folder (checked: the UninstallString + -Ask) - answered "N" changes nothing; then what
    # Settings > Apps > Installed apps > Uninstall runs - the key's own UninstallString, with no keyboard input: it must
    # not ask (an unanswered question removes nothing) and removes everything
    $e = Get-ItemProperty -LiteralPath $AppsKey -ErrorAction SilentlyContinue
    if (-not $e -or -not $e.UninstallString) { throw "no Installed-apps entry to uninstall from (run the install part first)" }
    Check-UninstallLinks "before uninstall"
    $links = Uninstall-Links
    $lnkPath = $links[0]
    if (-not (Test-Path -LiteralPath $lnkPath)) { throw "no $UninstallLnk in $InstallDir (run the install part first)" }
    $l = (New-Object -ComObject WScript.Shell).CreateShortcut($lnkPath)
    # a project in Documents beforehand: it must still be there afterwards
    $Documents = [Environment]::GetFolderPath("MyDocuments")
    $project = Join-Path $Documents "Fresing uninstall test project.blend"
    Set-Content -LiteralPath $project -Value "a project of mine"
    # task 0437: a job in the app's Toolbox inbox (format 0.2: its job.json is deleted first, then the folder)
    $tbJob = Join-Path $ToolboxHome "tools\nl.fresing.render\inbox\20261130-120000-uninst"
    New-Item -ItemType Directory -Force -Path $tbJob | Out-Null
    Set-Content -LiteralPath (Join-Path $tbJob "house.hpscene") -Value "x" -NoNewline
    Set-Content -LiteralPath (Join-Path $tbJob "job.json") -Value '{"files": [{"name": "house.hpscene", "size": 1}]}'
    Note "Uninstall Fresing Render in the install folder, answered N: `"$($l.TargetPath)`" $($l.Arguments) (in $($l.WorkingDirectory))"
    $no = Run-Bat $l.TargetPath "uninstall-no" 2 $l.Arguments "n"
    $kept = @()
    if ($no.Code -ne 2) { $kept += "exit code $($no.Code), expected 2" }
    if ($no.Text -notmatch "Remove Fresing Render from this PC\? Your projects, renders and backups are kept\. \(Y/N\)") { $kept += "no question" }
    if ($no.Text -notmatch "Nothing was removed") { $kept += "did not say 'Nothing was removed'" }
    if (-not (Test-Path -LiteralPath (Join-Path $InstallDir "installed.txt"))) { $kept += "installed.txt gone" }
    if (-not (Test-Path -LiteralPath (Join-Path $InstallDir "Tools\Uninstall-FresingRender.ps1"))) { $kept += "the uninstaller gone" }
    if (-not (Test-Path -LiteralPath $AppsKey)) { $kept += "the Installed-apps entry gone" }
    if (-not (Test-Path -LiteralPath (Join-Path $Desktop "Fresing Render.lnk"))) { $kept += "the Desktop shortcut gone" }
    foreach ($p in $links) { if (-not (Test-Path -LiteralPath $p)) { $kept += "$p gone" } }
    if (@(Get-ChildItem -LiteralPath $InstallDir -Directory -Filter "blender-*-windows-x64" -ErrorAction SilentlyContinue).Count -ne 1) { $kept += "Blender's folder gone" }
    foreach ($k in $kept) { Problem "Uninstall answered N: $k" }
    $Summary += "| Uninstall shortcut answered N: asks, nothing removed | $(if (-not $kept) { '✅' } else { '❌ ' + ($kept -join '; ') }) | $($no.Seconds) s |"
    # task 0358: a file of the user's own in the assets pack's folder is kept (Settings' Uninstall cannot answer: keep)
    $packDir = Join-Path $InstallDir "Fresing Assets"
    $ownName = "Mijn notities é.txt"
    $docsKeep = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Fresing Render\Own files from Fresing Assets"
    Remove-Item -LiteralPath $docsKeep -Recurse -Force -ErrorAction SilentlyContinue
    $withPack = Test-Path -LiteralPath (Join-Path $packDir "pack.json")
    if ($withPack) { Put-File (Join-Path $packDir $ownName) "my own notes" }
    # task 0943: with the pack's list unreadable every file in its folder counts as the user's; and the user's own files
    # in the install folder and in Blender's (a junction there leads to a folder elsewhere) stay
    if ($withPack) { Put-File (Join-Path $packDir "pack.json") "{" }
    $files = My-Files
    foreach ($k in $files.Keys) { Put-File (Join-Path $InstallDir $k) $files[$k] }
    # what the app writes beside its program when it is started without a console: it must not stay behind
    Put-File (Join-Path (Split-Path -Parent $links[1]) "Fresing Render console.log") "started"
    New-Item -ItemType Directory -Force -Path (Join-Path $InstallDir "Lege map é") | Out-Null
    $packSums = @{}
    if ($withPack) {
        foreach ($f in (Get-ChildItem -LiteralPath $packDir -Recurse -File -Force | Where-Object { $_.Name -ne "pack.json" })) {
            $packSums[$f.FullName.Substring($packDir.Length + 1)] = (Get-FileHash -Algorithm SHA256 -LiteralPath $f.FullName).Hash
        }
    }
    Put-File (Join-Path $ElseDir "elsewhere.blend") "a project elsewhere"
    $junction = Join-Path $InstallDir "Naar elders é"
    New-Item -ItemType Junction -Path $junction -Target $ElseDir | Out-Null
    $cmdLine = [string]$e.UninstallString
    $psArgs = $cmdLine.Substring($cmdLine.IndexOf(" ") + 1)
    Note "Settings > Installed apps > Uninstall (no keyboard input): $cmdLine"
    $r = Run-Bat $l.TargetPath "uninstall" 5 $psArgs
    if ($r.Text -match "\(Y/N\)") { Problem "Settings' Uninstall asked Y/N (Windows asks there itself)" }
    if (-not (Test-Path -LiteralPath $project)) { Problem "Uninstall removed a project in Documents" }
    Remove-Item -LiteralPath $project -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $AppsKey) { Problem "Uninstall left the entry in Installed apps" }
    if ((Gpu-Prefs).Count) { Problem "Uninstall left Windows' graphics preference of the app's programs" }
    if ($r.Text -notmatch "projects" ) { Problem "Uninstall did not say that projects are kept" }
    $bad = @(Changed-Files $InstallDir $files | ForEach-Object { "$_ is gone or changed" })
    if (@(Changed-Files $ElseDir @{ "elsewhere.blend" = "a project elsewhere" }).Count) { $bad += "the file behind a junction is gone" }
    if (-not (Test-Path -LiteralPath $junction)) { $bad += "the junction is gone" }
    if (-not (Test-Path -LiteralPath (Join-Path $InstallDir "Lege map é"))) { $bad += "an empty folder of the user's is gone" }
    $there = @(Get-ChildItem -LiteralPath $InstallDir -Recurse -File -Force -ErrorAction SilentlyContinue |
        ForEach-Object { $_.FullName.Substring($InstallDir.Length + 1) } | Where-Object { $files.Keys -notcontains $_ })
    if ($there.Count) { $bad += "$($there.Count) files of the app's are left ($(($there | Select-Object -First 5) -join ', '))" }
    if ($r.Text -notmatch "did not put there stay in") { $bad += "it did not say that files stay" }
    foreach ($b in $bad) { Problem "Uninstall with files of the user's own: $b" }
    $Summary += "| Uninstall: $($files.Count) files of the user's own in the install folder and a junction stay, by their SHA-256; nothing else does; said in a line | $(if (-not $bad) { '✅' } else { '❌ ' + ($bad -join '; ') }) | |"
    # (the test's own clean-up: the junction as a link, then the folder)
    if (Test-Path -LiteralPath $junction) { [IO.Directory]::Delete($junction) }
    Remove-Item -LiteralPath $InstallDir -Recurse -Force -ErrorAction SilentlyContinue
    if ($withPack) {
        # (the list was unreadable: every file of the pack's folder, by its SHA-256)
        $kept = -not @(Changed-Files $docsKeep @{ $ownName = "my own notes" }).Count
        foreach ($k in $packSums.Keys) {
            $f = Join-Path $docsKeep $k
            if (-not (Test-Path -LiteralPath $f) -or (Get-FileHash -Algorithm SHA256 -LiteralPath $f).Hash -ne $packSums[$k]) { $kept = $false; Write-Host "   not in Documents: $k" }
        }
        if (-not $kept) { Problem "Uninstall did not keep the user's own file of the assets pack folder in $docsKeep" }
        if ($r.Text -notmatch "own files from the Fresing assets folder were kept") { Problem "Uninstall did not say where the own files went" }
        $Summary += "| Uninstall: the pack folder goes (its list unreadable), a file of the user's own in it is kept in Documents | $(if ($kept) { '✅' } else { '❌' }) | |"
        Remove-Item -LiteralPath $docsKeep -Recurse -Force -ErrorAction SilentlyContinue
    } else {
        $Summary += "| Uninstall: own files of the assets pack | skipped: no pack was installed | |"
    }
    foreach ($p in $links) { if (Test-Path -LiteralPath $p) { Problem "Uninstall left $p" } }
    if (Test-Path -LiteralPath (Join-Path $Desktop "Fresing Render.lnk")) { Problem "Uninstall left the Desktop shortcut" }
    if (Test-Path -LiteralPath (Join-Path $Programs "Fresing Render.lnk")) { Problem "Uninstall left the Start-menu shortcut" }
    if (Test-Path -LiteralPath $OldMenu) { Problem "Uninstall left the Start-menu folder" }
    $leftLinks = @(Get-ChildItem -LiteralPath $Desktop -Filter "Fresing Render*.lnk" -ErrorAction SilentlyContinue)
    if ($leftLinks) { Problem "Uninstall left on the Desktop: $($leftLinks.Name -join ', ')" }
    if ($r.Text -notmatch "Fresing Render removed") { Problem "Uninstall did not say 'Fresing Render removed'" }
    # task 0217: only the app's own folder of the Toolbox folder goes
    if (Test-Path -LiteralPath (Join-Path $ToolboxHome "tools\nl.fresing.render")) { Problem "Uninstall left tools\nl.fresing.render in the Toolbox folder" }
    if (-not (Test-Path -LiteralPath (Join-Path $ToolboxHome "toolbox-folder.json"))) { Problem "Uninstall removed the Toolbox folder itself" }
    $Summary += "| Uninstall (the Installed-apps command, no question) | $(if ($Problems) { '❌' } else { '✅' }) exit code $($r.Code) | $($r.Seconds) s |"
    # a second run when the folder is already gone says so plainly (Uninstall.bat, the repository's uninstaller)
    $again = Run-Bat $l.TargetPath "uninstall-again" 2 ("-NoProfile -ExecutionPolicy Bypass -File `"" + (Join-Path (Resolve-Path (Join-Path $PSScriptRoot "..")).Path "installer\Uninstall-FresingRender.ps1") + "`" -InstallDir `"$InstallDir`"")
    $plain = ($again.Code -eq 0) -and ($again.Text -match "the folder is gone")
    if (-not $plain) { Problem "a second uninstall did not say plainly that the folder is gone (exit code $($again.Code))" }
    $Summary += "| Uninstall again: the folder is gone, said plainly | $(if ($plain) { '✅' } else { '❌' }) | $($again.Seconds) s |"
} else {
    if (-not $OnlyUpdate) {
        # ---- 1. unzip like a user -------------------------------------------------------
        if (Test-Path -LiteralPath $UnzipDir) { Remove-Item -LiteralPath $UnzipDir -Recurse -Force }
        Note "Unzipping $(Split-Path -Leaf $ReleaseZip) into '$UnzipDir'"
        Expand-Archive -LiteralPath $ReleaseZip -DestinationPath $UnzipDir
        $bat = Get-ChildItem -LiteralPath $UnzipDir -Recurse -Filter "Install.bat" | Select-Object -First 1
        if (-not $bat) { throw "Install.bat not found in $ReleaseZip" }
        $Here = $bat.DirectoryName
        $zipExt = Get-ChildItem -LiteralPath $Here -Filter "fresing_render-*.zip" | Select-Object -First 1
        if (-not $zipExt) { throw "fresing_render-<version>.zip not found in $ReleaseZip" }
        # 1054m trial branch only. Same kit and start script, with a CPU-only check in each private app.
        if ($Part -eq "j" -and $env:GITHUB_REF_NAME -eq "task/1054m-blender-53-trial") {
            Note "1054m: open the trial village in Blender 5.2.3 and 5.3.1"
            $trial = Join-Path $env:RUNNER_TEMP "FR53"
            $trialOutput = & python (Join-Path $PSScriptRoot "trial53/build.py") $zipExt.FullName $trial --check-windows $BlenderZip 2>&1
            $trialCode = $LASTEXITCODE
            Get-ChildItem -LiteralPath $trial -Filter "Results-*" -Directory | Copy-Item -Destination $OutDir -Recurse
            $trialOutput | Out-File (Join-Path $OutDir "trial.txt") -Encoding utf8
            if ($trialCode -ne 0) {
                Problem "1054m: trial verification failed ($trialCode)"
                $issues = @($trialOutput | Where-Object { "$_" -match 'error|exception|failed|cannot|wrong checksum|no unique|not found|preparing blender|setting up the trial|CHECK$' })
                if (-not $issues) { $issues = @($trialOutput | Select-Object -Last 5) }
                foreach ($line in ($issues | Select-Object -Last 12)) {
                    Problem ("1054m " + ("$line" -replace '[%\r\n]', ' '))
                }
            }
            else {
                Copy-Item -LiteralPath "$trial.zip" -Destination $OutDir
                $Summary += "| 1054m trial village in both app copies (no graphics card) | OK | |"
            }
        }
        $Expected = [regex]::Match($zipExt.Name, '^fresing_render-(\d+(\.\d+)*)').Groups[1].Value
        if (-not $Expected) { throw "no version in the name $($zipExt.Name)" }
        Note "Version in the zip: $Expected"
        if ($BlenderZip) { Copy-Item -LiteralPath $BlenderZip -Destination $Here }
        # task 0358: the pin next to Install.bat; part A also the zip (offline), part B none (no pack reachable)
        if ($AssetsPin) { Copy-Item -LiteralPath $AssetsPin -Destination (Join-Path $Here "assets_pin.json") -Force }
        if ($AssetsZip -and $Part -ne "b") { Copy-Item -LiteralPath $AssetsZip -Destination $Here -Force }
        if ($AssetsPin -and $Part -eq "b") { $env:FRESING_INSTALL_ASSETS_URL = "http://127.0.0.1:9/FresingAssets-unreachable.zip" }
    }
    if (-not $Expect) { $Expect = $Expected }

    # ---- U. in-app update: an old version updates itself ------------------------------
    if ($OldReleaseZip) {
        $OldDir = Join-Path $WorkDir "Oude versie é"
        if (Test-Path -LiteralPath $OldDir) { Remove-Item -LiteralPath $OldDir -Recurse -Force }
        Note "Unzipping the old build $(Split-Path -Leaf $OldReleaseZip) into '$OldDir'"
        Expand-Archive -LiteralPath $OldReleaseZip -DestinationPath $OldDir
        $oldBat = Get-ChildItem -LiteralPath $OldDir -Recurse -Filter "Install.bat" | Select-Object -First 1
        if ($BlenderZip) { Copy-Item -LiteralPath $BlenderZip -Destination $oldBat.DirectoryName }
        if ($AssetsZip) { Copy-Item -LiteralPath $AssetsZip -Destination $oldBat.DirectoryName -Force }   # never GitHub
        $oldZipExt = Get-ChildItem -LiteralPath $oldBat.DirectoryName -Filter "fresing_render-*.zip" | Select-Object -First 1
        $OldVersion = [regex]::Match($oldZipExt.Name, '^fresing_render-(\d+(\.\d+)*)').Groups[1].Value
        $url = ""
        if ($UpdateRepo) {
            $repoCopy = Join-Path $WorkDir "update listing é"
            if (Test-Path -LiteralPath $repoCopy) { Remove-Item -LiteralPath $repoCopy -Recurse -Force }
            Copy-Item -LiteralPath $UpdateRepo -Destination $repoCopy -Recurse
            $url = ([Uri](Join-Path $repoCopy "index.json")).AbsoluteUri
            if ($UpdateShare) {
                $url = "\\localhost\" + $repoCopy.Substring(0, 1) + "`$" + $repoCopy.Substring(2) + "\index.json"
                if (-not (Test-Path -LiteralPath $url)) { throw "this machine does not open its own share $url" }
            }
        } elseif ($UpdateFrom -and $UpdateFrom -ne "github") {
            $url = $UpdateFrom
        }
        Note "Install.bat of version $OldVersion, update address: $(if ($url) { $url } else { 'GitHub (default)' })"
        $r = Run-Bat $oldBat.FullName "install-old" 10 $(if ($url) { "-UpdateUrl `"$url`"" } else { "" })
        $ok = ($r.Code -eq 0) -and ($r.Text -match "Done\. Start 'Fresing Render' from the Desktop\.")
        if (-not $ok) { Problem "Install.bat of the old version failed (exit code $($r.Code)) - see install-old.log" }
        $Summary += "| Install.bat (old version $OldVersion, fresh) | $(if ($ok) { '✅' } else { '❌' }) exit code $($r.Code) | $($r.Seconds) s |"

        $exe = Get-ChildItem -LiteralPath $InstallDir -Recurse -Filter "blender.exe" -Depth 1 -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($ok) { Make-OldLayout }       # task 0212: the old build as an install before 0212 left it
        if ($ok -and $exe) {
            $portable = Join-Path $exe.DirectoryName "portable"
            $repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
            $script = Join-Path $repoRoot "tools\update_test_blender.py"
            $before = Join-Path $OutDir "update_before.json"
            $after = Join-Path $OutDir "update_after.json"
            Remove-Item -LiteralPath $before, $after -Force -ErrorAction SilentlyContinue
            $env:UPDATE_TEST_EXPECT = $Expect
            $env:UPDATE_TEST_OLD = $OldVersion
            $env:FRESING_UPDATE_WINDOW = "1"      # task 0520: the update's own window, also for an app in the background
            $env:UPDATE_TEST_PROJECT = Join-Path $WorkDir "Projecten é\Kraan – update test.blend"
            $env:UPDATE_TEST_URL = $(if ($url) { $url } elseif ($env:GITHUB_REPOSITORY) { "https://github.com/$($env:GITHUB_REPOSITORY)/releases/latest/download/index.json" } else { "https://github.com/Fresing-nl/CAD-render-animation/releases/latest/download/index.json" })
            $env:FRESING_UPDATE_RESTART = ConvertTo-Json -Compress @($exe.FullName, "--background", "--python-exit-code", "1",
                                                                     "--python", $script, "--", "after", $after)
            Note "The old app looks for an update, presses Update now and closes"
            $proxies = "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"
            if ($UpdateRepo) { foreach ($v in $proxies) { Set-Item "Env:$v" "http://127.0.0.1:9" } }     # no network
            $t0 = Get-Date
            $log = Join-Path $OutDir "update_before_blender.log"
            $p = Start-Process -FilePath $exe.FullName -ArgumentList @("--background", "--python-exit-code", "1", "--python",
                    "`"$script`"", "--", "before", "`"$before`"") -NoNewWindow -PassThru `
                    -RedirectStandardOutput $log -RedirectStandardError (Join-Path $OutDir "update_before_blender.stderr.log")
            $null = $p.Handle
            if ($UpdateRepo) { foreach ($v in $proxies) { Remove-Item "Env:$v" -ErrorAction SilentlyContinue } }
            if (-not $p.WaitForExit(10 * 60 * 1000)) {
                & taskkill /T /F /PID $p.Id | Out-Null
                Problem "the old app did not close within 10 minutes"
            }
            Get-Content -LiteralPath $log | ForEach-Object { Write-Host "   $_" }
            Note "Waiting for update_helper.py to install and start the app again"
            $deadline = (Get-Date).AddMinutes(10)
            while (-not (Test-Path -LiteralPath $after) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 1 }
            $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds)
            # the app started again (and the helper) must be gone before Install.bat runs over it
            $gone = (Get-Date).AddSeconds(90)
            do {
                $left = Get-Process -Name blender, blender-launcher, "Fresing Render", python -ErrorAction SilentlyContinue |
                    Where-Object { $procPath = $_.Path; $procPath -and $procPath.StartsWith("$InstallDir\", [StringComparison]::OrdinalIgnoreCase) }
                if ($left) { Start-Sleep -Seconds 1 }
            } while ($left -and (Get-Date) -lt $gone)
            if ($left) { Problem "still running 90 s after the update: $($left.Path -join ', ')" }
            foreach ($f in @($before, $after)) {
                $label = if ($f -eq $before) { "old app" } else { "after the update" }
                if (-not (Test-Path -LiteralPath $f)) { Problem "$label wrote no results ($(Split-Path -Leaf $f))"; continue }
                $res = Get-Content -LiteralPath $f -Raw -Encoding utf8 | ConvertFrom-Json
                foreach ($c in $res.checks) {
                    $Summary += "| Update, $($label): $($c[0]) | $(if ($c[1]) { '✅' } else { '❌ ' + $c[2] }) | |"
                    if (-not $c[1]) { Problem "update, $($label): $($c[0]) - $($c[2])" }
                }
            }
            $updLog = Join-Path $portable "config\fresing_update\update.log"
            $logText = if (Test-Path -LiteralPath $updLog) { Get-Content -LiteralPath $updLog -Raw -Encoding utf8 } else { "" }
            if (Test-Path -LiteralPath $updLog) { Copy-Item -LiteralPath $updLog -Destination (Join-Path $OutDir "update.log") }
            Write-Host "----- update.log -----"; Write-Host $logText
            $manifest = Join-Path $portable "extensions\user_default\fresing_render\blender_manifest.toml"
            $ver = ""
            if (Test-Path -LiteralPath $manifest) {
                $ver = [regex]::Match((Get-Content -LiteralPath $manifest -Raw), '(?m)^version\s*=\s*"([^"]+)"').Groups[1].Value
            }
            $tmpl = Join-Path $portable "scripts\startup\bl_app_templates_user\fresing_render\__init__.py"
            $shipped = Join-Path $portable "extensions\user_default\fresing_render\app_template_files\__init__.py"
            $sameTemplate = (Test-Path -LiteralPath $tmpl) -and (Test-Path -LiteralPath $shipped) -and
                ((Get-FileHash -LiteralPath $tmpl).Hash -eq (Get-FileHash -LiteralPath $shipped).Hash)
            $guideLnk = Join-Path $ToolsDir "User guide.lnk"
            $guideOk = $false
            if (Test-Path -LiteralPath $guideLnk) {
                $guideOk = Test-Path -LiteralPath ((New-Object -ComObject WScript.Shell).CreateShortcut($guideLnk).TargetPath)
            }
            $files = [ordered]@{
                "Update: extension $Expect installed (found '$ver')" = ($ver -eq $Expect)
                "Update: app template = the one in the new extension" = $sameTemplate
                "Update: log says installed and started again" = ($logText -match "OK: Updated to" -and $logText -match "started again:")
                "Update: the update window showed, followed the install and closed by itself (task 0520)" = (
                    $logText -match "window: shown" -and $logText -match "window: Installing" -and $logText -match "window: closed \(by itself\)")
                "Update: user guide shortcut still opens the guide" = $guideOk
                "Update: licence files arrived inside the extension" = (Test-Path -LiteralPath (Join-Path $portable "extensions\user_default\fresing_render\licenses\LICENSE"))
            }
            foreach ($k in $files.Keys) {
                if (-not $files[$k]) { Problem $k }
                $Summary += "| $k | $(if ($files[$k]) { '✅' } else { '❌' }) | |"
            }
            $Summary += "| Update: old app start -> new app checked | | $secs s |"
            Check-OneShortcut "after the old build updated itself in the app"
            Check-AppsEntry "after the old build updated itself in the app" $Expect
            # task 0973: an update stopped at the four hardest places, then the next update or Install.bat (real Blender installs)
            if ($bat -and $zipExt -and $ver -eq $Expect) {
                Note "An update that is stopped half-way, four times"
                $py = Get-ChildItem -Path (Join-Path $exe.DirectoryName "*\python\bin\python.exe") | Select-Object -First 1
                $stopArgs = @("-X", "utf8", (Join-Path $repoRoot "tools\ci_update_stops.py"), "--blender", $exe.FullName, "--user", $portable,
                              "--older", $oldZipExt.FullName, "--this", $zipExt.FullName, "--work", (Join-Path $WorkDir "stops"))
                $t0 = Get-Date
                & $py.FullName @stopArgs --out (Join-Path $OutDir "update_stops.json") --leave-last | Out-Host
                $r = Run-Bat $bat.FullName "install-after-stop" 10
                if ($r.Code -ne 0 -or $r.Text -notmatch "Done\. Start 'Fresing Render' from the Desktop\.") { Problem "Install.bat after a stopped update failed (exit code $($r.Code)) - see install-after-stop.log" }
                if ($r.Text -notmatch "A whole version stands again") { Problem "Install.bat did not first put right what the stopped update left" }
                & $py.FullName @stopArgs --out (Join-Path $OutDir "update_stops_install.json") --installed | Out-Host
                foreach ($f in "update_stops.json", "update_stops_install.json") {
                    $f = Join-Path $OutDir $f
                    if (-not (Test-Path -LiteralPath $f)) { Problem "the stopped updates wrote no results ($(Split-Path -Leaf $f))"; continue }
                    foreach ($c in (Get-Content -LiteralPath $f -Raw -Encoding utf8 | ConvertFrom-Json).checks) {
                        $Summary += "| Stopped update: $($c[0]) | $(if ($c[1]) { '✅' } else { '❌ ' + $c[2] }) | |"
                        if (-not $c[1]) { Problem "stopped update: $($c[0]) - $($c[2])" }
                    }
                }
                if (Test-Path -LiteralPath $updLog) { Get-Content -LiteralPath $updLog -Encoding utf8 | Select-Object -Last 60 | Out-Host }
                $Summary += "| Stopped updates: four stops, the next starts and Install.bat | | $([math]::Round(((Get-Date) - $t0).TotalSeconds)) s |"
            }
            foreach ($v in "UPDATE_TEST_EXPECT", "UPDATE_TEST_OLD", "UPDATE_TEST_URL", "UPDATE_TEST_PROJECT", "FRESING_UPDATE_RESTART") {
                Remove-Item "Env:$v" -ErrorAction SilentlyContinue
            }
        } elseif ($ok) {
            Problem "no blender.exe after installing the old version"
        }
    }
    if (-not $OnlyUpdate -and $Part -ne "u") {        # task 0583a: part u is the in-app update alone
        # ---- 2. install twice: fresh, then repair over it (parts b, j and p: once) ------------
        foreach ($round in $(if ($Part -in @("b", "j", "p")) { @("install") } else { @("install", "repair") })) {
            # task 0212: the repair runs over an older install's shortcuts, one of them someone else's
            if ($round -eq "repair") { Make-OldLayout -Foreign }
            Note "Install.bat ($round)"
            $r = Run-Bat $bat.FullName $round
            $done = $r.Text -match "Done\. Start 'Fresing Render' from the Desktop\."
            $ok = $done -and ($r.Code -eq 0)
            if (-not $done) { Problem "Install.bat ($round) did not reach 'Done.' - see $round.log" }
            if ($r.Code -ne 0) { Problem "Install.bat ($round) ended with exit code $($r.Code)" }
            $Summary += "| Install.bat ($round) | $(if ($ok) { '✅' } else { '❌' }) exit code $($r.Code) | $($r.Seconds) s |"
            if (-not $ok) { break }
            if ($round -eq "repair") {
                $foreign = Join-Path $Desktop "Fresing Render - PC check (heavy).lnk"
                $kept = (Test-Path -LiteralPath $foreign) -and ((New-Object -ComObject WScript.Shell).CreateShortcut($foreign).TargetPath -like "*notepad.exe")
                if (-not $kept) { Problem "Install.bat (repair) removed a shortcut that points elsewhere (someone else's)" }
                $Summary += "| Install.bat (repair): an old-named shortcut that points elsewhere is left alone | $(if ($kept) { '✅' } else { '❌' }) | |"
                Remove-Item -LiteralPath $foreign -Force -ErrorAction SilentlyContinue
            }
            Check-OneShortcut "after Install.bat ($round)"
            if ($AssetsPin) { Check-Pack $round $r }
        }
        if ($ok -and $Part -in @("all", "a", "i")) { Check-StoppedRepair; Check-KeepsFiles }
        if ($AssetsPin -and $Part -eq "b") {
            # no pack reachable at the first install; now a repair downloads it (a local server stands in for GitHub)
            $serveDir = Split-Path -Parent $AssetsZip
            $port = 8735
            $server = Start-Process -FilePath "python" -ArgumentList @("-m", "http.server", "$port", "--bind", "127.0.0.1",
                        "--directory", "`"$serveDir`"") -PassThru -NoNewWindow -RedirectStandardOutput (Join-Path $OutDir "pack_server.log") `
                        -RedirectStandardError (Join-Path $OutDir "pack_server.stderr.log")
            $url = "http://127.0.0.1:$port/$(Split-Path -Leaf $AssetsZip)"
            for ($i = 0; $i -lt 30; $i++) {
                try { Invoke-WebRequest -Uri $url -Method Head -UseBasicParsing -TimeoutSec 2 | Out-Null; break } catch { Start-Sleep -Seconds 1 }
            }
            $env:FRESING_INSTALL_ASSETS_URL = $url
            try {
                Note "Install.bat (repair, the pack downloaded from $url)"
                $r = Run-Bat $bat.FullName "repair-download"
                $ok = ($r.Code -eq 0) -and ($r.Text -match "Done\. Start 'Fresing Render' from the Desktop\.")
                if (-not $ok) { Problem "Install.bat (repair, pack download) failed (exit code $($r.Code)) - see repair-download.log" }
                $Summary += "| Install.bat (repair, the pack downloaded) | $(if ($ok) { '✅' } else { '❌' }) exit code $($r.Code) | $($r.Seconds) s |"
                Check-Pack "download" $r
            } finally {
                Remove-Item Env:FRESING_INSTALL_ASSETS_URL -ErrorAction SilentlyContinue
                Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue
            }
        }

        # ---- 3. what the installer must leave behind ------------------------------------
        $BlenderExe = Get-ChildItem -LiteralPath $InstallDir -Recurse -Filter "blender.exe" -Depth 1 -ErrorAction SilentlyContinue | Select-Object -First 1
        $checks = [ordered]@{
            "Blender program"          = [bool]$BlenderExe
            "installed.txt"            = Test-Path -LiteralPath (Join-Path $InstallDir "installed.txt")
            "Desktop shortcut"         = Test-Path -LiteralPath (Join-Path $Desktop "Fresing Render.lnk")
            "Start-menu shortcut"      = Test-Path -LiteralPath (Join-Path $Programs "Fresing Render.lnk")
            "Self-test shortcut (Tools folder)" = Test-Path -LiteralPath (Join-Path $ToolsDir "Self test.lnk")
            "PC check shortcuts (Tools folder)" = (Test-Path -LiteralPath (Join-Path $ToolsDir "PC check (quick).lnk")) -and
                                         (Test-Path -LiteralPath (Join-Path $ToolsDir "PC check (full).lnk")) -and
                                         (Test-Path -LiteralPath (Join-Path $ToolsDir "PC check (heavy).lnk"))
        }
        if ($BlenderExe) {
            $portable = Join-Path $BlenderExe.DirectoryName "portable"
            $manifest = Join-Path $portable "extensions\user_default\fresing_render\blender_manifest.toml"
            $ver = ""
            if (Test-Path -LiteralPath $manifest) {
                $ver = [regex]::Match((Get-Content -LiteralPath $manifest -Raw), '(?m)^version\s*=\s*"([^"]+)"').Groups[1].Value
            }
            $checks["Extension $Expected installed (found '$ver')"] = ($ver -eq $Expected)
            $checks["App template"] = Test-Path -LiteralPath (Join-Path $portable "scripts\startup\bl_app_templates_user\fresing_render\__init__.py")
            $checks["Preferences saved"] = Test-Path -LiteralPath (Join-Path $portable "config\userpref.blend")
            # task 0276: Blender's own quick set-up cannot come (preferences saved) and the template hands the first
            # start to the app's set-up (first_setup.at_load)
            $tpl = Join-Path $portable "scripts\startup\bl_app_templates_user\fresing_render\__init__.py"
            $checks["No Blender quick set-up: the template hands the first start to the Fresing set-up"] = (Test-Path -LiteralPath $tpl) -and
                ((Get-Content -LiteralPath $tpl -Raw) -match "first_setup")
            # task 0206: the licence files, Blender's own licence folder, Blender's extension sync off
            $licDir = Join-Path $InstallDir "licenses"
            $checks["Licence files next to the app"] = (Test-Path -LiteralPath (Join-Path $licDir "LICENSE")) -and
                (Test-Path -LiteralPath (Join-Path $licDir "THIRD-PARTY-NOTICES.md")) -and
                (Test-Path -LiteralPath (Join-Path $licDir "third-party\SOURCES.txt"))
            $inExt = Join-Path $portable "extensions\user_default\fresing_render\licenses"
            $checks["Licence files inside the extension"] = (Test-Path -LiteralPath (Join-Path $inExt "LICENSE")) -and
                (Test-Path -LiteralPath (Join-Path $inExt "THIRD-PARTY-NOTICES.md")) -and
                (Test-Path -LiteralPath (Join-Path $inExt "third-party\SOURCES.txt"))
            $checks["Blender's own license folder"] = [bool](Get-ChildItem -LiteralPath (Join-Path $BlenderExe.DirectoryName "license") -ErrorAction SilentlyContinue | Select-Object -First 1)
            $syncProbe = "import bpy, sys; on = [r.name for r in bpy.context.preferences.extensions.repos if r.use_remote_url and r.use_sync_on_startup]; print('SYNC-ON-START:', on); sys.exit(1 if on else 0)"
            $oldEap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
            & $BlenderExe.FullName --background --python-expr $syncProbe 2>&1 | ForEach-Object { Write-Host "   $_" }
            $syncCode = $LASTEXITCODE
            $ErrorActionPreference = $oldEap
            $checks["Blender's extension sync off at start (exit code $syncCode)"] = ($syncCode -eq 0)
            # task 0217: the Toolbox folder and the app's manifest, and what only Windows shows (tools/ci_toolbox_windows.py)
            $checks["Toolbox folder and manifest under %USERPROFILE%"] = (Test-Path -LiteralPath (Join-Path $ToolboxHome "toolbox-folder.json")) -and
                (Test-Path -LiteralPath (Join-Path $ToolboxHome "tools\nl.fresing.render\toolbox.json"))
            if ($testApp) {
                $tbScript = Join-Path $PSScriptRoot "ci_toolbox_windows.py"
                $oldEap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
                $realProfile = $env:USERPROFILE
                $env:USERPROFILE = $FakeProfile          # only for this one Blender: Python's home folder
                try {
                    & $BlenderExe.FullName --background --python-exit-code 1 --python $tbScript -- (Join-Path $FakeProfile "Toolbox") 2>&1 | ForEach-Object { Write-Host "   $_" }
                    $tbCode = $LASTEXITCODE
                } finally { $env:USERPROFILE = $realProfile }
                $ErrorActionPreference = $oldEap
                $checks["Toolbox inbox on Windows: short file, open status.json, junction (exit code $tbCode)"] = ($tbCode -eq 0)
                # task 0878a: the render server between two programs, and a real film through the installed app (tools/ci_server_windows.py)
                $srvWatch = [System.Diagnostics.Stopwatch]::StartNew()
                $oldEap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
                & $BlenderExe.FullName --background --python-exit-code 1 --python (Join-Path $PSScriptRoot "ci_server_windows.py") -- (Join-Path $WorkDir "render server") 2>&1 |
                    Tee-Object -FilePath (Join-Path $OutDir "render_server.txt") | ForEach-Object { Write-Host "   $_" }
                $srvCode = $LASTEXITCODE
                $ErrorActionPreference = $oldEap
                $checks["Render server on this PC, $([math]::Round($srvWatch.Elapsed.TotalSeconds)) s (exit code $srvCode)"] = ($srvCode -eq 0)
                # task 0245: the toolbox format's W2 (junctions) and W3 (status.json replaced while another process reads
                # it, 40 s) with the installed Blender's own python.exe, and at the same time with the runner's Python 3.11
                $w23Script = Join-Path $PSScriptRoot "ci_toolbox_w2w3.py"
                $blPython = Get-ChildItem -LiteralPath $BlenderExe.Directory.FullName -Recurse -Filter "python.exe" -Depth 4 -ErrorAction SilentlyContinue |
                    Where-Object { $_.FullName -match '\\python\\bin\\python\.exe$' } | Select-Object -First 1
                $py311 = Get-ChildItem -Path (Join-Path "$env:RUNNER_TOOL_CACHE" "Python\3.11.*\x64\python.exe") -ErrorAction SilentlyContinue |
                    Select-Object -First 1
                $oldEap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
                $w23Watch = [System.Diagnostics.Stopwatch]::StartNew()
                $w23Runs = @()
                $p311 = $null
                if ($py311) {
                    $log311 = Join-Path $OutDir "toolbox_w2w3_py311.txt"
                    $p311 = Start-Process -FilePath $py311.FullName -PassThru -NoNewWindow -RedirectStandardOutput $log311 `
                        -RedirectStandardError "$log311.err" -ArgumentList @("`"$w23Script`"", "`"$(Join-Path $WorkDir 'w2w3 py311 é')`"", "--label", "runner-3.11")
                }
                if ($blPython) {
                    & $blPython.FullName $w23Script (Join-Path $WorkDir "w2w3 blender é") --label "Blender" 2>&1 | Tee-Object -Variable w23Out | ForEach-Object { Write-Host "   $_" }
                    $w23Runs += , @("Blender's Python", $LASTEXITCODE, ($w23Out | Out-String))
                } else { Problem "W2/W3: no python.exe in the installed Blender" }
                if ($p311) {
                    $p311.WaitForExit()
                    $t311 = (Get-Content -LiteralPath $log311 -Raw) + (Get-Content -LiteralPath "$log311.err" -Raw -ErrorAction SilentlyContinue)
                    $t311 -split "`n" | ForEach-Object { Write-Host "   [3.11] $_" }
                    $w23Runs += , @("runner's Python 3.11", $p311.ExitCode, $t311)
                } else { $Summary += "| W2/W3 with the runner's Python 3.11 | skipped: no Python 3.11 in $env:RUNNER_TOOL_CACHE | |" }
                $w23Secs = [math]::Round($w23Watch.Elapsed.TotalSeconds, 1)
                $ErrorActionPreference = $oldEap
                foreach ($run in $w23Runs) {
                    $line = ($run[2] -split "`n" | Where-Object { $_ -match '^W2W3 ' } | Select-Object -Last 1)
                    $detail = "no result line"
                    if ($line) {
                        $j = $line.Substring(5) | ConvertFrom-Json
                        $detail = "Python $($j.python), $($j.windows); refused writes $($j.w3.refused_writes) " +
                            "($($j.w3.refused_quick_reads) quick reads / $($j.w3.refused_held_reads) held 0.5 s), longest refused " +
                            "$($j.w3.longest_refused_s) s, over 0.25 s: $($j.w3.refused_over_0_25_s); reader $($j.w3.reader | ConvertTo-Json -Compress)"
                    }
                    if ($run[1] -ne 0) { Problem "W2/W3 with $($run[0]) failed (exit code $($run[1]))" }
                    $Summary += "| W2/W3 (task 0245) with $($run[0]) | $(if ($run[1] -eq 0) { '✅' } else { '❌' }) $detail | $w23Secs s |"
                }
            }
        }
        foreach ($k in $checks.Keys) {
            if (-not $checks[$k]) { Problem "missing after install: $k" }
            $Summary += "| $k | $(if ($checks[$k]) { '✅' } else { '❌' }) | |"
        }

        if ($testApp) {
        # ---- 3b. the Fresing icon (task 0169) ------------------------------------------------
        $IconFile = Join-Path $InstallDir "fresing-render.ico"
        $sh = New-Object -ComObject WScript.Shell
        $shellApp = New-Object -ComObject Shell.Application
        function Read-Lnk([string]$path) {
            $l = $sh.CreateShortcut($path)
            $id = ""
            try { $id = "" + $shellApp.NameSpace((Split-Path -Parent $path)).ParseName((Split-Path -Leaf $path)).ExtendedProperty("System.AppUserModel.ID") } catch { }
            return @{ Icon = $l.IconLocation; Target = $l.TargetPath; Args = $l.Arguments; Id = $id }
        }
        function Our-Links() {
            @(Get-ChildItem -LiteralPath $Desktop -Filter "Fresing Render*.lnk" -ErrorAction SilentlyContinue) +
            @(Get-ChildItem -LiteralPath $Programs -Filter "Fresing Render.lnk" -ErrorAction SilentlyContinue) +
            @(Get-ChildItem -LiteralPath $ToolsDir -Filter "*.lnk" -ErrorAction SilentlyContinue)
        }
        function Check-Links([string]$when) {
            $links = Our-Links
            $bad = @()
            foreach ($f in $links) {
                $r = Read-Lnk $f.FullName
                $iconOk = ($r.Icon -ieq "$IconFile,0") -and ($r.Icon -notmatch 'blender(-launcher)?\.exe')
                if (-not $iconOk) { $bad += "$($f.Name): icon '$($r.Icon)'" }
                if ($r.Args -match '--app-template fresing_render' -and $r.Id -ne "Fresing.Render") { $bad += "$($f.Name): app ID '$($r.Id)'" }
                # task 0177: the app's shortcuts start "Fresing Render.exe" (the console ones stay on blender.exe)
                $wantExe = $(if ($f.Name -eq "Safe start.lnk") { Join-Path $BlenderExe.DirectoryName "blender-launcher.exe" } else { $AppExe })
                if ($r.Args -match '--app-template fresing_render' -and $AppExe -and $r.Target -ine $wantExe) { $bad += "$($f.Name): starts '$($r.Target)'" }
                Write-Host "   $($f.Name): icon '$($r.Icon)', app ID '$($r.Id)', starts '$(Split-Path -Leaf $r.Target)'"
            }
            $ok = ($links.Count -ge 8) -and (-not $bad) -and (Test-Path -LiteralPath $IconFile)
            if (-not $ok) { Problem "icon ($when): $($links.Count) shortcuts, icon file $(Test-Path -LiteralPath $IconFile); $($bad -join '; ')" }
            $script:Summary += "| Fresing icon + app ID on every shortcut ($when, $($links.Count)) | $(if ($ok) { '✅' } else { '❌ ' + ($bad -join '; ') }) | |"
        }
        # ---- 3c. "Fresing Render.exe" (task 0177): Task Manager's name, no console, Defender, no Mark of the Web -------
        $AppExe = ""
        if ($BlenderExe) {
            $AppExe = Join-Path $BlenderExe.DirectoryName "Fresing Render.exe"
            $exeOk = Test-Path -LiteralPath $AppExe
            $Summary += "| Fresing Render.exe made by Install.bat | $(if ($exeOk) { '✅' } else { '❌' }) | |"
            if (-not $exeOk) { Problem "Install.bat made no Fresing Render.exe"; $AppExe = "" }
        }
        if ($AppExe) {
            $fileDesc = (Get-Item -LiteralPath $AppExe).VersionInfo.FileDescription
            $zone = Get-Item -LiteralPath $AppExe -Stream Zone.Identifier -ErrorAction SilentlyContinue
            # the running process, as Task Manager reads it (a background run that waits a little)
            $p = Start-Process -FilePath $AppExe -ArgumentList @("--background", "--factory-startup", "--python-expr",
                    "`"import time; time.sleep(25)`"") -WorkingDirectory $BlenderExe.DirectoryName -PassThru -WindowStyle Hidden
            $runDesc = ""; $runProduct = ""
            for ($i = 0; $i -lt 20 -and -not $runDesc; $i++) {
                Start-Sleep -Seconds 1
                try { $gp = Get-Process -Id $p.Id -ErrorAction Stop; $runDesc = $gp.Description; $runProduct = $gp.Product } catch { }
            }
            $running = [bool](Get-Process -Id $p.Id -ErrorAction SilentlyContinue)
            if ($running) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
            Write-Host "   Fresing Render.exe: file '$fileDesc', running process '$runDesc' / '$runProduct'"
            $rows = [ordered]@{
                "Fresing Render.exe: FileDescription of the file = Fresing Render ('$fileDesc')" = ($fileDesc -eq "Fresing Render")
                "Fresing Render.exe: the running process is called Fresing Render ('$runDesc')" = ($runDesc -eq "Fresing Render" -and $runProduct -eq "Fresing Render")
                "Fresing Render.exe: kept running until stopped (not blocked)" = $running
                "Fresing Render.exe: no Mark of the Web (SmartScreen does not check it)" = (-not $zone)
            }
            # Windows Defender: scan the copy (exit code 0 = nothing found, 2 = a threat)
            $mpcmd = Join-Path $env:ProgramFiles "Windows Defender\MpCmdRun.exe"
            if (Test-Path -LiteralPath $mpcmd) {
                for ($try = 1; $try -le 4; $try++) {
                    $scan = & $mpcmd -Scan -ScanType 3 -File $AppExe -DisableRemediation 2>&1 | ForEach-Object { "$_" }
                    $scanCode = $LASTEXITCODE
                    $scan | Select-Object -Last 6 | ForEach-Object { Write-Host "   (Defender) $_" }
                    # 0x800106ba: Defender's own service does not answer (it restarts, seen in task 0943) - no verdict, ask again
                    if ($scanCode -eq 0 -or ($scan -join " ") -notmatch "0x800106ba") { break }
                    Start-Sleep -Seconds 20
                }
                $rows["Fresing Render.exe: Windows Defender scan finds nothing (exit code $scanCode)"] = ($scanCode -eq 0)
            } else {
                $Summary += "| Fresing Render.exe: Windows Defender scan | skipped: no Defender on this machine | |"
            }
            foreach ($k in $rows.Keys) {
                if (-not $rows[$k]) { Problem $k }
                $Summary += "| $k | $(if ($rows[$k]) { '✅' } else { '❌' }) | |"
            }
        }

        Note "Settings > Apps > Installed apps (Install.bat)"
        Check-AppsEntry "after Install.bat" $Expected
        Check-UninstallLinks "after Install.bat"
        # (the log is in the console's code page: the accent of the install folder is not compared)
        $closing = "To remove Fresing Render later: Settings > Apps > Installed apps, or 'Uninstall Fresing Render' in "
        $said = Get-Content -LiteralPath (Join-Path $OutDir "install.log") -Raw -ErrorAction SilentlyContinue
        $saysIt = [bool]$said -and ($said -match ([regex]::Escape($closing) + ".*\\FresingRender"))
        if (-not $saysIt) { Problem "Install.bat's last lines do not say where uninstall is ('$closing')" }
        $Summary += "| Install.bat says where uninstall is | $(if ($saysIt) { '✅' } else { '❌' }) | |"
        Check-GpuPref "after Install.bat"

        Note "Fresing icon on the shortcuts (Install.bat)"
        Check-Links "after Install.bat"

        # an install from before 0169 / 0177: Blender's icon, no app ID, no icon file, the app shortcut on Blender's
        # launcher and no Fresing Render.exe; the app's start-up refresh fixes it
        if ($BlenderExe) {
            Note "An older install's shortcuts: refreshed by the app's code (tools/appicon_test.py)"
            $launcher = Join-Path $BlenderExe.DirectoryName "blender-launcher.exe"
            foreach ($old in @((Join-Path $Desktop "Fresing Render.lnk"), (Join-Path $ToolsDir "Self test.lnk"))) {
                $r = Read-Lnk $old
                Remove-Item -LiteralPath $old -Force
                $l = $sh.CreateShortcut($old)
                $l.TargetPath = $(if ($r.Args -match 'app-template') { $launcher } else { $r.Target })
                $l.Arguments = $r.Args; $l.WorkingDirectory = $BlenderExe.DirectoryName
                $l.IconLocation = "$($BlenderExe.FullName),0"; $l.Save()
            }
            Remove-Item -LiteralPath $IconFile -Force -ErrorAction SilentlyContinue
            foreach ($f in @("Fresing Render.exe", "fresing-render-exe.json")) {
                Remove-Item -LiteralPath (Join-Path $BlenderExe.DirectoryName $f) -Force -ErrorAction SilentlyContinue
            }
            Remove-Item -LiteralPath (Join-Path $ToolsDir "Safe start.lnk") -Force -ErrorAction SilentlyContinue
            $res = Join-Path $OutDir "appicon_test.json"
            $script = Join-Path (Resolve-Path (Join-Path $PSScriptRoot "..")).Path "tools\appicon_test.py"
            $log = Join-Path $OutDir "appicon_test.log"
            $t0 = Get-Date
            $p = Start-Process -FilePath $BlenderExe.FullName -ArgumentList @("--background", "--python-exit-code", "1", "--python",
                    "`"$script`"", "--", "`"$res`"") -NoNewWindow -PassThru -RedirectStandardOutput $log `
                    -RedirectStandardError (Join-Path $OutDir "appicon_test.stderr.log")
            $null = $p.Handle
            if (-not $p.WaitForExit(5 * 60 * 1000)) { & taskkill /T /F /PID $p.Id | Out-Null; Problem "appicon_test.py did not finish in 5 minutes" }
            Get-Content -LiteralPath $log | ForEach-Object { Write-Host "   $_" }
            if (-not (Test-Path -LiteralPath $res)) { Problem "appicon_test.py wrote no results" }
            else {
                foreach ($c in (Get-Content -LiteralPath $res -Raw -Encoding utf8 | ConvertFrom-Json).checks) {
                    $Summary += "| Icon: $($c[0]) | $(if ($c[1]) { '✅' } else { '❌ ' + $c[2] }) | |"
                    if (-not $c[1]) { Problem "icon: $($c[0]) - $($c[2])" }
                }
            }
            $Summary += "| Icon: older install refreshed + window checks | | $([math]::Round(((Get-Date) - $t0).TotalSeconds)) s |"
            Check-Links "older install after the app's refresh"
            Check-OneShortcut "after the app's refresh of an older install"
            Check-UninstallLinks "older install after the app's refresh"
        }
        }

        # task 0358: the made-up test pack only tests the install, repair, download and uninstall of a pack; its invented
        # looks (a weld look without ripples …) must not judge the self-test and the PC check: they run as on a PC with
        # no pack (FRESING_ASSETS = an empty folder). A real pinned pack (task 0365) stays in use for them.
        if ($AssetsPin -and ((Get-Content -LiteralPath $AssetsPin -Raw -Encoding utf8 | ConvertFrom-Json).licence_id -eq "fresing-assets-test")) {
            $noPack = Join-Path $WorkDir "no assets pack"
            New-Item -ItemType Directory -Force -Path $noPack | Out-Null
            $env:FRESING_ASSETS = $noPack
            $Summary += "| Self-test and PC check run without the made-up test pack (FRESING_ASSETS = an empty folder) | | |"
        }

        # ---- 4. the self-test, started exactly like its shortcut in the Tools folder (task 0212) ---------
        $lnkPath = Join-Path $ToolsDir "Self test.lnk"
        if ($testApp -and -not (Test-Path -LiteralPath $lnkPath)) { Problem "no self-test shortcut in the Tools folder" }
        if ($testApp -and (Test-Path -LiteralPath $lnkPath)) {
            $lnk = (New-Object -ComObject WScript.Shell).CreateShortcut($lnkPath)
            Note "Self-test: `"$($lnk.TargetPath)`" $($lnk.Arguments)"
            $report = Join-Path $Desktop "Fresing Render self-test.txt"
            Remove-Item -LiteralPath $report -Force -ErrorAction SilentlyContinue
            $log = Join-Path $OutDir "selftest_blender.log"
            $t0 = Get-Date
            $p = Start-Process -FilePath $lnk.TargetPath -ArgumentList $lnk.Arguments -WorkingDirectory $lnk.WorkingDirectory `
                -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError (Join-Path $OutDir "selftest_blender.stderr.log")
            $null = $p.Handle
            if (-not $p.WaitForExit($SelfTestMinutes * 60 * 1000)) {
                & taskkill /T /F /PID $p.Id | Out-Null
                Problem "the self-test did not finish within $SelfTestMinutes minutes"
            }
            $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds)
            Write-Host "----- self-test output -----"
            Get-Content -LiteralPath $log | ForEach-Object { Write-Host "   $_" }
            if (Test-Path -LiteralPath $report) {
                Copy-Item -LiteralPath $report -Destination (Join-Path $OutDir "Fresing Render self-test.txt")
            } else {
                Problem "the self-test wrote no report on the Desktop"
            }
            if ($Part -eq "j") {
                & python (Join-Path $PSScriptRoot "ci_check_selftest.py") (Join-Path $OutDir "Fresing Render self-test.txt") --title "Windows self-test" --strict
                if ($LASTEXITCODE -ne 0) { Problem "Windows self-test failed the strict verdict" }
            }
            $renders = Join-Path $Desktop "Fresing Render self-test"
            if (Test-Path -LiteralPath $renders) { Copy-Item -LiteralPath $renders -Destination (Join-Path $OutDir "renders") -Recurse }
            $Summary += "| Self-test (Tools-folder shortcut) | finished, judged below | $secs s |"
        }

        # ---- 6. the PC check (Full), then Heavy scaled down (task 0033), each started exactly like its
        #         shortcut in the Tools folder (task 0212) ----------------------------------------------
        $pcModes = switch ($Part) { "a" { @("full") } "p" { @("full") } "b" { @("heavy") } "i" { @() } "j" { @() } default { @("full", "heavy") } }
        foreach ($pcMode in $pcModes) {
        $pcLnk = Join-Path $ToolsDir "PC check ($pcMode).lnk"
        if ($BlenderExe -and -not (Test-Path -LiteralPath $pcLnk)) { Problem "no PC check ($pcMode) shortcut in the Tools folder" }
        $pcTag = if ($pcMode -eq "heavy") { "pccheck_heavy" } else { "pccheck" }
        $env:FRESING_PCCHECK_HEAVY_SMALL = if ($pcMode -eq "heavy") { "1" } else { "" }
        # task 0583a: -PcCheckOnly names the lines of this machine's piece – Full lines in part p (and a / all), Heavy
        # lines in part b; part all runs Heavy whole
        $env:FRESING_PCCHECK_ONLY = if ($pcMode -eq "full" -or $Part -eq "b") { $PcCheckOnly } else { "" }
        if ($BlenderExe -and (Test-Path -LiteralPath $pcLnk)) {
            $lnk = (New-Object -ComObject WScript.Shell).CreateShortcut($pcLnk)
            Note "PC check: `"$($lnk.TargetPath)`" $($lnk.Arguments)"
            $report = Join-Path $Desktop "Fresing Render PC check.html"
            Remove-Item -LiteralPath $report -Force -ErrorAction SilentlyContinue
            $log = Join-Path $OutDir "$pcTag`_blender.log"
            $t0 = Get-Date
            $p = Start-Process -FilePath $lnk.TargetPath -ArgumentList $lnk.Arguments -WorkingDirectory $lnk.WorkingDirectory `
                -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError (Join-Path $OutDir "$pcTag`_blender.stderr.log")
            $null = $p.Handle
            if (-not $p.WaitForExit($PcCheckMinutes * 60 * 1000)) {
                & taskkill /T /F /PID $p.Id | Out-Null
                Problem "the PC check did not finish within $PcCheckMinutes minutes"
            }
            $secs = [math]::Round(((Get-Date) - $t0).TotalSeconds)
            Write-Host "----- PC check output -----"
            Get-Content -LiteralPath $log | ForEach-Object { Write-Host "   $_" }
            if (Test-Path -LiteralPath $report) {
                Copy-Item -LiteralPath $report -Destination (Join-Path $OutDir "$pcTag`.html")
            } else {
                Problem "the PC check wrote no report on the Desktop"
            }
            $hist = Join-Path $BlenderExe.DirectoryName "portable\config\fresing_pccheck"
            $block = Join-Path $hist "last_run.txt"
            if (Test-Path -LiteralPath $block) {
                Copy-Item -LiteralPath $block -Destination (Join-Path $OutDir "$pcTag`_last_run.txt")
            } else {
                Problem "the PC check left no numbers in $hist"
            }
            $Summary += "| PC check, $pcMode (Tools-folder shortcut) | finished, judged below | $secs s |"
        }
        }
        $env:FRESING_PCCHECK_HEAVY_SMALL = ""
        $env:FRESING_PCCHECK_ONLY = ""
    }
}

$table = @("### Windows install ($(if ($Uninstall) { 'uninstall' } elseif ($Part -ne 'all') { "install, part $($Part.ToUpper())" } else { 'install' })): $(if ($Problems) { 'FAILED' } else { 'passed' })", "",
           "| Step | Result | Time |", "| --- | --- | --- |") + $Summary
if ($Problems) { $table += @("", "**Problems:**", "") + ($Problems | ForEach-Object { "- $_" }) }
$text = ($table -join "`n") + "`n"
Write-Host $text
if ($env:GITHUB_STEP_SUMMARY) { Add-Content -LiteralPath $env:GITHUB_STEP_SUMMARY -Value $text -Encoding utf8 }
if ($uninstallAfterRepair) {
    & pwsh -NoProfile -File $PSCommandPath -Uninstall -WorkDir $WorkDir -OutDir $OutDir
    if ($LASTEXITCODE -ne 0) { exit 1 }
}
if ($Problems) { exit 1 }
