"""Real-app test, a lay line drawn with plain clicks (task 0532b): the cable-lay test line (test_lay.step,
tools/make_test_lay.py) is imported, the loading arm gets its joint "Arm slew", and Draw cable route is started as its
button starts it. The view turns to each station and the mouse clicks it – the top of the carousel's coil, the loading
arm's guide sheave, the four cable rollers of the two tensioners, the two deck rollers, the stern chute – then Enter (a
free end). One cable is drawn from the carousel, which turns as a whole and gets its layers, the loading arm follows
the turn paid out. Into the sea (its button), a 10 s lay at 12 m/min, Build & play, play. Checks: the cable passes
every station at the first and the last frame, it leaves the carousel where the wound rope ends (within 1 mm), nothing
was refused. Pictures for the report: the whole line (2560 px) and 100 % crops at the carousel and loading arm, each
tensioner and the chute.

The clicks in the 3D view are real mouse events of the running picker.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_lay_line.py
Screenshots and ui_test_lay_line.log go to $UITEST_OUT (default ~/fresing_ui_test_lay_line).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "layline",
    "checks": 23,
    "run": "app",
    "about": ("Real app: a lay line drawn with plain clicks – the carousel's coil, the loading arm's guide, the "
              "tensioners' rollers, the deck rollers and the chute clicked, Enter; the carousel winds, the arm follows;"
              ' Into the sea, a 10 s lay built and played: the cable passes every station and leaves the carousel where'
              ' its rope ends (ui_test_lay_line.py)'),
}

import math
import os
import subprocess
import time
import traceback

import bpy
import numpy as np
from bpy_extras import view3d_utils
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lay_line"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_lay.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lay_line.log"), "w")
RESULTS = []
MM = 0.001
# (the point clicked, mm; the direction the view looks along; the part it must be) – a user's view of each station:
# the coil's top from above, the guide sheave's aft lower flank from the side, the rollers' tops and the chute's top
# from the side and above (seen straight down, the tensioners' top tracks hide their rollers)
# the clicks: paths.LAY_CLICKS – an eye (mm) and a direction each, checked by rays (the tensioners' top tracks hide
# their rollers from outside: the eye sits between them, as a user who zooms in between the tracks)
STATIONS = [(x, 0.0, 4500.0) for x in (14200.0, 11400.0, 10400.0, 7600.0, 2000.0)]   # the cable's middle, mm
CROPS = {"carousel_arm": ((19000.0, -800.0, 3600.0), 5.0), "tensioner_1": ((12800.0, 0.0, 4300.0), 4.6),
         "tensioner_2": ((9000.0, 0.0, 4300.0), 4.6), "chute": ((1500.0, 0.0, 3800.0), 6.0)}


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
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def crop(src, name, cx, cy, w=1000, h=700):
    """A 100 % crop of a screenshot round the window pixel (cx, cy) (Blender counts y from the bottom)."""
    win = bpy.context.window_manager.windows[0]
    top = win.height - cy - h // 2
    subprocess.run(["convert", src, "-crop", f"{w}x{h}+{max(cx - w // 2, 0)}+{max(top, 0)}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def move(x, y):
    bpy.context.window_manager.windows[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)


def press(x, y):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def key(k):
    win, area, region = ui()
    x, y = region.x + 200, region.y + 200
    win.event_simulate(type=k, value="PRESS", x=x, y=y)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y)


def wiggle():
    win, area, region = ui()
    move(region.x + 300 + int(time.time()) % 7, region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def look(target_mm, direction, distance):
    """The main view looks along ``direction`` at ``target_mm`` (orthographic, ``distance`` m across)."""
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = Vector(direction).normalized().to_track_quat("-Z", "Z" if abs(direction[2]) < 0.99 else "Y")
    r3d.view_location = Vector(target_mm) * MM
    r3d.view_distance = distance
    area.spaces.active.shading.type = "SOLID"
    redraw()


def pixel(point):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(point))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def hovered():
    h = mod("blender.hover").current()
    return bpy.context.scene.objects[h.part].get("fr_name") if h is not None and h.part else ""


def said():
    return bpy.context.scene.fresing.last_message


def cable():
    cs = bpy.context.scene.fresing.cables
    return cs[0] if len(cs) else None


def off(pts, p):
    """How far ``p`` lies from the polyline ``pts``."""
    a, b = pts[:-1], pts[1:]
    ab = b - a
    t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-18), 0.0, 1.0)
    return float(np.linalg.norm(a + ab * t[:, None] - p, axis=1).min())


STEPS = []
S = {"k": 0}


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    bpy.context.preferences.system.use_region_overlap = False
    joints, build = mod("blender.joints"), mod("blender.build")
    root = next(o for o in sc.objects if o.get("fr_name") == "TEST.LAY")
    arm = next(o for o in sc.objects if o.get("fr_name") == "ARM.ASM")
    paths = mod("blender.paths")
    with joints._batch(sc, objs=[arm]):                  # (Add joint is tested elsewhere: the arm's slew made here)
        joints.create(sc, "ROTATE", [arm], root.matrix_world @ (Vector(paths.LAY_PIVOT) * MM), Vector((0, 0, 1)),
                      name=paths.LAY_ARM)
    mod("blender.panels").open_to("FRESING_PT_cables")
    check("the lay line: 253 parts, the arm's joint, no cable yet",
          sum(1 for o in sc.objects if o.get(build.PROP_KIND) == "part") == 253
          and joints.find(sc, paths.LAY_ARM) is not None and cable() is None)
    with override():
        r = bpy.ops.fresing.cable_draw("INVOKE_DEFAULT", True)
    check("Draw cable route starts its picker", r == {"RUNNING_MODAL"}, str(r))
    return 1.0


def clicks():
    return mod("blender.paths").LAY_CLICKS


def look_from(eye_mm, direction):
    """The main view's eye at ``eye_mm`` looking along ``direction`` (perspective): the ray under the view's middle
    is the one ``paths.lay_clicks`` casts. Returns a point on that ray (m)."""
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    d = Vector(direction).normalized()
    r3d.view_perspective = "PERSP"
    r3d.view_rotation = d.to_track_quat("-Z", "Z" if abs(d.z) < 0.99 else "Y")
    r3d.view_distance = 1.0
    r3d.view_location = Vector(eye_mm) * MM + d
    area.spaces.active.clip_start = 0.005
    area.spaces.active.shading.type = "SOLID"
    redraw()
    return r3d.view_location.copy()


@step
def s_clicks():
    k = S["k"]
    if k >= len(clicks()):
        return 0.5
    (eye, direction), want = clicks()[k]
    if not S.get("aimed"):
        S["aim"] = look_from(eye, direction)
        S["aimed"] = True
        return "again"
    x, y = pixel(S["aim"])
    if not S.get("moved"):
        move(x + 6, y + 3)                  # (the picker re-reads only when the mouse moved: every eye is centred)
        move(x, y)
        S["moved"] = True
        return "again"
    check(f"click {k + 1}: the hover shows {want}", hovered() == want, hovered())
    press(x, y)
    S["k"] += 1
    S["aimed"] = S["moved"] = False
    log("clicked", want, said())
    return "again" if S["k"] < len(clicks()) else 0.8


@step
def s_enter():
    key("RET")
    return 2.0


@step
def s_drawn():
    sc = bpy.context.scene
    it = cable()
    check("Enter: one cable is drawn", it is not None and len(sc.fresing.cables) == 1, said())
    if it is None:
        return 0.5
    it.cable_kind, it.look = "NONE", "POWER"           # 4 Motion > Cables: an own look, a 120 mm power cable
    it.diameter, it.mbr = 0.12, 0.0                  # (the rope's kind typed its 200 mm smallest bend; no data sheet)
    names = [c.name for c in it.contacts]
    check("it runs over the guide sheave, the four tensioner rollers, the deck rollers and the chute",
          names == ["GUIDE SHEAVE"] + ["CABLE ROLLER"] * 4 + ["DECK ROLLER"] * 2 + ["STERN CHUTE"], str(names))
    check("it starts on the carousel (wound)", it.a_kind == "SPOOL", it.a_kind)
    sps = [s for s in sc.fresing.spools if s.cable == it.name]
    check("the carousel has its layers", len(sps) == 1 and sps[0].kind == "CAROUSEL" and not sps[0].problem,
          str([(s.kind, s.problem) for s in sps]))
    paths = mod("blender.paths")
    check("… and the loading arm follows the turn paid out",
          len(sps) == 1 and [f.joint for f in sps[0].followers] == [paths.LAY_ARM])
    check("the carousel turns as a whole: its own joint on CAROUSEL.ASM",
          mod("blender.joints").find(sc, "Carousel turn") is not None)
    return 0.5


@step
def s_sea():
    sc = bpy.context.scene
    sc.fresing.cables_index = 0
    with override():
        r = bpy.ops.fresing.cable_sea_add()
    it = cable()
    sea = mod("blender.paths_sea")
    n = sea.numbers(sc, it)
    check("Into the sea: it hangs from the chute down to the seabed", r == {"FINISHED"} and it.b_kind == "SEA"
          and n.get("hang_off") == "STERN CHUTE", f"{r} {it.b_kind} {n.get('hang_off')}")
    check("… with no refusal (only the 10 x Ø smallest-bend note, no data sheet typed)",
          sea.without_default_mbr([it.problem] if it.problem else []) == [], it.problem)
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Lay", 0.0, "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "MOTOR", it.joint, 0.0, 10.0, "LINEAR"
    b.speed_mmin = 12.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    with override():
        r = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True, play=True)
    check("Build & play: a 10 s lay builds and plays", r == {"FINISHED"}, said())
    return 3.0


def _carousel_gap(sc, it):
    sp = next(s for s in sc.fresing.spools if s.cable == it.name)
    rope = sp.owner
    dg = bpy.context.evaluated_depsgraph_get()
    me = rope.evaluated_get(dg).data
    co = np.array([rope.matrix_world @ v.co for v in me.vertices])
    line = mod("blender.paths").shape_now(sc, it)
    return float(np.linalg.norm(co - line[0], axis=1).min()) - 0.5 * float(it.diameter), line


@step
def s_played():
    sc = bpy.context.scene
    with override():
        if bpy.context.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
    it = cable()
    worst, gaps = 0.0, []
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        gap, line = _carousel_gap(sc, it)
        gaps.append(gap)
        worst = max(worst, max(off(line, np.array(p) * MM) for p in STATIONS))
    check("the cable passes every tensioner roller and the chute's top (first and last frame)", worst < 2 * MM,
          f"{worst * 1000:.2f} mm")
    check("it leaves the carousel where the wound rope ends (≤ 1 mm)", max(gaps) <= 1 * MM,
          ", ".join(f"{g * 1000:.2f} mm" for g in gaps))
    joints = mod("blender.joints")
    check("12 m/min for 10 s: 2 m paid out", abs(joints.get_value(joints.find(sc, it.joint)) - 2.0) < 1e-3)
    sc.frame_set(sc.frame_start)
    return 0.5


@step
def s_whole():
    look((10500.0, 0.0, 3000.0), (0.35, 1.0, -0.35), 26.0)
    return 1.5


@step
def s_whole_shot():
    shot("lay_line_whole")
    return 0.3


def _crop_step(name):
    def aim():
        target, dist = CROPS[name]
        look(target, (0.35, 1.0, -0.35), dist)
        return 1.2

    def take():
        target, _dist = CROPS[name]
        src = shot("_full_" + name)
        crop(src, "lay_line_" + name, *pixel(Vector(target) * MM))
        os.remove(src)
        return 0.3
    aim.__name__, take.__name__ = f"s_aim_{name}", f"s_crop_{name}"
    step(aim)
    step(take)


for _name in CROPS:
    _crop_step(_name)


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
        return 0.6
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
