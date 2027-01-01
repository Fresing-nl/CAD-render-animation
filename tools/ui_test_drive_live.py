"""Real-app test, task 0846d: a trolley driven with the keys.

The tool trolley on the invented terrain (test crane beside it):

* "Drive it yourself…" from the side panel: the menu of kinds, then the arrow keys drive it, the view goes with it, the keys on the
  screen light up; Backspace 5 s back; Ctrl+Z does nothing meanwhile; Enter keeps it: a drive with a take, the trolley and the view
  where they were, one Ctrl+Z takes it away;
* Esc changes nothing; a stretch driven again from a place on the line is a second take;
* the stand-in of a big machine drawn instead of the trolley itself; the Client view refuses it;
* task 0846e: a made-up controller drives, is pulled out, the arrow keys go on; Fresing Settings > Controllers lists it, its bars
  move, another button is picked for Go.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_drive_live.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_drive_live). DRIVE_BLEND=<file.blend>: drives that project's
machine for 12 s and prints the pictures a second instead."""

META = {
    "key": "drive_live",
    "checks": 43,
    "run": "app",
    "about": ("Real app: Drive it yourself – the arrow keys drive a trolley, the view follows, Backspace, Enter, Esc, Ctrl+Z, a "
              "stretch driven again, the stand-in, a car whose wheels move, a made-up controller and its page, the Client view (ui_test_drive_live.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_drive_live"))
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_drive_live.log"), "w", encoding="utf-8")
RESULTS = []
S = {}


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


def DR():
    return mod("blender.drive")


def V():
    return mod("blender.drive_view")


def root():
    return mod("blender.build").model_roots(scene())[0]


def at(ob):
    """Where Blender has it (just after an undo the part's own number is still nothing)."""
    return tuple(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation)


def far(a, b):
    return math.dist(a, b)


def ev(t, value, xy, **kw):
    win = view()[0]
    kw = {k: int(v) if k == "x" or k == "y" else v for k, v in kw.items()}
    win.event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", xy=None, **kw):
    xy = xy or S["xy"]
    if char:
        ev(t, "PRESS", xy, unicode=char, **kw)
    else:
        ev(t, "PRESS", xy, **kw)
    ev(t, "RELEASE", xy, **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def px(p):
    """The window pixel of a world point."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _w, _a, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0] if obs else None


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def path(a, b, n=8):
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]


GUIDE = bool(os.environ.get("DRIVE_GUIDE"))       # =1: 3_driving.png is the guide's docs/img/view_drive_live.png (cropped)
STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready):
    return ui_wait.more(what, ready)


def ground(x, y):
    t = mod("blender.maker_terrain").current(scene())
    return x, y, float(t.height([x], [y])[0])


def undo():
    key("Z", "z", ctrl=True)


def LV():
    return mod("blender.drive_live")


def OPS():
    return mod("blender.ops_drive_live")


def item():
    return DR().active(scene())


def live():
    return LV().RUN["live"]


def trolley():
    return next(o for o in scene().objects if o.name == S["name"])


def r3d():
    return view()[2].data


def seen():
    r = r3d()
    return (*r.view_location, *r.view_rotation, r.view_distance, r.view_perspective)


def same_view(a, b):
    return a[-1] == b[-1] and all(abs(p - q) < 1e-4 for p, q in zip(a[:-1], b[:-1]))


def start(**kw):
    win, area, _r = view()
    side = next(r for r in area.regions if r.type == "UI")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        return bpy.ops.fresing.drive_live("INVOKE_DEFAULT", **kw)


def down(t):
    ev(t, "PRESS", S["xy"])


def up(t):
    ev(t, "RELEASE", S["xy"])


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, _area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_setup():
    ev("ESC", "RELEASE", S["xy"])
    if os.environ.get("DRIVE_BLEND"):
        bpy.ops.wm.open_mainfile(filepath=os.environ["DRIVE_BLEND"])
        STEPS[:] = [big_1, big_2, big_3, s_finish]
        _i[0] = -1
        return 3.0
    with override():
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    return 2.0


def small(what, before):
    """Blender's own work for one picture of the view: 64 x 64 px, so what the screen's size costs is left out (ms, median of 9)."""
    import gpu
    _win, area, region = view()
    sp, off, ts = area.spaces.active, gpu.types.GPUOffScreen(64, 64), []
    for i in range(11):
        before(i)
        r = sp.region_3d
        r.update()
        t = time.perf_counter()
        off.draw_view3d(scene(), bpy.context.view_layer, sp, region, r.view_matrix, r.window_matrix, do_color_management=False)
        ts.append(time.perf_counter() - t)
    off.free()
    log(f"BIG {what}: {1000.0 * sorted(ts[2:])[4]:.0f} ms of Blender's own work a picture")


def big_1():
    with override():
        bpy.ops.object.select_all(action="DESELECT")
    select(root())
    view()[1].spaces.active.shading.type = "SOLID"
    small("the view turned, the whole machine drawn", lambda i: setattr(r3d(), "view_location", (i * 0.5, 0.0, 0.0)))
    t = time.perf_counter()
    log("start", start(kind="crane"), round(time.perf_counter() - t, 2), "s", LV().STATS)
    S["drawn"] = [0]
    S["h"] = bpy.types.SpaceView3D.draw_handler_add(lambda: S["drawn"].__setitem__(0, S["drawn"][0] + 1), (), "WINDOW", "POST_PIXEL")
    return 1.5


def big_2():
    down("UP_ARROW")
    S["n"], S["t"] = S["drawn"][0], time.perf_counter()
    return 12.0


def big_3():
    n, t = S["drawn"][0] - S["n"], time.perf_counter() - S["t"]
    log(f"BIG {n / t:.1f} pictures a second over {t:.1f} s, {len(scene().objects)} objects, {live().seconds:.1f} s driven, {live().metres:.1f} m")
    grab("big.png")
    small("driving", lambda i: (live().tick(("UP",), (), 0.05), OPS().HUD["view"].tick(live(), 0.05)))
    up("UP_ARROW")
    key("ESC")
    return 2.0


@step
def s_scene():
    sc = scene()
    if not sc.fresing.model_count:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    mod("blender.maker_terrain").set_up_test(sc)
    mod("blender.panels").open_to("FRESING_PT_drive")
    return 1.5


@step
def s_view():
    from mathutils import Euler
    sc = scene()
    t = mod("blender.surroundings").add_prop(sc, "TOOL_TROLLEY")
    t.location = ground(-7.0, -9.0)
    S["name"] = t.name
    r3 = r3d()
    r3.view_perspective = "PERSP"
    r3.view_location = (-14.0, -17.0, 0.5)
    r3.view_rotation = Euler((math.radians(42), 0.0, math.radians(-25))).to_quaternion()
    r3.view_distance = 34.0
    select(t)
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    move(S["xy"])
    return 1.5


@step
def s_ask():
    S["at"], S["seen"] = at(trolley()), seen()
    log("ask", start())
    return 0.8


@step
def s_asked():
    grab("1_kinds.png")
    check("a new thing: first the menu of kinds, nothing drives yet", live() is None)
    key("ESC")
    return 0.6


@step
def s_start():
    log("start", start(kind="glide"))
    return 0.6


@step
def s_started():
    if later("it runs", lambda: live() is not None):
        return "again"
    check("Drive it yourself runs in the view", live() is not None and V().STATE["tool"] is not None)
    check("the view stands behind the trolley", r3d().view_distance < 8.0 and math.dist(r3d().view_location, S["at"]) < 2.0,
          f"{r3d().view_distance:.1f} m, {math.dist(r3d().view_location, S['at']):.2f} m")
    check("nothing is recorded before the first key", live().waiting and live().seconds == 0.0)
    grab("2_waiting.png")
    down("UP_ARROW")
    if GUIDE:
        OPS().HUD["view"].follow.look(-120, 0)
        OPS().HUD["view"].follow.nearer(-3)
    return 0.6


@step
def s_going():
    if later("it has driven 3 s", lambda: live().seconds > 3.0):
        return "again"
    check("the pressed key lights up", any(on for _c, text, on in OPS().rows()[0] if text == "go"), str(OPS().rows()[0]))
    check("the trolley itself moves", math.dist(at(trolley()), S["at"]) > 1.5, str(at(trolley())))
    check("the view went along", math.dist(r3d().view_location, S["seen"][:3]) > 0.5
          and math.dist(r3d().view_location, at(trolley())) < 2.0)
    down("LEFT_ARROW")
    return 2.4 if GUIDE else 0.6


@step
def s_steer():
    grab("3_driving.png")
    up("LEFT_ARROW")
    h = live().rec.state.heading - live().trail[0][0]
    check("the left arrow steers left", live().trail[-1][5] > 2.0 and h != 0.0)
    key("Z", "z", ctrl=True)
    return 0.6


@step
def s_no_undo():
    check("Ctrl+Z is explained and does nothing", live() is not None and "Backspace" in OPS().HUD["note"], OPS().HUD["note"])
    ev("LEFT_SHIFT", "PRESS", S["xy"], shift=True)
    return 0.6


@step
def s_more():
    if "shift" not in S:
        S["shift"] = "SHIFT" in OPS().HUD["held"]
        check("Shift is seen as slow", S["shift"])
        up("LEFT_SHIFT")
    if later("it has driven 7 s", lambda: live().seconds > 7.0):
        return "again"
    up("UP_ARROW")
    S["t"] = live().seconds
    key("BACK_SPACE")
    return 0.4


@step
def s_back():
    check("Backspace: 5 s back", 1.0 < live().seconds < S["t"] - 3.0, f"{S['t']:.1f} s -> {live().seconds:.1f} s")
    key("C", "c")
    down("UP_ARROW")
    return 0.8


@step
def s_above():
    grab("4_above.png")
    check("C: the view from above", OPS().HUD["view"].follow.mode == "ABOVE")
    up("UP_ARROW")
    down("SPACE")
    return 0.8


@step
def s_stop():
    if later("it stands", lambda: abs(live().speed) < 0.01):
        return "again"
    check("Space stops it", abs(live().speed) < 0.01)
    up("SPACE")
    S["way"], S["n"] = live().metres, OPS().HUD
    key("RET")
    return 0.8


@step
def s_kept():
    if later("the drive is kept", lambda: item() is not None):
        return "again"
    it = item()
    check("Enter: a drive with Take 1, as driven", it is not None and [t.name for t in it.takes] == ["Take 1"] and DR().read(it).as_driven)
    check("the trolley stands where it stood", math.dist(at(trolley()), S["at"]) < 1e-4, str(at(trolley())))
    check("the view is as it was", same_view(seen(), S["seen"]), str(seen()))
    check("nothing of it is left running", live() is None and V().STATE["tool"] is None and not OPS()._H)
    st = OPS().STATS
    log(f"pictures asked for: {st['pictures'] / st['seconds']:.0f} a second, {st['tick_ms']:.2f} ms of work each")
    grab("5_kept.png")
    undo()
    return 1.0


@step
def s_undone():
    check("one Ctrl+Z takes the drive away", len(DR().items(scene())) == 0 and math.dist(at(trolley()), S["at"]) < 1e-4,
          f"{len(DR().items(scene()))} drives, {at(trolley())}")
    key("Z", "z", ctrl=True, shift=True)
    return 1.0


@step
def s_redone():
    log("undo steps loaded:", mod("blender.hover").undo_count())
    check("Ctrl+Shift+Z brings it back", item() is not None and DR().read(item()).as_driven)
    select(trolley())
    S["data"] = item().data
    log("again", start())
    return 0.6


@step
def s_esc_1():
    if later("it runs again, no question", lambda: live() is not None):
        return "again"
    check("a thing with a drive starts at once", live() is not None)
    down("UP_ARROW")
    return 1.0


@step
def s_esc_2():
    up("UP_ARROW")
    key("ESC")
    return 0.6


@step
def s_esc_3():
    check("Esc throws it away: nothing changed", live() is None and item().data == S["data"] and len(item().takes) == 1
          and math.dist(at(trolley()), S["at"]) < 1e-4 and same_view(seen(), S["seen"]))
    src, ln = next((s, q) for s, q in V().lines(bpy.context) if q.active)
    row = len(ln.way) * 0.5
    V().STATE["menu"] = (src, ln, None, row)
    S["here"] = V().place_at(ln.way, row)
    log("from here", start(again=True, here=True))
    return 0.6


@step
def s_from_here():
    if later("it runs from there", lambda: live() is not None):
        return "again"
    s = live().rec.state
    check("Drive again from here starts at that place", math.dist((s.x, s.y), S["here"][:2]) < 0.1, f"{s.x:.2f} {s.y:.2f} {S['here']}")
    down("UP_ARROW")
    down("RIGHT_ARROW")
    return 1.5


@step
def s_from_here_2():
    up("RIGHT_ARROW")
    up("UP_ARROW")
    grab("6_again.png")
    key("RET")
    return 0.8


@step
def s_take_2():
    if later("take 2 is kept", lambda: len(item().takes) == 2):
        return "again"
    check("it is a second take, and picked", [t.name for t in item().takes] == ["Take 1", "Take 2"] and item().take == 1
          and item().data != S["data"])
    S["parts"], LV().REAL_PARTS = LV().REAL_PARTS, 0
    log("stand-in", start())
    return 0.6


@step
def s_stand_in():
    if later("it runs with a stand-in", lambda: live() is not None):
        return "again"
    down("UP_ARROW")
    return 1.5


@step
def s_stand_in_2():
    grab("7_stand_in.png")
    check("a big machine's stand-in is drawn, the thing itself out of sight", live().move.drawn and live().move.batches
          and at(trolley())[2] < -1000.0, str(at(trolley())))
    up("UP_ARROW")
    key("ESC")
    return 0.8


@step
def s_stand_in_3():
    LV().REAL_PARTS = S["parts"]
    check("… and back in its place after Esc", math.dist(at(trolley()), S["at"]) < 1e-4, str(at(trolley())))
    check("everything was drawn", not V().STATS, str(V().STATS))
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 0.8


@step
def s_client():
    check("the Client view does not drive", not bpy.ops.fresing.drive_live.poll())
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 0.8


def DV():
    return mod("blender.devices")


@step
def s_pad():
    select(trolley())
    S["pad"] = DV().made_up({p.name: 0.0 for p in mod("core.gamepad").PARTS}, "Controller 1")
    log("with a controller", start())
    return 0.6


@step
def s_pad_1():
    if later("it runs", lambda: live() is not None and bool(live().device.name)):
        return "again"
    check("the screen names the controller, nothing drives yet", live().waiting and "Controller 1" in live().said()
          and any(c == "Right trigger" for c, _t, _on in OPS().rows()[1]), live().said())
    S["pad"].raw = {"right_trigger": 1.0, "left_x": -0.6}
    return 0.6


@step
def s_pad_2():
    if later("it has driven 2 s", lambda: live().seconds > 2.0):
        return "again"
    check("trigger and stick drive the trolley", live().metres > 1.0 and live().speed > 0.5, f"{live().metres:.1f} m")
    check("… and light up on the screen", ("Right trigger", "go", True) in OPS().rows()[1], str(OPS().rows()[1]))
    grab("8_controller.png")
    S["pad"].raw = None
    return 0.3


@step
def s_pad_3():
    if later("it is said to be gone", lambda: "is gone" in OPS().HUD["note"]):
        return "again"
    check("pulled out: it is said, the axes are 0", live().controls.go == 0.0 and live().keys.lost, OPS().HUD["note"])
    grab("9_pulled_out.png")
    S["way"] = live().metres
    down("UP_ARROW")
    return 0.8


@step
def s_pad_4():
    if later("the keys drove 1 m more", lambda: live().metres > S["way"] + 1.0):
        return "again"
    check("the arrow keys go on in the same drive", live().metres > S["way"] + 1.0)
    up("UP_ARROW")
    key("ESC")
    S["pad"].raw = {"right_trigger": 0.6, "left_x": -0.8, "y": 1.0}
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="devices")
    return 1.0


def settings_win():
    return next(iter(mod("blender.ops_settings").settings_windows()), None)


@step
def s_page():
    if later("Fresing Settings is open", lambda: settings_win() is not None and bool(DV()._SEEN["now"])):
        return "again"
    win = settings_win()
    check("Fresing Settings > Controllers opens", win is not None and mod("blender.ui_settings").current() == "devices")
    check("a timer looks while the page shows", bpy.app.timers.is_registered(DV()._tick))
    S["seen_was"] = DV()._SEEN["now"]
    return 1.5


@step
def s_page_1():
    S["pad"].raw = {"right_trigger": 0.7, "left_x": -0.4}
    return 0.6


@step
def s_page_2():
    if later("the page saw the trigger move", lambda: DV()._SEEN["now"] != S["seen_was"]):
        return "again"
    check("the page follows what is pressed", DV()._SEEN["now"] != S["seen_was"])
    w = settings_win()
    path = os.path.join(OUT, "10_settings.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    high = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout or 0)
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{high - w.y - w.height}", "+repage",
                    path], check=False)
    bpy.ops.fresing.settings_device_use(key="pad", function="go+", half="a+")
    check("another button is picked for Go and kept", DV().binding_of(S["pad"]).to_dict()["axes"]["go"][0]["name"] == "a"
          and os.path.exists(DV().path()))
    bpy.ops.fresing.settings_device_reset(key="pad")
    bpy.ops.fresing.settings_close()
    DV().pull_out(S["pad"])
    return 1.0


@step
def s_page_3():
    if later("the timer ended with the window", lambda: not bpy.app.timers.is_registered(DV()._tick)):
        return "again"
    check("the timer ends with the window", settings_win() is None and not bpy.app.timers.is_registered(DV()._tick))
    return 0.4


def car():
    return mod("blender.vehicle_rig").rigs(scene())[0]


def wheels():
    """{joint: its value} of the test car."""
    J = mod("blender.joints")
    return {k: J.get_value(j) for k, j in mod("blender.vehicle_rig").joints_of(scene(), car()).items()}


@step
def s_car():
    with override():
        bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "..", "tests", "data", "test_car.step"), quality="draft")
    return 2.0


@step
def s_car_1():
    if scene().fresing.model_count < 2 and len(mod("blender.build").model_roots(scene())) < 2:
        return "wait"
    top = next(r for r in mod("blender.build").model_roots(scene()) if "car" in r.name.lower())
    top.location = ground(-7.0, -14.0)
    bpy.context.view_layer.update()
    rig = mod("blender.ops_vehicle_rig").example(scene(), top)
    select(rig.top)
    with override():
        bpy.ops.ed.undo_push(message="Car")
    S["wheels"], S["at"] = wheels(), at(car().top)
    log("the car", start(kind="car"))
    return 0.8


@step
def s_car_2():
    if later("the car runs", lambda: live() is not None):
        return "again"
    check("the car's wheels take part", live().wheels is not None)
    down("UP_ARROW")
    return 1.5


@step
def s_car_3():
    if later("it has driven 2 s", lambda: live().seconds > 2.0):
        return "again"
    down("LEFT_ARROW")
    return 0.8


@step
def s_car_4():
    now = wheels()
    turned = [abs(now[k] - S["wheels"][k]) for k in now if k.endswith(".roll")]
    check("its wheels roll while it drives", len(turned) == 4 and min(turned) > 2.0, str([round(t, 1) for t in turned]))
    check("its front wheels steer", now["steer"] > 0.03, f"{math.degrees(now['steer']):.1f}°")
    grab("11_car.png")
    up("LEFT_ARROW")
    up("UP_ARROW")
    down("SPACE")
    return 0.6


@step
def s_car_5():
    if later("the car stands", lambda: abs(live().speed) < 0.01):
        return "again"
    up("SPACE")
    S["steer"] = wheels()["steer"]
    down("RIGHT_ARROW")
    return 0.8


@step
def s_car_6():
    if later("the wheels turned over", lambda: wheels()["steer"] < S["steer"] - 0.05):
        return "again"
    check("steered while it stands: the wheels turn over", wheels()["steer"] < S["steer"] - 0.05)
    up("RIGHT_ARROW")
    key("ESC")
    return 0.8


@step
def s_car_7():
    check("Esc: every wheel as before", live() is None and wheels() == S["wheels"])
    check("… and the car in its place", math.dist(at(car().top), S["at"]) < 1e-4)
    return 0.4


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
