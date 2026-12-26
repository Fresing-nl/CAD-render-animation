"""Real-app test, task 0564: moving the 3D view where the pointer is, and a way home.

On the test crane with the sea on, in the workspace All functions (not Full access), the mouse on a part off the
view's middle:

* 40 wheel ticks forward: the eye reaches the part (Blender's own zoom stopped 0.26 m in front of it on this model) –
  the app's keymap item passes each tick on, so Blender's own zoom does the zooming;
* a middle-mouse drag turns the view about the point under the mouse: it stays under the mouse; Esc during a drag puts
  the view back;
* a double-click of the middle mouse button shows the whole crane – the sea left out;
* Home does the same outside Full access; in Full access Home is Blender's Frame All (the sea framed too);
* Measure open (M): the wheel still zooms in where the mouse is, a middle drag still turns;
* through a camera the app leaves the view alone (Blender's own camera zoom).

    xvfb-run -a -s "-screen 0 1600x1000x24" blender -p 0 0 1600 1000 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_view_nav.py
The log goes to $UITEST_OUT (default ~/fresing_ui_test_view_nav)."""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "viewnav",
    "checks": 24,
    "run": "app",
    "about": ('Real app: moving the view where the mouse is (task 0564) – on the crane with the sea, 40 wheel ticks '
              "over a part reach it (each tick through the app once, Blender's own zoom still zooms), a middle drag "
              'turns about the point under the mouse (it stays under it), Esc puts the view back, the double-click item'
              ' and Home show the whole crane without the sea, Measure open still zooms and turns, a camera view is '
              "left alone, Full access: Home is Blender's Frame All (ui_test_view_nav.py)"),
}

import importlib
import math
import os
import time
import traceback

import bpy
from mathutils import Euler, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_view_nav"))
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_view_nav.log"), "w", encoding="utf-8")
RESULTS = []
S = {}
TICKS = 40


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


def at(p):
    """Window pixel of a world point, from the view's own numbers (the matrices are made again only when drawn)."""
    from bpy_extras import view3d_utils
    redraw()
    _w, _a, region = view()
    xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return None if xy is None else (region.x + xy.x, region.y + xy.y)


def model_box():
    ui_header = mod("blender.ui_header")
    lo, hi = ui_header.frame_box(ui_header.whole_model_objects(bpy.context.scene))
    return Vector(lo), Vector(hi)


def share_of_view():
    """The model box's projected size as a share of the view."""
    lo, hi = model_box()
    _w, _a, region = view()
    pts = [at((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    pts = [p for p in pts if p is not None]
    if not pts:
        return 0.0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return max((max(xs) - min(xs)) / region.width, (max(ys) - min(ys)) / region.height)


def set_view(scale=1.0):
    lo, hi = model_box()
    _w, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((math.radians(65), 0.0, math.radians(30))).to_quaternion()
    rv3d.view_location = (lo + hi) / 2
    rv3d.view_distance = (hi - lo).length * scale
    redraw()


def pick_target():
    """A pixel off the view's middle where the ray meets a part of the crane."""
    from bpy_extras import view3d_utils
    _w, _a, region = view()
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    for fx, fy in ((0.66, 0.6), (0.35, 0.4), (0.62, 0.38), (0.4, 0.62), (0.55, 0.55)):
        co = (region.width * fx, region.height * fy)
        o = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
        d = view3d_utils.region_2d_to_vector_3d(region, region.data, co)
        hit = sc.ray_cast(dg, o, d)
        if hit[0] and not hit[4].name.startswith("FR "):
            return int(region.x + co[0]), int(region.y + co[1]), Vector(hit[1])
    return None


def move(x, y):
    S["mouse"] = (int(x), int(y))
    view()[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x), y=int(y))


def ev(t, v, **mods):
    x, y = S["mouse"]
    view()[0].event_simulate(type=t, value=v, x=x, y=y, **mods)


def press(k, **mods):
    ev(k, "PRESS", **mods)
    ev(k, "RELEASE", **mods)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap      # put back at the end: Blender saves
    bpy.context.preferences.system.use_region_overlap = False             # changed preferences when it closes
    S["zoom"] = bpy.context.preferences.inputs.use_zoom_to_mouse
    win, _area, region = view()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    return 0.4


@step
def s_esc2():
    win, _area, region = view()
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 0.8


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=CRANE, quality="draft")
    return 1.0


@step
def s_imported():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    sc.fresing.background = "SEA"
    return 2.0


@step
def s_keys():
    vn = mod("blender.view_nav")
    ops = {t[0] for t in vn.items()}
    check("The app's view keys are in the 3D view's keys",
          {"fresing.view_pivot", "fresing.view_turn", "fresing.view_whole", "fresing.view_home"} <= ops, str(ops))
    check("Not Full access: Blender's keys are quiet", mod("blender.lock").keys_quiet())
    check("The sea is on", any(o.name.startswith("FR ") for o in bpy.context.scene.objects))
    bpy.context.preferences.inputs.use_zoom_to_mouse = True
    _w, area, region = view()
    S["clip"] = area.spaces.active.clip_start
    move(region.x + region.width // 2, region.y + 8)           # the first click into a region only focuses it
    press("LEFTMOUSE")
    return 0.5


@step
def s_target():
    set_view()
    t = pick_target()
    check("A part lies under the test pixel", t is not None)
    if t is None:
        return 0.1
    S["x"], S["y"], S["hit"] = t
    S["d0"] = (eye() - S["hit"]).length
    S["dists"] = []
    S["ticks"] = 0
    S["stats0"] = dict(mod("blender.view_nav").stats())
    move(S["x"], S["y"])
    return 0.4


@step
def s_wheel():
    if "hit" not in S:
        return 0.1
    S["dists"].append((eye() - S["hit"]).length)
    if S["ticks"] >= TICKS:
        return 0.1
    S["ticks"] += 1
    ev("WHEELUPMOUSE", "PRESS")
    return "again"


@step
def s_wheel_done():
    if "hit" not in S:
        return 0.1
    d = S["dists"]
    vn = mod("blender.view_nav")
    st = vn.stats()
    check("Each wheel tick went through the app first, once", st["events"] - S["stats0"]["events"] == TICKS,
          f"{st['events'] - S['stats0']['events']} events")
    check("Blender's own zoom still runs (the first tick came a sixth nearer)",
          0.75 * S["d0"] < d[1] < 0.92 * S["d0"], f"{S['d0']:.3f} -> {d[1]:.3f} m")
    closest = min(d)
    check("40 wheel ticks reach the part (Blender's zoom alone stops 0.26 m in front of it)", closest < 0.05,
          f"closest {closest * 1000:.0f} mm, from {S['d0']:.2f} m")
    stalls = sum(1 for a, b in zip(d[:20], d[1:21]) if a - b < 0.01 * a)
    check("No stall on the way in (each of the first 20 ticks comes more than 1 % nearer)", stalls == 0,
          f"{stalls} ticks")
    _w, area, _r = view()
    check("Close to the part the near clip is smaller than at the start (the part is not cut away)",
          area.spaces.active.clip_start <= S["clip"], f"{area.spaces.active.clip_start:.4f} m")
    times = vn.times()["zoom"]
    if times:
        log(f"app's work per wheel tick: mean {sum(times) / len(times):.2f} ms, max {max(times):.2f} ms")
    return 0.2


@step
def s_turn():
    set_view()
    t = pick_target()
    if t is None:
        return 0.1
    S["x"], S["y"], S["hit"] = t
    S["rot0"] = view()[2].data.view_rotation.copy()
    move(S["x"], S["y"])
    ev("MIDDLEMOUSE", "PRESS")
    return 0.2


@step
def s_turn_move():
    for i in range(1, 7):
        move(S["x"] + 20 * i, S["y"])
    return 0.3


@step
def s_turn_end():
    ev("MIDDLEMOUSE", "RELEASE")
    return 0.4


@step
def s_turn_check():
    rv3d = view()[2].data
    ang = math.degrees(S["rot0"].rotation_difference(rv3d.view_rotation).angle)
    check("A middle-mouse drag turns the view", ang > 10, f"{ang:.1f}°")
    p = at(S["hit"])
    off = math.hypot(p[0] - S["x"], p[1] - S["y"]) if p is not None else 999
    check("The point under the mouse stays under it while the view turns", off < 3, f"{off:.1f} px")
    return 0.2


@step
def s_turn_esc():
    set_view()
    S["rot0"] = view()[2].data.view_rotation.copy()
    S["loc0"] = Vector(view()[2].data.view_location)
    move(S["x"], S["y"])
    ev("MIDDLEMOUSE", "PRESS")
    return 0.2


@step
def s_turn_esc2():
    for i in range(1, 5):
        move(S["x"] + 25 * i, S["y"] + 10 * i)
    press("ESC")
    return 0.3


@step
def s_turn_esc3():
    ev("MIDDLEMOUSE", "RELEASE")
    rv3d = view()[2].data
    ang = math.degrees(S["rot0"].rotation_difference(rv3d.view_rotation).angle)
    moved = (Vector(rv3d.view_location) - S["loc0"]).length
    check("Esc during a drag puts the view back", ang < 0.01 and moved < 1e-4, f"{ang:.3f}°, {moved:.5f} m")
    return 0.2


@step
def s_double():
    set_view(scale=12.0)
    S["share0"] = share_of_view()
    # Blender makes a double click only from the system's own events (event_simulate takes PRESS / RELEASE only):
    # the item must be active in the keys Blender uses, then its operator runs as the double click runs it
    km = bpy.context.window_manager.keyconfigs.user.keymaps.get("3D View")
    items = [k for k in km.keymap_items if k.type == "MIDDLEMOUSE" and k.value == "DOUBLE_CLICK" and k.active
             and not (k.ctrl or k.shift or k.alt)] if km is not None else []
    check("The double-click of the middle mouse is the first active item for it in the 3D view's keys",
          bool(items) and items[0].idname == "fresing.view_whole", str([k.idname for k in items]))
    _w, _a, region = view()
    move(region.x + 60, region.y + region.height - 60)               # empty sky
    with override():
        bpy.ops.fresing.view_whole("INVOKE_DEFAULT")
    return 0.8


@step
def s_double_check():
    share = share_of_view()
    check("A double-click of the middle mouse shows the whole crane, the sea left out", 0.3 < share < 1.05,
          f"share of the view {S['share0']:.3f} -> {share:.3f}")
    lo, hi = model_box()
    _w, area, region = view()
    sp, dist, size = area.spaces.active, region.data.view_distance, (hi - lo).length
    near_side = dist - size / 2
    check("After Show the whole model the near / far clip fit the model (task 0564)",
          near_side / 1000 - 1e-9 <= sp.clip_start <= near_side / 20 + 1e-9 and sp.clip_end >= dist + size,
          f"clip {sp.clip_start:.4f} … {sp.clip_end:.0f} m, the model's near side {near_side:.2f} m away")
    return 0.2


@step
def s_home():
    set_view(scale=12.0)
    move(S["x"], S["y"])
    press("HOME")
    return 0.8


@step
def s_home_check():
    share = share_of_view()
    check("Home outside Full access shows the whole crane", 0.3 < share < 1.05, f"share {share:.3f}")
    return 0.2


@step
def s_zoom_all():
    """Task 0712: right-click Zoom to all and View > Frame All show the crane, not the sea round it."""
    set_view(scale=12.0)
    with override():
        bpy.ops.fresing.ctx_zoom("EXEC_DEFAULT", part="")
    return 0.5


@step
def s_zoom_all_check():
    share = share_of_view()
    check("Right-click Zoom to all shows the whole crane, the sea left out (task 0712)", 0.3 < share < 1.05,
          f"share {share:.3f}")
    set_view(scale=12.0)
    quiet = mod("blender.quiet")
    with override():
        seen = quiet.lines(quiet._view_menu, bpy.context)
    check("The View menu's Frame All is Show the whole model (task 0712)",
          "fresing.view_whole" in seen and "view3d.view_all" not in seen, str(seen[:12]))
    with override():
        bpy.ops.fresing.view_whole("EXEC_DEFAULT")
    share = share_of_view()
    check("The View menu's entry shows the whole crane too", 0.3 < share < 1.05, f"share {share:.3f}")
    return 0.2


@step
def s_measure():
    set_view()
    t = pick_target()
    if t is None:
        return 0.1
    S["x"], S["y"], S["hit"] = t
    move(S["x"], S["y"])
    S["d0"] = (eye() - S["hit"]).length
    with override():
        bpy.ops.fresing.measure("INVOKE_DEFAULT")
    S["ticks"] = 0
    return 0.5


@step
def s_measure_wheel():
    if S["ticks"] >= 12:
        return 0.3
    S["ticks"] += 1
    ev("WHEELUPMOUSE", "PRESS")
    return "again"


@step
def s_measure_check():
    d = (eye() - S["hit"]).length
    check("With Measure open the wheel still zooms in where the mouse is", d < 0.25 * S["d0"],
          f"{S['d0']:.2f} -> {d:.2f} m")
    S["rot0"] = view()[2].data.view_rotation.copy()
    ev("MIDDLEMOUSE", "PRESS")
    for i in range(1, 6):
        move(S["x"] + 20 * i, S["y"])
    return 0.3


@step
def s_measure_turn():
    ev("MIDDLEMOUSE", "RELEASE")
    ang = math.degrees(S["rot0"].rotation_difference(view()[2].data.view_rotation).angle)
    check("With Measure open a middle drag still turns", ang > 5, f"{ang:.1f}°")
    press("ESC")
    return 0.5


@step
def s_camera():
    sc = bpy.context.scene
    if sc.camera is None:
        cam = bpy.data.objects.new("UITEST camera", bpy.data.cameras.new("UITEST camera"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        lo, hi = model_box()
        cam.location = (lo + hi) / 2 + Vector((0, -3 * (hi - lo).length, 0))
        cam.rotation_euler = (math.radians(90), 0, 0)
    rv3d = view()[2].data
    rv3d.view_perspective = "CAMERA"
    redraw()
    S["cam"] = (tuple(rv3d.view_location), rv3d.view_distance)
    S["ev0"] = mod("blender.view_nav").stats()["events"]
    _w, _a, region = view()
    move(region.x + region.width // 2, region.y + region.height // 2)
    ev("WHEELUPMOUSE", "PRESS")
    return 0.5


@step
def s_camera_check():
    rv3d = view()[2].data
    check("Through a camera the app leaves the view alone",
          (tuple(rv3d.view_location), rv3d.view_distance) == S["cam"] and rv3d.view_perspective == "CAMERA")
    rv3d.view_perspective = "PERSP"
    return 0.2


@step
def s_full():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Full access")
    return 1.5


@step
def s_full_home():
    check("Full access: Blender's keys are not quiet", not mod("blender.lock").keys_quiet())
    set_view(scale=12.0)
    home_in_the_view()
    return 0.8


def home_in_the_view():
    """Home with the mouse in the middle of the 3D view as it is now: the switch to Full access changes the window's
    layout (the old test pixel may lie elsewhere), and on a slow runner it may still be settling."""
    _w, _area, region = view()
    S["full_before"] = region.data.view_distance
    move(region.x + region.width // 2, region.y + region.height // 2)
    press("HOME")


@step
def s_full_again():
    """Home once more when the first press did not reach the view (GitHub: the view stood still at 12 x the crane,
    the first key after the workspace switch was lost)."""
    if abs(view()[2].data.view_distance - S["full_before"]) < 1e-6:
        log("Home did not reach the view the first time - pressed again")
        home_in_the_view()
        return 1.5
    return 0.1


@step
def s_full_check():
    lo, hi = model_box()
    dist = view()[2].data.view_distance
    check("Full access: Home is Blender's Frame All (the sea is framed too)", dist > 20 * (hi - lo).length,
          f"view distance {dist:.0f} m, the crane {(hi - lo).length:.1f} m")
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 1.0


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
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
        return 0.15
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
