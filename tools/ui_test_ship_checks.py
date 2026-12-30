"""Real-app test, task 0858e: 8 Lifting plan > Check along the path for a crane on a ship – a click starts it, the ship's part
runs in a timer while the app stays usable, Esc and Cancel stop it with the ship's rows grey, a second one runs to its end;
Ctrl+Z while it runs is kept away, afterwards it takes the check back.

    xvfb-run -a -s "-screen 0 1800x2600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_ship_checks.py
Screenshots and the log go to $UITEST_OUT (default ~/fresing_ui_test_ship_checks)."""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "shipchecks",
    "checks": 13,
    "run": "app",
    "about": ("Real app: a ship crane's checks along the path in a timer, Esc, Cancel, Ctrl+Z (ui_test_ship_checks.py)"),
}

import importlib
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_ship_checks"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_ship_checks.log"), "w")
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


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def wiggle():
    win, _area, region = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


SHIP = ("C11", "C12", "C13", "C14", "C15", "C16")


def LP():
    return mod("blender.lifting_path")


def rows():
    return {r.id: r for r in LP().rows(bpy.context.scene)}


def key(kind, **kw):
    win, _area, region = ui()
    win.event_simulate(type=kind, value="PRESS", x=region.x + 300, y=region.y + 300, **kw)
    win.event_simulate(type=kind, value="RELEASE", x=region.x + 300, y=region.y + 300, **kw)


def start():
    S["t"] = time.time()
    with override():
        return bpy.ops.fresing.lifting_path_check("INVOKE_DEFAULT")


@step
def s_scene():
    X, L = mod("blender.winch_sea_example"), mod("blender.lifting")
    L.set_understood(True)
    sc = bpy.context.scene
    with override():
        names = X.set_up(sc)
        X.limits(sc)
        a = sc.fresing.animations.add()
        a.name, a.fps, a.tail = "Three cranes", "25", 8.0
        X.add_lift(sc, a, names)
    c = L.active_crane(sc)
    L.plan(sc).load_index = next(i for i, x in enumerate(L.plan(sc).loads) if x.hung_on == c.name)
    LP().use_animation(sc, a.name)
    with override():
        bpy.ops.ed.undo_push(message="Set up")
    mod("blender.panels").show_only([("FRESING_PT_lifting", False, True), ("FRESING_PT_lifting_path", False, True)])
    wiggle()
    return 2.0


@step
def s_click():
    got = start()
    took = time.time() - S["t"]
    check("the click comes back while the ship's part still runs", got == {"RUNNING_MODAL"} and LP().RUN["on"], f"{took:.1f} s")
    r = rows()
    check("the still lift's rows are there, the ship's say they are not looked at yet",
          "C1" in r and all(r[c].status == "not_checked" and "not looked at yet" in r[c].words for c in SHIP))
    check("a second click is refused", not bpy.ops.fresing.lifting_path_check.poll())
    S["share"] = LP().RUN["progress"]
    return 0.5


@step
def s_progress():
    p = LP().RUN["progress"]
    check("the progress goes on while the app draws", LP().RUN["on"] and p > S["share"], f"{S['share']:.2f} -> {p:.2f}")
    key("Z", ctrl=True)
    return 0.3


@step
def s_undo_kept_away():
    check("Ctrl+Z is kept away while it runs", LP().RUN["on"] and LP().result(bpy.context.scene) is not None,
          bpy.context.scene.fresing.last_message)
    key("ESC")
    return 0.6


@step
def s_esc():
    r = rows()
    check("Esc stops it", not LP().RUN["on"])
    check("after Esc the ship's rows stay grey and the clearance is not green",
          all(r[c].status == "not_checked" for c in SHIP) and r["CLR"].status != "ok")
    start()
    return 0.3


@step
def s_cancel():
    with override():
        bpy.ops.fresing.lifting_path_cancel()
    return 0.6


@step
def s_cancelled():
    check("the Cancel button stops it", not LP().RUN["on"], mod("blender.lifting").plan(bpy.context.scene).message)
    start()
    return 0.3


@step
def s_done():
    if LP().RUN["on"]:
        wiggle()
        return "wait"
    r = rows()
    check("the check comes to its end", not LP().stale(bpy.context.scene), f"{time.time() - S['t']:.1f} s")
    check("the six rows are worked out", all("not looked at yet" not in r[c].words for c in SHIP) and r["C14"].status == "ok",
          r["C14"].words)
    live = {x.id: x for x in LP().live_rows(bpy.context.scene, force=True)}
    check("the pose shown has them too", set(SHIP) <= set(live))
    with override():
        bpy.ops.screen.screenshot(filepath=os.path.join(OUT, "ship_checks.png"))
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    r = rows()
    check("Undo takes the ship's part back, never a half-way result", all(r[c].status == "not_checked" for c in SHIP if c in r))
    check("the app goes on after Undo", bool(mod("blender.lifting").plan(bpy.context.scene).cranes))
    return 1.0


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
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
