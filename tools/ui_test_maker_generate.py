"""Real-app test, task 0860b: Generate… on the Surroundings maker's Workshop tab and in Outdoor's Buildings.

On a 1920 x 1080 screen: the test mill is imported, Fresing > Surroundings maker… opens. With mouse clicks on the page:

* **Generate…** opens the page; each of the seven tiles clicked and **Generate** pressed: that kind stands round the mill;
* **Again** clicked ten times: ten numbers on, the mill never moved; Ctrl+Z ten times: the first one, exactly;
* **Back**, **Only the looks**, **Only the things**, the number 217 twice: the same workshop;
* a wall added by hand: Again asks in a box that names it, Esc leaves everything, OK replaces it, one Ctrl+Z brings it back;
* **Outdoor > 8 Buildings**: a second hall beside the first, each with its own number; Again on it leaves the first alone.

The maker window's pictures go to $UITEST_OUT/img (UI scale 1 and 1.25).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mge xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_generate.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_generate",
    "checks": 15,
    "run": "app",
    "about": ("Real app: Generate… (task 0860b) – the seven kinds by clicks on their tiles, Again ten times and Ctrl+Z back "
              "to the first, Back, Only the looks / things, the number typed twice, the question before hand-made changes, a "
              "second hall outdoors (ui_test_maker_generate.py)"),
}

import importlib
import json
import math
import os
import subprocess
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_generate"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_generate.log"), "w")
RESULTS = []
S = {}
R = {"times": {}}
STEPS = []
T0 = time.perf_counter()


def log(*a):
    msg = f"{time.perf_counter() - T0:.1f} " + " ".join(str(x) for x in a)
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


def MW():
    return mod("blender.maker_window")




def WS():
    return mod("blender.maker_workshop")




def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS"):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = mwin()
    if w is None:
        w = win0()
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
        kind = "WINDOW"
    else:
        a = MW().area_of(w)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or mwin()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y, **mods)


def click(x, y, **mods):
    move(x, y, **mods)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(t, **mods):
    x, y = view_middle()
    ev(t, "PRESS", x, y, **mods)
    ev(t, "RELEASE", x, y, **mods)


def view_middle():
    a = MW().area_of(mwin())
    r = region(a)
    return r.x + r.width * 0.5, r.y + r.height * 0.5




def shot(name):
    redraw()
    for w in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    log("picture", name)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


def ws():
    return WS().get(bpy.context.scene)








def crop_window(path):
    """The maker window's part of a whole-screen picture (as the guide shows it)."""
    w = mwin()
    if w is None or not os.path.isfile(path):
        return path
    H = win0().height
    out = path[:-4] + "_window.png"
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage", out],
                   check=False)
    return out






def root():
    return WS().machine_roots(bpy.context.scene)[0]


def OG():
    return mod("blender.ops_maker_generate")


def G():
    return mod("core.workshop_gen")


def scene():
    return bpy.context.scene


def rec():
    h = OG().hall(scene())
    return h.rec if h is not None else None


def number():
    r = rec()
    return G().number_text(r) if r else ""


def walls():
    """The building's shape: its corners, walls and openings (an opening's and a wall's look is not its shape)."""
    w = ws()
    return ({k: tuple(p) for k, p in w.nodes.items()}, [(q.a, q.b, q.thickness, q.height) for q in w.walls],
            [(o.kind, o.wall, o.at, o.width, o.height) for o in w.openings])


def text():
    """The whole workshop as the project keeps it."""
    return scene().fresing.maker.workshop


@step
def s_start():
    check("the extension is on", pkg() is not None)
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    ev("ESC", "PRESS", a.x + 30, a.y + 30, w)
    ev("ESC", "RELEASE", a.x + 30, a.y + 30, w)
    mod("blender.workspaces").use_all(scene())
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_mill.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    solid()
    return "again" if scene().fresing.model_count == 0 else 0.8


@step
def s_open():
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    return 0.3


@step
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    solid()
    mk = scene().fresing.maker
    mk.tab, mk.mode = "WORKSHOP", "SIMPLE"
    S["mill"] = root().matrix_world.copy()
    return 1.0


@step
def s_closed_shot():
    crop_window(shot("0860b_closed"))
    with ov():
        bpy.ops.fresing.ws_generate_page("EXEC_DEFAULT")
    return 1.0


# Where the page's buttons are, in pixels from the maker window's top left at UI scale 1 (the page starts at the top and
# nothing above it changes its height).
KINDS = {"shed": (55, 336), "small": (150, 336), "machine": (244, 336), "fabrication": (339, 336),
         "assembly": (55, 436), "warehouse": (150, 436), "shipyard": (244, 436)}
AT = {"generate": (240, 576), "again": (115, 603), "back": (300, 603), "looks": (105, 623), "things": (290, 623)}


def solid():
    """The views in Solid: the looks' shaders take minutes without a graphics card, and nothing here looks at them."""
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D" and a.spaces.active.shading.type != "SOLID":
                a.spaces.active.shading.type = "SOLID"


def press(xy):
    """A click on a button of the page: the mouse goes there first and rests, as a hand does (a press in the same moment
    as the move is not taken by the button)."""
    x, y = xy[0], mwin().height - xy[1]
    move(x - 3, y)
    move(x, y)

    def down():
        move(x + 1, y)
        ev("LEFTMOUSE", "PRESS", x + 1, y)
        ev("LEFTMOUSE", "RELEASE", x + 1, y)
    bpy.app.timers.register(down, first_interval=0.25)


def clicked(name, xy, done, before=None):
    """Steps: a click on the page's button at ``xy``, waited for until ``done()``. The slow drawing without a graphics card
    can fall between the mouse's move and the press, and the press is lost: then once more (written in the log)."""
    def go():
        if before is not None:
            before()
        S["tries"] = 0
        press(xy)
        return 0.7

    def wait():
        if done():
            return 0.2
        S["tries"] += 1
        if S["tries"] % 6 == 0:
            log("pressed once more:", name)
            press(xy)
        return "again"
    go.__name__, wait.__name__ = f"s_{name}", f"s_{name}_done"
    step(go)
    step(wait)


@step
def s_page_open():
    press((200, 800))                                     # (the first click only gives the page the focus)
    return 3.0                                            # (the pictures are read in the background)


@step
def s_page_shot():
    crop_window(shot("0860b_page"))
    return 0.5


def _kind_steps():
    for kind, xy in KINDS.items():
        def look(kind=kind):
            r = rec()
            stood = (root().matrix_world.translation - S["mill"].translation).length
            stops = [p.text for p in WS().checked(scene()) if p.stops]
            check(f"{kind}: its tile and Generate clicked, it stands round the mill", r and r["kind"] == kind and stood < 1e-6
                  and not stops and mod("blender.maker_site").machines_in(scene(), OG().target(scene())),
                  f"stands {r and r['kind']}, mill {stood:.4f} m, {stops[:1]}")
            return 0.2
        clicked("tile_" + kind, xy, lambda kind=kind: OG().FORM["kind"] == kind)
        clicked("generate_" + kind, AT["generate"], lambda kind=kind: rec() is not None and rec()["kind"] == kind)
        look.__name__ = "s_look_" + kind
        step(look)


_kind_steps()


@step
def s_last_shot():
    crop_window(shot("0860b_shipyard"))
    return 0.3


clicked("tile_machine_again", KINDS["machine"], lambda: OG().FORM["kind"] == "machine")
clicked("first", AT["generate"], lambda: rec()["kind"] == "machine")


@step
def s_first_kept():
    S["first"], S["texts"], S["n"] = text(), [text()], rec()["seed"]
    crop_window(shot("0860b_machine"))
    return 0.3


def _more():
    """A further workshop stands: kept for the way back."""
    if rec()["seed"] != S["n"] + len(S["texts"]):
        return False
    S["texts"].append(text())
    return True


for _k in range(10):
    clicked(f"again_{_k + 1}", AT["again"], _more)


@step
def s_ten():
    check("Again clicked ten times: ten other workshops, the mill where it was", len(set(S["texts"])) == 11
          and rec()["seed"] == S["n"] + 10
          and (root().matrix_world.translation - S["mill"].translation).length < 1e-6,
          f"{len(set(S['texts']))} workshops, number {number()}")
    crop_window(shot("0860b_tenth"))
    return 0.3


def _undo_steps():
    for i in range(10):
        def back(i=i):
            key("Z", ctrl=True)
            return 0.8

        def went(i=i):
            if text() != S["texts"][9 - i]:
                return "again"
            return 0.1
        back.__name__, went.__name__ = f"s_undo_{i}", f"s_undone_{i}"
        step(back)
        step(went)


_undo_steps()


@step
def s_undone():
    obs = WS().objects(scene())
    check("Ctrl+Z ten times: the first one, to the letter", text() == S["first"] and len(obs) > 10
          and (root().matrix_world.translation - S["mill"].translation).length < 1e-6, f"number {number()}")
    return 0.3


clicked("back_from", AT["again"], lambda: number() == str(S["n"] + 1))
clicked("back", AT["back"], lambda: number() == str(S["n"]))


@step
def s_back_there():
    check("Again then Back: the one from before", text() == S["first"], number())
    S["walls"] = walls()
    return 0.2


clicked("looks", AT["looks"], lambda: rec()["looks"] == S["n"] + 1)
clicked("things", AT["things"], lambda: rec()["things"] == S["n"] + 1)


@step
def s_parts():
    r = rec()
    n = S["n"]
    check("Only the looks, then Only the things: the building stays", (r["seed"], r["looks"], r["things"]) == (n, n + 1, n + 1)
          and walls() == S["walls"], number())
    return 0.2


def _type_217():
    OG().form().number = "217"


clicked("number", AT["generate"], lambda: number() == "217", _type_217)


@step
def s_number_first():
    S["217"] = text()
    return 0.1


clicked("number_on", AT["again"], lambda: number() == "218")
clicked("number_typed", AT["generate"], lambda: number() == "217", _type_217)


@step
def s_number_same():
    check("the number 217 typed twice: the same workshop, to the letter", text() == S["217"], number())
    door = next(o for o in ws().openings if o.kind != "window")
    with ov():
        WS().set_opening(scene(), door.id, width=round(door.width - 0.1, 3))
        bpy.ops.ed.undo_push(message="A door made narrower")
    S["mine"], S["changes"] = text(), []
    ask = OG()._ask
    S["ask"] = ask

    def seen(*a, **k):                                   # the box itself is Blender's: count that it was asked for
        S["changes"].append(OG().would_lose(scene())[1])
        return ask(*a, **k)
    OG()._ask = seen
    return 0.8


clicked("ask", AT["again"], lambda: bool(S["changes"]))


@step
def s_asked():
    crop_window(shot("0860b_question"))
    S["asked"] = text() == S["mine"]
    key("ESC")
    return 1.0


clicked("ask_again", AT["again"], lambda: len(S["changes"]) > 1)


@step
def s_ask_yes():
    S["kept"] = text() == S["mine"]
    key("RET")
    return 1.0


@step
def s_ask_done():
    if text() == S["mine"]:
        return "again"
    S["replaced"] = number()
    OG()._ask = S["ask"]
    key("Z", ctrl=True)
    return 1.0


@step
def s_ask_undone():
    if text() != S["mine"] and S.get("again", 0) < 20:
        return "again"
    check("a door made narrower by hand: it asks first and names it, Esc keeps it, OK replaces it, one Ctrl+Z brings it back",
          S["asked"] and S["kept"] and S["replaced"] == "218" and text() == S["mine"] and "door" in S["changes"][0],
          str((S["asked"], S["kept"], S["replaced"], text() == S["mine"], S["changes"])))
    bpy.context.preferences.view.ui_scale = 1.25
    MW().W["laid"] = False
    mod("blender.ui").fold_set("FRESING_FOLD_maker_generate", True)
    return 2.0


@step
def s_wishes_shot():
    crop_window(shot("0860b_wishes_125"))
    bpy.context.preferences.view.ui_scale = 1.0
    mod("blender.ui").fold_set("FRESING_FOLD_maker_generate", False)
    MW().W["laid"] = False
    return 1.5


@step
def s_outdoor():
    mk = scene().fresing.maker
    mk.tab = "OUTDOOR"
    with ov():
        bpy.ops.fresing.terrain_make("EXEC_DEFAULT", True)
    return 1.5


@step
def s_outdoor_new():
    S["one"] = number(), len(mod("blender.maker_site").buildings(scene()))
    with ov():
        if bpy.ops.fresing.ws_generate_new.poll():        # (greyed when nothing is picked: a new one is meant already)
            bpy.ops.fresing.ws_generate_new("EXEC_DEFAULT")
        bpy.ops.fresing.ws_generate_kind("EXEC_DEFAULT", kind="shed")
        S["r"] = bpy.ops.fresing.ws_generate("EXEC_DEFAULT", True)
    return 1.5


@step
def s_outdoor_again():
    S["two"] = len(OG().H.halls(ws(), mod("blender.maker_site").buildings(scene()))), rec() and rec()["kind"]
    with ov():
        S["r2"] = bpy.ops.fresing.ws_generate_again("EXEC_DEFAULT", True, what="everything")
    return 1.5


@step
def s_outdoor_done():
    halls = OG().H.halls(ws(), mod("blender.maker_site").buildings(scene()))
    kinds = sorted((h.rec["kind"], h.rec["seed"]) for h in halls)
    check("Outdoor > Buildings: a shed beside the machine shop, Again on the shed leaves the other alone",
          S["r"] == S["r2"] == {"FINISHED"} and S["two"] == (2, "shed") and len(halls) == 2
          and kinds[0] == ("machine", 217) and kinds[1][0] == "shed"
          and (root().matrix_world.translation - S["mill"].translation).length < 1e-6, f"{S['two']} {kinds}")
    with ov():
        for _ in range(60):
            bpy.ops.view2d.scroll_down(page=False)
    return 1.0


@step
def s_outdoor_shot():
    crop_window(shot("0860b_outdoor"))
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.view.ui_scale = 1.0
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_maker_generate.json"), "w"), indent=1, default=str)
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
