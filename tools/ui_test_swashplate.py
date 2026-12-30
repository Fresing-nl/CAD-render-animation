"""Real-app test, Swashplate (task 0857g): the rotor head from its bare STEP; real clicks on housing, mast, both rings and one blade in
the main window with the Set-up window's own button after each; what was found, Set it up; 200 random slider places with the rotor
turning, read from the parts' own places; a slider's stop, Back to start; the panel 4 Motion > Swashplates; Remove and Ctrl+Z.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_swashplate.py
Screenshots and ui_test_swashplate.log go to $UITEST_OUT (default ~/fresing_ui_test_swashplate).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "swashplate",
    "checks": 12,
    "run": "app",
    "about": ("Real app: Swashplate – clicks on five parts and the Set-up window's buttons, each page drawn, 200 slider places to "
              "0.01 mm, a slider that stops, Remove, Ctrl+Z (ui_test_swashplate.py)"),
}

import importlib
import math
import os
import random
import subprocess
import sys
import time
import traceback

os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_swashplate"))
DATA = os.path.join(HERE, "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_swashplate.log"), "w")
RESULTS, STEPS, S = [], [], {}
SW_PARTS = (("house", "HOUSING"), ("mast", "ROTOR.HUB"), ("tilt", "SWASH.FIXED RING"), ("turn", "SWASH.TURNING RING"),
            ("blade", "BLADE.1"))


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def main_window():
    setup = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not setup.is_setup_window(w))


def setup_window():
    return next(iter(mod("blender.ops_setup").setup_windows()), None)


def view(win):
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return area, next(r for r in area.regions if r.type == "WINDOW")


def override(win=None):
    win = win or main_window()
    area, region = view(win)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(idname, win=None, **kw):
    """A button: pressed in the window it is drawn in, with its undo step."""
    S["presses"] = S.get("presses", 0) + 1
    group, name = idname.split(".")
    with override(win):
        return getattr(getattr(bpy.ops, group), name)("EXEC_DEFAULT", True, **kw)


def page(idname, **kw):
    return op(idname, setup_window(), **kw)


def scene():
    return main_window().scene


def item():
    return mod("blender.swashplate").active(scene())


def part(name):
    return mod("blender.ball_pick")._named(scene(), name)


def click_part(name):
    """A real click on a part, at a point of it nothing else covers from here."""
    ob = part(name)
    win = main_window()
    _area, region = view(win)
    rv = region.data
    dg = bpy.context.evaluated_depsgraph_get()
    W, me = ob.matrix_world, ob.data
    n = max(1, len(me.polygons) // 400)
    for p in sorted(list(me.polygons)[::n], key=lambda p: -p.area)[:400]:
        at = W @ p.center
        co = view3d_utils.location_3d_to_region_2d(region, rv, at)
        if co is None or not (20 < co.x < region.width - 500 and 60 < co.y < region.height - 60):
            continue
        co = Vector((round(co.x), round(co.y)))
        o = view3d_utils.region_2d_to_origin_3d(region, rv, co)
        d = view3d_utils.region_2d_to_vector_3d(region, rv, co)
        hit, _l, _n, _i, who, _m = scene().ray_cast(dg, o, d)
        if hit and who.name == ob.name:
            x, y = int(region.x + co.x), int(region.y + co.y)
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
            S["presses"] = S.get("presses", 0) + 1
            return True
    return False


def selected():
    B = mod("blender.build")
    return [o.get(B.PROP_NAME) for o in scene().view_layers[0].objects if o.select_get()]


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def shot(win, name):
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    main = main_window()
    top = main.height - (win.y + win.height) if win.y >= 0 else 0
    subprocess.run(["convert", full, "-crop", f"{win.width}x{win.height}+{win.x}+{max(0, top)}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    log("extension", pkg())
    win = main_window()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)      # the splash screen first (CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    mod("blender.workspaces").use_all(scene())
    op("fresing.import_step", filepath=os.path.join(DATA, "test_swashplate.step"), quality="normal")
    return 1.0


@step
def s_imported():
    if ui_wait.more("test_swashplate.step imported", lambda: len(mod("blender.build").model_roots(scene())) == 1, end=240.0):
        return "again"
    return 2.0


@step
def s_view():
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    rv = view(main_window())[1].data
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(66.0), 0.0, math.radians(35.0))).to_quaternion()
    rv.view_location, rv.view_distance = (0.1, 0.0, 0.55), 3.4
    return 1.5


@step
def s_open():
    res = op("fresing.swash_setup", new=True)
    check("Swashplate… opens", "FINISHED" in res and scene().fresing.setup_kind == "SWASHPLATE", str(res))
    return 2.0


@step
def s_window():
    if ui_wait.more("the Set-up window", lambda: setup_window() is not None):
        return "again"
    mod("blender.ops_setup").restore_tabs()
    shot(setup_window(), "page_0")
    S["k"] = 0
    S["clicked"] = click_part(SW_PARTS[0][1])
    return 1.0


@step
def s_five():
    what, name = SW_PARTS[S["k"]]
    if ui_wait.more(f"{name} is selected", lambda: name in selected()):
        return "again"
    page("fresing.swash_pick", what=what)
    ob = getattr(item(), what) if item() is not None else None
    check(f"a click on the {what}", S["clicked"] and ob is not None, f"{selected()[:2]}")
    S["k"] += 1
    if S["k"] < len(SW_PARTS):
        S["clicked"] = click_part(SW_PARTS[S["k"]][1])
        redraw()
        return "again"
    redraw()
    return 1.0


@step
def s_found():
    shot(setup_window(), "page_1")
    page("fresing.setup_go", step=1)
    SW = mod("blender.swashplate")
    n = {k: len(SW.used(SW.draft(item()), k)) for k in ("BALL", "LEG", "LINK", "SCISSOR", "PIN")}
    check("the rest is found", n == {"BALL": 1, "LEG": 3, "LINK": 4, "SCISSOR": 1, "PIN": 1}, str(n))
    redraw()
    return 1.0


@step
def s_make():
    shot(setup_window(), "page_2")
    page("fresing.setup_go", step=2)
    page("fresing.swash_make")
    check("set up", mod("blender.swashplate").problem(scene(), item()) == "",
          f"{len(scene().fresing.joints)} joints, {S['presses']} clicks and buttons")
    S["rnd"], S["n"], S["worst"], S["angles"] = random.Random(857), 0, 0.0, []
    redraw()
    return 1.0


@step
def s_places():
    it, rnd = item(), S["rnd"]
    for _ in range(20):
        it.height, it.rotor = rnd.uniform(-0.05, 0.05), rnd.uniform(-7, 7)
        it.tilt_x, it.tilt_y = rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)
        with override():
            bpy.context.view_layer.update()
        got = mod("blender.loops_examples").test_swash_errors(scene())
        S["worst"] = max(S["worst"], got["worst"])
        S["angles"] += got["blades"]
        S["n"] += 1
    if S["n"] < 200:
        return "again"
    check("200 random slider places, the rotor turning", S["worst"] < 0.01 and max(S["angles"]) - min(S["angles"]) > 40,
          f"{S['worst']:.4f} mm, blades {min(S['angles']):.0f}° to {max(S['angles']):.0f}°")
    page("fresing.swash_start")
    item().height, item().tilt_y, item().rotor = 0.02, 0.14, 0.5
    redraw()
    return 1.0


@step
def s_tried():
    shot(main_window(), "view_try")
    shot(setup_window(), "page_3")
    item().height = 1.0
    redraw()
    return 1.0


@step
def s_stopped():
    text, bad = mod("blender.swashplate").state_words(scene(), item())
    check("a slider stops where the first one ends and says which", text.startswith("Stops here: '") and not bad and item().height < 0.1,
          text)
    shot(setup_window(), "page_stop")
    page("fresing.swash_start")
    return 0.5


@step
def s_back():
    v = mod("blender.swashplate").values(scene(), item())
    check("Back to start", all(abs(x) < 1e-9 for x in v.values()), str(v))
    with override():
        bpy.ops.fresing.setup_close("EXEC_DEFAULT", True)
    mod("blender.panels").show_only(("FRESING_PT_swashplates",))
    redraw()
    return 1.5


@step
def s_remove():
    shot(main_window(), "panel")
    op("fresing.swash_remove")
    s = scene().fresing
    S["ok"] = not len(s.swashplates) and not len(s.cylinders) and not len(s.joints) and not len(s.loops)
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    SW = mod("blender.swashplate")
    why = SW.problem(scene(), item()) if item() is not None else "gone"
    check("Remove takes it off, Ctrl+Z brings it back", S["ok"] and not why, why)
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def run():
    fn = STEPS[_i[0]]
    try:
        res = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "error")
        res = 0.5
    if isinstance(res, tuple):
        return res[1]
    if res == "again":
        return ui_wait.AGAIN
    _i[0] += 1
    return res if _i[0] < len(STEPS) else None


bpy.app.timers.register(run, first_interval=3.0, persistent=True)
