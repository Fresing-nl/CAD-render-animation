"""Real-app test, task 0402: the Sea's rows in 5 Scene & Render > Background & surroundings.

On the test crane with the sea behind it: a new project starts on North Sea (task 0702); Custom (an older project) shows the old "Sea" drop-down; an ocean type
(North Sea, picked as the drop-down picks it) shows the 9 Simple rows (Hs and Tp up front since task 0554), and the fold More holds the other 16 (the
highlight finds each one where the panel draws it, opening the fold itself). A change in More makes the title
"North Sea (changed)" and the status row with its reset button stays on its pixel; the reset button puts the type
back. Pictures (cropped) of the panel go to $UITEST_OUT.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/sea xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_sea.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "sea",
    "checks": 38,
    "run": "app",
    "about": ("Real app: the Sea's rows – Custom keeps the old drop-down, an ocean type shows 9 Simple rows (Hs, Tp up "
              "front) and 16 in the fold More, '(changed)' and Back to the type, the status row stays put "
              '(ui_test_sea.py)'),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_sea"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_sea.log"), "w")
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

def T():
    return mod("core.sea_types")


def settings():
    return mod("blender.sea_settings")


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
    check("a new project's sea is North Sea (task 0702)", s.sea.type == "NORTH_SEA", s.sea.type)
    s.sea.type = "CUSTOM"                                   # as an older project has it
    s.background = "SEA"
    check("an older project's sea is Custom", s.sea.type == "CUSTOM" and settings().spec(bpy.context.scene) is None)
    P = mod("blender.panels")
    P.OPEN.clear()
    P.open_to("FRESING_PT_scene")
    hl().set_look("button", "D")
    hl().point(panel="FRESING_PT_scene", prop="sea_state")
    redraw()
    return 0.8


wait_for("custom")


@step
def s_custom():
    f = hl().found()
    check("Custom: the old Sea drop-down is on screen", in_region(f.get("button")), str(f.get("button")))
    if f.get("button"):
        grab_side("sea_custom.png", f["button"], pad=160)
    sc = bpy.context.scene
    t0 = time.perf_counter()
    sc.fresing.sea.type = "NORTH_SEA"                       # as the drop-down picks it (its update builds the sea)
    metric("type switch s", time.perf_counter() - t0)
    check("North Sea picked: its title", settings().title(sc) == "North Sea", settings().title(sc))
    return 0.8


def _target(prop, fold=""):
    def fn():
        hl().point(panel="FRESING_PT_scene", prop=prop, fold=fold)
        redraw()
        return 0.6
    fn.__name__ = "point_" + prop
    STEPS.append(fn)
    wait_for(prop)

    def seen():
        f = hl().found()
        S.setdefault("rows", {})[prop] = f.get("button")
        where = "in the fold More" if fold else "in Simple"
        check(f"{prop} is drawn {where}", in_region(f.get("button")), str(f.get("button")))
        return 0.2
    seen.__name__ = "seen_" + prop
    STEPS.append(seen)


for _c in ("type", "hs", "tp", "beaufort", "state_code", "from_deg", "swell_hs", "sea_depth_m", "sea_clarity", "sea_moving",
           "sea_foam"):
    _target(_c)


@step
def s_offshore_units():
    """Task 0531: the sea state's line names Hs and Tp; the water depth is shown in metres (the stored value)."""
    sc = bpy.context.scene
    line = settings().state_line(sc)
    check("the sea state's line names Hs and Tp", " – Hs " in line and ", Tp " in line, line)
    s = sc.fresing
    was = s.sea_depth
    s.sea_depth_m = 31.5
    check("Water depth (m) typed 31.5 is stored as 31.5 m", abs(s.sea_depth - 31.5) < 1e-6, str(s.sea_depth))
    s.sea_depth = was                                        # (the type unchanged for the steps after this one)
    return 0.6


@step
def s_simple_shot():
    rows = [b for b in S.get("rows", {}).values() if b]
    if rows:
        lo, hi = min(b[1] for b in rows), max(b[3] for b in rows)
        grab_side("sea_simple.png", (0, lo, 1, hi), pad=60)
    return 0.2


_MORE = ("fetch", "gamma", "spread", "seed", "bigger_wave", "swell_tp", "swell2_hs", "swell_spread",
         "chop", "current", "ripples", "foam_amount", "foam_fade", "height_scale", "quality")
for _c in _MORE:
    _target(_c, fold="fr_sea_more")


@step
def s_more_shot():
    rows = [S["rows"].get(c) for c in _MORE if S["rows"].get(c)]
    check("all 16 More settings are drawn (15 here + water depth)", len(rows) == len(_MORE), str(len(rows)))
    check("the core lists 9 Simple and 16 More", len(T().SIMPLE) == 9 and len(T().MORE) == 16)
    if rows:
        lo, hi = min(b[1] for b in rows), max(b[3] for b in rows)
        grab_side("sea_more.png", (0, lo, 1, hi), pad=90)
    hl().point(panel="FRESING_PT_scene", button="fresing.sea_reset")
    redraw()
    return 0.6


wait_for("reset")


@step
def s_reset_before():
    S["reset"] = hl().found().get("button")
    check("the status row with its reset button is on screen", in_region(S["reset"]), str(S["reset"]))
    sc = bpy.context.scene
    sc.fresing.sea.fetch = 300.0                             # a change in More
    check("a change: 'North Sea (changed)'", settings().title(sc) == "North Sea (changed)", settings().title(sc))
    redraw()
    mouse_away()
    return 1.0


@step
def s_reset_after():
    box = hl().found().get("button")
    check("the status row stays on its pixel (the panel stays still)", box is not None and S.get("reset") is not None
          and abs((box[1] + box[3]) - (S["reset"][1] + S["reset"][3])) <= 2,
          f"{S.get('reset')} -> {box}")                     # (the marker of a greyed button is 1 px taller)
    with override(side=True):
        r = bpy.ops.fresing.sea_reset("EXEC_DEFAULT", True)
    sc = bpy.context.scene
    check("Back to the type: 'North Sea' again", r == {"FINISHED"} and settings().title(sc) == "North Sea",
          settings().title(sc))
    hl().clear()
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
