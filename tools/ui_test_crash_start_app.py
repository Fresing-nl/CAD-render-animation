"""What ui_test_crash_start.py puts in each settings folder's scripts/startup: every start of Blender there writes what
it is (process, app template, project, the start question, whether it opened the app again by itself) into
``$CRASHTEST_LOG``, one JSON line each, and closes itself – once the app has looked whether this start comes from a crash
and has asked its start question (task 0832: a fixed wait closed a slow runner's Blender before the app's own look).
``$CRASHTEST_KILL`` (a file that exists): this start makes a
backup of its project and then really stops (SIGSEGV), as a crash does; the file goes first."""

import json
import os
import signal
import sys
import time

import bpy

T0 = time.time()
LEAST_S, MOST_S = 9.0, 45.0          # task 0832: the end comes this long after the start at the earliest / at the latest


def _write(**kw):
    with open(os.environ["CRASHTEST_LOG"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(kw, pid=os.getpid())) + "\n")


def _mod(name):
    return next((m for n, m in list(sys.modules.items()) if n.endswith("fresing_render.blender." + name)), None)


def _facts(what, **more):
    b, a = _mod("backups"), _mod("app_layout")
    _write(**more, what=what, t=round(time.time() - T0, 1), template=bpy.context.preferences.app_template or "",
           project=os.path.basename(bpy.data.filepath), shown=os.path.basename(b._S["shown"]) if b else None,
           auto=a.STATE["auto"] if a else None, missing=a.started_without() if a else None,
           windows=len(bpy.context.window_manager.windows), dirty=bool(bpy.data.is_dirty))


def _start():
    _facts("start")
    kill = os.environ.get("CRASHTEST_KILL", "")
    if kill and os.path.exists(kill):
        os.remove(kill)
        path = _mod("backups").make(force=True) if bpy.data.filepath else ""
        if path:                                      # newer than the saved project, whatever the disk's clock
            t = os.path.getmtime(bpy.data.filepath) + 60
            os.utime(path, (t, t))
        _write(what="crash", backup=os.path.basename(path or ""))
        os.kill(os.getpid(), signal.SIGSEGV)
        time.sleep(5)
    return None


def _end():
    a, b = _mod("app_layout"), _mod("backups")
    looked = a.STATE["auto"] if a else ""
    if looked == "yes":
        return None                                   # this start is opening the app again: it closes itself
    done = bool(looked) and (b._S["asked"] or not b.enabled_here())      # (and the start question had its turn)
    late = time.time() - T0
    if late < LEAST_S or (not done and late < MOST_S):
        return 0.25
    _facts("end", **({} if done else {"note": "the app never looked" if not looked else "the app never asked"}))
    _mod("updates").no_save_question(bpy.context.preferences)
    bpy.ops.wm.quit_blender()
    return None


def register():
    if bpy.app.background or not os.environ.get("CRASHTEST_LOG"):
        return
    bpy.app.timers.register(_start, first_interval=0.3, persistent=True)
    bpy.app.timers.register(_end, first_interval=LEAST_S, persistent=True)


def unregister():
    pass
