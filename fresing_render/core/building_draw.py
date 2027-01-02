"""Draws a building of 1018a's form (task 1018c): walls, windows, doors, bays, balconies, roofs, what people added – at four
levels from the same settings. Pure Python and numpy, no Blender; ``blender/buildings.py`` turns it into objects. The hand-over
note: ``tasks/1018/DRAW-API.md``.

    d = draw(b, FULL)            BLOCK (far away) · LIGHT (across the street) · FULL (3 m away) · CLOSE (1 m away)
    d.mesh                       the building's own faces: walls, roof, panes – one Pack
    d.puts                       [Put]: pieces it shares with other buildings (window frames, doors, shutters, railings)
    d.whole()                    all of it as one Pack
    d.slots[tag // STEP], WHATS[tag % STEP]      which place of the building a face belongs to, and what it is
    d.said                       sentences: what a style wanted and nobody has drawn yet

The pieces are in ``building_pieces/``, found by their names. Every face carries ``(field, choice)`` of 1018b's looks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import building as B
from . import building_kinds as K
from . import building_grow as G
from . import building_shape as S
from . import building_styles as ST
from .building_pieces import ARC, BLOCK, CLOSE, FULL, LIGHT, SHARED_MOST, STEP, WHAT, WHATS, Pack, opening, pieces, single
from .building_pieces import boxes as PB
from .building_pieces import edges as ED
from .building_pieces import fences as FE
from .building_pieces import life as LI
from .building_pieces import growth
from .building_pieces import looks as LK
from .building_pieces import roofs as RO
from .building_pieces import shell as SH
from .building_pieces import style_parts as SP
from .building_pieces.mesh import Mesh, outline, rise

MOST = {BLOCK: 200, LIGHT: 4000, FULL: 60000, CLOSE: 400000}    # triangles; at CLOSE without the shared pieces (each of them: SHARED_MOST)
WINDOW = 75                                              # … at the light level a building of more than 53 openings may take this many for each
LEVELS = {"block": BLOCK, "light": LIGHT, "full": FULL, "close": CLOSE}
FALLBACK = {"ground": "wall", "gable": "wall", "base": "wall", "chimney": "wall", "flat": "bitumen dark", "roof": "tiles_concrete dark", "wall": "render_smooth white",
            "frame": "timber white", "door": "timber oak", "shutter": "timber green", "gutter": "zinc grey", "rail": "steel black", "trim": "stone grey"}
AWNINGS = ("striped red", "striped green", "cream", "striped blue", "yellow", "red", "green")
GRID = .05                                              # m: windows are made in these steps and stretched to their size


@dataclass
class Put:
    """A shared piece and where it stands."""
    key: tuple
    pack: Pack                                          # in its own frame
    looks: list                                         # (field, choice) for each of the pack's looks
    at: tuple
    d: tuple                                            # which way its x goes
    scale: tuple = (1.0, 1.0, 1.0)
    own: float = 0.0                                    # the piece's own number, 0 … 1
    tag: int = 0                                        # what is added to its faces' tags: its place

    def placed(self) -> Pack:
        return self.pack.moved(self.at, self.d, self.scale, self.looks, self.tag, self.own)


@dataclass
class Drawn:
    level: int
    mesh: Pack
    puts: list
    slots: list
    said: set = field(default_factory=set)
    number: float = 0.0                                 # the building's: ``fr_house``

    def whole(self) -> Pack:
        return Pack.join([self.mesh, *(p.placed() for p in self.puts)])

    def triangles(self) -> int:
        return self.mesh.triangles() + sum(p.pack.triangles() for p in self.puts)

    def place(self, tag: int) -> tuple:
        """(the place, what it is) of a face's tag."""
        return self.slots[tag // STEP], WHATS[tag % STEP]


@dataclass
class Hole:
    """An opening of a wall, ready to be drawn."""
    q: object
    words: dict
    x0: float
    x1: float
    z0: float
    z1: float
    slot: str
    left: float = 0.0
    right: float = 0.0
    up: float = 0.0
    box: bool = False
    fitted: bool = False  # 1046c supplies the insert, this drawer still cuts the hole


class _House:
    def __init__(self, b: B.Building, level: int, thin: int = 0, near: float = 1e9):
        self.b, self.level, self.thin, self.near = b, level, thin, near
        self.full, self.close = level >= FULL, level >= CLOSE
        self.care = b.care
        self.det = ST.details(b)
        self.use = K.spec(b.kind, *ST._style_of(b))["use"]
        if self.use not in ("home", "shop", "work", "public", "farm", "store"):
            self.use = "home"
        self.n = B.number_of(b)
        self.said: set = set()
        self.slots, self._slot = [""], {"": 0}
        self.puts: list = []
        self.packs: list = []
        self._words: dict = {}
        self._look: dict = {}
        self.things: dict = {}
        self.items = {item["id"]: item for item in G.items(b)}
        self.fixed = b.more.get("growth", {}).get("options", {}).get("fixed", {})
        self.costs = {}
        self.reduced = set()
        if level >= LIGHT:
            for t in G.things(b):
                self.things.setdefault(t.slot, []).append(t)

    # ------------------------------------------------------------------------------------------------ places and looks
    def owns(self, key, wall=None):
        """A removal owns the default too. An addition replaces it only at its wall."""
        item = self.items.get(key)
        if item:
            return wall is None or item["wall"] == wall
        return self.removed(key)

    def removed(self, key):
        return key in self.fixed and self.fixed[key] is None

    def slot(self, name: str) -> int:
        k = self._slot.get(name)
        if k is None:
            k = self._slot[name] = len(self.slots)
            self.slots.append(name)
        return k

    def number(self, slot: str) -> float:
        return B.place_number(self.n, slot)

    def look(self, p, name: str) -> str:
        """What the building wears at a slot, in the style's words."""
        got = p.looks.get(name) or (self.b.looks.get(name) if name not in ("ground", "gable", "base") or "wall" not in p.looks else None)
        if got:
            return got
        if name == "sill":
            t = self.look(p, "trim")
            return t if t.startswith(("stone", "concrete", "brick")) else "stone grey"
        if name == "beam":
            words = next((self.look(p, s) for s in ("wall", "gable", "ground") if self.look(p, s).startswith("half_timber")), "").split()
            return "timber " + (words[2] if len(words) > 2 else "dark")
        if name == "awning":
            return AWNINGS[int(self.number("awning") * len(AWNINGS))]
        if name == "ground" and "wall" in p.looks:
            return p.looks["wall"]
        got = FALLBACK.get(name, "render_smooth white")
        return self.look(p, got) if got in FALLBACK else got

    def resolve(self, looks, p, other=None) -> list:
        """The faces' (field, word) as 1018b's (field, choice). ``other`` = slot -> the slot worn there instead."""
        out = []
        for f, word in looks:
            key = (f, word, p.id, tuple(other.items()) if other else None)
            got = self._look.get(key)
            if got is None:
                w = word
                if "{" in w:
                    a, _, r = w.partition("{")
                    s, _, r = r.partition("}")
                    w = a + self.wall_look(p, (other or {}).get(s, s)) + r
                got = self._look[key] = LK.choice(f, w)
            out.append(got)
        return out

    def wall_look(self, p, name: str) -> str:
        """Half-timbering close by is panels with real beams: the panels' own colour."""
        w = self.look(p, name)
        if self.b.style == "pt_azulejo" and w.startswith("wall_tiles "):
            return "azulejo " + w.split()[1]
        if w.startswith("half_timber") and self.level >= LIGHT:
            return "render_smooth " + (w.split() + ["white"])[1]
        return w

    def words(self, letter: str) -> dict:
        got = self._words.get(letter)
        if got is None:
            got = self._words[letter] = ST.piece(self.b, letter)
        return got

    def openings(self, p, i) -> list:
        return B.openings(self.b, p, i)

    # ------------------------------------------------------------------------------------------------ a piece on a wall
    def put(self, sh, i, key, piece, x, z, slot, y=0.0, looks=None, scale=(1.0, 1.0, 1.0), turn=0.0, top=None) -> None:
        self.said |= piece.said
        p = sh.p
        at = SH._flat(sh, i, x, z)
        d, o = sh.d[i], sh.out[i]
        at = (at[0] - o[0] * y, at[1] - o[1] * y, z)
        if turn:
            c, s = math.cos(turn), math.sin(turn)
            d = (d[0] * c - d[1] * s, d[0] * s + d[1] * c)
        own = self.number(slot)
        lean = sh.lean[i]
        tag = self.slot(slot) * STEP
        for pack, shared in ((piece.shared, True), (piece.body, False)):
            if not len(pack.N):
                continue
            to = self.resolve(pack.looks, p, looks)
            if shared and not lean:
                self.puts.append(Put(key, pack, to, at, d, scale, own, tag))
                continue
            if lean:
                V = pack.V.copy()
                V[:, 1] += V[:, 2] * lean * scale[2]
                pack = Pack(pack.looks, **{k: (V if k == "V" else getattr(pack, k)) for k in Pack.KEYS})
            q = pack.moved(at, d, scale, to, tag, own, own)
            mine = q.top == 0.0
            if mine.any():                                                     # the wall's own faces: its pattern goes on
                c = np.repeat(mine, q.N)
                q.UV = q.UV.copy()
                q.UV[c, 0] = q.UV[c, 0] * scale[0] + sh.run[i] + x
                q.UV[c, 1] = q.UV[c, 1] * scale[2] + z
                q.top = np.where(mine, np.float32(top if top else sh.eaves), q.top)
                q.own = np.where(mine, np.float32(0.0), q.own)
            self.packs.append(q)

    def close_opening(self, o):
        return self.close and ("opening", o.slot) not in self.reduced

    def variant(self, p, slot, level):
        if level != CLOSE:
            return {}
        return dict(number=min(11, int(12*self.number(slot))), care=self.care, frame=self.look(p, "frame").split()[0])

    def one(self, sh, i, name, *args, x=0.0, z=0.0, y=0.0, slot="", scale=(1.0, 1.0, 1.0), turn=0.0, looks=None, level=None) -> None:
        level = self.level if level is None else level
        key, piece = single(name, *args, level=level, **self.variant(sh.p, slot, level))
        self.put(sh, i, key, piece, x, z, slot, y, looks, scale, turn)

    # ------------------------------------------------------------------------------------------------ the whole
    def draw(self) -> Drawn:
        parts = self.b.parts if self.level > BLOCK or self.thin < 2 else [
            p if SP.layout.of(self.b, p).get("angles") else _fewer(p, min(3, self.thin)) for p in self.b.parts]
        shells = [SH.Shell(self, p) for p in parts]
        self.drop = _shared_walls(self.b, shells) if len(shells) > 1 else {}
        for sh in shells:
            sh.care = self.care
            _part(self, sh)
            self.done(sh)
        plot = None if SP.layout.of(self.b, self.b.parts[0]).get("apron") else FE.front(self)
        if plot is not None and plot.N:
            q = plot.pack()
            q.looks = self.resolve(q.looks, self.b.parts[0])
            self.packs.append(q)
        d = Drawn(self.level, Pack.join(self.packs), self.puts, self.slots, self.said, self.number("house"))
        return d

    def done(self, sh) -> None:
        q = sh.m.pack()
        q.looks = self.resolve(q.looks, sh.p)
        self.packs.append(q)


def draw(b: B.Building, level=FULL) -> Drawn:
    """Finish the selected drawing once, when a style supplies a whole-building piece."""
    d = _draw(b, level)
    dress = pieces().get("building/" + b.style)
    if dress is None:
        return d
    result = dress(b, d)
    return d if result is None else result


def _draw(b: B.Building, level=FULL) -> Drawn:
    """The building at one level. Never more triangles than ``MOST``: a large one gets simpler windows, from the top down."""
    level = LEVELS.get(level, level)
    most = MOST[level]
    if level == CLOSE:
        # Measure actual triangles, including cut stones. Keep the rest of the
        # house close when one expensive facing or roof has to go back to full.
        reduced = set()
        while True:
            house = _House(b, CLOSE)
            house.reduced = reduced
            d = house.draw()
            if d.mesh.triangles() <= most:
                return d
            candidates = house.costs.keys() - reduced
            if not candidates:
                break
            excess = d.mesh.triangles() - most
            for key in sorted(candidates, key=lambda k: (house.costs[k], k), reverse=True):
                reduced.add(key)
                excess -= house.costs[key]
                if excess <= 0:
                    break
        level, most = FULL, MOST[FULL]
    if level == FULL:
        for near, thin in ((1e9, 0), (13.0, 0), (9.0, 0), (6.0, 0), (3.0, 0), (0.0, 0), (0.0, 1), (0.0, 2)):
            d = _House(b, level, thin, near).draw()
            if d.triangles() <= most:
                break
        return d
    if level == LIGHT:
        n = sum(len(r) - r.count("-") for p in b.parts for w in p.walls for r in w.rows)
        most = max(most, WINDOW * n)
        for thin in (0, 1, 2, 2.5, 3)[0 if n < 110 else 1 if n < 230 else 2:]:       # 2.5: without what people added
            d = _House(b, level, thin=thin).draw()
            if d.triangles() <= most:
                break
        return d
    start = 3 if SP.layout.of(b, b.parts[0]).get("sealed") else 1
    for thin in range(start, 5):
        d = _House(b, level, thin=thin).draw()
        if d.triangles() <= most:
            break
    return d


# ----------------------------------------------------------------------------------------------------------------------
# one part
# ----------------------------------------------------------------------------------------------------------------------

def _shared_walls(b, shells) -> dict:
    """Where two parts touch the lower one's wall is left out: {(part, wall): [(x0, x1, up to z)]}."""
    out: dict = {}
    for n, s in enumerate(shells):
        if s.p.on or s.p.body == "posts":
            continue
        for m, t in enumerate(shells):
            if t is s or t.p.on or t.p.body == "posts" or s.p.taper != 1.0 or t.p.taper != 1.0:
                continue
            if not (s.eaves < t.eaves - 1e-6 or abs(s.eaves - t.eaves) <= 1e-6 and n > m):
                continue
            for i, (a, c) in enumerate(s.edges):
                d = s.d[i]
                for j, (r, q) in enumerate(t.edges):
                    r1, q1 = (r[0] - a[0], r[1] - a[1]), (q[0] - a[0], q[1] - a[1])
                    if abs(r1[0] * d[1] - r1[1] * d[0]) > .01 or abs(q1[0] * d[1] - q1[1] * d[0]) > .01:
                        continue
                    u1, u0 = r1[0] * d[0] + r1[1] * d[1], q1[0] * d[0] + q1[1] * d[1]
                    u0, u1 = max(0.0, u0), min(s.n[i], u1)
                    if u1 - u0 > .01:
                        out.setdefault((n, i), []).append((u0, u1, t.eaves))
    return {(id(shells[n]), i): v for (n, i), v in out.items()}


def _part(h: _House, sh) -> None:
    p, b = sh.p, h.b
    SP.prepare(sh)
    faces = B.roof_faces(p)
    if faces is None:
        h.said.add(f"The roof of {p.id} cannot stand on this outline: it is flat.")
        p = sh.p = _flat_part(p)
        faces = B.roof_faces(p)
    sh.lean = [0.0] * len(sh.edges)
    if p.taper != 1.0 and sh.eaves > p.base:
        for i, (a, _c) in enumerate(sh.edges):
            sh.lean[i] = ((a[0] - sh.c[0]) * sh.out[i][0] + (a[1] - sh.c[1]) * sh.out[i][1]) * (1 - p.taper) / (sh.eaves - p.base)
    up = RO.gables(sh, faces) if p.roof.type != "flat" else {}
    crowns: dict = {}
    word = h.det.get("verge", "flush")
    if word in RO.RAISED and h.level >= LIGHT and p.body == "walls" and p.taper == 1.0:
        for i, polys in up.items():
            if i in p.roof.ends and sh.role[i] != "joint" and sh.n[i] > 2.2 and max(z for q in polys for _x, z in q) > sh.eaves + .6 and i not in p.roof.halves:
                w = word if sh.role[i] in ("front", "back") and word != "raised" and p.id == "main" else "raised"
                line = RO.crown(w, polys, sh.n[i], sh.eaves)
                if S.area([(0.0, sh.eaves), (sh.n[i], sh.eaves), *line]) > .5 and not S.self_crossing([(0.0, sh.eaves), (sh.n[i], sh.eaves), *line]):
                    crowns[i] = line
    # the openings of every wall, with what stands before it
    sh.open = [h.openings(p, i) for i in range(len(sh.edges))]
    holes = [_holes(h, sh, i, crowns.get(i)) for i in range(len(sh.edges))]
    gone = {i: h.drop.get((id(sh), i), ()) for i in range(len(sh.edges))}
    blocked = []
    for i, row in enumerate(holes):
        rows = [(o.x0 - _wide(o, 0), o.x1 + _wide(o, 1), o.z0 - (.12 if o.words.get("ledge", "none") != "none" else 0.0), o.z1 + _over(o)) for o in row]
        rows += [(a, c, -9.0, z) for a, c, z in gone[i]]
        rows += [(a, c, z0, z1) for a, c, z0, z1 in (B.covers(b, p, i) if len(b.parts) > 1 else ())]
        blocked.append(rows)
    sh.blocked = blocked

    def gaps_of(i):
        return lambda z0, z1: [(g[0], g[1]) for g in blocked[i] if g[2] < z1 and g[3] > z0]
    if p.body == "posts":
        if (h.level > BLOCK or h.thin < 3) and not SP.posts(sh):
            _posts(sh)
    else:
        for i in range(len(sh.edges)):
            _wall(h, sh, i, holes[i], up.get(i), crowns.get(i), gone[i], gaps_of(i))
    if sh.continues:
        return
    roof = (p.id, "roof")
    start = len(sh.m.V) - 2*len(sh.m.N)
    if roof in h.reduced:
        sh.close, sh.level = False, FULL
    if p.roof.type == "flat":
        c = RO.flat(sh, faces)
        if h.level >= LIGHT:
            ED.flat_edge(sh, c)
    else:
        c = RO.sloped(sh, faces, crowns)
        for i, line in crowns.items():
            RO.raise_gable(sh, i, line, f"{p.id}/{i}")
        ED.eaves(sh, c)
        if h.full and h.thin == 0 and (h.close or sh.eaves < h.near):
            for i in c.tan:
                if sh.role[i] not in ("party", "joint") and p.body == "walls" and p.roof.type != "spire" and p.taper == 1.0:
                    ED.eaves_course(sh, c, i)
        RO.dormers(sh, c)
    if sh.layout:
        SP.extras(sh, holes)
    RO.chimneys(sh, c)
    ED.downpipes(sh, c, dict(enumerate(blocked)))
    if sh.close:
        h.costs[roof] = len(sh.m.V) - 2*len(sh.m.N) - start
    _things(h, sh, c, holes)
    if p.id == "main" and h.items:
        growth.draw(sh, c)


def _fewer(p, k: int):
    """A round part with every k-th corner, for far away."""
    n = len(p.outline)
    if p.body != "round" or n < 4 * k or p.yards:
        return p
    import copy
    q = copy.copy(p)
    q.outline, q.walls = p.outline[::k], p.walls[::k]
    return q


def _flat_part(p):
    import copy
    q = copy.copy(p)
    q.roof = B.Roof()
    return q


def _wide(o: Hole, end: int) -> float:
    w = 0.0
    if o.words.get("surround", "none") != "none":
        w = float(o.words.get("surround_w", .12)) + .005
    if o.words.get("shutters", "none") not in ("none", "roller"):
        w = max(w, min((o.x1 - o.x0) / 2, (o.left, o.right)[end]) + .02)
    if o.box:
        w = max(w, .08)
    bal = o.words.get("balcony")
    if bal and bal.get("form") not in ("loggia",):
        w = max(w, min(float(bal.get("over", .4)), (o.left, o.right)[end]))
    return w


def _over(o: Hole) -> float:
    if o.box:
        return .3
    u = .02
    if o.words.get("surround", "none") != "none":
        u = float(o.words.get("surround_w", .12)) + .005
    if o.words.get("over", "none") in ("canopy", "porch", "pediment", "cornice", "hood", "awning"):
        u = max(u, min(o.up, .5))
    return u


def _down(v, most) -> float:
    return round(min(most, max(0.0, math.floor(v / GRID + 1e-6) * GRID)), 2)


def _holes(h: _House, sh, i, crown=None) -> list:
    """The openings of a wall with the room they have; doors grow into the room for their side lights and fanlight."""
    p = sh.p
    out = []
    for q in sh.open[i]:
        w = dict(h.words(q.letter))
        own = h.b.openings[q.letter].words
        if own:
            w.update(own)
        if sh.layout:
            SP.opening(sh, i, q, w)
        shift = 0.0
        if p.taper != 1.0:                                                  # a wall that leans: x along its foot
            zf = sh.floors[q.storey] if q.storey >= 0 else sh.eaves
            a, a0 = sh.corner(i, zf), sh.edges[i][0]
            shift = (a[0] - a0[0]) * sh.d[i][0] + (a[1] - a0[1]) * sh.d[i][1]
        o = Hole(q, w, q.u0 + shift, q.u1 + shift, q.z0, q.z1, q.slot(p.id, i))
        if q.kind == "door" and "growth" in h.b.more:
            w["dated"] = True
            if h.removed("letter_box") or (p.id == "main" and h.owns("letter_box", i)):
                w["no_flap"] = True
        if p.id == "main":
            growth.opening(h, i, o)
        o.box = bool(w.get("box")) and q.kind == "window" and h.level >= LIGHT
        if o.box and p.taper != 1.0:
            o.box = False
            w.pop("box")
        out.append(o)
    n = sh.n[i]
    top = max([z for _x, z in crown], default=sh.eaves) if crown else sh.eaves
    for o in out:
        row = [r for r in out if r is not o and r.z0 < o.z1 and r.z1 > o.z0]
        o.left = max(0.0, min([(o.x0 - r.x1) / 2 for r in row if r.x1 <= o.x0 + 1e-6], default=o.x0))
        o.right = max(0.0, min([(r.x0 - o.x1) / 2 for r in row if r.x0 >= o.x1 - 1e-6], default=n - o.x1))
        above = [r.z0 for r in out if r is not o and r.z0 >= o.z1 - .01 and r.x0 < o.x1 and r.x1 > o.x0]
        o.up = max(0.0, min([z - o.z1 for z in above], default=(top if o.q.storey >= 0 else o.z1 + .3) - o.z1))
    if h.b.more.get("opening_set") == 1 and sh.role[i] == "front" and h.use in ("home", "farm", "shop"):
        from .building_pieces import windows
        windows.choose(h, out)
    for o in out:
        if o.q.kind == "door" and h.level >= LIGHT and h.thin < 2:
            _grow(o)
        elif o.q.kind == "balcony" and (o.words.get("balcony") or {}).get("form") == "loggia" and h.level >= LIGHT:
            e = float(o.words["balcony"].get("over", .4))
            a, c = min(e, max(0.0, o.left - .1)), min(e, max(0.0, o.right - .1))
            o.words["leaf_x"] = (round(a, 3), round(a + o.x1 - o.x0, 3))
            o.words["leaf_h"] = round(o.z1 - o.z0, 3)
            o.x0 -= a
            o.x1 += c
            o.left -= a
            o.right -= c
            w = o.words["balcony"]                                       # not as deep as the way to the corner: the next wall has its own
            o.words["balcony"] = {**w, "d": round(min(float(w.get("d", 1.2)), max(.45, min(o.x0, n - o.x1))), 2)}
            g = min(.25, max(0.0, o.up - .15))
            o.z1 += g
            o.up -= g
        r = float(o.words.get("recess", 0.0) or 0.0)
        if r:
            o.words["depth"] = max(float(o.words.get("depth", .1)), r)
    return out


def _grow(o: Hole) -> None:
    w = o.words
    leaf, high = o.x1 - o.x0, o.z1 - o.z0
    s = rise(leaf, high, w.get("head", "flat"))
    if w.get("over") == "fanlight" and s < .25 and high < 2.45:
        g = min(.42, o.up - .28)
        if g > .2:
            w["leaf_h"] = round(high, 3)
            o.z1 += g
            o.up -= g
    word = w.get("beside", "none")
    if word != "none":
        a = c = 0.0
        if word == "lights":
            a, c = min(.36, o.left - .2), min(.36, o.right - .2)
        elif o.left > o.right:
            a = min(.4, o.left - .2)
        else:
            c = min(.4, o.right - .2)
        a, c = (a if a > .2 else 0.0), (c if c > .2 else 0.0)
        if a or c:
            w["leaf_x"] = (round(a, 3), round(a + leaf, 3))
            o.x0 -= a
            o.x1 += c
            o.left -= a
            o.right -= c


def _wall(h: _House, sh, i, holes, gable, crown, gone, gaps) -> None:
    p, b, det = sh.p, h.b, h.det
    slot = f"{p.id}/{i}"
    e0, z0 = sh.eaves, sh.foot
    if h.level == BLOCK:
        z0 = min(z0, p.base) if p.on else 0.0
    polys = [SH.shape_of(sh, i, z0, e0)]
    par = p.roof.parapet
    if p.roof.type == "flat" and par > .05:
        polys = [SH.shape_of(sh, i, z0, e0 + par)]
    if crown:
        polys.append([(0.0, e0), (sh.n[i], e0), *crown])
    elif gable:
        polys += gable
    top = max(z for q in polys for _x, z in q)
    if p.taper != 1.0 and len(polys) > 1:
        polys = polys[:1]
    # what the wall wears, from below to above
    wall, ground, base, gab = (h.look(p, s) for s in ("wall", "ground", "base", "gable"))
    breaks = []
    zb = float(det.get("plinth_h", 0.0)) if not p.on else 0.0
    if zb > .05 and base != wall and sh.role[i] not in ("party", "joint") and h.level >= LIGHT:
        breaks.append(zb)
    else:
        zb = -99.0
    zg = sh.floors[1] if ground != wall and not p.on and len(p.heights) > 1 else -99.0
    if ground != wall and len(p.heights) == 1 and p.id == "main" and not p.on:
        zg = -99.0
    if zg > 0:
        breaks.append(zg)
    ze = e0 if (gab != wall or crown) and (gable or crown) else 1e9
    if ze < 1e9:
        breaks.append(ze)

    def looks(z):
        if z < zb:
            return "plinth", ("base", "{base}")
        if z < zg:
            return "wall", ("ground", "{ground}")
        if z > ze:
            return "gable", ("gable", "{gable}")
        return "wall", ("wall", "{wall}")
    if "levels" in sh.layout or "cladding" in sh.layout:
        looks = SP.finishes(sh, i, breaks, looks)
        breaks = sorted(set(breaks))
    grid = h.thin >= 3
    cut, zones = [(a, c, -99.0, z if z >= top - 1e-6 else z) for a, c, z in gone], []
    flat = h.level == BLOCK or grid
    for o in holes:
        # A close bay has real glass. Leave the wall behind opaque, distant bays.
        if not flat and (not o.box or h.close_opening(o)):
            cut.append((o.x0, o.x1, o.z0, o.z1))
    if not flat and h.thin == 0:
        for o in holes:
            if o.box or o.words.get("ledge", "none") == "none" or o.q.kind != "window":
                continue
            a, c = o.x0 - .08, o.x1 + .08
            if a < .02 or c > sh.n[i] - .02:
                continue
            low = max([o.z0 - 1.2, z0 + .02, *(r.z1 for r in holes if r is not o and r.x0 < c and r.x1 > a and r.z1 <= o.z0 + 1e-6),
                       *(z for _a, _c, z in gone if _a < c and _c > a)])
            if o.q.storey < 0:
                low = max(low, e0 + .01)
            if o.z0 - low < .15 or any(r is not o and r.x0 < c and r.x1 > a and r.z0 < o.z0 and r.z1 > low + 1e-6 for r in holes) \
                    or any(q[0] < c and q[1] > a and q[2] < o.z0 and q[3] > low for q in zones):
                continue
            zones.append((a, c, low, o.z0, o.z0))
        if p.taper != 1.0 or crown:
            zones = [z for z in zones if z[3] <= e0]
        if p.taper != 1.0:
            zones = []
    SH.raise_wall(sh, i, polys, cut, zones, looks, breaks, top)
    if flat:
        _flat_openings(h, sh, i, holes, grid)
        return
    timber = [("wall", wall)] + ([("ground", ground)] if zg > 0 else []) + ([("gable", gab)] if ze < 1e9 else [])
    for o in holes:
        if o.fitted:
            continue
        start = len(h.packs)
        _opening(h, sh, i, o, holes, looks((o.z0 + o.z1) / 2), top)
        if h.close_opening(o):
            h.costs["opening", o.slot] = sum(pack.triangles() for pack in h.packs[start:])
    ED.dress(sh, i, gaps, top)
    if any(w.startswith("half_timber") for _s, w in timber) and h.level >= LIGHT and p.body == "walls" and p.taper == 1.0 and h.thin < 2 and sh.role[i] not in ("party", "joint"):
        beam = ("beam", "{beam}")
        for k, (za, hh) in enumerate(zip(sh.floors, p.heights)):
            zb1 = za + hh + (p.knee if k == len(p.heights) - 1 else 0.0)
            if looks(min(zb1, max(za, zb if zb > 0 else za)) + .3)[1][0] in {s for s, w in timber if w.startswith("half_timber")}:
                ED.timbering(sh, i, max(za, zb) if zb > 0 and k == 0 else za, zb1, None, gaps, sh.blocked[i], beam)
        if gable and not crown and gab.startswith("half_timber"):
            _gable_beams(sh, i, gable, beam, sh.blocked[i])


def _gable_beams(sh, i, polys, look, blocked) -> None:
    """Posts and collars in a half-timbered gable, cut off under the roof."""
    sh.tag("timber", f"{sh.p.id}/{i}")
    e, w = .018, .08
    top = max(z for q in polys for _x, z in q)
    n = sh.n[i]

    def piece(x0, x1, z0, z1):
        """A beam from one end to the other, broken where a window is."""
        lie = x1 - x0 > z1 - z0
        gaps = [(g[0], g[1]) if lie else (g[2], g[3]) for g in blocked if (g[2] < z1 and g[3] > z0 if lie else g[0] < x1 and g[1] > x0)]
        for a, c in SH.free(*((x0, x1) if lie else (z0, z1)), gaps):
            box = (a, c, z0, z1) if lie else (x0, x1, a, c)
            for poly in polys:
                q = poly
                for axis, v, low in ((0, box[0], False), (0, box[1], True), (1, box[2], False), (1, box[3], True)):
                    q = SH.clip(q, axis, v, low) if q else q
                if not q or S.area(q) < .012:
                    continue
                sh.m.face([sh.on(i, x, -e, z) for x, z in q], look, [(x, z) if lie else (z, x) for x, z in q])
                for m, r in zip(q, q[1:] + q[:1]):
                    sh.m.face([sh.on(i, m[0], 0, m[1]), sh.on(i, r[0], 0, r[1]), sh.on(i, r[0], -e, r[1]), sh.on(i, m[0], -e, m[1])], look)
    at = [sh.eaves + .02]
    while at[-1] + 1.45 < top - .5:
        at.append(at[-1] + 1.45)
    for z in at:
        piece(0.0, n, z, z + .16)
    k = max(2, round(n / .9))
    for z, u in zip(at, at[1:] + [top]):
        for j in range(1, k):
            piece(n * j / k - w, n * j / k + w, z + .16, u)


# ----------------------------------------------------------------------------------------------------------------------
# openings
# ----------------------------------------------------------------------------------------------------------------------

def _flat_openings(h: _House, sh, i, holes, grid) -> None:
    """Far away: a pane on the wall for each window, or – on a big front – one sheet per storey with its windows drawn on it."""
    m, p = sh.m, sh.p
    y = -.015
    if grid and (len(holes) > 3 or h.thin >= 4) and p.taper == 1.0:
        rows: dict = {}
        for o in holes:
            rows.setdefault(o.q.storey, []).append(o)
        if h.thin >= 4 and len(rows) > 1:                                       # every storey alike: one sheet for all
            alike = [r for s, r in sorted(rows.items()) if s > 0]
            if alike:
                step = p.heights[-1]
                a = alike[0]
                _sheet(h, sh, i, a, step, len(alike), y)
                rows = {s: r for s, r in rows.items() if s <= 0}
        for s, row in sorted(rows.items()):
            _sheet(h, sh, i, row, 0.0, 1, y)
        return
    for o in holes:
        use = "shop" if o.q.kind == "shop" else "office" if h.use == "work" else h.use
        box = o.words.get("box")
        if box and h.thin <= 2 and p.taper == 1.0:
            sh.tag("box", o.slot)
            low = 0.0 if o.q.storey == 0 else o.z0 - .3
            high = next((r.z0 - .3 for r in holes if box.get("roof") == "goes on" and r.words.get("box") and r.q.storey == o.q.storey + 1
                         and abs(r.x0 + r.x1 - o.x0 - o.x1) < .3), o.z1 + .2)
            high = min([high, *(r.z0-.18 for r in holes if r.z0 > o.z1 and r.words.get("balcony")
                                 and r.x0 < o.x1 and r.x1 > o.x0)])
            _far_bay(h, sh, i, o, box, low, high, use)
            continue
        sh.tag("glass" if o.q.kind not in ("door", "gate", "blind") else "door", o.slot)
        q = [(o.x0, o.z0), (o.x1, o.z0), (o.x1, o.z1), (o.x0, o.z1)]
        w, t = o.x1 - o.x0, o.z1 - o.z0
        look = ("door", "{door}") if o.q.kind in ("door", "gate") else ("dark", "") if o.q.kind in ("open", "louvre", "blind") else ("glass", use)
        if h.thin < 2 and look[0] == "glass":                                      # its frame round it, its shutters beside it
            m.face([_out(sh, i, x, y, z) for x, z in q], ("frame", "{frame}"))
            f = min(.09, w * .12)
            q = [(o.x0 + f, o.z0 + f), (o.x1 - f, o.z0 + f), (o.x1 - f, o.z1 - f), (o.x0 + f, o.z1 - f)]
            if o.words.get("shutters", "none") not in ("none", "roller"):
                sh.tag("shutter", o.slot)
                for a, c, room in ((o.x0 - w / 2, o.x0, o.left), (o.x1, o.x1 + w / 2, o.right)):
                    if room > w * .4:
                        m.face([_out(sh, i, x, y * 1.5, z) for x, z in ((a, o.z0), (c, o.z0), (c, o.z1), (a, o.z1))], ("shutter", "louvres {shutter}"),
                               pane=[(0, 0), (w / 2, 0), (w / 2, t), (0, t)], window=(w / 2, t, 0.0))
                sh.tag("glass", o.slot)
        m.face([_out(sh, i, x, y * 2 if h.thin < 2 else y, z) for x, z in q], look, [(x - o.x0, z - o.z0) for x, z in q], pane=[(x - o.x0, z - o.z0) for x, z in q],
               window=(w, t, h.number(o.slot)))
        b = o.words.get("balcony")
        if b and h.thin <= 2 and b.get("form") not in ("loggia", "gallery") and p.taper == 1.0:
            sh.tag("balcony", o.slot)
            e, d = min(float(b.get("over", .4)), o.left), float(b.get("d", 1.2))
            a, c = o.x0 - e, o.x1 + min(float(b.get("over", .4)), o.right)
            _block(sh, i, a, c, -d, o.z0 - .15, o.z0 + (1.0 if b.get("rail") == "parapet" else 0.0), ("plinth", "concrete grey"))


def _far_bay(h, sh, i, o, box, low, high, use) -> None:
    """A bay window from far away: its own outline, a band of windows round it."""
    m = sh.m
    form = {"cant": "slant", "bow": "round"}.get(box.get("form"), box.get("form", "square"))
    c = [(o.x0 - .02 + x, y) for x, y in PB.plan(form, o.x1 - o.x0 + .04, float(box.get("d", .7)), False, 3)]
    out = PB._out(c, .015)
    total = sum(math.dist(a, b) for a, b in zip(c, c[1:]))
    run = 0.0
    for (a, b), (e, g) in zip(zip(c, c[1:]), zip(out, out[1:])):
        s = math.dist(a, b)
        m.face([sh.on(i, *a, low), sh.on(i, *b, low), sh.on(i, *b, high), sh.on(i, *a, high)], ("wall", "{wall}"), [(run, low), (run + s, low), (run + s, high), (run, high)])
        for look, f, k in ((("frame", "{frame}"), .02, 1.0), (("glass", use), .1, 1.6))[0 if h.thin < 2 else 1:]:
            if s < .3:
                continue
            u = f / s
            p, q = ([e[j] * (1 - t) + g[j] * t + (e[j] - a[j] + g[j] - b[j]) / 2 * (k - 1.0) for j in (0, 1)] for t in (u, 1 - u))
            z0, z1 = o.z0 + f, o.z1 - f
            m.face([sh.on(i, *p, z0), sh.on(i, *q, z0), sh.on(i, *q, z1), sh.on(i, *p, z1)], look, pane=[(run + f, f), (run + s - f, f), (run + s - f, z1 - o.z0), (run + f, z1 - o.z0)],
                   window=(total, o.z1 - o.z0, h.number(o.slot)))
        run += s
    m.face([sh.on(i, x, y, high) for x, y in c[1:] + c[:1]], ("roof", "{flat}"))
    if low > .1:
        m.face([sh.on(i, x, y, low) for x, y in reversed(c[1:] + c[:1])], ("wall", "{wall}"))


def _out(sh, i, x, y, z) -> tuple:
    q, o = SH._flat(sh, i, x, z), sh.out[i]
    return q[0] - o[0] * y, q[1] - o[1] * y, z


def _block(sh, i, x0, x1, y0, z0, z1, look) -> None:
    c = [(x0, 0.0), (x0, y0), (x1, y0), (x1, 0.0)]
    run = 0.0
    for a, b in zip(c, c[1:]):
        s = math.dist(a, b)
        sh.m.face([sh.on(i, *a, z0), sh.on(i, *b, z0), sh.on(i, *b, z1), sh.on(i, *a, z1)], look, [(run, z0), (run + s, z0), (run + s, z1), (run, z1)])
        run += s
    sh.m.face([sh.on(i, x, y, z1) for x, y in c[1:3] + [c[3], c[0]]], ("roof", "{flat}"))
    if z0 > .1:
        sh.m.face([sh.on(i, x, y, z0) for x, y in reversed(c[1:3] + [c[3], c[0]])], look)


def _sheet(h, sh, i, row, step, n, y) -> None:
    """One sheet over a storey's windows (or over ``n`` storeys ``step`` apart). ``fr_pane`` counts bays and storeys, ``fr_window``
    says how much of each is glass."""
    a = row[0]
    bay = (row[1].x0 + row[1].x1 - a.x0 - a.x1) / 2 if len(row) > 1 else a.x1 - a.x0 + .6
    k = round((row[-1].x0 - a.x0) / bay) + 1 if bay > 0 else 1
    w, t = a.x1 - a.x0, a.z1 - a.z0
    c = (a.x0 + a.x1) / 2
    x0, x1 = max(.01, c - bay / 2), min(sh.n[i] - .01, c + bay * (k - .5))
    tall = step if n > 1 else t
    z0, z1 = a.z0, a.z0 + (n - 1) * step + (tall if n > 1 else t)
    if a.q.storey >= 0:
        z1 = min(z1, sh.eaves - .05)
    sh.tag("grid", f"{sh.p.id}/{i}")
    q = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    use = {"work": "office", "shop": "shop"}.get(h.use, "home")
    pane = [((x - c + bay / 2) / bay, (z - z0) / tall) for x, z in q]
    sh.m.face([_out(sh, i, x, y, z) for x, z in q], ("grid", use), [(x, z) for x, z in q], pane=pane, window=(min(.98, w / bay), min(1.0, t / tall), h.number(a.slot)))


def _opening(h: _House, sh, i, o: Hole, all_: list, here, top) -> None:
    p, q, w = sh.p, o.q, o.words
    if sh.b.style == "round_store" and q.letter == "X" and sh.layout.get("angles"):
        from .building_pieces.g4_silo import hatch
        hatch(sh, i, o)
        return
    level = h.level
    if h.close and not h.close_opening(o) or level == FULL and o.z0 > h.near:
        level -= 1
    ground = p.base < .01 + max(0.0, p.base) and not p.on and q.storey == 0
    words = {k: v for k, v in w.items() if k not in ("kind", "w", "h", "sill", "share", "else", "beside", "recess", "shutters")}
    floor = 0.0
    if q.kind in ("door", "shop", "gate"):
        floor = max(0.0, o.z0) if ground and not w.get("landing") else 0.0
    if words.get("approach"):
        floor = 0.0
    left, right, up = o.left, o.right, o.up
    if q.storey >= 0 and q.storey == len(p.heights) - 1 or q.storey == 0 and len(p.heights) == 1:
        up = max(0.0, up - (.12 if h.det.get("eaves") in ("box_gutter", "cornice", "brackets") else .02))
    b = words.get("balcony")
    if q.kind == "open":                                                    # not as deep as the way to the corner: the next wall has its own
        words["deep"] = round(max(.2, min(1.1, o.x0, sh.n[i] - o.x1)), 1)
    if b and q.kind == "balcony":
        if b.get("form") == "gallery":
            words["no_balcony"] = 1
        if b.get("form") == "posts":
            below = [r for r in all_ if r.q.storey == q.storey - 1 and r.words.get("balcony") and r.x0 < o.x1 and r.x1 > o.x0]
            words["down"] = round(o.z0 - (below[0].z0 if below else 0.0), 2)
        if q.storey == 0 and ground and o.z0 < .7:
            words["no_balcony"] = 1
    if h.thin >= 1:
        for k in ("lintel", "ledge", "rail", "surround")[:3 if h.thin < 2 else 4]:
            words[k] = "none"
        words["leaves"] = 1
        words.pop("top", None)
        if words.get("over") not in ("canopy", "porch", "awning"):
            words["over"] = "none"
        if b:
            words["balcony"] = {**b, "rail": b["rail"] if b.get("rail") in ("parapet", "glass") else "sheet"}
    if q.kind == "door" and (sh.role[i] == "back" or q.letter == "X"):
        words["back"] = 1
    looks = {"wall": here[1][0]} if here[1][0] not in ("wall", "base") else {}
    ww, hh = o.x1 - o.x0, o.z1 - o.z0
    if o.box:
        _bay(h, sh, i, o, all_, words, left, right, up, level, looks, top)
        return
    things = [t.what for t in h.things.get(o.slot, ())]
    if "awning" in things and words.get("over", "none") == "none" and h.thin <= 2:
        words["over"], words["over_d"] = "awning", .9
    if level == CLOSE and hasattr(LI, "at_opening"):
        LI.at_opening(h, sh, i, o, words, ground)
    # The address selects terrace furniture. It never changes the shared mesh.
    words.pop("frontage", None)
    W, H = max(GRID, round(ww / GRID) * GRID), max(GRID, round(hh / GRID) * GRID)
    scale = (ww / W, 1.0, hh / H)
    for k in ("leaf_x",):
        if k in words:
            words[k] = [round(v / scale[0], 3) for v in words[k]]
    if "leaf_h" in words:
        words["leaf_h"] = round(words["leaf_h"] / scale[2], 3)
    room = (_down(left, .6), _down(right, .6))
    key, piece = opening(q.kind, round(W, 2), round(H, 2), level, words, room, _down(floor + GRID * .99, 2.0), h.use, _down(up, 1.4),
                         **h.variant(sh.p, o.slot, level))
    h.put(sh, i, key, piece, o.x0, o.z0, o.slot, looks=looks, scale=scale, top=top)
    head = words.get("head", "flat")
    if rise(W, H, head) > 1e-6:                                              # the wall between the arch and the straight hole
        sh.tag(here[0], o.slot)
        arc = outline(W, H, head, 0.0, None, ARC[level])
        SH.spandrels(sh, i, o.x0, o.z0, [(x * scale[0], z * scale[2]) for x, z in arc], here[1], top)
    _shutters(h, sh, i, o, W, H, scale, head, level, things)
    if q.kind == "balcony" and b and b.get("form") == "gallery" and h.thin < 3:
        row = [r for r in all_ if r.q.storey == q.storey and (r.words.get("balcony") or {}).get("form") == "gallery"]
        if row and row[0] is o:
            a, c = max(.05, o.x0 - .7), min(sh.n[i] - .05, row[-1].x1 + .7)
            h.one(sh, i, "gallery", round(c - a, 2), float(b.get("d", 1.3)), b.get("rail", "bars") if h.thin < 1 or b.get("rail") in ("parapet", "glass") else "sheet", 1.05, x=a, z=o.z0, slot=f"{p.id}/{i}/{q.storey}", level=level)
    _window_things(h, sh, i, o, things, all_, level)


def _shutters(h, sh, i, o, W, H, scale, head, level, things) -> None:
    word = o.words.get("shutters", "none")
    if word == "none" or o.q.kind not in ("window", "balcony") or h.thin > 2:
        return
    x = h.number(o.slot + "/shutter")
    if word == "roller":
        down = 0.0 if x < .7 else (x - .7) * 3.2
        guide = (True,) if level == CLOSE and o.words.get("guided") else ()
        h.one(sh, i, "shutters/roller", W, H, round(down, 1), *guide, x=o.x0, z=o.z0, y=max(.0, float(o.words.get("depth", .1)) - .1), slot=o.slot, scale=scale, level=level)
        return
    lw = round(W / 2 - .005, 3)
    s = rise(W, H, head)
    high = round((H - s * .4) if s else H - .01, 2)
    shut = "shutters closed" in things
    half = shut and x < .3
    out = -.012
    if o.words.get("surround", "none") != "none":
        out = -.052 if o.words["surround"] == "moulded" else -.030
    ledge = .012
    for side in (1, -1):                                                       # its hinge on the left, on the right
        room = o.left if side > 0 else o.right
        closed = shut and not (half and side < 0)
        if closed:
            x0 = o.x0 + .004 if side > 0 else o.x1 - lw * scale[0] - .004
            mount = (None,) if level >= FULL else ()
            h.one(sh, i, f"shutters/{word}", lw, high, side, *mount, x=x0, z=o.z0 + ledge, y=.045 if float(o.words.get("depth", .1)) > .06 else -.004, slot=o.slot, scale=scale, level=level)
            continue
        if room < lw * scale[0] * .8:
            continue
        ajar = h.number(o.slot + f"/ajar{side}")
        if level >= FULL:
            ajar = min(11, int(12*ajar)) / 11
        a = math.radians(2 + 9 * ajar ** 3 * 2)
        ww = lw * scale[0]
        # Wall setback at the hinge and rise per metre along the open leaf.
        # A pin embeds in the masonry. Allow for half a grid step of stretch
        # across the pair without keying a different pin to every exact width.
        mount = (((.006-out) / math.cos(a), math.tan(a)),) if level >= FULL else ()
        if side > 0:                                                          # laid back to the left: its hinges at its right edge
            x0, y0 = o.x0 - .006 - ww * math.cos(a), out - ww * math.sin(a)
            h.one(sh, i, f"shutters/{word}", lw, high, -1, *mount, x=x0, z=o.z0 + ledge, y=y0, slot=o.slot, scale=scale, turn=a, level=level)
        else:
            h.one(sh, i, f"shutters/{word}", lw, high, 1, *mount, x=o.x1 + .006, z=o.z0 + ledge, y=out, slot=o.slot, scale=scale, turn=-a, level=level)


def _bay(h, sh, i, o, all_, words, left, right, up, level, looks, top) -> None:
    """A bay window: down to the ground, up to the one above it when its roof "goes on"."""
    q = o.q
    above = [r for r in all_ if r.box and r.q.storey == q.storey + 1 and abs(r.x0 + r.x1 - o.x0 - o.x1) < .3]
    below = [r for r in all_ if r.box and r.q.storey == q.storey - 1 and abs(r.x0 + r.x1 - o.x0 - o.x1) < .3 and r.words["box"].get("roof") == "goes on"]
    w = {k: v for k, v in words.items() if k not in ("head", "surround", "lintel", "rail", "frontage")}
    w["box"] = dict(o.words["box"])
    if w["box"].get("roof") == "goes on":
        if above:
            w["to"] = round(above[0].z0 - o.z0 - .07, 3)
        else:
            w["box"]["roof"] = "flat"
    if q.storey == 0 and not sh.p.on:
        w["from"], w["ground_storey"] = -round(o.z0 + .25, 3), 1
    elif below:
        w["from"] = 0.0
    else:
        w["from"], w["hangs"] = -round(min(.55, max(.1, o.z0 - (sh.floors[q.storey] if q.storey >= 0 else 0) - .1)), 3), 1
    w.pop("balcony", None)
    key, piece = opening("window", round(o.x1 - o.x0, 3), round(o.z1 - o.z0, 3), level, w, (_down(left, .6), _down(right, .6)), 0.0, h.use, _down(up, 1.4),
                         **h.variant(sh.p, o.slot, level))
    h.put(sh, i, key, piece, o.x0, o.z0, o.slot, looks=looks, top=top)


# ----------------------------------------------------------------------------------------------------------------------
# what people add; columns
# ----------------------------------------------------------------------------------------------------------------------

def _window_things(h, sh, i, o, things, all_, level) -> None:
    if not things or h.thin > 2:
        return
    slot, n = o.slot, h.number(o.slot + "/kind")
    which = int(n * 8)
    w, t = round(o.x1 - o.x0, 2), round(o.z1 - o.z0, 2)
    b = o.words.get("balcony") or {}
    lane = {}
    if o.q.kind == "balcony" and b:
        e = float(b.get("over", .4))
        a, c = o.x0 - min(e, max(0.0, o.left - .04)), o.x1 + min(e, max(0.0, o.right - .04))
        lane = {"x": a, "w": round(c - a, 2), "d": float(b.get("d", 1.2))}
        if b.get("form") == "loggia":                                          # inside the wall: everything stands that much further in
            lane = {"x": o.x0 + .04, "w": round(o.x1 - o.x0 - .08, 2), "d": float(b.get("d", 1.2)) - .1, "y": float(b.get("d", 1.2)) - .02}
    for what in things:
        if what == "flower box" and o.words.get("rail", "none") == "none":
            h.one(sh, i, "life/flower box", w, which % 2, x=o.x0, z=o.z0 + .1, slot=slot, level=level)
        elif what == "aircon":
            low = o.z0 - .85 if o.q.storey > 0 else max(o.z0 - .85, .32)
            if i == sh.front and any(r["kind"] in SP.layout.DECKS and r["storey"] == o.q.storey
                                     and r["first"] <= o.q.bay <= r["last"] for r in sh.runs):
                low = max(low, sh.floors[o.q.storey] + .1)
            if low > o.z0 - .58:
                continue
            under = [r for r in sh.blocked[i] if r[0] < o.x0 + .95 and r[1] > o.x0 and r[2] < o.z0 - .3 and r[3] > low - .3]
            if not under:
                h.one(sh, i, "life/aircon", which % 2, x=o.x0 + .05, z=low, slot=slot, level=level)
        elif what == "boarded":
            h.one(sh, i, "life/boarded", w, t, x=o.x0, z=o.z0, y=-.002, slot=slot, level=level)
        elif what == "broken pane" and o.words.get("head", "flat") == "flat":
            h.one(sh, i, "life/broken pane", w, t, which % 2, x=o.x0, z=o.z0, y=float(o.words.get("depth", .1)) - .003, slot=slot, level=level)
        elif what in ("washing", "plants", "chairs") and lane and (o.z0 > 1.5 or what != "washing"):
            if lane["w"] > .7 and not (o.q.storey == 0 and o.z0 < .7):
                h.one(sh, i, f"life/{what}", lane["w"], lane["d"], which, x=lane["x"], z=o.z0, y=lane.get("y", 0.0), slot=slot, level=level)
        elif what == "dish" and lane and o.q.storey > 0:
            h.one(sh, i, "life/dish", which % 2, x=lane["x"] + .08, z=o.z0 + 1.0, y=lane.get("y", 0.0) - lane["d"] + .05, slot=slot, level=level)
        elif what == "sign" and o.up > .62 and o.words.get("over", "none") in ("none", "fanlight", "awning"):
            z = o.z1 + (.24 if o.words.get("over") == "awning" else .12) + (float(o.words.get("surround_w", .12)) if o.words.get("surround", "none") != "none" else 0.0)
            if z + .45 < o.z1 + o.up:
                # A bracket drops 460 mm below the upstairs door. Keep the
                # board and its lamps in the space left above the awning.
                high = min([r.z0 - .48 for r in all_ if r.z0 > o.z1 and r.x0 < o.x1 and r.x1 > o.x0
                            and (r.words.get("balcony") or {}).get("form") == "brackets"], default=o.z1 + o.up)
                if high - z > .15:
                    scale = (1., 1., min(1., (high - z) / .56))
                    h.one(sh, i, "life/sign", w, which, x=o.x0, y=-.024 if h.look(sh.p, "wall").startswith("half_timber") else 0.,
                          z=z, slot=slot, level=level, scale=scale)


def _things(h: _House, sh, c, holes) -> None:
    if h.level < LIGHT:
        return
    p = sh.p
    for t in h.things.get(p.id, ()):
        if p.roof.type == "flat":
            LI.on_flat(sh, c, t)
        else:
            LI.on_slope(sh, c, t)
    for i in range(len(sh.edges)):
        for t in h.things.get(f"{p.id}/{i}", ()):
            LI.on_front(sh, i, t, [(o.x0, o.x1, o.z0, o.z1) for o in holes[i]])


def _posts(sh) -> None:
    """The columns of a canopy, at its corners and between them."""
    p = sh.p
    sh.tag("post", p.id)
    at = []
    for i, e in enumerate(sh.edges):
        n = max(1, math.ceil(sh.n[i] / 6.0))
        for k in range(n):
            x = max(.5, min(sh.n[i] - .5, sh.n[i] * k / n)) if sh.n[i] > 1.2 else sh.n[i] / 2
            y = .5 if sh.n[i] > 1.2 else .1
            if sh.role[i] == "joint":
                continue
            q = sh.on(i, x, y, 0)
            if S.inside_shape(q[:2], p.outline, p.yards) and all(math.dist(q[:2], r) > 1.4 for r in at):
                at.append(q[:2])
    if not at:
        at = [S.centre(p.outline)]
    r = .11 if sh.eaves < 4.5 else .16
    low = p.base - (.2 if not p.on else 0.0)
    for x, y in at:
        sh.m.lathe([(r, low), (r, sh.eaves)], ("frame", "steel white"), (x, y), 16 if sh.full else 6 if sh.near else 4, caps=(False, False))
        if sh.full:
            sh.m.lathe([(r + .12, low), (r + .12, p.base + .04), (r, p.base + .04)], ("plinth", "concrete grey"), (x, y), 16, smooth=False, caps=(False, False))


__all__ = ("BLOCK", "LIGHT", "FULL", "CLOSE", "LEVELS", "MOST", "SHARED_MOST", "WINDOW", "draw", "Drawn", "Put", "WHAT", "WHATS", "STEP", "Mesh")
