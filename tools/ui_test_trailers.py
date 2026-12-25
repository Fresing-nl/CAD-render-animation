"""Real-app test, task 0884c: a trailer coupled, backed in and driven with clicks and keys.

On an invented yard with a loading dock, a truck and a trailer of the app's own:

* Couple a trailer… from the side panel, a click on the trailer: it hangs behind the truck; Ctrl+Z takes it off again, a redo hangs it on;
* the truck moved by hand takes it along;
* Back it in…: over a dock the view shows where its rear will stand, the click makes the path; Esc makes nothing; one Ctrl+Z takes the path away;
* Show the room it needs; its strip stands on the ground and goes with Ctrl+Z;
* Drive it yourself…: E steers the trailer's rear, U is refused while it moves, Esc puts both back.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_trailers.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_trailers)."""

META = {
    "key": "trailers",
    "checks": 18,
    "run": "app",
    "about": ("Real app: a trailer coupled with a click, backed to a dock, its room shown, driven with the keys with its rear steered, "
              "Ctrl+Z after each (ui_test_trailers.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_trailers"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_trailers.log"), "w", encoding="utf-8")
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


def VC():
    return mod("blender.vehicle_combos")


def DR():
    return mod("blender.drive")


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


def hangs():
    return [c for c in VC().living(scene()) if c.on]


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


@step
def s_scene():
    sc = scene()
    if ui_wait.more("the crane", lambda: bool(sc.fresing.model_count)):
        return "again"
    for r in mod("blender.build").model_roots(sc):
        r.location = (20.0, 60.0, 0.0)
    mod("blender.workspaces").switch(sc, "All functions")
    T = mod("blender.tour_sets.trailers")
    with override():
        T.yard(sc)
        T.boxes(sc, "Test hall", [(-5.0, 0.0, 0.0, 10.0, 34.0, 6.5)], (0.42, 0.45, 0.48))
        S["truck"] = T._vehicle(sc, "truck", (44.0, 6.0), body="tractor").name
        S["trailer"] = T._vehicle(sc, "semi_heavy", (30.0, -8.0), design="semi_heavy_flat").name
    mod("blender.panels").open_to("FRESING_PT_drive")
    mod("blender.ui").fold_set("combo", True)
    look((30.0, -2.0, 0.0), 55.0)
    return 1.5


@step
def s_ready():
    with override():
        for n in ("truck", "trailer"):                              # on their wheels before the first undo step
            VC().ready(scene(), ob(n))
        select("truck")
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.ed.undo_push(message="Ready 2")
    S["free"] = place("trailer")
    move(S["xy"])
    return 1.0


@step
def s_couple():
    with override(panel=True):
        log("couple", bpy.ops.fresing.combo_couple("INVOKE_DEFAULT"))
    p = ob("trailer").matrix_world.translation
    move(px((p.x - 2.0, p.y, 1.2)))
    return 1.0


@step
def s_couple_click():
    grab("1_couple.png")
    check("nothing hangs before the click", not hangs())
    click()
    return 1.5


@step
def s_coupled():
    if not hangs():
        r = "again" if ui_wait.more("the trailer hangs on", lambda: bool(hangs())) else None
        if r:
            return r
    S["hung"] = place("trailer")
    check("the click hangs the trailer on", len(hangs()) == 1 and off(S["hung"], S["free"]) > 1.0)
    grab("2_coupled.png")
    undo()
    return 1.2


@step
def s_undone():
    check("one Ctrl+Z takes it off, it stands where it stood", not hangs() and off(place("trailer"), S["free"]) < 1e-4, f"{len(hangs())} {off(place('trailer'), S['free']):.5f}")
    redo()
    return 1.2


@step
def s_redone():
    check("a redo hangs it on again", len(hangs()) == 1 and off(place("trailer"), S["hung"]) < 1e-3)
    ob("truck").location.x += 3.0
    return 0.8


@step
def s_moved():
    check("moved by hand, the truck takes it along", abs(place("trailer")[3] - S["hung"][3] - 3.0) < 1e-3)
    with override():
        bpy.ops.ed.undo_push(message="Moved")
    S["n"] = len(DR().items(scene()))
    look((22.0, 0.0, 0.0), 62.0, turn=40.0)
    select("truck")
    with override(panel=True):
        log("back in", bpy.ops.fresing.combo_back_in("INVOKE_DEFAULT"))
    return 0.8


@step
def s_dock_hover():
    move(px((0.0, 0.0, 1.5)))
    return 0.8


@step
def s_dock_seen():
    tool = mod("blender.drive_view").STATE["tool"]
    check("over the hall's wall it shows a dock", tool is not None and tool.wall is not None and abs(tool.wall[0]) < 0.2)
    grab("3_dock.png")
    key("ESC")
    return 0.6


@step
def s_dock_esc():
    check("Esc makes nothing", mod("blender.drive_view").STATE["tool"] is None and len(DR().items(scene())) == S["n"])
    with override(panel=True):
        bpy.ops.fresing.combo_back_in("INVOKE_DEFAULT")
    return 0.6


@step
def s_dock_again():
    move(px((0.0, 0.0, 1.5)))
    return 0.6


@step
def s_dock_click():
    click()
    return 2.0


@step
def s_docked():
    made = lambda: len(DR().items(scene())) == S["n"] + 1            # noqa: E731
    r = "again" if ui_wait.more("the path to the dock", made) else None
    if r:
        return r
    it = DR().active(scene())
    check("the click makes the way back", made() and any(p.reverse for p in DR().read(it).pieces))
    check("it is a step of the film", any(b.kind == "DRIVE" and b.drive == it.name for a in scene().fresing.animations for b in a.blocks))
    grab("4_docked.png")
    with override(panel=True):
        log("room", bpy.ops.fresing.combo_room("EXEC_DEFAULT", True))
    return 1.2


@step
def s_room():
    CR = mod("blender.combo_room")
    strip = CR.of(scene(), DR().active(scene()))
    check("the strip of the room it needs lies on the ground", strip is not None and "m of room" in CR.said(strip)[0])
    grab("5_room.png")
    undo()
    return 1.0


@step
def s_room_undone():
    check("Ctrl+Z takes the strip away, the path stays", not [o for o in scene().objects if o.get("fr_room")] and len(DR().items(scene())) == S["n"] + 1)
    undo()
    return 1.0


@step
def s_path_undone():
    check("one more takes the path away, the trailer hangs", len(DR().items(scene())) == S["n"] and len(hangs()) == 1)
    S["at"] = place("truck"), place("trailer")
    select("truck")
    with override(panel=True):
        log("live", bpy.ops.fresing.drive_live("INVOKE_DEFAULT", kind="truck"))
    return 1.5


def live():
    return mod("blender.drive_live").RUN["live"]


@step
def s_live():
    r = "again" if ui_wait.more("it can be driven", lambda: live() is not None) else None
    if r:
        return r
    check("driving has the trailer behind it", live() is not None and len(live().towed.pairs) == 1)
    ev("UP_ARROW", "PRESS", S["xy"])
    return 2.5


@step
def s_steer():
    ev("E", "PRESS", S["xy"], unicode="e")
    return 1.5


@step
def s_steered():
    t = live().towed
    check("E steers its rear", t.steer < -math.radians(3.0), f"{math.degrees(t.steer):.1f}°")
    check("it comes along", off(place("trailer"), S["at"][1]) > 1.0)
    grab("6_live.png")
    ev("E", "RELEASE", S["xy"])
    key("U", "u")
    return 0.8


@step
def s_let_go():
    check("U does not let it go while it moves", len(live().towed.pairs) == 1)
    ev("UP_ARROW", "RELEASE", S["xy"])
    key("ESC")
    return 1.5


@step
def s_back():
    r = "again" if ui_wait.more("the drive ended", lambda: live() is None) else None
    if r:
        return r
    check("Esc puts both back", off(place("truck"), S["at"][0]) < 1e-4 and off(place("trailer"), S["at"][1]) < 1e-3)
    check("and it hangs on as before", len(hangs()) == 1)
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
    if fn.__name__ == "s_coupled" and not hangs():                 # nothing below can work then
        _i[0] = len(STEPS) - 1
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
