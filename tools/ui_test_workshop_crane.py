"""Real-app test, task 0617: the overhead crane made by the app, in the real Blender – the crane is made over the test
mill and reads as a model of the project, the top bar's ▶ plays its lead motion "Lift and move" (the hook goes from
the pick point to the place point, the rope on the hook block all the way), Build makes the animation, a change of
span and Undo bring back the crane it was, and the saved project reopened still has a rope that follows the hook –
the real app opens a project with Python scripts off, so this proves the rope's driver needs none.

    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_workshop_crane.py
The log goes to $UITEST_OUT (default ~/fresing_ui_test_workshop_crane)."""

import importlib
import os
import time
import traceback

import bpy

META = {
    "key": "workshopcrane",
    "checks": 29,
    "run": "app",
    "about": ('Real app: the overhead crane made by the app (task 0617) – made over the test mill as a model with '
              'three slide joints, the top bar\'s play button runs Lift and move with the rope on the hook block all '
              'the way, Build, a wider span and Undo, and the saved project reopened with Python scripts off still '
              'has a rope that follows the hook (ui_test_workshop_crane.py)'),
}

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_workshop_crane"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_mill.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_workshop_crane.log"), "w")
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


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def wiggle():
    win, _area, region = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def crane():
    wc = mod("blender.workshop_crane")
    sc = bpy.context.scene
    roots = wc.cranes(sc)
    return wc, sc, (roots[0] if roots else None)


def rope_gap(wc, root):
    low, axis = wc.rope_reach(root)
    return abs(low - axis)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


@step
def s_make():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    wc, build = mod("blender.workshop_crane"), mod("blender.build")
    t0 = time.perf_counter()
    root, lm, pick, place = wc.set_up_example(sc)
    S["made"] = time.perf_counter() - t0
    S["pick"], S["place"] = pick.copy(), place.copy()
    with override():
        bpy.ops.ed.undo_push(message="Overhead crane")
    update()
    check("the crane is a model of the project beside the mill", len(build.model_roots(sc)) == 2 and wc.cranes(sc) == [root])
    names = [j.name for j in sc.fresing.joints]
    check("its three joints are in the project's joint list",
          all(f"Overhead crane {k}" in names for k in ("bridge", "trolley", "hoist")), str(names))
    js = [wc.joint(sc, root, k) for k in ("bridge", "trolley", "hoist")]
    check("each joint is a slide with limits", all(j is not None and j.kind == "SLIDE" and j.use_limits for j in js))
    tree = mod("blender.logic").Tree(sc)
    check("the part tree reads the crane", tree is not None)
    check("at 0 % the hook is over the pick point", (wc.hook_point(sc, root) - pick).length < 0.002)
    check("the rope reaches the hook block", rope_gap(wc, root) < 0.003, f"{rope_gap(wc, root) * 1000:.2f} mm")
    check("the lead motion Lift and move is in the top bar's list", sc.fresing.lead_motions.get(wc.LIFT_AND_MOVE) is not None)
    log(f"made in {S['made']:.2f} s")
    return 0.5


@step
def s_play():
    wc, sc, root = crane()
    lm = sc.fresing.lead_motions[wc.LIFT_AND_MOVE]
    lm.seconds = 2.0                                                       # (a short play for the test)
    with override():
        res = bpy.ops.fresing.lead_play("INVOKE_DEFAULT", index=list(sc.fresing.lead_motions).index(lm))
    check("the play button starts the lead motion", res == {"RUNNING_MODAL"}, str(res))
    S["t"] = time.time()
    S["worst"] = 0.0
    S["top"] = -1e9
    return 0.2


@step
def s_playing():
    wc, sc, root = crane()
    lm = sc.fresing.lead_motions[wc.LIFT_AND_MOVE]
    update()
    S["worst"] = max(S["worst"], rope_gap(wc, root))
    S["top"] = max(S["top"], wc.hook_point(sc, root).z)
    if lm.position < 99.99 and time.time() - S["t"] < 30.0:
        wiggle()
        return "wait"
    check("the play ran to 100 %", lm.position > 99.99, f"{lm.position:.1f} %")
    check("the hook ends over the place point", (wc.hook_point(sc, root) - S["place"]).length < 0.002)
    check("the hook travelled high between the two", S["top"] > max(S["pick"].z, S["place"].z) + 1.0, f"{S['top']:.2f} m")
    check("the rope stayed on the hook block while it played", S["worst"] < 0.003, f"{S['worst'] * 1000:.2f} mm")
    check("no part reads as moved by hand", not mod("blender.joints").free_moves(sc))
    return 0.5


@step
def s_build():
    wc, sc, root = crane()
    lead = mod("blender.lead_motions")
    lm = sc.fresing.lead_motions[wc.LIFT_AND_MOVE]
    lm.position = 0.0
    update()
    a = sc.fresing.animations.add()
    a.name, a.fps = "Lift", "25"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    lead.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=3.0)
    with override():
        res = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    check("Build makes the animation", res == {"FINISHED"} and sc.fresing.anim_baked == "Lift", str(res))
    worst = 0.0
    for f in (sc.frame_start, (sc.frame_start + sc.frame_end) // 2, sc.frame_end):
        sc.frame_set(f)
        update()
        worst = max(worst, rope_gap(wc, root))
    check("in the built animation the rope reaches the block at the first, middle and last frame", worst < 0.003,
          f"{worst * 1000:.2f} mm")
    check("the last frame has the hook over the place point", (wc.hook_point(sc, root) - S["place"]).length < 0.003)
    return 0.5


@step
def s_change():
    wc, sc, root = crane()
    mod("blender.animation").clear_keys(sc)
    with override():
        bpy.ops.ed.undo_push(message="Before the change")
    c = wc.crane_of(root)
    S["span"] = c.span
    S["objects"] = len(bpy.data.objects)
    c.span += 2.0
    t0 = time.perf_counter()
    wc.remake(sc, root, c)
    S["remade"] = time.perf_counter() - t0
    update()
    with override():
        bpy.ops.ed.undo_push(message="Wider crane")
    check("a wider span is made in place: no object more or less", len(bpy.data.objects) == S["objects"])
    check("the crane stores the new span", wc.crane_of(root).span == S["span"] + 2.0)
    check("the rope still reaches the block", rope_gap(wc, root) < 0.003)
    log(f"changed in {S['remade']:.2f} s")
    return 0.5


@step
def s_undo():
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    wc, sc, root = crane()
    update()
    check("Undo brings back the crane's span", root is not None and wc.crane_of(root).span == S["span"],
          str(wc.crane_of(root).span) if root is not None else "no crane")
    check("after Undo the crane still has its three joints",
          root is not None and all(wc.joint(sc, root, k) is not None for k in ("bridge", "trolley", "hoist")))
    check("after Undo the rope reaches the block", root is not None and rope_gap(wc, root) < 0.003)
    return 0.5


@step
def s_save():
    wc, sc, root = crane()
    lm = sc.fresing.lead_motions[wc.LIFT_AND_MOVE]
    lm.position = 60.0
    update()
    S["hook"] = wc.hook_point(sc, root).copy()
    S["file"] = os.path.join(OUT, "overhead crane é.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["file"])
    return 0.5


@step
def s_new():
    bpy.ops.wm.read_homefile(app_template="fresing_render")
    return 1.5


@step
def s_reopen():
    bpy.ops.wm.open_mainfile(filepath=S["file"])
    return 2.0


@step
def s_reopened():
    wc, sc, root = crane()
    update()
    check("the reopened project has the crane", root is not None)
    if root is None:
        return 0.2
    check("Python scripts are off for the reopened file (the real app's default)",
          not bpy.context.preferences.filepaths.use_scripts_auto_execute)
    check("the hook is where it was saved", (wc.hook_point(sc, root) - S["hook"]).length < 0.002)
    check("the rope reaches the block in the reopened project", rope_gap(wc, root) < 0.003)
    lm = sc.fresing.lead_motions[wc.LIFT_AND_MOVE]
    lm.position = 100.0
    update()
    check("the slider still moves the crane", (wc.hook_point(sc, root) - S["place"]).length < 0.002)
    check("… and the rope follows with scripts off", rope_gap(wc, root) < 0.003, f"{rope_gap(wc, root) * 1000:.2f} mm")
    rope = wc.objects(root)["rope/Hoist rope"]
    d = rope.data.shape_keys.animation_data.drivers[0].driver
    check("the rope's driver is a simple expression", d.is_simple_expression and d.is_valid)
    return 0.3


@step
def s_finish():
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
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 0.1
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
