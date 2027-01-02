# 1054m. Start in an extracted folder, without touching an installed copy.
param([switch]$Check, [string]$Cache52)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$system = Join-Path $env:SystemRoot 'System32'
function Fetch([string]$Url, [string]$To) {
    & "$system\curl.exe" --fail --location --retry 2 --max-time 900 --proto '=https' -o $To $Url
    if ($LASTEXITCODE) { throw "Download failed for $Url" }
}
foreach ($v in '5.2.3', '5.3.1') {
    $base = "blender-$v-windows-x64"
    $folder = Join-Path $PSScriptRoot $v
    if (Test-Path -LiteralPath "$folder\ready.txt" -PathType Leaf) { continue }
    if (Test-Path -LiteralPath $folder) { throw "Incomplete setup. Extract the trial to a new empty folder." }
    $addr = "https://download.blender.org/release/Blender$($v.Substring(0,3))"
    $zip = "$base.zip"
    Write-Host "Preparing Blender $v in the trial folder"
    if ($v -eq '5.2.3' -and $Cache52) { $zip = $Cache52 }
    if (!(Test-Path -LiteralPath $zip)) { Fetch "$addr/$zip" $zip }
    $sha = '723f08a4401502561eb763cdeacf8745b31e5f3f154d287d3830d97cf75dc2fb'
    if ($v -eq '5.3.1') {
        Fetch "$addr/blender-$v.sha256" 'blender.sha256'
        $lines = @(Get-Content -LiteralPath 'blender.sha256' | Where-Object {
            $_ -match ('^[a-fA-F0-9]{64}\s+\*?' + [regex]::Escape($zip) + '$')
        })
        if ($lines.Count -ne 1) { throw "No unique Blender checksum for $zip" }
        $sha = $lines[0].Substring(0,64)
    }
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $sha) { throw "Wrong checksum for $zip" }
    [void](New-Item -ItemType Directory -Path $folder)
    & "$system\tar.exe" -xf $zip -C $folder
    if ($LASTEXITCODE -or !(Test-Path -LiteralPath "$folder\$base\blender.exe")) { throw "Cannot unpack $zip" }
    [void](New-Item -ItemType Directory -Force -Path "$folder\$base\portable")
    Set-Content -LiteralPath "$folder\ready.txt" -Value $v
}
$python = '.\5.2.3\blender-5.2.3-windows-x64\5.2\python\bin\python.exe'
$action = if ($Check) { 'check' } else { 'measure' }
& $python -I -X utf8 driver.py $action
if ($LASTEXITCODE) { throw "Trial failed. Read the log in the newest Results folder." }
