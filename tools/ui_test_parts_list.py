"""Real-app test, task 0568: Make > Parts list (CSV)… on the test crane.

The crane imported into a project saved as "Kran ø.blend". The Make panel draws the entry; a click (the operator
invoked as a button does) opens Blender's save browser in the project's folder with "Kran ø parts list.csv" and Whole
model; Return saves it: the file reads back with the PC's list separator, one row per different part, every placed
part counted, the totals line. With a sub-assembly selected and Selected sub-assembly picked in the browser only its
parts are listed. The operator is allowed in the Client view.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_parts_list.py
ui_test_parts_list.log goes to $UITEST_OUT (default ~/fresing_ui_test_parts_list).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "partslist",
    "checks": 18,
    "run": "app",
    "about": ("Real app: Make draws Parts list (CSV)…; a click opens the save browser in the project's folder as "
              "'<project> parts list.csv', Whole model; Return saves it – read back with the PC's separator, every part"
              ' counted, the totals; Selected sub-assembly lists only its parts (ui_test_parts_list.py)'),
}

import csv
import os
import shutil
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_parts_list"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_parts_list.log"), "w")
RESULTS = []
TMP = tempfile.mkdtemp(prefix="fr_parts é ")
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
PROJECT = os.path.join(TMP, "Kran ø.blend")
WANT = os.path.join(TMP, "Kran ø parts list.csv")
SUB = os.path.join(TMP, "boom.csv")
STATE = {"drawn": 0}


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
    import importlib
    return importlib.import_module(pkg() + "." + name)


def win0():
    return bpy.context.window_manager.windows[0]


def override():
    win = win0()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def key(k, win=None, **mods):
    win = win or win0()
    view = next((a for a in win.screen.areas if a.type in ("VIEW_3D", "FILE_BROWSER")), win.screen.areas[0])
    x, y = view.x + view.width // 2, view.y + view.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", **mods)
    win.event_simulate(type=k, value="RELEASE", **mods)


def browser_window():
    for win in bpy.context.window_manager.windows:
        if any(a.type == "FILE_BROWSER" for a in win.screen.areas):
            return win
    return None


def browser():
    """(params, operator) of an open save browser, or (None, None)."""
    win = browser_window()
    for area in (win.screen.areas if win else ()):
        if area.type == "FILE_BROWSER":
            sp = area.spaces.active
            return sp.params, getattr(sp, "active_operator", None)
    return None, None


def read(path):
    sep = mod("core.csv_out").separator()
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, delimiter=sep))


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_setup():
    key("ESC")                                               # the splash – in a step of its own: an Esc in the
    shutil.copyfile(SRC, os.path.join(TMP, "test_crane_a.step"))   # import's step would cancel the import
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=os.path.join(TMP, "test_crane_a.step"), quality="draft")
    STATE["t0"] = time.time()
    return 1.0


@step
def s_wait_import():
    s = bpy.context.scene.fresing
    if s.model_count == 0:
        if time.time() - STATE["t0"] > 300:
            check("the test crane imported", False, s.last_message)
            return 0.5
        return "again"
    check("the test crane imported", s.model_count == 1)
    bpy.ops.wm.save_as_mainfile(filepath=PROJECT)
    check("the project is saved as Kran ø", bpy.data.filepath == PROJECT, bpy.data.filepath)
    ui_top = mod("blender.ui_top")
    orig = ui_top.draw_parts_list

    def counted(layout):
        STATE["drawn"] += 1
        return orig(layout)
    STATE["orig"] = orig
    ui_top.draw_parts_list = counted
    for a in win0().screen.areas:
        a.tag_redraw()
    return 1.5


@step
def s_drawn():
    ui_top = mod("blender.ui_top")
    ui_top.draw_parts_list = STATE["orig"]
    check("the Make panel draws Parts list (CSV)…", STATE["drawn"] > 0, STATE["drawn"])
    check("the entry's text", ui_top.PARTS_TEXT == "Parts list (CSV)…", ui_top.PARTS_TEXT)
    check("refused in the Client view (task 0711)", "fresing.parts_list" not in mod("blender.lock").ALLOWED)
    with override():
        bpy.ops.fresing.parts_list("INVOKE_DEFAULT")
    return 1.5


@step
def s_browser():
    params, op = browser()
    check("a click opens the save browser", params is not None, "" if params is not None else "no browser")
    if params is None:
        return 0.5
    d = params.directory
    d = d.decode("utf-8") if isinstance(d, bytes) else d
    check("… in the project's folder", os.path.normpath(d) == os.path.normpath(TMP), d)
    check("… named '<project> parts list.csv'", params.filename == os.path.basename(WANT), params.filename)
    check("… for the whole model, hidden parts off", op is not None and op.scope == "WHOLE" and not op.hidden,
          f"{getattr(op, 'scope', None)} {getattr(op, 'hidden', None)}")
    key("RET", win=browser_window())
    return 1.5


@step
def s_saved():
    if not os.path.isfile(WANT) and browser_window() is not None:
        if not STATE.get("ret"):
            STATE["ret"] = time.time()
            key("RET", win=browser_window())                 # the first Return only ended the name field
            return "again"
        if time.time() - STATE["ret"] < 5:
            return "again"
    build = mod("blender.build")
    n = sum(1 for _ in build.iter_parts(bpy.context.scene))
    check("Return saves the file", os.path.isfile(WANT), WANT)
    if not os.path.isfile(WANT):
        return 0.5
    rows = read(WANT)
    check("the title line names the project", rows[0][0].startswith("Parts list – Kran ø"), rows[0][0])
    check("the columns split on the PC's separator", rows[1][:3] == ["Name", "File", "Count"], rows[1])
    body = rows[2:-2]
    counted = sum(int(r[2]) for r in body)
    check("every placed part counted once", counted == n, f"{counted} of {n}")
    check("the four ISO 4017 bolts are one row", any(r[0].startswith("ISO 4017") and r[2] == "4" for r in body),
          [r[:3] for r in body if r[0].startswith("ISO")])
    check("the totals line", rows[-1][0] == "Total" and rows[-1][2] == str(n), rows[-1])
    check("masses with their source", all(r[7] for r in body) and any(r[6] for r in body))
    STATE["whole"] = len(body)
    # a sub-assembly selected
    sc = bpy.context.scene
    tree = mod("blender.logic").Tree(sc)
    asm = max((o for o in sc.objects if o.get(build.PROP_KIND) == "assembly" and not o.get(build.PROP_ROOT)),
              key=lambda o: mod("blender.logic").part_count(o, tree) if
              mod("blender.logic").part_count(o, tree) < n else -1)
    STATE["sub_n"] = mod("blender.logic").part_count(asm, tree)
    for o in sc.objects:
        o.select_set(False)
    asm.select_set(True)
    bpy.context.view_layer.objects.active = asm
    with override():
        bpy.ops.fresing.parts_list("INVOKE_DEFAULT", filepath=SUB)
    return 1.5


@step
def s_sub_browser():
    params, op = browser()
    check("the browser opens again", params is not None and op is not None)
    if op is None:
        return 0.5
    op.scope = "SELECTED"
    key("RET", win=browser_window())
    return 1.5


@step
def s_sub_saved():
    if not os.path.isfile(SUB) and browser_window() is not None and not STATE.get("ret2"):
        STATE["ret2"] = True
        key("RET", win=browser_window())
        return "again"
    check("Selected sub-assembly saves", os.path.isfile(SUB), SUB)
    if os.path.isfile(SUB):
        rows = read(SUB)
        check("only the sub-assembly's parts", rows[-1][2] == str(STATE["sub_n"]), f"{rows[-1]} vs {STATE['sub_n']}")
        check("the title line says so", "selected:" in rows[0][0], rows[0][0])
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
        return 0.5
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
