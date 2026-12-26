"""Real-app test, task 0754: 4 Motion > Joints > Find joints… – arrows on the model, the tick list, Make, Ctrl+Z.

On the test crane (``tests/data/test_crane_a.step``), simulated events and the app's own window:
1. The button opens the window; the job reads the parts and lists the boom's joint and the luffing cylinder, ticked.
2. The arrows are drawn on the model: their pixels are green / yellow, red after a tick is taken off by a click.
3. A click on a row shows its parts. Nothing of this leaves an undo step or changes the project.
4. Return = Make: joint and cylinder are there, the review records say "by the app"; one Ctrl+Z takes all away and the
   model is as before; Ctrl+Shift+Z brings them back; looked at again nothing is proposed twice.
5. The X / Esc takes the arrows off. Pictures in <out>/ – with FRESING_FIND_ALL=1 also the mill and (FRESING_FIND_STRESS
   = its STEP) the stress model, each dark and light.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/fj FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_find_joints.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "key": "findjoints",
    "checks": 19,
    "run": "app",
    "about": ("Real app: Find joints… – the window's tick list on the crane, arrows on the model, a tick taken off, a "
              "row's parts, Make with Return, its records, one Ctrl+Z and redo, nothing proposed twice, Esc "
              "(ui_test_find_joints.py)"),
}

import importlib
import math
import os
import shutil
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_find_joints"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_find_joints.log"), "w")
RESULTS, S, STEPS = [], {}, []
OP = "fresing.find_joints"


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


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def step(fn):
    STEPS.append(fn)
    return fn


def ev(t, v, x, y, **kw):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **kw)


def tap(t, xy, **kw):
    ev(t, "PRESS", *xy, **kw)
    ev(t, "RELEASE", *xy, **kw)


def wiggle():
    _win, _area, region = view()
    ev("MOUSEMOVE", "NOTHING", region.x + 300 + int(time.time()) % 7, region.y + 300)


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


def shot_root(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def shot_view(name):
    whole = shot_root("whole_" + name)
    _win, area, _region = view()
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    top = screen_h - (win.y + area.y + area.height)
    subprocess.run(["convert", whole, "-crop", f"{area.width}x{area.height}+{win.x + area.x}+{top}", "+repage",
                    os.path.join(OUT, name)], check=False)


def one_window(op_id):
    wins = mod("blender.form_window").windows(op_id)
    return wins[0] if len(wins) == 1 and form_shots.ready(wins[0]) else None


def A():
    return mod("blender.auto_joints")


def names():
    f = scene().fresing
    return sorted([j.name for j in f.joints] + [c.name for c in f.cylinders])


def places():
    bpy.context.view_layer.update()              # right after an undo Blender has not worked the places out yet
    return {o.name: [round(x, 5) for r in o.matrix_world for x in r] for o in scene().objects if o.type == "MESH"}


def pixels(path, rgb, near=26):
    """How many pixels of a picture are (about) this colour."""
    out = subprocess.run(["convert", path, "-alpha", "off", "-depth", "8", "rgb:-"], capture_output=True).stdout
    import numpy as np
    a = np.frombuffer(out, np.uint8).reshape(-1, 3).astype(int)
    return int((np.abs(a - np.array([round(c * 255) for c in rgb])).max(axis=1) <= near).sum())


def frame_model(turn=(62, 0, 35)):
    from mathutils import Euler
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler([math.radians(x) for x in turn]).to_quaternion()
    with override():
        bpy.ops.object.select_all(action="DESELECT")
        for o in scene().objects:
            if o.type == "MESH" and o.visible_get():
                o.select_set(True)
        bpy.ops.view3d.view_selected()
        bpy.ops.object.select_all(action="DESELECT")
    sp = area.spaces.active
    sp.shading.type, sp.shading.color_type = "SOLID", "MATERIAL"
    sp.overlay.show_overlays = True
    redraw()


def pictures(name):
    win = one_window(OP)
    shot_view(f"view_{name}.png")
    if win is not None:
        form_shots.crop(shot_root(f"whole_window_{name}.png"), win, os.path.join(OUT, f"window_{name}.png"))


def light(on):
    """Fresing > Look ▸ Fresing Light / Dark."""
    with override():
        bpy.ops.fresing.look_use("EXEC_DEFAULT", key="FRESING_LIGHT" if on else "DARK")
    redraw()


def read_records():
    """(the run's helper, how many records) in the project's review folder."""
    lines = mod("blender.review_things").store(scene()).lines()
    runs = [x for x in lines if x["e"] == "run"]
    return (runs[-1]["helper"] if len(runs) == 1 else str(len(runs)), sum(1 for x in lines if x["e"] == "record"))


def tick_point(win, k):
    """The tick box of row ``k``, pressed through its operator in the window."""
    area, reg = form_shots.page(win)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg):
        return bpy.ops.fresing.find_joints_tick("EXEC_DEFAULT", row=A().rows()[k].id)


@step
def s_set_up():
    ops_import = mod("blender.ops_import")
    cache = os.path.join(OUT, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    ops_import.use_cache_root(cache)
    folder = os.path.join(OUT, "crane é")
    os.makedirs(folder, exist_ok=True)
    S["file"] = os.path.join(folder, "crane.step")
    shutil.copy(MODEL, S["file"])
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, area, _region = view()
    tap("ESC", (area.x + 30, area.y + 30))           # the splash swallows keys
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=S["file"], quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    if scene().fresing.model_count < 1 and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    S["blend"] = os.path.join(OUT, "crane.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["blend"])       # the review records lie beside a saved project
        bpy.ops.ed.undo_push(message="Ready")
    frame_model()
    return 1.5


@step
def s_focus():
    _win, _area, region = view()                  # the first click into a region only focuses it (CLAUDE.md 8)
    xy = (region.x + region.width // 2, region.y + region.height - 6)
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("LEFTMOUSE", xy)
    S["before"], S["places"] = names(), places()
    return 0.6


@step
def s_open():
    with override():
        res = bpy.ops.fresing.find_joints("INVOKE_DEFAULT", True)
    log("invoke:", res, A().state())
    S["t"] = time.time()
    return 1.0


@step
def s_window():
    win = one_window(OP)
    if (win is None or A().running()) and time.time() - S["t"] < 40:
        wiggle()
        return "again"
    check("Find joints… opens its window", win is not None)
    rows = [(r.kind, r.name, r.ticked) for r in A().rows()]
    check("... the boom's joint and the luffing cylinder ticked, the trolley by its name not",
          rows == [("turn", "BOOM.ASM", True), ("slide", "TROLLEY.ASM", False),
                   ("cylinder", "HYDRAULIC CYLINDER.BARREL", True)], str(rows))
    check("... nothing made, no undo step's worth changed", names() == S["before"] and places() == S["places"])
    redraw()
    return 1.0


@step
def s_arrows():
    pictures("crane_dark")
    a = A()
    p = os.path.join(OUT, "view_crane_dark.png")
    S["px"] = {k: pixels(p, a.COLOURS[k]) for k in a.COLOURS}
    check("the arrows are drawn: green, yellow and red", min(S["px"].values()) > 150, str(S["px"]))
    tick_point(one_window(OP), 2)
    return 1.0


@step
def s_unticked():
    shot_view("view_crane_unticked.png")
    a = A()
    p = os.path.join(OUT, "view_crane_unticked.png")
    px = {k: pixels(p, a.COLOURS[k]) for k in a.COLOURS}
    check("a tick taken off: its arrow is red", px["off"] > S["px"]["off"] + 150 and px["ticked"] < S["px"]["ticked"] / 3,
          str(px))
    tick_point(one_window(OP), 2)
    win = one_window(OP)
    area, reg = form_shots.page(win)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg):
        bpy.ops.fresing.find_joints_show("EXEC_DEFAULT", row=a.rows()[0].id)
    return 1.0


@step
def s_shown():
    ps = mod("blender.part_show")
    check("a click on a row shows its parts", A().picked() == A().rows()[0].id and bool(ps.active()), str(A().picked()))
    pictures("crane_row")
    light(True)
    return 1.5


@step
def s_light():
    pictures("crane_light")
    light(False)
    win = one_window(OP)
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 1.5


@step
def s_made():
    want = ["BOOM.ASM rotate", "HYDRAULIC CYLINDER.BARREL cylinder"]
    if (names() != want or mod("blender.form_window").windows(OP)) and time.time() - S["t"] < 30:
        wiggle()
        return "again"
    check("Return makes the joint and the cylinder", names() == want, str(names()))
    check("... the window closes, the arrows are gone", not mod("blender.form_window").windows(OP) and not A().shown(),
          f"{len(mod('blender.form_window').windows(OP))} {A().shown()} {A().state()}")
    S["records"] = read_records()
    check("... a review run by the app with one record each", S["records"] == ("app:find joints", 2), str(S["records"]))
    shot_view("view_crane_made.png")
    _win, _area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("Z", S["xy"], ctrl=True)
    return 1.5


@step
def s_undone():
    now = places()
    moved = [k for k in S["places"] if now.get(k) != S["places"][k]]
    check("one Ctrl+Z takes both away, every part where it was", names() == S["before"] and not moved,
          f"{names()} {[(k, now.get(k), S['places'][k]) for k in moved[:2]]}")
    tap("Z", S["xy"], ctrl=True, shift=True)
    return 1.5


@step
def s_redone():
    check("Ctrl+Shift+Z brings them back", len(names()) == 2, str(names()))
    with override():
        bpy.ops.fresing.find_joints("INVOKE_DEFAULT", True)
    S["t"] = time.time()
    return 1.0


@step
def s_again():
    win = one_window(OP)
    if (win is None or A().running()) and time.time() - S["t"] < 40:
        wiggle()
        return "again"
    check("looked at again: only the trolley (not made) is proposed", A().state() == "done"
          and [r.name for r in A().rows()] == ["TROLLEY.ASM"]
          and len(A().there()) == 2, f"{A().text()} {A().there()}")
    pictures("crane_again")
    form_shots.key(win, "ESC")
    S["t"] = time.time()
    return 1.5


@step
def s_closed():
    if mod("blender.form_window").windows(OP) and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("Esc closes the window and ends the proposals", not mod("blender.form_window").windows(OP)
          and A().state() == "" and not A().shown(),
          f"{len(mod('blender.form_window').windows(OP))} {A().shown()} {A().state()}")
    return 0.5


# ------------------------------------------------------------------------ task 0852j: the mill in its enclosure

@step
def s_mill():
    with override():
        bpy.ops.wm.read_homefile(app_template="fresing_render")
    return 2.0


@step
def s_mill_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=os.path.join(DATA, "test_mill_cabinet.step"),
                                    quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_mill_open():
    if scene().fresing.model_count < 1 and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    frame_model((65, 0, 35))
    with override():
        bpy.ops.fresing.find_joints("INVOKE_DEFAULT", True)
    S["t"] = time.time()
    return 1.0


@step
def s_mill_found():
    win = one_window(OP)
    if (win is None or A().running()) and time.time() - S["t"] < 60:
        wiggle()
        return "again"
    a = A()
    doors = [r for r in a.rows() if r.name.startswith("SLIDING DOOR")]
    check("the mill: both sliding doors as a guess, not ticked", len(doors) == 2 and not any(r.ticked for r in doors),
          str([r.name for r in a.rows()]))
    check("... every joint with how far it goes", all(a.way(r.id) is not None for r in a.rows()))
    button = next((r for r in a.loose() if r.name == "RELEASE BUTTON"), None)
    area, reg = form_shots.page(win)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg):
        bpy.ops.fresing.find_joints_show("EXEC_DEFAULT", row=button.id)
    redraw()
    return 1.0


@step
def s_mill_loose():
    check("... a part that touches nothing is shown by a click", bool(mod("blender.part_show").active())
          and A().picked().startswith("L"), A().picked())
    pictures("mill")
    form_shots.key(one_window(OP), "RET")
    S["t"] = time.time()
    return 1.5


@step
def s_mill_made():
    if (len(names()) < 4 or mod("blender.form_window").windows(OP)) and time.time() - S["t"] < 30:
        wiggle()
        return "again"
    f = scene().fresing
    k = next(k for k, j in enumerate(f.joints) if j.name.startswith("Z.ASM"))
    f.joints_index = k
    S["lim"] = mod("blender.joints").limits(f.joints[k])
    check("Make sets the ways as limits", f.joints[k].use_limits and abs(S["lim"][0] + 0.092) < 2e-4
          and abs(S["lim"][1] - 0.42) < 2e-4, str(S["lim"]))
    mod("blender.joints").set_limits(f.joints[k], -1.0, 1.0)
    mod("blender.panels").show_only("FRESING_PT_joints")
    with override():
        bpy.ops.ed.undo_push(message="Limits of its own")
        res = bpy.ops.fresing.free_way("INVOKE_DEFAULT", True)
    log("Find the limits:", res)
    S["t"] = time.time()
    return 0.5


@step
def s_mill_limits():
    f = scene().fresing
    if (mod("blender.free_way").running() or f.joints[f.joints_index].slide_max > 0.9) and time.time() - S["t"] < 30:
        wiggle()
        return "again"
    lim = mod("blender.joints").limits(f.joints[f.joints_index])
    check("Find the limits gives the joint the same", max(abs(a - b) for a, b in zip(lim, S["lim"])) < 2e-4, str(lim))
    redraw()
    return 1.0


@step
def s_mill_undo():
    shot_root("whole_mill_limits.png")
    _win, _area, region = view()
    xy = (region.x + region.width // 2, region.y + region.height // 2)
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("Z", xy, ctrl=True)
    return 1.5


@step
def s_mill_undone():
    f = scene().fresing
    j = f.joints[f.joints_index]
    check("Ctrl+Z gives it back its own limits", abs(j.slide_min + 1) < 1e-5 and abs(j.slide_max - 1) < 1e-5,
          f"{j.slide_min} {j.slide_max}")
    return 0.5


def extra(name, path, turn):
    """More pictures by hand: a model's window and arrows, dark and light, then Make and Ctrl+Z with times."""
    def load():
        with override():
            bpy.ops.wm.read_homefile(app_template="fresing_render")
        return 2.0

    def imp():
        with override():
            bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=path, quality="draft")
        S["t"] = time.time()
        return 1.0

    def opened():
        if scene().fresing.model_count < 1 and time.time() - S["t"] < 900:
            wiggle()
            return "again"
        with override():
            bpy.ops.ed.undo_push(message="Ready")
        frame_model(turn)
        S["t"] = time.time()
        with override():
            bpy.ops.fresing.find_joints("INVOKE_DEFAULT", True)
        log(name, "the click took", round(time.time() - S["t"], 2), "s")
        return 0.5

    def dark():
        if (one_window(OP) is None or A().running()) and time.time() - S["t"] < 300:
            wiggle()
            return "again"
        log(name, A().text(), A().looked_at(), "in", round(A()._S["seconds"], 1), "s")
        redraw()
        if not S.pop("waited", False):
            S["waited"] = True
            return "again"
        pictures(name + "_dark")
        light(True)
        return 2.0

    def lit():
        pictures(name + "_light")
        light(False)
        S["n"], t = len(names()), time.time()
        if not A().rows():
            mod("blender.form_window").close(OP)
            log(name, "nothing to make")
            return None
        A().tick_all(True)                       # (what only a name speaks for starts without a tick)
        with override():
            res = bpy.ops.fresing.find_joints("EXEC_DEFAULT", True)
        log(name, "Make:", res, len(names()) - S["n"], "made in", round(time.time() - t, 1), "s", A()._S["made"]["failed"][:5])
        mod("blender.form_window").close(OP)
        _win, _area, region = view()
        xy = (region.x + region.width // 2, region.y + region.height // 2)
        ev("MOUSEMOVE", "NOTHING", *xy)
        tap("Z", xy, ctrl=True)
        S["t"] = time.time()
        return 2.0

    def undone():
        if len(names()) != S["n"] and time.time() - S["t"] < 60:
            wiggle()
            return "again"
        log(name, "after Ctrl+Z:", len(names()), "joints and cylinders")
        return 0.5
    STEPS.extend([load, imp, opened, dark, lit, undone])


if os.environ.get("FRESING_FIND_ALL"):
    extra("mill", os.path.join(DATA, "test_mill.step"), (65, 0, 35))
    if os.environ.get("FRESING_FIND_STRESS"):
        extra("stress", os.environ["FRESING_FIND_STRESS"], (65, 0, 35))


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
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
        return 0.6
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
