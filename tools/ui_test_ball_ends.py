"""Real-app test, ball ends (task 0857a): Add rod (one click on the tie rod), Add cylinder with a click on each ball, a
ball and a pin (the question menu, Esc and an answer), Ends again, undo, the panel – on test_ball_ends_a.step.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_ball_ends.py
Screenshots and ui_test_ball_ends.log go to $UITEST_OUT (default ~/fresing_ui_test_ball_ends).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "ballends",
    "checks": 13,
    "run": "app",
    "about": ("Real app: ball ends – Add rod, a cylinder by a click on each ball, the question menu (ui_test_ball_ends.py)"),
}

import math
import os
import subprocess
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_ball_ends"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_ball_ends_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_ball_ends.log"), "w")
RESULTS = []
STATE = {}
C30, S30 = math.cos(math.radians(30)), 0.5
LOW, TOP = Vector((0.8 * C30, 0.4, 0.15)), Vector((0.56 * C30, 0.28, 1.23))      # Cylinder 1's balls (Ø90), m
KNUCKLE = Vector((2.64, 0.65, 0.32))                                              # the tie rod's ball on KNUCKLE.R (Ø44)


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
    import importlib
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    sidebar = next(r for r in area.regions if r.type == "UI")
    return win, area, region, sidebar


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(_idname, **kw):
    """Call an operator like a button press (EXEC, with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)("EXEC_DEFAULT", True, **kw)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def sidebar_shot(name, height=1500):
    win, area, region, sb = ui()
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    top = win.height - (sb.y + sb.height)
    h = min(height, sb.height)
    subprocess.run(["convert", full, "-crop", f"{sb.width}x{h}+{sb.x}+{top}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def to_window(world_pt):
    win, area, region, _sb = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(world_pt))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def click(x, y):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 3, y=y + 3)


def key(k, ctrl=False, shift=False):
    win, area, region, _sb = ui()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, ctrl=ctrl, shift=shift)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, ctrl=ctrl, shift=shift)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def named(name):
    return next((o for o in bpy.context.scene.objects if o.get("fr_name") == name), None)


def seen(name, want):
    """The window point of a face of ``name`` that the view shows and whose middle ``want`` accepts; None: hidden."""
    win, area, region, _sb = ui()
    ob = named(name)
    look = region.data.view_rotation @ Vector((0, 0, -1))
    dg = bpy.context.evaluated_depsgraph_get()
    turn = ob.matrix_world.to_3x3()
    best = None
    for p in ob.data.polygons:
        q = ob.matrix_world @ p.center
        if not want(q):
            continue
        facing = -(turn @ p.normal).normalized().dot(look)
        if facing < 0.25 or (best and facing <= best[0]):
            continue
        ok, _loc, _n, _i, hit, _m = bpy.context.scene.ray_cast(dg, q - look * 20, look)
        if ok and hit.name == ob.name:
            best = (facing, q)
    if best is None:
        log("not seen:", name)
        return None
    return to_window(best[1])


def on_ball(c, r):
    return lambda q: abs((q - c).length - r) < 1.5e-3


def view(deg_up, turn=0.0, at=(0.9, 0.0, 0.6), dist=4.2):
    win, area, region, _sb = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = (Quaternion((0, 0, 1), math.radians(turn))
                         @ Quaternion((1, 0, 0), math.radians(90 - deg_up)))
    r3d.view_location, r3d.view_distance = Vector(at), dist
    redraw()


def cyls():
    return bpy.context.scene.fresing.cylinders


def pick_parts():
    for name, role in (("CYL.1.BARREL", "BARREL"), ("CYL.1.ROD", "ROD")):
        with override():
            for o in bpy.context.selected_objects:
                o.select_set(False)
            ob = named(name)
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
        op("fresing.cylinder_pick_parts", role=role)


def start(idname):
    with override():
        group, name = idname.split(".")
        return getattr(getattr(bpy.ops, group), name)("INVOKE_DEFAULT")


STEPS = []
ROW = ["L1"]                    # the level the user picks with, before this test


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="normal")
    log("import", res, bpy.context.scene.fresing.last_message)
    return 1.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    mod("blender.workspaces").use_all(sc)
    ROW[0] = mod("blender.pick").row_id()
    mod("blender.pick").set_row("PART", create=True)            # a selected part is that part, not its assembly
    mod("blender.ball_pick").set_up_test_model(sc)
    C = mod("blender.cylinders")
    C.remove(sc, C.find(sc, "Tie rod"))
    C.remove(sc, C.find(sc, "Cylinder 1"))
    ui()[1].spaces.active.shading.type = "SOLID"
    mod("blender.panels").open_to("FRESING_PT_cylinders")
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    view(20, 60, at=(2.3, 0.2, 0.4), dist=3.0)
    return 1.0


@step
def s_rod():
    r = start("fresing.cylinder_rod_add")
    check("Add rod waits for a click on the rod", r == {"RUNNING_MODAL"}, r)
    p = seen("TIE ROD", lambda q: abs(q.y) < 0.35)
    check("the tie rod is in view", p is not None)
    STATE["n"] = len(cyls())
    click(*(p or (0, 0)))
    return 1.0


@step
def s_rod_made():
    if ui_wait.more("the rod is made", lambda: len(cyls()) > STATE["n"]):
        return "again"
    c = cyls()[-1]
    check("one click: a rod of one part with ball ends on both knuckles", c.one_part and c.ends == "BALLS"
          and {c.frame.parent.get("fr_name"), c.pin.parent.get("fr_name")} == {"KNUCKLE.L", "KNUCKLE.R"},
          bpy.context.scene.fresing.last_message)
    shot("01_rod")
    key("Z", ctrl=True)
    return 1.0


@step
def s_rod_undone():
    if ui_wait.more("the rod is undone", lambda: len(cyls()) == STATE["n"]):
        return "again"
    check("one Ctrl+Z takes the rod away", len(cyls()) == STATE["n"])
    pick_parts()
    view(-8, 120, at=(0.3, 0.2, 0.7), dist=3.2)
    return 1.0


@step
def s_cyl():
    r = start("fresing.cylinder_add")
    check("Add cylinder waits for its two ends", r == {"RUNNING_MODAL"}, r)
    view(20, 120, at=(0.3, 0.2, 0.7), dist=3.2)
    return 0.8


@step
def s_cyl_low():
    p = seen("CYL.1.BARREL", on_ball(LOW, 0.045)) or seen("BASE", on_ball(LOW, 0.045))
    check("the lower ball is in view", p is not None)
    click(*(p or (0, 0)))
    return 0.8


@step
def s_turn():
    view(2, 120, at=(0.3, 0.2, 0.7), dist=3.2)          # (a step of its own: the click is worked off first)
    return 0.8


@step
def s_cyl_top():
    p = seen("CYL.1.ROD", on_ball(TOP, 0.045)) or seen("PLATFORM", on_ball(TOP, 0.045))
    check("the upper ball is in view", p is not None)
    shot("02_second_click")
    click(*(p or (0, 0)))
    return 1.0


@step
def s_cyl_made():
    if ui_wait.more("the cylinder is made", lambda: len(cyls()) > STATE["n"]):
        return "again"
    c = cyls()[-1]
    check("two clicks on balls: ball ends, without a question", c.ends == "BALLS" and not c.one_part
          and c.frame.parent.get("fr_name") == "BASE" and c.pin.parent.get("fr_name") == "PLATFORM",
          bpy.context.scene.fresing.last_message)
    sc, J = bpy.context.scene, mod("blender.joints")
    for name, deg in (("Tilt sideways", 11), ("Tilt forward", -9)):
        J.set_value(J.find(sc, name), math.radians(deg))
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    e = mod("blender.ball_pick").test_errors(sc)
    check("tilted two ways every ball stays in its socket", max(e.values()) < 0.003, str(e))
    for name in ("Tilt sideways", "Tilt forward"):
        J.set_value(J.find(sc, name), 0.0)
    C = mod("blender.cylinders")
    C.remove(sc, C.find(sc, c.name))
    with override():
        bpy.ops.ed.undo_push(message="Ready again")
    pick_parts()
    view(2, 120, at=(0.3, 0.2, 0.7), dist=3.2)
    return 1.0


@step
def s_ask():
    start("fresing.cylinder_add")
    p = seen("CYL.1.ROD", on_ball(TOP, 0.045)) or seen("PLATFORM", on_ball(TOP, 0.045))
    click(*(p or (0, 0)))
    return 0.8


@step
def s_ask_pin():
    # the round rim of the base's plate is no ball: the arm's pin across it, a flat or a round face (a pin's click)
    p = seen("PLATFORM", lambda q: abs(math.hypot(q.x, q.y) - 0.7) < 5e-3)
    check("a round face beside the balls is in view", p is not None)
    click(*(p or (0, 0)))
    return 1.0


@step
def s_asked():
    O = mod("blender.ops_cylinders")
    if ui_wait.more("the question is asked", lambda: bool(O._ASKED)):
        return "again"
    shot("03_question")
    check("a ball and a pin: it asks and makes nothing yet – letting go of the click is no answer",
          len(cyls()) == STATE["n"] and O._ASKED)
    key("ESC")
    return 0.8


@step
def s_not_answered():
    check("Esc: still nothing made, the picks are kept", len(cyls()) == STATE["n"]
          and len(bpy.context.scene.fresing.cyl_pick_barrel) == 1)
    op("fresing.cylinder_ends", ends="PINS")             # what a click on the menu's second row calls
    c = cyls()[-1]
    check("the answer Pins: one plane, as a cylinder on pins", len(cyls()) == STATE["n"] + 1 and c.ends == "PINS",
          bpy.context.scene.fresing.last_message)
    mod("blender.panels").open_to("FRESING_PT_cylinders")
    redraw()
    wiggle()
    return 1.0


@step
def s_panel():
    sidebar_shot("04_panel", 1300)
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    mod("blender.pick").set_row(ROW[0], create=True)     # kept per user: the next test in the job picks by it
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
        wiggle()                                         # events keep the import's timer going
        return 1.0
    if r == "again":
        return ui_wait.AGAIN
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
