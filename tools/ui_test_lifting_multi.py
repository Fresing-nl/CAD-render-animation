"""Real-app test, task 0610: a multi-crane lift in the real app.

Two AT-100s from the library and a 12 t beam on two lift points: Propose (its button's operator, an undo step) gives
the lift's ONE slider in the Lead motions menu; Ctrl+Z takes the whole Propose back (no crash – CLAUDE.md 8, task
0565), Ctrl+Shift+Z brings it back; the slider dragged 0 → 100 % moves both cranes and the beam with them (by drivers);
the drop-down draws each crane's share bar (< 1 ms a draw), in the Client view too (read-only); Delete on the lift's
slider in the lead-motion editor deletes the lift and puts the beam back.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/lm xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lifting_multi.py
"""

META = {
    "key": "liftingmulti",
    "checks": 19,
    "run": "app",
    "about": ("Real app: a multi-crane lift (task 0610) – two AT-100s and a beam, Propose by its button gives ONE "
              "slider in the Lead motions menu, Ctrl+Z takes the Propose back and Ctrl+Shift+Z brings it, the "
              "slider dragged moves both cranes and the beam with them, the drop-down's share bars (< 1 ms a "
              "draw), in the Client view read-only, Delete on the renamed slider deletes the lift "
              "(ui_test_lifting_multi.py)"),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lifting_multi"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lifting_multi.log"), "w")
RESULTS = []
S = {}
STEPS = []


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


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def key(k, ctrl=False, shift=False):
    win, area, region = view()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", ctrl=ctrl, shift=shift, x=x, y=y)
    win.event_simulate(type=k, value="RELEASE", ctrl=ctrl, shift=shift, x=x, y=y)


def grab(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def lift(sc):
    ml = mod("blender.lifting_multi")
    L = ml.lifts(sc)
    return L[0] if len(L) else None


def load_off(sc, it, p):
    """How far the beam's hang empty is from the hang the core plays at ``p`` (m)."""
    import numpy as np
    ml = mod("blender.lifting_multi")
    want = ml.core_lift(sc, it).moment(p).poses[0]
    return float(np.linalg.norm(ml.load_matrix(sc, it)[:3, 3] - np.asarray(want)[:3, 3]))


@step
def s_splash():
    win = win0()
    win.event_simulate(type="ESC", value="PRESS")            # the splash (its own step, CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_setup():
    import numpy as np
    from mathutils import Vector
    sc = bpy.context.scene
    mod("blender.workspaces").use_all(sc)
    BL = mod("blender.lifting")
    RG = mod("blender.lifting_rig")
    ml = mod("blender.lifting_multi")
    data = os.path.join(os.path.dirname(mod("blender.lifting").__file__), "..", "data", "lifting", "AT-100")
    with override():
        c1 = BL.place(bpy.context, data, (-6.0, -10.0, 0.0), 0.0, "West")
        c2 = BL.place(bpy.context, data, (6.0, -10.0, 0.0), 0.0, "East")
        for c in (c1, c2):
            BL.apply_pose(sc, c, "Set up")
        ld = BL.new_box(sc, (9.0, 0.6, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Beam")
        bpy.context.view_layer.update()
        for x in (-4.0, 4.0):
            RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    it = ml.add(sc, ld, [c1, c2], "Beam in tandem")
    for r in it.cranes:
        r.limit, r.limit_by = 75.0, "UI test"
    it.plumb_limit, it.plumb_by = 2.0, "UI test"
    ml.hold(it, ld.points[0].name, "West")
    ml.hold(it, ld.points[1].name, "East")
    S["n_lead"] = len(sc.fresing.lead_motions)
    with override():
        bpy.ops.ed.undo_push(message="two cranes and a beam")
    check("two cranes, a beam and a lift", len(BL.plan(sc).cranes) == 2 and lift(sc) is not None)
    return 1.0


@step
def s_propose():
    sc = bpy.context.scene
    it = lift(sc)
    t0 = time.perf_counter()
    with override():
        res = bpy.ops.fresing.multi_propose("EXEC_DEFAULT", True, lift=it.name)
    S["t_propose"] = time.perf_counter() - t0
    it = lift(sc)
    ml = mod("blender.lifting_multi")
    m = ml.master_of(sc, it)
    check("Propose (its button) gives the lift's slider in the Lead motions menu", res == {"FINISHED"}
          and m is not None and m.in_menu, f"{res} in {S['t_propose']:.2f} s")
    S["n_after"] = len(sc.fresing.lead_motions)
    check("… and each crane's lead motions, out of the menu",
          S["n_after"] - S["n_lead"] >= 3 and all(not x.in_menu for x in ml.generated(sc, it) if x != m),
          f"{S['n_after'] - S['n_lead']} lead motions")
    return 1.0


@step
def s_undo():
    key("Z", ctrl=True)
    return 2.0


@step
def s_after_undo():
    sc = bpy.context.scene
    it = lift(sc)
    check("Ctrl+Z after Propose: the app still runs, the lift's motions are gone",
          it is not None and len(sc.fresing.lead_motions) == S["n_lead"] and not it.made,
          f"{len(sc.fresing.lead_motions)} lead motions")
    check("… and no hang empty is left", not [o for o in bpy.data.objects if o.name.startswith("FR multi hang")])
    key("Z", ctrl=True, shift=True)
    return 2.0


@step
def s_after_redo():
    sc = bpy.context.scene
    it = lift(sc)
    ml = mod("blender.lifting_multi")
    check("Ctrl+Shift+Z brings the Propose back", it is not None and it.made
          and len(sc.fresing.lead_motions) == S["n_after"] and ml.master_of(sc, it) is not None)
    return 1.0


@step
def s_drag():
    sc = bpy.context.scene
    it = lift(sc)
    ml = mod("blender.lifting_multi")
    BL = mod("blender.lifting")
    m = ml.master_of(sc, it)
    lift_core = ml.core_lift(sc, it)
    worst_load, worst_j, ms = 0.0, 0.0, []
    for i in range(21):                                     # a drag: the slider's own setter, step by step
        p = 5.0 * i + (0.37 if 0 < i < 20 else 0.0)         # between the table's samples too
        t0 = time.perf_counter()
        m.position = p
        ms.append((time.perf_counter() - t0) * 1000.0)
        bpy.context.view_layer.update()
        worst_load = max(worst_load, load_off(sc, it, p))
        want = lift_core.joint_values(p)
        for k, vals in want.items():
            have = BL.values(sc, next(c for c in BL.plan(sc).cranes if c.name == k))
            for j, v in vals.items():
                worst_j = max(worst_j, abs(have.get(j, v) - v))
    ms.sort()
    check("dragged 0 → 100 %: the cranes' joints are the plan's", worst_j < 1e-2, f"{worst_j:.2e} (deg / mm)")
    check("… and the beam hangs where the cranes put it", worst_load < 0.001, f"{worst_load * 1000:.2f} mm")
    log(f"slider step {ms[len(ms) // 2]:.2f} ms (median), Propose {S['t_propose']:.2f} s")
    m.position = 50.0
    return 0.5


@step
def s_menu():
    ui_lm = mod("blender.ui_lead_motions")
    ui = mod("blender.ui_lifting_multi")
    S["menu0"], S["bars0"] = ui_lm.DRAWN["menu"], ui.TIMING["count"]
    win, area, region = view()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=win.width // 2, y=win.height // 2)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        bpy.ops.wm.call_panel(name="TOPBAR_PT_fresing_lead", keep_open=True)
    return 1.5


@step
def s_menu_drawn():
    ui_lm = mod("blender.ui_lead_motions")
    ui = mod("blender.ui_lifting_multi")
    check("the drop-down draws the lift's share bars", ui_lm.DRAWN["menu"] > S["menu0"]
          and ui.TIMING["count"] > S["bars0"], f"{ui.TIMING['count'] - S['bars0']} draws")
    check("… in under 1 ms a draw", ui.TIMING["last_ms"] < 1.0, f"{ui.TIMING['last_ms']:.3f} ms")
    grab("lifting_multi_menu.png")
    sc = bpy.context.scene
    rows = ui.rows(sc, lift(sc), 50.0)
    check("one bar per crane, the shares add up to 100 %", len(rows) == 2
          and abs(sum(r[2] for r in rows) - 1.0) < 1e-6, str([(r[0], round(r[1], 2)) for r in rows]))
    key("ESC")
    return 1.0


@step
def s_client():
    sc = bpy.context.scene
    mod("blender.workspaces").switch(sc, "Client view")
    return 2.0


@step
def s_client_menu():
    ui = mod("blender.ui_lifting_multi")
    lock = mod("blender.lock")
    check("the Client view is on (locked)", lock.ON[0])
    S["bars1"] = ui.TIMING["count"]
    win, area, region = view()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=win.width // 2, y=win.height // 2 + 3)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        bpy.ops.wm.call_panel(name="TOPBAR_PT_fresing_lead", keep_open=True)
    return 1.5


@step
def s_client_drawn():
    sc = bpy.context.scene
    ui = mod("blender.ui_lifting_multi")
    check("the Client view draws the share bars (read-only)", ui.TIMING["count"] > S["bars1"])
    grab("lifting_multi_client.png")
    key("ESC")
    with override():
        check("the Client view refuses Propose and Delete of the lift",
              not bpy.ops.fresing.multi_propose.poll() and not bpy.ops.fresing.multi_remove.poll())
    it = lift(sc)
    m = mod("blender.lifting_multi").master_of(sc, it)
    m.position = 80.0
    bpy.context.view_layer.update()
    check("the slider moves the beam in the Client view", load_off(sc, it, 80.0) < 0.001)
    mod("blender.workspaces").switch(sc, "All functions")
    return 2.0


@step
def s_delete():
    sc = bpy.context.scene
    it = lift(sc)
    ml = mod("blender.lifting_multi")
    m = ml.master_of(sc, it)
    m.name = "Beam lift (renamed)"                           # renamed in the editor: still the lift's slider
    check("the lift's slider renamed is still found", ml.master_of(sc, lift(sc)) is not None
          and ml.master_of(sc, lift(sc)).name == "Beam lift (renamed)")
    s = sc.fresing
    s.lead_index = next(i for i, x in enumerate(s.lead_motions) if x.name == "Beam lift (renamed)")
    with override():
        res = bpy.ops.fresing.lead_remove("EXEC_DEFAULT", True)
    import numpy as np
    ld = mod("blender.lifting").plan(sc).loads[0]
    bpy.context.view_layer.update()
    check("Delete on the lift's slider in the editor deletes the lift", res == {"FINISHED"} and lift(sc) is None
          and not [x for x in s.lead_motions if x.made_by], str(res))
    check("… and the beam stands where it stood", float(np.linalg.norm(np.array(ld.box.matrix_world)[:3, 3])) < 1e-4)
    key("Z", ctrl=True)
    return 2.0


@step
def s_delete_undone():
    sc = bpy.context.scene
    it = lift(sc)
    check("Ctrl+Z brings the deleted lift back", it is not None and it.made
          and mod("blender.lifting_multi").master_of(sc, it) is not None)
    return 0.5


@step
def s_finish():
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
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 1.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
