"""Real-app test, task 0819: big woods in the 3D view of the real app.

A terrain of 1 x 1 km grown over with trees, conifers and bushes (~145,000 plants: a big site by itself), the main 3D view:

* the plants show as squares (one mesh each), the layers themselves draw nothing there; turning the view works nothing out;
* a walk: the squares near the eye follow by themselves (the timer), a few at a time;
* a patch cleared, Ctrl+Z twice, Ctrl+Shift+Z: the plants and their squares are those of that step, no pointer is left
  hanging, and the 3D view draws;
* a saved copy has nothing of it; opened again, the squares are back.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/bw xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_big_woods.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "big_woods",
    "checks": 13,
    "run": "app",
    "about": ("Real app: big woods in the 3D view (task 0819) – ~145,000 plants on 1 x 1 km drawn as squares, a walk they "
              "follow by themselves, turning costs nothing, a cleared patch with Ctrl+Z / Ctrl+Shift+Z, a saved copy "
              "without them, opened again (ui_test_big_woods.py)"),
}

import importlib
import json
import math
import os
import sys
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_big_woods"))
os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_big_woods.log"), "w")
RESULTS, STEPS, S, R = [], [], {}, {"times": {}}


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
    top = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(top + "." + name)


def V():
    return mod("blender.maker_scatter_view")


def MS():
    return mod("blender.maker_scatter")


def step(fn):
    STEPS.append(fn)
    return fn


def view():
    w = bpy.context.window_manager.windows[0]
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    return w, a, next(r for r in a.regions if r.type == "WINDOW")


def look(eye, yaw=0.0, pitch=-6.0):
    from mathutils import Euler, Vector
    rv = view()[1].spaces.active.region_3d
    q = Euler((math.radians(90 + pitch), 0, math.radians(yaw))).to_quaternion()
    rv.view_perspective, rv.view_rotation, rv.view_distance = "PERSP", q, 10.0
    rv.view_location = Vector(eye) + q @ Vector((0, 0, -10.0))


def draw(name=""):
    w, a, r = view()
    a.tag_redraw()
    with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=r):
        t0 = time.perf_counter()
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        took = time.perf_counter() - t0
        if name:
            bpy.ops.screen.screenshot(filepath=os.path.join(OUT, "img", name + ".png"))
    return took


def key(t, **mods):
    w, a, r = view()
    x, y = r.x + r.width // 2, r.y + r.height // 2
    w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    w.event_simulate(type=t, value="PRESS", x=x, y=y, **mods)
    w.event_simulate(type=t, value="RELEASE", x=x, y=y, **mods)


def plants():
    sc = bpy.context.scene
    return sum(MS().count(sc, ly.id) for ly in MS().live(sc).layers)


def in_squares():
    return sum(len(ob.data.vertices) for ob in V().squares(bpy.context.scene).values())


def settled():
    sc = bpy.context.scene
    got = V().view_eye(sc)
    return bool(V().squares(sc)) and got is not None and not V()._due(sc, *got)


def eyes():
    return {k: tuple(V()._sock(ob.modifiers[V().MOD], "Eye").value) for k, ob in V().squares(bpy.context.scene).items()}


def hanging():
    """Objects or meshes of the squares that are no longer in the file (what stops Blender after an undo)."""
    known = {o.as_pointer() for o in bpy.data.objects} | {m.as_pointer() for m in bpy.data.meshes}
    known |= {c.as_pointer() for c in bpy.data.collections}
    bad = 0
    for c in bpy.data.collections:
        for ob in c.objects:
            bad += ob.as_pointer() not in known or (ob.data is not None and ob.type == "MESH" and ob.data.as_pointer() not in known)
    for ob in V().squares(bpy.context.scene).values():
        for name in ("Near", "Crowns"):
            col = V()._sock(ob.modifiers[V().MOD], name).value
            bad += col is None or col.as_pointer() not in known
    return bad


@step
def s_grow():
    key("ESC")
    sc = bpy.context.scene
    MT, C = mod("blender.maker_terrain"), mod("core.scatter")
    t = MT.make(sc, 1000.0, 1000.0, 1.0)
    X, Y = t.grid(t._all())
    for k in ("broadleaf", "conifer", "bush"):
        ly = MS().add_layer(sc, k)
        t.channels[C.PREFIX + ly.id][:] = (np.hypot(X, Y) > 40.0).astype(np.float32)
    t.touch()
    MT.update(sc)
    look((0.0, -30.0, 6.0))
    bpy.ops.ed.undo_push(message="Grown")
    S["n"] = plants()
    return 0.5


@step
def s_there():
    if ui_wait.more("the squares are right for the eye", settled):
        return "again"
    sc = bpy.context.scene
    n = len(V().squares(sc))
    check("a big site by itself: the plants stand in squares", S["n"] > 100_000 and n > 100 and in_squares() == S["n"],
          f"{S['n']} plants, {n} squares")
    check("the layers draw nothing beside them", all(
        MS().get_input(ob.modifiers[MS().MOD], "Hide in view") for ob in MS().layer_objects(sc).values()))
    R["times"]["draw"] = draw("stand")
    S["eyes"] = eyes()
    look((0.0, -30.0, 6.0), yaw=120.0)
    return 0.8


@step
def s_turned():
    draw()
    check("turning the view works nothing out", eyes() == S["eyes"])
    look((0.0, -230.0, 6.0))
    S["follow"] = []
    orig = V().follow

    def timed(scene):
        t0 = time.perf_counter()
        more = orig(scene)
        S["follow"].append((time.perf_counter() - t0) * 1000.0)
        return more
    S["orig"], V().follow = orig, timed
    return 0.3


@step
def s_walked():
    if ui_wait.more("the squares followed the walk", settled):
        return "again"
    V().follow = S["orig"]
    now = eyes()
    n = sum(now[k] != S["eyes"][k] for k in now)
    ms = [x for x in S["follow"] if x > 1.0]
    R["times"]["follow_ms"] = [round(x) for x in ms]
    check("a walk of 200 m: the squares near the eye follow by themselves", n > 10, f"{n} squares again")
    check("... a few at a time", len(ms) >= 2, f"{len(ms)} pieces, the longest {max(ms or [0]):.0f} ms")
    draw("walked")
    sc = bpy.context.scene
    MT, C = mod("blender.maker_terrain"), mod("core.scatter")
    S["counts"] = [plants()]
    for x in (0.0, 120.0):                                      # two patches cleared, an undo step each
        t = MT.current(sc)
        for ly in MS().live(sc).layers:
            t.channel_dab(C.PREFIX + ly.id, x, -150.0, 40.0, 1.0, True)
        MT.update(sc)
        bpy.ops.ed.undo_push(message=f"Cleared {x:.0f}")
        S["counts"].append(plants())
    check("two patches cleared: their squares too", S["counts"][0] > S["counts"][1] > S["counts"][2] == in_squares(),
          str(S["counts"]))
    draw("cleared")
    key("Z", ctrl=True)
    return 0.5


def back(n, what):
    if ui_wait.more(what, lambda: plants() == S["counts"][n] and settled()):
        return "again"
    took = draw()
    check(what, in_squares() == S["counts"][n] and not hanging(), f"{plants()} plants, {in_squares()} in squares, "
          f"{hanging()} hanging, drawn in {took:.1f} s")
    return None


@step
def s_undo1():
    if back(1, "Ctrl+Z: the second patch grown again"):
        return "again"
    key("Z", ctrl=True)
    return 0.5


@step
def s_undo2():
    if back(0, "Ctrl+Z again: the first one too"):
        return "again"
    key("Z", ctrl=True, shift=True)
    return 0.5


@step
def s_redo():
    if back(1, "Ctrl+Shift+Z: cleared again"):
        return "again"
    path = os.path.join(OUT, "woods.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    with bpy.data.libraries.load(path) as (src, _dst):
        left = [n for kind in ("objects", "meshes", "collections", "node_groups", "materials") for n in getattr(src, kind)
                if n.startswith("FR woods")]
        layers = [n for n in src.objects if n.startswith("FR plants")]
    check("a saved project has nothing of the squares", not left and len(layers) == 3, f"{left[:3]} {len(layers)} layers")
    check("... and they are still here", in_squares() == S["counts"][1])
    S["path"] = path
    return 0.3


@step
def s_open():
    bpy.ops.wm.open_mainfile(filepath=S["path"])
    return 1.5


@step
def s_opened():
    if ui_wait.more("the opened project's squares", settled):
        return "again"
    check("opened again: the same plants in squares", in_squares() == plants() == S["counts"][1], f"{plants()}")
    took = draw("opened")
    check("... drawn, nothing hanging", not hanging(), f"{took:.1f} s")
    return 0.3


@step
def s_finish():
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_big_woods.json"), "w"), indent=1, default=str)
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
        return ui_wait.AGAIN
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
