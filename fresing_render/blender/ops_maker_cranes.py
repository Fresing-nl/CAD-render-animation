"""The Workshop tab's step **6 Cranes** – what the page reads and its buttons (task 0623b, designed in prep P0623:
``tasks/0623_prep/DESIGN.md`` §5).

The cranes' choices live in the workshop's ONE settings text (``ws.cranes``: a runway per entry, one or two cranes on
it – ``core/workshop_runway.py``); the models follow by ``maker_cranes.sync`` (task 0623a). A crane is picked as
``maker.pick = "crane k1"`` (the second on a runway "crane k1.2"); the picked crane's fields on ``FRMaker``
(``crane_*``, get / set in ``props.py``) read and write its entry through ``maker_cranes.set_crane`` /
``set_runway`` – one workshop change each, so one undo step each; nothing is stored twice.

**Add crane** puts a crane in a room by the room's size (the owner's Q7, 14 Dec 2026): 5 t with one girder when the
span is 12 m or less, else 10 t with two girders – the capacity and girders stay changeable on the picked crane
afterwards, and a workshop change keeps what was typed. The Simple page's *Overhead crane* tick does the same after
Make the workshop.

Task 0831b: where no overhead crane fits, **Add crane** makes a light crane (``core/workshop_small.py``) – hung from the
roof, in a yard on its own frame.

Everything read here is kept per stored text (``plan`` once per change of the workshop): the page is drawn at every
redraw and never walks the scene.
"""

from __future__ import annotations

import bpy

from ..core import ral as RAL
from ..core import units
from ..core import workshop as W
from ..core import workshop_crane as C
from ..core import workshop_runway as R
from ..core import workshop_small as SM
from ..core import workshop_stands as STANDS
from . import maker_workshop as MW

PICK = "crane"                      # maker.pick = "crane k1"
SMALL_SPAN = 12.0                   # m: up to this span a crane by size is 5 t with one girder (Q7), else 10 t / two
SMALL = {"capacity_t": 5.0, "girders": 1}
BIG = {"capacity_t": 10.0, "girders": 2}
LEAD = "fresing.ws_crane_lead"      # task 0623c's Lift and move (drawn greyed until it is registered)

_PLAN: dict = {"ws": None, "placed": [], "error": ""}
SAID: dict = {"line": "", "cid": ""}  # a refusal of the last change: the crane's line shows it until the next change
_ADD: dict = {"room": "", "kind": "BRIDGE"}           # the room Add crane puts the next crane in (the page's choice; not saved)


# ------------------------------------------------------------------------------------------------------- reading

def ids(cid: str) -> tuple:
    """"k1" -> ("k1", 0); "k1.2" -> ("k1", 1)."""
    runway, _, n = cid.partition(".")
    try:
        return runway, (int(n) - 1 if n else 0)
    except ValueError:
        return runway, -1


def placed(scene) -> list:
    """``workshop_runway.plan`` of the stored workshop, worked out once per change of its text."""
    ws = MW.get(scene)
    if ws is None:
        return []
    if _PLAN["ws"] is not ws:
        try:
            got, why = R.plan(ws), ""
        except Exception as exc:  # noqa: BLE001 – a redraw never stops; ``check`` says it in words
            got, why = [], str(exc)
        _PLAN.update(ws=ws, placed=got, error=why)
    return _PLAN["placed"]


def placed_of(scene, cid: str):
    return next((p for p in placed(scene) if p.id == cid), None)


def entries(scene) -> list:
    """The workshop's runway entries that can be read (dicts with an id)."""
    ws = MW.get(scene)
    if ws is None or not isinstance(ws.cranes, list):
        return []
    return [e for e in ws.cranes if isinstance(e, dict) and isinstance(e.get("id"), str) and e.get("id")]


def crane_ids(scene) -> list:
    """Every crane's id, runway by runway ("k1", "k1.2", "k2" …)."""
    out = []
    for e in entries(scene):
        cranes = e.get("cranes") if isinstance(e.get("cranes"), list) else []
        out += [R.crane_id(e["id"], i) for i in range(len(cranes))]
    return out


def picked(scene):
    """(crane id, runway entry, the crane's raw dict) of the picked crane, or None."""
    kind, _, cid = MW.state(scene).pick.partition(" ")
    if kind != PICK or not cid:
        return None
    runway, index = ids(cid)
    for e in entries(scene):
        if e["id"] == runway:
            cranes = e.get("cranes")
            if isinstance(cranes, list) and 0 <= index < len(cranes) and isinstance(cranes[index], dict):
                return cid, e, cranes[index]
    return None


def name_of(raw: dict) -> str:
    n = raw.get("name") if isinstance(raw, dict) else None
    return n if isinstance(n, str) and n else C.Crane.name


def _len(v) -> str:
    return units.show(float(v), "distance")


def _t(v) -> str:
    return f"{float(v):g} t"


def row_state(scene, cid: str) -> str:
    """The grey words beside a crane's row: "10 t · 16.56 m · rail 5.77 m", or why it has no model."""
    p = placed_of(scene, cid)
    if p is None:
        return ""
    c = p.crane
    if not p.made:
        return f"{_t(c.capacity_t)} · not made"
    if c.kind in ("JIB_PILLAR", "JIB_WALL"):             # task 0626b
        return f"{_t(c.capacity_t)} · reach {_len(c.reach)}"
    if c.kind in SM.KINDS:                               # task 0831b
        how = "" if c.kind == "GANTRY_CASTORS" else " · hangs" if c.supports != "COLUMNS" else " · on its frame"
        return f"{_t(c.capacity_t)} · {_len(c.length if c.kind == 'MONORAIL' else c.span)}{how}"
    if c.kind == "GANTRY":
        return f"{_t(c.capacity_t)} · {_len(c.span)} · {_len(c.height)} under"
    if p.index > 0:
        return f"{_t(c.capacity_t)} · on the same runway"
    return f"{_t(c.capacity_t)} · {_len(c.span)} · rail {_len(c.rail_z)}"


def problem_line(scene, cid: str) -> str:
    """The picked crane's line (always drawn): a refusal just made, its first problem (and how many more), or "Fits."."""
    if SAID["line"] and SAID["cid"] == cid:
        return SAID["line"]
    p = placed_of(scene, cid)
    if p is None:
        return _PLAN["error"] or "Fits."
    said = [pr.sentence(MW._show) for pr in p.problems if pr.code != "crane_lamps"]
    if not said:                                         # (the lamps have their own sentence below, task 0748)
        return "Fits." if len(said) == len(p.problems) else "Fits – see the lamps below."
    return said[0] + (f" (and {len(said) - 1} more)" if len(said) > 1 else "")


def problem_stops(scene, cid: str) -> bool:
    p = placed_of(scene, cid)
    return (bool(SAID["line"]) and SAID["cid"] == cid) or (p is not None and not p.made)


# --------------------------------------------------------------------------------------------- choosing a room

def rooms(scene) -> list:
    ws = MW.get(scene)
    return list(ws.rooms) if ws is not None else []


def _area(ws, r) -> float:
    pts = [ws.nodes[n] for n in r.nodes if n in ws.nodes]
    if len(pts) < 3:
        return 0.0
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2.0


def add_room(scene) -> str:
    """The room Add crane uses: the one chosen beside it, else the picked crane's or the picked room, else the
    largest room with a roof."""
    ws = MW.get(scene)
    if ws is None or not ws.rooms:
        return ""
    have = {r.id for r in ws.rooms}
    if _ADD["room"] in have:
        return _ADD["room"]
    got = picked(scene)
    if got is not None and got[1].get("room") in have:
        return got[1]["room"]
    kind, _, ident = MW.state(scene).pick.partition(" ")
    if kind == "room" and ident in have:
        return ident
    roofed = [r for r in ws.rooms if r.roof != "open"] or list(ws.rooms)
    return max(roofed, key=lambda r: _area(ws, r)).id


def set_add_room(rid: str) -> None:
    _ADD["room"] = rid


def by_size(ws: W.Workshop, room: str, along: str = "") -> dict:
    """The crane Add crane makes in ``room`` (Q7): 5 t with one girder when its span comes to 12 m or less, else
    10 t with two girders. ``along`` "cross": on a runway across the room."""
    trial = W.from_data(W.to_data(ws))
    if not isinstance(trial.cranes, list):
        trial.cranes = []
    e = R.new_entry(trial, room, **SMALL)
    if along:
        e["along"] = along
    trial.cranes.append(e)
    try:
        p = next((q for q in R.plan(trial) if q.runway == e["id"]), None)
    except Exception:  # noqa: BLE001 – the room cannot be worked out: the bigger crane, its sentence says why
        p = None
    if p is not None and p.made and p.crane.span <= SMALL_SPAN + 1e-9:
        return dict(SMALL)
    if p is not None and p.made and not _made(ws, room, BIG, along):       # (0831b: wide, but too low for the big one)
        return dict(SMALL)
    return dict(BIG)


def _made(ws: W.Workshop, room: str, own: dict, along: str = "") -> bool:
    """Whether an overhead crane with the choices ``own`` can stand in ``room``."""
    trial = W.from_data(W.to_data(ws))
    e = R.new_entry(trial, room, **own)
    if along:
        e["along"] = along
    trial.cranes = [e]
    try:
        return any(q.made for q in R.plan(trial))
    except Exception:  # noqa: BLE001 – as ``by_size``
        return True


def add_small(scene, room: str, kind: str = "LIGHT") -> str:
    """Task 0831b: a light crane or single track that fits itself in ``room``; picks it. Returns its id."""
    from . import maker_cranes
    if MW.get(scene) is None:
        raise MW.WorkshopError("There is no workshop yet: make one first.")
    rid = maker_cranes.add_small(scene, room, kind)
    MW.state(scene).pick = f"{PICK} {rid}"
    SAID["line"] = ""
    return rid


def add_by_size(scene, room: str) -> str:
    """A crane by the room's size in ``room`` (one workshop change); picks it. Returns its id. Task 0834a: in a room
    that has a crane it goes on the same runway, at the far end; when that is full, in a free bay of the room's
    columns; else it is refused with the reason. Task 0831b: where no overhead crane can stand, a light crane."""
    from . import maker_cranes
    ws = MW.get(scene)
    if ws is None:
        raise MW.WorkshopError("There is no workshop yet: make one first.")
    own = by_size(ws, room)
    how, where = R.place_for(ws, room, own)
    if how == "new" and not _made(ws, room, own):
        return add_small(scene, room)
    if how == "no":
        raise MW.WorkshopError(where.sentence(MW._show))
    if how == "second":
        e = next(x for x in entries(scene) if x["id"] == where)
        rid = maker_cranes.add_second(scene, where, name=f"{name_of(e['cranes'][0])} 2", **own)
    elif how == "bay":
        ws = MW.copy(scene)
        e = R.new_entry(ws, room, **own)
        e["bay"], rid = where, e["id"]
        ws.cranes.append(e)
        p = next((q for q in R.plan(ws) if q.id == rid), None)
        names = W.changes(ws, room=room, detail=MW.detail(scene)) if p is not None and R.lamps_clear(ws, p) else set()
        MW.rebuild(scene, ws, names)
    else:
        rid = maker_cranes.add(scene, room, **own)
    MW.state(scene).pick = f"{PICK} {rid}"
    SAID["line"] = ""
    return rid


# ------------------------------------------------------------------------------------- the picked crane's fields

def own_value(scene, key: str, default):
    got = picked(scene)
    if got is None:
        return default
    if key not in got[2] and got[1].get("kind") in SM.KINDS:     # (what the app picked for it)
        p = placed_of(scene, got[0])
        return getattr(p.crane, key, default) if p is not None else default
    v = got[2].get(key, getattr(C.Crane, key, default))
    return default if v is None else v


def set_own(scene, **choices) -> None:
    """One of the picked crane's own choices, as one workshop change (a refusal shows on the crane's line)."""
    from . import maker_cranes
    got = picked(scene)
    if got is None:
        return
    cid, e, raw = got
    if all(raw.get(k, object()) == v for k, v in choices.items()):
        return
    try:
        maker_cranes.set_crane(scene, e["id"], ids(cid)[1], **choices)
        SAID["line"] = ""
    except W.WorkshopError as exc:
        said(scene, exc)


def kind_of(scene) -> str:
    """The picked crane's kind ("BRIDGE" for an overhead crane, and when none is picked)."""
    got = picked(scene)
    return got[1]["kind"] if got is not None and STANDS.is_stand(got[1]) else "BRIDGE"


def chain_hoist(kind: str, raw: dict) -> bool:
    """Whether the crane has the small jibs' chain hoist (up to 1 t, task 0831a), whose pendant is part of it."""
    from ..core.workshop_crane_light import JIB_CHAIN
    t = raw.get("capacity_t")
    return kind in ("JIB_PILLAR", "JIB_WALL") and isinstance(t, (int, float)) and t <= JIB_CHAIN + 1e-6


def runway_value(scene, key: str, default):
    got = picked(scene)
    if got is None:
        return default
    return got[1].get(key, default)


def set_runway(scene, **settings) -> None:
    from . import maker_cranes
    got = picked(scene)
    if got is None:
        return
    e = got[1]
    if all(k in e and e[k] == v for k, v in settings.items()):
        return
    try:
        maker_cranes.set_runway(scene, e["id"], **settings)
        SAID["line"] = ""
    except W.WorkshopError as exc:
        said(scene, exc)


def set_along(scene, along: str) -> None:
    """Task 0834a: the picked crane's runway along the room ("") or across it ("cross"), as one workshop change."""
    got = picked(scene)
    if got is None or got[1].get("along", "") == along:
        return
    ws = MW.copy(scene)
    e = next(x for x in ws.cranes if isinstance(x, dict) and x.get("id") == got[1]["id"])
    e["along"] = along
    if not along:
        del e["along"]
    try:
        MW.rebuild(scene, ws, set())
        SAID["line"] = ""
    except W.WorkshopError as exc:
        said(scene, exc)


# ---- task 0831b: the small cranes

def hung(scene) -> bool:
    """Whether the picked crane is a small one that hangs from its room's roof."""
    got = picked(scene)
    return got is not None and SM.hung(got[1])


def typed(scene, key: str) -> bool:
    """Whether the user chose this size of the picked crane (else it follows the room: drawn grey)."""
    got = picked(scene)
    return got is not None and key in got[2]


def change(scene, how, *args) -> None:
    """One of ``maker_cranes``' changes of the picked crane; a refusal shows on the crane's line."""
    got = picked(scene)
    if got is None:
        return
    try:
        how(scene, got[1]["id"], *args)
        SAID["line"] = ""
    except W.WorkshopError as exc:
        said(scene, exc)


def rail_shown(scene) -> float:
    """The rail's height as the page shows it: the typed one, else the one that fits (0 when there is none)."""
    got = picked(scene)
    if got is None:
        return 0.0
    rz = got[1].get("rail_z")
    if isinstance(rz, (int, float)) and not isinstance(rz, bool):
        return float(rz)
    p = placed_of(scene, R.crane_id(got[1]["id"], 0))
    if p is not None and p.rail_fit is not None:
        return float(p.rail_fit)
    return float(p.crane.rail_z) if p is not None and p.made else 0.0


def colour_text(scene, key: str) -> str:
    """The colour a section is painted with, as the crane will have it ("RAL 1003")."""
    got = picked(scene)
    if got is None:
        return C.SECTIONS[key][2]
    try:
        c = C.fitted(C.Crane(kind=kind_of(scene), **{k: v for k, v in got[2].items() if k in R.OWN}))
    except (TypeError, ValueError):
        c = C.Crane()
    return C.colour_of(c, C.SECTIONS[key][0])


def colour_words(scene, key: str) -> str:
    """"RAL 1003 Signal yellow", with "as the bridge" for a section that follows it."""
    got = picked(scene)
    own = got[2].get(key) if got is not None else None
    text = colour_text(scene, key)
    found = RAL.parse_colour(text)
    words = found[0] if found else text
    if key in ("colour_trolley", "colour_hook") and not (isinstance(own, str) and own.strip()):
        k = kind_of(scene)
        return "as the arm" if k.startswith("JIB") else "as the track" if k == "MONORAIL" else \
            "as the bridge" if k in ("BRIDGE", "LIGHT") else "as the gantry"
    return words


def colour_rgb(scene, key: str) -> tuple:
    """The section's colour in Blender's (linear) numbers, for the swatch."""
    found = RAL.parse_colour(colour_text(scene, key))
    if not found:
        return (0.5, 0.5, 0.5)
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in found[1])


# ------------------------------------------------------------------------------- how its load swings (task 0803c)

def hoist(scene):
    """The picked crane's hoist joint, where the choice is kept (None: it has no model). Asked at every redraw: found from
    the joints, never by a look through the project's collections."""
    from . import build
    from . import maker_cranes as MC
    from . import workshop_crane as WC
    got = picked(scene)
    root = MC.roots(scene).get(got[0]) if got is not None else None
    if root is None:
        return None
    for j in scene.fresing.joints:
        if j.kind != "SLIDE":
            continue
        for m in j.members:
            if m.obj is not None and m.obj.get(WC.PART) == "hook":
                top = m.obj
                while top is not None and top != root:
                    top = build.above(top)
                if top is not None:
                    return j
    return None


SWINGS = ("NONE", "CALM", "LIVELY")


def _swing_get(self) -> int:
    j = hoist(self.id_data)
    return SWINGS.index(j.swing) if j is not None else 0


def _swing_set(self, value: int) -> None:
    j = hoist(self.id_data)
    if j is not None and j.swing != SWINGS[value]:
        j.swing = SWINGS[value]


MAKER_PROPS = {
    "crane_swing": bpy.props.EnumProperty(
        name="Load swings", get=_swing_get, set=_swing_set,
        description="How much the hook and what hangs on it swing when the crane starts and stops in a film. It is "
                    "worked out when you press Build & play; the sliders always show the load hanging straight",
        items=[("NONE", "None", "The load always hangs straight", 0),
               ("CALM", "Calm", "A good crane driver: at most 3°, and it soon dies out", 1),
               ("LIVELY", "Lively", "At most 8°, and it goes on for a while", 2)]),
}


# --------------------------------------------------------------------------------------------------- operators

def _redraw() -> None:
    try:
        from . import maker_window
        maker_window.redraw()
    except Exception:  # noqa: BLE001 – a redraw never fails a change
        pass


def said(scene, exc) -> None:
    got = picked(scene)
    SAID.update(line=" ".join(str(exc).split()), cid=got[0] if got else "")


def _refused(op, exc) -> set:
    said(bpy.context.scene, exc)
    op.report({"ERROR"}, SAID["line"])
    _redraw()
    return {"CANCELLED"}


class FRESING_OT_ws_crane_add(bpy.types.Operator):
    """Puts an overhead crane in the room chosen beside this button: a runway along the room, as wide and as high as
    the room lets it be. Its size follows the room (5 t with one girder up to 12 m span, else 10 t with two; a light
    crane under the roof where the room is too low or too narrow for those) – change it below afterwards. In a room that
    has a crane it goes on the same runway, at the far end. Light crane and Single track fit themselves in the room too.
    Ctrl+Z takes it away again"""

    bl_idname = "fresing.ws_crane_add"
    bl_label = "Add crane"
    bl_options = {"REGISTER", "UNDO"}

    room: bpy.props.StringProperty(options={"SKIP_SAVE"}, description="The room's id (empty: the one chosen)")
    kind: bpy.props.StringProperty(options={"SKIP_SAVE"}, description="LIGHT or MONORAIL: that crane (empty: by the "
                                                                      "room's size)")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and MW.get(context.scene) is not None and bool(rooms(context.scene))

    def execute(self, context):
        scene = context.scene
        room = self.room or add_room(scene)
        try:
            if self.kind in ("LIGHT", "MONORAIL"):
                add_small(scene, room, self.kind)
            else:
                add_by_size(scene, room)
        except W.WorkshopError as exc:
            return _refused(self, exc)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_crane_second(bpy.types.Operator):
    """Puts a second crane on the picked crane's runway. It waits at the runway's far end, and each crane's bridge
    leaves the other room to park. Two cranes share a runway at most"""

    bl_idname = "fresing.ws_crane_second"
    bl_label = "Add a second crane on this runway"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        got = context.scene is not None and picked(context.scene)
        return bool(got) and len(got[1].get("cranes", [])) < R.MOST and not STANDS.is_stand(got[1])

    def execute(self, context):
        from . import maker_cranes
        scene = context.scene
        cid, e, raw = picked(scene)
        own = {k: raw[k] for k in ("capacity_t", "girders") if k in raw}
        own["name"] = f"{name_of(raw)} 2"
        try:
            new = maker_cranes.add_second(scene, e["id"], **own)
        except W.WorkshopError as exc:
            return _refused(self, exc)
        MW.state(scene).pick = f"{PICK} {new}"
        SAID["line"] = ""
        _redraw()
        return {"FINISHED"}


class FRESING_OT_ws_crane_remove(bpy.types.Operator):
    """Takes the picked crane out of the workshop, with its moves. The last crane of a runway takes the runway with
    it; the other crane on a runway stays where it is. Ctrl+Z brings it back"""

    bl_idname = "fresing.ws_crane_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    def execute(self, context):
        from . import maker_cranes
        scene = context.scene
        cid, e, _raw = picked(scene)
        runway, index = ids(cid)
        try:
            maker_cranes.remove(scene, runway, index=index if len(e.get("cranes", [])) > 1 else None)
        except W.WorkshopError as exc:
            return _refused(self, exc)
        MW.state(scene).pick = ""
        SAID["line"] = ""
        self.report({"INFO"}, "The crane is removed.")
        _redraw()
        return {"FINISHED"}


START = "START"
RAL_ITEMS: list = []                 # (kept alive while Blender shows them)


def _ral_items(_self, _context):
    if not RAL_ITEMS:
        RAL_ITEMS.append((START, "Its start colour", "The trolley and hook block as the bridge, the bridge signal "
                                                     "yellow, the runway grey"))
        RAL_ITEMS.extend((c, f"RAL {c} {n}", h) for c, n, h in RAL.RAL_CLASSIC)
    return RAL_ITEMS


class FRESING_OT_ws_crane_ral(bpy.types.Operator):
    """Pick a RAL colour for this part of the picked crane: type a few letters or the number to find it. "Its start
    colour" puts it back (the trolley and the hook block then follow the bridge)"""

    bl_idname = "fresing.ws_crane_ral"
    bl_label = "Crane colour"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "code"

    code: bpy.props.EnumProperty(items=_ral_items, description="The RAL colour")
    section: bpy.props.StringProperty(options={"SKIP_SAVE"},
                                      description="Which part of the crane: colour, colour_trolley, colour_hook or "
                                                  "colour_runway")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        if self.section not in C.SECTIONS:
            return {"CANCELLED"}
        value = "" if self.code == START else f"RAL {self.code}"
        if self.section == "colour" and not value:
            value = C.SECTIONS["colour"][2]
        set_own(context.scene, **{self.section: value})
        if SAID["line"]:
            self.report({"ERROR"}, SAID["line"])
            return {"CANCELLED"}
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_ws_crane_add, FRESING_OT_ws_crane_second, FRESING_OT_ws_crane_remove, FRESING_OT_ws_crane_ral)
