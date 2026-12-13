"""Real-app test, task 0517: sales in one click.

The crane imported and sorted. Morning mist (a brochure button) sets the weather and a camera fitted to the model at a
three-quarter view; Overcast studio switches the weather off and sets the Product look. "+ New scheme from RAL
numbers…" opens its window with one row per paint group: RAL 5015 named, a wrong number refused (the window stays and
says why), then saved as a scheme with the queue's tick on – the project's colours unchanged. "Queue a picture in each
weather…" opens its window; Queue adds one picture per ticked weather, the open project unchanged. The three job cards
of What's next open their windows; "A picture in morning light" queues one picture (not started), "Make a part move"
with nothing selected says so. The Saved scenes box lists what Use sets.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_sales.py
ui_test_sales.log goes to $UITEST_OUT (default ~/fresing_ui_test_sales).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "sales",
    "checks": 20,
    "run": "app",
    "about": ('Real app: sales in one click (task 0517) – Morning mist sets the mist weather and a fitted brochure '
              'camera, Overcast studio the Product look from its own side; New scheme from RAL numbers… refuses a wrong'
              ' number in its window and saves RAL 5015 as a scheme (colours unchanged); Queue a picture in each '
              "weather… queues one picture per ticked weather; the job cards' windows (a picture queued, Make a part "
              'move with nothing selected says so); the Saved scenes box lists what Use sets (ui_test_sales.py)'),
}

import os
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_sales"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_sales.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
RESULTS = []
S = {}
TMP = tempfile.mkdtemp(prefix="fr_sales é ")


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
    return importlib.import_module(pkg() + ("." + name if name else ""))


def fw():
    return mod("blender.form_window")


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def invoke(idname, **kw):
    cat, _, name = idname.partition(".")
    with override():
        return getattr(getattr(bpy.ops, cat), name)("INVOKE_DEFAULT", **kw)


def ok(idname):
    with override():
        return bpy.ops.fresing.form_ok(form=idname)


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def wins(idname):
    return fw().windows(idname)


def colours():
    s = bpy.context.scene.fresing
    return [(g.name, g.material, str(g.color), g.mat_key) for g in s.groups]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=30.0):
    def fn():
        if "t_wait" not in S:
            S["t_wait"] = time.time()
        try:
            good = cond()
        except Exception:  # noqa: BLE001
            good = False
        if good or time.time() - S["t_wait"] > seconds:
            check(name, good, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    bpy.context.preferences.system.use_region_overlap = False
    return 1.0


@step
def s_import():
    s = bpy.context.scene.fresing
    s.use_gpu = False
    s.out_folder = TMP
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


wait_until("the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


@step
def s_sort():
    with override():
        r = bpy.ops.fresing.apply_rules()
    check("parts sorted into groups", r == {"FINISHED"} and len(bpy.context.scene.fresing.groups) > 0,
          str(len(bpy.context.scene.fresing.groups)))
    return 0.5


# ----- S4: brochure presets -----
@step
def s_brochure():
    sc = bpy.context.scene
    t = time.time()
    with override():
        r = bpy.ops.fresing.brochure("INVOKE_DEFAULT", preset="MORNING_MIST")
    dt = time.time() - t
    w = sc.fresing.weather
    cam = sc.camera
    log(f"Morning mist: {dt:.2f} s, weather {w.enabled} {w.preset} {w.hour}, camera {cam.name if cam else None}")
    check("Morning mist sets the weather (mist, 8 o'clock)", r == {"FINISHED"} and w.enabled and w.hour == 8.0
          and w.mist > 0.3, f"{w.preset} {w.mist:.2f}")
    check("…and a brochure camera that is the scene's camera", cam is not None
          and cam.name == mod("blender.sales").CAMERA)
    check("…and its button shows pressed", mod("blender.sales").brochure_matches(sc, "MORNING_MIST"))
    S["cam"] = tuple(round(v, 3) for v in cam.matrix_world.translation)
    redraw()
    return 1.0


@step
def s_studio():
    sc = bpy.context.scene
    with override():
        r = bpy.ops.fresing.brochure("INVOKE_DEFAULT", preset="OVERCAST_STUDIO")
    cams = [o for o in sc.objects if o.type == "CAMERA" and o.name.startswith(mod("blender.sales").CAMERA)]
    check("Overcast studio: no weather, the Product look, one brochure camera", r == {"FINISHED"}
          and not sc.fresing.weather.enabled and mod("blender.sales").brochure_matches(sc, "OVERCAST_STUDIO")
          and len(cams) == 1, str(len(cams)))
    moved = tuple(round(v, 3) for v in sc.camera.matrix_world.translation) != S["cam"]
    check("…seen from its own side", moved)
    return 0.5


# ----- S5: a scheme from RAL numbers -----
RAL = "fresing.scheme_from_ral"


@step
def s_ral_open():
    S["colours"] = colours()
    S["schemes"] = len(bpy.context.scene.fresing.schemes)
    invoke(RAL)
    return 0.5


wait_until("New scheme from RAL numbers… opens its window", lambda: len(wins(RAL)) == 1)


@step
def s_ral_bad():
    d = fw().data(RAL)
    groups = [g for g in d.groups.split("\n") if g]
    check("one row per paint group", len(groups) > 0, ", ".join(groups))
    S["ral_groups"] = groups
    d.ral_00 = "9999"
    r = ok(RAL)
    form = fw()._FORMS.get(RAL, {})
    check("a number that is not RAL Classic is refused; the window stays and says why", r == {"CANCELLED"}
          and len(wins(RAL)) == 1 and bool(form.get("error")), form.get("error", ""))
    return 0.5


@step
def s_ral_good():
    d = fw().data(RAL)
    d.ral_00 = "5015"
    check("RAL 5015 is named beside its field", "Sky blue" in mod("core.sales").ral_words(d.ral_00),
          mod("core.sales").ral_words(d.ral_00))
    d.name = "Sky blue crane"
    r = ok(RAL)
    s = bpy.context.scene.fresing
    sch = s.schemes[-1] if len(s.schemes) else None
    check("saved as a scheme, ticked for Every paint scheme", r == {"FINISHED"} and len(s.schemes)
          == S["schemes"] + 1 and sch.name == "Sky blue crane" and sch.queue_on, f"{r} {len(s.schemes)}")
    check("the project's own colours are unchanged", colours() == S["colours"])
    return 0.5


wait_until("the RAL window closes after Save", lambda: len(wins(RAL)) == 0, 10)


# ----- V6: a picture in each weather -----
EACH = "fresing.queue_weathers"


@step
def s_each_open():
    S["queue"] = len(bpy.context.scene.fresing.queue)
    S["weather"] = (bpy.context.scene.fresing.weather.enabled, bpy.context.scene.fresing.weather.preset)
    invoke(EACH)
    return 0.5


wait_until("Queue a picture in each weather… opens its window", lambda: len(wins(EACH)) == 1)


@step
def s_each_queue():
    d = fw().data(EACH)
    for name in fw().prop_names(fw().op_class(EACH)):
        if name.startswith("w_"):
            setattr(d, name, name in ("w_CLEAR_DAY", "w_NIGHT_SHIFT"))
    r = ok(EACH)
    s = bpy.context.scene.fresing
    added = len(s.queue) - S["queue"]
    check("two weathers ticked: two pictures queued", r == {"FINISHED"} and added == 2, f"{r} {added}")
    check("the open project's weather and look are unchanged",
          (s.weather.enabled, s.weather.preset) == S["weather"])
    while len(s.queue) > S["queue"]:
        s.queue.remove(len(s.queue) - 1)
    return 0.5


# ----- S7: job cards -----
JOB = "fresing.job_card"


@step
def s_job_picture_open():
    S["queue"] = len(bpy.context.scene.fresing.queue)
    invoke(JOB, job="PICTURE")
    return 0.5


wait_until("A picture in morning light opens its window", lambda: len(wins(JOB)) == 1)


@step
def s_job_picture():
    d = fw().data(JOB)
    d.when = "LATER"
    r = ok(JOB)
    s = bpy.context.scene.fresing
    check("…Queue adds one picture, not started", r == {"FINISHED"} and len(s.queue) == S["queue"] + 1,
          f"{r} {len(s.queue)}")
    check("…in morning light", s.weather.enabled and s.weather.hour == 8.0)
    while len(s.queue) > S["queue"]:
        s.queue.remove(len(s.queue) - 1)
    return 0.5


wait_until("the job window closes", lambda: len(wins(JOB)) == 0, 10)


@step
def s_job_move():
    for o in bpy.context.selected_objects:
        o.select_set(False)
    invoke(JOB, job="MOVE")
    return 0.5


wait_until("Make a part move opens its window", lambda: len(wins(JOB)) == 1)


@step
def s_job_move_nothing():
    r = ok(JOB)
    form = fw()._FORMS.get(JOB, {})
    check("…with nothing selected it says so and stays", r == {"CANCELLED"} and len(wins(JOB)) == 1
          and bool(form.get("error")), form.get("error", ""))
    fw().close(JOB)
    return 0.5


# ----- V7: what Use sets -----
@step
def s_use_box():
    sc = bpy.context.scene
    with override():
        r = bpy.ops.fresing.shot_save("EXEC_DEFAULT", name="Brochure shot")
    s = sc.fresing
    shot = next((x for x in s.shots if x.name == "Brochure shot"), None)
    lines = mod("blender.sales").use_lines(sc, shot) if shot else []
    log("Use sets:", " | ".join(lines))
    check("a scene saved", r == {"FINISHED"} and shot is not None, str(r))
    check("the box lists what Use sets: picture, weather, colours / pose / visibility",
          any(x.startswith("Picture:") for x in lines) and any(x.startswith("Background, weather:") for x in lines)
          and any("Colours" in x for x in lines), " | ".join(lines))
    return 0.5


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = True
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
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
sys.stdout.flush()
