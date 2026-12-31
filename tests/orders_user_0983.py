"""One user of test_work_kept_orders_0983.py: the app in a program of its own (bpy as a module, no window), told what to
do one line at a time. ``python orders_user_0983.py <name> <import cache>``.

A crash is this program killed (nothing of it runs any more). Starting it takes about 5 seconds, so most crashes of the long
runs are ``start`` instead: the program forgets everything it knew, runs none of its own closing code, gets another process
number and starts as at the first time. ``alive/<number>`` beside the users' folders says which of them run."""
from __future__ import annotations

import copy
import json
import os
import sys

NAME, CACHE = sys.argv[1:3]
HOME, PID = "", os.getpid()
os.getpid = lambda: PID
out = os.fdopen(os.dup(1), "w", encoding="utf-8")             # (Blender's own lines go to the null device)
null = os.open(os.devnull, os.O_WRONLY)
os.dup2(null, 1)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import backups, build, compat, ops_import, project_lock  # noqa: E402
from fresing_render.core import backups as core  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


class _App:
    """bpy.app as a window sees it: not a background run."""
    background = False

    def __getattr__(self, name):
        return getattr(bpy.app, name)


class _Bpy:
    app = _App()

    def __getattr__(self, name):
        return getattr(bpy, name)


backups.documents = lambda: os.path.join(HOME, "Documents")
backups.temp_base = lambda: os.path.join(HOME, "temp")
backups.state_path = lambda: os.path.join(HOME, "config", core.STATE_FILE)
backups.enabled_here = lambda: bool(HOME)
backups._schedule_question = lambda first=0.0: None           # (asked by the order itself: ``question``)
backups.settings = lambda: (True, 5, 3, 7)                    # three backups kept: the cleaning up is always at work
core.NEWER_MARGIN = 0.005                                     # (the steps follow each other in fractions of a second)
project_lock.me = lambda: {"user": NAME, "computer": "PC-" + NAME, "pid": os.getpid()}
project_lock.bpy = _Bpy()
project_lock.offer_read_only = lambda info: None
project_lock.GUARD_IN_BACKGROUND[0] = True
project_lock.TICK = 0.0


project_lock._window_alive = lambda pid: os.path.exists(os.path.join(os.path.dirname(HOME), "alive", str(pid)))
FIRST = [(d, copy.deepcopy(d)) for d in (backups._S, project_lock._STATE, compat.STATE)]
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
ops_import.use_cache_root(CACHE)
project_lock._heartbeat = lambda: None


def start(home: str, pid: int) -> None:
    """The app starts (again), after a crash: nothing is remembered but what is on the disk."""
    global HOME, PID
    HOME = ""                                                 # (the empty scene below notes no session)
    for now, first in FIRST:
        now.clear()
        now.update(copy.deepcopy(first))
    project_lock.GUARDS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    HOME, PID = home, pid
    for sub in ("Documents", "temp", "config"):
        os.makedirs(os.path.join(HOME, sub), exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(HOME), "alive"), exist_ok=True)
    with open(os.path.join(os.path.dirname(HOME), "alive", str(pid)), "w"):
        pass
    bpy.context.preferences.filepaths.temporary_directory = os.path.join(HOME, "temp")     # (Blender's quit.blend)
    backups._S["prev"] = None
    backups.register()


def state(**more) -> dict:
    ro = project_lock.read_only()
    return dict(file=bpy.data.filepath, mark=bpy.context.scene.name, read_only=bool(ro), pid=os.getpid(),
                project=backups.project_file(), parts=len(list(build.iter_parts(bpy.context.scene))), **more)


def do(what: str, arg=None) -> dict:
    ops = bpy.ops.fresing
    if what == "start":
        start(*arg)
        return state()
    if what == "new":                                         # a new project with a model, saved as ``arg``
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.name = arg[1]
        ops.import_step(filepath=os.path.join(DATA, "test_decals_a.step"), quality="draft")
        if arg[0]:
            bpy.ops.wm.save_as_mainfile(filepath=arg[0])
    elif what == "open":
        bpy.ops.wm.open_mainfile(filepath=arg[0], load_ui=False)
        if project_lock._STATE.get("other") and arg[1]:
            project_lock.open_read_only()
    elif what == "edit":
        bpy.context.scene.name = arg
        bpy.ops.ed.undo_push(message="Edit")                  # (Blender then knows there is work not saved)
        backups._S["changes"] += 1
    elif what == "save":
        bpy.ops.wm.save_mainfile()
    elif what == "save as":
        bpy.ops.wm.save_as_mainfile(filepath=arg)
    elif what == "backup":
        return state(made=backups.make(force=True) or "", why=backups._S.get("last_reason") or "")
    elif what == "restore":
        folder = core.unsaved_folder(backups.documents())
        found = backups.project_backups() if backups.project_file() else core.listing(folder, None)
        if not found:
            return state(none=True)
        ops.backup_restore(path=found[arg % len(found)].path)
    elif what == "autosave":                                  # as Blender's own timer writes it
        stem = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
        path = os.path.join(HOME, "temp", (stem + "_" if stem else "") + f"{os.getpid()}_autosave.blend")
        backups._S["saving"] = True
        try:
            bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
        finally:
            backups._S["saving"] = False
        return state(made=path)
    elif what == "recover":
        ops.recover_last()
    elif what == "question":                                  # the question at the start, answered with Open
        asked = []
        from fresing_render.blender import welcome
        backups._show, welcome._window_override = (lambda **kw: asked.append(kw)), (lambda: {})
        backups.ask(force=True)
        if not asked:
            return state(none=True)
        kw = asked[0]
        choice = "AUTOSAVE" if kw.get("autosave") else "PROJECT" if kw.get("project_backup") else "UNSAVED"
        ops.backup_offer(choice=choice, **kw)
    elif what == "update":
        root = build.model_roots(bpy.context.scene)[0]
        ops.import_step(filepath=os.path.join(DATA, f"test_decals_{arg}.step"), quality="draft", update_root=root.name)
    elif what == "quit":                                      # Blender writes quit.blend, the app says it ended well
        path = os.path.join(HOME, "temp", core.QUIT)
        backups._S["saving"] = True
        bpy.ops.wm.save_as_mainfile(filepath=path + "~", copy=True)
        os.replace(path + "~", path)
        backups._at_exit()
        project_lock._let_go()
        os.remove(os.path.join(os.path.dirname(HOME), "alive", str(PID)))
    return state()


print(json.dumps(state()), file=out, flush=True)
for line in sys.stdin:
    what, arg = json.loads(line)
    try:
        got = do(what, arg)
    except Exception as exc:  # noqa: BLE001 - a refusal is an answer
        got = state(refused=f"{type(exc).__name__}: {exc}")
    print(json.dumps(got), file=out, flush=True)
