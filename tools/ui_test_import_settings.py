"""Real-app test, task 0340: the import settings window.

A STEP file picked in Import STEP…'s file browser opens the window first (the file browser calls the operator's execute
with the flag its invoke set; a simulated click in Blender's file browser is not possible under xvfb): the file's name
and parts, its colours as rows with their defaults and no hex code in the words; Esc over the window imports nothing;
picked again, one colour switched to Material and a paint look picked for another in its fold-out, Return over the
window is Continue – the import runs in the background with those choices and stores them with the model; Update to
new revision… opens the window with the model's own choices and the new revision's new colour, Continue updates and
the report names the new colour. A picture of the window (the guide's).

    xvfb-run -a -s "-screen 0 1800x2600x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_import_settings.py
Screenshots and the log go to $UITEST_OUT (default ~/fresing_ui_test_import_settings)."""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "importsettings",
    "checks": 24,
    "run": "app",
    "about": ('Real app: the import settings window (task 0340) – a picked STEP file shows its colours with their '
              'defaults, Esc imports nothing, Return imports with a switched row and a picked look, Update to new '
              'revision… keeps the choices and names the new colour (ui_test_import_settings.py)'),
}

import importlib
import os
import shutil
import subprocess
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_import_settings"))
MODEL = os.path.join(HERE, "..", "tests", "data", "test_painted.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_import_settings.log"), "w")
RESULTS = []
S = {}
ID = "fresing.import_settings"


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


def window():
    wins = mod("blender.form_window").windows(ID)
    return wins[0] if len(wins) == 1 and form_shots.ready(wins[0]) else None


def rows():
    return {r.name: r for r in bpy.context.window_manager.fresing_import_rows}


def picked(path):
    """What Blender does when the file browser of Import STEP… is confirmed: execute with the flag invoke set."""
    with override():
        return bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=path, ask=True, quality="draft")


def shot(name, win):
    whole = os.path.join(OUT, "whole_" + name)
    subprocess.run(["import", "-window", "root", whole], check=False)
    return form_shots.crop(whole, win, os.path.join(OUT, name))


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
    S["file"] = os.path.join(folder, "painted parts.step")
    shutil.copy(MODEL, S["file"])
    bpy.context.preferences.system.use_region_overlap = False
    win, area, _region = ui()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_pick():
    res = picked(S["file"])
    check("a picked file opens the import settings, nothing is read yet", res == {"CANCELLED"}
          and (mod("blender.ops_import")._ACTIVE_JOB is None), str(res))
    return 1.0


@step
def s_window():
    win = window()
    if win is None:
        wiggle()
        return "wait"
    r = rows()
    check("its colours are listed, most parts first", list(r)[:1] == ["#DFE0DB"] and len(r) == 6, str(list(r)))
    check("each with the rule's default", r["#DD7100"].choice == "PAINT" and r["#DFE0DB"].choice == "MATERIAL"
          and r["#2E5B8A"].choice == "PAINT" and r["#CBCBCB"].choice == "MATERIAL")
    check("in words, no hex code", all("#" not in it.words for it in r.values())
          and r["#DD7100"].words == "RAL 2000 Yellow orange", str([it.words for it in r.values()]))
    st = mod("blender.import_settings").STATE
    check("the file's parts are counted", st.get("parts") == 9, str(st.get("parts")))
    shot("window_import_settings.png", win)
    form_shots.key(win, "ESC")
    return 1.0


@step
def s_escaped():
    if mod("blender.form_window").windows(ID) and time.time() - S.setdefault("esc", time.time()) < 8:
        return "wait"
    check("Esc closes the window", not mod("blender.form_window").windows(ID))
    check("and imports nothing", bpy.context.scene.fresing.model_count == 0)
    picked(S["file"])
    return 1.5


@step
def s_choose():
    win = window()
    if win is None:
        wiggle()
        return "wait"
    r = rows()
    r["#DD7100"].choice = "MATERIAL"                     # the orange row switched to Material
    wm = bpy.context.window_manager
    wm.fresing_import_rows_index = list(r).index("#2E5B8A")
    _area, reg = form_shots.page(win)
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    with bpy.context.temp_override(window=win, area=area, region=reg):
        res = bpy.ops.fresing.import_row_look("EXEC_DEFAULT", look="P|paint_gloss")    # the fold-out's choice
    check("the fold-out picks a paint look for one colour", res == {"FINISHED"} and rows()["#2E5B8A"].look ==
          "paint_gloss", str(res))
    return 1.0


@step
def s_continue():
    win = window()
    if win is None:
        wiggle()
        return "wait"
    form_shots.key(win, "RET")                            # Return over the window: Continue
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t"] < 120:
        wiggle()
        return "wait"
    build = mod("blender.build")
    groups = {}
    for o in build.iter_parts(sc):
        groups.setdefault(o.get(build.PROP_NAME), []).append(o.get(build.PROP_GROUP))
    check("Continue imports with the window's choices: orange said Material",
          groups.get("BRACKET WHOLE") == ["S355J2"], str(groups.get("BRACKET WHOLE")))
    g = sc.fresing.groups.get("Colour #2E5B8A")
    check("the picked look reaches the colour's group", g is not None and g.material == "paint_gloss",
          g.material if g else "no group")
    root = build.model_roots(sc)[0]
    st = mod("blender.import_settings").settings(root)
    check("the choices are stored with the model", st is not None and {r.name: r.choice for r in st.rows}
          .get("#DD7100") == "MATERIAL")
    S["root"] = root.name
    return 0.5


@step
def s_update():
    b = os.path.join(OUT, "models é", "painted parts rev B.step")
    from importlib import util                             # the app's own Python has OpenCascade (the extension's)
    spec = util.spec_from_file_location("make_test_painted", os.path.join(HERE, "make_test_painted.py"))
    maker = util.module_from_spec(spec)
    spec.loader.exec_module(maker)
    maker.build(b, "B")
    S["b"] = b
    with override():
        res = bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=b, update_root=S["root"], ask=True,
                                          quality="draft")
    check("Update to new revision… opens the window too", res == {"CANCELLED"}, str(res))
    return 1.0


@step
def s_update_window():
    win = window()
    if win is None:
        wiggle()
        return "wait"
    r = rows()
    check("with the model's own choices", r.get("#DD7100") is not None and r["#DD7100"].choice == "MATERIAL")
    check("and the new revision's new colour, its default", r.get("#4C6B3F") is not None
          and r["#4C6B3F"].choice == "PAINT", str(list(r)))
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 1.0


@step
def s_updated():
    sc = bpy.context.scene
    if not sc.fresing.report_title.startswith("Model updated") and time.time() - S["t"] < 120:
        wiggle()
        return "wait"
    notes = [n.text for n in sc.fresing.report_notes]
    check("the update report names the new colour", any(n.startswith("New colour") for n in notes), str(notes))
    build = mod("blender.build")
    whole = [o.get(build.PROP_GROUP) for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "BRACKET WHOLE"]
    check("the model keeps its choice after the update", whole == ["S355J2"], str(whole))
    return 0.5


@step
def s_options():
    """Task 0342: a second file – the crane – with the import options: Simple bolts, a sub-assembly unticked."""
    crane = os.path.join(OUT, "models é", "crane options.step")
    shutil.copy(os.path.join(HERE, "..", "tests", "data", "test_crane_a.step"), crane)
    S["crane"] = crane
    res = picked(crane)
    check("a second file opens the window again", res == {"CANCELLED"}, str(res))
    return 1.0


@step
def s_options_window():
    win = window()
    tree = bpy.context.window_manager.fresing_import_tree
    if win is None or not len(tree):
        wiggle()
        return "wait"
    fw = mod("blender.form_window").data(ID)
    check("a second model keeps its CAD place by default", fw is not None and fw.floor is False)
    check("the file's sub-assemblies are rows of the tick tree", [it.label for it in tree] ==
          ["BOOM.ASM", "TROLLEY.ASM", "HYDRAULIC CYLINDER.ASM"], str([it.label for it in tree]))
    fw.fasteners = "SIMPLE"
    fw.more = True
    fw.choose = True
    next(it for it in tree if it.label.startswith("HYDRAULIC")).ticked = False
    IS = mod("blender.import_settings")
    check("the line says what the unticked row leaves out", "leaves out 2 parts" in IS.tree_line(), IS.tree_line())
    check("the bolts are counted", IS.STATE.get("fasteners_n") == 8, str(IS.STATE.get("fasteners_n")))
    check("the speed options are off", not fw.merge and not fw.hidden)
    fw.merge, fw.hidden = True, True                  # task 0341: on for the guide's picture, off again before Continue
    check("the merge line counts the ticked sub-assemblies", "2 sub-assemblies with" in IS.merge_line(fw),
          IS.merge_line(fw))
    fw.choose = False                                 # (the list folded: the speed options and the floor in the picture)
    for a in win.screen.areas:
        a.tag_redraw()
    S["t"] = time.time()
    return 1.5


@step
def s_options_shot():
    win = window()
    if win is None:
        return "wait"
    shot("window_import_options.png", win)
    fw = mod("blender.form_window").data(ID)
    fw.merge, fw.hidden = False, False                # (task 0341: the checks below are for the plain import)
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 1.0


@step
def s_options_imported():
    sc = bpy.context.scene
    if sc.fresing.model_count < 2 and time.time() - S["t"] < 120:
        wiggle()
        return "wait"
    build = mod("blender.build")
    names = [o.get(build.PROP_NAME, "") for o in build.iter_parts(sc)]
    check("the unticked sub-assembly is not imported", not any(n.startswith("HYDRAULIC CYLINDER") for n in names))
    bolts = [o for o in build.iter_parts(sc) if o.get(build.PROP_NAME, "").startswith("ISO ")]
    check("the bolts came in simple", len(bolts) == 8 and max(len(o.data.polygons) for o in bolts) <= 80,
          str([len(o.data.polygons) for o in bolts]))
    lines = [ln.text for ln in sc.fresing.report_left]
    check("the import report lists what was left out", any("unticked" in t for t in lines), str(lines))
    return 0.5


@step
def s_finish():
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
