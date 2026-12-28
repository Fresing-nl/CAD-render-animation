"""Real-app test, task 0779 (review RV3): the review of the motions, with the mouse and the keys.

The test tour's crane is built and saved; the left panel's Review is opened (the list comes by itself), the Boom's card
is opened over the 3D view and worked with as a user does: a press on Test move, the slider dragged and let go, T and a
typed value, Enter / Esc, Ctrl+Z after Apply, Enter = checked and next, a limit changed in the project (the mark falls
off by itself), the arrows, a click beside the card, Check this motion – and the Client view, where only the list and
the test move are left.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_review.py
ui_test_review.log and pictures go to $UITEST_OUT (default ~/fresing_ui_test_review).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "review",
    "checks": 47,
    "run": "app",
    "about": ("Real app: the review of the crane's motions – list, card, test move, slider, a typed try with Enter / "
              "Esc / Ctrl+Z, checked and next, a mark that falls off by itself, the Client view (ui_test_review.py)"),
}

import json
import math
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_review"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_review.log"), "w")
RESULTS = []
SNAP = {}
rad = math.radians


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


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def key(k, ctrl=False, shift=False):
    win, area, region = ui()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="PRESS", x=x, y=y)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="PRESS", x=x, y=y, ctrl=ctrl)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, ctrl=ctrl, shift=shift)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, ctrl=ctrl, shift=shift)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="RELEASE", x=x, y=y, ctrl=ctrl)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="RELEASE", x=x, y=y)


def M():
    return mod("blender.review_marks")


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], timeout=30, check=False)
    log("screenshot", path)


def at(id, along=0.5):
    return mod("blender.ui_review").point(id, along)


def mouse(kind, value, xy):
    ui()[0].event_simulate(type=kind, value=value, x=int(xy[0]), y=int(xy[1]))


def click(id):
    xy = at(id)
    mouse("MOUSEMOVE", "NOTHING", xy)
    mouse("LEFTMOUSE", "PRESS", xy)
    mouse("LEFTMOUSE", "RELEASE", xy)


def tap(k, char=""):
    """A key with the mouse over the 3D view, beside the card."""
    win, area, region = ui()
    x, y = region.x + region.width // 2, region.y + int(region.height * 0.6)
    more = {"unicode": char} if char else {}
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, **more)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y)


def typed(text):
    names = dict(zip("0123456789", ("ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE")))
    for ch in text:
        tap(names[ch], ch)


def boom():
    return bpy.context.scene.fresing.joints["Boom"]


def value():
    return round(math.degrees(mod("blender.joints").get_value(boom())), 3)


def top():
    return round(math.degrees(boom().rot_max), 3)


def stamp():
    return "fr_try" in bpy.context.scene


def row(name="Boom"):
    return next(r for r in M().S["rows"] if r["name"] == name)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_for(name, test, most=20.0):
    """A step that waits for the thing itself (a generous end, never a fixed time)."""
    def fn():
        t0 = SNAP.setdefault("w:" + name, time.time())
        ok = bool(test())
        if not ok and time.time() - t0 < most:
            return "wait"
        check(name, ok, f"{time.time() - t0:.1f} s")
        return 0.3
    fn.__name__ = "wait: " + name
    STEPS.append(fn)


class Wait(Exception):
    """A key's or click's result is not there yet: the step runs again a moment later."""


def until(name, ok):
    """Before anything else in a step: go on only when ``ok`` (15 s at most) – a busy machine handles a key late."""
    if not ok and time.time() - SNAP.setdefault("u:" + name, time.time()) < 15.0:
        raise Wait(name)


def soon(name, ok, said=""):
    until(name, ok)
    check(name, ok, said)


@step
def s_start():
    key("ESC")                                          # closes the splash screen
    return 1.0


@step
def s_build():
    log("extension", pkg())
    tour = mod("blender.tour")
    ts = tour.SETS["crane"]
    folder = os.path.join(OUT, "crane")
    os.makedirs(folder, exist_ok=True)
    scene = tour._fresh(ts.models, folder, ts.quality)
    ts.build(tour.Build(scene, folder, "0779"))
    mod("blender.animation").clear_keys(scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "crane_review.blend"))
    return 1.5


@step
def s_open_panel():
    P = mod("blender.panels")
    P.set_open("FRESING_PT_review", True)
    P.redraw()
    return 1.0


wait_for("the list comes by itself when the panel is opened", lambda: M().S["rows"])


@step
def s_idle():
    SNAP["n"] = M().COUNTS["refresh"]
    return 3.0


@step
def s_card():
    check("nothing is worked out while nothing changes", M().COUNTS["refresh"] <= SNAP["n"] + 1,
          f"{M().COUNTS['refresh'] - SNAP['n']} more in 3 s")
    wm = bpy.context.window_manager
    i = next(i for i, r in enumerate(wm.fresing_review_rows) if r.name == "Boom")
    with override():
        wm.fresing_review_index = i                     # what a click on the row does
    return 1.5


@step
def s_card_seen():
    s = bpy.context.scene.fresing
    ur = mod("blender.ui_review")
    soon("a click on a motion opens its card", M().S["on"] and ur.DRAWN["n"] > 0 and not ur.DRAWN["error"],
          f"drawn {ur.DRAWN['n']} {ur.DRAWN['error']}")
    check("the right-hand panel follows", s.joints[s.joints_index].name == "Boom"
          and mod("blender.panels").is_open("FRESING_PT_joints"))
    check("its parts light up", bool(mod("blender.part_show")._S["kind"]))
    lay = M().model(bpy.context.scene)
    check("the card names the motion", lay["title"] == "Boom", lay["sub"])
    shot("1_card")
    SNAP["v"], SNAP["top"], SNAP["raw"] = value(), top(), boom().rot_max
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    click("play")
    return 0.6


@step
def s_playing():
    mv = M().S["move"]
    soon("Test move moves the model", mv is not None and value() != SNAP["v"], f"{value()}")
    return 0.5


wait_for("… and ends by itself", lambda: M().S["move"] is None)


@step
def s_played():
    check("… with the model back where it stood", value() == SNAP["v"], f"{value()} / {SNAP['v']}")
    a = at("slider", 0.1)
    mouse("MOUSEMOVE", "NOTHING", a)
    mouse("LEFTMOUSE", "PRESS", a)
    mouse("MOUSEMOVE", "NOTHING", at("slider", 0.8))
    return 0.8


@step
def s_dragged():
    hi = SNAP["top"]
    check("the slider takes the model along", M().S["move"] is not None and value() > 0.6 * hi, f"{value()} of {hi}")
    mouse("LEFTMOUSE", "RELEASE", at("slider", 0.8))
    return 0.8


@step
def s_let_go():
    soon("let go: back where it stood", M().S["move"] is None and value() == SNAP["v"], f"{value()}")
    f = next(c["id"] for c in M().S["card"]["fields"] if c["field"] == "rot_max")
    click("field:" + f)
    return 0.8


@step
def s_typing():
    soon("a click on a value lets you type", M().S["typed"] == "", repr(M().S["typed"]))
    typed("80")
    return 0.8


@step
def s_typed():
    soon("what is typed shows in the box", M().S["typed"] == "80", repr(M().S["typed"]))
    tap("RET")
    return 1.0


@step
def s_tried():
    soon("Enter tries it on the model", stamp() and top() == 80.0, f"{top()} {M().S['said']}")
    shot("2_try")
    tap("ESC")
    return 1.0


@step
def s_reset():
    soon("Esc puts it back", not stamp() and top() == SNAP["top"], f"{top()} {M().S['said']}")
    tap("T", "t")
    return 0.6


@step
def s_type_again():
    until("T opens the box", M().S["typed"] is not None)
    typed("70")
    return 0.6


@step
def s_type_enter():
    until("70 is typed", M().S["typed"] == "70")
    tap("RET")
    return 1.0


@step
def s_apply():
    soon("T types too", stamp() and top() == 70.0, f"{top()}")
    tap("RET")
    return 1.0


@step
def s_applied():
    soon("Enter keeps the tried value", not stamp() and top() == 70.0, f"{top()} {M().S['said']}")
    key("Z", ctrl=True)
    return 1.2


@step
def s_undone():
    soon("Ctrl+Z after Apply: the try is open again", stamp() and top() == 70.0, f"{stamp()} {top()}")
    key("Z", ctrl=True)
    return 1.2


@step
def s_undone_2():
    soon("Ctrl+Z once more: the value from before", not stamp() and top() == SNAP["top"], f"{stamp()} {top()}")
    check("the card is still open", M().S["on"] and M().current() is not None and M().current()["name"] == "Boom")
    return 1.0


@step
def s_mark():
    tap("RET")
    return 1.2


@step
def s_marked():
    soon("Enter marks the motion as checked and goes on", row()["mark"] == "stands"
          and M().current()["name"] != "Boom", f"{row()['mark']} {M().S['said']}")
    SNAP["at"] = M().current()["key"]
    tap("LEFT_ARROW")
    return 1.0


@step
def s_back():
    soon("the left arrow goes back", M().current()["key"] != SNAP["at"], M().current()["name"])
    tap("RIGHT_ARROW")
    return 1.0


@step
def s_next():
    soon("the right arrow goes on", M().current()["key"] == SNAP["at"], M().current()["name"])
    boom().rot_max = rad(40)                            # the boom's limit is changed somewhere else in the app
    return 0.2


wait_for("the mark falls off by itself", lambda: row()["mark"] == "fell")


@step
def s_fell():
    check("… and says why", "limits changed" in M().S["said"], M().S["said"])
    boom().rot_max = SNAP["raw"]
    return 0.2


wait_for("exactly as checked again: the mark is back", lambda: row()["mark"] == "stands")


@step
def s_check_one():
    click("check")
    return 0.3


wait_for("Check this motion ends", lambda: M().S["job"] is None and M().current()["deep"], 60.0)


@step
def s_beside():
    bpy.ops.object.select_all(action="DESELECT")
    win, area, region = ui()
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    with override():
        bpy.ops.view3d.view_all()
    lay, cx, cy = mod("blender.ui_review").placed(area, region, area.spaces.active.region_3d, bpy.context.scene)
    ob = next(o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("fr_uid") and o.visible_get())
    p = location_3d_to_region_2d(region, area.spaces.active.region_3d,
                                 ob.matrix_world @ (sum((__import__("mathutils").Vector(c) for c in ob.bound_box),
                                                        __import__("mathutils").Vector()) / 8))
    SNAP["beside"] = (region.x + p.x, region.y + p.y)
    return 1.0


@step
def s_beside_click():
    xy = SNAP["beside"]
    mouse("MOUSEMOVE", "NOTHING", xy)
    mouse("LEFTMOUSE", "PRESS", xy)
    mouse("LEFTMOUSE", "RELEASE", xy)
    return 1.0


@step
def s_beside_seen():
    check("a click beside the card still selects a part", len(bpy.context.selected_objects) > 0,
          f"{len(bpy.context.selected_objects)} selected")
    return 0.3


def P():
    return mod("blender.review_proposals")


def cover():
    return mod("blender.helper").objects(bpy.context.scene, "COVER")[0].hide_render


def cards():
    return [P().S["cards"][c]["state"] for c in P().S["order"]]


WAIT, DONE = "waiting for the user", "accepted"


@step
def s_proposed():
    with override():
        bpy.ops.fresing.review_close("INVOKE_DEFAULT")
        P().example(bpy.context.scene)
        bpy.ops.ed.undo_push(message="Ready 2")
        bpy.ops.fresing.proposal_open("INVOKE_DEFAULT", card=P().S["order"][0])
    return 1.2


@step
def s_proposed_seen():
    lay = mod("blender.ui_review").placed(*ui()[1:], ui()[1].spaces.active.region_3d, bpy.context.scene)[0]
    soon("a helper's proposal opens as a card", lay is not None and any(i["id"] == "p_accept" for i in lay["items"]))
    check("nothing is changed yet", cards() == [WAIT] * 3 and not cover(), str(cards()))
    shot("4_proposed")
    click("p_accept")
    return 1.2


@step
def s_accepted():
    soon("a click on Accept writes the card", cards() == [DONE, WAIT, WAIT] and cover(), f"{cards()} {P().S['said']}")
    check("… and the next card opens", P().S["open"] == P().S["order"][1])
    tap("RET")
    return 1.2


@step
def s_accepted_2():
    soon("Enter accepts the open card", cards() == [DONE, DONE, WAIT] and len(bpy.context.scene.fresing.callouts) > 0,
         f"{cards()} {P().S['said']}")
    key("Z", ctrl=True)
    return 1.2


@step
def s_card_back():
    soon("Ctrl+Z takes one card back, and it waits again", cards() == [DONE, WAIT, WAIT] and cover(), str(cards()))
    key("Z", ctrl=True)
    return 1.2


@step
def s_card_back_2():
    soon("Ctrl+Z once more: the first one too", cards() == [WAIT] * 3 and not cover(), str(cards()))
    key("Z", ctrl=True, shift=True)
    return 1.2


@step
def s_card_again():
    soon("a redo accepts it again", cards() == [DONE, WAIT, WAIT] and cover(), str(cards()))
    with override():
        bpy.ops.fresing.proposal_open("INVOKE_DEFAULT", card=P().S["order"][1])
    return 1.0


@step
def s_skip():
    SNAP["labels"] = len(bpy.context.scene.fresing.callouts)
    click("p_skip")
    return 1.0


@step
def s_skipped():
    soon("a click on Skip changes nothing", cards() == [DONE, "skipped", WAIT]
         and len(bpy.context.scene.fresing.callouts) == SNAP["labels"], str(cards()))
    click("p_close")
    return 0.8


@step
def s_proposed_closed():
    soon("× closes a proposal; it keeps waiting", not P().S["open"] and cards()[2] == WAIT)
    with override():
        bpy.ops.fresing.review_go("INVOKE_DEFAULT", True, key=row()["key"])
    return 1.0


def head_file():
    return os.path.join(mod("blender.review_things").folder(), "project.json")


@step
def s_whose():
    """Task 0835h: another project's notes lie beside this one – asked under the buttons, never written into."""
    click("close")
    with open(head_file(), encoding="utf-8") as fh:
        d = json.load(fh)
    with open(head_file(), "w", encoding="utf-8") as fh:
        json.dump(dict(d, project="another"), fh)
    M().refresh(bpy.context.scene)
    M().redraw()
    return 1.5


@step
def s_whose_seen():
    soon("another project's notes: Review asks, with two buttons", len(M().S["choices"]) == 2
         and "another project's" in M().S["no_store"], M().S["no_store"])
    shot("2_whose_notes")
    with override():
        bpy.ops.fresing.review_notes("INVOKE_DEFAULT", True, action="TAKE")
    return 1.5


@step
def s_whose_solved():
    soon("the question is gone once it is answered", not M().S["no_store"] and not M().S["choices"], M().S["no_store"])
    with override():
        bpy.ops.fresing.review_go("INVOKE_DEFAULT", True, key=row()["key"])
    return 1.0


@step
def s_to_client():
    SNAP["marks"] = len(mod("blender.review_things").store(bpy.context.scene).lines())
    mod("blender.workspaces").switch(bpy.context.scene, "Client view")
    mod("blender.workspaces").apply(bpy.context.scene)
    return 1.5


wait_for("Client view: the list has no marks", lambda: mod("blender.workspaces").locked(bpy.context.scene)
         and M().S["rows"] and not any(r["mark"] for r in M().S["rows"]))


@step
def s_client_card():
    with override():
        bpy.ops.fresing.review_go("INVOKE_DEFAULT", True, key=row()["key"])
    return 1.2


@step
def s_client():
    ids = {i["id"] for i in mod("blender.ui_review").placed(*ui()[1:], ui()[1].spaces.active.region_3d,
                                                            bpy.context.scene)[0]["items"] if i["id"]}
    check("Client view: only looking is on the card", M().S["on"]
          and ids <= {"back", "next", "close", "small", "play", "slider"}, str(sorted(ids)))
    shot("3_client")
    tap("T", "t")
    tap("RET")
    return 1.0


@step
def s_client_keys():
    check("Client view: T and Enter change nothing", M().S["typed"] is None and not stamp() and
          SNAP["marks"] == len(mod("blender.review_things").store(bpy.context.scene, make=False).lines()))
    click("play")
    return 0.6


@step
def s_client_play():
    soon("Client view: Test move moves the model", M().S["move"] is not None and value() != SNAP["v"], f"{value()}")
    tap("ESC")
    return 0.8


@step
def s_client_stop():
    soon("Esc stops it, the model back", M().S["move"] is None and value() == SNAP["v"], f"{value()}")
    click("close")
    return 1.0


@step
def s_closed():
    soon("× closes the card", not M().S["on"])
    check("nothing went wrong while drawing", not mod("blender.ui_review").DRAWN["error"],
          mod("blender.ui_review").DRAWN["error"])
    return 0.2


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_n = [0]
_w = [0.0]


def driver():
    if _n[0] >= len(STEPS):
        return None
    fn = STEPS[_n[0]]
    try:
        r = fn()
    except Wait:
        r = "wait"
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        win, area, region = ui()                         # events keep Blender's timers going
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7,
                           y=region.y + 300)
        return 0.4
    _w[0] = 0.0
    _n[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
