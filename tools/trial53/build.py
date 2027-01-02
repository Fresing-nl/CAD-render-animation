"""Pack a branch-built extension and the public test village. No installer or app changes."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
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


def build(extension, dest, cache=None):
    dest.mkdir()
    extend(extension, dest/"extension.zip")
    names = ("Start.bat", "trial.ps1", "driver.py", "run.py", "results.py")
    for name in names:
        if name.endswith((".bat", ".ps1")):
            (dest/name).write_text((HERE/name).read_text(encoding="ascii"), encoding="ascii", newline="\r\n")
        else:
            shutil.copyfile(HERE/name, dest/name)
    shutil.copyfile(REPO/"tasks/1054/m/guide.md", dest/"Read me.txt")
    for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "docs/COMPANY-USE.md"):
        shutil.copyfile(REPO/name, dest/Path(name).name)
    shutil.copyfile(HERE/"Village.blend", dest/"Village.blend")
    if cache:
        # Windows PowerShell 5.1 must find its own modules, even when CI is running pwsh 7.
        env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
        # Exercise the same launcher as a double click. The runner supplies its verified 5.2 archive.
        env["FR53_CHECK_CACHE"] = str(cache.resolve())
        sys.stdout.reconfigure(errors="replace")
        proc = subprocess.run([dest/"Start.bat", "--check"], cwd=dest, env=env, timeout=1100,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(proc.stdout.decode(errors="replace"))
        if proc.returncode:
            for log in dest.glob("Results-*/run.log"):
                print(log.read_bytes()[-5000:].decode(errors="replace"))
            raise SystemExit(proc.returncode)
    with ZipFile(dest.with_suffix(".zip"), "x") as out:
        for name in (*names, "extension.zip", "Village.blend", "Read me.txt", "LICENSE",
                     "THIRD-PARTY-NOTICES.md", "COMPANY-USE.md"):
            out.write(dest/name, "FR53/"+name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("extension", type=Path)
    ap.add_argument("dest", type=Path)
    ap.add_argument("--check-windows", type=Path)
    args = ap.parse_args()
    build(args.extension, args.dest.resolve(), args.check_windows)
