"""Real-app test of task 0821, step 6: after a crash the app opens again by itself, with its layout – once per crash.

    python tools/ui_test_crash_start.py --gui --blender <blender> --wheels <dir> --out <dir>

Blender's crash box's **Restart** starts the app's own Blender with only the last project, without the app's layout
(task 0563). Every case below is that start for real – Blender's program in a made-up install folder, a settings folder
and a temp folder of its own, nothing dry –, and what each start of Blender was is written down by
``ui_test_crash_start_app.py``. Cases (side by side, three at a time):

- **real**: the app itself stopped by a segmentation fault with a backup newer than its project; Restart: it opens again
  by itself with the project, asks about the backup; Restart once more for the same crash file: the button only;
- **quiet**: a crash file, no newer backup: it opens again, no question;
- **unsaved**: a crash file, no project, Blender's autosave of the app that stopped: it opens again and asks about it;
- **none** / **old**: no crash file, one of 20 minutes ago: the button only;
- **again**: a second crash a minute after the app had opened by itself: the button only.
"""

from __future__ import annotations

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "crashstart",
    "checks": 16,
    "run": "driver",
    "about": ("Real app: after a crash (a real one, and made-up crash files) Blender's Restart start opens the app again "
              "by itself with its layout, once per crash, and the backup question still comes; without a crash file, "
              "with an old one, or right after the last time the button stays (ui_test_crash_start.py)"),
}

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RESULTS: list = []
PREP = """
import bpy, os, sys
m = next(m for n, m in sys.modules.items() if n.endswith("fresing_render.blender.backups"))
path, session = os.environ["PREP_PROJECT"], os.environ["PREP_SESSION"]
if path:
    bpy.ops.wm.save_as_mainfile(filepath=path)
if session:
    m.core.put_session(m.state_path(), {"project": path, "ended": False, "pid": 999983})
"""


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))
    print(("[UITEST] PASS " if ok else "[UITEST] FAIL ") + name + (f" ({detail})" if detail and not ok else ""),
          flush=True)


def _alive(pid: int) -> bool:
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8") as fh:
            return fh.read().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


class Case:
    def __init__(self, name, work, user, blender, display):
        import ci_real_app
        self.name, self.dir = name, os.path.join(work, name + " é")
        self.tmp, self.user = os.path.join(self.dir, "tmp"), os.path.join(self.dir, "user")
        os.makedirs(self.tmp)
        os.makedirs(os.path.join(self.user, "scripts", "startup"))
        os.makedirs(os.path.join(self.dir, "home"))
        os.symlink(os.path.join(user, "extensions"), os.path.join(self.user, "extensions"))
        shutil.copytree(os.path.join(user, "config"), os.path.join(self.user, "config"))
        shutil.copytree(os.path.join(user, "scripts"), os.path.join(self.user, "scripts"), dirs_exist_ok=True)
        shutil.copy2(os.path.join(HERE, "ui_test_crash_start_app.py"),
                     os.path.join(self.user, "scripts", "startup", "fr_crash_probe.py"))
        kept = os.path.join(self.user, "config", "fresing_crash_start.json")       # (of the copy)
        if os.path.exists(kept):
            os.remove(kept)
        self.blender = ci_real_app.fake_install(blender, os.path.join(self.dir, "FresingRender"))
        self.log = os.path.join(self.dir, "log.jsonl")
        self.kill = os.path.join(self.dir, "kill")
        self.project = os.path.join(self.dir, "Kraan é.blend")
        self.env = dict(os.environ, BLENDER_USER_RESOURCES=self.user, TMPDIR=self.tmp, TEMP=self.tmp, TMP=self.tmp,
                        DISPLAY=display, CRASHTEST_LOG=self.log, CRASHTEST_KILL=self.kill, FRESING_NO_WELCOME="1",
                        FRESING_NO_USAGE="1", HOME=os.path.join(self.dir, "home"), PYTHONUNBUFFERED="1")
        for n in ("FRESING_APP_LAYOUT_DRY", "FRESING_NO_BACKUPS"):
            self.env.pop(n, None)

    def prepare(self, project=True, session=True):
        env = dict(self.env, PREP_PROJECT=self.project if project else "",
                   PREP_SESSION="1" if session else "")
        subprocess.run([self.blender, "--background", "--python-exit-code", "1", "--python-expr", PREP], env=env,
                       check=True, stdout=subprocess.DEVNULL, timeout=120)

    def crash_file(self, minutes_ago=0.0, name="Kraan é.crash.txt"):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# Blender 5.2.3\n")
        t = time.time() - 60 * minutes_ago
        os.utime(path, (t, t))

    def lines(self) -> list:
        try:
            with open(self.log, encoding="utf-8") as fh:
                return [json.loads(x) for x in fh if x.strip()]
        except OSError:
            return []

    def run(self, *args) -> list:
        """One start; what it and every start it made wrote, once all of them are closed."""
        before = len(self.lines())
        out = open(os.path.join(self.dir, "out.txt"), "a", encoding="utf-8")
        p = subprocess.Popen([self.blender, *args], env=self.env, stdout=out, stderr=out)
        end, quiet = time.time() + 150, None          # (a start may wait 45 s for the app, task 0832)
        while time.time() < end:
            time.sleep(0.25)
            new = self.lines()[before:]
            busy = p.poll() is None or any(_alive(x["pid"]) for x in new)
            quiet = None if busy else (quiet or time.time())
            waits = 30 if new and new[-1]["what"] == "start" else 3      # gone without an end: it is starting again
            if quiet and time.time() - quiet > waits:         # (a start it made shows after some seconds)
                break
        new = self.lines()[before:]
        for x in new:                                          # only what this test started
            if _alive(x["pid"]):
                os.kill(x["pid"], 9)
        if p.poll() is None:
            p.kill()
        return new


def starts(got):
    return [x for x in got if x["what"] == "start"]


def reopened(got) -> bool:
    """Two starts: the one without the layout, then the app's own with it; the second one ran to its end."""
    s = starts(got)
    return (len(s) == 2 and s[0]["template"] == "" and s[1]["template"] == "fresing_render"
            and [x["pid"] for x in got if x["what"] == "end"] == [s[1]["pid"]] and not last(got).get("note"))


def stayed(got) -> bool:
    s = starts(got)
    e = [x for x in got if x["what"] == "end"]
    return len(s) == 1 and len(e) == 1 and e[0]["template"] == "" and e[0]["missing"] and e[0]["auto"] == "no" \
        and not e[0].get("note")


def last(got) -> dict:
    return got[-1] if got else {}


def case_real(c):
    c.prepare(session=False)
    open(c.kill, "w").close()
    first = c.run("--app-template", "fresing_render", c.project)
    crash = next((x for x in first if x["what"] == "crash"), {})
    files = [n for n in os.listdir(c.tmp) if n.endswith(".crash.txt")]
    check("real: the app stopped, Blender wrote its crash file", crash.get("backup") and files, (first, files))
    got = c.run(c.project)
    check("real: Restart's start opens the app again by itself, with its layout", reopened(got), got)
    check("real: ... within a few seconds, nothing asked in the first start", starts(got) and
          all(not x["shown"] for x in got if x["pid"] == starts(got)[0]["pid"]), got)
    check("real: ... with the project", last(got).get("project") == os.path.basename(c.project), got)
    check("real: ... and the question about the newer backup comes there", last(got).get("shown") == crash.get("backup")
          and crash.get("backup"), (got, crash))
    got = c.run(c.project)
    check("real: Restart again for the same crash: the button only", stayed(got), got)
    check("real: ... and the question comes in that start as before", last(got).get("shown") == crash.get("backup"), got)


def case_quiet(c):
    c.prepare()
    c.crash_file()
    got = c.run(c.project)
    check("quiet: no newer backup: the app opens again by itself", reopened(got), got)
    check("quiet: ... with the project, no question", last(got).get("project") == os.path.basename(c.project)
          and last(got).get("shown") == "", got)


def case_unsaved(c):
    c.prepare(project=False)
    bpy_file = os.path.join(c.tmp, "999983_autosave.blend")
    env = dict(c.env, CRASHTEST_LOG="")
    subprocess.run([c.blender, "--background", "--factory-startup", "--python-expr",
                    f"import bpy; bpy.ops.wm.save_as_mainfile(filepath={bpy_file!r})"], env=env, check=True,
                   stdout=subprocess.DEVNULL, timeout=120)
    c.crash_file(name="blender.crash.txt")
    got = c.run()
    check("unsaved: work never saved: the app opens again by itself", reopened(got), got)
    check("unsaved: ... and asks about Blender's autosave of the session that stopped",
          last(got).get("shown") == os.path.basename(bpy_file), got)


def case_none(c):
    c.prepare()
    got = c.run(c.project)
    check("none: no crash file: the button only", stayed(got), got)


def case_old(c):
    c.prepare()
    c.crash_file(minutes_ago=20)
    got = c.run(c.project)
    check("old: a crash file of 20 minutes ago: the button only", stayed(got), got)


def case_again(c):
    c.prepare()
    kept = os.path.join(c.user, "config", "fresing_crash_start.json")
    with open(kept, "w", encoding="utf-8") as fh:
        json.dump({"crash": "Kraan é.crash.txt|1", "at": time.time() - 60}, fh)
    c.crash_file()
    got = c.run(c.project)
    check("again: a second crash a minute after the app opened by itself: the button only", stayed(got), got)
    with open(kept, "w", encoding="utf-8") as fh:
        json.dump({"crash": "Kraan é.crash.txt|1", "at": time.time() - 3600}, fh)
    c.crash_file()
    got = c.run(c.project)
    check("again: ... an hour after it: by itself", reopened(got), got)
    with open(kept, encoding="utf-8") as fh:
        check("again: ... and this crash is written down", json.load(fh)["crash"] != "Kraan é.crash.txt|1")


CASES = {"real": case_real, "again": case_again, "quiet": case_quiet, "unsaved": case_unsaved, "none": case_none,
         "old": case_old}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", required=True)
    ap.add_argument("--wheels", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--timeout-min", type=float, default=10)
    ap.add_argument("--cases", default=",".join(CASES))
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    work = tempfile.mkdtemp(prefix="fr_crashstart_")
    user = os.environ.get("BLENDER_USER_RESOURCES", "")
    if not (user and os.path.isdir(os.path.join(user, "extensions"))):
        import ci_real_app
        user = os.path.join(work, "user")
        ci_real_app.install(a.blender, a.wheels, user, work)
    r, w = os.pipe()                                   # an X server of our own: it outlives the start that closes itself
    x = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1400x900x24", "-nolisten", "tcp"], pass_fds=(w,),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.close(w)
    display = ":" + os.read(r, 16).decode().strip()

    def one(name):
        c = Case(name, work, user, a.blender, display)
        try:
            CASES[name](c)
        except Exception as exc:  # noqa: BLE001
            check(f"{name}: ran", False, repr(exc))
        for n in ("log.jsonl", "out.txt"):
            if os.path.exists(os.path.join(c.dir, n)):
                shutil.copy2(os.path.join(c.dir, n), os.path.join(a.out, f"crashstart_{name}_{n}"))

    try:
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            list(pool.map(one, [n for n in a.cases.split(",") if n]))
    finally:
        x.terminate()
    failed = [q for q in RESULTS if not q[1]]
    print(f"[UITEST] RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed", flush=True)
    for name, _ok, detail in failed:
        print(f"[UITEST] FAIL {name}: {detail[:700]}", flush=True)
    return 0 if RESULTS and not failed else 1


if __name__ == "__main__":
    sys.exit(main())
