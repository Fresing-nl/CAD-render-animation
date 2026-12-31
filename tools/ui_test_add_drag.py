"""Real-app test, task 0856d (study 0601): rows of Add to the animation dragged onto the time line with the mouse.

A new project, the test crane with four poses and two cameras, no animation. The rows' marks are found in the panel's own
pixels and painted over: nothing red is left in the picture. Six drags make a film of four poses and two cameras – the same
film as six clicks at those moments –, the ghost and its words stand on the time line while a row is held and nothing is
written before the release. One Ctrl+Z takes one drop back. A press and a release on the row is the click it was. Esc, the
right button, a release in the 3D view, a second press, an undo meanwhile, a pose deleted meanwhile: nothing happens and no
ghost, hand or words stay. A drop on a key: "instead of". The side button, Moves instead of States, near the side the time
line scrolls, 200 % text size with no room for the bars, the film playing, the time a mouse move costs.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1920x1300x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_add_drag.py
Screenshots and ui_test_add_drag.log go to $UITEST_OUT (default ~/fresing_ui_test_add_drag).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "add_drag",
    "checks": 37,
    "run": "app",
    "about": ("Real app: rows of Add to the animation dragged onto the time line (task 0856d) – the ghost and its words, "
              "six drags = the film of six clicks, a click stays a click, every way out leaves nothing behind "
              "(ui_test_add_drag.py)"),
}

import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_add_drag"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_add_drag.log"), "w")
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


def op(_idname, **kw):
    """Call an operator like a button press (EXEC, with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)("EXEC_DEFAULT", True, **kw)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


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


def ev(kind, value, x, y, **kw):
    win = timeline()[0]
    win.event_simulate(type=kind, value=value, x=int(x), y=int(y), **kw)


def grab(name, area=None, full=False):
    win, ar, region = timeline()
    if area is not None:
        ar, region = area, next(r for r in area.regions if r.type == "WINDOW")
    path = os.path.join(OUT, "_full.png")
    ar.tag_redraw()
    with bpy.context.temp_override(window=win, area=ar, region=region):       # what is there now, not one draw ago
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    subprocess.run(["import", "-window", "root", path], check=False)
    if full:
        subprocess.run(["cp", path, os.path.join(OUT, name)], check=False)
        return os.path.join(OUT, name)
    top = win.height - (ar.y + ar.height)
    out = os.path.join(OUT, name)
    subprocess.run(["convert", path, "-crop", f"{ar.width}x{ar.height}+{ar.x}+{top}", "+repage", out], check=False)
    return out


def tl_redraw():
    timeline()[1].tag_redraw()


def undo():
    win, area, region = timeline()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        return bpy.ops.ed.undo()


PANEL = "FRESING_PT_add_list"
POSES = {"Lifted": (0.5, 0.0), "Reached": (0.5, 0.25), "Low": (0.1, 0.25), "Home": (0.0, 0.0)}
FILM = [(("CAMERA", "Front", ""), 0.0), (("POSE", "Lifted", ""), 3.0), (("POSE", "Reached", ""), 6.0),
        (("CAMERA", "Side", ""), 6.0), (("POSE", "Low", ""), 8.0), (("POSE", "Home", ""), 9.5)]


def K():
    return mod("blender.ops_key_states")


def M():
    return mod("blender.ops_add_drag")


def sc():
    return bpy.context.scene


def left():
    return next(r for r in ui()[1].regions if r.type == "TOOLS")


def move(x, y, **kw):
    ev("MOUSEMOVE", "NOTHING", x, y, **kw)


def x_at(seconds):
    region = timeline()[2]
    return region.x + bars_mod().View(region, 25).x_of(seconds)


def ends():
    a = anim().active(sc())
    return [] if a is None else sorted((round(b.start + b.duration, 2), b.kind, b.pose or (b.camera.name if b.camera else ""))
                                       for b in a.blocks)


def steps_now():
    a = anim().active(sc())
    return [] if a is None else [(b.kind, b.pose, b.camera.name if b.camera else "", b.camera_mode, round(b.start, 4),
                                  round(b.duration, 4), b.start_rule, b.length_rule) for b in a.blocks]


def box(row):
    r = left()
    got = next((b for q, b in M().BOXES.get(r.as_pointer(), ()) if q.key == row), None)
    return got and (r.x + got[0], r.y + got[1], r.x + got[2], r.y + got[3])


def ghost():
    return bars_mod().STATE["ghost"]


def clean():
    """Nothing of a drag is left: no ghost, no hand, no words, nothing held."""
    m = M()
    return ghost() is None and not m._SHOWN[0] and not m.WATCH["held"]


def press(row, side=False):
    """The mouse comes to the row and presses it."""
    @step
    def drawn():                                         # (what a step changed by script is in the panel first)
        left().tag_redraw()
        return 0.3

    @step
    def there():
        if ui_wait.more(f"the row {row}", lambda: left().tag_redraw() or box(row)):
            return "again"
        x0, y0, x1, y1 = box(row)
        STATE["at"] = (x1 - 20 if side else (x0 + x1) / 2 - 20, (y0 + y1) / 2)
        move(STATE["at"][0] - 4, STATE["at"][1])
        move(*STATE["at"])
        return 0.2

    @step
    def down():
        ev("LEFTMOUSE", "PRESS", *STATE["at"])
        return 0.1


def to(where, shift=False, end=None):
    """The held row goes to ``where()`` in window pixels, in several moves."""
    @step
    def go():
        x, y = where()
        ax, ay = STATE["at"]
        for i in range(1, 9):
            move(ax + (x - ax) * i / 8, ay + (y - ay) * i / 8, shift=shift)
        STATE["at"] = (x, y)
        return 0.3


def on_time_line(seconds, off=3):
    def where():
        r = timeline()[2]
        return x_at(seconds) + off, r.y + r.height / 2
    return where


def in_view():
    r = ui()[2]
    return r.x + 500, r.y + 400


def let_go(shift=False):
    @step
    def up():
        ev("LEFTMOUSE", "RELEASE", *STATE["at"], shift=shift)
        return 0.5


def drag(row, seconds, side=False):
    press(row, side)
    to(on_time_line(seconds))


def nothing_came(name):
    @step
    def look():
        check(name, clean() and steps_now() == STATE["film"], f"{len(steps_now())} steps, ghost {ghost()}")
        return 0.2


def shot(name):
    @step
    def take():
        grab(name + "_left.png", area=ui()[1])
        r = left()
        subprocess.run(["convert", os.path.join(OUT, name + "_left.png"), "-gravity", "NorthWest", "-crop",
                        f"{r.width + 4}x{r.height}+0+{ui()[1].height - (r.y - ui()[1].y) - r.height}", "+repage",
                        os.path.join(OUT, name + "_left.png")], check=False)
        grab(name + "_time.png")
        return 0.3


def pixels(name):
    """A picture as [y, x] = r, g, b (bytes, y up)."""
    import numpy as np
    img = bpy.data.images.load(os.path.join(OUT, name))
    img.colorspace_settings.name = "Non-Color"
    px = (np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4) * 255).round().astype(int)
    bpy.data.images.remove(img)
    return px[:, :, :3]


def reds(name):
    """How many pixels in the cells at the rows' ends have the red of the marks of the first rows, or the soft edge of one."""
    px, r, n = pixels(name), left(), 0
    wide = int(22 * M()._scale(r))
    for _q, (_x0, y0, x1, y1) in M().BOXES[r.as_pointer()]:
        cell = px[max(y0 - 2, 0):y1 + 3, x1 + 1:min(x1 + wide, r.width - 2)]
        n += int(((cell[:, :, 0] > 100) & (cell[:, :, 0] - cell[:, :, 2] > 60) & (cell[:, :, 1] < 0.6 * cell[:, :, 0])).sum())
    return n


def drawn_line(name, row):
    """(x of the line drawn between a row's two buttons, x where the drag takes the second one to begin), from the panel's
    left side."""
    import numpy as np
    r, (x0, y0, x1, y1) = left(), box(row)
    px = pixels(name).sum(axis=2)
    a, b = int(x0 - r.x) + 40, int(x1 - r.x) - 8
    part = px[int(y0 - r.y) + 4:int(y1 - r.y) - 3, a:b]
    cols = np.nonzero((np.abs(part[:, 1:-1] - part[:, :-2]) > 9).all(axis=0) & (np.abs(part[:, 1:-1] - part[:, 2:]) > 9).all(axis=0))[0]
    first = next(b for q, b in M().BOXES[r.as_pointer()] if q.key == row)
    return (a + 1 + int(cols[0]) if len(cols) == 1 else None), M().D.side_at(first, M()._scale(r))


@step
def s_start():
    win, area, region, sb = ui()
    bpy.context.preferences.system.use_region_overlap = False
    ev("ESC", "PRESS", region.x + 300, region.y + 300)
    ev("ESC", "RELEASE", region.x + 300, region.y + 300)
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_project():
    if sc().fresing.model_count == 0:
        return "wait"
    from mathutils import Vector
    tour, joints, states, cameras = (mod("blender." + n) for n in ("tour", "joints", "states", "cameras"))
    s = sc()
    tour._boom_joint(s)
    trolley = tour._ob(s, "TROLLEY.ASM")
    joints.create(s, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=tour._ob(s, "BOOM.ASM"), name="Trolley")
    for name, (boom, run) in POSES.items():
        joints.set_value(joints.find(s, "Boom"), boom)
        joints.set_value(joints.find(s, "Trolley"), run)
        bpy.context.view_layer.update()
        states.save_pose(s, name)
    states.reset_pose(s)
    for name, view in (("Front", "FRONT"), ("Side", "SIDE")):
        cameras.add_camera(s, view, name=name)
    s.frame_set(1)
    mod("blender.panels").show_only([PANEL])
    mod("blender.ui").fold_set("fr_add_shown", True)
    # the film as clicks at those moments make it, to compare with
    for row, t in FILM:
        K().add(s, *row, at=t)
    STATE["want"] = steps_now()
    s.fresing.animations.clear()
    K().forget()
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    r = left()
    move(r.x + r.width / 2, r.y + 12)                    # (the region's first click only gives it the focus)
    ev("LEFTMOUSE", "PRESS", r.x + r.width / 2, r.y + 12)
    ev("LEFTMOUSE", "RELEASE", r.x + r.width / 2, r.y + 12)
    return 1.0


@step
def s_rows():
    if ui_wait.more("the rows are found", lambda: left().tag_redraw() or box(FILM[0][0])):
        return "again"
    rows = [q.key for g in K().groups(sc()) if not g.closed or g.key == "shown" for q in g.rows]
    got = [q.key for q, _b in M().BOXES[left().as_pointer()]]
    check("every row of the panel is found in its pixels", got == rows, f"{len(got)} of {len(rows)}")
    log("reading them", M().READ)
    return 0.2


shot("1_empty")


@step
def s_no_red():
    n = reds("1_empty_left.png")
    check("... and nobody sees the marks", n == 0, f"{n} red pixels")
    line, cut = drawn_line("1_empty_left.png", ("SHOWN", "", ""))
    check("a row's second button begins where its line is drawn", line is not None and abs(line - cut) <= 2, f"{line}, {cut}")
    return 0.1


# -- the first drag, looked at while it is held; the film ---------------------

press(FILM[0][0])


@step
def s_pressed():
    check("a press alone does nothing yet", clean_but_held() and not ends())
    check("the row is drawn pressed", M().held_row(left()) == FILM[0][0])
    return 0.1


def clean_but_held():
    return ghost() is None and M().WATCH["held"] and not M()._SHOWN[0]


to(in_view)


@step
def s_over_the_view():
    check("over the 3D view: no ghost, the hand is closed", ghost() is None and M()._SHOWN[0])
    return 0.1


to(on_time_line(0.0))


@step
def s_held():
    g = ghost()
    check("over the time line without an animation: the ghost and its words", g is not None and g.ok and "Front" in g.words,
          g and g.words)
    check("... nothing is written before the release", not len(sc().fresing.animations))
    return 0.1


let_go()
for _row, _t in FILM[1:4]:
    drag(_row, _t)
    let_go()
drag(*FILM[4])
shot("2_held")


@step
def s_held_again():
    g = ghost()
    check("the ghost beside the film's steps", g is not None and "Low at 8 s" in g.words and len(g.bars) == 5, g and g.words)
    return 0.1


let_go()
drag(*FILM[5])
let_go()


@step
def s_film():
    if ui_wait.more("the film", lambda: len(ends()) == 6):
        return "again"
    check("six drags make the film that six clicks at those moments make", steps_now() == STATE["want"], f"{ends()}")
    check("built by itself", sc().fresing.anim_baked and not anim().is_stale(sc()), said())
    check("nothing of the drags stays", clean())
    m = K().said(sc())
    check("the row says how it went", m["ok"] and m["row"][1] == "Home" and "Home at 9.5" in m["text"], m["text"])
    check("one Ctrl+Z", undo() == {"FINISHED"})
    return 0.6


@step
def s_undone():
    check("... takes one drop back", len(ends()) == 5, f"{ends()}")
    STATE["film"] = steps_now()
    return 0.2


shot("3_film")

# -- the click it was ---------------------------------------------------------


@step
def s_to_five():
    sc().frame_set(1 + 5 * 25)
    return 0.3


press(FILM[5][0])
let_go()


@step
def s_clicked():
    if ui_wait.more("the clicked row", lambda: len(ends()) == 6):
        return "again"
    check("a click on a row still puts it at the playhead", (5.0, "POSE", "Home") in ends(), f"{ends()}")
    undo()
    return 0.6


# -- every way out ------------------------------------------------------------

drag(FILM[5][0], 5.0)


@step
def s_esc():
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    return 0.3


nothing_came("Esc: nothing happens")
let_go()
nothing_came("... nor at the release after it")
drag(FILM[5][0], 5.0)


@step
def s_right():
    ev("RIGHTMOUSE", "PRESS", *STATE["at"])
    ev("RIGHTMOUSE", "RELEASE", *STATE["at"])
    return 0.3


nothing_came("the right button: nothing happens, no menu")
let_go()
drag(FILM[5][0], 5.0)
to(in_view)
let_go()
nothing_came("let go in the 3D view: nothing happens")
drag(FILM[5][0], 5.0)
to(lambda: (x_at(5.0), -40))
let_go()
nothing_came("let go outside the window: nothing happens")
drag(FILM[5][0], 5.0)


@step
def s_second_press():
    ev("LEFTMOUSE", "PRESS", *STATE["at"])
    return 0.1


let_go()


@step
def s_second_seen():
    check("a second press (the release was lost): the drag is over", clean() and len(ends()) == 5, f"{ends()}")
    return 0.2


drag(FILM[5][0], 5.0)


@step
def s_undo_meanwhile():
    undo()
    return 0.4


to(on_time_line(5.5))
let_go()


@step
def s_undo_seen():
    check("an undo meanwhile ends it", clean() and not any(abs(t - 5.5) < 0.1 for t, _k, _n in ends()), f"{ends()}")
    with override():
        bpy.ops.ed.redo()
    return 0.6


# -- instead of, free, a refusal ----------------------------------------------

drag(FILM[5][0], 3.0)


@step
def s_instead():
    g = ghost()
    check("on a key: the words say what goes", g is not None and "instead of Lifted" in g.words, g and g.words)
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    return 0.3


press(FILM[5][0])
to(on_time_line(5.0, 24), shift=True)


@step
def s_free():
    d = ghost()
    check("Shift: any frame", d is not None and abs(d.at * 2 - round(d.at * 2)) > 0.01, d and f"{d.at}")
    poses = sc().fresing.poses
    STATE["film"] = steps_now()
    poses.remove(poses.find("Home"))
    return 0.2


to(on_time_line(7.0))


@step
def s_gone():
    g = ghost()
    check("its pose is deleted meanwhile: said in words", g is not None and not g.ok and "Home" in g.words, g and g.words)
    return 0.1


let_go()
nothing_came("... and letting go adds nothing")
drag(("SHOWN", "", ""), 2.0, side=True)


@step
def s_side():
    g = ghost()
    check("the row's second button is dragged as itself", g is not None and "faded" in g.words, g and g.words)
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    return 0.3


let_go()
press(("POSE", "Lifted", ""))


@step
def s_from():
    STATE["from"] = STATE["at"]
    return 0.1


to(on_time_line(5.0))
to(lambda: STATE["from"])
let_go()
nothing_came("over the time line and back onto its row: nothing")


@step
def s_small():
    bpy.context.preferences.view.ui_scale = 0.7
    return 1.0


press(("POSE", "Lifted", ""))
shot("6_small")


@step
def s_small_seen():
    n = reds("6_small_left.png")
    check("small text: nobody sees the marks", n == 0 and M().WATCH["held"], f"{n} red pixels")
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    bpy.context.preferences.view.ui_scale = 1.0
    return 1.0


let_go()


# -- Moves, the side, the time it takes ----------------------------------------

@step
def s_moves():
    C = mod("core.anim_bars")
    STATE["view"] = sc().fresing.bars_view
    sc().fresing.bars_view = C.MOVES if STATE["view"] == C.STATES else C.STATES
    M().STATS.update(moves=0, s=0.0, worst=0.0)
    return 0.4


drag(("POSE", "Lifted", ""), 5.0)
shot("4_other_view")


@step
def s_moves_seen():
    g = ghost()
    check("the other view of the bars: the ghost too, the view stays", g is not None and "Lifted at 5 s" in g.words
          and sc().fresing.bars_view != STATE["view"], g and g.words)
    return 0.1


to(lambda: (timeline()[2].x + timeline()[2].width - 30, timeline()[2].y + 20))


@step
def s_side_first():
    STATE["zero"] = x_at(0.0)
    move(STATE["at"][0] + 20, STATE["at"][1])
    return 1.0


@step
def s_scrolled():
    if ui_wait.more("the time line scrolls", lambda: x_at(0.0) < STATE["zero"] - 30):
        return "again"
    check("near its side the time line goes on", True, f"{STATE['zero'] - x_at(0.0):.0f} px")
    st = M().STATS
    check("a mouse move of a drag is cheap", st["s"] / max(1, st["moves"]) < 0.02, f"{st}")
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    sc().fresing.bars_view = STATE["view"]
    with override():
        bpy.ops.ed.undo_push(message="Before 200 %")
    bpy.context.preferences.view.ui_scale = 2.0
    return 1.5


# -- 200 % text size ------------------------------------------------------------

let_go()
drag(("POSE", "Lifted", ""), 5.0)
shot("5_200_percent")


@step
def s_big():
    g, r = ghost(), timeline()[2]
    log("the time line's height", r.height)
    C = mod("core.anim_bars")
    low = r.height - (C.TOP + C.BOTTOM) * 2 < C.ROW_MIN * 2
    check("200 % text size: the ghost, and no room for the bars is said when there is none",
          g is not None and (M().D.NO_ROOM in g.words) == low, g and g.words)
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    bpy.context.preferences.view.ui_scale = 1.0
    return 1.2


let_go()


@step
def s_play():
    with override():
        bpy.ops.screen.animation_play()
    return 0.8


@step
def s_playing():
    if ui_wait.more("the panel drawn without marks", lambda: left().tag_redraw() or left().as_pointer() not in M().MARKED):
        return "again"
    check("no marks while the film plays", not M().BOXES.get(left().as_pointer()))
    with override():
        bpy.ops.screen.animation_cancel(restore_frame=False)
    r = ui()[2]
    move(r.x + 300, r.y + 300)
    move(r.x + 310, r.y + 300)
    return 0.6


press(("POSE", "Lifted", ""))


@step
def s_after_play():
    check("... and after it a row can be taken again", M().WATCH["held"])
    ev("ESC", "PRESS", *STATE["at"])
    ev("ESC", "RELEASE", *STATE["at"])
    ev("LEFTMOUSE", "RELEASE", *STATE["at"])
    r = ui()[2]
    move(r.x + 300, r.y + 300)
    move(r.x + 310, r.y + 300)
    return 0.6


@step
def s_rest():
    check("away from the panel nothing watches the mouse", not M().watched() and not M().OFF[0], M().OFF[0])
    return 0.1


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
    if r == "again":
        return ui_wait.AGAIN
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
