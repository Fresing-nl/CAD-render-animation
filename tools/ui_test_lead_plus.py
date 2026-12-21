"""Real-app test, task 0786 (0764's gap 1): pressing + in Edit lead motions… many times never stops the app – with
lead motions that run other lead motions, stops on their sliders, and the mouse running over the window's sliders
right after each press (the events Blender handles before it draws the window again). Each + is a real mouse click,
found by its pixels as ``ui_test_lead_first.py`` does.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/lp UITEST_PRESSES=200 xvfb-run -a -s "-screen 0 1800x1200x24" \\
        blender -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lead_plus.py
"""

META = {
    "key": "leadplus",
    "checks": 10,
    "run": "app",
    "about": ("Real app: + in Edit lead motions… pressed again and again (lead motions of lead motions, stops, the mouse "
              "over the sliders at once) – the app never stops (ui_test_lead_plus.py)"),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lead_plus"))
PRESSES = int(os.environ.get("UITEST_PRESSES", "40"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lead_plus.log"), "w")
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


def edit_window():
    return mod("blender.lead_strip").window()


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()
            for r in a.regions:
                r.tag_redraw()


def grab(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def pixels(path):
    raw = subprocess.run(["convert", path, "-depth", "8", "ppm:-"], capture_output=True, check=False).stdout
    parts = raw.split(b"\n", 3)
    w, h = (int(v) for v in parts[1].split())
    return w, h, parts[3]


def diff_box(a, b):
    import numpy as np
    wa, ha, da = pixels(a)
    wb, hb, db = pixels(b)
    if (wa, ha) != (wb, hb):
        return None
    pa = np.frombuffer(da[:wa * ha * 3], np.uint8).reshape(ha, wa, 3).astype(int)
    pb = np.frombuffer(db[:wb * hb * 3], np.uint8).reshape(hb, wb, 3).astype(int)
    d = np.abs(pa - pb).sum(axis=2) > 24
    ys, xs = np.nonzero(d)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def to_window(win, x, y):
    _sw, sh, _d = pixels(S["screen"])
    return int(x - win.x), int((sh - y) - win.y)


# ---------------------------------------------------------------------------

@step
def s_splash():
    win = win0()
    win.event_simulate(type="ESC", value="PRESS")
    win.event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_import():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t_import"] = time.time()
    return 1.0


@step
def s_setup():
    """Two lead motions of joints, one that runs both (with a stop on its slider) – 0764's case."""
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t_import"] < 120:
        return "again"
    mod("blender.tour")._boom_joint(sc)
    mod("blender.lessons.crane")._trolley(sc)
    LM = mod("blender.lead_motions")
    if os.environ.get("UITEST_WITHOUT_0786"):                # the control: the page is not drawn again at once
        LM.settle_windows = lambda: None
    free = [j.name for j in LM.free_joints(sc)]
    a = LM.add(sc, "Boom")
    LM.add_row(sc, a, free[0])
    b = LM.add(sc, "Trolley")
    LM.add_row(sc, b, free[1 % len(free)])
    c = LM.add(sc, "Both")
    LM.add_child_row(sc, c, "Boom", 0.0, 50.0)
    LM.add_child_row(sc, c, "Trolley", 50.0, 100.0)
    st = c.stops.add()
    st.name, st.at = "Half", 50.0
    LM.set_position(c, 30.0)
    check("three lead motions, one runs the other two and has a stop",
          [m.name for m in sc.fresing.lead_motions] == ["Boom", "Trolley", "Both"] and len(c.rows) == 2)
    with override():
        bpy.ops.fresing.lead_edit("INVOKE_DEFAULT")
    S["t_open"] = time.time()
    return 2.0


@step
def s_wait():
    win = edit_window()
    if win is None and time.time() - S["t_open"] < 30:
        return "again"
    check("Edit lead motions… opens", win is not None)
    redraw()
    return 1.5


@step
def s_find():
    """The + as drawn, then greyed (``ui_lead_motions.MARK``): where they differ is the button."""
    ui_lm = mod("blender.ui_lead_motions")
    if "plain" not in S:
        S["plain"] = S["screen"] = grab("_plain.png")
        ui_lm.MARK[0] = "new"
        redraw()
        return "again"
    red = grab("_red.png")
    ui_lm.MARK[0] = ""
    redraw()
    box = diff_box(S.pop("plain"), red)
    log(f"the + differs in {box}")
    tries = S.get("tries", 0)
    if (box is None or box[2] - box[0] > 80) and tries < 3:
        S["tries"] = tries + 1
        return "again"
    S["box"] = box
    check("the + of the lead motions list is found", box is not None and box[2] - box[0] < 80, str(box))
    return 0.3


@step
def s_press():
    """One press of +, then the mouse over the whole page (its sliders) in the same step: Blender handles those
    events against the page as it was drawn before the press. Every third press goes back to the lead motion that runs
    the others first (its Now slider and stop chip under the mouse)."""
    box = S.get("box")
    if box is None:
        return 0.2
    win = edit_window()
    if win is None:
        check("the window stays open", False)
        return 0.2
    k = S.get("n", 0)
    if k >= PRESSES:
        return 0.3
    sc = bpy.context.scene
    if k % 3 == 2:
        sc.fresing.lead_index = 2                   # "Both" picked again: its page under the mouse
        redraw()
        S["n"] = k
        S.setdefault("back", 0)
        if not S.get("drawn_back"):
            S["drawn_back"] = True
            return "again"
    S["drawn_back"] = False
    if k % 3 == 2 and os.environ.get("UITEST_PLAY", "1") == "1":
        area = win.screen.areas[0]
        reg = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg):
            bpy.ops.fresing.lead_test("INVOKE_DEFAULT", index=2)   # "Both" plays while + is pressed
    x, y = to_window(win, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    for yy in (range(y, max(10, y - 600), -12) if os.environ.get("UITEST_SWEEP", "1") == "1" else ()):        # down the page: the box with Now, the rows, the bars
        for xx in (x - 60, x - 200, x - 340):
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=max(5, xx), y=yy)
    S["n"] = k + 1
    if (k + 1) % 20 == 0:
        log(f"{k + 1} presses, {len(sc.fresing.lead_motions)} lead motions")
    return "again" if k + 1 < PRESSES else 0.5


@step
def s_check():
    sc = bpy.context.scene
    n = len(sc.fresing.lead_motions)
    check(f"{PRESSES} presses of + with the mouse over the page: the app still runs", True, f"{n} lead motions")
    check("every press made one lead motion", n == 3 + PRESSES, f"{n}, want {3 + PRESSES}")
    names = [m.name for m in sc.fresing.lead_motions]
    check("their names are their own", len(set(names)) == len(names))
    grab("01_after.png")
    return 0.3


@step
def s_page():
    """The lead motion that runs the others picked again: its page and strip as the owner sees them (0764's gaps 2, 3)."""
    sc = bpy.context.scene
    sc.fresing.lead_index = 2
    redraw()
    return 1.0


@step
def s_page_check():
    """A picture of the page, then Return and Space with the mouse over it (the window must stay, nothing plays)."""
    sc = bpy.context.scene
    LM = mod("blender.lead_motions")
    S["strip_error"] = mod("blender.lead_strip").STATE.get("error", "?")
    words = getattr(LM, "rows_words", None)
    S["words"] = words(sc.fresing.lead_motions[2]) if words else "?"
    win = edit_window()
    if win is not None:
        path = grab("02_window.png")
        subprocess.run(["convert", path, "-crop", f"{win.width}x{win.height}+{win.x}+0", "+repage",
                        os.path.join(OUT, "02_window_crop.png")], check=False)
        x, y = win.width - 30, win.height - 48     # the page's first line, beside its words: no button there
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        win.event_simulate(type="RET", value="PRESS", x=x, y=y)
        win.event_simulate(type="RET", value="RELEASE", x=x, y=y)
        win.event_simulate(type="SPACE", value="PRESS", x=x, y=y)
        win.event_simulate(type="SPACE", value="RELEASE", x=x, y=y)
    return 1.5


@step
def s_keys_check():
    err = S["strip_error"]
    check("the strip of a lead motion with a stop draws without an error", not err, err)
    check("the list says '2 lead motions' for it, no joints", S["words"] == "2 lead motions", S["words"])
    check("Return over the window leaves it open", edit_window() is not None)
    playing = any(w.screen.is_animation_playing for w in bpy.context.window_manager.windows)
    check("Space over the window does not play the animation", not playing)
    if playing:
        with override():
            bpy.ops.screen.animation_cancel(restore_frame=True)
    return 0.3


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
        return 0.25
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
