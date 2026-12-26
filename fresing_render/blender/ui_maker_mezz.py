"""The Workshop tab's steps **7 Mezzanines** and **8 Floor markings** and the saw-tooth / roof-steel rows of 3 Rooms
(task 0624b; the core is 0624a's ``core/workshop_mezz.py``, ``workshop_marks.py``, ``workshop_steel.py``, the view tools
0624c's ``ops_maker_mezz.py``).

A mezzanine is picked as ``maker.pick = "mezzanine m1"``, a marking as ``"marking mk1"`` (the view tools of 0624c set
the same). The picked item's fields on ``FRMaker`` (``mezz_*``, ``stair_*``, ``mark_*``; get / set in ``props.py``,
never ``update=``) read the workshop's one stored text and write it through 0624a's change calls
(``maker_workshop.set_mezzanine`` / ``set_stair`` / ``set_marking``) – one workshop change, so one undo step, each.
A value the change call refuses is not stored: its sentence shows on the picked item's line (always drawn – the panel
stays still) until the next change. Which stair of the picked mezzanine the stair rows show is kept here (``_S``), not
in the project.

**Roof steel in a new workshop** (the owner's Q2, 14 Dec 2026): ``new_steel`` gives every room of a NEW workshop
(the Simple page's Make, Draw walls' first rooms, Walls from layer that replaces) rafters under a sloped roof and trusses
under a flat roof wider than 15 m (``workshop_steel.default_steel``); a workshop that exists keeps its look.

Everything read at a redraw is kept per stored text (``_placed``) – nothing walks the scene.
"""

from __future__ import annotations

import math

import bpy

from ..core import units
from ..core import workshop as W
from ..core import workshop_marks as MK
from ..core import workshop_mezz as MZ
from . import maker_workshop as MW
from . import ui

PICKS = ("mezzanine", "marking")
KIND_WORDS = {"line": "Line", "walkway": "Walkway", "zone": "Zone", "hatch": "Hatched area"}
EDGE_WORDS = {"front": "front", "right": "right", "back": "back", "left": "left"}
RUN_WORDS = {"out": "straight out", "left": "along, to the left", "right": "along, to the right"}

_S: dict = {"pick": None, "stair": 0, "room": "", "side": "back"}
SAID: dict = {"line": "", "what": ""}  # a refusal of the last change: the picked item's line shows it until the next
_KEPT: dict = {"text": None, "placed": {}}


# ------------------------------------------------------------------------------------------------------- helpers

def _len(v) -> str:
    return units.show(float(v), "distance")


def _ws(scene):
    try:
        return MW.get(scene)
    except Exception:  # noqa: BLE001 – a redraw never stops
        return None


def forget() -> None:
    _S.update(pick=None, stair=0, room="", side="back")
    SAID.update(line="", what="")
    _KEPT.update(text=None, placed={})


def picked(scene, kind: str):
    """(id, the stored dict) of the picked mezzanine / marking, or None."""
    k, _, ident = MW.state(scene).pick.partition(" ")
    if k != kind:
        return None
    ws = _ws(scene)
    if ws is None:
        return None
    d = (MZ.entry if kind == "mezzanine" else MK.entry)(ws, ident)
    return (ident, d) if d is not None else None


def stair_index(scene) -> int:
    """The stair the page shows of the picked mezzanine (the first after a new pick; kept in range)."""
    pick = MW.state(scene).pick
    if pick != _S["pick"]:
        _S.update(pick=pick, stair=0)
    got = picked(scene, "mezzanine")
    n = len(got[1].get("stairs", [])) if got and isinstance(got[1].get("stairs"), list) else 0
    if _S["stair"] >= n:
        _S["stair"] = max(n - 1, 0)
    return _S["stair"]


def stair(scene):
    """(mezzanine id, stair number, the stair's dict) of the stair the page shows, or None."""
    got = picked(scene, "mezzanine")
    if got is None:
        return None
    stairs = got[1].get("stairs", [])
    k = stair_index(scene)
    if not isinstance(stairs, list) or not 0 <= k < len(stairs) or not isinstance(stairs[k], dict):
        return None
    return got[0], k, stairs[k]


def _placed(scene, mid: str):
    """``workshop_mezz._Placed`` of a mezzanine (its frame, the room it stands in), kept per stored text."""
    text = MW.state(scene).workshop
    if _KEPT["text"] != text:
        _KEPT.update(text=text, placed={})
    if mid not in _KEPT["placed"]:
        got = None
        ws = _ws(scene)
        d = MZ.entry(ws, mid) if ws is not None else None
        if d is not None:
            try:
                got = MZ._Placed(W._Topo(ws), MZ.Mezz(d))
            except Exception:  # noqa: BLE001 – a redraw never stops; ``check`` says it in words
                got = None
        _KEPT["placed"][mid] = got
    return _KEPT["placed"][mid]


def turn_shown(scene) -> float:
    """The picked mezzanine's turn in degrees – its own, or the room's long side it follows (``turn`` None)."""
    got = picked(scene, "mezzanine")
    if got is None:
        return 0.0
    t = got[1].get("turn")
    if W._is_num(t):
        return float(t)
    P = _placed(scene, got[0])
    if P is None:
        return 0.0
    return round(math.degrees(math.atan2(P.u[1], P.u[0])), 4)


def said(what: str, exc) -> None:
    SAID.update(line=str(exc), what=what)


def _changed(what: str) -> None:
    if SAID["what"] == what or not SAID["what"]:
        SAID.update(line="", what="")
    _redraw()


def _redraw() -> None:
    try:
        from . import maker_window
        maker_window.redraw()
    except Exception:  # noqa: BLE001 – a change never fails over a redraw
        pass


# ------------------------------------------------------------------------------------------- the fields' setters

def value(scene, what_: str, key: str, default):
    got = picked(scene, what_)
    if got is None:
        return default
    v = got[1].get(key, default)
    return default if v is None else v


def set_value(scene, what_: str, **settings) -> bool:
    """A picked mezzanine's / marking's settings through 0624a's change call; a refusal is said on its line."""
    if MW.locked(scene):
        return False
    got = picked(scene, what_)
    if got is None:
        return False
    what = f"{what_} {got[0]}"
    try:
        (MW.set_mezzanine if what_ == "mezzanine" else MW.set_marking)(scene, got[0], **settings)
    except W.WorkshopError as exc:
        said(what, exc)
        _redraw()
        return False
    SAID.update(line="", what="")
    _redraw()
    return True


def stair_value(scene, key: str, default):
    got = stair(scene)
    if got is None:
        return default
    v = got[2].get(key, default)
    return default if v is None else v


def set_stair(scene, **settings) -> bool:
    if MW.locked(scene):
        return False
    got = stair(scene)
    if got is None:
        return False
    mid, k, _d = got
    try:
        MW.set_stair(scene, mid, k, **settings)
    except W.WorkshopError as exc:
        said(f"mezzanine {mid}", exc)
        _redraw()
        return False
    SAID.update(line="", what="")
    _redraw()
    return True


def rooms(scene) -> list:
    ws = _ws(scene)
    return list(ws.rooms) if ws is not None else []


def add_room(scene) -> str:
    """The room "Add along a wall" puts the next mezzanine in: the one chosen, else the picked room, else the first."""
    ids = [r.id for r in rooms(scene)]
    if _S["room"] in ids:
        return _S["room"]
    k, _, ident = MW.state(scene).pick.partition(" ")
    if k == "room" and ident in ids:
        return ident
    return ids[0] if ids else ""


def set_add_room(rid: str) -> None:
    _S["room"] = rid


# ------------------------------------------------------------------------------------------- roof steel: new rooms

def new_steel(ws: W.Workshop, rooms_before=()) -> W.Workshop:
    """The owner's Q2: every room of ``ws`` not in ``rooms_before`` (ids) that has no roof steel gets its start steel
    (``workshop_steel.default_steel``). Returns ``ws`` (changed in place)."""
    from ..core import workshop_steel as ST
    keep = set(rooms_before)
    for r in ws.rooms:
        if r.id in keep or r.steel != "none":
            continue
        try:
            r.steel = ST.default_steel(ws, r.id)
        except Exception:  # noqa: BLE001 – a room the topology cannot read keeps none (``check`` says why)
            pass
    return ws


# ------------------------------------------------------------------------------------------------ words for rows

def mezz_words(d: dict) -> str:
    return f"Mezzanine {d.get('id', '')}"


def mezz_state(d: dict) -> str:
    m = MZ.Mezz(d)
    n = len(m.stairs)
    from ..core.words import plural
    return f"{_len(m.length)} × {_len(m.depth)} · deck {_len(m.deck)} · " + (plural(n, "stair") if n else "no stair")


def stair_words(st: dict, k: int) -> str:
    edge = EDGE_WORDS.get(st.get("edge"), st.get("edge"))
    return f"Stair {k + 1} – {edge} edge"


def mark_words(d: dict) -> str:
    return f"{KIND_WORDS.get(d.get('kind'), 'Marking')} {d.get('id', '')}"


def mark_state(d: dict) -> str:
    m = MK.Mark(d)
    if not m.ok:
        return "not drawn"
    if m.closed:
        xs = [p[0] for p in m.points]
        ys = [p[1] for p in m.points]
        return f"{_len(max(xs) - min(xs))} × {_len(max(ys) - min(ys))}"
    run = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(m.points, m.points[1:]))
    return f"{_len(run)} long"


def problems_of(scene, kind: str, ident: str) -> list:
    """The workshop's problems about one mezzanine / marking (from ``maker_workshop.checked``, kept per text)."""
    return [p for p in MW.checked(scene) if tuple(p.where) == (kind, ident)]


def item_line(scene, kind: str, ident: str) -> tuple:
    """(text, stops, icon) of the picked item's line – always drawn: a refusal just made, its first problem (and how
    many more), or that it fits."""
    if SAID["line"] and SAID["what"] == f"{kind} {ident}":
        return SAID["line"], True, "ERROR"
    found = problems_of(scene, kind, ident)
    if not found:
        return ("Fits." if kind == "mezzanine" else "On the floor."), False, "CHECKMARK"
    found.sort(key=lambda p: not p.stops)
    text = found[0].sentence(MW._show) + (f" (and {len(found) - 1} more)" if len(found) > 1 else "")
    return text, found[0].stops, "ERROR" if found[0].stops else "INFO"


# ----------------------------------------------------------------------------------------------------- drawing

def _pick_row(col, what: str, text: str, state: str, picked_: bool, icon: str, bad: bool = False) -> None:
    row = col.row(align=True)
    op = row.operator("fresing.ws_show", text=text, icon=icon, depress=picked_)
    op.what = what
    sub = row.row(align=True)
    sub.alignment = "RIGHT"
    sub.active = bad
    sub.alert = bad
    sub.label(text=state, icon="ERROR" if bad else "NONE")


def _line(col, scene, kind: str, ident: str) -> None:
    text, stops, icon = item_line(scene, kind, ident)
    r = col.row()
    r.alert = stops
    r.label(text=text, icon=icon)


def tools_row(col) -> None:
    """0624c's one row of view tools (Draw mezzanine · Add stair · Draw marking ▾), or greyed buttons until it is in."""
    try:
        from . import ops_maker_mezz
    except ImportError:
        ops_maker_mezz = None
    if ops_maker_mezz is not None and hasattr(ops_maker_mezz, "draw_row"):
        ops_maker_mezz.draw_row(col)
        return
    from . import ui_maker_workshop as P
    row = col.row(align=True)
    for key in ("mezz_draw", "stair_draw", "mark_draw"):
        P.button(row, key)


def draw_mezzanines(col, context, scene, ws) -> None:
    """Step 7 Mezzanines: the view tools, Add along a wall (room, side), a row per mezzanine, the picked one's
    settings, its stairs and its line."""
    mk = scene.fresing.maker
    if ws is None or not ws.rooms:
        ui.hint(col, context, "A mezzanine stands in a room: draw the walls first (2 Walls).")
        return
    tools_row(col)
    row = col.row(align=True)
    sp = row.split(factor=0.45, align=True)
    sub = sp.row(align=True)
    sub.scale_y = ui.MEDIUM
    sub.operator("fresing.ws_mezz_add", text="Add along a wall", icon="ADD")
    rest = sp.row(align=True)
    rest.scale_y = ui.MEDIUM
    rest.prop(mk, "mezz_add_room", text="")
    rest.prop(mk, "mezz_add_side", text="")
    got = picked(scene, "mezzanine")
    mid = got[0] if got else ""
    raw = ws.mezzanines if isinstance(ws.mezzanines, list) else []
    if raw:
        ui.gap(col, size=0.5)
        lst = col.column(align=True)
        for d in raw:
            if not isinstance(d, dict) or not isinstance(d.get("id"), str):
                continue
            bad = any(p.stops for p in problems_of(scene, "mezzanine", d["id"]))
            _pick_row(lst, f"mezzanine {d['id']}", mezz_words(d), mezz_state(d), d["id"] == mid, "MOD_BUILD", bad)
    ui.gap(col)
    if got is None:
        if SAID["line"] and SAID["what"] == "add":
            r = col.row()
            r.alert = True
            r.label(text=SAID["line"], icon="ERROR")
        else:
            ui.hint(col, context, "Pick a mezzanine above, or click one in the view, to change it." if raw else
                    "Add along a wall puts a mezzanine with a stair against the room's wall, as high as the roof "
                    "leaves room for. Or draw one in the view.")
        return
    _title(col, f"Mezzanine {mid}", "picked")
    s = ui.split_props(col)
    s.prop(mk, "mezz_length")
    s.prop(mk, "mezz_depth")
    s.prop(mk, "mezz_deck")
    row = s.row(align=True)
    field = row.row(align=True)
    field.active = not mk.mezz_turn_auto
    field.prop(mk, "mezz_turn")
    row.prop(mk, "mezz_turn_auto", text="", icon="LINKED" if mk.mezz_turn_auto else "UNLINKED")
    s.prop(mk, "mezz_x")
    s.prop(mk, "mezz_y")
    s.row(align=True).prop(mk, "mezz_rails", expand=True)
    ui.gap(col, size=0.5)
    stairs = got[1].get("stairs", []) if isinstance(got[1].get("stairs"), list) else []
    k = stair_index(scene)
    _title(col, "Stairs", str(len(stairs)) if stairs else "none")
    lst = col.column(align=True)
    for i, st in enumerate(stairs):
        if not isinstance(st, dict):
            continue
        row = lst.row(align=True)
        op = row.operator("fresing.ws_stair_show", text=stair_words(st, i), icon="SORT_ASC", depress=i == k)
        op.index = i
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        sub.active = False
        sub.label(text=f"{_len(st.get('width', 1.0))} wide, {RUN_WORDS.get(st.get('run'), '')}")
    s = ui.split_props(col)
    s.enabled = bool(stairs)                       # drawn greyed with no stair: the page stays still
    s.row(align=True).prop(mk, "stair_edge", expand=True)
    s.prop(mk, "stair_at")
    s.prop(mk, "stair_width")
    s.row(align=True).prop(mk, "stair_run", expand=True)
    row = col.row(align=True)
    row.operator("fresing.ws_stair_add", text="Add stair", icon="ADD")
    sub = row.row(align=True)
    sub.enabled = bool(stairs)
    sub.operator("fresing.ws_stair_remove", text="Remove stair", icon="X")
    ui.gap(col, size=0.5)
    col.operator("fresing.ws_mezz_remove", text="Remove the mezzanine", icon="TRASH")
    _line(col, scene, "mezzanine", mid)


def draw_markings(col, context, scene, ws) -> None:
    """Step 8 Floor markings: a row per marking, the picked one's kind, widths and colour, Remove, its line."""
    mk = scene.fresing.maker
    if ws is None or not ws.rooms:
        ui.hint(col, context, "Markings lie on a room's floor: draw the walls first (2 Walls).")
        return
    raw = ws.markings if isinstance(ws.markings, list) else []
    got = picked(scene, "marking")
    kid = got[0] if got else ""
    if not raw:
        ui.hint(col, context, "Draw marking (in 7 Mezzanines, beside Draw mezzanine) draws a walkway, a line, a zone "
                              "or a hatched area with clicks on the floor in the view. They are listed here.")
        return
    lst = col.column(align=True)
    for d in raw:
        if not isinstance(d, dict) or not isinstance(d.get("id"), str):
            continue
        bad = any(p.stops for p in problems_of(scene, "marking", d["id"]))
        _pick_row(lst, f"marking {d['id']}", mark_words(d), mark_state(d), d["id"] == kid, "STROKE", bad)
    ui.gap(col)
    if got is None:
        ui.hint(col, context, "Pick a marking above, or click one in the view, to change it.")
        return
    _title(col, mark_words(got[1]), "picked")
    s = ui.split_props(col)
    s.prop(mk, "mark_kind")
    walk = s.row(align=True)
    walk.active = got[1].get("kind") == "walkway"
    walk.prop(mk, "mark_width")
    s.prop(mk, "mark_line")
    s.row(align=True).prop(mk, "mark_look", expand=True)
    col.operator("fresing.ws_mark_remove", text="Remove the marking", icon="TRASH")
    _line(col, scene, "marking", kid)


def draw_room_rows(s, mk, item) -> None:
    """3 Rooms: the saw-tooth's rows (greyed for another roof – the page stays still) and the roof steel."""
    saw = item.roof == "sawtooth"
    sub = s.column(align=True)
    sub.active = saw
    sub.prop(mk, "room_teeth")
    sub.prop(mk, "room_glazing")
    sub.prop(mk, "room_saw_flip")
    steel = s.row(align=True)
    steel.active = item.roof != "open"
    steel.prop(mk, "room_steel", expand=True)


def _title(col, text: str, state: str = "") -> None:
    row = col.row(align=True)
    row.label(text=text)
    if state:
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        sub.active = False
        sub.label(text=state)


def state_of(scene, ws, key: str) -> str:
    from ..core.words import plural
    if ws is None:
        return ""
    raw = getattr(ws, "mezzanines" if key == "mezz" else "markings", [])
    n = len(raw) if isinstance(raw, list) else 0
    if key == "mezz":
        return plural(n, "mezzanine") if n else "none"
    return plural(n, "marking") if n else "none"


# ---------------------------------------------------------------------------------------------------- operators

def _scene_ok(context) -> bool:
    return context.scene is not None and _ws(context.scene) is not None


class FRESING_OT_ws_mezz_add(bpy.types.Operator):
    """Puts a mezzanine with one stair against the chosen wall of the room chosen beside this button: 60 % of the room
    long, 5 m deep, its deck as high as the roof leaves head room for. Change its size below, or drag it in the view.
    Ctrl+Z takes it away again"""

    bl_idname = "fresing.ws_mezz_add"
    bl_label = "Add along a wall"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _scene_ok(context) and bool(rooms(context.scene))

    def execute(self, context):
        scene = context.scene
        try:
            mid = MW.add_mezzanine(scene, add_room(scene), _S["side"])
        except W.WorkshopError as exc:
            said("add", exc)
            self.report({"ERROR"}, SAID["line"])
            _redraw()
            return {"CANCELLED"}
        if mid is None:                               # the Client view's lock
            return {"CANCELLED"}
        MW.state(scene).pick = f"mezzanine {mid}"
        SAID.update(line="", what="")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_mezz_remove(bpy.types.Operator):
    """Takes the picked mezzanine out of the workshop, with its stairs. Ctrl+Z brings it back"""

    bl_idname = "fresing.ws_mezz_remove"
    bl_label = "Remove the mezzanine"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _scene_ok(context) and picked(context.scene, "mezzanine") is not None

    def execute(self, context):
        scene = context.scene
        mid, _d = picked(scene, "mezzanine")
        try:
            MW.remove_mezzanine(scene, mid)
        except W.WorkshopError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        MW.state(scene).pick = ""
        SAID.update(line="", what="")
        self.report({"INFO"}, f"The mezzanine {mid} is removed.")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_stair_show(bpy.types.Operator):
    """Shows this stair's settings in the rows under the list"""

    bl_idname = "fresing.ws_stair_show"
    bl_label = "Pick the stair"
    bl_options = {"INTERNAL"}

    index: bpy.props.IntProperty(options={"SKIP_SAVE"}, description="The stair's number in the mezzanine's list")

    def execute(self, context):
        stair_index(context.scene)                    # a new pick first resets the stair shown
        _S["stair"] = max(int(self.index), 0)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_stair_add(bpy.types.Operator):
    """Puts one more stair down from the picked mezzanine: at its first free edge (one not against a wall), in the
    edge's middle, 1 m wide, running straight out. Change it in the rows above, or use Add stair in the view to click
    its place. Ctrl+Z takes it away again"""

    bl_idname = "fresing.ws_stair_add"
    bl_label = "Add stair"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _scene_ok(context) and picked(context.scene, "mezzanine") is not None

    def execute(self, context):
        scene = context.scene
        mid, d = picked(scene, "mezzanine")
        edge = free_edge(scene, mid, d)
        try:
            k = MW.add_stair(scene, mid, edge=edge, at=0.0, width=1.0, run="out")
        except W.WorkshopError as exc:
            said(f"mezzanine {mid}", exc)
            self.report({"ERROR"}, SAID["line"])
            _redraw()
            return {"CANCELLED"}
        if k is None:
            return {"CANCELLED"}
        stair_index(scene)
        _S["stair"] = k
        SAID.update(line="", what="")
        _redraw()
        return {"FINISHED"}


def free_edge(scene, mid: str, d: dict) -> str:
    """The first edge of a mezzanine that is not against a wall and has no stair yet (else the first free one)."""
    P = _placed(scene, mid)
    taken = {st.get("edge") for st in d.get("stairs", []) if isinstance(st, dict)} \
        if isinstance(d.get("stairs"), list) else set()
    free = [e for e in MZ.EDGES if P is None or not P.against.get(e)]
    for e in free:
        if e not in taken:
            return e
    return free[0] if free else "front"


class FRESING_OT_ws_stair_remove(bpy.types.Operator):
    """Takes the stair shown in the rows above out of the picked mezzanine. Ctrl+Z brings it back"""

    bl_idname = "fresing.ws_stair_remove"
    bl_label = "Remove stair"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _scene_ok(context) and stair(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        mid, k, _d = stair(scene)
        try:
            MW.remove_stair(scene, mid, k)
        except W.WorkshopError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        _S["stair"] = max(k - 1, 0)
        SAID.update(line="", what="")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_mark_remove(bpy.types.Operator):
    """Takes the picked floor marking off the floor. Ctrl+Z brings it back"""

    bl_idname = "fresing.ws_mark_remove"
    bl_label = "Remove the marking"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _scene_ok(context) and picked(context.scene, "marking") is not None

    def execute(self, context):
        scene = context.scene
        kid, _d = picked(scene, "marking")
        try:
            MW.remove_marking(scene, kid)
        except W.WorkshopError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        MW.state(scene).pick = ""
        SAID.update(line="", what="")
        self.report({"INFO"}, f"The marking {kid} is removed.")
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_ws_mezz_add, FRESING_OT_ws_mezz_remove, FRESING_OT_ws_stair_show, FRESING_OT_ws_stair_add,
           FRESING_OT_ws_stair_remove, FRESING_OT_ws_mark_remove)
