"""Real-app test, task 0856b (study 0601): Add to the animation – pose to pose with plain buttons.

A new project, the test crane with four poses and two cameras, no animation. With the mouse: **ten clicks and no typed
number** make a film of four poses and two cameras (a click in the time line's frame numbers puts the playhead there, a
click on a row of the list in the left panel adds it), built by itself; the crane then stands in each pose at its
moment. One Ctrl+Z takes the last click back. A refusal stands beside its row, no window opens and nothing in the panel moves.
The time line keeps room after the end, a zoom of the user's stays. Add here in the time line's right-click menu (at the
mouse) and Add in its header; the search field past ten rows; 200 % text size; the Client view, where all of it is gone.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1920x1080x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_add_list.py
Screenshots and ui_test_add_list.log go to $UITEST_OUT (default ~/fresing_ui_test_add_list).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "add_list",
    "checks": 21,
    "run": "app",
    "about": ("Real app: Add to the animation (task 0856b) – four poses and two cameras on the time line with ten clicks "
              "and no typed number, a refusal beside its row, Add here in the time line's right-click menu, Add in its "
              "header, room after the end, the search, 200 % text size, not in the Client view (ui_test_add_list.py)"),
}

import math
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_add_list"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_add_list.log"), "w")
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


def ks():
    return mod("blender.key_states")



PANEL = "FRESING_PT_add_list"
POSES = {"Lifted": (0.5, 0.0), "Reached": (0.5, 0.25), "Low": (0.1, 0.25), "Home": (0.0, 0.0)}
CLICKS = [0]


def K():
    return mod("blender.ops_key_states")


def sc():
    return bpy.context.scene


def left():
    return next(r for r in ui()[1].regions if r.type == "TOOLS")


def move(x, y):
    ev("MOUSEMOVE", "NOTHING", x, y)


def click(x, y, button="LEFTMOUSE", count=True):
    move(x, y)
    ev(button, "PRESS", x, y)
    ev(button, "RELEASE", x, y)
    CLICKS[0] += count


def x_at(seconds):
    region = timeline()[2]
    return region.x + bars_mod().View(region, 25).x_of(seconds)


def shows():
    """(from, to) in seconds: what the time line shows."""
    region = timeline()[2]
    v = bars_mod().View(region, 25)
    return v.seconds_of_x(0), v.seconds_of_x(region.width)


def ends():
    a = anim().active(sc())
    return [] if a is None else sorted((round(b.start + b.duration, 1), b.pose or b.camera.name) for b in a.blocks)


def to_playhead(seconds):
    @step
    def go():
        region = timeline()[2]
        click(x_at(seconds), region.y + region.height - 8)
        return 0.4

    @step
    def there():
        if ui_wait.more(f"the playhead at {seconds} s", lambda: abs(K().playhead(sc()) - seconds) < 0.09):
            return "again"
        return 0.1


def find(text, then):
    """The button with that text in the list (the highlight finds it by its own marker), then ``then(x, y)``."""
    @step
    def point():
        mod("blender.highlight").point(panel=PANEL, button="fresing.key_add", text=text)
        left().tag_redraw()
        return 0.4

    @step
    def found():
        H = mod("blender.highlight")
        if ui_wait.more(f"the row {text}", lambda: left().tag_redraw() or H.found().get("button")):
            return "again"
        got = H.found()
        x0, y0, x1, y1 = got["button"]
        STATE["row"] = (left().x + (x0 + x1) / 2, left().y + (y0 + y1) / 2)
        STATE.setdefault("rows", {}).setdefault(text, []).append(STATE["row"])
        H.clear()
        return 0.4

    @step
    def over():                                          # (a hand gets there before it clicks)
        x, y = STATE["row"]
        move(x + 3, y)
        move(x, y)
        return 0.3

    @step
    def press():
        then(*STATE["row"])
        return 0.3


def add_row(text, want):
    find(text, click)

    @step
    def added():
        if ui_wait.more(f"{text} on the time line", lambda: ends() == want):
            return "again"
        return 0.3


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


@step
def s_start():
    win, area, region, sb = ui()
    bpy.context.preferences.system.use_region_overlap = False
    ev("ESC", "PRESS", region.x + 300, region.y + 300)
    ev("ESC", "RELEASE", region.x + 300, region.y + 300)
    return 1.0


@step
def s_import():
    check("the list is ready for camera moves before import", mod("blender.ui_add_list").shown(bpy.context))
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
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    check("the list is there, no animation yet", mod("blender.ui_add_list").shown(bpy.context)
          and not len(s.fresing.animations))
    log("the time line shows", shows(), "s")
    r = left()
    click(r.x + r.width / 2, r.y + 12, count=False)               # (the region's first click only gives it the focus)
    return 1.0


shot("1_empty")
F0 = [(0.0, "Front")]
add_row("Front", F0)
to_playhead(3.0)
add_row("Lifted", F0 + [(3.0, "Lifted")])
to_playhead(6.0)
add_row("Reached", F0 + [(3.0, "Lifted"), (6.0, "Reached")])
add_row("Side", F0 + [(3.0, "Lifted"), (6.0, "Reached"), (6.0, "Side")])
to_playhead(8.0)
add_row("Low", F0 + [(3.0, "Lifted"), (6.0, "Reached"), (6.0, "Side"), (8.0, "Low")])
to_playhead(9.5)
add_row("Home", F0 + [(3.0, "Lifted"), (6.0, "Reached"), (6.0, "Side"), (8.0, "Low"), (9.5, "Home")])
shot("2_film")


@step
def s_film():
    s, joints = sc(), mod("blender.joints")
    check("a film of four poses and two cameras with ten clicks", CLICKS[0] == 10, f"{CLICKS[0]} clicks: {ends()}")
    check("built by itself", s.fresing.anim_baked and not anim().is_stale(s), said())
    here = s.frame_current
    off = 0.0
    for t, name in ends():
        if name in POSES:
            s.frame_set(anim().frame_of(anim().active(s), t))
            off = max(off, abs(joints.get_value(joints.find(s, "Boom")) - POSES[name][0]),
                      abs(joints.get_value(joints.find(s, "Trolley")) - POSES[name][1]))
    s.frame_set(here)
    check("the crane stands in each pose at its moment", off < 1e-4, f"{off:.6f}")
    a0, a1 = shows()
    check("the time line has room after the end", a1 >= 9.5 * 1.1, f"{a0:.1f} - {a1:.1f} s of a 9.5 s film")
    m = K().said(s)
    check("the clicked row says how it went", m["ok"] and m["row"][1] == "Home" and "Home at" in m["text"], m["text"])
    check("one Ctrl+Z", undo() == {"FINISHED"})
    return 1.0


@step
def s_undone():
    check("... takes the last click back", len(ends()) == 5 and not K().SAID, f"{ends()}")
    with override():
        bpy.ops.ed.redo()
    return 1.0


@step
def s_orbit():
    s = sc()
    ks().drop(s, anim().active(s), ks().orbit(math.pi / 2, 1.0), 7.0)
    s.frame_set(1 + round(7.4 * 25))
    STATE["before"] = ends_all()
    STATE["windows"] = len(bpy.context.window_manager.windows)
    with override():
        bpy.ops.ed.undo_push(message="Orbit")
    return 0.5


def ends_all():
    return [(b.kind, round(b.start, 2), round(b.duration, 2)) for b in anim().active(sc()).blocks]


find("Front", click)
find("Front", lambda x, y: None)


@step
def s_refused():
    m = K().said(sc())
    check("inside an orbit: refused in words", m.get("ok") is False and len(m["text"]) > 20, m.get("text"))
    check("... nothing written, no window", ends_all() == STATE["before"]
          and len(bpy.context.window_manager.windows) == STATE["windows"])
    ys = {round(y) for _x, y in STATE["rows"]["Front"][-2:]}
    check("... and the rows stay where they were", len(ys) == 1, f"{STATE['rows']['Front']}")
    return 0.2


shot("3_refused")


@step
def s_media():
    """Task 0856g: a saved scene, a picture, music and a label to click; the time line pulled taller by its top edge."""
    from mathutils import Vector
    s, joints, states = sc(), mod("blender.joints"), mod("blender.states")
    made, a = mod("blender.tour_sets.crane"), anim().active(sc())
    s.frame_set(1)
    trolley = mod("blender.tour")._ob(s, "TROLLEY.ASM")
    joints.set_value(joints.find(s, "Boom"), 0.3)
    mod("blender.logic").set_hidden_many([trolley], True)
    states.save_shot(s, "Trolley off")
    states.show_all(s)
    joints.set_value(joints.find(s, "Boom"), 0.0)
    c = a.cards.add()
    c.path, c.name = made._logo(os.path.join(OUT, "photo.png")), "Yard photo"
    c.duration, c.enabled = 2.0, False
    a.music_file = made._music(os.path.join(OUT, "music.wav"))
    part = next(o for o in trolley.children_recursive if o.type == "MESH")
    mod("blender.callouts").add(s, part, Vector(part.matrix_world.translation), "Trolley 5 t")
    ui_mod = mod("blender.ui")
    for key in ("pose", "camera", "lead", "part", "weather", "xview"):
        ui_mod.fold_set("fr_add_" + key, False)
    for key in ("scene", "shown", "label", "film"):
        ui_mod.fold_set("fr_add_" + key, True)
    op("fresing.anim_build")
    with override():
        bpy.ops.ed.undo_push(message="Ready for scenes")
    win, area, region = timeline()
    x, y = area.x + area.width // 2, area.y + area.height
    STATE["edge"] = (x, y)
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    return 0.4


@step
def s_taller():
    x, y = STATE["edge"]
    move(x, y + 60)
    move(x, y + 130)
    return 0.3


@step
def s_taller_done():
    x, y = STATE["edge"]
    ev("LEFTMOUSE", "RELEASE", x, y + 130)
    return 1.0


@step
def s_at_two():
    region = timeline()[2]
    STATE["steps"] = len(anim().active(sc()).blocks)
    click(x_at(9.0), region.y + region.height - 8)
    return 0.6


find("Trolley off", click)


@step
def s_scene_there():
    a = anim().active(sc())
    if ui_wait.more("the scene on the time line", lambda: len(a.blocks) > STATE["steps"]):
        return "again"
    got = sorted(b.kind for b in a.blocks if abs(b.start + b.duration - 9.0) < 0.09)
    check("a saved scene with one click: pose, camera, the trolley hidden", got == ["CAMERA", "HIDE", "POSE"], f"{got} {K().said(sc())}")
    return 0.3


@step
def s_to_two():
    region = timeline()[2]
    click(x_at(2.0), region.y + region.height - 8)
    return 0.6


find("Yard photo", click)
find("Title card", click)
find("Music", click)
find("Trolley 5 t", click)


@step
def s_extras():
    lay, _v, _b = bars_mod().layout(timeline()[2], sc(), anim().active(sc()))
    STATE["extras"] = lay
    names = sorted(b.bar.label for b in lay.extras)
    if ui_wait.more("the four bars", lambda: len(names) == 4):
        return "again"
    check("picture, title card, music and label stand under the keys", names ==
          ["Music", "Title card", "Trolley 5 t", "Yard photo"] and not lay.unseen, f"{names} unseen {lay.unseen}")
    return 0.3


shot("7_things")


def card_at():
    region = timeline()[2]
    lay, _v, _b = bars_mod().layout(region, sc(), anim().active(sc()))
    p = next(p for p in lay.extras if p.bar.label == "Yard photo")
    return region.x + (p.x0 + p.x1) / 2, region.y + (p.y0 + p.y1) / 2


@step
def s_card_over():
    x, y = STATE["card"] = card_at()
    move(x + 3, y)
    move(x, y)
    return 0.3


@step
def s_card_press():
    x, y = STATE["card"]
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x + (x_at(3.0) - x_at(2.0)) / 2, y)
    return 0.3


@step
def s_card_to():
    x, y = STATE["card"]
    move(x + x_at(3.5) - x_at(2.0), y)
    return 0.3


shot("8_drag")


@step
def s_card_drop():
    x, y = STATE["card"]
    c = anim().active(sc()).cards[0]
    STATE["was"] = c.start
    ev("LEFTMOUSE", "RELEASE", x + x_at(3.5) - x_at(2.0), y)
    return 0.5


@step
def s_card_there():
    c = anim().active(sc()).cards[0]
    check("a picture card dragged in time, written at the release", abs(STATE["was"] - 2.0) < 0.05
          and abs(c.start - 3.5) < 0.12, f"{STATE['was']:.2f} -> {c.start:.2f}")
    x, y = STATE["card"] = card_at()
    move(x + 3, y)
    move(x, y)
    return 0.3


@step
def s_card_x():
    ev("X", "PRESS", *STATE["card"])
    ev("X", "RELEASE", *STATE["card"])
    return 0.6


@step
def s_card_off():
    a = anim().active(sc())
    check("X over it switches it off, the picture stays in the list", len(a.cards) == 1 and not a.cards[0].enabled, said())
    undo()
    return 0.6


@step
def s_card_back():
    check("... and Ctrl+Z brings it back", anim().active(sc()).cards[0].enabled)
    return 0.3


@step
def s_zoom():
    win, area, region = timeline()
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.view2d.zoom_in(zoomfacx=0.3)
    return 0.4


@step
def s_zoomed():
    STATE["zoom"] = shows()
    op("fresing.anim_build")
    return 0.8


@step
def s_zoom_kept():
    a, b = STATE["zoom"], shows()
    check("a zoom of the user's stays after a Build", abs(a[0] - b[0]) < 0.05 and abs(a[1] - b[1]) < 0.05, f"{a} {b}")
    win, area, region = timeline()
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.action.view_all()
    t = STATE["t"] = 1.5
    x = STATE["x"] = x_at(t) + 3
    y = STATE["y"] = region.y + region.height * 0.3
    click(x, y, "RIGHTMOUSE", count=False)
    return 0.8


@step
def s_menu():
    t = K().PLACE["t"]
    check("a right click: the moment under the mouse, on the half second", t is not None and abs(t - 1.5) < 0.03, f"{t}")
    grab("4_menu.png", full=True)
    return 0.3


@step
def s_menu_shut():
    ev("ESC", "PRESS", STATE["x"], STATE["y"])
    ev("ESC", "RELEASE", STATE["x"], STATE["y"])
    move(STATE["x"] + 400, STATE["y"] + 300)
    return 0.5


@step
def s_long():
    s, states = sc(), mod("blender.states")
    for i in range(12):
        states.save_pose(s, f"Pose {i + 1}")
    bpy.context.window_manager.fresing_add_find.pose = "pose 1"
    return 0.6


shot("5_search")


@step
def s_long_seen():
    g = K().groups(sc())[0]
    got, left_over = K().found(g.rows, "pose 1")
    check("past ten rows a search field shortens the list", len(g.rows) == 18 and [r.name for r in got] ==
          ["Pose 1", "Pose 10", "Pose 11", "Pose 12"] and not left_over, f"{len(g.rows)} rows")
    bpy.context.window_manager.fresing_add_find.pose = ""
    bpy.context.preferences.view.ui_scale = 2.0
    return 1.5


shot("6_200_percent")


@step
def s_client():
    bpy.context.preferences.view.ui_scale = 1.0
    mod("blender.workspaces").switch(sc(), "Client view")
    return 1.5


@step
def s_client_seen():
    ul = mod("blender.ui_add_list")
    check("not in the Client view: no list, no Add, no button", not ul.shown(bpy.context)
          and not bpy.ops.fresing.key_add.poll(), mod("blender.workspaces").current(sc()))
    return 0.3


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
