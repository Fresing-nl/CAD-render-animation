"""Real-app test, ready joints (task 0857c): 4 Motion > Joints > More kinds… – each kind by real clicks in the view, a wrong
click that is refused and goes on, Esc, one Ctrl+Z, the panel with one row and its sliders, Turn by hand with the mouse, Take
apart and Remove – on test_ready_joints.step.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_ready_joints.py
Screenshots and ui_test_ready_joints.log go to $UITEST_OUT (default ~/fresing_ui_test_ready_joints).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "readyjoints",
    "checks": 28,
    "run": "app",
    "about": ("Real app: ready joints – all six kinds by clicks, undo, Turn by hand, Take apart (ui_test_ready_joints.py)"),
}

import math
import os
import subprocess
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_ready_joints"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_ready_joints.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_ready_joints.log"), "w")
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


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def sidebar_shot(name, height=1500):
    win, area, region, sb = ui()
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    top = win.height - (sb.y + sb.height)
    h = min(height, sb.height)
    subprocess.run(["convert", full, "-crop", f"{sb.width}x{h}+{sb.x}+{top}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def to_window(world_pt):
    win, area, region, _sb = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(world_pt))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def click(x, y):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 3, y=y + 3)


def key(k, ctrl=False, shift=False):
    win, area, region, _sb = ui()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, ctrl=ctrl, shift=shift)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, ctrl=ctrl, shift=shift)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def named(name):
    return next((o for o in bpy.context.scene.objects if o.get("fr_name") == name), None)


def seen(name, want):
    """The window point of a face of ``name`` that the view shows and whose middle ``want`` accepts; None: hidden."""
    win, area, region, _sb = ui()
    ob = named(name)
    look = region.data.view_rotation @ Vector((0, 0, -1))
    dg = bpy.context.evaluated_depsgraph_get()
    turn = ob.matrix_world.to_3x3()
    best = None
    for p in ob.data.polygons:
        q = ob.matrix_world @ p.center
        if not want(q):
            continue
        facing = -(turn @ p.normal).normalized().dot(look)
        if facing < 0.25 or (best and facing <= best[0]):
            continue
        ok, _loc, _n, _i, hit, _m = bpy.context.scene.ray_cast(dg, q - look * 20, look)
        if ok and hit.name == ob.name:
            best = (facing, q)
    if best is None:
        log("not seen:", name)
        return None
    return to_window(best[1])


def on_ball(c, r):
    return lambda q: abs((q - c).length - r) < 1.5e-3


def view(deg_up, turn=0.0, at=(0.9, 0.0, 0.6), dist=4.2):
    win, area, region, _sb = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = (Quaternion((0, 0, 1), math.radians(turn))
                         @ Quaternion((1, 0, 0), math.radians(90 - deg_up)))
    r3d.view_location, r3d.view_distance = Vector(at), dist
    redraw()


def sets():
    return mod("blender.joint_sets").every(bpy.context.scene)


def selected(*names):
    """These assemblies picked, as a click in the view does."""
    with override():
        for o in list(bpy.context.selected_objects):
            o.select_set(False)
        for n in names:
            ob = named(n)
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob


def start(idname, **kw):
    with override():
        group, name = idname.split(".")
        return getattr(getattr(bpy.ops, group), name)("INVOKE_DEFAULT", **kw)


def near(x, y, z, r):
    """mm -> a test for ``seen``: this close to the point."""
    p = Vector((x, y, z)) / 1000
    return lambda q: (q - p).length < r / 1000


def round_x(x0, x1, y, z, r):
    """The round side of a bar along x (mm)."""
    return lambda q: x0 < q.x * 1000 < x1 and abs(math.hypot(q.y * 1000 - y, q.z * 1000 - z) - r) < 1.0


C25, S25 = math.cos(math.radians(25)), math.sin(math.radians(25))


def on_second(q):
    """The round side of the second shaft, between its fork and its bearing (mm from the joint's middle)."""
    d = q * 1000 - Vector((600, 0, 300))
    a = d.x * C25 + d.y * S25
    return 58 < a < 98 and abs(math.sqrt(max(d.length_squared - a * a, 0)) - 10) < 1.0


# kind, what moves, the view (up, turn, at, dist), the clicks (part, where)
KINDS = [
    ("UNIVERSAL", (), (25, 0, (0.6, 0, 0.3), 0.9), [("SHAFT A", round_x(500, 545, 0, 300, 10)), ("SHAFT B", on_second),
                                                    ("CROSS", near(600, 0, 300, 40))]),
    ("SCREW", (), (25, 0, (1.12, 0, 0.15), 0.9), [("SPINDLE", round_x(1160, 1270, 0, 150, 10)), ("NUT", near(1120, 0, 150, 45))]),
    ("CYLINDRICAL", ("QUILL.ASM",), (15, 0, (1.5, 0, 0.32), 0.8),
     [("QUILL", lambda q: abs(math.hypot(q.x * 1000 - 1500, q.y * 1000) - 15) < 1 and q.z > 0.34)]),
    ("FLAT", ("PLATE.ASM",), (40, 0, (1.9, 0, 0.12), 0.9), [("BENCH", lambda q: abs(q.z - 0.12) < 1e-4 and 1.7 < q.x < 2.1)]),
    ("SLOT", ("LEVER.ASM",), (32, 0, (2.38, 0, 0.2), 0.7),
     [("LEVER", lambda q: abs(math.hypot(q.x * 1000 - 2378.79, q.z * 1000 - 186.84) - 14) < 1 and -0.0195 < q.y < -0.0105),
      ("BENCH", lambda q: 0.0 < q.y < 0.012 and 2.352 < q.x < 2.47 and 0.17 < q.z < 0.24)]),
]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="normal")
    log("import", res, bpy.context.scene.fresing.last_message)
    return 1.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    mod("blender.workspaces").use_all(sc)
    ui()[1].spaces.active.shading.type = "SOLID"
    mod("blender.panels").open_to("FRESING_PT_joints")
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    view(20, 0, at=(0, 0, 0.38), dist=0.8)
    return 1.0


@step
def s_list():
    win, area, region, sb = ui()
    sidebar_shot("01_panel_empty", 900)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 700, y=region.y + 700)
    with override():
        bpy.ops.wm.call_panel(name="FRESING_PT_joint_kinds", keep_open=True)
    redraw()
    return 1.0


@step
def s_list_shot():
    shot("02_more_kinds")
    U = mod("blender.ui_joint_sets")
    check("the list has a picture per kind", all(U.picture(k) for k in mod("core.joint_sets").KINDS))
    key("ESC")
    return 0.8


@step
def s_nothing_selected():
    selected()
    try:
        r = start("fresing.joint_set_add", kind="BALL")
    except RuntimeError as exc:
        r = str(exc)
    check("a ball with nothing selected: said before the clicks", r != {"RUNNING_MODAL"} and "should move"
          in bpy.context.scene.fresing.last_message, bpy.context.scene.fresing.last_message)
    selected("HOOK.ASM")
    r = start("fresing.joint_set_add", kind="BALL")
    check("a ball waits for its click", r == {"RUNNING_MODAL"}, r)
    p = seen("HOOK", lambda q: q.z < 0.33)
    click(*(p or (0, 0)))
    return 0.8


@step
def s_wrong_click():
    check("a round bar is no ball: nothing made, still asking", not sets())
    p = seen("BENCH", near(0, 0, 400, 20.6))
    check("the ball is in view", p is not None)
    click(*(p or (0, 0)))
    return 1.0


@step
def s_ball_made():
    if ui_wait.more("the ball joint is made", lambda: len(sets()) == 1):
        return "again"
    st = sets()[0]
    check("one click: a ball with three sliders", st.kind.key == "BALL" and len(st.sliders) == 3, st.name)
    check("… that shows as one row", mod("blender.joint_sets").count(bpy.context.scene) == 1)
    key("Z", ctrl=True)
    return 1.0


@step
def s_ball_undone():
    if ui_wait.more("the ball joint is undone", lambda: not len(bpy.context.scene.fresing.joints)):
        return "again"
    check("one Ctrl+Z takes all of it away", not len(bpy.context.scene.fresing.joints))
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_ball_again():
    if ui_wait.more("the ball joint is back", lambda: len(sets()) == 1):
        return "again"
    check("Ctrl+Shift+Z brings all of it back", len(sets()) == 1)
    selected("HOOK.ASM")
    redraw()
    # Position the pointer before invoking Turn so this move is not part of the drag.
    win, area, region, sb = ui()
    x, y = region.x + 600, region.y + 500
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    STATE["at"] = (x, y)
    return 1.0


@step
def s_turn_start():
    sidebar_shot("03_ball", 1500)
    STATE["rest"] = named("HOOK").matrix_world.to_quaternion()
    r = start("fresing.ball_turn")
    check("Turn by hand runs", r == {"RUNNING_MODAL"}, r)
    return 0.5


def drag(dx, dy, **kw):
    win = ui()[0]
    x, y = STATE["at"]
    for k in range(1, 11):
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x + dx * k / 10), y=int(y + dy * k / 10), **kw)
    STATE["at"] = (x + dx, y + dy)


@step
def s_turn_move():
    drag(100, 60)
    return 0.8


def hook_angle():
    bpy.context.view_layer.update()
    off = STATE["rest"].rotation_difference(named("HOOK").matrix_world.to_quaternion()).angle
    return min(off, 2 * math.pi - off)


@step
def s_turn_moved():
    if ui_wait.more("the drag moves the hook", lambda: hook_angle() > 1e-3):
        return "again"
    turned = hook_angle()
    check("the mouse turns the hook (100 + 60 px: about 47°)", 0.5 < turned < 1.1, round(math.degrees(turned), 1))
    shot("04_turned")
    win = ui()[0]
    win.event_simulate(type="ESC", value="PRESS", x=STATE["at"][0], y=STATE["at"][1])
    win.event_simulate(type="ESC", value="RELEASE", x=STATE["at"][0], y=STATE["at"][1])
    return 0.8


@step
def s_turn_back():
    # A slow screenshot can use up this step's delay before Esc even enters the queue.
    if ui_wait.more("Esc ends Turn by hand", lambda: not any(
            op.bl_idname.endswith("ball_turn") for op in ui()[0].modal_operators)):
        return "again"
    off = hook_angle()
    check("Esc puts it back", off < 1e-3, off)
    start("fresing.ball_turn")
    drag(0, 90)
    return 0.8


@step
def s_turn_keep():
    x, y = STATE["at"]
    click(x, y)
    return 0.8


@step
def s_turn_kept():
    vals = mod("blender.joint_sets").ball_values(sets()[0])
    check("a click keeps it", max(abs(v) for v in vals) > 0.3, [round(math.degrees(v), 1) for v in vals])
    key("Z", ctrl=True)
    return 0.8


@step
def s_turn_undone():
    done = lambda: sets() and max(abs(v) for v in mod("blender.joint_sets").ball_values(sets()[0])) < 1e-4   # noqa: E731
    if ui_wait.more("the turn is undone", done):
        return "again"
    check("one Ctrl+Z undoes the turn, the joint stays", bool(done()) and len(sets()) == 1)
    return 0.3


def add_kind(kind, movers, look, clicks):
    """Three steps per kind: start it, its clicks (one step each), what came out."""
    def begin():
        STATE["n"] = len(sets())
        selected(*movers)
        view(look[0], look[1], at=look[2], dist=look[3])
        r = start("fresing.joint_set_add", kind=kind)
        check(f"{kind}: waits for its clicks", r == {"RUNNING_MODAL"}, r)
        return 0.8
    step(begin)
    for part, where in clicks:
        def one(part=part, where=where):
            p = seen(part, where)
            if p is None:
                check(f"{kind}: {part} is in view", False)
            click(*(p or (0, 0)))
            return 0.8
        step(one)

    def made():
        if ui_wait.more(f"{kind} is made", lambda: len(sets()) > STATE["n"]):
            return "again"
        st = sets()[-1]
        check(f"{kind}: made with {len(clicks)} click(s)", st.kind.key == kind, bpy.context.scene.fresing.last_message)
        redraw()
        wiggle()
        return 0.8
    step(made)

    def picture():
        sidebar_shot(f"05_{kind.lower()}", 1500)
        shot(f"06_{kind.lower()}")
        return 0.3
    step(picture)


for _k in KINDS:
    add_kind(*_k)


@step
def s_poses():
    """All of them moved: a screenshot, and the list's rows."""
    sc, S, J = bpy.context.scene, mod("blender.joint_sets"), mod("blender.joints")
    check("six rows for fifteen joints", len(sc.fresing.joints) == 15 and S.count(sc) == 6, len(sc.fresing.joints))
    for kind, key_, v in (("UNIVERSAL", "in", 40), ("SCREW", "turn", 3600), ("SLOT", "along", 50), ("FLAT", "turn", 30)):
        st = next(x for x in sets() if x.kind.key == kind)
        j = st.by[key_]
        J.set_value(j, J.from_display(j.kind, v))
    view(25, -25, at=(1.2, 0, 0.2), dist=3.4)
    with override():
        bpy.ops.ed.undo_push(message="Moved")
    return 1.0


@step
def s_apart():
    shot("07_all")
    sc = bpy.context.scene
    s = sc.fresing
    st = next(x for x in sets() if x.kind.key == "SLOT")
    s.joints_index = s.joints.find(st.by["along"].name)
    where = named("LEVER").matrix_world.translation.copy()
    try:
        r = op("fresing.joint_flip")
    except RuntimeError as exc:
        r = str(exc)
    check("its axis cannot be turned round, and it says why", r != {"FINISHED"} and "Take apart" in s.last_message, s.last_message)
    op("fresing.joint_set_apart")
    bpy.context.view_layer.update()
    check("Take apart: ordinary joints, nothing moved", len(sets()) == 5 and
          (named("LEVER").matrix_world.translation - where).length < 1e-6, s.last_message)
    redraw()
    wiggle()
    return 1.0


@step
def s_remove():
    sidebar_shot("08_apart", 1500)
    s = bpy.context.scene.fresing
    n = len(s.joints)
    st = next(x for x in sets() if x.kind.key == "FLAT")
    s.joints_index = s.joints.find(st.by["x"].name)
    op("fresing.joint_remove")
    check("Remove takes the whole ready joint", len(s.joints) == n - 3 and len(sets()) == 4, s.last_message)
    return 0.5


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
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()                                         # events keep the import's timer going
        return 1.0
    if r == "again":
        return ui_wait.AGAIN
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
