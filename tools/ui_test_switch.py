"""Real-app test, the Blender / Fresing switch at the top bar's right end (task 0647).

Off by default: nothing drawn, the top bar's right end free. Turned on (Settings > Colours' tick, the WindowManager
property): the pill "Fr Fresing Render | Blender" at the far right; a switch from code with the mouse in the 3D view
repaints the top bar with no mouse move (Blender's tabs and the filled half come); the fill slides (top-bar frames
counted); a real click on the other half brings the Fresing window back; the Client view draws no pill; off again
removes it; the user's choice in the layout file is as it was at the start. Pictures of the top bar in each state.

``SWITCH_MEASURE=1``: also times the switch's steps (workspaces.switch with its library read, lock.apply,
lock.blender_ui, panels.tab_check, the undo push, the first top-bar draw after it) and a playing animation's frames/s
with and without a slide; ``SWITCH_STEP=<file>``: that model instead of the test crane (the Stress model).

    xvfb-run -a -s "-screen 0 1920x1080x24" blender -p 0 0 1920 1080 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_switch.py
Screenshots and ui_test_switch.log go to $UITEST_OUT (default ~/fresing_ui_test_switch).
"""

META = {
    "key": "switch",
    "checks": 23,
    "run": "app",
    "about": ("Real app: the Blender switch (task 0647) – off by default and not drawn, on: the pill at the top bar's "
              "right end, a switch repaints the bar with no mouse move, the fill slides, a click on the pill goes "
              "back, none in the Client view, Ctrl+Z after a switch keeps it, the user's choice kept (ui_test_switch.py)"),
}

import json
import os
import statistics
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_switch"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_switch.log"), "w")
RESULTS = []
STATE = {}
MEASURE = os.environ.get("SWITCH_MEASURE") == "1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP_FILE = os.environ.get("SWITCH_STEP") or os.path.join(ROOT, "tests", "data", "test_crane_a.step")
NUMBERS = {}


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


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def bar_h():
    return int(round(26 * bpy.context.preferences.system.ui_scale)) + 4


def shot(name, bar=True):
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    path = os.path.join(OUT, name + ".png")
    if bar:
        w = win0()
        subprocess.run(["convert", full, "-crop", f"{w.width}x{bar_h()}+0+0", "+repage", path], check=False)
    else:
        subprocess.run(["cp", full, path], check=False)
    return path


def pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1, :, :3]          # rows from the top


def mouse_away():
    win, area, _r = view()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=area.x + area.width // 2, y=area.y + area.height // 2)


def B():
    return mod("blender.blender_switch")


def ws(name):
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name=name)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    b, editors = B(), mod("blender.editors")
    STATE["file_before"] = editors.load()
    check("off by default: the setting is off", not b.shown_setting() and not
          bpy.context.window_manager.fresing_blender_switch, str(STATE["file_before"]))
    check("... and the pill's draw is not in the top bar", not b.drawn_in_bar())
    log("window", win.width, win.height, "ui scale", bpy.context.preferences.system.ui_scale)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=STEP_FILE, quality="normal")
    STATE["t_import"] = time.time()
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0 and time.time() - STATE["t_import"] < 900:
        return "wait"
    check("the model came in", bpy.context.scene.fresing.model_count > 0)
    ws("Essentials")
    mouse_away()
    return 2.0


def _bar_draw_ms(n=40):
    """ms of one draw of the top bar's regions (both), drawn on their own (wm.redraw_timer DRAW_SWAP per region)."""
    b = B()
    area = next(iter(b.AREAS.values()), None)
    if area is None:
        return -1.0
    win = win0()
    out = 0.0
    for region in area.regions:
        if region.type != "HEADER":
            continue
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
            bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)          # warm up
            ts = []
            for _ in range(n):
                region.tag_redraw()                  # redraw_timer draws only a tagged region (CLAUDE.md)
                t = time.perf_counter()
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
                ts.append((time.perf_counter() - t) * 1000)
            out += statistics.median(ts)
    return out


@step
def s_off():
    b = B()
    check("the top bar's area is kept by its draw", bool(b.AREAS), str(len(b.AREAS)))
    check("setting off: no pill drawn", b.DRAWN["pill"] == 0, str(b.DRAWN))
    shot("bar_off")
    if MEASURE:
        keep = b.keep_area
        ons, nones = [], []
        for _ in range(3):                           # alternate: no order effect
            ons.append(_bar_draw_ms())
            b.keep_area = lambda context: None
            try:
                nones.append(_bar_draw_ms())
            finally:
                b.keep_area = keep
        NUMBERS["bar_draw_ms_off"] = round(statistics.median(ons), 3)
        NUMBERS["bar_draw_ms_without_task"] = round(statistics.median(nones), 3)
        log("top bar draw, setting off:", NUMBERS["bar_draw_ms_off"], "ms; without the area keep:",
            NUMBERS["bar_draw_ms_without_task"], "ms")
    bpy.context.window_manager.fresing_blender_switch = True
    return 1.0


@step
def s_on():
    b = B()
    if ui_wait.more("the pill is drawn", lambda: b.DRAWN["pill"] > 0):    # no mouse move: the app redraws the bar itself
        return "again"
    check("setting on: the pill's draw is in the top bar, last", b.drawn_in_bar()
          and bpy.types.TOPBAR_HT_upper_bar._dyn_ui_initialize()[-1] is b.draw)
    check("... and the pill is drawn (with no mouse move)", b.DRAWN["pill"] > 0,
          f"{b.DRAWN}; kept bars {len(b.AREAS)}, open windows {len(bpy.context.window_manager.windows)}, "
          f"regions {len(b.REGIONS)}")
    check("... in the Fresing window: the left half filled", b.where() == "fresing")
    path = shot("bar_on_fresing")
    STATE["px_fresing"] = pixels(path)
    if MEASURE:
        NUMBERS["bar_draw_ms_on"] = round(_bar_draw_ms(), 3)
        NUMBERS["pill_python_ms"] = round(statistics.mean(b.TIMES), 3) if b.TIMES else -1
        log("top bar draw, setting on:", NUMBERS["bar_draw_ms_on"], "ms; the pill's Python", NUMBERS["pill_python_ms"])
    STATE["frames0"] = b.DRAWN["slide"]
    with override():                                     # a switch from code: the mouse stays in the 3D view
        bpy.ops.fresing.blender_switch("EXEC_DEFAULT", to="blender")
    return 0.8


def _rested(side):
    """The bar was drawn on this side and its slide is over."""
    b = B()
    return b.where() == side == b.S["shown"] and not b.S["busy"]


@step
def s_after_switch():
    b = B()
    if ui_wait.more("the top bar redrawn after the switch, the slide over", lambda: _rested("blender")):
        return "again"
    path = shot("bar_on_blender")
    px = pixels(path)
    import numpy as np
    w = px.shape[1]
    left = np.abs(px[:, : w // 2] - STATE["px_fresing"][:, : w // 2]).max(axis=2) > 0.05
    check("the top bar repainted after a switch with no mouse move (Blender's tabs)", int(left.sum()) > 200,
          f"{int(left.sum())} px changed in the bar's left half")
    check("... the right half of the pill filled", b.where() == "blender" and b.S["shown"] == "blender")
    n = b.DRAWN["slide"] - STATE["frames0"]
    check("the fill slid: top-bar frames during the slide", n >= 1, f"{n} frames")
    NUMBERS.setdefault("slide_frames", []).append(n)
    region = next(iter(b.REGIONS.values()))
    STATE["region"] = (region.x, region.width, region.height)
    win = win0()
    unit = 20 * bpy.context.preferences.system.ui_scale
    width = (b.UNITS_SHORT if b.DRAWN["short"] else b.UNITS) * unit
    end = region.x + region.width - 0.5 * unit
    x = int(end - 0.75 * width)                       # the Fresing half
    y = win.height - region.height // 2
    log("region", STATE["region"], "click at", x, y)
    STATE["frames0"] = b.DRAWN["slide"]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    return 0.8


@step
def s_clicked():
    b = B()
    if b.where() != "fresing":                        # the first click into the top bar may only focus it
        win = win0()
        region = STATE["region"]
        unit = 20 * bpy.context.preferences.system.ui_scale
        width = (b.UNITS_SHORT if b.DRAWN["short"] else b.UNITS) * unit
        x = int(region[0] + region[1] - 0.5 * unit - 0.75 * width)
        y = win.height - region[2] // 2
        win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
        STATE["second_click"] = True
        return 0.8
    return 0.01


@step
def s_back():
    b = B()
    if ui_wait.more("the pill back on Fresing, the slide over", lambda: _rested("fresing")):
        return "again"
    check("a click on the pill's Fresing half: back in the Fresing window", b.where() == "fresing",
          "second click" if STATE.get("second_click") else "")
    n = b.DRAWN["slide"] - STATE["frames0"]
    check("... and the fill slid back", n >= 1, f"{n} frames, click to rest {b.S['rest_ms']:.0f} ms")
    NUMBERS["click_to_rest_ms"] = round(b.S["rest_ms"], 1)
    mouse_away()
    shot("bar_on_fresing_back")
    ws("All functions")                               # the Learning hub's workspace
    return 1.0


@step
def s_all_functions():
    b = B()
    check("All functions: the pill drawn, the left half filled", b.drawn_in_bar() and b.where() == "fresing")
    shot("bar_all_functions")
    ws("Client view")
    STATE["skipped"] = b.DRAWN["skipped"]
    return 1.0


@step
def s_client():
    b = B()
    if ui_wait.more("the top bar drawn in the Client view", lambda: b.DRAWN["skipped"] > STATE["skipped"]):
        return "again"
    check("the Client view: no pill", b.DRAWN["skipped"] > STATE["skipped"], str(b.DRAWN))
    shot("bar_client_view")
    lock = mod("blender.lock")
    mod("blender.workspaces").switch(bpy.context.scene, "Full access")      # out of the Client view from code
    ws("Essentials")
    check("the Client view left", not lock.ON[0])
    return 1.0


@step
def s_undo():
    b = B()
    STATE["models"] = bpy.context.scene.fresing.model_count
    with override():
        bpy.ops.ed.undo_push(message="Before the switch")
        bpy.ops.ed.undo_push(message="Before the switch, again")
        bpy.ops.fresing.blender_switch("EXEC_DEFAULT", to="blender")
    STATE["ws_after"] = mod("blender.workspaces").name_of(bpy.context.scene)
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    b, workspaces = B(), mod("blender.workspaces")
    scene = bpy.context.scene
    check("Ctrl+Z after a switch: the workspace stays (the switch is no undo step)",
          workspaces.name_of(scene) == STATE["ws_after"] == "Full access" and b.where(scene) == "blender",
          f"{workspaces.name_of(scene)} / {STATE['ws_after']}")
    check("... and the model as it was", scene.fresing.model_count == STATE["models"],
          f"{scene.fresing.model_count} models")
    with override():
        bpy.ops.fresing.blender_switch("EXEC_DEFAULT", to="fresing")
    check("... and the switch back goes to Essentials", workspaces.name_of(scene) == "Essentials",
          workspaces.name_of(scene))
    return 1.0


def _timed(fn, key):
    def wrapped(*a, **k):
        t = time.perf_counter()
        try:
            return fn(*a, **k)
        finally:
            STATE["steps"][key] = STATE["steps"].get(key, 0.0) + (time.perf_counter() - t) * 1000
    return wrapped


@step
def s_measure():
    if not MEASURE:
        return 0.01
    b, workspaces, lock, panels = B(), mod("blender.workspaces"), mod("blender.lock"), mod("blender.panels")
    names = (("workspaces", "switch"), ("workspaces", "library"), ("lock", "apply"), ("lock", "blender_ui"),
             ("panels", "tab_check"))
    mods = {"workspaces": workspaces, "lock": lock, "panels": panels}
    real = {n: getattr(mods[m], n) for m, n in names}
    rows = []
    try:
        for m, n in names:
            setattr(mods[m], n, _timed(real[n], f"{m}.{n}"))
        for k in range(6):
            STATE["steps"] = {}
            to = "blender" if b.where() == "fresing" else "fresing"
            t = time.perf_counter()
            with override():
                bpy.ops.fresing.blender_switch("EXEC_DEFAULT", to=to)
            total = (time.perf_counter() - t) * 1000
            t = time.perf_counter()
            with override():
                bpy.ops.ed.undo_push(message="switch")
            undo = (time.perf_counter() - t) * 1000
            rows.append(dict(STATE["steps"], to=to, total=round(total, 2), undo_push=round(undo, 2)))
    finally:
        for m, n in names:
            setattr(mods[m], n, real[n])
    for r in rows:
        log("switch", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    for to in ("blender", "fresing"):
        rs = [r for r in rows if r["to"] == to]
        NUMBERS["switch_to_" + to] = {k: round(statistics.median(r.get(k, 0.0) for r in rs), 2)
                                      for k in rows[0] if k != "to"}
    NUMBERS["parts"] = len([o for o in bpy.context.scene.objects if o.type == "MESH"])
    b.SLIDE_MS = 1500                                # a slow slide: the timer's own region redraws, counted
    STATE["frames0"] = b.DRAWN["slide"]
    with override():
        bpy.ops.fresing.blender_switch("EXEC_DEFAULT", to="blender" if b.where() == "fresing" else "fresing")
    return 2.5


@step
def s_slow_slide():
    if not MEASURE:
        return 0.01
    b = B()
    b.SLIDE_MS = 150
    n = b.DRAWN["slide"] - STATE["frames0"]
    NUMBERS["slow_slide_1500ms_frames"] = n
    check("a 1.5 s slide is redrawn by the timer alone (region tags, no mouse)", n >= 4, f"{n} frames")
    return 0.5


PLAY = {"frames": [], "on": False}


def _frame_post(scene, *_a):
    if PLAY["on"]:
        PLAY["frames"].append(time.perf_counter())


def _loop():
    if not PLAY.get("loop"):
        return None
    b = B()
    if not b.S["busy"]:
        with override():
            bpy.ops.fresing.blender_switch("EXEC_DEFAULT", to="blender" if b.where() == "fresing" else "fresing")
    return 0.05


def _play(key, sliding):
    def go():
        if not MEASURE:
            return 0.01
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 1, 100000
        sc.sync_mode = "NONE"
        if _frame_post not in bpy.app.handlers.frame_change_post:
            bpy.app.handlers.frame_change_post.append(_frame_post)
        PLAY["frames"], PLAY["on"], PLAY["loop"] = [], True, sliding
        if sliding:
            bpy.app.timers.register(_loop, first_interval=0.0)
        with override():
            bpy.ops.screen.animation_play()
        return 4.0

    def stop():
        if not MEASURE:
            return 0.01
        with override():
            bpy.ops.screen.animation_cancel(restore_frame=True)
        PLAY["on"], PLAY["loop"] = False, False
        fr = PLAY["frames"]
        fps = (len(fr) - 1) / (fr[-1] - fr[0]) if len(fr) > 2 else 0
        NUMBERS["play_fps_" + key] = round(fps, 1)
        log("play", key, NUMBERS["play_fps_" + key], "frames/s")
        return 1.0
    return go, stop


for _k, _s in (("still", False), ("sliding", True)):
    _g, _st = _play(_k, _s)
    STEPS += [_g, _st]


@step
def s_off_again():
    b = B()
    if b.where() != "fresing":
        with override():
            bpy.ops.fresing.blender_switch("EXEC_DEFAULT", to="fresing")
    bpy.context.window_manager.fresing_blender_switch = False
    check("off again: the pill's draw left the top bar", not b.drawn_in_bar())
    STATE["pill_n"] = b.DRAWN["pill"]
    mouse_away()
    return 0.8


@step
def s_finish():
    b, editors = B(), mod("blender.editors")
    check("... and nothing drew it since", b.DRAWN["pill"] == STATE["pill_n"], str(b.DRAWN))
    shot("bar_off_again")
    check("the user's choice in the layout file is as at the start", editors.load() == STATE["file_before"],
          str(editors.load()))
    with open(os.path.join(OUT, "numbers.json"), "w") as fh:
        json.dump(NUMBERS, fh, indent=1)
    log("NUMBERS", json.dumps(NUMBERS))
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_wait = [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", getattr(fn, "__name__", fn), traceback.format_exc())
        check(getattr(fn, "__name__", "step"), False, "exception")
        r = 0.5
    if r == "wait":
        return 1.0
    if r == "again":                                  # a step that waits for the thing itself (ui_wait)
        return ui_wait.AGAIN
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
