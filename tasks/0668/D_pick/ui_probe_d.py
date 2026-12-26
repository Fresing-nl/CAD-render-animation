"""0668 area D – real-app probe (Blender 5.2.3 under xvfb, the test crane, draft):

1. the app's click on a part, then Ctrl+Z, a click again, Page Down, Ctrl+Z, Shift+click, Ctrl+Z: no crash, what is
   selected after each;
2. how often the 3D view header's level row asks ``pick.picked_depth`` (which reads ``len(scene.objects)`` and walks
   the chain) while the animation plays with a part active – per frame?

    BLENDER_USER_RESOURCES=<own settings folder with the app installed> UITEST_OUT=<dir> \\
    xvfb-run -a -s "-screen 0 1600x1000x24" blender -p 0 0 1600 1000 --app-template fresing_render \\
        --enable-event-simulate --python tasks/0668/D_pick/ui_probe_d.py
"""
import importlib
import math
import os
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

OUT = os.environ.get("UITEST_OUT", "/tmp/ui_probe_d")
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "..", "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_probe_d.log"), "w", encoding="utf-8")
S = {}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[PROBE]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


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


def ev(t, v, x, y, **mods):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y):
    S["mouse"] = (x, y)
    ev("MOUSEMOVE", "NOTHING", x, y)


def click(x, y, **mods):
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(k, **mods):
    x, y = S["mouse"]
    ev(k, "PRESS", x, y, **mods)
    ev(k, "RELEASE", x, y, **mods)


def state(label):
    vl = bpy.context.view_layer
    a = vl.objects.active
    sel = bpy.context.selected_objects
    log(f"{label}: active={a.name if a else None} selected={len(sel)} "
        f"picked={dict(mod('blender.logic').PICKED)}")


@step
def s_splash():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _w, _a, region = view()
    S["mouse"] = (region.x + 300, region.y + 300)
    key("ESC")
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    S["t0"] = time.time()
    return 1.0


@step
def s_view():
    if bpy.context.scene.fresing.model_count == 0 and time.time() - S["t0"] < 120:
        return "again"
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector((2.6, 1.4, 1.3))
    rv3d.view_rotation = Euler((math.radians(66), 0.0, math.radians(28))).to_quaternion()
    rv3d.view_distance = 9.0
    area.spaces.active.shading.type = "SOLID"
    for a in win0().screen.areas:
        a.tag_redraw()
    click(region.x + region.width // 2, region.y + region.height - 6)   # focus
    return 1.0


@step
def s_find():
    _w, _a, region = view()
    hover = mod("blender.hover")
    dg = bpy.context.evaluated_depsgraph_get()
    for fy in range(30, 75, 5):
        for fx in range(30, 75, 5):
            co = (region.width * fx / 100, region.height * fy / 100)
            o = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
            d = view3d_utils.region_2d_to_vector_3d(region, region.data, co)
            hit, idx, _l, _n = hover.cast(bpy.context.scene, dg, o, d)
            if hit is not None and idx >= 0:
                S["xy"] = (int(region.x + co[0]), int(region.y + co[1]))
                S["part"] = hit.name
                log("part under", S["xy"], hit.name)
                return 0.3
    log("no part found")
    return 0.3


@step
def s_click():
    click(*S["xy"])
    return 1.0


@step
def s_after_click():
    state("after click 1")
    key("Z", ctrl=True)
    return 1.5


@step
def s_after_undo():
    state("after Ctrl+Z")
    click(*S["xy"])
    return 1.0


@step
def s_click2():
    state("after click again (after the undo)")
    click(*S["xy"])                               # a click again: one level deeper
    return 1.0


@step
def s_deeper():
    state("after click again (deeper)")
    key("PAGE_DOWN")
    return 1.0


@step
def s_page_down():
    state("after Page Down")
    key("Z", ctrl=True)
    return 1.5


@step
def s_undo2():
    state("after Ctrl+Z (2)")
    click(*S["xy"], shift=True)
    return 1.0


@step
def s_shift():
    state("after Shift+click")
    key("Z", ctrl=True)
    return 1.5


@step
def s_undo3():
    state("after Ctrl+Z (3)")
    key("Z", ctrl=True, shift=True)
    return 1.5


@step
def s_redo():
    state("after Ctrl+Shift+Z")
    click(*S["xy"])
    return 1.0


@step
def s_play():
    state("before playing")
    pick = mod("blender.pick")
    orig = pick.picked_depth
    S["calls"] = 0
    S["ms"] = 0.0

    def counted(ctx):
        t = time.perf_counter()
        try:
            return orig(ctx)
        finally:
            S["calls"] += 1
            S["ms"] += (time.perf_counter() - t) * 1000

    pick.picked_depth = counted
    S["orig"] = orig
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 2000
    sc.frame_set(1)
    S["f0"] = sc.frame_current
    S["calls0"] = 0
    with override():
        bpy.ops.screen.animation_play()
    S["t_play"] = time.perf_counter()
    return 4.0


@step
def s_stop():
    with override():
        bpy.ops.screen.animation_cancel(restore_frame=False)
    sc = bpy.context.scene
    frames = sc.frame_current - S["f0"]
    secs = time.perf_counter() - S["t_play"]
    log(f"playing {secs:.1f} s: {frames} frames, the header's level row asked picked_depth {S['calls']} times "
        f"({S['ms']:.1f} ms in all, {S['ms'] / max(S['calls'], 1):.2f} ms a call) with {len(sc.objects)} objects")
    S["calls"] = 0
    S["ms"] = 0.0
    S["t_idle"] = time.perf_counter()
    return 3.0


@step
def s_idle():
    log(f"standing still 3 s: picked_depth asked {S['calls']} times")
    mod("blender.pick").picked_depth = S["orig"]
    return 0.2


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    log("DONE")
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
        r = 0.5
    if r == "again":
        return 0.5
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
