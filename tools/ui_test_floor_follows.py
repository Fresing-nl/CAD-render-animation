"""Real-app test, task 0866c: the ocean floor makes room a moment after a part was put down, never at every step of a drag,
and follows Ctrl+Z and redo.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ff xvfb-run -a -s "-screen 0 1920x1200x24" blender \\
        -p 0 0 1920 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_floor_follows.py
"""

META = {
    "key": "floorfollows",
    "checks": 8,
    "run": "app",
    "about": ("Real app: a crane put on the ocean floor clears its place once after the last move, Ctrl+Z and redo take the "
              "free place along (ui_test_floor_follows.py)"),
}

import importlib
import json
import os
import sys
import traceback

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402

DATA = os.path.join(HERE, "..", "tests", "data")
RESULTS, STEPS, S = [], [], {"reads": 0}


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print("[UITEST]", ("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)


def mod(name):
    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def view():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, area=area, region=region)


def key(type_, shift=False):
    win, _area, region = view()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=type_, value="PRESS", ctrl=True, shift=shift, x=x, y=y)
    win.event_simulate(type=type_, value="RELEASE", ctrl=True, shift=shift, x=x, y=y)


def scene():
    return view()[0].scene


def crane():
    return next(r for r in mod("blender.build").model_roots(scene()) if "crane" in r.name.lower())


def low_parts():
    logic = mod("blender.logic")
    return [o for o in logic.descendants(crane()) if o.type == "MESH"]


def middle():
    """The middle of the free places the parts have on the bed now (x, y), None without one."""
    ob = bpy.data.objects.get(mod("blender.ocean_floor").WAYS)
    ways = json.loads(ob["fr_floor_parts"]) if ob is not None else []
    pts = [p for w in ways for p in w[0]]
    if not pts:
        return None
    return tuple((min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in (0, 1))


def near(a, b):
    return a is not None and b is not None and max(abs(x - y) for x, y in zip(a, b)) < 0.05


def push(what):
    with override():
        bpy.ops.ed.undo_push(message=what)


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    key("ESC")
    return 0.5


def bring(name):
    with override():
        bpy.ops.fresing.import_step("EXEC_DEFAULT", filepath=os.path.join(DATA, name), quality="draft")


def models():
    return len(mod("blender.build").model_roots(scene()))


@step
def s_import():
    bring("test_crane_a.step")
    return 1.0


@step
def s_import_sea():
    if ui_wait.more("the crane is in", lambda: models() == 1, end=60.0):
        return "again"
    bring("test_sea.step")
    return 1.0


@step
def s_sea():
    if ui_wait.more("both models are in", lambda: models() == 2, end=60.0):
        return "again"
    s = scene().fresing
    s.background, s.sea_depth, s.sea_cutaway = "SEA", 12.0, True
    s.sea_floor, s.sea_floor_kind = True, "BOULDERS"
    return 1.0


@step
def s_drag():
    """Twenty small moves in one go, as a dragged number of Place gives them."""
    of, place, sur = mod("blender.ocean_floor"), mod("blender.place"), mod("blender.surroundings")
    check("the floor is there, nothing stands on it", bpy.data.objects.get(of.WAYS) is not None and middle() is None)
    real = of.refresh_ways

    def counted(sc):
        S["reads"] += 1
        return real(sc)
    S["real"], of.refresh_ways = real, counted
    lo = min((o.matrix_world @ Vector(c)).z for o in low_parts() for c in o.bound_box)
    at = crane().matrix_world.translation
    place.move(scene(), [crane()], Matrix.Translation((-20.0 - at.x, -at.y, sur.seabed_z(scene()) - lo)))
    for _k in range(20):
        place.move(scene(), [crane()], Matrix.Translation((0.1, 0.0, 0.0)))
    check("nothing is worked out while it moves", S["reads"] == 0, S["reads"])
    push("Put down")
    return 0.1


@step
def s_followed():
    if ui_wait.more("the floor made room", lambda: middle() is not None):
        return "again"
    check("the floor made room once, after the last move", S["reads"] == 1, S["reads"])
    S["first"] = middle()
    mod("blender.place").move(scene(), [crane()], Matrix.Translation((4.0, 3.0, 0.0)))
    push("Moved on")
    return 0.1


@step
def s_second():
    want = (S["first"][0] + 4.0, S["first"][1] + 3.0)
    if ui_wait.more("the second place is free", lambda: near(middle(), want)):
        return "again"
    check("the next place is free too", near(middle(), want), middle())
    S["second"] = want
    key("Z")
    return 0.5


@step
def s_undone():
    if ui_wait.more("the first place is free again", lambda: near(middle(), S["first"])):
        return "again"
    check("Ctrl+Z: the free place went back with the crane", near(middle(), S["first"]), middle())
    key("Z", shift=True)
    return 0.5


@step
def s_redone():
    if ui_wait.more("the second place is free again", lambda: near(middle(), S["second"])):
        return "again"
    check("Redo: and on again", near(middle(), S["second"]), middle())
    have = {o.as_pointer() for o in bpy.data.objects}
    meshes = {m.as_pointer() for m in bpy.data.meshes}
    ways = bpy.data.objects[mod("blender.ocean_floor").WAYS]
    check("nothing freed left behind", ways.as_pointer() in have and ways.data.as_pointer() in meshes)
    mod("blender.place").move(scene(), [crane()], Matrix.Translation((0.0, 0.0, 40.0)))
    return 0.1


@step
def s_away():
    if ui_wait.more("the place is given back", lambda: middle() is None):
        return "again"
    check("taken away: no free place left", middle() is None)
    mod("blender.ocean_floor").refresh_ways = S["real"]
    return 0.5


@step
def s_done():
    print(f"[UITEST] RESULT {sum(RESULTS)}/{len(RESULTS)}", flush=True)
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        print("[UITEST] ERROR in", fn.__name__, traceback.format_exc(), flush=True)
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return ui_wait.AGAIN
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
