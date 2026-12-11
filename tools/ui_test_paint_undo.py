"""Real-app test, task 0565: Ctrl+Z and Ctrl+Shift+Z while 'Paint faces' runs.

The owner's crash (0.2.403): faces painted, a new group added with the side panel while painting, more faces painted,
then Ctrl+Z – Blender stopped. The shortest sequence found on Linux (this test's first half): paint a face of a part
with two copies, New group, paint a face, New group, paint a face, then Ctrl+Z twice – the second Ctrl+Z read a material
slot of the last painted part that pointed at a material the first Ctrl+Z had removed. Since 0565 every click is one
undo step.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_paint_undo.py
ui_test_paint_undo.log goes to $UITEST_OUT (default ~/fresing_ui_test_paint_undo).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "paintundo",
    "checks": 24,
    "run": "app",
    "about": ('Real app: Ctrl+Z and Ctrl+Shift+Z while Paint faces runs – a face of a part with two copies, New group, '
              'a face, New group, a face (the sequence that stopped Blender in 0.2.403), then Ctrl+Z x5 and '
              "Ctrl+Shift+Z x5 as keys: every step's looks come back; Only this copy, Enter, Ctrl+Z "
              '(ui_test_paint_undo.py)'),
}

import os
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_paint_undo"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_faces_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_paint_undo.log"), "w")
RESULTS = []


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


def find(name, n=0):
    hits = sorted((o for o in bpy.context.scene.objects if o.get("fr_name") == name), key=lambda o: o.get("fr_uid"))
    return hits[n] if len(hits) > n else None


def top_of(name, n=0):
    """Window position of the middle of a part's top face (view from straight above)."""
    ob = find(name, n)
    lo, hi = mod("blender.build").world_bounds([ob])
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(((lo[0] + hi[0]) / 2,
                                                                            (lo[1] + hi[1]) / 2, hi[2])))
    return int(region.x + co.x), int(region.y + co.y)


def click(x, y, shift=False):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y, shift=shift)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y, shift=shift)


def key(k, ctrl=False, shift=False):
    """A key as the user presses it, with the mouse over the 3D view (Ctrl+Z = Blender's own undo key)."""
    win, area, region = ui()
    x, y = region.x + 300, region.y + 300
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="PRESS", x=x, y=y)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="PRESS", x=x, y=y, ctrl=ctrl)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, ctrl=ctrl, shift=shift)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, ctrl=ctrl, shift=shift)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="RELEASE", x=x, y=y, ctrl=ctrl)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="RELEASE", x=x, y=y)


def looks():
    """What the faces look like: every painted part's face sets and the material of each of its slots."""
    faces = mod("blender.faces")
    out = []
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.get("fr_kind") == "part" and o.type == "MESH" and o.data is not None and faces.has_sets(o):
            out.append((o.name, tuple(tuple(st["faces"]) for st in faces.get_sets(o.data)),
                        tuple(sl.material.name if sl.material else "" for sl in o.material_slots)))
    return (tuple(g.name for g in bpy.context.scene.fresing.groups), tuple(out))


def painting():
    return mod("blender.ops_panels").painting(bpy.context.scene)


def new_group(name):
    """The New group form's Add (an operator with its own undo step, pressed while painting)."""
    s = bpy.context.scene.fresing
    with override():
        res = bpy.ops.fresing.group_add("EXEC_DEFAULT", True, name=name)
    s.groups_index = len(s.groups) - 1
    return res


SNAP = {}
STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    key("ESC")                                          # closes the splash screen
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="normal")
    log("import", res, bpy.context.scene.fresing.last_message)
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = Quaternion((1, 0, 0, 0))
    r3d.view_location = Vector((0.45, 0.3, 0.0))
    r3d.view_distance = 1.4
    s = bpy.context.scene.fresing
    s.face_group = ""
    mod("blender.logic").ensure_group(s, "Red paint")
    s.groups_index = next(i for i, x in enumerate(s.groups) if x.name == "Red paint")
    check("the model has a part with two copies", find("BRACKET", 1) is not None)
    with override():
        bpy.ops.ed.undo_push(message="Ready")             # the project as the user has it before painting
    SNAP["start"] = looks()
    return 1.0


@step
def s_paint():
    with override():
        res = bpy.ops.fresing.paint_faces("INVOKE_DEFAULT")    # the 'Paint faces' button
    check("'Paint faces' starts", res == {"RUNNING_MODAL"} and painting(), res)
    return 0.5


@step
def s_click_bracket():
    click(*top_of("BRACKET"))                         # a part with two copies: both copies get the face
    return 0.7


@step
def s_group_1():
    SNAP["p1"] = looks()
    both = [o for o in SNAP["p1"][1] if o[0].startswith("BRACKET")]
    check("a click paints both copies", len(both) == 2 and all("FR Red paint" in o[2] for o in both), both)
    check("New group works while painting", new_group("Wood") == {"FINISHED"} and painting())
    return 0.7


@step
def s_click_cover():
    SNAP["g1"] = looks()
    click(*top_of("COVER"))
    return 0.7


@step
def s_group_2():
    SNAP["p2"] = looks()
    check("COVER painted with the new group", any(o[0] == "COVER" for o in SNAP["p2"][1]), SNAP["p2"][1])
    new_group("Wood")
    return 0.7


@step
def s_click_block():
    SNAP["g2"] = looks()
    click(*top_of("BLOCK"))
    return 0.7


@step
def s_last_look():
    SNAP["p3"] = looks()
    check("BLOCK painted", any(o[0] == "BLOCK" for o in SNAP["p3"][1]), SNAP["p3"][1])
    return 0.2


BACK = ["g2", "p2", "g1", "p1", "start"]
FORWARD = ["p1", "g1", "p2", "g2", "p3"]


def _undo_step(i):
    def s_undo():
        key("Z", ctrl=True)
        return 0.8

    def s_after_undo():
        got = looks()
        check(f"Ctrl+Z {i + 1}: the faces look as before that step ({BACK[i]})", got == SNAP[BACK[i]],
              f"{got} != {SNAP[BACK[i]]}" if got != SNAP[BACK[i]] else "")
        return 0.2
    s_undo.__name__ = f"s_undo_{i + 1}"
    s_after_undo.__name__ = f"s_after_undo_{i + 1}"
    return [s_undo, s_after_undo]


def _redo_step(i):
    def s_redo():
        key("Z", ctrl=True, shift=True)
        return 0.8

    def s_after_redo():
        got = looks()
        check(f"Ctrl+Shift+Z {i + 1}: the faces come back ({FORWARD[i]})", got == SNAP[FORWARD[i]],
              f"{got} != {SNAP[FORWARD[i]]}" if got != SNAP[FORWARD[i]] else "")
        return 0.2
    s_redo.__name__ = f"s_redo_{i + 1}"
    s_after_redo.__name__ = f"s_after_redo_{i + 1}"
    return [s_redo, s_after_redo]


for _i in range(len(BACK)):
    STEPS.extend(_undo_step(_i))


@step
def s_painting_ended():
    check("Ctrl+Z back to before painting ends painting", not painting()
          and not mod("blender.ops_panels")._RUNNING[0])
    return 0.2


for _i in range(len(FORWARD)):
    STEPS.extend(_redo_step(_i))


@step
def s_after_redo():
    check("after Ctrl+Shift+Z the panel does not say 'painting' (nothing paints)", not painting())
    with override():
        res = bpy.ops.fresing.paint_faces("INVOKE_DEFAULT")
    check("'Paint faces' starts again", res == {"RUNNING_MODAL"} and painting(), res)
    bpy.context.scene.fresing.face_only_copy = True     # the owner ticked "Only this copy" too
    return 0.5


@step
def s_click_copy():
    click(*top_of("BRACKET", 1))
    return 0.7


@step
def s_enter():
    SNAP["copy"] = looks()
    check("Only this copy: one copy painted", SNAP["copy"] != SNAP["p3"])
    key("RET")
    return 0.7


@step
def s_undo_after_enter():
    check("Enter ends painting", not painting())
    key("Z", ctrl=True)
    return 0.8


@step
def s_redo_after_enter():
    check("Ctrl+Z after Enter takes the last click back", looks() == SNAP["p3"])
    key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_last():
    check("Ctrl+Shift+Z brings it again", looks() == SNAP["copy"])
    check("Blender is still running", True)
    return 0.2


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_n = [0]
_w = [0.0]


def driver():
    if _n[0] >= len(STEPS):
        return None
    fn = STEPS[_n[0]]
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
            _n[0] += 1
            _w[0] = 0.0
        win, area, region = ui()                         # events keep the import's timer going
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7,
                           y=region.y + 300)
        return 1.0
    _w[0] = 0.0
    _n[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
