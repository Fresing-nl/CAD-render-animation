"""Real-app test, task 0856f (study 0601 row 7): More rows / Fewer rows on the time line.

A new project, the test crane with four poses, two cameras and an exploded view as a film, a label, a card and a title: more
rows than the app's low time line shows. One press makes the time line high enough for all of them in under 2 s, the next
puts the height back to the pixel; 50 presses with undos, changes of the workspace and the mouse moving over it: the time
line and the 3D view stay the same areas, no strip is left. A pose is dragged with the mouse onto the fifth row. A height
dragged by hand stays and is the one Fewer rows comes back to. A folded time line opens, a closed one comes back; 125, 150
and 200 % text size; Blender's editors beside the view; a second window, the Client view, a playing film; the choice is
followed when a project is opened.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1920x1300x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_more_rows.py
Screenshots and ui_test_more_rows.log go to $UITEST_OUT (default ~/fresing_ui_test_more_rows).
"""

META = {
    "key": "more_rows",
    "checks": 37,
    "run": "app",
    "about": ("Real app: More rows / Fewer rows on the time line (task 0856f) – 50 presses with undo and workspaces in between, "
              "a pose dropped on the fifth row, text sizes, folded, closed, dragged by hand, remembered (ui_test_more_rows.py)"),
}

import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_more_rows"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_more_rows.log"), "w")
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
LIMIT = 6.0 if os.environ.get("GITHUB_ACTIONS") else 2.0        # s for one press (the web machine; GitHub's draw slower)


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


def C():
    return mod("core.anim_bars")


def box(row):
    r = left()
    got = next((b for q, b in M().BOXES.get(r.as_pointer(), ()) if q.key == row), None)
    return got and (r.x + got[0], r.y + got[1], r.x + got[2], r.y + got[3])


def ghost():
    return bars_mod().STATE["ghost"]


def R():
    return mod("blender.more_rows")


def A():
    return mod("blender.areas")


def main():
    return bpy.context.window_manager.windows[0]


def tl():
    return next((a for a in main().screen.areas if bars_mod().is_timeline(a)), None)


def view_area():
    return max((a for a in main().screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)


def shape():
    """Every area of the main window: nothing left over, nothing swapped."""
    return sorted((a.as_pointer(), a.type) for a in main().screen.areas)


def places():
    return sorted((a.type, a.x, a.y, a.width, a.height) for a in main().screen.areas)


def call(area="time line"):
    win = main()
    ar = tl() if area == "time line" else view_area()
    with bpy.context.temp_override(window=win, area=ar, region=next(r for r in ar.regions if r.type == "HEADER")):
        if not bpy.ops.fresing.more_rows.poll():
            return "refused: " + R().refused(*R().time_line(win, ar), sc())
        return bpy.ops.fresing.more_rows("INVOKE_DEFAULT")


def quiet():
    return not A().busy() and mod("blender.editors").settled()


def want():
    return R().goal(sc(), main(), tl())


def high():
    return tl() is not None and R().is_high(sc(), main(), tl())


def press_button(name, more, area="time line"):
    """One press, and it is there: STATE["took"] s."""
    @step
    def down():
        if ui_wait.more("ready for " + name, lambda: quiet() and (view_area().tag_redraw() or True)):
            return "again"
        STATE["t0"] = time.monotonic()
        got = call(area)
        if got != {"FINISHED"}:
            check(name + ": the button works", False, got)
        return 0.01

    @step
    def there():
        if ui_wait.more(name, lambda: tl() is not None and quiet() and high() == more and not A()._LATER, end=8):
            return "again"
        STATE["took"] = time.monotonic() - STATE["t0"]
        return 0.1


def on_the_button():
    """Where the button stands: at the header's left, between Marker and Add (window px)."""
    t = tl()
    s = bars_mod().scale()
    return t.x + 180 * s, t.y + t.height - 13 * s


def lay_now():
    _w, area, region = timeline()
    return bars_mod().layout(region, sc(), anim().active(sc()))[0]


@step
def s_start():
    _win, _area, region, _sb = ui()
    bpy.context.preferences.system.use_region_overlap = False
    path = R()._path()                                          # what the user's folder remembers: put back at the end
    STATE["kept"] = open(path, "rb").read() if os.path.isfile(path) else None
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
    for row, t in FILM[:5]:
        K().add(s, *row, at=t)
    for row in (("TITLE", "", ""), ("ENDCARD", "", "")):
        K().add(s, *row, at=0.0)
    a = anim().active(s)
    for name in ("Boom", "Trolley"):                     # (two joints at the same time: a track more each)
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", name, 10.0, 2.0
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    r = left()
    move(r.x + r.width / 2, r.y + 12)
    ev("LEFTMOUSE", "PRESS", r.x + r.width / 2, r.y + 12)
    ev("LEFTMOUSE", "RELEASE", r.x + r.width / 2, r.y + 12)
    return 1.0


@step
def s_low():
    STATE.update(shape=shape(), places=places(), low=tl().height)
    lay = lay_now()
    check("the app's time line is low: not every row fits", lay.hidden or lay.unseen, f"{tl().height} px, {lay.rows} rows")
    log("height", tl().height, "goal", want(), "rows", R().rows(sc(), tl()), "of", main().height)
    grab("1_low.png")
    return 0.2


press_button("More rows", True)


@step
def s_high():
    lay = lay_now()
    check("one press shows a row for everything", not lay.hidden and not lay.unseen and lay.text, f"{lay.rows} rows")
    check("... at most half the window, 280 px or more", 276 <= tl().height <= main().height / 2 + 4, f"{tl().height} px")
    check("... in under 2 s", STATE["took"] < LIMIT, f"{STATE['took']:.2f} s")
    check("the 3D view and the time line are the same areas", shape() == STATE["shape"])
    check("remembered", R().load()["more"] is True, R().load())
    grab("2_high.png")
    grab("2_high_full.png", full=True)
    return 0.2


press_button("Fewer rows", False)


@step
def s_back():
    check("Fewer rows: the window is as it was, to the pixel", places() == STATE["places"], places())
    check("... remembered", R().load()["more"] is False, R().load())
    STATE.pop("t0", None)
    STATE.update(n=0, times=[], bad=[], undone=0, spaces=0, space=main().workspace.name)
    return 0.1


# -- 50 presses ---------------------------------------------------------------

def other_space():
    return next(w for w in bpy.data.workspaces if w.name != STATE["space"])


@step
def s_fifty():
    """Press, wait until it is there, look, now and then an undo or another workspace between two."""
    s = STATE
    r = ui()[2]
    if s.get("away"):                                    # in the other workspace: back again
        main().workspace = bpy.data.workspaces[s.pop("away")]
        return "again"
    t = tl()
    if t is not None:                                    # the mouse moves over the header, where the button is
        move(t.x + 140 + s["n"] * 7 % 120, t.y + t.height - 12 + time.time() * 10 % 6)
    if A()._LATER or not quiet() or t is None:
        r = view_area()
        r.tag_redraw()
        return "again"
    if s.get("t0"):
        s["times"].append(time.monotonic() - s.pop("t0"))
        if shape() != s["shape"] or high() != bool(s["n"] % 2) or (s["n"] % 2 == 0 and places() != s["places"]):
            s["bad"].append((s["n"], places()))
        if s["n"] % 7 == 0:                              # (an undo changes nothing of the window)
            before = len(anim().active(sc()).blocks)
            sc().fresing.animations[0].blocks[0].name = f"U{s['n']}"
            with override():
                bpy.ops.ed.undo_push(message="something")
            undo()
            s["undone"] += len(anim().active(sc()).blocks) == before
        if s["n"] % 10 == 0 and s["n"] and s.get("been") != s["n"]:
            s["been"] = s["n"]
            s["away"], s["spaces"] = s["space"], s["spaces"] + 1
            main().workspace = other_space()
            return "again"
    if s["n"] >= 50:
        return 0.2
    if R().refused(*R().time_line(main(), t), sc()) == R().BUSY:       # (the app tidies a workspace just shown)
        return "again"
    s["n"] += 1
    if s["n"] % 10 == 1:
        log("press", s["n"])
    s["t0"] = time.monotonic()
    got = call()
    if got != {"FINISHED"}:
        s["bad"].append((s["n"], got))
        s.pop("t0")
    return "again"


@step
def s_fifty_done():
    s = STATE
    check("50 presses: high and low by turns, the same areas, the same pixels", s["n"] == 50 and not s["bad"], s["bad"][:2])
    check("... with undos and changes of the workspace in between", s["undone"] == 7 and s["spaces"] == 5,
          f"{s['undone']} undos, {s['spaces']} workspaces")
    took = sorted(s["times"])
    check("... in under 2 s (the middle one)", took[len(took) // 2] < LIMIT, f"{took[len(took) // 2]:.2f} s, slowest {took[-1]:.2f} s")
    return 0.1


# -- a pose on the fifth row --------------------------------------------------

press_button("More rows for the drop", True)


@step
def s_row():
    if ui_wait.more("the row Home is found", lambda: left().tag_redraw() or box(("POSE", "Home", ""))):
        return "again"
    lay = lay_now()
    STATE["film"], STATE["rows"] = len(anim().active(sc()).blocks), lay.shown_rows + len({p.row for p in lay.extras})
    check("there are five rows or more", STATE["rows"] >= 5, STATE["rows"])
    x0, y0, x1, y1 = box(("POSE", "Home", ""))
    STATE["at"] = ((x0 + x1) / 2 - 20, (y0 + y1) / 2)
    move(STATE["at"][0] - 4, STATE["at"][1])
    move(*STATE["at"])
    return 0.2


@step
def s_hold():
    ev("LEFTMOUSE", "PRESS", *STATE["at"])
    return 0.1


@step
def s_pull():
    r, lay = timeline()[2], lay_now()
    y = r.y + r.height - C().TOP - 4.5 * (lay.row_h + 1)
    x = r.x + bars_mod().View(r, 25).x_of(9.0) + 3
    ax, ay = STATE["at"]
    for i in range(1, 9):
        move(ax + (x - ax) * i / 8, ay + (y - ay) * i / 8)
    STATE["at"] = (x, y)
    return 0.3


@step
def s_held():
    check("held over the fifth row: the ghost is there", ghost() is not None and ghost().ok, ghost() and ghost().words)
    check("... the button waits while a row is held", str(call()).startswith("refused"), call())
    ev("LEFTMOUSE", "RELEASE", *STATE["at"])
    return 0.5


@step
def s_dropped():
    if ui_wait.more("the pose", lambda: len(anim().active(sc()).blocks) == STATE["film"] + 1):
        return "again"
    b = [b for b in anim().active(sc()).blocks if b.kind == "POSE" and b.pose == "Home"]
    check("the pose stands at 9 s", len(b) == 1 and abs(b[0].start + b[0].duration - 9.0) < 0.05,
          [(q.start, q.duration) for q in b])
    r = ui()[2]
    move(r.x + 400, r.y + 300)
    return 0.3


# -- by hand ------------------------------------------------------------------

@step
def s_edge():
    t = tl()
    STATE["edge"] = (t.x + 900, t.y + t.height + 1)
    move(STATE["edge"][0], STATE["edge"][1] + 30)
    move(*STATE["edge"])
    return 0.2


@step
def s_edge_down():
    x, y = STATE["edge"]
    ev("LEFTMOUSE", "PRESS", x, y)
    for i in range(1, 9):
        move(x, y - 15 * i)
    ev("LEFTMOUSE", "RELEASE", x, y - 120)
    return 0.8


@step
def s_by_hand():
    if ui_wait.more("the choice is forgotten", lambda: tl().tag_redraw() or R().load()["more"] is None):
        return "again"
    STATE["hand"] = tl().height
    check("dragged by hand: that height counts, not the button's", 120 < STATE["hand"] < 200, f"{STATE['hand']} px")
    done = R().follow()
    check("... and it is not changed behind his back", done and tl().height == STATE["hand"] and not A()._LATER)
    return 0.1


press_button("More rows from there", True)
press_button("Fewer rows to there", False)


@step
def s_hand_back():
    check("Fewer rows comes back to the height dragged by hand", abs(tl().height - STATE["hand"]) <= 1, tl().height)
    t = tl()
    x, y = t.x + 900, t.y + t.height + 1
    STATE["edge"] = (x, y)
    move(x, y + 30)
    move(x, y)
    return 0.2


@step
def s_fold():
    x, y = STATE["edge"]
    ev("LEFTMOUSE", "PRESS", x, y)
    for i in range(1, 9):
        move(x, y + (tl().y + 6 - y) * i / 8)
    ev("LEFTMOUSE", "RELEASE", x, tl().y + 6)
    return 0.8


# -- folded, closed -----------------------------------------------------------

@step
def s_folded():
    region = timeline()[2]
    check("folded to its header", region.height < 8, f"{region.height} px")
    grab("3_folded.png")
    return 0.2


press_button("a folded time line opens", True)


@step
def s_opened():
    check("a folded one opens", tl().height >= 276 and shape() == STATE["shape"], tl().height)
    return 0.1


press_button("low again", False)


@step
def s_close():
    check("... and goes back to the height before it was folded", abs(tl().height - STATE["hand"]) <= 1, tl().height)
    STATE["gone"] = tl()
    return 0.1


@step
def s_closing():
    if len(main().screen.areas) > 1 and not A().close(main(), STATE["gone"]):       # (it rests first: areas.close)
        return "again"
    return 0.5


press_button("a closed time line comes back", True, area="view")


@step
def s_reopened():
    check("a closed one comes back under the view, high", len(places()) == len(STATE["places"]) and tl().height >= 270, places())
    STATE["shape"] = shape()
    bpy.context.preferences.view.ui_scale = 1.25
    return 1.0


# -- text sizes ---------------------------------------------------------------

for _scale in (1.25, 1.5, 2.0):
    press_button(f"high at {_scale:g}", True)

    @step
    def s_scale(scale=_scale):
        lay = lay_now()
        check(f"{scale * 100:.0f} % text size: every row with its name, at most half the window",
              not lay.hidden and not lay.unseen and lay.text and tl().height <= main().height / 2 + 4,
              f"{tl().height} px, {lay.rows} rows")
        grab(f"4_{scale * 100:.0f}.png")
        return 0.2

    press_button(f"low again at {_scale:g}", False)

    @step
    def s_next_scale(scale=_scale):
        grab(f"4_{scale * 100:.0f}_low.png")
        bpy.context.preferences.view.ui_scale = {1.25: 1.5, 1.5: 2.0}.get(scale, 1.0)
        return 1.0


# -- Blender's editors, a second window, refusals -----------------------------

def click_button(name, more):
    """The mouse goes to the button, rests, presses it."""
    @step
    def there():
        if ui_wait.more("ready for " + name, lambda: quiet() and (view_area().tag_redraw() or True)):
            return "again"
        x, y = on_the_button()
        move(x - 6, y)
        move(x, y)
        return 0.8                                       # (its tooltip comes up)

    @step
    def down():
        ev("LEFTMOUSE", "PRESS", *on_the_button())
        ev("LEFTMOUSE", "RELEASE", *on_the_button())
        return 0.1

    @step
    def done():
        if ui_wait.more(name, lambda: quiet() and high() == more and not A()._LATER, end=8):
            return "again"
        check(name, high() == more, f"{tl().height} px at {bars_mod().scale():.2f}")
        return 0.2


@step
def s_big_again():
    bpy.context.preferences.view.ui_scale = 2.0
    return 1.0


click_button("the mouse presses More rows in the header at 200 %", True)
click_button("... and Fewer rows at the same place", False)


@step
def s_small_again():
    bpy.context.preferences.view.ui_scale = 1.0
    return 1.0


@step
def s_editors():
    STATE["places"] = places()
    mod("blender.editors").apply(True)
    return 0.8


@step
def s_editors_there():
    check("Blender's editors stand over the time line too", len(A().over(main(), tl())) == 2, places())
    STATE.update(shape=shape(), beside=places())
    return 0.1


press_button("high under two editors", True)


@step
def s_two_high():
    check("two editors over it: both give room", shape() == STATE["shape"] and tl().height >= 276, places())
    return 0.1


press_button("low under two editors", False)


@step
def s_two_low():
    check("... and get it back", places() == STATE["beside"], places())
    mod("blender.editors").request(False)
    return 1.0


@step
def s_second():
    if ui_wait.more("one view again", lambda: view_area().tag_redraw() or quiet() and len(main().screen.areas) == 2):
        return "again"
    with bpy.context.temp_override(window=main()):
        bpy.ops.wm.window_new_main()
    return 1.5


def second():
    return [(a.type, a.width, a.height) for a in bpy.context.window_manager.windows[-1].screen.areas]


@step
def s_second_there():
    STATE["second"] = second()
    return 0.1


press_button("high with a second window", True)


@step
def s_second_same():
    wins = bpy.context.window_manager.windows
    check("a second window stays as it is", len(wins) == 2 and second() == STATE["second"], second())
    with bpy.context.temp_override(window=wins[-1]):
        bpy.ops.wm.window_close()
    return 0.5


@step
def s_plays():
    with override():
        bpy.ops.screen.animation_play()
    return 0.3


@step
def s_playing():
    got = call()
    with override():
        bpy.ops.screen.animation_cancel(restore_frame=False)
    check("not while the film plays", got == "refused: " + R().BUSY, got)
    return 0.3


@step
def s_full():
    STATE["shape"] = shape()
    with override():
        bpy.ops.screen.screen_full_area()
    return 0.5


@step
def s_full_refused():
    got = R().refused(*R().time_line(main(), None), sc())
    with bpy.context.temp_override(window=main()):
        bpy.ops.screen.back_to_previous()
    check("not while an editor fills the window", got == R().FULL, got)
    return 0.5


# -- remembered: opened projects ----------------------------------------------

@step
def s_save_high():
    check("full screen and back changed nothing", shape() == STATE["shape"] and high() and R().load()["more"] is True, R().load())
    STATE["file"] = os.path.join(OUT, "high.blend")
    bpy.ops.wm.save_as_mainfile(filepath=STATE["file"], copy=True)
    return 0.2


press_button("low for the other file", False)


@step
def s_save_low():
    STATE["low"] = tl().height
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "low.blend"), copy=True)
    bpy.ops.wm.open_mainfile(filepath=STATE["file"], load_ui=True)
    return 2.0


@step
def s_opened_low():
    if ui_wait.more("the high project follows Fewer rows", lambda: view_area().tag_redraw() or quiet() and not high()):
        return "again"
    check("Fewer rows is kept: a project saved high opens low", abs(tl().height - STATE["low"]) <= 1, tl().height)
    return 0.2


press_button("high before the other file", True)


@step
def s_open_low():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "low.blend"), load_ui=True)
    return 2.0


@step
def s_opened_high():
    if ui_wait.more("the low project follows More rows", lambda: view_area().tag_redraw() or quiet() and high()):
        return "again"
    check("More rows is kept: a project saved low opens high", tl().height >= 276, tl().height)
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 1.0


@step
def s_client():
    got, h = call(), tl().height
    check("not in the Client view", got == "refused: " + R().LOCKED and h >= 276, got)
    return 0.2


@step
def s_finish():
    os.path.exists(R()._path()) and os.remove(R()._path())    # the next test starts with the usual time line (task 0879b: cameradoors' tiles)
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    path = R()._path()                      # (task 0889c: a high time line left behind moved the next test's menu under its mouse)
    if STATE.get("kept") is not None:
        with open(path, "wb") as fh:
            fh.write(STATE["kept"])
    elif os.path.isfile(path):
        os.remove(path)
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
    if any(not q[1] for q in RESULTS) and os.environ.get("UITEST_STOP"):      # (while it is written: the first fault is enough)
        bpy.ops.wm.quit_blender()
        return None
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
