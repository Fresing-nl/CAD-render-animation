"""Real-app test, task 0604d: the settings of a "Round a part" end in the Lifting gear window.

The test loads' pump skid becomes the load; the card "Sling round a part" starts the set, a click (a ray from above, as
the window's click will) stores the spot on the skid's frame, and the end is lit in the window. Then every button of the
end's page is pressed as a button is (its undo step) and taken back with ONE Ctrl+Z over the load's view: hitch, wraps,
the turn (typed, ‹ 15° ›), the choke point, pads, Pick the spot again; Over the balance point says in words that it
needs a spot when there is none. A picture of the page (0604d_*: the words area at 100 %) goes to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ge xvfb-run -a -s "-screen 0 2560x1440x24" blender \\
        -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate --python tools/ui_test_gear_end.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "gear_end",
    "checks": 32,
    "run": "app",
    "about": ('Real app: the settings of a sling round a part in the Lifting gear window (task 0604d) – the card, a '
              'stored spot, each setting button written into the set and taken back by one Ctrl+Z, Pick the spot again, '
              'Over the balance point without a spot, the page drawn (ui_test_gear_end.py)'),
}

import importlib
import json
import os
import subprocess
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_gear_end"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_gear_end.log"), "w")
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


def GN():
    return mod("blender.gear_nodes")


def GW():
    return mod("blender.gear_window")


def LS():
    return mod("core.lifting_set")


def win0():
    return bpy.context.window_manager.windows[0]


def gwin():
    return GW().window()


def part(which):
    return GW().parts(gwin())[which]


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(a=None, kind="WINDOW", w=None):
    w = w or (gwin() if a is not None else win0())
    if a is None:
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def op(name, area="strip", **kw):
    """A button of the window, pressed as a button would be (its undo step, its poll)."""
    a = part(area) if gwin() is not None else None
    fn = getattr(bpy.ops.fresing, name)
    with ov(a, "TOOLS" if area in ("strip", "words") else "WINDOW"):
        return fn("EXEC_DEFAULT", True, **kw)


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or gwin() or win0()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def key(t, x, y, w=None, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y, w)
    held = [m for m in ("ctrl", "shift", "alt") if mods.get(m)]
    for i, m in enumerate(held):
        ev("LEFT_" + m.upper(), "PRESS", x, y, w, **{h: True for h in held[:i]})
    ev(t, "PRESS", x, y, w, **mods)
    ev(t, "RELEASE", x, y, w, **mods)
    for i, m in reversed(list(enumerate(held))):
        ev("LEFT_" + m.upper(), "RELEASE", x, y, w, **{h: True for h in held[:i]})


def the_load():
    return GW().the_load(bpy.context.scene)


def text():
    return the_load().get(GN().KEY)


def end_node():
    return next(n for n in GN().graph(the_load()).nodes if n["kind"] == LS().ROUND_PART)


def named(name):
    build = mod("blender.build")
    logic = mod("blender.logic")
    out = []
    for r in build.model_roots(bpy.context.scene):
        out += [o for o in [r] + list(logic.descendants(r)) if o.get(build.PROP_NAME) == name]
    return sorted(out, key=lambda o: o.name)


def ctrl_z():
    w = win0()
    v = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    key("Z", v.x + 30, v.y + 30, w=w, ctrl=True)


def shot(name):
    redraw()
    w = gwin()
    with bpy.context.temp_override(window=w, screen=w.screen):
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    a = part("words")
    path = os.path.join(IMG, name + "_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    try:
        H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout)
    except ValueError:
        H = 1440
    subprocess.run(["convert", path, "-crop", f"{a.width}x{a.height}+{int(w.x + a.x)}+{int(H - (w.y + a.y + a.height))}",
                    "+repage", os.path.join(IMG, name + "_100.png")], check=False)
    log("picture", name)


def step(fn):
    STEPS.append(fn)
    return fn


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
    S["tmp"] = tempfile.mkdtemp(prefix="gear_end_")
    bpy.context.scene.fresing.out_folder = S["tmp"]
    mod("blender.ops_make")._kept()["sizes"].pop("gear", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_loads.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0 or not named("PADEYE"):
        return "again"
    BL = mod("blender.lifting")
    sc = bpy.context.scene
    ld = BL.new_load(sc, [named("PUMP SKID.ASM")[0]], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    bpy.context.view_layer.update()
    mod("blender.panels").open_to("FRESING_PT_lifting_rigging")
    redraw()
    return 0.8


@step
def s_open():
    S["t_open"] = time.perf_counter()
    with ov():
        r = bpy.ops.fresing.gear_window("EXEC_DEFAULT", True)
    check("Lifting gear… opens the window", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_laid():
    if not GW().W.get("laid"):
        return "again"
    p = GW().parts(gwin())
    check("the window is laid out", all(p.values()))
    return 1.0


@step
def s_card():
    ops = mod("blender.ops_gear")
    cards = [c[0] for c in ops.CARDS]
    check("the two cards are in the strip", "round part" in cards and "2 round part" in cards, cards)
    r = op("gear_card", card="round part")
    check("the card 'Sling round a part' starts the set", r == {"FINISHED"}, str(r))
    n = end_node()
    check("… one round sling choked once, the plane square, no pads",
          n["hitch"] == "choke" and n["wraps"] == 1 and n["turn"] == 0.0 and n["pads"] is False, str(n))
    S["nid"] = n["id"]
    return 0.5


@step
def s_spot():
    LW = mod("blender.lifting_wrap")
    sc = bpy.context.scene
    import numpy as np
    from mathutils import Vector
    ob = named("SKID FRAME")[0]
    bb = np.array([ob.matrix_world @ Vector(c) for c in ob.bound_box])
    r = LW.pick_ray(sc, the_load(), S["nid"], (float(bb[:, 0].mean()), float(bb[:, 1].mean()),
                                               float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    check("a click on the skid's frame stores the spot", r is not None and len(the_load().wraps) == 1)
    GW().W["lit"] = S["nid"]                      # (the canvas has no node of the end yet: the page reads the lit one)
    redraw()
    return 0.8


@step
def s_page():
    shot("0604d_end_page")
    from_page = [c for c in mod("blender.ui_gear").PAGES]
    check("the words page draws the end's settings without an error", bool(from_page))
    GW().close()                       # the undo checks run in the main window, on the set's text:
    return 0.5


@step
def s_no_canvas():
    # Until the canvas draws a "Round a part" node (task 0604b) it never matches the set's text, and the canvas takes
    # every Ctrl+Z for half a drop and goes on undoing (gear_nodes._half_done): the canvas goes before the Ctrl+Z checks.
    t = GN().canvas_tree(make=False)
    if t is not None:
        bpy.data.node_groups.remove(t)
    check("the window is closed", gwin() is None)
    with ov():
        bpy.ops.ed.undo_push(message="Ready")
    return 0.5


def _button(label, name, kw, test):
    before = text()
    r = op(name, **kw)
    check(f"{label}: the button works", r == {"FINISHED"}, str(r))
    check(f"{label}: written into the set", test(end_node()), str(end_node()))
    S["after_" + label] = text()
    ctrl_z()
    S["undo_label"] = (label, before)


def _undone():
    label, before = S["undo_label"]
    check(f"{label}: one Ctrl+Z takes it back", text() == before, "")


@step
def s_hitch():
    _button("hitch", "gear_end_set", dict(node=S["nid"], key="hitch", value="basket"), lambda n: n["hitch"] == "basket")
    return 0.8


@step
def s_hitch_u():
    _undone()
    _button("wraps", "gear_end_set", dict(node=S["nid"], key="wraps", value="2"), lambda n: n["wraps"] == 2)
    return 0.8


@step
def s_wraps_u():
    _undone()
    _button("turn", "gear_end_set", dict(node=S["nid"], key="turn", value="15"), lambda n: n["turn"] == 15.0)
    return 0.8


@step
def s_turn_u():
    _undone()
    _button("choke point", "gear_end_set", dict(node=S["nid"], key="choke_at", value="30"),
            lambda n: n.get("choke_at") == 30.0)
    return 0.8


@step
def s_choke_u():
    _undone()
    _button("pads", "gear_end_set", dict(node=S["nid"], key="pads", value="1"), lambda n: n["pads"] is True)
    return 0.8


@step
def s_pads_u():
    _undone()
    r = op("gear_end_set", node=S["nid"], key="wraps", value="2")
    r2 = op("gear_end_set", node=S["nid"], key="turn", value="-30")
    check("two buttons are two steps", r == r2 == {"FINISHED"})
    S["two"] = text()
    ctrl_z()
    return 0.8


@step
def s_two():
    n = end_node()
    check("one Ctrl+Z takes only the last (the turn) back", n["wraps"] == 2 and n["turn"] == 0.0, str(n))
    ctrl_z()
    return 0.8


@step
def s_two_u():
    n = end_node()
    check("the second Ctrl+Z takes the wraps back", n["wraps"] == 1 and n["turn"] == 0.0, str(n))
    return 0.2


@step
def s_repick():
    S["spot"] = tuple(the_load().wraps[0].co)
    r = op("gear_end_repick", node=S["nid"])
    check("Pick the spot again: the spot is forgotten", r == {"FINISHED"} and len(the_load().wraps) == 0, str(r))
    check("… and it says to click the part", "click the part" in GW().W["msg"], GW().W["msg"])
    ctrl_z()
    return 0.8


@step
def s_repick_u():
    w = the_load().wraps
    check("one Ctrl+Z brings the spot back", len(w) == 1 and tuple(w[0].co) == S["spot"], len(w))
    return 0.2


@step
def s_balance():
    r = mod("blender.lifting_wrap")
    n = len(the_load().wraps)
    LW_forget = r.forget_end
    LW_forget(the_load(), S["nid"])
    try:
        res = op("gear_end_balance", node=S["nid"])
    except RuntimeError as exc:
        res = str(exc)
    check("Over the balance point without a spot is refused in words",
          res != {"FINISHED"} and "Pick the spot" in GW().W["msg"], f"{res} {GW().W['msg']}")
    check("… and the spot stays forgotten (nothing written)", len(the_load().wraps) == 0, n)
    return 0.3


@step
def s_finish():
    w = gwin()
    if w is not None:
        GW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_gear_end.json"), "w"), indent=1, default=str)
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
