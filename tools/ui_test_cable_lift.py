"""Real-app test, Lift a cable over (task 0870d): the machine, the rack and a crane in the scene, three cables laid over the quadrants;
then the step from the + menu, its button with four real clicks (cable, rack, hook, quadrant), a refused click, two more cables with
one click each, the step's box drawn, Ctrl+Z and Ctrl+Shift+Z, Build, Stop.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_cable_lift.py
Screenshots and ui_test_cable_lift.log go to $UITEST_OUT (default ~/fresing_ui_test_cable_lift).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "cablelift",
    "checks": 8,
    "run": "app",
    "about": ("Real app: a crane lifts three cables from a rack over a machine – the step from the + menu, four real clicks, a refused "
              "one, one click for each further cable, the step's box, Ctrl+Z, Build and Stop (ui_test_cable_lift.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_cable_lift"))
DATA = os.path.join(HERE, "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_cable_lift.log"), "w")
RESULTS, STEPS, S = [], [], {}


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
    return importlib.import_module(pkg() + "." + name)


def main_window():
    setup = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not setup.is_setup_window(w))


def view(win):
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return area, next(r for r in area.regions if r.type == "WINDOW")


def override(win=None):
    win = win or main_window()
    area, region = view(win)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(idname, win=None, **kw):
    """A button: pressed in the window it is drawn in, with its undo step."""
    S["presses"] = S.get("presses", 0) + 1
    group, name = idname.split(".")
    with override(win):
        return getattr(getattr(bpy.ops, group), name)("EXEC_DEFAULT", True, **kw)


def scene():
    return main_window().scene


def EX():
    return mod("blender.cable_lift_example")


def PG():
    return mod("blender.paths_ground")


def cables():
    return list(scene().fresing.cables)


def press(idname, **kw):
    """A side-panel button that starts a click pick in the main view."""
    S["presses"] = S.get("presses", 0) + 1
    group, name = idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), name)("INVOKE_DEFAULT", True, **kw)


def look(at, turn, down, away):
    rv = view(main_window())[1].data
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(down), 0.0, math.radians(turn))).to_quaternion()
    rv.view_location, rv.view_distance = at, away


def click(ob, points):
    """A real click on ``ob`` at the first of the points (world) that nothing else covers from here."""
    win = main_window()
    _area, region = view(win)
    rv = region.data
    dg = bpy.context.evaluated_depsgraph_get()
    for at in points:
        co = view3d_utils.location_3d_to_region_2d(region, rv, Vector(at))
        if co is None or not (20 < co.x < region.width - 60 and 60 < co.y < region.height - 60):
            continue
        co = Vector((round(co.x), round(co.y)))
        hit, _l, _n, _i, who, _m = scene().ray_cast(dg, view3d_utils.region_2d_to_origin_3d(region, rv, co),
                                                    view3d_utils.region_2d_to_vector_3d(region, rv, co))
        if hit and who.name == ob.name:
            x, y = int(region.x + co.x), int(region.y + co.y)
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
            S["presses"] = S.get("presses", 0) + 1
            return True
    return False


def key(what):
    win = main_window()
    _area, r = view(win)
    for value in ("PRESS", "RELEASE"):
        win.event_simulate(type=what, value=value, x=r.x + r.width // 2, y=r.y + r.height // 2)
    S["presses"] = S.get("presses", 0) + 1


def top_of(x, y, z, wide=0.05, long_=1.5):
    """Points along the top of something that lies along X."""
    return [(x + dx, y + dy, z) for dx in (0.0, 0.5, -0.5, 1.0, -1.0, long_, -long_, 2.0, 2.8) for dy in (0.0, 0.5 * wide, -0.5 * wide)]


def on_quadrant(y):
    x, z, r = EX().G.WHEEL
    return [(x + (r + up) * math.sin(a), y + dy, z + (r + up) * math.cos(a)) for dy, up in ((0.0, 0.0), (0.12, 0.05), (-0.12, 0.05))
            for a in (0.0, 0.2, -0.2, 0.4, -0.4, 0.7, -0.6)]


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def shot(win, name):
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    main = main_window()
    top = main.height - (win.y + win.height) if win.y >= 0 else 0
    subprocess.run(["convert", full, "-crop", f"{win.width}x{win.height}+{win.x}+{max(0, top)}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def step(fn):
    STEPS.append(fn)
    return fn

@step
def s_start():
    log("extension", pkg())
    win = main_window()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)      # the splash screen first (CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    mod("blender.workspaces").use_all(scene())
    op("fresing.import_step", filepath=os.path.join(DATA, "test_ground_cables.step"), quality="normal")
    return 1.0


@step
def s_imported():
    if ui_wait.more("test_ground_cables.step imported", lambda: len(mod("blender.build").model_roots(scene())) == 1, end=240.0):
        return "again"
    return 2.0


@step
def s_place():
    """The rack, the crane and the three cables over their quadrants, as the tour has them; no step yet."""
    sc, ex = scene(), EX()
    with override():
        S["rack"], crane = ex.place(bpy.context)
        S["crane"] = crane.name
        ex.lay_cables(sc, mod("blender.build").model_roots(sc)[0])
        bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
        bpy.ops.fresing.block_add("EXEC_DEFAULT", True, kind="CABLE_LIFT")
        for o in bpy.context.selected_objects:
            o.select_set(False)
        bpy.ops.ed.undo_push(message="Ready")
    a = mod("blender.animation").active(sc)
    check("the + menu adds the step, and it says what it needs", a is not None and a.blocks[-1].kind == "CABLE_LIFT"
          and "click a cable on its rack" in mod("blender.cable_lift").problem(sc, None), str([b.kind for b in a.blocks]))
    return 1.0


@step
def s_view():
    mod("blender.panels").show_only(("FRESING_PT_animation",))
    look((3.2, -4.5, 1.0), 15.0, 52.0, 19.0)
    redraw()
    return 1.5


@step
def s_pick():
    shot(main_window(), "0_before")
    res = press("fresing.cable_lift", next=False)
    check("Cable, rack, hook, quadrant… asks for clicks", "RUNNING_MODAL" in res and mod("blender.hover").active(), str(res))
    return 0.8


@step
def s_cable():
    y, thick = EX().LANES[0][3], EX().LANES[0][1]
    ob = EX().part(scene(), S["rack"], "CABLE 120", y)
    S["hit"] = [click(ob, top_of(3.0, y, 1.0 + thick))]
    return 0.8


@step
def s_rack():
    S["hit"].append(click(EX().part(scene(), S["rack"], "RACK FRAME"), [(x, y, 1.0) for x in (0.4, 2.466, 4.533, 6.6)
                                                                       for y in (-5.3, -4.95, -4.75, -4.45, -3.9)]))
    return 0.8


def banner():
    return mod("blender.ops_drawn").BANNER.get("text") or ""


@step
def s_no_crane():
    check("the cable and the rack are taken", all(S["hit"]) and "crane's hook" in banner(), f"{S['hit']} {banner()}")
    S["bad"] = click(EX().part(scene(), S["rack"], "RACK FRAME"), [(x, y, 1.0) for x in (0.4, 2.466, 4.533, 6.6) for y in (-5.3, -4.75, -4.45)])
    return 0.8


@step
def s_crane():
    S["said"] = banner()
    root = mod("blender.lifting").crane_named(scene(), S["crane"]).root
    parts = sorted((o for o in mod("blender.ground_drag").members(scene(), [root]).values() if o.type == "MESH" and o.visible_get()),
                   key=lambda o: -max(o.dimensions))
    look((3.0, -9.0, 2.0), 15.0, 52.0, 30.0)
    S["parts"] = [o.name for o in parts[:12]]
    return 0.8


@step
def s_crane_click():
    done = False
    for name in S["parts"]:
        ob = scene().objects[name]
        cs = [ob.matrix_world @ v.co for v in list(ob.data.vertices)[::max(1, len(ob.data.vertices) // 60)]]
        if click(ob, cs):
            done = True
            break
    S["hit"].append(done)
    return 1.0


@step
def s_quadrant_view():
    check("a part of the rack is no crane, said in words", S["bad"] and "belongs to no crane" in S["said"], S["said"])
    look((3.6, 0.0, 3.0), 15.0, 52.0, 15.0)
    return 0.8


@step
def s_quadrant():
    S["hit"].append(click(EX().G.wheel(scene(), EX().LANES[0][0]), on_quadrant(EX().LANES[0][0])))
    return 1.0


def sets():
    return mod("blender.cable_lift").sets(scene())


@step
def s_set():
    if ui_wait.more("the first cable is set", lambda: len(sets()) == 1 and len(sets()[0].rows) == 1):
        return "again"
    b = mod("blender.animation").active(scene()).blocks[-1]
    check("four clicks: the step lifts the first cable and is as long as that takes", all(S["hit"]) and b.cable_lift == sets()[0].name
          and b.duration > 12.0, f"{S['hit']} {scene().fresing.last_message}")
    look((3.2, -4.5, 1.0), 15.0, 52.0, 19.0)
    S["lane"] = 1
    redraw()
    return 0.8


@step
def s_next():
    k = S["lane"]
    if S.get("asked") != k:
        if ui_wait.more(f"cable {k} is set", lambda: len(sets()[0].rows) == k):
            return "again"
        if k == 3:
            its = [r.name for r in sets()[0].rows]
            check("two more with one click each, the farthest free quadrant first", its == ["Cable 1", "Cable 2", "Cable 3"], str(its))
            return 0.8
        press("fresing.cable_lift", next=True)
        S["asked"] = k
        return "again", 0.6
    _q, thick, _k, y = EX().LANES[k]
    ob = EX().click(scene(), S["rack"], EX().LANES[k])[0]
    click(ob, top_of(3.0, y, 1.0 + thick, thick * 0.4))
    S["lane"] = k + 1
    return "again", 1.0


@step
def s_box():
    redraw()
    return 1.0


@step
def s_undo():
    shot(main_window(), "1_box")
    with override():
        bpy.ops.ed.undo()
    S["one"] = len(sets()[0].rows)
    with override():
        bpy.ops.ed.redo()
    return 1.0


@step
def s_build():
    check("Ctrl+Z takes the last cable off, Ctrl+Shift+Z brings it back", S["one"] == 2 and len(sets()[0].rows) == 3, f"{S['one']}")
    for i, r in enumerate(sets()[0].rows):
        r.fetch, r.lift = EX().QUICK[min(i, 1)], EX().QUICK[2]
    with override():
        res = mod("blender.animation").bake(scene(), mod("blender.animation").active(scene()))
        bpy.ops.ed.undo_push(message="Built")
    scene().frame_set(int(sets()[0].rows[1].until) - 70)
    S["said"] = res["warnings"]
    redraw()
    return 1.5


@step
def s_film():
    shot(main_window(), "2_film")
    gear = mod("blender.cable_lift").gear_of(scene())
    n = sum(o.visible_get() for o in gear if "cable end" not in o.name)
    with override():
        mod("blender.animation").clear_keys(scene())
        bpy.context.view_layer.update()
    check("the film: two slings on the cable; Stop takes them away", not S["said"] and n == 2
          and not mod("blender.cable_lift").gear_of(scene()), f"{S['said'][:2]}, {n} slings")
    return 0.8


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def run():
    fn = STEPS[_i[0]]
    try:
        res = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "error")
        res = 0.5
    if isinstance(res, tuple):
        return res[1]
    if res == "again":
        return ui_wait.AGAIN
    _i[0] += 1
    return res if _i[0] < len(STEPS) else None


bpy.app.timers.register(run, first_interval=3.0, persistent=True)
