"""Look over a made place, without changing it (1020a, tasks/1020/CHECK-API.md).

Work in local metres. Keep the maker's shapes, never expand a house, plant or
machine into triangles. The small spatial index is only for finding candidates.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from copy import copy
from dataclasses import dataclass, field
from hashlib import blake2s

import numpy as np

from . import roads, scatter, water, workshop, workshop_site


@dataclass(frozen=True)
class Piece:
    name: str
    kind: str
    at: tuple = (0., 0., 0.)       # centre at foot, world xyz
    height: float = 1.
    radius: float = .12           # solid core, e.g. trunk
    outline: tuple = ()           # world xy, instead of a circle
    line: tuple = ()              # road or wire, world xyz
    width: float = 1.
    turn: float = 0.              # radians from +x, outwards for a door
    model: str = ""
    colour: str = ""
    roof: str = ""
    allow: tuple = ()             # rule ids the style or purpose rules out
    holes: tuple = ()
    frame: object = field(default=None, repr=False, compare=False)  # workshop roof profile


@dataclass(frozen=True)
class Finding:
    code: str
    what: str
    point: tuple
    severity: str
    eye: tuple
    direction: tuple
    piece: str
    mend: str
    other: str = ""


# Limit in metres unless noted, sentence, suggested action.
_RULES = {
    "street": (.15, "Something stands in the carriageway", "Move it clear of the driving lanes."),
    "water": (.15, "The foot stands under water", "Move it onto dry ground."),
    "overlap": (.08, "Two pieces occupy the same space", "Move one piece clear of the other."),
    "floating": (.25, "The foot is above the ground", "Lower it to the ground."),
    "buried": (.25, "The foot is buried", "Raise it to the ground."),
    "door": (1.2, "The approach to the door is blocked", "Clear a landing and a way out."),
    "gate": (3., "The way out of the gate is blocked", "Open a way through to dry, level ground."),
    "dead_end": (.8, "The road ends against a wall", "Shorten the road or provide an entrance."),
    "step": (.12, "There is a step in the road", "Match the heights and smooth the approach."),
    "roof": (.1, "A tree goes through a roof", "Move the tree beyond the roof."),
    "wire": (.1, "A wire passes through a building", "Raise the wire or move its supports."),
    "coplanar": (.001, "Two surfaces lie on top of each other", "Trim one surface or separate the planes."),
}
DEFAULTS = {k: v[0] for k, v in _RULES.items()}


def _key(kind, points):
    # No room number or Blender suffix. Independent of other pieces, winding and first corner.
    shape = sorted((round(x * 1000), round(y * 1000)) for x, y, *_ in points)
    return kind + "/" + blake2s(str(shape).encode(), digest_size=10).hexdigest()


def _buildings(ws):
    if not ws or not ws.walls:
        return
    topo = workshop._Topo(ws)
    for sh in topo.shapes:
        r = sh.r
        if r.roof == "open" or sh.under:
            continue
        poly = tuple(sh.poly)
        x, y = np.mean(poly, axis=0).tolist()
        mats = Counter(topo.walls[w].material for w in topo.loop_walls(sh))
        frame = sh.frame
        yield Piece(_key("building", poly), "building", (x, y, topo.room_level[r.id]), r.eaves,
                    outline=poly, holes=tuple(tuple(h) for h in sh.holes),
                    turn=math.atan2(frame.uy, frame.ux), colour=mats.most_common(1)[0][0],
                    roof=f"{r.roof} {frame.pitch:g} {r.roof_material}", frame=frame)
    if ws.openings:
        for b in workshop_site._buildings(topo):
            for d in b.doors:
                kind = "gate" if d.kind == "gate" else "door"
                yield Piece(_key(kind, [d.centre]), kind, (*d.centre, b.level), width=d.width,
                            turn=math.atan2(d.out[1], d.out[0]))


def _pieces(pl, plants):
    yield from _buildings(pl.workshop)
    for st in pl.terrain.stamps:
        if isinstance(st, roads.Road):
            r = copy(st)   # line() sets a cache
            ln = r.line()
            s = np.linspace(0, ln.length, math.ceil(ln.length) + 1)
            line = np.column_stack((ln.at(s)[0], r.section(s, np.zeros_like(s))))
            yield Piece(_key("road", r.points), "road", line=tuple(map(tuple, line.tolist())),
                        width=r.width, model=r.kind)
        elif isinstance(st, workshop_site.YardStamp):
            x, y = np.mean(st.poly, axis=0).tolist()
            yield Piece(_key("yard", st.poly), "surface", (x, y, st.z(x, y)), outline=st.poly,
                        allow=("coplanar",) if any(st.plane[1:]) else ())
    if plants:
        for ly in plants.layers:
            if ly.kind not in ("broadleaf", "conifer", "bush"):
                continue
            kind = "bush" if ly.kind == "bush" else "tree"
            pts = plants.layer_points(ly.id)
            for x, y, z, h, yaw, v in zip(*(pts[k].tolist() for k in ("x", "y", "z", "tall", "yaw", "var"))):
                yield Piece(f"{ly.id}/{x:.3f}/{y:.3f}", kind, (x, y, z), h * scatter.KINDS[ly.kind].height,
                            turn=yaw, model=f"{ly.kind}/{v}")


def _bounds(p):
    pts = p.outline or p.line
    if pts:
        x, y, *_ = zip(*pts)
        return min(x), min(y), max(x), max(y)
    x, y, _ = p.at
    return x - p.radius, y - p.radius, x + p.radius, y + p.radius


def _cells(box, by):
    a, b, c, d = box
    for i in range(math.floor((a - by) / 12), math.floor((c + by) / 12) + 1):
        for j in range(math.floor((b - by) / 12), math.floor((d + by) / 12) + 1):
            yield i, j


class _Index:
    def __init__(self, items):
        self.items = list(items)
        self.boxes = list(map(_bounds, self.items))
        self.cells = defaultdict(list)
        for i, box in enumerate(self.boxes):
            for cell in _cells(box, 0):
                self.cells[cell].append(i)

    def near(self, box, by=0):
        a, b, c, d = box
        seen = set()
        for cell in _cells(box, by):
            for i in self.cells.get(cell, ()):
                if i not in seen:
                    seen.add(i)
                    x, y, u, v = self.boxes[i]
                    if x <= c + by and y <= d + by and u >= a - by and v >= b - by:
                        yield self.items[i]


def _edges(poly):
    return zip(poly, (*poly[1:], poly[0]))


def _project(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((x - a[0]) * dx + (y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-16)
    u = min(1., max(0., t))
    return t, math.hypot(x - a[0] - u * dx, y - a[1] - u * dy)


def _depth(p, x, y):
    """Signed distance to the nearest boundary, positive inside."""
    if not p.outline:
        return p.radius - math.hypot(x - p.at[0], y - p.at[1])
    inside, d = False, math.inf
    for ring in (p.outline, *p.holes):
        for a, b in _edges(ring):
            if (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]):
                inside = not inside
            d = min(d, _project(x, y, a, b)[1])
    return d if inside else -d


def _top(p, x, y):
    return p.at[2] + (p.frame.under_at(x, y) + p.frame.th if p.frame else p.height)


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _through(a, b, p):
    """Interior witnesses, also for a long wire that cuts only a corner."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    cuts = [0., 1.]
    for ring in (p.outline, *p.holes):
        for (x, y), (u, v) in _edges(ring):
            det = dx * (v - y) - dy * (u - x)
            if abs(det) < 1e-12:
                continue
            s = ((x - a[0]) * dy - (y - a[1]) * dx) / det
            t = ((x - a[0]) * (v - y) - (y - a[1]) * (u - x)) / det
            if 0 <= s <= 1 and 0 < t < 1:
                cuts.append(t)
    cuts.sort()
    for lo, hi in zip(cuts, cuts[1:]):
        q = _mix(a, b, (lo + hi) / 2)
        if _depth(p, *q[:2]) > 1e-6:
            yield q


def _overlap(a, b, margin):
    if not a.outline or not b.outline:
        if a.outline:
            a, b = b, a
        if _depth(b, *a.at[:2]) + a.radius > margin:
            return a.at[:2]
    else:
        for p, q in ((a, b), (b, a)):
            for xy in (p.at[:2], *p.outline):
                if _depth(q, *xy) > margin and _depth(p, *xy) >= -1e-6:
                    return xy
            for u, v in _edges(p.outline):
                for xy in _through(u, v, q):
                    if _depth(q, *xy) > margin:
                        return xy


class _Check:
    def __init__(self, place, pieces, limits):
        self.lim = DEFAULTS | (limits or {})
        for k, v in self.lim.items():
            if k not in DEFAULTS or not math.isfinite(v) or v < 0:
                raise ValueError(f"Unknown world check or invalid limit for {k}")
        self.found = []
        self.reported = set()
        self.t = self.sea = None
        self.wet = []
        items = list(pieces)
        if place is not None:
            pl = getattr(place, "place", place)
            self.t, self.sea = pl.terrain, pl.sea
            items.extend(_pieces(pl, place.scatter))
            # water.sync sets the stamps' private keep-out masks. Work on copies.
            t = copy(self.t)
            t.stamps = [copy(s) for s in t.stamps]
            self.wet = water.sync(t).bodies
        items.sort(key=lambda p: p.name)
        groups = defaultdict(list)
        for p in items:
            groups[p.kind].append(p)
        self.roads = groups["road"]
        self.wires = groups["wire"]
        self.entries = groups["door"] + groups["gate"]
        self.pools = groups["water"]
        self.surfaces = _Index(groups["surface"])
        self.solids = _Index(p for p in items if p.kind not in
                             ("road", "wire", "door", "gate", "water", "surface", "wood"))
        self.blocks = _Index(groups["building"] + groups["wall"])

    def ground(self, x, y):
        return float(self.t.height(x, y)) if self.t else 0.

    def submerged(self, x, y, z):
        above = z + self.lim["water"]
        if self.sea is not None and above < self.sea:
            return "sea"
        for p in self.pools:
            if above < p.at[2] and _depth(p, x, y) > 0:
                return p.name
        if self.wet:
            t = self.t
            j, i = round((y - t.origin[1]) / t.step), round((x - t.origin[0]) / t.step)
            for b in self.wet:
                r, c = b.win
                if r.start <= j < r.stop and c.start <= i < c.stop:
                    k = j - r.start, i - c.start
                    if b.wet[k] and above < b.surface[k]:
                        return b.id
        return ""

    def add(self, code, p, point, other="", eye=None, detail=""):
        key = code, p.name, other
        if key in self.reported or code in p.allow:
            return
        self.reported.add(key)
        point = tuple(map(float, point))
        if eye is None:
            x, y, z = point
            dx, dy = (math.cos(p.turn), math.sin(p.turn)) if code in ("door", "gate") else (.6, -.8)
            u, v = x + 5 * dx, y + 5 * dy
            eye = (u, v, max(self.ground(u, v) + 1.65, z + 1.65))
        d = math.dist(eye, point)
        direction = tuple((b - a) / d for a, b in zip(eye, point))
        _, what, mend = _RULES[code]
        self.found.append(Finding(code, what + detail, point, "wrong", eye, direction, p.name, mend, other))

    def standing(self):
        for p in self.solids.items:
            x, y, z = p.at
            if p.outline and _depth(p, x, y) <= 0:
                continue   # centre outside an L or in a courtyard
            delta = z - self.ground(x, y)
            if delta > self.lim["floating"]:
                self.add("floating", p, p.at)
            if -delta > self.lim["buried"]:
                self.add("buried", p, p.at)
            wet = self.submerged(x, y, z)
            if wet:
                self.add("water", p, p.at, wet)

    def collisions(self):
        for index in (self.solids, self.surfaces):
            for a, box in zip(index.items, index.boxes):
                for b in index.near(box):
                    if b.name <= a.name:
                        continue
                    if index is self.surfaces:
                        if abs(a.at[2] - b.at[2]) <= self.lim["coplanar"] and "coplanar" not in b.allow:
                            xy = _overlap(a, b, .01)
                            if xy:
                                self.add("coplanar", a, (*xy, a.at[2]), b.name)
                        continue
                    if {a.kind, b.kind} == {"tree", "building"}:
                        t, h = (a, b) if a.kind == "tree" else (b, a)
                        x, y, z = t.at
                        top = _top(h, x, y)
                        if _depth(h, x, y) > 0 and z < top < z + t.height - self.lim["roof"]:
                            self.add("roof", t, (x, y, top), h.name)
                        continue
                    margin = self.lim["overlap"]
                    z = max(a.at[2], b.at[2])
                    xy = _overlap(a, b, margin)
                    if xy and z + margin < min(_top(a, *xy), _top(b, *xy)) and "overlap" not in b.allow:
                        self.add("overlap", a, (*xy, z), b.name)
        for wire in self.wires:
            for a, b in zip(wire.line, wire.line[1:]):
                for h in self.blocks.near(_bounds_of_line(a, b)):
                    if h.kind == "building":
                        for x, y, z in _through(a, b, h):
                            if h.at[2] + self.lim["wire"] < z < _top(h, x, y) - self.lim["wire"]:
                                self.add("wire", wire, (x, y, z), h.name)

    def entrances(self):
        for p in self.entries:
            x, y, z = p.at
            reach = self.lim[p.kind]
            dx, dy = math.cos(p.turn), math.sin(p.turn)
            for i in range(1, math.ceil(reach * 5) + 1):
                d = min(reach, i / 5)
                u, v = x + d * dx, y + d * dy
                floor = self.ground(u, v)
                obstacle = self.submerged(u, v, floor)
                if abs(floor - z) > .3 + .2 * d:
                    obstacle = "ground"
                for q in self.solids.near((u, v, u, v), .2):
                    if q.at[2] < z + 2 and _top(q, u, v) > z + .2 and _depth(q, u, v) > -.15:
                        obstacle = q.name
                        break
                if obstacle:
                    self.add(p.kind, p, p.at, obstacle)
                    break

    def streets(self):
        ends = []
        for r in self.roads:
            for a, b in zip(r.line, r.line[1:]):
                length = math.dist(a[:2], b[:2])
                if abs(a[2] - b[2]) > self.lim["step"] + .25 * length:
                    self.add("step", r, _mix(a, b, .5))
                half = r.width / 2 - self.lim["street"]
                if half <= 0:
                    continue
                for p in self.solids.near(_bounds_of_line(a, b), half):
                    if ("street", p.name, r.name) in self.reported:
                        continue
                    for x, y in (p.at[:2], *p.outline):
                        t, d = _project(x, y, a, b)
                        if 0 <= t <= 1 and d < half and abs(p.at[2] - _mix(a, b, t)[2]) < .5:
                            self.add("street", p, (x, y, p.at[2]), r.name)
                            break
            if len(r.line) < 2:
                continue
            for a, b in ((r.line[0], r.line[1]), (r.line[-1], r.line[-2])):
                for q, other in ends:
                    if math.dist(a[:2], q[:2]) < .1 and abs(a[2] - q[2]) > self.lim["step"]:
                        self.add("step", r, a, other.name)
                ends.append((a, r))
                reach = self.lim["dead_end"]
                d = math.dist(a[:2], b[:2])
                if reach and d:
                    x, y, z = _mix(a, b, -reach / d)
                    for h in self.blocks.near(_bounds_of_line(a, (x, y))):
                        if h.at[2] <= a[2] + .2 < _top(h, x, y) and next(_through(a, (x, y, z), h), None):
                            self.add("dead_end", r, a, h.name)


def _bounds_of_line(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


def check(place=None, *, pieces=(), limits=None):
    """Findings for a real_place.Place or place_fit.Ready and any extra Piece records."""
    c = _Check(place, pieces, limits)
    c.standing()
    c.collisions()
    c.entrances()
    c.streets()
    return c.found
