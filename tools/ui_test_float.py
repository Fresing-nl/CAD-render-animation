"""Real-app test, task 0840b: Let it float – by right-click on a part and on a prop, its panel, Build, undo.

The invented float model (``tests/data/test_float.step``) on the open sea, simulated events and the app's own window:
1. A right-click on the buoy opens the Fresing menu with **Let it float**; pressed, the buoy lies in the water.
2. A right-click on a container (a prop for scale) names it and offers the same.
3. A click on the buoy where its wet band lies over it picks the buoy, not the band.
4. Weight typed, the sea made rougher, Build & play, Stop, the container deleted – then Ctrl+Z all the way back and redo all
   the way forward, twice: the app stands, and nothing points at something that is gone.
Pictures in <out>/ (the menu, the view, the panel).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/fl FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_float.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "key": "float",
    "checks": 11,
    "run": "app",
    "about": ("Real app: Let it float – the right-click menu on a part and on a prop, a click through the wet band, Build and "
              "Stop, a floating thing deleted, Ctrl+Z all the way back and redo all the way, twice (ui_test_float.py)"),
}

import importlib
import math
import os
import shutil
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_float"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_float.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_float.log"), "w")
RESULTS, S, STEPS = [], {}, []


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


def ev(t, v, x, y, **kw):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **kw)


def tap(t, xy, **kw):
    ev(t, "PRESS", *xy, **kw)
    ev(t, "RELEASE", *xy, **kw)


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
    whole = shot_root("whole_" + name)
    _win, area, _region = view()
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    top = screen_h - (win.y + area.y + area.height)
    subprocess.run(["convert", whole, "-crop", f"{area.width}x{area.height}+{win.x + area.x}+{top}", "+repage",
                    os.path.join(OUT, name)], check=False)


def shot_menu(name):
    whole = shot_root("whole_" + name)
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    x, y = win.x + S["xy"][0], screen_h - (win.y + S["xy"][1])
    subprocess.run(["convert", whole, "-crop", f"640x700+{max(0, x - 460)}+{max(0, y - 300)}", "+repage",
                    os.path.join(OUT, name)], check=False)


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
        for fz in (0.9, 0.7, 0.5, 0.3):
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


def menu_texts():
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
    except Exception as exc:  # noqa: BLE001
        log("menu recorder:", repr(exc))
    return rec.texts


def F():
    return mod("blender.floaters")


def items():
    return {it.name: it for it in scene().fresing.floating.items}


def dangling():
    """Pointers of the project's objects and collections that are not in the project's lists."""
    obs = {o.as_pointer() for o in bpy.data.objects}
    mes, mats = {m.as_pointer() for m in bpy.data.meshes}, {m.as_pointer() for m in bpy.data.materials}
    bad = []
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.data is None or o.data.as_pointer() not in mes):
            bad.append(f"{o.name}: its mesh")
        if o.parent is not None and o.parent.as_pointer() not in obs:
            bad.append(f"{o.name}: its parent")
        for c in o.constraints:
            t = getattr(c, "target", None)
            if t is not None and t.as_pointer() not in obs:
                bad.append(f"{o.name}: {c.name}")
        for sl in o.material_slots:
            if sl.material is not None and sl.material.as_pointer() not in mats:
                bad.append(f"{o.name}: a material")
    for col in bpy.data.collections:
        bad += [f"{col.name}: an object" for o in col.objects if o.as_pointer() not in obs]
    return bad


def push(text):
    with override():
        bpy.ops.ed.undo_push(message=text)


@step
def s_set_up():
    ops_import = mod("blender.ops_import")
    cache = os.path.join(OUT, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    ops_import.use_cache_root(cache)
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, area, _region = view()
    tap("ESC", (area.x + 30, area.y + 30))           # the splash swallows keys
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    if scene().fresing.model_count < 1 and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    X = mod("blender.float_example")
    X.looks(scene())
    X.sea(scene(), 3.0, X.PILE)
    with override():
        S["box"] = mod("blender.surroundings").add_prop(scene(), "CONTAINER").name
    from mathutils import Euler, Vector
    bpy.data.objects[S["box"]].location = (-3.0, 12.0, 0.0)
    push("Ready")
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((math.radians(72), 0.0, math.radians(20))).to_quaternion()
    rv3d.view_location = Vector((-0.5, 4.0, 0.8))
    rv3d.view_distance = 26.0
    area.spaces.active.shading.type = "SOLID"
    area.spaces.active.shading.color_type = "MATERIAL"
    redraw()
    return 1.5


@step
def s_focus():
    _win, _area, region = view()                  # the first click into a region only focuses it (CLAUDE.md 8)
    xy = (region.x + region.width // 2, region.y + region.height - 6)
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("LEFTMOUSE", xy)
    return 0.6


def right_click(ob):
    S["xy"] = spot_of(ob)
    S["drawn"] = mod("blender.context_menu").DRAWN[0]
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("RIGHTMOUSE", S["xy"])


@step
def s_right_click():
    right_click(mod("blender.float_example").named(scene(), "BUOY HULL"))
    return 0.8


@step
def s_menu():
    cm = mod("blender.context_menu")
    texts = menu_texts()
    check("a right-click on the buoy opens the menu with Let it float", cm.DRAWN[0] > S["drawn"] and "Let it float" in texts,
          str(texts))
    shot_menu("menu_let_it_float.png")
    tap("ESC", S["xy"])
    return 0.8


@step
def s_float():
    with override():
        bpy.ops.fresing.float_add("EXEC_DEFAULT", True)
    it = list(items().values())
    check("... pressed, what the right-click picked lies in the water", len(it) == 1 and it[0].name.startswith("BUOY")
          and F().words(scene(), it[0])[0].startswith("Lies"), str([(i.name, F().words(scene(), i)) for i in it]))
    return 0.8


@step
def s_click_band():
    hover = mod("blender.hover")
    fw = mod("blender.float_wet")
    it = next(iter(items().values()))
    band = fw.of(F().body_empty(it)).get("band")
    check("... with its foam and its wet band", band is not None and "ring" in fw.of(F().body_empty(it)))
    hull = mod("blender.float_example").named(scene(), "BUOY HULL")
    from mathutils import Vector
    _win, _area, region = view()
    dg = bpy.context.evaluated_depsgraph_get()
    eye = region.data.view_matrix.inverted().translation
    side = (eye - hull.matrix_world.translation) * Vector((1, 1, 0))
    raw = got = None
    for k in range(40):                               # the ray that meets the band first
        p = hull.matrix_world.translation + side.normalized() * 1.0 + Vector((0, 0, 0.45 - 0.01 * k))
        raw = scene().ray_cast(dg, eye, (p - eye).normalized())
        got = hover.ray(scene(), dg, eye, (p - eye).normalized())
        if raw[0] and raw[4].get("fr_float") == "band":
            break
    check("a ray at the buoy goes through the wet band to the buoy", raw[0] and raw[4].get("fr_float") == "band"
          and got[0] and got[4].name.startswith("BUOY"), f"{raw[4] and raw[4].name} -> {got[4] and got[4].name}")
    return 0.3


@step
def s_prop():
    right_click(bpy.data.objects[S["box"]])
    return 0.8


@step
def s_prop_menu():
    texts = menu_texts()
    check("a right-click on a prop names it and offers Let it float", S["box"] in texts and "Let it float" in texts
          and mod("blender.context_menu").HIT["prop"] == S["box"], str(texts))
    shot_menu("menu_prop.png")
    tap("ESC", S["xy"])
    return 0.8


@step
def s_prop_float():
    with override():
        bpy.ops.fresing.float_add("EXEC_DEFAULT", True)
    check("... pressed, the container floats too", len(items()) == 2, str(list(items())))
    mod("blender.panels").open_to("FRESING_PT_floaters")
    redraw()
    return 1.5


@step
def s_settings():
    shot_root("panel.png")
    shot_view("view.png")
    it = next(i for i in items().values() if i.obj.name == S["box"])
    it.weight_mode, it.weight = "TYPED", 20000.0
    push("Weight")
    X = mod("blender.float_example")
    X.sea(scene(), 5.0, X.PILE)
    push("Sea")
    return 1.0


@step
def s_build():
    s = scene().fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = "Film", 2.0, "25"
    s.animations_index = len(s.animations) - 1
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.camera = "CAMERA", 0.0, 0.04, mod("blender.float_example").camera(scene(), "Cam")
    push("Film")
    with override():
        bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    S["t"] = time.time()
    return 1.0


@step
def s_built():
    if not scene().fresing.anim_baked and time.time() - S["t"] < 60:
        wiggle()
        return "again"
    check("Build & play keys both", F().cost(scene()).get("things") == 2, F().cost_words(scene()))
    if win0().screen.is_animation_playing:
        with override():
            bpy.ops.screen.animation_cancel(restore_frame=False)
    with override():
        bpy.ops.fresing.anim_clear("EXEC_DEFAULT", True)
    check("Stop: nothing keyed, both still in the water", not scene().fresing.anim_baked and len(items()) == 2)
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    box = bpy.data.objects[S["box"]]
    wet = mod("blender.float_wet").of(F().body_empty(F().item_of(scene(), box)))
    S["wet"] = {o.name for o in wet.values()}
    box.select_set(True)
    with override():
        bpy.context.view_layer.objects.active = box
        bpy.ops.object.delete("EXEC_DEFAULT", True)
        bpy.context.view_layer.update()
    S["deleted"] = time.monotonic()
    return 1.0


@step
def s_deleted():
    # The window can run this timer before the deferred visibility update.
    if bpy.app.timers.is_registered(F()._resync) and time.monotonic() - S["deleted"] < 5:
        return "again"
    rings = [o for o in bpy.data.objects if o.get("fr_float_gone")]
    hidden = {o.name for o in rings}
    check("the container deleted: its foam goes too", S["box"] not in scene().objects and
          len(hidden) == 2 and hidden == S["wet"] and all(o.hide_render and o.hide_viewport for o in rings),
          f"expected {S['wet']}, got {[(o.name, o.hide_render, o.hide_viewport) for o in rings]}")
    S["n"], S["round"], S["bad"], S["way"] = 0, 0, [], "undo"
    return 0.3


@step
def s_undo_redo():
    """One step per turn, the live updates in between; back to "Ready", forward to the end, twice."""
    with override():
        op = bpy.ops.ed.undo if S["way"] == "undo" else bpy.ops.ed.redo
        ok = S["n"] < 9 and op.poll()
        if ok:
            op()
            S["n"] += 1
            wiggle()
            bpy.context.view_layer.update()
            S["bad"] += dangling()
    if ok:
        return "again"
    log(S["way"], S["n"], "steps;", len(items()), "things")
    if S["way"] == "undo":
        S["back"] = S.get("back", []) + [len(items())]
    else:
        S["round"] += 1
    if S["round"] >= 2:
        check("undo and redo all the way, twice: nothing points at something gone", not S["bad"], str(S["bad"][:5]))
        check("... undone, fewer things float; redone, the set-up is back", max(S["back"]) < 2 and len(items()) >= 1,
              f"{S['back']} {list(items())}")
        bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
        return 0.5
    S["way"], S["n"] = ("redo" if S["way"] == "undo" else "undo"), 0
    return "again"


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
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.6
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
