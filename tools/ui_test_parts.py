"""Real-app test, task 0859b: the parts library with the mouse, on the test crane.

* Add a part… opens the Assets window on Parts; a kind picked there closes it and hangs on the mouse;
* a beam on the crane's base, its size typed; a bolt in an empty hole (it takes the hole's size); a wheel on the boom's pin, which
  turns: it turns along; a pipe drawn through three points; a pair of gears on the floor, made to turn in one click;
* every one is one undo step; R, Esc and Ctrl+Z while it hangs on the mouse;
* a pipe line of four points ended with Enter, the last point taken back; Keep this part… and the kept one on the mouse; Save as STEP… beside
  the app;
* a green arrow pulled: the size follows, one undo step; a size typed in the box; the Client view refuses.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_parts.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_parts)."""

META = {
    "key": "parts",
    "checks": 40,
    "run": "app",
    "about": ("Real app: the parts library – a beam on a face with a typed size, a bolt in a hole, a wheel on a pin that turns, a "
              "pipe through three points, gears that turn, a pulled arrow, the Assets window's Parts tab, one Ctrl+Z each "
              "(ui_test_parts.py)"),
}

import importlib
import math
import os
import shutil
import subprocess
import time
import traceback

import sys

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_parts"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_parts.log"), "w", encoding="utf-8")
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


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)



def O():
    return mod("blender.ops_parts")


def P():
    return mod("blender.parts")


def hand():
    return O().RUNNING["hold"]


def roots():
    return P().roots(scene())


def last():
    """The library part that is selected."""
    return O().selected(bpy.context)


def look(at, direction, distance):
    """The view's middle at ``at``, seen along ``direction``."""
    from mathutils import Vector
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = at
    r3.view_rotation = Vector(direction).to_track_quat("-Z", "Y")
    r3.view_distance = distance


def tap(xy=None):
    if xy is not None:
        move(xy)
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])


KEYS = {" ": "SPACE", ".": "PERIOD", ",": "COMMA", **{str(i): n for i, n in enumerate(
    ("ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE"))}}


def write(text):
    for c in text:
        key(KEYS.get(c, c.upper()), c)


def undo():
    key("Z", "z", ctrl=True)


def ready():
    with override():
        bpy.ops.ed.undo_push(message="Ready")


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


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
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    return 1.0


@step
def s_scene():
    from mathutils import Vector
    sc = scene()
    if not sc.fresing.model_count:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    parts = [o for o in sc.objects if o.get("fr_kind") == "part"]
    screw = min((o for o in parts if o.get("fr_name", "").startswith("ISO 4762 M24")),
                key=lambda o: (o.matrix_world.translation - Vector((0.1, 0.98, 0.5))).length)
    mod("blender.logic").set_visible_flags(screw, True)
    pin = next(o for o in parts if o.get("fr_name") == "BOOM.PIN")
    mod("blender.joints").create(sc, "ROTATE", [pin], pin.matrix_world.translation, Vector((0, 1, 0)), name="Pin")
    mod("blender.panels").show_only(["FRESING_PT_parts"])
    return 1.5


@step
def s_window():
    with override():
        bpy.ops.fresing.materials(tab="PARTS")
    return 3.0


@step
def s_window_open():
    OM = mod("blender.ops_material_picker")
    if not OM.materials_windows() or S.setdefault("seen", 0) < 25:            # (the pictures are made one by one)
        S["seen"] = S.get("seen", 0) + 1
        return "again" if S["seen"] < 200 else 0.1
    check("Add a part… opens the Assets window on Parts", len(OM.materials_windows()) == 1
          and bpy.context.window_manager.fresing_matpick.tab == "PARTS")
    grab("1_assets_parts.png")
    bpy.ops.fresing.part_use(key="fresing:part:beam")
    return 1.5


@step
def s_window_closed():
    if ui_wait.more("a part on the mouse", lambda: hand() is not None):
        return "again"
    check("a picked kind closes the window and hangs on the mouse", hand() is not None and hand().kind.id == "beam"
          and not mod("blender.ops_material_picker").materials_windows())
    look((2.5, 1.5, 1.0), (-0.45, 0.8, -0.7), 9.0)
    ready()
    return 0.8


# ---- a beam on the base
@step
def s_beam():
    move(px((2.9, 0.4, 0.5)))
    return 0.4


@step
def s_beam_type():
    h = hand()
    check("it stands on the face under the mouse", h.spot is not None and h.spot.how == "face" and h.spot.on == "BASE", f"{h.spot}"[:160])
    key("R", "r")
    write("HEB 160 x 1.2 m")
    return 0.1


@step
def s_beam_typed():
    if hand().base["length"] != 1200 and S.setdefault("t", 0) < 40:
        S["t"] += 1
        return "again"
    h = hand()
    check("a typed size is drawn after a short pause", h.base["length"] == 1200 and h.base["size"] == 160, str(h.base))
    check("R turned it 15 degrees", h.turn == 15.0, str(h.turn))
    return 0.4


@step
def s_beam_click():
    grab("2_beam_in_the_hand.png")
    check("nothing is in the project yet", not roots())
    S["n"] = len(scene().objects)
    tap()
    return 1.0


@step
def s_beam_down():
    if ui_wait.more("the part put down", lambda: hand() is None):
        return "again"
    r = last()
    check("the click puts it down, selected and fixed to the base", hand() is None and len(roots()) == 1 and r is not None
          and P().host(r).name == "BASE" and P().settings(r)["length"] == 1200, scene().fresing.last_message)
    grab("3_beam_down.png")
    undo()
    return 0.8


@step
def s_beam_undone():
    if ui_wait.more("the beam undone", lambda: not roots()):
        return "again"
    check("one Ctrl+Z takes it away again", not roots() and len(scene().objects) == S["n"], str(len(scene().objects)))
    key("Z", "z", ctrl=True, shift=True)
    return 0.8


# ---- a green arrow
@step
def s_arrow():
    if ui_wait.more("the beam again", lambda: bool(roots())):
        return "again"
    check("… and redo brings it back", len(roots()) == 1)
    O().select(bpy.context, roots()[0])
    look((2.9, 0.4, 1.1), (-0.3, 0.9, -0.3), 5.0)
    return 0.8


def arrow(key_):
    A = mod("blender.parts_arrows")
    _w, area, region = view()
    x = next(a for a in A.seen(last(), region, area.spaces.active.region_3d) if a.arrow.key == key_)
    return region, x


@step
def s_arrow_hover():
    if ui_wait.more("the beam selected", lambda: last() is not None):
        return "again"
    region, x = arrow("length")
    mid = (x.a + x.b) / 2
    S["dir"] = (x.b - x.a) / math.dist(x.a, x.b)
    move((region.x + mid[0], region.y + mid[1]))
    return 0.4


@step
def s_arrow_press():
    A = mod("blender.parts_arrows")
    check("the arrow under the mouse lights up", A.STATE["hover"] is not None and A.STATE["hover"][1].arrow.key == "length")
    grab("4_arrows.png")
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["todo"] = [(S["xy"][0] + S["dir"][0] * 20 * k, S["xy"][1] + S["dir"][1] * 20 * k) for k in range(1, 7)]
    return 0.2


@step
def s_arrow_pull():
    if S["todo"]:
        move(S["todo"].pop(0))
        return "again"
    return 0.3


@step
def s_arrow_held():
    h = mod("blender.parts_arrows").STATE["hold"]
    check("pulled: the size follows, the part waits", h is not None and h.s["length"] > 1300 and P().settings(last())["length"] == 1200,
          str(h and h.s))
    S["want"] = h.s["length"] if h else 0
    grab("5_arrow_pulled.png")
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.8


@step
def s_arrow_done():
    if ui_wait.more("the pulled size", lambda: P().settings(last())["length"] != 1200):
        return "again"
    check("letting go makes it", P().settings(last())["length"] == S["want"], f"{P().settings(last())['length']} / {S['want']}")
    undo()
    return 0.8


@step
def s_arrow_undone():
    if ui_wait.more("the size undone", lambda: P().settings(roots()[0])["length"] == 1200):
        return "again"
    check("one Ctrl+Z gives it its size again", P().settings(roots()[0])["length"] == 1200)
    O().select(bpy.context, roots()[0])
    bpy.context.window_manager.fr_part_text = "HEB 210 x 1200"
    return 0.8


# ---- its box
@step
def s_box():
    if ui_wait.more("the typed size", lambda: P().settings(roots()[0])["size"] != 160):
        return "again"
    r = roots()[0]
    check("typed in the box: the nearest size that exists, said", P().settings(r)["size"] in (200, 220) and "210" in O().said(r), O().said(r))
    grab("6_box.png")
    with override():
        bpy.ops.fresing.part_anyway("EXEC_DEFAULT", True)
    check("Make it anyway", P().settings(r)["size"] == 210)
    undo()
    return 0.6


@step
def s_box_undone():
    if ui_wait.more("the odd size undone", lambda: P().settings(roots()[0])["size"] != 210):
        return "again"
    check("… is one step too", P().settings(roots()[0])["size"] in (200, 220))
    # a bolt: a hole seen from above
    look((0.1, 0.975, 0.56), (0.25, 0.0, -1.0), 1.4)
    O().start_from_window("bolt")
    return 1.0


# ---- a bolt in a hole
@step
def s_bolt():
    if ui_wait.more("a part on the mouse", lambda: hand() is not None):
        return "again"
    move(px((0.1129, 0.975, 0.54)))
    return 0.5


@step
def s_bolt_click():
    h = hand()
    check("in a hole it takes the hole's size", h is not None and h.spot is not None and h.spot.how == "hole" and h.spot.s["d"] == 24,
          f"{h and h.spot}"[:200])
    grab("7_bolt.png")
    tap()
    return 1.0


@step
def s_bolt_down():
    if ui_wait.more("the part put down", lambda: hand() is None):
        return "again"
    r = last()
    check("the bolt sits in the hole", r is not None and P().data(r)["kind"] == "bolt" and P().host(r).name == "PEDESTAL"
          and math.dist(r.matrix_world.translation, (0.1, 0.975, 0.56)) < 1e-3)
    undo()
    return 0.8


@step
def s_bolt_undone():
    if ui_wait.more("the bolt undone", lambda: len(roots()) == 1):
        return "again"
    check("one Ctrl+Z takes only the bolt", len(roots()) == 1)
    look((0.5, 1.09, 2.4), (0.75, 1.0, -0.6), 5.0)
    O().start_from_window("wheel")
    return 1.0


# ---- a wheel on a pin that turns
@step
def s_wheel():
    if ui_wait.more("a part on the mouse", lambda: hand() is not None):
        return "again"
    write("400 x 60")
    key("RET")
    move(px((0.5 - 0.035, 1.09, 2.4 + 0.035)))
    return 0.6


@step
def s_wheel_click():
    h = hand()
    check("on a shaft its bore takes the shaft's size", h is not None and h.spot is not None and h.spot.how == "shaft"
          and h.spot.on == "BOOM.PIN" and h.spot.s["bore"] == 100 and h.spot.s["d"] == 400, f"{h and h.spot}"[:260])
    grab("8_wheel.png")
    tap()
    return 1.0


@step
def s_wheel_down():
    if ui_wait.more("the part put down", lambda: hand() is None):
        return "again"
    r = last()
    J = mod("blender.joints")
    names = P().turns(scene(), r) if r is not None else []
    check("the wheel turns with the pin", bool(names) and J.find(scene(), names[0]).follows == "Pin", str(names))
    tyre = next(o for k, o in P().objects(r).items() if o.type == "MESH")
    S["was"] = tyre.matrix_world.copy()
    S["tyre"] = tyre.name
    J.set_value(J.find(scene(), "Pin"), math.radians(40))
    return 0.5


@step
def s_wheel_turned():
    J = mod("blender.joints")
    a = S["was"].to_quaternion().rotation_difference(scene().objects[S["tyre"]].matrix_world.to_quaternion()).angle
    check("… by the same angle", abs(math.degrees(a) - 40) < 0.1, f"{math.degrees(a):.2f}")
    J.set_value(J.find(scene(), "Pin"), 0.0)
    ready()
    look((-1.5, -2.0, 0.0), (0.3, 1.0, -1.1), 9.0)
    O().start_from_window("pipe")
    return 1.0


# ---- a pipe along a line
@step
def s_pipe():
    if ui_wait.more("a part on the mouse", lambda: hand() is not None):
        return "again"
    key("L", "l")
    write("DN 100")
    key("RET")
    tap(px((-3.0, -2.5, 0.0)))
    return 0.5


@step
def s_pipe_2():
    h = hand()
    check("L: a click starts the line", h is not None and h.line and len(h.points) == 1, f"{h and h.points}")
    move(px((-1.0, -2.5, 0.0)))
    return 0.4


@step
def s_pipe_3():
    tap()
    return 0.4


@step
def s_pipe_4():
    move(px((-1.0, -1.0, 0.0)))
    return 0.5


@step
def s_pipe_click():
    h = hand()
    check("the pipe follows with its bend", h is not None and len(h.points) == 2 and h.spot is not None and h.spot.s["run"] != "straight",
          f"{h and h.spot and h.spot.s}")
    grab("9_pipe.png")
    tap()
    return 1.0


@step
def s_pipe_down():
    if ui_wait.more("the part put down", lambda: hand() is None):
        return "again"
    r = last()
    s = P().settings(r) if r is not None and P().data(r)["kind"] == "pipe" else {}
    check("the third click puts it down", hand() is None and s.get("dn") == 100 and abs(s["a"] - 2000) < 60 and abs(s["b"] - 1500) < 60, str(s))
    O().start_from_window("gears")
    return 1.0


# ---- gears on the floor, Esc and Ctrl+Z in the hand
@step
def s_gears_esc():
    if ui_wait.more("a part on the mouse", lambda: hand() is not None):
        return "again"
    S["count"] = len(roots())
    move(px((-2.6, -1.4, 0.0)))
    S["had"] = hand() is not None
    key("ESC")
    return 0.5


@step
def s_gears_gone():
    check("Esc: nothing is left on the mouse or in the project", S["had"] and hand() is None and len(roots()) == S["count"])
    O().start_from_window("gears")
    return 1.0


@step
def s_gears():
    if ui_wait.more("a part on the mouse", lambda: hand() is not None):
        return "again"
    move(px((-2.6, -1.4, 0.0)))
    return 0.4


@step
def s_gears_click():
    tap()
    return 1.0


@step
def s_gears_down():
    if ui_wait.more("the part put down", lambda: hand() is None):
        return "again"
    r = last()
    check("gears on the floor", r is not None and P().data(r)["kind"] == "gears" and P().host(r) is None)
    with override():
        bpy.ops.fresing.part_turn("EXEC_DEFAULT", True)
    check("Make it turn: both turn, one with the other", len(P().turns(scene(), last())) == 2)
    look((-1.5, -1.0, 0.5), (0.3, 1.0, -0.7), 10.0)
    return 1.0


@step
def s_all():
    grab("10_all.png")
    undo()
    return 0.8


@step
def s_all_undone():
    r = roots()[-1]
    check("one Ctrl+Z takes the joints", all(not P().turns(scene(), x) for x in roots() if P().data(x)["kind"] == "gears"))
    O().start_from_window("wheel")
    return 1.0


@step
def s_hand_undo():
    if ui_wait.more("a part on the mouse", lambda: hand() is not None):
        return "again"
    S["had"] = hand() is not None
    S["count"] = len(roots())
    undo()
    return 0.8


@step
def s_hand_undone():
    if ui_wait.more("the part gone from the mouse", lambda: hand() is None and len(roots()) < S["count"]):
        return "again"
    check("Ctrl+Z with a part on the mouse: it goes, and the last step is undone", S["had"] and hand() is None and len(roots()) == S["count"] - 1,
          f"{S['had']} {len(roots())}/{S['count']}")
    look((-1.5, -2.0, 0.0), (0.3, 1.0, -1.1), 9.0)
    O().start_from_window("pipe_line")
    return 1.0


# ---- task 0859i: many points, an own part, STEP out
def points_step(p, press=True):
    """Two steps: the mouse goes to ``p``, then a click."""
    def to():
        if ui_wait.more("a part on the mouse", lambda: hand() is not None):
            return "again"
        move(px(p))
        return 0.4

    def click():
        tap()
        return 0.4
    to.__name__, click.__name__ = f"s_line_to_{p}", f"s_line_click_{p}"
    step(to)
    if press:
        step(click)


for _p in ((-3.0, -2.5, 0.0), (-2.0, -2.5, 0.0), (-2.0, -1.5, 0.0), (-1.0, -1.5, 0.0), (-1.0, -3.0, 0.0)):
    points_step(_p)


@step
def s_line_back():
    h = hand()
    check("a pipe line goes on after the third click", h is not None and len(h.points) == 5, f"{h and h.points}")
    key("BACK_SPACE")
    return 0.4


@step
def s_line_enter():
    h = hand()
    check("Backspace takes the last point back", h is not None and len(h.points) == 4, f"{h and h.points}")
    grab("11_line.png")
    key("RET")
    return 1.0


@step
def s_line_down():
    if ui_wait.more("the part put down", lambda: hand() is None):
        return "again"
    r = last()
    check("Enter ends it, at the last click", r is not None and P().data(r)["kind"] == "pipe_line" and len(P().settings(r)["points"]) == 4,
          str(r and P().settings(r)))
    S["lib"] = os.path.join(OUT, "own")
    shutil.rmtree(S["lib"], ignore_errors=True)                          # (this test's own, of a run before)
    os.makedirs(S["lib"])
    mod("blender.locations").set_mine_root(S["lib"])
    with override():
        bpy.ops.fresing.part_keep("INVOKE_DEFAULT")
    return 1.0


@step
def s_keep_window():
    fw = mod("blender.form_window")
    if ui_wait.more("the window Keep this part", lambda: fw.is_open("fresing.part_keep")):
        return "again"
    d = fw.data("fresing.part_keep")
    check("Keep this part… opens its window with a name in it", d.name.startswith("Pipe along a line"), d.name)
    d.name = "Unsere Leitung Ø 114"
    return 1.0


@step
def s_keep():
    grab("11b_keep.png")
    with override():
        mod("blender.form_window").press_ok("fresing.part_keep", bpy.context)
    return 1.0


@step
def s_kept():
    files = [os.path.join(d, f) for d, _s, fs in os.walk(S["lib"]) for f in fs]
    check("Keep this part… makes its file", len(files) == 1 and files[0].endswith("Unsere Leitung Ø 114.frpart"), str(files))
    S["own"] = files[0]
    with override():
        why = O().start_key(mod("blender.ops_parts_own").key_of(files[0]))
    log("own part:", why or "on the mouse")
    return 1.0


@step
def s_own():
    if ui_wait.more("the own part on the mouse", lambda: hand() is not None and hand().own is not None):
        return "again"
    move(px((-3.0, -3.4, 0.0)))
    return 0.5


@step
def s_own_click():
    grab("12_own.png")
    tap()
    return 1.0


@step
def s_own_down():
    if ui_wait.more("the part put down", lambda: hand() is None):
        return "again"
    r = last()
    check("the kept part put down as it was kept", r is not None and P()._name(r).startswith("Unsere Leitung") and len(P().settings(r)["points"]) == 4,
          str(r and P()._name(r)))
    S["step"] = os.path.join(OUT, "own.step")
    if os.path.exists(S["step"]):
        os.remove(S["step"])
    with override():
        bpy.ops.fresing.part_step("EXEC_DEFAULT", filepath=S["step"], in_place=True)
    check("Save as STEP… runs beside the app", mod("blender.ops_parts_own").STATE["task"] is not None)
    return 0.6


@step
def s_step_written():
    if ui_wait.more("the STEP file", lambda: mod("blender.ops_parts_own").STATE["task"] is None):
        return "again"
    check("… and the file is there", os.path.isfile(S["step"]) and os.path.getsize(S["step"]) > 10000)
    grab("13_step.png")
    ready()
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 1.0


@step
def s_client():
    check("the Client view refuses", not bpy.ops.fresing.part_use.poll() and not bpy.ops.fresing.part_add.poll())
    said = [k for k in mod("blender.drive_view").STATS if "could not" in k or "not found" in k or "not taken" in k]
    check("no drawing failed", not said, str([(k, mod("blender.drive_view").STATS[k]) for k in said]))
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
