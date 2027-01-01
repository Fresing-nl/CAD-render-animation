"""Real-app test, cables from the ground into the ground (task 0870b): the test machine from its bare STEP; the button Cable from the
ground… with real clicks on its first wheel, Enter, the guide's top and its foot; four more cables with one click each; a click that is
refused; the panel's fold drawn; the guide put on a slide, a drive with a bend, Build; Stop; Ctrl+Z.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_ground_cables.py
Screenshots and ui_test_ground_cables.log go to $UITEST_OUT (default ~/fresing_ui_test_ground_cables).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "groundcables",
    "checks": 11,
    "run": "app",
    "about": ("Real app: cables from the ground into the ground – five cables set up with real clicks, a refused click, the fold drawn, "
              "a film over a bend with a change of depth built and stopped, Ctrl+Z (ui_test_ground_cables.py)"),
}

import importlib
import math
import os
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_ground_cables"))
DATA = os.path.join(HERE, "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_ground_cables.log"), "w")
RESULTS, STEPS, S = [], [], {}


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


def scene():
    return main_window().scene


def EX():
    return mod("blender.ground_cable_example")


def PG():
    return mod("blender.paths_ground")


def cables():
    return list(scene().fresing.cables)


def press(idname, **kw):
    """A side-panel button that starts a click pick in the main view."""
    S["presses"] = S.get("presses", 0) + 1
    group, name = idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), name)("INVOKE_DEFAULT", True, **kw)


def look(at, turn, down, away):
    rv = view(main_window())[1].data
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(down), 0.0, math.radians(turn))).to_quaternion()
    rv.view_location, rv.view_distance = at, away


def click(ob, points):
    """A real click on ``ob`` at the first of the points (world) that nothing else covers from here."""
    win = main_window()
    _area, region = view(win)
    rv = region.data
    dg = bpy.context.evaluated_depsgraph_get()
    for at in points:
        co = view3d_utils.location_3d_to_region_2d(region, rv, Vector(at))
        if co is None or not (20 < co.x < region.width - 60 and 60 < co.y < region.height - 60):
            continue
        co = Vector((round(co.x), round(co.y)))
        hit, _l, _n, _i, who, _m = scene().ray_cast(dg, view3d_utils.region_2d_to_origin_3d(region, rv, co),
                                                    view3d_utils.region_2d_to_vector_3d(region, rv, co))
        if hit and who.name == ob.name:
            x, y = int(region.x + co.x), int(region.y + co.y)
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
            S["presses"] = S.get("presses", 0) + 1
            return True
    return False


def key(what):
    win = main_window()
    _area, r = view(win)
    for value in ("PRESS", "RELEASE"):
        win.event_simulate(type=what, value=value, x=r.x + r.width // 2, y=r.y + r.height // 2)
    S["presses"] = S.get("presses", 0) + 1


def on_wheel(y):
    """Points along the top of the wheel of the lane y: its groove, then its rims."""
    x, z, r = EX().WHEEL
    return [(x + (r + up) * math.sin(a), y + dy, z + (r + up) * math.cos(a)) for dy, up in ((0.0, 0.0), (0.12, 0.05), (-0.12, 0.05))
            for a in (0.0, 0.2, -0.2, 0.4, -0.4, 0.7, -0.6)]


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
    op("fresing.import_step", filepath=os.path.join(DATA, "test_ground_cables.step"), quality="normal")
    return 1.0


@step
def s_imported():
    if ui_wait.more("test_ground_cables.step imported", lambda: len(mod("blender.build").model_roots(scene())) == 1, end=240.0):
        return "again"
    return 2.0


@step
def s_view():
    mod("blender.panels").show_only(("FRESING_PT_cables",))
    mod("blender.ui").fold_set("fr_cables_ground", True)
    look((0.5, 0.0, 1.6), 215.0, 62.0, 17.0)
    S["presses"] = 0
    redraw()
    return 1.5


@step
def s_bundle():
    press("fresing.ground_cable", bundle=True)
    S["picked"] = 0
    return 0.8


@step
def s_pick_list():
    i = S["picked"]
    if i < len(EX().LANES):
        y = EX().LANES[i][0]
        click(EX().wheel(scene(), y), on_wheel(y))
        S["picked"] += 1
        return "again", 0.8
    words = mod("blender.ops_drawn").BANNER.get("text") or ""
    check("Several cables takes all five wheels in one pick", "5 wheels picked" in words and not cables(), words)
    key("ESC")
    S["presses"] = 0
    return 0.8


@step
def s_first():
    shot(main_window(), "0_before")
    scene().fresing.ground_thickness = EX().LANES[0][1]
    res = press("fresing.ground_cable", next=False)
    check("Cable from the ground… asks for clicks", "RUNNING_MODAL" in res and mod("blender.hover").active(), str(res))
    return 0.8


@step
def s_not_a_wheel():
    S["hit"] = click(EX().named(scene(), "CHASSIS"), [(x, y, 1.33) for x in (0.0, -1.5, 1.5, 2.5) for y in (-1.56, 1.56)])
    return 0.8


@step
def s_wheel():
    words = mod("blender.ops_drawn").BANNER.get("text") or ""
    check("a click on the chassis is refused in words", S["hit"] and ("no round face" in words or "not round" in words), words)
    S["hit"] = click(EX().wheel(scene(), 1.04), on_wheel(1.04))
    return 0.8


@step
def s_enter():
    words = mod("blender.ops_drawn").BANNER.get("text") or ""
    check("the first wheel is taken", S["hit"] and "1 wheel clicked" in words, words)
    key("RET")
    return 0.8


@step
def s_guide_top():
    shot(main_window(), "1_wheel")
    x, _y, z = EX().TOP
    side = 0.415
    S["hit"] = click(EX().named(scene(), "CABLE GUIDE"), [(x + d, s * side, z - 0.75 * d - e) for d in (0.0, -0.2, -0.4, 0.1)
                                                          for e in (0.0, 0.1, -0.1) for s in (1, -1)])
    return 0.8


@step
def s_guide_foot():
    words = mod("blender.ops_drawn").BANNER.get("text") or ""
    check("the guide's top is taken", S["hit"] and "foot of the guide" in words, words)
    x, _y, z = EX().FOOT
    S["hit"] = click(EX().named(scene(), "CABLE GUIDE"), [(x + d, s * 0.415, z + e) for d in (0.0, 0.1, 0.25) for e in (0.0, 0.05, 0.1)
                                                          for s in (1, -1)])
    return 1.0


@step
def s_laid():
    if ui_wait.more("the first cable is laid", lambda: len(cables()) == 1):
        return "again"
    it = cables()[0]
    lay = PG().lays(scene())[0]
    check("the first cable lies in its groove and in the guide's middle", S["hit"] and mod("blender.paths").status(scene(), it)[1] == "OK"
          and abs(it.contacts[0].surface - 2.0) < 0.002 and abs(lay.width - 0.8) < 0.01 and abs(lay.mouth[1]) < 0.01,
          f"{scene().fresing.last_message}; {mod('blender.paths').status(scene(), it)[0]}")
    S["lane"] = 1
    redraw()
    return 0.8


@step
def s_next():
    """Four more: kind and thickness in the panel, Next cable…, one click."""
    k = S["lane"]
    if S.get("asked") != k:
        if len(cables()) != k:
            if ui_wait.more(f"cable {k} is laid", lambda: len(cables()) == k):
                return "again"
        if k == len(EX().LANES):
            its = cables()
            check("four more with one click each", len(its) == 5 and all(mod("blender.paths").status(scene(), i)[1] == "OK" for i in its)
                  and [round(i.diameter, 3) for i in its] == [t for _y, t, _k in EX().LANES], f"{[round(i.diameter, 3) for i in its]}")
            log("clicks, keys and buttons:", S["presses"])
            return 0.5
        s = scene().fresing
        _y, s.ground_thickness, s.ground_kind = EX().LANES[k]
        S["presses"] += 2
        press("fresing.ground_cable", next=True)
        S["asked"] = k
        return "again", 0.6
    y = EX().LANES[k][0]
    click(EX().wheel(scene(), y), on_wheel(y))
    S["lane"] = k + 1
    return "again", 1.0


@step
def s_fold():
    redraw()
    return 1.0


@step
def s_drawn():
    shot(main_window(), "2_five")
    lay = PG().lays(scene())[0]
    op("fresing.ground_order", way="DOWN")
    moved = lay.order[0].cable == cables()[1].name and lay.own_order
    with override():
        bpy.ops.ed.undo()
    S["moved"] = moved
    return 1.0


@step
def s_film():
    lay = PG().lays(scene())[0]
    check("a cable moved in the guide, and Ctrl+Z", S["moved"] and not lay.own_order and lay.order[0].cable == cables()[0].name)
    J, DR, sc = mod("blender.joints"), mod("blender.drive"), scene()
    with override():
        J.create(sc, "SLIDE", [EX().named(sc, "GUIDE.ASM")], Vector((-2.6, 0.0, 1.0)), Vector((0.0, 0.0, -1.0)), name=EX().GUIDE)
        item = DR.add(sc, mod("blender.build").model_roots(sc)[0], [(0.0, 0.0), (8.0, 0.0), (20.0, 1.6)])
        item.speed = 2.0
        a, _b = DR.add_step(sc, item)
        b = a.blocks.add()
        b.kind, b.joint, b.start_rule, b.start, b.duration = "JOINT", EX().GUIDE, "AT", 1.0, 4.0
        b.use_from, b.to_dist = True, 0.4
        res = mod("blender.animation").bake(sc, a)
        bpy.ops.ed.undo_push(message="Built")
    sc.frame_set(int(sc.frame_end * 0.8))
    check("a film over a bend with a change of depth is built", not res["warnings"] and all(i.moving for i in cables()), f"{res['warnings'][:2]}")
    redraw()
    return 1.5


@step
def s_stopped():
    shot(main_window(), "3_film")
    with override():
        mod("blender.animation").clear_keys(scene())
        bpy.context.view_layer.update()
        bpy.ops.ed.undo_push(message="Stopped")
    top = max(float(PG().shape_now(scene(), i)[0][:, 2].max()) for i in cables())
    check("Stop: the cables lie over the machine where it stands", abs(top - 4.76) < 0.01, f"highest {top:.3f} m")
    return 1.0


@step
def s_remove():
    with override():
        bpy.ops.fresing.cable_remove("EXEC_DEFAULT", True)
    S["n"] = len(cables())
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    check("Remove takes one off, Ctrl+Z brings it back", S["n"] == 4 and len(cables()) == 5 and len(PG().lays(scene())[0].order) == 5
          and all(mod("blender.paths").status(scene(), i)[1] == "OK" for i in cables()), f"{S['n']} then {len(cables())}")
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
