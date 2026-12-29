"""Real-app test, task 0875b: Hide and Show while the slow half waits for a resting mouse (``blender/hide_later.py``).

On the test crane (draft), with buttons, keys and simulated clicks in the real app:

* Hide selected: the part is out of the picture, the project's data is whole, Blender's new order of work waits;
* while the mouse keeps moving it keeps waiting; once the mouse rests it is made, by itself, once;
* in the moment between: a click picks what stands behind the hidden part; Ctrl+Z brings the part back and
  Ctrl+Shift+Z hides it again; a save holds the whole hide; Show all needs no new order; a click picker holds it off;
  the film starts to play: it is made at once;
* after each, the picture is what a new order of work gives (the objects drawn are compared before and after one).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/hl xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_hide_later.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "hidelater",
    "checks": 22,
    "run": "app",
    "about": ("Real app: Hide and Show while the slow half waits for a resting mouse – a click, Ctrl+Z and redo, a save, "
              "Show all, a click picker and the film in the moment between, each compared with a new order of work "
              "(ui_test_hide_later.py)"),
}

import importlib
import math
import os
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_hide_later"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_hide_later.log"), "w")
RESULTS = []
S = {}
STEPS = []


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


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def scene():
    return bpy.context.scene


def ob(name):
    return bpy.data.objects.get(name)


def ev(t, v, x, y, **mods):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y):
    S["mouse"] = (x, y)
    ev("MOUSEMOVE", "NOTHING", x, y)


def click(x, y, **mods):
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(k, **mods):
    x, y = S.get("mouse", (win0().width // 2, win0().height // 2))
    ev(k, "PRESS", x, y, **mods)
    ev(k, "RELEASE", x, y, **mods)


def esc():
    key("ESC")


def at(p):
    _win, _area, region = view()
    xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + xy.x), int(region.y + xy.y)


def active():
    a = bpy.context.view_layer.objects.active
    return a.name if a is not None else None


def later():
    return mod("blender.hide_later")


def drawn():
    """What Blender draws now, as its evaluated scene has it."""
    dg = bpy.context.evaluated_depsgraph_get()
    return sorted(i.object.name for i in dg.object_instances if i.show_self)


def as_a_new_order(name):
    """The picture and the parts' switches are what they are after Blender made a new order of work."""
    before = drawn()
    seen = {o.name for o in scene().objects if o.visible_get()}
    later().finish()
    mod("blender.logic")._nudge(scene().objects[0])
    after = drawn()
    check(name, before == after and seen == {o.name for o in scene().objects if o.visible_get()},
          str(sorted(set(before) ^ set(after)))[:200])


def hidden(name):
    o = ob(name)
    return o.hide_get(), o.hide_viewport, o.hide_render


def hide(name):
    bpy.ops.object.select_all(action="DESELECT")
    ob(name).select_set(True)
    bpy.context.view_layer.objects.active = ob(name)
    bpy.ops.fresing.hide_selected("EXEC_DEFAULT", True)


def wiggle(n):
    x, y = S["empty"]
    move(x + n % 7, y + n % 3)


# ---------------------------------------------------------------------------------------------------------------------

@step
def s_splash():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap      # put back at the end: Blender saves
    bpy.context.preferences.system.use_region_overlap = False             # changed preferences when it closes
    esc()
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    return 1.0


@step
def s_view():
    if ui_wait.more("the test crane", lambda: scene().fresing.model_count > 0, end=120):
        return "again"
    check("the test crane is imported", scene().fresing.model_count > 0)
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector((2.6, 1.4, 1.3))
    rv3d.view_rotation = Euler((math.radians(66), 0.0, math.radians(28))).to_quaternion()
    rv3d.view_distance = 9.0
    area.spaces.active.shading.type = "SOLID"
    S["empty"] = (region.x + 60, region.y + region.height - 60)
    area.tag_redraw()
    S["row"] = mod("blender.pick").row_id()
    mod("blender.pick").set_row("PART", create=True)
    return 1.0


@step
def s_focus():
    _win, _area, region = view()                # the first click into a region only focuses it
    click(region.x + region.width // 2, region.y + region.height - 6)
    return 0.6


@step
def s_find():
    """A pixel where one part stands in front of another."""
    hover = mod("blender.hover")
    _win, _area, region = view()
    dg = bpy.context.evaluated_depsgraph_get()
    best = None
    for y in range(region.y + 40, region.y + region.height - 80, 12):
        for x in range(region.x + 60, region.x + region.width - 60, 12):
            co = (x - region.x, y - region.y)
            o = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
            d = view3d_utils.region_2d_to_vector_3d(region, region.data, co).normalized()
            row = []
            for _ in range(12):
                hit, idx, loc, _nrm = hover.cast(scene(), dg, o, d)
                if hit is None or loc is None:
                    break
                if idx >= 0 and hit.name not in row:
                    row.append(hit.name)
                o = Vector(loc) + d * 1e-4
            if len(row) >= 2 and row[0] not in ("BASE",) and row[1] != row[0]:
                best = best or ((x, y), row)
    S["at"], row = best
    S["front"], S["behind"] = row[0], row[1]
    log("the spot:", S["at"], row)
    bpy.ops.ed.undo_push(message="Ready")
    click(*S["at"])
    return 0.6


@step
def s_hide():
    if ui_wait.more("the click picks the front part", lambda: active() == S["front"]):
        return "again"
    check("the click picks the front part", active() == S["front"], str(active()))
    S["made"] = later().STATS["made"]
    bpy.ops.fresing.hide_selected("EXEC_DEFAULT", True)
    check("Hide selected: the eye, the view and the render at once", hidden(S["front"]) == (True, True, True),
          str(hidden(S["front"])))
    check("... Blender's new order of work waits", later().waiting())
    S["k"] = 0
    return 0.1


@step
def s_moving():
    S["k"] += 1
    wiggle(S["k"])
    if S["k"] < 25:
        return "quick"
    check("while the mouse moves (2.5 s) it keeps waiting", later().waiting() and later().STATS["made"] == S["made"])
    click(*S["at"])
    return 0.3


@step
def s_click_between():
    if ui_wait.more("the click between picks what stands behind", lambda: active() == S["behind"]):
        return "again"
    check("a click in between picks what stands behind", active() == S["behind"], f"{active()} / {S['behind']}")
    return 0.0


@step
def s_rest():
    if ui_wait.more("the slow half once the mouse rests", lambda: not later().waiting()):
        return "again"
    check("the mouse rests: the new order is made by itself, once", later().STATS["made"] == S["made"] + 1,
          str(later().STATS))
    as_a_new_order("... and nothing of the picture changed with it")
    bpy.ops.fresing.show_all("EXEC_DEFAULT", True)
    check("Show all after it: the part is back", hidden(S["front"]) == (False, False, False))
    return 0.5


@step
def s_undo():
    bpy.ops.ed.undo_push(message="Ready again")
    hide(S["front"])
    S["was"] = later().waiting()
    key("Z", ctrl=True)
    return 0.2


@step
def s_undone():
    if ui_wait.more("Ctrl+Z in between", lambda: hidden(S["front"]) == (False, False, False)):
        return "again"
    check("Ctrl+Z in between: the part is back", S["was"] and hidden(S["front"]) == (False, False, False),
          str(hidden(S["front"])))
    check("... and drawn", S["front"] in drawn())
    as_a_new_order("... as after a new order of work")
    key("Z", ctrl=True, shift=True)
    return 0.2


@step
def s_redone():
    if ui_wait.more("redo", lambda: hidden(S["front"]) == (True, True, True)):
        return "again"
    check("Ctrl+Shift+Z: hidden again", hidden(S["front"]) == (True, True, True) and S["front"] not in drawn())
    as_a_new_order("... as after a new order of work (redo)")
    bpy.ops.fresing.show_all("EXEC_DEFAULT", True)
    return 0.5


@step
def s_save():
    hide(S["front"])
    path = os.path.join(OUT, "between.blend")
    was = later().waiting()
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.objects = [S["front"]]
    o = dst.objects[0]
    check("a save in between holds the whole hide", was and o.hide_viewport and o.hide_render)
    bpy.data.libraries.remove(o.library)
    return 0.3


@step
def s_show_silent():
    bpy.ops.fresing.show_all("EXEC_DEFAULT", True)
    bpy.context.view_layer.update()
    n = later().STATS["silent"]
    hide(S["front"])
    bpy.context.view_layer.update()
    bpy.ops.fresing.show_all("EXEC_DEFAULT", True)
    check("Show all right after a Hide needs no new order of work", later().STATS["silent"] == n + 1
          and not later().waiting(), str(later().STATS))
    check("... and the part is drawn", S["front"] in drawn())
    as_a_new_order("... as after a new order of work (Show all)")
    return 0.3


@step
def s_picker():
    hide(S["front"])
    with override():
        bpy.ops.fresing.callout_add("INVOKE_DEFAULT")
    S["modal"] = [o.bl_idname for o in win0().modal_operators]
    S["t"] = time.monotonic()
    return 2.5


@step
def s_picked():
    check("a click picker holds it off", bool(S["modal"]) and later().waiting(), str(S["modal"]))
    esc()
    return 0.3


@step
def s_picker_over():
    if ui_wait.more("the slow half after the picker", lambda: not later().waiting()):
        return "again"
    check("... and once it is over and the mouse rests, it is made", not later().waiting())
    bpy.ops.fresing.show_all("EXEC_DEFAULT", True)
    return 0.3


@step
def s_play():
    hide(S["front"])
    was = later().waiting()
    with override():
        bpy.ops.screen.animation_play()
    check("the film starts: made at once", was and not later().waiting())
    return 0.5


@step
def s_stop():
    with override():
        if win0().screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
    as_a_new_order("... the picture is right")
    bpy.ops.fresing.show_all("EXEC_DEFAULT", True)
    return 0.3


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    mod("blender.pick").set_row(S.get("row", "L1"), create=True)     # kept per user: the next test in the job picks by it
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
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
    if r in ("again", "quick"):
        return ui_wait.AGAIN
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
