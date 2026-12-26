"""Real-app test, task 0821: the app's windows open, close and follow a resize while functions in the side panel open,
close and slide and the mouse never stops – and no slide is left pointing at a panel that is gone (the state that stopped
Blender, ``handler_panel``; seen with ``tools/panel_slides.py`` before it stops anything).

Every window ``ops_setup.open_window`` makes: Edit lead motions…, Keep open, Settings, Set-up, an output, Assets, the first
set-up, the Surroundings maker, Lifting gear, Make lifting gear, Multi-crane lift. Then: a window as large as the main one;
windows resized right after opening and later (their page as wide as the window, the lead motions' strip there; most kinds
in ``ui_test_window_areas_small.py``); Blender's
editors shown and hidden with a sliding Properties panel; a view shown full screen or a broken project opened meanwhile.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/wa xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_window_areas.py

``UITEST_LONG=1000`` opens and closes that many windows (the task's long run) and skips the rest; ``UITEST_KINDS=lead,setup``
only these.
"""

META = {
    "key": "windowareas",
    "checks": 21,
    "run": "app",
    "about": "Real app: every app window opened and closed while panels slide, and resized (ui_test_window_areas.py)",
}

import collections
import ctypes
import importlib
import math
import os
import random
import subprocess
import sys
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
os.environ["FRESING_LOCATIONS_FILE"] = os.path.join(tempfile.mkdtemp(prefix="winareas_"), "locations.json")

import bpy  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import panel_slides  # noqa: E402
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_window_areas"))
MODEL = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
SKIP = os.environ.get("UITEST_SKIP_OPEN") == "1"            # without the round of openings (ui_test_window_areas_small.py)
LONG = int(os.environ.get("UITEST_LONG", "0"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_window_areas.log"), "w")
RESULTS, STEPS = [], []
R = random.Random(int(os.environ.get("UITEST_SEED", "821")))
S = {"folding": False, "gone": 0, "slides_at_close": 0, "closed": 0, "ticks": 0}
COUNT = collections.Counter()
TIMES = collections.defaultdict(list)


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
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def windows():
    return list(bpy.context.window_manager.windows)


def main_area():
    return max((a for a in windows()[0].screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)


def override(win=None):
    win = win or windows()[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, scene=win.scene,
                                     region=next(r for r in area.regions if r.type == "WINDOW"))


def region(area, kind):
    return next(r for r in area.regions if r.type == kind)


def step(fn):
    STEPS.append(fn)
    return fn


# --- X11: a user's hand on the window's border (Blender has no way to resize a window) ------------------------------

def resize(win, w, h) -> bool:
    x = ctypes.CDLL("libX11.so.6")
    x.XOpenDisplay.restype = ctypes.c_void_p
    x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x.XDefaultRootWindow.restype = ctypes.c_ulong
    d = x.XOpenDisplay(None)
    if not d:
        return False
    root, parent, kids, n = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.POINTER(ctypes.c_ulong)(), ctypes.c_uint()
    x.XQueryTree.argtypes = [ctypes.c_void_p, ctypes.c_ulong] + [ctypes.c_void_p] * 4
    x.XQueryTree(d, x.XDefaultRootWindow(d), ctypes.byref(root), ctypes.byref(parent), ctypes.byref(kids), ctypes.byref(n))
    geo = [ctypes.c_ulong(), ctypes.c_int(), ctypes.c_int()] + [ctypes.c_uint() for _ in range(4)]
    x.XGetGeometry.argtypes = [ctypes.c_void_p, ctypes.c_ulong] + [ctypes.c_void_p] * 7
    done = False
    for i in range(n.value):
        x.XGetGeometry(d, kids[i], *[ctypes.byref(g) for g in geo])
        if (geo[3].value, geo[4].value) == (win.width, win.height):
            x.XResizeWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_uint, ctypes.c_uint]
            x.XResizeWindow(d, kids[i], int(w), int(h))
            done = True
    x.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x.XSync(d, 0)
    x.XCloseDisplay.argtypes = [ctypes.c_void_p]
    x.XCloseDisplay(d)
    return done


def shot(name):
    for w in windows():
        for a in w.screen.areas:
            a.tag_redraw()
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    subprocess.run(["import", "-window", "root", os.path.join(IMG, name)], check=False)
    log("picture", name)


# --- the two things that never stop: the mouse, and functions opening and closing in the side panel -----------------

def ticker():
    try:
        S["ticks"] += 1
        for w in windows():
            w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=R.randrange(4, max(5, w.width - 4)),
                             y=R.randrange(4, max(5, w.height - 4)))
        if S["folding"]:
            panels = mod("blender.panels")
            name = R.choice(S["subs"])
            (panels.OPEN.discard if name in panels.OPEN else panels.OPEN.add)(name)
            for w in windows():
                for a in w.screen.areas:
                    a.tag_redraw()
            see()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    return 0.013


def see():
    if panel_slides.available():
        st = panel_slides.state()
        S["sliding"] = len(st["sliding"])
        return st
    return {"sliding": [], "gone": 0}


def watch_closes():
    """Every area the app closes: what slid just before, and whether a slide points at nothing just after."""
    areas = mod("blender.areas")
    real = areas.close

    def close(win, area):
        before = len(see()["sliding"])
        gone = real(win, area)
        if gone:
            S["closed"] += 1
            S["slides_at_close"] += bool(before)
            S["gone"] += see()["gone"]
        return gone
    areas.close = close


# --- the windows ------------------------------------------------------------------------------------------------------

def _outputs():
    return R.choice(list(mod("blender.ops_make").outputs()))


OPEN = {
    "lead": lambda: bpy.ops.fresing.lead_edit("INVOKE_DEFAULT"),
    "keep": lambda: bpy.ops.fresing.lead_keep_open("INVOKE_DEFAULT"),
    "settings": lambda: bpy.ops.fresing.settings("INVOKE_DEFAULT"),
    "setup": lambda: bpy.ops.fresing.setup_window("INVOKE_DEFAULT"),
    "output": lambda: bpy.ops.fresing.make_window("EXEC_DEFAULT", key=_outputs()),
    "assets": lambda: bpy.ops.fresing.materials("INVOKE_DEFAULT"),
    "first": lambda: bpy.ops.fresing.first_setup("INVOKE_DEFAULT"),
    "maker": lambda: bpy.ops.fresing.maker(),
    "gear": lambda: bpy.ops.fresing.gear_window(),
    "own": lambda: bpy.ops.fresing.own_gear_open(),
    "multi": lambda: bpy.ops.fresing.multi_window(),
}
KINDS = [k for k in os.environ.get("UITEST_KINDS", "").split(",") if k] or list(OPEN)


def close_window(win):
    with bpy.context.temp_override(window=win, screen=win.screen, area=win.screen.areas[0]):
        bpy.ops.wm.window_close()


@step
def s_splash():
    win = windows()[0]
    win.event_simulate(type="ESC", value="PRESS")            # the splash (its own step, CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t"] < 120:
        return "again"
    check("the test crane is imported", sc.fresing.model_count > 0)
    mod("blender.tour")._boom_joint(sc)
    mod("blender.lessons.crane")._trolley(sc)
    lm, core = mod("blender.lead_motions"), mod("core.lead_motions")
    lm.add(sc, "Boom up", [core.Row("Boom", 0.0, math.radians(30))])
    lm.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 0.3, easing="LINEAR")])
    logic, lifting = mod("blender.logic"), mod("blender.lifting")
    part = next(o for o in sc.objects if o.type == "MESH" and not o.hide_get() and o.get("fr_name"))
    ld = lifting.new_load(sc, [part], "Load")
    mod("blender.gear_window").set_load(ld)
    panels = mod("blender.panels")
    for name in ("FRESING_PT_motion", "FRESING_PT_scene"):          # two steps with many functions, both open
        panels.open_to(name)
    S["subs"] = [n for n, p in panels.PARENT.items() if p in ("FRESING_PT_motion", "FRESING_PT_scene")]
    S["view"] = main_area()
    S["areas"], S["size"] = len(windows()[0].screen.areas), (S["view"].width, S["view"].height)
    S["panels"] = region(S["view"], "UI").width, region(S["view"], "TOOLS").width
    watch_closes()
    S["folding"] = True
    bpy.app.timers.register(ticker, first_interval=0.1, persistent=True)
    S["queue"] = [KINDS[i % len(KINDS)] for i in range(LONG)] if LONG else [] if SKIP else KINDS + KINDS
    return 0.5


@step
def s_open_and_close():
    """One state machine: open – wait for it – a moment – close; the next."""
    st = S.setdefault("run", {"what": "open", "n": 0})
    now = time.time()
    if st["what"] == "open":
        if not S["queue"]:
            return 0.8
        st.update(kind=S["queue"].pop(0), before=len(windows()), t=now, what="wait")
        try:
            with override():
                OPEN[st["kind"]]()
        except RuntimeError as exc:
            COUNT["refused " + st["kind"]] += 1
            log("refused", st["kind"], str(exc)[:160])
            st["what"] = "open"
        return ("more", 0.02)
    if st["what"] == "wait":
        if len(windows()) > st["before"]:
            TIMES[st["kind"]].append(now - st["t"])
            COUNT["opened"] += 1
            st["what"] = "close"
            return ("more", R.choice((0.05, 0.3, 0.6) if LONG else (0.05, 0.6)))
        if now - st["t"] > 15:
            COUNT["not opened " + st["kind"]] += 1
            st["what"] = "open"
        return ("more", 0.02)
    for w in windows()[1:]:
        close_window(w)
    st["what"], st["n"] = "open", st["n"] + 1
    if st["n"] % 50 == 0:
        log(st["n"], "windows opened and closed;", S["closed"], "areas closed,", S["slides_at_close"],
            "while a panel slid,", S["gone"], "slides left behind")
    return ("more", R.choice((0.02, 0.2)))


@step
def s_counted():
    n = LONG or 2 * len(KINDS)
    if SKIP:
        n = 0
    if n:
        check("every window opened and closed, the mouse moving", COUNT["opened"] == n and set(COUNT) == {"opened"}, dict(COUNT))
    if n and panel_slides.available():
        check("panels slid while areas were closed", S["slides_at_close"] >= n // 10, f"{S['slides_at_close']} of {S['closed']}")
        check("no slide was left pointing at a panel that is gone", S["gone"] == 0, S["gone"])
    S["view"] = view = main_area()                    # (a window bigger than half of it: the other half, areas.py)
    check("the main window is in one piece again", len(windows()[0].screen.areas) == S["areas"]
          and (view.width, view.height) == S["size"], f"{len(windows()[0].screen.areas)} areas, {view.width} x {view.height}")
    for k, v in TIMES.items():
        log(f"{k}: opened in {sorted(v)[len(v) // 2]:.2f} s (median of {len(v)})")
    S["folding"] = False
    if LONG:
        return finish()
    return 0.5


def pages():
    """[(kind, window, page area)] of the open windows' pages."""
    return [(a.width, region(a, "TOOLS").width) for w in windows()[1:] for a in w.screen.areas if a.type == "VIEW_3D"]


# a window opened as large as the main one (kept from last time)

@step
def s_big():
    S["cur"] = "big"
    main = windows()[0]
    with override():
        mod("blender.ops_setup").open_window(main, main_area(), mark="fr_settings", value="settings",
                                             done=mod("blender.ops_settings")._opened, size=(main.width, main.height))
    S["folding"], S["t"] = True, time.time()
    return 0.1


@step
def s_big_there():
    if len(windows()) < 2 and time.time() - S["t"] < 15:
        return ("more", 0.1)
    return 2.0


@step
def s_big_checked():
    if ui_wait.more("the large window's page", lambda: full(windows()[1]) and not mod("blender.areas").busy()):
        return ("more", ui_wait.AGAIN)
    S["folding"] = False
    w, main = windows()[1], windows()[0]
    keep = mod("blender.ops_setup").KEEP
    check("a window as large as the main one opens at that size", w.width > S["size"][0] - keep - 20
          and w.height > S["size"][1] - keep - 20, f"{w.width} x {w.height}, the view {S['size']}")
    check("… its page over the full width", full(w), pages())
    check("… and the main window is in one piece again, nothing left sliding", S["gone"] == 0
          and len(main.screen.areas) == S["areas"], f"{len(main.screen.areas)} areas, {S['gone']} left")
    S["view"] = view = main_area()
    check("… the user's side panels as they were", (region(view, "UI").width, region(view, "TOOLS").width) == S["panels"],
          f"{region(view, 'UI').width}, {region(view, 'TOOLS').width} of {S['panels']}")
    shot("big.png")
    close_window(w)
    return 0.5


# … and something else happens while the pieces wait for their panels to rest: the main window ends up whole all the same

def meanwhile(what, act, back=None):
    def opened():
        S["t"], S["caught"] = time.time(), False
        main = windows()[0]
        with override():
            mod("blender.ops_setup").open_window(main, main_area(), mark="fr_settings", value="settings",
                                                 done=mod("blender.ops_settings")._opened, size=(main.width, main.height))
        return 0.0

    def now():
        # in the small window while the piece rests, in the large one (closed at once there) while the view is split
        if (mod("blender.areas").busy() and len(windows()) > 1) if SKIP else len(windows()[0].screen.areas) > S["areas"]:
            S["caught"] = True
            act()
            return 1.2
        return ("more", 0.0) if time.time() - S["t"] < 15 else 0.0

    def after():
        if back is not None:
            back()
        return 2.0

    def look():
        for w in windows()[1:]:
            close_window(w)
        if ui_wait.more(f"{what}: the main window whole again", lambda: not mod("blender.areas").busy()
                        and len(windows()[0].screen.areas) == S["areas"]
                        and region(main_area(), "UI").width == S["panels"][0]):
            return ("more", ui_wait.AGAIN)
        main, S["view"] = windows()[0], main_area()
        got = (len(main.screen.areas), region(S["view"], "UI").width, region(S["view"], "TOOLS").width)
        check(f"{what} while the window opens: the main window is whole again, its panels as before", S["caught"]
              and got == (S["areas"], *S["panels"]), f"in time: {S['caught']}; {got} of {(S['areas'], *S['panels'])}")
        return 0.5

    for fn in (opened, now, after, look):
        fn.__name__ = f"s_{what.replace(' ', '_')}_{fn.__name__}"
        STEPS.append(fn)


def full_screen():
    with override():
        bpy.ops.screen.screen_full_area()


def full_screen_back():
    main = windows()[0]
    if main.screen.show_fullscreen:
        S["view"] = main_area()
        full_screen()


def broken_file():
    path = os.path.join(OUT, "broken.blend")
    with open(path, "wb") as fh:
        fh.write(b"not a project")
    try:
        bpy.ops.wm.open_mainfile(filepath=path)
    except RuntimeError as exc:
        log("as expected:", str(exc).strip()[:80])


def same_windows():
    path = os.path.join(OUT, "same.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)


meanwhile("the view shown full screen", full_screen, full_screen_back)
meanwhile("a project that cannot be opened", broken_file)


@step
def s_modeling():
    """Blender's Modeling workspace: its view has an asset shelf that cannot be switched – no window opened there."""
    main = windows()[0]
    S["ws"] = main.workspace
    main.workspace = bpy.data.workspaces["Modeling"]
    return 1.0


@step
def s_modeling_open():
    S["n1"] = len(windows()[0].screen.areas)
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT")
    return 0.5


@step
def s_modeling_there():
    if ui_wait.more("Settings opens in the Modeling workspace", lambda: len(windows()) > 1
                    and not mod("blender.areas").busy() and len(windows()[0].screen.areas) == S["n1"]):
        return ("more", ui_wait.AGAIN)
    check("a window opens in Blender's Modeling workspace, the main view in one piece", len(windows()) > 1
          and len(windows()[0].screen.areas) == S["n1"], f"{len(windows()[0].screen.areas)} of {S['n1']} areas")
    for w in windows()[1:]:
        close_window(w)
    windows()[0].workspace = S["ws"]
    return 1.0


# resized right after opening, and later

def resize_steps(kind, first, later, seen):
    def opened():
        S["t"] = time.time()
        with override():
            OPEN[kind]()
        return 0.02

    def at_once():
        if len(windows()) < 2:
            return ("more", 0.02)
        S["resized"] = resize(windows()[1], *first)
        return 2.5

    def look():
        w = windows()[1]
        if ui_wait.more(f"{kind}: its page as wide as the window ({first[0]} px)", lambda: w.width == first[0] and seen(w)):
            return ("more", ui_wait.AGAIN)
        check(f"{kind}: resized right after opening, its page follows", S["resized"] and w.width == first[0]
              and seen(w), f"{w.width} x {w.height}: {pages()}")
        shot(f"{kind}_1_right_after_opening.png")
        S["resized"] = resize(w, *later)
        return 2.0

    def look_later():
        w = windows()[1]
        if ui_wait.more(f"{kind}: its page as wide as the window ({later[0]} px)", lambda: w.width == later[0] and seen(w)):
            return ("more", ui_wait.AGAIN)
        check(f"{kind}: resized later, its page follows", S["resized"] and w.width == later[0] and seen(w),
              f"{w.width} x {w.height}: {pages()}")
        shot(f"{kind}_2_later.png")
        close_window(w)
        return 0.4

    for fn in (opened, at_once, look, look_later):
        fn.__name__ = f"s_{kind}_{fn.__name__}"
        STEPS.append(fn)


def fills(a, kind="TOOLS"):
    """As wide as its area – not wider than fits: Blender draws such a page empty."""
    return 2 <= a.width - region(a, kind).width <= 12


def full(w):
    return all(fills(a) for a in w.screen.areas if a.type == "VIEW_3D")


def with_strip(w):
    strip = mod("blender.lead_strip").strip_area(w)
    return full(w) and strip is not None and strip.width > 0.9 * w.width


def side(w):
    a = next(a for a in w.screen.areas if a.type == "VIEW_3D")
    tools = region(a, "TOOLS").width if a.spaces.active.show_region_toolbar else 0
    return 2 <= a.width - region(a, "UI").width - max(0, tools) <= 24


def left_page(w):
    a = min((a for a in w.screen.areas if a.type == "VIEW_3D"), key=lambda a: (a.x, -a.y))
    return fills(a)


def gear_page(w):
    p = mod("blender.gear_window").parts(w)
    return all(p.values()) and all(fills(a) for a in (p["strip"], p["words"]))


resize_steps("lead", (1500, 1000), (560, 800), with_strip)
resize_steps("settings", (1200, 900), (500, 700), full)
if SKIP:                                             # (the other kinds: ui_test_window_areas_small.py)
    resize_steps("assets", (1500, 900), (700, 700), full)
    resize_steps("setup", (700, 900), (420, 640), side)
    resize_steps("output", (800, 900), (460, 640), side)
    resize_steps("gear", (1500, 1000), (1100, 800), gear_page)
    resize_steps("multi", (1500, 1000), (1000, 800), left_page)
    resize_steps("own", (1500, 1000), (1000, 800), left_page)


# Blender's own column at the right: its Properties editor has panels that slide too

@step
def s_editors():
    S["n0"] = len(windows()[0].screen.areas)
    mod("blender.editors").choose(True)
    mod("blender.editors").request(True)
    return 1.5


@step
def s_editors_hide():
    main = windows()[0]
    check("Blender's editors are shown", len(main.screen.areas) == S["n0"] + 2, len(main.screen.areas))
    S["gone"] = 0
    prop = next((a for a in main.screen.areas if a.type == "PROPERTIES"), None)
    if prop is not None:
        prop.tag_redraw()
    with bpy.context.temp_override(window=main, screen=main.screen):
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    mod("blender.editors").choose(False)
    S["at_once"] = mod("blender.editors").apply(False)               # right after a draw
    mod("blender.editors").request(False)
    return 1.5


@step
def s_editors_hidden():
    if ui_wait.more("Blender's editors closed", lambda: len(windows()[0].screen.areas) == S["n0"]):
        return ("more", ui_wait.AGAIN)
    check("a Properties editor drawn a moment ago is closed only once its panels rest", S["at_once"] is False)
    check("… and then it is gone, the main window as it was", len(windows()[0].screen.areas) == S["n0"]
          and S["gone"] == 0, f"{len(windows()[0].screen.areas)} areas")
    return 0.3


# last: a project opened without its window layout (Preferences > Load UI off) while a window opens

meanwhile("a project opened without its layout", same_windows)


# the check itself: Blender's own way (split, a sub-panel slides, close) is seen by it

@step
def s_control():
    if not panel_slides.available():
        log("another Blender version: the slides cannot be read")
        return 0.1
    st = S.setdefault("control", {"tries": 0})
    st["tries"] += 1
    main = windows()[0]
    if st["tries"] == 1:                              # (the project opened above starts with its sections folded)
        for name in ("FRESING_PT_motion", "FRESING_PT_scene"):
            mod("blender.panels").open_to(name)
        S["view"] = main_area()
        return ("more", 0.5)
    if "piece" not in st:
        with override():
            bpy.ops.screen.area_split(direction="VERTICAL", factor=0.45)
        st["piece"] = next(a for a in main.screen.areas if a.type == "VIEW_3D" and a != S["view"])
        S["folding"] = True
        return ("more", 0.05)
    if not any(v[2] > 0 for v in see()["sliding"]) and st["tries"] < 200:
        return ("more", 0.0)
    slides = {v[0] for v in see()["sliding"] if v[2] > 0}
    S["folding"] = False
    check("the check sees panels slide", bool(slides), sorted(slides))
    return 0.0


@step
def s_finish():
    return finish()


def finish():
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
        return 1.0
    if isinstance(r, tuple):
        return r[1]
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
