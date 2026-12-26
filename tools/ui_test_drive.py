"""Real-app test, task 0846c: a path drawn and changed with the mouse.

The tool trolley on the invented terrain (test crane beside it), seen from above:

* "Draw a path…" from the side panel: clicks along the ground, Backspace, Enter -> a drive that starts where the trolley
  stands; its panel is open; Esc draws nothing;
* no button first: press on a point and drag it (one Ctrl+Z puts it back), press on the line for a new point, X takes it away;
* a speed dot: the wheel over it changes its speed and not the zoom, one undo step for all notches; off the line the wheel zooms;
* a stop from the right-click menu's button; Add to animation, Build: the trolley is at the end of its path at the last frame;
* the Client view shows no line and takes no press.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_drive.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_drive)."""

META = {
    "key": "drive",
    "checks": 24,
    "run": "app",
    "about": ("Real app: Drive along a path – draw it with clicks, drag a point, a new point on the line, X, the wheel on a "
              "speed dot, a stop, one Ctrl+Z per edit, the Drive step built; the Client view (ui_test_drive.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_drive"))
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_drive.log"), "w", encoding="utf-8")
RESULTS = []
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


def scene():
    return bpy.context.scene


def DR():
    return mod("blender.drive")


def V():
    return mod("blender.drive_view")


def item():
    return DR().active(scene())


def points():
    return [tuple(round(float(c), 3) for c in p) for q in DR().read(item()).pieces for p in q.points]


def root():
    return mod("blender.build").model_roots(scene())[0]


def at(ob):
    return tuple(ob.matrix_world.translation)


def far(a, b):
    return math.dist(a, b)


def ev(t, value, xy, **kw):
    win = view()[0]
    kw = {k: int(v) if k == "x" or k == "y" else v for k, v in kw.items()}
    win.event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", xy=None, **kw):
    xy = xy or S["xy"]
    if char:
        ev(t, "PRESS", xy, unicode=char, **kw)
    else:
        ev(t, "PRESS", xy, **kw)
    ev(t, "RELEASE", xy, **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def px(p):
    """The window pixel of a world point."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _w, _a, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0] if obs else None


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def path(a, b, n=8):
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]


GUIDE = bool(os.environ.get("DRIVE_GUIDE"))       # =1: 2_hover.png is the guide's docs/img/view_drive.png (cropped)
STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready):
    return ui_wait.more(what, ready)


def ground(x, y):
    t = mod("blender.maker_terrain").current(scene())
    return x, y, float(t.height([x], [y])[0])


def click(xy):
    move(xy)
    ev("LEFTMOUSE", "PRESS", xy)
    ev("LEFTMOUSE", "RELEASE", xy)


def the_line():
    return next(ln for _s, ln in V().lines(bpy.context) if ln.active)


def dot_px(what, k, piece=0):
    return px(next(d for d in the_line().dots if d.id == (what, piece, k)).at)


def hover():
    got = V().STATE["hover"]
    return got[2].id if got is not None and got[2] is not None else ("line",) if got is not None else None


def undo():
    key("ESC")
    key("Z", "z", ctrl=True)


WAY = [(-13.0, -10.0), (-18.0, -17.0), (-22.0, -25.0)]


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, _area, region = view()
    S["xy"] = (region.x + 300, region.y + 300)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_setup():
    ev("ESC", "RELEASE", S["xy"])
    with override():
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    return 2.0


@step
def s_scene():
    sc = scene()
    if not sc.fresing.model_count:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    mod("blender.maker_terrain").set_up_test(sc)
    mod("blender.panels").open_to("FRESING_PT_drive")
    return 1.5


@step
def s_view():
    from mathutils import Euler
    sc = scene()
    t = mod("blender.surroundings").add_prop(sc, "TOOL_TROLLEY")
    t.location = ground(-7.0, -9.0)
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = (-14.0, -17.0, 0.5)
    r3.view_rotation = Euler((math.radians(42), 0.0, math.radians(-25))).to_quaternion()
    r3.view_distance = 34.0
    if GUIDE:
        r3.view_location, r3.view_distance = (-15.5, -17.5, 0.5), 24.0
    select(t)
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    return 1.5


@step
def s_draw():
    win, area, _r = view()
    side = next(r for r in area.regions if r.type == "UI")
    move(px(ground(-9.0, -9.0)))
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        log("button", bpy.ops.fresing.drive_draw("INVOKE_DEFAULT", True))
    return 0.4


@step
def s_draw_1():
    if later("the drawing tool runs", lambda: V().STATE["tool"] is not None):
        return "again"
    check("Draw a path… runs in the view", V().STATE["tool"] is not None)
    click(px(ground(*WAY[0])))
    return 0.4


@step
def s_draw_2():
    click(px(ground(-10.0, -20.0)))                                 # a wrong one …
    return 0.4


@step
def s_draw_back():
    check("a click is a place on the ground", len(V().STATE["tool"].clicks) == 2, str(V().STATE["tool"].clicks))
    key("BACK_SPACE")                                               # … taken back
    return 0.3


@step
def s_draw_3():
    check("Backspace takes the last one back", len(V().STATE["tool"].clicks) == 1)
    click(px(ground(*WAY[1])))
    return 0.4


@step
def s_draw_4():
    click(px(ground(*WAY[2])))
    return 0.4


@step
def s_draw_look():
    move(px(ground(-27.0, -26.0)))
    return 0.5


@step
def s_draw_end():
    grab("1_drawing.png")
    check("the box beside the mouse says how far", " m" in " ".join(V().beside(bpy.context)), str(V().beside(bpy.context)))
    key("RET")
    return 0.8


@step
def s_drawn():
    it = item()
    P = points() if it is not None else []
    check("Enter: a drive with the four places, from where it stands", len(P) == 4 and math.dist(P[0], (-7.0, -9.0)) < 0.6
          and all(math.dist(p, q) < 0.35 for p, q in zip(P[1:], WAY)), str(P))
    check("the tool has ended", V().STATE["tool"] is None)
    S["P"] = P
    move(dot_px("point", 1))
    return 0.6


@step
def s_hover():
    if later("the point under the mouse is seen", lambda: hover() == ("point", 0, 1)):
        return "again"
    check("the mouse over a point sees it, no button first", hover() == ("point", 0, 1), str(hover()))
    grab("2_hover.png")
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["todo"] = path(S["xy"], px(ground(-12.0, -13.0)))
    return 0.15


@step
def s_drag():
    if S["todo"]:
        move(S["todo"].pop(0))
        return "again"
    return 0.3


@step
def s_dragging():
    h = V().STATE["hold"]
    check("it is held", h is not None and h.changed)
    check("nothing is written while it is held", points() == S["P"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.6


@step
def s_dragged():
    P = points()
    check("let go: the point lies there", math.dist(P[1], (-12.0, -13.0)) < 0.35 and P[0] == S["P"][0], str(P[1]))
    undo()
    return 0.8


@step
def s_drag_undone():
    check("one Ctrl+Z puts it back", item() is not None and points() == S["P"], str(points()))
    ln = the_line()
    row = [i for i in range(len(ln.way)) if 2.3 < ln.place[i] < 2.7][0]
    S["on"] = px(ln.way[row])
    move(S["on"])
    return 0.5


@step
def s_on_line():
    if later("the line under the mouse is seen", lambda: hover() == ("line",)):
        return "again"
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["todo"] = path(S["xy"], (S["xy"][0] + 70, S["xy"][1] + 15))
    return 0.15


@step
def s_on_line_drag():
    if S["todo"]:
        move(S["todo"].pop(0))
        return "again"
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.6


@step
def s_added():
    check("a press on the line: a new point, dragged on", len(points()) == 5, str(points()))
    move(dot_px("point", 3))
    return 0.5


@step
def s_delete():
    if later("the new point under the mouse is seen", lambda: hover() == ("point", 0, 3)):
        return "again"
    key("X", "x")
    return 0.6


@step
def s_deleted():
    check("X takes it away, and nothing else", points() == S["P"] and len(DR().items(scene())) == 1
          and scene().fresing.model_count == 1, str(points()))
    ln = the_line()
    row = [i for i in range(len(ln.way)) if 1.4 < ln.place[i] < 1.6][0]
    move(px(ln.way[row]))
    return 0.5


@step
def s_speed():
    if later("the line is seen again", lambda: hover() == ("line",)):
        return "again"
    key("RIGHTMOUSE")
    return 0.5


@step
def s_speed_menu():
    check("a right click on the line opens its own menu", V().STATE["menu"] is not None)
    grab("3_menu.png")
    S["menu"] = V().STATE["menu"]
    key("ESC")
    return 0.4


@step
def s_speed_dot():
    V().STATE["menu"] = S["menu"]
    with override():
        bpy.ops.fresing.drive_here("EXEC_DEFAULT", True, what="SPEED")
    return 0.5


@step
def s_wheel():
    keys = DR().read(item()).pieces[0].speed_keys
    check("Speed dot here", keys is not None and len(keys) == 1)
    S["v"] = float(keys[0, 1])
    move((S["xy"][0] + 60, S["xy"][1]))
    move(dot_px("speed", 0))
    return 0.5


@step
def s_wheel_turn():
    if later("the speed dot is seen", lambda: hover() == ("speed", 0, 0)):
        return "again"
    S["zoom"] = view()[2].data.view_distance
    for _ in range(3):
        ev("WHEELUPMOUSE", "PRESS", S["xy"])
    return 0.4


@step
def s_wheel_shown():
    grab("4_wheel.png")
    if later("the wheel's value is kept", lambda: V().STATE["hold"] is None):
        return "again"
    v = float(DR().read(item()).pieces[0].speed_keys[0, 1])
    check("three notches: 3 km/h more", abs((v - S["v"]) * 3.6 - 3.0) < 0.35, f"{S['v'] * 3.6:.2f} -> {v * 3.6:.2f} km/h")
    check("… and the view did not zoom", abs(view()[2].data.view_distance - S["zoom"]) < 1e-6)
    undo()
    return 0.8


@step
def s_wheel_undone():
    v = float(DR().read(item()).pieces[0].speed_keys[0, 1])
    check("one Ctrl+Z takes the three back", abs(v - S["v"]) < 1e-6, f"{v * 3.6:.2f} km/h")
    move(px(ground(-7.0, -20.0)))
    return 0.4


@step
def s_wheel_off():
    ev("WHEELUPMOUSE", "PRESS", S["xy"])
    return 0.5


@step
def s_wheel_zooms():
    check("off the line the wheel zooms", abs(view()[2].data.view_distance - S["zoom"]) > 0.01)
    view()[2].data.view_distance = S["zoom"]
    return 0.5


@step
def s_to_stop():                                                    # (the view has drawn itself with its zoom back)
    move(dot_px("point", 1))
    return 0.6


@step
def s_stop():
    if later("the point is seen", lambda: hover() == ("point", 0, 1)):
        return "again"
    V().STATE["menu"] = V().STATE["hover"]
    with override():
        bpy.ops.fresing.drive_here("EXEC_DEFAULT", True, what="STOP")
        bpy.ops.fresing.drive_add_step("EXEC_DEFAULT", True)
        bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    return 1.5


@step
def s_built():
    import numpy as np
    sc = scene()
    it = item()
    a = mod("blender.animation").active(sc)
    b = a.blocks[-1]
    check("a stop of 2 s", any(d.kind == "stop" for d in the_line().dots))
    check("the Drive step is as long as the drive", b.kind == "DRIVE" and abs(b.duration - DR().track_of(sc, it).seconds) < 0.1,
          f"{b.duration:.2f} s")
    A = mod("blender.animation")
    sc.frame_set(A.frame_of(a, b.start + b.duration))
    ob = it.thing
    G = np.array(ob.matrix_world) @ np.linalg.inv(DR().standing(it, np.array(ob.matrix_world)))
    check("at the end it stands at the end of its path", math.dist(G[:2, 3], S["P"][-1]) < 0.05, str(G[:3, 3]))
    return 0.6


@step
def s_built_look():
    grab("5_built.png")
    check("everything was drawn", not V().STATS, str(V().STATS))
    move(dot_px("point", 1))
    return 0.3


@step
def s_lock():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 0.8


@step
def s_locked():
    move((S["xy"][0] + 1, S["xy"][1]))
    return 0.4


@step
def s_client():
    check("the Client view takes hold of nothing", V().STATE["hover"] is None and not bpy.ops.fresing.path_grab.poll()
          and not bpy.ops.fresing.drive_draw.poll())
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 0.8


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
    if r == "again":
        return 0.08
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
