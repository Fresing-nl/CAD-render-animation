"""One part's walls (task 1018c): the frame every edge is drawn in, bands swept round the corners, walls with their holes.

**A wall's frame:** x from its first corner along it, y into the building (proud = less than 0), z above the building's zero.
``Shell.on`` turns it into the building's frame, also for a part that gets thinner (``taper``).
"""

from __future__ import annotations

import math
from dataclasses import replace

from .. import building as B
from .. import building_shape as S
from . import CLOSE, FULL, LIGHT, STEP, WHAT
from .mesh import Mesh

FOOT = 0.3                                       # m: how far a wall goes into the ground


def new_front(b):
    """Select the second set of construction details for a newly numbered house.

    The plot travels with the house through Again. Never infer this choice
    from age, number ranges or reading a file. Old plots keep their drawing.
    """
    return replace(b, plot={**b.plot, "construction": 1})


def constructions(b):
    """Short, independent draws. A shared design owns the courses, a plot its fittings."""
    if b.plot.get("construction") != 1:
        return {}
    number = B.number_of(b)
    design = b.made.get("design", number)

    def choose(key, names, shared=False):
        options = names.split()
        return options[int(B.place_number(design if shared else number, key) * len(options))]

    brick = b.looks.get("wall", "").startswith("brick")
    choices = {
        "wall": choose("wall section", "- - spandrel tiles corbel boards" if brick else
                       "- - channel grid boards spandrel", True),
        "foot": choose("skirt", "- - engineering batter tile", True),
        "courses": choose("beds", "- - rock alternating levelling", True),
        "angle": choose("return", "- - joint paired chamfer", True),
        "string": choose("string", "- - double slot headers", True),
        "head": choose("head", "- - skew soldiers pads spring relief toe", True),
        "sill": choose("stool", "- - tray ears hook", True),
        "guard": choose("guard", "- - paired kick neck flats bars"),
        "support": choose("support", "- - blade cheeks corbels channels", True),
        "boundary": choose("boundary", "- - piers bars pales stagger lap stops chestnut"),
        "leaf": choose("gate section", "- - crown ledged hoops"),
        "step": choose("landing", "- - slab grate wrap"),
    }
    # Keep explicit replacements and the approach to a dated entrance.
    if "plot/fence" in b.edits:
        choices["boundary"] = choices["leaf"] = "-"
    if len(b.parts) > 1:
        # Keep the original bed layout at shared returns between wings.
        choices["courses"] = "-"
    if "growth" in b.more or len(b.parts) != 1 or b.plot.get("front", 0) < 1.35:
        choices["step"] = "-"
    return choices


class Shell:
    def __init__(self, house, p):
        self.house, self.b, self.p, self.level = house, house.b, p, house.level
        self.m = Mesh()
        self.det = house.det
        self.edges = B.wall_edges(p)
        self.walls = list(p.walls) + [B.Wall()] * max(0, len(self.edges) - len(p.walls))
        self.n = [S.length(e) for e in self.edges]
        self.d = [S.direction(e) for e in self.edges]
        self.out = [S.outward(e) for e in self.edges]
        self.role = [w.role for w in self.walls]
        self.prev, self.next, k = [], [], 0
        for r in B.rings(p):
            m = len(r)
            self.prev += [k + (i - 1) % m for i in range(m)]
            self.next += [k + (i + 1) % m for i in range(m)]
            k += m
        self.eaves = B.eaves(p)
        self.floors = B.floors(p)
        self.foot = p.base - (.05 if p.on else p.base + FOOT)
        self.c = S.centre(p.outline)
        self.full = self.level >= FULL
        self.close = self.level >= CLOSE
        if self.close:
            from .stone import wear
            # The drawing owns its word dictionaries. Keep the variants finite
            # so doors and balconies with the same wear can still be instanced.
            for letter, opening in self.b.openings.items():
                if opening.kind in ("door", "balcony"):
                    house.words(letter)["_masonry"] = (wear(self.b), int(house.number("stone/" + letter) * 6))
        self.sections = constructions(self.b) if self.level >= LIGHT else {}
        if self.sections and self.p is self.b.parts[0]:
            large = sum(len(row) for part in self.b.parts for wall in part.walls for row in wall.rows) > 85
            for letter, opening in self.b.openings.items():
                words = house.words(letter)

                def use(key, part):
                    if f"openings/{letter}/{part}" not in self.b.edits and self.sections[key] != "-":
                        words["_" + key] = self.sections[key]

                if opening.kind == "door":
                    use("step", "step")
                if opening.kind == "balcony":
                    from . import balconies
                    use("support", "balcony")
                    if words.get("_support") == "corbels" and any(
                            t.what in ("washing", "dish") for things in house.things.values() for t in things):
                        words.pop("_support")
                    if words.get("_support") in ("channels", "corbels") and not balconies.space_below(
                            house, letter, words["_support"]):
                        words.pop("_support")
                    use("guard", "balcony")
                    if (self.sections["support"] == "-" and words.get("balcony") and
                            f"openings/{letter}/balcony" not in self.b.edits and not opening.words.get("balcony")):
                        balconies.layout(house, letter, words)
                if self.close:
                    if large and opening.kind in ("window", "balcony"):
                        words["_repeated"] = True
                    if words.get("ledge", "none") != "none":
                        use("sill", "ledge")
                    if words.get("lintel", "none") != "none":
                        use("head", "lintel")
        self.near = self.level >= LIGHT
        self.run = []                            # where the wall's pattern starts, so it goes on round the corners
        k = 0
        for r in B.rings(p):
            t = 0.0
            for _ in r:
                self.run.append(t)
                t += self.n[k]
                k += 1

    # ------------------------------------------------------------------------------------------------ the frame
    def tag(self, what: str, slot: str = "") -> None:
        self.m.tag = self.house.slot(slot or self.p.id) * STEP + WHAT[what]

    def corner(self, i, z, end=False) -> tuple:
        q = self.edges[i][1 if end else 0]
        k = B.shrink(self.p, z) if self.p.taper != 1.0 else 1.0
        return (self.c[0] + (q[0] - self.c[0]) * k, self.c[1] + (q[1] - self.c[1]) * k) if k != 1.0 else q

    def on(self, i, x, y, z, end=False) -> tuple:
        """A point of wall i; ``end``: x counts from the wall's end."""
        a, d, o = self.corner(i, z, end), self.d[i], self.out[i]
        return a[0] + d[0] * x - o[0] * y, a[1] + d[1] * x - o[1] * y, z

    def long(self, i, z) -> float:
        return self.n[i] * (B.shrink(self.p, z) if self.p.taper != 1.0 else 1.0)

    def turn(self, i, end) -> float:
        """How sharply the building turns at a wall's end: > 0 = an outer corner."""
        j = self.next[i] if end else self.prev[i]
        a, b = (self.d[i], self.d[j]) if end else (self.d[j], self.d[i])
        return math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])

    def past(self, i, end, e, other) -> float:
        """How far a line ``e`` metres before wall i goes past the wall's start (or end) to meet the next wall's, ``other``
        metres before that. Less than 0 at the start = beyond it."""
        o, j = self.out[i], self.next[i] if end else self.prev[i]
        q, d = self.out[j], self.d[i]
        s = d[0] * q[0] + d[1] * q[1]
        if abs(s) < .08:
            return 0.0
        x = (other - e * (o[0] * q[0] + o[1] * q[1])) / s
        most = 3 * max(abs(e), abs(other)) + .02
        return max(-most, min(most, x))

    # ------------------------------------------------------------------------------------------------ a band
    def sweep(self, i, prof, look, u0=None, u1=None, left=0.0, right=0.0, closed=True, smooth=False, top=99.0, uv0=0.0) -> None:
        """A profile [(metres before the wall, z)], from below to above, along wall i. ``left`` / ``right``: "mitre" = it goes on
        round the corner, or the distance before the next wall at which it ends. ``u0`` / ``u1``: from and to here instead."""
        def x(e, z, end):
            if end:
                return (u1 - self.long(i, z)) if u1 is not None else self.past(i, True, e, e if right == "mitre" else right)
            return u0 if u0 is not None else self.past(i, False, e, e if left == "mitre" else left)
        n = self.n[i]
        if self.close and self.sections and self.m.tag % STEP == WHAT["corner"] and len(prof) == 4:
            style = self.sections["angle"]
            lo, hi = prof[0][1], prof[-1][1]
            e = prof[1][0]
            height = self.eaves - .02 - self.p.base
            row = round((lo - self.p.base) * max(2, round(height / .30)) / max(.3, height))
            if style == "paired" and row % 3 == 2:
                return
            if style == "joint":
                # Both lips project 25 mm from the exposed strip of wall.
                lip = [(0, lo), (.025, lo), (.025, hi - .005), (.022, hi), (0, hi)]
                if u0 is None:
                    self.sweep(i, lip, look, .27, .33)
                    u1 = .24
                else:
                    self.sweep(i, lip, look, n - .33, n - .27)
                    u0 = n - .24
                prof = lip
            if style == "chamfer" and hi > lo + .08:
                prof = [(0, lo), (e * .45, lo), (e, lo + .025), (e, hi - .025), (e * .45, hi), (0, hi)]
        a = [self.on(i, x(e, z, False), -e, z) for e, z in prof]
        b = [self.on(i, x(e, z, True), -e, z, True) for e, z in prof]
        run = uv0
        r = self.run[i]
        for k in range(len(prof) - 1):
            s = math.dist(prof[k], prof[k + 1])
            if s < 1e-6:
                continue
            u = [r + x(prof[k][0], prof[k][1], False), r + n + x(prof[k][0], prof[k][1], True), r + n + x(prof[k + 1][0], prof[k + 1][1], True),
                 r + x(prof[k + 1][0], prof[k + 1][1], False)]
            upright = abs(prof[k][0] - prof[k + 1][0]) < 1e-6
            v = (prof[k][1], prof[k + 1][1]) if upright and look[0] in ("wall", "gable", "ground", "base", "trim") else (run, run + s)
            self.m.face([a[k], b[k], b[k + 1], a[k + 1]], look, [(u[0], v[0]), (u[1], v[0]), (u[2], v[1]), (u[3], v[1])], smooth=smooth, top=top)
            run += s
        if closed and len(prof) > 2:
            if u0 is not None or left != "mitre":
                self.m.face(a, look)
            if u1 is not None or right != "mitre":
                self.m.face(b[::-1], look)

    def strip(self, i, z0, z1, e, look, gaps=(), left="mitre", right="mitre", least=.04, slope=0.0) -> None:
        """A flat band ``e`` metres proud, broken at ``gaps`` [(x0, x1)]."""
        n = self.long(i, z0)
        prof = [(0.0, z0), (e, z0), (e, z1 - slope), (0.0, z1)]
        if self.close and self.m.tag % STEP == WHAT["band"] and z1 - z0 > .04:
            prof = [(0, z0), (e - .004, z0), (e, z0 + .004), (e, z1 - slope - .004),
                    (e - .004, z1 - slope), (0, z1)]
        band = self.sections.get("string") if self.close and self.m.tag % STEP == WHAT["band"] else None
        if band == "slot" and z1 - z0 >= .08:
            mid = (z0 + z1) / 2
            prof[3:3] = [(e, mid - .0175), (e - .020, mid - .0175),
                         (e - .020, mid + .0175), (e, mid + .0175)]
        for a, b in free(0.0, n, gaps):
            if b - a < least:
                continue
            start, end = None if a <= 0 else a, None if b >= n else b
            if band == "double" and z1 - z0 >= .09:
                for low, high in ((z0, z0 + .03), (z1 - min(.07, z1 - z0 - .06), z1)):
                    self.sweep(i, [(0, low), (e, low), (e, high - .006), (0, high)], look,
                               start, end, left, right)
            elif band == "headers":
                count = max(1, round((b - a) / .11))
                pitch = (b - a) / count
                for j in range(count):
                    self.sweep(i, prof, ("sill", "stone #914b38"), a + j * pitch + .004 if j else start,
                               a + (j + 1) * pitch - .004 if j < count - 1 else end, left, right)
            else:
                self.sweep(i, prof, look, start, end, left, right)

    def goes_on(self, i, end) -> object:
        """Whether something swept along wall i turns the corner: "mitre", or 0 at a neighbour's or another part's wall."""
        j = self.next[i] if end else self.prev[i]
        return 0.0 if self.role[j] in ("party", "joint") else "mitre"


def free(a, b, gaps) -> list:
    """What is left of a … b without the gaps."""
    out, at = [], a
    for g0, g1 in sorted(gaps):
        if g1 <= at or g0 >= b:
            continue
        if g0 > at:
            out.append((at, g0))
        at = max(at, g1)
    if b > at:
        out.append((at, b))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# a wall with holes
# ----------------------------------------------------------------------------------------------------------------------

def clip(poly, axis, value, keep_low) -> list:
    """A flat shape cut by a line; keeps the side below (or above) it."""
    out = []
    n = len(poly)
    for k in range(n):
        p, q = poly[k], poly[(k + 1) % n]
        a, b = p[axis] - value, q[axis] - value
        if not keep_low:
            a, b = -a, -b
        if a <= 0:
            out.append(p)
        if (a < 0 < b) or (b < 0 < a):
            t = a / (a - b)
            r = [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]
            r[axis] = value
            out.append(tuple(r))
    clean = [p for k, p in enumerate(out) if math.dist(p, out[k - 1]) > 1e-7]
    return clean if len(clean) > 2 and abs(S.area(clean)) > 1e-7 else []


def cells(poly, holes, breaks=()) -> list:
    """A wall's shape in x and z without its holes [(x0, x1, z0, z1)], in pieces. No piece crosses a height in ``breaks``."""
    lo, hi = min(p[1] for p in poly), max(p[1] for p in poly)
    x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly)
    zs = {lo, hi, *(z for z in breaks if lo < z < hi)}
    for h in holes:
        zs.update(z for z in h[2:4] if lo < z < hi)
    zs = sorted(zs)
    zs = [z for k, z in enumerate(zs) if k == 0 or z - zs[k - 1] > 1e-6]
    right = len(poly) == 4 and all(abs(p[0] - x0) < 1e-9 or abs(p[0] - x1) < 1e-9 for p in poly) and all(abs(p[1] - lo) < 1e-9 or abs(p[1] - hi) < 1e-9 for p in poly)
    out = []
    for za, zb in zip(zs, zs[1:]):
        mid = (za + zb) / 2
        gaps = [(h[0], h[1]) for h in holes if h[2] < mid < h[3]]
        rows = free(x0, x1, gaps)
        band = None if right else clip(clip(poly, 1, zb, True), 1, za, False)
        for a, b in rows:
            if b - a < 1e-6:
                continue
            if right:
                q = [(a, za), (b, za), (b, zb), (a, zb)]
            else:
                q = band
                if q and a > x0:
                    q = clip(q, 0, a, False)
                if q and b < x1:
                    q = clip(q, 0, b, True)
            if q:
                out.append(q)
    return out


def raise_wall(sh: Shell, i, polys, holes, zones, looks, breaks, top) -> None:
    """The faces of one wall. ``looks(z)`` = (what, look) at a height; ``zones`` = the runs under the ledges."""
    m = sh.m
    smooth = sh.p.body == "round" and sh.role[i] != "joint"
    r = sh.run[i]
    tapered = sh.p.taper != 1.0

    # Anchor the entire field once, across the cells split by reveals and sills.
    sill = 0.
    if sh.b.style == "pt_azulejo" and sh.house.look(sh.p, "wall").startswith("wall_tiles "):
        sill = min((o.z0 for o in sh.open[i] if o.kind == "window"), default=sh.p.base)
    group = (sh.p.id, "wall", i)
    detail = sh.close and group not in sh.house.reduced and not tapered and sh.p.body == "walls" and sh.role[i] not in ("party", "joint")
    if detail:
        from . import stone

    # Face the first two floors and return the masonry at street height.
    # Preserve the continuous brick corners, plinth and pavement all round.
    limit = sh.p.base + (7.5 if sh.role[i] == "front" else 3.25)
    limited = detail and sh.sections and sh.eaves - sh.p.base > 8

    def put(q, drip=None):
        z = sum(p[1] for p in q) / len(q)
        what, look = looks(z)
        if detail and (not limited or z < limit) and sh.house.look(sh.p, look[0]).startswith("stone_"):
            look = stone.BED
        sh.tag(what, f"{sh.p.id}/{i}")
        pts = [sh.on(i, x, 0.0, z) for x, z in q] if not tapered else [_flat(sh, i, x, z) for x, z in q]
        m.face(pts, look, [(r + x, z - (sill if look[1] == "{wall}" else 0)) for x, z in q], top=top, smooth=smooth, drip=drip)
    if limited and top > limit:
        breaks = sorted(set([*breaks, limit]))
    all_ = list(holes) + [(a, b, z0, z1) for a, b, z0, z1, _w in zones]
    for poly in polys:
        for q in cells(poly, all_, breaks):
            put(q)
    for a, b, z0, z1, head in zones:
        cut = [z0, *sorted(z for z in breaks if z0 < z < z1), z1]
        for za, zb in zip(cut, cut[1:]):
            q = [(a, za), (b, za), (b, zb), (a, zb)]
            put(q, [((x - a) / (b - a), head - z, 1.0) for x, z in q])
    if detail:
        start = len(m.V) - 2*len(m.N)
        stone.facing(sh, i, polys, holes, looks, breaks)
        sh.house.costs[group] = len(m.V) - 2*len(m.N) - start


def _flat(sh, i, x, z):
    """x measured along the foot's own line: for a wall that leans."""
    a0, a = sh.edges[i][0], sh.corner(i, z)
    d = sh.d[i]
    s = (a[0] - a0[0]) * d[0] + (a[1] - a0[1]) * d[1]
    return sh.on(i, x - s, 0.0, z)


def shape_of(sh: Shell, i, z0, z1) -> list:
    """A wall's own shape (without a gable) in x and z."""
    if sh.p.taper == 1.0:
        return [(0.0, z0), (sh.n[i], z0), (sh.n[i], z1), (0.0, z1)]
    a0, d = sh.edges[i][0], sh.d[i]
    out = []
    for z, end in ((z0, False), (z0, True), (z1, True), (z1, False)):
        q = sh.corner(i, z, end)
        out.append(((q[0] - a0[0]) * d[0] + (q[1] - a0[1]) * d[1], z))
    return out


def spandrels(sh: Shell, i, x0, z0, shape, look, top) -> None:
    """The wall between an arch and the right-angled hole round it."""
    w, h = shape[1][0], max(p[1] for p in shape)
    arc = shape[2:]                                        # from the right spring over the top to the left one
    k = max(range(len(arc)), key=lambda j: arc[j][1])
    r = sh.run[i]
    for corner, pts in (((w, h), arc[:k + 1][::-1]), ((0.0, h), arc[k:][::-1])):
        q = [corner, *pts]
        q = [p for n, p in enumerate(q) if math.dist(p, q[n - 1]) > 1e-6]
        if len(q) > 2:
            f = sh.on if sh.p.taper == 1.0 else None
            sh.m.face([f(i, x0 + x, 0.0, z0 + z) if f else _flat(sh, i, x0 + x, z0 + z) for x, z in q], look, [(r + x0 + x, z0 + z) for x, z in q], top=top)
