"""Real-app test, task 0536d: a shown field follows the user's units. On the test crane with the sea behind it:
Fresing > Units ▸ Imperial, the sea's Water depth is drawn as its feet field ("Water depth (ft)"); clicked and
typed 100 + Return, the project stores 30.48 m; Ctrl+Z puts the old depth back; Metric back: the field is the metres
field again and the units file is gone. A cropped picture of the field goes to $UITEST_OUT.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/uf xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_units_fields.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "units_fields",
    "checks": 12,
    "run": "app",
    "about": ("Real app: shown fields – Imperial draws the sea's Water depth in ft, typed 100 stores 30.48 m, Ctrl+Z "
              "puts it back, Metric back shows metres (ui_test_units_fields.py)"),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_units_fields"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_units_fields.log"), "w")
RESULTS = []
S = {}
STEPS = []
KEPT = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def metric(name, value):
    log(f"METRIC {name} {value:.3f}")


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def hl():
    return mod("blender.highlight")


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return (win, area, next(r for r in area.regions if r.type == "WINDOW"),
            next(r for r in area.regions if r.type == "UI"))


def override(side=False):
    win, area, region, sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=sb if side else region,
                                     scene=win.scene)


def scale():
    return bpy.context.preferences.system.ui_scale


def step(fn):
    STEPS.append(fn)
    return fn


def mouse_away():
    win, _area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 200 + int(time.time() * 10) % 9,
                       y=region.y + 200)


def click(x, y):
    win = ui()[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def scroll(op, n=1, **kw):
    with override(side=True):
        for _ in range(n):
            getattr(bpy.ops.view2d, op)(**kw)


def redraw():
    hl().redraw()


def grab(name, x, y_top, w, h):
    """A piece of the screen as a PNG (x from the left, y from the top)."""
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", "-crop", f"{int(w)}x{int(h)}+{int(x)}+{int(y_top)}", "+repage",
                    path], check=False)
    return path


def grab_side(name, box=None, pad=70):
    """The side panel's full width round a rectangle of it (region pixels, y up); without one, all of it."""
    win, _area, _region, sb = ui()
    if box is None:
        return grab(name, sb.x, win.height - (sb.y + sb.height), sb.width, sb.height)
    y1 = min(box[3] + pad, sb.height)
    y0 = max(box[1] - pad, 0)
    return grab(name, sb.x, win.height - (sb.y + y1), sb.width, y1 - y0)


def grab_view(name):
    win, _area, region, sb = ui()
    w = (sb.x - region.x) if sb.x > region.x else region.width
    return grab(name, region.x, win.height - (region.y + region.height), w, region.height)


def in_region(box):
    _w, _a, _r, sb = ui()
    return box is not None and 0 <= box[0] < box[2] <= sb.width and 0 <= box[1] < box[3] <= sb.height


# ---------------------------------------------------------------------------
# bringing a target on screen, only with what the highlight itself found
# ---------------------------------------------------------------------------

def bring(state, want="button"):
    """One step of: scroll until the target's header or button is on screen; ``want`` "button": click a folded
    header open (once), then look further down. True when what is wanted is there and stands still."""
    f = hl().found()
    _w, _a, _r, sb = ui()
    now = time.time()
    if now - state.get("t", 0) < 0.45:
        return False
    state["t"] = now
    box = f.get("button") if f else None
    head = f.get("header") if f else None
    target = box if want == "button" else (head if box is None else None)
    if target is not None:
        was, state["was"] = state.get("was"), tuple(target)
        if was == tuple(target):                            # it stands still (at an edge: no further to scroll)
            return True
        if target[1] < 60:
            scroll("scroll_down", 3)
        elif target[3] > sb.height - 60:
            scroll("scroll_up", 3)
        return False
    if want == "header" and box is not None:
        return False                                        # the section is open: this target shows no header look
    if want == "button" and head is not None and not state.get("clicked"):
        was, state["head_was"] = state.get("head_was"), tuple(head)
        if head[3] < sb.height - 150 * scale() and was != tuple(head):
            scroll("scroll_down", 5)                        # the header up to the top: an open section then shows
            return False                                    # its button below it
        click(sb.x + int(f["hmark"][2] + 40 * scale()), sb.y + int((head[1] + head[3]) / 2))    # folded: the title
        state["clicked"] = True                             # opens it
        state["t"] = now + 0.5
        return False
    n = state.get("scrolls", 0)
    if n == 0 and not state.get("clicked"):
        scroll("scroll_up", 20, page=True)
    elif n < 80:
        scroll("scroll_down", 5)
    state["scrolls"] = n + 1
    redraw()
    return False


def wait_for(name, want="button", limit=45.0):
    """A step that brings the current target on screen."""
    state = {}

    def fn():
        state.setdefault("t0", time.time())
        if bring(state, want):
            mouse_away()
            return 0.6
        if time.time() - state["t0"] > limit:
            f = hl().found()
            check(f"{name}: the target came on screen", False,
                  f"button {f.get('button')}, header {f.get('header')}, note {hl()._S['note']!r}")
            return 0.2
        return "again"
    fn.__name__ = "wait_" + name
    STEPS.append(fn)




# ---------------------------------------------------------------------------
# the steps
# ---------------------------------------------------------------------------

def UF():
    return mod("blender.units_fields")


def key(t, ctrl=False, ch=None):
    win = ui()[0]
    kw = {"unicode": ch} if ch else {}
    win.event_simulate(type=t, value="PRESS", ctrl=ctrl, **kw)
    win.event_simulate(type=t, value="RELEASE", ctrl=ctrl)


@step
def s_esc_press():
    ui()[0].event_simulate(type="ESC", value="PRESS", x=700, y=500)
    return 0.3


@step
def s_esc_release():
    ui()[0].event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 0.5


@step
def s_import():
    KEPT.update(overlap=bpy.context.preferences.system.use_region_overlap,
                scale=bpy.context.preferences.view.ui_scale)
    bpy.context.preferences.system.use_region_overlap = False      # else the side panel is see-through
    bpy.context.preferences.view.ui_scale = 1.0
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    s = bpy.context.scene.fresing
    s.background = "SEA"
    s.sea_depth = 20.0
    with override():
        r = bpy.ops.fresing.units_use("EXEC_DEFAULT", True, name="Imperial")
        bpy.ops.ed.undo_push(message="Ready")
    check("Fresing > Units > Imperial runs", r == {"FINISHED"}, str(r))
    name = UF().name_of(s, "sea_depth")
    check("Imperial: the Water depth row is its feet field", name == "sea_depth_m_i", name)
    lab = UF().label("Water depth", "distance", "m")
    check("Imperial: its label says ft", lab == "Water depth (ft)", lab)
    check("Imperial: 20 m shows as 65.6 ft", abs(getattr(s, name) - 20.0 / 0.3048) < 1e-4, str(getattr(s, name)))
    P = mod("blender.panels")
    P.OPEN.clear()
    P.open_to("FRESING_PT_scene")
    hl().set_look("button", "D")
    hl().point(panel="FRESING_PT_scene", prop=name)
    redraw()
    return 0.8


wait_for("sea_depth_ft")


@step
def s_seen():
    f = hl().found()
    S["box"] = f.get("button")
    check("the feet field is drawn in the side panel", in_region(S["box"]), str(S["box"]))
    if S["box"]:
        grab_side("water_depth_ft.png", S["box"], pad=40)
    hl().clear()                                            # nothing marked: the field is clicked as it is
    redraw()
    return 0.6


def _type_100():
    """Click the field (a first click into the side panel only gives it focus), type 100, Return."""
    b = S.get("box")
    if not b:
        return
    _w, _a, _r, sb = ui()
    x, y = sb.x + int(b[0] + 0.75 * (b[2] - b[0])), sb.y + int((b[1] + b[3]) / 2)   # the number (the row's box
    # holds the label too; its middle is the number's left arrow, which steps the value down)
    S["xy"] = (x, y)
    click(x, y)                                             # focus (this click only focuses the side panel)


@step
def s_focus():
    _type_100()
    return 0.6


@step
def s_focus_esc():
    log(f"after the focus click: {bpy.context.scene.fresing.sea_depth:.6f} m")
    key("ESC")                                              # if that click did edit already, out again (in a step
    # of its own: an Esc in the click's step caught the click half-way and stepped the value down 0.03 ft)
    return 0.6


@step
def s_click_field():
    log(f"after Esc: {bpy.context.scene.fresing.sea_depth:.6f} m")
    if "xy" in S:
        click(*S["xy"])                                     # a click (no drag) edits the number, all of it picked
    return 0.6


@step
def s_type():
    log(f"after the edit click: {bpy.context.scene.fresing.sea_depth:.6f} m")
    if "xy" in S:
        key("A", ctrl=True)                                 # all of the text, also when the click put a cursor in it
        for t, ch in (("ONE", "1"), ("ZERO", "0"), ("ZERO", "0")):
            key(t, ch=ch)
        key("RET")
    return 1.0


@step
def s_typed():
    s = bpy.context.scene.fresing
    check("typed 100 in the feet field: 30.48 m stored", abs(s.sea_depth - 30.48) < 1e-4, f"{s.sea_depth:.5f} m")
    check("the feet field reads 100", abs(s.sea_depth_m_i - 100.0) < 1e-4, f"{s.sea_depth_m_i:.5f}")
    with override():
        bpy.ops.ed.undo()
    return 0.6


@step
def s_undone():
    s = bpy.context.scene.fresing
    check("Ctrl+Z puts the old depth back (20 m)", abs(s.sea_depth - 20.0) < 1e-4, f"{s.sea_depth:.5f} m")
    U = mod("core.units")
    check("Ctrl+Z keeps the user's Imperial", U.current().unit("distance").key in ("ft", "ft_in"),
          U.current().unit("distance").key)
    with override():
        bpy.ops.fresing.units_use("EXEC_DEFAULT", True, name="Metric")
    name = UF().name_of(s, "sea_depth")
    check("Metric back: the metres field", name == "sea_depth_m" and abs(s.sea_depth_m - 20.0) < 1e-6,
          f"{name} {getattr(s, name)}")
    check("Metric back: its label says m", UF().label("Water depth", "distance", "m") == "Water depth (m)")
    check("Metric back: no units file (a new user's start)", not os.path.exists(mod("blender.units_choice").path()))
    return 0.3


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    if KEPT:
        bpy.context.preferences.system.use_region_overlap = KEPT["overlap"]
        bpy.context.preferences.view.ui_scale = KEPT["scale"]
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
    if r == "again":                                        # the step goes on by itself (it has its own limit)
        return 0.15
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 120:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
