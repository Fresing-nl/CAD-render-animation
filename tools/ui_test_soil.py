"""Real-app test, task 0861b: the live ground.

The invented trencher and excavator (test_soil.step):

* a click on a part, "Moves the ground" in the side panel: the ground is made by itself, the panel says so;
* the joint's slider digs while it is dragged; Ctrl+Z puts part AND ground back, redo digs it again;
* a save half-way: the file holds no ground, the view still shows it;
* Build & play: the ground is worked out in the background with "picture N of M", jumps show the picture asked for;
* undo while it is worked out, the digging part hidden and deleted: nothing stops, the ground follows;
* the project saved, opened again: the ground comes back by itself, the same to the bit.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_soil.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_soil)."""

META = {
    "key": "soil",
    "checks": 26,
    "run": "app",
    "about": ("Real app: the live ground – a part ticked, dug with the slider, Ctrl+Z and redo, a save half-way, Build works it "
              "out with progress, jumps, a hidden and a deleted part, opened again the same (ui_test_soil.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_soil"))
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "tests", "data", "test_soil.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_soil.log"), "w", encoding="utf-8")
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


def run():
    return soil().run_of(scene(), new=False)


def dug() -> float:
    """m3 that lie elsewhere than before (tiles worked out now)."""
    r = run()
    if r is None or r.sim is None:
        return 0.0
    f = r.sim.f
    return sum(float(np.abs(t[0] - f.undug(*q)[0]).sum()) for q, t in f.tiles.items()) * f.cell ** 2 / 2


def deepest() -> float:
    r = run()
    f = r.sim.f
    return min((float((t[0] - f.undug(*q)[0]).min()) for q, t in f.tiles.items()), default=0.0)


def drawn_ok() -> bool:
    """Every tile the solver holds stands in its picture as it is now."""
    r = run()
    if r is None or r.sim is None or r.pool is None or not r.pool.alive():
        return False
    return all(r.drawn.get(q) is t and q in r.pool.of for q, t in r.sim.f.tiles.items())


def nothing_shown() -> bool:
    """No face of the ground is drawn (its objects may stay: empty)."""
    c = mod("blender.soil_draw").home(scene(), new=False)
    dg = bpy.context.evaluated_depsgraph_get()
    return c is None or all(ob.hide_render or ob.type != "MESH" or not len(ob.evaluated_get(dg).data.polygons) for ob in c.objects)


def quiet() -> bool:
    """Nothing left to work out (and an undo is drawn again: that comes a moment after the values are back)."""
    return not bpy.app.timers.is_registered(soil()._tick) and not soil()._waits()


def named(name):
    return mod("blender.soil_example").named(scene(), name)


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
    mod("blender.soil_example").add_joints(sc)
    mod("blender.panels").open_to("FRESING_PT_soil")
    from mathutils import Euler
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = (2.0, 2.5, 0.3)
    r3.view_rotation = Euler((math.radians(58), 0.0, math.radians(28))).to_quaternion()
    r3.view_distance = 15.0
    select(named("SKID L"))
    undo_push("Ready")
    return 1.5


@step
def s_tick():
    with override():
        got = bpy.ops.fresing.soil_tick("EXEC_DEFAULT", True)
    s = scene().fresing.soil
    check("Moves the ground: the clicked skid alone is in the list", got == {"FINISHED"} and len(s.parts) == 1, str(len(s.parts)))
    select(named("SKID R"))
    with override():
        bpy.ops.fresing.soil_tick("EXEC_DEFAULT", True)
    check("… and the other one; both press", len(s.parts) == 2
          and all(it.press for it in s.parts), str([(it.name, it.press) for it in s.parts]))
    select(named("SHARE"))
    with override():
        bpy.ops.fresing.soil_tick("EXEC_DEFAULT", True)
    check("the share cuts, the height was measured under the skids", len(s.parts) == 3 and not s.parts[2].press
          and abs(s.level - 0.02) < 1e-4, f"{s.level:.3f} m")
    return 0.3


@step
def s_made():
    if later("the ground is made", lambda: run() is not None and run().sim is not None and quiet()):
        return "again"
    r = run()
    c = mod("blender.soil_draw").home(scene(), new=False)
    check("the ground made itself: a bed under the machine", r.kind == "BED" and c is not None and r.bed is not None
          and len(r.bed.ob.data.vertices) > 0, r.kind)
    undo_push("Before digging")
    S["home"] = dug()
    S["n"], S["times"] = 0, []
    grab("1_ticked.png")
    return 0.3


@step
def s_down():
    S["n"] += 1
    slide("Share", -0.9 * min(S["n"] / 12, 1.0))
    return "again" if S["n"] < 12 else 0.2


@step
def s_drag():
    if S["n"] == 12:
        S["t0"] = time.perf_counter()
    S["n"] += 1
    k = min((S["n"] - 12) / 25, 1.0)
    slide("Trencher", 2.5 * k)
    S["times"].append(soil().TIMES.get("sim", 0.0) + soil().TIMES.get("draw", 0.0))
    if S["n"] == 25:
        S["half"] = dug()
        grab("2_digging.png")
    return "again" if k < 1.0 else 0.2


@step
def s_dug():
    if later("the soil has come to rest", quiet):
        return "again"
    t = sorted(S["times"])
    check("the slider digs while it is dragged", S["half"] > S["home"] + 0.05 and dug() > S["half"] + 0.05,
          f"{S['home']:.2f} … {S['half']:.2f} … {dug():.2f} m3; a tick {1000 * t[len(t) // 2]:.0f} ms, longest {1000 * t[-1]:.0f} ms")
    check("a trench is there, everything drawn", deepest() < -0.3 and drawn_ok(), f"{deepest():.2f} m deep")
    S["dug"], S["amount"] = dug(), run().sim.amount()
    check("no soil is lost", abs(S["amount"]) < 1e-6, f"{S['amount']:.2e} m3")
    undo_push("Trencher moved")
    grab("3_trench.png")
    return 0.3


@step
def s_undo():
    key("Z", "z", ctrl=True)
    return 0.6


@step
def s_undone():
    if later("Ctrl+Z puts the slider back",
             lambda: abs(mod("blender.joints").get_value(scene().fresing.joints["Trencher"])) < 1e-6 and quiet()):
        return "again"
    check("Ctrl+Z puts the ground back too", abs(dug() - S["home"]) < 0.02 and drawn_ok(), f"{dug():.3f} m3")
    grab("4_undone.png")
    key("Z", "Z", ctrl=True, shift=True)
    return 0.6


@step
def s_redone():
    if later("redo moves it again",
             lambda: abs(mod("blender.joints").get_value(scene().fresing.joints["Trencher"]) - 2.5) < 1e-4 and quiet()):
        return "again"
    check("redo: the trench is there again", abs(dug() - S["dug"]) < 1e-6 and drawn_ok(), f"{dug():.3f} m3")
    S["file"] = os.path.join(OUT, "ground.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["file"])
    return 0.6


@step
def s_saved():
    mb = os.path.getsize(S["file"]) / 1e6
    r = run()
    q = next(iter(r.pool.of))
    im = r.pool.pics[r.pool.of[q]]
    px = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(px)
    want = mod("blender.soil_draw").numbers(r.sim.f, q, None).ravel()
    check("a save half-way: the view still shows the ground", drawn_ok() and np.array_equal(px, want))
    check("the file is small", mb < 6.0, f"{mb:.2f} MB, {len(r.pool.pics)} empty pictures")
    slide("Trencher", 0.0)
    slide("Share", 0.0)
    with override():
        X = mod("blender.soil_example")
        for name in ("BUCKET", "TRACK L", "TRACK R"):
            select(named(name))
            bpy.ops.fresing.soil_tick("EXEC_DEFAULT", True)
        X.add_animation(scene(), 2.0)
    undo_push("Animation")
    return 0.5


@step
def s_build():
    t = time.perf_counter()
    with override():
        got = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    log("build", got, round(time.perf_counter() - t, 2), "s")
    S["t0"], S["seen"] = time.perf_counter(), set()
    return 0.1


@step
def s_working():
    r = run()
    if r.film is not None:
        S["seen"].add(r.done)
        if 10 < r.done < 45 and "5" not in S:
            S["5"] = True
            grab("5_working.png")
    if later("the film's ground is worked out", lambda: r.film is not None and r.done >= r.pictures() > 0, end=90.0):
        return "again"
    check("Build: the ground is worked out while the window stays free, with its progress", len(S["seen"]) > 5
          and r.pictures() == 51, f"{r.pictures()} pictures in {time.perf_counter() - S['t0']:.1f} s ({r.worked:.1f} s of work), "
                                   f"{len(S['seen'])} looks between")
    S["n"] = 0
    return 0.3


def _state_at(frame) -> dict:
    scene().frame_set(frame)
    return {q: t[0].copy() for q, t in run().sim.f.tiles.items()}


@step
def s_jump():
    a = _state_at(40)
    b = _state_at(8)
    c = _state_at(40)
    check("jumps: the same picture whatever came before", len(a) > len(b) and a.keys() == c.keys()
          and all(np.array_equal(a[q], c[q]) for q in a) and drawn_ok(), f"{len(a)} / {len(b)} tiles")
    S["40"] = a
    ts = []
    for f in range(1, 52):
        t = time.perf_counter()
        scene().frame_set(f)
        ts.append(time.perf_counter() - t)
    ts.sort()
    log(f"playing, worked out: median {1000 * ts[25]:.1f} ms, longest {1000 * ts[-1]:.1f} ms a frame")
    scene().frame_set(40)
    grab("6_film.png")
    return 0.3


@step
def s_change():
    a = scene().fresing.animations[0]
    next(b for b in a.blocks if b.joint == "Trencher").to_dist = 3.0
    with override():
        bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    S["from"] = run().done
    return 0.05


@step
def s_changed():
    r = run()
    if later("the changed film is worked out", lambda: r.film is not None and r.done >= r.pictures(), end=90.0):
        return "again"
    b = _state_at(40)
    check("a changed movement is worked out again", any(not np.array_equal(b.get(q), t) for q, t in S["40"].items()),
          f"from picture {S['from']}")
    a = scene().fresing.animations[0]
    next(b_ for b_ in a.blocks if b_.joint == "Trencher").to_dist = 5.0
    with override():
        bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    return 0.2


@step
def s_undo_working():
    r = run()
    check("undo while it is worked out: it is under way", r.done < r.pictures(), f"{r.done} of {r.pictures()}")
    key("Z", "z", ctrl=True)
    return 0.6


@step
def s_undo_working_2():
    if later("the ground of the film before is worked out", lambda: run() is not None and run().film is not None
             and run().done >= run().pictures() and quiet(), end=90.0):
        return "again"
    b = _state_at(40)
    a = scene().fresing.animations[0]
    to = next(b_ for b_ in a.blocks if b_.joint == "Trencher").to_dist
    check("… and the ground is the one of the film it went back to", drawn_ok() and len(b) > 10, f"trencher to {to:.1f} m")
    key("Z", "Z", ctrl=True, shift=True)
    return 0.8


@step
def s_hide():
    if later("redo: worked out", lambda: run().film is not None and run().done >= run().pictures() and quiet(), end=90.0):
        return "again"
    a = _state_at(40)
    S["whole"] = a
    check("redo: the first film's ground, to the bit", a.keys() == S["40"].keys()
          and all(np.array_equal(a[q], S["40"][q]) for q in a))
    named("SHARE").hide_render = True
    named("SHARE").hide_viewport = True
    return 0.5


@step
def s_hidden():
    if later("the ground without the share", lambda: run().film is not None and run().done >= run().pictures() and quiet(),
             end=90.0):
        return "again"
    check("a hidden part digs nothing", "SHARE" not in [s.name for s in run().shapes], str([s.name for s in run().shapes]))
    named("SHARE").hide_render = False
    named("SHARE").hide_viewport = False
    return 0.5


@step
def s_delete():
    if later("the share is back", lambda: run().film is not None and "SHARE" in [s.name for s in run().shapes]
             and run().done >= run().pictures() and quiet(), end=90.0):
        return "again"
    a = _state_at(40)
    check("shown again: the same ground", all(np.array_equal(a.get(q), t) for q, t in S["whole"].items()))
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["file"])
    ob = named("BUCKET")
    bpy.data.objects.remove(ob)
    undo_push("Bucket deleted")
    return 0.5


@step
def s_deleted():
    if later("the ground without the bucket", lambda: run() is not None and run().film is not None
             and "BUCKET" not in [s.name for s in run().shapes] and run().done >= run().pictures() and quiet(), end=90.0):
        return "again"
    check("a deleted part: the others go on digging", "SHARE" in [s.name for s in run().shapes] and drawn_ok(),
          str(run().said))
    grab("7_deleted.png")
    key("Z", "z", ctrl=True)
    return 0.8


@step
def s_open():
    if later("Ctrl+Z brings the bucket back", lambda: run() is not None and run().film is not None
             and "BUCKET" in [s.name for s in run().shapes] and run().done >= run().pictures() and quiet(), end=90.0):
        return "again"
    check("Ctrl+Z: the bucket digs again", drawn_ok())
    with override():
        bpy.ops.wm.open_mainfile(filepath=S["file"])
    return 1.0


@step
def s_opened():
    if later("opened: the ground is worked out by itself", lambda: run() is not None and run().film is not None
             and run().done >= run().pictures() and quiet(), end=90.0):
        return "again"
    a = _state_at(40)
    check("opened again: the same ground, to the bit", a.keys() == S["whole"].keys()
          and all(np.array_equal(a[q], S["whole"][q]) for q in a) and drawn_ok())
    with override():
        bpy.ops.fresing.anim_clear("EXEC_DEFAULT", True)
    return 0.8


@step
def s_cleared():
    if later("the animation is off", lambda: run() is not None and run().film is None and quiet()):
        return "again"
    check("Clear the animation: the ground starts smooth again", run().sim is not None and dug() < S["dug"] and drawn_ok(),
          f"{dug():.2f} m3")
    s = scene().fresing.soil
    s.show = False
    return 0.6


@step
def s_off():
    if later("the ground is off", quiet):
        return "again"
    check("switched off: nothing of it is shown", nothing_shown())
    scene().fresing.soil.show = True
    return 0.8


@step
def s_all_off():
    if later("on again", lambda: run().sim is not None and quiet()):
        return "again"
    check("on again: it is there", drawn_ok() and not run().said, str(run().said))
    s = scene().fresing.soil
    with override():
        while len(s.parts):
            s.parts_index = 0
            bpy.ops.fresing.soil_remove("EXEC_DEFAULT", True)
    return 0.8


@step
def s_end():
    if later("no part left", quiet):
        return "again"
    check("the last part off: the ground is gone", nothing_shown())
    done()


def done():
    bpy.context.preferences.system.use_region_overlap = S["overlap"]
    failed = [r for r in RESULTS if not r[1]]
    log(f"UITEST DONE: {len(RESULTS) - len(failed)} passed, {len(failed)} failed of {len(RESULTS)}")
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
