"""Real-app test, task 1000g: before a model update the app says what would be lost.

The new revision of an invented machine has a unit that moved and whose parts have new names (found by itself), two equal
clamps with new names (nobody can tell which is which) and a sensor with a new name at another place. Update to new
revision… > Continue reads the file, then the window "What the update would lose" opens with nothing changed: Esc leaves
the project as it is. Again: the choices are picked, the list of losses gets empty, Return goes on, and the joint, the
hidden part and the group are on the new parts; Ctrl+Z brings the old model back. A picture of the window (the guide's).

    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_update_look.py
Screenshots and the log go to $UITEST_OUT (default ~/fresing_ui_test_update_look)."""

META = {
    "key": "updatelook",
    "checks": 16,
    "run": "app",
    "about": ('Real app: before a model update (task 1000g) – the window says what would be lost, Esc changes nothing, '
              'the picked parts keep their work, Ctrl+Z brings the old model back (ui_test_update_look.py)'),
}

import importlib
import os
import shutil
import subprocess
import sys
import time
import traceback

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_update_look"))
DATA = os.path.join(HERE, "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_update_look.log"), "w")
RESULTS = []
S = {}
ID = "fresing.update_look"
SETTINGS = "fresing.import_settings"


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


def window(idname=ID):
    wins = mod("blender.form_window").windows(idname)
    return wins[0] if len(wins) == 1 and form_shots.ready(wins[0]) else None


def shot(name, win):
    whole = os.path.join(OUT, "whole_" + name)
    subprocess.run(["import", "-window", "root", whole], check=False)
    return form_shots.crop(whole, win, os.path.join(OUT, name))


def named(name):
    return next((o for o in mod("blender.build").iter_parts(bpy.context.scene) if o.get("fr_name") == name), None)


def update():
    """What the file browser of Update to new revision… does when it is confirmed."""
    with override():
        return bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=S["b"], update_root=S["root"], ask=True,
                                           quality="draft")


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_set_up():
    ops_import = mod("blender.ops_import")
    cache = os.path.join(OUT, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    ops_import.use_cache_root(cache)
    folder = os.path.join(OUT, "models é")
    os.makedirs(folder, exist_ok=True)
    for r in "ab":
        S[r] = os.path.join(folder, f"machine rev {r.upper()}.step")
        shutil.copy(os.path.join(DATA, f"test_update_{r}.step"), S[r])
    bpy.context.preferences.system.use_region_overlap = False
    win, area, _region = ui()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():                                       # (a step of its own: the Esc above would cancel the import)
    with override():
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=S["a"], quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_work():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t"] < 120:
        wiggle()
        return "wait"
    S["root"] = mod("blender.build").model_roots(sc)[0].name
    logic, joints = mod("blender.logic"), mod("blender.joints")
    logic.set_hidden(named("COVER"), True)                                          # in the unit that moved
    jaw = next(o for o in mod("blender.build").iter_parts(sc) if o.get("fr_name") == "CLAMP JAW"
               and o.parent.get("fr_name") == "CLAMP 1")
    joints.create(sc, "SLIDE", [jaw], jaw.matrix_world.translation.copy(), Vector((0, 1, 0)), name="Clamp stroke")
    named("SENSOR")["fr_group_manual"] = sc.fresing.groups[0].name
    with override():
        bpy.ops.ed.undo_push(message="The work before the update")
    check("Update to new revision… asks for the import settings first", update() == {"CANCELLED"})
    return 1.0


@step
def s_settings():
    win = window(SETTINGS)
    if win is None:
        wiggle()
        return "wait"
    form_shots.key(win, "RET")
    return 1.0


@step
def s_looks():
    win = window()
    if win is None:
        wiggle()
        return "wait"
    UA = mod("blender.update_ask")
    p = UA.STATE["preview"]
    check("Motion names the lost joint before Update", any(r[:3] == ["Joint", "Clamp stroke", "lost"]
                                                           for r in p.motion), str(p.motion))
    said = "\n".join(p.lines)
    check("the window names the joint that would go", 'Joint "Clamp stroke" goes' in said, said)
    check("and the group picked by hand", "Material group" in said and "SENSOR" in said, said)
    check("not the hidden cover of the unit that moved with new names", "COVER" not in said, said)
    names = [r.name for r in p.rows]
    check("two choices: the clamp that has an equal, and the sensor", names == ["CLAMP 1", "SENSOR"], str(names))
    check("nothing has changed yet", named("SENSOR") is not None and named("PROBE") is None
          and len(bpy.context.scene.fresing.joints) == 1)
    shot("window_update_look.png", win)
    form_shots.key(win, "ESC")
    return 1.5


@step
def s_escaped():
    if mod("blender.form_window").windows(ID) and time.time() - S.setdefault("esc", time.time()) < 8:
        return "wait"
    s = bpy.context.scene.fresing
    check("Esc closes it and the project is as it was", not mod("blender.form_window").windows(ID)
          and named("SENSOR") is not None and len(s.joints) == 1 and "nothing changed" in s.last_message, s.last_message)
    check("again: the same way in", update() == {"CANCELLED"})
    return 1.0


@step
def s_settings_again():
    win = window(SETTINGS)
    if win is None:
        wiggle()
        return "wait"
    form_shots.key(win, "RET")
    return 1.0


@step
def s_choose():
    if window() is None:
        wiggle()
        return "wait"
    UA = mod("blender.update_ask")
    d = mod("blender.form_window").data(ID)
    for k, want in ((0, "CLAMP RIGHT"), (1, "PROBE")):
        items = UA.STATE["items"].get(UA.shown()[k][0]) or UA._items(k)(None, None)
        setattr(d, f"now_{k}", next(i[0] for i in items if i[1].startswith(want)))    # as a click in its list
    return 1.5


@step
def s_chosen():
    UA = mod("blender.update_ask")
    if UA.STATE.get("stale"):
        return "wait"
    win = window()
    check("with both picked nothing is lost", not UA.STATE["preview"].lines, str(UA.STATE["preview"].lines))
    check("both choices stay to be changed", len(UA.shown()) == 2)
    shot("window_update_chosen.png", win)
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 1.0


@step
def s_updated():
    sc = bpy.context.scene
    if not sc.fresing.report_title.startswith("Model updated") and time.time() - S["t"] < 120:
        wiggle()
        return "wait"
    logic, joints = mod("blender.logic"), mod("blender.joints")
    check("Return goes on: every part kept", "12 parts kept, 0 new, 0 missing" in sc.fresing.report_title,
          sc.fresing.report_title)
    check("Motion records the saved joint after Update", any(r[1] == "Clamp stroke" and r[2] != "lost"
                                                            for r in mod("blender.update_motion").report(sc)["rows"]))
    j = sc.fresing.joints.get("Clamp stroke")
    at = [mod("blender.build").logical_parent(o).get("fr_name") for o in joints.members(j)] if j else None
    check("the joint moves the clamp that was picked", at == ["CLAMP RIGHT"], str(at))
    check("the hidden cover stays hidden, the sensor its group", logic.is_hidden(named("COVER R2"))
          and named("PROBE").get("fr_group_manual"), "")
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undone():
    check("Ctrl+Z brings the old model back with its joint", named("SENSOR") is not None and named("PROBE") is None
          and len(bpy.context.scene.fresing.joints) == 1)
    mod("blender.ops_import").use_cache_root(None)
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


bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
