"""Real-app test, task 0694 (user tests 0664 row 7): the rest hint's "Sits on" button works in ONE click.

On the test crane (tests/data/test_crane_a.step) with the tour's boom joint: TROLLEY.ASM is selected and Add joint
(Slide, X) is called as its button does – the trolley's parts rest on the boom, so 4 Motion > Joints shows "… rests on
BOOM.ASM but does not move with it" and the button "'<joint>' sits on BOOM.ASM". The button is found through the lesson
highlight's ``found()`` and clicked ONCE, as a user would (the mouse comes into the panel, a pause, the click): the
trolley's joint then sits on the boom, and the boom 10° up carries the trolley. The same once more with the mouse
coming straight from the 3D view onto the button (no pause in the panel).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/so xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_sits_on.py
Pictures (cropped) and the log go to $UITEST_OUT (default ~/fresing_ui_test_sits_on).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "sitson",
    "checks": 14,
    "run": "app",
    "about": ("Real app: the rest hint's 'Sits on' button after a new trolley joint works in one click – the trolley "
              "then rides the boom (ui_test_sits_on.py, task 0694)"),
}

import importlib
import math
import os
import shutil
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_sits_on"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_sits_on.log"), "w")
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


# FR_REAL_X=1 and Blender started WITHOUT --enable-event-simulate: the mouse is moved and clicked with real X events
# (xdotool), as the AI user tests of 0664 drove the app (run by hand; GitHub runs the simulated events)
REAL = bool(os.environ.get("FR_REAL_X")) and bool(shutil.which("xdotool"))


def xdo(*args):
    subprocess.run(["xdotool", *[str(a) for a in args]], check=False, timeout=20)


def move_to(x, y):
    win = ui()[0]
    if REAL:
        xdo("mousemove", x, win.height - 1 - y)
    else:
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)


def mouse_away():
    _win, _area, region, _sb = ui()
    move_to(region.x + 200 + int(time.time() * 10) % 9, region.y + 200)


def click(x, y):
    win = ui()[0]
    if REAL:
        xdo("mousemove", x, win.height - 1 - y)
        xdo("click", 1)
        return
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
    if REAL:
        move_to(700, 500)
        xdo("key", "Escape")
    else:
        ui()[0].event_simulate(type="ESC", value="PRESS", x=700, y=500)
    return 0.3


@step
def s_esc_release():
    if not REAL:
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


def J():
    return mod("blender.joints")


def trolley_joint():
    sc = bpy.context.scene
    return next((j for j in sc.fresing.joints if j.name != "Boom"), None)


def make_trolley_joint():
    """Select TROLLEY.ASM and press Add joint (Slide along X) as its button does; the joint goes first in the list."""
    sc = bpy.context.scene
    T = mod("blender.tour")
    old = trolley_joint()
    if old is not None:
        J().remove(sc, old)
    t = T._ob(sc, "TROLLEY.ASM")
    for o in sc.objects:
        o.select_set(False)
    t.select_set(True)
    bpy.context.view_layer.objects.active = t
    with override():
        r = bpy.ops.fresing.joint_add("EXEC_DEFAULT", True, kind="SLIDE", axis="X")
    j = trolley_joint()
    with override(side=True):
        sc.fresing.joints_index = next(k for k, x in enumerate(sc.fresing.joints) if x == j)
    return r, j


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    sc = bpy.context.scene
    mod("blender.tour")._boom_joint(sc)
    r, j = make_trolley_joint()
    hints = J().rest_hints_for(sc, j) if j is not None else []
    check("Add joint on TROLLEY.ASM made a joint with the hint 'rests on BOOM'", r == {"FINISHED"} and len(hints) == 1
          and "rests on" in hints[0]["text"], f"{r} {hints}")
    S["onto"] = hints[0]["onto"] if hints else ""
    P = mod("blender.panels")
    P.OPEN.clear()
    P.open_to("FRESING_PT_joints")
    hl().set_look("button", "D")
    hl().point(panel="FRESING_PT_joints", button="fresing.joint_sits_on")
    redraw()
    return 0.8


wait_for("sits_on")


def spot():
    f = hl().found()
    box = f.get("button")
    _w, _a, _r, sb = ui()
    if box is None:
        return None, box
    return (sb.x + int((box[0] + box[2]) / 2), sb.y + int((box[1] + box[3]) / 2)), box


@step
def s_hover():
    xy, box = spot()
    check("the Sits on button is on screen", in_region(box), str(box))
    if box is not None:
        grab_side("sits_on_button.png", box, pad=120)
    S["xy"] = xy
    hl().clear()
    redraw()
    if xy is not None:                                      # the mouse comes into the panel as a user's does
        move_to(xy[0] - 30, xy[1] + 40)
        move_to(xy[0], xy[1])
    return 0.8


@step
def s_click():
    if S.get("xy"):
        click(*S["xy"])                                     # ONE click
    return 1.0


def rides(j):
    sc = bpy.context.scene
    T = mod("blender.tour")
    tr = T._ob(sc, "TROLLEY")
    b = J().find(sc, "Boom")
    bpy.context.view_layer.update()
    p0 = tr.matrix_world.translation.copy()
    J().set_value(b, math.radians(10))
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    moved = (tr.matrix_world.translation - p0).length
    J().set_value(b, 0.0)
    bpy.context.view_layer.update()
    return moved


@step
def s_clicked():
    sc = bpy.context.scene
    j = trolley_joint()
    onto = bpy.data.objects.get(S.get("onto", ""))
    check("one click on Sits on: the trolley's joint sits on BOOM.ASM", j is not None and onto is not None
          and j.base == onto, f"base {j.base.name if j is not None and j.base else None}, wanted {S.get('onto')!r}, "
          f"message {sc.fresing.last_message!r}")
    check("…the hint line is gone", j is not None and not J().rest_hints_for(sc, j), "")
    moved = rides(j) if j is not None else 0.0
    check("…and the boom 10° up carries the trolley", moved > 0.05, f"{moved:.3f} m")
    grab_side("after_click.png")
    # once more, the mouse straight from the 3D view onto the button (no pause in the panel)
    r, j = make_trolley_joint()
    check("a second trolley joint gets the hint again", j is not None and len(J().rest_hints_for(sc, j)) == 1,
          str(r))
    hl().point(panel="FRESING_PT_joints", button="fresing.joint_sits_on")
    redraw()
    mouse_away()
    return 0.8


wait_for("sits_on_again")


@step
def s_straight():
    xy, box = spot()
    check("the Sits on button is on screen again", in_region(box), str(box))
    hl().clear()
    redraw()
    S["xy2"] = xy
    if xy is not None:
        mouse_away()
        click(*xy)                                          # straight from the 3D view: move + press + release
    return 1.0


@step
def s_straight_done():
    sc = bpy.context.scene
    j = trolley_joint()
    onto = bpy.data.objects.get(S.get("onto", ""))
    ok = j is not None and onto is not None and j.base == onto
    check("one click straight from the 3D view works too", ok,
          f"base {j.base.name if j is not None and j.base else None}, message {sc.fresing.last_message!r}")
    moved = rides(j) if j is not None else 0.0
    check("…and the trolley rides the boom", moved > 0.05, f"{moved:.3f} m")
    # a third time, the joint made as the user tests made it: Add slide joint with the pick tool, a click on the boom
    sc = bpy.context.scene
    J().remove(sc, j)
    t = mod("blender.tour")._ob(sc, "TROLLEY.ASM")
    for o in sc.objects:
        o.select_set(False)
    t.select_set(True)
    bpy.context.view_layer.objects.active = t
    with override():
        r = bpy.ops.fresing.joint_pick_axis("INVOKE_DEFAULT", mode="NEW", kind="SLIDE")
    S["pick"] = r
    return 0.8


def boom_spot():
    """A pixel of the window on the boom's top face, away from the trolley (the ray must hit the boom itself)."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    sc = bpy.context.scene
    T = mod("blender.tour")
    boom_ob, tr = T._ob(sc, "BOOM"), T._ob(sc, "TROLLEY")
    _win, _area, region, _sb = ui()
    rv3d = region.data
    w = [boom_ob.matrix_world @ Vector(c) for c in boom_ob.bound_box]
    tw = [tr.matrix_world @ Vector(c) for c in tr.bound_box]
    lo = Vector([min(p[i] for p in w) for i in range(3)])
    hi = Vector([max(p[i] for p in w) for i in range(3)])
    tlo = Vector([min(p[i] for p in tw) for i in range(3)])
    tc = sum(tw, Vector()) / 8
    axis = 0 if hi.x - lo.x >= hi.y - lo.y else 1                  # along the boom
    for k in range(1, 20):
        p = (lo + hi) / 2
        p[axis] = lo[axis] + (hi[axis] - lo[axis]) * k / 20
        p.z = hi.z
        if abs(p[axis] - tc[axis]) < (tc[axis] - tlo[axis]) + 0.1:
            continue
        xy = view3d_utils.location_3d_to_region_2d(region, rv3d, p)
        if xy is None:
            continue
        origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, xy)
        d = view3d_utils.region_2d_to_vector_3d(region, rv3d, xy)
        hit, _loc, _n, _i, ob, _m = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), origin, d)
        if hit and ob is not None and getattr(ob, "original", ob) == boom_ob:
            return region.x + int(xy.x), region.y + int(xy.y)
    return None


@step
def s_pick_click():
    xy = boom_spot()
    S["boom_xy"] = xy
    check("the pick tool runs and a spot on the boom is in the view", S.get("pick") == {"RUNNING_MODAL"} and xy,
          f"{S.get('pick')} {xy}")
    if xy:
        move_to(xy[0] - 20, xy[1] - 20)
        move_to(*xy)
    return 0.6


@step
def s_pick_press():
    if S.get("boom_xy"):
        click(*S["boom_xy"])
    return 1.0


@step
def s_picked():
    sc = bpy.context.scene
    j = trolley_joint()
    hints = J().rest_hints_for(sc, j) if j is not None else []
    check("the pick tool made the trolley's joint with the hint", j is not None and len(hints) == 1,
          f"{sc.fresing.last_message!r} {hints}")
    if j is not None:
        with override(side=True):
            sc.fresing.joints_index = next(k for k, x in enumerate(sc.fresing.joints) if x == j)
    hl().point(panel="FRESING_PT_joints", button="fresing.joint_sits_on")
    redraw()
    mouse_away()
    return 0.8


wait_for("sits_on_picked")


@step
def s_picked_click():
    xy, box = spot()
    check("the Sits on button is on screen after the pick tool", in_region(box), str(box))
    hl().clear()
    redraw()
    if xy is not None:
        move_to(xy[0] - 30, xy[1] + 40)
        move_to(*xy)
        S["xy3"] = xy
    return 0.8


@step
def s_picked_click2():
    if S.get("xy3"):
        click(*S["xy3"])                                    # ONE click
    return 1.0


@step
def s_picked_done():
    sc = bpy.context.scene
    j = trolley_joint()
    onto = bpy.data.objects.get(S.get("onto", ""))
    check("one click on Sits on after the pick tool works", j is not None and onto is not None and j.base == onto,
          f"base {j.base.name if j is not None and j.base else None}, message {sc.fresing.last_message!r}")
    moved = rides(j) if j is not None else 0.0
    check("…and the trolley rides the boom", moved > 0.05, f"{moved:.3f} m")
    grab_side("after_pick_click.png")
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
