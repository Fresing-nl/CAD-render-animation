"""Real-app test, task 0879b: a cable run drawn and changed with the mouse.

The plain box on tracks (test_run_box.step) with its two cables on the app's own beach, seen from above:

* "Draw the line…" from the side panel: clicks, Backspace, Enter -> one line, its sections by themselves, the panel open;
* a point dragged until the place is too tight: red, the reason beside the mouse, one Ctrl+Z puts it back; "Round it" mends it, undone too;
* the start of a section dragged along the line, the wheel over it: how deep; right click: turn on the spot; X deletes a point;
* Add to animation: the step, its pieces and a camera; Remove takes the run away and Ctrl+Z brings all of it back;
* the Client view shows no line.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_cable_run.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_cable_run)."""

META = {
    "key": "cablerun",
    "checks": 27,
    "run": "app",
    "about": ("Real app: Cable run – the line drawn with clicks, a point dragged until it is too tight, Round it, a section's start and "
              "depth, turn on the spot, X, one Ctrl+Z per edit, the film, Remove (ui_test_cable_run.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_cable_run"))
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "tests", "data", "test_run_box.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_cable_run.log"), "w", encoding="utf-8")
RESULTS = []
S = {}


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


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def R():
    return mod("blender.cable_run")


def V():
    return mod("blender.drive_view")


def q():
    return R().read(scene())


def own():
    p = q()
    return [tuple(round(float(c), 3) for c in v) for v, o in zip(p["points"], p["own"]) if o]


def rows():
    return [(r.kind, round(r.start, 2), round(r.depth, 2)) for r in R().settings(scene()).sections]


def tight():
    R().worked(scene())
    return mod("blender.ops_cable_run").tight(scene())


def ev(t, value, xy, **kw):
    win = view()[0]
    kw = {k: int(v) if k == "x" or k == "y" else v for k, v in kw.items()}
    win.event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", xy=None, **kw):
    xy = xy or S["xy"]
    if char:
        ev(t, "PRESS", xy, unicode=char, **kw)
    else:
        ev(t, "PRESS", xy, **kw)
    ev(t, "RELEASE", xy, **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def px(p):
    """The window pixel of a world point."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _w, _a, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0] if obs else None


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def path(a, b, n=8):
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready):
    return ui_wait.more(what, ready)


def ground(x, y):
    t = mod("blender.maker_terrain").current(scene())
    return x, y, float(t.height([x], [y])[0])


def click(xy):
    move(xy)
    ev("LEFTMOUSE", "PRESS", xy)
    ev("LEFTMOUSE", "RELEASE", xy)


def the_line():
    return next(ln for _s, ln in V().lines(bpy.context) if ln.key == "run:")


def dot_px(what, k):
    return px(next(d for d in the_line().dots if d.id == (what, k)).at)


def hover():
    got = V().STATE["hover"]
    return got[2].id if got is not None and got[2] is not None else ("line",) if got is not None else None


def undo():
    key("ESC")
    key("Z", "z", ctrl=True)


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, _area, region = view()
    S["xy"] = (region.x + 300, region.y + 300)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_setup():
    ev("ESC", "RELEASE", S["xy"])
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 2.0


@step
def s_scene():
    sc = scene()
    if not sc.fresing.model_count:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    with override():
        S["got"] = {k: getattr(v, "name", v) for k, v in mod("blender.cable_run_example").set_up(sc, short=True).items() if k in ("machine", "joint")}
        S["way"] = own()
        bpy.ops.fresing.run_remove("EXEC_DEFAULT", True)
    check("Remove takes the run away and leaves the machine", not R().there(sc) and S["got"]["machine"] in sc.objects)
    mod("blender.panels").open_to("FRESING_PT_cable_run")
    return 1.5


@step
def s_view():
    from mathutils import Euler
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = (22.0, -98.0, 0.0)
    r3.view_rotation = Euler((math.radians(12), 0.0, 0.0)).to_quaternion()
    r3.view_distance = 95.0
    select(scene().objects[S["got"]["machine"]])
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    return 1.5


@step
def s_draw():
    win, area, _r = view()
    side = next(r for r in area.regions if r.type == "UI")
    move(px(ground(5.0, -60.0)))
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        log("button", bpy.ops.fresing.run_draw("INVOKE_DEFAULT", True))
    S["todo"] = list(S["way"])
    return 0.4


@step
def s_draw_1():
    if later("the drawing tool runs", lambda: V().STATE["tool"] is not None):
        return "again"
    check("Draw the line… runs in the view", V().STATE["tool"] is not None)
    click(px(ground(30.0, -90.0)))                                  # a wrong one (in the view, not under the side panel) …
    return 0.4


@step
def s_draw_back():
    if later("the click has arrived", lambda: len(V().STATE["tool"].clicks) == 1):
        return "again"
    check("a click is a place on the ground", len(V().STATE["tool"].clicks) == 1, str(V().STATE["tool"].clicks))
    key("BACK_SPACE")                                               # … taken back
    return 0.3


@step
def s_draw_2():
    if S["todo"]:
        S["t"] = S.get("t", 0) + 1                                   # (every fourth turn a click)
        if S["t"] % 4 == 0:
            click(px(ground(*S["todo"].pop(0))))
        return "again"
    return 0.4


@step
def s_draw_end():
    grab("1_drawing.png")
    key("RET")
    return 1.0


@step
def s_drawn():
    P = own() if R().there(scene()) else []
    check("Enter: one line through the clicks", len(P) == len(S["way"]) and all(math.dist(a, b) < 0.6 for a, b in zip(P, S["way"])), str(P))
    check("the tool has ended", V().STATE["tool"] is None)
    check("the ground says the sections", [r[0] for r in rows()] == ["GAP", "INLAND"], str(rows()))
    check("the machine stands on the line", R().machine_of(scene()) is not None and R().machine_of(scene()).name == S["got"]["machine"])
    select(scene().fresing.tracks[0].wheels[-1].part)
    with override():
        check("This part digs refuses a chain wheel", bpy.ops.fresing.run_digs() == {"CANCELLED"} and R().tool_joint(scene()) is not None)
    select(scene().objects[S["got"]["machine"]])
    # the corner is a turn on the spot
    ln = the_line()
    V().STATE["menu"] = None
    S["menu_at"] = dot_px("point", 2)
    move(S["menu_at"])
    log(len(ln.dots), "dots")
    return 0.6


@step
def s_corner():
    if later("the corner under the mouse is seen", lambda: hover() == ("point", 2)):
        return "again"
    check("the mouse over a point sees it, no button first", hover() == ("point", 2), str(hover()))
    check("the corner is too tight before", tight() is not None)
    grab("2_too_tight.png")
    key("RIGHTMOUSE")
    return 0.5


@step
def s_corner_menu():
    check("a right click opens the line's own menu", V().STATE["menu"] is not None)
    grab("3_menu.png")
    S["menu"] = V().STATE["menu"]
    key("ESC")
    return 0.4


@step
def s_corner_turn():
    V().STATE["menu"] = S["menu"]
    with override():
        bpy.ops.fresing.run_here("EXEC_DEFAULT", True, what="TURN")
    return 0.6


@step
def s_turned():
    check("Turn on the spot here", q()["marks"] == [2], str(q()["marks"]))
    check("now everything goes through", tight() is None, str(tight()))
    S["P"] = own()
    S["line"] = R().settings(scene()).line
    move(dot_px("point", 4))
    return 0.6


@step
def s_hold():
    if later("the point under the mouse is seen", lambda: hover() == ("point", 4)):
        return "again"
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["todo"] = path(S["xy"], px(ground(S["P"][4][0] - 2.0, S["P"][4][1] - 5.0)))
    return 0.15


@step
def s_drag():
    if S["todo"]:
        move(S["todo"].pop(0))
        return "again"
    return 0.8


@step
def s_dragging():
    h = V().STATE["hold"]
    check("nothing is written while it is held", h is not None and R().settings(scene()).line == S["line"])
    grab("4_dragging.png")
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.8


@step
def s_dragged():
    f = tight()
    check("let go: too tight there, with its reason", f is not None and "needs" in f.words, str(f and f.words))
    check("… and red in the view", len(the_line().tight) > 0)
    S["bad"] = R().settings(scene()).line
    grab("5_red.png")
    with override():
        bpy.ops.fresing.run_mend("EXEC_DEFAULT", True, how="round", every=True)
    return 0.8


@step
def s_mended():
    check("Round every place mends it", tight() is None, str(tight()))
    check("the ends of the line stay, points of the user give way only where they must", len(own()) >= 3 and own()[0] == S["P"][0]
          and own()[-1] == S["P"][-1], str(own()))
    undo()
    return 1.0


@step
def s_mend_undone():
    check("one Ctrl+Z: too tight again", R().settings(scene()).line == S["bad"])
    undo()
    return 1.0


@step
def s_drag_undone():
    check("one more: the point is back", R().settings(scene()).line == S["line"] and tight() is None)
    S["rows"] = rows()
    move(dot_px("section", 1))
    return 0.6


@step
def s_section():
    if later("the section's start under the mouse is seen", lambda: hover() == ("section", 1)):
        return "again"
    for _ in range(2):
        ev("WHEELUPMOUSE", "PRESS", S["xy"])
    return 0.6


@step
def s_depth():
    if later("the wheel's value is kept", lambda: V().STATE["hold"] is None):
        return "again"
    check("the wheel over it: half a metre deeper", abs(rows()[1][2] - S["rows"][1][2] - 0.5) < 1e-4, str(rows()))
    undo()
    return 1.0


@step
def s_depth_undone():
    check("one Ctrl+Z takes both notches back", rows() == S["rows"], str(rows()))
    move(dot_px("section", 1))
    return 0.6


def along(P, s):
    """The place ``s`` m along the points P (straight from point to point)."""
    for a, b in zip(P, P[1:]):
        d = math.dist(a[:2], b[:2])
        if s <= d:
            break
        s -= d
    return [p + (q - p) * min(s / d, 1.0) for p, q in zip(a[:2], b[:2])]


@step
def s_section_2():
    if later("the section's start is seen again", lambda: hover() == ("section", 1)):
        return "again"
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["todo"] = path(S["xy"], px(ground(*along(S["P"], S["rows"][1][1] + 8.0))))
    return 0.15


@step
def s_section_drag():
    if S["todo"]:
        move(S["todo"].pop(0))
        return "again"
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.8


@step
def s_section_moved():
    check("dragged along the line it starts later", rows()[1][1] > S["rows"][1][1] + 5.0 and own() == S["P"], str(rows()))
    grab("6_section.png")
    S["n"] = len(own())
    move(dot_px("point", 3))
    return 0.6


@step
def s_x():
    if later("a point under the mouse is seen", lambda: hover() == ("point", 3)):
        return "again"
    key("X", "x")
    return 0.8


@step
def s_x_done():
    check("X takes the point away, and nothing else", len(own()) == S["n"] - 1 and scene().fresing.model_count == 1, str(own()))
    undo()
    return 1.0


@step
def s_film():
    check("one Ctrl+Z brings it back", own() == S["P"], str(own()))
    with override():
        bpy.ops.fresing.run_film("EXEC_DEFAULT", True)
    return 1.0


@step
def s_film_made():
    a = mod("blender.animation").active(scene())
    s = R().settings(scene())
    check("Add to animation: a Drive step as long as the pieces and the ways between them", a is not None and a.blocks[-1].kind == "DRIVE"
          and a.blocks[-1].duration > sum(t.seconds for t in s.takes) > 10.0, f"{len(s.takes)} pieces")
    grab("7_panel.png")
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 0.8


@step
def s_client():
    check("the Client view shows no line to take hold of", not bpy.ops.fresing.run_draw.poll() and not bpy.ops.fresing.path_grab.poll())
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 0.8


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
    if r == "again":
        return 0.08
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
