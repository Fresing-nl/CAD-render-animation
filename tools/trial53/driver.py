"""Use only the two private Blender folders, one process at a time."""
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from results import VERSIONS, BACKENDS, page


def environment(home):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("BLENDER_", "FRESING_", "PYTHON"))}
    for var in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "TEMP", "TMP"):
        path = home / "profile" / var
        path.mkdir(parents=True, exist_ok=True)
        env[var] = str(path)
    # Windows resolves Documents through the shell, independently of USERPROFILE.
    # Skip first-start library migration and discovery of any existing IT setups.
    locations = home/"profile"/"fresing_locations.json"
    locations.write_text('{"state_version":1,"migrated":true,"mine":{},"setups":[]}', encoding="utf-8")
    setups = home/"profile"/"setups"
    setups.mkdir(exist_ok=True)
    env.update(FRESING_LOCATIONS_FILE=str(locations), FRESING_SETUP_FOLDER=str(setups),
               FRESING_NO_BACKUPS="1", FRESING_NO_WELCOME="1", FRESING_NO_TOOLBOX="1",
               FRESING_NO_APPICON="1", FRESING_CLIPBOARD_DIR=str(home/"clipboard"),
               FRESING_ASSETS=str(home/"assets"), BLENDER_USER_RESOURCES=str(home/"portable"))
    return env


def run(version, args, folder, timeout=300):
    home = ROOT / version / f"blender-{version}-windows-x64"
    cmd = [home/"blender.exe", "--offline-mode", "--disable-autoexec", *args]
    with (folder/"run.log").open("ab") as log:
        subprocess.run(cmd, check=True, timeout=timeout, env=environment(home), cwd=ROOT,
                       stdout=log, stderr=subprocess.STDOUT)


def prepare(version, folder):
    home = ROOT / version / f"blender-{version}-windows-x64"
    portable = home/"portable"
    if not (portable/"configured").exists():
        print("Setting up the trial app in", version, flush=True)
        run(version, ["--factory-startup", "--command", "extension", "install-file",
                      "-r", "user_default", "-e", ROOT/"extension.zip"], folder)
        ext = portable/"extensions/user_default/fresing_render"
        shutil.copytree(ext/"app_template_files", portable/"scripts/startup/bl_app_templates_user/fresing_render")
        (portable/"configured").write_text(version)


def main(check):
    folder = ROOT / datetime.now().strftime("Results-%Y%m%d-%H%M%S")
    folder.mkdir()
    shared = ROOT/"Village.blend"
    common = ["--app-template", "fresing_render", "--python-exit-code", "1"]
    for version in VERSIONS:
        prepare(version, folder)
    if not shared.is_file():
        raise FileNotFoundError(shared)
    start = time.monotonic()
    for version in VERSIONS:
        for api in (["CHECK"] if check else BACKENDS):
            print(version, api, "Please leave the view alone.", flush=True)
            if not check and time.monotonic() - start >= 300:
                print("Five minutes elapsed. Remaining rows have no result.")
                break
            window = ["-b"] if check else ["-W", "--gpu-backend", api.lower()]
            try:
                run(version, [*window, *common, "--python", ROOT/"run.py", "--", version, api, folder],
                    folder, timeout=300 if check else max(1, 300-(time.monotonic()-start)))
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                if check:
                    raise
                print("Interrupted", version, api, type(exc).__name__)
            if check and not (folder/(version+".ok")).is_file():
                raise RuntimeError(f"No check result from {version}")
    report = folder/"Compare.html"
    report.write_text(page(folder), encoding="utf-8")
    if not check:
        os.startfile(report)


if __name__ == "__main__":
    main(sys.argv[1] == "check")
