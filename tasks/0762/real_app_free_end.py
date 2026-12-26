"""Real-app test, a drawn cable's free end (task 0762): the invented stations of test_free_end.step
(tools/make_test_free_end.py, one lane per case) are imported and Draw cable route is started as its button starts it.
In each lane the cable is clicked on its START POST, then on what carries it – a chute whose curve stops at 30°, 60° or
85°, a sheave, a flat roller, a tensioner's frame (its cable rollers join), a roller and the track of a tensioner without
cable rollers – and Enter is pressed: the free end goes on the way the cable runs there. Off a chute it follows the
curve to its end and runs straight on (before: a quarter turn round it, past the surface), off a sheave it hangs down as
before, off a roller or a tensioner it runs straight on. A picture of each lane from the side.

The clicks in the 3D view are real mouse events of the running picker.

Not one of the real-app tests GitHub runs (tools/ui_test_*.py): when task 0762 was built a full run stood at
test_ci_tools' ceiling of 148 jobs and any more real-app time opened a 149th. The same cases run on every push as
tests/test_paths_free_end.py (Blender as a module). Run it by hand: copy it to tools/ui_test_free_end.py with a META
of key "freeend", checks 15, run "app", then
    ~/venv/bin/python tools/ci_real_app.py --blender <blender> --wheels <wheels> --only freeend --out <dir>
or install the extension and the app template (see tools/ui_test_app.py) and run
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \\
        --enable-event-simulate --python tasks/0762/real_app_free_end.py
Screenshots and ui_test_free_end.log go to $UITEST_OUT (default ~/fresing_ui_test_free_end).
"""

import math
import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_free_end"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests", "data")
MODEL = os.path.join(DATA, "test_free_end.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_free_end.log"), "w")
RESULTS = []
MM = 0.001
LINE_Z = 4500.0                                 # (tools/make_test_free_end.py's numbers: a Ø 120 cable's middle)
START_Z = 4450.0                                # the middle of a drawn cable (Ø 20 mm) on the rollers' tops
LANES = {"chute30": 0.0, "chute60": 4000.0, "chute85": 8000.0, "sheave": 12000.0, "roller": 16000.0,
         "tensioner": 20000.0, "bare": 24000.0}
DOWN = (0.0, 0.0, -1.0)


def above(x, lane):
    return ((x, LANES[lane], 9000.0), DOWN)


def start_view(lane):
    return ((10500.0, LANES[lane], START_Z), (1.0, 0.0, 0.0))


# each case: the clicks after the start (eye (mm), direction, the part's name), the contacts' kinds, the last contact's
# wrap (degrees) and how near it must be
CASES = [
    ("chute30", [above(2000.0, "chute30") + ("CHUTE 30",)], ["CHUTE"], 30.0, 1.0),
    ("chute60", [above(2000.0, "chute60") + ("CHUTE 60",)], ["CHUTE"], 60.0, 1.0),
    ("chute85", [above(2000.0, "chute85") + ("CHUTE 85",)], ["CHUTE"], 85.0, 1.0),
    ("sheave", [above(2000.0, "sheave") + ("SHEAVE",)], ["SHEAVE"], 90.0, 1.0),
    ("roller", [above(2000.0, "roller") + ("FLAT ROLLER",)], ["ROLLER"], 0.0, 1.0),
    ("tensioner", [((6000.0, 23000.0, 4000.0), (0.0, -1.0, 0.0), "BASE FRAME")], ["ROLLER", "ROLLER"], 0.0, 1.0),
    ("bare", [above(9000.0, "bare") + ("FLAT ROLLER",), ((6000.0, 27000.0, 4300.0), (0.0, -1.0, 0.0), "TRACK CHAIN LINK")],
     ["ROLLER", "GRIP"], 0.0, 1.0),
]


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


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def ev(kind, value, x, y):
    bpy.context.window_manager.windows[0].event_simulate(type=kind, value=value, x=x, y=y)


def move(x, y):
    ev("MOUSEMOVE", "NOTHING", x, y)


def press(x, y):
    ev("LEFTMOUSE", "PRESS", x, y)
    ev("LEFTMOUSE", "RELEASE", x, y)


def key(k):
    win, area, region = ui()
    x, y = region.x + 400, region.y + 300
    ev(k, "PRESS", x, y)
    ev(k, "RELEASE", x, y)


def wiggle():
    win, area, region = ui()
    move(region.x + 300 + int(time.time()) % 7, region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def pixel(point):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(point))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def said():
    return bpy.context.scene.fresing.last_message


def banner():
    return mod("blender.ops_drawn").BANNER.get("text") or ""


def picking():
    return mod("blender.hover").active()


def look_from(eye_mm, direction):
    """The main view's eye at ``eye_mm`` looking along ``direction`` (perspective). Returns a point on the ray under
    the view's middle (m)."""
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    d = Vector(direction).normalized()
    r3d.view_perspective = "PERSP"
    r3d.view_rotation = d.to_track_quat("-Z", "Z" if abs(d.z) < 0.99 else "Y")
    r3d.view_distance = 1.0
    r3d.view_location = Vector(eye_mm) * MM + d
    area.spaces.active.clip_start = 0.005
    area.spaces.active.shading.type = "SOLID"
    redraw()
    return r3d.view_location.copy()


STEPS = []
S = {}


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    key("ESC")
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    log("import", res, said())
    return 1.0


def _add_bare_tracks(sc):
    """The tracks of the tensioner without cable rollers, as a user adds them (4 Motion > Tracks and belts)."""
    build, tracks = mod("blender.build"), mod("blender.tracks")
    uids = {o.get(build.PROP_UID): o for o in sc.objects if o.get(build.PROP_UID)}
    top = next(o for o in sc.objects if o.get(build.PROP_NAME) == "TEST.FREE END").get(build.PROP_UID)
    for which in ("bottom", "top"):
        p = f"{top}/BARE TENSIONER.ASM#1/" + ("BOTTOM TRACK.ASM#1/" if which == "bottom" else
                                              "TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/")
        ws = [uids[p + n] for n in ("DRIVE SPROCKET#1", "SUPPORT ROLLER#1", "SUPPORT ROLLER#2", "IDLER SPROCKET#1")]
        tracks.add(sc, ws, uids[p + "TRACK CHAIN LINK#2"], [uids[p + "TRACK PAD#2"]], name=f"BARE {which}")


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    bpy.context.preferences.system.use_region_overlap = False
    _add_bare_tracks(sc)
    bpy.context.view_layer.update()
    check("the free-end stations imported, the bare tensioner's tracks made",
          len(sc.fresing.tracks) == 2 and len(sc.fresing.cables) == 0, f"{len(sc.fresing.tracks)} tracks")
    mod("blender.panels").open_to("FRESING_PT_cables")
    S["case"], S["k"], S["phase"] = 0, 0, "begin"
    return 1.0


def _hide_other_lanes(lane, hide):
    """For the picture: only the lane's own parts (and its cable) in the view (the eye hides, put back after)."""
    y = LANES[lane] * MM
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        mid = sum((c.y for c in corners), 0.0) / 8.0
        if abs(mid - y) > 1.9:
            ob.hide_set(hide)


@step
def s_cases():
    """One lane after another: start the pick, click the start and the stations (aim, move, check, click), Enter,
    check the cable, a picture from the side."""
    if S["case"] >= len(CASES):
        return 0.5
    lane, clicks, kinds, wrap, tol = CASES[S["case"]]
    sc = bpy.context.scene
    ph = S["phase"]
    if ph == "begin":
        S["before"] = len(sc.fresing.cables)
        with override():
            r = bpy.ops.fresing.cable_draw("INVOKE_DEFAULT", True)
        log(lane, "picker", r)
        S["views"] = [start_view(lane) + ("START POST",)] + list(clicks)
        S["k"], S["phase"] = 0, "aim"
        return "again"
    if ph == "aim":
        if S["k"] >= len(S["views"]):
            key("RET")
            S["phase"] = "drawn"
            return "again"
        eye, d, want = S["views"][S["k"]]
        S["aim"] = look_from(eye, d)
        S["phase"] = "move"
        return "again"
    if ph == "move":
        x, y = pixel(S["aim"])
        move(x + 6, y + 3)
        move(x, y)
        S["phase"] = "press"
        return "again"
    if ph == "press":
        h = mod("blender.hover").current()
        got = bpy.context.scene.objects[h.part].get("fr_name") if h is not None and h.part else ""
        want = S["views"][S["k"]][2]
        if got != want:
            log(lane, "hover", got, "wanted", want, "|", h.text if h is not None else "")
        log(lane, "hover", got, "|", banner())
        x, y = pixel(S["aim"])
        press(x, y)
        S["phase"] = "clicked"
        return "again"
    if ph == "clicked":
        log(lane, "clicked", S["views"][S["k"]][2], "|", banner())
        S["k"] += 1
        S["phase"] = "aim"
        return "again"
    if ph == "drawn":
        cs = sc.fresing.cables
        new = len(cs) == S["before"] + 1 and not picking()
        got = [c.kind for c in cs[-1].contacts] if new else []
        check(f"{lane}: Enter draws one cable over {', '.join(k.lower() for k in kinds)}",
              new and sorted(got) == sorted(kinds),
              f"{got} {said()}")
        if new and got:
            w = math.degrees(cs[-1].contacts[-1].wrap)
            st = mod("blender.paths").status(sc, cs[-1])
            check(f"{lane}: its free end goes on the way the cable runs ({wrap:.0f}° round the last one) and the cable "
                  f"reads back right", abs(w - wrap) < tol and st[1] == "OK", f"{w:.2f}° {st}")
        else:
            check(f"{lane}: its free end", False, said())
        _hide_other_lanes(lane, True)
        look_from((3500.0, LANES[lane] - 7500.0, 3600.0), (0.0, 1.0, 0.0))
        win, area, region = ui()
        area.spaces.active.lens = 16.0
        area.spaces.active.shading.show_xray = True       # (the cable inside a chute's trough shows)
        redraw()
        S["phase"] = "shot"
        return "again"
    if ph == "shot":
        path = shot(f"free_end_{lane}")
        win, area, region = ui()                # (the 3D view only)
        top = win.height - region.y - region.height
        subprocess.run(["convert", path, "-crop", f"{region.width}x{region.height}+{region.x}+{top}", "+repage", path],
                       check=False)
        _hide_other_lanes(lane, False)
        ui()[1].spaces.active.lens = 50.0
        ui()[1].spaces.active.shading.show_xray = False
        S["case"] += 1
        S["phase"] = "begin"
        return "again"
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
_w = [0.0]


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
        return 0.6
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
