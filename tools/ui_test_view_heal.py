"""Real-app test, task 0747: the 3D view that went blank – the owner's sequence without a model.

A 30 x 15 m workshop made by Make a workshop, no model; the main 3D view in the workspace All functions (not Full
access), on the hall's front wall:

* the eye 0.4 mm in front of the wall (zoomed in onto it), then wheel ticks back out with the pointer on the wall until
  the eye is 500 m away: at every tick the view's matrix can be inverted, no Python error, and at 500 m the hall is in
  the picture and inside the clips (before task 0747 the first tick set the near clip to 0.01 mm, and 240 m out the
  view was blank and every tick raised "matrix does not have an inverse");
* a view broken on purpose (near clip 0.01 mm, 3 km out) is put right by ONE wheel tick – the clips, the quiet line;
* the page windows' empty place in the main window is put right by one wheel tick: the workshop shown whole;
* Home on a broken view puts it right too; Show the whole model without a model frames the workshop.

    xvfb-run -a -s "-screen 0 1600x1000x24" blender -p 0 0 1600 1000 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_view_heal.py
The log goes to $UITEST_OUT (default ~/fresing_ui_test_view_heal)."""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "viewheal",
    "checks": 13,
    "run": "app",
    "about": ("Real app: the 3D view that went blank (task 0747) – a workshop without a model, wheel ticks from its "
              "wall back out to 500 m: the view's matrix always invertible, no Python error, the hall seen; "
              "a view broken on purpose (near clip 0.01 mm, 3 km out) and the page windows' empty place are put right "
              "by one wheel tick, Home puts a broken view right, Show the whole model frames the workshop "
              "(ui_test_view_heal.py)"),
}

import importlib
import math
import os
import sys
import time
import traceback

import bpy
from mathutils import Euler, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_view_heal"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_view_heal.log"), "w", encoding="utf-8")
RESULTS = []
S = {"errors": []}
OUT_TO = 500.0                      # metres: the owner zoomed out to about this far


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


_hook = sys.excepthook


def _record(kind, value, tb):
    """Every Python error the app raises while the test runs (an operator's error box is printed through here)."""
    S["errors"].append(f"{kind.__name__}: {value}")
    _hook(kind, value, tb)


sys.excepthook = _record


def view():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def redraw():
    with override():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)


def eye():
    rv3d = view()[2].data
    return Vector(rv3d.view_location) + rv3d.view_rotation @ Vector((0.0, 0.0, rv3d.view_distance))


def invertible():
    rv3d = view()[2].data
    try:
        rv3d.perspective_matrix.inverted()
        return True
    except ValueError:
        return False


def hall_box():
    lo, hi = mod("blender.ui_header").made_surroundings_box(bpy.context.scene)
    return Vector(lo), Vector(hi)


def hall_seen():
    """(share of the view the hall's box takes, its nearest and farthest corner inside the clips)."""
    from bpy_extras import view3d_utils
    redraw()
    _w, area, region = view()
    lo, hi = hall_box()
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    pts = [view3d_utils.location_3d_to_region_2d(region, region.data, c) for c in corners]
    pts = [p for p in pts if p is not None]
    share = 0.0
    if pts:
        share = max((max(p.x for p in pts) - min(p.x for p in pts)) / region.width,
                    (max(p.y for p in pts) - min(p.y for p in pts)) / region.height)
    e = eye()
    dists = [(c - e).length for c in corners]
    sp = area.spaces.active
    inside = sp.clip_start < min(dists) and max(dists) < sp.clip_end
    return share, inside


def mouse_on_view():
    _w, _a, region = view()
    S["mouse"] = (int(region.x + region.width * 0.5 + 7), int(region.y + region.height * 0.5 - 5))
    view()[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=S["mouse"][0], y=S["mouse"][1])


def ev(t, v):
    x, y = S["mouse"]
    view()[0].event_simulate(type=t, value=v, x=x, y=y)


def wall_point():
    """Where a level line from the front meets the hall's front wall (task 0746 put the workshop round the origin)."""
    if "wall" not in S:
        sc = bpy.context.scene
        dg = bpy.context.evaluated_depsgraph_get()
        lo, hi = hall_box()
        for x in (lo.x + 3.0, hi.x - 3.0, (lo.x + hi.x) / 2.0 + 4.0):
            hit = sc.ray_cast(dg, Vector((x, lo.y - 50.0, 2.5)), Vector((0.0, 1.0, 0.0)))
            if hit[0] and abs(hit[2].y) > 0.9:
                S["wall"] = Vector(hit[1])
                break
        else:
            S["wall"] = Vector(((lo.x + hi.x) / 2.0, lo.y, 2.5))
        log(f"the front wall at {tuple(round(v, 3) for v in S['wall'])}")
    return S["wall"]


def at_the_wall(distance):
    """The main view level, looking at the hall's front wall from ``distance`` in front of it."""
    _w, _area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((math.radians(90), 0.0, 0.0)).to_quaternion()
    rv3d.view_location = wall_point()
    rv3d.view_distance = distance
    redraw()


def broken(near, distance):
    """A view broken on purpose: the near clip ``near``, ``distance`` from the hall, its matrix worked out at once."""
    _w, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((math.radians(80), 0.0, math.radians(20))).to_quaternion()
    lo, hi = hall_box()
    rv3d.view_location = (lo + hi) / 2.0
    rv3d.view_distance = distance
    area.spaces.active.clip_start = near
    area.spaces.active.clip_end = 10000.0
    rv3d.update()


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap      # put back at the end: Blender saves
    bpy.context.preferences.system.use_region_overlap = False             # changed preferences when it closes
    S["zoom"] = bpy.context.preferences.inputs.use_zoom_to_mouse
    bpy.context.preferences.inputs.use_zoom_to_mouse = True
    win, _area, region = view()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    return 0.4


@step
def s_esc2():
    win, _area, region = view()
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 0.8


@step
def s_workshop():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    f = bpy.context.window_manager.fresing_maker_simple
    f.width, f.depth, f.eaves, f.doors = 30.0, 15.0, 7.0, 1
    with override():
        r = bpy.ops.fresing.ws_make("EXEC_DEFAULT", True)
    check("A 30 x 15 m workshop is made, no model (its doors are no model)",
          r == {"FINISHED"} and not mod("blender.ui_header")._has_model(bpy.context.scene), str(r))
    check("Not Full access: Blender's keys are quiet", mod("blender.lock").keys_quiet())
    _w, _a, region = view()
    S["mouse"] = (region.x + region.width // 2, region.y + 8)    # the first click into a region only focuses it
    ev("LEFTMOUSE", "PRESS")
    ev("LEFTMOUSE", "RELEASE")
    return 0.5


@step
def s_at_wall():
    at_the_wall(0.0004)
    mouse_on_view()
    S.update(ticks=0, bad=[], errors=[], far=0.0)
    return 0.3


@step
def s_out():
    """Ticks back out until the eye is 500 m from the hall (at most 160)."""
    redraw()
    if not invertible():
        S["bad"].append(("out", S["ticks"]))
    S["far"] = (eye() - wall_point()).length
    if S["far"] >= OUT_TO or S["ticks"] >= 165:
        return 0.3
    S["ticks"] += 1
    ev("WHEELDOWNMOUSE", "PRESS")
    return "again"


@step
def s_out_check():
    _w, area, _r = view()
    check("Wheel ticks back out reach 500 m from the hall", S["far"] >= OUT_TO,
          f"{S['far']:.0f} m after {S['ticks']} ticks, near clip {area.spaces.active.clip_start:.4g} m")
    check("At every tick the view's matrix can be inverted", not S["bad"], str(S["bad"][:5]))
    check("No Python error on the way in and out", not S["errors"], "; ".join(S["errors"][:3]))
    share, inside = hall_seen()
    check("500 m out the hall is in the picture and inside the clips", share > 0.003 and inside,
          f"share {share:.4f}, inside the clips {inside}")
    return 0.2


@step
def s_break():
    broken(1e-5, 3000.0)
    check("A view 3 km out with a near clip of 0.01 mm cannot be inverted (the fault, made on purpose)",
          not invertible())
    S["heals"] = len(mod("blender.view_nav").heals())
    S["errors"] = []
    mouse_on_view()
    ev("WHEELUPMOUSE", "PRESS")
    return 0.4


@step
def s_break_check():
    vn = mod("blender.view_nav")
    redraw()
    did = vn.heals()[S["heals"]:]
    check("One wheel tick puts the clips right", did == ["clip"] and invertible() and not S["errors"],
          f"{did}, errors {S['errors'][:2]}")
    _w, area, _r = view()
    check("The near clip is no longer 0.01 mm", area.spaces.active.clip_start > 1e-3,
          f"{area.spaces.active.clip_start:.4g} m")
    return 0.2


@step
def s_far():
    _w, _area, region = view()
    rv3d = region.data
    rv3d.view_location = mod("blender.ops_setup").FAR
    rv3d.view_distance = 1.0
    rv3d.update()
    S["heals"] = len(mod("blender.view_nav").heals())
    S["errors"] = []
    mouse_on_view()
    ev("WHEELUPMOUSE", "PRESS")
    return 0.5


@step
def s_far_check():
    did = mod("blender.view_nav").heals()[S["heals"]:]
    share, inside = hall_seen()
    check("The page windows' empty place in the main window: one wheel tick shows the workshop whole",
          did == ["place"] and 0.3 < share < 1.05 and inside and not S["errors"],
          f"{did}, share {share:.3f}, inside {inside}, errors {S['errors'][:2]}")
    return 0.2


@step
def s_home():
    broken(1e-5, 3000.0)
    S["heals"] = len(mod("blender.view_nav").heals())
    mouse_on_view()
    ev("HOME", "PRESS")
    ev("HOME", "RELEASE")
    return 0.5


@step
def s_home_check():
    did = mod("blender.view_nav").heals()[S["heals"]:]
    redraw()
    check("Home puts a broken view right", did[:1] == ["clip"] and invertible(), str(did))
    return 0.2


@step
def s_whole():
    at_the_wall(5000.0)
    with override():
        bpy.ops.fresing.view_whole("EXEC_DEFAULT")
    return 0.5


@step
def s_whole_check():
    share, inside = hall_seen()
    check("Show the whole model without a model frames the workshop", 0.3 < share < 1.05 and inside,
          f"share {share:.3f}, inside the clips {inside}")
    check("No Python error at all", not S["errors"], "; ".join(S["errors"][:3]))
    return 0.2


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    sys.excepthook = _hook
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    bpy.context.preferences.inputs.use_zoom_to_mouse = S.get("zoom", True)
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
        return 0.12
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
