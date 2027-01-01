"""Real-app test, task 0905e2: a train put on the track, sent along it with clicks, driven by hand.

A line with a yard of three tracks, seen from above: Put it on the track… (the outline, R, a click), Send it… with nothing selected (three clicks: the
train, the place, Enter; one more stop and Backspace), a stop dragged to another track and one Ctrl+Z, the wheel over it, Build and every wheel on its
rail, an arrow key drives it, Enter keeps the drive, the Client view takes no press.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_rail_drive.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_rail_drive)."""

META = {
    "key": "raildrive",
    "secs": 210,  # Provisional budget from maker_rails + drive_live until the first recorded UI run.
    "checks": 28,
    "run": "app",
    "about": ("Real app: trains on tracks – put one down, three clicks send it, a stop dragged to another track, the wheel, Build with every wheel on its "
              "rail, driven with an arrow key, one Ctrl+Z per edit, the Client view (ui_test_rail_drive.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_rail_drive"))
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_rail_drive.log"), "w", encoding="utf-8")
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


def T():
    return mod("blender.rail_drive")


def V():
    return mod("blender.drive_view")


def item():
    return T().active(scene())


def trip():
    return T().read(item())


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


def later(what, ready):
    return ui_wait.more(what, ready)


def click(xy):
    move(xy)
    ev("LEFTMOUSE", "PRESS", xy)
    ev("LEFTMOUSE", "RELEASE", xy)


def on(track, m):
    """The window pixel of a metre of a track."""
    import numpy as np
    return px(mod("blender.rails").worked(scene()).tracks[track].at(np.array([float(m)])).mid[0])


def the_line():
    return next(ln for _s, ln in V().lines(bpy.context) if ln.active)


def dot_px(what):
    return px(next(d for d in the_line().dots if d.id[:len(what)] == what).at)


def hover():
    got = V().STATE["hover"]
    return got[2].id if got is not None and got[2] is not None else ("line",) if got is not None else None


def undo():
    key("ESC")
    key("Z", "z", ctrl=True)


def button(name):
    win, area, _r = view()
    side = next(r for r in area.regions if r.type == "UI")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        log("button", name, getattr(bpy.ops.fresing, name)("INVOKE_DEFAULT", True))


def look(at, dist, up=48, turn=0):
    from mathutils import Euler
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location, r3.view_distance = at, dist
    r3.view_rotation = Euler((math.radians(up), 0.0, math.radians(turn))).to_quaternion()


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
    sc = scene()
    mod("blender.workspaces").switch(sc, "All functions")
    rails, M, N = mod("blender.rails"), mod("core.rail_make"), mod("core.rail_net")
    net = N.Net("NL", (N.Track("t1", ((-170.0, 0.0), (250.0, 0.0)), use="side"),))
    net, tracks, _nodes = M.yard(net, "t1", 105.0, 3, 90.0)
    S["tracks"] = tracks
    rails.put(sc, net)
    sc.fresing.train_wagons = 2
    mod("blender.panels").open_to("FRESING_PT_drive")
    mod("blender.ui").fold_set("trains", True)
    look((95.0, 10.0, 0.0), 185.0, 40, 60)
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    return 1.5


@step
def s_put():
    move(on("t1", 60.0))
    button("train_put")
    return 0.4


@step
def s_put_aim():
    if later("the tool runs", lambda: V().STATE["tool"] is not None):
        return "again"
    check("Put it on the track… runs in the view", V().STATE["tool"] is not None)
    move(on("t1", 95.0))
    return 0.5


@step
def s_put_turn():
    tl = V().STATE["tool"]
    check("the train's outline lies on the track", tl.place is not None and tl.line is not None and abs(tl.place.m - 95.0) < 1.5, str(tl.place))
    key("R", "r")
    return 0.3


@step
def s_put_click():
    check("R turns it round", V().STATE["tool"].way == -1)
    key("R", "r")
    return 0.4


@step
def s_put_clicked():
    check("... and back", V().STATE["tool"].way == 1)
    click(on("t1", 95.0))
    return 1.0


@step
def s_put_done():
    if later("the train stands there", lambda: len(T().items(scene())) == 1):
        return "again"
    it = item()
    check("a click: the train stands on the track", it is not None and len(T().cars(scene(), it)) == 3 and abs(trip().at.m - 95.0) < 1.5, it and it.trip)
    check("… and is selected", bpy.context.view_layer.objects.active == T().cars(scene(), it)[0])
    grab("1_put.png")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None
    with override():
        bpy.ops.ed.undo_push(message="Ready 2")
    button("train_send")
    return 0.6


@step
def s_three_1():
    if later("the tool runs", lambda: V().STATE["tool"] is not None):
        return "again"
    check("nothing selected: it asks for the train", "Click the train" in " ".join(V().beside(bpy.context)), str(V().beside(bpy.context)))
    from mathutils import Vector
    ob = T().cars(scene(), item())[1]
    click(px(ob.matrix_world.translation + Vector((0, 0, 3.0))))
    return 0.6


@step
def s_three_2():
    tl = V().STATE["tool"]
    check("a click on a wagon takes its train", tl is not None and tl.item_name == item().name, str(V().beside(bpy.context)))
    move(on(S["tracks"][-1], 190.0))
    return 0.5


@step
def s_three_look():
    said = " ".join(V().beside(bpy.context))
    check("the way and the time show before the click", " m" in said and " s" in said and len(V().STATE["tool"].line.way) > 20, said)
    V().redraw()
    return 0.6                                             # (drawn with it, before the picture is taken)


@step
def s_three_picture():
    grab("2_send.png")
    click(on(S["tracks"][-1], 190.0))
    return 0.5


@step
def s_three_more():
    check("a click is a place", len(V().STATE["tool"].trip.goals) == 1)
    click(on("t1", 200.0))
    return 0.5


@step
def s_three_back():
    check("another click is another stop", len(V().STATE["tool"].trip.goals) == 2)
    key("BACK_SPACE")
    return 0.4


@step
def s_three_enter():
    check("Backspace takes the last one back", len(V().STATE["tool"].trip.goals) == 1)
    key("RET")
    return 0.9


@step
def s_sent():
    a = mod("blender.animation").active(scene())
    g = trip().goals
    check("Enter: it goes to that track", len(g) == 1 and g[0].track == S["tracks"][-1] and abs(g[0].m - 190.0) < 1.5, str(g))
    check("… and is in the animation", a is not None and [b.kind for b in a.blocks] == ["TRAIN"] and abs(a.blocks[0].duration - T().ride_of(scene(), item()).seconds) < 0.05)
    check("the tool has ended", V().STATE["tool"] is None)
    S["m"] = g[0].m
    move(dot_px(("goal", 0)))
    return 0.6


@step
def s_hover():
    if later("the stop under the mouse is seen", lambda: hover() == ("goal", 0)):
        return "again"
    check("the mouse over a stop sees it, no button first", hover() == ("goal", 0), str(hover()))
    grab("3_hover.png")
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["todo"] = path(S["xy"], on(S["tracks"][0], 90.0))
    return 0.15


@step
def s_drag():
    if S["todo"]:
        move(S["todo"].pop(0))
        return "again"
    return 0.3


@step
def s_dragging():
    check("nothing is written while it is held", trip().goals[0].m == S["m"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.6


@step
def s_dragged():
    g = trip().goals[0]
    check("let go: the stop lies on the other track", g.track == S["tracks"][0] and abs(g.m - 90.0) < 2.0, str(g))
    undo()
    return 0.9


@step
def s_drag_undone():
    g = trip().goals[0]
    check("one Ctrl+Z puts it back", g.track == S["tracks"][-1] and g.m == S["m"], str(g))
    move(dot_px(("goal", 0)))
    return 0.6


@step
def s_wheel():
    if later("the stop is seen again", lambda: hover() == ("goal", 0)):
        return "again"
    for _ in range(3):
        ev("WHEELUPMOUSE", "PRESS", S["xy"])
    return 0.4


@step
def s_wheel_kept():
    if later("the wheel's value is kept", lambda: V().STATE["hold"] is None):
        return "again"
    check("three notches: it stands 3 s", trip().goals[0].wait == 3.0, str(trip().goals[0].wait))
    with override():
        bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    return 1.5


@step
def s_built():
    import numpy as np
    sc = scene()
    a = mod("blender.animation").active(sc)
    got = T().test_check(sc, item(), 6)
    check("built: every wheel on its rail", got["beside"] < 0.003 and got["wheels"] > 100, str(got))
    sc.frame_set(int(a.blocks[0].duration * int(a.fps)))
    p = T().ride_of(sc, item()).on([a.blocks[0].duration]).body(0)[0][0]
    check("at the end it stands at its stop", np.linalg.norm(np.array(T().cars(sc, item())[0].matrix_world.translation) - p) < 0.01)
    grab("4_built.png")
    return 0.5


@step
def s_live():
    with override():
        mod("blender.animation").clear_keys(scene())
        bpy.ops.ed.undo_push(message="Ready 3")
    button("train_live")
    return 0.6


@step
def s_live_go():
    L = mod("blender.drive_live")
    if later("driving by hand runs", lambda: L.RUN["live"] is not None):
        return "again"
    check("Drive it yourself… runs", L.RUN["live"] is not None)
    ev("UP_ARROW", "PRESS", S["xy"])
    S["till"] = time.time() + 45.0            # (a slow machine shows few pictures a second, and each counts for so much time only)
    return 0.2


@step
def s_live_going():
    live = mod("blender.drive_live").RUN["live"]
    if live is not None and live.metres < 12.0 and time.time() < S["till"]:
        return "again"
    check("the arrow key drives it, the turnout ahead is named", live is not None and live.metres > 5.0, live and f"{live.metres:.1f} m, {live.said()}")
    grab("5_live.png")
    ev("UP_ARROW", "RELEASE", S["xy"])
    key("RET")
    return 1.0


@step
def s_live_kept():
    it = item()
    check("Enter keeps the drive", bool(it.hand) and it.plays == "HAND" and T().ride_of(scene(), it).seconds > 1.0)
    check("everything was drawn", not V().STATS, str(V().STATS))
    grab("6_kept.png")
    undo()
    return 0.9


@step
def s_live_undone():
    check("one Ctrl+Z takes it back", item() is not None and not item().hand and len(trip().goals) == 1)
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 0.8


@step
def s_client():
    check("the Client view drives nothing", not bpy.ops.fresing.train_send.poll() and not bpy.ops.fresing.train_put.poll())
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
