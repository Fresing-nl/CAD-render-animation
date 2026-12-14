"""Real-app test, task 0692 (0667 cranes #7): a crane standing still beside a big model does not pass over the whole
project at each redraw of the 3D view – before, every redraw more than 0.1 s after the last pass walked every object
again (~280 ms at 25k objects, three passes a redraw with the drawing on the ground on). The app runs its main loop
between the redraws here (its timers, handlers and Blender's own updates), so anything of the app that changes the
project at each redraw would show as passes. A part moved beside the still crane is still seen at the next redraw.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/sc xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_still_crane.py
"""

META = {
    "key": "stillcrane",
    "checks": 4,
    "run": "app",
    "about": ("Real app: a crane standing still beside a made-up 3,000-part model, the drawing on the ground off and on "
              "– redraws of the view make no pass over the project, a part moved beside it is seen at the next redraw "
              "(task 0692, ui_test_still_crane.py)"),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_still_crane"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_still_crane.log"), "w")
RESULTS = []
S = {}
STEPS = []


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


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def redraw():
    win, area, region = view()
    region.tag_redraw()                       # redraw_timer draws only tagged regions (CLAUDE.md 8)
    with override():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)


def red_pixels(name) -> int:
    """Pixels of the exclusion zone's red in the 3D view (a screenshot of the screen, read back in Blender)."""
    import numpy as np
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    if not os.path.exists(path):
        return -1
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    px = px.reshape(h, w, 4)                      # rows from the bottom, as Blender's regions count
    win, area, region = view()
    sub = px[region.y:region.y + region.height, region.x:region.x + region.width]
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    return int(((r > 0.55) & (g < 0.3) & (b < 0.3)).sum())


@step
def s_splash():
    win = win0()
    win.event_simulate(type="ESC", value="PRESS")            # the splash (its own step, CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_setup():
    from mathutils import Euler
    sc = bpy.context.scene
    mod("blender.workspaces").use_all(sc)
    D = mod("pccheck.lift_drag")
    with override():
        c = D.place_crane(bpy.context, "AT-500", (0.0, 0.0, 0.0))
    D.make_beside(sc, placed=3000, unique=159, centre=(14.0, 0.0, 0.0))
    S["crane"] = c.name
    log(f"{len(sc.objects)} objects")
    win, area, region = view()
    r3 = area.spaces.active.region_3d
    r3.view_perspective = "ORTHO"
    r3.view_rotation = Euler((0.0, 0.0, 0.0)).to_quaternion()      # from above
    r3.view_location = (6.0, 0.0, 0.0)
    r3.view_distance = 70.0
    redraw()
    return 1.0


def _still(ground):
    """Settle, then eight redraws 0.25 s apart with the app's main loop running between them."""
    sc = bpy.context.scene
    LZ = mod("blender.lifting_zones")
    state = {"n": -2}

    def fn():
        n = state["n"]
        if n == -2:
            mod("blender.lifting").plan(sc).show_ground = ground
            redraw()
        elif n == -1:
            redraw()                                           # the look after it stood: one pass
            S["w0"], S["g0"] = LZ.COUNT["walk"], LZ._GEN[0]
            S["t"] = 0.0
        else:
            t0 = time.perf_counter()
            redraw()
            S["t"] += time.perf_counter() - t0
        state["n"] = n + 1
        if state["n"] < 8:
            return "again"
        walks = LZ.COUNT["walk"] - S["w0"]
        log(f"drawing {'on' if ground else 'off'}: 8 redraws of a still crane, {walks} passes, "
            f"{LZ._GEN[0] - S['g0']} updates, {1000.0 * S['t'] / 8:.0f} ms a redraw")
        check(f"a still crane, drawing {'on' if ground else 'off'}: no pass over the project at each redraw",
              walks == 0, f"{walks} passes in 8 redraws")
        return 0.5
    return fn


S_OFF = _still(False)
S_ON = _still(True)


@step
def s_still_off():
    return S_OFF()


@step
def s_still_on():
    return S_ON()


@step
def s_move_part():
    sc = bpy.context.scene
    LZ = mod("blender.lifting_zones")
    c = next(x for x in mod("blender.lifting").plan(sc).cranes if x.name == S["crane"])
    with LZ.live_look():
        S["fp"] = LZ.fingerprint(sc, c, None)
    ob = next(o for o in sc.objects if o.name.startswith("ENGINE PART"))
    ob.location.z += 0.5                                         # a part moved beside the still crane
    S["moved"] = ob.name
    S["g1"], S["w1"] = LZ._GEN[0], LZ.COUNT["walk"]
    return 0.5                                                   # the main loop updates the project


@step
def s_seen():
    sc = bpy.context.scene
    LZ = mod("blender.lifting_zones")
    c = next(x for x in mod("blender.lifting").plan(sc).cranes if x.name == S["crane"])
    w0 = S["w1"]                                                 # the app's own redraws since the move count
    redraw()
    with LZ.live_look():
        fp = LZ.fingerprint(sc, c, None)
    check("a part moved beside the still crane is seen at the next redraw", fp != S["fp"] and LZ.COUNT["walk"] > w0,
          f"{LZ.COUNT['walk'] - w0} passes, {LZ._GEN[0] - S['g1']} updates, fingerprint changed: {fp != S['fp']}")
    sc.objects[S["moved"]].location.z -= 0.5
    w1 = LZ.COUNT["walk"]

    def later():
        for _ in range(3):
            redraw()
        check("… and once seen, redraws are free again", LZ.COUNT["walk"] - w1 <= 1, f"{LZ.COUNT['walk'] - w1} passes")
        mod("blender.lifting").plan(sc).show_ground = False
        return None
    S["later"] = later
    return 0.5


@step
def s_seen_after():
    S["later"]()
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
