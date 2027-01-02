"""The workshop maker's geometry, no Blender (task 0618; study 0571's prototype made proper).

**What is stored** – a workshop is settings, complete and small (``Workshop``; ``to_data`` / ``from_data`` give and
take ONE plain dict with a format number): corners (``nodes``), walls between them (thickness, a curve, a material
choice), rooms' settings (eaves height, roof, floor, columns, lamps), openings on walls, single columns, and room for
what later tasks add (mezzanines, cranes, markings, a plan file). A saved workshop, a preset, a generated one and the
project all hold this dict and nothing else; every mesh is made again from it (CLAUDE.md 6: choices are stored,
derived data is rebuilt).

**What is worked out** – every time, from the settings:

* **Rooms are the closed faces of the wall graph**: a wall between two rooms is ONE wall, a wall drawn across a room
  splits it. A room's settings follow its face by the corners they share (``Workshop.sync_rooms``).
* **A wall** is a quad on the floor whose ends are mitred against the walls it meets; three or more walls at a corner
  get a small filled node. Openings cut the wall into pieces (piers, lintels, sills) – no booleans. A curved wall
  (``Wall.bulge``) is built as short straight pieces along its arc.
* **A shared wall takes the higher room's height**; under a pitched roof a wall grows a gable (its "crown").
* **Roofs**: flat (inside a parapet), pitched (angle, ridge direction, roof lights), mono-pitch, or none (a yard).
* ``parts(ws, detail="simple" | "full")`` gives ``{name: Part}``. Simple = the shell (walls, roofs, floors, openings
  as holes); full adds frames and still leaves, columns, lamps, the plinth, gutters and trims. A change rebuilds only
  the parts it touches: ``changes(ws, node=… | wall=… | room=… | opening=…)`` names them, ``parts(ws, only=names)``
  makes them.
* **Every face knows what it is**: a surface kind (``KINDS``: outer wall, inner wall, plinth, roof outside …), UVs in
  metres (along the wall and up it; along the ridge and up the slope; x / y on a floor) and a material choice (the
  wall's, roof's or floor's name, empty = the default) – so looks can be put on without touching the geometry.
  Every face is flat and convex.
* ``check(ws)`` says in plain words what is wrong (a room not closed, a wall too short, openings that overlap or
  leave their wall, a roof angle out of range …) – a sentence each, never a traceback. ``parts`` still builds what
  it can.

Units: metres, x / y on the floor, z up, angles in degrees. Nothing here formats a number for the user: a problem
carries its numbers (``Problem.values``) and the window formats them through ``core/units.py``.
"""

from __future__ import annotations

import copy
import math
import re
from dataclasses import dataclass, field, fields

FORMAT = 1                 # the settings dict's format number (to_data / from_data)

EPS = 1e-6
HIGHEST = 1000.0           # no wall is built higher (a typing slip must not make a wall to the moon)
SINK = 0.02                # a sloped roof lies this deep in its eaves walls: no slit of light
SLAB = 0.20                # the floor slab's thickness
FREE_WALL = 2.5            # the height of a wall that bounds no room
MITRE_MAX = 6.0            # a mitre further than this many half thicknesses from its corner: square ends instead
ARC_SAG = 0.02             # a curved wall's straight pieces leave the arc by at most this
ARC_PIECES = 48
COPING = 0.03
GUTTER = (0.14, 0.10)      # a gutter's width and height
DOWNPIPE = 0.045           # a downpipe's radius
MIN_WALL = 0.20            # a shorter wall is a slip of the hand
BULGE_MAX = 2.0            # a curved wall turns at most this far (bulge 1 = half a circle)
NEAR = 0.5                 # a wall's loose end this close to a corner or wall: meant to close the room
CLOSEST = 0.5              # lamps and columns stand at least this far apart
MOST = 4000                # … and a room has at most about this many lamps, and as many columns
# task 0621a: the flashings of sheet cladding (full detail): an L round every outer corner, a drip over the plinth
SHEET_LOOKS = ("sandwich", "trapezoid", "corrugated")   # the wall looks of core/workshop_looks that are thin sheet
FLASHING = (0.15, 0.006)   # a corner flashing's leg along each wall and its thickness
DRIP = (0.03, 0.03)        # the plinth drip: how far it stands out and how high it is


class WorkshopError(ValueError):
    """A refusal in plain words: the window shows the text as it is."""


# ----------------------------------------------------------------------------------------------------------------------
# what a face is
# ----------------------------------------------------------------------------------------------------------------------

# (id, in words, a plain colour to show it by until a look is put on: sRGB 0–1)
KINDS = (
    ("wall_out", "outer wall", (0.72, 0.74, 0.76)),
    ("wall_in", "inner wall", (0.86, 0.86, 0.84)),
    ("plinth", "plinth – the foot of an outer wall", (0.60, 0.59, 0.56)),
    ("dado", "the foot of an inner wall", (0.66, 0.66, 0.64)),
    ("wall_top", "top of a wall", (0.66, 0.68, 0.70)),
    ("reveal", "the sides of a hole in a wall", (0.80, 0.80, 0.78)),
    ("roof_out", "roof, outside", (0.42, 0.44, 0.46)),
    ("roof_in", "roof, inside", (0.84, 0.84, 0.82)),
    ("roof_light", "roof light", (0.80, 0.90, 0.95)),
    ("roof_edge", "edge of a roof", (0.40, 0.42, 0.44)),
    ("floor", "floor", (0.62, 0.61, 0.58)),
    ("slab", "edge of the floor slab", (0.58, 0.57, 0.54)),
    ("frame", "door / window frame", (0.25, 0.27, 0.30)),
    ("glass", "glass", (0.70, 0.82, 0.88)),
    ("leaf", "door leaf", (0.55, 0.60, 0.66)),
    ("hardware", "door hardware: guides, tracks, hood, handle", (0.62, 0.64, 0.65)),
    ("column", "column", (0.78, 0.79, 0.78)),
    ("column_base", "column base plate", (0.62, 0.64, 0.65)),
    ("lamp_body", "lamp body", (0.80, 0.80, 0.80)),
    ("lamp_glow", "lamp glow", (1.00, 0.97, 0.90)),
    ("gutter", "gutter and downpipe", (0.62, 0.64, 0.65)),
    ("trim", "trim: coping, ridge cap", (0.50, 0.52, 0.54)),
    # task 0624 (appended: a kind's number is its place here)
    ("steel", "roof steel: trusses, rafters, purlins; mezzanine beams", (0.55, 0.57, 0.60)),
    ("deck", "mezzanine deck, top", (0.50, 0.47, 0.42)),
    ("deck_under", "mezzanine deck, underside", (0.80, 0.80, 0.78)),
    ("handrail", "handrails, knee rails, toe boards", (0.85, 0.70, 0.10)),
    ("tread", "stair treads and landings", (0.55, 0.56, 0.57)),
    ("marking", "floor marking: lines, walkways, hatched zones", (0.92, 0.78, 0.10)),
    # task 0820a (core/workshop_steel.py: timber arches, concrete beams)
    ("timber", "glued laminated timber: roof beams and purlins", (0.72, 0.52, 0.30)),
    ("concrete", "concrete beams, decks and walls of a loading dock", (0.62, 0.61, 0.58)),
    ("rubber", "rubber: a dock's bumpers and shelter", (0.06, 0.06, 0.065)),
)
KIND_IDS = tuple(k[0] for k in KINDS)
KIND_INDEX = {k: i for i, k in enumerate(KIND_IDS)}
KIND_WORDS = {k[0]: k[1] for k in KINDS}
KIND_COLOUR = {k[0]: k[2] for k in KINDS}

DETAILS = ("simple", "full")
# task 0624: sawtooth; task 0820a: barrel … uneven (core/workshop_roofs.py)
ROOFS = ("flat", "pitched", "mono", "open", "sawtooth", "barrel", "hipped", "monitor", "butterfly", "uneven")
ROOF_WORDS = {"flat": "Flat", "pitched": "Pitched", "mono": "Mono-pitch", "open": "No roof (a yard)",
              "sawtooth": "Saw-tooth", "barrel": "Round", "hipped": "Hipped", "monitor": "Raised ridge",
              "butterfly": "Butterfly", "uneven": "Two different slopes"}
PITCH_RANGE = {"pitched": (2.0, 45.0), "mono": (1.0, 30.0), "sawtooth": (10.0, 35.0), "barrel": (10.0, 50.0),
               "hipped": (5.0, 45.0), "monitor": (2.0, 35.0), "butterfly": (2.0, 25.0), "uneven": (5.0, 45.0)}
RIDGES_AT = ("third", "quarter")       # task 0820a: where the ridge of an "uneven" roof runs across the room
GUTTERS = ("standard", "none", "round", "hoppers")     # task 0820a: a room's gutters and downpipes
GLAZING_RANGE = (60.0, 85.0)  # task 0624: a saw-tooth's glazed face, degrees from level
TOOTH = 8.0                  # task 0624: a saw-tooth's width when its count is left to the span
TOOTH_MIN = 2.0              # … the narrowest tooth (more teeth than the span / this are said)
# the roof steel of a room (task 0624; from truss_n on task 0820a: core/workshop_steel.py)
STEELS = ("none", "rafters", "trusses", "truss_n", "truss_w", "truss_curved", "cellular", "timber", "concrete")
EAVES_RANGE = (1.8, 60.0)
THICKNESS_RANGE = (0.05, 1.0)
COLUMN_LAYOUTS = ("none", "walls", "grid")
LAMP_KINDS = ("none", "highbay", "line")
WEATHERS = ("new", "used", "old")      # task 0621a: how used every look of the workshop is (owner Q2: standard used)


# ----------------------------------------------------------------------------------------------------------------------
# real sizes (0258): by the height of the eaves – a shed is not a small hall
# ----------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Sizes:
    upto: float            # eaves up to this height
    outer: float           # outer wall thickness
    inner: float           # inner wall thickness
    plinth: float          # the plinth's (and inside, the dado's) height
    parapet: float         # the parapet round a flat roof
    overhang: float        # a sloped roof's reach past the wall
    roof: float            # the roof's thickness
    column: str            # the column section
    bay: float             # between columns
    lamp: str
    lamp_spacing: float
    lamp_drop: float       # lamps hang this far under the eaves


SIZES = (
    Sizes(3.0, 0.12, 0.10, 0.15, 0.20, 0.20, 0.08, "HEA 120", 3.0, "line", 2.5, 0.08),
    Sizes(5.0, 0.20, 0.12, 0.30, 0.30, 0.30, 0.12, "HEA 200", 5.0, "line", 4.0, 0.30),
    Sizes(8.0, 0.30, 0.20, 0.60, 0.50, 0.35, 0.15, "HEA 240", 6.0, "highbay", 6.0, 0.80),
    Sizes(12.0, 0.30, 0.20, 1.20, 0.50, 0.35, 0.15, "HEA 300", 6.0, "highbay", 7.0, 1.00),
    Sizes(18.0, 0.30, 0.20, 1.20, 0.50, 0.35, 0.15, "HEA 400", 7.5, "highbay", 8.0, 1.20),
    Sizes(math.inf, 0.35, 0.25, 1.50, 0.60, 0.40, 0.18, "HEA 500", 7.5, "highbay", 8.0, 1.50),
)

# European wide-flange sections HE A: depth h, width b, web tw, flange tf (metres)
SECTIONS = {
    "HEA 100": (0.096, 0.100, 0.0050, 0.0080),
    "HEA 120": (0.114, 0.120, 0.0050, 0.0080),
    "HEA 140": (0.133, 0.140, 0.0055, 0.0085),
    "HEA 160": (0.152, 0.160, 0.0060, 0.0090),
    "HEA 200": (0.190, 0.200, 0.0065, 0.0100),
    "HEA 240": (0.230, 0.240, 0.0075, 0.0120),
    "HEA 300": (0.290, 0.300, 0.0085, 0.0140),
    "HEA 400": (0.390, 0.300, 0.0110, 0.0190),
    "HEA 500": (0.490, 0.300, 0.0120, 0.0230),
}


def sizes(eaves: float) -> Sizes:
    """The real sizes that go with an eaves height."""
    for row in SIZES:
        if eaves <= row.upto + EPS:
            return row
    return SIZES[-1]


@dataclass(frozen=True)
class OpeningKind:
    words: str
    width: float
    height: float
    sill: float
    widths: tuple          # usual smallest and largest
    heights: tuple
    leaves: int = 1


OPENINGS = {
    "door": OpeningKind("Personnel door", 1.0, 2.1, 0.0, (0.6, 1.3), (1.8, 2.5)),
    "double": OpeningKind("Double door", 2.0, 2.4, 0.0, (1.2, 3.0), (1.8, 3.0), 2),
    "roller": OpeningKind("Roller door", 4.0, 4.5, 0.0, (1.5, 12.0), (2.0, 10.0)),
    "sectional": OpeningKind("Sectional door", 4.0, 4.2, 0.0, (2.0, 8.0), (2.0, 6.0)),
    "gate": OpeningKind("Gate", 6.0, 5.0, 0.0, (2.0, 30.0), (2.0, 20.0), 2),
    "window": OpeningKind("Window", 2.0, 1.2, 1.0, (0.4, 12.0), (0.4, 6.0)),
}


# ----------------------------------------------------------------------------------------------------------------------
# the settings
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Wall:
    id: str
    a: str                          # corner ids
    b: str
    thickness: float = 0.30
    bulge: float = 0.0              # a curved wall: tan(a quarter of the arc's angle), + = the arc turns left (as DXF)
    height: float | None = None     # None = from the rooms beside it (the higher room; a parapet round a flat roof)
    plinth: float | None = None     # None = by the size table
    material: str = ""              # the outside face's material choice ("" = the default)
    lining: str = ""                # the inside faces' material choice
    more: dict = field(default_factory=dict)


@dataclass
class Room:
    id: str
    nodes: tuple = ()               # the corners of its face (kept up to date by sync_rooms)
    name: str = ""
    eaves: float = 6.0
    roof: str = "flat"              # flat, pitched, mono, open
    pitch: float = 6.0              # degrees
    ridge: str | float = "long"     # "long" / "short" side of the room, or the ridge's angle in degrees from +x
    roof_lights: int = 0            # strips of roof lights on each slope
    light_width: float | None = None
    parapet: float | None = None    # None = by the size table (0 = the roof runs over the walls)
    overhang: float | None = None
    roof_material: str = ""
    floor: str = ""                 # the floor's material choice
    columns: str = "none"           # none, walls (along the long walls), grid
    column_bay: float | None = None
    column_across: float | None = None
    column_section: str = ""        # "" = by the size table
    lamps: str = "none"             # none, highbay, line
    lamp_spacing: float | None = None
    lamp_drop: float | None = None
    teeth: int = 0                  # task 0624: a saw-tooth roof's teeth (0 = one per ~8 m of span)
    glazing: float = 70.0           # … its glazed faces' angle from level
    saw_flip: bool = False          # … the glazed faces look the other way
    steel: str = "none"             # roof steel: none, rafters (portal frames + purlins), trusses (lattice + purlins)
    spans: int = 1                  # task 0820a: roofs side by side with valley gutters (1 = one roof)
    ridge_at: str = "third"         # … an uneven roof's ridge (RIDGES_AT; ``saw_flip``: from the other side)
    gutters: str = "standard"       # … GUTTERS
    level: float = 0.0              # task 0630a: the floor's top, metres (a building outdoors on its terrain; every room
                                    # of one building the same – ``check`` code "levels"; the biggest room's counts)
    more: dict = field(default_factory=dict)


@dataclass
class Opening:
    id: str
    wall: str
    at: float                       # its middle, metres from the wall's corner a along the wall
    width: float = 1.0
    height: float = 2.1
    sill: float = 0.0
    kind: str = "door"              # door, double, roller, sectional, gate, window
    open: float = 0.0               # how far the still leaf stands open, 0 … 1
    flip: bool = False              # the leaf on the other side of the wall
    material: str = ""
    more: dict = field(default_factory=dict)


@dataclass
class Column:
    id: str
    x: float
    y: float
    section: str = ""               # "" = by the size table
    height: float | None = None     # None = up to the roof of the room it stands in
    turn: float = 0.0               # degrees
    more: dict = field(default_factory=dict)


@dataclass
class Workshop:
    name: str = ""
    nodes: dict = field(default_factory=dict)        # corner id -> (x, y)
    walls: list = field(default_factory=list)
    rooms: list = field(default_factory=list)
    openings: list = field(default_factory=list)
    columns: list = field(default_factory=list)
    mezzanines: list = field(default_factory=list)   # later tasks (0624)
    cranes: list = field(default_factory=list)       # later tasks (0623)
    markings: list = field(default_factory=list)     # later tasks (0624)
    yards: list = field(default_factory=list)        # task 0630a: {"id", "points", "surface", "plane"} (YARD_SURFACES)
    plan: dict | None = None                         # the floor plan under it (0619)
    weather: str = "used"                            # task 0621a: WEATHERS – the looks' dirt, streaks and wear
    more: dict = field(default_factory=dict)         # what a newer version stored and this one does not know

    # -- look-ups --------------------------------------------------------------------------------------------------
    def wall(self, wid: str) -> Wall:
        for w in self.walls:
            if w.id == wid:
                return w
        raise WorkshopError(f"There is no wall \"{wid}\".")

    def room(self, rid: str) -> Room:
        for r in self.rooms:
            if r.id == rid:
                return r
        raise WorkshopError(f"There is no room \"{rid}\".")

    def opening(self, oid: str) -> Opening:
        for o in self.openings:
            if o.id == oid:
                return o
        raise WorkshopError(f"There is no opening \"{oid}\".")

    def wall_between(self, a: str, b: str) -> Wall | None:
        for w in self.walls:
            if (w.a, w.b) in ((a, b), (b, a)):
                return w
        return None

    def length(self, wid: str) -> float:
        """A wall's length along its centre line (along the arc for a curved wall)."""
        w = self.wall(wid)
        return _arc_length(self.nodes[w.a], self.nodes[w.b], w.bulge)

    def new_id(self, prefix: str) -> str:
        used = self._ids()
        n = 1
        while f"{prefix}{n}" in used:
            n += 1
        return f"{prefix}{n}"

    # -- edits (what drawing in the tab does) ----------------------------------------------------------------------
    def _ids(self) -> set:
        return {x.id for x in self.walls + self.rooms + self.openings + self.columns} | set(self.nodes)

    def add_node(self, x: float, y: float, nid: str | None = None) -> str:
        if not (_is_num(x) and _is_num(y)):
            raise WorkshopError("A corner needs a place: two numbers.")
        if nid is not None and not (isinstance(nid, str) and nid):
            raise WorkshopError("A corner's id is text.")
        nid = nid or self.new_id("n")
        if nid in self._ids():
            raise WorkshopError(f"There is a \"{nid}\" already.")
        self.nodes[nid] = (float(x), float(y))
        return nid

    def node_at(self, x: float, y: float, reach: float = 0.05) -> str:
        """The corner at this point, made when there is none within ``reach``."""
        if not (_is_num(x) and _is_num(y) and _is_num(reach)):
            raise WorkshopError("A corner needs a place: two numbers.")
        best, bd = None, reach
        for k, p in self.nodes.items():
            p = _place(p)
            if p is None:
                continue
            d = math.hypot(p[0] - x, p[1] - y)
            if d <= bd:
                best, bd = k, d
        return best if best is not None else self.add_node(x, y)

    def _new(self, cls, what: str, settings: dict, **given):
        """A new wall or opening from the helper's own arguments and the caller's settings – refused in words."""
        known = set(_SETTINGS[cls.__name__]) - set(given)
        for k in settings:
            if k not in known and k != "id":
                raise WorkshopError(f"{what} has no setting \"{k}\".")
        oid = settings.get("id")
        if oid is not None and not (isinstance(oid, str) and oid):
            raise WorkshopError(f"{what}'s id is text.")
        if oid is not None and oid in self._ids():
            raise WorkshopError(f"There is a \"{oid}\" already.")
        obj = cls(**{**settings, **given, "id": oid or self.new_id("w" if cls is Wall else "o")})
        _accept(obj, what)
        for k in _SETTINGS[cls.__name__]:
            v = getattr(obj, k)
            if isinstance(v, int) and not isinstance(v, bool):
                setattr(obj, k, float(v))
        return obj

    def add_wall(self, a: str, b: str, thickness: float = 0.30, sync: bool = True, **settings) -> Wall:
        if not (isinstance(a, str) and isinstance(b, str)) or a not in self.nodes or b not in self.nodes:
            raise WorkshopError("A wall runs between two corners that are there.")
        if a == b:
            raise WorkshopError("A wall needs two different corners.")
        w = self._new(Wall, "A wall", settings, a=a, b=b, thickness=thickness)
        self.walls.append(w)
        if sync:
            self.sync_rooms()
        return w

    def add_opening(self, wall: str, at: float, kind: str = "door", **settings) -> Opening:
        if not isinstance(kind, str) or kind not in OPENINGS:
            raise WorkshopError(f"\"{kind}\" is not a kind of opening ({', '.join(OPENINGS)}).")
        self.wall(wall)
        k = OPENINGS[kind]
        for key, v in (("width", k.width), ("height", k.height), ("sill", k.sill)):
            settings.setdefault(key, v)
        o = self._new(Opening, "An opening", settings, wall=wall, at=at, kind=kind)
        self.openings.append(o)
        return o

    def move_node(self, nid: str, x: float, y: float) -> None:
        if nid not in self.nodes:
            raise WorkshopError(f"There is no corner \"{nid}\".")
        if not (_is_num(x) and _is_num(y)):
            raise WorkshopError("A corner needs a place: two numbers.")
        self.nodes[nid] = (float(x), float(y))

    def remove_wall(self, wid: str, sync: bool = True) -> None:
        w = self.wall(wid)
        self.walls.remove(w)
        self.openings = [o for o in self.openings if o.wall != wid]
        for k in (w.a, w.b):
            if not any(k in (v.a, v.b) for v in self.walls):
                self.nodes.pop(k, None)
        if sync:
            self.sync_rooms()

    def remove_node(self, nid: str) -> None:
        if nid not in self.nodes:
            raise WorkshopError(f"There is no corner \"{nid}\".")
        for w in [w for w in self.walls if nid in (w.a, w.b)]:
            self.remove_wall(w.id, sync=False)
        self.nodes.pop(nid, None)
        self.sync_rooms()

    def split_wall(self, wid: str, at: float) -> str:
        """A new corner on a straight wall, ``at`` metres from its corner a; its openings stay where they are.
        Returns the new corner's id."""
        w = self.wall(wid)
        if not _is_num(at):
            raise WorkshopError("The new corner needs a place along the wall: a number.")
        if _wrong(w) or _place(self.nodes.get(w.a)) is None or _place(self.nodes.get(w.b)) is None:
            raise WorkshopError("This wall cannot be split: one of its settings is not a number.")
        if abs(w.bulge) > EPS:
            raise WorkshopError("A curved wall cannot be split yet – make it straight first.")
        (ax, ay), (bx, by) = self.nodes[w.a], self.nodes[w.b]
        L = math.hypot(bx - ax, by - ay)
        if not MIN_WALL <= at <= L - MIN_WALL:
            raise WorkshopError("The new corner is too close to an end of the wall.")
        for o in self.openings:
            if o.wall == wid and not _wrong(o) and o.at - o.width / 2 - EPS < at < o.at + o.width / 2 + EPS:
                raise WorkshopError(f"The new corner would lie in the {_opening_words(self, o)} of this wall. "
                                    f"Move the opening or pick another place.")
        nid = self.add_node(ax + (bx - ax) * at / L, ay + (by - ay) * at / L)
        new = Wall(self.new_id("w"), nid, w.b, w.thickness, 0.0, w.height, w.plinth, w.material, w.lining,
                   dict(w.more))
        w.b = nid
        self.walls.insert(self.walls.index(w) + 1, new)
        for o in self.openings:
            if o.wall == wid and _is_num(o.at) and o.at > at:
                o.wall, o.at = new.id, o.at - at
        if self.cranes:                                    # task 0626b: a jib on it, a semi-gantry's beam
            from . import workshop_stands
            workshop_stands.wall_split(self, wid, new.id, at)
        self.sync_rooms()
        return nid

    def sync_rooms(self) -> list:
        """Bring ``rooms`` in line with the closed faces of the walls: a face keeps the settings of the room it
        shares the most corners with, a new face gets a copy of its nearest room's settings (or the defaults), a
        room whose face is gone is dropped. Returns the rooms."""
        topo = _Topo(self)
        out, used = [], set()
        for sh in topo.shapes:
            r = sh.room
            if sh.made:
                n = 1
                taken = used | {x.id for x in self.walls + self.rooms + self.openings + self.columns} | set(self.nodes)
                while f"r{n}" in taken:
                    n += 1
                r.id = f"r{n}"
                if not r.name:
                    r.name = f"Room {len(out) + 1}"
            r.nodes = tuple(k for k in sh.keys if not isinstance(k, tuple))
            used.add(r.id)
            out.append(r)
        self.rooms = out
        return out


# What each setting holds: "num" a number, "opt" a number or None, "text", "bool", "int" a whole number, "ridge",
# or the choices it takes. One table for reading a dict, for the editing helpers, for the checks and for building.
LIMIT = 1e6                         # no number in a workshop is larger than this (metres, degrees)
_SETTINGS = {
    "Wall": {"a": "text", "b": "text", "thickness": "num", "bulge": "num", "height": "opt", "plinth": "opt",
             "material": "text", "lining": "text"},
    "Room": {"name": "text", "eaves": "num", "roof": ROOFS, "pitch": "num", "ridge": "ridge", "roof_lights": "int",
             "light_width": "opt", "parapet": "opt", "overhang": "opt", "roof_material": "text", "floor": "text",
             "columns": COLUMN_LAYOUTS, "column_bay": "opt", "column_across": "opt", "column_section": "text",
             "lamps": LAMP_KINDS, "lamp_spacing": "opt", "lamp_drop": "opt",
             "teeth": "int", "glazing": "num", "saw_flip": "bool", "steel": STEELS,
             "spans": "int", "ridge_at": RIDGES_AT, "gutters": GUTTERS, "level": "num"},
    "Opening": {"wall": "text", "at": "num", "width": "num", "height": "num", "sill": "num", "kind": tuple(OPENINGS),
                "open": "num", "flip": "bool", "material": "text"},
    "Column": {"x": "num", "y": "num", "section": "text", "height": "opt", "turn": "num"},
}
_SAFE = {"eaves": 6.0, "pitch": 6.0, "thickness": 0.3, "bulge": 0.0, "roof": "flat", "ridge": "long", "columns": "none",
         "lamps": "none", "kind": "door", "flip": False, "teeth": 0, "glazing": 70.0, "saw_flip": False,
         "steel": "none", "spans": 1, "ridge_at": "third", "gutters": "standard", "level": 0.0}        # what building takes for a setting that does not fit
_SETTING_WORDS = {"eaves": "the eaves height", "pitch": "the roof angle", "thickness": "its thickness",
                  "bulge": "its curve", "height": "its height", "plinth": "the plinth's height",
                  "at": "its place along the wall", "width": "its width", "sill": "its sill height",
                  "open": "how far it stands open", "x": "its place", "y": "its place", "turn": "its turn",
                  "roof_lights": "the number of roof lights", "light_width": "the roof lights' width",
                  "parapet": "the parapet's height", "overhang": "the roof's overhang",
                  "column_bay": "the distance between columns", "column_across": "the distance between columns",
                  "lamp_spacing": "the distance between lamps", "lamp_drop": "how far the lamps hang down",
                  "roof": "the kind of roof", "ridge": "the ridge's direction",
                  "teeth": "the number of teeth", "glazing": "the glazing's angle", "saw_flip": "the glazing's side",
                  "steel": "the roof steel", "spans": "the number of spans", "ridge_at": "the ridge's place",
                  "gutters": "the gutters", "columns": "the columns' layout", "level": "the floor level",
                  "lamps": "the kind of lamp", "kind": "its kind", "flip": "its side"}
_KIND_WORDS = {"num": "a number", "opt": "a number", "int": "a whole number", "text": "text", "bool": "yes or no",
               "ridge": "\"long\", \"short\" or an angle"}


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and -LIMIT <= v <= LIMIT


def _fits(v, kind) -> bool:
    if kind == "num":
        return _is_num(v)
    if kind == "opt":
        return v is None or _is_num(v)
    if kind == "text":
        return isinstance(v, str)
    if kind == "bool":
        return isinstance(v, bool)
    if kind == "int":
        return isinstance(v, int) and not isinstance(v, bool) and -LIMIT <= v <= LIMIT
    if kind == "ridge":
        return v in ("long", "short") if isinstance(v, str) else _is_num(v)
    return isinstance(v, str) and v in kind


def _wrong(obj, loose: bool = True) -> list:
    """The settings of a wall, room, opening or column that do not hold what they should (``loose``: a choice that
    is text but not one of the choices counts as right – ``check`` names it)."""
    out = []
    for k, kind in _SETTINGS[type(obj).__name__].items():
        v = getattr(obj, k, None)
        if not _fits(v, kind) and not (loose and isinstance(kind, tuple) and isinstance(v, str)):
            out.append(k)
    return out


def _setting_words(k: str) -> str:
    return _SETTING_WORDS.get(k, f"the setting \"{k}\"")


def _accept(obj, what: str) -> None:
    """Refuses in words a wall, room, opening or column with a setting that does not hold what it should."""
    for k in _wrong(obj, loose=False):
        kind = _SETTINGS[type(obj).__name__][k]
        if isinstance(kind, tuple):
            raise WorkshopError(f"{what}: {_setting_words(k)} is one of {', '.join(kind)}.")
        raise WorkshopError(f"{what}: {_setting_words(k)} is not {_KIND_WORDS[kind]}.")


def _clean(obj):
    """The thing itself when all its settings hold what they should – else a copy that building can work with, and
    in ``bad`` which settings were replaced."""
    bad = _wrong(obj)
    if not bad:
        return obj
    c = copy.copy(obj)
    spec = _SETTINGS[type(obj).__name__]
    for k in bad:
        kind = spec[k]
        setattr(c, k, _SAFE[k] if k in _SAFE else None if kind == "opt" else "" if kind == "text" else
                False if kind == "bool" else 0 if kind == "int" else math.nan)
    c.bad = bad
    return c


def _sane(ws):
    """The workshop itself when its lists hold what they should – else a copy without what is no wall, room,
    opening or column, or has no text for its id (only code can put such things in; ``left_out`` is then set)."""
    lists, ok = {}, isinstance(getattr(ws, "nodes", None), dict)
    for name, cls in (("walls", Wall), ("rooms", Room), ("openings", Opening), ("columns", Column)):
        lst = getattr(ws, name, None)
        good = [o for o in lst if isinstance(o, cls) and isinstance(o.id, str)] if isinstance(lst, list) else []
        if name == "rooms":
            good = [r for r in good if isinstance(r.nodes, (list, tuple))]
        lists[name] = good
        ok = ok and isinstance(lst, list) and len(good) == len(lst)
    if ok:
        return ws
    c = copy.copy(ws)
    c.nodes = ws.nodes if isinstance(getattr(ws, "nodes", None), dict) else {}
    for name, good in lists.items():
        setattr(c, name, good)
    c.left_out = True
    return c


def _place(p):
    """A corner's place as two numbers, or None."""
    try:
        x, y = p
    except (TypeError, ValueError):
        return None
    return (float(x), float(y)) if _is_num(x) and _is_num(y) else None


def to_data(ws: Workshop) -> dict:
    """The workshop as ONE plain dict (JSON-ready): what a project, a preset and a saved workshop hold."""
    def dump(obj):
        d = {}
        for f in fields(obj):
            if f.name == "more":
                continue
            v = getattr(obj, f.name)
            d[f.name] = list(v) if isinstance(v, tuple) else v
        d.update({k: v for k, v in obj.more.items() if k not in d})
        return d
    data = {"format": FORMAT, "name": ws.name,
            "nodes": {str(k): [float(p[0]), float(p[1])] for k, p in ws.nodes.items()},
            "walls": [dump(w) for w in ws.walls], "rooms": [dump(r) for r in ws.rooms],
            "openings": [dump(o) for o in ws.openings], "columns": [dump(c) for c in ws.columns],
            "mezzanines": list(ws.mezzanines), "cranes": list(ws.cranes), "markings": list(ws.markings),
            "plan": ws.plan, "weather": ws.weather}
    if isinstance(getattr(ws, "yards", None), list) and ws.yards:   # task 0630a: only when there are yards (older dicts stay as they were)
        data["yards"] = [dict(y) if isinstance(y, dict) else y for y in ws.yards]
    data.update({k: v for k, v in ws.more.items() if k not in data})
    return data


def duplicate(ws: Workshop) -> Workshop:
    """What ``from_data(to_data(ws))`` gives for a workshop that was read or stored before, without reading every setting
    again (task 0820c: 200 halls are 2,500 things)."""
    def twin(obj):
        new = copy.copy(obj)
        for k, v in vars(new).items():
            if isinstance(v, (list, tuple)):
                setattr(new, k, tuple(v) if k == "nodes" else list(v))
        new.more = dict(obj.more)
        return new
    new = copy.copy(ws)
    new.nodes = {str(k): (float(p[0]), float(p[1])) for k, p in ws.nodes.items()}
    for name in ("walls", "rooms", "openings", "columns"):
        setattr(new, name, [twin(o) for o in getattr(ws, name)])
    for name in ("mezzanines", "cranes", "markings"):
        setattr(new, name, list(getattr(ws, name)))
    new.yards = [dict(y) if isinstance(y, dict) else y for y in ws.yards] if isinstance(ws.yards, list) else []
    new.more = dict(ws.more)
    return new


def _num(v, what: str, none: bool = False):
    if v is None and none:
        return None
    if not _is_num(v):
        text = repr(v)
        raise WorkshopError(f"{what} is not a number: {text if len(text) <= 40 else text[:37] + '...'}.")
    return float(v)


def _load(cls, d, what: str):
    if not isinstance(d, dict) or "id" not in d:
        raise WorkshopError(f"{what}: an entry without an id.")
    spec = _SETTINGS[cls.__name__]
    known = {f.name for f in fields(cls)} - {"more"}
    kw = {k: v for k, v in d.items() if k in known}
    kw["id"] = str(kw["id"])
    me = f"{what} \"{kw['id']}\""
    for k in ("a", "b", "wall", "kind"):
        if k in kw and k in spec and isinstance(kw[k], (str, int)) and not isinstance(kw[k], bool):
            kw[k] = str(kw[k])
    for k, kind in spec.items():
        if k not in kw:
            continue
        if kind in ("num", "opt"):
            kw[k] = _num(kw[k], f"{me}: {k}", kind == "opt")
        elif not _fits(kw[k], kind) and not (isinstance(kind, tuple) and isinstance(kw[k], str)):
            if isinstance(kind, tuple):
                raise WorkshopError(f"{me}: {_setting_words(k)} is one of {', '.join(kind)}.")
            raise WorkshopError(f"{me}: {_setting_words(k)} is not {_KIND_WORDS[kind]}.")
    try:
        obj = cls(**kw)
    except TypeError:
        raise WorkshopError(f"{me} misses a setting.") from None
    obj.more = {k: v for k, v in d.items() if k not in known}
    return obj


def from_data(data: dict) -> Workshop:
    """A workshop from its dict. Refuses in words (``WorkshopError``) what it cannot read; keeps what it does not
    know (a newer version's extra settings come back out of ``to_data``)."""
    if not isinstance(data, dict):
        raise WorkshopError("This is not a workshop: no settings in it.")
    try:
        return _from_data(data)
    except WorkshopError:
        raise
    except (TypeError, ValueError, AttributeError, KeyError, IndexError, OverflowError, RecursionError):
        raise WorkshopError("This workshop's settings cannot be read.") from None


def _from_data(data: dict) -> Workshop:
    fmt = data.get("format", FORMAT)
    if isinstance(fmt, bool) or not isinstance(fmt, int) or fmt < 1:
        raise WorkshopError("This is not a workshop: its format number is missing.")
    if fmt > FORMAT:
        raise WorkshopError(f"This workshop was saved by a newer Fresing Render (workshop format {fmt}, this "
                            f"version reads up to {FORMAT}). Update the app to open it.")
    name = data.get("name", "")
    ws = Workshop(name=name if isinstance(name, str) else "")
    nodes = data.get("nodes", {})
    if not isinstance(nodes, dict):
        raise WorkshopError("This workshop's corners cannot be read.")
    for k, p in nodes.items():
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            raise WorkshopError(f"Corner \"{k}\" has no place.")
        ws.nodes[str(k)] = (_num(p[0], f"Corner \"{k}\": x"), _num(p[1], f"Corner \"{k}\": y"))
    for key in ("walls", "rooms", "openings", "columns", "mezzanines", "cranes", "markings"):
        if not isinstance(data.get(key, []), list):
            raise WorkshopError(f"This workshop's {key} cannot be read.")
    for d in data.get("walls", []):
        w = _load(Wall, d, "Wall")
        if w.a not in ws.nodes or w.b not in ws.nodes:
            raise WorkshopError(f"Wall \"{w.id}\" names a corner that is not there.")
        ws.walls.append(w)
    if len({w.id for w in ws.walls}) != len(ws.walls):
        raise WorkshopError("Two walls in this workshop have the same id.")
    for d in data.get("rooms", []):
        r = _load(Room, d, "Room")
        if isinstance(r.nodes, str) or not isinstance(r.nodes, (list, tuple)):
            raise WorkshopError(f"Room \"{r.id}\": its corners cannot be read.")
        r.nodes = tuple(str(k) for k in r.nodes)
        if not isinstance(r.ridge, str):
            r.ridge = float(r.ridge)
        if r.roof not in ROOFS:
            raise WorkshopError(f"Room \"{r.id}\": \"{r.roof}\" is not a kind of roof ({', '.join(ROOFS)}).")
        ws.rooms.append(r)
    walls = {w.id for w in ws.walls}
    for d in data.get("openings", []):
        o = _load(Opening, d, "Opening")
        if o.wall not in walls:
            raise WorkshopError(f"Opening \"{o.id}\" names a wall that is not there.")
        if o.kind not in OPENINGS:
            raise WorkshopError(f"Opening \"{o.id}\": \"{o.kind}\" is not a kind of opening.")
        ws.openings.append(o)
    for d in data.get("columns", []):
        ws.columns.append(_load(Column, d, "Column"))
    ids = [x.id for x in ws.walls + ws.rooms + ws.openings + ws.columns]
    if len(set(ids)) != len(ids):
        raise WorkshopError("Two things in this workshop have the same id.")
    ws.mezzanines = list(data.get("mezzanines", []))
    ws.cranes = list(data.get("cranes", []))
    ws.markings = list(data.get("markings", []))
    ws.plan = data.get("plan")
    weather = data.get("weather", "used")             # task 0621a; an older dict has none: "used"
    if weather not in WEATHERS:
        raise WorkshopError(f"This workshop's weather is one of {', '.join(WEATHERS)}, not \"{weather}\".")
    ws.weather = weather
    ws.yards = _load_yards(data.get("yards", []))     # task 0630a
    known = {"format", "name", "nodes", "walls", "rooms", "openings", "columns", "mezzanines", "cranes", "markings",
             "plan", "weather", "yards"}
    ws.more = {k: v for k, v in data.items() if k not in known}
    return ws


YARD_SURFACES = ("concrete", "asphalt", "gravel")     # task 0630a: a yard's surface (gravel = paint on the ground only)


def _load_yards(raw) -> list:
    """The yards of a dict (task 0630a), each a plain dict ``{"id", "points": [[x, y], …], "surface", "plane": [c, gx,
    gy]}`` (its top z = c + gx·x + gy·y); refused in words when one cannot be read. Other keys of a yard are kept."""
    if not isinstance(raw, list):
        raise WorkshopError("This workshop's yards cannot be read.")
    out, seen = [], set()
    for d in raw:
        if not isinstance(d, dict) or not isinstance(d.get("id"), str) or not d["id"]:
            raise WorkshopError("Yard: an entry without an id.")
        me = f"Yard \"{d['id']}\""
        if d["id"] in seen:
            raise WorkshopError(f"Two yards are called \"{d['id']}\".")
        seen.add(d["id"])
        pts = d.get("points")
        if not isinstance(pts, (list, tuple)) or len(pts) < 3 or len(pts) > 10000:
            raise WorkshopError(f"{me}: its corners cannot be read (it needs at least 3).")
        clean = []
        for p in pts:
            if not isinstance(p, (list, tuple)) or len(p) != 2:
                raise WorkshopError(f"{me}: its corners cannot be read.")
            clean.append([_num(p[0], f"{me}: a corner"), _num(p[1], f"{me}: a corner")])
        surface = d.get("surface", "concrete")
        if surface not in YARD_SURFACES:
            raise WorkshopError(f"{me}: its surface is one of {', '.join(YARD_SURFACES)}.")
        plane = d.get("plane", [0.0, 0.0, 0.0])
        if not isinstance(plane, (list, tuple)) or len(plane) != 3:
            raise WorkshopError(f"{me}: its plane is three numbers (height, slope along x, slope along y).")
        y = dict(d)
        y.update(points=clean, surface=surface, plane=[_num(v, f"{me}: its plane") for v in plane])
        out.append(y)
    return out


# ----------------------------------------------------------------------------------------------------------------------
# meshes
# ----------------------------------------------------------------------------------------------------------------------

class Part:
    """One mesh of the workshop. Faces do not share points: face ``i`` has ``N[i]`` corners, taken in order from
    ``V`` (x, y, z) and ``UV`` (u, v in metres). ``K[i]`` is its surface kind (``KINDS``), ``M[i]`` its material
    choice ("" = the kind's default). Every face is flat and convex, its corners counter-clockwise seen from outside.
    ``group`` says what it belongs to: walls, roof, floor, openings, frame, lamps, trim."""

    __slots__ = ("name", "group", "V", "UV", "N", "K", "M")

    def __init__(self, name: str = "", group: str = ""):
        self.name, self.group = name, group
        self.V, self.UV, self.N, self.K, self.M = [], [], [], [], []

    def lift(self, dz: float) -> "Part":
        """Every point ``dz`` higher (task 0630a: a building's floor level); the UVs stay – a look stands on its floor."""
        if dz:
            self.V = [(x, y, z + dz) for x, y, z in self.V]
        return self

    # -- adding faces ----------------------------------------------------------------------------------------------
    def poly(self, pts, uvs, kind: str, m: str = "") -> None:
        self.V.extend(pts)
        self.UV.extend(uvs)
        self.N.append(len(pts))
        self.K.append(kind)
        self.M.append(m)

    def wallrect(self, p, q, z0: float, z1: float, up: float, uq: float, kind: str, m: str = "") -> None:
        """An upright rectangle from floor point p to q, seen from the right of p -> q; u runs up -> uq, v = z."""
        if z1 - z0 < EPS:
            return
        px, py = p
        qx, qy = q
        self.V += ((px, py, z0), (qx, qy, z0), (qx, qy, z1), (px, py, z1))
        self.UV += ((up, z0), (uq, z0), (uq, z1), (up, z1))
        self.N.append(4)
        self.K.append(kind)
        self.M.append(m)

    def flat(self, pts, z: float, kind: str, m: str = "", up: bool = True, o=(0.0, 0.0), u=(1.0, 0.0),
             u0: float = 0.0) -> None:
        """A level polygon (counter-clockwise seen from above), facing up or down; UV = metres along ``u`` from
        ``o`` and across it."""
        if len(pts) < 3:
            return
        ox, oy = o
        ux, uy = u
        if not up:
            pts = pts[::-1]
        self.V += [(x, y, z) for x, y in pts]
        self.UV += [((x - ox) * ux + (y - oy) * uy + u0, (y - oy) * ux - (x - ox) * uy) for x, y in pts]
        self.N.append(len(pts))
        self.K.append(kind)
        self.M.append(m)

    def auto(self, pts, kind: str, m: str = "") -> None:
        """A flat polygon anywhere in space; its UVs lie in its own plane: u along its first edge."""
        (x0, y0, z0), (x1, y1, z1) = pts[0], pts[1]
        ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
        L = math.sqrt(ux * ux + uy * uy + uz * uz)
        if L < 1e-12:
            return
        ux, uy, uz = ux / L, uy / L, uz / L
        nx = ny = nz = 0.0
        for k in range(2, len(pts)):
            ax, ay, az = pts[k][0] - x0, pts[k][1] - y0, pts[k][2] - z0
            nx, ny, nz = uy * az - uz * ay, uz * ax - ux * az, ux * ay - uy * ax
            if nx * nx + ny * ny + nz * nz > 1e-18:
                break
        n = math.sqrt(nx * nx + ny * ny + nz * nz)
        if n < 1e-12:
            return
        nx, ny, nz = nx / n, ny / n, nz / n
        vx, vy, vz = ny * uz - nz * uy, nz * ux - nx * uz, nx * uy - ny * ux
        self.V += [tuple(p) for p in pts]
        self.UV += [((p[0] - x0) * ux + (p[1] - y0) * uy + (p[2] - z0) * uz,
                     (p[0] - x0) * vx + (p[1] - y0) * vy + (p[2] - z0) * vz) for p in pts]
        self.N.append(len(pts))
        self.K.append(kind)
        self.M.append(m)

    def prism(self, poly, z0: float, z1: float, side: str | None, top: str | None = None, bottom: str | None = None,
              m: str = "") -> None:
        """An upright prism over a convex floor polygon (counter-clockwise)."""
        if len(poly) < 3 or z1 - z0 < EPS:
            return
        if top:
            self.flat(poly, z1, top, m)
        if bottom:
            self.flat(poly, z0, bottom, m, up=False)
        if side:
            u = 0.0
            for i in range(len(poly)):
                p, q = poly[i], poly[(i + 1) % len(poly)]
                L = math.hypot(q[0] - p[0], q[1] - p[1])
                if L > EPS:
                    self.wallrect(p, q, z0, z1, u, u + L, side, m)
                u += L

    def box(self, c, d, length: float, width: float, z0: float, z1: float, kind: str, m: str = "",
            top: str | None = "", bottom: str | None = "") -> None:
        """An upright box round floor point c: ``length`` along the direction d, ``width`` across it."""
        (cx, cy), (dx, dy) = c, d
        a, b = length / 2, width / 2
        poly = [(cx - dx * a + dy * b, cy - dy * a - dx * b), (cx + dx * a + dy * b, cy + dy * a - dx * b),
                (cx + dx * a - dy * b, cy + dy * a + dx * b), (cx - dx * a - dy * b, cy - dy * a + dx * b)]
        self.prism(poly, z0, z1, kind, kind if top == "" else top, kind if bottom == "" else bottom, m)

    def beam(self, p0, p1, w: float, h: float, kind: str, up=(0.0, 0.0, 1.0), m: str = "", ends: bool = True) -> None:
        """A box beam from p0 to p1, ``w`` wide and ``h`` high (h along ``up``, made square to the beam)."""
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        if L < 1e-9:
            return
        dx, dy, dz = dx / L, dy / L, dz / L
        ux, uy, uz = up
        k = ux * dx + uy * dy + uz * dz
        ux, uy, uz = ux - dx * k, uy - dy * k, uz - dz * k
        n = math.sqrt(ux * ux + uy * uy + uz * uz)
        if n < 1e-6:
            ux, uy, uz = (1.0, 0.0, 0.0) if abs(dx) < 0.9 else (0.0, 1.0, 0.0)
            k = ux * dx + uy * dy + uz * dz
            ux, uy, uz = ux - dx * k, uy - dy * k, uz - dz * k
            n = math.sqrt(ux * ux + uy * uy + uz * uz)
        ux, uy, uz = ux / n, uy / n, uz / n
        sx, sy, sz = dy * uz - dz * uy, dz * ux - dx * uz, dx * uy - dy * ux
        q = ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))
        a = [(p0[0] + sx * x + ux * y, p0[1] + sy * x + uy * y, p0[2] + sz * x + uz * y) for x, y in q]
        b = [(p[0] + dx * L, p[1] + dy * L, p[2] + dz * L) for p in a]
        v = 0.0
        for i in range(4):
            j = (i + 1) % 4
            e = w if i % 2 == 0 else h
            self.V += (a[i], b[i], b[j], a[j])
            self.UV += ((0.0, v), (L, v), (L, v + e), (0.0, v + e))
            self.N.append(4)
            self.K.append(kind)
            self.M.append(m)
            v += e
        if ends:
            self.auto(a, kind, m)
            self.auto(b[::-1], kind, m)

    def tube(self, p0, p1, r: float, kind: str, n: int = 8, m: str = "", caps: bool = True, r1: float | None = None,
             cap0: str | None = None, cap1: str | None = None) -> None:
        """A round bar from p0 to p1 with ``n`` flat sides (radius ``r`` at p0, ``r1`` at p1: a cone piece)."""
        r1 = r if r1 is None else r1
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        if L < 1e-9:
            return
        dx, dy, dz = dx / L, dy / L, dz / L
        if abs(dz) < 0.9:
            ax, ay, az = dy, -dx, 0.0
        else:
            ax, ay, az = 0.0, dz, -dy
        k = math.sqrt(ax * ax + ay * ay + az * az)
        ax, ay, az = ax / k, ay / k, az / k
        bx, by, bz = dy * az - dz * ay, dz * ax - dx * az, dx * ay - dy * ax
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        A = [(p0[0] + r * (ax * c + bx * s), p0[1] + r * (ay * c + by * s), p0[2] + r * (az * c + bz * s))
             for c, s in ring]
        B = [(p1[0] + r1 * (ax * c + bx * s), p1[1] + r1 * (ay * c + by * s), p1[2] + r1 * (az * c + bz * s))
             for c, s in ring]
        for i in range(n):
            j = (i + 1) % n
            self.auto((A[i], A[j], B[j], B[i]), kind, m)
        if caps:
            if r > 1e-9:
                self.auto(A[::-1], cap0 or kind, m)
            if r1 > 1e-9:
                self.auto(B, cap1 or kind, m)

    def add(self, other: "Part") -> None:
        self.V += other.V
        self.UV += other.UV
        self.N += other.N
        self.K += other.K
        self.M += other.M

    # -- reading ---------------------------------------------------------------------------------------------------
    def faces(self):
        """Every face as (points, uvs, kind, material choice)."""
        i = 0
        for n, k, m in zip(self.N, self.K, self.M):
            yield self.V[i:i + n], self.UV[i:i + n], k, m
            i += n

    def tris(self) -> int:
        return sum(self.N) - 2 * len(self.N)

    def kinds(self) -> set:
        return set(self.K)

    def bounds(self):
        """((x0, y0, z0), (x1, y1, z1)), or None for an empty part."""
        if not self.V:
            return None
        xs, ys, zs = zip(*self.V)
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def arrays(self) -> dict:
        """The mesh as NumPy arrays, ready for ``foreach_set``: ``co`` (n, 3) float32, ``uv`` (n, 2) float32,
        ``loop_total`` / ``loop_start`` int32 per face, ``kind`` int32 per face (index into ``KIND_IDS``),
        ``slot`` int32 per face (index into ``slots``: the (kind, material choice) pairs this part uses)."""
        import numpy as np
        total = np.asarray(self.N, np.int32)
        start = np.zeros(len(self.N), np.int32)
        if len(self.N) > 1:
            np.cumsum(total[:-1], out=start[1:])
        slots, index = [], {}
        slot = np.empty(len(self.N), np.int32)
        for i, km in enumerate(zip(self.K, self.M)):
            j = index.get(km)
            if j is None:
                j = index[km] = len(slots)
                slots.append(km)
            slot[i] = j
        return {"co": np.asarray(self.V, np.float32).reshape(-1, 3), "uv": np.asarray(self.UV, np.float32).reshape(-1, 2),
                "loop_total": total, "loop_start": start,
                "kind": np.asarray([KIND_INDEX[k] for k in self.K], np.int32), "slot": slot, "slots": slots}


# ----------------------------------------------------------------------------------------------------------------------
# small geometry on the floor
# ----------------------------------------------------------------------------------------------------------------------

def _area(poly) -> float:
    s = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i - 1]
        x1, y1 = poly[i]
        s += x0 * y1 - x1 * y0
    return s / 2


def _point_in(poly, x: float, y: float) -> bool:
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def _seg_dist(x, y, ax, ay, bx, by) -> float:
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-18 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
    return math.hypot(x - ax - dx * t, y - ay - dy * t)


def _clip(poly, nx: float, ny: float, lo: float, hi: float) -> list:
    """The part of a convex polygon with lo <= p·n <= hi."""
    def cut(pts, sign, lim):
        out = []
        m = len(pts)
        for i in range(m):
            a, b = pts[i], pts[(i + 1) % m]
            fa = sign * (a[0] * nx + a[1] * ny - lim)
            fb = sign * (b[0] * nx + b[1] * ny - lim)
            if fa >= 0:
                out.append(a)
            if (fa >= 0) != (fb >= 0):
                t = fa / (fa - fb)
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        return out
    p = list(poly)
    if lo > -math.inf:
        p = cut(p, 1.0, lo)
    if hi < math.inf and len(p) >= 3:
        p = cut(p, -1.0, hi)
    if len(p) < 3 or abs(_area(p)) < 1e-9:
        return []
    return _tidy(p)


def _tidy(poly, tol: float = 1e-7) -> list:
    """Without points that repeat the one before."""
    out = []
    for p in poly:
        if not out or abs(p[0] - out[-1][0]) > tol or abs(p[1] - out[-1][1]) > tol:
            out.append(p)
    while len(out) > 1 and abs(out[0][0] - out[-1][0]) <= tol and abs(out[0][1] - out[-1][1]) <= tol:
        out.pop()
    return out


def _is_convex(poly) -> bool:
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i - 1]
        bx, by = poly[i]
        cx, cy = poly[(i + 1) % n]
        if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) < -1e-9:
            return False
    return True


def _triangles(poly) -> list:
    """A simple polygon (counter-clockwise; may touch itself along a bridge) cut into triangles by its ears."""
    pts = list(poly)
    idx = list(range(len(pts)))
    out = []
    guard = 0
    while len(idx) > 3 and guard < 4 * len(pts) + 8:
        guard += 1
        m = len(idx)
        done = False
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
            (ax, ay), (bx, by), (cx, cy) = pts[i0], pts[i1], pts[i2]
            cr = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
            if abs(cr) <= 1e-12:                     # a straight corner: drop the point
                del idx[k]
                done = True
                break
            if cr < 0:
                continue
            ear = True
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                px, py = pts[j]
                if (abs(px - ax) < 1e-9 and abs(py - ay) < 1e-9) or (abs(px - bx) < 1e-9 and abs(py - by) < 1e-9) \
                        or (abs(px - cx) < 1e-9 and abs(py - cy) < 1e-9):
                    continue
                d1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
                d2 = (cx - bx) * (py - by) - (cy - by) * (px - bx)
                d3 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx)
                if d1 > 1e-12 and d2 > 1e-12 and d3 > 1e-12:
                    ear = False
                    break
            if ear:
                out.append([pts[i0], pts[i1], pts[i2]])
                del idx[k]
                done = True
                break
        if not done:
            break
    if len(idx) >= 3:
        for k in range(1, len(idx) - 1):             # what is left (a triangle, or a fan when no ear was found)
            tri = [pts[idx[0]], pts[idx[k]], pts[idx[k + 1]]]
            if abs(_area(tri)) > 1e-12:
                out.append(tri if _area(tri) > 0 else tri[::-1])
    return out


def _convex_pieces(poly) -> list:
    poly = _tidy(poly)
    if len(poly) < 3:
        return []
    if _area(poly) < 0:
        poly = poly[::-1]
    return [poly] if _is_convex(poly) else _triangles(poly)


def _with_holes(outer, holes) -> list:
    """One outline that goes round the outer polygon and every hole (a bridge to each hole, there and back)."""
    poly = list(outer)
    for hole in holes:
        hole = list(hole)
        if _area(hole) > 0:
            hole = hole[::-1]
        best = None
        for i, (px, py) in enumerate(poly):
            for j, (hx, hy) in enumerate(hole):
                d = (px - hx) ** 2 + (py - hy) ** 2
                if best is None or d < best[0]:
                    best = (d, i, j)
        _d, i, j = best
        poly = poly[:i + 1] + hole[j:] + hole[:j + 1] + poly[i:]
    return poly


def _offset(poly, ext) -> tuple:
    """A counter-clockwise polygon grown by ``ext[i]`` at edge i (poly[i] -> poly[i + 1]); less than 0 shrinks.
    Returns (points, spans): spans[i] = the indices of edge i's first and last point in ``points``."""
    n = len(poly)
    dirs = []
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        L = math.hypot(bx - ax, by - ay)
        dirs.append(((bx - ax) / L, (by - ay) / L) if L > 1e-12 else (1.0, 0.0))
    pts, first, last = [], [0] * n, [0] * n
    for i in range(n):
        (d0x, d0y), (d1x, d1y) = dirs[i - 1], dirs[i]
        e0, e1 = ext[i - 1], ext[i]
        px, py = poly[i]
        p1 = (px + d0y * e0, py - d0x * e0)
        p2 = (px + d1y * e1, py - d1x * e1)
        cr = d0x * d1y - d0y * d1x
        one = None
        if abs(cr) > 1e-9:
            t = ((p2[0] - p1[0]) * d1y - (p2[1] - p1[1]) * d1x) / cr
            c = (p1[0] + d0x * t, p1[1] + d0y * t)
            if math.hypot(c[0] - px, c[1] - py) <= 8.0 * max(abs(e0), abs(e1), 0.05):
                one = c
        elif math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < 1e-9:
            one = p1
        first[i] = len(pts)
        if one is not None:
            pts.append(one)
        else:
            pts += [p1, p2]
        last[i] = len(pts) - 1
    return pts, [(last[i], first[(i + 1) % n]) for i in range(n)]


def _arc_points(a, b, bulge: float) -> list:
    """The points of a wall's centre line: its two ends, and for a curved wall the points between along the arc."""
    if abs(bulge) < 1e-9:
        return [a, b]
    bulge = max(-BULGE_MAX, min(BULGE_MAX, bulge))
    dx, dy = b[0] - a[0], b[1] - a[1]
    chord = math.hypot(dx, dy)
    if chord < 1e-9:
        return [a, b]
    ang = 4 * math.atan(bulge)
    r = chord / (2 * math.sin(abs(ang) / 2))
    h = math.sqrt(max(r * r - chord * chord / 4, 0.0))
    s = 1.0 if bulge > 0 else -1.0
    if abs(ang) > math.pi:
        h = -h
    cx = (a[0] + b[0]) / 2 - s * dy / chord * h
    cy = (a[1] + b[1]) / 2 + s * dx / chord * h
    a0 = math.atan2(a[1] - cy, a[0] - cx)
    step = 2 * math.acos(max(-1.0, 1 - min(ARC_SAG, r * 0.5) / r))
    n = max(2, min(ARC_PIECES, int(math.ceil(abs(ang) / max(step, 1e-3)))))
    out = [a]
    for k in range(1, n):
        t = a0 + ang * k / n
        out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    out.append(b)
    return out


def _arc_length(a, b, bulge: float) -> float:
    chord = math.hypot(b[0] - a[0], b[1] - a[1])
    if abs(bulge) < 1e-9 or chord < 1e-9:
        return chord
    ang = 4 * math.atan(min(abs(bulge), BULGE_MAX))
    return chord / (2 * math.sin(ang / 2)) * ang


# ----------------------------------------------------------------------------------------------------------------------
# the wall graph: pieces, faces, rooms, heights, corners
# ----------------------------------------------------------------------------------------------------------------------

class _Seg:
    """One straight piece of a wall (a straight wall is one piece; a curved wall many)."""
    __slots__ = ("j", "wall", "a", "b", "ax", "ay", "bx", "by", "dx", "dy", "L", "s0", "h", "LA", "RA", "LB", "RB",
                 "capa", "capb")


class _Shape:
    """A room as built: its settings, its outline and what lies round it."""
    __slots__ = ("room", "r", "keys", "hedges", "spurs", "poly", "area", "holes", "inside", "under", "made", "_frame",
                 "topo", "box")
    # room = the settings as the workshop holds them; r = the same, or a copy building can work with (``_clean``);
    # spurs = the half-edges of walls that end inside the room; inside = the room it stands in; under = it stands
    # under another room's roof

    @property
    def frame(self) -> "_Frame":
        if self._frame is None:
            self._frame = _Frame(self)
        return self._frame


class _Frame:
    """A room's own directions: u along the ridge (or its long side), v across; and its roof's heights."""

    def __init__(self, sh: _Shape):
        room, poly = sh.r, sh.poly
        best, e = -1.0, (1.0, 0.0)
        for i in range(len(poly)):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
            L = math.hypot(bx - ax, by - ay)
            if L > best + 1e-9:
                best, e = L, ((bx - ax) / L, (by - ay) / L)
        if e[0] < -1e-9 or (abs(e[0]) <= 1e-9 and e[1] < 0):
            e = (-e[0], -e[1])                           # one direction per line: the roof does not flip
        along = max(p[0] * e[0] + p[1] * e[1] for p in poly) - min(p[0] * e[0] + p[1] * e[1] for p in poly)
        across = max(p[1] * e[0] - p[0] * e[1] for p in poly) - min(p[1] * e[0] - p[0] * e[1] for p in poly)
        if across > along + 1e-6:
            e = (-e[1], e[0]) if e[1] <= 0 else (e[1], -e[0])
        if isinstance(room.ridge, (int, float)) and not isinstance(room.ridge, bool):
            a = math.radians(room.ridge)
            e = (math.cos(a), math.sin(a))
        elif room.ridge == "short":
            e = (-e[1], e[0])
        self.ux, self.uy = e
        self.vx, self.vy = -e[1], e[0]
        us = [p[0] * self.ux + p[1] * self.uy for p in poly]
        vs = [p[0] * self.vx + p[1] * self.vy for p in poly]
        self.umin, self.umax, self.vmin, self.vmax = min(us), max(us), min(vs), max(vs)
        self.vm = (self.vmin + self.vmax) / 2
        self.half = (self.vmax - self.vmin) / 2
        self.kind = room.roof
        lo, hi = PITCH_RANGE.get(room.roof, (0.0, 0.0))
        pitch = min(max(room.pitch, lo), hi) if room.roof in PITCH_RANGE else 0.0
        self.pitch = pitch
        self.tp = math.tan(math.radians(pitch))
        self.cos = math.cos(math.radians(pitch))
        sz = sizes(room.eaves)
        self.th = sz.roof / self.cos                     # the roof's thickness, measured upright
        self.base = room.eaves - (SINK if room.roof in PITCH_RANGE else 0.0)
        # where the roof's slope changes across the room: the ridge, or a saw-tooth's peaks and valleys (task 0624)
        self.breaks = [self.vm] if room.roof == "pitched" else []
        if room.roof == "sawtooth":
            span = self.vmax - self.vmin
            n = int(room.teeth) if isinstance(room.teeth, int) and room.teeth > 0 else max(1, round(span / TOOTH))
            n = max(1, min(n, 40))
            g = min(max(room.glazing, GLAZING_RANGE[0]), GLAZING_RANGE[1])
            self.tw = span / n                               # one tooth's width across the room
            self.tg = math.tan(math.radians(g))
            # the slope rises over (tw - gw), the glazing drops over gw: h = (tw - gw) * tp = gw * tg
            self.gw = self.tw * self.tp / (self.tp + self.tg)
            self.th_saw = (self.tw - self.gw) * self.tp      # a tooth's height
            self.flip = bool(room.saw_flip)
            self.teeth = n
            for i in range(n):
                a = self.vmin + i * self.tw
                self.breaks += [a + self.tw - self.gw] if not self.flip else [a + self.gw]
                if i:
                    self.breaks.append(a)
            self.breaks.sort()
        self.prof = None                                 # task 0820a: a roof of core/workshop_roofs.py
        if room.roof != "open":
            from . import workshop_roofs as _roofs
            if _roofs.takes(room):
                self.prof = _roofs.Profile(self, room)
                self.breaks = self.prof.breaks

    def tooth(self, v: float) -> tuple:
        """A saw-tooth roof: (the tooth's start, how far into it v lies, measured from its low end)."""
        k = min(max(int((v - self.vmin) / self.tw), 0), self.teeth - 1)
        a = self.vmin + k * self.tw
        return a, (v - a) if not self.flip else (a + self.tw - v)

    def under(self, v: float) -> float:
        """The height of the roof's underside at v across the room (a hipped roof: away from its two ends)."""
        if self.prof is not None:
            return self.base + self.prof.height(v)
        if self.kind == "sawtooth":
            _a, s = self.tooth(v)
            rise = self.tw - self.gw
            s = min(max(s, 0.0), self.tw)
            return self.base + (s * self.tp if s <= rise else (self.tw - s) * self.tg)
        if self.kind == "pitched":
            return self.base + self.tp * (self.half - abs(v - self.vm))
        if self.kind == "mono":
            return self.base + self.tp * (v - self.vmin)
        return self.base

    def under_uv(self, u: float, v: float) -> float:
        """The roof's underside at (u, v) in the room's own frame – a hipped roof falls towards its ends too."""
        if self.prof is not None:
            return self.base + self.prof.at(u, v)
        return self.under(v)

    def under_at(self, x: float, y: float) -> float:
        return self.under_uv(x * self.ux + y * self.uy, x * self.vx + y * self.vy)


class _Topo:
    """Everything worked out from the walls, once per call."""

    def __init__(self, ws: Workshop):
        self.ws = ws = _sane(ws)
        self.P = P = {}
        for k, p in ws.nodes.items():
            p = _place(p)
            if p is not None:
                P[k] = p
        self.segs = segs = []
        self.of_wall = {}                 # wall id -> its pieces' indices
        self.walls = {}                   # wall id -> the wall (``_clean``)
        self.unbuilt = []                 # walls that cannot be drawn: (wall, why)
        self.all_walls = [_clean(w) for w in ws.walls]
        self.openings = []                # the openings that can be built (``_clean``: all their numbers are numbers)
        self.bad_openings = []
        for o in ws.openings:
            (self.bad_openings if _wrong(o) else self.openings).append(o)
        self.columns = [c for c in ws.columns if not _wrong(c)]
        for w in self.all_walls:
            if w.id in self.walls:
                self.unbuilt.append((w, "id"))
                continue
            if w.a not in P or w.b not in P:
                self.unbuilt.append((w, "corner"))
                continue
            if not w.thickness > 1e-4:
                self.unbuilt.append((w, "thin"))
                continue
            pts = _arc_points(P[w.a], P[w.b], w.bulge) if w.a != w.b else []
            if len(pts) < 2 or _arc_length(P[w.a], P[w.b], w.bulge) < 1e-4:
                self.unbuilt.append((w, "short"))
                continue
            ids = [w.a] + [(w.id, k) for k in range(1, len(pts) - 1)] + [w.b]
            for k in range(1, len(pts) - 1):
                P[ids[k]] = pts[k]
            mine, s0 = [], 0.0
            for k in range(len(pts) - 1):
                (ax, ay), (bx, by) = pts[k], pts[k + 1]
                L = math.hypot(bx - ax, by - ay)
                s = _Seg()
                s.j, s.wall, s.a, s.b = len(segs), w, ids[k], ids[k + 1]
                s.ax, s.ay, s.bx, s.by, s.L = ax, ay, bx, by, L
                s.dx, s.dy = (bx - ax) / L, (by - ay) / L
                s.s0, s.h = s0, w.thickness / 2
                s0 += L
                mine.append(s.j)
                segs.append(s)
            self.of_wall[w.id] = mine
            self.walls[w.id] = w
        inc = {}
        for s in segs:
            inc.setdefault(s.a, []).append((math.atan2(s.dy, s.dx), s.j, True))
            inc.setdefault(s.b, []).append((math.atan2(-s.dy, -s.dx), s.j, False))
        for lst in inc.values():
            lst.sort()
        self.inc = inc
        self._faces()
        self._rooms()
        self._levels()
        self._heights()
        self._corners()

    # -- the closed faces of the graph -----------------------------------------------------------------------------
    def _faces(self) -> None:
        segs, inc, P = self.segs, self.inc, self.P
        pos = {(v, j, out): i for v, lst in inc.items() for i, (_a, j, out) in enumerate(lst)}
        seen = set()
        self.loops = loops = []           # (area, [(start corner, (piece, forward))])
        for s in segs:
            for fwd in (True, False):
                if (s.j, fwd) in seen:
                    continue
                loop, h = [], (s.j, fwd)
                while h not in seen:
                    seen.add(h)
                    sj = segs[h[0]]
                    loop.append((sj.a if h[1] else sj.b, h))
                    v = sj.b if h[1] else sj.a
                    lst = inc[v]
                    _a, j2, out2 = lst[pos[(v, h[0], not h[1])] - 1]     # the next wall clockwise: keep left
                    h = (j2, out2)
                loops.append((_area([P[k] for k, _h in loop]), loop))

    def _rooms(self) -> None:
        ws, P = self.ws, self.P
        shapes = []
        for area, loop in self.loops:
            if area <= 1e-6:
                continue
            loop = list(loop)
            spurs = []
            again = True
            while again and len(loop) > 2:           # a wall that ends inside the room: not part of its outline
                again = False
                for i in range(len(loop)):
                    h0, h1 = loop[i][1], loop[(i + 1) % len(loop)][1]
                    if h0[0] == h1[0] and h0[1] != h1[1]:
                        spurs += [h0, h1]
                        for k in sorted((i, (i + 1) % len(loop)), reverse=True):
                            del loop[k]
                        again = True
                        break
            if len(loop) < 3:
                continue
            sh = _Shape()
            sh.spurs, sh.under, sh.r = spurs, False, None
            sh.keys = [k for k, _h in loop]
            sh.hedges = [h for _k, h in loop]
            sh.poly = [P[k] for k in sh.keys]
            sh.box = (min(p[0] for p in sh.poly), min(p[1] for p in sh.poly),
                      max(p[0] for p in sh.poly), max(p[1] for p in sh.poly))
            sh.area, sh.holes, sh.inside, sh.made, sh._frame, sh.topo, sh.room = area, [], None, False, None, self, None
            shapes.append(sh)
        # each face takes the settings of the room it shares the most corners with
        real = [frozenset(k for k in sh.keys if not isinstance(k, tuple)) for sh in shapes]
        pairs, nodes_of, rooms_at = [], {}, {}       # (only rooms that share a corner: a town has thousands, 0863c)
        for ri, r in enumerate(ws.rooms):
            try:
                nodes_of[ri] = set(r.nodes)
            except TypeError:
                continue
            for k in nodes_of[ri]:
                rooms_at.setdefault(k, []).append(ri)
        for fi, rs in enumerate(real):
            for ri in {ri for k in rs for ri in rooms_at.get(k, ())}:
                rn = nodes_of[ri]
                pairs.append((-len(rs & rn) / len(rs | rn), ri, fi))
        pairs.sort()
        taken = set()
        for _score, ri, fi in pairs:
            if shapes[fi].room is None and ri not in taken:
                shapes[fi].room = ws.rooms[ri]
                taken.add(ri)
        for fi, sh in enumerate(shapes):
            if sh.room is None:
                like = next((ws.rooms[ri] for _s, ri, f in pairs if f == fi), None)
                r = Room("r:" + "+".join(sorted(str(k) for k in real[fi])))
                if like is not None:
                    for f in fields(Room):
                        if f.name not in ("id", "nodes", "name", "more"):
                            setattr(r, f.name, getattr(like, f.name))
                r.nodes = tuple(k for k in sh.keys if not isinstance(k, tuple))
                sh.room, sh.made = r, True
        for sh in shapes:
            sh.r = _clean(sh.room)
        place = {}
        for ri, r in enumerate(ws.rooms):
            place.setdefault(id(r), ri)
        shapes.sort(key=lambda sh: place[id(sh.room)] if not sh.made else len(ws.rooms))
        self.shapes = shapes
        self.shape_of = {sh.r.id: sh for sh in shapes}
        self.side = side = {}             # (piece, forward) -> the room on the left of that direction
        for sh in shapes:
            for h in sh.hedges:
                side[h] = sh
            for h in sh.spurs:            # a wall that ends inside the room: the room is on both its sides
                side[h] = sh
        self.around = around = {}         # (piece, forward) -> the room this side stands in (an island's outside)
        for area, loop in self.loops:
            if area > 1e-6 or not shapes:
                continue
            s = self.segs[loop[0][1][0]]
            sg = 1.0 if loop[0][1][1] else -1.0
            x = (s.ax + s.bx) / 2 - s.dy * sg * 1e-3
            y = (s.ay + s.by) / 2 + s.dx * sg * 1e-3
            encl = None
            for sh in shapes:
                x0, y0, x1, y1 = sh.box
                if x0 <= x <= x1 and y0 <= y <= y1 and _point_in(sh.poly, x, y) and (encl is None or sh.area < encl.area):
                    encl = sh
            if encl is None:
                continue
            for _k, h in loop:
                around[h] = encl
                inner = side.get((h[0], not h[1]))
                if inner is not None and inner is not encl:
                    inner.inside = encl
            if area < -1e-6:
                encl.holes.append([P[k] for k, _h in loop])
        for sh in shapes:
            sh.under = self._roofed(sh.inside) is not None

    # -- task 0630a: buildings and their floor levels -------------------------------------------------------------
    def _levels(self) -> None:
        """Rooms that share a wall, and a room standing in another, are one building; its level is its biggest
        room's ``level``. ``building`` = shape -> its building's key (its first room id, sorted), ``blevel`` = key ->
        level, ``room_level`` / ``wall_level`` / ``node_level`` for the parts (a wall of no room, its corners: 0)."""
        shapes = self.shapes
        up = list(range(len(shapes)))
        at = {id(sh): i for i, sh in enumerate(shapes)}

        def find(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i

        def join(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                up[max(ra, rb)] = min(ra, rb)
        for sh in shapes:
            if sh.inside is not None and id(sh.inside) in at:
                join(at[id(sh)], at[id(sh.inside)])
        self.wall_level = {}
        wall_rooms = {wid: self.rooms_at(wid) for wid in self.of_wall}
        for wid, rs in wall_rooms.items():
            for sh in rs[1:]:
                join(at[id(rs[0])], at[id(sh)])
        groups = {}
        for i, sh in enumerate(shapes):
            groups.setdefault(find(i), []).append(sh)
        self.building, self.blevel, self.buildings = {}, {}, {}
        for members in groups.values():
            key = min(sh.r.id for sh in members)
            big = max(members, key=lambda sh: (sh.area, -members.index(sh)))
            lv = big.r.level if _is_num(big.r.level) else 0.0
            self.blevel[key] = float(lv)
            self.buildings[key] = members
            for sh in members:
                self.building[id(sh)] = key
        self.room_level = {sh.r.id: self.blevel[self.building[id(sh)]] for sh in shapes}
        for wid, rs in wall_rooms.items():
            self.wall_level[wid] = self.blevel[self.building[id(rs[0])]] if rs else 0.0
        self.node_level = {}
        for v, lst in self.inc.items():
            lv = [self.wall_level.get(self.segs[j].wall.id, 0.0) for _a, j, _o in lst]
            self.node_level[v] = max(lv, key=abs) if lv else 0.0
        self.any_level = any(v != 0.0 for v in self.blevel.values())

    def level_at(self, x: float, y: float) -> float:
        """The floor level of the building at (x, y): the innermost room holding it, else a room whose outline lies
        within 1 m (a point in a wall), else 0 (the open air)."""
        best = None
        for sh in self.shapes:
            if _point_in(sh.poly, x, y) and (best is None or sh.area < best.area):
                best = sh
        if best is None:
            near = None
            for sh in self.shapes:
                n = len(sh.poly)
                d = min(_seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) for i in range(n))
                if d <= 1.0 and (near is None or d < near[0]):
                    near = (d, sh)
            best = near[1] if near is not None else None
        return self.blevel[self.building[id(best)]] if best is not None else 0.0

    def lift_faces(self, part: Part) -> Part:
        """Each face of ``part`` lifted to the level of the building under its middle (single columns, markings, a
        mezzanine – parts that are not one room's)."""
        if not self.any_level or not part.N:
            return part
        V, out, k = part.V, [], 0
        for n in part.N:
            face = V[k:k + n]
            dz = self.level_at(sum(p[0] for p in face) / n, sum(p[1] for p in face) / n)
            out.extend((x, y, z + dz) for x, y, z in face)
            k += n
        part.V = out
        return part

    @staticmethod
    def _roofed(sh):
        """The room whose roof is over this room: itself, or for a yard the roofed room it stands in (None: the
        open air)."""
        n = 0
        while sh is not None and sh.r.roof == "open" and n < 64:
            sh, n = sh.inside, n + 1
        return sh if sh is not None and sh.r.roof != "open" else None

    def cover(self, h):
        """The roofed room this side of a wall piece stands in (h = (piece, forward): its left side), or None for
        the open air – a yard has no roof."""
        sh = self.side.get(h)
        return self._roofed(sh if sh is not None else self.around.get(h))

    def parapet(self, sh: _Shape) -> float:
        r = sh.r
        if r.roof != "flat":
            return 0.0
        if r.parapet is not None:
            return min(max(0.0, r.parapet), 20.0)
        return 0.0 if sh.under else sizes(r.eaves).parapet

    def par_at(self, sh: _Shape, h) -> float:
        """The parapet a flat roof gets on one wall piece (h = the room's side of it): where the other side is the
        open air, a yard or a lower room."""
        p = self.parapet(sh)
        if p <= 0:
            return 0.0
        other = self.side.get((h[0], not h[1]))
        if other is sh:
            return 0.0
        if other is None or other.r.roof == "open" or other.r.eaves < sh.r.eaves - 0.01:
            return p
        return 0.0

    def _heights(self) -> None:
        self.H = H = {}
        for wid, mine in self.of_wall.items():
            w = self.walls[wid]
            if w.height is not None:
                H[wid] = min(max(0.05, w.height), HIGHEST)
                continue
            best = None
            for j in mine:
                for fwd in (True, False):
                    sh = self.side.get((j, fwd))
                    if sh is None:
                        continue
                    h = sh.r.eaves + self.par_at(sh, (j, fwd))
                    best = h if best is None else max(best, h)
            H[wid] = min(max(0.05, FREE_WALL if best is None else best), HIGHEST)

    # -- where the walls' corners lie ------------------------------------------------------------------------------
    def _corners(self) -> None:
        segs, P = self.segs, self.P
        self.fills = {}                   # corner -> [(x, y, piece whose end starts here or None)]
        self.sharp = []                   # (corner, wall, wall, degrees): ends cut square
        for v, lst in self.inc.items():
            px, py = P[v]
            n = len(lst)
            dirs = []
            for _a, j, out in lst:
                s = segs[j]
                sg = 1.0 if out else -1.0
                dirs.append((s.dx * sg, s.dy * sg, s.h))
            if n == 1:
                ux, uy, h = dirs[0]
                self._set(lst[0], (px - uy * h, py + ux * h), (px + uy * h, py - ux * h), 0.0)
                continue
            cor = []                      # corner i lies between wall i (its left) and wall i + 1 (its right)
            for i in range(n):
                u1x, u1y, h1 = dirs[i]
                u2x, u2y, h2 = dirs[(i + 1) % n]
                a = (px - u1y * h1, py + u1x * h1)
                b = (px + u2y * h2, py - u2x * h2)
                cr = u1x * u2y - u1y * u2x
                c = None
                if abs(cr) > 1e-9:
                    t = ((b[0] - a[0]) * u2y - (b[1] - a[1]) * u2x) / cr
                    c = (a[0] + u1x * t, a[1] + u1y * t)
                    if math.hypot(c[0] - px, c[1] - py) > MITRE_MAX * max(h1, h2):
                        c = None
                        ang = math.degrees(math.acos(max(-1.0, min(1.0, u1x * u2x + u1y * u2y))))
                        if ang < 90.0:
                            self.sharp.append((v, segs[lst[i][1]].wall, segs[lst[(i + 1) % n][1]].wall, ang))
                if c is None and math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-6:
                    c = a
                cor.append((c, c, False) if c is not None else (a, b, True))
            poly = []
            cut = any(c[2] for c in cor)
            for i in range(n):
                left, right = cor[i][0], cor[i - 1][1]
                square = cor[i][2] or cor[i - 1][2]
                other = None
                if not square and n == 2:
                    other = self.H[segs[lst[1 - i][1]].wall.id]
                # at a corner with a square cut every wall keeps its whole end face: the cut ends lie in each
                # other, and a lower wall must not leave a higher one's end open
                self._set(lst[i], left, right, 0.0 if square or cut else other)
                if cor[i][2]:
                    poly += [(cor[i][0], None), (cor[i][1], lst[(i + 1) % n])]
                else:
                    poly.append((cor[i][0], lst[(i + 1) % n]))
            if len(poly) >= 3 and abs(_area([p for p, _e in poly])) > 1e-6:
                self.fills[v] = poly

    def _set(self, entry, left, right, cap) -> None:
        """A piece's two corners at one end (left / right seen leaving the corner) and from which height its end
        face shows (None = never)."""
        _a, j, out = entry
        s = self.segs[j]
        if out:
            s.LA, s.RA, s.capa = left, right, cap
        else:
            s.RB, s.LB, s.capb = left, right, cap

    # -- helpers ---------------------------------------------------------------------------------------------------
    def walls_at(self, v) -> set:
        return {self.segs[j].wall.id for _a, j, _o in self.inc.get(v, ())}

    def rooms_at(self, wid: str) -> list:
        out = []
        for j in self.of_wall.get(wid, ()):
            for fwd in (True, False):
                for sh in (self.side.get((j, fwd)), self.around.get((j, fwd))):
                    if sh is not None and sh not in out:
                        out.append(sh)
        return out

    def loop_walls(self, sh: _Shape) -> list:
        out = []
        for j, _f in sh.hedges:
            wid = self.segs[j].wall.id
            if wid not in out:
                out.append(wid)
        return out

    def plinth(self, w: Wall, H: float) -> float:
        p = w.plinth if w.plinth is not None else sizes(H).plinth
        return max(0.0, min(p, H))

    def inner_side(self, o: Opening) -> float:
        """+1 when the inside (where the leaf and its gear sit) is on the wall's left, else -1."""
        mine = self.of_wall.get(o.wall, ())
        side = 1.0
        if mine:
            left, right = self.side.get((mine[0], True)), self.side.get((mine[0], False))
            if left is None and right is not None:
                side = -1.0
            elif left is not None and right is not None and right.r.eaves > left.r.eaves + EPS:
                side = -1.0
        return -side if o.flip else side


# ----------------------------------------------------------------------------------------------------------------------
# walls
# ----------------------------------------------------------------------------------------------------------------------

def _runs(holes, H: float) -> list:
    """The solid stretches of a wall's column from the floor to H, given the holes in it."""
    out, z = [], 0.0
    for z0, z1 in sorted(holes):
        if z0 > z + EPS:
            out.append((z, min(z0, H)))
        z = max(z, z1)
        if z >= H - EPS:
            break
    if z < H - EPS:
        out.append((z, H))
    return out


def _minus(a, b) -> list:
    """The stretches of a that are not in b."""
    out = []
    for z0, z1 in a:
        z = z0
        for b0, b1 in b:
            if b1 <= z + EPS or b0 >= z1 - EPS:
                continue
            if b0 > z + EPS:
                out.append((z, b0))
            z = max(z, b1)
        if z < z1 - EPS:
            out.append((z, z1))
    return out


def _wall_holes(T: _Topo, w: Wall, H: float) -> list:
    """The wall's openings as holes (s0, s1, z0, z1) along its one straight piece, kept inside the wall."""
    mine = T.of_wall.get(w.id, ())
    if len(mine) != 1:
        return []
    s = T.segs[mine[0]]
    la, ra, lb, rb = _ends(s)
    lo, hi = max(la, ra) + 0.01, min(lb, rb) - 0.01
    out = []
    for o in T.openings:
        if o.wall != w.id or not (o.width > EPS and o.height > EPS):
            continue
        s0, s1 = max(o.at - o.width / 2, lo), min(o.at + o.width / 2, hi)
        z0, z1 = max(o.sill, 0.0), min(o.sill + o.height, H)
        if s1 - s0 > 0.01 and z1 - z0 > 0.01:
            out.append((s0, s1, z0, z1))
    return out


def _ends(s: _Seg) -> tuple:
    """Where the piece's four corners lie along it (metres from its start)."""
    return ((s.LA[0] - s.ax) * s.dx + (s.LA[1] - s.ay) * s.dy, (s.RA[0] - s.ax) * s.dx + (s.RA[1] - s.ay) * s.dy,
            (s.LB[0] - s.ax) * s.dx + (s.LB[1] - s.ay) * s.dy, (s.RB[0] - s.ax) * s.dx + (s.RB[1] - s.ay) * s.dy)


def _roof_fn(sh, s: _Seg, off: float):
    """A sloped roof's underside along a wall piece, ``off`` metres to the left of its centre line: (the height at
    k metres along the piece, where the ridge crosses the piece or None). None when the room's roof is not sloped."""
    if sh is None or sh.r.roof not in PITCH_RANGE:
        return None
    fr = sh.frame
    v0 = (s.ax - s.dy * off) * fr.vx + (s.ay + s.dx * off) * fr.vy
    dv = s.dx * fr.vx + s.dy * fr.vy
    if fr.prof is not None:                          # task 0820a
        u0 = (s.ax - s.dy * off) * fr.ux + (s.ay + s.dx * off) * fr.uy
        du = s.dx * fr.ux + s.dy * fr.uy
        return (lambda k: fr.under_uv(u0 + du * k, v0 + dv * k)), fr.prof.knots(u0, du, v0, dv)
    knots = [(b - v0) / dv for b in fr.breaks] if abs(dv) > 1e-9 else []      # task 0624: every break, not one ridge
    return (lambda k: fr.under(v0 + dv * k)), knots


class _Tops:
    """How high one wall piece stands: its wall's own height, and above that up to the sloped roofs of the rooms
    beside it – at every point of the wall's footprint the higher of the two roofs' undersides there. ``zc`` at
    its centre line, ``zl`` / ``zr`` at its left / right face (so the top follows a roof across the wall's
    thickness too: no groove between a wall and a steep roof, and two walls agree where they meet)."""

    def __init__(self, T: _Topo, s: _Seg):
        self.H = T.H[s.wall.id]
        left, right = T.side.get((s.j, True)), T.side.get((s.j, False))
        rooms = []
        for sh in (left, right):
            if sh is not None and sh.r.roof in PITCH_RANGE and sh not in rooms:
                rooms.append(sh)
        self.level = not rooms
        self.fl = [_roof_fn(sh, s, s.h) for sh in rooms]
        self.fc = [_roof_fn(sh, s, 0.0) for sh in rooms]
        self.fr = [_roof_fn(sh, s, -s.h) for sh in rooms]
        self.el = self.fl[rooms.index(left)] if left in rooms else None        # each side's own roof at its face
        self.er = self.fr[rooms.index(right)] if right in rooms else None

    def zc(self, k: float) -> float:
        return max([self.H] + [f[0](k) for f in self.fc])

    def zl(self, k: float) -> float:
        return max([self.H] + [f[0](k) for f in self.fl])

    def zr(self, k: float) -> float:
        return max([self.H] + [f[0](k) for f in self.fr])

    def knots(self, L: float, cuts=()) -> list:
        """Where along the piece something changes: its ends, the openings' edges, the ridges, and where two of the
        lines that shape its top cross – between two knots every line is straight."""
        ks = [0.0, L] + [c for c in cuts if EPS < c < L - EPS]
        fns = self.fl + self.fc + self.fr
        if fns:
            ks += [k for f in fns for k in f[1] if EPS < k < L - EPS]
            ks.sort()
            fs = [f[0] for f in fns]
            more = []
            for k0, k1 in zip(ks[:-1], ks[1:]):
                if k1 - k0 < EPS:
                    continue
                v0 = [self.H] + [f(k0) for f in fs]
                v1 = [self.H] + [f(k1) for f in fs]
                for a in range(len(v0)):
                    for b in range(a + 1, len(v0)):
                        d0, d1 = v0[a] - v0[b], v1[a] - v1[b]
                        if (d0 > EPS and d1 < -EPS) or (d0 < -EPS and d1 > EPS):
                            more.append(k0 + (k1 - k0) * d0 / (d0 - d1))
            ks += more
        ks.sort()
        out = [0.0]
        for k in ks[1:]:
            if k - out[-1] > 1e-5 and L - k > 1e-5:
                out.append(k)
        out.append(L)
        return out


def _side_look(T: _Topo, w: Wall, h, e) -> tuple:
    """What one side of a wall piece shows from the floor up: (the foot's kind, its material choice, how high the
    room's lining goes – a height, a function along the piece, or None for all the way up –, the kind above that,
    its material choice). h = (piece, forward): the piece's left side; e = that room's sloped roof at this face."""
    sh = T.side.get(h)
    if sh is not None and sh.r.roof != "open":
        th = sh.frame.th                             # the lining ends inside the roof's thickness, out of sight
        if e is not None:
            f = e[0]
            top = lambda k: f(k) + th                # noqa: E731
        else:
            top = sh.r.eaves + th
        return ("dado", w.lining, top) + (("wall_in", w.lining) if sh.under else ("wall_out", w.material))
    if T.cover(h) is not None:
        return "dado", w.lining, None, "wall_in", w.lining
    return "plinth", "", -math.inf, "wall_out", w.material


def _face3(part: Part, pts, kind: str, m: str = "") -> None:
    """A flat face anywhere in space, without the corners that fall together; nothing when no area is left."""
    P = []
    for q in pts:
        if P and abs(q[0] - P[-1][0]) < 1e-6 and abs(q[1] - P[-1][1]) < 1e-6 and abs(q[2] - P[-1][2]) < 1e-6:
            continue
        P.append(q)
    while len(P) > 1 and abs(P[0][0] - P[-1][0]) < 1e-6 and abs(P[0][1] - P[-1][1]) < 1e-6 \
            and abs(P[0][2] - P[-1][2]) < 1e-6:
        P.pop()
    if len(P) < 3:
        return
    nx = ny = nz = 0.0
    for i in range(len(P)):
        (x0, y0, z0), (x1, y1, z1) = P[i - 1], P[i]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    if nx * nx + ny * ny + nz * nz < 4e-14:          # less than a tenth of a square millimetre
        return
    part.auto(P, kind, m)


def _quad(part: Part, a, b, c, d, kind: str, m: str = "") -> None:
    """The face a-b-c-d; as two triangles when its four corners do not lie in one plane."""
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    n = math.sqrt(nx * nx + ny * ny + nz * nz)
    if n < 1e-12:
        ux, uy, uz = d[0] - a[0], d[1] - a[1], d[2] - a[2]
        nx, ny, nz = vy * uz - vz * uy, vz * ux - vx * uz, vx * uy - vy * ux
        n = math.sqrt(nx * nx + ny * ny + nz * nz)
    if n < 1e-12 or abs((d[0] - a[0]) * nx + (d[1] - a[1]) * ny + (d[2] - a[2]) * nz) / n < 1e-7:
        _face3(part, (a, b, c, d), kind, m)
    else:
        _face3(part, (a, b, c), kind, m)
        _face3(part, (a, c, d), kind, m)


def _place_bays(part, s, height, bays, holes):
    """Estimated openings on a mapped home. Cut the wall as for ordinary
    openings, keeping light frames, panes and doors on the editable part."""
    la, ra, lb, rb = _ends(s)
    lo, hi = max(la, ra) + .08, min(lb, rb) - .08

    def panel(a, b, bottom, top, kind):
        p = s.ax + s.dx*a, s.ay + s.dy*a
        q = s.ax + s.dx*b, s.ay + s.dy*b
        part.wallrect(p, q, bottom, top, 0., b-a, kind)

    for fraction, width, bottom, top, kind in bays:
        centre = fraction * s.L
        a, b = max(lo, centre - width/2), min(hi, centre + width/2)
        top = min(height - .12, top)
        if b-a < .4 or top-bottom < .4:
            continue
        # A user opening takes precedence. Also leave room after a wall is shortened.
        if any(x < b + .06 and y > a - .06 and z < top and w > bottom for x, y, z, w in holes):
            continue
        holes.append((a, b, bottom, top))
        f = .07
        panel(a, a+f, bottom, top, "frame")
        panel(b-f, b, bottom, top, "frame")
        panel(a+f, b-f, top-f, top, "frame")
        if kind == "door":
            panel(a+f, b-f, bottom, top-f, "leaf")
        else:
            panel(a+f, b-f, bottom, bottom+f, "frame")
            mid = (a+b)/2
            panel(a+f, mid-.025, bottom+f, top-f, "glass")
            panel(mid-.025, mid+.025, bottom+f, top-f, "frame")
            panel(mid+.025, b-f, bottom+f, top-f, "glass")


def _front_dormers(part, T, s, count):
    """Flat-capped dormers. Set the sill above the roof skin and end the cheeks in the slope."""
    left = T.side.get((s.j, True))
    sh = left or T.side.get((s.j, False))
    if not sh or sh.r.roof != "pitched" or type(count) is not int or not 1 <= count <= 4:
        return
    fr = sh.frame
    if abs(s.dx*fr.ux + s.dy*fr.uy) < .999 or fr.tp < .01:
        return
    dx, dy = (s.dx, s.dy) if left else (-s.dx, -s.dy)
    inset = .52
    bottom = fr.base + fr.th + inset*fr.tp
    depth = min(1.25/fr.tp, fr.half-inset)
    height = min(1.12, depth*fr.tp)
    if height < .35:
        return
    for i in range(count):
        u = (i+.5)*s.L/count
        x, y = s.ax + s.dx*u, s.ay + s.dy*u

        def at(d):
            return x-dy*d, y+dx*d

        part.box(at(inset+depth/2), (dx, dy), 1.18, depth, bottom-.10, bottom+height, "frame")
        part.box(at(inset+depth/2), (dx, dy), 1.32, depth+.15, bottom+height, bottom+height+.09, "trim")
        part.box(at(inset-.016), (dx, dy), .98, .03, bottom+.09, bottom+height-.08, "glass")
        part.box(at(inset-.035), (dx, dy), .05, .04, bottom+.08, bottom+height-.07, "frame")


def _build_wall(T: _Topo, w: Wall, full: bool) -> Part:
    part = Part(f"wall {w.id}", "walls")
    H = T.H[w.id]
    holes = _wall_holes(T, w, H)
    mine = T.of_wall[w.id]
    if len(mine) == 1 and w.more.get("place_bays"):
        _place_bays(part, T.segs[mine[0]], H, w.more["place_bays"], holes)
    if len(mine) == 1 and w.more.get("front_openings") and not full:
        s = T.segs[mine[0]]
        bays = [(o.at/s.L, o.width, o.sill, o.sill+o.height, o.kind) for o in T.openings if o.wall == w.id]
        _place_bays(part, s, H, bays, [])
    if len(mine) == 1 and w.more.get("front_gable_end"):
        s = T.segs[mine[0]]
        left = T.side.get((s.j, True))
        sh = left or T.side.get((s.j, False))
        if sh and sh.r.roof == "pitched" and (s.L/2-.55)*sh.frame.tp > 1.45:
            dx, dy = (s.dx, s.dy) if left else (-s.dx, -s.dy)
            x, y = (s.ax+s.bx)/2 + dy*(s.h+.035), (s.ay+s.by)/2 - dx*(s.h+.035)
            part.box((x, y), (dx, dy), .9, .09, H+.30, H+1.30, "frame")
            part.box((x+.06*dy, y-.06*dx), (dx, dy), .75, .04, H+.38, H+1.22, "glass")
    if len(mine) == 1 and w.more.get("front_dormers"):
        _front_dormers(part, T, T.segs[mine[0]], w.more["front_dormers"])
    pl = T.plinth(w, H) if full else 0.0
    inf = math.inf
    for j in mine:
        s = T.segs[j]
        la, ra, lb, rb = _ends(s)
        if lb - la < EPS or rb - ra < EPS:
            continue
        LA, RA, LB, RB = s.LA, s.RA, s.LB, s.RB
        MA = ((LA[0] + RA[0]) / 2, (LA[1] + RA[1]) / 2)
        MB = ((LB[0] + RB[0]) / 2, (LB[1] + RB[1]) / 2)
        ma, mb = (la + ra) / 2, (lb + rb) / 2
        u0, L = s.s0, s.L
        tops = _Tops(T, s)
        looks = (_side_look(T, w, (j, True), tops.el), _side_look(T, w, (j, False), tops.er))
        outdoors = T.cover((j, True)) is None or T.cover((j, False)) is None
        end_kind, end_m = ("wall_out", w.material) if outdoors else ("wall_in", w.lining)

        def lp(x, la=la, lb=lb, LA=LA, LB=LB):
            t = (x - la) / (lb - la)
            return (LA[0] + (LB[0] - LA[0]) * t, LA[1] + (LB[1] - LA[1]) * t)

        def rp(x, ra=ra, rb=rb, RA=RA, RB=RB):
            t = (x - ra) / (rb - ra)
            return (RA[0] + (RB[0] - RA[0]) * t, RA[1] + (RB[1] - RA[1]) * t)

        def put(poly, kind, m, pt, flip, u0=u0):
            """A face of the wall's side from its outline in (metres along the piece, height)."""
            if len(poly) < 3:
                return
            if flip:
                poly = poly[::-1]
            pts, uvs = [], []
            for x, z in poly:
                px, py = pt(x)
                pts.append((px, py, z))
                uvs.append((u0 + x, z))
            part.poly(pts, uvs, kind, m)

        def side(poly, look, x0, x1, pt, flip):
            """One piece of a side, cut into its foot, the room's lining and what shows above the roof."""
            foot, fm, top, ak, am = look
            if pl > EPS:
                put(_clip(poly, 0.0, 1.0, -inf, pl), foot, fm, pt, flip)
                poly = _clip(poly, 0.0, 1.0, pl, inf)
            else:
                poly = _clip(poly, 0.0, 1.0, -inf, inf)
            if not poly:
                return
            if top is None:
                put(poly, "wall_in", w.lining, pt, flip)
            elif top == -inf:
                put(poly, ak, am, pt, flip)
            else:
                i0, i1 = (top(x0), top(x1)) if callable(top) else (top, top)
                b = (i1 - i0) / (x1 - x0)
                lim = i0 - b * x0
                put(_clip(poly, -b, 1.0, -inf, lim), "wall_in", w.lining, pt, flip)
                put(_clip(poly, -b, 1.0, lim, inf), ak, am, pt, flip)

        def rect(x0, x1, z0, z1, look, pt, flip):
            """The same for an upright rectangle under a level roof line: no cutting needed."""
            foot, fm, top, ak, am = look
            p, q = (pt(x1), pt(x0)) if flip else (pt(x0), pt(x1))
            up, uq = (u0 + x1, u0 + x0) if flip else (u0 + x0, u0 + x1)
            if pl > EPS and z0 < pl:
                part.wallrect(p, q, z0, min(z1, pl), up, uq, foot, fm)
                z0 = pl
            if z1 - z0 < EPS:
                return
            if top is None:
                part.wallrect(p, q, z0, z1, up, uq, "wall_in", w.lining)
            elif top <= z0 + EPS:
                part.wallrect(p, q, z0, z1, up, uq, ak, am)
            else:
                part.wallrect(p, q, z0, min(z1, top), up, uq, "wall_in", w.lining)
                part.wallrect(p, q, top, z1, up, uq, ak, am)

        flat_l, flat_r = not callable(looks[0][2]), not callable(looks[1][2])
        ks = tops.knots(L, sorted({c for h in holes for c in (h[0], h[1])}))
        before = first = last = None
        level_top = True
        for k0, k1 in zip(ks[:-1], ks[1:]):
            zs = [(h[2], h[3]) for h in holes if h[0] <= k0 + 1e-5 and h[1] >= k1 - 1e-5]
            runs = _runs(zs, H)
            l0 = la if k0 <= EPS else min(max(k0, la), lb)
            l1 = lb if k1 >= L - EPS else min(max(k1, la), lb)
            r0 = ra if k0 <= EPS else min(max(k0, ra), rb)
            r1 = rb if k1 >= L - EPS else min(max(k1, ra), rb)
            pl0, pl1, pr0, pr1 = lp(l0), lp(l1), rp(r0), rp(r1)
            m0 = ma if k0 <= EPS else min(max(k0, ma), mb)   # over the centre line; at an end: the end face's middle
            m1 = mb if k1 >= L - EPS else min(max(k1, ma), mb)
            if tops.level:
                zc0 = zc1 = zl0 = zl1 = zr0 = zr1 = H
            else:
                zc0, zc1 = tops.zc(m0), tops.zc(m1)
                zl0, zl1, zr0, zr1 = tops.zl(l0), tops.zl(l1), tops.zr(r0), tops.zr(r1)
            over = max(zc0, zc1, zl0, zl1, zr0, zr1) > H + EPS
            topped = bool(runs) and runs[-1][1] >= H - EPS
            if before is not None:                   # the sides of the holes between the last stretch and this one
                t = math.hypot(pl0[0] - pr0[0], pl0[1] - pr0[1])
                for z0, z1 in _minus(before, runs):
                    part.wallrect(pr0, pl0, z0, z1, 0.0, t, "reveal", w.material)
                for z0, z1 in _minus(runs, before):
                    part.wallrect(pl0, pr0, z0, z1, 0.0, t, "reveal", w.material)
            before = runs
            if first is None:
                first = runs
            last = runs
            quad = [pr0, pr1, pl1, pl0]
            # the two sides
            for z0, z1 in runs:
                up = over and z1 >= H - EPS
                if l1 - l0 > EPS:
                    if flat_l and not up:
                        rect(l0, l1, z0, z1, looks[0], lp, True)
                    else:
                        side([(l0, z0), (l1, z0), (l1, zl1 if up else z1), (l0, zl0 if up else z1)], looks[0], l0, l1,
                             lp, True)
                if r1 - r0 > EPS:
                    if flat_r and not up:
                        rect(r0, r1, z0, z1, looks[1], rp, False)
                    else:
                        side([(r0, z0), (r1, z0), (r1, zr1 if up else z1), (r0, zr0 if up else z1)], looks[1], r0, r1,
                             rp, False)
                if z1 < H - EPS:
                    part.flat(quad, z1, "reveal", w.material, True, (s.ax, s.ay), (s.dx, s.dy), u0)
                if z0 > EPS:
                    part.flat(quad, z0, "reveal", w.material, False, (s.ax, s.ay), (s.dx, s.dy), u0)
            if over and not topped:                  # an opening up to the wall's own height, the gable above it
                if l1 - l0 > EPS:
                    side([(l0, H), (l1, H), (l1, zl1), (l0, zl0)], looks[0], l0, l1, lp, True)
                if r1 - r0 > EPS:
                    side([(r0, H), (r1, H), (r1, zr1), (r0, zr0)], looks[1], r0, r1, rp, False)
                part.flat(quad, H, "reveal", w.material, False, (s.ax, s.ay), (s.dx, s.dy), u0)
            # the top
            if l1 - l0 < EPS and r1 - r0 < EPS and m1 - m0 < EPS:
                continue
            if not over and l1 - l0 > EPS and r1 - r0 > EPS:
                if topped:
                    part.flat(quad, H, "wall_top", w.material, True, (s.ax, s.ay), (s.dx, s.dy), u0)
                continue
            if not over and not topped:
                continue
            level_top = level_top and not over
            c0 = (s.ax + s.dx * m0, s.ay + s.dy * m0)
            c1 = (s.ax + s.dx * m1, s.ay + s.dy * m1)
            R0, R1 = (pr0[0], pr0[1], zr0), (pr1[0], pr1[1], zr1)
            L0, L1 = (pl0[0], pl0[1], zl0), (pl1[0], pl1[1], zl1)
            if abs(zc0 - (zl0 + zr0) / 2) < EPS and abs(zc1 - (zl1 + zr1) / 2) < EPS:
                _quad(part, R0, R1, L1, L0, "wall_top", w.material)
            else:                                    # a face that goes up to its room's roof: the top in two strips
                C0, C1 = (c0[0], c0[1], zc0), (c1[0], c1[1], zc1)
                _quad(part, R0, R1, C1, C0, "wall_top", w.material)
                _quad(part, C0, C1, L1, L0, "wall_top", w.material)
        # the ends
        ta = math.hypot(LA[0] - RA[0], LA[1] - RA[1])
        tb = math.hypot(LB[0] - RB[0], LB[1] - RB[1])
        if s.capa is not None and first:
            for z0, z1 in first:
                part.wallrect(LA, RA, max(z0, s.capa), z1, 0.0, ta, end_kind, end_m)
        if s.capb is not None and last:
            for z0, z1 in last:
                part.wallrect(RB, LB, max(z0, s.capb), z1, 0.0, tb, end_kind, end_m)
        if not tops.level:                           # a free end: the end of the gable above the wall's own height
            if j == mine[0] and s.capa == 0.0:
                zc, zl, zr = tops.zc((la + ra) / 2), tops.zl(la), tops.zr(ra)
                _face3(part, ((LA[0], LA[1], H), (MA[0], MA[1], H), (MA[0], MA[1], zc), (LA[0], LA[1], zl)), end_kind,
                       end_m)
                _face3(part, ((MA[0], MA[1], H), (RA[0], RA[1], H), (RA[0], RA[1], zr), (MA[0], MA[1], zc)), end_kind,
                       end_m)
            if j == mine[-1] and s.capb == 0.0:
                zc, zl, zr = tops.zc((lb + rb) / 2), tops.zl(lb), tops.zr(rb)
                _face3(part, ((MB[0], MB[1], H), (LB[0], LB[1], H), (LB[0], LB[1], zl), (MB[0], MB[1], zc)), end_kind,
                       end_m)
                _face3(part, ((RB[0], RB[1], H), (MB[0], MB[1], H), (MB[0], MB[1], zc), (RB[0], RB[1], zr)), end_kind,
                       end_m)
        # a coping on a parapet
        if full and level_top:
            for fwd in (True, False):
                sh = T.side.get((j, fwd))
                if sh is not None and T.par_at(sh, (j, fwd)) > 0 and H > sh.r.eaves + 0.05:
                    e = 0.02
                    nx, ny = -s.dy, s.dx
                    cap = [(RA[0] - nx * e, RA[1] - ny * e), (RB[0] - nx * e, RB[1] - ny * e),
                           (LB[0] + nx * e, LB[1] + ny * e), (LA[0] + nx * e, LA[1] + ny * e)]
                    part.prism(cap, H, H + COPING, "trim", "trim", "trim")
                    break
    return part


def _sheet(choice: str) -> bool:
    """Is a wall's outer choice thin sheet (its corners and plinth get flashings)? "" is the standard: sheet for a
    hall and a shed alike. A choice that names no look of ``SHEET_LOOKS`` (brick, concrete, a word this version does
    not know) gets none."""
    head = (choice or "").split()
    return not head or head[0] in SHEET_LOOKS


def _slab(part: Part, p0, p1, n, e: float, z0: float, z1: float, m: str) -> None:
    """A thin upright plate of kind ``trim`` from floor point p0 to p1, standing ``e`` out along the unit vector n."""
    if z1 - z0 < EPS or math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < EPS:
        return
    poly = [p0, p1, (p1[0] + n[0] * e, p1[1] + n[1] * e), (p0[0] + n[0] * e, p0[1] + n[1] * e)]
    if _area(poly) < 0:
        poly = poly[::-1]
    part.prism(poly, z0, z1, "trim", "trim", "trim", m)


def _outside(T: _Topo, j, fwd: bool) -> bool:
    """Is this side of a wall piece in the open (``_side_look`` gives it a plinth)?"""
    sh = T.side.get((j, fwd))
    return not (sh is not None and sh.r.roof != "open") and T.cover((j, fwd)) is None


def _has_flashings(T: _Topo, w: Wall) -> bool:
    return _sheet(w.material) and any(_outside(T, j, fwd) for j in T.of_wall.get(w.id, ()) for fwd in (True, False))


def _build_flashings(T: _Topo, w: Wall) -> Part:
    """Task 0621a: the flashings of a sheet-clad wall (full detail) – a part of their own, rebuilt with their wall."""
    part = Part(f"flashings {w.id}", "trim")
    H = T.H[w.id]
    holes = _wall_holes(T, w, H)
    mine = T.of_wall[w.id]
    if len(mine) == 1 and w.more.get("place_bays"):
        _place_bays(part, T.segs[mine[0]], H, w.more["place_bays"], holes)
    pl = T.plinth(w, H)
    for j in mine:
        s = T.segs[j]
        la, ra, lb, rb = _ends(s)
        if lb - la < EPS or rb - ra < EPS:
            continue
        tops = _Tops(T, s)
        looks = (_side_look(T, w, (j, True), tops.el), _side_look(T, w, (j, False), tops.er))
        _sheet_trims(part, T, w, s, j, mine, looks, tops, pl, holes)
    return part


def _sheet_trims(part: Part, T: _Topo, w: Wall, s: _Seg, j, mine, looks, tops: _Tops, pl: float, holes) -> None:
    """Task 0621a: on each outside side of a sheet-clad wall piece – an L-shaped corner flashing (``FLASHING``: this
    wall's leg; the other wall's own leg makes the L) at every outer corner of the wall's ends, and a drip
    (``DRIP``) along the top of the plinth, broken where an opening comes down to it. Its kind is ``trim`` with the
    wall's choice: the looks give it the cladding's colour."""
    la, ra, lb, rb = _ends(s)
    leg, th = FLASHING
    out, dh = DRIP
    d = (s.dx, s.dy)
    for side, (a0, b0, A, B) in enumerate(((la, lb, s.LA, s.LB), (ra, rb, s.RA, s.RB))):
        if looks[side][0] != "plinth" or b0 - a0 < EPS:          # only a side in the open shows its cladding
            continue
        n = (-s.dy, s.dx) if side == 0 else (s.dy, -s.dx)
        zt = (lambda x: tops.zl(x)) if side == 0 else (lambda x: tops.zr(x))

        def at(x, A=A, B=B, a0=a0, b0=b0):
            t = (x - a0) / (b0 - a0)
            return (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)

        def clear(x0, x1, z):
            return not any(h[0] < x1 and h[1] > x0 and h[2] < z for h in holes)
        z0 = pl if pl > EPS else 0.0
        ends = []                                    # (corner along the side, +1 the side runs on from it / -1 back)
        if j == mine[0]:
            ends.append((a0, 1.0, a0 < -1e-3))
        if j == mine[-1]:
            ends.append((b0, -1.0, b0 > s.L + 1e-3))
        for x, sg, convex in ends:
            if not convex:                           # an inner corner, a T into another wall, a free end: no L
                continue
            xe = x + sg * min(leg, (b0 - a0) / 2)
            lo, hi = min(x, xe), max(x, xe)
            top = (T.H[w.id] if tops.level else min(zt(x), zt(xe)))
            if top - z0 < 0.3 or not clear(lo, hi, top):
                continue
            p0 = at(x)
            p0 = (p0[0] - d[0] * sg * th, p0[1] - d[1] * sg * th)   # over the other wall's leg: the L closes
            _slab(part, p0, at(xe), n, th, z0, top, w.material)
        if pl > EPS:                                 # the drip over the plinth, broken by openings down to it
            x0, x1 = a0, b0
            if j == mine[0]:                         # past an outer corner (the drips overlap), short of an inner one
                x0 = a0 - out if a0 < -1e-3 else a0 + out if a0 > 1e-3 else a0
            if j == mine[-1]:
                x1 = b0 + out if b0 > s.L + 1e-3 else b0 - out if b0 < s.L - 1e-3 else b0
            cuts = sorted((h[0], h[1]) for h in holes if h[2] < pl + dh)
            x = x0
            for c0, c1 in cuts + [(x1, x1)]:
                if min(c0, x1) - x > EPS:
                    _slab(part, at(x), at(min(c0, x1)), n, out, pl - dh + 0.005, pl + 0.005, w.material)
                x = max(x, c1)


def _end_tops(T: _Topo, entry) -> tuple:
    """How high a wall piece stands at one of its ends: over its left corner, the middle of its end face and its
    right corner (entry = the corner's (angle, piece, leaves the corner there?)) – with those three floor points."""
    _a, j, out = entry
    s = T.segs[j]
    la, ra, lb, rb = _ends(s)
    tops = _Tops(T, s)
    if out:
        k, kl, kr, lpt, rpt = (la + ra) / 2, la, ra, s.LA, s.RA
    else:
        k, kl, kr, lpt, rpt = (lb + rb) / 2, lb, rb, s.LB, s.RB
    mid = (s.ax + s.dx * k, s.ay + s.dy * k)
    if tops.level:
        return (lpt, tops.H), (mid, tops.H), (rpt, tops.H)
    return (lpt, tops.zl(kl)), (mid, tops.zc(k)), (rpt, tops.zr(kr))


def _build_node(T: _Topo, v) -> Part:
    """The filled middle where three or more walls meet (or two whose ends are cut square)."""
    part = Part(f"node {v}", "walls")
    fill = T.fills[v]
    pts = [p for p, _e in fill]
    if _area(pts) < 0:
        return part
    walls = [T.segs[j].wall for _a, j, _o in T.inc[v]]
    ends = {(e[1], e[2]): _end_tops(T, e) for e in T.inc[v]}
    top = max(z for three in ends.values() for _p, z in three)
    outdoors = any(T.cover((j, f)) is None for _a, j, _o in T.inc[v] for f in (True, False))
    kind = "wall_out" if outdoors else "wall_in"
    m = walls[0].material if outdoors else walls[0].lining
    for piece in _convex_pieces(pts):
        part.flat(piece, top, "wall_top", walls[0].material)
    n = len(fill)
    for i in range(n):
        p, q = fill[i][0], fill[(i + 1) % n][0]
        entry = fill[i][1]               # the wall whose end is the edge p -> q (None: an open edge)
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < EPS:
            continue
        if entry is None:
            part.wallrect(p, q, 0.0, top, 0.0, L, kind, m)
            continue
        (lpt, zl), (mid, zm), (rpt, zr) = ends[(entry[1], entry[2])]
        if zl == zm == zr:
            part.wallrect(p, q, zm, top, 0.0, L, kind, m)
            continue
        if math.hypot(p[0] - lpt[0], p[1] - lpt[1]) <= math.hypot(p[0] - rpt[0], p[1] - rpt[1]):
            zp, zq = zl, zr
        else:
            zp, zq = zr, zl
        _face3(part, ((p[0], p[1], zp), (mid[0], mid[1], zm), (mid[0], mid[1], top), (p[0], p[1], top)), kind, m)
        _face3(part, ((mid[0], mid[1], zm), (q[0], q[1], zq), (q[0], q[1], top), (mid[0], mid[1], top)), kind, m)
    return part


# ----------------------------------------------------------------------------------------------------------------------
# roofs, floors, what stands in a room
# ----------------------------------------------------------------------------------------------------------------------

def _roof_reach(T: _Topo, sh: _Shape) -> list:
    """How far the roof reaches past each edge of the room's outline (less than 0: it stops short)."""
    room = sh.r
    sloped = room.roof in PITCH_RANGE
    over = room.overhang if room.overhang is not None else sizes(room.eaves).overhang
    over = min(max(0.0, over), 20.0)
    out = []
    for j, fwd in sh.hedges:
        s = T.segs[j]
        t2 = s.h
        other = T.side.get((j, not fwd))
        if T.par_at(sh, (j, fwd)) > 0:               # a flat roof inside its parapet
            out.append(-t2)
        elif other is None or other is sh or other.r.roof == "open":
            out.append(t2 if sh.under and other is None else t2 + over)
        elif other.r.eaves > room.eaves + 0.01:
            out.append(-t2)
        elif other.r.eaves < room.eaves - 0.01:
            out.append(t2)
        else:
            out.append(0.0)
    return out


def _light_bands(sh: _Shape) -> list:
    """The strips of roof light across a sloped roof: [(v0, v1)] in the room's own v."""
    room, fr = sh.r, sh.frame
    n = max(0, min(int(room.roof_lights), 6))
    if n == 0 or room.roof not in ("pitched", "mono"):     # task 0624: a saw-tooth's glazing is its light
        return []
    slopes = [(fr.vmin, fr.vm), (fr.vmax, fr.vm)] if room.roof == "pitched" else [(fr.vmin, fr.vmax)]
    out = []
    for eave, top in slopes:
        span = abs(top - eave)
        lw = room.light_width if room.light_width else min(max(0.6, 0.14 * span), 2.0)
        lw = min(lw, 0.7 * span / n)
        if lw < 0.2:
            continue
        for i in range(n):
            c = eave + (top - eave) * (i + 1) / (n + 1)
            out.append((c - lw / 2, c + lw / 2))
    return sorted(out)


def _build_roof(T: _Topo, sh: _Shape, full: bool):
    """A room's roof, and (full detail) its gutters, downpipes and ridge cap."""
    room, fr = sh.r, sh.frame
    roof = Part(f"roof {room.id}", "roof")
    trim = Part(f"trim {room.id}", "trim")
    m = room.roof_material
    reach = _roof_reach(T, sh)
    Q, spans = _offset(sh.poly, reach)
    Q = _tidy(Q) if len(_tidy(Q)) == len(Q) else Q
    if abs(_area(Q)) < 1e-6:
        return roof, trim
    ux, uy, vx, vy = fr.ux, fr.uy, fr.vx, fr.vy
    pieces = _convex_pieces(Q)
    if fr.prof is not None:                          # task 0820a
        from . import workshop_roofs as _roofs
        return _roofs.build(T, sh, full, roof, trim, Q, pieces, reach, spans)
    if room.roof == "sawtooth":                      # task 0624
        roof, trim = _build_saw(T, sh, full, roof, trim, Q, pieces)
        if full and room.gutters == "hoppers":       # task 0820a: a downpipe at both ends of every valley
            from . import workshop_roofs as _roofs
            _roofs.gutters(T, sh, trim, Q, reach, spans)
        return roof, trim
    if room.roof == "flat":
        z = room.eaves
        for piece in pieces:
            roof.flat(piece, z + fr.th, "roof_out", m, True, (0.0, 0.0), (ux, uy))
            roof.flat(piece, z, "roof_in", m, False, (0.0, 0.0), (ux, uy))
        u = 0.0
        for i in range(len(Q)):
            p, q = Q[i], Q[(i + 1) % len(Q)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L > EPS:
                roof.wallrect(p, q, z, z + fr.th, u, u + L, "roof_edge", m)
            u += L
        if full and room.gutters != "standard":      # task 0820a
            from . import workshop_roofs as _roofs
            _roofs.gutters(T, sh, trim, Q, reach, spans)
        return roof, trim
    th, cos = fr.th, fr.cos
    slopes = [(-math.inf, fr.vm, fr.vmin, 1.0), (fr.vm, math.inf, fr.vmax, -1.0)] if room.roof == "pitched" \
        else [(-math.inf, math.inf, fr.vmin, 1.0)]
    lights = _light_bands(sh)
    inset = min(max(0.08 * (fr.umax - fr.umin), 0.5), 2.0)
    lu0, lu1 = fr.umin + inset, fr.umax - inset
    if lu1 - lu0 < 1.0:
        lights = []

    def put(poly, kind, vref, sgn):
        if len(poly) < 3:
            return
        top, bot, uv = [], [], []
        for x, y in poly:
            v = x * vx + y * vy
            z = fr.under(v)
            top.append((x, y, z + th))
            bot.append((x, y, z))
            uv.append((x * ux + y * uy, sgn * (v - vref) / cos))
        roof.poly(top, uv, kind, m)
        roof.poly(bot[::-1], uv[::-1], "roof_in" if kind == "roof_out" else kind, m)

    for v0, v1, vref, sgn in slopes:
        cuts = [v0] + [c for b in lights for c in b if v0 < c < v1] + [v1]
        cuts = sorted(set(cuts))
        for c0, c1 in zip(cuts[:-1], cuts[1:]):
            mid = (max(c0, fr.vmin - 1e3) + min(c1, fr.vmax + 1e3)) / 2
            lit = any(b0 - EPS <= mid <= b1 + EPS for b0, b1 in lights)
            for piece in pieces:
                band = _clip(piece, vx, vy, c0, c1)
                if not band:
                    continue
                if not lit:
                    put(band, "roof_out", vref, sgn)
                    continue
                put(_clip(band, ux, uy, -math.inf, lu0), "roof_out", vref, sgn)
                lit_piece = _clip(band, ux, uy, lu0, lu1)
                put(lit_piece, "roof_light", vref, sgn)
                put(_clip(band, ux, uy, lu1, math.inf), "roof_out", vref, sgn)
                for i in range(len(lit_piece)):      # the kerb: the roof's thickness round the light
                    a, b = lit_piece[i], lit_piece[(i + 1) % len(lit_piece)]
                    va, vb = a[0] * vx + a[1] * vy, b[0] * vx + b[1] * vy
                    ua, ub = a[0] * ux + a[1] * uy, b[0] * ux + b[1] * uy
                    if not any(abs(p - c) < 1e-6 and abs(q - c) < 1e-6
                               for p, q, c in ((va, vb, c0), (va, vb, c1), (ua, ub, lu0), (ua, ub, lu1))):
                        continue
                    za, zb = fr.under(va), fr.under(vb)
                    roof.auto(((b[0], b[1], zb), (a[0], a[1], za), (a[0], a[1], za + th), (b[0], b[1], zb + th)),
                              "roof_edge", m)
    # the roof's edge all round
    for i in range(len(Q)):
        p, q = Q[i], Q[(i + 1) % len(Q)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < EPS:
            continue
        ks = [0.0, 1.0]
        va, vb = p[0] * vx + p[1] * vy, q[0] * vx + q[1] * vy
        if room.roof == "pitched" and (va - fr.vm) * (vb - fr.vm) < -1e-12:
            ks.insert(1, (fr.vm - va) / (vb - va))
        for k0, k1 in zip(ks[:-1], ks[1:]):
            a = (p[0] + (q[0] - p[0]) * k0, p[1] + (q[1] - p[1]) * k0)
            b = (p[0] + (q[0] - p[0]) * k1, p[1] + (q[1] - p[1]) * k1)
            za, zb = fr.under(a[0] * vx + a[1] * vy), fr.under(b[0] * vx + b[1] * vy)
            roof.poly([(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + th), (a[0], a[1], za + th)],
                      [(L * k0, za), (L * k1, zb), (L * k1, zb + th), (L * k0, za + th)], "roof_edge", m)
    if not full:
        return roof, trim
    # ridge cap
    if room.roof == "pitched":
        us = []
        for i in range(len(Q)):
            p, q = Q[i], Q[(i + 1) % len(Q)]
            va, vb = p[0] * vx + p[1] * vy - fr.vm, q[0] * vx + q[1] * vy - fr.vm
            if (va > 0) != (vb > 0):
                t = va / (va - vb)
                us.append((p[0] + (q[0] - p[0]) * t) * ux + (p[1] + (q[1] - p[1]) * t) * uy)
        if len(us) >= 2 and max(us) - min(us) > 0.1:
            a, b, zr, wd = min(us), max(us), fr.under(fr.vm) + th + 0.012, min(0.22, 0.03 + 0.06 * fr.half)
            for sgn in (1.0, -1.0):
                pts = []
                for u, dv in ((a, 0.0), (b, 0.0), (b, sgn * wd), (a, sgn * wd)):
                    v = fr.vm + dv
                    pts.append((u * ux + v * vx, u * uy + v * vy, zr - abs(dv) * fr.tp))
                trim.auto(pts if sgn > 0 else pts[::-1], "trim")
    if room.gutters != "standard":                   # task 0820a
        from . import workshop_roofs as _roofs
        _roofs.gutters(T, sh, trim, Q, reach, spans)
        return roof, trim
    # gutters along the low edges that look outdoors, a downpipe near each end
    gw, gh = GUTTER
    for i, (j, fwd) in enumerate(sh.hedges):
        s = T.segs[j]
        if abs(s.dx * ux + s.dy * uy) < 0.999 or T.side.get((j, not fwd)) not in (None, sh) or sh.under:
            continue
        v = s.ax * vx + s.ay * vy
        low = abs(v - fr.vmin) < 1e-3 or (room.roof == "pitched" and abs(v - fr.vmax) < 1e-3)
        if not low:
            continue
        p, q = Q[spans[i][0]], Q[spans[i][1]]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 0.5:
            continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx                             # outwards
        zg = fr.under(p[0] * vx + p[1] * vy) + 0.02 - gh / 2
        a = (p[0] + nx * gw / 2, p[1] + ny * gw / 2, zg)
        b = (q[0] + nx * gw / 2, q[1] + ny * gw / 2, zg)
        trim.beam(a, b, gw, gh, "gutter")
        n = 1 if L < 3.0 else max(2, int(math.ceil(L / 15.0)) + 1)
        back = max(0.0, reach[i] - s.h) + gw / 2 - (DOWNPIPE + 0.025)    # from the gutter's middle to the pipe
        beside = any(o.wall == s.wall.id and o.more for o in T.openings)     # task 0820a: canopies, docks, steps
        for k in range(n):
            d, z0 = L / 2 if n == 1 else 0.4 + (L - 0.8) * k / (n - 1), 0.0
            if beside and len(T.of_wall.get(s.wall.id, ())) == 1:
                from . import workshop_outside as _outside, workshop_roofs as _roofs
                if any(_outside.pipe_at(T, s.wall.id)):
                    d = min(max(d + _roofs._aside(T, sh, i, (a[0] + dx * d, a[1] + dy * d)), 0.1), L - 0.1)
                    z0 = _roofs.foot(T, s.wall.id, (a[0] + dx * d - s.ax) * s.dx + (a[1] + dy * d - s.ay) * s.dy)
            gx, gy = a[0] + dx * d, a[1] + dy * d
            wx, wy = gx - nx * back, gy - ny * back
            z1 = zg - gh / 2
            drop = min(0.6, max(0.1, back * 1.2))
            if back > 0.03:
                trim.tube((gx, gy, z1), (wx, wy, z1 - drop), DOWNPIPE, "gutter", 6, caps=False)
            else:
                drop = 0.0
            if z1 - drop > 0.1:
                trim.tube((wx, wy, z0), (wx, wy, z1 - drop), DOWNPIPE, "gutter", 6, caps=False)
    return roof, trim


def _build_saw(T: _Topo, sh: _Shape, full: bool, roof: Part, trim: Part, Q: list, pieces: list):
    """A saw-tooth roof (task 0624): across the room teeth of a long slope (roof sheets) and a steep glazed face
    (``roof_light`` – clear glass on a saw-tooth roof, ``workshop_looks.resolve``: the owner's answer Q1), each band
    between two breaks flat; the edge all round; full detail: a gutter in every valley."""
    room, fr = sh.r, sh.frame
    m, th = room.roof_material, fr.th
    ux, uy, vx, vy = fr.ux, fr.uy, fr.vx, fr.vy
    rise = fr.tw - fr.gw
    cuts = [-math.inf, fr.vmin] + list(fr.breaks) + [fr.vmax, math.inf]    # the overhangs beyond are level
    bends = list(fr.breaks) + [fr.vmin, fr.vmax]     # the edge bends where the level overhang starts too (task 0820a)
    for c0, c1 in zip(cuts[:-1], cuts[1:]):
        level = not (math.isfinite(c0) and math.isfinite(c1))
        mid = (max(c0, fr.vmin) + min(c1, fr.vmax)) / 2
        _a, sm = fr.tooth(mid)
        glass = sm > rise and not level
        lo = c0 if math.isfinite(c0) else fr.vmin
        ang = 0.0 if level else (math.atan(fr.tg) if glass else math.atan(fr.tp))
        cs = math.cos(ang)
        kind = "roof_light" if glass else "roof_out"
        for piece in pieces:
            band = _clip(piece, vx, vy, c0, c1)
            if len(band) < 3:
                continue
            top, bot, uv = [], [], []
            for x, y in band:
                v = x * vx + y * vy
                z = fr.under(v)
                top.append((x, y, z + th))
                bot.append((x, y, z))
                uv.append((x * ux + y * uy, abs(v - lo) / cs))
            roof.poly(top, uv, kind, m)
            roof.poly(bot[::-1], uv[::-1], "roof_light" if glass else "roof_in", m)
    for i in range(len(Q)):                          # the edge all round, kinked at every break
        p, q = Q[i], Q[(i + 1) % len(Q)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < EPS:
            continue
        va, vb = p[0] * vx + p[1] * vy, q[0] * vx + q[1] * vy
        ks = [0.0, 1.0] + [(b - va) / (vb - va) for b in bends if (va - b) * (vb - b) < -1e-12]
        ks.sort()
        for k0, k1 in zip(ks[:-1], ks[1:]):
            a = (p[0] + (q[0] - p[0]) * k0, p[1] + (q[1] - p[1]) * k0)
            b = (p[0] + (q[0] - p[0]) * k1, p[1] + (q[1] - p[1]) * k1)
            za, zb = fr.under(a[0] * vx + a[1] * vy), fr.under(b[0] * vx + b[1] * vy)
            roof.poly([(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + th), (a[0], a[1], za + th)],
                      [(L * k0, za), (L * k1, zb), (L * k1, zb + th), (L * k0, za + th)], "roof_edge", m)
    if not full or room.gutters == "none":
        return roof, trim
    us = [x * ux + y * uy for x, y in Q]
    u0, u1 = min(us), max(us)
    gw, gh = GUTTER
    for i in range(fr.teeth + 1):                    # a valley gutter at every low line, the two eaves included
        v = fr.vmin + i * fr.tw
        v = min(max(v, fr.vmin + gw / 2), fr.vmax - gw / 2)
        z = fr.under(v) + th + gh / 2 - 0.01
        a = (u0 * ux + v * vx, u0 * uy + v * vy, z)
        b = (u1 * ux + v * vx, u1 * uy + v * vy, z)
        trim.beam(a, b, gw, gh, "gutter")
    return roof, trim


def _floor_reach(T: _Topo, sh: _Shape) -> list:
    out = []
    for j, fwd in sh.hedges:
        other = T.side.get((j, not fwd))
        out.append(T.segs[j].h if other is None and T.around.get((j, not fwd)) is None else 0.0)
    return out


def _build_floor(T: _Topo, sh: _Shape) -> Part:
    part = Part(f"floor {sh.r.id}", "floor")
    Q, _spans = _offset(sh.poly, _floor_reach(T, sh))
    if abs(_area(Q)) < 1e-6:
        return part
    m = sh.r.floor
    outline = _with_holes(Q, sh.holes) if sh.holes else Q
    for piece in _convex_pieces(outline):
        part.flat(piece, 0.0, "floor", m)
    u = 0.0
    for i in range(len(Q)):
        p, q = Q[i], Q[(i + 1) % len(Q)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L > EPS:
            part.wallrect(p, q, -SLAB, 0.0, u, u + L, "slab")
        u += L
    return part


def _wall_gap(T: _Topo, sh: _Shape) -> float:
    """Half the thickest wall round the room."""
    return max((T.segs[j].h for j, _f in sh.hedges), default=0.15)


def _spread(lo: float, hi: float, step: float, most: int = 1000) -> list:
    if hi - lo < EPS:
        return [(lo + hi) / 2]
    n = max(1, min(int(round((hi - lo) / max(step, CLOSEST))), most))
    return [lo + (hi - lo) * k / n for k in range(n + 1)]


def _section(name: str, eaves: float) -> tuple:
    if name not in SECTIONS:
        name = sizes(eaves).column
    return SECTIONS[name]


def _column_lines(T: _Topo, sh: _Shape) -> list:
    """Where along a room its columns stand (the frame lines, u); [] = it has none, or no room for them."""
    room, fr = sh.r, sh.frame
    if room.columns not in ("walls", "grid"):
        return []
    h, b, _tw, _tf = _section(room.column_section, room.eaves)
    gap = _wall_gap(T, sh)
    iu, iv = gap + b / 2 + 0.02, gap + h / 2
    if fr.umax - fr.umin < 2 * iu + 0.5 or fr.vmax - fr.vmin < 2 * iv + 0.5:
        return []
    return _spread(fr.umin + iu, fr.umax - iu, room.column_bay or sizes(room.eaves).bay,
                   MOST // 2 if room.columns == "walls" else 64)


def _with_steel(sh: _Shape) -> bool:
    return sh.r.roof != "open" and sh.r.steel in STEELS[1:]


def _corner_columns(T: _Topo, sh: _Shape) -> list:
    """The columns under the roof steel at an L, T or U shaped room's inner corners (task 0834e), as ``_column_points``
    gives the rows – kept apart from them: a crane's runway stands on the rows."""
    if not _with_steel(sh) or sh.r.columns not in ("walls", "grid"):
        return []
    from . import workshop_steel as _steel
    return _steel.corner_columns(T, sh)


def _column_points(T: _Topo, sh: _Shape) -> list:
    """Where a room's columns stand: (x, y, height). Along its two long walls, or on a grid."""
    room, fr = sh.r, sh.frame
    us = _column_lines(T, sh)
    if not us:
        return []
    if _with_steel(sh):                              # task 0834e: … and beside an inner corner
        from . import workshop_steel as _steel
        us = _steel.with_corners(T, sh, us)
    sz = sizes(room.eaves)
    h, b, _tw, _tf = _section(room.column_section, room.eaves)
    gap = _wall_gap(T, sh)
    iu, iv = gap + b / 2 + 0.02, gap + h / 2
    if room.columns == "walls":
        vs = [fr.vmin + iv, fr.vmax - iv]
        if fr.prof is not None and len(fr.prof.bays) > 1:                     # task 0820a: a row under every valley
            vs[1:1] = [v for v in fr.prof.valleys if vs[0] + 1.0 < v < vs[-1] - 1.0]
    else:
        vs = _spread(fr.vmin + iv, fr.vmax - iv, room.column_across or room.column_bay or sz.bay, 64)
    out = []
    n = len(sh.poly)
    lim = min(iu, iv) - 1e-3
    for u in us:
        for v in vs:
            x, y = u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy
            if not _point_in(sh.poly, x, y) or any(_point_in(hole, x, y) for hole in sh.holes):
                continue
            if any(_seg_dist(x, y, *sh.poly[i], *sh.poly[(i + 1) % n]) < lim for i in range(n)):
                continue
            top = fr.under_uv(u, v) if room.roof != "open" else room.eaves
            if fr.prof is not None and fr.prof.glazed:   # task 0820a: half under a raised strip: up to the main roof
                sides = [fr.under_uv(u, v + k * h / 2) for k in (-1.05, 1.05)]
                top = min(sides) if max(sides) - min(sides) > 0.3 else top
            out.append((x, y, top))
    return out


def _h_column(part: Part, x: float, y: float, top: float, sec: tuple, u, full: bool) -> None:
    """An H section standing at (x, y): its flanges lie along ``u``, its web across."""
    h, b, tw, tf = sec
    ux, uy = u
    vx, vy = -uy, ux
    for sg in (-1.0, 1.0):
        c = (x + vx * sg * (h / 2 - tf / 2), y + vy * sg * (h / 2 - tf / 2))
        part.box(c, u, b, tf, 0.0, top, "column", bottom=None)
    part.box((x, y), u, tw, h - 2 * tf, 0.0, top, "column", bottom=None)
    if full:
        part.box((x, y), u, b + 0.16, h + 0.16, 0.0, 0.025, "column_base", bottom=None)


def _build_columns(T: _Topo, sh: _Shape, pts: list) -> Part:
    part = Part(f"columns {sh.r.id}", "frame")
    sec = _section(sh.r.column_section, sh.r.eaves)
    fr = sh.frame
    low = None
    if sh.r.steel in ("timber", "concrete") and sh.r.roof != "open":      # task 0820a: these beams lie on the columns
        from . import workshop_steel as _steel
        low = _steel.seat(T, sh, sec[0])
    for x, y, top in pts:
        if low is not None:
            top = min(top, max(low(x, y), 0.5))
            if sh.r.steel == "concrete":
                part.box((x, y), (fr.ux, fr.uy), max(sec[1], 0.40), sec[0], 0.0, top, "concrete", bottom=None)
                continue
        _h_column(part, x, y, top, sec, (fr.ux, fr.uy), True)
    return part


def _build_single_columns(T: _Topo) -> Part:
    part = Part("columns", "frame")
    for c in T.columns:
        sh = next((s for s in T.shapes if _point_in(s.poly, c.x, c.y)), None)
        eaves = sh.r.eaves if sh is not None else FREE_WALL
        top = c.height if c.height is not None else (sh.frame.under_at(c.x, c.y) if sh is not None
                                                     and sh.r.roof != "open" else eaves)
        if top < 0.05:
            continue
        a = math.radians(c.turn)
        _h_column(part, c.x, c.y, top, _section(c.section, eaves), (math.cos(a), math.sin(a)), True)
    return part


def _lamp_points(T: _Topo, sh: _Shape) -> list:
    """Where a room's lamps hang: (x, y, z of the light, z of the roof above)."""
    room, fr = sh.r, sh.frame
    if room.lamps not in ("highbay", "line") or room.roof == "open":
        return []
    sz = sizes(room.eaves)
    du, dv = fr.umax - fr.umin, fr.vmax - fr.vmin
    step = max(room.lamp_spacing or sz.lamp_spacing, CLOSEST, math.sqrt(du * dv / MOST))
    drop = room.lamp_drop if room.lamp_drop is not None else sz.lamp_drop
    z = max(1.9, room.eaves - drop)
    gap = _wall_gap(T, sh)
    out = []
    n = len(sh.poly)
    nu = max(1, int(round(du / step)))
    nv = max(1, int(round(dv / step)))
    for i in range(nu):
        for k in range(nv):
            u = fr.umin + (fr.umax - fr.umin) * (i + 0.5) / nu
            v = fr.vmin + (fr.vmax - fr.vmin) * (k + 0.5) / nv
            x, y = u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy
            if not _point_in(sh.poly, x, y) or any(_point_in(hole, x, y) for hole in sh.holes):
                continue
            if any(_seg_dist(x, y, *sh.poly[e], *sh.poly[(e + 1) % n]) < gap + 0.2 for e in range(n)):
                continue
            top = fr.under_uv(u, v)
            low = _ceiling(T, sh, v, u)              # task 0624: under the roof steel
            out.append((x, y, min(z, top - 0.05, low - 0.3 if low is not None else math.inf), top))
    return out


def _build_lamps(T: _Topo, sh: _Shape, pts: list) -> Part:
    part = Part(f"lamps {sh.r.id}", "lamps")
    fr = sh.frame
    u = (fr.ux, fr.uy)
    for x, y, z, top in pts:
        if sh.r.lamps == "highbay":
            part.tube((x, y, z), (x, y, z + 0.16), 0.20, "lamp_body", 8, r1=0.09, cap0="lamp_glow")
            if top - (z + 0.16) > 0.02:
                part.beam((x, y, z + 0.16), (x, y, top), 0.02, 0.02, "lamp_body", (1.0, 0.0, 0.0), ends=False)
        else:
            part.box((x, y), u, 1.5, 0.12, z, z + 0.06, "lamp_body", bottom="lamp_glow")
            if top - (z + 0.06) > 0.05:
                for sg in (-0.6, 0.6):
                    c = (x + fr.ux * sg, y + fr.uy * sg)
                    part.beam((c[0], c[1], z + 0.06), (c[0], c[1], top), 0.012, 0.012, "lamp_body", (1.0, 0.0, 0.0),
                              ends=False)
    return part


# ----------------------------------------------------------------------------------------------------------------------
# openings: the frame and the still leaf
# ----------------------------------------------------------------------------------------------------------------------

def opening_spec(ws: Workshop, oid: str, topo: "_Topo | None" = None, o: Opening | None = None) -> dict:
    """Where an opening is, for whatever hangs a door in it: its ``centre`` on the wall's centre line at floor
    level (``level`` = that floor's height, task 0630a: a door's root stands at z = level), the direction ``along`` the wall, ``inner`` (the unit normal to the side the leaf and its gear are on),
    width / height / sill / kind / open, the wall's ``thickness`` and ``hinges`` (floor points, one per leaf)."""
    T = topo or _Topo(ws)
    o = o or ws.opening(oid)                         # (``o``: a caller that holds it – no search through the site's)
    if _wrong(o) or o.kind not in OPENINGS:
        raise WorkshopError("This opening has a setting that does not hold what it should – see the checks.")
    mine = T.of_wall.get(o.wall, ())
    if not mine:
        raise WorkshopError("This opening's wall is not there (or cannot be built).")
    if len(mine) != 1:
        raise WorkshopError("An opening cannot sit in a curved wall yet – make the wall straight or move the opening.")
    s = T.segs[mine[0]]
    side = T.inner_side(o)
    ix, iy = -s.dy * side, s.dx * side
    cx, cy = s.ax + s.dx * o.at, s.ay + s.dy * o.at
    leaves = OPENINGS[o.kind].leaves if o.kind in ("door", "double", "gate") else 0
    t = s.wall.thickness
    off = t / 2 - 0.03
    hinges = []
    if leaves == 1:
        hinges = [(cx - s.dx * o.width / 2 + ix * off, cy - s.dy * o.width / 2 + iy * off)]
    elif leaves == 2:
        hinges = [(cx - s.dx * o.width / 2 + ix * off, cy - s.dy * o.width / 2 + iy * off),
                  (cx + s.dx * o.width / 2 + ix * off, cy + s.dy * o.width / 2 + iy * off)]
    return {"id": o.id, "kind": o.kind, "wall": o.wall, "centre": (cx, cy), "along": (s.dx, s.dy), "inner": (ix, iy),
            "width": o.width, "height": o.height, "sill": o.sill, "open": o.open, "thickness": t, "hinges": hinges,
            "wall_height": T.H[o.wall], "level": T.wall_level.get(o.wall, 0.0)}


def _build_opening(T: _Topo, o: Opening):
    """One opening's frame part and its still leaf (None for a window: its glass is in the frame part)."""
    sp = opening_spec(T.ws, o.id, T, o)
    frame = Part(f"opening {o.id} frame", "openings")
    leaf = Part(f"opening {o.id} leaf", "openings")
    (cx, cy), (dx, dy), (ix, iy) = sp["centre"], sp["along"], sp["inner"]
    t, wd, ht, sill = sp["thickness"], o.width, min(o.height, sp["wall_height"] - o.sill), max(o.sill, 0.0)
    m = o.material
    opn = min(max(o.open, 0.0), 1.0)

    def at(s, off, z):
        return (cx + dx * s + ix * off, cy + dy * s + iy * off, z)

    def fl(s, off):
        return (cx + dx * s + ix * off, cy + dy * s + iy * off)

    along, inward = (dx, dy, 0.0), (ix, iy, 0.0)
    if o.kind == "window":
        from . import workshop_outside as _outside
        style = _outside.style_of(o)                 # task 0820a: a band of windows, a glass front
        f = 0.06
        dep = min(0.16 if style == "front" else 0.08, t)
        for s in (-wd / 2 + f / 2, wd / 2 - f / 2):
            frame.beam(at(s, 0, sill), at(s, 0, sill + ht), f, dep, "frame", inward)
        for z in (sill + f / 2, sill + ht - f / 2):
            frame.beam(at(-wd / 2 + f, 0, z), at(wd / 2 - f, 0, z), dep, f, "frame")
        n = max(0, int(math.ceil(wd / 1.5)) - 1)
        for k in range(n):
            s = -wd / 2 + wd * (k + 1) / (n + 1)
            frame.beam(at(s, 0, sill + f), at(s, 0, sill + ht - f), 0.05, dep * 0.8, "frame", inward, ends=False)
        rows = []
        if style == "front":                         # rails every 2.4 m or less
            k = int(math.ceil(ht / 2.4))
            rows = [sill + ht * i / k for i in range(1, k)]
        elif style == "band" and ht > 1.0:           # a row of vents along the top
            rows = [sill + ht - 0.4]
        for z in rows:
            frame.beam(at(-wd / 2 + f, 0, z), at(wd / 2 - f, 0, z), dep * 0.8, 0.05, "frame", ends=False)
        a, b = fl(wd / 2 - f, 0.0), fl(-wd / 2 + f, 0.0)
        if (b[0] - a[0]) * iy - (b[1] - a[1]) * ix < 0:          # one pane, seen from outside (away from ``inner``)
            a, b = b, a
        frame.wallrect(a, b, sill + f, sill + ht - f, 0.0, wd - 2 * f, "glass", m)
        return frame, None
    f = 0.05
    if o.kind in ("door", "double", "gate"):
        dep = t + 0.02
        for s in (-wd / 2 + f / 2, wd / 2 - f / 2):
            frame.beam(at(s, 0, 0.0), at(s, 0, ht), f, dep, "frame", inward)
        frame.beam(at(-wd / 2 + f, 0, ht - f / 2), at(wd / 2 - f, 0, ht - f / 2), dep, f, "frame")
        lt = 0.045 if o.kind != "gate" else 0.07
        clear = wd - 2 * f
        n = OPENINGS[o.kind].leaves
        lw = clear / n - 0.006
        off = t / 2 - lt / 2 - 0.005
        a = math.radians(90.0 * opn)
        for k in range(n):
            sg = 1.0 if k == 0 else -1.0             # the leaf runs from its hinge towards the middle
            hs = -sg * (clear / 2)
            ca, sa = math.cos(a), math.sin(a)
            # along the leaf: the wall's direction turned towards the inside by the opening angle
            lx, ly = sg * dx * ca + ix * sa, sg * dy * ca + iy * sa
            hx, hy = cx + dx * hs + ix * off, cy + dy * hs + iy * off
            c = (hx + lx * lw / 2, hy + ly * lw / 2)
            leaf.box(c, (lx, ly), lw, lt, 0.01, ht - f - 0.005, "leaf", m)
            px, py = hx + lx * (lw - 0.09), hy + ly * (lw - 0.09)       # the handle near the free edge
            nx, ny = -ly, lx
            for sd in (-1.0, 1.0):
                q = (px + nx * sd * (lt / 2 + 0.03), py + ny * sd * (lt / 2 + 0.03))
                leaf.beam((q[0] - lx * 0.06, q[1] - ly * 0.06, 1.05), (q[0] + lx * 0.06, q[1] + ly * 0.06, 1.05),
                          0.02, 0.02, "hardware")
        if sill > EPS and (o.more or {}).get("steps"):          # task 0820a: a door over outside steps stands on its
            frame.lift(sill)                         # sill (without steps it stays where it was drawn before)
            leaf.lift(sill)
        return frame, leaf
    off = t / 2 + 0.06
    if o.kind == "roller":
        # guides up to the roll, the barrel on two end plates or in a hood round the full roll – the roll the
        # moving door of 0622 winds onto (core/workshop_doors.coil; task 0622a)
        from . import workshop_doors as _doors
        c = _doors.coil(sp)
        g = 0.09
        for s in (-wd / 2 - g / 2 + 0.02, wd / 2 + g / 2 - 0.02):
            frame.beam(at(s, off, 0.0), at(s, off, c["guide"]), g, 0.11, "hardware", inward)
        ay, az, rf = off + c["axle_y"], c["axle_z"], c["full"]
        if _doors.door_of(o).hood == "box":
            y0, y1, z0, z1 = t / 2, ay + rf + 0.05, c["guide"] - 0.02, az + rf + 0.05
            frame.beam(at(-wd / 2 - 0.15, (y0 + y1) / 2, (z0 + z1) / 2), at(wd / 2 + 0.15, (y0 + y1) / 2, (z0 + z1) / 2),
                       y1 - y0, z1 - z0, "hardware")
        else:
            for s in (-wd / 2 - 0.06, wd / 2 + 0.06):              # the end plates the barrel turns in
                frame.beam(at(s, ay - rf - 0.03, az), at(s, ay + rf + 0.03, az), 0.012, 2 * rf + 0.06, "hardware")
                frame.beam(at(s, t / 2, az + rf - 0.03), at(s, ay - rf - 0.03, az + rf - 0.03), 0.012, 0.06,
                           "hardware")                              # the arm to the wall
            frame.tube(at(-wd / 2 - 0.07, ay, az), at(wd / 2 + 0.07, ay, az), _doors.COIL_BARREL - 0.002,
                       "hardware", n=16)
        z0 = opn * max(0.0, ht - 0.15)
        a, b = fl(-wd / 2, off), fl(wd / 2, off)
        leaf.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (dx, dy), wd, 0.02, z0 + 0.08, ht + 0.05, "leaf", m)
        leaf.beam(at(-wd / 2, off, z0 + 0.04), at(wd / 2, off, z0 + 0.04), 0.07, 0.08, "hardware")
        return frame, leaf
    # sectional: panels on tracks that run up, round a bend and back under the roof – the path the moving door of
    # 0622 follows (core/workshop_doors.track; task 0622a)
    from . import workshop_doors as _doors
    rise, rad, run = _doors.track(sp)
    pts = [(0.0, 0.0)] + [_doors.track_point(rise + rad * math.pi / 2 * k / 6, rise, rad) for k in range(7)]
    pts.append(_doors.track_point(rise + rad * math.pi / 2 + run, rise, rad))
    for s in (-wd / 2 - 0.04, wd / 2 + 0.04):
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            frame.beam(at(s, off + 0.02 + y0, z0), at(s, off + 0.02 + y1, z1), 0.05, 0.07, "hardware", along,
                       ends=False)
    n = max(2, int(round(ht / 0.6)))
    ph = ht / n
    lift = opn * ht
    for k in range(n):                               # each panel with its two rollers on the track
        (yb, zb), (ty, tz) = _doors.panel_place(k * ph, lift, ph, rise, rad)
        a = (yb + ty * 0.004, zb + tz * 0.004)
        b = (yb + ty * (ph - 0.004), zb + tz * (ph - 0.004))
        leaf.beam(at(0.0, off + a[0], a[1]), at(0.0, off + b[0], b[1]), wd, 0.045, "leaf",
                  up=(ix * tz + 0.0, iy * tz + 0.0, -ty), m=m)
    return frame, leaf


# ----------------------------------------------------------------------------------------------------------------------
# all of it: what parts there are, building them, what a change touches
# ----------------------------------------------------------------------------------------------------------------------

# task 0624: what stands in a workshop besides walls, rooms, openings and columns comes from modules of its own; each
# gives ``plan(T, detail) -> {name: fn}``, ``changes(T, rooms, **items) -> {name}``, ``check(ws, T) -> [Problem]`` and
# may give ``ceiling_at(T, shape, v)`` (the lowest thing under a room's roof – the lamps hang under it)
# 0630a: workshop_site = aprons, yards, levels; 0820a: workshop_outside = canopies, docks, outside steps; 0860c:
# workshop_wall_fittings = vents, ladders, lamps, bollards, signs … on and beside the outer walls
ADDONS = ("workshop_steel", "workshop_mezz", "workshop_marks", "workshop_site", "workshop_outside", "workshop_wall_fittings")


_ADDONS: dict = {}                                    # task 0820c: every lamp of every room asks


def _addons() -> list:
    names = ADDONS + LOOK_ADDONS
    if names not in _ADDONS:
        import importlib
        _ADDONS[names] = [importlib.import_module(f"{__package__}.{name}") for name in names]
    return _ADDONS[names]


LOOK_ADDONS = ("workshop_fittings",)                 # task 0820b: what two looks need as real shapes: rails, solar panels


def _ceiling(T: _Topo, sh: _Shape, v: float, u: float | None = None):
    lows = [c for c in (getattr(m, "ceiling_at", lambda *_a: None)(T, sh, v, u) for m in _addons()) if c is not None]
    return min(lows) if lows else None


def _plan(T: _Topo, detail: str) -> dict:
    """{part name: a function that makes it} – every part of the workshop at this level of detail, nothing built."""
    if detail not in DETAILS:
        raise WorkshopError(f"The level of detail is \"simple\" or \"full\", not \"{detail}\".")
    full = detail == "full"
    plan = {}
    for wid in T.of_wall:
        plan[f"wall {wid}"] = lambda w=T.walls[wid]: _build_wall(T, w, full)
        if full and _has_flashings(T, T.walls[wid]):           # task 0621a
            plan[f"flashings {wid}"] = lambda w=T.walls[wid]: _build_flashings(T, w)
    for v in T.fills:
        if not isinstance(v, tuple) and _area([p for p, _e in T.fills[v]]) > 0:
            plan[f"node {v}"] = lambda v=v: _build_node(T, v)
    for sh in T.shapes:
        rid = sh.r.id
        plan[f"floor {rid}"] = lambda sh=sh: _build_floor(T, sh)
        if sh.r.roof != "open":
            cache = {}

            def both(sh=sh, cache=cache):
                if "r" not in cache:
                    cache["r"] = _build_roof(T, sh, full)
                return cache["r"]
            plan[f"roof {rid}"] = lambda both=both: both()[0]
            if full and (sh.r.roof in PITCH_RANGE or sh.r.gutters != "standard") and _has_trim(T, sh):
                plan[f"trim {rid}"] = lambda both=both: both()[1]
        if full:
            cols = _column_points(T, sh) + _corner_columns(T, sh)
            if cols:
                plan[f"columns {rid}"] = lambda sh=sh, cols=cols: _build_columns(T, sh, cols)
            lamps = _lamp_points(T, sh)
            if lamps:
                plan[f"lamps {rid}"] = lambda sh=sh, lamps=lamps: _build_lamps(T, sh, lamps)
    if full:
        if T.columns:
            plan["columns"] = lambda: _build_single_columns(T)
        for o in T.openings:
            if len(T.of_wall.get(o.wall, ())) != 1 or o.kind not in OPENINGS:
                continue
            w = T.walls[o.wall]
            if not any(True for _h in _wall_holes_of(T, w, o)):
                continue
            cache = {}

            def pair(o=o, cache=cache):
                if "p" not in cache:
                    cache["p"] = _build_opening(T, o)
                return cache["p"]
            plan[f"opening {o.id} frame"] = lambda pair=pair: pair()[0]
            if o.kind != "window":
                plan[f"opening {o.id} leaf"] = lambda pair=pair: pair()[1]
    lifted = _lifted(T, plan)                        # task 0630a: every part at its building's floor level
    for mod in _addons():                            # task 0624
        more = mod.plan(T, detail)
        if not getattr(mod, "ABSOLUTE", False):      # task 0630a: an add-on's parts are lifted too (its own heights:
            more = {n: _lift_one(T, n, fn, T.room_level.get(n.partition(" ")[2]) if n.startswith("steel ")
                                 else None) for n, fn in more.items()}           # ABSOLUTE = True, as the yards)
        lifted.update(more)
    return lifted


def _lift_one(T: _Topo, name: str, fn, dz):
    """``fn`` (a part's maker) with its part lifted by ``dz`` – or, ``dz`` None, each face by the level under it."""
    if not T.any_level:
        return fn
    if dz is None:
        return lambda fn=fn: T.lift_faces(fn())
    return fn if not dz else (lambda fn=fn, dz=dz: fn().lift(dz))


def _lifted(T: _Topo, plan: dict) -> dict:
    """The plan's makers with their parts at their building's floor level (task 0630a): one place for every builder
    of this file – a wall, its flashings and its openings at its wall's level, a corner at its walls', a room's parts
    at its room's, the single columns face by face."""
    if not T.any_level:
        return plan
    op_wall = {o.id: o.wall for o in T.openings}
    nodes = {str(v): lv for v, lv in T.node_level.items() if not isinstance(v, tuple)}
    out = {}
    for name, fn in plan.items():
        head, _sp, rest = name.partition(" ")
        if head in ("wall", "flashings"):
            dz = T.wall_level.get(rest, 0.0)
        elif head == "node":
            dz = nodes.get(rest, 0.0)
        elif head in ("floor", "roof", "trim", "columns", "lamps") and rest in T.room_level:
            dz = T.room_level[rest]
        elif head == "opening":
            dz = T.wall_level.get(op_wall.get(rest.rpartition(" ")[0], ""), 0.0)
        else:
            dz = None                                # "columns": the single columns, each in its own room
        out[name] = _lift_one(T, name, fn, dz)
    return out


def _wall_holes_of(T: _Topo, w: Wall, o: Opening) -> list:
    """The hole this one opening makes in its wall (empty when none of it lies in the wall)."""
    s = T.segs[T.of_wall[w.id][0]]
    la, ra, lb, rb = _ends(s)
    lo, hi = max(la, ra) + 0.01, min(lb, rb) - 0.01
    H = T.H[w.id]
    if not (o.width > EPS and o.height > EPS):
        return []
    s0, s1 = max(o.at - o.width / 2, lo), min(o.at + o.width / 2, hi)
    z0, z1 = max(o.sill, 0.0), min(o.sill + o.height, H)
    return [(s0, s1, z0, z1)] if s1 - s0 > 0.01 and z1 - z0 > 0.01 else []


def _has_trim(T: _Topo, sh: _Shape) -> bool:
    if sh.frame.prof is not None or sh.r.gutters != "standard":               # task 0820a
        from . import workshop_roofs as _roofs
        return _roofs.has_trim(T, sh)
    if sh.r.roof in ("pitched", "sawtooth"):
        return True
    fr = sh.frame
    for j, fwd in sh.hedges:
        s = T.segs[j]
        if abs(s.dx * fr.ux + s.dy * fr.uy) >= 0.999 and T.side.get((j, not fwd)) in (None, sh) \
                and not sh.under and abs(s.ax * fr.vx + s.ay * fr.vy - fr.vmin) < 1e-3 and s.L >= 0.5:
            return True
    return False


def part_names(ws: Workshop, detail: str = "full") -> list:
    """The names of every part ``parts`` would give, without building one."""
    return list(_plan(_Topo(ws), detail))


def parts(ws: Workshop, detail: str = "full", only=None, problems: list | None = None) -> dict:
    """The workshop's parts: ``{name: Part}``.

    ``detail``: "simple" = the shell (walls, roofs, floors, openings as holes), "full" = also frames and still
    leaves, columns, lamps, the plinth, gutters and trims. ``only``: build just these names (from ``changes``).
    A part that cannot be made is left out; with ``problems`` (a list) it is named there instead of raising."""
    if detail not in DETAILS:
        raise WorkshopError(f"The level of detail is \"simple\" or \"full\", not \"{detail}\".")
    if problems is None:
        plan = _plan(_Topo(ws), detail)
    else:
        try:
            plan = _plan(_Topo(ws), detail)
        except Exception as e:                       # noqa: BLE001 – a redraw must never stop
            problems.append(Problem("build", f"The workshop could not be drawn ({type(e).__name__}).",
                                    ("workshop", "")))
            return {}
    want = plan if only is None else [n for n in plan if n in set(only)]
    out = {}
    for name in want:
        if problems is None:
            part = plan[name]()
        else:
            try:
                part = plan[name]()
            except Exception as e:                   # noqa: BLE001 – a redraw must never stop on one part
                problems.append(Problem("build", f"The part \"{_q(name)}\" could not be drawn "
                                                 f"({type(e).__name__}).", ("part", name)))
                continue
        part.name = name
        out[name] = part
    return out


def topology(ws: Workshop) -> frozenset:
    """Which rooms there are and which walls go round each – to see whether a change made rooms appear, vanish or
    swap walls (a corner dragged across a wall): take it before the change and hand it to ``changes(was=…)``."""
    T = _Topo(ws)
    rooms = {(sh.r.id, tuple(T.loop_walls(sh)), sh.inside.r.id if sh.inside is not None else "") for sh in T.shapes}
    loose = {("", wid, "") for wid, mine in T.of_wall.items()
             if not any(T.side.get((j, f)) is not None for j in mine for f in (True, False))}
    return frozenset(rooms | loose)


def changes(ws: Workshop, node=None, wall=None, room=None, opening=None, detail: str = "full", was=None,
            level=None, **items) -> set:
    """The names of the parts a change touches – after the change was made to ``ws``. One of: a moved corner
    (``node``), a changed wall (its thickness, height, curve, material …), a changed room setting, a changed or
    moved opening. Never too few: a corner takes the walls at it, the rooms beside those and every wall round
    those rooms (their mitres and gables); an opening only its wall and itself (and the gutters whose downpipes stand clear of it, task 0820a). Parts that are new or gone show
    when ``part_names`` is compared before and after. ``was``: the ``topology`` from before the change – when the
    rooms are no longer the same rooms, every part is named. ``level`` (task 0630a): a room id whose BUILDING's floor
    level changed, or that was moved – every part of that building, its aprons, what stands in it and the loose walls at
    its corners with their doors (task 0834e). ``yard=`` names a yard's part. An
    opening's apron goes with its frame."""
    T = _Topo(ws)
    plan = _plan(T, detail)
    if was is not None and was != topology(ws):
        return set(plan)
    walls, door_walls, nodes, shapes, ops = set(), set(), set(), [], set()

    def add_shape(sh):
        if sh is not None and sh not in shapes:
            shapes.append(sh)
            if sh.inside is not None and sh.inside not in shapes:
                shapes.append(sh.inside)

    def add_wall(wid):
        w = T.walls[wid]
        walls.add(wid)
        nodes.update((w.a, w.b))
        for sh in T.rooms_at(wid):
            add_shape(sh)

    if node is not None:
        door_walls |= T.walls_at(node)
        nodes.add(node)
        for wid in T.walls_at(node):
            add_wall(wid)
    if wall is not None and wall in T.walls:
        door_walls.add(wall)
        add_wall(wall)
    if level is not None and level in T.shape_of:   # task 0630a: a building's level – all of it
        for sh in T.buildings.get(T.building[id(T.shape_of[level])], ()):
            add_shape(sh)
            door_walls |= set(T.loop_walls(sh))
            for wid in T.loop_walls(sh):
                add_wall(wid)
            for j, _f in sh.spurs:
                add_wall(T.segs[j].wall.id)
                door_walls.add(T.segs[j].wall.id)
        for v in list(nodes):                        # task 0834e: a loose wall at one of its corners is pulled along
            for wid in T.walls_at(v):                # when the building moves, its doors and the room beside it too
                door_walls.add(wid)
                add_wall(wid)
    if room is not None and room in T.shape_of:
        sh = T.shape_of[room]
        add_shape(sh)
        door_walls |= set(T.loop_walls(sh))
        for wid in T.loop_walls(sh):
            add_wall(wid)
        for other in T.shapes:                       # a free-standing room inside this one
            if other.inside is sh:
                add_shape(other)
    for sh in list(shapes):
        for wid in T.loop_walls(sh):
            w = T.walls[wid]
            walls.add(wid)
            nodes.update((w.a, w.b))
    for v in list(nodes):                            # the walls that are mitred against a changed wall
        walls |= T.walls_at(v)
    out = set()
    for wid in walls:
        w = T.walls[wid]
        out.update((f"wall {wid}", f"flashings {wid}", f"node {w.a}", f"node {w.b}"))
    if opening is not None:
        o = next((o for o in T.ws.openings if o.id == opening), None)
        if o is not None:
            out.update((f"wall {o.wall}", f"flashings {o.wall}", f"rails {o.wall}"))
            ops.add(o.id)
            out.update(f"trim {sh.r.id}" for sh in T.rooms_at(o.wall)         # task 0820a: its downpipes stand clear
                       if sh.frame.prof is not None or sh.r.gutters != "standard")                  # of the doors
            from . import workshop_wall_fittings as _small                              # task 0860c: its lamp, its bollards …
            out |= _small.names(T, o.wall)
    for o in T.ws.openings:
        if o.wall in door_walls or o.id in ops:
            out.update((f"opening {o.id} frame", f"opening {o.id} leaf", f"apron {o.id}"))
        elif o.wall in walls:                        # task 0630a: a wall moved – its doors' aprons with it
            out.add(f"apron {o.id}")
        if (o.more and o.wall in walls) or o.id in ops:                                      # task 0820a
            from . import workshop_outside as _outside
            out |= _outside.names(T, o)
    for sh in shapes:
        rid = sh.r.id
        out.update((f"floor {rid}", f"roof {rid}", f"trim {rid}", f"columns {rid}", f"lamps {rid}"))
    if shapes:
        out.add("columns")
    rooms = {sh.r.id for sh in shapes}               # task 0624: the add-ons' parts (``items``: mezzanine=, marking=)
    for mod in _addons():
        out |= mod.changes(T, rooms, **items)
    if level is not None or (shapes and any(T.room_level.values())):    # task 0630a: the markings on a floor that went
        # up or down – also where a floor's border passed them (task 0834e)
        out.add("markings")
    return {n for n in out if n in plan}


def parts_of_node(ws: Workshop, node: str, detail: str = "full") -> set:
    """The parts a moved corner touches (the prototype's name for ``changes(ws, node=…)``)."""
    return changes(ws, node=node, detail=detail)


# ----------------------------------------------------------------------------------------------------------------------
# what the tab shows about the rooms
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class RoomInfo:
    room: Room                      # its settings (a made-up Room until sync_rooms when the face is new)
    outline: list                   # the corners of its face: wall centre lines, counter-clockwise
    area: float
    walls: list                     # wall ids round it
    inside: str | None              # the room it stands in (a free-standing room in a hall)
    ridge: tuple                    # the unit direction its ridge (or long side) runs
    synced: bool                    # False: this face is not in ``rooms`` yet – call sync_rooms


def layout(ws: Workshop) -> list:
    """The rooms as built: one ``RoomInfo`` per closed face of the walls."""
    T = _Topo(ws)
    return [RoomInfo(sh.room, list(sh.poly), sh.area, T.loop_walls(sh),
                     sh.inside.r.id if sh.inside is not None else None, (sh.frame.ux, sh.frame.uy), not sh.made)
            for sh in T.shapes]


def wall_heights(ws: Workshop) -> dict:
    """{wall id: the height it is built to} (without the gable a sloped roof adds)."""
    return dict(_Topo(ws).H)


def lamp_points(ws: Workshop, rid: str) -> list:
    """Where a room's lamps hang: (x, y, z) – for real lights at the same spots (z with its building's level)."""
    T = _Topo(ws)
    sh = T.shape_of.get(rid)
    lv = T.room_level.get(rid, 0.0)
    return [(x, y, z + lv) for x, y, z, _top in _lamp_points(T, sh)] if sh is not None else []


def lamps_of(ws: Workshop) -> dict:
    """{room id: ``lamp_points`` of it} of every room as built that has lamps (task 0820c: 200 halls asked one by one
    were worked out 200 times)."""
    T = _Topo(ws)
    return {rid: [(x, y, z + T.room_level.get(rid, 0.0)) for x, y, z, _top in _lamp_points(T, sh)]
            for rid, sh in T.shape_of.items() if sh.room.lamps != "none"}


def column_points(ws: Workshop, rid: str) -> list:
    """Where a room's columns stand: (x, y, z of the top) – a crane's runway sits on them (0623). The top is the
    column's height over its floor plus the building's level (task 0630a; level 0: its height)."""
    T = _Topo(ws)
    sh = T.shape_of.get(rid)
    lv = T.room_level.get(rid, 0.0)
    return [(x, y, h + lv) for x, y, h in _column_points(T, sh) + _corner_columns(T, sh)] if sh is not None else []


def room_level(ws: Workshop, rid: str) -> float:
    """The floor level a room is built at: its building's (task 0630a; 0 for a room that is not built)."""
    return _Topo(ws).room_level.get(rid, 0.0)


@dataclass
class RoomFrame:
    """A room as built, in its own directions (task 0623a: what a crane's runway is laid out from – read this, never
    the topology's privates). u runs along the ridge (or the long side), v across; ``umin`` … ``vmax`` bound the
    room's outline (the walls' centre lines) in those directions. Metres, z above the floor."""
    id: str
    name: str
    roof: str                       # ROOFS
    eaves: float
    ux: float
    uy: float
    vx: float
    vy: float
    umin: float
    umax: float
    vmin: float
    vmax: float
    wall_gap: float                 # half the thickest wall round it: a wall's inner face lies this far in
    columns: list                   # its own columns (setting ``columns``): (x, y, top) – the rows, without the ones
    #                                 at an L-shaped room's inner corners (``column_points`` has those too)
    section: tuple                  # their H section (depth across the room, flange width, web, flange)
    lamps: str                      # LAMP_KINDS
    lamp_drop: float                # how far the lamps hang under the eaves (the size table's when not set)
    lamp_drop_set: float | None     # the room's own setting (None: by the size table)
    outline: list                   # its corners (x, y), the walls' centre lines
    holes: list                     # the outlines of the rooms standing in it
    spurs: list                     # ((x0, y0), (x1, y1), half its thickness) of the wall pieces that end inside it
    inside: str | None              # the room it stands in
    _frame: object = field(default=None, repr=False)
    level: float = 0.0              # task 0630a: its building's floor level – every z of this frame stands on it

    @property
    def vm(self) -> float:
        return (self.vmin + self.vmax) / 2.0

    def under(self, v: float) -> float:
        """The roof's underside at v across the room (an open room: its eaves; a hipped roof: at the room's ends, where
        it is lowest – a crane goes there)."""
        if self.roof == "open":
            return self.eaves
        return self._frame.under_uv(min(self.umin + self.wall_gap, (self.umin + self.umax) / 2), v)

    def uv(self, x: float, y: float) -> tuple:
        return (x * self.ux + y * self.uy, x * self.vx + y * self.vy)

    def xy(self, u: float, v: float) -> tuple:
        return (u * self.ux + v * self.vx, u * self.uy + v * self.vy)


def _room_frames(T: _Topo) -> dict:
    out = {}
    for sh in T.shapes:
        fr, r = sh.frame, sh.r
        drop = r.lamp_drop if r.lamp_drop is not None else sizes(r.eaves).lamp_drop
        spurs = [((T.segs[j].ax, T.segs[j].ay), (T.segs[j].bx, T.segs[j].by), T.segs[j].h) for j, fwd in sh.spurs
                 if fwd]
        out[r.id] = RoomFrame(r.id, r.name, r.roof, r.eaves, fr.ux, fr.uy, fr.vx, fr.vy, fr.umin, fr.umax, fr.vmin,
                              fr.vmax, _wall_gap(T, sh), _column_points(T, sh), _section(r.column_section, r.eaves),
                              r.lamps, drop, r.lamp_drop, list(sh.poly), [list(h) for h in sh.holes], spurs,
                              sh.inside.r.id if sh.inside is not None else None, fr, T.room_level.get(r.id, 0.0))
    return out


def room_frames(ws: Workshop) -> dict:
    """{room id: ``RoomFrame``} of every room as built (one pass over the walls)."""
    return _room_frames(_Topo(ws))


def room_frame(ws: Workshop, rid: str) -> RoomFrame | None:
    """The ``RoomFrame`` of one room as built (None: no closed face of the walls is that room)."""
    return room_frames(ws).get(rid)


# ----------------------------------------------------------------------------------------------------------------------
# checks in plain words
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Problem:
    """Something the window tells the user. ``text`` is the sentence; where it holds ``{name}`` the number is in
    ``values`` as (value, kind) with kind "distance", "size" or "angle" (``core/units.py``): ``sentence(show)``
    fills them in (a brace that belongs to a name stands doubled in ``text``, as ``str.format`` wants it). ``where`` = ("wall" | "room" | "opening" | "node" | "part" | "workshop", id). ``stops`` = the
    workshop cannot be built right until it is solved (else it is a remark)."""
    code: str
    text: str
    where: tuple = ("workshop", "")
    values: dict = field(default_factory=dict)
    stops: bool = True

    def sentence(self, show=None) -> str:
        show = show or _plain

        def fill(m):
            k = m.group(1)
            if k is None:
                return m.group(0)[0]                     # "{{" and "}}" stand for a brace in a name
            if k not in self.values:
                return m.group(0)
            v, kind = self.values[k]
            return show(v, kind)
        return re.sub(r"\{\{|\}\}|\{(\w+)\}", fill, self.text)


def _plain(value: float, kind: str) -> str:
    return f"{value:.0f}°" if kind == "angle" else f"{value:.2f} m"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _q(text) -> str:
    """A name as it goes into a ``Problem``'s text: its braces doubled, so they are not taken for a number's place."""
    return str(text).replace("{", "{{").replace("}", "}}")


def _wall_words(ws: Workshop, w: Wall) -> str:
    return f"the wall from {_q(w.a)} to {_q(w.b)}"


def _opening_words(ws: Workshop, o: Opening) -> str:
    return OPENINGS[o.kind].words.lower() if o.kind in OPENINGS else "opening"


def _cross_at(a, b, c, d) -> bool:
    """Do the segments a-b and c-d cross between their ends?"""
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = side(a, b, c), side(a, b, d), side(c, d, a), side(c, d, b)
    tol = 1e-7
    return ((d1 > tol and d2 < -tol) or (d1 < -tol and d2 > tol)) and \
           ((d3 > tol and d4 < -tol) or (d3 < -tol and d4 > tol))


def check(ws: Workshop) -> list:
    """What is wrong with the workshop, each as a ``Problem`` with a plain sentence. Empty = it can be built as
    drawn. Never raises on a workshop made of the classes here, whatever their settings hold."""
    try:
        out = _check(ws)
        T = _Topo(ws)
        for mod in _addons():                        # task 0624
            out += mod.check(ws, T)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError, RecursionError):
        return [Problem("broken", "This workshop cannot be checked: one of its settings holds something that is "
                                  "not a number, a text or a choice.", ("workshop", ""))]
    if isinstance(getattr(ws, "cranes", None), list) and ws.cranes:
        from . import workshop_runway                    # task 0623a: the cranes on their runways (lazy: it imports us)
        out += workshop_runway.check(ws)
    return out


SAME_PLACE = 0.01      # m: two corners closer than this lie at one place (task 0625a)


def _same_place(T) -> list:
    """Task 0625a (prep P0625 finding F1): two corners of walls closer than ``SAME_PLACE`` – two workshops laid on one
    spot, or a corner dropped on a corner without snapping – build two rooms on top of each other without a word. A
    loose wall end near a corner is the "gap" problem's; here only corners with two or more walls each. Cells of
    ``SAME_PLACE``: one pass, whatever the size."""
    cells: dict = {}
    for v, lst in T.inc.items():
        if isinstance(v, tuple) or len(lst) < 2 or v not in T.P:
            continue
        x, y = T.P[v]
        cells.setdefault((math.floor(x / SAME_PLACE), math.floor(y / SAME_PLACE)), []).append((v, x, y))
    out, done = [], set()
    for (i, j), here in sorted(cells.items(), key=lambda c: c[0]):
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for v, x, y in here:
                    for u, qx, qy in cells.get((i + di, j + dj), ()):
                        if u == v or frozenset((u, v)) in done:
                            continue
                        d = math.hypot(qx - x, qy - y)
                        if d < SAME_PLACE:
                            done.add(frozenset((u, v)))
                            a, b = sorted((str(u), str(v)))
                            at = "at the same place" if d < 1e-4 else "{gap} apart"
                            out.append(Problem("same_corner", f"Two corners at one place: {_q(a)} and {_q(b)} lie "
                                                              f"{at}, so walls are drawn twice there. Remove one of "
                                                              f"the rooms, or drag one corner onto the other.",
                                               ("node", a), {"gap": (d, "size")}))
    return out


def _unfit(out: list, obj, what: str, where: tuple, codes: dict | None = None) -> None:
    """The problems for the settings of one thing that do not hold what they should."""
    spec = _SETTINGS[type(obj).__name__]
    for k in _wrong(obj):
        out.append(Problem((codes or {}).get(k, "number"), f"{what}: {_setting_words(k)} is not "
                                                           f"{_KIND_WORDS[spec[k]]}.", where))


def _check(ws: Workshop) -> list:
    out = []
    T = _Topo(ws)
    P = T.P
    if T.ws is not ws:                               # only code can do this, never a field of the window
        ws = T.ws
        out.append(Problem("broken", "This workshop holds something that is not a wall, a room, an opening or a "
                                     "column. It is left out.", ("workshop", "")))
    # settings that do not hold what they should
    for k, p in ws.nodes.items():
        if _place(p) is None:
            out.append(Problem("number", f"The corner {_q(k)} has no place: it needs two numbers.", ("node", k)))
    for w in ws.walls:
        _unfit(out, w, f"Wall \"{_q(w.id)}\"", ("wall", w.id), {"thickness": "thickness"})
    for r in ws.rooms:
        _unfit(out, r, f"\"{_q(r.name)}\"" if isinstance(r.name, str) and r.name else f"Room \"{_q(r.id)}\"",
               ("room", r.id), {"eaves": "eaves", "pitch": "roof_angle", "roof": "roof", "columns": "columns",
                                "lamps": "lamps"})
    for o in ws.openings:
        _unfit(out, o, f"Opening \"{_q(o.id)}\"", ("opening", o.id), {"width": "opening_size", "height": "opening_size"})
    for c in ws.columns:
        _unfit(out, c, f"Column \"{_q(c.id)}\"", ("part", "columns"))
    # things that name what is not there
    for w, why in T.unbuilt:
        if why == "corner":
            out.append(Problem("missing", f"Wall \"{_q(w.id)}\" names a corner that is not there.", ("wall", w.id)))
        elif why == "id":
            out.append(Problem("missing", f"Two walls are called \"{_q(w.id)}\".", ("wall", w.id)))
        elif why == "thin":
            if "thickness" not in getattr(w, "bad", ()):
                out.append(Problem("thickness", f"{_cap(_wall_words(ws, w))} has no thickness.", ("wall", w.id)))
        else:
            out.append(Problem("short_wall", f"{_cap(_wall_words(ws, w))} has no length. Remove it or move "
                                             f"one of its corners.", ("wall", w.id)))
    for w in T.all_walls:
        if w.id not in T.of_wall or T.walls[w.id] is not w:
            continue
        L = _arc_length(P[w.a], P[w.b], w.bulge)
        lo, hi = THICKNESS_RANGE
        if not lo - EPS <= w.thickness <= hi + EPS:
            out.append(Problem("thickness", f"{_cap(_wall_words(ws, w))} is {{thickness}} thick – use "
                                            f"{{low}} to {{high}}.", ("wall", w.id),
                               {"thickness": (w.thickness, "size"), "low": (lo, "size"), "high": (hi, "size")}))
        if L < w.thickness:
            out.append(Problem("short_wall", f"{_cap(_wall_words(ws, w))} is only {{length}} long – shorter "
                                             f"than it is thick ({{thickness}}). Remove it or move one of its "
                                             f"corners.", ("wall", w.id),
                               {"length": (L, "distance"), "thickness": (w.thickness, "size")}))
        elif L < MIN_WALL:
            out.append(Problem("short_wall", f"{_cap(_wall_words(ws, w))} is only {{length}} long – a wall is "
                                             f"at least {{least}} long. Remove it or move one of its corners.",
                               ("wall", w.id), {"length": (L, "distance"), "least": (MIN_WALL, "distance")}))
        if abs(w.bulge) > BULGE_MAX + EPS:
            out.append(Problem("curve", f"{_cap(_wall_words(ws, w))} is curved further than a wall can be "
                                        f"built. Make its curve flatter.", ("wall", w.id)))
        if w.height is not None and not 0.05 - EPS <= w.height <= HIGHEST + EPS:
            out.append(Problem("wall_height", f"{_cap(_wall_words(ws, w))} is set to {{height}} high – use "
                                              f"{{low}} to {{high}}, or leave its height to the rooms beside it.",
                               ("wall", w.id), {"height": (w.height, "distance"), "low": (0.05, "distance"),
                                                "high": (HIGHEST, "distance")}))
    for v, lst in T.inc.items():                     # a loose end close to a corner or a wall: meant to meet it
        if len(lst) != 1 or isinstance(v, tuple):
            continue
        w = T.segs[lst[0][1]].wall
        x, y = P[v]
        best = None
        for k, (qx, qy) in P.items():
            if k != v and not isinstance(k, tuple) and k not in (w.a, w.b) and T.inc.get(k):
                d = math.hypot(qx - x, qy - y)
                if d <= NEAR and (best is None or d < best[0]):
                    best = (d, f"the corner {_q(k)}", True)
        if best is None:
            for sg in T.segs:
                if sg.wall is w:
                    continue
                d = _seg_dist(x, y, sg.ax, sg.ay, sg.bx, sg.by)
                if d <= NEAR and (best is None or d < best[0]):
                    best = (d, _wall_words(ws, sg.wall), False)
        if best is not None:
            if best[0] > 1e-4:
                text = (f"{_cap(_wall_words(ws, w))} ends {{gap}} from {best[1]} – they do not meet, so no "
                        f"room is closed there. Drag its end onto it.")
            elif best[2]:
                text = (f"{_cap(_wall_words(ws, w))} ends at the same place as {best[1]}, but its end is a corner "
                        f"of its own ({_q(v)}): the two do not meet. Let the wall end on {best[1]}.")
            else:
                text = (f"{_cap(_wall_words(ws, w))} ends on {best[1]} without a corner there. Put a corner "
                        f"where they meet.")
            out.append(Problem("gap", text, ("node", v), {"gap": (best[0], "distance")}))
    out += _same_place(T)                            # task 0625a (finding F1 of prep P0625)
    seen = {}
    for w in T.all_walls:
        if w.id in T.of_wall and T.walls[w.id] is w and abs(w.bulge) < EPS:
            key = frozenset((w.a, w.b))
            if key in seen:
                out.append(Problem("double_wall", f"Two walls lie on top of each other between {_q(w.a)} and "
                                                  f"{_q(w.b)}. Remove one of them.", ("wall", w.id)))
            seen[key] = w
    segs = T.segs
    for i in range(len(segs)):
        a = segs[i]
        for k in range(i + 1, len(segs)):
            b = segs[k]
            if a.wall is b.wall or {a.a, a.b} & {b.a, b.b}:
                continue
            if max(a.ax, a.bx) < min(b.ax, b.bx) or max(b.ax, b.bx) < min(a.ax, a.bx) \
                    or max(a.ay, a.by) < min(b.ay, b.by) or max(b.ay, b.by) < min(a.ay, a.by):
                continue
            if _cross_at((a.ax, a.ay), (a.bx, a.by), (b.ax, b.ay), (b.bx, b.by)):
                out.append(Problem("crossing", f"{_cap(_wall_words(ws, a.wall))} and "
                                               f"{_wall_words(ws, b.wall)} cross without a corner. Put a corner "
                                               f"where they cross.", ("wall", a.wall.id)))
    done = set()
    for v, w1, w2, ang in T.sharp:
        key = (v, frozenset((w1.id, w2.id)))
        if key in done or w1 is w2 or isinstance(v, tuple):
            continue
        done.add(key)
        out.append(Problem("sharp", f"{_cap(_wall_words(ws, w1))} and {_wall_words(ws, w2)} meet at a very "
                                    f"sharp angle ({{angle}}) at {_q(v)}: their ends are cut square.", ("node", v),
                           {"angle": (ang, "angle")}, stops=False))
    # rooms
    if T.of_wall and not T.shapes:
        out.append(Problem("no_room", "The walls do not close a room yet. A room is closed when its last wall ends "
                                      "on a corner that is already there.", ("workshop", "")))
    spurs = {}
    for sh in T.shapes:
        for j, _f in sh.spurs:
            spurs.setdefault(T.segs[j].wall.id, sh)
    for wid, mine in T.of_wall.items():
        w = T.walls[wid]
        if wid in spurs:
            r = spurs[wid].r
            where = f"\"{_q(r.name)}\"" if r.name else "a room"
            out.append(Problem("open_wall", f"{_cap(_wall_words(ws, w))} ends in the middle of {where}: it closes "
                                            f"no room of its own. It is built as a wall inside that room.",
                               ("wall", wid), stops=False))
        elif T.shapes and not any(T.side.get((j, f)) is not None or T.around.get((j, f)) is not None
                                  for j in mine for f in (True, False)):
            out.append(Problem("open_wall", f"{_cap(_wall_words(ws, w))} is not part of a closed room. "
                                            f"It is built as a wall on its own.", ("wall", wid), stops=False))
    for sh in T.shapes:
        r = sh.r
        bad = getattr(r, "bad", ())
        name = f"\"{_q(r.name)}\"" if r.name else "A room"
        lo, hi = EAVES_RANGE
        if "eaves" not in bad and not lo - EPS <= r.eaves <= hi + EPS:
            out.append(Problem("eaves", f"{name}: the eaves are {{eaves}} high – use {{low}} to {{high}}.",
                               ("room", r.id), {"eaves": (r.eaves, "distance"), "low": (lo, "distance"),
                                                "high": (hi, "distance")}))
        hall = T._roofed(sh.inside) if sh.inside is not None else None
        if hall is not None:                         # a room standing in a roofed room: it has to fit under that roof
            fr = sh.frame
            own = r.eaves if r.roof not in PITCH_RANGE else max(fr.under(v) for v in [fr.vmin, fr.vmax] + fr.breaks)
            low = min(hall.frame.under_at(x, y) for x, y in sh.poly)
            if hall.frame.prof is not None:          # task 0820a: a valley between its corners
                hv = [x * hall.frame.vx + y * hall.frame.vy for x, y in sh.poly]
                hu = [x * hall.frame.ux + y * hall.frame.uy for x, y in sh.poly]
                low = min([low] + [hall.frame.under_uv(u, b) for b in hall.frame.breaks if min(hv) < b < max(hv)
                                   for u in (min(hu), max(hu))])
            if own > low + 0.01:
                around = f"\"{_q(hall.r.name)}\"" if hall.r.name else "another room"
                out.append(Problem("inside_height", f"{name} stands inside {around} but is higher than the roof "
                                                    f"over it ({{own}} against {{roof}}): that roof would run "
                                                    f"through it. Make the room lower.", ("room", r.id),
                                   {"own": (own, "distance"), "roof": (low, "distance")}))
        raw = sh.room
        if isinstance(raw.roof, str) and raw.roof not in ROOFS:
            out.append(Problem("roof", f"{name}: \"{_q(raw.roof)}\" is not a kind of roof.", ("room", r.id)))
        elif r.roof in PITCH_RANGE and "pitch" not in bad:
            lo, hi = PITCH_RANGE[r.roof]
            if not lo - EPS <= r.pitch <= hi + EPS:
                out.append(Problem("roof_angle", f"{name}: the roof angle is {{angle}} – a "
                                                 f"{ROOF_WORDS[r.roof].lower()} roof takes {{low}} to {{high}}.",
                                   ("room", r.id), {"angle": (r.pitch, "angle"), "low": (lo, "angle"),
                                                    "high": (hi, "angle")}))
        if r.roof == "sawtooth":                     # task 0624: the glass's angle and the teeth, said like the pitch
            lo, hi = GLAZING_RANGE
            if "glazing" not in bad and not lo - EPS <= r.glazing <= hi + EPS:
                out.append(Problem("roof_angle", f"{name}: the glazing's angle is {{angle}} – a saw-tooth's glazing "
                                                 f"takes {{low}} to {{high}}.", ("room", r.id),
                                   {"angle": (r.glazing, "angle"), "low": (lo, "angle"), "high": (hi, "angle")}))
            span = sh.frame.vmax - sh.frame.vmin
            if "teeth" not in bad and (r.teeth < 0 or r.teeth > 0 and span / r.teeth < TOOTH_MIN - EPS):
                most = max(1, int(span / TOOTH_MIN + EPS))
                out.append(Problem("roof_angle", f"{name}: a saw-tooth roof {{span}} wide takes 1 to {most} teeth "
                                                 f"(0 = one every {TOOTH:g} m) – it has {r.teeth}.", ("room", r.id),
                                   {"span": (span, "distance")}))
        from . import workshop_roofs as _roofs        # task 0820a
        out += _roofs.check(sh, name)
        if isinstance(raw.steel, str) and raw.steel not in STEELS:
            out.append(Problem("steel", f"{name}: \"{_q(raw.steel)}\" is not a kind of roof steel – use "
                                        f"{', '.join(STEELS)}.", ("room", r.id)))
        if isinstance(raw.columns, str) and raw.columns not in COLUMN_LAYOUTS:
            out.append(Problem("columns", f"{name}: \"{_q(raw.columns)}\" is not a way to place columns.",
                               ("room", r.id)))
        if isinstance(raw.lamps, str) and raw.lamps not in LAMP_KINDS:
            out.append(Problem("lamps", f"{name}: \"{_q(raw.lamps)}\" is not a kind of lamp.", ("room", r.id)))
        for key, code, what in (("lamp_spacing", "lamps", "lamps"), ("column_bay", "columns", "columns"),
                                ("column_across", "columns", "columns")):
            v = getattr(r, key)
            if v is not None and v < CLOSEST - EPS and (v > 0 or key == "lamp_spacing" and v < 0) \
                    and getattr(r, what) != "none":
                out.append(Problem(code, f"{name}: the {what} are set {{apart}} apart – use {{least}} or more.",
                                   ("room", r.id), {"apart": (v, "distance"), "least": (CLOSEST, "distance")}))
    from . import workshop_roofs as _roofs
    for sh in T.shapes:                              # task 0726: two changes made without a word before
        r = sh.r
        name = f"\"{_q(r.name)}\"" if isinstance(r.name, str) and r.name else f"Room \"{_q(r.id)}\""
        sec = r.column_section
        if isinstance(sec, str) and sec and sec not in SECTIONS:
            out.append(Problem("section", f"{name}: the column section \"{_q(sec)}\" is not known – the columns "
                                          f"are drawn as {_q(sizes(r.eaves).column)}.", ("room", r.id), stops=False))
        lw = r.light_width
        if (r.roof in ("pitched", "mono") or sh.frame.prof is not None) and int(r.roof_lights or 0) > 0 \
                and isinstance(lw, (int, float)) and lw:
            fr = sh.frame
            if fr.prof is not None:
                span = _roofs.light_room(fr.prof)
            else:
                span = abs(fr.vmax - fr.vm) if r.roof == "pitched" else abs(fr.vmax - fr.vmin)
            use = min(lw, 0.7 * span / max(1, min(int(r.roof_lights), 6)))
            if use < lw - EPS and use >= 0.2:
                out.append(Problem("light_width", f"{name}: the roof lights are set {{typed}} wide, more than the "
                                                  f"slope has room for – they are drawn {{used}} wide.",
                                   ("room", r.id), {"typed": (lw, "distance"), "used": (use, "distance")},
                                   stops=False))
    live = {id(sh.room) for sh in T.shapes}
    for r in ws.rooms:
        if id(r) not in live:
            name = f"\"{_q(r.name)}\"" if isinstance(r.name, str) and r.name else f"Room \"{_q(r.id)}\""
            out.append(Problem("lost_room", f"{name} has no closed walls round it any more.", ("room", r.id),
                               stops=False))
    # openings
    by_wall = {}
    for o in T.openings:
        w = T.walls.get(o.wall)
        what = _cap(_opening_words(ws, o))
        if w is None or o.wall not in T.of_wall:
            out.append(Problem("missing", f"{what} \"{_q(o.id)}\" names a wall that is not there.",
                               ("opening", o.id)))
            continue
        if o.kind not in OPENINGS:
            out.append(Problem("missing", f"Opening \"{_q(o.id)}\": \"{_q(o.kind)}\" is not a kind of opening.",
                               ("opening", o.id)))
            continue
        where = f"The {_opening_words(ws, o)} in {_wall_words(ws, w)}"
        if len(T.of_wall[o.wall]) != 1:
            out.append(Problem("curved_opening", f"{where} sits in a curved wall, which cannot take an opening yet. "
                                                 f"Make the wall straight or move the opening.", ("opening", o.id)))
            continue
        if not (o.width > 0.05 and o.height > 0.05):
            out.append(Problem("opening_size", f"{where} has no size.", ("opening", o.id)))
            continue
        s = T.segs[T.of_wall[o.wall][0]]
        la, ra, lb, rb = _ends(s)
        lo, hi = max(la, ra, 0.0), min(lb, rb, s.L)
        over = max(lo - (o.at - o.width / 2), (o.at + o.width / 2) - hi)
        if over > 1e-4:
            out.append(Problem("off_wall", f"{where} reaches {{over}} past the end of the wall. Move it or make it "
                                           f"narrower.", ("opening", o.id), {"over": (over, "distance")}))
        H = T.H[o.wall]
        if o.sill < -EPS:
            out.append(Problem("off_wall", f"{where} starts {{under}} under the floor.", ("opening", o.id),
                               {"under": (-o.sill, "distance")}))
        if o.sill + o.height > H - 0.05 + EPS:
            out.append(Problem("too_high", f"{where} reaches {{top}} high, but its wall is {{wall}} high. Leave "
                                           f"at least {{lintel}} of wall above it.", ("opening", o.id),
                               {"top": (o.sill + o.height, "distance"), "wall": (H, "distance"),
                                "lintel": (0.05, "size")}))
        by_wall.setdefault(o.wall, []).append(o)
    for wid, ops in by_wall.items():
        w = T.walls[wid]
        for i in range(len(ops)):
            for k in range(i + 1, len(ops)):
                a, b = ops[i], ops[k]
                along = min(a.at + a.width / 2, b.at + b.width / 2) - max(a.at - a.width / 2, b.at - b.width / 2)
                up = min(a.sill + a.height, b.sill + b.height) - max(a.sill, b.sill)
                if along > 1e-4 and up > 1e-4:
                    out.append(Problem("overlap", f"The {_opening_words(ws, a)} and the {_opening_words(ws, b)} in "
                                                  f"{_wall_words(ws, w)} overlap by {{overlap}}. Move one of them.",
                                       ("opening", b.id), {"overlap": (along, "distance")}))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# ready-made workshops
# ----------------------------------------------------------------------------------------------------------------------

def furnish(ws: Workshop, rid: str) -> Room:
    """Give a room the columns and lamps that go with its size (the size table); returns the room."""
    r = ws.room(rid)
    sz = sizes(r.eaves)
    r.lamps, r.lamp_spacing, r.lamp_drop = sz.lamp, None, None
    r.columns = "walls" if r.eaves > 3.0 + EPS else "none"
    r.column_bay, r.column_section = None, ""
    return r


def rectangle(width: float, depth: float, eaves: float = 6.0, roof: str = "pitched", pitch: float = 10.0,
              name: str = "Workshop", doors: bool = True) -> Workshop:
    """A one-room workshop, ``width`` x ``depth`` between the wall centre lines, with the sizes that go with its
    eaves height – from a 3 x 4 m shed to a 120 x 40 m hall. Corners A B C D counter-clockwise from the origin."""
    if not (width > 0.5 and depth > 0.5):
        raise WorkshopError("A workshop needs a width and a depth.")
    sz = sizes(eaves)
    ws = Workshop(name=name)
    for k, p in zip("ABCD", ((0.0, 0.0), (width, 0.0), (width, depth), (0.0, depth))):
        ws.nodes[k] = p
    for a, b in ("AB", "BC", "CD", "DA"):
        ws.walls.append(Wall(f"w{a}{b}", a, b, sz.outer))
    ws.rooms.append(Room("r1", ("A", "B", "C", "D"), name, eaves, roof, pitch,
                         roof_lights=2 if eaves > 5.0 and roof in PITCH_RANGE else 0))
    furnish(ws, "r1")
    if doors:
        if eaves <= 3.0 + EPS:
            ws.add_opening("wAB", width / 2, "door", width=min(0.9, width - 1.0), height=min(2.0, eaves - 0.3))
            if depth >= 2.5:
                ws.add_opening("wBC", depth / 2, "window", width=min(1.2, depth - 1.5), height=0.9, sill=1.0)
        else:
            dw = min(OPENINGS["roller"].width + (1.0 if eaves > 8 else 0.0), width * 0.45)
            ws.add_opening("wAB", width * 0.35, "roller", width=dw, height=min(eaves - 1.0, dw * 1.1))
            if width * 0.25 > 1.2:
                ws.add_opening("wAB", width * 0.35 + dw / 2 + max(1.5, width * 0.1), "door")
    return ws


def example() -> Workshop:
    """Study 0571's invented two-room workshop (nothing here is a real building): the assembly hall 26 x 22 m with
    eaves at 9 m, a pitched roof with roof lights and columns for a crane runway; the machine shop 14 x 22 m with
    eaves at 6 m and a flat roof; the wall between them is shared; 15 openings."""
    ws = Workshop(name="Two-room workshop")
    for k, p in {"A": (0.0, 0.0), "B": (26.0, 0.0), "C": (40.0, 0.0), "D": (40.0, 22.0), "E": (26.0, 22.0),
                 "F": (0.0, 22.0)}.items():
        ws.nodes[k] = p
    for a, b, t in (("A", "B", 0.30), ("B", "C", 0.30), ("C", "D", 0.30), ("D", "E", 0.30), ("E", "F", 0.30),
                    ("F", "A", 0.30), ("B", "E", 0.20)):
        ws.walls.append(Wall(f"w{a}{b}", a, b, t, plinth=1.2))
    ws.rooms.append(Room("hall", ("A", "B", "E", "F"), "Hall", 9.0, "pitched", 6.0, "long", 2, floor="concrete",
                         columns="walls", column_bay=6.25, column_section="HEA 300", lamps="highbay"))
    ws.rooms.append(Room("shop", ("B", "C", "D", "E"), "Shop", 6.0, "flat", floor="epoxy", lamps="highbay"))
    for i, (a, b, at, wd, ht, sill, kind) in enumerate((
            ("A", "B", 9.0, 5.0, 5.0, 0.0, "roller"), ("A", "B", 20.5, 1.0, 2.1, 0.0, "door"),
            ("B", "C", 7.0, 4.0, 4.2, 0.0, "sectional"), ("B", "C", 12.0, 1.0, 2.1, 0.0, "door"),
            ("C", "D", 4.0, 3.0, 1.5, 1.0, "window"), ("C", "D", 9.0, 3.0, 1.5, 1.0, "window"),
            ("C", "D", 18.5, 3.0, 1.2, 4.3, "window"), ("D", "E", 4.0, 3.0, 1.2, 4.3, "window"),
            ("D", "E", 10.0, 3.0, 1.2, 4.3, "window"), ("E", "F", 23.0, 1.0, 2.1, 0.0, "door"),
            ("E", "F", 6.0, 4.0, 1.2, 6.6, "window"), ("E", "F", 13.0, 4.0, 1.2, 6.6, "window"),
            ("E", "F", 20.0, 4.0, 1.2, 6.6, "window"), ("F", "A", 11.0, 4.0, 4.5, 0.0, "roller"),
            ("B", "E", 4.0, 2.0, 2.4, 0.0, "double"))):
        ws.openings.append(Opening(f"o{i + 1}", f"w{a}{b}", at, wd, ht, sill, kind))
    return ws
