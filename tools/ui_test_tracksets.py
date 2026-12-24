"""Real-app test, Set up a tracked machine (task 0868a): the test machine from its bare STEP with its eight tracks; a real click on the
deck in the main window, then the Set-up window's own buttons, page by page (a picture of each); a set taken out and put back by
clicking its beam; Try it; the panel 4 Motion > Machines on track sets; a drive over a hill built, stopped; Ctrl+Z.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_tracksets.py
Screenshots and ui_test_tracksets.log go to $UITEST_OUT (default ~/fresing_ui_test_tracksets).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "tracksets",
    "checks": 12,
    "run": "app",
    "about": ("Real app: Set up a tracked machine – a click on the deck and the Set-up window's buttons, each page drawn, a set "
              "clicked back, Try it, a drive over a hill built and stopped, Ctrl+Z (ui_test_tracksets.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_tracksets"))
DATA = os.path.join(HERE, "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_tracksets.log"), "w")
RESULTS, STEPS, S = [], [], {}
U = "TEST.TRACKSETS#1"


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


def main_window():
    setup = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not setup.is_setup_window(w))


def setup_window():
    return next(iter(mod("blender.ops_setup").setup_windows()), None)


def view(win):
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return area, next(r for r in area.regions if r.type == "WINDOW")


def override(win=None):
    win = win or main_window()
    area, region = view(win)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(idname, win=None, **kw):
    """A button: pressed in the window it is drawn in, with its undo step."""
    S["presses"] = S.get("presses", 0) + 1
    group, name = idname.split(".")
    with override(win):
        return getattr(getattr(bpy.ops, group), name)("EXEC_DEFAULT", True, **kw)


def page(idname, **kw):
    return op(idname, setup_window(), **kw)


def scene():
    return main_window().scene


def rig():
    return mod("blender.track_ride").active(scene())


def part(uid):
    B = mod("blender.build")
    return next(o for o in scene().objects if o.get(B.PROP_UID) == f"{U}/{uid}")


def click_part(name):
    """A real click on a part, at a point of it nothing else covers from here."""
    ob = part(name)
    win = main_window()
    _area, region = view(win)
    rv = region.data
    dg = bpy.context.evaluated_depsgraph_get()
    W, me = ob.matrix_world, ob.data
    n = max(1, len(me.polygons) // 400)
    for p in sorted(list(me.polygons)[::n], key=lambda p: -p.area):
        at = W @ p.center
        co = view3d_utils.location_3d_to_region_2d(region, rv, at)
        if co is None or not (20 < co.x < region.width - 500 and 60 < co.y < region.height - 60):
            continue
        co = Vector((round(co.x), round(co.y)))
        o = view3d_utils.region_2d_to_origin_3d(region, rv, co)
        d = view3d_utils.region_2d_to_vector_3d(region, rv, co)
        hit, _l, _n, _i, who, _m = scene().ray_cast(dg, o, d)
        if hit and who.name == ob.name:
            x, y = int(region.x + co.x), int(region.y + co.y)
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
            win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
            S["presses"] = S.get("presses", 0) + 1
            return True
    return False


def selected():
    B = mod("blender.build")
    return [o.get(B.PROP_NAME) for o in scene().view_layers[0].objects if o.select_get()]


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def shot(win, name):
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    main = main_window()
    top = main.height - (win.y + win.height) if win.y >= 0 else 0
    subprocess.run(["convert", full, "-crop", f"{win.width}x{win.height}+{win.x}+{max(0, top)}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    log("extension", pkg())
    win = main_window()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)      # the splash screen first (CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    mod("blender.workspaces").use_all(scene())
    op("fresing.import_step", filepath=os.path.join(DATA, "test_tracksets.step"), quality="normal")
    return 1.0


@step
def s_imported():
    if ui_wait.more("test_tracksets.step imported", lambda: len(mod("blender.build").model_roots(scene())) == 1, end=240.0):
        return "again"
    return 2.0


@step
def s_view():
    mod("blender.ops_track_ride").add_test_tracks(scene(), mod("blender.build").model_roots(scene())[0])
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    rv = view(main_window())[1].data
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(62.0), 0.0, math.radians(40.0))).to_quaternion()
    rv.view_location, rv.view_distance = (1.5, 0.0, 0.8), 22.0
    return 1.5


@step
def s_open():
    res = op("fresing.trackset_setup", new=True)
    check("Set up a tracked machine… opens", "FINISHED" in res and scene().fresing.setup_kind == "TRACKED", str(res))
    return 2.0


@step
def s_window():
    if ui_wait.more("the Set-up window", lambda: setup_window() is not None):
        return "again"
    mod("blender.ops_setup").restore_tabs()
    shot(setup_window(), "page_0")
    S["clicked"] = click_part("FRAME.ASM#1/DECK#1")
    return 1.0


@step
def s_clicked():
    if ui_wait.more("the clicked part is selected", lambda: bool(selected())):
        return "again"
    check("a click on the deck selects it", S["clicked"] and "DECK" in selected(), f"{selected()[:4]}")
    page("fresing.trackset_frame")
    T = mod("blender.track_ride")
    text = T.S.count_words(T.draft(rig())) if rig() is not None else "nothing"
    check("its four sets are found with their pins", rig() is not None and len(rig().sets) == 4
          and all(s["from"] == "pin" and len(s["tracks"]) == 2 for s in T.draft(rig())["sets"]), text)
    S["k"] = 0
    redraw()
    return 1.0


@step
def s_pages():
    """Every page: drawn, a picture, Next. On the second a set is taken out and clicked back."""
    k = S["k"]
    if k == 1 and "back" not in S:
        return set_back()
    shot(setup_window(), f"page_{k + 1}")
    if k < 4:
        page("fresing.setup_go", step=k + 1)
        redraw()
        S["k"] = k + 1
        return "again", 0.8
    page("fresing.trackset_make")
    T = mod("blender.track_ride")
    js = T.joints_of(scene(), rig())
    check("set up", T.why_not(scene(), rig()) == "" and len(js) == 20, f"{len(js)} joints, {S['presses']} clicks and buttons")
    redraw()
    return 1.0


def set_back():
    T = mod("blender.track_ride")
    if "off" not in S:
        page("fresing.trackset_drop", index=1)
        S["off"] = len(rig().sets)
        S["hit"] = click_part("TRACK SET.ASM#2/SET BEAM#1")
        return "again", 1.0
    if ui_wait.more("the beam is selected", lambda: "SET BEAM" in selected()):
        return "again"
    page("fresing.trackset_add")
    S["back"] = [(s["name"], len(s["tracks"])) for s in T.draft(rig())["sets"]]
    check("a set taken out is put back by clicking its beam", S["off"] == 3 and S["hit"] and len(S["back"]) == 4
          and all(n == 2 for _s, n in S["back"]), f"{S['off']} -> {S['back']}")
    redraw()
    return "again", 0.5


@step
def s_try():
    T, J = mod("blender.track_ride"), mod("blender.joints")
    S["at"] = part("TRACK SET.ASM#1/SET BEAM#1").matrix_world.copy()
    J.set_value(T.joints_of(scene(), rig())["s0.tilt"], 0.15)
    rig().forward = 1.5
    redraw()
    return 1.0


@step
def s_tried():
    T, J = mod("blender.track_ride"), mod("blender.joints")
    now = part("TRACK SET.ASM#1/SET BEAM#1").matrix_world
    run = J.get_value(T.joints_of(scene(), rig())["s2.t0.run"])
    check("Forward drives it, its tracks run, a set tilts", abs((now.translation - S["at"].translation).x - 1.5) < 0.2
          and abs(run - 1.5) < 1e-4 and now.to_euler().y < -0.1, f"tracks {run:.3f} m, set {math.degrees(now.to_euler().y):.1f}°")
    shot(setup_window(), "page_try")
    shot(main_window(), "view_try")
    page("fresing.trackset_start")
    return 0.5


@step
def s_back():
    now = part("TRACK SET.ASM#1/SET BEAM#1").matrix_world
    off = max(abs(a - b) for ra, rb in zip(now, S["at"]) for a, b in zip(ra, rb))
    check("Back to start", off < 1e-5, f"{off:.1e}")
    rig().sets[0].side = math.radians(9.0)
    check("a change waits for Set it up again", mod("blender.track_ride").is_stale(rig()))
    redraw()
    return 1.0


@step
def s_changed():
    shot(setup_window(), "page_changed")
    page("fresing.trackset_make")
    check("Set it up again", not mod("blender.track_ride").is_stale(rig()))
    with override():
        bpy.ops.fresing.setup_close("EXEC_DEFAULT", True)
    return 1.5


@step
def s_drive():
    """A drive over a hill, built and played by a few frames, in the app with its windows."""
    sc = scene()
    me = bpy.data.meshes.new("Hill")
    me.from_pydata([(x, y, 0.5 * max(0.0, min((x - 6.0) / 4.0, 1.0))) for x in range(-12, 32) for y in (-9.0, 9.0)], [],
                   [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(43)])
    ob = bpy.data.objects.new("Hill", me)
    sc.collection.objects.link(ob)
    DR = mod("blender.drive")
    with override():
        bpy.context.view_layer.update()
        item = DR.add(sc, rig().top, [(0, 0), (12, 0)])
        item.speed = 1.2
        a, _b = DR.add_step(sc, item)
        res = mod("blender.animation").bake(sc, a)
        bpy.ops.ed.undo_push(message="Built")
    sc.frame_set(int(sc.frame_end * 0.55))
    T = mod("blender.track_ride")
    tilt = [math.degrees(mod("blender.joints").get_value(j)) for k, j in T.joints_of(sc, rig()).items() if k.endswith(".tilt")]
    check("a drive over a hill is built: the sets tilt", max(map(abs, tilt)) > 1.0 and not res["warnings"],
          f"{', '.join(f'{t:.1f}°' for t in tilt)}; {res['warnings'][:1]}")
    mod("blender.panels").show_only(("FRESING_PT_track_sets",))
    redraw()
    return 1.5


@step
def s_built():
    shot(main_window(), "view_built")
    with override():
        mod("blender.animation").clear_keys(scene())
        bpy.context.view_layer.update()
    now = part("TRACK SET.ASM#1/SET BEAM#1").matrix_world
    off = max(abs(a - b) for ra, rb in zip(now, S["at"]) for a, b in zip(ra, rb))
    check("Stop puts it back", off < 1e-5, f"{off:.1e}")
    with override():
        bpy.ops.ed.undo_push(message="Stopped")
    redraw()
    return 1.0


@step
def s_remove():
    shot(main_window(), "panel")
    op("fresing.trackset_remove")
    ok = not len(scene().fresing.track_rides) and all(t.drive == "" for t in scene().fresing.tracks)
    with override():
        bpy.ops.ed.undo()
    S["ok"] = ok
    return 1.0


@step
def s_undone():
    T = mod("blender.track_ride")
    check("Remove takes it off, Ctrl+Z brings it back", S["ok"] and rig() is not None and len(T.joints_of(scene(), rig())) == 20
          and T.why_not(scene(), rig()) == "", T.why_not(scene(), rig()) if rig() is not None else "gone")
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def run():
    fn = STEPS[_i[0]]
    try:
        res = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "error")
        res = 0.5
    if isinstance(res, tuple):
        return res[1]
    if res == "again":
        return ui_wait.AGAIN
    _i[0] += 1
    return res if _i[0] < len(STEPS) else None


bpy.app.timers.register(run, first_interval=3.0, persistent=True)
