"""Names that last for everything that stands in a real place (task 1021a): houses, streets, tree groups, fences, yards.
Pure Python + NumPy, no network. Hand-over note: ``tasks/1021/WORLD-API.md``.

A change an AI or the user makes hangs on a *name*. The place itself has none that last: its rooms are counted from r1, its
streets are called after what comes first, and both shift when a neighbour goes. ``catalogue(place, map, known)`` gives every
piece a name from what it is and the map's own number of it (``building/w336``), the same after every "Make again". ``known`` =
the book of the last time: a piece the map gave another number (a house drawn again, a street cut in two) but that lies
where the old one lay keeps the old name. Two that cannot be told apart are said (``Piece.alike``, ``Book.notes``).
"""

from __future__ import annotations

import base64
import json
import math
import re
import zlib
from dataclasses import dataclass, field, replace

import numpy as np

from . import geo
from . import real_shapes as P
from . import real_tables as TB
from .words import plural

KINDS = ("building", "street", "trees", "tree", "fence", "yard", "ground", "water", "thing")
KIND_WORDS = {"building": "building", "street": "street", "trees": "group of trees", "tree": "tree", "fence": "fence or wall",
              "yard": "yard", "ground": "piece of ground", "water": "water", "thing": "thing"}
YARDS = {"farmyard", "industrial", "commercial", "retail", "port", "harbour", "depot", "garages", "works", "parking",
         "bus_station", "fuel", "marketplace", "schoolyard", "recycling", "square", "construction", "brownfield", "motorcycle_parking"}
NAME = re.compile(r"(building|street|trees|tree|fence|yard|ground|water|thing)/([a-z][A-Za-z0-9_:.,@+-]{0,60})")
CELL = 60.0                # m: the size of the cells pieces are looked up by
WET_CELL = 4.0             # m: how fine the book knows where water is
FRONT_FAR = 70.0           # m: a street further off is not the street a house stands at
SAME = 0.5                 # share of two outlines in common: the same house drawn again
GONE_MOST = 4000           # pieces the book remembers after they went (they may come back)
BOOK = 1                   # the version of ``to_text``
TEXT_MOST = 60_000_000     # characters of a book's text once unpacked

# what the map calls a building -> 1018's kinds
HOUSE_KINDS = {
    "house": "detached", "detached": "detached", "bungalow": "detached", "cabin": "detached", "residential": "detached",
    "semidetached_house": "semi", "terrace": "row", "apartments": "flats", "dormitory": "flats", "hotel": "hotel",
    "office": "office", "commercial": "office", "public": "office", "government": "office", "civic": "office",
    "university": "office", "college": "office", "hospital": "office", "retail": "shop", "supermarket": "shop", "kiosk": "shop",
    "warehouse": "industry", "industrial": "industry", "manufacture": "industry", "factory": "industry", "hangar": "industry",
    "transportation": "industry", "church": "church", "chapel": "church", "cathedral": "church", "school": "school",
    "kindergarten": "school", "train_station": "station", "farm": "farm", "barn": "barn", "farm_auxiliary": "barn",
    "stable": "barn", "cowshed": "barn", "sty": "barn", "silo": "silo", "parking": "carpark"}
ROOF_OF = {"flat": "flat", "pitched": "gable", "hipped": "hip", "mono": "mono", "barrel": "barrel"}     # workshop -> 1018's words
SLOT_KINDS = ("grass", "gravel", "sand", "asphalt", "concrete", "rock", "mud", "snow")


class NameError_(ValueError):
    """A book that cannot be read; the message is a plain sentence."""


@dataclass
class Piece:
    """One thing of the place. ``values`` = what it shows now per field, ``sources`` = where each came from ("map", "floors",
    "lanes", "guess"), ``refs`` = where it is in the place, ``shape`` = its outlines (an area) or lines, ``walls`` =
    [(name, compass degrees it looks to, (ax, ay), (bx, by))], ``front`` = (wall name, street, metres to the street's edge)."""
    name: str
    kind: str
    words: str
    thing: str = ""                                   # the map's number, "way/12"
    at: tuple = (0.0, 0.0)
    size: tuple = (0.0, 0.0)                          # along and across its own direction; a street: length, width
    area: float = 0.0
    shape: list = field(default_factory=list)
    street: str = ""
    values: dict = field(default_factory=dict)
    sources: dict = field(default_factory=dict)
    refs: dict = field(default_factory=dict)
    walls: list = field(default_factory=list)
    front: tuple = ()
    alike: str = ""
    ways: tuple = ()                                  # every number of the map in it (a street is a chain of ways)

    @property
    def closed(self) -> bool:
        return self.kind in ("building", "yard", "ground") or (self.kind in ("trees", "water") and "wide" not in self.refs)

    def bounds(self) -> tuple:
        if not self.shape:
            return (self.at[0], self.at[1], self.at[0], self.at[1])
        lo = np.min([s.min(0) for s in self.shape], 0)
        hi = np.max([s.max(0) for s in self.shape], 0)
        w = 0.5 * float(self.refs.get("outer", self.refs.get("wide", 0.0)))       # a street with its pavements
        return float(lo[0]) - w, float(lo[1]) - w, float(hi[0]) + w, float(hi[1]) + w

    def segments(self) -> tuple:
        return P.segments_of(self.shape, self.closed)


def bearing(dx: float, dy: float) -> int:
    """Compass degrees of a direction: 0 = north (+y), 90 = east (+x)."""
    return int(round(math.degrees(math.atan2(dx, dy)))) % 360


COMPASS = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")


def compass(deg: float) -> str:
    return COMPASS[int((deg % 360 + 22.5) // 45) % 8]


def short(thing: str) -> str:
    """"way/336" -> "w336"."""
    kind, _, no = thing.replace(" ", "/").partition("/")
    no = re.sub(r"[^A-Za-z0-9_]", "", no)
    return f"{kind[:1].lower() or 'x'}{no}" if no else ""


def to_segments(p, A, B):
    """Metres from the place ``p`` to each straight piece A-B, and the nearest place on each."""
    d = B - A
    k = np.clip(((p - A) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0.0, 1.0)
    q = A + d * k[:, None]
    return np.hypot(*(q - p).T), q


class Cells:
    """Boxes looked up by place."""

    def __init__(self, cell: float = CELL):
        self.cell, self.at = cell, {}

    def add(self, key, box) -> None:
        c = self.cell
        for i in range(int(math.floor(box[0] / c)), int(math.floor(box[2] / c)) + 1):
            for j in range(int(math.floor(box[1] / c)), int(math.floor(box[3] / c)) + 1):
                self.at.setdefault((i, j), []).append(key)

    def near(self, x0, y0, x1, y1) -> list:
        c, out = self.cell, {}
        for i in range(int(math.floor(x0 / c)), int(math.floor(x1 / c)) + 1):
            for j in range(int(math.floor(y0 / c)), int(math.floor(y1 / c)) + 1):
                for k in self.at.get((i, j), ()):
                    out[k] = True
        return list(out)


# ------------------------------------------------------------------------------------------------------------ the book

@dataclass
class Book:
    """Every piece of a place by its name. ``gone`` = pieces that were there once, ``renamed`` = {the name the map's number would
    give: the name kept}, ``layers`` = [(id, kind, seed)] of the plants, ``rect`` = the square."""
    lat: float = 0.0
    lon: float = 0.0
    rect: tuple = (-50.0, -50.0, 50.0, 50.0)
    pieces: dict = field(default_factory=dict)
    gone: dict = field(default_factory=dict)
    renamed: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    layers: list = field(default_factory=list)
    wet: np.ndarray | None = None
    date: str = ""
    question: dict = field(default_factory=dict)  # changes with no editable row

    outline: object = None

    def inside(self, x, y):
        return (self.rect[0] <= x <= self.rect[2] and self.rect[1] <= y <= self.rect[3]
                and (self.outline is None or self.outline.inside(x, y)))

    def covers(self, line):
        """Check the lengths too. Two inside ends can span an inlet."""
        if self.outline is None:
            return True
        parts = self.outline.cut_line(line)
        return sum(P.length(np.asarray(q)) for q in parts) >= P.length(line) - 1e-6

    def __post_init__(self):
        self._cells = None
        self._box: dict = {}
        self._segs: dict = {}
        self._ways: dict | None = None                     # world_rules: the ways to the front doors, and what stands where
        self._stood: dict = {}
        self._witnesses: dict | None = None

    def __len__(self):
        return len(self.pieces)

    def __iter__(self):
        return iter(self.pieces.values())

    # ---- looking things up -------------------------------------------------------------------------------------------
    def box(self, p: Piece) -> tuple:
        got = self._box.get(p.name)
        if got is None:
            got = self._box[p.name] = p.bounds()
        return got

    def segs(self, p: Piece) -> tuple:
        got = self._segs.get(p.name)
        if got is None:
            got = self._segs[p.name] = p.segments()
        return got

    def piece(self, name: str) -> Piece | None:
        got = self.pieces.get(name)
        if got is None and isinstance(name, str) and name.startswith("tree/") and ":" in name:
            return self._plant(name)
        return got

    def _plant(self, name: str) -> Piece | None:
        """One plant of a painted layer: ``tree/woods:12,-7``."""
        from . import scatter as S
        m = re.fullmatch(r"tree/([a-z0-9_]{1,22}):(-?\d{1,5}),(-?\d{1,5})", name)
        ly = next((q for q in self.layers if m and q[0] == m[1]), None)
        if ly is None or ly[1] == "grass":
            return None
        kind, i, j = S.KINDS[ly[1]], int(m[2]), int(m[3])
        c = kind.cell
        got = S.candidates(kind, ly[2], ((i - 0.5) * c, (j - 0.5) * c, (i + 1.5) * c, (j + 1.5) * c))
        k = np.nonzero((got["i"] == i) & (got["j"] == j))[0]
        if not len(k):
            return None
        at = (round(float(got["x"][k[0]]), 2), round(float(got["y"][k[0]]), 2))
        if not self.inside(*at):
            return None
        return Piece(name, "tree", kind.words.lower(), at=at, refs={"layer": ly[0]}, values={"plants": ly[1]},
                     sources={"plants": "guess"})

    def check_names(self, witness: str, point=()) -> list:
        """All owners of a checker key. Keep fitted geometry keys before the book rounds to cm."""
        if self._witnesses is None:
            self._witnesses = {}
            for p in self:
                for key in p.refs.get("check", ()):
                    self._witnesses.setdefault(key, set()).add(p.name)
        if witness in self._witnesses:
            return sorted(self._witnesses[witness])
        # The checker names bare paving by slot and point, and a wood by its first tree.
        if len(point) and witness.startswith(("wood/", "asphalt/", "concrete/")):
            from .world_check import _key
            kind, _, key = witness.partition("/")
            wood = kind == "wood"
            if (self.check_names(key) if wood else witness == _key(kind, [point])):
                return [p.name for _, p in self.near(*point[:2], 0, ("trees", "ground", "yard"))
                        if p.closed and (p.kind == "trees" if wood else p.values.get("ground") == kind)]
        # A scatter witness has the exact layer name and the cell's candidate rounded to mm.
        parts = witness.split("/")
        if len(parts) == 3 and any(parts[0] == lid for lid, _, _ in self.layers):
            try:
                x, y = map(float, parts[1:])
            except ValueError:
                return []
            if not self.inside(x, y):
                return []
            return [n for n, a, b in self.plants_near(x, y, .002)
                    if n.startswith(f"tree/{parts[0]}:") and f"{a:.3f}/{b:.3f}" == "/".join(parts[1:])]
        return []

    def plants_near(self, x: float, y: float, r: float) -> list:
        """The places of the plant grid round (``x``, ``y``): [(name, x, y)] – whether something grows there the place says."""
        from . import scatter as S
        out = []
        for lid, kind, seed in self.layers:
            if kind != "grass":
                c = S.candidates(S.KINDS[kind], seed, (x - r, y - r, x + r, y + r))
                out += [(f"tree/{lid}:{i},{j}", float(a), float(b)) for i, j, a, b in zip(c["i"].tolist(), c["j"].tolist(), c["x"], c["y"])
                        if math.hypot(a - x, b - y) <= r and (self.outline is None or self.inside(a, b))]
        return out

    @property
    def cells(self) -> Cells:
        if self._cells is None:
            self._cells = Cells()
            for p in self.pieces.values():
                self._cells.add(p.name, self.box(p))
        return self._cells

    def in_box(self, x0, y0, x1, y1, kinds=None) -> list:
        out = []
        for n in self.cells.near(x0, y0, x1, y1):
            p = self.pieces[n]
            if kinds is None or p.kind in kinds:
                b = self.box(p)
                if b[0] <= x1 and b[2] >= x0 and b[1] <= y1 and b[3] >= y0:
                    out.append(p)
        return out

    def distance(self, p: Piece, x: float, y: float) -> float:
        """Metres from a place to a piece (0 = in it)."""
        q = np.array([x, y], float)
        if not p.shape:
            return math.dist((x, y), p.at)
        if p.closed:
            odd = np.zeros(1, bool)
            for s in p.shape:
                odd ^= P.inside(s, q[:1], q[1:])
            if odd[0]:
                return 0.0
        A, B = self.segs(p) if p.name in self.pieces else p.segments()
        if not len(A):
            return math.dist((x, y), p.at)
        return max(float(to_segments(q, A, B)[0].min()) - 0.5 * float(p.refs.get("wide", 0.0)), 0.0)

    def near(self, x: float, y: float, r: float, kinds=None) -> list:
        """[(metres, piece)] within ``r`` metres, the nearest first; an area's own ground comes last."""
        out = [(self.distance(p, x, y), p) for p in self.in_box(x - r, y - r, x + r, y + r, kinds)]
        out = [(d, p) for d, p in out if d <= r]
        out.sort(key=lambda e: (e[1].kind in ("ground", "yard"), round(e[0], 2), e[1].name))
        return out

    def along(self, street: str, reach: float = 40.0, kinds=None) -> list:
        """What stands along a street: [(metres along it, "left" | "right", metres from its edge, piece)], in its order."""
        s = self.pieces.get(street)
        if s is None or s.kind != "street":
            return []
        A, B = s.segments()
        L = np.concatenate([[0.0], np.cumsum(np.hypot(*(B - A).T))])
        x0, y0, x1, y1 = s.bounds()
        out = []
        for p in self.in_box(x0 - reach, y0 - reach, x1 + reach, y1 + reach, kinds):
            if p.name == street or (p.kind == "building" and p.street and p.street != street and kinds is None):
                continue
            q = np.array(p.at, float)
            d, on = to_segments(q, A, B)
            if p.kind == "building" and p.walls:
                near = [to_segments((np.array(a) + np.array(b)) / 2, A, B)[0].min() for _n, _f, a, b in p.walls]
                off = float(min(near))
            else:
                off = float(d.min())
            i = int(d.argmin())
            off -= 0.5 * float(s.refs.get("wide", 0.0))
            if off > reach:
                continue
            t = B[i] - A[i]
            side = t[0] * (q[1] - A[i][1]) - t[1] * (q[0] - A[i][0])
            out.append((float(L[i] + np.hypot(*(on[i] - A[i]))), "left" if side > 0 else "right", max(off, 0.0), p))
        out.sort(key=lambda e: (round(e[0], 1), e[1], e[3].name))
        return out

    def find(self, words: str, kinds=None) -> list:
        """The pieces whose words hold every word asked for."""
        w = [q for q in re.split(r"[\s,]+", str(words).lower()) if q]
        return [p for p in self.pieces.values() if (kinds is None or p.kind in kinds)
                and all(q in f"{p.words} {p.name} {p.values.get('kind', '')}".lower() for q in w)] if w else []

    def is_wet(self, x: float, y: float) -> bool:
        if self.wet is None:
            return False
        j, i = int((y - self.rect[1]) // WET_CELL), int((x - self.rect[0]) // WET_CELL)
        return 0 <= j < self.wet.shape[0] and 0 <= i < self.wet.shape[1] and bool(self.wet[j, i])

    # ---- to the project and back -------------------------------------------------------------------------------------
    def to_data(self) -> dict:
        d = {"v": BOOK, "lat": self.lat, "lon": self.lon, "rect": list(self.rect), "date": self.date, "notes": self.notes,
             "renamed": self.renamed, "layers": [list(q) for q in self.layers], "pieces": [_row(p) for p in self.pieces.values()],
             "gone": [_row(p) for p in self.gone.values()], "question": self.question}
        if self.outline is not None:
            d["outline"] = self.outline.to_json()
        if self.wet is not None:
            d["wet"] = [*self.wet.shape, base64.b64encode(np.packbits(self.wet).tobytes()).decode()]
        return d

    def to_text(self) -> str:
        return base64.b64encode(zlib.compress(json.dumps(self.to_data(), separators=(",", ":")).encode(), 6)).decode()

    @classmethod
    def from_data(cls, d: dict) -> "Book":
        try:
            if d["v"] > BOOK:
                raise NameError_("These names were written by a newer version of the app")
            b = cls(float(d["lat"]), float(d["lon"]), tuple(map(float, d["rect"])), date=str(d.get("date", "")),
                    question=dict(d.get("question", {})), notes=list(d.get("notes", ())),
                    renamed=dict(d.get("renamed", {})), layers=[tuple(q) for q in d.get("layers", ())])
            if d.get("outline"):
                from . import place_outline
                b.outline = place_outline.read(d["outline"])
            b.pieces = {p.name: p for p in map(_piece, d["pieces"])}
            b.gone = {p.name: p for p in map(_piece, d.get("gone", ()))}
            if d.get("wet"):
                r, c, raw = d["wet"]
                if not (0 < r <= 20_000 and 0 < c <= 20_000 and r * c <= 8 * len(raw)):
                    raise ValueError("wet")
                b.wet = np.unpackbits(np.frombuffer(base64.b64decode(raw), np.uint8), count=r * c).reshape(r, c).astype(bool)
        except NameError_:
            raise
        except (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError, MemoryError) as e:
            raise NameError_("The list of this place's names is damaged") from e
        return b

    @classmethod
    def from_text(cls, text: str) -> "Book":
        try:
            z = zlib.decompressobj()
            raw = z.decompress(base64.b64decode(text), TEXT_MOST)
            d = json.loads(raw)
        except (ValueError, TypeError, zlib.error, RecursionError) as e:
            raise NameError_("The list of this place's names is damaged") from e
        return cls.from_data(d)


def _r(v, n=1):
    return round(float(v), n) + 0.0


def _row(p: Piece) -> list:
    return [p.name, p.kind, p.words, p.thing, [_r(v, 2) for v in p.at], [_r(v) for v in p.size], _r(p.area),
            [np.round(s, 2).ravel().tolist() for s in p.shape], p.street, p.values, p.sources, p.refs,
            [[n, f, *map(lambda v: _r(v, 2), (*a, *b))] for n, f, a, b in p.walls], list(p.front), p.alike, list(p.ways)]


def _piece(r) -> Piece:
    return Piece(r[0], r[1], r[2], r[3], tuple(r[4]), tuple(r[5]), r[6], [np.array(s, float).reshape(-1, 2) for s in r[7]], r[8],
                 dict(r[9]), dict(r[10]), dict(r[11]), [(w[0], w[1], (w[2], w[3]), (w[4], w[5])) for w in r[12]], tuple(r[13]), r[14],
                 tuple(r[15]))


# ------------------------------------------------------------------------------------------------ what stands in a place

def _metres_of(m, loc) -> dict:
    """{id of a thing of the map: its arrays in metres}, in one go."""
    arrays, where = [], []
    for th in m.things:
        for a in th.arrays():
            arrays.append(np.asarray(a, float).reshape(-1, 2))
            where.append(id(th))
    out: dict = {id(th): [] for th in m.things}
    if arrays:
        q = np.vstack(arrays)
        q = np.column_stack(loc.xy(q[:, 0], q[:, 1]))
        i = 0
        for a, w in zip(arrays, where):
            out[w].append(q[i:i + len(a)])
            i += len(a)
    return out


def _meets(arrays, rect) -> bool:
    lo = np.min([a.min(0) for a in arrays], 0)
    hi = np.max([a.max(0) for a in arrays], 0)
    return bool(lo[0] <= rect[2] and hi[0] >= rect[0] and lo[1] <= rect[3] and hi[1] >= rect[1])


def _faces(rings: list) -> list:
    """[(name, compass degrees, a, b)] of a building's outer sides; [] for a round one. Sides in one line are one."""
    out = []
    for r in rings:
        r = r if P.area(r) > 0 else r[::-1]
        d = np.roll(r, -1, 0) - r
        keep = np.hypot(*d.T) > 0.05
        r = r[keep]
        n = len(r)
        if n < 3:
            continue
        ang = np.degrees(np.arctan2(*(np.roll(r, -1, 0) - r).T[::-1]))
        turn = np.abs((ang - np.roll(ang, 1) + 180) % 360 - 180)
        corner = [i for i in range(n) if turn[i] > 8.0]
        if len(corner) < 3:
            continue
        for a, b in zip(corner, corner[1:] + [corner[0] + n]):
            p, q = r[a % n], r[b % n]
            L = math.dist(p, q)
            if L > 0.4:
                dx, dy = (q - p) / L
                out.append([bearing(dy, -dx), (_r(p[0], 2), _r(p[1], 2)), (_r(q[0], 2), _r(q[1], 2)), L])
    if len(out) > 14 and len(rings) == 1 and max(e[3] for e in out) < 2.2 * min(e[3] for e in out):
        return []
    out.sort(key=lambda e: (-round(e[3]), e[1]))           # (as long to the metre: by where they lie, so a redrawn outline keeps them)
    used: dict = {}
    got = []
    for f, a, b, _L in out:
        k = used[f] = used.get(f, 0) + 1
        got.append((f"{f}" + ("" if k == 1 else chr(96 + min(k, 26))), f, a, b))
    return got


def _houses(place, things: dict) -> list:
    """The buildings of the workshop: rooms that share corners are one (every building was built with corners of its own)."""
    from .world_check import _key
    ws = place.workshop
    of_node, root = {}, {}

    def find(a):
        while root[a] != a:
            root[a] = root[root[a]]
            a = root[a]
        return a

    for r in ws.rooms:
        root[r.id] = r.id
        for n in r.nodes:
            if n in of_node:
                root[find(r.id)] = find(of_node[n])
            else:
                of_node[n] = r.id
    groups: dict = {}
    for r in ws.rooms:
        groups.setdefault(find(r.id), []).append(r)
    told: dict = {}
    for f in place.facts:
        if f.what in ("height", "roof", "outline"):
            told.setdefault(f.piece, {})[f.what] = f
    looks = _dressed(ws)
    walls_at: dict = {}
    for w in ws.walls:
        walls_at.setdefault(frozenset((w.a, w.b)), w.id)
    openings: dict = {}
    for o in ws.openings:
        openings.setdefault(o.wall, []).append(o)
    openings = {frozenset((w.a, w.b)): (ws.nodes[w.a], openings[w.id]) for w in ws.walls if w.id in openings}
    out = []
    for rooms in groups.values():
        name = rooms[0].name
        if len(rooms) > 1:
            name = name[:-7] if name.endswith(" – yard") else name.rpartition(" ")[0] or name
        edges: dict = {}
        for r in rooms:
            for a, b in zip(r.nodes, r.nodes[1:] + r.nodes[:1]):
                edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
        built = [r for r in rooms if r.roof != "open"]
        if not built:
            continue
        rings = [np.array([ws.nodes[n] for n in r.nodes], float) for r in rooms]
        outer = rings if len(rooms) == 1 else _outer(rooms, edges, ws)
        size = sum(abs(P.area(q)) for q, r in zip(rings, rooms) if r.roof != "open")
        r = built[0]
        facts = told.get(name, {})
        h = facts.get("height")
        th = things.get(h.thing) if h is not None else None
        tags = th.tags if th is not None else {}
        what = th.what if th is not None else ""
        row = TB.BUILDINGS.get(what)
        floor = row.floor if row is not None else 4.0 if size > TB.BIG_AREA else 2.9
        levels = _number(tags.get("building:levels"))
        kind = HOUSE_KINDS.get(what) or ("industry" if size > TB.BIG_AREA else "detached")
        by_height = (r.eaves - 0.3) / floor
        if levels and round(by_height) != round(levels) and (h is None or h.source != "map"):
            levels = None                                  # (what stands there is not what the map says: somebody changed it)
        storeys = int(min(max(round(levels or by_height), 1), 60))
        box = P.box_of(np.vstack(outer))
        v = {"kind": kind, "storeys": storeys, "roof": ROOF_OF.get(r.roof, "flat"), "eaves": _r(r.eaves, 2)}
        s = {"kind": "map" if what in HOUSE_KINDS else "guess", "storeys": "map" if levels else
             "guess" if h is None or h.source == "guess" else "floors", "roof": facts["roof"].source if "roof" in facts else "guess",
             "eaves": h.source if h is not None else "guess"}
        if r.roof in ("pitched", "mono", "hipped", "barrel"):
            v["pitch"], s["pitch"] = _r(r.pitch), "map" if tags.get("roof:angle") else "guess"
        v["walls"], v["roof_look"] = looks.get(r.id, ("", ""))
        s["walls"] = s["roof_look"] = "guess"
        year = re.search(r"\b(1\d{3}|20[0-3]\d)\b", str(tags.get("start_date", "")))
        if year:
            v["year"], s["year"] = int(year[1]), "map"
        faces = [] if th is not None and th.kind == "tank" else _faces(outer)
        c = np.vstack(outer)
        out.append(Piece("", "building", name, h.thing if h is not None else "", ((box_mid := _middle(outer, c))[0], box_mid[1]),
                         (box[4] - box[2], box[5] - box[3]), size, outer, values=v, sources=s,
                         refs={"check": [_key("building", ring) for ring, room in zip(rings, rooms) if room.roof != "open"],
                               "rooms": [q.id for q in rooms], "floor": floor, **({"round": True} if not faces else {}), **_doors_of(rooms, openings),
                               **({"yard": True} if len(rooms) > 1 else {}),
                               "fill": _r(size / max((box[4] - box[2]) * (box[5] - box[3]), 1e-6), 2)}, walls=faces))
    return out


def _doors_of(rooms, openings: dict) -> dict:
    """{"open": a number that changes with any window or door of the building} – {} without one."""
    if not openings:
        return {}
    # An opening's distance is from the wall's start, independent of how the room walks its edges.
    edges = {frozenset((a, b)) for r in rooms for a, b in zip(r.nodes, r.nodes[1:] + r.nodes[:1])}
    got = sorted((o.kind, *(round(float(v), 2) for v in (o.at, o.width, o.height, o.sill, *start)))
                 for edge in edges if edge in openings for start, rows in [openings[edge]] for o in rows)
    return {"open": zlib.crc32(repr(got).encode())} if got else {}


def _middle(rings, c) -> tuple:
    r = max(rings, key=lambda q: abs(P.area(q)))
    x, y = r[:, 0] - c[0][0], r[:, 1] - c[0][1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    k = x * y2 - x2 * y
    a = k.sum()
    if abs(a) < 1e-6:
        return float(r[:, 0].mean()), float(r[:, 1].mean())
    return float(((x + x2) * k).sum() / (3 * a) + c[0][0]), float(((y + y2) * k).sum() / (3 * a) + c[0][1])


def _outer(rooms, edges, ws) -> list:
    """The outline round several rooms: the sides only one of them has, joined up."""
    nxt = {}
    for r in rooms:
        ring = r.nodes if P.area(np.array([ws.nodes[n] for n in r.nodes], float)) > 0 else r.nodes[::-1]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if edges[frozenset((a, b))] == 1:
                nxt[a] = b
    out = []
    while nxt:
        a, b = nxt.popitem()
        ring = [a]
        while b != a and b in nxt:
            ring.append(b)
            b = nxt.pop(b)
        if len(ring) >= 3:
            out.append(np.array([ws.nodes[n] for n in ring], float))
    return out or [np.array([ws.nodes[n] for n in rooms[0].nodes], float)]


def _number(text) -> float | None:
    m = re.match(r"\s*(\d{1,3}(?:[.,]\d+)?)\s*$", str(text or ""))
    return float(m[1].replace(",", ".")) or None if m else None


def _dressed(ws) -> dict:
    """{room: (wall look, roof look)} as the place will wear them, in 1018's words (``place_fit.dress`` on a copy)."""
    from . import place_fit, workshop as W
    from .world_looks import from_workshop
    lite = W.Workshop(nodes=ws.nodes, walls=[replace(w) for w in ws.walls], rooms=[replace(r) for r in ws.rooms])
    place_fit.dress(lite)
    of = {frozenset((w.a, w.b)): w.material for w in lite.walls}
    out = {}
    for r in lite.rooms:
        wall = next((m for a, b in zip(r.nodes, r.nodes[1:] + r.nodes[:1]) if (m := of.get(frozenset((a, b))))), "")
        out[r.id] = (from_workshop("walls", wall, r.eaves, r.roof), from_workshop("roof_look", r.roof_material, r.eaves, r.roof))
    return out


def _streets(place, m, xy, things) -> list:
    from . import roads as R
    from .world_check import _key
    rds = R.roads(place.terrain)
    if not rds:
        return []
    ways: dict = {r.id: [] for r in rds}
    lines = {r.id: (q := np.asarray(r.line().xy, float))[P.simplify(q, 0.3)] for r in rds}
    if m is not None:
        cells = Cells(40.0)
        for r in rds:
            q = lines[r.id]
            for k in range(len(q) - 1):
                lo, hi = np.minimum(q[k], q[k + 1]), np.maximum(q[k], q[k + 1])
                cells.add((r.id, k), (lo[0] - 4, lo[1] - 4, hi[0] + 4, hi[1] + 4))
        for th in m.things:
            if th.kind != "road" or th.points is None or not xy[id(th)]:
                continue
            q = xy[id(th)][0]
            if len(q) < 2 or not _meets([q], place.terrain.rect):
                continue
            a, b = P.cut_segments(q[:-1], q[1:], 15.0)
            mid = (a + b) / 2
            on: dict = {}
            for p, L in zip(mid, np.hypot(*(b - a).T).tolist()):
                best = (4.0, None)
                near = cells.at.get((int(math.floor(p[0] / 40.0)), int(math.floor(p[1] / 40.0))), ())
                for rid, k in near:
                    s = lines[rid]
                    d = float(to_segments(p, s[k:k + 1], s[k + 1:k + 2])[0][0])
                    if d < best[0]:
                        best = (d, rid)
                if best[1] is not None:
                    on[best[1]] = on.get(best[1], 0.0) + L
            if on:                                         # a way that runs through a crossing counts where most of it lies
                rid = max(on, key=on.get)
                ways[rid].append(th.id)
                for other, L in on.items():
                    if other != rid and L > 0.0:
                        ways[other].append("~" + th.id)
    out = []
    main = {}
    for f in place.facts:
        if f.what == "width" and f.thing:
            main.setdefault(f.piece, f)
    for r in rds:
        mine = [w for w in ways[r.id] if w[0] != "~"] or [w[1:] for w in ways[r.id]]
        if not mine and r.id in main:
            mine = [main[r.id].thing]
        th = things.get(main[r.id].thing if r.id in main else "") or things.get(mine[0] if mine else "")
        tags = th.tags if th is not None else {}
        q = lines[r.id]
        L = P.length(q)
        s = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        at = (float(np.interp(L / 2, s, q[:, 0])), float(np.interp(L / 2, s, q[:, 1])))
        slot = r.slot if 0 <= r.slot < len(SLOT_KINDS) else 3
        out.append(Piece("", "street", r.id, min(mine, key=_lowest) if mine else "", at, (L, r.width), L * r.width, [q],
                         values={"surface": SLOT_KINDS[slot], "markings": r.markings, "width": _r(r.width, 2)},
                         sources={"surface": "map" if TB.SURFACES.get(tags.get("surface", "")) else "guess", "markings": "guess",
                                  "width": main[r.id].source if r.id in main else "guess"},
                         refs={"stamp": r.id, "check": [_key("road", r.points)],
                               "lines": r.surface == "ribbon" and r.kind != R.MOTORWAY, "wide": _r(r.width, 2), "outer": _r(2 * r.edge, 2),
                               "what": th.what if th is not None else r.kind}, ways=tuple(sorted(set(mine), key=_lowest))))
    return out


def _lowest(way: str) -> tuple:
    d = re.sub(r"\D", "", way)
    return (way.partition("/")[0], int(d[:18] or 0), way)


def _lands(m, xy, rect) -> list:
    """The map's areas, fences and trees, as pieces without names."""
    out = []
    for th in m.things:
        a = xy[id(th)]
        if th.kind not in ("land", "fence", "tree", "trees") or not a or not _meets(a, rect):
            continue
        if th.kind == "tree":
            q = a[0][0]
            if rect[0] <= q[0] <= rect[2] and rect[1] <= q[1] <= rect[3]:
                sort = "conifer" if th.tags.get("leaf_type") == "needleleaved" else "broadleaf"
                out.append(Piece("", "tree", str(th.tags.get("name") or "tree")[:60], th.id, (float(q[0]), float(q[1])),
                                 values={"plants": sort}, sources={"plants": "map" if th.tags.get("leaf_type") else "guess"}))
            continue
        if th.kind in ("fence", "trees") or th.points is not None:
            q = np.asarray(a[0], float)
            if len(q) < 2:
                continue
            L = P.length(q)
            mid = q[len(q) // 2] if len(q) > 2 else q.mean(0)
            if th.kind == "trees":
                out.append(Piece("", "trees", "row of trees", th.id, (float(mid[0]), float(mid[1])), (L, 4.0), L * 4.0, [q],
                                 values={"plants": "broadleaf", "density": 1.0}, sources={"plants": "guess", "density": "map"},
                                 refs={"wide": 4.0, "row": True}))
            elif th.kind == "fence":
                high = _number(th.tags.get("height"))
                v = {"style": _fence_style(th), "height": high or (1.4 if th.what == "hedge" else 2.0 if th.what == "fence" else 1.8)}
                out.append(Piece("", "fence", {"hedge": "hedge", "fence": "fence"}.get(th.what, "wall"), th.id,
                                 (float(mid[0]), float(mid[1])), (L, 0.3), L * 0.3, [q], values=v,
                                 sources={"style": "map", "height": "map" if high else "guess"}, refs={"wide": 0.3}))
            continue
        row = TB.LAND.get(th.what)
        rings = [np.asarray(r, float) for r in a[:len(th.rings)] if len(r) >= 3]
        if th.open:
            parts = [q for p in a[len(th.rings):] for q, _k in P.clip_line(p, rect) if len(q) >= 2]
            ends = [q for q in parts if all(min(e[0] - rect[0], rect[2] - e[0], e[1] - rect[1], rect[3] - e[1]) <= 1e-6
                                            for e in (q[0], q[-1]))]
            rings += P.close_on_border(ends, rect)
        if row is None or row[0] is None and th.what != "farmland" or not rings:
            continue
        shares, trees, scrub, words = row
        size = abs(sum(abs(P.area(r)) * (1 if k == 0 else -1) for k, r in enumerate(sorted(rings, key=lambda r: -abs(P.area(r))))))
        big = max(rings, key=lambda r: abs(P.area(r)))
        box = P.box_of(big)
        kind = "trees" if trees >= 0.5 or scrub >= 0.5 else "yard" if th.what in YARDS else "ground"
        said = TB.SURFACES.get(th.tags.get("surface", ""))
        own = said or (max(shares, key=shares.get) if shares else "grass")
        v = {"ground": own}
        s = {"ground": "map" if said or shares is not None and th.what not in YARDS else "guess"}
        if trees > 0 or scrub > 0:
            needle = th.tags.get("leaf_type") == "needleleaved" or th.tags.get("wood") == "coniferous"
            v["plants"] = "conifer" if needle else "bush" if scrub > trees else "broadleaf"
            v["density"] = _r(max(trees, scrub), 2)
            s["plants"] = "map" if th.tags.get("leaf_type") or th.tags.get("wood") else "guess"
            s["density"] = "guess"
        out.append(Piece("", kind, str(th.tags.get("name") or words or th.what)[:60], th.id, _inner(big), (box[4] - box[2], box[5] - box[3]),
                         size, rings, values=v, sources=s, refs={"what": th.what}))
    return out


def _fence_style(th) -> str:
    if th.what == "hedge":
        return "hedge"
    t = str(th.tags.get("fence_type", ""))
    if th.what == "fence":
        return "timber" if t in ("wood", "split_rail", "pole") else "iron" if t in ("metal", "railing", "bars") else "mesh"
    return "wall"


def _inner(ring) -> tuple:
    """A place inside an outline: its middle, or (a bent one) the middle of its widest strip."""
    c = _middle([ring], ring)
    if P.inside(ring, np.array([c[0]]), np.array([c[1]]))[0]:
        return c
    y = float(np.median(ring[:, 1])) + 1e-4
    x = []
    for (ax, ay), (bx, by) in zip(ring, np.roll(ring, -1, 0)):
        if (ay > y) != (by > y):
            x.append(ax + (y - ay) * (bx - ax) / (by - ay))
    x.sort()
    if len(x) < 2:
        return float(ring[0][0]), float(ring[0][1])
    a, b = max(zip(x[::2], x[1::2]), key=lambda e: e[1] - e[0])
    return float((a + b) / 2), y


def _waters(place, m, xy, rect) -> tuple:
    """(pieces, the coarse picture of where water is)."""
    from . import water as W
    t = place.terrain
    wet = np.zeros(t.shape, bool)
    if place.sea_points is not None:
        wet |= np.asarray(place.sea_points, bool)
    elif place.sea is not None:
        wet |= t.h < place.sea
    cache: dict = {}
    for b in W.sync(t, cache).bodies:
        wet[b.win] |= b.wet
    k = max(int(round(WET_CELL / t.step)), 1)
    if wet.any():
        ny, nx = -(-wet.shape[0] // k), -(-wet.shape[1] // k)
        full = np.zeros((ny * k, nx * k), bool)
        full[:wet.shape[0], :wet.shape[1]] = wet
        small = full.reshape(ny, k, nx, k).any((1, 3))
    else:
        small = None
    facts = {f.piece: f for f in reversed(place.facts) if f.what in ("level", "width") and f.thing}
    of = {}
    if m is not None:
        of = {th.id: th for th in m.things if th.kind in ("water", "river")}
    out = []
    for st in t.stamps:
        if st.KIND not in ("lake", "river", "pond"):
            continue
        f = facts.get(st.id)
        th = of.get(f.thing) if f is not None else None
        if st.KIND == "river":
            q = np.asarray([p[:2] for p in st.points], float)
            L = P.length(q)
            out.append(Piece("", "water", st.id, f.thing if f else "", tuple(map(float, q[len(q) // 2])), (L, float(st.width)),
                             L * float(st.width), [q], refs={"wide": float(st.width), "stamp": st.id}))
        elif th is not None and xy[id(th)]:
            rings = [r for r in xy[id(th)] if len(r) >= 3]
            if rings:
                big = max(rings, key=lambda r: abs(P.area(r)))
                box = P.box_of(big)
                out.append(Piece("", "water", st.id, th.id, _inner(big), (box[4] - box[2], box[5] - box[3]), abs(P.area(big)), rings,
                                 refs={"stamp": st.id}))
    return out, small


# --------------------------------------------------------------------------------------------------------- the catalogue

def catalogue(place, the_map=None, known: Book | None = None) -> Book:
    """Every piece of ``place`` (``real_place.Place``, fresh from ``make``) with a name that lasts. ``the_map`` = the ``MapData``
    it was made from (without it there are only buildings, streets and water), ``known`` = the book of the last time."""
    t = place.terrain
    rect = tuple(float(v) for v in t.rect)
    b = Book(float(place.lat), float(place.lon), rect, date=place.date,
             layers=[(ly.id, ly.kind, ly.seed) for ly in place.scatter.layers])
    b.outline = t.outline
    # The book cannot replay individual brush strokes, face colours or built extras.
    # Compare like stages (finished against finished), including across a book reload.
    from . import extra_pieces, world_rules
    b._rails = world_rules.RailSpace(place)
    b.question = {
        "ground paint": zlib.crc32(np.ascontiguousarray(t.paint)),
        "ground colours": zlib.crc32(repr([(s.kind, s.look) for s in t.slots]).encode()),
        "bridges, quays, fences or gardens": zlib.crc32(repr(sorted((st.id, st.to_data()) for st in extra_pieces.pieces(t))).encode()),
    }
    things = {th.id: th for th in the_map.things} if the_map is not None else {}
    xy = _metres_of(the_map, geo.Local(place.lat, place.lon)) if the_map is not None else {}
    each = _houses(place, things) + _streets(place, the_map, xy, things)
    waters, b.wet = _waters(place, the_map, xy, rect)
    each += waters
    if the_map is not None:
        removed = place.raw.removed_fences
        each += [p for p in _lands(the_map, xy, rect) if p.kind != "fence" or p.thing not in removed]
    if known is not None and math.dist((known.lat * 111_195, known.lon * 111_195 * math.cos(math.radians(b.lat))),
                                       (b.lat * 111_195, b.lon * 111_195 * math.cos(math.radians(b.lat)))) > 1.0:
        known = None                                       # another place: its names say nothing here
    if b.outline is not None:
        each = [p for p in each if p.kind != "tree" or b.inside(*p.at[:2])]
    _name(b, each, known)
    _fronts(b)
    if the_map is None:
        b.notes.append("Without the map only the buildings, streets and waters have names.")
    return b


def _overlap(a: Piece, b: Piece) -> float:
    """How much of two pieces is the same place, 0 … 1 (lines: how much of the shorter lies on the other)."""
    if not a.shape or not b.shape:
        return max(0.0, 1.0 - math.dist(a.at, b.at) / 3.0)
    x0, y0, x1, y1 = a.bounds()
    u0, v0, u1, v1 = b.bounds()
    if x0 > u1 or u0 > x1 or y0 > v1 or v0 > y1:
        return 0.0
    if not a.closed or not b.closed:
        def on(p, q):
            A, B = P.cut_segments(*p.segments(), 8.0)
            if not len(A):
                return 0.0, 0.0
            C, D = q.segments()
            mid, L = (A + B) / 2, np.hypot(*(B - A).T)
            far = max(4.0, 0.5 * float(q.refs.get("wide", 0.0)))
            hit = np.array([to_segments(p_, C, D)[0].min() < far for p_ in mid])
            return float(L[hit].sum()), float(L.sum())
        (h1, l1), (h2, l2) = on(a, b), on(b, a)
        return max(h1 / max(l1, 1e-6), h2 / max(l2, 1e-6)) if min(h1, h2) > 0 else 0.0
    x0, y0, x1, y1 = min(x0, u0), min(y0, v0), max(x1, u1), max(y1, v1)
    n = 40
    X, Y = np.meshgrid(x0 + (np.arange(n) + 0.5) * (x1 - x0) / n, y0 + (np.arange(n) + 0.5) * (y1 - y0) / n)
    m = []
    for p in (a, b):
        k = np.zeros(X.shape, bool)
        for r in p.shape:
            k ^= P.inside(r, X, Y)
        m.append(k)
    both, any_ = int((m[0] & m[1]).sum()), int((m[0] | m[1]).sum())
    return both / any_ if any_ else 0.0


def _family(kind: str) -> str:
    return "land" if kind in ("trees", "yard", "ground") else kind          # a wood that became a field is still that piece


def _name(b: Book, each: list, known: Book | None) -> None:
    given: dict = {}
    old = {} if known is None else {**known.gone, **known.pieces}
    taken: set = set()
    if old:
        # the same number of the map, or where it lies an old one lay: the place counts more than the number (task 1021a: two
        # neighbours that got each other's numbers are still where they were), the number decides between equals
        by_thing: dict = {}
        cells = Cells()
        for q in old.values():
            for w in (q.ways or (q.thing,)):
                if w:
                    by_thing.setdefault((_family(q.kind), w), []).append(q)
            cells.add(q.name, q.bounds())
        pairs = []
        for p in each:
            same = {q.name: q for w in (p.ways or (p.thing,)) for q in by_thing.get((_family(p.kind), w), ())}
            still = next((q for q in same.values() if len(same) == 1 and q.name not in taken and len(q.shape) == len(p.shape)
                          and math.dist(p.at, q.at) < 0.03 and abs(p.area - q.area) < 0.2 and q.name in known.pieces), None)
            if still is not None:                          # nothing changed: most of a place, most of the time
                given[id(p)] = still.name
                taken.add(still.name)
                continue
            x0, y0, x1, y1 = p.bounds()
            for n in {*cells.near(x0 - 3, y0 - 3, x1 + 3, y1 + 3), *same}:
                q = old[n]
                if _family(q.kind) != _family(p.kind):
                    continue
                s = _overlap(p, q)
                if s >= SAME:
                    s += (0.3 if n in same else 0.0) - (0.5 if n not in known.pieces else 0.0)
                elif n in same:
                    s -= 2.0                               # it moved, or is another thing: only when nobody else is meant
                else:
                    continue
                pairs.append((s, p, q))
        pairs.sort(key=lambda e: (-round(e[0], 3), -e[1].area, e[2].name, e[1].at))
        best: dict = {}
        for s, p, q in pairs:
            if id(p) in given or q.name in taken:
                first = best.get(q.name)
                if first is not None and first[1] is not p and id(p) not in given and s > 0.0 and first[0] - s < 0.1:
                    first[1].alike = first[1].alike or "?"
                    b.notes.append(f"Two pieces lie where {q.name} ({q.words}) lay and cannot be told apart for sure: the bigger one keeps its name")
                continue
            given[id(p)] = q.name
            best[q.name] = (s, p)
            taken.add(q.name)
    fresh: dict = {}
    rest = [p for p in each if id(p) not in given]
    used = set(taken)
    rest.sort(key=lambda p: (-p.area, p.at))
    for p in rest:
        base = f"{p.kind}/{short(p.thing)}" if short(p.thing) else ""
        here = f"@{5 * round(p.at[0] / 5):d},{5 * round(p.at[1] / 5):d}"
        name = base if base and base not in used and base not in old else f"{base or p.kind + '/x'}{here}"
        if name in used or name in old and name not in fresh:
            twin = fresh.get(name)
            k = 2
            while f"{name}.{k}" in used or f"{name}.{k}" in old:
                k += 1
            if twin is not None and twin.kind == p.kind and abs(twin.area - p.area) < 0.05 * max(p.area, 1.0):
                p.alike, twin.alike = name, f"{name}.{k}"
                b.notes.append(f"{name} and {name}.{k} ({p.words}) are alike and stand in the same place: which of the two is meant cannot be told apart")
            name = f"{name}.{k}"
        used.add(name)
        fresh[name] = p
        given[id(p)] = name
    for p in each:
        p.name = given[id(p)]
        p.shape = [np.round(q, 2) for q in p.shape]        # (as the text keeps them: a reloaded book judges the same)
        p.at, p.size, p.area = tuple(_r(v, 2) for v in p.at), tuple(_r(v) for v in p.size), _r(p.area)
        if p.alike == "?":
            p.alike = ""
        plain = f"{p.kind}/{short(p.thing)}"
        if short(p.thing) and plain != p.name and "@" not in p.name:
            b.renamed[plain] = p.name
        b.pieces[p.name] = p
    if known is not None:
        lost = {n: q for n, q in old.items() if n not in b.pieces}
        b.gone = dict(list(lost.items())[-GONE_MOST:])


def _fronts(b: Book) -> None:
    """Which street each building stands at, and which of its walls looks to it."""
    streets = [p for p in b.pieces.values() if p.kind == "street"]
    if not streets:
        return
    A, B, of, half = [], [], [], []
    cells = Cells(50.0)
    n = 0
    for k, s in enumerate(streets):
        a, c = P.cut_segments(*s.segments(), 50.0)
        A.append(a)
        B.append(c)
        of += [k] * len(a)
        half += [0.5 * float(s.refs.get("outer", s.refs["wide"]))] * len(a)
        for i in range(len(a)):
            lo, hi = np.minimum(a[i], c[i]), np.maximum(a[i], c[i])
            cells.add(n + i, (lo[0], lo[1], hi[0], hi[1]))
        n += len(a)
    A, B, half = np.vstack(A), np.vstack(B), np.array(half)
    for p in b.pieces.values():
        if p.kind != "building" or not p.shape:
            continue
        x0, y0, x1, y1 = p.bounds()
        i = np.array(cells.near(x0 - FRONT_FAR, y0 - FRONT_FAR, x1 + FRONT_FAR, y1 + FRONT_FAR), int)
        if not len(i):
            continue
        a, c, h = A[i], B[i], half[i]
        best = None
        for name, face, q, r in p.walls or [("", 0, p.at, p.at)]:
            mid = (np.array(q) + np.array(r)) / 2
            d, on = to_segments(mid, a, c)
            d = d - h
            k = int(d.argmin())
            v = on[k] - mid
            L = float(np.hypot(*v)) or 1.0
            look = math.sin(math.radians(face)) * v[0] / L + math.cos(math.radians(face)) * v[1] / L if name else 1.0
            if look < 0.35 and d[k] > 0.5 or d[k] > FRONT_FAR:
                continue
            score = float(d[k]) + 6.0 * (1.0 - look)
            if best is None or score < best[0]:
                best = (score, name, streets[of[i[k]]].name, max(float(d[k]), 0.0))
        if best is not None:
            p.street, p.front = best[2], (best[1], best[2], _r(best[3]))


def say(b: Book) -> str:
    """The book in one line: "301 buildings, 13 streets, …"."""
    n: dict = {}
    for p in b.pieces.values():
        n[p.kind] = n.get(p.kind, 0) + 1
    many = {"trees": "groups of trees", "fence": "fences and walls", "ground": "pieces of ground", "water": "waters"}
    return ", ".join(plural(n[k], KIND_WORDS[k], many.get(k, KIND_WORDS[k] + "s")) for k in KINDS if k in n) or "nothing"
