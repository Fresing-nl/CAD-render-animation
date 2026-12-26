"""Real-app test, task 0660: the lifting plan's drawing on the ground has a button in the 3D view's header, off by
default; moving the crane stays smooth with it on, also beside a big model.

An AT-500 from the library and a made-up 1,170-part model (159 unique) 14 m beside it (the owner's case), seen from
above: the button is off in the new project and nothing of the drawing is worked out; the button (its operator, as a
click) turns it on – the red exclusion zone is drawn (pixels) –, again off – gone; the header's draw puts the button
there only with a crane; the slew dragged 40 steps with the view drawn after each, with the drawing off and on (the
time a step, the slowest, no pass over the project while the crane moves); the Client view allows the button.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ld xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lift_drawing.py
"""

META = {
    "key": "liftdrawing",
    "checks": 13,
    "run": "app",
    "about": ("Real app: the lifting plan's drawing on the ground (task 0660) – the header button off by default, on "
              "draws the red exclusion zone (pixels), off takes it away; the slew dragged beside a made-up 1,170-part "
              "model with the drawing off and on, the view drawn each step: about as quick, no pass over the project "
              "while the crane moves (ui_test_lift_drawing.py)"),
}

import importlib
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
import steady  # noqa: E402 - speed checks that do not swing with the machine (task 0745)

os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lift_drawing"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lift_drawing.log"), "w")
RESULTS = []
S = {}
STEPS = []
EVERY = 0.2            # s: the drawing worked out at most this often (lifting_path.LIVE_EVERY)
LOOK_MS = 100.0        # ms: the drawing on the ground worked out once, 12-45 measured. At most every 0.2 s: 8 ms a
                       # mouse step (task 0660 allowed 20)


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
    t0 = time.perf_counter()
    with override():
        c = D.place_crane(bpy.context, "AT-500", (0.0, 0.0, 0.0))
    D.make_beside(sc, placed=1170, unique=159, centre=(14.0, 0.0, 0.0))
    S["crane"] = c.name
    log(f"set up in {time.perf_counter() - t0:.1f} s: {len(sc.objects)} objects")
    win, area, region = view()
    r3 = area.spaces.active.region_3d
    r3.view_perspective = "ORTHO"
    r3.view_rotation = Euler((0.0, 0.0, 0.0)).to_quaternion()      # from above
    r3.view_location = (6.0, 0.0, 0.0)
    r3.view_distance = 70.0
    check("the button is off in a new project", mod("blender.lifting").plan(sc).show_ground is False)
    return 2.0


@step
def s_off():
    sc = bpy.context.scene
    LZ = mod("blender.lifting_zones")
    LZ.forget()
    c0 = dict(LZ.COUNT)
    for _ in range(3):
        redraw()
    S["off_px"] = red_pixels("ground_off.png")
    check("off: nothing of the drawing worked out while the view is drawn",
          LZ.COUNT["view"] == c0["view"] and LZ.COUNT["outlines"] == c0["outlines"], str(LZ.COUNT))
    hd = mod("blender.ui_header")
    check("the header shows the button with a crane",
          hd.has_crane(sc) and hd._draw_header in getattr(bpy.types.VIEW3D_HT_header.draw, "_draw_funcs", []))
    S["c_on"] = dict(LZ.COUNT)
    with override():
        res = bpy.ops.fresing.lifting_ground("EXEC_DEFAULT", True)      # as a click on the button
    check("the button turns the drawing on", res == {"FINISHED"} and mod("blender.lifting").plan(sc).show_ground,
          str(res))
    return 1.0


@step
def s_on():
    LZ = mod("blender.lifting_zones")
    c0 = S["c_on"]                          # before the click: the app may have drawn the view since
    for _ in range(3):
        redraw()
    on = red_pixels("ground_on.png")
    check("on: the drawing is worked out and drawn", LZ.COUNT["view"] > c0["view"] and LZ.COUNT["batches"] > c0["batches"],
          str(LZ.COUNT))
    check("on: the red exclusion zone shows", on > S["off_px"] + 800, f"{on} red pixels on, {S['off_px']} off")
    S["on_px"] = on
    with override():
        bpy.ops.fresing.lifting_ground("EXEC_DEFAULT", True)
    return 1.0


@step
def s_off_again():
    sc = bpy.context.scene
    for _ in range(3):
        redraw()
    px = red_pixels("ground_off_again.png")
    check("off again: the zone is gone", px < S["on_px"] - 800 and not mod("blender.lifting").plan(sc).show_ground,
          f"{px} red pixels")
    return 0.5


@step
def s_drag():
    sc = bpy.context.scene
    D = mod("pccheck.lift_drag")
    LZ = mod("blender.lifting_zones")
    c = next(x for x in mod("blender.lifting").plan(sc).cranes if x.name == S["crane"])
    # task 0745: the app passes over the project once a pose has stood LIVE_STILL (0.3 s) – also inside one drag step
    # when the screen's frame lasts longer than that (a software screen: ~0.37 s here, ~0.4-0.5 s on GitHub, where
    # the old count went red with up to 76 passes). So the passes are counted step by step: one before the step's
    # redraw (milliseconds after the move) is always a fault; one during the redraw only in a step shorter than
    # LIVE_STILL.
    steps = []
    orig = D._step

    def rec(scene, crane, j, value, timing, redraw=None):
        w0, t0, mark = LZ.COUNT["walk"], time.perf_counter(), {}

        def drawn():
            mark["before"] = LZ.COUNT["walk"] - w0
            redraw()
        out = orig(scene, crane, j, value, timing, drawn if redraw is not None else None)
        if redraw is not None:
            before = mark["before"]
            steps.append((time.perf_counter() - t0, before, LZ.COUNT["walk"] - w0 - before))
        return out

    D._step = rec
    try:
        off = D.drag(sc, c, ground=False, steps=40, redraw=redraw)
        steps_off, steps[:] = list(steps), []
        on = D.drag(sc, c, ground=True, steps=40, redraw=redraw)
        steps_on = list(steps)
    finally:
        D._step = orig
    for name, r in (("off", off), ("on", on)):
        log(f"drag, drawing {name}: {r['ms']:.1f} ms a step (slowest {r['worst']:.0f}), {r['split']}, "
            f"{r['walks']} passes, view {r['views']}, outlines {r['outlines']}")

    def faults(st):
        early = sum(b for _t, b, _d in st)
        late = sum(d for t, _b, d in st if t < LZ.LIVE_STILL)
        stood = sum(1 for t, _b, _d in st if t >= LZ.LIVE_STILL)
        return early + late, (f"{early} passes right after a move, {late} in steps shorter than {LZ.LIVE_STILL} s; "
                              f"{stood} of {len(st)} steps stood longer")
    bad_on, why_on = faults(steps_on)
    bad_off, why_off = faults(steps_off)
    check("dragging with the drawing on: no pass over the project while the crane moves", bad_on == 0,
          f"{on['walks']} passes – {why_on}")
    check("dragging with the drawing off: no pass either (the hook bar's clearance row waits too)", bad_off == 0,
          f"{off['walks']} passes – {why_off}")
    check("dragging with the drawing on: it follows the crane", on["views"] >= 1 and on["outlines"] >= 1)
    check("a drag step with the drawing on is about as quick as off",
          on["ms"] < 2.0 * off["ms"] + 15.0, f"{on['ms']:.1f} ms on, {off['ms']:.1f} ms off")
    mod("blender.lifting").plan(sc).show_ground = False
    return 0.5


@step
def s_own_work():
    """What the drawing costs beside the crane's own move, without the screen (task 0860g).

    Timed inside the drag with redraws it measured the runner's software screen: while a redraw stayed short the
    drawing was worked out inside it (0.04 ms a step left over at 456 ms a redraw), at 685 ms in every step before it
    (26.7 ms: red, on ``main`` too). A step's share also grows with the clock on a busy machine: more looks fall due.
    So: the cost of ONE working out – this thread's processor time, the median of a drag, the best of 3 drags, on the
    yardstick of ``tests/steady.py`` – and, counted, that it is worked out no more often than every 0.2 s."""
    sc = bpy.context.scene
    D = mod("pccheck.lift_drag")
    LZ = mod("blender.lifting_zones")
    c = next(x for x in mod("blender.lifting").plan(sc).cranes if x.name == S["crane"])
    steps, tries, calls = 60, [], []
    orig = LZ.drawing

    def own_yard():                              # this thread's time: Blender's idle threads spin and would count
        t = time.thread_time()
        steady.yardstick()
        return time.thread_time() - t

    def timed(scene):
        n, at, t = LZ.COUNT["view"], time.perf_counter(), time.thread_time()
        try:
            return orig(scene)
        finally:
            calls.append((at, 1000.0 * (time.thread_time() - t), LZ.COUNT["view"] > n))

    yard = own_yard()
    LZ.drawing = timed
    try:
        for _ in range(3):
            calls.clear()
            r = D.drag(sc, c, ground=True, steps=steps)
            moved = calls[-steps:]               # not the two looks before the drag, with the crane standing
            looks = sorted(ms for _at, ms, looked in moved if looked)
            tries.append((looks[len(looks) // 2] if looks else 0.0, max(r["views"], r["outlines"]),
                          (moved[-1][0] - moved[0][0]) / EVERY + 1))
            yard = min(yard, own_yard())
    finally:
        LZ.drawing = orig
    log(f"the drawing's own work, 3 drags of {steps} steps (ms a working out, times worked out, times allowed): "
        f"{[tuple(round(x, 1) for x in t) for t in tries]}, yardstick {yard:.3f} s")
    one = steady.scaled(min(t[0] for t in tries), yard)
    share = one / EVERY / 60.0                   # a mouse step on a screen of 60 pictures a second
    check("the drawing's own work: a few ms a step (no redraw: that is the graphics card's)",
          0.0 < one < LOOK_MS and all(n <= most for _ms, n, most in tries),
          f"one working out {one:.0f} ms on the web machine's yardstick = {share:.1f} ms a mouse step; worked out "
          f"{[t[1] for t in tries]} times of {[int(t[2]) for t in tries]} allowed")
    mod("blender.lifting").plan(sc).show_ground = False
    return 0.5


@step
def s_client_view():
    sc = bpy.context.scene
    ws = mod("blender.workspaces")
    ws.switch(sc, "Client view")
    return 2.0


@step
def s_client_view_button():
    sc = bpy.context.scene
    with override():
        ok = bpy.ops.fresing.lifting_ground.poll()
        res = bpy.ops.fresing.lifting_ground("EXEC_DEFAULT", True) if ok else {"CANCELLED"}
    check("the Client view allows the button", res == {"FINISHED"} and mod("blender.lifting").plan(sc).show_ground,
          str(res))
    mod("blender.lifting").plan(sc).show_ground = False
    ws = mod("blender.workspaces")
    ws.switch(sc, "All functions")
    return 2.0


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
        return 1.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
