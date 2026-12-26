"""Real-app test, Platform on cylinders (task 0857e): the test boat from its bare STEP; real clicks on the gangway's base and platform
in the main window with the Set-up window's own buttons, page by page (a picture of each); a slider, its stop, Back to start; Keep still
at sea; the panel 4 Motion > Platforms on cylinders; Ctrl+Z.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_platforms.py
Screenshots and ui_test_platforms.log go to $UITEST_OUT (default ~/fresing_ui_test_platforms).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "platforms",
    "checks": 10,
    "run": "app",
    "about": ("Real app: Platform on cylinders – clicks on the base and the platform and the Set-up window's buttons, each page drawn, "
              "a slider that stops, kept still at sea, Ctrl+Z (ui_test_platforms.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_platforms"))
DATA = os.path.join(HERE, "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_platforms.log"), "w")
RESULTS, STEPS, S = [], [], {}
U = "TEST.PLATFORMS#1"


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


def item():
    return mod("blender.platforms").active(scene())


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
    op("fresing.import_step", filepath=os.path.join(DATA, "test_platforms_a.step"), quality="normal")
    return 1.0


@step
def s_imported():
    if ui_wait.more("test_platforms_a.step imported", lambda: len(mod("blender.build").model_roots(scene())) == 1, end=240.0):
        return "again"
    return 2.0


@step
def s_view():
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    rv = view(main_window())[1].data
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(66.0), 0.0, math.radians(35.0))).to_quaternion()
    rv.view_location, rv.view_distance = (3.0, 1.0, 2.5), 24.0
    return 1.5


@step
def s_open():
    res = op("fresing.platform_setup", new=True)
    check("Platform on cylinders… opens", "FINISHED" in res and scene().fresing.setup_kind == "PLATFORM", str(res))
    return 2.0


@step
def s_window():
    if ui_wait.more("the Set-up window", lambda: setup_window() is not None):
        return "again"
    mod("blender.ops_setup").restore_tabs()
    shot(setup_window(), "page_0")
    S["clicked"] = click_part("BOAT.ASM#1/GANGWAY.BASE#1")
    return 1.0


@step
def s_base():
    if ui_wait.more("the base is selected", lambda: "GANGWAY.BASE" in selected()):
        return "again"
    page("fresing.platform_pick", what="base")
    check("a click on the base", S["clicked"] and item() is not None and item().base is not None, f"{selected()[:3]}")
    shot(setup_window(), "page_1")
    page("fresing.setup_go", step=1)
    S["clicked"] = click_part("PLATFORM.ASM#1/PLATFORM#1")
    redraw()
    return 1.0


@step
def s_plat():
    if ui_wait.more("the platform is selected", lambda: "PLATFORM" in selected()):
        return "again"
    page("fresing.platform_pick", what="plat")
    legs = mod("blender.platforms").draft(item())["legs"]
    check("a click on the platform finds its six cylinders", S["clicked"] and len(legs) == 6 and all(g["use"] for g in legs),
          ", ".join(g["name"] for g in legs))
    redraw()
    S["k"] = 1
    return 1.0


@step
def s_pages():
    k = S["k"]
    shot(setup_window(), f"page_{k + 1}")
    if k < 3:
        page("fresing.setup_go", step=k + 1)
        redraw()
        S["k"] = k + 1
        return "again", 0.8
    S["at"] = part("PLATFORM.ASM#1/PLATFORM#1").matrix_world.copy()
    page("fresing.platform_make")
    P = mod("blender.platforms")
    check("set up", P.problem(scene(), item()) == "" and len(P.cylinders_of(scene(), item())) == 6,
          f"{len(P.joints_of(scene(), item()))} joints, {S['presses']} clicks and buttons")
    item().height, item().tilt_y = 0.3, 0.12
    redraw()
    return 1.0


def off():
    now = part("PLATFORM.ASM#1/PLATFORM#1").matrix_world
    return max(abs(a - b) for ra, rb in zip(now, S["at"]) for a, b in zip(ra, rb))


@step
def s_moved():
    errors = mod("blender.ball_pick").test_errors(scene())
    check("its sliders move it, every ball stays in its socket", off() > 0.29 and max(errors.values()) < 0.01,
          f"{max(errors.values()):.4f} mm")
    shot(main_window(), "view_try")
    item().height = 9.0
    redraw()
    return 1.0


@step
def s_stopped():
    text, bad = mod("blender.platforms").state_words(scene(), item())
    check("a slider stops where the first cylinder ends", text.startswith("Stops here: 'LEG.") and not bad and item().height < 1.2, text)
    shot(setup_window(), "page_stop")
    page("fresing.platform_start")
    return 0.5


@step
def s_back():
    check("Back to start", off() < 1e-5, f"{off():.1e}")
    s = scene().fresing
    s.background, s.sea_state = "SEA", "ROUGH"
    s.vessel.heading, s.vessel.enabled = "BEAM", True
    item().still = True
    with override():
        bpy.ops.ed.undo_push(message="At sea")
    redraw()
    return 2.0


@step
def s_sea():
    k = S.setdefault("f", 0)
    if k < 6:
        scene().frame_set(1 + 30 * k)
        S.setdefault("ship", []).append(part("BOAT.ASM#1/HULL#1").matrix_world.translation.z)
        S.setdefault("offs", []).append(off())
        S.setdefault("balls", []).append(max(mod("blender.ball_pick").test_errors(scene()).values()))
        S["f"] = k + 1
        return "again", 0.3
    rise = max(S["ship"]) - min(S["ship"])
    check("kept still at sea", rise > 0.1 and max(S["offs"]) < 2e-5, f"ship {rise * 1000:.0f} mm, platform {max(S['offs']) * 1000:.3f} mm")
    check("every ball stays in its socket at sea", max(S["balls"]) < 0.01, f"{max(S['balls']):.4f} mm")
    s = scene().fresing
    log("ship", [round(z * 1000) for z in S["ship"]], "fps", scene().render.fps, scene().render.fps_base,
        {p.identifier: getattr(s.vessel, p.identifier) for p in s.vessel.bl_rna.properties
         if p.type in ("FLOAT", "ENUM", "BOOLEAN", "INT")}, "scale", scene().unit_settings.scale_length)
    shot(setup_window(), "page_sea")
    with override():
        bpy.ops.fresing.setup_close("EXEC_DEFAULT", True)
    mod("blender.panels").show_only(("FRESING_PT_platforms",))
    redraw()
    return 1.5


@step
def s_remove():
    shot(main_window(), "panel")
    op("fresing.platform_remove")
    s = scene().fresing
    S["ok"] = not len(s.platforms) and not len(s.cylinders) and not len(s.joints)
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    P = mod("blender.platforms")
    ok = item() is not None and P.problem(scene(), item()) == "" and len(P.cylinders_of(scene(), item())) == 6
    check("Remove takes it off, Ctrl+Z brings it back", S["ok"] and ok, P.problem(scene(), item()) if item() is not None else "gone")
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
