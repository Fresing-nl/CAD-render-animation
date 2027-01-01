"""Real-app test, task 0859j: the lesson "Parts you can resize" in all three ways, on the test crane.

* Show me: the app does all 13 steps, Next by Next;
* Build it yourself: the beam and the bolts in every hole by real clicks and typing (a click inside one empty hole fills all four),
  Keep this part… and Save as STEP… by their buttons (the lesson counts them), the rest with Do it for me;
* View: the learning set's project is built and every stop's Go sets it up.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_lesson_parts.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_lesson_parts)."""

META = {
    "key": "lessonparts",
    "checks": 44,
    "run": "app",
    "about": ("Real app: the lesson Parts you can resize – Show me all 13 steps, Build it yourself with the beam and the bolts in every "
              "hole by real clicks, Keep and Save as STEP… counted, View's project and its stops (ui_test_lesson_parts.py)"),
}

import importlib
import os
import subprocess
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lesson_parts"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lesson_parts.log"), "w", encoding="utf-8")
RESULTS, STEPS, S, _i = [], [], {}, [0]
N = 13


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


def les():
    return mod("blender.lesson")


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def ev(t, value, xy, **kw):
    view()[0].event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def tap():
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])


KEYS = {" ": "SPACE", **{str(i): n for i, n in enumerate(
    ("ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE"))}}


def write(text):
    for c in text:
        ev(KEYS.get(c, c.upper()), "PRESS", S["xy"], unicode=c)
        ev(KEYS.get(c, c.upper()), "RELEASE", S["xy"])


def point_at(world, direction, distance):
    """The view looks along ``direction`` at ``world``; returns that point's window pixel."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = Vector(world)
    r3.view_rotation = Vector(direction).to_track_quat("-Z", "Y")
    r3.view_distance = distance
    r3.update()
    region = view()[2]
    co = view3d_utils.location_3d_to_region_2d(region, r3, Vector(world))
    return int(region.x + co.x), int(region.y + co.y)


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def step(fn):
    STEPS.append(fn)
    return fn


def wait(name, cond, seconds=90.0):
    def fn():
        S.setdefault("t_wait", time.time())
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok:
            check(name, True, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        if time.time() - S["t_wait"] > seconds:
            check(name, False, f"state {les().state()}")
            S.pop("t_wait")
            return 0.3
        for a in view()[0].screen.areas:
            a.tag_redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


@step
def s_setup():
    bpy.context.preferences.system.use_region_overlap = False
    _win, _area, region = view()
    S["xy"] = (region.x + 300, region.y + 300)
    ev("ESC", "PRESS", S["xy"])
    return 0.5


@step
def s_start_show():
    ev("ESC", "RELEASE", S["xy"])
    os.environ["FRESING_PRACTICE_DIR"] = tempfile.mkdtemp()
    os.environ["FRESING_LOCATIONS_FILE"] = os.path.join(tempfile.mkdtemp(), "locations.json")   # Keep: never in your folder
    mod("blender.locations").load()
    mod("blender.locations").set_mine_root(tempfile.mkdtemp())
    check("the lesson is in the Learn window's sample projects",
          "parts" in les().LESSONS and "parts" in mod("blender.tour").SETS and len(les().LESSONS["parts"].steps) == N)
    with override():
        r = bpy.ops.fresing.learn_start(lesson="parts", mode="SHOW")
    check("Show me starts", r == {"FINISHED"}, r)
    return 1.0


wait("a new project with the test crane, the lesson at step 2", lambda: les().running() and les().state()["step"] == 1
     and bpy.context.scene.fresing.model_count > 0)


def _show(k):
    wait(f"Show me does step {k + 1}", lambda: les().state()["phase"] == "done" and les().state()["step"] == k, 60)

    def nxt():
        if les().state().get("failed"):
            check(f"step {k + 1} without a failure", False, les().state()["failed"])
        with override():
            bpy.ops.fresing.lesson_next()
        return 0.4
    nxt.__name__ = f"next_{k + 1}"
    STEPS.append(nxt)


for _k in range(1, N):
    _show(_k)


@step
def s_show_end():
    sc = bpy.context.scene
    left = [st.title for st in les().LESSONS["parts"].steps if not les().is_done(sc, st)]
    check("Show me did every step", not left and les().step() is None, left)
    grab("show_end.png")
    with override():
        bpy.ops.fresing.lesson_stop()
        r = bpy.ops.fresing.learn_start(lesson="parts", mode="BUILD")
    check("Build it yourself starts", r == {"FINISHED"}, r)
    return 1.0


wait("Build it yourself: step 2 waits", lambda: les().running() and les().state()["step"] == 1
     and bpy.context.scene.fresing.model_count > 0 and mod("blender.ops_parts").RUNNING["hold"] is None)


def parts_of(kind):
    return mod("blender.lessons.parts").of(bpy.context.scene, kind)


def hand():
    return mod("blender.ops_parts").RUNNING["hold"]


def _pick(kind):
    def fn():
        mod("blender.panels").show_only(["FRESING_PT_parts", "FRESING_PT_lesson"])
        with override():
            bpy.ops.fresing.part_use(key="fresing:part:" + kind)
        return 1.2
    fn.__name__ = "pick_" + kind
    STEPS.append(fn)
    wait(f"{kind} hangs on the mouse", lambda: hand() is not None and hand().kind.id == kind, 30)


def _aim(world, direction, distance):
    def fn():
        S["px"] = point_at(world, direction, distance)
        return 0.8

    def go():
        move(S["px"])
        return 0.6
    STEPS.extend([fn, go])


# -- the beam: typed, clicked
_pick("beam")
_aim((1.9, 0.35, 0.5), (-1.1, 3.35, -3.5), 6.0)


@step
def s_beam_type():
    write("HEB 160 x 1200")
    return 2.0


@step
def s_beam_tap():
    move((S["xy"][0] + 1, S["xy"][1]))
    grab("beam_hand.png")
    tap()
    return 1.5


wait("the beam stands on the base, the lesson goes on", lambda: hand() is None and les().state()["step"] == 2 and len(parts_of("beam")) == 1, 30)


def _do(k, what):
    def fn():
        with override():
            r = bpy.ops.fresing.lesson_do()
        if r != {"FINISHED"} or les().state().get("failed"):
            log("FAILED", les().state())
        return 0.6
    fn.__name__ = f"do_{k}"
    STEPS.append(fn)
    wait(f"step {k} done ({what}), the lesson goes on", lambda: les().state()["step"] >= k or les().step() is None, 30)


_do(3, "longer")
_do(4, "a size that does not exist")

# -- a bolt in every hole: one click inside one empty hole
_pick("bolt_set")
_aim((0.113, 0.975, 0.53), (0.4, 0.0, -1.0), 1.2)


@step
def s_hole():
    h = hand()
    check("the mouse inside one empty hole takes all four", h.spot is not None and h.spot.how == "hole" and h.spot.s["n"] == 4,
          h.spot.words if h.spot else "nothing")
    grab("holes_hand.png")
    tap()
    return 2.0


wait("four bolts, the lesson goes on", lambda: hand() is None and les().state()["step"] == 5 and len(parts_of("bolt_set")) == 1, 30)

for _k, _what in ((6, "pipe"), (7, "motor"), (8, "gearbox"), (9, "turn"), (10, "gears")):
    _do(_k, _what)


@step
def s_keep():
    r = parts_of("beam")[0]
    mod("blender.ops_parts").select(bpy.context, r)
    with override():
        got = bpy.ops.fresing.part_keep("EXEC_DEFAULT", root=r.name, name="Lesson beam")
    check("Keep this part… keeps it", got == {"FINISHED"}, got)
    return 0.8


wait("step 11: keeping counts, the lesson goes on", lambda: les().state()["step"] >= 11, 30)
_do(12, "place again")


@step
def s_step_out():
    r = parts_of("beam")[0]
    mod("blender.ops_parts").select(bpy.context, r)
    path = os.path.join(OUT, "lesson beam.step")
    with override():
        got = bpy.ops.fresing.part_step("EXEC_DEFAULT", filepath=path)
    check("Save as STEP… writes a file", "CANCELLED" not in got, got)
    S["step_file"] = path
    return 1.0


wait("step 13: the STEP file counts, the lesson ends", lambda: les().step() is None and os.path.isfile(S["step_file"]), 60)


@step
def s_view():
    with override():
        bpy.ops.fresing.lesson_stop()
    grab("build_end.png")
    tour = mod("blender.tour")
    folder = tempfile.mkdtemp()
    launcher = mod("pccheck.ops").LAUNCHER                        # as the app makes the Learning hub
    run = subprocess.run([bpy.app.binary_path, "--background", "--python", launcher, "--", "tourbuild", folder, "only=parts"],
                         capture_output=True, text=True, errors="replace", timeout=500, check=False)
    S["folder"] = folder
    files = [f for _r, _d, fs in os.walk(folder) for f in fs if f.endswith(".blend")]
    check("View: the learning set's project is built", bool(files), (run.stdout or "")[-400:] if not files else files)
    return 1.0


@step
def s_view_open():
    path = next(os.path.join(r, f) for r, _d, fs in os.walk(S["folder"]) for f in fs if "Parts" in f and f.endswith(".blend"))
    bpy.ops.wm.open_mainfile(filepath=path)
    return 4.0


@step
def s_view_stops():
    tour = mod("blender.tour")
    for st in (s for s in tour.STOPS if s.set == "parts"):
        sc = bpy.context.scene
        with override():
            warn = tour.apply(st, sc)
            try:
                detail, ok = st.check(sc), not warn
            except Exception as exc:  # noqa: BLE001
                ok, detail = False, str(exc)
        check(f"View: stop '{st.title}'", ok, detail if ok else f"{detail} {warn}")
    grab("view.png")
    return 0.5


@step
def s_finish():
    bad = [n for n, ok, _d in RESULTS if not ok]
    log(f"RESULT {len(RESULTS) - len(bad)}/{len(RESULTS)} checks passed")
    if bad:
        log("FAILED:", "; ".join(bad))
    os._exit(1 if bad else 0)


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
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
