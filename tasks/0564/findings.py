"""Task 0564, step 1: what the 3D view does today – real app, simulated events (no graphics card: software drawing).

    BLENDER_USER_RESOURCES=~/fr_user FINDINGS_MODEL=<model.step | project.blend> FINDINGS_OUT=<out.json> \\
    xvfb-run -a -s "-screen 0 1600x1000x24" blender -p 0 0 1600 1000 --app-template fresing_render \\
        --enable-event-simulate --python tasks/0564/findings.py

Measures, on the model it is given:
* **stall** – wheel ticks over a part with Blender's Zoom to Mouse Position: how close the eye gets to the part
  before a tick moves it less than 1 % (Blender's own pivot / view distance);
* **pivot drift** – after the zoom, how far Blender's pivot (``view_location``) lies from the part under the pointer
  (m and px), and how far that part moves on screen in a 120 px middle-mouse turn;
* **Home** with the sea on: the model's share of the view after Blender's Frame All (and after Show the whole model);
* **costs** – a wheel tick (Blender's zoom, invoked) with and without Auto Depth, the app's own ray (``hover.ray``)
  and making its boxes; Auto Depth's effect on the stall; the clip range.
With ``FINDINGS_PHASE=8`` ... (the variant ``restart``): writes whether Zoom to Mouse Position is still on after a
restart in the same settings folder (``FINDINGS_RESTART=1`` = the second app).
"""
import importlib
import json
import math
import os
import time
import traceback

import bpy
from mathutils import Vector

MODEL = os.environ.get("FINDINGS_MODEL", "")
OUT = os.environ.get("FINDINGS_OUT", "/tmp/findings.json")
RESTART = os.environ.get("FINDINGS_RESTART", "")
TICKS = int(os.environ.get("FINDINGS_TICKS", "40"))
R = {"model": os.path.basename(MODEL)}
S = {}
STEPS = []


def log(*a):
    print("[FIND]", *a, flush=True)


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


def step(fn):
    STEPS.append(fn)
    return fn


def save():
    with open(OUT, "w") as f:
        json.dump(R, f, indent=1, default=str)


def at(p):
    from bpy_extras import view3d_utils
    _w, _a, region = view()
    xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return None if xy is None else (region.x + xy.x, region.y + xy.y)


def eye():
    """The eye from the view's own numbers (its matrices are made again only when it is drawn)."""
    rv3d = view()[2].data
    return Vector(rv3d.view_location) + rv3d.view_rotation @ Vector((0.0, 0.0, rv3d.view_distance))


def redraw():
    win, area, region = view()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)


def ray_at(x, y):
    from bpy_extras import view3d_utils
    _w, _a, region = view()
    co = (x - region.x, y - region.y)
    o = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
    d = view3d_utils.region_2d_to_vector_3d(region, region.data, co)
    hover = mod("blender.hover")
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    t0 = time.perf_counter()
    hit = hover.ray(sc, dg, o, d)
    return hit, (time.perf_counter() - t0) * 1000


def move(x, y):
    S["mouse"] = (x, y)
    win0().event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x), y=int(y))


def wheel(n=1, up=True):
    x, y = S["mouse"]
    for _ in range(n):
        win0().event_simulate(type="WHEELUPMOUSE" if up else "WHEELDOWNMOUSE", value="PRESS", x=int(x), y=int(y))


def model_box():
    ui_header = mod("blender.ui_header")
    lo, hi = ui_header.frame_box(ui_header.whole_model_objects(bpy.context.scene))
    return Vector(lo), Vector(hi)


def share_of_view():
    """The model box's projected width / height as a share of the view (corners in front of the eye)."""
    lo, hi = model_box()
    redraw()
    _w, _a, region = view()
    pts = [at((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    pts = [p for p in pts if p is not None]
    if not pts:
        return None
    xs = [p[0] - region.x for p in pts]
    ys = [p[1] - region.y for p in pts]
    return round(max((max(xs) - min(xs)) / region.width, (max(ys) - min(ys)) / region.height), 3)


def set_view(scale=1.0):
    lo, hi = model_box()
    _w, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    from mathutils import Euler
    rv3d.view_rotation = Euler((math.radians(65), 0.0, math.radians(30))).to_quaternion()
    rv3d.view_location = (lo + hi) / 2
    rv3d.view_distance = (hi - lo).length * 1.0 * scale
    area.spaces.active.shading.type = "SOLID"


def pick_target():
    """A pixel off the view's middle where the ray hits a part (the 'part under the pointer')."""
    _w, _a, region = view()
    for fx, fy in ((0.66, 0.6), (0.35, 0.4), (0.62, 0.38), (0.4, 0.62), (0.55, 0.55), (0.5, 0.5)):
        x, y = region.x + region.width * fx, region.y + region.height * fy
        hit, ms = ray_at(x, y)
        if hit[0] and not hit[4].name.startswith("FR "):
            return x, y, Vector(hit[1]), hit[4].name
    return None


# ---------------------------------------------------------------------------

@step
def s_splash():
    win0().event_simulate(type="ESC", value="PRESS", x=10, y=10)
    win0().event_simulate(type="ESC", value="RELEASE", x=10, y=10)
    return 1.0


@step
def s_restart_only():
    inp = bpy.context.preferences.inputs
    if RESTART:
        R["after restart: zoom to mouse"] = bool(inp.use_zoom_to_mouse)
        R["after restart: auto depth"] = bool(inp.use_mouse_depth_navigate)
        save()
        bpy.ops.wm.quit_blender()
        return None
    R["prefs at start"] = {"zoom to mouse": inp.use_zoom_to_mouse, "auto depth": inp.use_mouse_depth_navigate,
                           "orbit selection": inp.use_rotate_around_active, "rotate": inp.view_rotate_method,
                           "auto perspective": inp.use_auto_perspective}
    if os.environ.get("FINDINGS_SET_ZOOM"):            # the restart test's first app: switch it on and save
        inp.use_zoom_to_mouse = os.environ["FINDINGS_SET_ZOOM"] == "1"
        mod("blender.first_setup").save_prefs()
        R["set zoom to mouse and saved"] = True
        save()
        bpy.ops.wm.quit_blender()
        return None
    try:
        mod("blender.view_nav")._remove_keys()          # Blender alone first
    except Exception:  # noqa: BLE001 - an app without task 0564
        pass
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    return 0.5


@step
def s_load():
    t0 = time.time()
    if MODEL.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=MODEL, load_ui=False)
    else:
        with override():
            bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t_load"] = t0
    return 2.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t_load"] < 900:
        return "again"
    R["objects"] = len(sc.objects)
    R["load s"] = round(time.time() - S["t_load"], 1)
    lo, hi = model_box()
    R["model size m"] = round((hi - lo).length, 2)
    bpy.context.preferences.inputs.use_zoom_to_mouse = True
    bpy.context.preferences.inputs.use_mouse_depth_navigate = False
    set_view()
    _w, area, _r = view()
    R["clip at load"] = [area.spaces.active.clip_start, area.spaces.active.clip_end]
    return 2.0


@step
def s_boxes():
    hover = mod("blender.hover")
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    hover.stale()
    t0 = time.perf_counter()
    hover.box_index(sc, dg, build_now=True)
    R["hover boxes make s"] = round(time.perf_counter() - t0, 3)
    t = pick_target()
    if t is None:
        R["error"] = "no part under the test pixels"
        save()
        bpy.ops.wm.quit_blender()
        return None
    S["x"], S["y"], S["hit"], S["part"] = t
    R["target part"] = t[3]
    ms = [ray_at(t[0], t[1])[1] for _ in range(20)]
    R["hover ray ms mean / max"] = [round(sum(ms) / len(ms), 2), round(max(ms), 2)]
    move(S["x"], S["y"])
    S["trace"] = []
    S["ticks"] = 0
    return 0.5


def zoom_steps(label, ticks=40):
    """Wheel ticks one at a time; records the eye's distance to the hit after each."""
    @step
    def s_tick():
        rv3d = view()[2].data
        d = (eye() - S["hit"]).length
        S["trace"].append((round(d, 5), round(rv3d.view_distance, 5)))
        if S["ticks"] >= ticks:
            tr = S["trace"]
            stall = next((i for i in range(1, len(tr)) if tr[i - 1][0] - tr[i][0] < 0.01 * tr[i - 1][0]), None)
            R[label] = {"eye to part m, tick 0 / 10 / 20 / last": [tr[0][0], tr[min(10, len(tr) - 1)][0],
                                                                    tr[min(20, len(tr) - 1)][0], tr[-1][0]],
                        "view_distance last": tr[-1][1], "closest m": min(t[0] for t in tr),
                        "first tick that moved < 1 %": stall,
                        "eye to part at that tick m": tr[stall][0] if stall is not None else None}
            S["ticks"] = 0
            S["trace"] = []
            return 0.3
        S["ticks"] += 1
        wheel()
        return "tick"
    s_tick.__name__ = "s_tick_" + label


zoom_steps("zoom, Blender alone", ticks=TICKS)


def drift(label):
    @step
    def s_drift():
        _w, _a, region = view()
        rv3d = region.data
        piv = Vector(rv3d.view_location)
        redraw()
        p = at(piv)
        R[label + ": pivot m from the part under the pointer"] = round((piv - S["hit"]).length, 4)
        R[label + ": pivot px from the pointer"] = None if p is None else round(math.hypot(p[0] - S["x"],
                                                                                           p[1] - S["y"]), 1)
        R[label + ": view_distance / eye to part m"] = [round(rv3d.view_distance, 4),
                                                         round((eye() - S["hit"]).length, 4)]
        S["before"] = at(S["hit"])
        h, _ms = ray_at(*S["mouse"])
        S["under"] = Vector(h[1]) if h[0] else None
        S["before_under"] = at(S["under"]) if S["under"] is not None else None
        win = win0()
        x, y = S["mouse"]
        win.event_simulate(type="MIDDLEMOUSE", value="PRESS", x=int(x), y=int(y))
        for k in range(1, 7):
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x + 20 * k), y=int(y))
        win.event_simulate(type="MIDDLEMOUSE", value="RELEASE", x=int(x + 120), y=int(y))
        S["rot0"] = view()[2].data.view_rotation.copy()
        return 1.0

    @step
    def s_drift_done():
        redraw()
        a = at(S["hit"])
        R[label + ": part's screen move in a 120 px turn, px"] = None if a is None or S["before"] is None else \
            round(math.hypot(a[0] - S["before"][0], a[1] - S["before"][1]), 1)
        b = at(S["under"]) if S["under"] is not None else None
        R[label + ": the point under the pointer at the start: its screen move, px"] = None if b is None or \
            S["before_under"] is None else round(math.hypot(b[0] - S["before_under"][0], b[1] - S["before_under"][1]), 1)
        R[label + ": the turn's angle, degrees"] = round(math.degrees(
            S["rot0"].rotation_difference(view()[2].data.view_rotation).angle), 2)
        move(S["x"], S["y"])
        return 0.5


drift("Blender alone")


@step
def s_orbit_on():
    """Blender's Orbit Around Selection: the part under the pointer selected (a click would), the view as at the start."""
    ob = bpy.data.objects.get(S["part"])
    for o in bpy.context.selected_objects:
        o.select_set(False)
    if ob is not None:
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
    bpy.context.preferences.inputs.use_rotate_around_active = True
    set_view()
    move(S["x"], S["y"])
    return 0.5


drift("Orbit Around Selection")


@step
def s_orbit_off():
    bpy.context.preferences.inputs.use_rotate_around_active = False
    for o in bpy.context.selected_objects:
        o.select_set(False)
    return 0.3


@step
def s_costs():
    """A wheel tick's own time (Blender's zoom invoked at the pointer), Auto Depth off / on."""
    inp = bpy.context.preferences.inputs
    out = {}
    for depth in (False, True):
        set_view()
        move(S["x"], S["y"])
        inp.use_mouse_depth_navigate = depth
        ts = []
        for _ in range(8):
            with override():
                t0 = time.perf_counter()
                bpy.ops.view3d.zoom("INVOKE_DEFAULT", delta=1, mx=int(S["x"] - view()[2].x),
                                    my=int(S["y"] - view()[2].y), use_cursor_init=True)
                ts.append((time.perf_counter() - t0) * 1000)
        out["auto depth " + ("on" if depth else "off")] = [round(sum(ts[1:]) / 7, 1), round(max(ts), 1)]
    inp.use_mouse_depth_navigate = False
    R["a wheel tick's zoom, ms mean / max"] = out
    set_view()
    move(S["x"], S["y"])
    S["batch"] = []
    return 0.5


def batch(depth):
    @step
    def s_send():
        bpy.context.preferences.inputs.use_mouse_depth_navigate = depth
        set_view()
        rv3d = view()[2].data
        S["loc0"] = Vector(rv3d.view_location)
        S["t0"] = time.perf_counter()
        wheel(1)
        return 0.0

    @step
    def s_got():
        dt = (time.perf_counter() - S["t0"]) * 1000
        rv3d = view()[2].data
        moved = (Vector(rv3d.view_location) - S["loc0"]).length
        R.setdefault("one wheel tick as an event, ms until the next timer step (incl. a redraw)", {})[
            "auto depth " + ("on" if depth else "off")] = round(dt, 1)
        R.setdefault("one wheel tick: pivot moved m", {})["auto depth " + ("on" if depth else "off")] = round(moved, 4)
        R.setdefault("one wheel tick: view_distance after", {})["auto depth " + ("on" if depth else "off")] = round(
            rv3d.view_distance, 4)
        return 0.5


for _d in (False, True, False, True):
    batch(_d)


@step
def s_after_batch():
    inp = bpy.context.preferences.inputs
    t0 = time.perf_counter()
    with override():
        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
    R["one redraw of the 3D view ms (software)"] = round((time.perf_counter() - t0) * 1000, 1)
    set_view()
    move(S["x"], S["y"])
    inp.use_mouse_depth_navigate = True
    S["trace"] = []
    S["ticks"] = 0
    return 1.0


zoom_steps("zoom, Auto Depth on", ticks=TICKS)


@step
def s_app_on():
    bpy.context.preferences.inputs.use_mouse_depth_navigate = False
    vn = mod("blender.view_nav")
    vn._add_keys()
    # the boxes as the app makes them once the view stood still (Auto Depth's depth drawing above changed the scene)
    mod("blender.hover").box_index(bpy.context.scene, bpy.context.evaluated_depsgraph_get(), build_now=True)
    S["vn"] = vn
    set_view()
    move(S["x"], S["y"])
    S["trace"] = []
    S["ticks"] = 0
    return 1.0


zoom_steps("zoom, the app's way", ticks=TICKS * 3 // 2)


@step
def s_again():
    set_view()
    move(S["x"], S["y"])
    return 0.5


zoom_steps("zoom, the app's way, half the ticks", ticks=TICKS // 2)
drift("the app's way")


@step
def s_app_times():
    vn = S["vn"]
    t = vn.times()
    for k, v in t.items():
        if v:
            R[f"the app's own work per {k} event, ms mean / max"] = [round(sum(v) / len(v), 2), round(max(v), 2)]
    R["the app's events / hits / skipped"] = vn.stats()
    return 0.3


@step
def s_home_sea():
    inp = bpy.context.preferences.inputs
    inp.use_mouse_depth_navigate = False
    sc = bpy.context.scene
    sc.fresing.background = "SEA"
    set_view(scale=0.3)
    with override():
        bpy.ops.view3d.view_all(center=False)
    _w, area, region = view()
    R["Home (Frame All) with the sea: model's share of the view"] = share_of_view()
    R["Home with the sea: view_distance m"] = round(region.data.view_distance, 1)
    R["clip after Home"] = [area.spaces.active.clip_start, area.spaces.active.clip_end]
    with override():
        bpy.ops.fresing.view_whole()
    R["Show the whole model with the sea: model's share of the view"] = share_of_view()
    R["clip after Show the whole model"] = [area.spaces.active.clip_start, area.spaces.active.clip_end]
    R["Show the whole model: view_distance m"] = round(region.data.view_distance, 2)
    save()
    return 0.5


@step
def s_end():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    save()
    log(json.dumps(R, indent=1, default=str))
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
        R.setdefault("errors", []).append(fn.__name__ + ": " + traceback.format_exc()[-400:])
        save()
        r = 0.5
    if r == "again":
        return 1.0
    if r == "tick":
        return 0.35
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
