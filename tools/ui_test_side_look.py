"""Real-app test, the side panel's look (task 0481a): step bars, function rows, the open function's frame, the app's own
fold rows – markers found and painted over, **no marker colour left anywhere on the screen**, at 2560 and (a second
app, the same script with ``SIDELOOK_CHILD``) 1920 px wide; one function open at a time and its setting; Ctrl+click;
the theme field set and put back; a fold's state kept; the dashed line stops at its fold's end; a lesson pointing at a
folded step lights its row; a clicked joint row (0476's part show) beside the green line; "Show all of Blender" – the
look stays; a side window (Fresing Settings) untouched; the safe way back after a forced error, its one console line;
"Lines and shaded rows" off = the fallback, on = the look back.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_side_look.py
Screenshots and ui_test_side_look.log go to $UITEST_OUT (default ~/fresing_ui_test_side_look).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "sidelook",
    "checks": 49,
    "run": "app",
    "about": ("Real app: the side panel's look (task 0481a) – step bars, function rows, the open function's frame, the "
              "app's fold rows: markers found and painted over, no marker colour left on the screen at 2560 and 1920 "
              "px; one function open at a time, its setting, Ctrl+click; the theme field set and put back; a fold's "
              "state kept, its dashed line stops at its end; a lesson lights a folded step's row; a clicked row; Show "
              'all of Blender; a side window untouched; the safe way back and its one console line; Lines and shaded '
              'rows off / on (ui_test_side_look.py)'),
}

import json
import os
import subprocess
import sys
import tempfile
import time
import traceback

import bpy

CHILD = os.environ.get("SIDELOOK_CHILD", "")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_side_look"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_side_look.log"), "w")
RESULTS = []
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
TMP = tempfile.mkdtemp(prefix="fr_sidelook ")
S: dict = {}
M, CYL, J, CNC = "FRESING_PT_motion", "FRESING_PT_cylinders", "FRESING_PT_joints", "FRESING_PT_cnc"
FOLD = "fr_cylinder_setup"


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


def view():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    reg = {r.type: r for r in area.regions}
    return win, area, reg


def override(which="WINDOW"):
    win, area, reg = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg[which], scene=win.scene)


def redraw():
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            a.tag_redraw()
            for r in a.regions:
                r.tag_redraw()
    win, area, reg = view()
    S["wiggle"] = S.get("wiggle", 0) + 1
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=reg["WINDOW"].x + 600 + S["wiggle"] % 7,
                       y=reg["WINDOW"].y + 400)


def screen_px(name):
    """The whole screen as 0 … 255 bytes, y up (row 0 = the bottom, as Blender's regions count)."""
    import numpy as np
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return (px.reshape(h, w, 4) * 255).round().astype(np.uint8)


def region_px(px, region):
    win = view()[0]
    y0 = region.y + (px.shape[0] - win.height)            # the window sits at the screen's top left
    return px[y0:y0 + region.height, region.x:region.x + region.width]


def left_over(px):
    return mod("core.side_look").left_over(px)


def prefs():
    return mod("blender.prefs").get()


def opened(names, folds=(), tab="ALL"):
    panels, ui = mod("blender.panels"), mod("blender.ui")
    panels.OPEN.clear()
    panels.OPEN.update(n for n in panels.DEFAULT_OPEN if panels.role(n) not in ("fn", "left"))
    panels.OPEN.update(names)
    ui.FOLDS.clear()
    ui.FOLDS.update({k: True for k in folds})
    bpy.context.window_manager.fresing_tab = tab
    for which in ("UI", "TOOLS"):
        try:
            with override(which):
                for _ in range(40):
                    bpy.ops.view2d.scroll_up(deltax=0, deltay=200)
        except Exception:  # noqa: BLE001 - no left panel
            pass
    mod("blender.side_look").stats(reset=True)
    redraw()


def looked(tag, need=1):
    """After a redraw: markers found and painted over in the side panel, nothing left anywhere on the screen."""
    sl = mod("blender.side_look")
    st = sl.stats(reset=True)
    px = screen_px(tag)
    _w, _a, reg = view()
    n_ui = left_over(region_px(px, reg["UI"]))
    n_all = left_over(px)
    check(f"{tag}: the look drew ({st['n']} draws, {st['found']} markers found)", st["n"] >= 1 and st["found"] >= need
          and not sl.is_off(), json.dumps(st))
    check(f"{tag}: no marker colour left in the side panel, nor anywhere on the screen", n_ui == 0 and n_all == 0,
          f"{n_ui} px in the panel, {n_all} on the screen")
    return st, px


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, _a, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0 and time.time() - S["t"] < 120:
        return "wait"
    check("the test crane is imported", bpy.context.scene.fresing.model_count == 1)
    mod("blender.tour")._boom_joint(bpy.context.scene)
    p = prefs()
    check("Settings > Side panel: both ticks on by default", p.side_one_open and p.side_lines,
          f"{p.side_one_open} {p.side_lines}")
    return 1.0


# ----- the look on the screen, several states -----

STATES = [("closed", [], ()), ("step4", [M], ()), ("cylinders", [M, CYL], (FOLD,)),
          ("cnc", [M, CNC, "FRESING_PT_cnc_rotary"], ()), ("step5", ["FRESING_PT_scene", "FRESING_PT_camera"], ())]
_st = [0]


@step
def s_states():
    i, phase = divmod(_st[0], 2)
    if i >= len(STATES):
        return 0.3
    name, names, folds = STATES[i]
    if phase == 0:
        opened(names, folds)
    else:
        looked(f"{name}_{CHILD or '2560'}", need=3)
    _st[0] += 1
    return "again"


@step
def s_child():
    """The same states in a second app 1920 px wide (the same settings folder)."""
    if CHILD:
        return 0.1
    out = os.path.join(TMP, "child.json")
    env = dict(os.environ, SIDELOOK_CHILD="1920", SIDELOOK_CHILD_OUT=out, UITEST_OUT=os.path.join(OUT, "child_1920"))
    t = time.time()
    try:
        subprocess.run([bpy.app.binary_path, "-p", "0", "0", "1920", "1080", "--app-template", "fresing_render",
                        "--enable-event-simulate", "--python", os.path.abspath(__file__)], env=env, timeout=300,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        log("the 1920 app did not finish in 300 s")
    got = json.load(open(out)) if os.path.exists(out) else {"results": []}
    log(f"the 1920 app ({time.time() - t:.0f} s): {len(got['results'])} checks")
    states = [r for r in got["results"] if r[0].split(":")[0].endswith("_1920")]
    check("at 1920 px: every state drew the look and left no marker colour", len(states) == 2 * len(STATES)
          and all(r[1] for r in states), "; ".join(f"{r[0]} {r[2]}" for r in states if not r[1]) or f"{len(states)}")
    return 0.5


# ----- one function open at a time, Ctrl+click, the setting -----

def toggle(name, only=False):
    with override("UI"):
        bpy.ops.fresing.panel_toggle("EXEC_DEFAULT", name=name, only=only)


@step
def s_one_open():
    if CHILD:
        return 0.1
    panels = mod("blender.panels")
    opened([M])
    toggle(J)
    toggle(CYL)
    check("one function open at a time: opening Cylinders folds Joints", CYL in panels.OPEN and J not in panels.OPEN
          and M in panels.OPEN, str(sorted(panels.OPEN)))
    toggle("FRESING_PT_cnc_rotary")
    toggle(CNC)
    check("... a sub-function keeps its own fold, the step stays open", M in panels.OPEN and CNC in panels.OPEN
          and CYL not in panels.OPEN)
    toggle(J, only=True)
    check("Ctrl+click: only that one stays open (its step too)", J in panels.OPEN and M in panels.OPEN
          and CNC not in panels.OPEN and "FRESING_PT_scene" not in panels.OPEN, str(sorted(panels.OPEN)))
    prefs().side_one_open = False
    toggle(CYL)
    check("setting off: Joints and Cylinders both open", J in panels.OPEN and CYL in panels.OPEN)
    prefs().side_one_open = True
    redraw()
    return 0.5


@step
def s_one_open_drawn():
    if CHILD:
        return 0.1
    looked("two_open")
    opened([M])
    return 0.4


# ----- the theme field -----

@step
def s_theme():
    if CHILD:
        return 0.1
    sl, ac = mod("blender.side_look"), mod("blender.app_colour")
    th = bpy.context.preferences.themes[0].user_interface.wcol_box
    now = tuple(round(v * 255) for v in th.outline[:3])
    want = tuple(sl.current().frame)
    check("the theme's box outline is the open function's frame", max(abs(a - b) for a, b in zip(now, want)) <= 1,
          f"{now} vs {want}")
    was = sl._S["theme_was"]
    sl.put_back_theme()
    back = tuple(th.outline)
    check("... put back to the theme's own when the look goes", was and max(abs(a - b) for a, b in zip(back, was))
          < 1e-3, f"{back} vs {was}")
    ac.apply(force=True)
    again = tuple(round(v * 255) for v in th.outline[:3])
    check("... and set again by the app colour", max(abs(a - b) for a, b in zip(again, want)) <= 1, str(again))
    return 0.2


# ----- a fold's state, the dashed line's end -----

@step
def s_fold():
    if CHILD:
        return 0.1
    ui, panels = mod("blender.ui"), mod("blender.panels")
    opened([M, CYL])
    with override("UI"):
        bpy.ops.fresing.fold_toggle(key=FOLD)
    check("the fold arrow opens the fold", ui.FOLDS.get(FOLD) is True)
    toggle(J)
    toggle(CYL)
    check("its state is kept while its function was folded", ui.FOLDS.get(FOLD) is True and CYL in panels.OPEN)
    check("... and saved with the panel's state", f"fold:{FOLD}=1" in panels.saved_text())
    opened([M, CYL], ("fr_how_cylinders_u",))           # a fold near the top: its end is on the screen
    mod("blender.side_look").probe(True)
    redraw()
    return 0.6


@step
def s_fold_drawn():
    if CHILD:
        return 0.1
    sl, L = mod("blender.side_look"), mod("core.side_look")
    shot = sl.shot()
    sl.probe(False)
    if not shot:
        check("the look's own read (probe)", False, "no read")
        return 0.2
    before, _after, found = shot
    check("an open fold and its end marker found", found["fold"] and found["end"], json.dumps(
        {k: len(v) for k, v in found.items()}))
    rects, _rows = L.plan(before, found, view()[2]["UI"].width, bpy.context.preferences.system.ui_scale, sl.current())
    dashes = [r for r in rects if r.kind == "dash"]
    pairs = L._pair_folds(found)
    end = next((e for f, e in pairs if f == found["fold"][0]), None) if found["fold"] else None
    check("the dashed line runs down the fold and stops at its end", dashes and end is not None
          and min(r.y0 for r in dashes) >= end[3], f"{len(dashes)} dashes, lowest {min((r.y0 for r in dashes), default=None)}"
          f", end {end}")
    looked("fold_open")
    return 0.2


# ----- a lesson pointing into a folded step -----

@step
def s_lesson():
    if CHILD:
        return 0.1
    hl = mod("blender.highlight")
    opened([])
    hl.set_look("section", "5")
    hl.point(panel=CYL, button="fresing.cylinder_remove")
    redraw()
    return 0.8


@step
def s_lesson_drawn():
    if CHILD:
        return 0.1
    hl = mod("blender.highlight")
    redraw()
    seen = hl._S.get("seen") or {}
    S["lesson_header"] = seen.get("header")
    return 0.5


@step
def s_lesson_check():
    if CHILD:
        return 0.1
    hl = mod("blender.highlight")
    seen = hl._S.get("seen") or {}
    h = seen.get("header") or S.get("lesson_header")
    _w, _a, reg = view()
    check("a lesson pointing into folded step 4 lights its row (the look's step bar is its box)",
          h is not None and h[2] - h[0] > reg["UI"].width * 0.6, str(h))
    looked("lesson_folded_step")
    hl.clear()
    hl.set_look("section", "")
    return 0.3


# ----- a clicked row (0476a) beside the green line -----

@step
def s_row():
    if CHILD:
        return 0.1
    sc = bpy.context.scene
    opened([M, J])
    try:
        sc.fresing.joints_index = -1
    except (ValueError, TypeError):
        pass
    sc.fresing.joints_index = 0
    redraw()
    return 0.8


@step
def s_row_drawn():
    if CHILD:
        return 0.1
    ps = mod("blender.part_show")
    shown = ps.active()
    check("a clicked joint row shows its parts (0476a)", shown.get("kind") == "joints", str(shown.get("kind")))
    looked("clicked_row")
    ps.clear()
    return 0.2


# ----- Show all of Blender: the look stays -----

@step
def s_blender_all():
    if CHILD:
        return 0.1
    with override():
        r = bpy.ops.fresing.blender_all()
    check("Show all of Blender", r == {"FINISHED"}, str(r))
    opened([M, CYL])
    return 1.0


@step
def s_blender_all_drawn():
    if CHILD:
        return 0.1
    looked("blender_all")
    with override():
        bpy.ops.fresing.blender_all()
    return 1.0


# ----- a side window: untouched -----

@step
def s_window():
    if CHILD:
        return 0.1
    S["windows"] = len(bpy.context.window_manager.windows)
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT")
    return 1.5


@step
def s_window_drawn():
    if CHILD:
        return 0.1
    wm = bpy.context.window_manager
    if len(wm.windows) <= S["windows"] and time.time() - S.setdefault("t_win", time.time()) < 20:
        return "wait"                                   # task 0583a: a busy runner opens it later than 1.5 s
    check("Fresing Settings opened as a window", len(wm.windows) > S["windows"], str(len(wm.windows)))
    redraw()
    return 0.6


@step
def s_window_check():
    if CHILD:
        return 0.1
    sl = mod("blender.side_look")
    px = screen_px("side_window")
    check("a side window carries no marker and nothing is left on the screen", left_over(px) == 0,
          f"{left_over(px)} px")
    wm = bpy.context.window_manager
    for w in list(wm.windows)[1:]:
        with bpy.context.temp_override(window=w):
            bpy.ops.wm.window_close()
    check("... and the look still on", not sl.is_off())
    return 1.0


# ----- the safe way back -----

class Tee:
    def __init__(self, a):
        self.a, self.text = a, []

    def write(self, s):
        self.text.append(s)
        return self.a.write(s)

    def flush(self):
        self.a.flush()


@step
def s_error():
    if CHILD:
        return 0.1
    sl = mod("blender.side_look")
    S["tee"] = Tee(sys.stdout)
    sys.stdout = S["tee"]
    sl._S["error_test"] = True
    opened([M, CYL], (FOLD,))
    return 0.6


@step
def s_error_more():
    if CHILD:
        return 0.1
    redraw()
    return 0.6


@step
def s_error_check():
    if CHILD:
        return 0.1
    sl = mod("blender.side_look")
    sys.stdout = S["tee"].a
    text = "".join(S["tee"].text)
    check("a forced error switches the look off for the session", sl.is_off())
    n = text.count("Fresing Render: side panel look off:")
    check("... with ONE console line", n == 1, f"{n} lines")
    px = screen_px("fallback_error")
    check("... the fallback draws no marker", left_over(px) == 0, f"{left_over(px)} px")
    sl._S["error_test"] = False
    sl.reset()
    redraw()
    return 0.6


@step
def s_back():
    if CHILD:
        return 0.1
    looked("look_back")
    prefs().side_lines = False
    opened([M, CYL], (FOLD,))
    return 0.6


@step
def s_off():
    if CHILD:
        return 0.1
    sl = mod("blender.side_look")
    st = sl.stats(reset=True)
    px = screen_px("lines_off")
    check("'Lines and shaded rows' off: the fallback – no markers drawn, none read", st["n"] == 0
          and left_over(px) == 0 and not sl.is_off(), json.dumps(st))
    prefs().side_lines = True
    opened([M, CYL], (FOLD,))
    return 0.6


@step
def s_on_again():
    if CHILD:
        return 0.1
    looked("lines_on_again")
    return 0.2


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    if CHILD and os.environ.get("SIDELOOK_CHILD_OUT"):
        with open(os.environ["SIDELOOK_CHILD_OUT"], "w") as fh:
            json.dump({"results": RESULTS}, fh)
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
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "wait":
        return 0.5
    if r == "again":
        return 0.5
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
