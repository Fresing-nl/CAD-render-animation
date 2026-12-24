"""Real-app test, task 0480d (study 0480 picks D + E): the animation's steps as bars on the time line.

Test crane, the crane lesson's animation "Boom up" (View's recipe) + Move joint (the trolley, after the lift) + a camera
riding on the boom with the lift: Build & play. The time line draws three bars in two rows (pixels); the hover line;
a press on the trolley's bar selects its step and dragging it moves it 12 frames later – it starts at a time
now, the animation is built again (its last key later) – one Ctrl+Z puts it back; the lift's right end stretched 12 frames
(the camera beside it follows), Esc in the middle puts it back; the lift's scrub handle: the frame follows the mouse
inside the lift only, the riding camera stays put; a click on the frame numbers still moves the frame and a press on
the empty time line is Blender's; the bars switched off draw nothing and take no press. The redraw time with 30 steps.
Pictures: the time line (the guide's step_bars.png), a drag and a scrub in progress (the report's crops).

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_anim_bars.py
Screenshots and ui_test_anim_bars.log go to $UITEST_OUT (default ~/fresing_ui_test_anim_bars). ANIM_BARS_GUIDE=<dir>:
also the 2560 px pictures (run on a 2560 x 1440 screen); ANIM_BARS_BIG=1: the redraw time beside 100,000 objects.
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "anim_bars",
    "checks": 24,
    "run": "app",
    "about": ("Real app: the animation's steps as bars on the time line (task 0480d) – the crane lesson's animation + "
              'the trolley after the lift + a camera riding beside it: three bars in two rows, the hover line, a bar '
              "dragged 12 frames later (starts at a time, built again at once) and one Ctrl+Z, the lift's end stretched"
              " and Esc, the scrub handle moves only the lift, Blender's clicks still work, the setting off draws "
              'nothing; the redraw time with 30 steps (ui_test_anim_bars.py)'),
}

import math
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_anim_bars"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_anim_bars.log"), "w")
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


def can(_idname) -> bool:
    """The button is not grey."""
    group, op_name = _idname.split(".")
    with override():
        return bool(getattr(getattr(bpy.ops, group), op_name).poll())


def op(_idname, **kw):
    """Call an operator like a button press (EXEC, with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)("EXEC_DEFAULT", True, **kw)


def sidebar_shot(name, height=1300):
    win, area, region, sb = ui()
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    top = win.height - (sb.y + sb.height)
    h = min(height, sb.height)
    subprocess.run(["convert", full, "-crop", f"{sb.width}x{h}+{sb.x}+{top}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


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


def twelve_frames() -> float:
    """12 frames in px as the time line shows them now (the drags of this test move a step 12 frames = 0.48 s)."""
    win, area, region = timeline()
    return 12 * bars_mod().View(region, 25).px_per_frame


def ev(kind, value, x, y, **kw):
    win = timeline()[0]
    win.event_simulate(type=kind, value=value, x=int(x), y=int(y), **kw)


def grab(name, area=None, full=False):
    win, ar, region = timeline()
    ar = area or ar
    path = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    if full:
        subprocess.run(["cp", path, os.path.join(OUT, name)], check=False)
        return os.path.join(OUT, name)
    top = win.height - (ar.y + ar.height)
    out = os.path.join(OUT, name)
    subprocess.run(["convert", path, "-crop", f"{ar.width}x{ar.height}+{ar.x}+{top}", "+repage", out], check=False)
    return out


def pixels(path):
    """The picture as rows of (r, g, b) – via ImageMagick's text dump (Blender's Python has no Pillow)."""
    import numpy as np
    raw = subprocess.run(["convert", path, "-depth", "8", "rgb:-"], capture_output=True, check=False).stdout
    w, h = (int(v) for v in subprocess.run(["identify", "-format", "%w %h", path], capture_output=True,
                                            text=True, check=False).stdout.split())
    return np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)


def bar_pixels(name, index):
    """Mean colour inside bar ``index`` in a picture of the time line area."""
    win, area, region = timeline()
    x0, x1, ym = placed()[index]
    px = pixels(grab(name))
    top = area.y + area.height                   # the area's top edge in window y
    row = int(top - ym)
    return px[row, int(x0 - area.x + 8):int(x1 - area.x - 8)].mean(axis=0)


def tl_redraw():
    timeline()[1].tag_redraw()


def last_key():
    j = mod("blender.joints").find(bpy.context.scene, "Trolley")
    fc = anim()._bag(j.motion).fcurves.find(f'["{mod("blender.joints").VALUE}"]', index=0)
    return fc.keyframe_points[-1].co[0]


def undo():
    win, area, region = timeline()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        return bpy.ops.ed.undo()


@step
def s_start():
    win, area, region, sb = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_lesson():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    sc.fresing.bars_view = "MOVES"                             # (a new project starts in States: ui_test_key_bars.py)
    mod("blender.lesson").run(sc, "crane", until=10)           # the lesson up to its animation's step (Build is ours)
    a = anim().active(sc)
    check("the crane lesson's animation", a is not None and a.name == "Boom up" and len(a.blocks) == 1,
          f"{a.name if a else None} {len(a.blocks) if a else 0}")
    a.fps, a.tail = "25", 0.0
    check("+ Move joint: the trolley after the lift", op("fresing.block_add", kind="JOINT") == {"FINISHED"}
          and a.blocks[1].joint == "Trolley" and a.blocks[1].start == a.blocks[0].start + a.blocks[0].duration,
          f"{a.blocks[1].joint} {a.blocks[1].start}")
    check("+ Camera", op("fresing.block_add", kind="CAMERA") == {"FINISHED"})
    cam = a.blocks[2]
    cam.camera_mode, cam.cam_blend = "RIDE", 0.0
    boom = mod("blender.tour")._ob(sc, "BOOM")
    cam.target_uid, cam.target_name = boom[mod("blender.build").PROP_UID], "BOOM"
    a.blocks.move(2, 1)                                        # the camera rides with the lift: second in the list
    cam = a.blocks[1]
    cam.start_rule, cam.length_rule = "WITH", "SAME"
    a.blocks[2].start_rule = "AFTER"
    anim().resolve_times(a)
    a.blocks_index = 0
    log("steps", [(b.kind, b.start, b.duration, b.start_rule, b.length_rule) for b in a.blocks])
    check("Build & play", op("fresing.anim_build") == {"FINISHED"}, said())
    sc.frame_set(1)
    STATE["end0"] = last_key()
    tl_redraw()
    return 1.0


@step
def s_settle():
    """After Build the time line zooms to the animation's frames a moment later: wait until its scale holds."""
    win, area, region = timeline()
    v = round(bars_mod().View(region, 25).px_per_frame, 3)
    if STATE.get("ppf") != v:
        STATE["ppf"] = v
        return "wait"
    return 0.2


@step
def s_drawn():
    p = placed()
    lay = STATE["lay"]
    check("three bars in two rows (the camera rides beside the lift)", len(p) == 3 and lay.rows == 2 and not lay.hidden,
          f"{len(p)} bars, {lay.rows} rows, {lay.hidden} left out, row {lay.row_h:.0f} px")
    sel = bar_pixels("tl_bars.png", 0)
    other = bar_pixels("tl_bars.png", 2)
    log("colours: selected", sel, "other", other)
    check("the selected step's bar in the app colour, the others grey",
          sel[1] > sel[0] + 15 and abs(float(other[0]) - float(other[1])) < 12 and other.mean() > 45,
          f"{sel} {other}")
    x0, x1, ym = p[2]
    ev("MOUSEMOVE", "NOTHING", (x0 + x1) / 2, ym)
    return 0.5


@step
def s_hover():
    st = bars_mod().STATE
    check("the mouse over the trolley's bar: the hover line", st["hover"] == 2 and st["part"] == "BODY", f"{st}")
    grab("tl_hover.png")
    x0, x1, ym = placed()[2]
    STATE["press"] = ((x0 + x1) / 2, ym)
    ev("LEFTMOUSE", "PRESS", *STATE["press"])
    return 0.3


@step
def s_drag_move():
    x, y = STATE["press"]
    STATE["dx"] = d = twelve_frames()
    log(f"12 frames = {d:.1f} px")
    ev("MOUSEMOVE", "NOTHING", x + d / 2, y)
    ev("MOUSEMOVE", "NOTHING", x + d, y)
    return 0.4


@step
def s_drag_shot():
    a = anim().active(bpy.context.scene)
    check("the press selected the trolley's step", a.blocks_index == 2, f"{a.blocks_index}")
    check("dragging moves it 12 frames later", abs(a.blocks[2].start - 2.48) < 1e-6, f"{a.blocks[2].start}")
    grab("tl_drag.png")
    if os.environ.get("ANIM_BARS_GUIDE"):
        grab("anim_bars_drag_2560.png", full=True)
    x, y = STATE["press"]
    ev("LEFTMOUSE", "RELEASE", x + STATE["dx"], y)
    return 1.0


@step
def s_dropped():
    sc = bpy.context.scene
    a = anim().active(sc)
    b = a.blocks[2]
    check("dropped: it starts at a time now, 2.48 s", (round(b.start, 3), b.start_rule) == (2.48, "AT"),
          f"{b.start} {b.start_rule}")
    check("built again at once: the trolley's last key 12 frames later", last_key() == STATE["end0"] + 12
          and not anim().is_stale(sc), f"{last_key()} vs {STATE['end0']}; {said()}")
    check("the message row says it", said().startswith("'Trolley' starts at 2.48 s (it started after the one above)"),
          said())
    check("one Ctrl+Z", undo() == {"FINISHED"})
    return 1.0


@step
def s_undone():
    sc = bpy.context.scene
    a = anim().active(sc)
    b = a.blocks[2]
    check("Ctrl+Z puts the step back (after the one above, 2 s) and its keys", (b.start, b.start_rule) == (2.0, "AFTER")
          and last_key() == STATE["end0"], f"{b.start} {b.start_rule} {last_key()}")
    x0, x1, ym = placed()[0]
    STATE["end"] = (x1 - 2, ym)
    ev("MOUSEMOVE", "NOTHING", x1 - 2, ym)
    ev("LEFTMOUSE", "PRESS", x1 - 2, ym)
    return 0.3


@step
def s_stretch():
    x, y = STATE["end"]
    d = twelve_frames()
    ev("MOUSEMOVE", "NOTHING", x + d / 2, y)
    ev("MOUSEMOVE", "NOTHING", x + d, y)
    return 0.4


@step
def s_stretched():
    a = anim().active(bpy.context.scene)
    check("the lift's end dragged 12 frames: it lasts 2.48 s, the camera beside it too, the trolley after it",
          (round(a.blocks[0].duration, 3), round(a.blocks[1].duration, 3), round(a.blocks[2].start, 3))
          == (2.48, 2.48, 2.48), f"{[(b.start, b.duration) for b in a.blocks]}")
    ev("ESC", "PRESS", *STATE["end"])
    ev("ESC", "RELEASE", *STATE["end"])
    return 0.5


@step
def s_escaped():
    a = anim().active(bpy.context.scene)
    check("Esc puts it back", (a.blocks[0].duration, a.blocks[2].start) == (2.0, 2.0),
          f"{[(b.start, b.duration) for b in a.blocks]}")
    sc = bpy.context.scene
    sc.frame_set(1)
    STATE["cam0"] = bpy.data.objects[anim().ANIM_CAMERA].matrix_world.translation.copy()
    x0, x1, ym = placed()[0]
    STATE["handle"] = (x0 + 3, ym)
    ev("MOUSEMOVE", "NOTHING", x0 + 3, ym)
    ev("LEFTMOUSE", "PRESS", x0 + 3, ym)
    return 0.3


@step
def s_scrub():
    win, area, region = timeline()
    x, y = STATE["handle"]
    fx, _ = region.view2d.view_to_region(26, 0, clip=False)
    ev("MOUSEMOVE", "NOTHING", region.x + fx, y)
    return 0.5


@step
def s_scrubbed():
    sc = bpy.context.scene
    j = mod("blender.joints").find(sc, "Boom")
    deg = math.degrees(mod("blender.joints").get_value(j))
    cam = bpy.data.objects[anim().ANIM_CAMERA].matrix_world.translation
    off = (cam - STATE["cam0"]).length * 1000
    check("the scrub handle: frame 26 inside the lift, the boom half way up", sc.frame_current == 26
          and 5.0 < deg < 25.0, f"frame {sc.frame_current}, boom {deg:.1f}°")
    check("only the lift moves: the riding camera stays where it was at the lift's start", off < 0.01,
          f"{off:.3f} mm")
    grab("tl_scrub.png")
    if os.environ.get("ANIM_BARS_GUIDE"):
        grab("anim_bars_scrub_2560.png", full=True)
    win, area, region = timeline()
    fx, _ = region.view2d.view_to_region(90, 0, clip=False)
    ev("MOUSEMOVE", "NOTHING", region.x + fx, STATE["handle"][1])   # past the lift's end: held at its last frame
    return 0.5


@step
def s_scrub_end():
    sc = bpy.context.scene
    check("the scrub stays inside its step (frame 51 at most)", sc.frame_current == 51, f"{sc.frame_current}")
    win, area, region = timeline()
    fx, _ = region.view2d.view_to_region(90, 0, clip=False)
    ev("LEFTMOUSE", "RELEASE", region.x + fx, STATE["handle"][1])
    return 0.5


@step
def s_blender_clicks():
    sc = bpy.context.scene
    STATE["undo_n"] = len(bpy.context.window_manager.undo_history) if hasattr(bpy.context.window_manager,
                                                                               "undo_history") else None
    win, area, region = timeline()
    fx, _ = region.view2d.view_to_region(40, 0, clip=False)
    y = region.y + region.height - 8                                       # the frame numbers
    ev("MOUSEMOVE", "NOTHING", region.x + fx, y)
    ev("LEFTMOUSE", "PRESS", region.x + fx, y)
    ev("LEFTMOUSE", "RELEASE", region.x + fx, y)
    STATE["blender_frame"] = sc.frame_current
    return 0.5


@step
def s_blender_clicked():
    sc = bpy.context.scene
    check("a click on the frame numbers still moves the frame", sc.frame_current == 40, f"{sc.frame_current}")
    win, area, region = timeline()
    fx, _ = region.view2d.view_to_region(110, 0, clip=False)              # right of every bar
    y = placed()[0][2]
    ev("MOUSEMOVE", "NOTHING", region.x + fx, y)
    ev("LEFTMOUSE", "PRESS", region.x + fx, y)
    ev("LEFTMOUSE", "RELEASE", region.x + fx, y)
    return 0.5


@step
def s_off():
    st = bars_mod().STATE
    check("a press on the empty time line is Blender's (no drag)", st["busy"] is None, f"{st}")
    bpy.context.scene.fresing.anim_bars = False
    tl_redraw()
    return 0.5


@step
def s_off_drawn():
    win, area, region = timeline()
    sc = bpy.context.scene
    sc.fresing.anim_bars = True
    p = placed()
    sc.fresing.anim_bars = False
    x0, x1, ym = p[2]
    px = pixels(grab("tl_off.png"))
    row = int(area.y + area.height - ym)
    seg = px[row, int(x0 - area.x + 8):int(x1 - area.x - 8)].astype(float)
    check("Steps on the time line off: no bars drawn (the time line's own grey, ~47; a bar is ~97)", seg.mean() < 65,
          f"{seg.mean(axis=0)}")
    a = anim().active(sc)
    STATE["start_off"] = a.blocks[2].start
    ev("MOUSEMOVE", "NOTHING", (x0 + x1) / 2, ym)
    ev("LEFTMOUSE", "PRESS", (x0 + x1) / 2, ym)
    ev("MOUSEMOVE", "NOTHING", (x0 + x1) / 2 + 30, ym)
    ev("LEFTMOUSE", "RELEASE", (x0 + x1) / 2 + 30, ym)
    return 0.5


@step
def s_off_press():
    sc = bpy.context.scene
    a = anim().active(sc)
    check("… and a press where a bar was moves no step", a.blocks[2].start == STATE["start_off"],
          f"{a.blocks[2].start}")
    sc.fresing.anim_bars = True
    # 30 steps: the redraw time of the bars
    for i in range(27):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", "Trolley", 4.0 + 0.4 * i, 0.4
        b.name = f"Step {i + 4}"
    calls = STATE["calls"] = []
    real = bars_mod()._draw_bars

    def timed(*args):
        t0 = time.perf_counter()
        real(*args)
        calls.append(time.perf_counter() - t0)
    bars_mod()._draw_bars = timed
    STATE["real"] = real
    parts = STATE["parts"] = {}
    STATE["parts_real"] = {}
    for name in ("layout", "_boxes", "_lines", "colours"):          # where the time goes (logged)
        fn = getattr(bars_mod(), name)
        STATE["parts_real"][name] = fn

        def wrap(*args, _fn=fn, _name=name, **kw):
            t0 = time.perf_counter()
            r = _fn(*args, **kw)
            parts[_name] = parts.get(_name, 0.0) + time.perf_counter() - t0
            return r
        setattr(bars_mod(), name, wrap)
    STATE["n"] = 0
    return 0.2


@step
def s_redraws():
    tl_redraw()
    STATE["n"] += 1
    if STATE["n"] < 12:
        _i[0] -= 1                                               # this step again: a redraw each time
    return 0.15


@step
def s_redraw_time():
    bars_mod()._draw_bars = STATE["real"]
    for name, fn in STATE["parts_real"].items():
        setattr(bars_mod(), name, fn)
    n = max(1, len(STATE["calls"]))
    log("of it:", {k: round(1000 * v / n, 3) for k, v in STATE["parts"].items()}, "ms a redraw")
    calls = STATE["calls"][2:] or STATE["calls"]
    ms = 1000 * sum(calls) / max(1, len(calls))
    log(f"redraw time with 30 steps: {ms:.3f} ms over {len(calls)} redraws")
    check("30 steps: the bars draw in ≤ 2 ms a redraw", calls and ms <= 2.0, f"{ms:.3f} ms")
    grab("tl_30.png")
    sc = bpy.context.scene
    a = anim().active(sc)
    while len(a.blocks) > 3:
        a.blocks.remove(len(a.blocks) - 1)
    a.blocks_index = 0
    tl_redraw()
    if os.environ.get("ANIM_BARS_GUIDE"):
        return 0.5
    return 0.2


@step
def s_guide():
    grab("step_bars.png")
    guide = os.environ.get("ANIM_BARS_GUIDE")
    if guide:
        grab("anim_bars_2560.png", full=True)
    if os.environ.get("ANIM_BARS_BIG"):
        coll = bpy.data.collections.new("FR big")
        bpy.context.scene.collection.children.link(coll)
        t0 = time.time()
        for i in range(100000):
            coll.objects.link(bpy.data.objects.new(f"E{i}", None))
        log(f"100,000 empties made in {time.time() - t0:.0f} s")
        STATE["calls"] = []
        real = bars_mod()._draw_bars

        def timed(*args):
            t0 = time.perf_counter()
            real(*args)
            STATE["calls"].append(time.perf_counter() - t0)
        bars_mod()._draw_bars = timed
        STATE["real"] = real
    return 1.0


@step
def s_big():
    if os.environ.get("ANIM_BARS_BIG"):
        for _ in range(5):
            tl_redraw()
        bars_mod()._draw_bars = STATE["real"]
        calls = STATE["calls"]
        if calls:
            log(f"beside 100,000 objects: {1000 * sum(calls) / len(calls):.3f} ms a redraw ({len(calls)})")
    return 0.2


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
        wiggle()                                         # events keep the import's timer going
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
