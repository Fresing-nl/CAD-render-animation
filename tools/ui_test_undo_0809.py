"""Real-app test, task 0809 (crash hunt 0724 F2 and F4): Ctrl+Z takes back what you just did, not the Client view or
the exploded view.

* F4: camera added, Client view picked, left again (All functions), then Ctrl+Z several times and Ctrl+Shift+Z: the
  project is never locked again, and the work from before the lock is still undone.
* F2: a project saved with its exploded view shown is opened, one camera added, Ctrl+Z: the camera goes, the exploded
  view stays.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_undo_0809.py
ui_test_undo_0809.log goes to $UITEST_OUT (default ~/fresing_ui_test_undo_0809).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "undo0809",
    "checks": 9,
    "run": "app",
    "about": ("Real app: Ctrl+Z after leaving the Client view never locks the project again; the first Ctrl+Z after "
              "opening keeps the exploded view (ui_test_undo_0809.py)"),
}

import importlib
import os
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_undo_0809"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_undo_0809.log"), "w")
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
BLEND = os.path.join(tempfile.mkdtemp(prefix="fr_undo é "), "exploded.blend")
RESULTS = []
STEPS = []
S = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def view():
    setup = mod("blender.ops_setup")
    win = next(w for w in bpy.context.window_manager.windows if not setup.is_setup_window(w))
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def key(type_, ctrl=False, shift=False):
    win, _area, region = view()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=type_, value="PRESS", ctrl=ctrl, shift=shift, x=x, y=y)
    win.event_simulate(type=type_, value="RELEASE", ctrl=ctrl, shift=shift, x=x, y=y)


def scene():
    return view()[0].scene


def cameras():
    return sum(1 for o in scene().objects if o.type == "CAMERA")


def state():
    """(workspace, lock on, parts that cannot be clicked, cameras)"""
    ws, lock = mod("blender.workspaces"), mod("blender.lock")
    return (ws.name_of(scene()), lock.ON[0], sum(1 for o in scene().objects if o.type == "MESH" and o.hide_select),
            cameras())


def places():
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): tuple(o.matrix_world.translation) for o in scene().objects
            if o.get("fr_kind") in ("part", "assembly")}


def moved(a, b):
    return sum(1 for k in a if k in b and max(abs(x - y) for x, y in zip(a[k], b[k])) > 1e-3)


def step(fn):
    STEPS.append(fn)
    return fn


def press_undo(redo=False):
    def fn():
        key("Z", ctrl=True, shift=redo)
        return 1.0

    def look():
        S["seen"].append(state())
        log(("redo" if redo else "undo"), "->", S["seen"][-1])
        return 0.2
    fn.__name__ = "key_redo" if redo else "key_undo"
    look.__name__ = fn.__name__ + "_look"
    STEPS.extend((fn, look))


@step
def s_start():
    win, area, region = view()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=CRANE, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    if scene().fresing.model_count == 0 and time.time() - S["t"] < 180:
        return "again"
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    S["before"] = cameras()
    S["cad"] = places()
    return 1.0


# ---------------------------------------------------------------------------------------------------------------------
# F4

@step
def s_work():
    with override():
        bpy.ops.fresing.camera_add("EXEC_DEFAULT", True)
    S["with"] = cameras()
    return 1.0


@step
def s_client():
    S["free"] = state()[2]          # the objects the app itself makes unclickable (a marker), before any lock
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 1.0


@step
def s_leave():
    check("F4: the project is locked in the Client view", state()[1] and state()[2] > 0, str(state()))
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")     # as Unlock… does it
    S["seen"] = []
    return 1.0


for _n in range(3):
    press_undo()


@step
def s_undone():
    seen = S["seen"]
    check("F4: Ctrl+Z after leaving the Client view never locks the project again",
          all(s[0] == "All functions" and not s[1] and s[2] == S["free"] for s in seen), str(seen))
    check("F4: … and the camera made before the lock is taken back", cameras() == S["before"] and S["with"] > S["before"],
          f"{S['before']} -> {S['with']} -> {cameras()}")
    S["seen"] = []
    return 0.3


for _n in range(3):
    press_undo(redo=True)


@step
def s_redone():
    seen = S["seen"]
    check("F4: Ctrl+Shift+Z brings the camera back and never locks",
          cameras() == S["with"] and all(not s[1] and s[2] == S["free"] for s in seen), str(seen))
    return 0.5


# ---------------------------------------------------------------------------------------------------------------------
# F2

@step
def s_explode():
    with override():
        if state()[1]:          # the old code came back locked from F4: F2 is a case of its own
            bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.xv_new("EXEC_DEFAULT", True)
    return 1.5


@step
def s_save():
    S["shown"] = moved(S["cad"], places())
    check("F2: the exploded view shows", S["shown"] > 0, f"{S['shown']} parts moved")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    return 1.0


@step
def s_open():
    bpy.ops.wm.open_mainfile("EXEC_DEFAULT", filepath=BLEND)
    return 3.0


@step
def s_opened():
    S["shown"] = moved(S["cad"], places())
    check("F2: the opened project shows its exploded view", S["shown"] > 0, f"{S['shown']} parts moved")
    S["before"] = cameras()
    with override():
        bpy.ops.fresing.camera_add("EXEC_DEFAULT", True)
    S["with"] = cameras()
    S["seen"] = []
    return 1.0


press_undo()


@step
def s_first_undo():
    check("F2: the first Ctrl+Z takes back the change", cameras() == S["before"] and S["with"] > S["before"],
          f"{S['before']} -> {S['with']} -> {cameras()}")
    n = moved(S["cad"], places())
    check("F2: … and the exploded view stays shown", n == S["shown"], f"{n} of {S['shown']} parts stay moved")
    S["seen"] = []
    return 0.3


press_undo(redo=True)


@step
def s_redo_after():
    n = moved(S["cad"], places())
    check("F2: Ctrl+Shift+Z: the change again, the view still shown", cameras() == S["with"] and n == S["shown"],
          f"{cameras()} cameras, {n} parts moved")
    return 0.3


@step
def s_done():
    bad = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(bad)}/{len(RESULTS)}")
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
sys.stdout.flush()
