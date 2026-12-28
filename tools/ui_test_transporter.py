"""Real-app test, task 0889c: Heavy transporters – put one down, give it a load, the ready ways, Build, Stop, undo all the way, redo all the way.

An invented steel section on stands; every button pressed as in the panel, the live updates in between:
1. Put a transporter down, Add selected, Drive under + lift + drive away, a corner, How it goes, a bed height, Build & play, Stop, Remove.
2. Ctrl+Z all the way back and redo all the way, twice: the app stands, nothing points at something that is gone.
3. The panel and the Bed step's box draw (pictures in <out>/).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/tr FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_transporter.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "key": "transporter",
    "checks": 6,
    "run": "app",
    "about": ("Real app: Heavy transporters – put down, load, ready ways, Build and Stop, Ctrl+Z all the way back and redo all the "
              "way, twice (ui_test_transporter.py)"),
}

import importlib
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_transporter"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_transporter.log"), "w")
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


def dangling():
    """Pointers of the project's objects and collections that are not in the project's lists."""
    obs = {o.as_pointer() for o in bpy.data.objects}
    mes, mats = {m.as_pointer() for m in bpy.data.meshes}, {m.as_pointer() for m in bpy.data.materials}
    cols, bad = {c.as_pointer() for c in bpy.data.collections}, []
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
        for m in o.modifiers:                                   # what its Geometry Nodes read: shapes, the table
            if m.type == "NODES" and m.node_group is not None:
                for n in ("Table", "Shapes"):
                    q = next((i for i in m.node_group.interface.items_tree if i.name == n and i.in_out == "INPUT"), None)
                    v = getattr(m.properties.inputs, q.identifier).value if q is not None else None
                    if v is not None and v.as_pointer() not in obs | cols:
                        bad.append(f"{o.name}: {n}")
    for col in bpy.data.collections:
        bad += [f"{col.name}: an object" for o in col.objects if o.as_pointer() not in obs]
    return bad


def push(text):
    with override():
        bpy.ops.ed.undo_push(message=text)


def T():
    return mod("blender.transporter")


def items():
    return list(scene().fresing.transporters)


def press(op, **kw):
    """A button of the panel, with its undo step."""
    with override():
        cat, name = op.split(".")
        return getattr(getattr(bpy.ops, cat), name)("EXEC_DEFAULT", True, **kw)


def state():
    s = scene().fresing
    return (len(s.transporters), len(s.drives), sum(len(a.blocks) for a in s.animations), sum(1 for o in bpy.data.objects if "fr_transporter_table" in o))


@step
def s_set_up():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, area, _region = view()
    tap("ESC", (area.x + 30, area.y + 30))           # the splash swallows keys
    return 1.0


@step
def s_import():
    press("fresing.workspace_pick", name="All functions")
    press("fresing.import_step", filepath=MODEL, quality="draft")      # (4 Motion and 6 Animation show once a model is there)
    S["t"] = time.time()
    return 1.0


@step
def s_yard():
    if scene().fresing.model_count < 1 and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    from mathutils import Euler, Vector
    mod("blender.build").model_roots(scene())[0].location.y = 14.0
    X = mod("blender.transporter_example")
    S["load"] = X.section(scene(), 24.0, 0.0, 1.42).name
    X.stands(scene(), X._spots(24.0, 0.0), 1.42)
    scene().cursor.location = (0.0, 0.0, 0.0)
    _win, area, region = view()
    r = region.data
    r.view_perspective, r.view_rotation, r.view_location, r.view_distance = "PERSP", Euler((1.35, 0.0, 0.5)).to_quaternion(), Vector((2.0, 0.0, 1.0)), 34.0
    area.spaces.active.shading.color_type = "MATERIAL"
    push("Ready")
    return 1.0


@step
def s_put_down():
    press("fresing.transporter_add", lines=8, trains="two", gap=1.5)
    it = items()[0]
    check("Put a transporter down: it stands on the ground, selected", it.top.select_get() and abs(it.top.matrix_world.translation.z) < 1e-4, it.name)
    mod("blender.panels").open_to("FRESING_PT_transporters")
    return 1.0


@step
def s_load():
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    bpy.data.objects[S["load"]].select_set(True)
    push("Select")
    press("fresing.transporter_load")
    items()[0].height = 1.5
    push("Bed height")
    return 0.8


@step
def s_ways():
    press("fresing.transporter_way", what="UNDER")
    press("fresing.transporter_way", what="LEFT")
    press("fresing.transporter_program", program="held")
    a = scene().fresing.animations[0]
    check("the ready ways are ordinary steps", [b.kind for b in sorted(a.blocks, key=lambda b: b.start)] == ["BED", "DRIVE", "BED", "DRIVE", "DRIVE"],
          str([b.kind for b in a.blocks]))
    redraw()
    return 1.0


@step
def s_build():
    shot_view("view.png")
    shot_root("panel.png")
    a = scene().fresing.animations[0]
    a.blocks_index = [b.kind for b in a.blocks].index("BED")
    press("fresing.anim_build")
    S["t"] = time.time()
    return 1.0


@step
def s_built():
    if not scene().fresing.anim_baked and time.time() - S["t"] < 90:
        wiggle()
        return "again"
    check("Build & play: every pair rolls, nothing hangs", T().STATS and all(q["slide"] < .5 and q["hangs"] < .001 for q in T().STATS.values()), str(T().STATS))
    mod("blender.panels").open_to("FRESING_PT_animation")
    redraw()
    return 1.5


@step
def s_stop():
    shot_root("step.png")
    if win0().screen.is_animation_playing:
        with override():
            bpy.ops.screen.animation_cancel(restore_frame=False)
    press("fresing.anim_clear")
    load = bpy.data.objects[S["load"]]
    check("Stop: the section stands where it stood", (load.matrix_world.translation - load.matrix_basis.translation).length < 1e-6
          and abs(load.matrix_world.translation.x - 24.0) < 1e-4, str(tuple(load.matrix_world.translation)))
    return 1.0


@step
def s_remove():
    S["full"] = state()
    press("fresing.transporter_remove")
    left = [o.name for o in bpy.data.objects if "fr_transporter_table" in o or "wheels" in o.name]
    check("removed, nothing of it is left", not items() and not left, str(left))
    S["n"], S["round"], S["bad"], S["way"], S["seen"] = 0, 0, [], "undo", []
    return 0.5


@step
def s_undo_redo():
    """One step per turn, the live updates in between; back to "Ready", forward to the end, twice."""
    with override():
        op = bpy.ops.ed.undo if S["way"] == "undo" else bpy.ops.ed.redo
        ok = S["n"] < 11 and op.poll()
        if ok:
            op()
            S["n"] += 1
            wiggle()
            bpy.context.view_layer.update()
            S["bad"] += dangling()
            S["seen"].append(state())
    if ok:
        return "again"
    log(S["way"], S["n"], "steps;", S["seen"])
    if S["way"] == "undo":
        S["back"] = S.get("back", []) + [state()[0]]
    else:
        S["round"] += 1
    if S["round"] >= 2:
        check("undo and redo all the way, twice: the set-up comes back and nothing points at something gone",
              not S["bad"] and S["back"] == [0, 0] and S["full"] in S["seen"], str(S["bad"][:5]) + str(S["back"]) + str(S["full"]))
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
