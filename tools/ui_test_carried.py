"""Real-app test, task 0898b: material that parts carry.

The invented excavator, dumper and mixer (test_earthworks.step), in the real app with its panel drawn:

* a click on the bed, "Carries material": the inside that was found is drawn see-through, Use it takes it, with its tailgate;
* the bed's joint dragged: the load slides, the tailgate opened: it runs out and heaps up; Ctrl+Z puts it all back, redo again;
* a save half-way: the file holds no material, the view still shows it;
* Build & play with a Fill step: worked out in the background with progress; jumps show the picture asked for;
* the project opened again: the material comes back by itself, the same to the bit; the last part off: nothing is left.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_carried.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_carried)."""

META = {
    "key": "carried",
    "checks": 15,
    "run": "app",
    "about": ("Real app: Carries material – the bed's inside looked at and taken, tipped with the slider, Ctrl+Z and redo, a save "
              "half-way, Build works it out with progress, jumps, opened again the same (ui_test_carried.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_carried"))
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "tests", "data", "test_earthworks.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_carried.log"), "w", encoding="utf-8")
RESULTS = []
T0 = time.perf_counter()
S = {}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", f"{time.perf_counter() - T0:.0f} s", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def soil():
    return mod("blender.soil")


def carried():
    return mod("blender.carried")


def run():
    return soil().run_of(scene(), new=False)


def there() -> bool:
    r = run()
    return r is not None and isinstance(r.sim, carried().Both)


def state() -> dict:
    return carried().state(scene())


def bed() -> float:
    return state()["in"]["BED"]


def film_done() -> bool:
    r = run()
    return r is not None and r.film is not None and r.done >= r.pictures() > 0 and quiet()


def drawn() -> dict:
    """tag -> how many faces it draws."""
    c = mod("blender.soil_draw").home(scene(), new=False)
    dg = bpy.context.evaluated_depsgraph_get()
    tag = mod("blender.soil_draw").TAG
    return {ob[tag]: len(ob.evaluated_get(dg).data.polygons) for ob in (c.objects if c is not None else ())
            if isinstance(ob.get(tag), str) and ob.type == "MESH"}


def load_drawn() -> bool:
    return any(t.startswith("load:") and n > 50 for t, n in drawn().items())


def quiet() -> bool:
    """Nothing left to work out."""
    return not bpy.app.timers.is_registered(soil()._tick) and not soil()._waits()


def named(name):
    return mod("blender.carried_example").named(scene(), name)


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready, end=ui_wait.END):
    return ui_wait.more(what, ready, end=end)


def ev(t, value, xy, **kw):
    view()[0].event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", **kw):
    ev(t, "PRESS", S["xy"], **({"unicode": char} if char else {}), **kw)
    ev(t, "RELEASE", S["xy"], **kw)


def slide(name, value) -> None:
    """As the slider in 4 Motion > Joints: the value, then the update Blender does itself."""
    J = mod("blender.joints")
    J.set_value(scene().fresing.joints[name], value)


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0] if obs else None


def undo_push(text):
    with override():
        bpy.ops.ed.undo_push(message=text)


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, _area, region = view()
    S["xy"] = (region.x + 300, region.y + 200)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_setup():
    ev("ESC", "RELEASE", S["xy"])
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 2.0


@step
def s_joints():
    sc = scene()
    if not sc.fresing.model_count:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    mod("blender.carried_example").add_joints(sc)
    mod("blender.panels").open_to("FRESING_PT_carried")
    from mathutils import Euler
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = (0.3, 3.0, 0.8)
    r3.view_rotation = Euler((math.radians(55), 0.0, math.radians(-35))).to_quaternion()
    r3.view_distance = 11.0
    select(named("BED"))
    undo_push("Ready")
    return 1.5


@step
def s_look():
    with override():
        got = bpy.ops.fresing.carry_part("EXEC_DEFAULT", True)
    O = mod("blender.ops_carried")
    t = O.trying(scene())
    check("the clicked bed: its inside is found, nothing taken yet", got == {"FINISHED"} and t is not None and not t.said
          and t.drawn is not None and not len(scene().fresing.carried.parts), f"{t.level:.2f} m3 level, {t.heaped:.2f} heaped")
    check("… and the tailgate that shuts it", t.choices.gate == named("TAILGATE"))
    return 1.0


@step
def s_take():
    check("the inside is drawn in the view", mod("blender.ops_carried")._DRAW.get("handle") is not None)
    grab("1_look.png")
    with override():
        got = bpy.ops.fresing.carry_take("EXEC_DEFAULT", True)
    check("Use it: the bed is in the list, the look is gone", got == {"FINISHED"} and len(scene().fresing.carried.parts) == 1
          and mod("blender.ops_carried")._DRAW.get("handle") is None)
    return 0.5


@step
def s_made():
    if later("the material lies in the bed", lambda: there() and quiet() and load_drawn()):
        return "again"
    check("the bed is full, by itself", bed() > 2.5, f"{bed():.2f} m3; {drawn()}")
    S["full"], S["n"], S["times"] = bed(), 0, []
    undo_push("Before tipping")
    grab("2_full.png")
    return 0.2


@step
def s_tip():
    S["n"] += 1
    slide("Tip", math.radians(1.6 * min(S["n"], 30)))
    slide("Tailgate", math.radians(-55 * min(S["n"] / 12, 1.0)))
    S["times"].append(soil().TIMES.get("sim", 0.0) + soil().TIMES.get("draw", 0.0))
    if S["n"] == 22:
        S["half"] = bed()
        grab("3_tipping.png")
    return "again" if S["n"] < 30 else 0.2


@step
def s_tipped():
    soil().BUDGET = 0.2            # (drawn in software a picture takes half a second: more of the sand's time per picture, here only)
    if later("it has come to rest", quiet, end=60.0):
        return "again"
    t = sorted(S["times"])
    got = state()
    check("dragged: it runs out over the open tailgate", got["in"]["BED"] < 0.4 * S["full"],
          f"{S['full']:.2f} … {S['half']:.2f} … {got['in']['BED']:.2f} m3; a tick {1000 * t[len(t) // 2]:.0f} ms, longest {1000 * t[-1]:.0f}")
    check("… and lies in a heap behind it, nothing lost", got["heaps"] > 0.5 and got["lost"] < 1e-5
          and any(k.startswith("heap:") and n > 100 for k, n in drawn().items()), f"{got['heaps']:.2f} m3 firm, {got['lost']:.1e} lost")
    S["tipped"] = got["in"]["BED"]
    undo_push("Tipped")
    grab("4_tipped.png")
    return 0.3


@step
def s_undo():
    key("Z", "z", ctrl=True)
    return 0.6


@step
def s_undone():
    if later("Ctrl+Z puts the bed back", lambda: abs(mod("blender.joints").get_value(scene().fresing.joints["Tip"])) < 1e-6 and quiet()):
        return "again"
    check("Ctrl+Z: the bed is full again, the heap gone", abs(bed() - S["full"]) < 1e-6 and state()["heaps"] == 0
          and not any(k.startswith("heap:") and n for k, n in drawn().items()), f"{bed():.2f} m3")
    grab("5_undone.png")
    key("Z", "Z", ctrl=True, shift=True)
    return 0.6


@step
def s_redone():
    if later("redo tips it again", lambda: mod("blender.joints").get_value(scene().fresing.joints["Tip"]) > 0.5 and quiet()):
        return "again"
    check("redo: tipped and run out as before", abs(bed() - S["tipped"]) < 1e-6, f"{bed():.3f} m3")
    S["file"] = os.path.join(OUT, "carried.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["file"])
    return 0.6


@step
def s_saved():
    mb = os.path.getsize(S["file"]) / 1e6
    check("a save half-way: the view still shows the material, the file is small", load_drawn() and mb < 6.0, f"{mb:.2f} MB")
    slide("Tip", 0.0)
    slide("Tailgate", 0.0)
    a = scene().fresing.animations.add()
    a.name, a.fps, a.tail = "Fill and tip", "25", 2.5
    for kind, start, long_, joint, to in (("FILL", 0.0, 1.0, "", 0), ("JOINT", 1.0, 1.0, "Tip", 48), ("JOINT", 1.0, 0.4, "Tailgate", -55)):
        b = a.blocks.add()
        b.kind, b.start, b.duration = kind, start, long_
        if joint:
            b.joint, b.use_from, b.to_angle = joint, True, math.radians(to)
        else:
            b.carry_part, b.carry_much = scene().fresing.carried.parts[0].uid, 60.0
    scene().fresing.carried.parts[0].full = 10.0
    undo_push("Animation")
    return 0.5


@step
def s_build():
    soil().BUDGET = 0.02
    with override():
        bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    S["t0"], S["seen"] = time.perf_counter(), set()
    return 0.1


@step
def s_working():
    r = run()
    if r is not None and r.film is not None:
        S["seen"].add(r.done)
    if later("the film's material is worked out", film_done, end=90.0):
        return "again"
    r = run()
    check("Build: worked out while the window stays free, with its progress", len(S["seen"]) > 3 and r.pictures() > 50,
          f"{r.pictures()} pictures in {time.perf_counter() - S['t0']:.1f} s")
    return 0.3


def at(frame) -> tuple:
    scene().frame_set(frame)
    s = state()
    return s["in"]["BED"], s["air"], s["heaps"]


@step
def s_jump():
    a, b, c, d = at(1), at(28), at(108), at(28)
    check("the Fill step fills the bed, tipped it runs out", b[0] > a[0] + 1.0 and c[0] < 0.6 * b[0], f"{a[0]:.2f} … {b[0]:.2f} … {c[0]:.2f} m3")
    check("jumps: the same picture whatever came before", b == d)
    S["28"], S["108"] = b, c
    scene().frame_set(45)
    grab("6_film.png")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["file"])
        bpy.ops.wm.open_mainfile(filepath=S["file"])
    return 1.0


@step
def s_opened():
    if later("opened: worked out by itself", film_done, end=90.0):
        return "again"
    check("opened again: the same material, to the bit", at(28) == S["28"] and at(108) == S["108"])
    with override():
        bpy.ops.fresing.anim_clear("EXEC_DEFAULT", True)
        bpy.ops.fresing.carry_remove("EXEC_DEFAULT", True)
    return 0.8


@step
def s_end():
    if later("no part left", quiet):
        return "again"
    check("the last part off: nothing of it is left", not any(drawn().values()) and not len(scene().fresing.carried.parts), str(drawn()))
    done()


def done():
    bpy.context.preferences.system.use_region_overlap = S["overlap"]
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    os._exit(1 if failed else 0)


_i, _w = [0], [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        done()                                   # (every later step builds on this one)
    if r == "again":
        return 0.08
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
