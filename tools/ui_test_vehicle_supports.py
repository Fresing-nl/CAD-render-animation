"""Real-app test, task 0889d: Carry my model – a piece added by a real click, moved, deleted with the key, undo and redo all the way.

An invented ship section; every button pressed as in the panel, the mouse and the keys simulated:
1. A load of our own, Carry my model, Add a piece > Stool with a click on the bed; Esc adds nothing.
2. A stool pulled aside + Fit again; Delete over the view takes one away, the panel counts it.
3. Round 2: with a stool selected G and the mouse move it, its height follows and the tonnes stand beside it; Esc puts it back; a click ends it as one undo step; a beam takes its stools along; a
   material and a size of its own; Automatic again.
4. Take it off; Ctrl+Z all the way back and redo all the way, twice: nothing points at something that is gone.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/su FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_vehicle_supports.py
"""

META = {
    "key": "vehiclesupports",
    "checks": 13,
    "secs": 320,  # upper bound from the whole app step in r52 of run 52299940206
    "run": "app",
    "about": "Real app: Carry my model – a piece added by a click, Esc, Fit again, the Delete key, G moves a support and its height follows, sizes and materials for one, Automatic again, Take it off, undo and redo all the way, twice (ui_test_vehicle_supports.py)",
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_vehicle_supports"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_vehicle_supports.log"), "w")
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


def press(op, **kw):
    """A button of the panel, with its undo step."""
    with override():
        cat, name = op.split(".")
        return getattr(getattr(bpy.ops, cat), name)("EXEC_DEFAULT", True, **kw)


def SU():
    return mod("blender.vehicle_supports")


def top():
    return next(iter(SU().tops(scene())), None)


def count():
    t = top()
    return len(SU().pieces_of(t)) if t is not None else 0


def pick(ob):
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def on_screen(p):
    """Window pixels of a place in the scene."""
    from bpy_extras import view3d_utils
    _win, _area, region = view()
    q = view3d_utils.location_3d_to_region_2d(region, region.data, p)
    return region.x + q.x, region.y + q.y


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
    for o in [o for o in scene().objects if o.type == "MESH"]:
        bpy.data.objects.remove(o)
    data = os.path.join(os.path.dirname(mod("blender").__path__[0]), "data", "test_cams.step")
    press("fresing.import_step", filepath=data, quality="draft")               # (the tabs 2 to 8 are there once a project has a model)
    S["t"] = time.time()
    return 1.0


@step
def s_start():
    roots = mod("blender.build").model_roots(scene())
    if not roots and time.time() - S["t"] < 60:
        wiggle()
        return "again"
    roots[0].location.y -= 60.0
    return 1.5


@step
def s_view():
    from mathutils import Vector
    _win, area, region = view()
    r = region.data
    r.view_perspective, r.view_rotation = "ORTHO", (1.0, 0.0, 0.0, 0.0)        # from above
    r.view_location, r.view_distance = Vector((0.0, 0.0, 0.0)), 24.0
    push("Ready")
    return 1.0


@step
def s_carry():
    press("fresing.supports_load", kind="ship_section")
    S["load"] = bpy.context.view_layer.objects.active.name
    S["home"] = bpy.context.view_layer.objects.active.matrix_world.copy()
    press("fresing.supports_carry")
    S["n0"] = count()
    check("Carry my model: supports and chains under it", S["n0"] > 6 and len(SU().ties_of(top())) >= 4, str(S["n0"]))
    mod("blender.panels").open_to("FRESING_PT_vehicle_supports")
    return 1.0


@step
def s_click_begins():
    lay = mod("blender.transporter").machine(SU().item_of(scene(), top()).top)[0]
    from mathutils import Vector
    xs = sorted({round(p.at[0], 2) for _o, p in SU().pieces_of(top()) if p.kind == "cross"})
    x = (xs[0] + xs[1]) / 2 if xs[1] - xs[0] > 1.2 else xs[0] - .9
    S["spot"] = top().matrix_world @ Vector((x, 0.3, lay.height))
    S["xy"] = on_screen(S["spot"])
    with override():
        bpy.ops.fresing.supports_add("INVOKE_DEFAULT", kind="cross")
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    return 0.6


@step
def s_click():
    tap("LEFTMOUSE", S["xy"])
    S["t"] = time.time()
    return 0.6


@step
def s_clicked():
    if count() <= S["n0"] and time.time() - S["t"] < 10:
        wiggle()
        return "again"
    new = bpy.context.view_layer.objects.active
    far = abs(new.matrix_world.translation.x - S["spot"].x) if new is not None else 99.0
    check("a click on the bed puts the piece there", count() > S["n0"] and far < .8, f"{count()} pieces, {far:.2f} m beside the click")
    S["n1"] = count()
    redraw()
    with override():
        bpy.ops.fresing.supports_add("INVOKE_DEFAULT", kind="stool")
    return 0.6


@step
def s_esc():
    tap("ESC", S["xy"])
    return 0.8


@step
def s_esc_done():
    tap("LEFTMOUSE", S["xy"])                        # after Esc a click is only a click
    return 0.8


@step
def s_fit():
    check("Esc adds nothing", count() == S["n1"], str(count()))
    ob = next(o for o, p in SU().pieces_of(top()) if p.kind == "stool")
    pick(ob)
    ob.location.y += .25
    push("Move")
    pick(ob)
    press("fresing.supports_fit")
    got = mod("blender.vehicle_supports_example").measure(scene(), top())
    check("Fit again: every stool reaches the hull", got["gap"] < .03, f"{got['gap'] * 1000:.0f} mm")
    pick(next(o for o, p in SU().pieces_of(top()) if p.kind == "stool"))
    push("Select")
    _win, area, _region = view()
    S["over"] = area.x + area.width * .5, area.y + area.height * .15       # over the view itself, not over the left panel
    ev("MOUSEMOVE", "NOTHING", *S["over"])
    S["n1"] = count()
    return 0.8


@step
def s_delete():
    tap("DEL", S["over"])
    S["t"] = time.time()
    return 0.6


@step
def s_deleted():
    if count() >= S["n1"] and time.time() - S["t"] < 10:
        wiggle()
        return "again"
    check("the Delete key takes one away, the rest stays", count() == S["n1"] - 1, f"{S['n1']} -> {count()}")
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "panel.png")], check=False)
    return 0.5


def stool(k=1):
    return [(o, p) for o, p in SU().pieces_of(top()) if p.kind == "stool" and p.at[2] > 1.7][k]


def place(name):
    q = SU().json.loads(bpy.data.objects[name][SU().PIECE])
    return q["at"], q["size"]["high"], q


@step
def s_move():
    from mathutils import Vector
    ob, p = stool()
    S["one"], S["at"] = ob.name, place(ob.name)
    pick(ob)
    push("Select")
    S["xy"] = on_screen(ob.matrix_world.translation)
    S["to"] = on_screen(ob.matrix_world.translation + top().matrix_world.to_3x3() @ Vector((0.0, .8, 0.0)))
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    return 0.6


@step
def s_move_key():
    tap("G", S["xy"])
    return 0.6


def glide(a, b):
    for k in range(1, 9):
        ev("MOUSEMOVE", "NOTHING", a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8)


@step
def s_moving():
    glide(S["xy"], S["to"])
    return 0.8


@step
def s_moved():
    at, high, _q = place(S["one"])
    was, h0, _q0 = S["at"]
    tags = [t for t in mod("blender.support_tags").SHOWN]
    check("G and the mouse: the stool follows, its height with it, the tonnes beside it", abs(at[1] - was[1] - .8) < .1 and abs(high - h0) > .003 and len(tags) > 3,
          f"{at[1] - was[1]:.2f} m across, {high - h0:+.3f} m high, {[t[2] for t in tags][:4]}")
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "moving.png")], check=False)
    tap("ESC", S["to"])
    return 0.8


@step
def s_back():
    at, high, q = place(S["one"])
    check("Esc puts it back", math.dist(at, S["at"][0]) < 1e-4 and abs(high - S["at"][1]) < 1e-4 and q["mine"] == S["at"][2]["mine"], str(at))
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("G", S["xy"])
    return 0.6


@step
def s_again():
    glide(S["xy"], S["to"])
    return 0.6


@step
def s_drop():
    tap("LEFTMOUSE", S["to"])
    return 1.0


@step
def s_dropped():
    at, high, q = place(S["one"])
    S["moved"] = at
    with override():
        bpy.ops.ed.undo()
    bpy.context.view_layer.update()
    one = place(S["one"])[0]
    with override():
        bpy.ops.ed.redo()
    bpy.context.view_layer.update()
    two = place(S["one"])[0]
    check("a click ends it: one undo step, and it is the user's own", abs(at[1] - S["at"][0][1] - .8) < .1 and q["mine"] and math.dist(one, S["at"][0]) < 1e-4 and math.dist(two, at) < 1e-4,
          f"{at} {one} {two}")
    return 0.6


@step
def s_beam():
    beam = next(o for o, p in SU().pieces_of(top()) if p.kind == "cross")
    sups = SU().sups_of(top())
    on = [q.key.name for q in mod("core.vehicles.heavy_edit").riders(sups, next(q for q in sups if q.key == beam))]
    was = {n: place(n)[0] for n in on}
    pick(beam)
    press("fresing.supports_move", dx=-.35)
    check("a beam takes its stools along", on and all(abs(place(n)[0][0] - was[n][0] + .35) < 1e-3 for n in on), str(len(on)))
    ob, _p = stool()
    pick(ob)
    press("fresing.supports_set", what="body", value="blocks")
    scene().fresing.vehicle_support.now.wide = .8
    push("Width")
    q = place(ob.name)[2]
    n = q["size"]
    press("fresing.supports_fit")
    q = place(ob.name)[2]
    check("a material and a size of its own stay after Fit again", n["body"] == "blocks" and q["size"]["body"] == "blocks" and abs(q["size"]["d"] - .8) < 1e-4, str(q["set"]))
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "one.png")], check=False)
    redraw()
    return 1.0


@step
def s_auto():
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "one.png")], check=False)
    press("fresing.supports_auto", every=True)
    check("Automatic again: every support is the app's own", not any(q.mine or q.set for q in SU().sups_of(top())), str(count()))
    pick(bpy.data.objects[S["load"]])
    press("fresing.supports_off")
    load = bpy.data.objects[S["load"]]
    bpy.context.view_layer.update()
    left = [o.name for o in scene().objects if "fr_support" in o or "fr_support_tie" in o]
    check("Take it off: the section stands where it stood, nothing is left", top() is None and not left
          and (load.matrix_world.translation - S["home"].translation).length < 1e-4, str(left[:4]))
    S["n"], S["round"], S["bad"], S["way"], S["seen"] = 0, 0, [], "undo", []
    return 0.5


@step
def s_undo_redo():
    """One step per turn, the live updates in between; back to "Ready", forward to the end, twice."""
    with override():
        op = bpy.ops.ed.undo if S["way"] == "undo" else bpy.ops.ed.redo
        ok = S["n"] < 24 and op.poll() and not (S["way"] == "undo" and S["load"] not in bpy.data.objects)
        if ok:
            op()
            S["n"] += 1
            wiggle()
            bpy.context.view_layer.update()
            S["bad"] += dangling()
            S["seen"].append(count())
    if ok:
        return "again"
    log(S["way"], S["n"], "steps;", S["seen"])
    if S["way"] == "undo":
        S["back"] = S.get("back", []) + [S["load"] in bpy.data.objects]
    else:
        S["round"] += 1
    if S["round"] >= 2:
        check("undo and redo all the way, twice: nothing points at something gone", not S["bad"] and S["back"] == [False, False] and max(S["seen"]) > S["n0"]
              and top() is None, str(S["bad"][:5]) + str(S["back"]) + str(S["seen"]))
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
