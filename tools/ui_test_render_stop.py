"""Real-app test, task 0444 (AI user tests B1 row 1, B2 rows 1 + 13, B3 row 19): a picture can be stopped.

A user stops a render with Esc over the picture or a click on the ✕ beside "Rendering… n %" at the bottom. Blender
started with ``--enable-event-simulate`` (as every real-app test here) ignores real key presses and clicks altogether
(measured: plain Blender's own render then never stops with a real Esc), and a *simulated* Esc / ✕ never stops a render,
Blender's own included (0441 method note 2, measured again here). So this script is two halves:

**The test** (started by ``ci_real_app.py``, with event simulation): the crane, a camera; the app's Render image starts
and no ``FRESING_OT_*`` modal operator sits on any window (the cause of 0439 row 1: the app's modal handler on the render
window in front of ``RENDER_OT_render``); a simulated Esc does to the app's render what it does to Blender's own. Then it
starts **the child** – the same app WITHOUT event simulation – and judges what the child measured:

**The child** (FR_RSTOP_CHILD = the results file): sends REAL X events with ``xdotool`` (installed by apt when missing):
Esc over the picture and a click on ✕, each against Blender's own ``render.render`` (the control) and the app's Render
image / Render this view at Final. Each must stop within 3 s; after the app's stop the status line says "Stopped –
nothing saved", no file was written, Render this view's camera is gone. Then a small Draft picture of the unsaved project
renders to its end: the status line showed the time left while it ran and "Saved to Pictures… (the project is not saved
yet)" after it; the next Make > Picture line names the expected time.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/rs xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_render_stop.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "renderstop",
    "checks": 30,
    "run": "app",
    "about": ('Real app: a picture can be stopped – no Fresing modal operator on the render window; with REAL X events '
              "(xdotool, a child app without event simulation) Esc over the picture and a click on ✕ stop Blender's own"
              ' render (the control), Render image and Render this view within 3 s; the line says "Stopped – nothing '
              'saved", no file; a Draft picture shows the time left and "Saved to Pictures…" (ui_test_render_stop.py)'),
}

import importlib
import json
import os
import shutil
import subprocess
import time
import traceback

import bpy

CHILD = os.environ.get("FR_RSTOP_CHILD", "")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_render_stop"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_render_stop%s.log" % ("_child" if CHILD else "")), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
THIS = os.path.abspath(__file__)
RESULTS = []
STOP_WITHIN = 3.0           # seconds from the last event to the end of Blender's render job (the brief: 3 s)
# Task 0487: Cycles stops at the end of the sample it is working on. At Final on a CPU runner ONE sample takes ~3 s
# (measured: 2.8-3.4 s on the 4-core web machine; the control's 3.3-3.9 s on GitHub were that sample), on the owner's
# RTX 3090 milliseconds. So a stop is also right when the Esc / ✕ came in before the next sample began (no new sample
# after it) and Blender ended the job within END_AFTER_SAMPLE of the sample in progress: what a user sees as "it
# stopped". The time a sample takes on this runner is in the check's line.
END_AFTER_SAMPLE = 1.0      # measured 0.13-0.18 s from the sample's end to "Cancelled"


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


def main_ov():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def fresing_modals():
    """Every Fresing modal operator running on any window (task 0444: none while the app's render runs)."""
    out = []
    for w in bpy.context.window_manager.windows:
        out += [op.bl_idname for op in w.modal_operators if op.bl_idname.upper().startswith("FRESING")]
    return out


def render_modals():
    return [[op.bl_idname for op in w.modal_operators] for w in bpy.context.window_manager.windows]


def start_render(kind, quality="final"):
    """kind: blender (the control: Blender's own render of the same scene), app (Render image), view (Render this
    view)."""
    sc = bpy.context.scene
    sc.fresing.quality = quality
    sc.fresing.use_gpu = False
    with main_ov():
        if kind == "blender":
            mod("blender.render").prepare_still(sc, sc.fresing, quality)
            return bpy.ops.render.render("INVOKE_DEFAULT")
        if kind == "view":
            return bpy.ops.fresing.render_view("EXEC_DEFAULT")    # task 0467: INVOKE opens its window
        return bpy.ops.fresing.render("INVOKE_DEFAULT")


TEST_STATS = {"line": "", "log": []}


def _test_stats(*args):
    text = next((a for a in args if isinstance(a, str)), "")
    if text:
        TEST_STATS["line"] = text
        TEST_STATS["log"].append((time.time(), text))


def sampling():
    """True once the render has started its samples (the user sees "n %" and presses Esc then)."""
    st = TEST_STATS["line"]
    return bpy.app.is_job_running("RENDER") and ("Sample" in st and "Sample 0/" not in st)


def stats_watch():
    """The test's own look at Blender's render stats (for the control and the app alike)."""
    TEST_STATS["line"] = ""
    TEST_STATS["log"] = []
    if _test_stats not in bpy.app.handlers.render_stats:
        bpy.app.handlers.render_stats.append(_test_stats)


def app_running():
    """The app's still still busy (its timer, or – before task 0444 – its modal operator waiting)."""
    om = mod("blender.ops_main")
    if hasattr(om, "running"):
        return om.running()
    return bpy.app.is_job_running("RENDER") or bpy.context.scene.get("fr_render_note", "").startswith("Rendering")


def left_words():
    return getattr(mod("blender.ops_main"), "time_left_words", lambda: "")()


def output_files():
    folder = mod("blender.render").default_output_dir(bpy.context.scene)
    return set(os.listdir(folder)) if os.path.isdir(folder) else set()


def view_cameras():
    mark = mod("blender.ops_render_view").VIEW_MARK
    return [o.name for o in bpy.data.objects if o.get(mark)]


# =====================================================================================================================
# the child: real X events
# =====================================================================================================================

def xdo(*args):
    r = subprocess.run(["xdotool", *args], capture_output=True, text=True, timeout=20)
    return r.stdout.strip()


def geometry(wid):
    g = dict(line.split("=", 1) for line in xdo("getwindowgeometry", "--shell", wid).splitlines() if "=" in line)
    return int(g["X"]), int(g["Y"]), int(g["WIDTH"]), int(g["HEIGHT"])


def x_windows():
    """(the main window's X id, the render window's) – by their titles."""
    main = render = None
    for wid in xdo("search", "--name", "Blender").split():
        name = xdo("getwindowname", wid)
        if name == "Blender Render":
            render = wid
        elif "Blender" in name:
            main = wid
    return main, render


def clear_status_bar():
    """No window manager here: the render window opens centred on the screen and may lie over the main window's status
    bar (where the ✕ is). Move it up, as a user drags it: its bottom above the status bar. Returns the centre of what
    shows of it (where Esc is pressed)."""
    main, render = x_windows()
    if render is None:
        w = bpy.context.window_manager.windows[-1]
        return w.x + w.width // 2, 300
    rx, ry, rw, rh = geometry(render)
    if main is not None:
        mx, my, mw, mh = geometry(main)
        bar_top = my + mh - 40
        if ry + rh > bar_top:
            ry = bar_top - rh
            xdo("windowmove", render, str(rx), str(ry))
    top = max(ry, 0)
    return rx + rw // 2, (top + ry + rh) // 2


def find_x():
    """The ✕ beside "Rendering… n %" in the main window's status bar: the rightmost light pixel of the bar's middle half
    (the progress text left of it, the app's own line and Blender's version far right)."""
    import numpy as np
    main, _render = x_windows()
    mx, my, mw, mh = geometry(main) if main else (0, 0, bpy.context.window_manager.windows[0].width,
                                                    bpy.context.window_manager.windows[0].height)
    bar = 26
    top = my + mh - bar
    p = os.path.join(OUT, "statusbar.rgb")
    subprocess.run(["import", "-window", "root", "-crop", f"{mw}x{bar}+{mx}+{top}", "+repage", "-depth", "8",
                    "rgb:" + p], check=False)
    subprocess.run(["convert", "-size", f"{mw}x{bar}", "-depth", "8", "rgb:" + p, p[:-4] + ".png"], check=False)
    a = np.fromfile(p, dtype=np.uint8).reshape(bar, mw, 3).astype(int)
    bright = a.min(axis=2) > 200
    lo, hi = mw // 4, mw * 3 // 4
    cols = np.where(bright[:, lo:hi].any(axis=0))[0] + lo
    if not len(cols):
        return None
    xr = int(cols.max())
    rows = np.where(bright[:, xr - 6:xr + 1].any(axis=1))[0]
    return mx + xr - 4, top + int(rows.mean())


def child():
    seen = {"cases": {}}
    S = {"i": 0, "case": None, "q": [], "t": 0.0}
    cases = [("blender", "esc"), ("blender", "x"), ("app", "esc"), ("app", "x"), ("view", "esc")]

    def write():
        with open(CHILD, "w", encoding="utf-8") as fh:
            json.dump(seen, fh, indent=1)

    def tick():
        try:
            return step()
        except Exception:  # noqa: BLE001
            seen["error"] = traceback.format_exc()
            log("ERROR", seen["error"])
            write()
            bpy.ops.wm.quit_blender()
            return None

    def step():
        if pkg() is None:
            return 0.5
        i = S["i"]
        if i == 0:
            bpy.context.preferences.system.use_region_overlap = False
            with main_ov():
                bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
            S["i"] = 1
            return 1.0
        if i == 1:
            if bpy.context.scene.fresing.model_count == 0:
                return 0.5
            with main_ov():
                bpy.ops.fresing.camera_add()
            stats_watch()
            S["i"] = 2
            return 1.0
        if i == 2:                                     # the next case starts
            if not cases:
                S["i"] = 10
                return 0.2
            kind, how = cases.pop(0)
            S["case"] = c = {"kind": kind, "how": how, "files_before": sorted(output_files()),
                             "last_before": bpy.context.scene.fresing.last_render}
            seen["cases"][f"{kind}_{how}"] = c
            stats_watch()
            c["started"] = sorted(start_render(kind))
            S["t"] = time.time()
            S["i"] = 3
            return 0.5
        c = S["case"]
        if i == 3:                                     # wait for the samples, then the stop
            if not sampling() and time.time() - S["t"] < 90:
                return 0.5
            c["sampling"] = sampling()
            c["modals"] = render_modals()
            c["fresing_modals"] = fresing_modals()
            c["note_running"] = bpy.context.scene.get("fr_render_note", "")
            c["left_words"] = left_words()
            x, y = clear_status_bar()
            if c["how"] == "esc":
                S["q"] = [("mousemove", str(x), str(y)), ("mousemove", str(x + 3), str(y)), ("key", "Escape")]
            else:
                xy = find_x()
                c["x_at"] = xy
                if xy:
                    x, y = xy
                    # two clicks: under xvfb the first click into a window that had no focus only focuses it
                    # (CLAUDE.md section 8; the Esc before went to the render window)
                    S["q"] = [("mousemove", str(x - 3), str(y)), ("mousemove", str(x), str(y)), ("click", "1"),
                              ("click", "1")]
            S["i"] = 4
            return 0.2
        if i == 4:                                     # the events one tick apart (Blender reads them in between)
            if S["q"]:
                xdo(*S["q"].pop(0))
                S["sent"] = time.time()
                return 0.4
            S["i"] = 5
            return 0.05
        if i == 5:
            dt = time.time() - S["sent"]
            if bpy.app.is_job_running("RENDER") and dt < 10:
                return 0.05
            c["stopped_after"] = round(dt, 2) if not bpy.app.is_job_running("RENDER") else None
            c["stats"] = [(round(t - S["sent"], 3), line[-90:]) for t, line in TEST_STATS["log"]][-30:]
            S["i"] = 6
            S["t"] = time.time()
            return 0.2
        if i == 6:                                     # the app's own timer tidies up after the job
            if (app_running() or bpy.app.is_job_running("RENDER")) and time.time() - S["t"] < 15:
                return 0.3
            if bpy.app.is_job_running("RENDER"):       # a render that did not stop: end it for the next case
                c["still_running"] = True
            sc = bpy.context.scene
            c["note_after"] = sc.get("fr_render_note", "")
            c["files_after"] = sorted(output_files())
            c["last_after"] = sc.fresing.last_render
            c["window_words"] = mod("blender.quiet").render_words(sc)[0]        # task 0822
            c["view_cameras"] = view_cameras()
            c["camera"] = sc.camera.name if sc.camera else ""
            write()
            for w in list(bpy.context.window_manager.windows)[1:]:     # the render window closed
                with bpy.context.temp_override(window=w):
                    bpy.ops.wm.window_close()
            S["i"] = 2 if not c.get("still_running") else 10
            return 1.0
        if i == 10:                                    # a small Draft picture to its end
            s = bpy.context.scene.fresing
            s.out_format = "custom"
            s.out_custom_w, s.out_custom_h = 320, 180
            seen["full"] = f = {"files_before": sorted(output_files())}
            f["started"] = sorted(start_render("app", "draft"))
            f["notes"] = []
            f["left"] = []
            S["t"] = time.time()
            S["i"] = 11
            return 0.3
        if i == 11:
            f = seen["full"]
            note = bpy.context.scene.get("fr_render_note", "")
            if note not in f["notes"]:
                f["notes"].append(note)
            words = left_words()
            if words and words not in f["left"]:
                f["left"].append(words)
            if app_running() and time.time() - S["t"] < 300:
                return 0.2
            sc = bpy.context.scene
            f["note_after"] = sc.get("fr_render_note", "")
            f["last_after"] = sc.fresing.last_render
            f["exists"] = bool(sc.fresing.last_render) and os.path.isfile(sc.fresing.last_render)
            f["files_after"] = sorted(output_files())
            s = sc.fresing
            s.out_format = "presentation"
            s.out_resolution = "hd"
            f["plan_final"] = getattr(mod("blender.render"), "plan_line", lambda *a: "")(s, "final")
            write()
            bpy.ops.wm.quit_blender()
            return None
        return None

    bpy.app.timers.register(tick, first_interval=3.0, persistent=True)


# =====================================================================================================================
# the test (event simulation on): its own checks, then the child's
# =====================================================================================================================

def have_xdotool():
    if shutil.which("xdotool"):
        return True
    try:                         # GitHub's runners: the job's apt works without a password
        subprocess.run(["sudo", "-n", "apt-get", "install", "-y", "-q", "--no-install-recommends", "xdotool"],
                       capture_output=True, timeout=180, check=False)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return bool(shutil.which("xdotool"))


def run_child():
    out = os.path.join(OUT, "child.json")
    if os.path.exists(out):
        os.remove(out)
    env = dict(os.environ, FR_RSTOP_CHILD=out)
    env.pop("FRESING_USAGE_TEST", None)
    env["FRESING_NO_ESTIMATE"] = "1"         # task 0513: a click measures and may ask first – this test stops renders
    t = time.time()
    try:
        with open(os.path.join(OUT, "child.out"), "w", encoding="utf-8", errors="replace") as outfile:
            subprocess.run([bpy.app.binary_path, "--app-template", "fresing_render", "-p", "0", "0", "1600", "1000",
                            "--python", THIS], env=env, timeout=900, check=False, stdout=outfile,
                           stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        log("the child app did not finish in 15 min")
    try:
        got = json.load(open(out, encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    log(f"child app ({time.time() - t:.0f} s):", json.dumps(got)[:3000])
    return got


def _sample_no(line):
    """The n of "Sample n/m" in a render-stats line (None: no sample count in it)."""
    i = line.find("Sample ")
    if i < 0:
        return None
    try:
        return int(line[i + 7:].split("/")[0])
    except ValueError:
        return None


def stop_split(stats, dt):
    """Task 0487: what a stop's time holds – the event's arrival (no new sample began after it) and Blender's own end
    of the job after the sample in progress. ``stats``: (seconds after the last event, render-stats line)."""
    before = [(t, _sample_no(line)) for t, line in stats if t <= 0 and (_sample_no(line) or 0) > 0]
    after = [(t, _sample_no(line)) for t, line in stats if t > 0 and (_sample_no(line) or 0) > 0]
    steps = [b[0] - a[0] for a, b in zip(before, before[1:])]
    one = max(steps) if steps else (after[0][0] - before[-1][0] if before and after else None)
    end = after[0][0] if after else 0.0                    # the sample in progress ended here (none: it was between)
    arrived = len(after) <= 1                              # no further sample began after the event
    blender = None if dt is None else round(dt - end, 2)
    at_end = bool(arrived and blender is not None and blender <= END_AFTER_SAMPLE)
    words = (f"one sample took {one:.2f} s here" if one else "sample time unknown") + \
        (f"; the sample in progress ended {end:.2f} s after the event, Blender stopped {blender} s after that"
         if after else "") + ("" if arrived else f"; {len(after)} samples began after the event (it came late)")
    return {"one_sample": one, "sample_end": end, "blender": blender, "arrived": arrived, "at_sample_end": at_end,
            "words": words}


def judge_child(got):
    check("the child ran without an error", "error" not in got and got.get("cases"), got.get("error", "")[-400:])
    cases = got.get("cases", {})
    for key, what in (("blender_esc", "control: a real Esc over the picture stops Blender's own render"),
                      ("blender_x", "control: a real click on ✕ stops Blender's own render"),
                      ("app_esc", "a real Esc over the picture stops the app's Render image"),
                      ("app_x", "a real click on ✕ stops the app's Render image"),
                      ("view_esc", "a real Esc stops Render this view")):
        c = cases.get(key, {})
        dt = c.get("stopped_after")
        split = stop_split(c.get("stats", []), dt)
        ok = c.get("sampling") and dt is not None and (dt <= STOP_WITHIN or split["at_sample_end"])
        check(what + f" within {STOP_WITHIN:.0f} s, or at the end of the sample it was working on", ok,
              f"after {dt} s; sampling {c.get('sampling')}; ✕ at {c.get('x_at')}; {split['words']}")
        if key.startswith("blender"):
            continue
        check(f"{key}: no Fresing modal operator on any window while it rendered", c.get("sampling")
              and not c.get("fresing_modals") and any("RENDER_OT_render" in w for w in c.get("modals", [])),
              str(c.get("modals")))
        check(f"{key}: the status line says it stopped and nothing was saved",
              c.get("note_after") == "Stopped – nothing saved", c.get("note_after", ""))
        check(f"{key}: the picture's window says so too", c.get("window_words") == "Stopped – nothing saved",
              c.get("window_words", ""))
        check(f"{key}: no picture written, and no earlier file named as the one saved",
              c.get("files_after") == c.get("files_before") and c.get("last_after") == "",
              str(sorted(set(c.get("files_after", [])) - set(c.get("files_before", [])))))
        check(f"{key}: while it ran, the status line said how to stop it",
              "Esc over the picture, or ✕, stops it" in c.get("note_running", ""), c.get("note_running", ""))
    v = cases.get("view_esc", {})
    check("view_esc: the temporary view camera is gone after the stop", v and not v.get("view_cameras")
          and v.get("camera") and not v.get("camera", "").startswith("FR view"), f"{v.get('view_cameras')} {v.get('camera')}")
    f = got.get("full", {})
    check("a Draft picture to its end: the time left showed while it ran",
          any(("left" in n) for n in f.get("notes", [])) or bool(f.get("left")), str(f.get("notes"))[:300])
    new = sorted(set(f.get("files_after", [])) - set(f.get("files_before", [])))
    check("a Draft picture to its end: saved, one new file", f.get("exists") and len(new) == 1, str(new))
    sep = os.sep
    check("row 12: an unsaved project says where the picture went",
          f.get("note_after", "").startswith(f"Saved to Pictures{sep}Fresing Render (the project is not saved yet): "),
          f.get("note_after", ""))
    check("row 2: Make > Picture's line names quality, size and the time (from the last picture)",
          f.get("plan_final", "").startswith("Final, 1920 × 1080 – ") and "(from your last picture)" in
          f.get("plan_final", ""), f.get("plan_final", ""))


STATE = {"i": 0, "t": 0.0}


def parent_tick():
    try:
        return parent_step()
    except Exception:  # noqa: BLE001
        log("ERROR", traceback.format_exc())
        check("test", False, "exception")
        finish()
        return None


def parent_step():
    if pkg() is None:
        return 0.5
    i = STATE["i"]
    sc = bpy.context.scene
    if i == 0:
        with main_ov():
            bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
        STATE["i"] = 1
        return 1.0
    if i == 1:
        if sc.fresing.model_count == 0:
            return 0.5
        with main_ov():
            bpy.ops.fresing.camera_add()
        stats_watch()
        s = sc.fresing                                 # small: a render the simulated Esc does not stop ends soon
        s.out_format = "custom"
        s.out_custom_w, s.out_custom_h = 480, 270
        STATE["i"] = 2
        return 0.5
    if i in (2, 5):                                    # 2: Blender's own render, 5: the app's (simulated Esc each)
        kind = "blender" if i == 2 else "app"
        stats_watch()
        STATE[kind + "_start"] = sorted(start_render(kind, "preview"))
        STATE["t"] = time.time()
        STATE["i"] = i + 1
        return 0.5
    if i in (3, 6):
        kind = "blender" if i == 3 else "app"
        if not sampling() and time.time() - STATE["t"] < 90:
            return 0.5
        if kind == "app":
            mods = fresing_modals()
            check("the app's Render image runs with no Fresing modal operator on any window (0439 row 1: it sat in "
                  "front of Blender's render)", sampling() and not mods
                  and any("RENDER_OT_render" in w for w in render_modals()), f"{render_modals()}")
            check("the side panel's line says how to stop it", "Esc over the picture, or ✕, stops it" in sc.get("fr_render_note", ""),
                  sc.get("fr_render_note", ""))
        w = bpy.context.window_manager.windows[-1]
        w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=w.width // 2, y=w.height // 2)
        w.event_simulate(type="ESC", value="PRESS", x=w.width // 2, y=w.height // 2)
        w.event_simulate(type="ESC", value="RELEASE", x=w.width // 2, y=w.height // 2)
        STATE["t"] = time.time()
        STATE["i"] = i + 1
        return 0.2
    if i in (4, 7):
        kind = "blender" if i == 4 else "app"
        if bpy.app.is_job_running("RENDER") and time.time() - STATE["t"] < 6:
            return 0.2
        STATE[kind + "_sim_stopped"] = not bpy.app.is_job_running("RENDER")
        log(f"simulated Esc: {kind}'s render stopped: {STATE[kind + '_sim_stopped']}")
        STATE["t"] = time.time()
        STATE["i"] = i + 1 if i == 4 else 8
        if i == 4:
            STATE["i"] = 41
        return 0.5
    if i in (41, 8):                                   # a small picture: it ends by itself if Esc did not stop it
        if (bpy.app.is_job_running("RENDER") or app_running()) and time.time() - STATE["t"] < 180:
            return 0.5
        for w in list(bpy.context.window_manager.windows)[1:]:
            with bpy.context.temp_override(window=w):
                bpy.ops.wm.window_close()
        STATE["i"] = 5 if i == 41 else 9
        return 0.5
    if i == 9:
        check("a simulated Esc does to the app's render what it does to Blender's own (0441 method note 2)",
              STATE.get("app_sim_stopped") == STATE.get("blender_sim_stopped"),
              f"Blender's {STATE.get('blender_sim_stopped')}, the app's {STATE.get('app_sim_stopped')}")
        ok = have_xdotool()
        check("xdotool is there for real X events", ok)
        if ok:
            judge_child(run_child())
        finish()
        return None
    return None


def finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.flush()
    bpy.ops.wm.quit_blender()


if CHILD:
    child()
else:
    bpy.app.timers.register(parent_tick, first_interval=3.0, persistent=True)
