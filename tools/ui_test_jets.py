"""Real-app test, task 0898c: Sprays water – by right-click on a part, the dot dragged in the view, Build, undo.

The invented water truck (``tests/data/test_jets.step``), simulated events and the app's own window:
1. A right-click on the hand nozzle opens the Fresing menu with **Sprays water…**; pressed, the menu of kinds; a kind picked,
   the water runs.
2. The dot where the water lands is dragged with the mouse: the water lands there; Ctrl+Z takes that back alone.
3. A click through the water picks the part behind it, not the water.
4. The monitor sprays, a film with Turn on / Turn off, Build & play, Stop, the nozzle removed – then Ctrl+Z all the way back and
   redo all the way forward, twice: the app stands, and nothing points at something that is gone.
Pictures in <out>/ (the menu, the view, the panel).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/jt FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_jets.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "secs": 233,  # Provisional until the first desktop run, based on clickpick + pickundo.
    "key": "jets",
    "checks": 10,
    "run": "app",
    "about": ("Real app: Sprays water – the right-click menu, the kind picked, the dot where the water lands dragged with the "
              "mouse, a click through the water, Build and Stop, Ctrl+Z all the way back and redo all the way, twice "
              "(ui_test_jets.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_jets"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_jets.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_jets.log"), "w")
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


def J():
    return mod("blender.jets")


def items():
    return list(scene().fresing.jets.items)


def X(name):
    return mod("blender.jets_example").named(scene(), name)


def pixel(p):
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _win, _area, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def dot():
    """The dot of the nozzle whose line shows."""
    dv = mod("blender.drive_view")
    with override():
        lines = [ln for src in dv.SOURCES for ln in src.shown(bpy.context) if ln.key.startswith("jet:")]
    return lines[0].dots[0] if lines else None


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
    mod("blender.jets_example").looks(scene())
    push("Ready")
    from mathutils import Euler, Vector
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((math.radians(62), 0.0, math.radians(8))).to_quaternion()
    rv3d.view_location = Vector((21.0, -6.0, 0.0))
    rv3d.view_distance = 46.0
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


def right_click(ob):
    S["xy"] = spot_of(ob)
    S["drawn"] = mod("blender.context_menu").DRAWN[0]
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("RIGHTMOUSE", S["xy"])


@step
def s_right_click():
    _win, _area, region = view()
    S["dist"] = region.data.view_distance
    region.data.view_location, region.data.view_distance = X("HAND NOZZLE").matrix_world.translation.copy(), 5.0
    from mathutils import Vector
    region.data.view_location = Vector((6.0, -9.0, 1.0))
    redraw()
    return 1.0


@step
def s_right_click_2():
    right_click(X("HAND NOZZLE"))
    return 0.8


@step
def s_menu():
    cm = mod("blender.context_menu")
    texts = menu_texts()
    check("a right-click on the hand nozzle opens the menu with Sprays water", cm.DRAWN[0] > S["drawn"] and "Sprays water\u2026" in texts,
          str(texts))
    shot_menu("menu_sprays_water.png")
    tap("ESC", S["xy"])
    return 0.8


@step
def s_kind():
    with override():
        bpy.ops.fresing.jet_add("INVOKE_DEFAULT", True, here=True, part=X("HAND NOZZLE").name)
    return 1.0


@step
def s_kind_shown():
    shot_menu("menu_kinds.png")
    check("... pressed, it asks for the kind and adds nothing yet", not items())
    tap("ESC", S["xy"])
    return 0.6


@step
def s_add():
    with override():
        bpy.ops.fresing.jet_add("EXEC_DEFAULT", True, kind="HOSE", here=False, part=X("HAND NOZZLE").name)
    it = items()
    check("a kind picked, the water runs", len(it) == 1 and "comes down" in J().words(scene(), it[0]) and len(J()._drawn(scene())) >= 3,
          str([J().words(scene(), i) for i in it]))
    mod("blender.panels").open_to("FRESING_PT_jets")
    from mathutils import Vector
    _win, _area, region = view()
    region.data.view_location, region.data.view_distance = Vector((21.0, -6.0, 0.0)), 46.0
    redraw()
    return 1.5


@step
def s_dot():
    shot_view("view_hose.png")
    shot_root("panel.png")
    d = dot()
    check("its line in the view ends in a dot where the water lands", d is not None and d.at[2] < 0.5, str(d and (d.at, d.label)))
    S["was"] = (items()[0].turn, items()[0].rise)
    S["from"], S["to"] = pixel(d.at), pixel((20.0, -2.0, 0.0))
    ev("MOUSEMOVE", "NOTHING", *S["from"])
    return 0.6


@step
def s_press():
    ev("MOUSEMOVE", "NOTHING", S["from"][0] + 1, S["from"][1])
    ev("LEFTMOUSE", "PRESS", *S["from"])
    return 0.4


@step
def s_drag():
    n = S["k"] = S.get("k", 0) + 1
    f = min(n / 6.0, 1.0)
    ev("MOUSEMOVE", "NOTHING", *(S["from"][i] + (S["to"][i] - S["from"][i]) * f for i in (0, 1)))
    return "again" if n < 7 else 0.5


@step
def s_release():
    shot_view("view_drag.png")
    ev("LEFTMOUSE", "RELEASE", *S["to"])
    return 1.2


@step
def s_dragged():
    got = J().lands(scene(), items()[0])
    off = math.hypot(got[1][0] - 20.0, got[1][1] + 2.0) if got else 99.0
    check("the dot dragged: the water lands under the mouse", off < 1.5, f"{off:.2f} m off, {items()[0].turn:.1f} / {items()[0].rise:.1f}")
    with override():
        bpy.ops.ed.undo()
    now = (items()[0].turn, items()[0].rise)
    check("Ctrl+Z takes back the drag alone", len(items()) == 1 and all(abs(a - b) < 0.01 for a, b in zip(now, S["was"])), f"{S['was']} {now}")
    with override():
        bpy.ops.ed.redo()
    return 1.0


@step
def s_through():
    hover = mod("blender.hover")
    from mathutils import Vector
    _win, _area, region = view()
    dg = bpy.context.evaluated_depsgraph_get()
    it = items()[0]
    raw = got = None
    eye = region.data.view_matrix.inverted().translation
    run = J().run_of(bpy.context.scene, it.key)
    for p in run.paths.P[0, 0, 4:40:2]:
        d = (Vector([float(q) for q in p]) - eye).normalized()
        for dz in (-0.004, 0.0, 0.004, 0.008):
            d2 = (d + Vector((0, 0, dz))).normalized()
            raw = scene().ray_cast(dg, eye, d2)
            if raw[0] and raw[4].get("fr_jet_draw"):
                got = hover.ray(scene(), dg, eye, d2)
                break
        if got is not None:
            break
    check("a ray at the water goes through it", got is not None and (not got[0] or not got[4].get("fr_jet_draw")),
          f"{raw and raw[4] and raw[4].name} -> {got and got[4] and got[4].name}")
    return 0.3


@step
def s_film():
    s = scene().fresing
    with override():
        bpy.ops.fresing.jet_add("EXEC_DEFAULT", True, kind="MONITOR", part=X("MONITOR BARREL").name)
    it = items()[-1]
    it.rise, it.on = 25.0, False
    push("Monitor")
    a = s.animations.add()
    a.name, a.tail, a.fps = "Film", 1.0, "25"
    s.animations_index = len(s.animations) - 1
    for do, at in (("ON", 0.2), ("OFF", 2.0)):
        b = a.blocks.add()
        b.kind, b.start, b.duration, b.jet, b.jet_do = "JET", at, 0.1, it.key, do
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
    if win0().screen.is_animation_playing:
        with override():
            bpy.ops.screen.animation_cancel(restore_frame=False)
    ex = mod("blender.jets_example")
    key = items()[-1].key
    seen = {}
    for f in (3, 50):
        scene().frame_set(f)
        seen[f] = ex.seen(scene(), key)["lumps"]
    check("Build & play: shut at the start, spraying at 2 s", J().built(scene()) and seen[3] == 0 and seen[50] > 300, str(seen))
    shot_view("view_film.png")
    with override():
        bpy.ops.fresing.anim_clear("EXEC_DEFAULT", True)
    check("Stop takes the film of the water off", not J().built(scene()) and len(items()) == 2)
    with override():
        bpy.ops.fresing.jet_remove("EXEC_DEFAULT", True)
    S["n"], S["round"], S["bad"], S["way"] = 0, 0, [], "undo"
    return 1.0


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
    log(S["way"], S["n"], "steps;", len(items()), "nozzles")
    if S["way"] == "undo":
        S["back"] = S.get("back", []) + [len(items())]
    else:
        S["round"] += 1
    if S["round"] >= 2:
        check("undo and redo all the way, twice: nothing points at something gone, one nozzle left",
              not S["bad"] and max(S["back"]) < 2 and len(items()) == 1, f"{S['bad'][:5]} {S['back']} {len(items())}")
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
