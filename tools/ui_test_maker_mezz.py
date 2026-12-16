"""Real-app test, task 0624c: the view tools for mezzanines, stairs and floor markings in the Surroundings maker's
view, by simulated mouse clicks and keys.

On a 1920 x 1080 screen: Fresing > Surroundings maker… opens, the made-up DXF hall (40.3 x 22.3 m) is loaded and its
walls made from the layer A-WALL (one room, pitched roof, eaves 7 m). Then in the window's view:

* **Draw mezzanine** – the first corner near the room's left wall catches on its face, the deck's outline and size show
  while the mouse moves, the second corner near the back wall: a mezzanine 14 x 5 m against the back wall with a stair;
  the dict is the one ``maker_workshop.add_mezzanine`` makes for those corners (``core/workshop_mezz_view.from_corners``);
* **Ctrl+Z** while the tool runs (nothing pending: it passes to Blender) – no mezzanine, no crash – and **Ctrl+Shift+Z**;
* **drag** the deck 2 m to the right: it moves once, at the release; Ctrl+Z puts it back;
* **Add stair** – the front edge shows the stair, Tab turns it (a landing shows), Tab twice back, a click: a second
  stair; Ctrl+Z takes it away;
* **Draw marking** – a walkway by three clicks and Enter; Ctrl+Z and Ctrl+Shift+Z; a hatched area closed by a click on
  its first point; a line ended by a click on its last point again (a double click).

Pictures (the whole screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mz xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_mezz.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_mezz",
    "checks": 26,
    "run": "app",
    "about": ("Real app: the maker view's tools for mezzanines, stairs and floor markings (task 0624c) – Draw "
              "mezzanine by two clicks (corners caught on the wall faces, the same dict as add_mezzanine), Ctrl+Z / "
              "redo while the tool runs, drag a deck + Ctrl+Z, Add stair with Tab + Ctrl+Z, Draw marking: a walkway "
              "(Enter), a hatched area (closed on its first point), a line (the last point clicked again) (ui_test_maker_mezz.py)"),
}

import importlib
import json
import math
import os
import subprocess
import tempfile
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_mezz"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_mezz.log"), "w")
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


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def MW():
    return mod("blender.maker_window")


def MP():
    return mod("blender.maker_plan")


def WS():
    return mod("blender.maker_workshop")


def DR():
    return mod("blender.maker_workshop_draw")


def V():
    return mod("core.workshop_mezz_view")


def W():
    return mod("core.workshop")


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS"):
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


def view_middle():
    a = MW().area_of(mwin())
    r = region(a)
    return r.x + r.width * 0.5, r.y + r.height * 0.5


def key(t, **mods):
    x, y = S.get("mouse") or view_middle()
    ev(t, "PRESS", x, y, **mods)
    ev(t, "RELEASE", x, y, **mods)


def screen_xy(p):
    """A floor point (x, y) in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


def at(p, dx=0, dy=0):
    x, y = screen_xy(p)
    S["mouse"] = (x + dx, y + dy)
    return x + dx, y + dy


def shot(name):
    redraw()
    for w in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    log("picture", name)


def step(fn):
    STEPS.append(fn)
    return fn


def ws():
    WS().forget()
    return WS().get(bpy.context.scene)


def mezz():
    w = ws()
    return [d for d in (w.mezzanines if w is not None else []) if isinstance(d, dict)]


def marks():
    w = ws()
    return [d for d in (w.markings if w is not None else []) if isinstance(d, dict)]


def help_text():
    return MW().HELP.get("text", "")


# --------------------------------------------------------------------------------------------------------------------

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
    mod("blender.workspaces").use_all(bpy.context.scene)
    S["tmp"] = tempfile.mkdtemp(prefix="maker_mezz_")
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_open():
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    log("maker", r)
    return 0.3


@step
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    dxf = MP().write_test_hall(S["tmp"], "DXF")
    with ov():
        bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=dxf)
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    WS().from_layer(bpy.context.scene, "A-WALL", eaves=7.0, roof="pitched")
    bpy.ops.ed.undo_push(message="Walls")
    f = V().faces(W()._Topo(ws()))
    xs, ys = [p[0] for p in f[0]], [p[1] for p in f[0]]
    S["face"] = (min(xs), min(ys), max(xs), max(ys))
    check("the hall's walls stand: one room", len(f) == 1, str(S["face"]))
    return 0.8


# ---- Draw mezzanine

@step
def s_mezz():
    with ov():
        r = bpy.ops.fresing.ws_mezzanine("INVOKE_DEFAULT")
    check("Draw mezzanine waits for clicks, with its help line", r == {"RUNNING_MODAL"} and "corner" in help_text(),
          f"{r} {help_text()!r}")
    x0, y0, x1, y1 = S["face"]
    S["A"] = (x0 + 0.08, y1 - 5.0)
    S["B"] = (x0 + 14.0, y1 - 0.08)
    S["before"] = WS().state(bpy.context.scene).workshop
    move(*at(S["A"], 3, 2))
    return 0.3


@step
def s_mezz_a():
    check("the first corner near the left wall catches on its face", MW().HELP.get("snap") in ("On a wall's face",
          "Corner of a room"), MW().HELP.get("snap"))
    click(*at(S["A"], 3, 2))
    return 0.3


@step
def s_mezz_move():
    move(*at(S["B"], -2, -3))
    return 0.3


@step
def s_mezz_b():
    shapes = DR().DRAW["mezz"]
    check("the deck's outline and its size show while the mouse moves", len(shapes) == 1 and len(shapes[0]) == 4
          and " x " in MW().HELP.get("label", ""), MW().HELP.get("label"))
    shot("0624c_mezz_outline")
    click(*at(S["B"], -2, -3))
    return 0.8


@step
def s_mezz_made():
    ds = mezz()
    d = ds[0] if ds else {}
    check("two clicks: a mezzanine 14 x 5 m against the back wall, with a stair",     # (the mouse a few px off)
          len(ds) == 1 and abs(d.get("length", 0) - 14.0) < 0.25 and abs(d.get("depth", 0) - 5.0) < 0.25
          and abs(d.get("y", 0) + d.get("depth", 0) / 2 - S["face"][3]) < 1e-3
          and d.get("stairs"), json.dumps(d)[:300])
    check("it stands in the scene", "mezzanine m1" in WS().objects(bpy.context.scene))
    if d:
        before = W().from_data(json.loads(S["before"]))
        hl, hd = d["length"] / 2, d["depth"] / 2
        rid, settings = V().from_corners(before, (d["x"] - hl, d["y"] - hd), (d["x"] + hl, d["y"] + hd))
        same = all(d.get(k) == (round(v, 4) if isinstance(v, float) else v) for k, v in settings.items())
        check("the same dict add_mezzanine makes for those corners", same, f"{rid} {settings} vs {d}")
    S["m1"] = dict(d)
    shot("0624c_mezz_made")
    key("Z", ctrl=True)
    return 1.0


@step
def s_mezz_undone():
    check("Ctrl+Z while the tool runs: the mezzanine is gone, no crash", mezz() == []
          and "mezzanine m1" not in WS().objects(bpy.context.scene), str(len(mezz())))
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_mezz_redone():
    check("Ctrl+Shift+Z: it is back", len(mezz()) == 1 and "mezzanine m1" in WS().objects(bpy.context.scene))
    d = mezz()[0]
    S["grab"] = (d["x"], d["y"])
    x, y = at(S["grab"])
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    return 0.3


@step
def s_drag1():
    x, y = at((S["grab"][0] + 1.0, S["grab"][1]))
    move(x, y)
    return 0.2


@step
def s_drag2():
    check("while the deck is dragged nothing changes in the project", abs(mezz()[0]["x"] - S["grab"][0]) < 1e-6)
    x, y = at((S["grab"][0] + 2.0, S["grab"][1]))
    move(x, y)
    ev("LEFTMOUSE", "RELEASE", x, y)
    return 0.8


@step
def s_dragged():
    d = mezz()[0]
    check("dragged 2 m to the right and let go: it moved", abs(d["x"] - S["grab"][0] - 2.0) < 0.1
          and abs(d["y"] - S["grab"][1]) < 0.06, f"{d['x']:.3f}, {d['y']:.3f}")
    shot("0624c_mezz_dragged")
    key("Z", ctrl=True)
    return 1.0


@step
def s_drag_undone():
    d = mezz()[0] if mezz() else {}
    check("Ctrl+Z puts it back", d and abs(d["x"] - S["grab"][0]) < 1e-6, str(d.get("x")))
    key("ESC")
    return 0.5


# ---- Add stair

@step
def s_stair():
    with ov():
        r = bpy.ops.fresing.ws_stair("INVOKE_DEFAULT")
    d = mezz()[0]
    S["edge_pt"] = (d["x"] + 2.0, d["y"] - d["depth"] / 2)          # on the front edge, 2 m right of its middle
    move(*at(S["edge_pt"], 0, -3))
    check("Add stair waits, with its help line", r == {"RUNNING_MODAL"} and "Tab" in help_text(), str(r))
    return 0.4


@step
def s_stair_hover():
    st = DR().DRAW["stair"]
    check("the front edge shows the stair, not red", st is not None and len(st[0]) == 1 and not st[1], str(st)[:120])
    key("TAB")
    return 0.4


@step
def s_stair_tab():
    st = DR().DRAW["stair"]
    check("Tab: it runs along the edge – flight and landing show", st is not None and len(st[0]) == 2, str(st)[:120])
    shot("0624c_stair_left")
    key("TAB")
    key("TAB")
    return 0.4


@step
def s_stair_click():
    click(*at(S["edge_pt"], 0, -3))
    return 0.8


@step
def s_stair_made():
    sts = mezz()[0].get("stairs", [])
    check("a click: a second stair at the front edge, out from the deck", len(sts) == 2 and sts[1]["edge"] == "front"
          and sts[1]["run"] == "out", json.dumps(sts))
    shot("0624c_stair")
    key("Z", ctrl=True)
    return 1.0


@step
def s_stair_undone():
    check("Ctrl+Z takes the stair away", len(mezz()[0].get("stairs", [])) == 1)
    key("ESC")
    return 0.5


# ---- Draw marking

@step
def s_walk():
    x0, y0, x1, y1 = S["face"]
    S["walk"] = [(x0 + 2.0, y0 + 3.0), (x0 + 25.0, y0 + 3.0), (x0 + 25.0, y0 + 10.0)]
    with ov():
        r = bpy.ops.fresing.ws_marking("INVOKE_DEFAULT", kind="walkway")
    check("Draw marking (walkway) waits, with its help line", r == {"RUNNING_MODAL"} and "walkway" in help_text(),
          f"{r} {help_text()!r}")
    S["k"] = 0
    return 0.3


@step
def s_walk_clicks():
    k = S["k"]
    click(*at(S["walk"][k], 1, 1))
    S["k"] = k + 1
    return "again" if S["k"] < len(S["walk"]) else 0.4


@step
def s_walk_end():
    check("the walkway's lines show while it is drawn", len(DR().DRAW["paths"]) == 3, str(len(DR().DRAW["paths"])))
    key("RET")
    return 0.8


@step
def s_walk_made():
    ms = marks()
    check("Enter: a walkway with its three points", len(ms) == 1 and ms[0]["kind"] == "walkway"
          and len(ms[0]["points"]) == 3 and "markings" in WS().objects(bpy.context.scene), json.dumps(ms)[:200])
    shot("0624c_walkway")
    key("Z", ctrl=True)
    return 1.0


@step
def s_walk_undone():
    check("Ctrl+Z: no marking", marks() == [] and "markings" not in WS().objects(bpy.context.scene))
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_walk_redone():
    check("Ctrl+Shift+Z: the walkway is back", len(marks()) == 1)
    key("ESC")
    return 0.4


@step
def s_hatch():
    x0, y0, x1, y1 = S["face"]
    S["hatch"] = [(x0 + 30.0, y0 + 2.0), (x0 + 36.0, y0 + 2.0), (x0 + 36.0, y0 + 7.0), (x0 + 30.0, y0 + 2.0)]
    with ov():
        bpy.ops.fresing.ws_marking("INVOKE_DEFAULT", kind="hatch")
    S["k"] = 0
    return 0.3


@step
def s_hatch_clicks():
    k = S["k"]
    click(*at(S["hatch"][k], 2, -1))
    S["k"] = k + 1
    return "again" if S["k"] < len(S["hatch"]) else 0.8


@step
def s_hatch_made():
    ms = marks()
    h = ms[-1] if ms else {}
    check("a click on the first point closes a hatched area", len(ms) == 2 and h.get("kind") == "hatch"
          and len(h.get("points", [])) == 3, json.dumps(h)[:200])
    shot("0624c_hatch")
    key("ESC")
    return 0.4


@step
def s_line():
    x0, y0, x1, y1 = S["face"]
    S["line"] = [(x0 + 2.0, y0 + 8.0), (x0 + 12.0, y0 + 8.0)]
    with ov():
        bpy.ops.fresing.ws_marking("INVOKE_DEFAULT", kind="line")
    click(*at(S["line"][0]))
    return 0.3


@step
def s_line_dbl():
    x, y = at(S["line"][1])
    click(x, y)
    click(x, y)                                  # (a simulated event cannot be a DOUBLE_CLICK: two clicks on one spot)
    return 0.8


@step
def s_line_made():
    ms = marks()
    ln = ms[-1] if ms else {}
    check("a click on the last point again ends a line", len(ms) == 3 and ln.get("kind") == "line"
          and len(ln.get("points", [])) == 2, json.dumps(ln)[:200])
    shot("0624c_markings")
    key("ESC")
    return 0.4


@step
def s_finish():
    check("no tool left drawing", not DR().active() or not DR()._HOLD - {"cranes"}, str(DR()._HOLD))
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_maker_mezz.json"), "w"), indent=1, default=str)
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
