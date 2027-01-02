"""Keep open (task 0927): place one thing after another without opening the window again. One tick for every window and list things are
placed from, remembered per user (``PREFS``); off = as before.

**How it works.** A placing tool stays what it was: a modal of the main window that ends with its click and has its one undo step. With the
tick on it is started again right after that, so each thing is one step and nothing of the old tool is left to go stale. A modal hears only
its own window, so the window with the pictures stays usable beside it.

A placing tool (``TOOLS``: its id -> the window it is picked in) calls
  * ``begin(op, context, **kw)`` when it starts; ``carry()`` = what the one before it left (its typed size, its turn);
  * ``over(op)`` first in ``modal``: another thing was picked, end without a word (``ended``, CANCELLED);
  * ``ended(op, context)`` wherever it ends;
  * ``placed(context, carry)`` after a thing was put down;
  * ``stopped(context)`` on Esc or a right-click;
  * ``undone(op, event, asked)`` when ``hover.undo_asked`` said something: Ctrl+Z took the last one back, the placing goes on.
A window's button calls ``start(idname, **kw)``: at once when the tick is on, else its own way (the window closes first).

**Beside many objects** (more than ``BIG``) Blender puts its whole order of work together again for every object that comes: 1.8 s of the
2 - 4 s a click took beside 25,000 (task 0927's report). So there the click only notes the thing (``later``): it is drawn where it will
stand, the next one hangs on the mouse at once, and it is written – one undo step each, in their order – when the mouse has rested
(``REST``), one at a time, or all of them when the placing ends, the mouse leaves the view or ``MOST`` wait. Ctrl+Z first takes back what
only waits. Only plain numbers and names wait, never a datablock."""
from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty

ASSETS = "assets"
VEHICLES = "fresing.veh_page"
TOOLS = {"fresing.veh_place": VEHICLES, "fresing.part_add": ASSETS, "fresing.prop_put": ASSETS,
         "fresing.person_add": "", "fresing.screen_ready_add": "", "fresing.decal_add": ""}
LAST_ESC = 8.0                            # s in which a second Esc closes the window
BIG = [3000]                              # objects in the file: more than that = things are noted first, written when the mouse rests
REST = 1.0                                # s without a mouse move
MOST = 12                                 # things that wait at most
WORDS = "Keep open: the next one follows · Ctrl+Z takes the last one back · Esc stops"
ESC_WORDS = "Esc once more closes the window"

#   token: the tool that runs now (a number on it) · run: {"idname", "kw", "n"} · next: what the timer starts · carry: for the next one
S: dict = {"token": 0, "run": None, "next": None, "carry": None, "esc": None, "last": None, "tries": 0, "since": 0.0,
           "took": 0.0, "moved": 0.0, "xy": None}


Q: list = []                              # what waits: {"label", "write": fn(context), "draw": fn(), "at": (x, y), "r": m}
_DRAW: list = []
_ASIDE: dict = {}                         # a window's key -> where ``_aside`` put it


def pref() -> bool:
    from . import prefs
    p = prefs.get()
    return bool(getattr(p, "keep_placing", False)) if p is not None else False


def on() -> bool:
    """The tick is on, and it counts here (the Client view places nothing: as before)."""
    from . import lock
    return pref() and not lock.ON[0]


def tick(layout) -> None:
    """The tick, the same in every window."""
    from . import ui_keep_open
    ui_keep_open.tick(layout)


def words(text: str) -> str:
    """A tool's line in the bar at the bottom."""
    return f"{text} · {WORDS}" if on() else f"{text} · Esc stops"


# ---- the windows ------------------------------------------------------------------------------------------------------------

def windows(which: str) -> list:
    """The open windows a tool is picked in."""
    if which == ASSETS:
        from . import ops_material_picker
        return ops_material_picker.materials_windows()
    if which:
        from . import form_window
        return form_window.windows(which)
    return []


def close(which: str) -> None:
    if which == ASSETS:
        bpy.ops.fresing.materials_close()
    elif which:
        from . import form_window
        form_window.close(which, done=True)


def beside(win: tuple, view: tuple, least: int) -> tuple:
    """Where a window (left, top, right, bottom) goes so that the view (the same, on the screen) can be clicked: it stays when half of
    the view's width is free on one side of it; else to the view's right edge, and narrower (never under ``least``) when it must."""
    l, t, r, b = win
    vl, vt, vr, vb = view
    if r <= vl or l >= vr or b <= vt or t >= vb or max(l - vl, vr - r) >= (vr - vl) / 2:
        return win
    w = min(r - l, max(least, (vr - vl) // 2))
    return vr - w, t, vr, b


def _aside(which: str) -> None:
    """Windows: the window beside the place where the user clicks. (Elsewhere a program cannot move its window.)"""
    from .. import winplace
    if not winplace.available():
        return
    from . import ops_setup
    main, area, region = ops_setup.main_view()
    scale = bpy.context.preferences.system.ui_scale or 1.0
    m = winplace.rect(main, winplace.MAIN) if region is not None else None
    if m is None:
        return
    # the view's sides counted from the main window's outer ones: the frame is a few pixels, the title bar does not matter here
    view = (m[0] + region.x, m[1], m[0] + region.x + region.width, m[3])
    for win in windows(which):
        key = _key(win)
        r = winplace.rect(win, key)
        to = beside(r, view, int(620 * scale)) if r is not None else None
        if to is not None and to != tuple(r) and winplace.place(win, to, key):
            _ASIDE[key] = winplace.rect(win, key)


def put_aside(key: str) -> bool:
    """The window stands where ``_aside`` put it, not where the user did: that place and size are not kept for the next time."""
    from .. import winplace
    if key not in _ASIDE:
        return False
    return any(winplace.rect(w, key) == _ASIDE[key] for which in {*TOOLS.values()} for w in windows(which) if _key(w) == key)


def _key(win) -> str:
    from . import ops_make
    return ops_make.place_key(win)


def name_of(op) -> str:
    """``fresing.x`` of a running tool (Blender gives an operator's own ``bl_idname`` as FRESING_OT_x)."""
    return op.bl_idname.replace("FRESING_OT_", "fresing.")


# ---- a tool's life ------------------------------------------------------------------------------------------------------------

def begin(op, context, **kw) -> None:
    again = S["next"] is not None and S["next"]["idname"] == name_of(op)
    n = S["next"]["n"] if again else 0
    S["token"] += 1
    op._keep = S["token"]
    S.update(run={"idname": name_of(op), "kw": kw, "n": n}, next=None, esc=None)
    if not again:
        S["carry"] = None
    S["took"] = time.perf_counter() - S["since"]
    op._keep_timer = context.window_manager.event_timer_add(.1, window=context.window) if on() else None


def carry() -> dict:
    return S["carry"] or {}


def over(op) -> bool:
    """Something else was picked: this tool ends at its next event."""
    return getattr(op, "_keep", 0) != S["token"]


def running() -> str:
    """The tool that hangs on the mouse now ("" = none)."""
    return S["run"]["idname"] if S["run"] is not None else ""


def ended(op, context) -> None:
    t, op._keep_timer = getattr(op, "_keep_timer", None), None
    if t is not None:
        context.window_manager.event_timer_remove(t)
    if not over(op):
        S["token"] += 1
        S["run"] = None


def _later(idname: str, kw: dict, n: int, wait: float = 0.0) -> None:
    S["next"] = {"idname": idname, "kw": kw, "n": n}
    S["since"] = time.perf_counter()
    if not bpy.app.background and not bpy.app.timers.is_registered(_go):
        bpy.app.timers.register(_go, first_interval=wait)


def placed(context, idname: str, carry: dict | None = None, **kw) -> None:
    """A thing was put down (its tool has ended): the same again."""
    if not on():
        return
    run = S["last"] if S["last"] is not None and S["last"]["idname"] == idname else {"n": 0}
    S["carry"] = carry
    _later(idname, kw, run["n"] + 1)


def put(op, context, carry: dict | None = None) -> None:
    """``ended`` + ``placed`` for a tool that has just put its thing down."""
    run = S["run"]
    ended(op, context)
    if run is not None:
        S["last"] = run
        placed(context, run["idname"], carry, **run["kw"])


def waits(op, context) -> None:
    """``ended`` for a tool whose thing is still being made: ``placed`` follows when it stands there."""
    S["last"] = S["run"]
    ended(op, context)


def stopped(op, context) -> None:
    """Esc or a right-click: nothing hangs on the mouse; a second Esc closes the window."""
    was, run = on(), S["run"]
    ended(op, context)
    which = TOOLS.get(name_of(op), "")
    if was and run is not None and windows(which):
        S["esc"] = {"window": which, "until": time.monotonic() + LAST_ESC}
        _status(ESC_WORDS)
        if not bpy.app.timers.is_registered(_forget_esc):
            bpy.app.timers.register(_forget_esc, first_interval=LAST_ESC + .1)


def undone(op, context, event, asked: str) -> None:
    """Ctrl+Z (or Ctrl+Shift+Z) while it hangs on the mouse: ends the tool; it comes back when there is still one of this row."""
    if asked == "key":
        flush()
    run = S["run"]
    keep = {"carry": S["carry"]}
    ended(op, context)
    if not on() or run is None or not run["n"]:
        return
    redo = asked == "key" and (event.type == "Y" or event.shift)
    S["carry"] = getattr(op, "_keep_carry", lambda: keep["carry"])()
    _later(run["idname"], run["kw"], run["n"] + (1 if redo else -1), .05)


def start(idname: str, **kw) -> bool:
    """A window's picture or button: its thing on the mouse now, in place of what hangs there. False = the tick is off (the caller's own way)."""
    if not on():
        return False
    n = S["run"]["n"] if S["run"] is not None else 0                      # still the same row: Ctrl+Z goes on through what stands there
    S["token"] += 1                                                      # what hangs there ends at its next event
    S.update(run=None, carry=None, esc=None)
    _aside(TOOLS.get(idname, ""))
    _later(idname, kw, n, .02)
    S["tries"] = 0
    return True


def _busy(win) -> bool:
    """A placing tool that was told to end is still there."""
    names = {i.replace("fresing.", "FRESING_OT_") for i in TOOLS}
    return any(o.bl_idname in names for o in win.modal_operators)


def _go():
    from . import editors, ops_setup
    a = S["next"]
    if a is None:
        return None
    if editors.busy() or ops_setup.busy():
        return .05
    win, area, region = ops_setup.main_view()
    if region is None:
        S["next"] = None
        return None
    if _busy(win):
        S["tries"] += 1
        if S["tries"] < 100:
            return .03
        S["next"] = None
        return None
    S["tries"] = 0
    try:
        with bpy.context.temp_override(window=win, area=area, region=region):
            getattr(bpy.ops.fresing, a["idname"].partition(".")[2])("INVOKE_DEFAULT", **a["kw"])
    except RuntimeError as exc:
        print("Fresing Render (keep open):", exc)
    if S["next"] is a:                                                   # it did not start: nothing waits for later
        S["next"] = None
    return None


# ---- beside many objects: noted now, written when the mouse rests ----------------------------------------------------------------

def slow() -> bool:
    return on() and not bpy.app.background and len(bpy.data.objects) > BIG[0]


def moved(event) -> None:
    """The mouse's own move over the view (a tool's ``modal`` says it)."""
    xy = event.mouse_x, event.mouse_y
    if xy != S["xy"]:
        S["xy"], S["moved"] = xy, time.monotonic()


def later(context, label: str, write, draw, at, r: float) -> None:
    """Note a thing that was clicked. ``write(context)`` puts it into the project, ``draw()`` draws it meanwhile (in the 3D view, world
    places); ``at``, ``r``: the round it takes on the ground."""
    Q.append({"label": label, "write": write, "draw": draw, "at": tuple(at[:2]), "r": r, "scene": context.scene.name})
    S["moved"] = time.monotonic()
    if S["run"] is not None:
        S["run"]["n"] += 1
    if not _DRAW:
        _DRAW.append(bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW"))
    if len(Q) > MOST:
        flush()
    elif not bpy.app.timers.is_registered(_drain):
        bpy.app.timers.register(_drain, first_interval=.1)


def near(at) -> bool:
    """Something that only waits stands here: write it before a thing is put on it."""
    return any((q["at"][0] - at[0]) ** 2 + (q["at"][1] - at[1]) ** 2 < q["r"] ** 2 for q in Q)


def take_back() -> bool:
    """Ctrl+Z: the last one that only waits goes. False = none waits."""
    if not Q:
        return False
    Q.pop()
    if S["run"] is not None:
        S["run"]["n"] = max(0, S["run"]["n"] - 1)
    _draw_off()
    return True


def _write() -> None:
    from . import ops_setup
    from .ops_panels import undo_step
    q = Q.pop(0)
    win, area, region = ops_setup.main_view()
    if region is None or win.scene.name != q["scene"]:
        return
    win.cursor_set("WAIT")
    with bpy.context.temp_override(window=win, area=area, region=region):
        try:
            q["write"](bpy.context)
        except Exception as exc:  # noqa: BLE001 - the others still go in
            import traceback
            traceback.print_exc()
            _status(f"{q['label']}: one could not be put there: {exc}")
        undo_step(q["label"])                                            # (also after a failure: Blender's last step is what is there)
    win.cursor_set("DEFAULT")


def flush() -> None:
    """Everything that waits is written now."""
    if not Q:
        return
    while Q:
        _write()
    _draw_off()


def _drain():
    if not Q:
        _draw_off()
        return None
    if not running() and S["next"] is None:                              # the placing is over: all of them, before anything else happens
        flush()
        return None
    if time.monotonic() - S["moved"] >= REST:
        _write()
        _draw_off()
    return .1


def _draw_off() -> None:
    while _DRAW and not Q:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_DRAW.pop(), "WINDOW")
        except ValueError:
            pass


def _draw() -> None:
    for q in list(Q):
        try:
            q["draw"]()
        except Exception as exc:  # noqa: BLE001 - a drawing never breaks the view
            from . import drive_view
            drive_view._once("a thing that waits could not be drawn", exc)


# ---- the tour and the PC check ------------------------------------------------------------------------------------------------

def test_row(scene, count: int = 10, at=(0.0, 0.0)) -> list:
    """``count`` pallets, each where a click would put it (``asset_use.use`` with a place). Returns (name, place wanted)."""
    from mathutils import Matrix
    from . import asset_use, ops_asset_picker
    item = ops_asset_picker.find_item("fresing:prop:PALLET")
    out = []
    for i in range(count):
        p = at[0] + 1.8 * (i % 5), at[1] + 2.4 * (i // 5), .01 * i
        asset_use.use(bpy.context, item, Matrix.Translation(p))
        out.append((bpy.context.view_layer.objects.active.name, p))
    bpy.context.view_layer.update()
    return out


def test_check(scene) -> str:
    """Ten one after another stand where they were put, and every tool that is started again is there. Leaves nothing behind."""
    from mathutils import Vector
    row = test_row(scene, at=(-40.0, -40.0))
    try:
        off = max((bpy.data.objects[n].matrix_world.translation - Vector(p)).length for n, p in row)
        if off > .001 or len({n for n, _p in row}) != len(row):
            raise ValueError(f"{len(row)} pallets one after another: one stands {off * 1000:.0f} mm beside its place")
        if {i for i in TOOLS if not hasattr(bpy.types, i.replace("fresing.", "FRESING_OT_"))}:
            raise ValueError("a tool that Keep open starts again is not there")
    finally:
        for n, _p in row:
            bpy.data.objects.remove(bpy.data.objects[n])
    return f"{len(row)} one after another, each at its place; {len(TOOLS)} tools keep going"


# ---- the second Esc -----------------------------------------------------------------------------------------------------------

def _status(text) -> None:
    from . import ops_setup
    win = ops_setup.main_view()[0]
    try:
        win.workspace.status_text_set(text)
    except (AttributeError, ReferenceError):
        pass


def _forget_esc():
    e = S["esc"]
    if e is None:
        return None
    left = e["until"] - time.monotonic()
    if left > 0:
        return left + .05
    S["esc"] = None
    _status(None)
    return None


class FRESING_OT_keep_close(bpy.types.Operator):
    """Closes the window things were placed from: Esc, right after the Esc that ended the placing"""
    bl_idname = "fresing.keep_close"
    bl_label = "Close the window"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        e, area = S["esc"], getattr(context, "area", None)
        return e is not None and area is not None and area.type == "VIEW_3D" and time.monotonic() < e["until"] and bool(windows(e["window"]))

    def execute(self, context):
        e, S["esc"] = S["esc"], None
        _status(None)
        close(e["window"])
        return {"FINISHED"}


PREFS = {
    "keep_placing": BoolProperty(
        name="Keep open", default=False,
        description="Place many without opening this window again: after a click the same thing hangs on the mouse once more, and the window "
                    "stays. Another picture in it changes what hangs there. Ctrl+Z takes the last one back, Esc stops, a second Esc closes "
                    "the window. The same tick in every window you place things from, remembered for you"),
}
CLASSES = (FRESING_OT_keep_close,)
_KEYMAPS: list = []


def _on_load(_dummy=None):
    Q.clear()
    _draw_off()
    S.update(token=S["token"] + 1, run=None, next=None, carry=None, esc=None, last=None)


def _off() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


def register() -> None:
    _off()
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(bpy.app.handlers.persistent(_on_load))
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is not None:                                                   # in "Frames", as ``part_show.add_keys``: Blender's own Esc sits there
        km = kc.keymaps.new(name="Frames", space_type="EMPTY")
        _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_keep_close.bl_idname, "ESC", "PRESS", head=True)))


def unregister() -> None:
    _off()
    _on_load()
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    for fn in (_go, _forget_esc, _drain):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
