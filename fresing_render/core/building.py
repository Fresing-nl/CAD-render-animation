"""The form of a building of any kind (task 1018a): plain settings, never a mesh. Pure Python, no Blender. The hand-over
note for everybody who builds on it: ``tasks/1018/BUILDING-API.md``.

    b = building_gen.make("row", 217, style="nl_thirties")       a kind, a number, a style -> a Building
    to_data(b) / from_data(d)                                    small JSON and back
    openings(b, part, wall)      every window and door of a wall, in metres
    roof_faces(part)             the roof's faces, in metres above the building's zero
    building_check.check(b)      what is wrong, in plain sentences

A **Building** is one or more **parts**: a part has an outline (any shape, with yards), storeys of their own height, a
front per wall as rows of letters – one row per storey, one letter per bay – and a roof. Parts stand beside each other
(they touch, they never overlap) or on top of another one. ``Building.openings`` says what a letter is.

The frame: x along the main front, y to the back, z up; 0 is the ground; ``at`` / ``turn`` / ``level`` put it in the
world. Metres, degrees. Walls are numbered as the outline's edges, then the edges of each yard.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, fields

from . import building_roof as BR
from . import building_shape as S

FORMAT = 1

ROLES = ("front", "side", "back", "party", "joint", "yard")
OPENINGS = ("window", "door", "shop", "gate", "balcony", "open", "louvre", "blind")
WAYS_IN = ("door", "shop", "gate", "open")               # what one can walk or drive in through
LIGHT = ("window", "shop", "balcony", "open")            # what lets daylight in
BODIES = ("walls", "round", "posts")                     # posts = a roof on columns, no walls (a canopy)
ROOFS = ("flat", "gable", "hip", "halfhip", "mansard", "mono", "spire", "barrel")
SLOTS = ("wall", "ground", "base", "trim", "gable", "roof", "flat", "frame", "door", "shutter", "gutter", "rail", "chimney")
CARE = ("new", "lived in", "old", "run down", "renovated")
STOREYS_MOST = 40
BLANK = "-"

# the letters whose meaning is fixed; small letters belong to the style
LETTERS = {"W": "window", "D": "front door", "X": "back door", "S": "shop window", "G": "gate", "B": "balcony door",
           "A": "gallery door", "C": "stair window", "H": "tall window", "O": "open bay", "L": "louvre", "N": "blind window", "-": "blank"}


class BuildingError(ValueError):
    """Something that cannot be read or made, in plain words – a sentence, not a book."""

    def __init__(self, text: str = "") -> None:
        super().__init__(text if len(text) <= 360 else text[:200] + " … " + text[-100:])


# ----------------------------------------------------------------------------------------------------------------------
# the form
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Opening:
    kind: str = "window"
    w: float = 1.0
    h: float = 1.4
    sill: float = 0.9
    share: float = 0.0                 # > 0: as wide as this share of its bay (``w`` = the least width it needs)
    words: dict = field(default_factory=dict)      # what differs from the style's piece (drawn by chance, or by hand)


@dataclass
class Wall:
    role: str = "side"
    rows: list = field(default_factory=list)       # ["DWW", "WWW"], ground first; "" = a wall without anything
    gable: str = ""                                # letters in the gable above the eaves
    margin: float = 0.3                            # m of wall before the first and after the last bay


@dataclass
class Roof:
    type: str = "flat"
    pitch: float = 0.0
    ends: list = field(default_factory=list)       # walls that go up straight: gables, party walls
    halves: list = field(default_factory=list)     # walls whose gable has a hipped top (halfhip)
    low: int = 0                                   # mono: the wall at the low side
    cut: float = 0.0                               # halfhip: the gable's share of the height; mansard: m up to the bend
    pitch2: float = 0.0                            # mansard: the upper slope (0 = a flat top)
    cap: float = 0.0                               # > 0: cut off flat at this height above the eaves
    overhang: float = 0.0                          # past the walls at the eaves, level
    verge: float = 0.0                             # past the gables
    parapet: float = 0.0                           # flat: the wall above the roof
    dormers: list = field(default_factory=list)    # [{"wall", "at", "w", "h", "form", "letter"}]
    chimneys: list = field(default_factory=list)   # [[x, y, along x, along y, above the ridge]]


@dataclass
class Part:
    id: str = "main"
    outline: list = field(default_factory=list)
    yards: list = field(default_factory=list)
    heights: list = field(default_factory=lambda: [3.0])       # floor to floor, ground first
    base: float = 0.0                              # its ground floor above the building's zero
    knee: float = 0.0                              # wall above the top floor, up to the eaves
    on: str = ""                                   # the part it stands on
    body: str = "walls"
    taper: float = 1.0                             # the top's size to the foot's (a mill, a lighthouse)
    walls: list = field(default_factory=list)
    roof: Roof = field(default_factory=Roof)
    looks: dict = field(default_factory=dict)      # only what differs from the building's


@dataclass
class Building:
    kind: str = "detached"
    style: str = "plain"
    name: str = ""
    at: list = field(default_factory=lambda: [0.0, 0.0])
    turn: float = 0.0
    level: float = 0.0
    year: int = 2000
    care: str = "lived in"
    wall: float = 0.3                              # the outer walls' thickness
    looks: dict = field(default_factory=dict)      # slot -> look
    openings: dict = field(default_factory=dict)   # letter -> Opening
    details: dict = field(default_factory=dict)    # what differs from the style's details
    parts: list = field(default_factory=list)
    plot: dict = field(default_factory=dict)       # the ground it stands on: {"front", "fence"}
    things: dict = field(default_factory=dict)     # by hand: slot -> what stands there ("" = nothing), over building_life
    made: dict = field(default_factory=dict)       # how it was made: rules, number …; {} = drawn by hand
    edits: dict = field(default_factory=dict)      # path -> value changed by hand
    left_out: list = field(default_factory=list)   # sentences: what was wanted and does not fit
    dropped: dict = field(default_factory=dict)    # changes by hand that no longer fit
    more: dict = field(default_factory=dict)       # keys of a later version, kept


# ----------------------------------------------------------------------------------------------------------------------
# to data and back
# ----------------------------------------------------------------------------------------------------------------------

def _r(x) -> float:
    v = round(float(x), 3) + 0.0
    return int(v) if v == int(v) else v


def pack(items: list) -> list:
    """Equal neighbours once, with their number behind: ["DWW", "WWW", "x3"]."""
    out, n = [], 1
    for i, v in enumerate(items):
        if i and v == items[i - 1]:
            n += 1
            continue
        if n > 1:
            out.append(f"x{n}")
        out.append(v)
        n = 1
    if n > 1:
        out.append(f"x{n}")
    return out


def unpack(items, what: str) -> list:
    out: list = []
    for v in _list(items, what):
        if isinstance(v, str) and len(v) > 1 and v[0] == "x" and v[1:].isascii() and v[1:].isdigit():
            n = int(v[1:]) if len(v) < 6 else 0
            if not out or not 2 <= n <= 1000:
                raise BuildingError(f"{what}: {v!r} repeats nothing.")
            out += [out[-1]] * (n - 1)
        else:
            out.append(v)
        if len(out) > 4000:
            raise BuildingError(f"{what}: too many.")
    return out


def _pts(p) -> list:
    return [[_r(x), _r(y)] for x, y in p]


def _slim(obj, skip=()) -> dict:
    out = {}
    fresh = type(obj)()
    for f in fields(obj):
        if f.name in skip:
            continue
        v = getattr(obj, f.name)
        if v != getattr(fresh, f.name):
            out[f.name] = _r(v) if isinstance(v, float) else v
    return out


def _roof_data(r: Roof) -> dict:
    d = _slim(r)
    for k in ("dormers",):
        if k in d:
            d[k] = [{a: _r(b) if isinstance(b, float) else b for a, b in x.items()} for x in d[k]]
    if "chimneys" in d:
        d["chimneys"] = [[_r(v) for v in c] for c in d["chimneys"]]
    return d


def _wall_data(w: Wall) -> dict:
    d = _slim(w)
    if "rows" in d:
        d["rows"] = pack(w.rows)
    return d


def to_data(b: Building) -> dict:
    d = {"format": FORMAT, "kind": b.kind, "style": b.style, **_slim(b, ("kind", "style", "parts", "openings", "more"))}
    if "at" in d:
        d["at"] = [_r(v) for v in b.at]
    d["openings"] = {}
    for k, o in b.openings.items():
        row = [o.kind, _r(o.w), _r(o.h), _r(o.sill)]
        if o.share or o.words:
            row.append(_r(o.share))
        if o.words:
            row.append(o.words)
        d["openings"][k] = row
    d["parts"] = []
    for p in b.parts:
        q = {"id": p.id, "outline": _pts(p.outline), **_slim(p, ("id", "outline", "yards", "heights", "walls", "roof")),
             "heights": pack([_r(h) for h in p.heights]), "walls": pack([_wall_data(w) for w in p.walls]),
             "roof": _roof_data(p.roof)}
        if p.yards:
            q["yards"] = [_pts(y) for y in p.yards]
        d["parts"].append(q)
    return {**b.more, **d}


def _num(v, what: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not abs(v) < 1e9:
        raise BuildingError(f"{what} is {v!r} – that is no number.")
    return float(v)


def _int(v, what: str) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not abs(v) < 1e9 or v != int(v):
        raise BuildingError(f"{what} is {v!r} – a whole number is needed.")
    return int(v)


def _text(v, what: str) -> str:
    if not isinstance(v, str):
        raise BuildingError(f"{what} is {v!r} – that is no text.")
    return v


def _list(v, what: str) -> list:
    if not isinstance(v, (list, tuple)):
        raise BuildingError(f"{what} is {v!r} – a list is needed.")
    return list(v)


def _dict(v, what: str) -> dict:
    if not isinstance(v, dict) or not all(isinstance(k, str) for k in v):
        raise BuildingError(f"{what} is {v!r} – named values are needed.")
    return dict(v)


def _ring(v, what: str) -> list:
    out = []
    for q in _list(v, what):
        q = _list(q, f"{what}, a corner")
        if len(q) != 2:
            raise BuildingError(f"{what}: a corner is x and y, not {q!r}.")
        out.append((_num(q[0], f"{what}, a corner"), _num(q[1], f"{what}, a corner")))
    if not 3 <= len(out) <= 1000:
        raise BuildingError(f"{what} has {len(out)} corners.")
    return out


def _fill(obj, d, what: str, special=()) -> object:
    """The plain fields of a dataclass from a dict, each checked against the kind of its default."""
    d = _dict(d, what)
    for f in fields(obj):
        if f.name not in d or f.name in special:
            continue
        v, now, name = d[f.name], getattr(obj, f.name), f"{what}, {f.name}"
        if isinstance(now, str):
            v = _text(v, name)
        elif isinstance(now, int) and not isinstance(now, bool):
            v = _int(v, name)
        elif isinstance(now, float):
            v = _num(v, name)
        elif isinstance(now, dict):
            v = _dict(v, name)
        elif isinstance(now, list):
            v = _list(v, name)
        setattr(obj, f.name, v)
    return obj


def _texts(d: dict, what: str) -> dict:
    return {k: _text(v, f"{what} {k}") for k, v in d.items()}


def _read_roof(d, what: str) -> Roof:
    r = _fill(Roof(), d, what)
    r.ends = [_int(v, f"{what}, a gable") for v in r.ends]
    r.halves = [_int(v, f"{what}, a half gable") for v in r.halves]
    dormers = []
    for x in r.dormers:
        x = _dict(x, f"{what}, a dormer")
        dormers.append({"wall": _int(x.get("wall"), f"{what}, a dormer's wall"),
                        **{k: _num(x.get(k), f"{what}, a dormer's {k}") for k in ("at", "w", "h")},
                        "form": _text(x.get("form", "flat"), f"{what}, a dormer's form"),
                        "letter": _text(x.get("letter", "W"), f"{what}, a dormer's letter")})
    r.dormers = dormers
    chimneys = []
    for c in r.chimneys:
        c = [_num(v, f"{what}, a chimney") for v in _list(c, f"{what}, a chimney")]
        if len(c) != 5:
            raise BuildingError(f"{what}: a chimney is five numbers (x, y, along x, along y, above the ridge).")
        chimneys.append(c)
    r.chimneys = chimneys
    return r


def _read_part(d, number: int) -> Part:
    d = _dict(d, f"Part {number}")
    what = f"Part {d.get('id', number)!r}"
    p = _fill(Part(), d, what, ("outline", "yards", "walls", "roof", "heights"))
    p.outline = _ring(d.get("outline"), f"{what}, the outline")
    p.yards = [_ring(y, f"{what}, a yard") for y in _list(d.get("yards", []), f"{what}, the yards")]
    p.heights = [_num(h, f"{what}, a storey's height") for h in unpack(d.get("heights"), f"{what}, the storeys")]
    p.looks = _texts(p.looks, f"{what}, the look of")
    p.walls = []
    read: dict = {}
    for i, w in enumerate(unpack(d.get("walls", []), f"{what}, the walls")):
        x = read.get(id(w))
        if x is None:
            x = _fill(Wall(), w, f"{what}, wall {i}", ("rows",))
            x.rows = [_text(r, f"{what}, wall {i}, a storey") for r in unpack(w.get("rows", []), f"{what}, wall {i}")]
            read[id(w)] = x
        p.walls.append(Wall(x.role, list(x.rows), x.gable, x.margin))
    p.roof = _read_roof(d.get("roof", {}), f"{what}, the roof")
    return p


def from_data(d) -> Building:
    """A Building from its data. What cannot be read is said in a ``BuildingError``; what can be read but not built is
    for ``building_check.check``."""
    d = _dict(d, "The building")
    if _int(d.get("format", FORMAT), "The format") > FORMAT:
        raise BuildingError(f"The building was made by a newer version (format {d['format']}, this one reads {FORMAT}).")
    b = _fill(Building(), d, "The building", ("parts", "openings", "more"))
    if len(b.at) != 2:
        raise BuildingError(f"The building's place is x and y, not {b.at!r}.")
    b.at = [_num(v, "The building's place") for v in b.at]
    b.looks = _texts(b.looks, "The look of")
    b.things = _texts(b.things, "What stands at")
    b.openings = {}
    for k, row in _dict(d.get("openings", {}), "The openings").items():
        row = _list(row, f"Opening {k!r}")
        if not 4 <= len(row) <= 6:
            raise BuildingError(f"Opening {k!r} is a kind, a width, a height and a sill – not {row!r}.")
        nums = [_num(v, f"Opening {k!r}") for v in row[1:5]]
        b.openings[k] = Opening(_text(row[0], f"Opening {k!r}"), *nums[:3], nums[3] if len(nums) > 3 else 0.0,
                                _dict(row[5], f"Opening {k!r}") if len(row) > 5 else {})
    b.parts = [_read_part(p, i) for i, p in enumerate(_list(d.get("parts", []), "The parts"))]
    known = {f.name for f in fields(Building)} | {"format"}
    b.more = {k: v for k, v in d.items() if k not in known}
    return b


# ----------------------------------------------------------------------------------------------------------------------
# where everything is
# ----------------------------------------------------------------------------------------------------------------------

def part(b: Building, id_: str) -> Part | None:
    return next((p for p in b.parts if p.id == id_), None)


def rings(p: Part) -> list:
    return [p.outline, *p.yards]


def wall_edges(p: Part) -> list:
    """[((x, y), (x, y))] of every wall, in the order of ``p.walls``."""
    return [e for r in rings(p) for e in S.edges(r)]


def floors(p: Part) -> list:
    """The height of every floor above the building's zero, and of the last ceiling."""
    out = [p.base]
    for h in p.heights:
        out.append(out[-1] + h)
    return out


def eaves(p: Part) -> float:
    return p.base + sum(p.heights) + p.knee


def shrink(p: Part, z: float) -> float:
    """The size at a height, to the foot's (a part with a taper; 1 for all others)."""
    top = eaves(p)
    return 1.0 if p.taper == 1.0 or top <= p.base else 1.0 + (p.taper - 1.0) * (z - p.base) / (top - p.base)


def rings_at(p: Part, z: float) -> list:
    k = shrink(p, z)
    if k == 1.0:
        return rings(p)
    cx, cy = S.centre(p.outline)
    return [[(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in r] for r in rings(p)]


@dataclass
class Placed:
    """One window or door in a wall: ``u`` along the wall from its first corner, ``z`` above the building's zero."""
    letter: str
    kind: str
    storey: int                         # -1 = in the gable
    bay: int
    u0: float
    u1: float
    z0: float
    z1: float

    def slot(self, part_id: str, wall: int) -> str:
        return slot(part_id, wall, self.storey, self.bay)


def slot(part_id: str, wall: int, storey: int, bay: int) -> str:
    """The name of a place in a front: ``main/2/1/0`` = wall 2, first floor, first bay; the gable's storey is ``g``."""
    return f"{part_id}/{wall}/{'g' if storey < 0 else storey}/{bay}"


def _row(b, row: str, storey: int, n: float, margin: float, floor: float) -> list:
    out = []
    if not row:
        return out
    bay = (n - 2 * margin) / len(row)
    for k, ch in enumerate(row):
        o = b.openings.get(ch)
        if ch == BLANK or o is None:
            continue
        w = max(o.w, o.share * bay) if o.share else o.w
        mid = margin + (k + 0.5) * bay
        out.append(Placed(ch, o.kind, storey, k, mid - w / 2, mid + w / 2, floor + o.sill, floor + o.sill + o.h))
    return out


def openings(b: Building, p: Part, wall: int) -> list:
    """Every opening of a wall, [Placed]; the gable's stand on the eaves."""
    if wall >= len(p.walls):
        return []
    w = p.walls[wall]
    e = wall_edges(p)[wall]
    n = S.length(e)
    out = []
    if "layout" in b.details:
        from .building_styles import layout
        out = layout.openings(b, p, wall, n)
    if out is None or "layout" not in b.details:
        out = []
        for st, (row, z) in enumerate(zip(w.rows, floors(p))):
            out += _row(b, row, st, n * shrink(p, z), w.margin, z)
    if w.gable:
        out += _row(b, w.gable, -1, n * shrink(p, eaves(p)), w.margin, eaves(p))
    return out


def covers(b: Building, p: Part, wall: int) -> list:
    """Where another part of the building stands against a wall: [(u0, u1, z0, z1)]."""
    a, c = wall_edges(p)[wall]
    n = math.dist(a, c)
    if n < 1e-6:
        return []
    dx, dy = (c[0] - a[0]) / n, (c[1] - a[1]) / n
    out = []
    for q in b.parts:
        if q is p or q.on or p.on:
            if p.on == q.id and q is not p and q.roof.type != "flat":            # it comes out of a sloped roof
                faces = roof_faces(q) or []
                top = max((BR.height_at(faces, a[0] + dx * n * k / 8 + dy * 0.05, a[1] + dy * n * k / 8 - dx * 0.05) or 0.0) for k in range(9))
                if top > p.base + 0.05:
                    out.append((0.0, n, p.base - 0.1, top))
            continue
        for r, s in wall_edges(q):
            r1, s1 = (r[0] - a[0], r[1] - a[1]), (s[0] - a[0], s[1] - a[1])
            if abs(r1[0] * dy - r1[1] * dx) > 0.02 or abs(s1[0] * dy - s1[1] * dx) > 0.02:
                continue
            u1, u0 = r1[0] * dx + r1[1] * dy, s1[0] * dx + s1[1] * dy           # it runs the other way
            u0, u1 = max(0.0, u0), min(n, u1)
            if u1 - u0 > 0.02:
                rise = 0.0 if q.roof.type == "flat" else roof_height(q)
                out.append((u0, u1, 0.0 if q.body == "walls" else eaves(q) - 0.4, eaves(q) + max(rise, q.roof.parapet)))
    return out


def to_world(b: Building, points) -> list:
    return S.in_world(points, b.at, b.turn)


def outline(b: Building) -> list:
    """The outlines of all parts that stand on the ground, in the world: [[(x, y)]]."""
    return [to_world(b, p.outline) for p in b.parts if not p.on]


# ----------------------------------------------------------------------------------------------------------------------
# the roof
# ----------------------------------------------------------------------------------------------------------------------

def _tan(deg: float) -> float:
    return math.tan(math.radians(min(89.0, max(1.0, deg))))


def _pyramid(p: Part) -> list | None:
    """Every wall's face up to one point over the centre: a spire, the cone of a silo. None = the centre does not see
    every wall."""
    if p.yards or p.roof.ends:
        return None
    ring = rings_at(p, eaves(p))[0]
    c = S.centre(ring)
    es = S.edges(ring)
    away = [(a[0] - c[0]) * (b[1] - c[1]) - (a[1] - c[1]) * (b[0] - c[0]) for a, b in es]
    if min(away) <= 0.01:
        return None
    high = _tan(p.roof.pitch) * min(d / S.length(e) for d, e in zip(away, es))
    cap = p.roof.cap
    if not 0 < cap < high:
        return [BR.Face(i, 0, "slope", [(*a, 0.0), (*b, 0.0), (*c, high)]) for i, (a, b) in enumerate(es)]
    k = 1 - cap / high
    up = [(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k, cap) for x, y in ring]
    n = len(ring)
    return [BR.Face(i, 0, "slope", [(*es[i][0], 0.0), (*es[i][1], 0.0), up[(i + 1) % n], up[i]]) for i in range(n)] + \
        [BR.Face(-1, 0, "top", up)]


def _stages(p: Part) -> list | None:
    r = p.roof
    n = sum(len(x) for x in rings(p))
    up = set(r.ends)

    def slopes(t, upright=up):
        return [0.0 if i in upright else t for i in range(n)]
    cap = r.cap if r.cap > 0 else None
    if r.type in ("gable", "hip", "spire"):
        return [(cap, slopes(_tan(r.pitch)))]
    if r.type == "mono":
        return [(cap, [_tan(r.pitch) if i == r.low else 0.0 for i in range(n)])]
    if r.type == "mansard":
        first = (max(0.1, r.cut), slopes(_tan(r.pitch)))
        return [first] if r.pitch2 <= 0 else [first, (cap, slopes(_tan(r.pitch2)))]
    if r.type == "halfhip":
        whole = BR.solve(rings_at(p, eaves(p)), [(None, slopes(_tan(r.pitch), up | set(r.halves)))])
        if whole is None:
            return None
        bend = max(0.05, min(0.95, r.cut)) * BR.height(whole)
        return [(bend, slopes(_tan(r.pitch), up | set(r.halves))), (cap, slopes(_tan(r.pitch)))]
    if r.type == "barrel":
        whole = BR.solve(rings_at(p, eaves(p)), [(None, slopes(1.0))])         # 45 degrees: as high as half the span
        if whole is None:
            return None
        a = BR.height(whole)
        turn = math.radians(min(85.0, max(10.0, r.pitch)))                      # the slope at the eaves
        rad = a / math.sin(turn)
        at = [turn * (1 - k / 6) for k in range(7)]
        out = []
        for k in range(6):
            dx = rad * (math.sin(at[k]) - math.sin(at[k + 1]))
            z = rad * (math.cos(at[k + 1]) - math.cos(turn))
            t = (rad * (math.cos(at[k + 1]) - math.cos(at[k]))) / dx
            out.append((None if k == 5 else z, slopes(t)))
        return out
    return None


def roof_faces(p: Part) -> list | None:
    """The faces of a part's roof ([building_roof.Face], z above the building's zero), without the overhang; None = this
    roof cannot stand on this outline (``building_check`` says so)."""
    top = eaves(p)
    rs = rings_at(p, top)
    if p.roof.type == "flat":
        out = [BR.Face(-1, 0, "top", [q + (0.0,) for q in r]) for r in BR._holes([list(r) for r in rs])]
    else:
        out = _pyramid(p) if p.roof.type == "spire" else None
        if out is None:
            st = _stages(p)
            out = BR.solve(rs, st) if st else None
    if out:
        for f in out:
            f.points = [(x, y, z + top) for x, y, z in f.points]
    return out


def roof_height(p: Part) -> float:
    """The ridge above the eaves (0 for a flat roof and for one that cannot be made)."""
    if p.roof.type == "flat":
        return 0.0
    f = roof_faces(p)
    return BR.height(f) - eaves(p) if f else 0.0


def top(b: Building) -> float:
    """The highest point above the ground."""
    return max((eaves(p) + max(roof_height(p), p.roof.parapet) for p in b.parts), default=0.0)


# ----------------------------------------------------------------------------------------------------------------------
# numbers of a place
# ----------------------------------------------------------------------------------------------------------------------

M64 = (1 << 64) - 1


def place_number(number, where: str) -> float:
    """0 <= x < 1, always the same for a building's number and a place in it (a curtain, a lamp, a shade of brick)."""
    h = 0xCBF29CE484222325
    for c in f"{number}|{where}".encode():
        h = ((h ^ c) * 0x100000001B3) & M64
    h = ((h ^ (h >> 30)) * 0xBF58476D1CE4E5B9) & M64
    h = ((h ^ (h >> 27)) * 0x94D049BB133111EB) & M64
    return ((h ^ (h >> 31)) >> 11) / float(1 << 53)


def number_of(b: Building) -> int:
    n = b.made.get("number", 0)
    return n if isinstance(n, int) else 0
