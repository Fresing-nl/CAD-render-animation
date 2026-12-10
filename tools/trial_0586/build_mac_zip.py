"""Task 0586 (trial only, never on main): build the extension zip with the macOS arm64 wheels.

    python tools/trial_0586/build_mac_zip.py <wheels dir> <out dir> <blender program>
"""
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_release  # noqa: E402

wheels, out, blender = sys.argv[1:4]
stage = os.path.join(out, "fresing_render")
shutil.rmtree(stage, ignore_errors=True)
build_release.stage_extension(stage)
os.makedirs(os.path.join(stage, "wheels"))
names = []
for whl in sorted(glob.glob(os.path.join(wheels, "*.whl"))):
    shutil.copy2(whl, os.path.join(stage, "wheels"))
    names.append(f'"./wheels/{os.path.basename(whl)}"')
man_path = os.path.join(stage, "blender_manifest.toml")
man = open(man_path, encoding="utf-8").read()
man = man.replace('platforms = ["windows-x64"]', 'platforms = ["macos-arm64"]')
man = re.sub(r"wheels = \[[^\]]*\]", "wheels = [" + ", ".join(names) + "]", man, flags=re.S)
open(man_path, "w", encoding="utf-8").write(man)
subprocess.check_call([blender, "--factory-startup", "--command", "extension", "build",
                       "--source-dir", stage, "--output-dir", out])
z = glob.glob(os.path.join(out, "fresing_render-*.zip"))[0]
print("built", z, f"{os.path.getsize(z) / 1e6:.1f} MB")
