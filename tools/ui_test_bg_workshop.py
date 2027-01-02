"""Real-app test, task 0639a: Background: Workshop with overhead crane, with Ctrl+Z as a user presses it.

The test mill is imported; then

* **Background** is set to Workshop with overhead crane (as the drop-down does it: the value set, then Blender's undo
  push): hall, crane, doors, contents, yard and *Lift and move* stand;
* **Ctrl+Z**: all gone, **Ctrl+Shift+Z**: all back – twice, and the project is redrawn each time;
* **Size: Small workshop** (task 0639d), Ctrl+Z, Ctrl+Shift+Z, Crane hall and Ctrl+Z: one undo step each way;
* the slider of **Lift and move** to 60 %, Ctrl+Z;
* another background and back again with Ctrl+Z: the hall stands again and still goes with its background;
* the **eaves changed** in the Surroundings maker, another background picked: the hall stays.

After every undo and redo each object pointer of the scene is one of the file's own (a datablock freed under undo stops
Blender a little later).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/bgw xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_bg_workshop.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "bg_workshop",
    "checks": 17,
    "run": "app",
    "about": ("Real app: Background: Workshop with overhead crane (task 0639a) – picked, Ctrl+Z / Ctrl+Shift+Z twice, "
              "Lift and move, another background and Ctrl+Z, changed in the maker: it stays (ui_test_bg_workshop.py)"),
}

import importlib
import json
import os
import subprocess
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_bg_workshop"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_bg_workshop.log"), "w")
RESULTS = []
S = {}
STEPS = []
KIND = "WORKSHOP_CRANE"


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


def win():
    return bpy.context.window_manager.windows[0]


def view():
    a = max((x for x in win().screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    return a, next(r for r in a.regions if r.type == "WINDOW")


def ov():
    a, r = view()
    return bpy.context.temp_override(window=win(), screen=win().screen, area=a, region=r)


def key(t, **mods):
    _a, r = view()
    x, y = int(r.x + r.width * 0.5), int(r.y + r.height * 0.5)
    win().event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win().event_simulate(type=t, value="PRESS", x=x, y=y, **mods)
    win().event_simulate(type=t, value="RELEASE", x=x, y=y, **mods)


def redraw():
    for a in win().screen.areas:
        a.tag_redraw()
        for r in a.regions:
            r.tag_redraw()


def step(fn):
    STEPS.append(fn)
    return fn


def pick(kind):
    """As the drop-down does it: the value set, then the undo step Blender pushes after a button edit."""
    bpy.context.scene.fresing.background = kind
    bpy.ops.ed.undo_push(message="Background")
    redraw()


def state():
    """What stands now: (background, hall, cranes, joints, lead motions, contents + yard, the hall is the background's)."""
    sc = bpy.context.scene
    SB, MW, MC = mod("blender.surroundings"), mod("blender.maker_workshop"), mod("blender.maker_cranes")
    roles = sorted(ob.get(SB.TAG) for ob in SB._objects(sc))
    return (sc.fresing.background, MW.has_workshop(sc) and len(MW.objects(sc)), len(MC.roots(sc)),
            len(sc.fresing.joints), len(sc.fresing.lead_motions), roles, mod("blender.bg_workshop").ours(sc))


def sound():
    """Every object the scene, its collections and its joints point at is one of the file's own ("" = all are)."""
    sc = bpy.context.scene
    own = {ob.as_pointer() for ob in bpy.data.objects}
    for col in [sc.collection] + list(sc.collection.children_recursive):
        for ob in col.objects:
            if ob.as_pointer() not in own or (ob.parent is not None and ob.parent.as_pointer() not in own):
                return f"{col.name}: {ob.name}"
    for j in sc.fresing.joints:
        if j.motion is None or j.motion.as_pointer() not in own:
            return f"joint {j.name}"
    return ""


def gone(st):
    return st[0] == S["before"][0] and st[1:] == S["before"][1:]


@step
def s_start():
    check("the extension is on", pkg() is not None)
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    key("ESC")
    mod("blender.workspaces").use_all(bpy.context.scene)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_mill.step"))
    with ov():
        log("import", bpy.ops.fresing.import_step(filepath=data, quality="draft"))
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0:
        return "again"
    return 0.8


@step
def s_pick():
    bpy.ops.ed.undo_push(message="Ready")
    S["before"] = state()
    log("before", S["before"])
    pick(KIND)
    return 1.0


@step
def s_picked():
    st = S["with"] = state()
    check("picked: hall, crane, doors, contents, yard and Lift and move", st[0] == KIND and st[1] > 15 and st[2] == 1
          and st[3] >= S["before"][3] + 6 and st[4] == S["before"][4] + 1
          and st[5] == ["contents", "contents back", "contents end", "land", "yard"] and st[6], str(st))
    try:
        told, ok = mod("blender.bg_workshop").check_test(bpy.context.scene), True
    except ValueError as exc:
        told, ok = str(exc), False
    check("the hall is as it should be", ok, told)
    with ov():
        bpy.ops.view3d.view_all()
    subprocess.run(["import", "-window", "root", os.path.join(IMG, "0639a_picked.png")], check=False)
    key("Z", ctrl=True)
    return 1.5


def _undone(n):
    st = state()
    check(f"Ctrl+Z ({n}): all of it is gone", gone(st) and not sound(), f"{st} {sound()}")
    key("Z", ctrl=True, shift=True)
    return 1.5


def _redone(n):
    st = state()
    check(f"Ctrl+Shift+Z ({n}): all of it is back", st == S["with"] and not sound(), f"{st} {sound()}")
    key("Z", ctrl=True)
    return 1.5


@step
def s_undo1():
    return _undone(1)


@step
def s_redo1():
    return _redone(1)


@step
def s_undo2():
    return _undone(2)


@step
def s_redo2():
    st = state()
    check("Ctrl+Shift+Z (2): all of it is back", st == S["with"] and not sound(), f"{st} {sound()}")
    lm = bpy.context.scene.fresing.lead_motions[-1]
    lm.position = 60.0
    bpy.ops.ed.undo_push(message="Lift and move")
    return 1.0


@step
def s_moved():
    sc = bpy.context.scene
    j = mod("blender.workshop_crane").joint(sc, next(iter(mod("blender.maker_cranes").roots(sc).values())), "bridge")
    S["bridge"] = mod("blender.joints").get_value(j)
    check("Lift and move at 60 %: the bridge has travelled", S["bridge"] > 1.0, f"{S['bridge']:.2f} m")
    key("Z", ctrl=True)
    return 1.5


@step
def s_back_at_0():
    sc = bpy.context.scene
    j = mod("blender.workshop_crane").joint(sc, next(iter(mod("blender.maker_cranes").roots(sc).values())), "bridge")
    v = mod("blender.joints").get_value(j)
    check("Ctrl+Z: the crane is parked again", abs(v) < 1e-4 and state() == S["with"], f"{v:.3f} m")
    size("SMALL")
    return 1.0


def size(value):
    """Task 0639d: the row Size, as a click on it does it."""
    bpy.context.scene.fresing.env_workshop_size = value
    bpy.ops.ed.undo_push(message="Size")
    redraw()


def standing():
    """The size that stands, and the row's own."""
    sc = bpy.context.scene
    ws = mod("blender.maker_workshop").get(sc)
    return mod("core.bg_workshop").record(ws)["size"], sc.fresing.env_workshop_size


@step
def s_small():
    st = S["small"] = state()
    try:
        told, ok = mod("blender.bg_workshop").check_test(bpy.context.scene), True
    except ValueError as exc:
        told, ok = str(exc), False
    check("Size: Small workshop: the room stands with its light crane, as many joints as the hall had or fewer",
          ok and standing() == ("SMALL", "SMALL") and st[2] == 1 and st[3] <= S["with"][3] and st[4] == S["with"][4]
          and not sound(), f"{told} {st} {sound()}")
    subprocess.run(["import", "-window", "root", os.path.join(IMG, "0639d_small.png")], check=False)
    key("Z", ctrl=True)
    return 1.5


@step
def s_small_undone():
    check("Ctrl+Z: the hall stands again", state() == S["with"] and standing() == ("HALL", "HALL") and not sound(),
          f"{state()} {standing()} {sound()}")
    key("Z", ctrl=True, shift=True)
    return 1.5


@step
def s_small_redone():
    check("Ctrl+Shift+Z: the small workshop is back", state() == S["small"] and standing() == ("SMALL", "SMALL")
          and not sound(), f"{state()} {standing()} {sound()}")
    size("HALL")
    return 1.0


@step
def s_hall_by_size():
    check("Size: Crane hall: the hall as it was, nothing of the small workshop left", state() == S["with"]
          and standing() == ("HALL", "HALL") and not sound(), f"{state()} {standing()} {sound()}")
    pick("FACTORY")
    return 1.0


@step
def s_factory():
    st = state()
    check("another background: the hall, its crane and doors are gone", not st[1] and not st[2]
          and st[3:5] == S["before"][3:5] and not sound(), f"{st} {sound()}")
    key("Z", ctrl=True)
    return 1.5


@step
def s_hall_again():
    st = state()
    check("Ctrl+Z: the hall stands again and still goes with its background", st == S["with"] and not sound(),
          f"{st} {sound()}")
    mod("blender.maker_workshop").set_room(bpy.context.scene, "r1", eaves=8.0)
    bpy.ops.ed.undo_push(message="Eaves")
    return 1.0


@step
def s_changed():
    pick("COLOR")
    return 1.0


@step
def s_stays():
    sc = bpy.context.scene
    ws = mod("blender.maker_workshop").get(sc)
    st = state()
    check("eaves changed in the maker, another background: the hall stays", ws is not None and ws.rooms[0].eaves == 8.0
          and st[2] == 1 and not st[5], str(st))
    key("Z", ctrl=True)
    return 1.5


@step
def s_finish():
    ws = mod("blender.maker_workshop").get(bpy.context.scene)
    check("Ctrl+Z: background and changed hall as they were", state()[0] == KIND and ws.rooms[0].eaves == 8.0
          and not sound(), f"{state()} {sound()}")
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_bg_workshop.json"), "w"), indent=1, default=str)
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
        S["again"] = S.get("again", 0) + 1
        if S["again"] < 80:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
