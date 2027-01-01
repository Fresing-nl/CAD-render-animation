"""Real-app test, Set up a vehicle (task 0847a): the test car and the test truck, each from its bare STEP: a real click on the
body in the main window, then the Set-up window's own buttons, page by page (a picture of each) – both set up well under
2 minutes. The car then drives a curve with its sliders and goes back; at the truck a wheel is unticked and put back by
clicking its tyre, and a suspension that does not fit says why. Ctrl+Z takes the set-up off again. The side panel's
4 Motion > Vehicles on their wheels is drawn.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_vehicle.py
Screenshots and ui_test_vehicle.log go to $UITEST_OUT (default ~/fresing_ui_test_vehicle).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "vehicle",
    "checks": 27,
    "run": "app",
    "about": ("Real app: Set up a vehicle – the test car and the test truck from their bare STEP with a click on the body "
              "and the Set-up window's buttons, each page drawn, Try it, a wheel clicked back, Ctrl+Z "
              "(ui_test_vehicle.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_vehicle"))
DATA = os.path.join(HERE, "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_vehicle.log"), "w")
RESULTS, STEPS, S = [], [], {}
CASES = [("car", "test_car.step", "Body", (0.6, 0.0, 0.9)), ("truck", "test_truck.step", "Cab", (0.9, 0.0, 2.9))]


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
    return mod("blender.vehicle_rig").active(scene())


def part(name):
    B = mod("blender.build")
    return next(o for o in B.iter_parts(scene()) if o.get(B.PROP_NAME) == name)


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


def case():
    return CASES[S["i"]]


@step
def s_start():
    log("extension", pkg())
    win = main_window()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)      # the splash screen first (CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    S["i"] = 0
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    sc = scene()
    mod("blender.workspaces").use_all(sc)
    op("fresing.import_step", filepath=os.path.join(DATA, case()[1]), quality="normal")
    return 1.0


@step
def s_imported():
    if ui_wait.more(f"{case()[1]} imported", lambda: len(mod("blender.build").model_roots(scene())) == 1, end=240.0):
        return "again"
    return 2.0


@step
def s_view():
    win = main_window()
    area, region = view(win)
    rv = region.data
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(68.0), 0.0, math.radians(125.0))).to_quaternion()
    rv.view_location = (-1.4, 0.0, 0.8) if case()[0] == "car" else (-3.0, 0.0, 1.6)
    rv.view_distance = 9.0 if case()[0] == "car" else 17.0
    del win, area
    return 1.5


@step
def s_open():
    S["t0"], S["presses"] = time.time(), 0
    res = op("fresing.vehicle_setup", new=True)
    check(f"{case()[0]}: Set up a vehicle… opens", "FINISHED" in res and scene().fresing.setup_kind == "VEHICLE", str(res))
    return 2.0


@step
def s_window():
    if ui_wait.more("the Set-up window", lambda: setup_window() is not None):
        return "again"
    mod("blender.ops_setup").restore_tabs()
    S["clicked"] = click_part(case()[2])
    return 1.0


@step
def s_clicked():
    if ui_wait.more("the clicked part is selected", lambda: bool(selected())):
        return "again"
    check(f"{case()[0]}: a click on the {case()[2]} selects it", S["clicked"], f"{selected()[:4]}")
    page("fresing.vehicle_body")
    r = rig()
    VR = mod("blender.vehicle_rig")
    check(f"{case()[0]}: its four wheels on two axles are found", r is not None and VR.look_like(r) == "4 wheels on 2 axles",
          VR.look_like(r) if r is not None else "nothing")
    S["k"] = 0
    return 1.0


@step
def s_pages():
    """Every page: drawn, a picture, Next."""
    k = S["k"]
    win = setup_window()
    if k == 1 and case()[0] == "truck" and "tyre" not in S:
        return truck_wheel()
    shot(win, f"{case()[0]}_{k + 1}")
    if k < 4:
        page("fresing.setup_go", step=k + 1)
        redraw()
        S["k"] = k + 1
        return "again", 0.8
    page("fresing.vehicle_make")
    VR = mod("blender.vehicle_rig")
    took = time.time() - S["t0"]
    js = VR.joints_of(scene(), rig())
    check(f"{case()[0]}: set up in under 2 minutes", VR.why_not(scene(), rig()) == "" and took < 120.0,
          f"{took:.0f} s, {S['presses']} clicks and buttons, {len(js)} joints")
    redraw()
    return 1.0


def truck_wheel():
    """A wheel unticked by mistake, put back by clicking its tyre in the view."""
    VR = mod("blender.vehicle_rig")
    sp = VR.draft(rig())
    names = VR._name
    by = {VR._uid(o): names(o) for o in VR.parts_below(rig().top)}
    k = next(i for i, w in enumerate(sp["round"]) if any(by[p].startswith("Front L") for p in w["parts"]))
    if "off" not in S:
        page("fresing.vehicle_tick", index=k)
        S["off"] = VR.look_like(rig())
        S["name"] = next(by[p] for p in sp["round"][k]["parts"] if "Tyre" in by[p])
        S["hit"] = click_part(S["name"])
        return "again", 1.0
    if ui_wait.more("the tyre is selected", lambda: S["name"] in selected()):
        return "again"
    page("fresing.vehicle_wheel")
    S["tyre"] = VR.look_like(rig())
    check("truck: a wheel unticked is put back by clicking its tyre", S["off"] == "3 wheels on 2 axles" and S["hit"]
          and S["tyre"] == "4 wheels on 2 axles", f"{S['off']} -> {S['tyre']}")
    redraw()
    return "again", 0.5


@step
def s_try():
    VR, J = mod("blender.vehicle_rig"), mod("blender.joints")
    sc, r = scene(), rig()
    body = part(case()[2])
    S["at"] = body.matrix_world.copy()
    J.set_value(VR.joint(sc, r, "steer"), 0.3)
    J.set_value(VR.joint(sc, r, "2L.travel"), 0.05)
    r.forward = 3.0
    redraw()
    return 1.0


@step
def s_tried():
    VR, J = mod("blender.vehicle_rig"), mod("blender.joints")
    sc, r = scene(), rig()
    body = part(case()[2])
    went = (body.matrix_world.translation - S["at"].translation).length
    roll = J.get_value(VR.joint(sc, r, "1R.roll"))
    check(f"{case()[0]}: Forward drives a curve, the wheels roll", 1.5 < went < 6.0 and roll > 4.0,
          f"{went:.2f} m, front right wheel {roll:.2f} rad")
    shot(setup_window(), f"{case()[0]}_try")
    shot(main_window(), f"{case()[0]}_view")
    page("fresing.vehicle_start")
    return 0.5


@step
def s_back():
    body = part(case()[2])
    off = max(abs(a - b) for ra, rb in zip(body.matrix_world, S["at"]) for a, b in zip(ra, rb))
    check(f"{case()[0]}: Back to start", off < 1e-5, f"{off:.1e}")
    # a kind that does not fit says why
    r = rig()
    was = r.axles[0].suspension
    r.axles[0].suspension = "TRAILING_ARM"
    VR = mod("blender.vehicle_rig")
    why = [n.text for n in VR.notes(scene(), r) if n.bad]
    check(f"{case()[0]}: a suspension that does not fit says why, the made one waits", bool(why) and VR.is_stale(r),
          "; ".join(why[:1]))
    page("fresing.setup_go", step=3)
    redraw()
    S["was"] = was
    return 1.0


@step
def s_wrong():
    shot(setup_window(), f"{case()[0]}_wrong")
    r = rig()
    r.axles[0].suspension = S["was"]
    return 0.5


@step
def s_panel():
    """The side panel of the main window."""
    with override():
        bpy.ops.fresing.setup_close("EXEC_DEFAULT", True)
    return 1.5


@step
def s_panel_open():
    P = mod("blender.panels")
    P.show_only(("FRESING_PT_vehicles",))
    redraw()
    return 1.0


@step
def s_panel_shot():
    shot(main_window(), f"{case()[0]}_panel")
    n = len(mod("blender.vehicle_rig").joints_of(scene(), rig()))
    op("fresing.vehicle_remove")
    check(f"{case()[0]}: Remove takes its joints off", n > 0 and not len(scene().fresing.joints)
          and not len(scene().fresing.vehicle_rigs))
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    VR = mod("blender.vehicle_rig")
    ok = len(scene().fresing.vehicle_rigs) == 1 and len(VR.joints_of(scene(), scene().fresing.vehicle_rigs[0])) > 8
    check(f"{case()[0]}: Ctrl+Z brings the set-up back", ok)
    S["i"] += 1
    if S["i"] < len(CASES):
        _i[0] = STEPS.index(s_import) - 1
    return 0.5


# ----- task 0847b: a preset with a question, Ready for the road

@step
def p_import():
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    mod("blender.workspaces").use_all(scene())
    op("fresing.import_step", filepath=os.path.join(DATA, "test_car.step"), quality="normal")
    return 1.0


@step
def p_use():
    B, VP, VR = mod("blender.build"), mod("blender.vehicle_presets"), mod("blender.vehicle_rig")
    if ui_wait.more("the car imported", lambda: len(B.model_roots(scene())) == 1, end=240.0):
        return "again"
    if ui_wait.more("the window settled after the new project", lambda: not mod("blender.editors").busy()):
        return "again"
    if not S.setdefault("rest", 0):                     # the app closes the windows of the project before just after that
        S["rest"] = 1
        return "again", 3.0
    k = part("Front L Upright")
    k[B.PROP_NAME] = "Forging 77"
    S["knuckle"] = VR._uid(k)
    mod("blender.panels").show_only(("FRESING_PT_vehicles",))
    path = next(p for n, p, _w in VP.presets() if n == "Test car")
    with override():
        bpy.ops.fresing.vehicle_preset_use("INVOKE_DEFAULT", path=path)
    return 1.0


@step
def p_asked():
    F = mod("blender.form_window")
    if ui_wait.more("the question's window", lambda: F.windows("fresing.vehicle_preset_use")):
        return "again"
    return 1.5


@step
def p_answer():
    F, OP = mod("blender.form_window"), mod("blender.ops_vehicle_presets")
    win = F.windows("fresing.vehicle_preset_use")[0]
    shot(win, "preset_asks")
    asks = OP._ASKED["look"].match.asks
    check("preset: only the renamed part is asked", len(asks) == 1 and asks[0].ids[0] == S["knuckle"], asks[0].words if asks else "")
    with override(win):
        bpy.ops.fresing.vehicle_part_show("EXEC_DEFAULT", part=asks[0].ids[0])
        check("preset: the arrow shows the part", "Forging 77" in selected())
        bpy.ops.fresing.form_ok("EXEC_DEFAULT", True)
    return 1.5


@step
def p_made():
    VR = mod("blender.vehicle_rig")
    r = rig()
    ok = r is not None and VR.is_made(r) and VR.look_like(r) == "4 wheels on 2 axles"
    check("preset: the car is set up", ok and S["knuckle"] in VR.spec(r)["axles"][0]["sides"]["L"]["knuckle"])
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    mod("blender.workspaces").use_all(scene())
    return 1.5


@step
def c_place():
    L = mod("blender.lifting")
    with override():
        c = L.place(bpy.context, os.path.join(HERE, "..", "fresing_render", "data", "lifting", "AT-40"))
        L.apply_pose(scene(), c, "Working")
        bpy.ops.ed.undo_push(message="Ready")
    L.set_understood(True)
    mod("blender.panels").show_only(("FRESING_PT_lifting", "FRESING_PT_lifting_equipment"))
    redraw()
    return 1.5


@step
def c_road():
    shot(main_window(), "crane_before")
    op("fresing.crane_road")
    VP, VR, L = mod("blender.vehicle_presets"), mod("blender.vehicle_rig"), mod("blender.lifting")
    c = L.active_crane(scene())
    check("crane: Ready for the road", VP.mode_of(VR.spec(rig())) == "ROAD" and c.pose == "Travel" and VR.look_like(rig()) == "6 wheels on 3 axles")
    op("fresing.vehicle_steering", mode="SITE")
    check("crane: On site it can crab", VR.joint(scene(), rig(), "crab") is not None)
    mod("blender.joints").set_value(VR.joint(scene(), rig(), "crab"), math.radians(6.0))
    mod("blender.panels").show_only(("FRESING_PT_vehicles",))
    redraw()
    return 1.5


@step
def c_undo():
    shot(main_window(), "crane_panel")
    with override():
        bpy.ops.ed.undo()
        bpy.ops.ed.undo()
    check("crane: Ctrl+Z twice takes it off its wheels", len(scene().fresing.vehicle_rigs) == 0)
    return 1.0


@step
def a_window():
    """Task 0847f: Drives in and sets up…, from its button's window."""
    mod("blender.panels").show_only(("FRESING_PT_lifting", "FRESING_PT_lifting_equipment"))
    with override():
        bpy.ops.fresing.crane_arrive("INVOKE_DEFAULT")
    return 1.0


@step
def a_make():
    F = mod("blender.form_window")
    if ui_wait.more("the arrival's window", lambda: F.windows("fresing.crane_arrive")):
        return "again"
    if not S.setdefault("drawn", 0):
        S["drawn"] = 1
        return "again", 1.5
    win = F.windows("fresing.crane_arrive")[0]
    shot(win, "arrive_window")
    with override(win):
        bpy.ops.fresing.form_ok("EXEC_DEFAULT", True)
    return 1.5


@step
def a_made():
    s = scene().fresing
    shot(main_window(), "arrive_made")
    kinds = [b.kind for b in s.animations[0].blocks] if len(s.animations) else []
    check("arrival: ordinary steps", kinds[:4] == ["POSE", "DRIVE", "JOINT", "JOINT"] and len(s.drives) == 1, " ".join(kinds))
    with override():
        bpy.ops.ed.undo()
    s = scene().fresing
    check("arrival: Ctrl+Z takes it away", not len(s.animations) and not len(s.drives) and not len(s.vehicle_rigs))
    return 1.0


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
