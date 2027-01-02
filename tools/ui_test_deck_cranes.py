"""Real-app test, cranes on a ship's deck (task 0858b): the test workboat's own A-frame and knuckle-boom crane set up through the
Set-up window's buttons (every step of the A-frame drawn, a picture each) and taken into the plan with "This is a crane of this
vessel"; then, on the app's own vessel, Place a crane… with a real click on the deck: the crane belongs to her; Propose from the
ship, a no-go area typed, Ctrl+Z after each; a click on the deck's edge beside her side with Move. Then its winch at sea (task
0858d): Active worked out in the live view, the panel's line, the crane posed, Ctrl+Z.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x2600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_deck_cranes.py
Screenshots and ui_test_deck_cranes.log go to $UITEST_OUT (default ~/fresing_ui_test_deck_cranes).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender)
META = {
    "key": "deckcranes",
    "checks": 16,
    "run": "app",
    "about": ("Real app: cranes on a ship's deck – an A-frame and a pedestal crane set up in the workboat's model with the "
              "Set-up window, This is a crane of this vessel, a crane clicked onto the app's vessel, Propose from the ship, "
              "Ctrl+Z; its winch at sea in the live view (ui_test_deck_cranes.py)"),
}

import importlib
import math
import os
import shutil
import subprocess
import time
import traceback

import bpy
import numpy as np
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_deck_cranes"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_deck_cranes.log"), "w")
RESULTS = []
STEPS = []
S = {}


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
    wm = bpy.context.window_manager
    setup = mod("blender.ops_setup")
    return next(w for w in wm.windows if not setup.is_setup_window(w))


def override(win=None):
    win = win or main_window()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(idname, **kw):
    group, name = idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), name)("EXEC_DEFAULT", True, **kw)


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def shot_window(win, name):
    """A picture of one window (the Set-up window: its side panel fills it)."""
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    try:
        x, y, w, h = win.x, win.y, win.width, win.height
        main = main_window()
        top = main.height - (y + h) if y >= 0 else 0
        subprocess.run(["convert", full, "-crop", f"{w}x{h}+{x}+{max(0, top)}", "+repage",
                        os.path.join(OUT, name + ".png")], check=False)
    except Exception:  # noqa: BLE001
        shutil.copyfile(full, os.path.join(OUT, name + ".png"))


def step(fn):
    STEPS.append(fn)
    return fn


def new_project(step_path=None):
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    sc = main_window().scene          # (in a timer right after a load, bpy.context.scene can still be None)
    mod("blender.workspaces").use_all(sc)
    sc.fresing.out_folder = os.path.join(OUT, "work")
    mod("blender.lifting").forget()
    mod("blender.setup_crane").forget()
    if step_path:
        res = op("fresing.import_step", filepath=step_path, quality="normal")
        S["import"] = (os.path.basename(step_path), res, time.time())


def pixel_of(world):
    """The window pixel of a world point (the 3D view's region)."""
    region = view3d()[1]
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(world))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def click(px):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=px[0], y=px[1])
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=px[0], y=px[1])
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=px[0], y=px[1])


def view3d():
    win = main_window()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return area, next(r for r in area.regions if r.type == "WINDOW")


def view(location, distance, tilt=35.0, turn=20.0):
    area, _r = view3d()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = Quaternion((0, 0, 1), math.radians(turn)) @ Quaternion((1, 0, 0), math.radians(tilt))
    r3d.view_location = Vector(location)
    r3d.view_distance = distance
    area.spaces.active.clip_end = 2000.0
    redraw()


def key(type_, **kw):
    win = main_window()
    for v in ("PRESS", "RELEASE"):
        win.event_simulate(type=type_, value=v, x=S["px"][0], y=S["px"][1], **kw)


def plan():
    return mod("blender.lifting").plan(bpy.context.scene)


@step
def s_start():
    log("extension", pkg())
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)      # the splash screen first (CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    lifting = mod("blender.lifting")
    S["understood"] = lifting.understood(background=False)
    lifting.set_understood(True)
    S["lib"] = os.path.join(OUT, "library")
    shutil.rmtree(S["lib"], ignore_errors=True)
    os.makedirs(S["lib"], exist_ok=True)
    return 1.0


@step
def s_crawler():
    new_project(os.path.join(mod("pccheck.checks").DATA, "test_print_crane.step"))
    return 1.0


@step
def s_crawler_hook():
    sc = bpy.context.scene
    build = mod("blender.build")
    if len(build.model_roots(sc)) != 1:
        return "again"
    with override():
        mod("blender.print_model").set_up_test_model(sc)
        bpy.context.view_layer.update()
    part = next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "HOOK BLOCK")
    lo, hi = build.world_bounds([part])
    S["block"] = part.name
    S["middle"] = tuple((lo + hi) / 2)
    view(S["middle"], 2.5, tilt=90., turn=0.)
    return 0.6


@step
def s_click_hook():
    S["px"] = pixel_of(S["middle"])
    with override():
        bpy.ops.fresing.crane_from_hook("INVOKE_DEFAULT", True, library=S["lib"])
    click(S["px"])
    return 0.5


@step
def s_check_joints():
    S["proposal"] = mod("blender.ops_drawn").BANNER["text"]
    key("RET")
    return 0.8


@step
def s_check_hook():
    sc = bpy.context.scene
    check("one hook click proposes the joints, Enter adds only the crane",
          "hoist" in S["proposal"] and len(plan().cranes) == 1 and
          mod("blender.cable_lift").lifting_root(sc, sc.objects[S["block"]]), S["proposal"])
    return 0.5


@step
def s_import():
    new_project(mod("blender.deck_example").WORKBOAT)
    return 1.0


@step
def s_set_up():
    sc = bpy.context.scene
    if len(mod("blender.build").model_roots(sc)) != 1:
        return "again"
    with override():
        res = bpy.ops.fresing.crane_setup("EXEC_DEFAULT", True, kind="CRANE_AFRAME")
    check("Set up a crane… opens on A-frame", "FINISHED" in res and sc.fresing.setup_kind == "CRANE_AFRAME", str(res))
    return 3.0


@step
def s_rig():
    sc = bpy.context.scene
    setup, DE, SC = mod("blender.ops_setup"), mod("blender.deck_example"), mod("blender.setup_crane")
    wins = setup.setup_windows()
    if not wins and time.time() - S["import"][2] < 90:
        return "again"                             # (it opens from a timer: late on a busy machine)
    check("the Set-up window is open", len(wins) == 1, f"{len(wins)} windows")
    if wins:
        setup.restore_tabs()
        S["win"] = wins[0]
    with override():
        DE.set_up_aframe(sc, DE.IN_SHIP["A"])
    red = [p.text for p in SC.settings(sc).problems if p.severity == "red"]
    check("the A-frame set up with the buttons, Check finds nothing wrong", not red, "; ".join(red[:3]))
    S["k"] = S["shots"] = 0
    return 1.0


@step
def s_steps():
    sc = bpy.context.scene
    steps = mod("blender.setup_crane").STEP_LISTS["CRANE_AFRAME"]
    k = S["k"]
    if k > 0 and S.get("win") is not None:
        shot_window(S["win"], f"aframe_step_{k:02d}_{steps[k - 1][0]}")
        S["shots"] += 1
    if k < len(steps):
        mod("blender.ops_setup").go(sc, k)
        redraw()
        S["k"] += 1
        return "again"
    check(f"all {len(steps)} steps of the A-frame drawn", S["shots"] == len(steps), f"{S['shots']} pictures")
    return 0.5


@step
def s_adopt():
    sc = bpy.context.scene
    DE = mod("blender.deck_example")
    n = len(list(mod("blender.build").iter_parts(sc)))
    with override():
        DE.adopt(sc, S["lib"])
        DE.set_up_pedestal(sc, DE.IN_SHIP["P"])
        DE.adopt(sc, S["lib"])
    cranes = plan().cranes
    check("both are cranes of the vessel, her parts all there", len(cranes) == 2 and all(c.in_ship for c in cranes) and
          len(list(mod("blender.build").iter_parts(sc))) == n, f"{[c.name for c in cranes]}, {n} parts")
    return 0.5


@step
def s_vessel():
    for w in list(mod("blender.ops_setup").setup_windows()):
        with bpy.context.temp_override(window=w):
            bpy.ops.wm.window_close()
    S["win"] = None
    new_project()
    bpy.context.scene.fresing.background = "DECK"
    return 1.5


@step
def s_place():
    view((6.0, 2.0, 0.0), 45.0)
    S["at"] = np.array([2.0, 6.5, 0.0])
    with override():
        bpy.ops.ed.undo_push(message="Ready")
        res = bpy.ops.fresing.lifting_place("INVOKE_DEFAULT", True, path=mod("blender.deck_example").item("pedestal"))
    log("place", res)
    S["t0"] = time.time()
    return 3.0


@step
def s_place_wait():
    if not mod("blender.build").model_roots(bpy.context.scene) and time.time() - S["t0"] < 90:
        return "again"                             # (its model is read in the background; the view follows it)
    return 2.0


@step
def s_place_view():
    view((6.0, 2.0, 0.0), 45.0)
    return 1.0


@step
def s_place_click():
    S["px"] = pixel_of(S["at"])
    click(S["px"])
    return 3.0


@step
def s_placed():
    sc = bpy.context.scene
    LDK = mod("blender.lifting_deck")
    if not len(plan().cranes) and time.time() - S["t0"] < 90:
        return "again"
    ok = len(plan().cranes) == 1
    c = plan().cranes[0] if ok else None
    at = np.array(c.root.matrix_world.translation) if ok else np.zeros(3)
    check("a click on the deck puts the crane there, on the vessel", ok and LDK.on(sc, c).key == LDK.OWN and
          np.hypot(*(at - S["at"])[:2]) < 0.15 and abs(at[2]) < 0.02,
          f"{at.round(2)} on {LDK.on(sc, c).name if ok else '-'}")
    mod("blender.panels").show_only([("FRESING_PT_lifting", False, True), ("FRESING_PT_lifting_equipment", False, True)])
    with override():
        S["res"] = bpy.ops.fresing.lifting_area_add("EXEC_DEFAULT", True)
    return 1.0


@step
def s_area():
    check("Add a no-go area adds one", len(plan().cranes[0].areas) == 1, str(S["res"]))
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "deck.png")], check=False)
    key("Z", ctrl=True)
    return 1.5


@step
def s_undo_area():
    sc = bpy.context.scene
    LDK = mod("blender.lifting_deck")
    c = plan().cranes[0] if len(plan().cranes) else None
    check("Ctrl+Z takes the area off, the crane stays on the vessel", c is not None and not len(c.areas) and
          LDK.on(sc, c).key == LDK.OWN)
    with override():
        S["res"] = bpy.ops.fresing.lifting_areas_propose("EXEC_DEFAULT", True)
    return 1.0


@step
def s_proposed():
    # (nothing of the deck stands as high as the boom's foot within its reach but what the picture shows: an answer in words)
    check("Propose from the ship answers", S["res"] in ({"FINISHED"}, {"CANCELLED"}) and bool(plan().message),
          f"{S['res']} {plan().message}")
    with override():
        S["res"] = bpy.ops.fresing.lifting_place("INVOKE_DEFAULT", True, path=mod("blender.deck_example").item("aframe"))
    S["t0"] = time.time()
    return 3.0


@step
def s_second_click():
    S["px"] = pixel_of((9.0, 0.0, 0.0))
    click(S["px"])
    return 3.0


@step
def s_second():
    sc = bpy.context.scene
    LDK = mod("blender.lifting_deck")
    if len(plan().cranes) < 2 and time.time() - S["t0"] < 90:
        return "again"
    ok = len(plan().cranes) == 2
    check("the A-frame clicked onto the deck too: two cranes of one vessel", ok and
          all(LDK.on(sc, c).key == LDK.OWN for c in plan().cranes))
    plan().crane_index = 0
    with override():
        S["res"] = bpy.ops.fresing.lifting_areas_propose("EXEC_DEFAULT", True)
    names = [a.name for a in plan().cranes[0].areas]
    check("Propose finds the A-frame beside it", plan().cranes[1].name in names, str(names) if ok else "")
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "deck_two.png")], check=False)
    return 0.5


def winch():
    """(the crane, its hoist's motion, does the winch work in the view)"""
    sc = bpy.context.scene
    LS, L = mod("blender.winch_sea"), mod("blender.lifting")
    c = next(c for c in plan().cranes if c.name == S["crane"])
    ob = LS.hoist(sc, c).motion
    return c, ob, LS.KEY in ob and LS.is_on(ob), L


@step
def s_sea():
    win = main_window()
    if [o for o in win.modal_operators if "lifting_place" in o.bl_idname.lower()] and time.time() - S["t0"] < 120:
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=S["px"][0] + 3, y=S["px"][1])
        return "again"                             # (Place ends with the next mouse event and adds its own undo step then)
    sc = bpy.context.scene
    DE, VM = mod("blender.deck_example"), mod("blender.vessel_motion")
    S["crane"] = plan().cranes[0].name
    DE.set_to(sc, plan().cranes[0], Slew=0.0, **{"Main boom": 40.0, "Knuckle": -45.0, "Hoist": 4000.0})
    sc.fresing.sea_state = "ROUGH"
    VM.settings(sc).enabled = True
    VM.changed(sc)
    with override():
        bpy.ops.ed.undo_push(message="Sea on")
        S["res"] = bpy.ops.fresing.lifting_sea_mode("EXEC_DEFAULT", True, mode="ACTIVE")
    S["t0"] = time.time()
    return 1.0


@step
def s_active():
    c, ob, on, _L = winch()
    said = mod("blender.winch_sea").line(bpy.context.scene, c)[0]
    if not (on and "still moves" in said) and time.time() - S["t0"] < 60:
        redraw()
        return "again"
    check("Winch at sea > Active: worked out by itself in the live view, its line says how far the hook moves",
          on and "still moves" in said, f"{S['res']} {said}")
    S["key"] = ob.get(mod("blender.winch_sea").KEY)
    mod("blender.deck_example").set_to(bpy.context.scene, c, Hoist=5000.0)
    S["t0"] = time.time()
    return 1.0


@step
def s_active_posed():
    c, ob, on, L = winch()
    now = ob.get(mod("blender.winch_sea").KEY)
    if now == S["key"] and time.time() - S["t0"] < 60:
        return "again"
    check("the crane posed: the winch follows, the hoist keeps its value", on and now != S["key"] and
          abs(L.values(bpy.context.scene, c)["Hoist"] - 5000.0) < 1.0, str(L.values(bpy.context.scene, c)))
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "winch_sea.png")], check=False)
    mod("blender.deck_example").set_to(bpy.context.scene, c, Hoist=4000.0)
    return 1.5


@step
def s_active_undo():
    key("Z", ctrl=True)
    S["t0"] = time.time()
    return 1.5


@step
def s_active_undone():
    c, _ob, on, _L = winch()
    if on and time.time() - S["t0"] < 30:
        return "again"
    check("Ctrl+Z takes the mode back to Off and the winch out of the view", c.sea_mode == "OFF" and not on,
          f"{c.sea_mode}, winch in the view: {on}, hoist {_L.values(bpy.context.scene, c)['Hoist']:.0f}, "
          f"{len(bpy.context.window_manager.windows)} windows")
    with override():
        res = bpy.ops.fresing.lifting_sea_mode("EXEC_DEFAULT", True, mode="TENSION")
    c = winch()[0]
    why = mod("blender.winch_sea").refusal(bpy.context.scene, c, "TENSION")
    check("Tension, which this winch does not have, is refused in words", res == {"CANCELLED"} and c.sea_mode == "OFF" and
          "Constant tension" in why, f"{res} {why}")
    return 0.5


@step
def s_finish():
    mod("blender.lifting").set_understood(S.get("understood", False))     # preferences as they were (CLAUDE.md 8)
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
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
