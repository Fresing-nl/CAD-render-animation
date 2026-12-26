"""Real-app test, task 0797: Drag over the ground with the mouse.

The test crane and the tool trolley on the invented terrain (a hill, a dug level place), seen from above:

* the whole crane selected, a press on it and a drag: it follows the mouse, the box beside the mouse says what it stands
  on; let go: it stands on the terrain, its locks unchanged, one Ctrl+Z puts it back;
* the same press and drag on empty ground, and on a part of the locked crane selected on its own: nothing moves (the
  box select, as before); a click still selects;
* while it is held: R turns it 15 degrees, the wheel zooms the view and the drag goes on, Esc puts it back; Ctrl+Z puts
  it back too and undoes nothing else;
* the button's way (Place, right-click): it comes to the mouse, "6" and Enter = exactly 6 m, one undo step;
* the trolley: moves for real while the mouse moves, leans with the hill, "L" stands it upright;
* the Client view refuses.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_ground_drag.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_ground_drag)."""

META = {
    "key": "grounddrag",
    "checks": 27,
    "run": "app",
    "about": ("Real app: Drag over the ground – press on the selected crane and drag it over the terrain, let go, one "
              "Ctrl+Z; empty ground and a single locked part stay the box select; R, the wheel, Esc and Ctrl+Z while it "
              "is held; the button with a typed distance; the trolley leans with the hill (ui_test_ground_drag.py)"),
}

import importlib
import math
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_ground_drag"))
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_ground_drag.log"), "w", encoding="utf-8")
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


def D():
    return mod("blender.ground_drag")


def op():
    return mod("blender.ops_ground_drag").RUNNING["op"]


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


def _shows(dg, region, c, ob) -> bool:
    from bpy_extras import view3d_utils
    o = view3d_utils.region_2d_to_origin_3d(region, region.data, c)
    d = view3d_utils.region_2d_to_vector_3d(region, region.data, c)
    hit, _p, _n, _i, what, _m = scene().ray_cast(dg, o, d)
    return bool(hit and what is not None and what.name == ob.name)


def spot(name):
    """A pixel that shows the part ``name`` (its faces, nearest to the middle of the part)."""
    from bpy_extras import view3d_utils
    _w, _a, region = view()
    dg = bpy.context.evaluated_depsgraph_get()
    obs = [o for o in scene().objects if o.get("fr_name") == name or o.name == name]
    for ob in obs:
        m = ob.matrix_world
        pts = [m @ p.center for p in ob.data.polygons][:4000:7] if ob.type == "MESH" else []
        for p in pts:
            co = view3d_utils.location_3d_to_region_2d(region, region.data, p)
            if co is None or not (60 < co.x < region.width - 60 and 60 < co.y < region.height - 60):
                continue
            c = (int(co.x), int(co.y))
            if all(_shows(dg, region, (c[0] + a, c[1] + b), ob) for a, b in ((0, 0), (4, 0), (-4, 0), (0, 4), (0, -4))):
                return region.x + c[0], region.y + c[1]
    raise RuntimeError(f"no pixel shows {name}")


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0] if obs else None


def machine():
    """The whole machine as a click on level Model selects it."""
    r = root()
    return [r] + list(mod("blender.logic").cached_tree(scene()).descendants(r))


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def path(a, b, n=8):
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]


GUIDE = bool(os.environ.get("GROUND_GUIDE"))      # =1: 1_crane_held.png is the guide's docs/img/view_ground_drag.png
STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def drag_steps(tag, start, to, then=None):
    """Press at ``start()``, move to ``to(start pixel)`` in 8 moves (one per timer step), then ``then``."""
    def press():
        S["xy"] = start()
        key("ESC")                     # (a simulated drag has the last KEY's modifiers: Ctrl+Z before it made it a
        move(S["xy"])                  #  Ctrl+drag, task 0600 – a real hand has let go of Ctrl)
        D().STATS["here"] = "no drag came"
        ev("LEFTMOUSE", "PRESS", S["xy"])
        S["todo"] = path(S["xy"], to(S["xy"]))
        return 0.15
    press.__name__ = tag + "_press"
    STEPS.append(press)

    def go():
        if S["todo"]:
            move(S["todo"].pop(0))
            return "again"
        return 0.3
    go.__name__ = tag + "_moves"
    STEPS.append(go)
    if then is not None:
        then.__name__ = tag + "_then"
        STEPS.append(then)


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
    return 1.5


@step
def s_view():
    from mathutils import Euler
    sc = scene()
    S["trolley"] = mod("blender.surroundings").add_prop(sc, "TOOL_TROLLEY")
    S["trolley"].matrix_world.translation = (4.0, -4.0, 0.0)
    _w, area, region = view()
    r3 = region.data
    r3.view_perspective = "PERSP"
    r3.view_location = (12.0, 4.0, 1.0)
    r3.view_rotation = Euler((math.radians(48), 0.0, math.radians(-20))).to_quaternion()
    r3.view_distance = 45.0
    if GUIDE:                                                      # the guide's picture: the hillside, near by
        r3.view_location = (-17.0, -20.0, 0.5)
        r3.view_rotation = Euler((math.radians(72), 0.0, math.radians(-62))).to_quaternion()
        r3.view_distance = 27.0
    select(*machine())
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    S["start"] = at(root())
    S["locks"] = {o.name: (tuple(o.lock_location), tuple(o.lock_rotation)) for o in machine()}
    return 1.5


def s_mid():
    o = op()
    check("a press on the selected crane and a drag takes hold of it", o is not None and o.here)
    if o is None:
        return 0.2
    check("the box beside the mouse says how far and what it stands on",
          len(o.shown) >= 2 and "the terrain" in o.shown[1], " | ".join(o.shown))
    check("nothing in the project has changed yet, or it is only shown there",
          "fr_ground" not in root())
    S["steps"] = [1000 * t for t in o.drag.times]
    if GUIDE and o.drag.mode != "FOLLOW":
        key("L", "l")
        return "again"
    if GUIDE and S.setdefault("drawn", 0) < 8:                     # (the view draws once more)
        S["drawn"] += 1
        return "again"
    grab("1_crane_held.png")
    return 0.3


drag_steps("crane", lambda: spot("BOOM"),
           lambda p: px((-25.5, -25.5, 1.5)) if GUIDE else (p[0] + 260, p[1] + 60), s_mid)


@step
def s_let_go():
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.8


@step
def s_stands():
    r = root()
    check("let go: the drag has ended", op() is None)
    check("the crane stands somewhere else", far(at(r), S["start"]) > 2.0, f"{far(at(r), S['start']):.2f} m")
    check("its locks are as they were",
          {o.name: (tuple(o.lock_location), tuple(o.lock_rotation)) for o in machine()} == S["locks"])
    d = D().stored(r)
    t = mod("blender.maker_terrain").current(scene())
    off = max(abs(float(t.height([p[0]], [p[1]])[0]) - p[2]) for p in d["at"])
    check("its feet are on the terrain", off < 0.002, f"{1000 * off:.2f} mm")
    check("the message says where", "On the terrain" in scene().fresing.last_message, scene().fresing.last_message)
    st = sorted(S["steps"])
    log(f"METRIC ground_step_ms {st[len(st) // 2]:.2f} worst {st[-1]:.2f}")
    if D().STATS.get("draw_error"):
        log("DRAW ERROR", D().STATS["draw_error"])
    check("the outline and the box were drawn", not D().STATS.get("draw_error"), D().STATS.get("draw_error", ""))
    S["placed"] = at(r)
    grab("2_crane_down.png")
    key("Z", "z", ctrl=True)
    return 1.0


@step
def s_undone():
    check("one Ctrl+Z puts it back", far(at(root()), S["start"]) < 1e-4 and D().KEY not in root(),
          f"{far(at(root()), S['start']):.4f} m")
    select(*machine())
    return 0.5


def s_empty():
    why = D().STATS.get("here", "")
    check("a drag from empty ground takes nothing", op() is None and why.startswith("pressed on"), why)
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.6


drag_steps("empty", lambda: px((14.0, -8.0, 0.0)), lambda p: (p[0] + 90, p[1] + 40), s_empty)


@step
def s_one_part():
    check("… and moves nothing", far(at(root()), S["start"]) < 1e-6)
    part = next(o for o in scene().objects if o.get("fr_name") == "BOOM")
    select(part)
    return 0.5


def s_part():
    why = D().STATS.get("here", "")
    check("a part of the locked crane selected on its own: no drag", op() is None and "locked" in why, why)
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.6


drag_steps("part", lambda: spot("BOOM"), lambda p: (p[0] + 90, p[1] + 40), s_part)


@step
def s_click():
    check("… and nothing moved", far(at(root()), S["start"]) < 1e-6)
    select()
    S["xy"] = spot("BOOM")
    move(S["xy"])
    key("LEFTMOUSE")
    return 0.8


@step
def s_clicked():
    check("a click still selects", len(bpy.context.selected_objects) > 0, str(len(bpy.context.selected_objects)))
    select(*machine())
    return 0.5


def s_keys():
    o = op()
    check("held again", o is not None)
    if o is None:
        return 0.2
    S["zoom"] = view()[2].data.view_distance
    key("R", "r")
    ev("WHEELUPMOUSE", "PRESS", S["xy"])
    return 0.6


drag_steps("again", lambda: spot("BOOM"), lambda p: (p[0] + 120, p[1] + 20), s_keys)


@step
def s_turned():
    o = op()
    check("R turned it 15 degrees", o is not None and abs(o.drag.turn - 15.0) < 1e-6, str(o and o.drag.turn))
    z = view()[2].data.view_distance
    check("the wheel zoomed the view and it is still held", o is not None and abs(z - S["zoom"]) > 0.01,
          f"{S['zoom']:.2f} -> {z:.2f}")
    key("ESC")
    return 0.6


@step
def s_back():
    check("Esc puts it back", op() is None and far(at(root()), S["start"]) < 1e-6)
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    view()[2].data.view_distance = 45.0
    select(*machine())
    return 0.6


def s_ctrl_z():
    S["had"] = op() is not None
    key("Z", "z", ctrl=True)
    return 0.8


drag_steps("undo", lambda: spot("BOOM"), lambda p: (p[0] + 120, p[1] + 20), s_ctrl_z)


@step
def s_ctrl_z_done():
    check("Ctrl+Z while it is held puts it back and ends the drag", S["had"] and op() is None
          and far(at(root()), S["start"]) < 1e-6 and scene().fresing.model_count == 1)
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    select(*machine())
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    return 0.6


@step
def s_button():
    win, area, _region = view()
    side = next(r for r in area.regions if r.type == "UI")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        r = bpy.ops.fresing.ground_drag("INVOKE_DEFAULT", True)
    log("button", r)
    move(px((14.0, 1.5, 0.0)))
    return 0.6


@step
def s_button_typed():
    o = op()
    check("the button: it comes to the mouse", o is not None and not o.here
          and math.hypot(o.drag.x - 14.0, o.drag.y - 1.5) < 0.6, f"{o and (o.drag.x, o.drag.y)}")
    key("SIX", "6")
    return 0.5


@step
def s_button_enter():
    key("RET")
    return 0.9


@step
def s_button_done():
    a, b = at(root()), S["start"]
    check("6 and Enter: exactly 6 m", op() is None and abs(math.hypot(a[0] - b[0], a[1] - b[1]) - 6.0) < 1e-4,
          f"{math.hypot(a[0] - b[0], a[1] - b[1]):.4f} m")
    key("Z", "z", ctrl=True)
    return 1.0


@step
def s_button_undone():
    check("one Ctrl+Z takes it back", far(at(root()), S["start"]) < 1e-4, f"{far(at(root()), S['start']):.4f} m")
    S["trolley"] = next(o for o in scene().objects if o.get("fr_prop"))
    select(S["trolley"])
    r3 = view()[2].data
    r3.view_location = (12.0, 6.0, 1.0)
    r3.view_distance = 30.0
    S["t0"] = at(S["trolley"])
    return 0.8


def s_trolley():
    o = op()
    t = next(o_ for o_ in scene().objects if o_.get("fr_prop"))
    check("the trolley moves for real while the mouse moves", o is not None and o.drag.real
          and far(at(t), S["t0"]) > 1.0, f"{far(at(t), S['t0']):.2f} m, {D().STATS.get('here', 'taken')}")
    grab("3_trolley_held.png")
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.8


drag_steps("trolley", lambda: spot(S["trolley"].name), lambda p: px((31.0, 14.0, 1.0)), s_trolley)


@step
def s_leans():
    t = next(o for o in scene().objects if o.get("fr_prop"))
    d = D().stored(t)
    check("on wheels: it leans with the hill", d.get("lean", 0) > 0.5, f"{d.get('lean')} - {scene().fresing.last_message}")
    with override():
        bpy.ops.fresing.ground_mode("EXEC_DEFAULT", True, mode="UPRIGHT")
    d = D().stored(t)
    check("Stay upright: one click stands it straight", "lean" not in d and d.get("mode") == "UPRIGHT")
    grab("4_trolley_upright.png")
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 0.8


@step
def s_client():
    check("the Client view refuses", not bpy.ops.fresing.ground_drag.poll() and D().what_moves(bpy.context)[0] == [])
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
