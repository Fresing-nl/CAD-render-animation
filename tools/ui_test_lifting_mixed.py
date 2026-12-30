"""Real-app test, task 0926: a set with a sling round a part and lift points says the same everywhere.

The review's lift: a 0.85 t box beam, a web sling choked round it at -1 m and a strap on each of two points at 1.2 and
1.6 m, the second one's 4 m long: slack. Put on the load, Above the load and Hang on the hook pressed as buttons are; then
the window's words, Rigging, the check of the lift path and the plan sheet are read: the slack sling is amber in all of them.
The length offered against the tilt is typed into Leg as the words write it: the load then hangs level. Then the set without
its shackles: none is drawn, neither by Put on nor by Hang.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/lm xvfb-run -a -s "-screen 0 1920x1200x24" blender \\
        -p 0 0 1920 1200 --app-template fresing_render --python tools/ui_test_lifting_mixed.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "lifting_mixed",
    "checks": 18,
    "run": "app",
    "about": ('Real app: a sling round a part and lift points in one set (task 0926) – a slack sling amber in the window, '
              'Rigging, the checks and on the sheet, the offered length typed as it reads levels the load, no shackle '
              'drawn where the set has none (ui_test_lifting_mixed.py)'),
}

import importlib
import json
import math
import os
import re
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lifting_mixed"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lifting_mixed.log"), "w")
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


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def GW():
    return mod("blender.gear_window")


def LS():
    return mod("core.lifting_set")


def DATA():
    return os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data"))


def ov():
    w = bpy.context.window_manager.windows[0]
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a,
                                     region=next(r for r in a.regions if r.type == "WINDOW"))


def step(fn):
    STEPS.append(fn)
    return fn


def the_load():
    return bpy.context.scene.fresing.lifting.loads[0]


def named(name):
    build = mod("blender.build")
    return next((o for o in bpy.context.scene.objects if o.get(build.PROP_NAME) == name), None)


def a_set(second, shackles):
    """The set: a choke A, straps on the points 1 and 2 (``second``: the second one's length)."""
    g = LS().Graph()
    hook, link = g.add("crane_hook"), g.add("quad_set", wll=8.0, mass=6.0)
    g.link(hook, link)
    w = g.add("web_sling", wll=2.0, length=3.0)
    r = g.add(LS().ROUND_PART, name="A", hitch="choke", wraps=1, turn=0.0, pads=True)
    g.link(link, w, 0), g.link(w, r)
    for i, L in enumerate((3.0, second)):
        c, p = g.add("web_sling", wll=2.0, length=L), g.add("lift_point", name=str(i + 1))
        g.link(link, c, i + 1)
        if shackles:
            s = g.add("shackle", wll=2.0, style="bow", pin="safety")
            g.link(c, s), g.link(s, p)
        else:
            g.link(c, p)
    return g


def set_up(second, shackles, hole):
    """The beam's load with this set, its spot and its two points picked."""
    LW, GP, RG = mod("blender.lifting_wrap"), mod("core.gear_points"), mod("blender.lifting_rig")
    sc, ld, beam = bpy.context.scene, the_load(), named("BOX BEAM")
    g = a_set(second, shackles)
    ld.points.clear()
    ld.wraps.clear()
    ld[RG.SET_KEY] = g.to_json()
    bpy.context.view_layer.update()
    x, y, z = S["top"]
    LW.pick_ray(sc, ld, LW.end_ids(g)[0], (x - 1.0, y, z + 1.0), (0.0, 0.0, -1.0))
    inv = beam.matrix_world.inverted()
    for nid, dx in zip(GP.numbered(g), (1.2, 1.6)):
        p = ld.points.add()
        p.obj, p.node = beam, nid
        p.co = tuple(inv @ Vector((x + dx, y, z + 0.06)))
        p.axis = tuple((inv.to_3x3() @ Vector((0, 1, 0))).normalized())
        p.hole, p.plate = hole, 0.016
    GW().set_load(ld)


def drawn():
    return {o.name for o in bpy.context.scene.objects if "Beam" in o.name and o.name.startswith("FR ")}


def lift_row(rows):
    return next(x for x in rows if x["title"] == "Lift points")


def amber(row, n="2"):
    x = next(x for x in row["parts"] if x["title"] == f"sling on point {n}")
    return x["status"] == "amber" == row["status"] and "slack" in x["message"]


# --------------------------------------------------------------------------------------------------------------------

@step
def s_start():
    check("the extension is on", pkg() is not None)
    bpy.context.preferences.use_preferences_save = False
    mod("blender.workspaces").use_all(bpy.context.scene)
    bpy.context.scene.fresing.out_folder = tempfile.mkdtemp(prefix="lifting_mixed_")
    return 1.0


@step
def s_import():
    with ov():
        bpy.ops.fresing.import_step(filepath=os.path.join(DATA(), "test_wrap.step"), quality="draft")
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0 or named("BOX BEAM") is None:
        return "again"
    BL = mod("blender.lifting")
    sc, beam = bpy.context.scene, named("BOX BEAM")
    ld = BL.new_load(sc, [beam], "Beam")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 0.85, "ESTIMATE"
    bpy.context.view_layer.update()
    bb = [beam.matrix_world @ Vector(c) for c in beam.bound_box]
    S["top"] = (0.0, sum(v.y for v in bb) / 8, max(v.z for v in bb))
    with ov():
        c = BL.place(bpy.context, os.path.join(DATA(), "lifting", "AT-40"), (-5.0, 9.6, 0.0), math.pi)
    BL.apply_pose(sc, c, "Set up")
    set_up(4.0, True, 0.018)
    mod("blender.panels").open_to("FRESING_PT_lifting_rigging")
    return 0.8


def press(name, **kw):
    with ov():
        return getattr(bpy.ops.fresing, name)("EXEC_DEFAULT", True, **kw)


def hang():
    a = press("lifting_hook_above")
    b = press("lifting_hang")
    return a == b == {"FINISHED"}


def leg_drawn_through(name, hole):
    """The drawn sling's lowest place near the hole of point 1 against the hole's middle (m)."""
    ld = the_load()
    at = ld.points[0].obj.matrix_world @ Vector(tuple(ld.points[0].co))
    ob = bpy.data.objects[name]
    near = [(ob.matrix_world @ v.co) - at for v in ob.data.vertices]
    near = [v for v in near if v.length < 0.12]
    return near and min(v.length for v in near) < hole / 2 + 0.001


@step
def s_slack():
    check("Put on the load", press("gear_put_on") == {"FINISHED"}, GW().W.get("msg"))
    said = mod("blender.lifting_wrap").solve(bpy.context.scene, the_load()).mixed
    words = [w for r in said.rows for w, _s in r["words"]]
    check("the window says the second sling is slack", "Point 2: its sling is slack – it carries nothing" in words, words)
    check("Hang on the hook", hang())
    RG, LPA, LP = mod("blender.lifting_rig"), mod("blender.lifting_path"), mod("blender.lifting_plan")
    sc, ld = bpy.context.scene, the_load()
    r = RG.result(ld)
    check("Rigging: the slack sling is amber", amber(lift_row(r["checks"])), lift_row(r["checks"]))
    c = mod("blender.lifting").active_crane(sc)
    row = lift_row(LPA.numbers(sc, c, ld).rig_checks)
    check("Check: the same row, amber", amber(row), row)
    # task 0930b: the finished sentence itself, as Check and the sheet write it – not what goes into it
    live = next(x for x in LPA.live_rows(sc, c, ld, force=True) if x.id == "C4")
    check("Check says why: it carries nothing", live.status == "amber" and "carries nothing" in live.words, live.words)
    sheet = next(x for x in LP.sheet_rows(sc, c, ld, LP.units(sc), False) if x.id == "C4")
    check("the sheet says why too", sheet.status == "amber" and "carries nothing" in sheet.words, sheet.words)
    check("the plan sheet has the set", bool(LP.gear_of(ld).summary), LP.gear_of(ld).summary)
    S["words"] = r["off_level"]
    return 0.5


@step
def s_length():
    """The offered lengths, typed as the words write them."""
    RG, units = mod("blender.lifting_rig"), mod("core.units")
    ld = the_load()
    said = re.findall(r"a (?:sling|chain) of (.+?) on point (\w+)", S["words"])
    check("off level: a length is offered", bool(said), S["words"])
    RG.remove(bpy.context.scene, ld)
    for text, n in said:
        ld.points[int(n) - 1].length = units.read(text, "distance")
    check("Hang again with those lengths", hang())
    r = RG.result(ld)
    check("… and the load hangs level (within 1°)", r["tilt"] <= 1.0 and not r["off_level"], (said, r["tilt"]))
    return 0.5


@step
def s_bare():
    """No shackles in the set."""
    RG = mod("blender.lifting_rig")
    sc = bpy.context.scene
    lengths = [p.length for p in the_load().points]
    RG.remove(sc, the_load())
    set_up(4.0, False, 0.050)
    check("Put on the load without shackles", press("gear_put_on") == {"FINISHED"}, GW().W.get("msg"))
    names = drawn()
    check("… draws none", "FR gear Beam Leg 1" in names and not [n for n in names if "hackle" in n], sorted(names))
    check("… and the sling lies in the hole", leg_drawn_through("FR gear Beam Leg 1", 0.050))
    for p, L in zip(the_load().points, lengths):
        p.length = L
    check("Hang on the hook without shackles", hang())
    names = drawn()
    check("… draws none either", "FR sling Beam 1" in names and not [n for n in names if "hackle" in n], sorted(names))
    check("… and the sling lies in the hole there too", leg_drawn_through("FR sling Beam 1", 0.050))
    return 0.5


@step
def s_finish():
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_lifting_mixed.json"), "w"), indent=1, default=str)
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
        S["again"] = S.get("again", 0) + 1
        if S["again"] < 80:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
