"""The Workshop tab's view tools for jib and gantry cranes (task 0626b): put one down with clicks, drag one that stands.

Made like the mezzanines' tools (``ops_maker_mezz``): ``ops_maker_workshop._WsTool`` gives the view, what to do next stands
on the help line, nothing is written before a finished click or a release, each of which is one undo step.

| Kind | Clicks (``fresing.ws_crane_place``) |
| --- | --- |
| Pillar jib | on the floor |
| Wall jib | on a wall or a column |
| Gantry | the two ends of its first rail, then where the other rail lies – in a room, a yard or on open ground |
| Semi-gantry | the wall that carries its beam, then where the floor rail lies |
| Light crane on its frame, single track on posts, gantry on castors (task 0831b) | on the floor |

A light crane or single track that hangs from the roof needs no click: *Add crane* fits it in the room chosen.

What a click would make is drawn first, with the first thing it runs into on the help line. ``core/workshop_stands.fit``
makes it stand clear where it can. ``Move`` = one that stands, dragged: the Pick tool uses it (a gantry and a pillar jib go
over the floor, a wall jib along its wall or onto another wall or column, a semi-gantry's floor rail in and out = its span; a hung crane under its roof, as far as its
room lets it).
"""

from __future__ import annotations

import math

import bpy

from ..core import workshop as W
from ..core import workshop_crane_kinds as K
from ..core import workshop_small as SM
from ..core import workshop_stands as S
from ..core import workshop_trace as T
from . import maker_cranes as MC
from . import maker_window, maker_workshop
from . import maker_workshop_draw as DR
from .ops_maker_workshop import _push, _segments, _show, _undo_key, _WsTool

GRID = 0.05                         # m: places on the floor go in these steps
WALL_NEAR = 1.0                     # m: a click this close to a wall's face means that wall
STRAIGHT = 4.0                      # degrees: a rail this near to the hall's direction is drawn along it
PLAN = {"end", "crossing", "middle", "line"}

KIND_ITEMS = [
    ("BRIDGE", "Overhead crane", "On a runway along the room chosen below, as wide and as high as the room lets it be; "
                                 "in a small room a light crane under its roof", 0),
    ("JIB_PILLAR", "Pillar jib", "An arm that turns round a pillar on the floor: click where the pillar stands", 1),
    ("JIB_WALL", "Wall jib", "An arm that turns on brackets: click a wall or a column", 2),
    ("GANTRY", "Gantry crane", "A bridge on legs that runs on two rails on the floor, in a hall or a yard: click the two "
                               "ends of one rail, then the other rail", 3),
    ("SEMI_GANTRY", "Semi-gantry", "One end on a beam on the hall's wall, the other on legs on a floor rail: click the "
                                   "wall, then the floor rail", 4),
    ("LIGHT", "Light crane", "For a garage or a small workshop, up to 3.2 t: a light bridge under two tracks that hang from "
                             "the roof of the room chosen below", 5),
    ("LIGHT_FRAME", "Light crane on its own frame", "The same crane on posts of its own, in a room, a yard or outside: "
                                                    "click the middle of its place", 6),
    ("MONORAIL", "Single track", "A chain hoist that runs along one track under the roof of the room chosen below", 7),
    ("MONORAIL_POSTS", "Single track on posts", "The same track on posts of its own: click the middle of its place", 8),
    ("GANTRY_CASTORS", "Gantry on castors", "A small gantry you push by hand, up to 2 t: click where it stands", 9)]
BY_ROOM = ("BRIDGE", "LIGHT", "MONORAIL")            # these fit themselves in the room chosen: no click
OF = {"LIGHT_FRAME": ("LIGHT", {"supports": "COLUMNS"}), "MONORAIL_POSTS": ("MONORAIL", {"supports": "COLUMNS"}),
      "GANTRY_CASTORS": ("GANTRY_CASTORS", {})}      # task 0831b: put down with a click: (the crane's kind, its choices)
WORDS = {"JIB_PILLAR": ("Click where the pillar stands",),
         "JIB_WALL": ("Click a wall or a column",),
         "GANTRY": ("Click one end of the first rail", "Click its other end", "Click where the other rail lies"),
         "SEMI_GANTRY": ("Click the wall that carries its beam", "Click where the floor rail lies"),
         "LIGHT_FRAME": ("Click the middle of its place",),
         "MONORAIL_POSTS": ("Click the middle of its place",),
         "GANTRY_CASTORS": ("Click where the gantry stands",)}
NAMES = {k: n.lower() for k, n, _t, _i in KIND_ITEMS}


class _Floor:
    """Where a point on the floor lands: on a line of the plan, else on whole ``GRID`` steps."""

    def __init__(self, scene):
        seg = _segments(scene)
        self.plan = T.Snapper(seg) if len(seg) else None

    def at(self, p, radius: float, snap: bool = True) -> tuple:
        """((x, y), what it caught on)."""
        if snap and self.plan is not None:
            s = self.plan.snap(p, radius, kinds=PLAN)
            if s.kind != "none":
                return (float(s.point[0]), float(s.point[1])), s.kind
        if not snap:
            return (float(p[0]), float(p[1])), "none"
        return tuple(round(round(v / GRID) * GRID, 4) for v in p), "none"


def _straight(ws, a, p) -> tuple:
    """``p`` put on the line through ``a`` along the hall (or square to it) when it is nearly that way."""
    dx, dy = p[0] - a[0], p[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return p
    frames = W.room_frames(ws)
    rid = S.Site(ws, frames).room_at(*a)
    ux, uy = (frames[rid].ux, frames[rid].uy) if rid in frames else (1.0, 0.0)
    for vx, vy in ((ux, uy), (-uy, ux)):
        d = dx * vx + dy * vy
        if abs(d) >= L * math.cos(math.radians(STRAIGHT)):
            return round(a[0] + vx * d, 4), round(a[1] + vy * d, 4)
    return p


def outlines(p) -> list:
    """The floor outlines that show a crane as it would stand: what it is on, and what its arm or girders sweep."""
    out = [o for n, o, *_z in S.spaces_of(p) if n in ("foot", "arm", "girders", "beam", "posts −y",
                                                                 "posts +y") or (n == "tracks" and not p.rails)]
    return out + [list(r) for r in p.rails]


def entry(ws, kind: str, clicks: list) -> tuple:
    """(the entry the clicks make, what the user typed by clicking) or (None, why not)."""
    try:
        if kind in OF:
            (x, y), (real, own) = clicks[0], OF[kind]
            return S.new_entry(ws, real, {"x": x, "y": y, "turn": SM.turn_at(S.Site(ws), x, y)}, **own), ()
        if kind == "JIB_PILLAR":
            (x, y) = clicks[0]
            return S.new_entry(ws, kind, {"x": x, "y": y, "turn": 0.0}), ()
        if kind == "JIB_WALL":
            pl = S.on_wall(ws, *clicks[0], WALL_NEAR)
            return (S.new_entry(ws, kind, pl), ()) if pl is not None else (None, "There is no wall or column there")
        if kind == "GANTRY":
            pl, own = S.gantry_place(*clicks)
            return S.new_entry(ws, kind, pl, **own), ("span", "length")
        pl = S.on_wall(ws, *clicks[0], WALL_NEAR, columns=False)
        if pl is None or not pl["room"]:
            return None, "Click a wall of the hall, on the inside"
        span = S.semi_span(ws, pl["wall"], pl["room"], clicks[1])
        return S.new_entry(ws, kind, {"room": pl["room"], "wall": pl["wall"], "rail_z": None},
                           **({"span": span} if span else {})), ("span",)
    except W.WorkshopError as e:
        return None, str(e)


class FRESING_OT_ws_crane_place(_WsTool, bpy.types.Operator):
    """Puts the kind of crane chosen here in the workshop with clicks in the view. A pillar jib: where its pillar stands.
    A wall jib: a wall or a column. A gantry crane: the two ends of one rail, then where the other rail lies. A
    semi-gantry: the wall, then the floor rail. A light crane on its own frame, a single track on posts, a gantry on
    castors: where its middle goes. It is made to stand clear of walls and roof where it can. Esc stops"""

    bl_idname = "fresing.ws_crane_place"
    bl_label = "Add crane"
    bl_options = set()                       # no UNDO: every finished crane pushes its own step (task 0565)
    WHO = "crane_place"

    kind: bpy.props.EnumProperty(name="Kind", items=[k for k in KIND_ITEMS if k[0] not in BY_ROOM], options={"SKIP_SAVE"},
                                 description="Which kind of crane the clicks put down")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.get(context.scene) is not None

    def began(self):
        return self._clicks[0] if self._clicks else None

    def words(self) -> str:
        w = WORDS[self.kind]
        return f"{w[min(len(self._clicks), len(w) - 1)]} · Ctrl: no catching · " + (
            "Esc drops it" if self._clicks else "Esc stops")

    def invoke(self, context, event):
        self._clicks = []
        self._made = 0
        self._floor = _Floor(context.scene)
        self._shown = None
        maker_window.say(self.words())
        return self.start_tool(context)

    def _drop(self) -> None:
        self._clicks = []
        self._shown = None
        DR.DRAW.update(mezz=[], clicks=[], point=None)

    def _preview(self, ws, p) -> str:
        """The crane the next click would make, drawn; the first thing it runs into in words ("" = clear)."""
        key = (id(ws), tuple(self._clicks), p)
        if self._shown is not None and self._shown[0] == key:
            return self._shown[1]
        clicks, need = self._clicks + [p], len(WORDS[self.kind])
        why, shapes = "", []
        if len(clicks) == need:
            e, more = entry(ws, self.kind, clicks)
            if e is None:
                why = more
            else:
                site = S.Site(ws)
                q = S.plan_one(ws, S.fit(ws, e, more, site), set(), site)[0]
                shapes = outlines(q) if q.made else []
                why = q.problems[0].sentence(_show) if q.problems else ""
        elif len(clicks) == 2:
            shapes = [clicks]
        elif self.kind == "SEMI_GANTRY":
            pl = S.on_wall(ws, *p, WALL_NEAR, columns=False)
            if pl is not None and pl["room"]:
                shapes = [[ws.nodes[k] for k in (ws.wall(pl["wall"]).a, ws.wall(pl["wall"]).b)]]
        DR.DRAW.update(mezz=shapes, clicks=list(self._clicks), point=p)
        self._shown = (key, why)
        return why

    def _click(self, scene, ws, p) -> None:
        if self.kind == "SEMI_GANTRY" and not self._clicks:
            pl = S.on_wall(ws, *p, WALL_NEAR, columns=False)
            if pl is None or not pl["room"]:
                maker_window.say("Click a wall of the hall, on the inside · " + self.words(), None, p, bad=True)
                return
        if self._clicks and math.dist(self._clicks[-1], p) < 0.05:
            return                                           # (a double click)
        clicks = self._clicks + [p]
        if len(clicks) < len(WORDS[self.kind]):
            self._clicks = clicks
            maker_window.say(self.words(), p, p)
            return
        e, more = entry(ws, self.kind, clicks)
        if e is None:
            maker_window.say(f"{more} · {self.words()}", None, p, bad=True)
            return
        own = {k: v for k, v in e["cranes"][0].items() if k in more or k == "supports"}
        place = {k: v for k, v in e.items() if k not in ("id", "kind", "cranes")}
        try:
            cid = MC.add_stand(scene, e["kind"], place, more, **own)
        except W.WorkshopError as exc:
            maker_window.say(f"{exc} · {self.words()}", None, p, bad=True)
            return
        self._made += 1
        self._drop()
        maker_workshop.state(scene).pick = f"{MC.PICK} {cid}"
        _push("Add crane")
        q = next((x for x in MC.placed(scene) if x.id == cid), None)
        line = q.problems[0].sentence(_show) if q is not None and q.problems else "it stands clear"
        maker_window.say(f"The {NAMES[self.kind]} is there: {line} · {self.words()}")

    def modal(self, context, event):
        scene = context.scene
        try:
            ws = maker_workshop.get(scene)
        except W.WorkshopError:
            ws = None
        if self.gone() or ws is None:
            return self.end(context)
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            if self._clicks:
                maker_window.say("Nothing has changed yet: Esc drops it · " + self.words())
                return {"RUNNING_MODAL"}
            self._shown = None
            return {"PASS_THROUGH"}
        if self.stops(event):
            if self._clicks:
                self._drop()
                maker_window.say("Dropped · " + self.words())
                return {"RUNNING_MODAL"}
            return self.end(context, "FINISHED" if self._made else "CANCELLED")
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE", "LEFT_CTRL", "RIGHT_CTRL"}:
            return {"RUNNING_MODAL"}
        wall = self.kind == "JIB_WALL" or (self.kind == "SEMI_GANTRY" and not self._clicks)
        f = (self.on_wall(context, event) if wall else None) or self.floor(context, event)
        if f is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value != "PRESS":
            return {"RUNNING_MODAL"}                         # (keeps what the click said on the help line)
        p, caught = (f[0], f[1]), "none"
        if not wall:
            p, caught = self._floor.at(p, self.radius(f), not event.ctrl)
            if self.kind == "GANTRY" and len(self._clicks) == 1 and caught == "none" and not event.ctrl:
                p = _straight(ws, self._clicks[0], p)
        if event.type == "LEFTMOUSE":
            self._click(scene, ws, p)
            return {"RUNNING_MODAL"}
        why = self._preview(ws, p)
        last = self._clicks[-1] if self._clicks else None
        maker_window.say(f"{why} · {self.words()}" if why else self.words(), last, p,
                         T.SNAP_WORDS.get(caught, "") or "none", _show(math.dist(last, p)) if last is not None else "")
        return {"RUNNING_MODAL"}


# ------------------------------------------------------------------------------------------- dragging one that stands

class Move:
    """A jib or gantry crane dragged from the floor point ``grab``: drawn as outlines while the mouse moves, written once
    by ``put`` (the caller pushes the undo step)."""

    def __init__(self, scene, cid: str, grab):
        self.scene, self.cid, self.grab = scene, cid, (float(grab[0]), float(grab[1]))
        self.ws = maker_workshop.get(scene)
        self.e = next(x for x in self.ws.cranes if isinstance(x, dict) and x.get("id") == cid)
        if not S.is_stand(self.e):
            raise W.WorkshopError("This crane stands where its room lets it.")
        self.floor = _Floor(scene)
        self.site = S.Site(self.ws)
        self.outlines: list = []
        self.words = ""
        self.change: dict = {}
        self.hung = SM.hung(self.e)
        q = S.plan_one(self.ws, self.e, set(), self.site)[0] if self.hung else None
        self.start = SM.middle_of(q) if q is not None and q.made else None

    def to(self, p, radius: float, snap: bool = True) -> str:
        """The mouse at the floor point ``p``: works out the new place and its outlines; what it caught on."""
        e, kind, caught = self.e, self.e["kind"], "none"
        self.change = {}
        if kind == "JIB_WALL":
            pl = S.on_wall(self.ws, p[0], p[1], WALL_NEAR)
            if pl is None:
                self.words = "A wall jib hangs on a wall or a column: move it over one"
                self.outlines = []
                return caught
            if pl.get("wall") and pl["wall"] == e.get("wall") and pl["room"] == e.get("room", ""):
                was = S.on_wall(self.ws, *self.grab, WALL_NEAR)       # (it stays under the mouse where it was grabbed)
                if was is not None and was.get("wall") == pl["wall"]:
                    pl["at"] = e["at"] + pl["at"] - was["at"]
            if "at" in pl and snap:
                pl["at"] = round(round(pl["at"] / GRID) * GRID, 4)
            self.change = pl
        elif kind == "SEMI_GANTRY":
            q = S.plan_one(self.ws, e, set(), self.site)[0]
            if not q.made:
                self.words = q.problems[-1].sentence(_show)
                return caught
            m = q.matrix                                             # +y runs to the wall: away from it = a longer span
            d = (p[0] - self.grab[0]) * m[0][1] + (p[1] - self.grab[1]) * m[1][1]
            span = q.crane.span - d
            self.change = {"span": min(max(round(round(span / GRID) * GRID, 4), 4.0), 35.0)}
        elif self.hung:
            return self._under_the_roof(p)
        else:
            x, y = e["x"] + p[0] - self.grab[0], e["y"] + p[1] - self.grab[1]
            (x, y), caught = self.floor.at((x, y), radius, snap)
            self.change = {"x": x, "y": y}
        q = S.plan_one(self.ws, self._entry(), set(), self.site)[0]
        self.outlines = outlines(q) if q.made else []
        self.words = q.problems[0].sentence(_show) if q.problems else ""
        return caught

    def _under_the_roof(self, p) -> str:
        """Task 0831b: a hung crane goes as far as its room lets it."""
        self.outlines = []
        if self.start is None:
            self.words = "It cannot hang there now"
            return "none"
        want = self.start[0] + p[0] - self.grab[0], self.start[1] + p[1] - self.grab[1]
        self.change = {"x": round(want[0], 4), "y": round(want[1], 4)}
        q = S.plan_one(self.ws, self._entry(), set(), self.site)[0]
        if not q.made:
            self.change, self.words = {}, q.problems[-1].sentence(_show)
            return "none"
        at = SM.middle_of(q)                                 # (kept as it stands, not as far as the mouse went)
        self.change = {"x": round(at[0], 4), "y": round(at[1], 4)}
        self.outlines = outlines(q)
        if math.dist(at, self.start) < 0.01:
            self.change = {}
            self.words = ("It fills its room: a smaller span or a shorter track first gives it room to move"
                          if math.dist(want, self.start) > 0.1 else "")
        else:
            self.words = q.problems[0].sentence(_show) if q.problems else ""
        return "none"

    def _entry(self) -> dict:
        if "span" in self.change:
            return {**self.e, "cranes": [{**self.e["cranes"][0], **self.change}]}
        keep = {k: v for k, v in self.e.items() if "wall" not in self.change or k not in MC._PLACE}
        return {**keep, **self.change}

    def put(self) -> bool:
        """Written once; False when it is where it was (or nowhere)."""
        if not self.change or not self.outlines or self._entry() == self.e:
            return False
        if "span" in self.change:
            MC.set_crane(self.scene, self.cid, **self.change)
        else:
            MC.set_place(self.scene, self.cid, **self.change)
        return True


# ---------------------------------------------------------------------------------------------- the page's fields

def _K():
    from . import ops_maker_cranes
    return ops_maker_cranes


def _own(key: str, turn: bool = False):
    """get / set of one of the picked crane's own choices (angles: stored in degrees, shown by Blender)."""
    def get(self):
        try:
            Q = _K()
            got = Q.picked(self.id_data)
            v = got[2].get(key) if got else None
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                p = Q.placed_of(self.id_data, got[0]) if got else None
                v = getattr(p.crane, key) if p is not None else 0.0
            return math.radians(float(v)) if turn else float(v)
        except Exception:  # noqa: BLE001 – a redraw never stops
            return 0.0

    def put(self, value):
        _K().set_own(self.id_data, **{key: round(math.degrees(value) if turn else float(value), 4)})
    return {"get": get, "set": put}


def _place(key: str, turn: bool = False):
    """get / set of where the picked jib or gantry crane stands."""
    def get(self):
        try:
            got = _K().picked(self.id_data)
            v = float(got[1].get(key, 0.0)) if got else 0.0
            return math.radians(v) if turn else v
        except Exception:  # noqa: BLE001
            return 0.0

    def put(self, value):
        Q = _K()
        got = Q.picked(self.id_data)
        v = round(math.degrees(value) if turn else float(value), 4)
        if got is None or got[1].get(key) == v:
            return
        try:
            MC.set_place(self.id_data, got[1]["id"], **{key: v})
            Q.SAID["line"] = ""
        except W.WorkshopError as exc:
            Q.said(self.id_data, exc)
    return {"get": get, "set": put}


def _travel_get(self):
    try:
        return 1 if _K().own_value(self.id_data, "travel", "RAILS") == "TYRES" else 0
    except Exception:  # noqa: BLE001
        return 0


def _travel_put(self, value):
    _K().set_own(self.id_data, travel="TYRES" if value else "RAILS")


def _kind_get(self):
    k = _K()._ADD.get("kind", "BRIDGE")
    return next((i for i, x in enumerate(KIND_ITEMS) if x[0] == k), 0)


def _kind_put(self, value):
    _K()._ADD["kind"] = KIND_ITEMS[value][0]


def add_kind() -> str:
    """The kind of crane Add crane puts down next (the page's choice; not saved)."""
    return _K()._ADD.get("kind", "BRIDGE")


def _choice(key: str, values: tuple):
    """get / set of one of the picked crane's choices with two answers."""
    def get(self):
        try:
            return 1 if _K().own_value(self.id_data, key, values[0]) == values[1] else 0
        except Exception:  # noqa: BLE001
            return 0

    def put(self, value):
        _K().set_own(self.id_data, **{key: values[value]})
    return {"get": get, "set": put}


def _supports_get(self):
    try:
        return 0 if _K().hung(self.id_data) else 1
    except Exception:  # noqa: BLE001
        return 0


def _supports_put(self, value):
    _K().change(self.id_data, MC.set_supports, "COLUMNS" if value else "HALL")


def _fills_get(self):
    try:
        got = _K().picked(self.id_data)
        return got is not None and SM.fills(got[1])
    except Exception:  # noqa: BLE001
        return False


def _fills_put(self, value):
    Q = _K()
    if value:
        Q.change(self.id_data, MC.fill_room)
        return
    got = Q.picked(self.id_data)
    p = Q.placed_of(self.id_data, got[0]) if got else None
    if p is not None and p.made and SM.fills(got[1]):
        keys = SM.ROOM_SIZES if p.crane.kind == "LIGHT" else SM.ROOM_SIZES[1:]
        Q.set_own(self.id_data, **{k: math.floor(float(getattr(p.crane, k)) * 100.0 + 1e-6) / 100.0 for k in keys})


_LEN = {"subtype": "DISTANCE", "unit": "LENGTH"}
_ANG = {"subtype": "ANGLE", "unit": "ROTATION"}
_F = bpy.props.FloatProperty

MAKER_PROPS = {
    "crane_add_kind": bpy.props.EnumProperty(
        name="Kind", items=KIND_ITEMS, get=_kind_get, set=_kind_put,
        description="Which kind of crane Add crane puts in the workshop. An overhead crane goes in the room chosen below; "
                    "the others are put down with clicks in the view"),
    "crane_reach": _F(name="Reach", min=2.0, max=10.0, **_LEN, **_own("reach"),
                      description="How far from the middle of its turn a jib's hook goes (2–10 m)"),
    "crane_height": _F(name="Height under", min=2.0, max=20.0, **_LEN, **_own("height"),
                       description="How high the underside of a jib's arm or of a gantry's girders is above the floor"),
    "crane_slew_from": _F(name="Turns from", min=-2.0 * math.pi, max=0.0, **_ANG, **_own("slew_from", True),
                          description="How far a jib's arm turns to the right of where it rests (a wall jib: 90° at most)"),
    "crane_slew_to": _F(name="to", min=0.0, max=2.0 * math.pi, **_ANG, **_own("slew_to", True),
                        description="How far a jib's arm turns to the left of where it rests (a wall jib: 90° at most)"),
    "crane_span": _F(name="Span", min=4.0, max=35.0, **_LEN, **_own("span"),
                     description="The distance between a gantry crane's two rails, middle to middle (4–35 m)"),
    "crane_track": _F(name="Track", min=2.0, max=500.0, **_LEN, **_own("length"),
                      description="How long a gantry crane's rails are. A track too short for the crane is made longer"),
    "crane_cant_low": _F(name="Past the rails", min=0.0, max=8.0, **_LEN, **_own("cant_low"),
                         description="How far the hook goes past a gantry's first rail, on a girder that sticks out over it "
                                     "(0: not at all)"),
    "crane_cant_high": _F(name="and", min=0.0, max=8.0, **_LEN, **_own("cant_high"),
                          description="How far the hook goes past a gantry's second rail (0: not at all)"),
    "crane_travel": bpy.props.EnumProperty(
        name="Runs on", get=_travel_get, set=_travel_put,
        items=[("RAILS", "Rails", "Steel wheels on two rails on the floor, a cable reel on one leg", 0),
               ("TYRES", "Tyres", "Rubber tyres on the floor, no rails", 1)],
        description="What a gantry crane runs on"),
    # task 0831b: the small cranes
    "crane_supports": bpy.props.EnumProperty(
        name="Carried by", get=_supports_get, set=_supports_put,
        items=[("ROOF", "The roof", "It hangs from the room's roof on rods. The app does not check whether the roof can carry "
                                    "it", 0),
               ("FRAME", "Its own frame", "It stands on posts of its own on the floor, where you put it", 1)],
        description="What carries the crane's tracks. On its own frame it can stand anywhere, also outside"),
    "crane_chain": bpy.props.EnumProperty(
        name="Hoist", **_choice("hoist", ("CHAIN", "HAND")),
        items=[("CHAIN", "Electric", "An electric chain hoist with a push-button pendant", 0),
               ("HAND", "By hand", "A hand chain hoist: a little shorter, so the hook goes higher", 1)],
        description="What lifts the load: a motor, or your hands on a chain"),
    "crane_fills": bpy.props.BoolProperty(
        name="As big as the room lets it", get=_fills_get, set=_fills_put,
        description="The crane fills its room and hangs as high as fits: it follows when the room changes. Switch it off, or "
                    "type a size, to choose it yourself"),
    "crane_small_span": _F(name="Span", min=1.2, max=10.0, **_LEN, **_own("span"),
                           description="A light crane: the distance between its two tracks (1.2–10 m). A gantry on castors: "
                                       "between its legs (2–8 m)"),
    "crane_small_track": _F(name="Track", min=1.0, max=30.0, **_LEN, **_own("length"),
                            description="How long the tracks are, or how far a gantry on castors is pushed along (up to 30 m)"),
    "crane_small_height": _F(name="Track height", min=1.75, max=8.0, **_LEN, **_own("height"),
                             description="How high the underside of the tracks, or of a small gantry's beam, is above the "
                                         "floor. The hook goes a little less high"),
    "crane_aside": _F(name="To the side", min=0.1, max=10.0, **_LEN, **_own("aside"),
                      description="How far a gantry on castors can be pushed to either side"),
    "crane_x": _F(name="Place X", **_LEN, **_place("x"),
                  description="Where the crane stands along X: a pillar jib's pillar, the start of a gantry's track (halfway "
                              "between its rails), the middle of a small crane. Or drag the crane in the view with Pick"),
    "crane_y": _F(name="Y", **_LEN, **_place("y"),
                  description="Where the crane stands along Y. Or drag the crane in the view with Pick"),
    "crane_turn": _F(name="Turned", min=-2.0 * math.pi, max=2.0 * math.pi, **_ANG, **_place("turn", True),
                     description="Which way the crane stands: a jib's arm at rest, the way a gantry runs. A jib on a column "
                                 "goes to the column's side nearest this direction"),
    "crane_at": _F(name="Along the wall", min=0.0, max=1000.0, **_LEN, **_place("at"),
                   description="How far a wall jib hangs from its wall's first corner. Or drag it along the wall with Pick"),
}

CLASSES = (FRESING_OT_ws_crane_place,)
