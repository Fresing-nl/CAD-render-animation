"""Real-app test, task 0695 (0664 row 6, the owner's pick 3): a CAD engineer's first lead motion from a joint in three
clicks, in Edit lead motions… – **+** (a new lead motion, called "Lead motion"), **+** by the Rows list (the list of
joints opens), the joint (it becomes the row). Every click is a real mouse click on the window: the buttons are found
by their pixels (``ui_lead_motions.MARK`` draws one greyed for a moment), the menu by what its opening changed.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/lf xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lead_first.py
"""

META = {
    "key": "leadfirst",
    "checks": 7,
    "run": "app",
    "about": ("Real app: a first lead motion from a joint in three clicks – + (named \"Lead motion\"), + by the Rows "
              "list, the joint in its list (ui_test_lead_first.py)"),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lead_first"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lead_first.log"), "w")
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
    """(width, height, bytes) of the picture as plain RGB (ImageMagick → PPM; Blender's Python has no Pillow)."""
    raw = subprocess.run(["convert", path, "-depth", "8", "ppm:-"], capture_output=True, check=False).stdout
    parts = raw.split(b"\n", 3)
    w, h = (int(v) for v in parts[1].split())
    return w, h, parts[3]


def diff_box(a, b):
    """(x0, y0, x1, y1) of the pixels that differ between two pictures of the screen (y from the top), or None."""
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
    """A screen pixel (y from the top) as the edit window's event place (y from its bottom). Without a window manager
    the window lies at its own x, y on the screen (Blender's y from the screen's bottom)."""
    _sw, sh, _d = pixels(S["screen"]) if "screen" in S else (0, 0, 0)
    return int(x - win.x), int((sh - y) - win.y)


def click(win, x, y):
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def move_away(win):
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=win.width // 2, y=win.height // 2 + 7)


# ---------------------------------------------------------------------------

@step
def s_splash():
    win = win0()
    win.event_simulate(type="ESC", value="PRESS")            # the splash (its own step, CLAUDE.md 8)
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
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t_import"] < 120:
        return "again"
    mod("blender.tour")._boom_joint(sc)
    mod("blender.lessons.crane")._trolley(sc)
    free = [j.name for j in mod("blender.lead_motions").free_joints(sc)]
    S["first_joint"] = free[0] if free else ""
    check("the test crane with its joints and no lead motion", len(free) >= 2 and not len(sc.fresing.lead_motions),
          str(free))
    with override():
        r = bpy.ops.fresing.lead_edit("INVOKE_DEFAULT")
    S["t_open"] = time.time()
    return 2.0


@step
def s_wait():
    win = edit_window()
    if win is None and time.time() - S["t_open"] < 30:
        return "again"
    check("Edit lead motions… opens", win is not None)
    if win is not None:
        log(f"edit window at {win.x}, {win.y}, {win.width} x {win.height}")
    redraw()
    return 1.5


def find(mark, name):
    """Two pictures – the + as drawn, then greyed – and the box where they differ (screen pixels, y from the top)."""
    ui_lm = mod("blender.ui_lead_motions")
    if "plain_" + name not in S:
        S["plain_" + name] = grab(f"_{name}_plain.png")
        S["screen"] = S["plain_" + name]
        ui_lm.MARK[0] = mark
        redraw()
        return None
    red = grab(f"_{name}_red.png")
    ui_lm.MARK[0] = ""
    redraw()
    box = diff_box(S.pop("plain_" + name), red)
    log(f"the + ({name}) differs in {box}")
    return box


def _find_step(mark, name):
    def fn():
        box = find(mark, name)
        if box is None and "plain_" + name in S:
            return "again"                                   # the red picture at the next call
        tries = S.get("tries_" + name, 0)
        if (box is None or box[2] - box[0] > 80) and tries < 3:
            S["tries_" + name] = tries + 1                   # a redraw elsewhere changed more: once again
            return "again"
        S["box_" + name] = box
        return 0.3
    fn.__name__ = "find_" + name
    return fn


STEPS.append(_find_step("new", "new"))


@step
def s_click_new():
    box = S.get("box_new")
    check("the + of the lead motions list is found", box is not None and box[2] - box[0] < 80, str(box))
    if box is None:
        return 0.3
    win = edit_window()
    x, y = to_window(win, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    S["clicks"] = 1
    click(win, x, y)                                         # click 1: a new lead motion
    move_away(win)
    return 1.2


@step
def s_new_check():
    sc = bpy.context.scene
    names = [m.name for m in sc.fresing.lead_motions]
    check('click 1 makes the first lead motion, called "Lead motion"', names == ["Lead motion"], str(names))
    redraw()
    return 1.2


STEPS.append(_find_step("rows", "rows"))


@step
def s_click_rows():
    box = S.get("box_rows")
    check("the + by the Rows list is found", box is not None and box[2] - box[0] < 80, str(box))
    if box is None:
        return 0.3
    win = edit_window()
    S["before_menu"] = grab("_before_menu.png")
    x, y = to_window(win, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    S["clicks"] += 1
    S["rows_xy"] = (x, y)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    return 0.4


@step
def s_press_rows():
    """Click 2: the list of joints opens (the menu button reads the press and the release apart: a step each)."""
    win, (x, y) = edit_window(), S["rows_xy"]
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    return 0.3


@step
def s_release_rows():
    win, (x, y) = edit_window(), S["rows_xy"]
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    return 1.0


@step
def s_menu():
    box = diff_box(S["before_menu"], grab("02_menu.png"))
    log(f"the menu changed {box}")
    S["menu"] = box
    return 0.2


@step
def s_click_joint():
    """Click 3: the first joint – the menu's top item, just under the + (the menu opens below it, to its left). A click
    on the menu's padding does nothing, so should the first try miss, the place is found further down in small steps
    until a row comes (logged; the last check then fails)."""
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions[0] if len(sc.fresing.lead_motions) else None
    if lm is not None and len(lm.rows):
        return 0.2
    rows_box = S.get("box_rows")
    if rows_box is None:
        return 0.2
    k = S.get("probe", 0)
    unit = 20 * (bpy.context.preferences.system.ui_scale or 1.0)
    y = rows_box[3] + unit * 0.7 + k * 4
    if y > rows_box[3] + 3 * unit:
        return 0.2
    S["probe"] = k + 1
    win = edit_window()
    x = rows_box[2] - 3 * unit
    wx, wy = to_window(win, x, y)
    if k == 0:
        S["clicks"] += 1
    else:
        log(f"no row yet: the click {k} went on the menu's edge – {wy} next")
    click(win, wx, wy)
    return "again"


@step
def s_rows_check():
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions[0] if len(sc.fresing.lead_motions) else None
    rows = [r.joint for r in lm.rows] if lm is not None else []
    check("click 3 makes the joint its row", rows == [S["first_joint"]], f"{rows}, want {S['first_joint']}")
    check("three clicks in all (the menu found on the first try)", S.get("clicks") == 3 and S.get("probe", 0) <= 1,
          f"{S.get('clicks')} clicks, {S.get('probe', 0)} tries in the menu")
    grab("03_row.png")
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
        return 0.6
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
