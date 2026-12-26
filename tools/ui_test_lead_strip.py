"""Real-app test, task 0572c: the lead motions window's strip of bars, in the real app.

On the test crane (Boom + Trolley joints): two children ("Boom up" 0 → 30°, "Trolley out" 0 → the trolley's run) and a
composite "Set up" (Boom up 0–60 %, Trolley out 40–100 %, a joint row Boom 20° → 10° over 50–100 %, a stop at 60 %).
Edit lead motions… opens at 720 × 960 and lays the strip out at its bottom by itself; the selected bar is drawn in the
app colour; a bar's end dragged 20 %, a bar's middle 10 %, a stop's tick moved, the ruler (the slider – the model at the
core's values); Esc during a drag puts the bar back and leaves the window open; one Undo per drag; the strip redraws
after a page edit; the bars' buttons (Put it after, All at once, One after another, Add pause after, Stops at the bar
ends, Make the way back, Add refused with its sentence); Record bars; Esc over the strip closes the window and it opens
again with its strip.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ls xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lead_strip.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "leadstrip",
    "checks": 31,
    "run": "app",
    "about": ("Real app: the lead motions window's strip of bars – laid out by itself, the selected bar in the app "
              "colour, a bar / its end / a stop / the ruler dragged, Esc during a drag, one Undo per drag, redrawn "
              "after a page edit, the bars' buttons, Record bars, closed and opened again (ui_test_lead_strip.py)"),
}

import importlib
import math
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lead_strip"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lead_strip.log"), "w")
RESULTS = []
S = {}
STEPS = []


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


def override():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def val(sc, name):
    joints = mod("blender.joints")
    return joints.get_value(joints.find(sc, name))


def lib(sc):
    lm = mod("blender.lead_motions")
    return {m.name: lm.to_core(m) for m in sc.fresing.lead_motions}


@step
def s_splash():
    win = win0()
    win.event_simulate(type="ESC", value="PRESS")            # the splash (its own step, CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t_import"] = time.time()
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t_import"] < 120:
        return "again"
    check("the test crane is imported", sc.fresing.model_count > 0)
    tour = mod("blender.tour")
    tour._boom_joint(sc)
    mod("blender.lessons.crane")._trolley(sc)
    lm = mod("blender.lead_motions")
    core = mod("core.lead_motions")
    S["run"] = tour.TROLLEY_RUN
    lm.add(sc, "Boom up", [core.Row("Boom", 0.0, math.radians(30))])
    lm.add(sc, "Trolley out", [core.Row("Trolley", 0.0, S["run"], easing="LINEAR")])
    comp = lm.add(sc, "Set up")
    lm.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lm.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    lm.set_stops(comp, [core.Stop("Boom done", 60.0)])
    with lm.quiet():                                        # a joint row beside the children: its bar too
        r = comp.rows.add()
        r.joint = "Boom"
        r["v0"], r["v1"] = math.radians(20), math.radians(10)
        r.start, r.end = 50.0, 100.0
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    check("a composite of two children and a joint row", [r.kind for r in comp.rows] == ["LEAD", "LEAD", "JOINT"],
          str([r.kind for r in comp.rows]))
    return 0.5



import subprocess
import numpy as np


def strip():
    ls = mod("blender.lead_strip")
    win = ls.window()
    a = ls.strip_area(win)
    reg = next((r for r in a.regions if r.type == "WINDOW"), None) if a else None
    return win, a, reg


def shot(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def ev(win, kind, value, x, y, **kw):
    win.event_simulate(type=kind, value=value, x=int(x), y=int(y), **kw)


@step
def s_open():
    mod("blender.prefs").get().window_places = ""           # (a test before this one may have made the window smaller)
    with override():
        r = bpy.ops.fresing.lead_edit("INVOKE_DEFAULT")       # (its invoke lays the strip out by itself)
    S["t_open"] = time.time()
    check("Edit lead motions… opens", r == {"FINISHED"}, str(r))
    return 1.0


@step
def s_wait():
    win, a, reg = strip()
    if (reg is None or reg.height < 50) and time.time() - S["t_open"] < 30:
        return "again"
    check("the strip's area is laid out at the window's bottom by itself", reg is not None and reg.width > 300
          and a.y == min(x.y for x in win.screen.areas), f"{reg.width}x{reg.height}" if reg else "none")
    S["t_strip"] = time.time() - S["t_open"]
    scale = bpy.context.preferences.system.ui_scale * bpy.context.preferences.system.pixel_size
    check("the window opens 720 x 960", abs(win.width - 720 * scale) < 40 and abs(win.height - 960 * scale) < 80,
          f"{win.width}x{win.height}")
    log(f"strip laid out {S['t_strip']:.1f} s after the press; window {win.width}x{win.height}; areas "
        + str([(x.type, x.x, x.y, x.width, x.height) for x in win.screen.areas]))
    for x in win.screen.areas:
        x.tag_redraw()
    return 1.5


def ui_scale():
    return bpy.context.preferences.system.ui_scale or 1.0


def bar_xy(index, where):
    win, a, reg = strip()
    sc = bpy.context.scene
    lm = mod("blender.lead_motions").active(sc)
    lay = mod("blender.lead_strip").layout_of(reg, sc, lm)
    p = next(p for p in lay.placed if p.bar.index == index)
    y = (p.y0 + p.y1) / 2
    x = {"end": p.x1 - 3, "start": p.x0 + 3, "body": (p.x0 + p.x1) / 2}[where]
    return win, reg.x + x, reg.y + y, lay


@step
def s_probe():
    win, a, reg = strip()
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Set up"]
    lay = mod("blender.lead_strip").layout_of(reg, sc, lm)
    p = next(p for p in lay.placed if p.bar.index == lm.rows_index)
    ls = mod("blender.lead_strip")
    ls.STATE["probe"] = ((p.x0 + p.x1) / 2 + 30, p.y0 + 3)            # inside the bar, under no words
    ls.STATE["probed"] = None
    a.tag_redraw()
    return 0.8


@step
def s_probe_check():
    ls = mod("blender.lead_strip")
    got = ls.STATE.get("probed")
    ls.STATE["probe"] = None
    want = ls._app_colour()
    ok = isinstance(got, tuple) and max(abs(got[k] - want[k]) for k in range(3)) < 0.12
    check("the selected bar is drawn in the app colour", ok, f"drawn {got}, app colour {want}")
    shot("01_open.png")
    ms = ls.STATE["draw_ms"]
    check("the strip was drawn", len(ms) > 0, str(len(ms)))
    if ms:
        log(f"strip drawing: {len(ms)} draws, median {sorted(ms)[len(ms)//2]:.2f} ms, slowest {max(ms):.2f} ms")
    with override():
        bpy.ops.ed.undo_push(message="before the drags")
    win, x, y, lay = bar_xy(1, "end")
    S["ppp"] = lay.px_per_pct()
    ev(win, "MOUSEMOVE", "NOTHING", x, y)
    return 0.3


@step
def s_press_end():
    win, x, y, lay = bar_xy(1, "end")
    ev(win, "LEFTMOUSE", "PRESS", x, y)
    S["end_xy"] = (x, y)
    return 0.2


@step
def s_move_end():
    win = strip()[0]
    x, y = S["end_xy"]
    for k in range(1, 6):
        ev(win, "MOUSEMOVE", "NOTHING", x - k * 4 * S["ppp"], y)
    return 0.3


@step
def s_release_end():
    win = strip()[0]
    x, y = S["end_xy"]
    ev(win, "LEFTMOUSE", "RELEASE", x - 20 * S["ppp"], y)
    sc = bpy.context.scene
    r = sc.fresing.lead_motions["Set up"].rows[1]
    check("dragging a bar's right end 20 % left: the bar ends at 80 %", abs(r.end - 80.0) < 1.01 and r.start == 40.0,
          f"{r.start}-{r.end}")
    shot("02_end_dragged.png")
    return 0.5


@step
def s_esc_drag():
    win, x, y, lay = bar_xy(0, "body")
    ev(win, "MOUSEMOVE", "NOTHING", x, y)
    ev(win, "LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 4):
        ev(win, "MOUSEMOVE", "NOTHING", x + k * 5 * S["ppp"], y)
    S["esc_xy"] = (x, y)
    return 0.3


@step
def s_esc_drag2():
    win = strip()[0]
    x, y = S["esc_xy"]
    S["esc_mid"] = (round(bpy.context.scene.fresing.lead_motions["Set up"].rows[0].start),)
    ev(win, "ESC", "PRESS", x, y)
    ev(win, "ESC", "RELEASE", x, y)
    return 0.4


@step
def s_esc_check():
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Set up"]
    r = lm.rows[0]
    check("a press on a bar selects its row", lm.rows_index == 0, str(lm.rows_index))
    check("Esc during a drag puts the bar back", S["esc_mid"][0] > 5 and (r.start, r.end) == (0.0, 60.0),
          f"moved to {S['esc_mid']}, back at {r.start}-{r.end}")
    check("Esc during a drag leaves the window open", mod("blender.lead_strip").window() is not None)
    win, x, y, lay = bar_xy(0, "body")
    ev(win, "LEFTMOUSE", "RELEASE", x, y)                    # (a stray release: nothing)
    return 0.3


@step
def s_body():
    win, x, y, lay = bar_xy(0, "body")
    ev(win, "MOUSEMOVE", "NOTHING", x, y)
    ev(win, "LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 6):
        ev(win, "MOUSEMOVE", "NOTHING", x + k * 2 * S["ppp"], y)
    ev(win, "LEFTMOUSE", "RELEASE", x + 10 * S["ppp"], y)
    return 0.5


@step
def s_body_check():
    r = bpy.context.scene.fresing.lead_motions["Set up"].rows[0]
    check("dragging a bar's middle 10 % right moves it as it is", abs(r.start - 10) < 1.01 and abs(r.end - 70) < 1.01,
          f"{r.start}-{r.end}")
    return 0.3


@step
def s_stop():
    win, a, reg = strip()
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Set up"]
    lay = mod("blender.lead_strip").layout_of(reg, sc, lm)
    x, y = reg.x + lay.x_of(lm.stops[0].at), reg.y + lay.ruler[0] + 3
    ev(win, "MOUSEMOVE", "NOTHING", x, y)
    ev(win, "LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 6):
        ev(win, "MOUSEMOVE", "NOTHING", x + k * S["ppp"], y)
    ev(win, "LEFTMOUSE", "RELEASE", x + 5 * S["ppp"], y)
    return 0.4


@step
def s_stop_check():
    lm = bpy.context.scene.fresing.lead_motions["Set up"]
    check("dragging a stop's tick moves the stop", abs(lm.stops[0].at - 65.0) < 1.01 and lm.position == 0.0,
          f"{lm.stops[0].at} %, slider {lm.position}")
    return 0.3


@step
def s_ruler():
    win, a, reg = strip()
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Set up"]
    lay = mod("blender.lead_strip").layout_of(reg, sc, lm)
    y = reg.y + lay.ruler[0] + 16 * ui_scale()                # above the stops' ticks
    ev(win, "MOUSEMOVE", "NOTHING", reg.x + lay.x_of(10), y)
    ev(win, "LEFTMOUSE", "PRESS", reg.x + lay.x_of(10), y)
    for k in range(1, 9):
        ev(win, "MOUSEMOVE", "NOTHING", reg.x + lay.x_of(10 + k * 5), y)
    S["ruler_y"] = y
    return 0.3


@step
def s_ruler_check():
    win, a, reg = strip()
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Set up"]
    lay = mod("blender.lead_strip").layout_of(reg, sc, lm)
    ev(win, "LEFTMOUSE", "RELEASE", reg.x + lay.x_of(50), S["ruler_y"])
    core = mod("core.lead_motions")
    want = core.values(mod("blender.lead_motions").to_core(lm), lm.position, lib(sc))
    worst = max(abs(val(sc, j) - v) for j, v in want.items())
    check("dragging the ruler moves the slider and the model", abs(lm.position - 50) < 1.0 and worst < 1e-5,
          f"{lm.position:.2f} %, {worst:.1e}")
    ms = mod("blender.lead_strip").STATE.get("drag_ms") or [0.0]
    log(f"a ruler drag's move: median {sorted(ms)[len(ms)//2]:.2f} ms, slowest {max(ms):.2f} ms ({len(ms)} moves)")
    shot("03_ruler.png")
    win = mod("blender.lead_strip").window()                  # the guide's picture: the window alone
    path = os.path.join(OUT, "lead_bars.png")
    subprocess.run(["import", "-window", "root", "-crop", f"{win.width}x{win.height}+{max(0, win.x)}+"
                    f"{max(0, win0().height - win.y - win.height)}", "+repage", path], check=False)
    ls = mod("blender.lead_strip")
    warn = ls.warnings(sc, lm)
    log("warning line: " + " | ".join(warn))
    check("the warning line names the Boom's jump / overlap", any("Boom" in w for w in warn), str(warn))
    return 0.5


@step
def s_undo():
    with override():
        bpy.ops.ed.undo()
    return 0.8


@step
def s_undo2():
    lm = bpy.context.scene.fresing.lead_motions["Set up"]
    check("Undo 1: the ruler drag back", abs(lm.position - 0.0) < 1e-6, f"{lm.position}")
    with override():
        bpy.ops.ed.undo()
    return 0.8


@step
def s_undo3():
    lm = bpy.context.scene.fresing.lead_motions["Set up"]
    check("Undo 2: the stop drag back", abs(lm.stops[0].at - 60.0) < 1e-6, f"{lm.stops[0].at}")
    with override():
        bpy.ops.ed.undo()
    return 0.8


@step
def s_undo_check():
    r = bpy.context.scene.fresing.lead_motions["Set up"].rows[0]
    check("Undo 3: the body drag back", abs(r.start - 0) < 1e-6 and abs(r.end - 60) < 1e-6, f"{r.start}-{r.end}")
    t = mod("blender.lead_motions").TIMING
    log(f"last model move: {t['last_ms']:.2f} ms, moves {t['count']}")
    return 0.3


@step
def s_page_edit():
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Set up"]
    lm.rows[0].end = 55.0                                      # as the page's Ends at field sets it
    S["edit_key"] = mod("blender.lead_strip").shown_key(sc, lm)
    return 0.8


@step
def s_page_edit_check():
    ls = mod("blender.lead_strip")
    check("the strip redraws after a page edit", ls.STATE.get("drawn_key") == S["edit_key"],
          str(ls.STATE.get("drawn_key") == S["edit_key"]))
    return 0.2


def ops_call(name, **kw):
    win = mod("blender.lead_strip").window()
    page = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    reg = next(r for r in page.regions if r.type == "TOOLS")
    with bpy.context.temp_override(window=win, screen=win.screen, area=page, region=reg):
        return getattr(bpy.ops.fresing, name)("EXEC_DEFAULT", True, **kw)


def rows():
    lm = bpy.context.scene.fresing.lead_motions["Set up"]
    return [(round(r.start, 2), round(r.end, 2)) for r in lm.rows]


@step
def s_buttons():
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions["Set up"]
    C = mod("core.lead_motions")
    L = mod("blender.lead_motions")
    ov = C.overlaps(L.to_core(lm), L.all_core(sc))
    check("an overlap to put after", bool(ov), str([o.text for o in ov]))
    if ov:
        ops_call("lead_bars", do="AFTER", i=int(ov[0][5]), j=int(ov[0][6]))
        check("Put it after: the later bar starts where the other ends", rows()[int(ov[0][6])][0]
              == rows()[int(ov[0][5])][1], str(rows()))
    ops_call("lead_bars", do="ALL")
    check("All at once: every bar 0-100 %", rows() == [(0.0, 100.0)] * 3, str(rows()))
    sc.fresing.lead_overlap = 0.0
    ops_call("lead_bars", do="SEQ", pace=False)
    check("One after another, equal bars", rows() == [(0.0, 33.333), (33.333, 66.667), (66.667, 100.0)]
          or all(abs(a - b) < 0.01 for x, y in zip(rows(), [(0, 33.333), (33.333, 66.667), (66.667, 100)])
                 for a, b in zip(x, y)), str(rows()))
    lm.rows_index = 0
    ops_call("lead_bars", do="PAUSE", size=10.0)
    p = C.pauses(L.to_core(lm))
    check("Add pause after the first bar: 10 % where nothing moves", any(abs((b - a) - 10) < 0.01 for a, b in p),
          str(p))
    ops_call("lead_bars", do="STOPS")
    check("Stops at the bar ends", [s.name for s in lm.stops][:2] == ["Start", "After Boom up"],
          str([(s.name, s.at) for s in lm.stops]))
    ops_call("lead_way_back")
    back = sc.fresing.lead_motions.get("Set up – back")
    check("Make the way back: a new lead motion, the same way reversed", back is not None and len(back.rows) == 3,
          str([m.name for m in sc.fresing.lead_motions]))
    sc.fresing.lead_index = [m.name for m in sc.fresing.lead_motions].index("Set up")
    r = ops_call("lead_add_child", child="Set up")
    check("Add refuses the lead motion itself", r == {"CANCELLED"}
          and "itself" in mod("blender.lead_strip").STATE.get("refused", ""),
          mod("blender.lead_strip").STATE.get("refused", ""))
    for a in mod("blender.lead_strip").window().screen.areas:
        a.tag_redraw()
    return 1.0


@step
def s_buttons_shot():
    shot("04_buttons.png")
    sc = bpy.context.scene
    for m in sc.fresing.lead_motions:
        m["position"] = 0.0
    ops_call("lead_record_bars")
    return 0.4


@step
def s_rec1():
    sc = bpy.context.scene
    for k in range(1, 11):
        sc.fresing.lead_motions["Trolley out"].position = 10.0 * k     # dragged first
    return 0.6


@step
def s_rec2():
    sc = bpy.context.scene
    for k in range(1, 11):
        sc.fresing.lead_motions["Boom up"].position = 10.0 * k          # then this one, after a wait
    return 0.3


@step
def s_rec_stop():
    sc = bpy.context.scene
    ops_call("lead_record_bars", stop=True)
    lm = sc.fresing.lead_motions["Set up"]
    got = [(r.child, round(r.start), round(r.end)) for r in lm.rows]
    check("Record bars: two bars in the order the sliders were dragged, a pause between",
          [g[0] for g in got] == ["Trolley out", "Boom up"] and got[1][1] > got[0][2], str(got))
    for a in mod("blender.lead_strip").window().screen.areas:
        a.tag_redraw()
    return 1.0


@step
def s_rec_shot():
    shot("05_recorded.png")
    return 0.3


@step
def s_close():
    win, a, reg = strip()
    x, y = reg.x + reg.width / 2, reg.y + 30
    ev(win, "MOUSEMOVE", "NOTHING", x, y)
    ev(win, "ESC", "PRESS", x, y)                             # Esc over the strip, no drag: the window closes
    ev(win, "ESC", "RELEASE", x, y)
    S["t_close"] = time.time()
    return 1.0


@step
def s_closed():
    if mod("blender.lead_strip").window() is not None and time.time() - S["t_close"] < 5:
        return "again"
    check("Esc over the strip (no drag) closes the window", mod("blender.lead_strip").window() is None)
    with override():
        bpy.ops.fresing.lead_edit("INVOKE_DEFAULT")
    S["t_open"] = time.time()
    return 1.0


@step
def s_reopened():
    win, a, reg = strip() if mod("blender.lead_strip").window() is not None else (None, None, None)
    if (reg is None or reg.height < 50) and time.time() - S["t_open"] < 30:
        return "again"
    check("opened again, the window has its strip", reg is not None and reg.width > 300
          and len(win.screen.areas) == 2, str([(x.type, x.height) for x in win.screen.areas]) if win else "none")
    a.tag_redraw()
    return 1.0


@step
def s_reopened_drawn():
    sc = bpy.context.scene
    ls = mod("blender.lead_strip")
    check("…and draws the picked lead motion's bars", ls.STATE.get("drawn_key") == ls.shown_key(
        sc, mod("blender.lead_motions").active(sc)))
    shot("06_reopened.png")
    return 0.3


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
