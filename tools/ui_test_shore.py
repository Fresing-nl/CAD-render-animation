"""Real-app test, task 0842b: the waves on the terrain's own coast in the running app – worked out beside the user's work, the
old ones on show until then, and Ctrl+Z / Ctrl+Shift+Z over all of it (new maps come after the last undo step: the rule of
task 0810).

    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_shore.py
ui_test_shore.log goes to $UITEST_OUT (default ~/fresing_ui_test_shore).
"""

META = {
    "key": "shore",
    "checks": 28,
    "run": "app",
    "about": ("Real app: the waves on a terrain's coast – worked out in the background with a line in the view, the old ones "
              "shown until then, a changed ground and a changed sea, a brush stroke on dry land and one in the "
              "water, the wet sand, Ctrl+Z x5 and Ctrl+Shift+Z x5 (ui_test_shore.py)"),
}

import os
import sys
import time
import traceback

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_shore"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_shore.log"), "w")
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


def sc():
    return bpy.context.scene


def S():
    return mod("blender.shore")


def M():
    return mod("blender.shore_maps")


def push(message):
    with override():
        bpy.ops.ed.undo_push(message=message)


def right():
    """The sea shows the waves that belong to the ground and the sea as they are now, and nothing is still to do."""
    return not M()._JOBS and not M()._ASKED and M()._shown(sc(), M()._signature(sc())[0])


def sound():
    """Every datablock the sea's shore points at is one of the project's."""
    have = {k: {x.as_pointer() for x in getattr(bpy.data, k)} for k in ("objects", "meshes", "materials", "node_groups",
                                                                         "images")}
    bad = []
    for c in bpy.data.collections:
        bad += [o.name for o in c.objects if o.as_pointer() not in have["objects"]]
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.as_pointer() not in have["meshes"]:
            bad.append(o.name)
        bad += [o.name for s in o.material_slots if s.material and s.material.as_pointer() not in have["materials"]]
        bad += [o.name for m in o.modifiers if m.type == "NODES" and m.node_group
                and m.node_group.as_pointer() not in have["node_groups"]]
    for g in bpy.data.node_groups:
        if not g.get("fr_shore_tree"):
            continue
        for n in g.nodes:
            t = getattr(n, "node_tree", None)
            if t is not None and t.as_pointer() not in have["node_groups"]:
                bad.append(g.name)
            for i in n.inputs:
                v = getattr(i, "default_value", None) if i.type in ("IMAGE", "OBJECT", "MATERIAL") else None
                kind = {"IMAGE": "images", "OBJECT": "objects", "MATERIAL": "materials"}.get(i.type)
                if v is not None and v.as_pointer() not in have[kind]:
                    bad.append(g.name)
    return not bad, bad[:4]


def ground(lift):
    MT = mod("blender.maker_terrain")
    level = mod("blender.surroundings").waterline(sc())
    t = MT.current(sc())
    if t is None:
        t = MT.make(sc(), 128, 128, 1.0, centre=(0, 0))
    ny, nx = t.shape
    x = t.origin[0] + np.arange(nx) * t.step
    t.base[:] = (np.clip(x / 16.0 + lift, -5.0, 3.0) + level)[None, :]
    t.refresh_all()
    MT.update(sc())


STEPS = []
SAID = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    key("ESC")
    return 1.0


@step
def s_sea():
    s = sc().fresing
    with override():
        s.env_detail, s.background, s.sea_cutaway = "DETAILED", "SEA", False
        s.sea.type = "NORTH_SEA"
        mod("blender.world").apply(sc(), s)
    check("the open sea has no shore", S().sea_of(sc()) is not None and S().net_of(sc()) is None)
    push("Sea")
    return 1.0


@step
def s_ground():
    check("nothing is worked out without a coast", not M()._JOBS and not M()._ASKED)
    with override():
        ground(0.0)
    push("Ground")
    return 0.1


@step
def s_said():
    if ui_wait.more("the work starts", lambda: bool(M()._JOBS)):
        return "again"
    SAID.append(M().words(sc()))
    check("the view says what is under way", "being worked out" in SAID[-1] and "old ones" not in SAID[-1], SAID[-1])
    return 0.1


@step
def s_there():
    if ui_wait.more("the first waves", right, 120.0):
        return "again"
    check("the waves stand on the shore", right() and S().sea_of(sc()).modifiers["Shore"].show_viewport)
    check("nothing is said any more", M().words(sc()) == "")
    check("every pointer is the project's", *sound())
    SAID.append(S().INFO[sc().name]["stamp"])
    with override():
        ground(0.35)
    push("Ground higher")
    return 0.1


@step
def s_old_ones():
    if ui_wait.more("the work starts again", lambda: bool(M()._JOBS)):
        return "again"
    check("the old waves stay meanwhile, and it says so", "old ones" in M().words(sc()) and S().sea_of(sc())["fr_shore"]
          == SAID[1], M().words(sc()))
    return 0.1


@step
def s_new_ones():
    if ui_wait.more("the new waves", right, 120.0):
        return "again"
    check("the new ones are on", right() and S().sea_of(sc())["fr_shore"] != SAID[1])
    with override():
        sc().fresing.sea.hs = 1.2
    push("Hs")
    return 0.5


@step
def s_other_sea():
    if ui_wait.more("the waves of the other sea", right, 120.0):
        return "again"
    check("another sea, other waves", right())
    check("every pointer is still the project's", *sound())
    return 0.1


def wet():
    """How many of the ground's tiles know where the waves were."""
    MT = mod("blender.maker_terrain")
    name = mod("blender.shore_sand").ATTR
    return sum(ob.data.attributes.get(name) is not None for ob in MT.tiles(sc()))


HEARD = []


def listen(done):
    HEARD.append(M().words(sc()))
    return done()


def stroke(x):
    del HEARD[:]
    with override():
        mod("blender.ops_maker_terrain").brush_stroke(sc(), [(x, -6.0), (x, 6.0)], "RAISE", 5.0, 0.4)
        for fn in mod("blender.ops_maker_terrain").STROKE_END:
            fn(sc())
    push("Brush")


@step
def s_dry():
    check("the sand knows where the waves were", wet() > 0, wet())
    SAID.append(S().sea_of(sc())["fr_shore"])
    stroke(58.0)
    check("a stroke on dry land: still to be looked at", bool(M()._ASKED) or bool(M()._JOBS))
    return 0.05


@step
def s_dry_look():
    if ui_wait.more("the dry stroke is looked at", lambda: listen(right), 60.0):
        return "again"
    check("a stroke on dry land says nothing", not any(HEARD), [h for h in HEARD if h][:1])
    stroke(-20.0)
    return 0.05


@step
def s_wet_look():
    if ui_wait.more("the waves after a stroke in the water", lambda: listen(right), 120.0):
        return "again"
    check("a stroke in the water says so", any("being worked out" in h for h in HEARD), len(HEARD))
    check("... and the waves are other ones", S().sea_of(sc())["fr_shore"] != SAID[-1])
    return 0.1


def _press(shift, n):
    def go():
        key("Z", ctrl=True, shift=shift)
        return 0.5

    def look():
        what = f"{'Ctrl+Shift+Z' if shift else 'Ctrl+Z'} {n}"
        def ready():
            return right() or M()._signature(sc())[0] == "" or bool(M()._UNDONE.get(sc().name))
        if ui_wait.more(what, ready, 60.0):
            return "again"
        ok, bad = sound()
        check(f"{what}: Blender goes on, every pointer is the project's", ok, bad)
        return 0.2
    go.__name__, look.__name__ = f"s_press_{shift}_{n}", f"s_look_{shift}_{n}"
    step(go)
    step(look)


for _i in range(5):
    _press(False, _i + 1)
for _i in range(5):
    _press(True, _i + 1)


@step
def s_end():
    with override():
        ground(0.1)
    push("Ground again")
    return 0.8


@step
def s_end_look():
    if ui_wait.more("the last waves", right, 120.0):
        return "again"
    check("after all that a change is worked out as ever", right())
    ob = S().sea_of(sc())
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    check("... and drawn", "fr_shore" in me.attributes)
    check("... and the sand is wet by it", wet() > 0)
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
    if r == "again":
        return ui_wait.AGAIN
    _w[0] = 0.0
    _n[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
