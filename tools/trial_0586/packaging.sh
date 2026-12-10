#!/bin/bash
# Task 0586 (trial only): packaging questions on a macOS arm64 runner. Needs ~/blender/Blender.app and the extension
# installed into ~/fr_user (BLENDER_USER_RESOURCES), as the trial workflow does before.
set -u
B=~/blender/Blender.app/Contents/MacOS/Blender
say() { echo "[PACK] $*"; }

say "== Blender.app entitlements (what it allows the code it loads)"
codesign -d --entitlements - --xml ~/blender/Blender.app 2>/dev/null | plutil -convert xml1 -o - - 2>/dev/null | grep -E "<key>|<true/>|<false/>" | tr -d '\t' | paste - - | sed 's/^/[PACK]   /'
codesign -dv ~/blender/Blender.app 2>&1 | grep -E "flags|Runtime" | sed 's/^/[PACK]   /'

say "== the wheels' native libraries: how they are signed"
EXT=~/fr_user/extensions/.local/lib/python3.13/site-packages
[ -d "$EXT" ] || EXT=$(dirname "$(find ~/fr_user -name 'OCP*.so' | head -1)")
say "site-packages: $EXT"
n=0; for f in $(find "$EXT" -name "*.so" -o -name "*.dylib" | head -400); do n=$((n+1)); done
say "native files: $n; MB: $(du -smc $(find "$EXT" -name '*.so' -o -name '*.dylib') | tail -1 | cut -f1)"
for f in $(find "$EXT" \( -name "*.so" -o -name "*.dylib" \) | head -3); do
  say "$(basename "$f"): $(codesign -dv "$f" 2>&1 | grep -E 'Signature|Authority|flags' | tr '\n' ' ')"
done
unsigned=0; for f in $(find "$EXT" \( -name "*.so" -o -name "*.dylib" \)); do codesign -v "$f" >/dev/null 2>&1 || unsigned=$((unsigned+1)); done
say "native files without a valid signature: $unsigned"

say "== OpenCascade loads (no quarantine)"
"$B" -b --factory-startup --python-expr "import sys,glob; sys.path.insert(0,'$EXT'); import OCP.STEPControl, manifold3d; print('[PACK]   loaded')" 2>&1 | grep -E "PACK|Error|rror" | head -5

say "== the same with every file quarantined, as after a browser download + Archive Utility"
cp -R "$EXT" /tmp/qsite
find /tmp/qsite -type f -exec xattr -w com.apple.quarantine "0083;$(printf %x $(date +%s));Safari;" {} \;
xattr -l "$(find /tmp/qsite -name '*.so' | head -1)" | sed 's/^/[PACK]   /'
"$B" -b --factory-startup --python-expr "import sys; sys.path.insert(0,'/tmp/qsite'); import OCP.STEPControl, manifold3d; print('[PACK]   loaded although quarantined')" 2>&1 | grep -E "PACK|Error|rror|not verified|denied" | head -8
f=$(find /tmp/qsite -name '*.so' | head -1); spctl -a -t open --context context:primary-signature -vv "$f" 2>&1 | sed 's/^/[PACK]   spctl: /'

say "== a launcher app: ~/Applications/Fresing Render.app starts Blender.app with the app template and its own settings"
L=~/Applications/"Fresing Render.app"; mkdir -p "$L/Contents/MacOS" "$L/Contents/Resources"
cat > "$L/Contents/Info.plist" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Fresing Render</string>
<key>CFBundleDisplayName</key><string>Fresing Render</string>
<key>CFBundleIdentifier</key><string>nl.fresing.render.trial</string>
<key>CFBundleExecutable</key><string>fresing-render</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.0.1</string>
<key>LSMinimumSystemVersion</key><string>11.0</string>
</dict></plist>
PL
cat > "$L/Contents/MacOS/fresing-render" <<SH
#!/bin/bash
export BLENDER_USER_RESOURCES="\$HOME/fr_user"
exec "$B" --app-template fresing_render --python "$(pwd)/tools/trial_0586/launcher_probe.py" "\$@"
SH
chmod +x "$L/Contents/MacOS/fresing-render"
xattr -l "$L" | head -3; spctl -a -vv "$L" 2>&1 | sed 's/^/[PACK]   spctl (made here, no quarantine): /'
t0=$(date +%s)
open -a "$L" ; for i in $(seq 1 60); do [ -f /tmp/fr_launch.txt ] && break; sleep 2; done
sleep 2
cat /tmp/fr_launch.txt 2>/dev/null | sed 's/^/[PACK]   /' || say "the launcher did not start the app"
osascript -e 'tell application "System Events" to get name of every process whose background only is false' 2>&1 | sed 's/^/[PACK]   foreground apps: /'
lsappinfo list 2>/dev/null | grep -iE "blender|fresing" | head -6 | sed 's/^/[PACK]   /'
screencapture -x /tmp/launch.png && sips -Z 900 -s format jpeg -s formatOptions 45 /tmp/launch.png --out /tmp/launch.jpg >/dev/null 2>&1
touch /tmp/fr_launch_quit
for i in $(seq 1 30); do pgrep -f "Blender.app/Contents/MacOS/Blender" >/dev/null || break; sleep 1; done
pkill -f "Blender.app/Contents/MacOS/Blender" || true
say "launcher round trip $(( $(date +%s) - t0 )) s"
xattr -w com.apple.quarantine "0083;$(printf %x $(date +%s));Safari;" "$L"
spctl -a -vv "$L" 2>&1 | sed 's/^/[PACK]   spctl (quarantined, unsigned): /'
b=$(base64 < /tmp/launch.jpg | tr -d '\n'); for ((i=0; i<${#b}; i+=4000)); do echo "[B64 launch] ${b:i:4000}"; done; echo "[B64 launch] END"
