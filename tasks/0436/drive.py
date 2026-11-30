"""Task 0436: the session's side of the puppet driver (fr_drive.py runs inside the real app).

    python3 tasks/0436/drive.py start --user <settings folder> --drive <folder> [--size 1920x1080] [--file <.blend>]
    python3 tasks/0436/drive.py do --drive <folder> "click 120 300" "wait 2" "shot after_click"
    python3 tasks/0436/drive.py do --drive <folder> "shot panel 1500 80 420 900"      # a crop: x y w h
    python3 tasks/0436/drive.py stop --drive <folder>

Each "do" waits for the app to finish the steps (at most --timeout seconds) and prints the pictures it took. A step
is one verb with its arguments, as in fr_drive.py's docstring; text with spaces in quotes: 'type "Boom up"'.
"""

import argparse
import glob
import json
import os
import shlex
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = (glob.glob(os.path.expanduser("~/blender-*/blender-*-linux-x64/blender")) or ["blender"])[0]
TESTS = {"FRESING_WELCOME_TEST": "1", "FRESING_USAGE_TEST": "1", "FRESING_BACKUP_TEST": "1", "FRESING_GPU_TEST": "1"}


def start(a):
    os.makedirs(a.drive, exist_ok=True)
    w, h = a.size.split("x")
    env = dict(os.environ, BLENDER_USER_RESOURCES=a.user, FR_DRIVE=a.drive, **TESTS)
    cmd = ["xvfb-run", "-a", "-s", f"-screen 0 {w}x{h}x24", BLENDER, "-p", "0", "0", w, h,
           "--app-template", "fresing_render", "--enable-event-simulate"]
    if a.file:
        cmd.append(a.file)
    cmd += ["--python", os.path.join(HERE, "fr_drive.py")]
    log = open(os.path.join(a.drive, "app.log"), "w")
    p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    with open(os.path.join(a.drive, "pid"), "w") as f:
        f.write(str(p.pid))
    for _ in range(120):
        time.sleep(1)
        if "[FR_DRIVE] ready" in open(os.path.join(a.drive, "app.log")).read():
            print("ready, pid", p.pid)
            return
    print("not ready after 120 s – see", os.path.join(a.drive, "app.log"))


def do(a):
    n = int(time.time() * 1000)
    steps = [shlex.split(s) for s in a.steps]
    tmp = os.path.join(a.drive, "cmd.tmp")
    with open(tmp, "w") as f:
        json.dump({"id": n, "do": steps}, f)
    done = os.path.join(a.drive, "done.json")
    if os.path.exists(done):
        os.remove(done)
    os.replace(tmp, os.path.join(a.drive, "cmd.json"))
    t0 = time.time()
    while time.time() - t0 < a.timeout:
        time.sleep(0.2)
        if os.path.exists(done):
            try:
                r = json.load(open(done))
            except ValueError:
                continue
            if r["id"] == n:
                print(("ok" if r["ok"] else "FAILED"), f"{time.time() - t0:.1f} s", *r["said"], sep="\n")
                return
    print(f"no answer after {a.timeout} s (the app may be busy or closed) – see app.log")


def stop(a):
    try:
        pid = int(open(os.path.join(a.drive, "pid")).read())
        os.killpg(pid, 15)
        print("stopped", pid)
    except (OSError, ValueError) as exc:
        print("nothing to stop:", exc)


ap = argparse.ArgumentParser()
ap.add_argument("what", choices=["start", "do", "stop"])
ap.add_argument("steps", nargs="*")
ap.add_argument("--drive", default="/tmp/fr_drive")
ap.add_argument("--user", default=os.path.expanduser("~/fr_user"))
ap.add_argument("--size", default="1920x1080")
ap.add_argument("--file", default="")
ap.add_argument("--timeout", type=float, default=300)
a = ap.parse_args()
{"start": start, "do": do, "stop": stop}[a.what](a)
sys.exit(0)
