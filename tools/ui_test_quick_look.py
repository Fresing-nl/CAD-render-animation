"""Real-app test, task 0513: Quick look, a piece of the film, the time first, 4:5.

The crane, a camera and an animation of 3 s (a camera orbit) at 4:5. Make > Animation's Quick look records the 3D view's
own drawing as an MP4 in the Renders folder: the whole film, then only the piece 0.5 – 1.5 s (its frames exactly) – and
the 3D view is put back as it was (shading, camera view, overlays). Then the time first (FRESING_ESTIMATE_TEST=1, as
the user's click): a Draft video queued says "about … on this PC"; the same video at Final 1080p asks Start / Make it
smaller / Cancel (a question waits, nothing is queued); "Draft" from the question sets Draft and starts it again with
the new time. Times are logged (the quick look's seconds).

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_quick_look.py
ui_test_quick_look.log goes to $UITEST_OUT (default ~/fresing_ui_test_quick_look).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "quicklook",
    "checks": 33,
    "run": "app",
    "about": ('Real app: Quick look records the 3D view as an MP4 in the Renders folder – the whole 4:5 film (540 px), '
              'then only the piece 0.5 – 1.5 s (exactly its frames), in seconds, the 3D view put back; a Draft video '
              'queued says its time, the same at Final 1080p asks first and Make it smaller > Draft sets Draft '
              '(ui_test_quick_look.py)'),
}

import os
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_quick_look"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_quick_look.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
RESULTS = []
S = {}
TMP = tempfile.mkdtemp(prefix="fr_quick é ")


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


def view_state():
    _w, area, _r = view()
    sp = area.spaces.active
    return (sp.region_3d.view_perspective, sp.shading.type, sp.overlay.show_overlays, sp.show_gizmo,
            bpy.context.scene.frame_start, bpy.context.scene.frame_end, bpy.context.scene.render.resolution_x,
            bpy.context.scene.render.filepath)


def frames_of(path):
    clip = bpy.data.movieclips.load(path)
    try:
        return clip.frame_duration, tuple(clip.size)
    finally:
        bpy.data.movieclips.remove(clip)


def anim():
    s = bpy.context.scene.fresing
    return s.animations[s.animations_index]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=30.0):
    def fn():
        if "t_wait" not in S:
            S["t_wait"] = time.time()
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


wait_until("the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


@step
def s_project():
    import math
    sc = bpy.context.scene
    s = sc.fresing
    s.use_gpu = False
    s.out_folder = os.path.join(TMP, "Renders")
    with override():
        bpy.ops.fresing.camera_add()
        bpy.ops.fresing.anim_add()
    a = anim()
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.camera_mode, b.orbit_angle = "CAMERA", 0.0, 3.0, "ORBIT", math.radians(40)
    a.fps, a.out_format, a.out_resolution, a.quality, a.video = "24", "upright", "preview", "draft", "MP4"
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "quick project.blend"))
    mod("blender.animation").bake(sc, a)              # Build sets the timeline to the film: the view state after it
    S["view"] = view_state()
    S["t"] = time.time()
    with override():
        r = bpy.ops.fresing.make_quick_look(name=a.name)
    S["took"] = time.time() - S["t"]
    check("Quick look runs", r == {"FINISHED"}, f"{r} {s.last_message}")
    return 0.5


@step
def s_whole():
    sc = bpy.context.scene
    path = sc.fresing.last_quick_look
    log(f"quick look of the whole film: {S['took']:.1f} s – {sc.fresing.last_message}")
    check("an MP4 in the Renders folder", os.path.isfile(path) and os.path.dirname(path) == sc.fresing.out_folder
          and path.endswith("_quick_look.mp4"), path)
    a = anim()
    frames = mod("blender.animation").frame_of(a, mod("blender.animation").length_seconds(a))
    n, size = frames_of(path)
    check("every frame of the film, 4:5 at 540 px", n == frames and size == (540, 676), f"{n}/{frames} {size}")
    check("the 3D view is put back", view_state() == S["view"], f"{view_state()} != {S['view']}")
    a.piece_on = True
    a.piece_from, a.piece_to = 0.5, 1.5
    S["t"] = time.time()
    with override():
        r = bpy.ops.fresing.make_quick_look(name=a.name)
    S["took"] = time.time() - S["t"]
    check("Quick look of the piece runs", r == {"FINISHED"}, str(r))
    return 0.5


@step
def s_piece():
    sc = bpy.context.scene
    path = sc.fresing.last_quick_look
    log(f"quick look of the piece (already built): {S['took']:.1f} s")
    check("in seconds", S["took"] < 30, f"{S['took']:.1f} s")
    first, last = mod("blender.queue").piece_of(anim())
    n, _size = frames_of(path)
    check("only the piece's frames", path.endswith("_quick_look_0.5-1.5s.mp4") and n == last - first + 1 == 24,
          f"{os.path.basename(path)} {n} frames, piece {first} – {last}")
    check("the 3D view is put back", view_state() == S["view"], f"{view_state()} != {S['view']}")
    return 0.3


# ---- task 0852c: the click runs a job – progress, Cancel, Esc, the quick way, the user's own view ------------------

def job():
    return mod("blender.quick_look").RUN["job"]


def click(name=""):
    with override():
        return bpy.ops.fresing.make_quick_look("INVOKE_DEFAULT", True, name=name or anim().name)


def leftovers():
    import glob
    now = set(glob.glob(os.path.join(tempfile.gettempdir(), "quick_look_*")))
    return sorted(now - S.setdefault("before", now))


@step
def s_job():
    sc = bpy.context.scene
    ql = mod("blender.quick_look")
    path = sc.fresing.last_quick_look
    S["old"] = (path, os.path.getsize(path), os.path.getmtime(path))
    leftovers()                                       # what an older, stopped run left is not this one's
    check("without a graphics card the button draws Solid", not ql.no_card() or ql.look_now(bpy.context) == "SOLID",
          f"{ql.window_kind()} {ql.look_now(bpy.context)}")
    sc.frame_set(7)
    sp = view()[1].spaces.active
    sp.shading.type = "MATERIAL"
    sp.region_3d.view_perspective = "PERSP"
    S["view"], S["seen"], S["t"] = view_state(), [], time.time()
    r = click()
    check("the click starts a job", r == {"RUNNING_MODAL"} and job() is not None, str(r))
    return 0.05


@step
def s_job_runs():
    j = job()
    if j is not None:
        S["seen"].append((j.text, view_state()[0], mod("blender.queue").busy_job(bpy.context.scene)))
        return "again" if time.time() - S["t"] < 60 else 0.1
    words = [t for t, _v, _b in S["seen"]]
    log("the job said:", words[::6][:12])
    check("it says how far it is and how long it takes", any(" of 24, about " in t and t.endswith(" left") for t in words),
          str(words[-2:]))
    check("the user's own view stays his while it runs", {v for _t, v, _b in S["seen"]} == {"PERSP"})
    check("other long jobs and the save know that it runs", {b for _t, _v, b in S["seen"]} == {"Quick look"})
    sc = bpy.context.scene
    n, _size = frames_of(sc.fresing.last_quick_look)
    check("the job made the same piece", n == 24 and "24 frames in Solid" in sc.fresing.last_message,
          f"{n} {sc.fresing.last_message}")
    check("frame, view and shading as before", view_state() == S["view"] and sc.frame_current == 7,
          f"{view_state()} != {S['view']}, frame {sc.frame_current}")
    path = sc.fresing.last_quick_look
    S["old"] = (path, os.path.getsize(path), os.path.getmtime(path))
    return 0.3


def cancelled(how):
    sc = bpy.context.scene
    path, size, when = S["old"]
    check(f"{how}: no half film, the older one still there",
          job() is None and (os.path.getsize(path), os.path.getmtime(path)) == (size, when)
          and not os.path.exists(path + ".part") and not leftovers(), f"{sc.fresing.last_message} {leftovers()}")
    check(f"{how}: frame, view and shading as before", view_state() == S["view"] and sc.frame_current == 7,
          f"{view_state()} != {S['view']}, frame {sc.frame_current}")


@step
def s_cancel():
    click()
    S["t"] = time.time()
    return 0.2


@step
def s_cancel_pressed():
    if job() is not None and not job().progress and time.time() - S["t"] < 20:
        return "again"
    check("it runs when Cancel is pressed", job() is not None and 0 < job().progress < 1)
    with override():
        bpy.ops.fresing.quick_look_cancel()
    S["t"] = time.time()
    return 0.2


@step
def s_cancelled():
    if job() is not None and time.time() - S["t"] < 20:
        return "again"
    cancelled("Cancel")
    click()
    S["t"] = time.time()
    return 0.2


@step
def s_esc():
    if job() is not None and not job().progress and time.time() - S["t"] < 20:
        return "again"
    win, area, _r = view()
    for v in ("PRESS", "RELEASE"):
        win.event_simulate(type="ESC", value=v, x=area.x + 300, y=area.y + 300)
    S["t"] = time.time()
    return 0.2


@step
def s_esc_done():
    if job() is not None and time.time() - S["t"] < 20:
        return "again"
    cancelled("Esc")
    q = mod("core.quick_look")
    S["long"], q.LONG = q.LONG, 0.01                       # every Quick look is a long one now
    with override():
        bpy.ops.fresing.quick_look_look(look="MATERIAL")
    check("the picked look is the button's", mod("blender.quick_look").look_now(bpy.context) == "MATERIAL")
    click()
    S["t"] = time.time()
    return 0.2


@step
def s_long():
    j = job()
    if j is not None and not j.offer and time.time() - S["t"] < 90:
        return "again"
    check("a long one says so", j is not None and j.offer.startswith("This takes about "), j.offer if j else "no job")
    log("offer:", j.offer if j else "", "| solid:", j.solid_seconds if j else "")
    S["offered"] = j is not None and j.solid_seconds is not None
    check("without a graphics card it offers Solid", S["offered"] or not mod("blender.quick_look").no_card())
    if S["offered"]:
        with override():
            bpy.ops.fresing.quick_look_solid()
    S["t"] = time.time()
    return 0.2


@step
def s_long_done():
    if job() is not None and time.time() - S["t"] < 90:
        return "again"
    s = bpy.context.scene.fresing
    n, _size = frames_of(s.last_quick_look)
    check("started again in Solid, a whole film", n == 24 and (not S["offered"] or "in Solid" in s.last_message),
          s.last_message)
    mod("core.quick_look").LONG = S["long"]
    mod("blender.quick_look").pick_look(None)
    with override():
        bpy.ops.ed.undo_push(message="Ready")
        bpy.context.scene.frame_set(9)
        bpy.ops.ed.undo_push(message="Ready too")
    click()
    S["t"] = time.time()
    return 0.2


@step
def s_undo_menu():
    if job() is not None and not job().progress and time.time() - S["t"] < 20:
        return "again"
    check("it runs when Undo is picked in the menu", job() is not None and 0 < job().progress < 1)
    with override():
        bpy.ops.ed.undo()                                 # Edit > Undo: Ctrl+Z itself is kept away while it runs
    S["t"] = time.time()
    return 0.2


@step
def s_undone():
    if job() is not None and time.time() - S["t"] < 20:
        return "again"
    s = bpy.context.scene.fresing
    check("an undo ends it with its words, no crash", job() is None and "Undo" in s.last_message
          and not leftovers() and view_state()[1] == "MATERIAL", f"{s.last_message} {view_state()} {leftovers()}")
    return 0.3


@step
def s_time_first():
    os.environ["FRESING_ESTIMATE_TEST"] = "1"         # the test's calls count as the user's clicks
    a = anim()
    a.piece_on = False
    s = bpy.context.scene.fresing
    before = len(s.queue)
    S["t"] = time.time()
    with override():
        r = bpy.ops.fresing.queue_add("INVOKE_DEFAULT", kind="ANIMATION", name=a.name, start=False)
    took = time.time() - S["t"]
    log(f"measured and queued in {took:.1f} s: {s.last_message}")
    est = mod("blender.estimate")
    log("measured:", [v[1] for v in est._CACHE.values()])
    words = est.last_words("VIDEO:" + a.name)
    check("the video's time is worked out", words.endswith("on this PC"), words)
    queued = r == {"FINISHED"} and len(s.queue) == before + 1 and (words in s.last_message or words.startswith("under"))
    # a slow runner (measured 3x slower than the web machine on one of them) makes even the Draft film take over an
    # hour: then asking first is the right answer, with nothing queued
    asked = r == {"CANCELLED"} and len(est._PENDING) == 1 and len(s.queue) == before
    check("the Draft video is queued and says its time (or asks first when over an hour here)", queued or asked,
          f"{r} {s.last_message} – {words}")
    if len(s.queue) > before:
        s.queue.remove(len(s.queue) - 1)
    est._PENDING.clear()
    a.quality, a.out_resolution = "final", "hd"       # 73 frames of Final 1080p on the CPU: hours
    with override():
        r = bpy.ops.fresing.queue_add("INVOKE_DEFAULT", kind="ANIMATION", name=a.name, start=False)
    S["pending"] = dict(est._PENDING)
    log(f"Final 1080p: {est.last_words('VIDEO:' + a.name)}")
    check("a video over an hour asks first", r == {"CANCELLED"} and len(S["pending"]) == 1 and len(s.queue) == before,
          f"{r} {S['pending']} {len(s.queue)}")
    return 1.0


@step
def s_smaller():
    s = bpy.context.scene.fresing
    a = anim()
    token = next(iter(S["pending"]), "")
    names = [c.key for c in mod("blender.estimate").choices(bpy.context.scene, S["pending"][token])] if token else []
    check("Make it smaller offers Draft and half size", names[:2] == ["DRAFT", "HALF"], str(names))
    with override():
        r = bpy.ops.fresing.make_smaller(token=token, what="DRAFT")
    log(f"after Draft: {s.last_message}")
    est = mod("blender.estimate")
    check("Draft from the question, then the new time", r == {"FINISHED"} and a.quality == "draft"
          and (len(s.queue) == 1 or est._PENDING), f"{r} {a.quality} {len(s.queue)} {est.last_words('VIDEO:' + a.name)}")
    return 1.0


@step
def s_finish():
    os.environ.pop("FRESING_ESTIMATE_TEST", None)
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
