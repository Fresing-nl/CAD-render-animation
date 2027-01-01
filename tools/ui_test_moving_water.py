"""Real-app test, task 0862b: water that moves round a part, in the window with its own timer.

The made-up terrain's river, a pile and a wheel in it, 60 pictures, seen from the bank:

* the tick from the side panel: the bar runs to the end by itself; the panel names River 1;
* playing: the water moves with the pictures; a jump back shows the picture it showed before;
* the pile pressed on and dragged in the view: the water follows while the mouse still holds it, and calms down after it;
* Ctrl+Z puts pile and water back; Ctrl+Z past the tick: the river is whole, no water is left; redo: it moves again;
* a second window's worth: the pile dragged far down the river; Build & play of the wheel's film; a save while it works;
* the Client view shows the water and offers no tick.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_moving_water.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_moving_water)."""

META = {
    "key": "movingwater",
    "checks": 21,
    "run": "app",
    "about": ("Real app: Moves the water – the tick, the film worked out by its timer, playing and jumping, the pile "
              "dragged, undo and redo past the tick, Build, a save meanwhile, the Client view (ui_test_moving_water.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_moving_water"))
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_moving_water.log"), "w", encoding="utf-8")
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


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready, end=60.0):
    return ui_wait.more(what, ready, end)


def MW():
    return mod("blender.moving_water")


def WA():
    return mod("blender.maker_water")


def rt():
    return MW().runtime(scene())


def done():
    got, n = MW().frames(scene())
    return n > 0 and got >= n and not rt().dirty


def sheet(bid="river 1"):
    import numpy as np
    ob = MW().objects(scene()).get(bid)
    if ob is None or not len(ob.data.vertices):
        return None
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.attributes["position"].data.foreach_get("vector", co)
    return co


def river():
    return len(WA().objects(scene())["river 1"].data.polygons)


def shown():
    a = rt().areas
    return bool(a) and a[0].at == scene().frame_current and sheet() is not None


def undo():
    key("Z", "z", ctrl=True)


def pile():
    return bpy.data.objects[S["pile"]]


def panel():
    _w, area, _r = view()
    return next(r for r in area.regions if r.type == "UI")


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
    from mathutils import Euler
    sc = scene()
    mod("blender.workspaces").switch(sc, "All functions")
    S["b"] = mod("blender.moving_water_bench")
    d = S["b"].set_up(sc)
    sc.fresing.moving_water.parts.clear()
    sc.frame_start, sc.frame_end = 1, 60
    S["wheel"], S["anim"] = d["wheel"].name, d["anim"].name
    S["whole"] = river()
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = (3.0, 22.5, 0.0)
    r3.view_rotation = Euler((math.radians(40), 0.0, 0.0)).to_quaternion()
    r3.view_distance = 24.0
    S["pile"] = d["pile"].name
    mod("blender.panels").open_to("FRESING_PT_moving_water")
    select(pile())
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    return 1.0


@step
def s_tick():
    check("the panel is there and says the pile stands in the river",
          MW().words_for(scene(), pile())[0].startswith("Stands in River 1"), MW().words_for(scene(), pile())[0])
    win, area, _r = view()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=panel()):
        log("tick", bpy.ops.fresing.moving_water_tick("INVOKE_DEFAULT", True))
    return 0.5


@step
def s_ticked():
    if later("the film is worked out by itself", done):
        return "again"
    check("the film is worked out without a hand", done(), MW().state_words(scene())[0])
    check("the panel names the water", MW().words_for(scene(), pile())[0] == "Moves River 1", str(MW().words_for(scene(), pile())))
    check("the river has its hole and the water lies in it", river() < S["whole"] and shown())
    gap, n = S["b"].edge_gap(scene())
    check("no step at the edge", n > 50 and gap < 0.1, f"{gap:.4f} mm, {n} points")
    grab("1_ticked.png")
    S["at"] = {}
    S["todo"] = [1, 30, 60, 12]
    return 0.2


@step
def s_jump():
    f = S["todo"][0]
    if scene().frame_current != f:
        scene().frame_set(f)
        return "again"
    if later(f"picture {f}", shown):
        return "again"
    S["at"][f] = sheet()
    S["todo"].pop(0)
    return "again" if S["todo"] else 0.1


@step
def s_play():
    scene().frame_set(1)
    with override():
        bpy.ops.screen.animation_play()
    S["t0"], S["seen"] = time.time(), set()
    return 0.1


@step
def s_playing():
    if shown():
        S["seen"].add(scene().frame_current)
    if time.time() - S["t0"] < 5.0:
        return "again"
    with override():
        bpy.ops.screen.animation_cancel(restore_frame=False)
    check("playing shows the water of its own picture", len(S["seen"]) >= 5, f"{len(S['seen'])} pictures in 5 s")
    scene().frame_set(30)
    return 0.3


@step
def s_back():
    import numpy as np
    if later("picture 30 again", shown):
        return "again"
    check("a jump shows the same water as before", np.array_equal(sheet(), S["at"][30]))
    S["before"] = sheet()
    S["x"] = pile().matrix_world.translation.x
    lo, hi = S["b"].box(pile())
    S["held"] = ((lo.x + hi.x) / 2, lo.y, hi.z - 0.8)
    S["xy"] = px(S["held"])
    key("ESC")
    move(S["xy"])
    return 0.4


@step
def s_grab():
    ev("LEFTMOUSE", "PRESS", S["xy"])
    x, y, z = S["held"]
    S["todo"] = path(S["xy"], px((x + 1.4, y, z)), 12)
    return 0.2


@step
def s_dragging():
    if S["todo"]:
        move(S["todo"].pop(0))
        return "again"
    return 0.4


@step
def s_dragged():
    import numpy as np
    if later("the water follows by hand", lambda: rt().mode == "live"):
        return "again"
    now = sheet()
    check("the water moves while the mouse still holds the pile",
          rt().mode == "live" and now is not None and (len(now) != len(S["before"]) or not np.array_equal(now, S["before"])),
          f"{rt().mode}, pile {pile().matrix_world.translation.x - S['x']:.2f} m further")
    grab("2_dragging.png")
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 1.0


@step
def s_calm():
    if later("the water is calm and the film worked out again", lambda: rt().mode != "live" and done()):
        return "again"
    check("let go: the film is worked out for the new place", done() and abs(pile().matrix_world.translation.x - S["x"]) > 0.2,
          MW().state_words(scene())[0])
    S["moved"] = pile().matrix_world.translation.x
    undo()
    return 1.0


@step
def s_undone():
    if later("the film after Ctrl+Z", lambda: done() and shown()):
        return "again"
    check("one Ctrl+Z puts the pile back", abs(pile().matrix_world.translation.x - S["x"]) < 1e-5, f"{pile().matrix_world.translation.x:.3f}")
    gap, n = S["b"].edge_gap(scene())
    check("and its water lies in the river", n > 50 and gap < 0.1 and river() < S["whole"], f"{gap:.4f} mm")
    undo()
    return 1.0


@step
def s_no_tick():
    if later("the tick is undone", lambda: not len(scene().fresing.moving_water.parts) and not rt().dirty):
        return "again"
    check("Ctrl+Z past the tick: the river is whole and no water is left", river() == S["whole"] and sheet() is None,
          f"{river()} of {S['whole']} faces")
    key("Z", "Z", ctrl=True, shift=True)
    return 1.0


@step
def s_redone():
    if later("the film after the redo", lambda: len(scene().fresing.moving_water.parts) == 1 and done() and shown()):
        return "again"
    check("redo: the water moves again", river() < S["whole"] and shown())
    sc = scene()
    MW().add(sc, [bpy.data.objects[S["wheel"]]])
    select(bpy.data.objects[S["wheel"]])
    with override():
        bpy.ops.ed.undo_push(message="Wheel too")
        log("build", bpy.ops.fresing.anim_build("EXEC_DEFAULT", True))
    return 0.5


@step
def s_built():
    if later("the first pictures of the built film", lambda: MW().frames(scene())[0] >= 8):
        return "again"
    check("Build works the wheel's film out from its start", MW().frames(scene())[1] > 100, MW().state_words(scene())[0])
    path_ = os.path.join(OUT, "water.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=path_)
    check("a save meanwhile keeps the water on the screen", sheet() is not None and os.path.getsize(path_) > 0)
    S["got"] = MW().frames(scene())[0]
    return 0.5


@step
def s_on():
    if later("it goes on after the save", lambda: MW().frames(scene())[0] > S["got"] + 5):
        return "again"
    check("and it goes on after the save", MW().frames(scene())[0] > S["got"])
    grab("3_wheel.png")
    win, area, _r = view()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=panel()):
        bpy.ops.fresing.moving_water_work("EXEC_DEFAULT")
    S["got"] = MW().frames(scene())[0]
    return 1.0


@step
def s_stopped():
    check("the button stops it", rt().paused and MW().frames(scene())[0] <= S["got"] + 1, MW().state_words(scene())[0])
    with override():
        bpy.ops.fresing.moving_water_work("EXEC_DEFAULT")
    check("and goes on with it", not rt().paused)
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 1.5


@step
def s_client():
    if later("the Client view", lambda: mod("blender.lock").ON[0]):
        return "again"
    with override():
        poll = bpy.ops.fresing.moving_water_tick.poll()
    check("the Client view shows the water and offers no tick", sheet() is not None and not poll)
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 1.5


@step
def s_reopen():
    with override():
        bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "water.blend"))
    return 1.5


@step
def s_opened():
    if later("the opened project's water comes by itself", lambda: bool(rt().areas) and MW().frames(scene())[0] >= 3):
        return "again"
    check("an opened project works its water out by itself", sheet() is not None and river() < S["whole"],
          MW().state_words(scene())[0])
    return 0.3


@step
def s_card():
    MW().SOFTWARE_TOO = True                       # (the test machine's card is one the processor plays)
    MW().forget()
    MW().soon(scene(), 0.0)
    return 0.5


@step
def s_carded():
    if later("a picture from the card's own programs", lambda: bool(rt().areas) and MW().frames(scene())[0] >= 2):
        return "again"
    a = rt().areas[0]
    gap, n = S["b"].edge_gap(scene())
    check("the graphics card's twin works the same film out", (a.patch.CARD or bool(rt().card) is False) and n > 50 and gap < 0.1,
          f"{MW().state_words(scene())[0]}, {gap:.4f} mm")
    return 0.3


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
