"""Real-app test, task 0822: the picture's window and the file always agree.

The crane, a camera, a saved project, small Draft pictures. Render image and Render this view to a normal end: the
window's row names the file that is there, also after Ctrl+Z. A folder that refuses: the picture is in the rescue
folder and the line says so. Both refused: "Not saved: …"; Save picture… writes the same picture as the normal save. The
timer held back: the window starts it again; the timer held back for good: the next mouse move saves. (Esc and the ✕ with
real X events: ``ui_test_render_stop.py``.)

FR_SAVED_LONG=<seconds>: only one Render this view that takes at least that long (by hand: the 5-minute check).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/saved xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_render_saved.py
"""

META = {
    "key": "rendersaved",
    "checks": 17,
    "run": "app",
    "about": ("Real app: the picture's window and the file agree – Render image, Render this view, Ctrl+Z after it, a "
              "folder that refuses, both folders refused + Save picture… (a name that is there: it asks), the timer held back (ui_test_render_saved.py)"),
}

import importlib
import os
import subprocess
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_render_saved"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_render_saved.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
LONG = float(os.environ.get("FR_SAVED_LONG", "0") or 0)
TMP = tempfile.mkdtemp(prefix="fr_saved é ")
RESULTS, S = [], {}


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
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def ov():
    win, area, region = mod("blender.ops_setup").main_view(bpy.context)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region)


def words():
    return mod("blender.quiet").render_words(bpy.context.scene)


def note():
    return mod("blender.last_picture").note(bpy.context.scene)


def running():
    return mod("blender.ops_main").running() or bpy.app.is_job_running("RENDER")


def browser():
    """(window, area) of the open file window, or (None, None)."""
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "FILE_BROWSER":
                return w, a
    return None, None


def window_open():
    return bool(list(mod("blender.quiet").render_areas()))


def render(view=False):
    with ov():
        if view:
            return bpy.ops.fresing.render_view("EXEC_DEFAULT", True, quality="draft", size="PICTURE", shape="PICTURE",
                                               light="SCENE", denoise=True, file_type="PNG", folder="")
        return bpy.ops.fresing.render("EXEC_DEFAULT", True)


def pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    px = np.array(img.pixels[:])
    bpy.data.images.remove(img)
    return px


def files():
    return sorted(os.path.join(d, f) for d, _s, fs in os.walk(TMP) for f in fs if f.endswith((".png", ".jpg")))


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def flow():
    """The test as one generator: ``yield seconds`` waits, ``yield function`` waits until it is true (at most 240 s)."""
    win = bpy.context.window_manager.windows[0]
    for v in ("PRESS", "RELEASE"):
        win.event_simulate(type="ESC", value=v, x=30, y=300)             # the splash swallows keys
    yield 1.0
    with ov():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    yield lambda: bpy.context.scene.fresing.model_count > 0
    s = bpy.context.scene.fresing
    s.use_gpu = False
    s.out_format, s.quality = "custom", "draft"
    s.out_custom_w, s.out_custom_h = 320, 180
    s.background, s.background_color = "COLOR", (0.7, 0.2, 0.1)
    main = mod("blender.ops_main")
    R = mod("blender.render")
    with ov():
        bpy.ops.fresing.camera_add()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "crane é.blend"))
        bpy.ops.ed.undo_push(message="Ready")
    yield 0.5
    if LONG:
        s.out_custom_w, s.out_custom_h = 1000, 632
        t = time.time()
        with ov():
            bpy.ops.fresing.render_view("EXEC_DEFAULT", True, quality="final", size="PICTURE", shape="PICTURE",
                                        light="SCENE", denoise=True, file_type="PNG", folder="")
        yield 2.0
        yield lambda: not running()
        took = time.time() - t
        w = words()
        check(f"a render of {took:.0f} s is saved", took >= LONG and w[0].startswith("Saved: ")
              and os.path.isfile(w[2]), str(w))
        return

    # --- a normal end, and Ctrl+Z after it ---
    seen = set()
    for view in (False, True):
        what = "Render this view" if view else "Render image"
        render(view)
        yield 0.5
        while running():
            seen.add(words()[0])
            yield 0.05
        w = words()
        check(f"{what}: the window names the file, and it is there", w[0].startswith("Saved: ") and os.path.isfile(w[2])
              and window_open(), str(w))
        yield 0.6
        check(f"{what}: Blender's text over the picture is off", all(
            not a.spaces.active.overlay.show_text_info for _w, a in mod("blender.quiet").render_areas()))
        S["normal" if not view else "view"] = w[2]
    check("never 'The rendered picture' while it is not saved yet", "The rendered picture" not in seen
          and "Saving the picture…" in seen, str(sorted(seen)))
    with ov():
        bpy.ops.ed.undo_push(message="After")
        bpy.ops.ed.undo()                      # back to "Ready": the project as it was before both pictures
    yield 0.5
    s = bpy.context.scene.fresing
    check("after Ctrl+Z the window still names the saved file", words()[2] == S["view"] and not note().startswith(
        "Rendering"), f"{words()}; project says '{s.last_render}'; note '{note()}'")
    if bpy.context.scene.camera is None:
        with ov():
            bpy.ops.fresing.camera_add()

    # --- folders that refuse ---
    blocked = os.path.join(TMP, "a file, no folder")
    open(blocked, "w").close()
    rescue = os.path.join(TMP, "Pictures", "Fresing Render")
    keep = R.rescue_dir
    R.rescue_dir = lambda: rescue
    s.out_folder = os.path.join(blocked, "sub")
    render()
    yield 0.5
    yield lambda: not running()
    w = words()
    check("a folder that refuses: the picture is in the other folder", os.path.dirname(w[2]) == rescue
          and os.path.isfile(w[2]), str(w))
    check("… and the line says so", "did not take it" in note(), note())
    R.rescue_dir = lambda: os.path.join(blocked, "too")
    before = files()
    render()
    yield 0.5
    yield lambda: not running()
    yield 0.5
    check("both refused: the window says Not saved and why", words()[0].startswith("Not saved: ") and files() == before,
          str(words()))
    check("… and offers Save picture…", bpy.ops.fresing.save_picture.poll())
    shot("not_saved")
    by_hand = os.path.join(TMP, "by hand.png")
    with ov():
        bpy.ops.fresing.save_picture("EXEC_DEFAULT", filepath=by_hand)
    a, b = pixels(w[2]), pixels(by_hand)
    check("Save picture… writes the picture the normal save writes", a.shape == b.shape and abs(a - b).max() < 0.02,
          f"largest difference {abs(a - b).max():.4f}")
    check("… and the window names it", words()[2] == by_hand and not bpy.ops.fresing.save_picture.poll(), str(words()))

    # --- task 0835b: Save picture… in the file window with the name of a picture that is there, typed without .png ---
    render()
    yield 0.5
    yield lambda: not running()
    yield 0.5
    old = open(by_hand, "rb").read()
    with ov():
        bpy.ops.fresing.save_picture("INVOKE_DEFAULT")
    yield lambda: browser()[1] is not None
    yield 0.8
    w2, area = browser()
    area.spaces.active.params.directory = TMP.encode()
    area.spaces.active.params.filename = "by hand"
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=win.x + 900, y=win.y + 700)      # (the question opens there)
    yield 0.3
    with bpy.context.temp_override(window=w2, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
        bpy.ops.file.execute("INVOKE_DEFAULT")
    yield lambda: browser()[1] is None
    yield 1.5
    shot("that_name_is_there")
    check("Save picture… as \"by hand\" while by hand.png is there: nothing written yet",
          open(by_hand, "rb").read() == old and bpy.ops.fresing.save_picture.poll(), str(words()))
    for value in ("PRESS", "RELEASE"):
        bpy.context.window_manager.windows[0].event_simulate(type="RET", value=value, x=win.x + 400, y=win.y + 400)
    second = by_hand[:-4] + "_002.png"
    yield lambda: os.path.isfile(second)
    yield 0.5
    check("… the question's Save keeps both", open(by_hand, "rb").read() == old and words()[2] == second
          and pixels(second).shape == pixels(by_hand).shape, str(words()))
    R.rescue_dir = keep
    s.out_folder = ""

    # --- the timer held back ---
    render()
    yield 0.3
    bpy.app.timers.unregister(main._poll)
    yield lambda: not running()
    check("a lost timer: the window starts it again", os.path.isfile(words()[2]) and words()[2] != by_hand, str(words()))
    last = words()[2]
    tend, main.tend = main.tend, lambda: None
    render()
    yield 0.3
    bpy.app.timers.unregister(main._poll)
    yield lambda: not bpy.app.is_job_running("RENDER") and bool(main._RENDER_STATE.get("t_end"))
    yield main.LATE + 1.0
    check("no timer at all: the window says it is still saving", words()[0] == "Saving the picture…", str(words()))
    x, y = win.x + 400, win.y + 400
    for i in range(3):
        bpy.context.window_manager.windows[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 9 * i, y=y)
        yield 0.3
    main.tend = tend
    check("… and the next mouse move saves it", os.path.isfile(words()[2]) and words()[2] != last, str(words()))


FLOW = flow()


def tick():
    try:
        w = S.get("wait")
        if w is not None:
            if not w() and time.time() - S["t"] < max(240, LONG * 6):
                return 0.2
            if not w():
                check("waited in vain", False)
            S["wait"] = None
        got = next(FLOW)
        if callable(got):
            S["wait"], S["t"] = got, time.time()
            return 0.2
        return got
    except StopIteration:
        pass
    except Exception:  # noqa: BLE001
        log(traceback.format_exc())
        check("the test ran without an error", False)
    bad = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(bad)}/{len(RESULTS)} checks passed")
    bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=0.5)
    return None


bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
