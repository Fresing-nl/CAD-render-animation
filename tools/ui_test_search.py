"""Real-app test, task 0537c: one search inside the app.

The crane imported. Fresing > Search… is in the menu; its window opens (a function window with one field). Typing
"turntabel" into the field (real keys) gives the Turntable's function row first, marked as a slip; Return ends the typing
and Return again does the row's Go there: 5 Scene & Render opens down to Turntable and its button is pointed at. Guide
opens the guide at its section (the call is recorded, no browser); the guide's index came from the file shipped beside
the guide. "where are my renders" gives the guide's section first; ↓ ↓ moves the picked row. The Learning hub's field
puts its words into the window. Show me on the crane lesson's step "The boom turns" opens the lesson at that step. Esc
closes the window. Pictures of the window (2560 px wide screen shot + a crop) go to $UITEST_OUT.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 2560x1440x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 2560 1440 --python tools/ui_test_search.py
Screenshots and ui_test_search.log go to $UITEST_OUT (default ~/fresing_ui_test_search).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "search",
    "checks": 23,
    "run": "app",
    "about": ('Real app: one search inside the app (task 0537c) – Fresing > Search… opens its window, "turntabel" typed'
              ' gives the Turntable first (a slip), Return twice = Go there opens its panel and points at the button, '
              'Guide opens its section, "where are my renders" gives the guide\'s section first, arrows pick a row, the '
              "Learning hub's field fills the window, Show me opens the crane lesson at its step, Esc closes; task "
              "0710: the index is made as the window opens, a keystroke redraws only the search window, Go there on a "
              'menu row runs nothing (ui_test_search.py)'),
}

import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_search"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_search.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
RESULTS = []
S = {"guide": []}
OP = "fresing.search"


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
    return importlib.import_module(pkg() + ("." + name if name else ""))


def fw():
    return mod("blender.form_window")


def sw():
    return mod("blender.search_window")


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def wins():
    return fw().windows(OP)


def data():
    return fw().data(OP)


def field_point(win):
    """The field: the first row under the window's title row."""
    _area, reg = form_shots.page(win)
    scale = bpy.context.preferences.system.ui_scale or 1.0
    return reg.x + reg.width // 2, reg.y + reg.height - int(62 * scale)


def typed(win, text, x, y):
    for c in text:
        k = {" ": "SPACE"}.get(c) or c.upper()
        win.event_simulate(type=k, value="PRESS", unicode=c, x=x, y=y)
        win.event_simulate(type=k, value="RELEASE", x=x, y=y)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=30.0):
    def fn():
        if "t_wait" not in S:
            S["t_wait"] = time.time()
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


wait_until("the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


@step
def s_open():
    check("Search… is in the Fresing menu", "fresing.search" in mod("blender.ui_topbar").entries())
    learning = mod("blender.learning")
    S["open_guide"] = learning.open_guide
    learning.open_guide = lambda anchor: S["guide"].append(anchor) or "file"      # no browser in the test
    sw()._IDX["idx"] = None                                           # task 0710: made as the window opens
    with override():
        r = bpy.ops.fresing.search("INVOKE_DEFAULT")
    check("Fresing > Search… opens its window", r == {"FINISHED"}, str(r))
    return 0.5


wait_until("the window opens", lambda: form_shots.ready_one(wins()))


@step
def s_type():
    win = wins()[0]
    check("the index is made as the window opens (not at the first key)", sw()._IDX["idx"] is not None)
    ops_setup = mod("blender.ops_setup")
    S["redraw_all"] = ops_setup.redraw_all
    S["redraws"] = 0

    def counted():
        S["redraws"] += 1
        S["redraw_all"]()
    ops_setup.redraw_all = counted
    check("the guide's index came from the file beside the guide", sw()._IDX["source"] in ("", "index")
          and (sw().index() is not None) and sw()._IDX["source"] == "index", sw()._IDX["source"])
    x, y = field_point(win)
    S["field"] = (x, y)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)        # into the field
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    return 0.5


@step
def s_type2():
    win = wins()[0]
    x, y = S["field"]
    if not data().text:
        typed(win, "turntabel", x, y)
    return 1.0


@step
def s_typed():
    d = data()
    check("typing goes into the field", d.text == "turntabel", repr(d.text))
    mod("blender.ops_setup").redraw_all = S["redraw_all"]
    check("a keystroke redraws only the search window (not every window)", S["redraws"] == 0, str(S["redraws"]))
    rows = sw().find(d.text)
    first = rows[0] if rows else None
    check("turntabel finds the Turntable's function first, as a slip", first is not None and first.kind == "function"
          and first.guide == "turntable" and first.typo, first.title if first else "nothing")
    S["first"] = first
    redraw()
    return 1.0


@step
def s_shot():
    path = shot("01_search_turntabel")
    form_shots.crop(path, wins()[0], os.path.join(OUT, "search_window.png"))
    win = wins()[0]
    x, y = S["field"]
    win.event_simulate(type="RET", value="PRESS", x=x, y=y)             # Return ends the typing …
    win.event_simulate(type="RET", value="RELEASE", x=x, y=y)
    return 0.6


@step
def s_go():
    win = wins()[0]
    form_shots.key(win, "RET")                                           # … and Return again: Go there
    return 1.0


@step
def s_went():
    panels = mod("blender.panels")
    f = mod("core.functions").FUNCTIONS[S["first"].fid]
    check("Go there opens its panel", panels.is_open(f.panel), f.panel)
    hl = mod("blender.highlight")
    target = hl._S.get("target") or {}
    check("Go there points at its button", target.get("panel") == f.panel, str(target.get("panel")))
    check("the window stays open", len(wins()) == 1)
    with override():
        bpy.ops.fresing.search_do("EXEC_DEFAULT", how="GUIDE", anchor=S["first"].guide)
    check("Guide opens the guide at its section", S["guide"] == ["turntable"], str(S["guide"]))
    check("the guide is shipped inside the extension", os.path.isfile(mod("blender.welcome").guide_file()))
    dirty = bpy.data.is_dirty
    with override():
        bpy.ops.fresing.search_do("EXEC_DEFAULT", how="GO", fid="help.save_in_use")
    msg = sw()._STATE["msg"]
    check("Go there on a menu row runs nothing and says where its line is", msg.startswith("It is in the File menu › Save")
          and bpy.data.is_dirty == dirty and not bpy.data.filepath, msg)
    data().text = "where are my renders"
    return 0.8


@step
def s_reading():
    rows = sw().find(data().text)
    check("where are my renders gives the guide's section first", rows and rows[0].kind == "guide"
          and rows[0].guide == "renders-folder", rows[0].title if rows else "nothing")
    win = wins()[0]
    form_shots.key(win, "DOWN_ARROW")
    form_shots.key(win, "DOWN_ARROW")
    return 0.6


@step
def s_arrows():
    check("↓ ↓ picks the third row", sw()._STATE["pick"] == 2, str(sw()._STATE["pick"]))
    form_shots.key(wins()[0], "UP_ARROW")
    return 0.6


@step
def s_up():
    check("↑ goes back a row", sw()._STATE["pick"] == 1, str(sw()._STATE["pick"]))
    bpy.context.window_manager.fresing_search_hub = "hose"            # the Learning hub's field, Return
    return 1.0


wait_until("the Learning hub's field puts its words into the window", lambda: data().text == "hose"
           and bpy.context.window_manager.fresing_search_hub == "" and len(wins()) == 1, 10)


@step
def s_lesson_row():
    data().text = "the boom turns"
    rows = [r for r in sw().find(data().text) if r.kind == "lesson"]
    check("the crane lesson's step is found", rows and rows[0].lesson.startswith("crane:"),
          rows[0].title if rows else "none")
    redraw()
    return 0.8


@step
def s_lesson_shot():
    path = shot("02_search_lesson")
    form_shots.crop(path, wins()[0], os.path.join(OUT, "search_window_lesson.png"))
    r = [r for r in sw().find(data().text) if r.kind == "lesson"][0]
    S["lesson"] = r.lesson
    with override():
        bpy.ops.fresing.search_do("EXEC_DEFAULT", how="SHOW", lesson=r.lesson, fid=r.fid)   # (unsaved: no question)
    return 1.0


wait_until("Show me opens the lesson at that step", lambda: mod("blender.lesson").running()
           and mod("blender.lesson").state()["lesson"] == "crane" and mod("blender.lesson").state()["step"]
           >= int(S["lesson"].split(":")[1]) - 1, 180)


@step
def s_esc():
    if wins():
        form_shots.key(wins()[0], "ESC")
    return 1.0


wait_until("no search window is left", lambda: not wins(), 10)


@step
def s_finish():
    mod("blender.learning").open_guide = S.get("open_guide") or mod("blender.learning").open_guide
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
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
