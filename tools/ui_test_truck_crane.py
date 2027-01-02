"""Real-app test, task 0897b: a truck crane lifts something, with clicks.

On an invented yard with a wall, a truck of the app's own with a loader crane and two boxes on its bed:

* Lift something… from the side panel, a click on a box, a click on the ground behind the wall: two steps (lift, fold) and the crane in pieces;
* the wheel turns the outline; a click far away says why not and changes nothing; the second box goes on top of the first one; Enter ends it;
* Ctrl+Z takes one lift off after the other, a redo brings it back; Build moves the box there, Stop puts it back.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_truck_crane.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_truck_crane)."""

META = {
    "key": "truck_crane",
    "secs": 90,  # planning allowance pending the first timed desktop run
    "checks": 14,
    "run": "app",
    "about": ("Real app: a truck crane lifts two boxes over a wall with clicks, one refusal, Ctrl+Z after each, Build and Stop "
              "(ui_test_truck_crane.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_truck_crane"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_truck_crane.log"), "w", encoding="utf-8")
CRANE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests", "data", "test_crane_a.step")
RESULTS, STEPS, S = [], [], {}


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
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override(panel=False):
    win, area, region = view()
    if panel:
        region = next(r for r in area.regions if r.type == "UI")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def LC():
    return mod("blender.loader_crane")


def TC():
    return mod("blender.tour_sets.truck_crane")


def ob(name):
    return scene().objects[S[name]]


def place(name):
    m = ob(name).evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
    return [v for row in m for v in row]


def off(a, b):
    return max(abs(p - q) for p, q in zip(a, b))


def ev(t, value, xy, **kw):
    view()[0].event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", **kw):
    ev(t, "PRESS", S["xy"], **({"unicode": char} if char else {}), **kw)
    ev(t, "RELEASE", S["xy"], **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def click():
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])


def undo():
    key("Z", "z", ctrl=True)


def redo():
    key("Z", "z", ctrl=True, shift=True)


def px(p):
    from bpy_extras import view3d_utils
    from mathutils import Vector
    region = view()[2]
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def look(at, dist, tilt=48.0, turn=-35.0):
    from mathutils import Euler
    r3 = view()[2].data
    r3.view_perspective, r3.view_location, r3.view_distance = "PERSP", at, dist
    r3.view_rotation = Euler((math.radians(tilt), 0.0, math.radians(turn))).to_quaternion()


def select(*names):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for n in names:
        ob(n).select_set(True)
    bpy.context.view_layer.objects.active = ob(names[0])


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    region = view()[2]
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    key("ESC")
    return 0.8


@step
def s_import():
    with override():                                                # (4 Motion shows once a model is imported)
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    return 1.0


def blocks():
    return [(b.crane_job, b.crane_thing) for a in scene().fresing.animations for b in a.blocks if b.kind == "TRUCK_CRANE"]


def tool():
    return mod("blender.drive_view").STATE["tool"]


@step
def s_scene():
    sc = scene()
    if ui_wait.more("the crane", lambda: bool(sc.fresing.model_count)):
        return "again"
    for r in mod("blender.build").model_roots(sc):
        r.location = (40.0, 60.0, 0.0)
    mod("blender.workspaces").switch(sc, "All functions")
    T, V = mod("blender.tour_sets.trailers"), mod("core.vehicles")
    with override():
        T.yard(sc)
        T.boxes(sc, "Test wall", [(-3.0, 4.2, 0.0, 8.0, 0.2, 1.6)], (0.36, 0.17, 0.12))["fr_prop"] = "wall"
        sp = V.change(V.new("truck", design="truck_site"), axles="4x2", body="flat", crane="loader", crane_at="behind_cab", crane_size="m")
        root = mod("blender.vehicles").add(sc, sp, (0.0, 0.0, 0.0), 0.0, lights=False)
        S["truck"] = root.name
        bpy.context.view_layer.update()
        for i in range(2):
            o = T.boxes(sc, f"Crate {i + 1}", [(0.0, 0.0, 0.0, 0.9, 0.7, 0.7)], (0.5, 0.33, 0.16))
            o["fr_prop"] = "box"
            TC().on_bed(sc, root, o, -2.4 - 1.3 * i)
            S[f"box{i}"] = o.name
    mod("blender.panels").open_to("FRESING_PT_truck_crane")
    look((-2.5, 3.0, 0.5), 19.0, turn=170.0)
    return 1.5


@step
def s_ready():
    with override():
        select("truck")
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.ed.undo_push(message="Ready 2")
    S["was"] = place("box0"), place("box1")
    move(S["xy"])
    return 1.0


@step
def s_start():
    with override(panel=True):
        log("lift", bpy.ops.fresing.crane_lift("INVOKE_DEFAULT"))
    p = ob("box0").matrix_world.translation
    move(px((p.x, p.y, p.z + 0.6)))
    return 1.0


@step
def s_thing():
    check("it asks for the thing, the truck was selected", tool() is not None and tool().stage == "THING" and tool().root == ob("truck"))
    grab("1_thing.png")
    click()
    return 1.0


@step
def s_hover():
    check("the click takes the box", tool() is not None and tool().stage == "PLACE" and tool().ob == ob("box0"))
    move(px((-2.6, 6.6, 0.0)))
    return 0.8


@step
def s_wheel():
    ev("WHEELUPMOUSE", "PRESS", S["xy"])
    return 0.8


@step
def s_place():
    t = tool()
    check("the outline stands behind the wall, the wheel turned it", t.mouse is not None and abs(t.mouse[1] - 6.6) < 0.2 and abs(t.mouse[2]) < 0.01 and abs(math.degrees(t.turn) - 15.0) < 0.1,
          f"{t.mouse} {math.degrees(t.turn):.0f}°")
    grab("2_place.png")
    click()
    return 2.0


@step
def s_lifted():
    r = "again" if ui_wait.more("the lift is made", lambda: len(blocks()) == 2) else None
    if r:
        return r
    check("one click makes two steps: lift, fold", [j for j, _t in blocks()] == ["LIFT", "FOLD"] and blocks()[0][1] == S["box0"], str(blocks()))
    check("the crane is in pieces that move", "hook" in LC().pieces_of(ob("truck")))
    check("it goes on: click the next thing", tool() is not None and tool().stage == "THING" and tool().done == 1)
    p = ob("box1").matrix_world.translation
    move(px((p.x, p.y, p.z + 0.6)))
    return 0.8


@step
def s_second():
    click()
    return 1.0


@step
def s_far():
    look((-2.5, 14.0, 0.5), 45.0, turn=170.0)
    return 0.8


@step
def s_far_hover():
    move(px((-2.6, 26.0, 0.0)))
    return 0.8


@step
def s_far_click():
    click()
    return 1.2


@step
def s_refused():
    check("too far is refused, nothing changes, it goes on asking", len(blocks()) == 2 and tool() is not None and tool().stage == "PLACE")
    grab("3_too_far.png")
    look((-2.5, 3.0, 0.5), 19.0, turn=170.0)
    return 0.8


@step
def s_on_top_hover():
    move(px((-2.6, 6.6, 0.7)))                                       # (the outline of the first box: it stands there by then)
    return 0.8


@step
def s_on_top():
    t = tool()
    check("on top of where the first box will stand", t.mouse is not None and abs(t.mouse[2] - 0.7) < 0.02, str(t.mouse))
    click()
    return 2.0


@step
def s_two():
    r = "again" if ui_wait.more("the second lift is made", lambda: len(blocks()) == 3) else None
    if r:
        return r
    check("the second lift comes before the folding", [t for j, t in blocks() if j == "LIFT"] == [S["box0"], S["box1"]] and blocks()[-1][0] == "FOLD", str(blocks()))
    key("RET")
    return 1.0


@step
def s_ended():
    check("Enter ends it", tool() is None)
    undo()
    return 1.5


@step
def s_undone():
    check("Ctrl+Z takes the second lift off, the first one stays", [t for j, t in blocks() if j == "LIFT"] == [S["box0"]], str(blocks()))
    redo()
    return 1.5


@step
def s_redone():
    check("a redo brings it back", len(blocks()) == 3, str(blocks()))
    A = mod("blender.animation")
    sc = scene()
    with override():
        A.bake(sc, A.active(sc))
        sc.frame_set(sc.frame_end)
    return 1.5


@step
def s_built():
    a, b = (ob(n).matrix_world.translation for n in ("box0", "box1"))
    check("Build: both stand behind the wall, one on the other", abs(a.y - 6.6) < 0.25 and abs(b.z - a.z - 0.7) < 0.02 and abs(a.z) < 0.02, f"{tuple(a)} {tuple(b)}")
    grab("4_built.png")
    with override():
        mod("blender.animation").clear_keys(scene())
        scene().frame_set(1)
        bpy.context.view_layer.update()
    return 1.0


@step
def s_stopped():
    check("Stop puts both back on the bed", max(off(place("box0"), S["was"][0]), off(place("box1"), S["was"][1])) < 1e-4)
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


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
        return 0.2
    if fn.__name__ == "s_lifted" and not blocks():                 # nothing below can work then
        _i[0] = len(STEPS) - 1
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
