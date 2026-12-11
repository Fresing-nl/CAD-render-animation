"""Real-app test, task 0527 (user tests M1, M4): your own key with I, the Key button, Show its keys.

On the test crane (tests/data/test_crane_a.step) with the tour's boom joint and an animation "Boom up" (the boom 30°
up in 2 s), built: the mouse goes over the boom's value field in 4 Motion > Joints (found through the lesson
highlight's ``found()``) and I is pressed – a key of your own at the playhead (frame 20), which plays at once. Then the
playhead goes to frame 30, the value is set as a drag would and *Key at 30* is clicked: a second key. *Show its keys*
opens the Graph Editor over the window on the boom's curve; Esc there goes back to the window as it was.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/hk xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_hand_keys.py
Pictures (cropped) and the log go to $UITEST_OUT (default ~/fresing_ui_test_hand_keys).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "handkeys",
    "checks": 14,
    "run": "app",
    "about": ("Real app: your own key with I over the boom's value field, the Key button, Show its keys opens the Graph"
              ' Editor and Esc goes back (ui_test_hand_keys.py, task 0527)'),
}

import importlib
import math
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_hand_keys"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_hand_keys.log"), "w")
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
    # put back at the end: Blender saves changed preferences when it closes (CLAUDE.md 8)
    KEPT.update(overlap=bpy.context.preferences.system.use_region_overlap,
                scale=bpy.context.preferences.view.ui_scale)
    bpy.context.preferences.system.use_region_overlap = False      # else the side panel is see-through
    bpy.context.preferences.view.ui_scale = 1.0
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


def boom():
    return mod("blender.joints").find(bpy.context.scene, "Boom")


def mine():
    sc = bpy.context.scene
    return mod("blender.animation").hand_keys_of(sc, sc.fresing.anim_baked, boom())


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    sc = bpy.context.scene
    T, A = mod("blender.tour"), mod("blender.animation")
    T._boom_joint(sc)
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    T._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    r = A.bake(sc, a)
    check("Boom up is built", A.has_keys(sc) and sc.fresing.anim_baked == "Boom up", str(r.get("warnings")))
    sc.frame_set(20)
    S["at20"] = mod("blender.joints").get_value(boom())
    i = next(k for k, j in enumerate(sc.fresing.joints) if j.name == "Boom")
    with override(side=True):
        sc.fresing.joints_index = i
    P = mod("blender.panels")
    P.OPEN.clear()
    P.open_to("FRESING_PT_joints")
    hl().set_look("button", "D")
    hl().point(panel="FRESING_PT_joints", prop='["fr_value"]')
    redraw()
    return 0.8


wait_for("value")


@step
def s_hover():
    f = hl().found()
    box = f.get("button")
    check("the boom's value field is on screen", in_region(box), str(box))
    S["field"] = box
    if box is not None:
        grab_side("value_field.png", box, pad=120)
        _w, _a, _r, sb = ui()
        S["xy"] = (sb.x + int((box[0] + box[2]) / 2), sb.y + int((box[1] + box[3]) / 2))
    hl().clear()
    redraw()
    return 0.5


@step
def s_hover_again():
    if "xy" in S:                                           # the first move into the panel only gives it focus
        win = ui()[0]
        for dx in (0, 3, 0):
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=S["xy"][0] + dx, y=S["xy"][1])
    return 0.6


@step
def s_press_i():
    if "xy" in S:
        ui()[0].event_simulate(type="I", value="PRESS", x=S["xy"][0], y=S["xy"][1])
    return 0.1


@step
def s_release_i():
    if "xy" in S:
        ui()[0].event_simulate(type="I", value="RELEASE", x=S["xy"][0], y=S["xy"][1])
    return 0.8


@step
def s_i_done():
    sc = bpy.context.scene
    keys = mine()
    L = mod("blender.lock")
    check("…the key lock let it pass (it is outside Full access here)", L.KEPT[0] == 0 or not L.keys_quiet(),
          f"kept {L.KEPT[0]}, last {L.LAST_KEY[0]!r}")
    check("I over the value field set your own key at the playhead (frame 20)",
          len(keys) == 1 and abs(keys[0][0] - 20) < 1e-6 and abs(keys[0][1] - S["at20"]) < 1e-4, str(keys))
    check("…not Blender's own key on the field (only the built action's curve)",
          not (boom().motion.animation_data and boom().motion.animation_data.action
               and boom().motion.animation_data.action.name.startswith("Action")), "")
    # a drag to 3° at frame 30, then the Key button
    sc.frame_set(30)
    boom().motion[mod("blender.joints").VALUE] = math.radians(3)
    mouse_away()
    hl().point(panel="FRESING_PT_joints", button="fresing.joint_key", text="Key at 30")
    redraw()
    return 0.8


wait_for("key")


@step
def s_click_key():
    f = hl().found()
    box = f.get("button")
    check("Key at 30 is on screen", in_region(box), str(box))
    if box is not None:
        _w, _a, _r, sb = ui()
        S["key_xy"] = (sb.x + int((box[0] + box[2]) / 2), sb.y + int((box[1] + box[3]) / 2))
        click(*S["key_xy"])
    return 0.8


@step
def s_key_done():
    keys = mine()
    check("the Key button set a second key, 3° at frame 30",
          len(keys) == 2 and abs(keys[1][0] - 30) < 1e-6 and abs(keys[1][1] - math.radians(3)) < 1e-4, str(keys))
    sc = bpy.context.scene
    sc.frame_set(31)
    sc.frame_set(30)
    v = mod("blender.joints").get_value(boom())
    check("…and it plays: the boom is at 3° at frame 30", abs(v - math.radians(3)) < 1e-4, f"{math.degrees(v):.3f}°")
    hl().point(panel="FRESING_PT_joints", button="fresing.joint_keys")
    redraw()
    return 0.8


wait_for("show")


@step
def s_click_show():
    f = hl().found()
    box = f.get("button")
    check("Show its keys is on screen", in_region(box), str(box))
    if box is not None:
        grab_side("key_row.png", box, pad=90)
        _w, _a, _r, sb = ui()
        xy = (sb.x + int((box[0] + box[2]) / 2), sb.y + int((box[1] + box[3]) / 2))
        hl().clear()
        click(*xy)
    return 1.2


@step
def s_graph_shown():
    win = bpy.context.window_manager.windows[0]
    areas = [a for a in win.screen.areas if a.type == "GRAPH_EDITOR"]
    check("Show its keys opened the Graph Editor over the window", bool(areas) and win.screen.show_fullscreen,
          f"{[a.type for a in win.screen.areas]}, fullscreen {win.screen.show_fullscreen}")
    check("…on the boom", mod("blender.ops_motion").SHOWN_KEYS[0] == "Boom", mod("blender.ops_motion").SHOWN_KEYS[0])
    sel = [o for o in bpy.context.scene.objects if o.select_get()]
    check("…with the boom's parts selected (its curve shown alone)", len(sel) >= 1, str(len(sel)))
    if areas:
        a = areas[0]
        grab("graph.png", a.x, win.height - (a.y + a.height), min(a.width, 1200), min(a.height, 800))
        S["gxy"] = (a.x + a.width // 2, a.y + a.height // 2)
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=S["gxy"][0], y=S["gxy"][1])
    return 0.5


@step
def s_esc_graph_press():
    if "gxy" in S:
        ui_win = bpy.context.window_manager.windows[0]
        ui_win.event_simulate(type="ESC", value="PRESS", x=S["gxy"][0], y=S["gxy"][1])
    return 0.1


@step
def s_esc_graph_release():
    if "gxy" in S:
        ui_win = bpy.context.window_manager.windows[0]
        ui_win.event_simulate(type="ESC", value="RELEASE", x=S["gxy"][0], y=S["gxy"][1])
    return 1.0


@step
def s_back():
    win = bpy.context.window_manager.windows[0]
    check("Esc in the Graph Editor goes back to the window", not win.screen.show_fullscreen
          and any(a.type == "VIEW_3D" for a in win.screen.areas), str([a.type for a in win.screen.areas]))
    check("your two keys are still there", len(mine()) == 2, str(mine()))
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
