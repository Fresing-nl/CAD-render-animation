"""Real-app test, closed rings (task 0857f): "These two stay together here" with two clicks (a pin, then its slot), Esc after
one click, a rod that closes the ring, a joint dragged in the panel, who moves it, undo and redo – on test_ring_lift.step.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_loops.py
Screenshots and ui_test_loops.log go to $UITEST_OUT (default ~/fresing_ui_test_loops).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "loops",
    "checks": 12,
    "run": "app",
    "about": "Real app: closed rings – two clicks on a pin and its slot, the rod, a drag, who moves it, undo (ui_test_loops.py)",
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_loops"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_ring_lift.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_loops.log"), "w")
RESULTS = []
STATE = {}
FOOT = Vector((.6, 0, .25))                       # arm B's pin in the base's slot (m)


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
    """The window point on a face of ``name`` that the view shows and that ``want(point, normal)`` accepts; None: hidden."""
    win, area, region, _sb = ui()
    ob = named(name)
    look = region.data.view_rotation @ Vector((0, 0, -1))
    dg = bpy.context.evaluated_depsgraph_get()
    M, turn, best = ob.matrix_world, ob.matrix_world.to_3x3(), None
    for p in ob.data.polygons:
        n = (turn @ p.normal).normalized()
        facing = -n.dot(look)
        if facing < 0.1 or (best and facing <= best[0]):
            continue
        a, b, c = (M @ ob.data.vertices[i].co for i in p.vertices[:3])
        for u in range(1, 12):
            for v in range(1, 12 - u):
                q = a + (b - a) * (u / 12) + (c - a) * (v / 12)
                if not want(q, n):
                    continue
                ok, loc, _n, _i, hit, _m = bpy.context.scene.ray_cast(dg, q - look * 20, look)
                if ok and hit.name == ob.name and (loc - q).length < 1e-3:
                    best = (facing, q)
                    break
            else:
                continue
            break
    if best is None:
        log("not seen:", name)
        return None
    return to_window(best[1])


def view(deg_up, turn=0.0, at=(0.6, 0.0, 0.25), dist=1.2):
    win, area, region, _sb = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = (Quaternion((0, 0, 1), math.radians(turn))
                         @ Quaternion((1, 0, 0), math.radians(90 - deg_up)))
    r3d.view_location, r3d.view_distance = Vector(at), dist
    redraw()


def S():
    return bpy.context.scene.fresing


def J(name):
    return mod("blender.joints").find(bpy.context.scene, name)


def value(name):
    return math.degrees(mod("blender.joints").get_value(J(name)))


def worked():
    L = mod("blender.loops")
    return [j.name for j in S().joints if L.is_worked(j)]


def errors():
    bpy.context.view_layer.update()
    return mod("blender.loops_examples").test_lift_errors(bpy.context.scene)


def pin(q, n):
    r = Vector((q.x - FOOT.x, 0, q.z - FOOT.z))
    return abs(r.length - .022) < 1e-3 and abs(n.y) < .1


def slot(q, n):
    return n.z > .99 and abs(q.z - .228) < 1e-3


def start(idname):
    with override():
        group, name = idname.split(".")
        return getattr(getattr(bpy.ops, group), name)("INVOKE_DEFAULT")


STEPS = []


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
    log("import", res, S().last_message)
    return 1.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    mod("blender.workspaces").use_all(sc)
    prefs = mod("blender.prefs").get()
    if prefs is not None:
        prefs.knows_ctrl_click = False          # the hint line above the sections stands there: FIELD counts on it (task
                                                # 1000g: the panel test before it in one piece had used the hint up)
    mod("blender.loops_examples").set_up_test_lift(sc)
    L = mod("blender.loops")
    L.remove(sc, sc.fresing.loops.find("Push rod"))
    L.remove(sc, sc.fresing.loops.find("Foot in its slot"))
    ui()[1].spaces.active.shading.type = "SOLID"
    mod("blender.panels").open_to("FRESING_PT_loops")
    with override():
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.ed.undo_push(message="Ready to click")
    view(25, 0)
    return 1.5


@step
def s_hold():
    check("before: the head's slot alone, one joint worked out", len(S().loops) == 1 and len(worked()) == 1, str(worked()))
    r = start("fresing.loop_hold")
    check("the button waits for two clicks", r == {"RUNNING_MODAL"}, r)
    p = seen("ARM B", pin)
    check("the pin is in view", p is not None)
    click(*(p or (0, 0)))
    return 1.0


@step
def s_esc():
    shot("01_first_click")
    key("ESC")
    return 1.0


@step
def s_again():
    check("Esc after one click: nothing is made", len(S().loops) == 1)
    start("fresing.loop_hold")
    click(*(seen("ARM B", pin) or (0, 0)))
    return 1.0


@step
def s_slot():
    p = seen("BASE", slot)
    check("the slot is in view", p is not None)
    click(*(p or (0, 0)))
    return 1.0


@step
def s_held():
    if ui_wait.more("the slot holds the pin", lambda: len(S().loops) == 2):
        return "again"
    check("two clicks: the pin slides in its slot", S().loops[-1].kind == "SLOT" and len(worked()) == 2, S().last_message)
    op("fresing.loop_rod", rod="Push rod")
    check("the rod closes the ring: only the lever stays mine", len(S().loops) == 3 and len(worked()) == 3
          and "Lever" not in worked(), S().last_message)
    return 1.0


FIELD = (170, 996)                     # the Lever's value in the panel: px from the side panel's left and top edge (a new title row
                                       # above it in 4 Motion moves it 37 px down: task 0857e)


def field():
    win, area, region, sb = ui()
    return sb.x + FIELD[0], sb.y + sb.height - FIELD[1]


@step
def s_press():
    mod("blender.prefs").get().knows_ctrl_click = False      # (its hint is above the field: a test before this one may have ended it)
    redraw()
    return 1.0


@step
def s_drag():
    win = bpy.context.window_manager.windows[0]
    x, y = field()
    shot("02_before_the_drag")
    log("field", x, y, "sidebar", [(r.x, r.y, r.width, r.height) for r in [ui()[3]]])
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    for k in range(1, 9):
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 5 * k, y=y)
    return 1.0


@step
def s_dragging():
    STATE["held"] = value("Lever"), value("Arm A")           # (read as they stand: this test asks for no update of its own)
    win = bpy.context.window_manager.windows[0]
    x, y = field()
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x + 40, y=y)
    check("a drag on the lever's value moves the ring while the button is down",
          abs(STATE["held"][0]) > 1 and abs(STATE["held"][1]) > .5, str(STATE["held"]))
    return 1.0


@step
def s_moved():
    if ui_wait.more("the ring follows", lambda: errors()["worst"] < 0.01):
        return "again"
    e = errors()
    check("the lever moves arms and platform, the ring stays closed", e["worst"] < 0.01 and abs(value("Arm A")) > .5, str(e))
    op("fresing.loop_whose", joint="Arm A", mine=True)
    check("I take arm A: the lever is worked out instead", "Lever" in worked() and "Arm A" not in worked(), S().last_message)
    shot("03_whose")
    return 0.5


@step
def s_undo():
    key("Z", ctrl=True)
    return 1.0


@step
def s_undone():
    if ui_wait.more("whose is undone", lambda: "Arm A" in worked()):
        return "again"
    check("Ctrl+Z: the lever is mine again, the ring closed", "Lever" not in worked() and errors()["worst"] < 0.01)
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_redone():
    if ui_wait.more("whose is done again", lambda: "Lever" in worked()):
        return "again"
    check("Shift+Ctrl+Z: it is worked out again", "Lever" in worked() and errors()["worst"] < 0.01)
    mod("blender.panels").open_to("FRESING_PT_loops")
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
