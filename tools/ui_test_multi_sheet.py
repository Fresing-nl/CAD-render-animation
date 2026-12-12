"""Real-app test, task 0612: a multi-crane lift's plan sheets in the real app.

0610's lift (two AT-100s, a 12 t beam on two lift points) proposed by its button; with the beam as the active load,
**Plan sheet (PDF)…** (its operator, as a button calls it) writes one PDF per crane and the combined one – files there,
pages counted (a crane's sheet 1 page or more, the combined sheet 1 + one per event) –, **Drawings (DXF)…** a plan and a
side view per event; nothing in the project changes; Ctrl+Z afterwards is harmless (the app runs, the Propose is
taken back, Ctrl+Shift+Z brings it).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ms xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_multi_sheet.py
"""

META = {
    "key": "multisheet",
    "checks": 14,
    "run": "app",
    "about": ("Real app: a multi-crane lift's plan sheets (task 0612) – two AT-100s and a beam proposed, Plan sheet "
              "(PDF) writes one PDF per crane and the combined one (pages counted), Drawings (DXF) a plan and a side "
              "view per event, the project unchanged, Ctrl+Z harmless (ui_test_multi_sheet.py)"),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_multi_sheet"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_multi_sheet.log"), "w")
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
def s_ready():
    sc = bpy.context.scene
    BL = mod("blender.lifting")
    ld = BL.plan(sc).loads[0]
    BL.plan(sc).load_index = 0
    if not BL.understood():
        BL.set_understood(True)                          # the planning-aid line (tools/ui_test_lifting.py tests it)
    sc.fresing.out_folder = os.path.join(OUT, "out")
    ml = mod("blender.lifting_multi")
    S["before"] = (ml._fingerprint(sc, lift(sc)), [(e.event, e.name) for e in lift(sc).events])
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    check("the beam is the active load, in the lift", mod("blender.lifting_multi_plan").lift_of(sc) is not None,
          ld.name)
    return 1.0


def pages(path):
    import re
    data = open(path, "rb").read()
    return len(re.findall(rb"/Type\s*/Page[^s]", data)) if data.startswith(b"%PDF") else -1


@step
def s_sheets():
    sc = bpy.context.scene
    it = lift(sc)
    MP = mod("blender.lifting_multi_plan")
    t0 = time.perf_counter()
    with override():
        res = bpy.ops.fresing.lifting_plan_sheet("EXEC_DEFAULT", True, show=False)
    S["t_pdf"] = time.perf_counter() - t0
    paths = MP.pdf_paths(sc, it)
    check("Plan sheet (PDF) on a multi-crane lift's load writes one PDF per crane and the combined one",
          res == {"FINISHED"} and all(os.path.exists(p) for p in paths.values()) and len(paths) == 3,
          f"{res} in {S['t_pdf']:.1f} s")
    n = {k: pages(p) for k, p in paths.items()}
    S["events"] = len(MP.data(sc, it, views=False).events)
    check("… a crane's sheet has a page or more", n["West"] >= 1 and n["East"] >= 1, str(n))
    check("… the combined sheet 1 page + one per event", n["combined"] == 1 + S["events"],
          f"{n['combined']} pages, {S['events']} events")
    msg = mod("blender.lifting").plan(sc).message
    check("… the panel says what was written", "crane sheets + the combined one" in msg, msg[:90])
    with override():
        res = bpy.ops.fresing.lifting_plan_dxf("EXEC_DEFAULT", True, show=False)
    folder = mod("blender.lifting_plan").dxf_dir(sc)
    got = [f for f in os.listdir(folder) if MP.dxf_names(it).match(f)] if os.path.isdir(folder) else []
    check("Drawings (DXF) writes a plan and a side view per event", res == {"FINISHED"}
          and len(got) == 2 * S["events"], f"{len(got)} files")
    ok = all("CRANE" in t and "LOAD" in t and "West" in t and "East" in t
             for t in (open(os.path.join(folder, f), encoding="ascii").read() for f in got))
    check("… each reads back with both cranes and the load", ok and bool(got))
    ml = mod("blender.lifting_multi")
    after = (ml._fingerprint(sc, lift(sc)), [(e.event, e.name) for e in lift(sc).events])
    check("nothing in the project changed", after == S["before"])
    key("Z", ctrl=True)
    return 2.0


@step
def s_after_undo():
    sc = bpy.context.scene
    it = lift(sc)
    check("Ctrl+Z after the sheets: the app still runs, the lift stays", it is not None and it.made)
    key("Z", ctrl=True)
    return 2.0


@step
def s_after_undo2():
    sc = bpy.context.scene
    it = lift(sc)
    check("… a second Ctrl+Z takes the Propose back", it is not None and not it.made)
    key("Z", ctrl=True, shift=True)
    key("Z", ctrl=True, shift=True)
    return 2.0


@step
def s_after_redo():
    sc = bpy.context.scene
    it = lift(sc)
    check("Ctrl+Shift+Z brings the Propose back", it is not None and it.made)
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
