"""Real-app test, Draw cable route on ONE very big part (task 0761): the invented model of
``fresing_render/pccheck/big_part.py`` (a frame plate with rounded edges and hundreds of bored holes – one part – and
two sheaves over it) is made and imported. Draw cable route is started as its button starts it; the mouse moves over
the frame, a click starts the cable there, the mouse moves over other faces of the frame (each a new face: what a
click there does is worked out), a click on each sheave, a click on the frame's far end ends the cable. Every event
the picker handles is timed (its ``modal``): a mouse move must stay short, the click and the finish too. Then the
picker again: a click on the frame, at once a click on its far end while its roundness is still being looked at
(said at the top of the view) and Esc stops the looking – the pick goes on, nothing taken.

The size: BIGROUTE_HOLES x BIGROUTE_HOLES holes in each of BIGROUTE_STRIPS strips (default 10 x 1: ~18,600 triangles
at "normal", a part the owner meets every day; 34 x 1: ~200,000; 34 x 3: ~600,000), imported at BIGROUTE_QUALITY
(default normal). On GitHub the everyday frame counts as a big part (BIGROUTE_SMALL, default 1000: the app's limit
``round_parts.SMALL`` for this run), so the whole looking path runs – the timer's steps, the words at the top, Esc – in
~20 s; the big part's own times are the PC check line ``cables.big_part``'s. By hand, the big part as the app has it:
``BIGROUTE_HOLES=34 BIGROUTE_SMALL=0`` (0 = the app's own limit). The times go to the log (``TIMES …`` lines). Before
task 0761 one mouse move on the 18,600-triangle part took up to 15 s in the app on the web machine.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_bigroute.py
Screenshots and ui_test_bigroute.log go to $UITEST_OUT (default ~/fresing_ui_test_bigroute).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "bigroute",
    "checks": 11,
    "run": "app",
    "about": ("Real app: Draw cable route on one big part (a frame with hundreds of holes) – every mouse move, click "
              "and the finish timed; a click while the part is looked at, Esc stops it (ui_test_bigroute.py)"),
}

import math
import os
import subprocess
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_bigroute"))
HOLES = int(os.environ.get("BIGROUTE_HOLES", "10"))
SMALL_FOR_TEST = int(os.environ.get("BIGROUTE_SMALL", "1000"))
STRIPS = int(os.environ.get("BIGROUTE_STRIPS", "1"))
QUALITY = os.environ.get("BIGROUTE_QUALITY", "normal")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_bigroute.log"), "w")
RESULTS = []
MOVE_MAX = 0.25                 # s: a mouse move (target 0.05 on the web machine; generous for a busy runner)
CLICK_MAX = 2.0                 # s: one click's own event (its looking goes on in steps)
STEP_MAX = 0.5                  # s: one timer step of the looking
SETTLE_MAX = 120.0              # s: the looking after the moves, at most (it never hangs the test)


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
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def move(p):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=p[0], y=p[1])


def press(p):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=p[0], y=p[1])
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=p[0], y=p[1])


def key(k):
    win, area, region = ui()
    x, y = region.x + 200, region.y + 200
    win.event_simulate(type=k, value="PRESS", x=x, y=y)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y)


def wiggle():
    win, area, region = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def named(name):
    return next((o for o in bpy.context.scene.objects if o.get("fr_name") == name), None)


def said() -> str:
    return bpy.context.scene.fresing.last_message


def banner() -> str:
    """The words at the top of the view (the pick's banner)."""
    return str(mod("blender.ops_drawn").BANNER.get("text", ""))


def pixel(point):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(point))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def box(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def frame_top(u, v):
    """A point on the frame's top between its holes: ``u``, ``v`` = 0 … 1 across its length and the first strip."""
    lo, hi = box(named("BIG FRAME"))
    n = HOLES + 1
    x = lo.x + (hi.x - lo.x) * (math.floor(u * n) + 0.5) / n
    strip = (hi.y - lo.y) / STRIPS
    y = lo.y + strip * (math.floor(v * n) + 0.5) / n
    return Vector((x, y, hi.z))


def sheave_top(name):
    lo, hi = box(named(name))
    return Vector(((lo.x + hi.x) / 2, lo.y + 0.2 * (hi.y - lo.y), hi.z - 0.002))


# ---- the clock round the picker's events
TIMES = []                      # (event type, value, seconds, what the pick was doing)
BIG = [True]                    # the frame is big enough to be looked at in steps (else it is read at once)


OP = [None]                     # the running pick (its state: is it still looking?)


def busy() -> bool:
    """The pick still works a part's roundness out (in its timer steps, or for a waiting click)."""
    try:
        return bool(OP[0] is not None and (OP[0]._pending or OP[0]._looking is not None))
    except ReferenceError:                      # (the pick has ended)
        return False


def clock_modal():
    cls = getattr(bpy.types, "FRESING_OT_cable_draw")
    own = cls.modal

    def modal(self, context, event):
        OP[0] = self
        kind, value = event.type, event.value       # (read first: Blender may reuse the event once it is handled)
        t = time.perf_counter()
        try:
            return own(self, context, event)
        finally:
            TIMES.append((kind, value, time.perf_counter() - t,
                          "looking" if getattr(self, "_looking", None) is not None
                          else "pending" if getattr(self, "_pending", "") else ""))
    cls.modal = modal


def worst(kind, since=0):
    vals = [t for (k, _v, t, _w) in TIMES[since:] if k == kind]
    return max(vals) if vals else 0.0


def cable_items():
    return bpy.context.scene.fresing.cables


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    key("ESC")
    return 0.5


STEP_FILE = os.path.join(OUT, f"big_part_{HOLES}x{STRIPS}.step")


@step
def s_make():
    log("extension", pkg(), "size", HOLES, "x", HOLES, "x", STRIPS, QUALITY)
    runner = mod("importer.runner")
    script = os.path.join(os.path.dirname(sys.modules[pkg()].__file__), "pccheck", "big_part.py")
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
    t = time.time()
    r = subprocess.run([runner.python_executable(), script, STEP_FILE, str(HOLES), str(STRIPS)], capture_output=True,
                       text=True, env=env, timeout=900)
    check("the big part's model is made", r.returncode == 0 and os.path.isfile(STEP_FILE), r.stderr[-300:])
    log("TIMES make", round(time.time() - t, 1), "s")
    with override():
        bpy.ops.fresing.import_step(filepath=STEP_FILE, quality=QUALITY)
    _t0[0] = time.time()
    return 0.5


_t0 = [0.0]


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    log("TIMES import", round(time.time() - _t0[0], 1), "s")
    bpy.context.preferences.system.use_region_overlap = False
    fr = named("BIG FRAME")
    fr.data.calc_loop_triangles()
    log("TIMES frame triangles", len(fr.data.loop_triangles), "axes", len(fr.data.get("fr_axes", [])) // 7)
    if SMALL_FOR_TEST:                          # (the everyday frame is looked at in steps, as a big part is)
        mod("blender.round_parts").SMALL = SMALL_FOR_TEST
    BIG[0] = len(fr.data.polygons) > mod("blender.round_parts").SMALL
    check("the model: the frame and two sheaves", fr is not None and named("SHEAVE 1") is not None
          and named("SHEAVE 2") is not None)
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    lo, hi = box(fr)
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = Quaternion((0, 0, 1), math.radians(-10)) @ Quaternion((1, 0, 0), math.radians(55))
    r3d.view_location = Vector(((lo.x + hi.x) / 2, lo.y + (hi.y - lo.y) / STRIPS / 2, 0.3))
    r3d.view_distance = 4.0
    area.spaces.active.shading.type = "SOLID"
    clock_modal()
    wiggle()
    return 0.6


@step
def s_pick():
    with override():
        r = bpy.ops.fresing.cable_draw("INVOKE_DEFAULT", True)
    check("Draw cable route starts its picker", r == {"RUNNING_MODAL"}, str(r))
    move(pixel(frame_top(0.1, 0.5)))
    return 0.4


@step
def s_click_start():
    press(pixel(frame_top(0.1, 0.5)))
    return 0.4


MOVES_AT = [0]


@step
def s_moves():
    MOVES_AT[0] = len(TIMES)
    for u, v in ((0.2, 0.4), (0.3, 0.6), (0.4, 0.2), (0.5, 0.8), (0.95, 0.5), (0.6, 0.3), (0.7, 0.7)):
        move(pixel(frame_top(u, v)))
    return 0.5


SETTLE = [0.0]


@step
def s_settle():
    pending = busy()
    SETTLE[0] = SETTLE[0] or time.perf_counter()
    if pending and time.perf_counter() - SETTLE[0] < SETTLE_MAX:
        return "wait"
    log("TIMES the looking took", round(time.perf_counter() - SETTLE[0], 2), "s after the moves; last events",
        [(k, round(t, 3), w) for (k, _v, t, w) in TIMES[-4:]], "timer events", sum(k == "TIMER" for (k, *_r) in TIMES),
        "store", [(type(e).__name__, getattr(e, "done", None)) for e in mod("blender.round_parts")._STORE.values()])
    moves = [t for (k, _v, t, _w) in TIMES[MOVES_AT[0]:] if k == "MOUSEMOVE"]
    steps = [t for (k, _v, t, w) in TIMES[MOVES_AT[0]:] if k == "TIMER"]
    log("TIMES moves after the first click (s):", [round(t, 3) for t in moves])
    log("TIMES timer steps:", len(steps), "longest", round(max(steps or [0.0]), 3), "all", round(sum(steps), 3))
    check(f"every mouse move over the frame is short (≤ {MOVE_MAX} s)", max(moves or [0.0]) <= MOVE_MAX,
          f"{max(moves or [0.0]):.3f} s")
    check(f"every step of the looking is short (≤ {STEP_MAX} s)", max(steps or [0.0]) <= STEP_MAX,
          f"{max(steps or [0.0]):.3f} s")
    h = mod("blender.hover").current()
    check("the hover's words say a click on the frame ENDS the cable", h is not None and "ENDS" in (h.text or ""),
          h.text if h is not None else "no hover")
    return 0.3


CLICKS_AT = [0]


@step
def s_sheave1():
    CLICKS_AT[0] = len(TIMES)
    p = pixel(sheave_top("SHEAVE 1"))
    move(p)
    press(p)
    return 0.4


@step
def s_sheave2():
    p = pixel(sheave_top("SHEAVE 2"))
    move(p)
    press(p)
    return 0.4


@step
def s_end():
    p = pixel(frame_top(0.95, 0.5))
    move(p)
    press(p)
    return 0.6


DRAWN = [0.0]


@step
def s_drawn():
    DRAWN[0] = DRAWN[0] or time.perf_counter()
    if busy() and time.perf_counter() - DRAWN[0] < SETTLE_MAX:
        return "wait"
    clicks = [t for (k, v, t, _w) in TIMES[CLICKS_AT[0]:] if k == "LEFTMOUSE" and v == "PRESS"]
    log("TIMES clicks: sheave 1, sheave 2, the end (s):", [round(t, 3) for t in clicks], said())
    it = cable_items()[0] if len(cable_items()) else None
    check("the cable is drawn over the two sheaves", it is not None and len(it.contacts) == 2,
          f"{len(it.contacts) if it is not None else 'no cable'}; {said()}")
    check(f"each click and the finish are short (≤ {CLICK_MAX} s)", clicks and max(clicks) <= CLICK_MAX,
          f"{max(clicks or [0.0]):.3f} s")
    shot("big_route_drawn")
    mod("blender.round_parts").forget()          # the next pick looks at the frame again …
    mod("blender.ops_drawn").CLICK_BUDGET = 0.001       # … and its click cannot finish looking (a far bigger part)
    with override():
        bpy.ops.fresing.cable_draw("INVOKE_DEFAULT", True)
    p = pixel(frame_top(0.2, 0.3))
    move(p)
    press(p)
    return 0.3


@step
def s_click_while_looking():
    p = pixel(frame_top(0.9, 0.3))
    move(p)
    press(p)                    # at once: the frame's roundness is not known yet
    return 0.05


@step
def s_esc():
    if BIG[0]:
        check("a click while the part is looked at says so at the top of the view", "Looking at 'BIG FRAME'" in banner(),
              banner())
    else:                       # an everyday part is read at once: the click is answered, nothing is looked at
        check("a click on an everyday part is answered at once (nothing to look at)",
              "Looking at" not in banner(), said())
    key("ESC")
    return 0.3


@step
def s_after_esc():
    if BIG[0]:
        check("Esc stops the looking: nothing taken, the pick goes on", "Stopped looking at 'BIG FRAME'" in banner(),
              banner())
    else:
        check("Esc on an everyday part: no looking to stop", "Stopped looking" not in banner(), said())
    mod("blender.ops_drawn").CLICK_BUDGET = 0.4
    key("ESC")
    return 0.5


@step
def s_finish():
    first = [t for (k, v, t, _w) in TIMES if k == "LEFTMOUSE" and v == "PRESS"]
    log("TIMES events over 0.05 s:", [(i, k, v, round(t, 3), w) for i, (k, v, t, w) in enumerate(TIMES) if t > 0.05])
    log("TIMES worst mouse move", round(worst("MOUSEMOVE"), 3), "worst click", round(max(first or [0.0]), 3),
        "worst timer step", round(worst("TIMER"), 3))
    check("the app still answers (no event of the pick took long)", max(t for (_k, _v, t, _w) in TIMES) <= CLICK_MAX,
          f"{max(t for (_k, _v, t, _w) in TIMES):.3f} s")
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
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 600:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 0.5
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
