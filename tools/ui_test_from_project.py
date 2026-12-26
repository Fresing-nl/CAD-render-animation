"""Real-app test, task 0523: 1 Import > Add model from project… in the real app.

The cable paths test model with its wire rope and winch drum is written as a project of its own (a folder with an
accent); then, in the workspace All functions:

* that project is first in Recent projects; Add model from project… opens its window with it picked, its one model
  listed with its part count and ticked;
* Beside what is there ticked, Add: a second winch "TEST.PATHS (2)" beside the first with its own wire rope and drum,
  selected and free to move, nothing of the other project left behind, the window's line says what came along;
* Move / turn opens for it;
* Ctrl+Z (one step): the brought winch is gone, its rope and drum too;
* the Client view: the button is refused;
* task 0625c: a saved workshop ticked in the window, Add: the workshop is here (the models stay); Ctrl+Z takes it away
  in one step.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_from_project.py
The log goes to $UITEST_OUT (default ~/fresing_ui_test_from_project)."""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "fromproject",
    "checks": 24,
    "run": "app",
    "about": ('Real app: Add model from project… – the winch with its wire rope and drum written as a project of its '
              'own (a folder with an accent) is first in Recent projects, the window lists its model with its part '
              "count, ticked; Beside what is there, Add: 'TEST.PATHS (2)' beside it with its own rope and drum, "
              'selected and free, nothing of the other project left; Move / turn opens; Ctrl+Z takes it away in one '
              'step; the Client view refuses; a saved workshop ticked, Add, Ctrl+Z takes it away in one step '
              '(ui_test_from_project.py)'),
}

import importlib
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_from_project"))
HERE = os.path.dirname(os.path.abspath(__file__))
PATHS = os.path.join(HERE, "..", "tests", "data", "test_paths_a.step")
SOURCE = os.path.join(OUT, "winch projé", "winch project.blend")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_from_project.log"), "w", encoding="utf-8")
RESULTS = []
S = {}
CH = {"ONE": "1", "ZERO": "0", "THREE": "3", "X": "x", "Z": "z"}
J0 = {}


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
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def ev(t, value, xy):
    win = view()[0]
    if t in CH and value == "PRESS":           # typed numbers need their character (transform's number input)
        win.event_simulate(type=t, value=value, x=xy[0], y=xy[1], unicode=CH[t])
    else:
        win.event_simulate(type=t, value=value, x=xy[0], y=xy[1])


def tap(t, xy=None):
    xy = xy or S["xy"]
    ev(t, "PRESS", xy)
    ev(t, "RELEASE", xy)


def move(xy):
    view()[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=xy[0], y=xy[1])


STEPS = []
ID = "fresing.add_from_project"


def step(fn):
    STEPS.append(fn)
    return fn


def scene():
    return bpy.context.scene


def root(name="TEST.PATHS"):
    return next((o for o in scene().objects if o.get("fr_root") and o.get("fr_name") == name), None)


def key(t, ctrl=False, xy=None):
    xy = xy or S.get("xy") or (view()[2].x + 300, view()[2].y + 300)
    win = view()[0]
    win.event_simulate(type=t, value="PRESS", x=xy[0], y=xy[1], ctrl=ctrl, unicode=t.lower())
    win.event_simulate(type=t, value="RELEASE", x=xy[0], y=xy[1], ctrl=ctrl)


def machines():
    return mod("blender.surroundings_first").machine_count(scene())


def counts():
    s = scene().fresing
    return s.model_count, len(s.cables), len(s.spools), len(s.joints)


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap      # put back at the end: Blender saves
    bpy.context.preferences.system.use_region_overlap = False             # changed preferences when it closes
    _win, _area, region = view()
    ev("ESC", "PRESS", (region.x + 300, region.y + 300))
    return 0.4


@step
def s_esc2():
    _win, _area, region = view()
    ev("ESC", "RELEASE", (region.x + 300, region.y + 300))
    return 0.8


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=PATHS, quality="draft")
    return 1.0


@step
def s_imported():
    if scene().fresing.model_count == 0:
        return "wait"
    with override():
        mod("blender.paths").set_up_test_model(scene(), winch=True)
        bpy.ops.ed.undo_push(message="Winch set up")
        bpy.ops.view3d.view_all()
    os.makedirs(os.path.dirname(SOURCE), exist_ok=True)
    bpy.data.libraries.write(SOURCE, {scene()})            # the other project (this one stays open, unsaved)
    rec = os.path.join(bpy.utils.user_resource("CONFIG", create=True), "recent-files.txt")
    try:
        with open(rec, encoding="utf-8") as f:
            old = f.read()
    except OSError:
        old = ""
    with open(rec, "w", encoding="utf-8") as f:
        f.write(SOURCE + "\n" + old)
    S["before"] = counts()
    check("The winch is set up: 1 model, its rope and its drum", S["before"][:3] == (1, 1, 1), str(S["before"]))
    return 0.5


@step
def s_open():
    fp = mod("blender.ops_from_project")
    check("The other project is first in Recent projects", fp.recent()[:1] == [SOURCE], str(fp.recent()[:2]))
    with override():
        r = bpy.ops.fresing.add_from_project("INVOKE_DEFAULT")
    check("Add model from project… opens", "RUNNING_MODAL" in r or "FINISHED" in r or "CANCELLED" not in r, str(r))
    S["t"] = time.time()
    return 1.0


@step
def s_window():
    fw = mod("blender.form_window")
    if not fw.is_open(ID) and time.time() - S["t"] < 8.0:
        return "wait"
    check("… in a window of its own", fw.is_open(ID))
    d = fw.data(ID)
    check("… with the recent project picked", d is not None and bpy.path.abspath(d.path) == SOURCE,
          d.path if d else "no data")
    fp = mod("blender.ops_from_project")
    if d is not None and fp.kept(SOURCE) is None:
        with override():
            bpy.ops.fresing.from_project_read()
    # task 0551c: the project was written with no model list inside (as an older version saved it): a background
    # Blender reads it, the window stays free
    S["t_read"] = time.time()
    return 0.3


@step
def s_listed():
    fp = mod("blender.ops_from_project")
    if fp.reading(SOURCE) >= 0 and time.time() - S["t_read"] < 120.0:
        return "wait"
    check("An older project is read in a background Blender", SOURCE in fp.READ_DONE, str(fp.READ_DONE))
    d = mod("blender.form_window").data(ID)
    got = fp.kept(SOURCE)
    models = [m for sc in (got or {}).get("scenes", ()) for m in sc["models"]]
    check("It lists the project's model with its part count", len(models) == 1 and models[0]["name"] == "TEST.PATHS"
          and models[0]["parts"] > 5, str(models)[:200])
    check("… ticked (the only one)", d is not None and len(fp.picked(d.picks)) == 1, d.picks if d else "")
    check("Reading it left nothing of it here", len(bpy.data.scenes) == 1
          and not [o for o in bpy.data.objects if o.name.startswith(mod("blender.copy").TMP)])
    if d is not None:
        d.beside = True
    return 0.8


@step
def s_add():
    with override():                     # the window's Add as its button runs it (a call at the top: its undo step)
        r = mod("blender.form_window").press_ok(ID, bpy.context)
    check("Add: done", r == {"FINISHED"}, str(r))
    S["t"] = time.time()
    return 1.5


@step
def s_added():
    c = counts()
    b = S["before"]
    check("A second winch with its own rope and drum", c[:3] == (2, 2, 2) and c[3] > b[3], f"{b} -> {c}")
    r2 = root("TEST.PATHS (2)")
    check("It is 'TEST.PATHS (2)', selected and free to move", r2 is not None and r2.select_get()
          and bpy.context.view_layer.objects.active is r2 and not mod("blender.place").locked(r2))
    if r2 is not None:
        pl = mod("blender.place")
        (al, ah), (bl, bh) = pl.bounds(scene(), root()), pl.bounds(scene(), r2)
        check("It stands beside the first (Beside what is there)", bl.x >= ah.x - 1e-6, f"{bl.x:.3f} vs {ah.x:.3f}")
    rope = mod("blender.paths").find(scene(), "Wire rope (2)")
    check("Its rope is read on its own parts", rope is not None and mod("blender.paths").broken(scene(), rope) == "")
    check("Nothing of the other project is left", len(bpy.data.scenes) == 1
          and not [o for o in bpy.data.objects if o.name.startswith(mod("blender.copy").TMP)])
    msg = scene().fresing.last_message
    check("The message says what came along", "Brought" in msg and "winch project.blend" in msg, msg[:160])
    return 0.5


@step
def s_place():
    fw = mod("blender.form_window")
    if not fw.is_open("fresing.place_window") and time.time() - S["t"] < 10.0:
        return "wait"
    check("Move / turn opens for it", fw.is_open("fresing.place_window"),
          f"{mod('blender.ops_from_project').OPENED[0]} windows {len(bpy.context.window_manager.windows)}")
    with override():
        fw.close("fresing.place_window", bpy.context)
        if fw.is_open(ID):
            fw.close(ID, bpy.context)
    return 1.5


@step
def s_undo():
    _w, _a, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    move(S["xy"])
    key("Z", ctrl=True)
    return 1.5


@step
def s_undone():
    c = counts()
    check("Ctrl+Z takes the brought winch away in one step", c == S["before"] and root("TEST.PATHS (2)") is None,
          f"{S['before']} -> {c}")
    rope = mod("blender.paths").find(scene(), "Wire rope")
    check("… the first winch's rope still works", rope is not None and mod("blender.paths").broken(scene(), rope) == "")
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 1.0


@step
def s_client():
    check("Client view: Add model from project is refused", not bpy.ops.fresing.add_from_project.poll())
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 0.8


@step
def s_ws_open():
    """Task 0625c: a saved workshop (a .frsurr written here) in the window's Saved workshops, ticked, Add."""
    fp, ms = mod("blender.ops_from_project"), mod("blender.maker_presets")
    W, P = mod("core.workshop"), mod("core.workshop_presets")
    path = os.path.join(OUT, "workshops", "Hall U.frsurr")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    P.write(path, W.rectangle(12.0, 9.0, 5.0, "flat", name="Hall U"))
    fp._SAVED_LIST.update(t=time.time() + 1e6, list=[ms.Entry(path, "Hall U", "mine", "Mine", path=path)])
    S["ws_before"] = counts()
    S["ws_machines"] = machines()
    with override():
        bpy.ops.ed.undo_push(message="Before the workshop")
        bpy.ops.fresing.add_from_project("INVOKE_DEFAULT")
    S["ws_key"] = fp.saved_key(path)
    S["t"] = time.time()
    return 1.0


@step
def s_ws_add():
    fw = mod("blender.form_window")
    if not fw.is_open(ID) and time.time() - S["t"] < 8.0:
        return "wait"
    d = fw.data(ID)
    if d is not None:
        d.picks = S["ws_key"]
        d.beside = True
    with override():
        r = fw.press_ok(ID, bpy.context)
    check("A saved workshop ticked, Add: done", r == {"FINISHED"}, str(r))
    return 1.5


@step
def s_ws_added():
    MW = mod("blender.maker_workshop")
    ws = MW.get(scene())
    check("The saved workshop is here, the models stay", ws is not None and ws.name == "Hall U"
          and len(MW.objects(scene())) > 3 and counts()[1:3] == S["ws_before"][1:3]
          and machines() == S["ws_machines"],          # task 0746: its doors count as a model, not as a machine
          f"{ws.name if ws else None}, {S['ws_before']} -> {counts()}, machines {S['ws_machines']} -> {machines()}")
    msg = scene().fresing.last_message
    check("The message says the workshop came", "Saved workshop Hall U" in msg, msg[:160])
    fw = mod("blender.form_window")
    with override():
        if fw.is_open(ID):
            fw.close(ID, bpy.context)
    return 1.5


@step
def s_ws_undo():
    move(S["xy"])
    key("Z", ctrl=True)
    return 1.5


@step
def s_ws_undone():
    MW = mod("blender.maker_workshop")
    check("Ctrl+Z takes the workshop away in one step", not scene().fresing.maker.workshop
          and not MW.objects(scene()) and counts()[:3] == S["ws_before"][:3],
          f"text {len(scene().fresing.maker.workshop)} chars, {len(MW.objects(scene()))} objects, {counts()}")
    mod("blender.ops_from_project")._SAVED_LIST["t"] = -1.0
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_w = [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
