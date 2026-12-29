"""An in-app update stopped at the four hardest places, with the real Blender (task 0973). Called by
``ci_windows_install.ps1`` (part u, a real Windows install) and by ``ci_update_test.py`` (Linux).

    python tools/ci_update_stops.py --blender <blender> --user <portable or user resources> --older <zip> --this <zip>
                                    --work <dir> --out <results.json> [--leave-last | --installed]

The installed version must be the one of ``--this``. One after the other, each stop is the end of the helper's program
(nothing is cleaned up), each next start the helper as the app starts it, with Blender's real installer:

 a. stopped while the installer has deleted half of the old version; then an update that works;
 b. stopped in the put-back, when nothing stands in the extension's place; then an update that fails because another
    program holds a file (Windows; elsewhere the installer's word is turned into "failed");
 c. stopped when the new version is in place but nobody has judged it; then mended as Install.bat does it;
 d. everything killed – helper, Blender's installer and its second program – while that unpacks: its lock stays. Then
    Blender's installer must work again after the mending; ``--leave-last``: left like that for Install.bat itself.
Writes ``{"checks": [[name, ok, detail], …]}``."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import time

STOPPED = 77
KILLED: list = []


def load(path: str):
    spec = importlib.util.spec_from_file_location("stops_update_helper", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def child(point: str, helper: str, plan_file: str) -> int:
    """The helper, with an end at ``point`` or a file held ("held")."""
    h = load(helper)
    install, replace, hold = h.run_install, os.replace, []

    def stopped_install(plan):
        ext = plan["ext_dir"]
        names = sorted(os.path.join(ext, n) for n in h._files(ext))
        if point == "half deleted":
            for name in names[:len(names) // 2]:
                os.remove(name)
            os._exit(STOPPED)
        if point == "one gone":                       # the app starts all the same
            os.remove(os.path.join(ext, "licenses", "LICENSE"))
            os._exit(STOPPED)
        if point == "put-back":
            for name in names[1::2]:
                os.remove(name)
            return False, "the installer failed (made for the test)"
        if point == "killed":
            programs, popen = [], subprocess.Popen

            def start(*args, **kw):
                programs.append(popen(*args, **kw))
                return programs[-1]
            subprocess.Popen = start
            threading.Thread(target=kill_all, args=(h, ext, programs), daemon=True).start()
            install(plan)
            time.sleep(60 if KILLED else 0)
            os._exit(1)                                # it was done before it could be killed
        if point == "held":
            hold.append(open(os.path.join(ext, "core", "updates.py"), "rb"))
            ok, message = install(plan)
            return (ok, message) if sys.platform == "win32" else (False, "held (made for the test)")
        install(plan)
        os._exit(STOPPED)

    def stopped_replace(src, dst):
        if point == "put-back" and os.path.abspath(dst) == os.path.abspath(ext_dir) and not os.path.exists(dst):
            os._exit(STOPPED)
        return replace(src, dst)
    with open(plan_file, encoding="utf-8") as fh:
        ext_dir = json.load(fh)["ext_dir"]
    h.run_install, os.replace = stopped_install, stopped_replace
    return h.main([plan_file])


def kill_all(h, ext: str, programs: list) -> None:
    """As soon as Blender's installer unpacks (it has its lock): it with its second program, then this one."""
    temp = h._installer_left(ext)[1]
    while not (programs and os.path.exists(h._lock_path(ext)) and os.path.isdir(temp)):
        time.sleep(0.02)
    KILLED.append(True)
    h._kill_tree({}, programs[-1])
    os._exit(STOPPED)


class Stops:
    def __init__(self, blender, user, older, this, work):
        self.blender, self.work, self.checks = blender, work, []
        self.ext = os.path.join(user, "extensions", "user_default", "fresing_render")
        self.tdir = os.path.join(user, "scripts", "startup", "bl_app_templates_user", "fresing_render")
        self.folder = os.path.join(user, "config", "fresing_update")
        self.zips = {"older": older, "this": this}
        os.makedirs(work, exist_ok=True)
        os.makedirs(self.folder, exist_ok=True)
        self.helper = os.path.join(self.folder, "update_helper.py")          # a copy, as the app makes it
        shutil.copy2(os.path.join(self.ext, "update_helper.py"), self.helper)
        self.h = load(self.helper)
        self.want = {k: self.h.zip_listing(z) for k, z in self.zips.items()}
        self.note = self.h.note_path(self.folder)

    def check(self, name, ok, detail=""):
        self.checks.append([name, bool(ok), str(detail)])
        print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail and not ok else ""), flush=True)

    def standing(self) -> str:
        """"older" / "this": that version stands, every file with its content."""
        return next((k for k, (files, _v) in self.want.items() if self.h.holds(self.ext, files, extra=True)), "half or none")

    def plan(self, to: str) -> str:
        """The plan the app writes for an update to ``to``, the download beside it."""
        zip_path = os.path.join(self.folder, "p0-" + os.path.basename(self.zips[to]))
        shutil.copy2(self.zips[to], zip_path)
        self.marker = os.path.join(self.work, "started.txt")
        if os.path.exists(self.marker):
            os.remove(self.marker)
        plan = {"blender": self.blender, "wait_pid": 0, "zip": zip_path, "expected_version": self.want[to][1],
                "old_version": self.h.installed_version(self.ext), "repo": "user_default", "ext_dir": self.ext,
                "template_dir": self.tdir, "restart": [sys.executable, "-c", f"open({self.marker!r}, 'w').write('x')"],
                "status_file": os.path.join(self.folder, "status.json"), "retry_waits": [1.0],
                "log_file": os.path.join(self.folder, "update.log")}
        path = os.path.join(self.folder, "plan.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(plan, fh)
        return path

    def run(self, point: str, to: str):
        """(exit code, status) of the helper, stopped at ``point`` ('' = to its end)."""
        plan = self.plan(to)
        cmd = ([sys.executable, os.path.abspath(__file__), "--child", point, self.helper, plan] if point else
               [sys.executable, "-I", "-X", "utf8", self.helper, plan])
        t0 = time.time()
        code = subprocess.run(cmd, stdin=subprocess.DEVNULL, timeout=900).returncode
        print(f"== {point or 'to its end'} -> {to}: exit code {code} in {time.time() - t0:.1f} s", flush=True)
        if code == STOPPED or point == "killed":
            return code, {}
        end = time.time() + 30
        while not os.path.exists(self.marker) and time.time() < end:
            time.sleep(0.2)
        with open(os.path.join(self.folder, "status.json"), encoding="utf-8") as fh:
            return code, json.load(fh)

    def stop(self, label: str, point: str, to: str):
        code, _st = self.run(point, to)
        self.check(f"{label}: stopped there, the note is on the disk", code == STOPPED and bool(self.h.read_note(self.note)), code)

    def after(self, label: str, want: str, ok: bool, code, st):
        now = self.standing()
        self.check(f"{label}: one whole version stands: {self.want[want][1]}", now == want, now)
        self.check(f"{label}: what it says is true", st.get("ok") is ok and st.get("installed") == self.want[want][1]
                   and st.get("whole") is not False and os.path.exists(self.marker), st)
        self.check(f"{label}: no note, no copy left", not os.path.exists(self.note) and
                   not os.path.isdir(os.path.join(self.folder, "backup", "fresing_render")))

    def app_mends(self, label: str, point: str, app: list, env: dict):
        """The app itself is started after a stop: it must close, put the whole version back and start again."""
        self.stop(label, point, "older")
        proc = subprocess.Popen(app, env=env, stdin=subprocess.DEVNULL)
        try:
            code = proc.wait(timeout=180)
        except subprocess.TimeoutExpired:
            proc.kill()
            code = "still open after 3 minutes"
        self.check(f"{label}: the app closed by itself", code == 0, code)
        end, status = time.time() + 60, os.path.join(self.folder, "status.json")
        while not os.path.exists(self.marker) and time.time() < end:
            time.sleep(0.2)
        st = {}
        if os.path.exists(status):
            with open(status, encoding="utf-8") as fh:
                st = json.load(fh)
        self.after(label, "this", False, code, st)

    def all(self, leave_last: bool = False):
        self.check("this version stands at the start", self.standing() == "this", self.standing())
        self.stop("stop a, the installer has deleted half", "half deleted", "older")
        self.check("stop a: no whole version stood", self.standing() == "half or none", self.standing())
        self.after("after stop a, an update that works", "older", True, *self.run("", "older"))
        self.stop("stop b, in the put-back", "put-back", "this")
        self.check("stop b: nothing stood in its place", not os.path.isdir(self.ext))
        self.after("after stop b, an update that fails (a file is held)", "older", False, *self.run("held", "this"))
        self.stop("stop c, the new version not judged yet", "installed", "this")
        self.check("stop c: the new version stood", self.standing() == "this", self.standing())
        code = subprocess.run([sys.executable, "-I", "-X", "utf8", self.helper, "--here", self.folder, self.ext,
                               self.tdir]).returncode
        self.check("after stop c, as Install.bat mends it: the old version stands whole", code == 0 and
                   self.standing() == "older" and not os.path.exists(self.note), (code, self.standing()))
        code, _st = self.run("killed", "this")
        lock = self.h._lock_path(self.ext)
        self.check("stop d, all killed while Blender's installer unpacks: the note and its lock are on the disk",
                   code == STOPPED and bool(self.h.read_note(self.note)) and os.path.exists(lock), (code, os.path.exists(lock)))
        if leave_last:
            return
        self.after("after stop d, an update that works", "this", True, *self.run("", "this"))
        left = [p for p in self.h._installer_left(self.ext) if os.path.exists(p)]
        self.check("after stop d: nothing of the stopped installer is left", not left and not os.path.exists(lock), left)


def main() -> int:
    if sys.argv[1:2] == ["--child"]:
        return child(*sys.argv[2:5])
    ap = argparse.ArgumentParser()
    for name in ("blender", "user", "older", "this", "work", "out"):
        ap.add_argument("--" + name, required=True)
    ap.add_argument("--leave-last", action="store_true")
    ap.add_argument("--installed", action="store_true", help="only look: Install.bat ran after stop d")
    a = ap.parse_args()
    stops = None
    try:
        stops = Stops(os.path.abspath(a.blender), os.path.abspath(a.user), a.older, a.this, a.work)
        if a.installed:
            stops.check("after stop d and Install.bat: this version stands whole, no note", stops.standing() == "this"
                        and not os.path.exists(stops.note), stops.standing())
        else:
            stops.all(a.leave_last)
        checks = stops.checks
    except Exception as exc:  # noqa: BLE001 - a check that failed, not a missing file
        checks = (stops.checks if stops else []) + [["the stops ran to their end", False, f"{type(exc).__name__}: {exc}"]]
        print("FAIL", checks[-1], flush=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"checks": checks}, fh)
    return 0 if all(c[1] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
