"""Real-app test, task 0760: split a STEP part into its bodies – both ways in, the way back, the model update.

On the invented supplier's unit (``tests/data/test_bodies_a.step``: ONE part "SUPPLIER UNIT" of 11 bodies and a loose
fin, placed twice on a frame), simulated events and the app's own windows:
1. Import STEP… with the Import settings window: the tick "Split parts of several bodies into parts of their own" is
   off at first and counts the parts; ticked, Continue: both copies come in as sub-assemblies of 12 parts each.
2. A right-click on a body opens the Fresing menu with **One part again…**; its window lists what is lost first;
   Return: the unit is one part again.
3. A right-click on the part offers **Split into its bodies…**; its window says how many parts; Return: split again.
4. A joint on the ARM body, then the model update to revision B (a bolt less, a GUARD and a bracket more): the same
   bodies found again, the joint stays on the ARM.
5. The part's row in 2 Structure shows the button. Pictures in <out>/.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/sb FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_split_bodies.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "key": "splitbodies",
    "checks": 14,
    "run": "app",
    "about": ("Real app: a supplier's part of several bodies split at the import (the tick in the Import settings) and "
              "by the right-click Split into its bodies…, One part again…, the windows that say what happens first, "
              "the model update finding the same bodies with a joint kept (ui_test_split_bodies.py)"),
}

import importlib
import os
import shutil
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_split_bodies"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL_A = os.path.join(DATA, "test_bodies_a.step")
MODEL_B = os.path.join(DATA, "test_bodies_b.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_split_bodies.log"), "w")
RESULTS, S, STEPS = [], {}, []
SETTINGS = "fresing.import_settings"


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


def scene():
    return bpy.context.scene


def step(fn):
    STEPS.append(fn)
    return fn


def ev(t, v, x, y):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y))


def tap(t, xy):
    ev(t, "PRESS", *xy)
    ev(t, "RELEASE", *xy)


def wiggle():
    _win, _area, region = view()
    ev("MOUSEMOVE", "NOTHING", region.x + 300 + int(time.time()) % 7, region.y + 300)


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


def shot_root(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def shot_view(name):
    """The main 3D view cut out of a root screenshot."""
    whole = shot_root("whole_" + name)
    _win, area, _region = view()
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    top = screen_h - (win.y + area.y + area.height)
    subprocess.run(["convert", whole, "-crop", f"{area.width}x{area.height}+{win.x + area.x}+{top}", "+repage",
                    os.path.join(OUT, name)], check=False)


def shot_menu(name):
    """The right-clicked spot and its menu cut out of a root screenshot."""
    whole = shot_root("whole_" + name)
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    x, y = win.x + S["xy"][0], screen_h - (win.y + S["xy"][1])
    subprocess.run(["convert", whole, "-crop", f"640x640+{max(0, x - 460)}+{max(0, y - 300)}", "+repage",
                    os.path.join(OUT, name)], check=False)


def shot_window(name, win):
    whole = shot_root("whole_" + name)
    form_shots.crop(whole, win, os.path.join(OUT, name))


def one_window(op_id):
    wins = mod("blender.form_window").windows(op_id)
    return wins[0] if len(wins) == 1 and form_shots.ready(wins[0]) else None


def parts(name):
    build = mod("blender.build")
    return [o for o in build.iter_parts(scene()) if o.get(build.PROP_NAME) == name]


def splits():
    bodies = mod("blender.bodies")
    return [o for o in scene().objects if bodies.is_split(o)]


def spot_of(ob):
    """A pixel of the view that shows ``ob`` itself (a ray through it hits it first)."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _win, _area, region = view()
    box = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector([min(p[i] for p in box) for i in range(3)])
    hi = Vector([max(p[i] for p in box) for i in range(3)])
    dg = bpy.context.evaluated_depsgraph_get()
    for fx in (0.5, 0.3, 0.7, 0.15, 0.85):
        for fz in (0.5, 0.3, 0.7, 0.15, 0.85):
            p = Vector((lo.x + (hi.x - lo.x) * fx, (lo.y + hi.y) / 2, lo.z + (hi.z - lo.z) * fz))
            co = view3d_utils.location_3d_to_region_2d(region, region.data, p)
            if co is None:
                continue
            org = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
            d = view3d_utils.region_2d_to_vector_3d(region, region.data, co)
            hit, _p, _n, _i, what, _m = scene().ray_cast(dg, org, d)
            if hit and what == ob:
                return int(region.x + co.x), int(region.y + co.y)
    raise RuntimeError(f"no pixel of the view shows {ob.name}")


def right_click(ob):
    xy = spot_of(ob)
    S["xy"] = xy
    S["drawn"] = mod("blender.context_menu").DRAWN[0]
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("RIGHTMOUSE", xy)


def menu_texts():
    """The entries the Fresing right-click menu would show now (its own draw on a recording layout)."""
    cm = mod("blender.context_menu")

    class Rec:
        def __init__(self):
            self.texts = []
            self.operator_context = "EXEC_REGION_WIN"

        def operator(self, _op, text="", **_k):
            self.texts.append(text)

            class P:
                pass
            return P()

        def separator(self, **_k):
            pass

        def label(self, text="", **_k):
            self.texts.append(text)

        def menu(self, *_a, text="", **_k):
            self.texts.append(text)

        def __getattr__(self, _n):
            return lambda *a, **k: self
    rec = Rec()
    try:
        with override():
            cm._draw(type("Menu", (), {"layout": rec})(), bpy.context)
    except Exception as exc:                       # (a layout call the recorder does not know: note it)
        log("menu recorder:", repr(exc))
    return rec.texts


@step
def s_set_up():
    ops_import = mod("blender.ops_import")
    cache = os.path.join(OUT, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    ops_import.use_cache_root(cache)
    folder = os.path.join(OUT, "supplier é")
    os.makedirs(folder, exist_ok=True)
    S["a"], S["b"] = os.path.join(folder, "unit rev A.step"), os.path.join(folder, "unit rev B.step")
    shutil.copy(MODEL_A, S["a"])
    shutil.copy(MODEL_B, S["b"])
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, area, _region = view()
    tap("ESC", (area.x + 30, area.y + 30))           # the splash swallows keys
    return 1.0


@step
def s_pick():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        res = bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=S["a"], ask=True, quality="draft")
    check("a picked file opens the Import settings", res == {"CANCELLED"}, str(res))
    S["t"] = time.time()
    return 1.0


@step
def s_settings():
    win = one_window(SETTINGS)
    if win is None and time.time() - S["t"] < 60:
        wiggle()
        return "again"
    fw = mod("blender.form_window").data(SETTINGS)
    IS = mod("blender.import_settings")
    check("the split tick is off at first", fw is not None and fw.split is False)
    line = IS.split_line(fw) if fw is not None else ""
    check("its line counts the part of several bodies", "2 parts" in line and "24 bodies" in line, line)
    fw.split = True
    redraw()
    S["win"] = win
    return 1.5


@step
def s_settings_shot():
    win = one_window(SETTINGS)
    if win is None:
        return "again"
    shot_window("window_import_split.png", win)
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 1.5


@step
def s_imported():
    if scene().fresing.model_count < 1 and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    bodies, logic = mod("blender.bodies"), mod("blender.logic")
    tree = logic.Tree(scene())
    sp = splits()
    n = sorted(len(bodies.body_parts(o, tree)) for o in sp)
    check("ticked at the import: both copies are sub-assemblies of 12 parts", n == [12, 12], str(n))
    bolts = parts("ISO 4017 - M10 x 30")
    check("... the bolts among the bodies are sorted as bolts", len(bolts) == 8 and all(
        "astener" in str(o.get(mod("blender.build").PROP_GROUP, "")) for o in bolts), str(len(bolts)))
    import math
    from mathutils import Euler, Vector
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector((0.3, 0.12, 0.2))
    rv3d.view_rotation = Euler((math.radians(62), 0.0, math.radians(32))).to_quaternion()
    rv3d.view_distance = 2.0
    area.spaces.active.shading.type = "SOLID"
    area.spaces.active.shading.color_type = "MATERIAL"
    redraw()
    return 1.5


@step
def s_focus():
    """The first click into the view only gives it focus (CLAUDE.md section 8): click its empty top edge first."""
    shot_view("view_split_at_import.png")
    _win, _area, region = view()
    xy = (region.x + region.width // 2, region.y + region.height - 6)
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("LEFTMOUSE", xy)
    return 0.6


@step
def s_menu_body():
    right_click(parts("ARM")[0])
    return 0.6                                    # (before a tooltip shows)


@step
def s_menu_body_seen():
    cm = mod("blender.context_menu")
    check("a right-click on a body opens the Fresing menu", cm.DRAWN[0] > S["drawn"], f"{cm.DRAWN[0]} {S['drawn']}")
    shot_menu("menu_body.png")
    texts = menu_texts()
    check("... with One part again…", "One part again…" in texts and "Split into its bodies…" not in texts, str(texts))
    tap("ESC", S["xy"])
    return 0.8


@step
def s_join():
    arm = parts("ARM")[0]
    with override():
        res = bpy.ops.fresing.one_part_again("INVOKE_DEFAULT", True, part=arm.name)
    log("One part again invoke:", res)
    S["t"] = time.time()
    return 1.5


@step
def s_join_window():
    win = one_window("fresing.one_part_again")
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("One part again… opens its window", win is not None)
    if win is None:
        return 0.5
    shot_window("window_one_part_again.png", win)
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 2.0


@step
def s_joined():
    if splits() and time.time() - S["t"] < 60:
        wiggle()
        return "again"
    units = parts("SUPPLIER UNIT")
    check("Return: the unit is one part again (both copies)", not splits() and len(units) == 2,
          f"{len(splits())} split, {len(units)} units")
    S["one"] = scene().fresing.last_message
    return 1.0


@step
def s_menu_part():
    right_click(parts("SUPPLIER UNIT")[0])
    return 0.6


@step
def s_menu_part_seen():
    shot_menu("menu_part.png")
    texts = menu_texts()
    check("a right-click on the part offers Split into its bodies…", "Split into its bodies…" in texts, str(texts))
    tap("ESC", S["xy"])
    return 0.8


@step
def s_split():
    unit = parts("SUPPLIER UNIT")[0]
    with override():
        res = bpy.ops.fresing.split_bodies("INVOKE_DEFAULT", True, part=unit.name)
    log("Split invoke:", res)
    S["t"] = time.time()
    return 1.5


@step
def s_split_window():
    win = one_window("fresing.split_bodies")
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("Split into its bodies… opens its window", win is not None)
    if win is None:
        return 0.5
    shot_window("window_split_bodies.png", win)
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 2.0


@step
def s_split_done():
    if len(splits()) < 2 and time.time() - S["t"] < 60:
        wiggle()
        return "again"
    bodies, logic = mod("blender.bodies"), mod("blender.logic")
    tree = logic.Tree(scene())
    n = sorted(len(bodies.body_parts(o, tree)) for o in splits())
    check("Return: split again, both copies", n == [12, 12], str(n))
    from mathutils import Vector
    arm = parts("ARM")[0]
    joints = mod("blender.joints")
    joints.create(scene(), "ROTATE", [arm], Vector((0.15, 0.08, 0.232)), Vector((0, 1, 0)), name="Arm lift")
    shot_view("view_split_again.png")
    root = mod("blender.build").model_roots(scene())[0]
    with override():
        res = bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=S["b"], quality="draft",
                                          update_root=root.name)
    log("update:", res, scene().fresing.last_message)
    S["t"] = time.time()
    return 1.5


@step
def s_updated():
    s = scene().fresing
    new = sorted(t.text for t in s.report_new)
    if not new and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    missing = sorted(t.text for t in s.report_missing)
    check("the update to revision B finds the same bodies (2 GUARD + 2 brackets new, 2 bolts missing)",
          new.count("GUARD") == 2 and len(new) == 4 and missing == ["ISO 4017 - M10 x 30"] * 2,
          f"new {new} missing {missing}")
    joints, build = mod("blender.joints"), mod("blender.build")
    j = s.joints.get("Arm lift")
    check("... the joint stays on the ARM", j is not None and joints.is_valid(j)
          and [o.get(build.PROP_NAME) for o in joints.members(j)] == ["ARM"])
    return 1.0


@step
def s_structure():
    arm = parts("ARM")[0]
    panels = mod("blender.panels")
    sp = splits()[0]
    with override():
        bpy.ops.object.select_all(action="DESELECT")
    unit_part = sp
    unit_part.select_set(True)
    bpy.context.view_layer.objects.active = unit_part
    panels.open_to("FRESING_PT_structure")
    _win, area, _region = view()
    for r in area.regions:
        if r.type == "UI":
            r.tag_redraw()
    S["arm"] = arm.name
    return 1.5


@step
def s_structure_shot():
    shot_root("side_panel_structure.png")
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    return 0.5


@step
def s_finish():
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
    if r == "again":
        return 0.6
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
