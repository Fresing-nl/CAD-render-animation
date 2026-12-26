"""Shared by the real-app tests of task 0681 (``ui_test_pick_undo.py``, ``ui_test_modal_undo.py``): a pick or a modal
of the app is running and the user presses Ctrl+Z, moves the mouse over the model, presses Ctrl+Shift+Z and clicks.

0670 (real app): the CNC picks kept the CNC set-up from their ``invoke`` and Blender stopped at the next mouse move
after the undo – 3 times out of 3; 0668 E1: Ctrl+Z while Lifting > Place… placed a crane stopped Blender at the first
press. Since 0681 every modal of the app's picks ends itself first (``hover.undo_asked``), then the undo runs.

A case, ``times`` times over:
  * ``prep()`` (the thing the modal works on made active) and a change with its own undo step (``change``);
  * the modal, the mouse over the model (``aim``: a spot over a part, found by Blender's own ray); ``ready()`` waited
    for (a crane read in); ``during``: "click" (a click over the model – a picked part, a pin, a path point) or
    "move" (mouse moves – the decal or crane follows), so the modal has changed the project or not;
  * Ctrl+Z, mouse moves: the modal has ended; the modal's work is gone (``work()`` as before it) and the change before
    it stays – or, when the modal changed nothing, the change is undone;
  * Ctrl+Shift+Z, mouse moves: the modal's work (or the change) is back, nothing runs;
  * two clicks over the model, mouse moves, Esc: Blender still runs.
Checks with a timer (Check rotary axes, the double arm's Check): Ctrl+Z while it plays, and the whole check, then
Ctrl+Z / Ctrl+Shift+Z (0670's C5: a part's material slot left pointing at a freed material).
"""

import os
import time
import traceback

import bpy

STATE = {}
RESULTS = []
STEPS = []
_IO = {}


def setup(name: str) -> str:
    out = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), f"fresing_ui_test_{name}"))
    os.makedirs(out, exist_ok=True)
    _IO["log"] = open(os.path.join(out, f"ui_test_{name}.log"), "w")
    return out


def only() -> set:
    """By hand: PICKUNDO_ONLY=zero,coolant runs only those cases (before 0681 each stopped Blender in its first round)."""
    return {w.strip() for w in os.environ.get("PICKUNDO_ONLY", "").split(",") if w.strip()}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    if _IO.get("log"):
        _IO["log"].write(msg + "\n")
        _IO["log"].flush()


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
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(_idname, **kw):
    cat, name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, cat), name)("INVOKE_DEFAULT", True, **kw)


def _hits(region, rv3d, x, y):
    """The object Blender's ray through region pixel (x, y) hits first, or None."""
    from bpy_extras import view3d_utils
    sc = bpy.context.scene
    o = view3d_utils.region_2d_to_origin_3d(region, rv3d, (x, y))
    d = view3d_utils.region_2d_to_vector_3d(region, rv3d, (x, y))
    hit, _loc, _n, _i, ob, _m = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), o, d)
    return ob.original if hit and ob is not None else None


def aim(first=()):
    """A spot (region pixels) over a part of the model – ``first`` (objects) tried first – so a pick's highlight works
    it out at each mouse move (0670's crash read the kept set-up in the pick's refusal, which runs only over a part)."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    win, area, region = ui()
    rv3d = area.spaces.active.region_3d
    sc = bpy.context.scene
    first = [ob for ob in first if ob is not None and ob.type == "MESH" and ob.name in sc.objects]
    parts = first + sorted((ob for ob in sc.objects if ob.type == "MESH" and ob.get("fr_name") and ob.visible_get()),
                           key=lambda ob: -max(ob.dimensions))
    for ob in parts[:60]:
        mid = sum((ob.matrix_world @ Vector(b) for b in ob.bound_box), Vector()) / 8
        p = view3d_utils.location_3d_to_region_2d(region, rv3d, mid)
        if p is None or not (5 < p.x < region.width - 5 and 5 < p.y < region.height - 5):
            continue
        hit = _hits(region, rv3d, p.x, p.y)
        if hit is not None and (not first or ob not in first or hit == ob):
            return int(p.x), int(p.y), ob.name
    return region.width // 2, region.height // 2, ""


def mouse(dx=0, dy=0):
    """A mouse move over the spot ``aim`` found, dx / dy pixels beside it."""
    win, area, region = ui()
    x, y = STATE.get("aim", (region.width // 2, region.height // 2))[:2]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + x + dx, y=region.y + y + dy)


def click(dx=0, dy=0):
    """A left click over the model (0670's repro clicked after the undo)."""
    win, area, region = ui()
    x, y = STATE.get("aim", (region.width // 2, region.height // 2))[:2]
    x, y = region.x + x + dx, region.y + y + dy
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def key(k, ctrl=False, shift=False):
    """A key as the user presses it, the mouse over the model (Ctrl+Z = Blender's own undo key)."""
    win, area, region = ui()
    x, y = STATE.get("aim", (region.width // 2, region.height // 2))[:2]
    x, y = region.x + x, region.y + y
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


def modals():
    """The ids of the operators running modal in the main window."""
    try:
        return [o.bl_idname for o in bpy.context.window_manager.windows[0].modal_operators]
    except Exception:  # noqa: BLE001
        return ["?"]


def fresing_modal():
    return [i for i in modals() if i.startswith(("FRESING_OT", "fresing."))]


def mark():
    """What the change before each case sets (its own undo step) – read back after Ctrl+Z / Ctrl+Shift+Z."""
    return bpy.context.scene.get("fr_test_mark")


def change(i):
    """A change with an undo step of its own, as a user's click before the pick would make one."""
    sc = bpy.context.scene
    STATE["marks"] = STATE.get("marks", 0) + 1
    sc["fr_test_mark"] = STATE["marks"]                       # a new number at every change: no two steps alike
    sc.frame_current = sc.frame_start + 1 + (i % 3)            # the scene really differs between the two steps
    with override():
        bpy.ops.ed.undo_push(message=f"Change {i}")


def frame_all():
    with override():
        bpy.ops.view3d.view_all(center=False)
    win, area, region = ui()
    area.spaces.active.shading.type = "SOLID"


def step(fn):
    STEPS.append(fn)
    return fn


def open_project(set_id, build=False, prep=None):
    """Steps: open the tour project of ``set_id`` (``build``: Build animation first), the mouse over a part, 'Ready'."""
    def s_open():
        bpy.ops.wm.open_mainfile(filepath=STATE["files"][set_id])
        return 2.0

    def s_build_anim():
        if build:                                          # 0670's C5: the check takes a built animation off
            with override():
                r = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
            check(f"{set_id}: the animation is built", bool(bpy.context.scene.fresing.anim_baked), r)
        if prep is not None:
            prep()
        return 1.0

    def s_ready():
        STATE["aim"] = aim()
        if not STATE["aim"][2]:                            # the saved view shows no part: frame the model
            frame_all()
            STATE["aim"] = aim()
        log(set_id, "mouse over", STATE["aim"], "windows",
            [(w.screen.name, [a.type for a in w.screen.areas]) for w in bpy.context.window_manager.windows])
        check(f"{set_id}: a part of the model under the mouse", bool(STATE["aim"][2]), STATE["aim"])
        with override():
            bpy.ops.ed.undo_push(message="Ready")
        return 0.5
    for fn in (s_open, s_build_anim, s_ready):
        fn.__name__ = f"{fn.__name__}_{set_id}"
    return [s_open, s_build_anim, s_ready]


def _none():
    return None


def pick_case(label, idname, kw=None, times=3, prep=None, during="", work=_none, ready=None, aim_at=None):
    """One modal, ``times`` times (see the module's text). ``kw``: a dict or a function giving one (asked each time)."""
    out = []
    short = idname.split(".")[1]
    for i in range(times):
        def s_pick(i=i):
            if prep is not None:
                prep()
            if aim_at is not None:
                STATE["aim"] = aim(aim_at())
            change(i)
            STATE["mark"], STATE["work0"] = mark(), work()
            STATE["started"] = op(idname, **((kw() if callable(kw) else kw) or {}))
            STATE["t0"] = time.time()
            return 0.4

        def s_wait(i=i):
            if ready is not None and not ready() and time.time() - STATE["t0"] < 90:
                return "again"
            return 0.3

        def s_hover(i=i):
            ok = STATE["started"] == {"RUNNING_MODAL"} and "FRESING_OT_" + short in fresing_modal()
            check(f"{label} {i + 1}: it runs", ok, (STATE["started"], modals()))
            mouse(), mouse(15, 10), mouse(-20, 5), mouse()         # the highlight works its refusals out
            if during == "click":
                click()
            elif during == "move":                                 # ends over the spot: the key's move moves nothing
                mouse(30, 12), mouse(-25, -8), mouse(8, 4), mouse()
            return 0.5

        def s_undo(i=i):
            STATE["work1"] = work()
            log("  before Ctrl+Z", mark(), STATE["work0"], STATE["work1"], fresing_modal())
            key("Z", ctrl=True)
            return 0.8

        def s_after_undo(i=i):
            mouse(), mouse(25, -10), mouse(-15, 20)                # 0670: the next mouse move stopped Blender
            return 0.6

        def s_redo(i=i):
            got = (fresing_modal(), mark(), work())
            if STATE["work1"] != STATE["work0"]:                   # the modal changed the project: its step goes
                check(f"{label} {i + 1}: Ctrl+Z ends it and takes its work back (the change before it stays)",
                      got[0] == [] and got[1] == STATE["mark"] and got[2] == STATE["work0"],
                      (got, STATE["work0"], STATE["work1"]))
            else:
                check(f"{label} {i + 1}: Ctrl+Z ends it and undoes the change before it",
                      got[0] == [] and got[1] != STATE["mark"], got)
            key("Z", ctrl=True, shift=True)
            return 0.8

        def s_after_redo(i=i):
            mouse(), mouse(10, 10)
            got = (fresing_modal(), mark(), work())
            check(f"{label} {i + 1}: Ctrl+Shift+Z brings it back, nothing runs (the change {STATE['mark']})",
                  got[0] == [] and got[1] == STATE["mark"] and got[2] == STATE["work1"], (got, STATE["work1"]))
            click(), click(-12, 8)                                 # 0670's repro: clicks over the model afterwards
            return 0.6

        def s_after_click(i=i):
            mouse(), mouse(5, -5)
            key("ESC")
            check(f"{label} {i + 1}: clicks over the model afterwards, Blender still runs", True)
            return 0.4
        for fn in (s_pick, s_wait, s_hover, s_undo, s_after_undo, s_redo, s_after_redo, s_after_click):
            fn.__name__ = f"{fn.__name__}_{short}_{i + 1}"
            out.append(fn)
    return out


def _keys_state():
    """What a check with a timer takes off and puts back: the built animation and the number of keyed objects."""
    sc = bpy.context.scene
    acts = sorted((o.name, o.animation_data.action.name) for o in sc.objects
                  if o.animation_data is not None and o.animation_data.action is not None)
    return (bool(sc.fresing.anim_baked), len(acts))


def _dangling():
    """0670's C5 symptom: a part's material slot pointing at a material that is not in the file any more."""
    live = {m.as_pointer() for m in bpy.data.materials}
    return [o.name for o in bpy.context.scene.objects for sl in getattr(o, "material_slots", ())
            if sl.material is not None and sl.material.as_pointer() not in live]


def timer_case(label, idname, times=3):
    """A check that plays in the view: Ctrl+Z while it plays, then (0670's C5) the whole check, Ctrl+Z, Ctrl+Shift+Z."""
    out = []
    short = idname.split(".")[1]
    for i in range(times):
        def s_go(i=i):
            change(i)
            STATE["mark"], STATE["keys"] = mark(), _keys_state()
            STATE["started"] = op(idname)
            return 0.5

        def s_undo(i=i):
            check(f"{label} {i + 1}: the check plays", STATE["started"] == {"RUNNING_MODAL"}, STATE["started"])
            key("Z", ctrl=True)
            return 1.0

        def s_after(i=i):
            mouse(), mouse(20, 20)
            got = (fresing_modal(), mark(), _keys_state(), _dangling())
            check(f"{label} {i + 1}: Ctrl+Z while it plays ends it; the project as before the check",
                  got[0] == [] and got[1] == STATE["mark"] and got[2] == STATE["keys"] and not got[3], got)
            return 0.3
        for fn in (s_go, s_undo, s_after):
            fn.__name__ = f"{fn.__name__}_{short}_{i + 1}"
            out.append(fn)

    def s_whole():
        change(9)
        STATE["mark"], STATE["keys"] = mark(), _keys_state()
        STATE["started"] = op(idname)
        STATE["t0"] = time.time()
        return 0.5

    def s_whole_wait():
        if fresing_modal() and time.time() - STATE["t0"] < 60:   # until it ends by itself
            mouse(int(time.time() * 10) % 5)
            return "again"
        return 0.5

    def s_whole_undo():
        check(f"{label}: the whole check ends by itself", fresing_modal() == [], fresing_modal())
        key("Z", ctrl=True)
        return 1.0

    def s_whole_redo():
        got = (mark(), _keys_state(), _dangling())
        check(f"{label}: Ctrl+Z after the check takes the check back (keys as before, no slot left dangling)",
              got[0] == STATE["mark"] and got[1] == STATE["keys"] and not got[2], got)
        key("Z", ctrl=True, shift=True)
        return 1.0

    def s_whole_after():
        mouse(), mouse(10, -10)
        got = (_keys_state(), _dangling())
        check(f"{label}: Ctrl+Shift+Z brings the check's result back, Blender still runs",
              got[0] == STATE["keys"] and not got[1], got)
        return 0.3
    for fn in (s_whole, s_whole_wait, s_whole_undo, s_whole_redo, s_whole_after):
        fn.__name__ = f"{fn.__name__}_{short}"
        out.append(fn)
    return out


def run(sets, cases, out_folder):
    """Build ``sets`` in the app, then each case (key, set, steps-maker, open kw) on its set's project."""
    want = only()

    def s_start():
        key("ESC")                                          # closes the splash screen
        return 1.0

    def s_build():
        log("extension", pkg())
        tour = mod("blender.tour")
        needed = tuple(s for s in sets if any(c[1] == s and (not want or c[0] in want) for c in cases))
        t0 = time.time()
        res = tour.build_all(os.path.join(out_folder, "Tour é"), only=needed)
        STATE["files"] = res["files"]
        log("built", res["seconds"], "errors", res["errors"], f"{time.time() - t0:.0f} s")
        check("the test projects are made", set(res["files"]) == set(needed), res["errors"])
        return 1.0
    STEPS.extend([s_start, s_build])
    opened = None
    for k, set_id, make, open_kw in cases:
        if want and k not in want:
            continue
        if set_id != opened:
            STEPS.extend(open_project(set_id, **open_kw))
            opened = set_id
        STEPS.extend(make())

    def s_finish():
        failed = [r for r in RESULTS if not r[1]]
        log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
        _IO["log"].close()
        bpy.ops.wm.quit_blender()
        return None
    STEPS.append(s_finish)
    n = [0]

    def driver():
        if n[0] >= len(STEPS):
            return None
        fn = STEPS[n[0]]
        try:
            r = fn()
        except Exception:
            log("ERROR in", fn.__name__, traceback.format_exc())
            check(fn.__name__, False, "exception")
            r = 0.5
        if r == "again":                                    # the same step once more (a wait)
            return 0.5
        n[0] += 1
        return r
    bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
