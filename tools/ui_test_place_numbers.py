"""Real-app test, task 0852o: a crane placed with the numbers beside the mouse, and the set-down point picked with them
and the crane's reach on the ground – beside a made-up model of 11,500 parts, with the time of a mouse move measured.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/pn xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_place_numbers.py
"""

META = {
    "key": "placenumbers",
    "checks": 13,
    "run": "app",
    "about": ("Real app: a crane placed at a wanted crane use with radius, capacity and use beside the mouse, the "
              "set-down point picked with the reach on the ground, beside 11,500 parts; 'Pick a crane first' under "
              "the button (task 0852o, ui_test_place_numbers.py)"),
}

import importlib
import math
import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_place_numbers"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_place_numbers.log"), "w")
RESULTS = []
S = {}
STEPS = []
TIMES = {"mouse": [], "tick": [], "ring": []}
LOAD_AT = (6.0, 0.0, 0.0)


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402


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


def L():
    return mod("blender.lifting")


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    sidebar = next(r for r in area.regions if r.type == "UI")
    return win, area, region, sidebar


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def can(idname) -> bool:
    group, name = idname.split(".")
    with override():
        return bool(getattr(getattr(bpy.ops, group), name).poll())


def op(idname, **kw):
    group, name = idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), name)("EXEC_DEFAULT", True, **kw)


def invoke(idname, **kw):
    group, name = idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), name)("INVOKE_DEFAULT", True, **kw)


def item(name):
    return os.path.join(mod("core.lifting_library").BUILTIN_DIR, name)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def view(location, distance, turn=35.0, tilt=62.0):
    _win, area, _region, _sb = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = (Quaternion((0, 0, 1), math.radians(-turn)) @ Quaternion((1, 0, 0), math.radians(tilt)))
    r3d.view_location = Vector(location)
    r3d.view_distance = distance
    area.spaces.active.clip_end = 2000.0
    redraw()


def pixel_of(world):
    """The window pixel of a world point (the 3D view's region)."""
    _win, _area, region, _sb = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(world))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def shot(name):
    with override():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)    # the frame with what was just set
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def move_to(px):
    bpy.context.window_manager.windows[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=px[0], y=px[1])


def press(type_, px):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type=type_, value="PRESS", x=px[0], y=px[1])
    win.event_simulate(type=type_, value="RELEASE", x=px[0], y=px[1])


def shown():
    return mod("blender.lift_readout").SHOWN


def line():
    return " · ".join(t for t, _s in shown()["words"])


def timed():
    """Time what a mouse move does for the numbers, and what the timer does."""
    R = mod("blender.lift_readout").Readout
    for name, key in (("_ring", "ring"), ("move", "mouse"), ("stands", "mouse"), ("look", "mouse"), ("tick", "tick")):
        was = getattr(R, name)

        def wrap(self, *a, _was=was, _key=key, **k):
            worked = _key != "tick" or self.asked is not None
            t0 = time.perf_counter()
            try:
                return _was(self, *a, **k)
            finally:
                if worked:
                    TIMES[_key].append(time.perf_counter() - t0)
        setattr(R, name, wrap)


def step(fn):
    STEPS.append(fn)
    return fn


def settled(what):
    """True while the numbers asked for are not on the screen yet."""
    return ui_wait.more(what, lambda: bool(shown()["words"]))


@step
def s_splash():
    press("ESC", (700, 500))                             # the splash (its own step, CLAUDE.md 8)
    return 1.0


@step
def s_none_picked():
    sc = bpy.context.scene
    mod("blender.workspaces").use_all(sc)
    mod("blender.panels").open_to("FRESING_PT_lifting")
    L().plan(sc).pick = ""
    try:
        invoke("fresing.lifting_place")
    except RuntimeError:
        pass                                             # the warning, raised to a script
    said = L().said(sc, "main")
    check("Place a crane… with none picked says so under the button", said.startswith("Pick a crane first"), said)
    return 0.5


@step
def s_model():
    sc = bpy.context.scene
    D = mod("pccheck.lift_drag")
    D.make_beside(sc, placed=11500, unique=159, centre=(6.0, 22.0, 0.0))
    sc.cursor.location = (LOAD_AT[0], LOAD_AT[1], 0.75)
    op("fresing.lifting_box", size=(3.0, 2.0, 1.5), mass=4.0)
    op("fresing.lifting_pick", path=item("AT-40"))
    check("picking a crane takes the line away", L().said(sc, "main") == "")
    view((4.0, 0.0, 0.0), 45.0, turn=0.0, tilt=0.0)
    timed()
    log(f"{len(sc.objects)} objects")
    S["res"] = invoke("fresing.lifting_place")
    return 1.0


@step
def s_follow():
    sc = bpy.context.scene
    if not sc.fresing.lifting.cranes:
        move_to(pixel_of((-4.0, 0.0, 0.0)))
        return "again"
    move_to(pixel_of((-4.0, 0.0, 0.0)))
    if settled("numbers beside the mouse"):
        return "again"
    spot = shown()["spot"]
    check("while the crane is placed: radius, capacity and use beside the mouse",
          spot is not None and spot.use is not None and "Radius" in line() and "capacity" in line() and "use" in line(),
          line())
    S["try"] = [6.0, 30.0, 0]                            # nearest and furthest distance from the load, tries
    return 0.3


def _at(d):
    return pixel_of((LOAD_AT[0] - d, LOAD_AT[1], 0.0))


@step
def s_wanted_use():
    """Halve the way until the use beside the mouse is near 60 %."""
    lo, hi, n = S["try"]
    spot = shown()["spot"]
    mid = 0.5 * (lo + hi)
    if n and (spot is None or abs((spot.radius or 0.0) - S["d"]) > 0.3):
        move_to(_at(S["d"]))
        S["try"][2] = n + 1
        if n < 60:
            return "again"
    if n:
        if spot is not None and spot.use is not None and abs(spot.use - 0.6) < 0.03:
            check("a crane placed at a wanted use: the mouse moved until it read about 60 %", True, line())
            return 0.3
        if spot is None or spot.use is None or spot.use > 0.6:
            hi = S["d"]
        else:
            lo = S["d"]
        mid = 0.5 * (lo + hi)
    if hi - lo < 0.15:
        check("a crane placed at a wanted use: the mouse moved until it read about 60 %", False, line())
        return 0.3
    S["d"] = mid
    S["try"] = [lo, hi, 1]
    move_to(_at(mid))
    return "again"


@step
def s_colour_and_far():
    spot = shown()["spot"]
    S["shown"] = spot
    check("the use is green within the plan's limit", spot is not None and spot.status == mod("core.lifting").OK,
          f"{spot.status if spot else None}")
    shot("placing")
    S["px"] = _at(S["d"])
    press("LEFTMOUSE", S["px"])
    return 1.0


@step
def s_placed():
    sc = bpy.context.scene
    c = sc.fresing.lifting.cranes[0]
    check("the click puts it down and the numbers go", not shown()["words"] and c.root is not None)
    op("fresing.lifting_pose", pose="Set up")
    op("fresing.lifting_hook_above")
    ro = L().readout(sc, c, L().active_load(sc))
    a, b = S["shown"].use, getattr(ro, "use", None)
    check("the panel's crane use after Above the load is the one shown while placing",
          b is not None and abs(a - b) < 0.015, f"beside the mouse {a:.3f}, panel {b}")
    box = L().active_load(sc).box
    for x, y in ((-1.4, -0.9), (1.4, -0.9), (1.4, 0.9), (-1.4, 0.9)):
        op("fresing.lifting_point_add", part=box.name, point=(LOAD_AT[0] + x, LOAD_AT[1] + y, 1.5))
    op("fresing.lifting_hang")
    invoke("fresing.lifting_set_down_point")
    move_to(pixel_of((2.0, -6.0, 0.0)))
    return 0.7


@step
def s_set_down():
    move_to(pixel_of((2.0, -6.0, 0.0)))
    if settled("numbers at the set-down point"):
        return "again"
    spot = shown()["spot"]
    check("while the set-down point is picked: radius, capacity and use", spot is not None and spot.use is not None,
          line())
    check("the crane's reach is a circle on the ground", bool(shown()["ring"]) and (shown()["reach"] or 0) > 8.0,
          f"reach {shown()['reach']}")
    shot("set_down")
    c = bpy.context.scene.fresing.lifting.cranes[0]
    S["centre"] = tuple(c.root.matrix_world.translation)
    far = shown()["reach"] + 4.0
    view((S["centre"][0], S["centre"][1], 0.0), 2.6 * far, turn=0.0, tilt=0.0)
    S["far"] = (S["centre"][0], S["centre"][1] - far, 0.0)
    return 0.7


@step
def s_outside():
    move_to(pixel_of(S["far"]))
    if ui_wait.more("out of reach outside the circle", lambda: "out of reach" in line()):
        return "again"
    check("outside the circle: out of reach", "out of reach" in line(), line())
    shot("out_of_reach")
    press("ESC", pixel_of(S["far"]))
    return 0.7


@step
def s_gone():
    mod_ = mod("blender.lift_readout")
    check("Esc takes the numbers and the circle away", not shown()["words"] and not shown()["ring"]
          and not mod_._HANDLES)
    worst = 1000.0 * max(TIMES["mouse"])
    mean = 1000.0 * sum(TIMES["mouse"]) / len(TIMES["mouse"])
    check("a mouse move costs at most 5 ms for the numbers, beside 11,500 parts", worst <= 5.0,
          f"{len(TIMES['mouse'])} moves, mean {mean:.2f} ms, worst {worst:.2f} ms")
    ticks = sorted(TIMES["tick"])
    log(f"the timer's solve: {len(ticks)} of them, median {1000 * ticks[len(ticks) // 2]:.1f} ms, "
        f"worst {1000 * ticks[-1]:.1f} ms")
    log(f"the reach circle, once at the click of Set-down point: {1000 * max(TIMES['ring']):.0f} ms")
    check("the numbers were worked out on the timer", len(ticks) > 3)
    return 0.5


@step
def s_finish():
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
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.25                              # a step that runs again: a redraw 0.25 s later (an orbit, a hover)
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
