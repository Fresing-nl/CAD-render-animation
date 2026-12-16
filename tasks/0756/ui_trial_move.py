"""Study 0756 part A – the building drag tried in the real app (PROTOTYPE ``fresing.ws_move_building``).

The test mill is imported, the Surroundings maker opens, a hilly terrain is made and three buildings stand on it (the
hall round the mill, an office, a store at 25°). The view looks from above. Then the store is taken hold of by a press
and dragged 6 m to the left in 40 mouse steps, R is pressed 6 times (a quarter turn) and the mouse is let go.

Measured: for every mouse step the time until the next picture was drawn (event -> tool -> picture) = pictures per
second; the step's own Python time; the release (walls, aprons, ground made again). With ``TRIAL_BIG=<n>`` a stand-in
for a big model (n small objects) is loaded first; ``TRIAL_RIGID=1`` forces the real building to follow even then.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/t0756 xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tasks/0756/ui_trial_move.py
"""

import importlib
import json
import math
import os
import subprocess
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", "/tmp/t0756")
BIG = int(os.environ.get("TRIAL_BIG", "0"))
TAG = os.environ.get("TRIAL_TAG", f"big{BIG}")
os.makedirs(OUT, exist_ok=True)
S, R, STEPS = {}, {"big": BIG}, []


def log(*a):
    print("[TRIAL]", *a, flush=True)


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def MW():
    return mod("blender.maker_window")


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS"):
    w = mwin()
    if w is None:
        w = bpy.context.window_manager.windows[0]
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
        kind = "WINDOW"
    else:
        a = MW().area_of(w)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def ev(t, v="PRESS", x=0, y=0, **mods):
    mwin().event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def screen_xy(p):
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


def shot(name):
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    path = os.path.join(OUT, f"{TAG}_{name}.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    w = mwin()
    if w is not None:
        H = bpy.context.window_manager.windows[0].height
        subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage",
                        "-resize", "50%", path[:-4] + ".jpg"], check=False)
        os.remove(path)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    p = bpy.context.preferences
    p.use_preferences_save = False
    p.system.use_region_overlap = False
    w = bpy.context.window_manager.windows[0]
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    w.event_simulate(type="ESC", value="PRESS", x=a.x + 30, y=a.y + 30)
    w.event_simulate(type="ESC", value="RELEASE", x=a.x + 30, y=a.y + 30)
    mod("blender.workspaces").use_all(bpy.context.scene)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_mill.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    return "again" if bpy.context.scene.fresing.model_count == 0 else 0.5


@step
def s_big():
    if BIG:
        import numpy as np
        t0 = time.perf_counter()
        coll = bpy.data.collections.new("Big model stand-in")
        bpy.context.scene.collection.children.link(coll)
        meshes = []
        for i in range(max(1, BIG // 20)):
            me = bpy.data.meshes.new(f"part {i}")
            v = (np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]],
                          float) * 0.1).tolist()
            me.from_pydata(v, [], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            meshes.append(me)
        rng = np.random.default_rng(1)
        for i in range(BIG):
            ob = bpy.data.objects.new(f"obj {i}", meshes[i % len(meshes)])
            ob.location = (float(rng.uniform(-12, 12)), float(rng.uniform(-9, 9)), float(rng.uniform(0, 5)))
            coll.objects.link(ob)
        R["big_make_s"] = time.perf_counter() - t0
    if os.environ.get("TRIAL_RIGID"):
        mod("blender.ops_maker_move").RIGID_LIMIT = 10 ** 9
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    return 0.5


@step
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    sc = bpy.context.scene
    W = mod("core.workshop")
    St = mod("core.workshop_site")
    MT = mod("blender.maker_terrain")
    sc.fresing.maker.tab = "OUTDOOR"
    t = MT.make(sc, 160.0, 160.0, 0.5, centre=(15.0, 20.0))
    t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=18.0, centre=(0.0, 0.0))
    MT.update(sc)
    ws = W.rectangle(26.0, 20.0, 7.0, "pitched", 10.0, name="Hall")
    St.move_building(ws, St.buildings(ws)[0], -13.0, -10.0)
    St.add_building(ws, "office", at=(35.0, -2.0))
    St.add_building(ws, "store", at=(5.0, 42.0), turn=25.0)
    for b in St.buildings(ws):
        if b.name != "Hall":
            St.set_level(ws, b, St.fit_level(t, b).level)
    mod("blender.maker_workshop").new_from(sc, ws)
    from mathutils import Quaternion, Vector
    a = MW().area_of(mwin())
    rv = a.spaces.active.region_3d
    rv.view_perspective = "ORTHO"
    rv.view_rotation = Quaternion((1, 0, 0, 0))
    rv.view_location = Vector((10.0, 18.0, 0.0))
    rv.view_distance = 95.0
    R["objects"] = len(bpy.data.objects)
    return 1.5


def picture_ms(n=10):
    """One picture of the maker's view, nothing changed (the floor of every picture on this machine)."""
    w = mwin()
    a = MW().area_of(w)
    r = region(a)
    t0 = time.perf_counter()
    for _ in range(n):
        r.tag_redraw()
        with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=r):
            bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
    return round((time.perf_counter() - t0) / n * 1000, 1)


@step
def s_tool():
    R["view_picture_ms"] = picture_ms()
    shot("1_before")
    St = mod("core.workshop_site")
    ws = mod("blender.maker_workshop").get(bpy.context.scene)
    store = next(b for b in St.buildings(ws) if b.name == "Store")
    S["store"] = store.middle
    with ov("WINDOW"):
        r = bpy.ops.fresing.ws_move_building("INVOKE_DEFAULT")
    log("tool", r)
    x, y = screen_xy(store.middle)
    S["xy"] = (x, y)
    ev("MOUSEMOVE", "NOTHING", x, y)
    return 0.5


@step
def s_press():
    shot("2_hover")
    x, y = S["xy"]
    ev("LEFTMOUSE", "PRESS", x, y)
    S["i"] = 0
    S["draws0"] = len(mod("blender.ops_maker_move").TIMES["draws"])
    if os.environ.get("TRIAL_PROFILE"):
        import cProfile
        S["prof"] = cProfile.Profile()
        S["prof"].enable()
    return 0.3


N = 40


def drag_loop():
    """One mouse step at a time; the next only after a picture was drawn for it: pictures per second."""
    T = mod("blender.ops_maker_move").TIMES
    i = S["i"]
    if i and len(T["draws"]) <= S["seen"] and time.perf_counter() - S["t_sent"] < 5.0:
        return 0.001
    if i:
        S["lat"].append(time.perf_counter() - S["t_sent"])
    if i == N:
        S["t_end"] = time.perf_counter()
        bpy.app.timers.register(driver, first_interval=0.1)
        return None
    if i == 0:
        S["t0"], S["lat"] = time.perf_counter(), []
    sx, sy = screen_xy((S["store"][0] - 6.0 * (i + 1) / N, S["store"][1]))
    S["seen"] = len(T["draws"])
    S["t_sent"] = time.perf_counter()
    ev("MOUSEMOVE", "NOTHING", sx, sy)
    S["i"] = i + 1
    return 0.0


@step
def s_drag():
    bpy.app.timers.register(drag_loop, first_interval=0.05)
    return "loop"


@step
def s_turn():
    T = mod("blender.ops_maker_move").TIMES
    lat = sorted(S["lat"])
    if S.get("prof"):
        import io
        import pstats
        S["prof"].disable()
        buf = io.StringIO()
        pstats.Stats(S["prof"], stream=buf).sort_stats("tottime").print_stats(18)
        open(os.path.join(OUT, f"{TAG}_profile.txt"), "w").write(buf.getvalue())
    R["mode"] = T["mode"]
    R["pictures_per_second"] = round(N / (S["t_end"] - S["t0"]), 1)
    R["step_to_picture_ms"] = {"median": round(lat[len(lat) // 2] * 1000, 1), "worst": round(lat[-1] * 1000, 1)}
    st = sorted(T["steps"])
    R["tool_step_ms"] = {"median": round(st[len(st) // 2] * 1000, 2), "worst": round(st[-1] * 1000, 2)}
    shot("3_dragging")
    x, y = screen_xy((S["store"][0] - 6.0, S["store"][1]))
    for _ in range(6):
        ev("R", "PRESS", x, y)
        ev("R", "RELEASE", x, y)
    ev("MOUSEMOVE", "NOTHING", x + 1, y)
    return 0.5


@step
def s_release():
    shot("4_turned")
    x, y = screen_xy((S["store"][0] - 6.0, S["store"][1]))
    ev("LEFTMOUSE", "RELEASE", x + 1, y)
    return 2.0


@step
def s_after():
    T = mod("blender.ops_maker_move").TIMES
    R["release_s"] = T["release_s"]
    St = mod("core.workshop_site")
    ws = mod("blender.maker_workshop").get(bpy.context.scene)
    store = next(b for b in St.buildings(ws) if b.name == "Store")
    R["store_moved_to"] = [round(v, 2) for v in store.middle]
    R["store_from"] = [round(v, 2) for v in S["store"]]
    R["help_line"] = MW().HELP["text"]
    shot("5_after")
    ev("ESC", "PRESS", *S["xy"])
    return 0.5


@step
def s_end():
    json.dump(R, open(os.path.join(OUT, f"trial_{TAG}.json"), "w"), indent=1, default=str)
    log("RESULT", json.dumps(R, default=str))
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
        S["again"] = S.get("again", 0) + 1
        return 0.25 if S["again"] < 120 else None
    S["again"] = 0
    _i[0] += 1
    if r == "loop":
        return None
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
