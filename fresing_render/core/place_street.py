"""Street pieces for a real_place.Place (1020b). Pure planning in local metres. See tasks/1020/STREET-API.md."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

import numpy as np

from . import area_pieces, real_shapes, roads, water

RULES = json.loads(Path(__file__).with_name("place_street_rules.json").read_text(encoding="utf-8"))


def _box(x, y, angle, length, width):
    c, s = math.cos(angle), math.sin(angle)
    return [(x + a*c - b*s, y + a*s + b*c) for a, b in (
        (-length/2, -width/2), (length/2, -width/2), (length/2, width/2), (-length/2, width/2))]


def _bounds(poly):
    xs, ys = zip(*poly)
    return min(xs), min(ys), max(xs), max(ys)


def _apart(a, b):
    """Separating axes. Concave obstacles are safe too (conservative inside a recess)."""
    for p in (a, b):
        for (x, y), (u, v) in zip(p, p[1:] + p[:1]):
            dx, dy = u-x, v-y
            aa = [dx*j - dy*i for i, j in a]
            bb = [dx*j - dy*i for i, j in b]
            if min(aa) > max(bb) or min(bb) > max(aa):
                return True
    return False


class _Grid:
    """Short road sections, access strips and occupied footprints. Inspect only nearby ones."""
    def __init__(self, rect):
        self.rect = rect
        self.cells = {}

    def keys(self, bounds):
        a, b, c, d = self.rect
        x, y, u, v = bounds
        for i in range(math.floor(max(a, x)/10), math.floor(min(c, u)/10)+1):
            for j in range(math.floor(max(b, y)/10), math.floor(min(d, v)/10)+1):
                yield i, j

    def add(self, poly, why):
        poly = list(map(tuple, poly))
        if not poly or not all(math.isfinite(x) and math.isfinite(y) for x, y in poly):
            return
        bounds = _bounds(poly)
        for key in self.keys(bounds):
            self.cells.setdefault(key, []).append((bounds, poly, why))

    def strip(self, points, width, why):
        for (x, y), (u, v) in zip(points, points[1:]):
            length = math.hypot(u-x, v-y)
            # Split long diagonals so a single country road does not occupy a whole town's index.
            n = max(1, min(2000, math.ceil(length/15)))
            for i in range(n):
                f = (i + 0.5)/n
                self.add(_box(x+(u-x)*f, y+(v-y)*f, math.atan2(v-y, u-x), length/n+width, width), why)

    def hit(self, poly, own=None):
        x, y, u, v = bounds = _bounds(poly)
        a, b, c, d = self.rect
        if x < a or y < b or u > c or v > d:
            return "outside"
        for key in self.keys(bounds):
            for (l, h, r, k), other, why in self.cells.get(key, ()):
                if why == own or x > r or y > k or u < l or v < h:
                    continue
                if not _apart(poly, other):
                    return why
        return ""


def _crossings(grid, pl, by_id):
    for cross in pl.crossings:
        x, y = cross.at
        main = by_id.get(cross.through)
        if not main:
            continue
        line = main.line()
        j = int(np.argmin((line.xy[:, 0]-x)**2 + (line.xy[:, 1]-y)**2))
        tx, ty = line.t[j]
        # Both views from a waiting driver's eye to traffic on the through road.
        reach = 35 if main.width >= 7 else 24
        grid.add(_box(x, y, math.atan2(ty, tx), 12, 2*main.edge+1), "crossing")
        for rid, end, (dx, dy) in cross.arms:
            if end < 0:
                continue
            back = main.edge + 4
            for sign in (-1, 1):
                grid.add([(x, y), (x+dx*back, y+dy*back), (x+sign*tx*reach, y+sign*ty*reach)], "sight triangle")


def _houses(grid, ws, nearest):
    walls = {w.id: w for w in ws.walls}
    for room in ws.rooms:
        grid.add([ws.nodes[n] for n in room.nodes], "house")
    doors = set()
    for door in ws.openings:
        if door.kind == "window":
            continue
        wall = walls[door.wall]
        a, b = ws.nodes[wall.a], ws.nodes[wall.b]
        doors.update([wall.a, wall.b])
        f = door.at/max(math.dist(a, b), 1e-6)
        p = (a[0]+f*(b[0]-a[0]), a[1]+f*(b[1]-a[1]))
        street = nearest(p, 40)
        if street:
            grid.strip([p, street[1]], max(1.6, door.width+0.6), "doorway")
    # 0863a houses have no openings. Keep a way from the front of each to the street.
    for room in ws.rooms:
        if room.nodes and doors.isdisjoint(room.nodes):
            xy = [ws.nodes[n] for n in room.nodes]
            p = tuple(sum(axis)/len(xy) for axis in zip(*xy))
            street = nearest(p, 38)
            if street:
                grid.strip([p, street[1]], 2, "front path")


def _swept(grid, routes):
    for route in routes:
        for leg in route.legs:
            left = leg.line(np.fmax(leg.left, leg.wheel_left))
            right = leg.line(np.fmin(leg.right, leg.wheel_right))
            prev = None
            for a, b in zip(left.tolist(), right.tolist()):
                if not all(map(math.isfinite, a+b)):
                    prev = None
                    continue
                if prev:
                    grid.add([*prev, b, a], "swept way")
                else:
                    grid.strip([a, b], 0.25, "swept way")
                prev = a, b


class _Plan:
    def __init__(self, pl, seed, amount, swept, keep_clear, edits):
        self.t, self.seed = pl.terrain, seed
        self.factor = RULES["density"][amount.lower()]
        self.pieces, self.left = [], []
        self.edits = edits
        self.grid = g = _Grid(self.t.rect)
        self.roads = {r.id: r for r in sorted(roads.roads(self.t), key=lambda r: r.id)}
        self.lines = {}
        for r in self.roads.values():
            xy = r.line().xy
            p = xy[real_shapes.simplify(xy, 0.035)].tolist()
            g.strip(p, 2*r.half+0.1, ("road", r.id))
            for a, b in zip(p, p[1:]):
                for k in g.keys(_bounds([a, b])):
                    self.lines.setdefault(k, []).append((r.id, a, b))
        _crossings(g, pl, self.roads)
        _houses(g, pl.workshop, self.nearest)
        _swept(g, swept)
        for poly in keep_clear:
            g.add(poly, "reserved")
        raw = getattr(pl, "raw", None)
        for p, width, rail in getattr(raw, "strips", ()):
            g.strip(p, width+0.4, "rail" if rail else "drive or path")
        for p, half in getattr(raw, "rails", ()):
            g.strip(p, 2*half, "rail")
        for st in self.t.stamps:
            if isinstance(st, area_pieces.Surface):
                g.add(st.outline, "yard")
                # Include the approach to each lowered length of kerb.
                for at, wide in st.gaps:
                    line = list(st.outline) + [st.outline[0]]
                    for a, b in zip(line, line[1:]):
                        length = math.dist(a, b)
                        if at <= length and length:
                            p = tuple(i+(j-i)*at/length for i, j in zip(a, b))
                            self.access(p, wide, "lowered kerb")
                            break
                        at -= length
        self.wet = np.zeros(self.t.shape, bool) if pl.sea is None else self.t.h <= pl.sea
        for body in water.sync(self.t).bodies:
            self.wet[body.win] |= body.wet
        for key, piece in sorted(edits.items()):
            if piece is not None:
                self.pieces.append(dict(piece, id=key))
                x, y, _ = piece["place"]
                g.add(_box(x, y, piece["turn"], *piece["size"][:2]), "edited piece")

    def nearest(self, p, reach=14):
        x, y = p
        best, found = reach**2, None
        for key in self.grid.keys((x-reach, y-reach, x+reach, y+reach)):
            for rid, (a, b), (u, v) in self.lines.get(key, ()):
                dx, dy = u-a, v-b
                f = min(1, max(0, ((x-a)*dx+(y-b)*dy)/max(1e-12, dx*dx+dy*dy)))
                q = a+f*dx, b+f*dy
                dist = (q[0]-x)**2+(q[1]-y)**2
                if dist < best:
                    best, found = dist, (self.roads[rid], q)
        return found

    def access(self, p, width, why):
        near = self.nearest(p, 40)
        self.grid.strip([p, near[1] if near else p], width+0.4, why)

    def put(self, key, kind, r, xy, z, angle, size, why, source="guess", **more):
        if key in self.edits:
            return
        x, y = xy
        length, width, height = size
        poly = _box(x, y, angle, length+0.2, width+0.2)
        hit = self.grid.hit(poly, ("road", r.id))
        if not hit:
            ox, oy = self.t.origin
            step = self.t.step
            a, b, c, d = _bounds(poly)
            if self.wet[int((b-oy)/step):math.ceil((d-oy)/step)+1, int((a-ox)/step):math.ceil((c-ox)/step)+1].any():
                hit = "water"
        if hit:
            if source == "sure":
                self.left.append(dict(id=key, why=str(hit)))
            return
        self.grid.add(poly, "street piece")
        self.pieces.append(dict(id=key, kind=kind, road=r.id, place=[float(x), float(y), float(z)],
                                turn=float(angle), size=list(size), why=why, source=source, **more))

    def lamps(self, r, cls, tags):
        row = RULES["classes"][cls]
        if tags.get("lit") in ("no", "disused") or (
                not row.get("lit", r.kind in ("street", "yard")) and tags.get("lit") != "yes"):
            return
        rng = random.Random(f"{self.seed}/{r.id}/lamp")
        side = -1 if row["side"] == "right" else rng.choice((-1, 1))
        pitch = row["lamp"]
        stations = np.arange(pitch*rng.uniform(0.35, 0.65), r.line().length-2, pitch)
        xy, tg, _ = r.line().at(stations)
        offset = r.half + (0.45 if r.kerb_h else r.shoulder+0.4)
        heights = r.section(stations, offset)
        for i, ((x, y), (tx, ty), z) in enumerate(zip(xy, tg, heights)):
            if row["side"] == "alternate":
                side *= -1
            for hand in (-1, 1) if row["side"] == "both" else (side,):
                p = x-hand*ty*offset, y+hand*tx*offset
                self.put(f"{r.id}/lamp/{hand}/{i}", "lamp", r, p, z if offset <= r.outer else self.t.height(*p),
                         math.atan2(-hand*tx, hand*ty), [0.2, 0.2, row["height"]], f"{cls}, {pitch} m")


def build(pl, *, seed=0, amount="usual", swept=(), keep_clear=(), edits=None):
    """A fresh editable plan. Neither the Place nor the caller's edits are changed."""
    with pl.terrain.still():
        plan = _Plan(pl, seed, amount, swept, keep_clear, edits or {})
        for r in plan.roads.values():
            plan.lamps(r, RULES["fallback"].get(r.kind, r.kind), {})
    return dict(pieces=plan.pieces, left=plan.left)
