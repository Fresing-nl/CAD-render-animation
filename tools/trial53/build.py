"""Pack a branch-built extension and the public test village. No installer or app changes."""
import argparse
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def extend(source, dest):
    """Only this copy of the app can be loaded on 5.3."""
    before = b'blender_version_max = "5.3.0"'
    with ZipFile(source) as src, ZipFile(dest, "x", ZIP_DEFLATED, compresslevel=2) as dst:
        manifest = src.read("blender_manifest.toml")
        if manifest.count(before) != 1:
            raise ValueError("Check the Blender version range again")
        for name in src.namelist():
            if name == "blender_manifest.toml":
                dst.writestr(name, manifest.replace(before, b'blender_version_max = "5.4.0"'))
            else:
                dst.writestr(name, src.read(name))


def build(extension, dest, village=None, cache=None):
    dest.mkdir()
    extend(extension, dest/"extension.zip")
    names = ("Start.bat", "trial.ps1", "driver.py", "run.py", "results.py")
    for name in names:
        shutil.copyfile(HERE/name, dest/name)
    shutil.copyfile(REPO/"tasks/1054/m/guide.md", dest/"Read me.txt")
    for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "docs/COMPANY-USE.md"):
        shutil.copyfile(REPO/name, dest/Path(name).name)
    if village:
        shutil.copyfile(village, dest/"Village.blend")
    else:
        shutil.copyfile(HERE/"scene.py", dest/"scene.py")
        shutil.copyfile(REPO/"tests/data/place/village.json", dest/"village.json")
    if cache:
        subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        dest/"trial.ps1", "-Check", "-Cache52", cache], check=True, timeout=1100)
    with ZipFile(dest.with_suffix(".zip"), "x") as out:
        for name in (*names, "extension.zip", "Village.blend", "Read me.txt", "LICENSE",
                     "THIRD-PARTY-NOTICES.md", "COMPANY-USE.md"):
            out.write(dest/name, "FR53/"+name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("extension", type=Path)
    ap.add_argument("dest", type=Path)
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument("--village", type=Path)
    source.add_argument("--check-windows", type=Path)
    args = ap.parse_args()
    build(args.extension, args.dest.resolve(), args.village, args.check_windows)
