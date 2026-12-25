#!/bin/bash
# pack_windows.sh <assets folder> <Godot_v4.8 export templates .tpz> <Godot linux program> <out folder>   -> "Fresing game trial" for a Windows PC, zipped
set -e
A="$1"; TPZ="$2"; G="$3"; O="$4/Fresing game trial"; HERE="$(cd "$(dirname "$0")" && pwd)"
rm -rf "$O"; mkdir -p "$O"
unzip -p "$TPZ" templates/windows_release_x86_64.exe > "$O/Fresing game trial.exe"
"$G" --headless --path "$HERE/game" -s pack.gd -- "--out=$O/Fresing game trial.pck"
mkdir -p "$O/assets"
for f in ground village town country hall.glb hall.joints.json crane.glb crane.joints.json forklift_near.glb forklift.machine.json truck_near.glb trailer_near.glb traffic.glb truck.info.json; do cp -r "$A/$f" "$O/assets/"; done
bat() { printf '@echo off\r\ncd /d "%%~dp0"\r\nstart "" "Fresing game trial.exe" -- %s\r\n' "$2" > "$O/$1.bat"; }
bat "1 Play the village" "--map=village"
bat "2 Measure the village" "--map=village --measure=4"
bat "3 Measure the town 1 km2" "--map=town --measure=4"
bat "4 Measure the country 4 km2" "--map=country --measure=4"
bat "Play the town" "--map=town"
bat "Play the country" "--map=country"
printf 'Fresing game trial (study 0911)\r\n\r\nMade with Godot Engine 4.8 (godotengine.org), MIT licence:\r\nCopyright (c) 2014-present Godot Engine contributors, (c) 2007-2014 Juan Linietsky, Ariel Manzur.\r\n\r\n1. Double-click "1 Play the village.bat".\r\n2. Double-click 2, 3 and 4 one after another; each writes a result_....txt in this folder.\r\n' > "$O/READ ME.txt"
cd "$4" && rm -f "Fresing game trial.zip" && zip -qr -9 "Fresing game trial.zip" "Fresing game trial" && ls -la "$4"
