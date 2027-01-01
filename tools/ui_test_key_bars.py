"""Real-app test, task 0856c (study 0601): keys on the bars – the time line drawn as States.

A new project starts in States. Test crane, four poses, two cameras: Lifted 3 s, Reached 6 s, Home 10 s, Front 4 s, an
orbit 5 – 7 s, built. With the mouse: the hover words; a key dragged (a ghost, nothing written; released it is moved
and built again) and one Ctrl+Z; Ctrl + drag = the same pose again; X over a key; Esc; a release that never came (the
next press ends the drag); an undo from elsewhere in the middle; a drag held at the right end scrolls the time line;
the empty time line stays Blender's; Moves / States in the header. The redraw time with 60 steps, still and while a key is
dragged.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_key_bars.py
Screenshots and ui_test_key_bars.log go to $UITEST_OUT (default ~/fresing_ui_test_key_bars). KEY_BARS_GUIDE=1: the
pictures of the guide too; KEY_BARS_BIG=<n>: the redraw time beside n objects.
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "key_bars",
    "checks": 29,
    "run": "app",
    "about": ("Real app: keys on the bars (task 0856c) – the time line as States: a key dragged with the mouse, Ctrl + "
              "drag, X, Esc, a lost release, an undo in the middle, scrolling at the side, the redraw time with 60 steps "
              "(ui_test_key_bars.py)"),
}

import math
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
import steady  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_key_bars"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_key_bars.log"), "w")
RESULTS = []
STATE = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    sidebar = next(r for r in area.regions if r.type == "UI")
    return win, area, region, sidebar


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(_idname, **kw):
    """Call an operator like a button press (EXEC, with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)("EXEC_DEFAULT", True, **kw)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def said():
    return bpy.context.scene.fresing.last_message


def anim():
    return mod("blender.animation")


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def bars_mod():
    return mod("blender.anim_bars")


def timeline():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if bars_mod().is_timeline(a))
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def placed():
    """{list row: (window x0, x1, y middle)} of the bars as the time line has them now."""
    win, area, region = timeline()
    sc = bpy.context.scene
    lay, view, _bars = bars_mod().layout(region, sc, anim().active(sc))
    STATE["lay"] = lay
    return {p.bar.index: (region.x + p.x0, region.x + p.x1, region.y + (p.y0 + p.y1) / 2) for p in lay.placed}


def ev(kind, value, x, y, **kw):
    win = timeline()[0]
    win.event_simulate(type=kind, value=value, x=int(x), y=int(y), **kw)


def grab(name, area=None, full=False):
    win, ar, region = timeline()
    ar = area or ar
    path = os.path.join(OUT, "_full.png")
    ar.tag_redraw()
    with bpy.context.temp_override(window=win, area=ar, region=region):       # what is there now, not one draw ago
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    subprocess.run(["import", "-window", "root", path], check=False)
    if full:
        subprocess.run(["cp", path, os.path.join(OUT, name)], check=False)
        return os.path.join(OUT, name)
    top = win.height - (ar.y + ar.height)
    out = os.path.join(OUT, name)
    subprocess.run(["convert", path, "-crop", f"{ar.width}x{ar.height}+{ar.x}+{top}", "+repage", out], check=False)
    return out


def tl_redraw():
    timeline()[1].tag_redraw()


def undo():
    win, area, region = timeline()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        return bpy.ops.ed.undo()


def ks():
    return mod("blender.key_states")


def key_at(index):
    """(window x, y) of step ``index``'s key (of what plays: its middle)."""
    win, area, region = timeline()
    sc = bpy.context.scene
    lay, view, _bars = bars_mod().layout(region, sc, anim().active(sc))
    p = next(p for p in lay.placed if p.bar.index == index)
    STATE["lay"] = lay
    return region.x + (p.key if p.key is not None else (p.x0 + p.x1) / 2), region.y + (p.y0 + p.y1) / 2


def px(seconds):
    """That many seconds in px as the time line is zoomed now."""
    return seconds * bars_mod().View(timeline()[2], 25).px_per_s


def times():
    return [(round(b.start, 2), round(b.start + b.duration, 2)) for b in anim().active(bpy.context.scene).blocks]


def pose_of(name):
    return next(i for i, b in enumerate(anim().active(bpy.context.scene).blocks) if b.pose == name)


def move(x, y, **kw):
    ev("MOUSEMOVE", "NOTHING", x, y, **kw)


def ghost():
    return bars_mod().STATE["ghost"]


@step
def s_start():
    win, area, region, sb = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    check("a new project draws its steps as States", bpy.context.scene.fresing.bars_view == "STATES")
    with override():
        res = bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_film():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    from mathutils import Vector
    tour, joints, states = mod("blender.tour"), mod("blender.joints"), mod("blender.states")
    tour._boom_joint(sc)
    trolley = tour._ob(sc, "TROLLEY.ASM")
    joints.create(sc, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=tour._ob(sc, "BOOM.ASM"), name="Trolley")
    for name, (boom, run) in {"Home": (0.0, 0.0), "Lifted": (0.5, 0.0), "Reached": (0.5, 0.25)}.items():
        joints.set_value(joints.find(sc, "Boom"), boom)
        joints.set_value(joints.find(sc, "Trolley"), run)
        bpy.context.view_layer.update()
        states.save_pose(sc, name)
    cam = mod("blender.cameras").add_camera(sc, "ISO", name="Front")
    cam = cam if isinstance(cam, bpy.types.Object) else next(o for o in sc.objects if o.type == "CAMERA")
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Pick and place", "25", 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    for name, t in (("Lifted", 3.0), ("Reached", 6.0), ("Home", 10.0)):
        ks().drop(sc, a, ks().pose(name), t)
    ks().drop(sc, a, ks().camera(cam), 4.0)
    ks().drop(sc, a, ks().orbit(math.pi / 2, 2.0), 5.0)
    a.blocks_index = 0
    check("a film of five steps, built", op("fresing.anim_build") == {"FINISHED"} and times() ==
          [(0, 3), (3, 6), (6, 10), (0, 4), (5, 7)], f"{times()} {said()}")
    sc.frame_set(1)
    tl_redraw()
    return 1.0


@step
def s_settle():
    """After Build the time line zooms to the animation's frames a moment later: wait until its scale holds."""
    v = round(bars_mod().View(timeline()[2], 25).px_per_frame, 3)
    if STATE.get("ppf") != v:
        STATE["ppf"] = v
        return "wait"
    return 0.3


@step
def s_drawn():
    x, y = key_at(1)
    lay = STATE["lay"]
    check("drawn as States: the machine in one row, the camera in another, with names",
          lay.states and lay.rows == 2 and lay.text and not lay.hidden, f"{lay.rows} rows of {lay.row_h:.0f} px")
    grab("tl_states.png")
    if os.environ.get("KEY_BARS_GUIDE"):
        grab("key_bars.png")
    STATE["at"] = (x, y)
    move(x, y)
    return 0.5


@step
def s_hover():
    st = bars_mod().STATE
    check("the mouse over a key", (st["hover"], st["part"]) == (1, "KEY"), f"{st}")
    grab("tl_hover.png")
    x, y = STATE["at"]
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x + px(1.0), y)
    move(x + px(2.0) + 2, y)
    return 0.5


@step
def s_drag():
    g = ghost()
    check("a key dragged 2 s: a ghost at 8 s, nothing written yet", g is not None and g.at == 8.0
          and times()[1] == (3, 6), f"{g and (g.at, g.words)} {times()}")
    grab("tl_drag.png")
    x, y = STATE["at"]
    ev("LEFTMOUSE", "RELEASE", x + px(2.0) + 2, y)
    return 1.0


@step
def s_dropped():
    sc = bpy.context.scene
    check("released: Reached at 8 s, Home's move from there", times()[1:3] == [(3, 8), (8, 10)], f"{times()}")
    check("built again at once", not anim().is_stale(sc) and "built again" in said(), said())
    check("the drag is over", bars_mod().STATE["busy"] is None and ghost() is None)
    check("one Ctrl+Z", undo() == {"FINISHED"})
    return 1.0


@step
def s_undone():
    check("… puts it back", times()[1:3] == [(3, 6), (6, 10)], f"{times()}")
    x, y = STATE["at"] = key_at(0)
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y, ctrl=True)
    move(x + px(2.0), y, ctrl=True)
    move(x + px(5.0), y, ctrl=True)
    return 0.5


@step
def s_copy():
    grab("tl_copy.png")
    check("Ctrl + drag: the same pose again", ghost() is not None and ghost().at == 8.0 and len(times()) == 5,
          f"{ghost() and ghost().words}")
    x, y = STATE["at"]
    ev("LEFTMOUSE", "RELEASE", x + px(5.0), y, ctrl=True)
    return 1.0


@step
def s_copied():
    a = anim().active(bpy.context.scene)
    check("released: Lifted stands at 3 s and at 8 s", [round(b.start + b.duration, 2) for b in a.blocks
                                                       if b.pose == "Lifted"] == [3.0, 8.0], f"{times()}")
    x, y = STATE["at"] = key_at(a.blocks_index)
    move(x, y)
    ev("X", "PRESS", x, y)
    ev("X", "RELEASE", x, y)
    return 1.0


@step
def s_removed():
    check("X over its key takes it off, the chain closes", times()[:3] == [(0, 3), (3, 6), (6, 10)]
          and len(times()) == 5, f"{times()} {said()}")
    x, y = STATE["at"] = key_at(1)
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x + px(1.0), y)
    move(x + px(1.5), y)
    ev("ESC", "PRESS", x + px(1.5), y)
    ev("ESC", "RELEASE", x + px(1.5), y)
    return 0.6


@step
def s_escaped():
    check("Esc: nothing moved", times()[1] == (3, 6) and bars_mod().STATE["busy"] is None, f"{times()}")
    x, y = STATE["at"]
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x + px(1.0), y)
    move(x + px(1.5), y)
    return 0.5


@step
def s_lost():
    check("(a drag is going on)", bars_mod().STATE["busy"] == 1)
    win, area, region = timeline()                          # its release never came: the next press ends it
    ev("LEFTMOUSE", "PRESS", region.x + region.width / 2, region.y + region.height - 8)
    ev("LEFTMOUSE", "RELEASE", region.x + region.width / 2, region.y + region.height - 8)
    return 0.6


@step
def s_lost_over():
    check("a lost release: the next press ends the drag, nothing moved", bars_mod().STATE["busy"] is None
          and times()[1] == (3, 6), f"{times()}")
    x, y = STATE["at"] = key_at(1)
    a = anim().active(bpy.context.scene)
    a.blocks_index = 2
    with override():
        bpy.ops.ed.undo_push(message="Another step picked")
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x + px(1.0), y)
    move(x + px(1.5), y)
    return 0.5


@step
def s_undo_between():
    STATE["held"] = bars_mod().STATE["busy"]
    undo()                                                   # from elsewhere (another window), while the button is held
    x, y = STATE["at"]
    move(x + px(2.0), y)
    ev("LEFTMOUSE", "RELEASE", x + px(2.0), y)
    return 0.6


@step
def s_undone_between():
    check("an undo while a key is held: the drag is over, nothing of it is written", STATE["held"] == 1
          and bars_mod().STATE["busy"] is None and times()[1] == (3, 6), f"{times()}")
    win, area, region = timeline()
    x, y = STATE["at"] = key_at(2)
    STATE["x_right"] = region.x + region.width - 4
    STATE["f0"] = bars_mod().View(region, 25).x_frame0
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move((x + STATE["x_right"]) / 2, y)
    move(STATE["x_right"], y)
    STATE["n"] = 0
    return 0.2


@step
def s_edge_held():
    """The mouse is held there. (A Blender that takes simulated events only runs its timers when one comes.)"""
    move(STATE["x_right"] - STATE["n"] % 2, STATE["at"][1])
    STATE["n"] += 1
    if STATE["n"] < 20:
        _i[0] -= 1
    return 0.05


@step
def s_edge():
    v = bars_mod().View(timeline()[2], 25)
    check("held at the right end the time line moves on", v.x_frame0 < STATE["f0"] - 20,
          f"{STATE['f0']:.0f} -> {v.x_frame0:.0f}")
    grab("tl_edge.png")
    STATE["ghost_at"] = ghost().at if ghost() else None
    ev("LEFTMOUSE", "RELEASE", STATE["x_right"], STATE["at"][1])
    return 1.0


@step
def s_edge_dropped():
    end = times()[2][1]
    check("… and the key lands where the ghost was", STATE["ghost_at"] is not None and end >= STATE["ghost_at"] > 10.0,
          f"{STATE['ghost_at']} {end}")
    check("no timer of it is left", bars_mod().STATE["busy"] is None)
    undo()
    return 1.0


@step
def s_second_row():
    """The camera's row of a built film: in a low time line it lies where Blender asks its markers' keys first."""
    STATE["was"], STATE["markers"] = times(), [(m.name, m.frame) for m in bpy.context.scene.timeline_markers]
    x, y = STATE["at"] = key_at(3)
    move(x, y, shift=True)
    ev("LEFTMOUSE", "PRESS", x, y, shift=True)                    # (Shift already held: it drags all the same)
    move(x - px(0.5), y, shift=True)
    move(x - px(1.0), y)
    return 0.5


@step
def s_second_row_dropped():
    g = ghost()
    check("the camera's key in the second row is dragged too, beside the markers of the film", g is not None and g.at == 3.0
          and len(STATE["markers"]) >= 4, f"{g and (g.at, g.words)} {STATE['markers']} region {timeline()[2].height} px")
    x, y = STATE["at"]
    ev("LEFTMOUSE", "RELEASE", x - px(1.0), y)
    return 1.0


@step
def s_second_row_x():
    check("released: Front at 3 s", times()[3] == (0, 3), f"{times()}")
    x, y = key_at(4)
    move(x, y)
    ev("X", "PRESS", x, y)
    ev("X", "RELEASE", x, y)
    return 1.0


@step
def s_second_row_gone():
    check("X over the orbit takes the step off, no question about markers", len(times()) == 4, f"{times()} {said()}")
    grab("tl_second_row.png")
    undo()
    undo()
    return 1.0


@step
def s_second_row_back():
    check("Ctrl+Z twice: as before", times() == STATE["was"], f"{times()}")
    return 0.1


@step
def s_blender_click():
    win, area, region = timeline()
    y = key_at(0)[1]
    x = region.x + region.width - 30                             # right of every step
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x - 20, y)
    STATE["busy"] = bars_mod().STATE["busy"]
    ev("LEFTMOUSE", "RELEASE", x - 20, y)
    return 0.6


@step
def s_header():
    check("the empty time line stays Blender's", STATE["busy"] is None and bars_mod().STATE["busy"] is None)
    draws = getattr(bpy.types.DOPESHEET_HT_header.draw, "_draw_funcs", [])
    check("Moves / States stands in the time line's header", any(f.__module__.endswith("anim_bars") for f in draws),
          f"{[f.__module__ for f in draws]}")
    bpy.context.scene.fresing.bars_view = "MOVES"
    tl_redraw()
    return 0.6


@step
def s_moves():
    grab("tl_moves.png")
    lay = bars_mod().layout(timeline()[2], bpy.context.scene, anim().active(bpy.context.scene))[0]
    check("Moves: the bars as before", not lay.states and len(lay.placed) == 5)
    sc = bpy.context.scene
    sc.fresing.bars_view = "STATES"
    a = anim().active(sc)
    names = ("Lifted", "Reached", "Home")
    cam = next(o for o in sc.objects if o.type == "CAMERA")
    for i in range(37):
        ks().drop(sc, a, ks().pose(names[i % 3]), 11.0 + i)
    for i in range(18):
        ks().drop(sc, a, ks().camera(cam), 9.0 + 2 * i)
    big = int(os.environ.get("KEY_BARS_BIG", 0))
    if big:
        coll = bpy.data.collections.new("FR big")
        sc.collection.children.link(coll)
        for i in range(big):
            coll.objects.link(bpy.data.objects.new(f"E{i}", None))
    with bpy.context.temp_override(window=timeline()[0], area=timeline()[1], region=timeline()[2]):
        sc.frame_end = 1200
        bpy.ops.action.view_all()
    calls = STATE["calls"] = []
    real = STATE["real"] = bars_mod()._draw_bars

    def timed(*args):
        t0, c0 = time.perf_counter(), time.thread_time()
        PROFILE.runcall(real, *args) if PROFILE else real(*args)
        calls.append((time.perf_counter() - t0, time.thread_time() - c0))
    bars_mod()._draw_bars = timed
    STATE["n"] = 0
    return 1.0


PROFILE = None
if os.environ.get("KEY_BARS_PROFILE"):                           # where the time goes (logged; slower by itself)
    import cProfile
    PROFILE = cProfile.Profile()


def yard():
    """``steady.yard`` by this thread's own time: Blender's idle threads spin and would count in it."""
    def one():
        t0 = time.thread_time()
        steady.yardstick()
        return time.thread_time() - t0
    return min(one() for _ in range(3))


def ms(what):
    """(the redraw's best processor time in ms, put on the 4-core web machine's yardstick; words with the median by the
    clock) – a busy test machine makes no redraw slower than it is (task 0745)."""
    calls = STATE["calls"][2:]
    if not calls:
        return 1e9, "no redraw"
    log(what, "ms by the clock:", [round(1000 * c, 2) for c, _t in calls])
    clock = sorted(c for c, _t in calls)
    v = 1000 * steady.scaled(min(t for _c, t in calls), yard())
    return v, f"{v:.2f} ms; by the clock {1000 * clock[len(clock) // 2]:.2f} ms, {len(calls)} redraws"


@step
def s_redraws():
    tl_redraw()
    STATE["n"] += 1
    if STATE["n"] < 16:
        _i[0] -= 1                                               # this step again: a redraw each time
    return 0.1


@step
def s_redraw_time():
    n = len(anim().active(bpy.context.scene).blocks)
    v, words = ms("redraws")
    check(f"{n} steps: at most 2 ms a redraw", n == 60 and v <= 2.0, words)
    grab("tl_60.png")
    if PROFILE:
        import pstats
        pstats.Stats(PROFILE).sort_stats("tottime").print_stats(22)
    STATE["calls"].clear()
    x, y = STATE["at"] = key_at(20)
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    STATE["n"] = 0
    return 0.3


@step
def s_drag_60():
    x, y = STATE["at"]
    STATE["n"] += 1
    move(x + 4 + STATE["n"] % 5, y)
    if STATE["n"] < 16:
        _i[0] -= 1
    return 0.1


@step
def s_drag_60_time():
    held = ghost() is not None
    v, words = ms("redraws while dragging")
    check("… also while a key is dragged", held and v <= 2.0, words)
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    bars_mod()._draw_bars = STATE["real"]
    return 0.6


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None
_i = [0]
_w = [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    if not _w[0]:
        log("Starting", fn.__name__)
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()                                         # events keep the import's timer going
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
