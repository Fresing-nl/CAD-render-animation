"""Real-app test, task 0535: the lesson "Lay vessel" from an empty project to the end, then Save → Open → Build again.

* Build it yourself on "lay" (``fresing.learn_start``): a new project with the plain lay line (test_lay_lesson.step: no
  quadrant), the lesson at step 2;
* each step not done before and done after Do it for me (``fresing.lesson_do`` = the step's own button / the function
  its clicks end in), the lesson going on by itself: the arm's joint, ONE cable from the carousel, into the sea, both
  tensioners grip, the Run motor step "Lay", the camera at the touch-down (picture ``lesson_lay.png`` at 2560 px for
  the guide, the lesson card beside the view through that camera; task 0716: before Build), Build & play (timed), the
  Draft picture in the queue;
* the project saved, opened again, built again (timed): the lay is built, both grips are there, Build keeps the
  touch-down camera (task 0716) and it has the touch-down in its picture at the first and the last frame; nothing of the lesson left running.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/lay xvfb-run -a -s "-screen 0 2560x1440x24" \\
        blender -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_lesson_lay.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "lessonlay",
    "checks": 38,
    "run": "app",
    "about": ('Real app: the lesson "Lay vessel" from an empty project – each of its 10 steps by Do it for me (the '
              "arm's joint, one cable from the carousel, into the sea, both tensioners grip, the lay, the touch-down "
              "camera, Build, a Draft picture, a larger Min. bend tried and the pull read along the cable), then Save, Open, Build again (ui_test_lesson_lay.py)"),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lesson_lay"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lesson_lay.log"), "w")
RESULTS = []
S = {}
STEPS = []
KEPT = {}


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


def lay():
    return mod("blender.lessons.lay")


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return (win, area, next(r for r in area.regions if r.type == "WINDOW"),
            next(r for r in area.regions if r.type == "UI"))


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def redraw():
    for area in ui()[0].screen.areas:
        area.tag_redraw()


def wait_until(name, cond, seconds=60.0):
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
        redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


# ---------------------------------------------------------------------------

@step
def s_setup():
    prefs = bpy.context.preferences
    KEPT.update(overlap=prefs.system.use_region_overlap)
    prefs.system.use_region_overlap = False
    win = ui()[0]
    win.event_simulate(type="ESC", value="PRESS", x=win.width // 2, y=win.height // 2)     # the splash
    win.event_simulate(type="ESC", value="RELEASE", x=win.width // 2, y=win.height // 2)
    check("the lay lesson is in the Learn window's sample projects",
          "lay" in les().LESSONS and "lay" in mod("blender.tour").SETS and len(les().LESSONS["lay"].steps) == 10)
    return 1.0


@step
def s_start():
    with override():
        r = bpy.ops.fresing.learn_start(lesson="lay", mode="BUILD")
    check("Build it yourself starts on Lay vessel", r == {"FINISHED"}, r)
    return 1.0


wait_until("a new project with the plain lay line, the lesson at step 2",
           lambda: les().running() and les().state()["step"] == 1 and bpy.context.scene.fresing.model_count > 0, 90)


@step
def s_no_quadrant():
    names = {o.get("fr_name") for o in bpy.context.scene.objects}
    check("the imported line has no quadrant (the lay only)", "CABLE COIL" in names and "QUADRANT" not in names
          and "QUADRANT PEDESTAL" not in names)
    return 0.3


def _do(k):
    """Step k (1-based): not done before, Do it for me, done after, the lesson goes on."""
    def fn():
        sc = bpy.context.scene
        st = les().step()
        check(f"step {k} '{st.title if st else '?'}' waits, not done yet",
              st is not None and les().state()["step"] == k - 1 and not les().is_done(sc, st), les().state())
        t = time.time()
        with override():
            r = bpy.ops.fresing.lesson_do()
        S[f"t{k}"] = time.time() - t
        log(f"step {k}: Do it for me {S[f't{k}']:.2f} s")
        if r != {"FINISHED"} or les().state().get("failed"):
            log("FAILED", les().state())
        return 0.5
    fn.__name__ = f"s_do_{k}"
    STEPS.append(fn)
    wait_until(f"step {k} done, the lesson goes on", lambda: les().state()["step"] >= k or les().step() is None, 30)


for _k in range(2, 8):
    _do(_k)


@step
def s_picture():
    """The guide's picture: the whole window (2560 px) with the lesson card beside the view through the touch-down
    camera (task 0716: step 7, before Build)."""
    sc = bpy.context.scene
    check("the camera at the touch-down sees it (cut-away on)", sc.fresing.sea_cutaway
          and sc.camera is not None and sc.camera.name == lay().CAMERA and lay().sees(sc, sc.camera, lay().touchdown(sc)))
    redraw()
    return 1.5


@step
def s_picture_take():
    path = os.path.join(OUT, "lesson_lay.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    check("the guide's picture is taken", os.path.isfile(path) and os.path.getsize(path) > 50_000, path)
    return 0.3


_do(8)


@step
def s_after_build():
    sc = bpy.context.scene
    L = lay()
    check("both tensioners grip the ONE cable", L.grips(sc) == ["Tensioner 1", "Tensioner 2"]
          and len(sc.fresing.cables) == 1, L.grips(sc))
    check("the lay is built", sc.fresing.anim_baked == L.ANIM, sc.fresing.anim_baked)
    log(f"Build & play (Do it for me of step 8): {S['t8']:.2f} s")
    return 0.5


_do(9)


@step
def s_try_mbr():
    """Task 0532d: the user types a larger Min. bend – the warning names the stations under it, the tightest first –
    and the fold Along the cable shows the pull at each station."""
    sc = bpy.context.scene
    paths, ui_paths = mod("blender.paths"), mod("blender.ui_paths")
    L = lay()
    it = L.cable(sc)
    t = time.time()
    it.mbr = 1.5
    bpy.context.view_layer.update()
    S["t_mbr"] = time.time() - t
    log(f"Min. bend 1.5 m typed after Build: {S['t_mbr']:.2f} s")
    it = paths.find(sc, L.cable(sc).name)
    words = it.problem
    check("a larger Min. bend: the warning names the tightest station first",
          "smallest bend" in words and "Carousel" in words, words)
    v = ui_paths.along_view(sc, it)
    reds = [r[0] for r in v["rows"] if r[3]]
    check("the fold Along the cable: the stations under 1.5 m are red, in order along the cable",
          reds[:3] == ["the inner turns on 'Carousel'", "'GUIDE SHEAVE'", "'INLET CHUTE'"], reds)
    pulls = [r[2] for r in v["rows"]]
    check("the fold shows the pull at each station, the tensioners' share too",
          v["pulls"] and pulls[-1] != "–" and any("holds" in p for p in pulls), pulls)
    return 0.5


_do(10)


@step
def s_end():
    sc = bpy.context.scene
    check("a Draft picture waits in the queue", [(j.kind, j.quality) for j in sc.fresing.queue] == [("STILL", "draft")],
          [(j.kind, j.quality) for j in sc.fresing.queue])
    check("the lesson is at its end", les().step() is None, les().state())
    with override():
        bpy.ops.fresing.lesson_stop()
    check("nothing of the lesson runs after Stop", les().handlers_left() == [], les().handlers_left())
    S["path"] = os.path.join(OUT, "Lay vessel é.blend")
    with override():
        r = bpy.ops.wm.save_as_mainfile(filepath=S["path"])
    check("Save", r == {"FINISHED"}, r)
    return 1.0


@step
def s_open():
    r = bpy.ops.wm.open_mainfile(filepath=S["path"])
    check("Open", r == {"FINISHED"}, r)
    return 2.0


@step
def s_build_again():
    sc = bpy.context.scene
    L = lay()
    check("after Open: one cable, both grips, the camera", len(sc.fresing.cables) == 1
          and L.grips(sc) == ["Tensioner 1", "Tensioner 2"] and bpy.data.objects.get(L.CAMERA) is not None)
    t = time.time()
    with override():
        r = bpy.ops.fresing.anim_build()
    S["t_again"] = time.time() - t
    log(f"Build again after Open: {S['t_again']:.2f} s")
    check("Build again", r == {"FINISHED"} and sc.fresing.anim_baked == L.ANIM, (r, sc.fresing.anim_baked))
    check("Build keeps the touch-down camera (made before the first Build, task 0716 – no Use camera)",
          sc.camera is not None and sc.camera.name == L.CAMERA, sc.camera.name if sc.camera else None)
    seen = []
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        seen.append(L.sees(sc, sc.camera, L.touchdown(sc)))
    check("the touch-down in its picture at the first and the last frame", all(seen), seen)
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    if KEPT:
        bpy.context.preferences.system.use_region_overlap = KEPT["overlap"]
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
