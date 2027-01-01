"""Districts behind a real place. Use only the kept map, then the cover.
The texture carries long lines even if there is no triangle left for a house.
"""
from __future__ import annotations

import math
import zlib
from dataclasses import dataclass

import numpy as np

from . import ground_looks, place_far as L, place_far_marks as M, real_houses, real_shapes as P

SPAN = 288.
PORT = {"port", "harbour", "container_terminal", "shipyard"}
WORKS = PORT | {"industrial", "depot", "works", "warehouse", "logistics"}
FIELDS = {"farmland", "meadow", "grass", "orchard", "vineyard"}
SURFACE = {ground_looks.kind_of(key): ground_looks.swatch(key) for key in ground_looks.IDS}
SURFACE.update(ballast=(.12, .105, .093), water=(.012, .023, .027))


def distance(rect, x, y):
    a, b, c, d = rect
    return np.hypot(np.maximum(0, np.maximum(a-x, x-c)), np.maximum(0, np.maximum(b-y, y-d)))


def along(line, step, first=0., limit=3000.):
    """Stations carry over bends."""
    p = np.asarray(line)
    length = np.hypot(*np.diff(p, axis=0).T)
    ends = np.cumsum(length)
    for s in np.arange(first, min(ends[-1], limit), step):
        i = ends.searchsorted(s, side="right")
        u = (p[i+1] - p[i]) / length[i]
        yield p[i+1] + (s - ends[i]) * u, math.atan2(u[1], u[0])


@dataclass(frozen=True)
class Feature:
    id: str
    kind: str
    x: float
    y: float
    angle: float
    confidence: str
    triangles: int
    level: int = 0


class District:
    no_woods = WORKS | {"water", "residential"}

    def __init__(self, source, border):
        self.source, self.rect, self.border = source, border.rect, border
        self.projected = L._project(source)
        self.crossings = L.crossings(source, border, self.projected)
        self.areas, self.paths = [], []
        self.buildings, self.marks = [], []
        self.seed = getattr(getattr(source, "square", None), "key", "invented")
        seen = set()
        # The polygon is more precise than its centre line. When the joint
        # redirects a bank, keep the edited route clear beyond the polygon too.
        banks = {}
        if border.crossings is not None and any(r.source == "banks" for r in self.crossings):
            for th, arrays in self.projected:
                if th.kind == "water" and th.rings:
                    for original in L._water_exits(th, arrays[:len(th.rings)], border, source.map.incomplete):
                        banks[original.id] = (original.line, original.width)
        for r in self.crossings:
            if r.source == "banks" and (border.crossings is None or banks.get(r.id) == (r.line, r.width)):
                continue
            if (r.kind, r.line[::-1]) not in seen:
                self.paths.append(r)
                seen.add((r.kind, r.line))
        # Keep roads wholly behind the square clear too. The joint owns crossings.
        for idx, (th, arrays) in enumerate(self.projected):
            if idx % 256 == 0:
                source._check()
            if not arrays:
                continue
            if th.kind in ("building", "tank", "land", "water"):
                rings = arrays[:len(th.rings)]
                # real_houses gives a footprint within two metres of the edge to neither
                # side unless the far pass also considers this narrow inner strip.
                inset = 2 if th.kind in ("building", "tank") else 0
                x0, y0, x1, y1 = self.rect
                inner = x0+inset, y0+inset, x1-inset, y1-inset
                if not rings or th.open or all(np.all(distance(inner, *p.T) < 1e-5) for p in rings):
                    continue
                if th.kind in ("building", "tank"):
                    self.buildings.append((th, rings))
                else:
                    use = "water" if th.kind == "water" else th.tags.get("industrial", th.what)
                    if use not in WORKS:
                        use = "water" if th.kind == "water" else th.what
                    self.areas.append((use, rings))
            elif th.kind in ("road", "rail", "river", "trees"):
                props = L._properties(th)
                if props:
                    kind, width, slot, spacing = props
                    for i, (q, _, _) in enumerate(L._outside(arrays[0], self.rect)):
                        if np.all(distance(self.rect, *q[[0, -1]].T) > 1e-5):
                            self.paths.append(L.Crossing(f"{kind}:{th.id}:{i}", kind, tuple(map(tuple, q)), width,
                                                        0., slot, tuple(q[-1]), spacing))
            elif th.kind in ("structure", "landmark"):
                kind = {"tower": "mast", "communications_tower": "mast", "chimney": "stack",
                        "wind_turbine": "turbine", "crane": "crane"}.get(th.what)
                if kind and len(arrays[0]):
                    self.marks.append((kind, arrays[0][0], th.id))
        self.segments = []
        for r in sorted(self.paths, key=lambda a: ("field", "trees", "water", "road", "rail").index(a.kind)):
            s = 0.
            for a, b in zip(r.line, r.line[1:]):
                dx, dy = np.subtract(b, a)
                length = math.hypot(dx, dy)
                if length > 1e-6:
                    self.segments.append((r, a, b, dx / length, dy / length, length, s))
                    s += length
        # The same small footprint tests can run thousands of times in a city.
        # Reject whole segments in one pass before looking at individual edges.
        if self.segments:
            a = np.array([s[1] for s in self.segments])
            b = np.array([s[2] for s in self.segments])
            margins = np.array([s[0].width/2 for s in self.segments])[:, None]
            self.lo, self.hi = np.minimum(a, b)-margins, np.maximum(a, b)+margins

    def pixels(self, x, y, size):
        """Projected size from the nearest possible eye in the square, fixed for the shot.
        A street, wood margin or crest keeps its detail a little longer. Two scales
        of drift keep a neighbourhood together without giving it a straight end.
        """
        d = np.maximum(1., distance(self.rect, x, y))
        roll = L._noise(x, y, 370., 68) - .5
        drift = L._noise(x, y, 91., 69) - .5
        z = self.source.height(x, y)
        crest = np.clip((2*z-self.source.height(x-70, y-40)-self.source.height(x+70, y+40))/35., 0., 1.)
        fringe = self.source.kind(x-38, y) != self.source.kind(x+38, y)
        route = self.blocked(x, y, 100., fade=True)
        weight = np.clip(1. + .85*roll + .34*drift + .22*fringe + .3*crest + .25*route, .5, 1.8)
        return self.border.focal_px * size * weight / d

    def inside(self, x, y, uses):
        out = np.zeros(len(x), bool)
        for use, rings in self.areas:
            if use in uses:
                mask = np.zeros(len(x), bool)
                for ring in rings:
                    a, b = ring.min(0)
                    c, e = ring.max(0)
                    here = (x >= a) & (x <= c) & (y >= b) & (y <= e)
                    if here.any():
                        mask[here] ^= P.inside(ring, x[here], y[here])
                out |= mask
        return out

    def blocked(self, x, y, radius=0., trees=False, *, fade=False):
        """Disc against the whole polyline including end caps. For the
        detail bands alone, fade smoothly out to the supplied radius."""
        out = np.zeros(len(x), np.float32 if fade else bool)
        if not len(x) or not self.segments:
            return out
        lo, hi = np.array([(x-radius).min(), (y-radius).min()]), np.array([(x+radius).max(), (y+radius).max()])
        for i in np.flatnonzero(((lo <= self.hi) & (hi >= self.lo)).all(axis=1)):
            r, a, b, dx, dy, length, _ = self.segments[i]
            if trees and r.kind == "trees":
                continue
            w = r.width / 2 + radius
            take = np.flatnonzero((x >= min(a[0], b[0])-w) & (x <= max(a[0], b[0])+w)
                                  & (y >= min(a[1], b[1])-w) & (y <= max(a[1], b[1])+w))
            if len(take):
                u, v = x[take]-a[0], y[take]-a[1]
                f = np.clip(u*dx + v*dy, 0, length)
                gap = np.hypot(u - dx*f, v - dy*f)
                if fade:
                    out[take] = np.maximum(out[take], L._smooth(radius, 0., gap-r.width/2))
                else:
                    out[take] |= gap <= np.broadcast_to(w, x.shape)[take]
        return out

    def paint(self, pic, rays):
        """Distance in metres, not texels. Tile bounds also work across the UV wrap."""
        if not self.segments and not any(u in WORKS | FIELDS | {"water"} for u, _ in self.areas):
            return
        h, w = pic.shape[:2]
        x, y, d = rays.at(*np.meshgrid((np.arange(w)+.5)/w, (np.arange(h)+.5)/h))
        tile = 32
        row, col = np.arange(0, h, tile), np.arange(0, w, tile)

        def bounds(op, a):
            return op.reduceat(op.reduceat(a, row, axis=0), col, axis=1)
        x0, x1, y0, y1 = [bounds(op, a) for a in (x, y) for op in (np.minimum, np.maximum)]

        def window(a, b, margin):
            i, j = np.nonzero((x0 <= max(a[0], b[0])+margin) & (x1 >= min(a[0], b[0])-margin)
                              & (y0 <= max(a[1], b[1])+margin) & (y1 >= min(a[1], b[1])-margin))
            rows, cols = np.broadcast_arrays(row[i, None, None] + np.arange(tile)[:, None],
                                             col[j, None, None] + np.arange(tile))
            ok = (rows < h) & (cols < w)
            return rows[ok], cols[ok]

        # A bank takes precedence over a yard, independent of the order of
        # features in the file. A mapped parcel ends at its own boundary.
        for use, rings in sorted(self.areas, key=lambda a: a[0] == "water"):
            if use not in WORKS | FIELDS | {"water"}:
                continue
            p = np.vstack(rings)
            ij = window(p.min(0), p.max(0), 0)
            use_it = np.zeros(len(ij[0]), bool)
            for ring in rings:
                use_it ^= P.inside(ring, x[ij], y[ij])
            ij = tuple(a[use_it] for a in ij)
            if use in FIELDS:
                take = np.zeros(len(self.border.xy), bool)
                for ring in rings:
                    take ^= P.inside(ring, *self.border.xy.T)
                if take.any():
                    # Keep parcel colours distinct in linear light. Fine grain
                    # fades out, the parcel itself carries to its real end.
                    tint = np.median(self.border.colour[take], axis=0)
                    grain = L._noise(x[ij], y[ij], 18., 23) - .5
                    tint = tint * (1. + .18 * grain * L._smooth(340., 0., d[ij]))[:, None]
                    dry = pic[ij][:, 3] < 128
                    pic[ij[0][dry], ij[1][dry], :3] = np.rint(255 * L._srgb(tint[dry]))
            elif use == "water":
                pic[ij] = (29, 42, 48, 255)
            else:
                dry = pic[ij][:, 3] < 128
                pic[ij[0][dry], ij[1][dry]] = (121, 119, 112, 52)
        for i, (r, a, b, dx, dy, length, start) in enumerate(self.segments):
            if i % 64 == 0:
                self.source._check()
            if r.kind == "trees":
                continue
            ij = window(a, b, r.width/2 + 8)
            u, v = x[ij]-a[0], y[ij]-a[1]
            f = np.clip(u*dx + v*dy, 0, length)
            dist = np.hypot(u - dx*f, v - dy*f)
            # One filtered sample at distance, even for a narrow path.
            blend = np.minimum(8., (.5 + d[ij]/500) * max(1., rays.round / (w*2)))
            ok = dist < r.width/2 + blend
            ij = tuple(t[ok] for t in ij)
            dist, blend, f = dist[ok], blend[ok], f[ok] + start
            weight = np.clip(.65 + (r.width/2-dist) / (1.5*blend), 0, 1)
            colour = np.array(SURFACE.get(r.surface, (.16, .135, .09)))
            if r.kind == "field":
                colour = np.array((.045, .078, .017))
            rgb = np.broadcast_to(colour, (len(f), 3)).copy()
            if r.kind == "road" and r.spacing:
                mark = ((f-r.phase) % r.spacing < .25*r.spacing) & (dist < .7*blend)
                rgb[mark] += (.22 * np.clip(1-f[mark]/340, 0, 1) / blend[mark])[:, None]
            if r.kind == "rail":
                rgb[np.abs(dist-.72) < .35] *= 1.65
            code = 255 if r.kind == "water" else 60
            target = np.column_stack([255 * L._srgb(rgb), np.full(len(f), code)])
            pic[ij] = np.rint(pic[ij] + (target-pic[ij])*weight[:, None]).astype(np.uint8)


class Town:
    """Original placement records and a single batched display mesh."""
    def __init__(self, district, most):
        self.district, self.left = district, most
        self.items, self.shapes, self.taken = [], [], {}

    def add(self, name, kind, point, angle, radius, shape, known=False, level=0):
        x, y = map(float, point)
        if shape.cost > self.left or math.hypot(x, y) > 20000:
            return False
        # Occupancy is indexed once in metre cells, independent of the order of drawing.
        cells = [(i, j) for i in range(math.floor((x-radius)/64), math.floor((x+radius)/64)+1)
                 for j in range(math.floor((y-radius)/64), math.floor((y+radius)/64)+1)]
        if not known and kind != "wire" and any((x-u)**2 + (y-v)**2 < (radius+r)**2 for cell in cells for u,v,r in self.taken.get(cell, ())):
            return False
        self.left -= shape.cost
        self.items.append(Feature(name, kind, x, y, angle, "map" if known else "guess", shape.cost, level))
        self.shapes.append(shape)
        for cell in cells:
            self.taken.setdefault(cell, []).append((x, y, radius))
        return True

    def piece(self, rays, zero, sea):
        if not self.items:
            return None
        centres = np.array([(f.x, f.y) for f in self.items])
        x, y = centres.T
        d = distance(rays.rect, x, y)
        base, low, high = L._ground_at(self.district.source, x, y, d, zero, sea, rays.rect)
        if sea is not None:
            ship = np.array([f.kind == "ship" for f in self.items])
            low[ship] = high[ship] = sea
        counts = [len(m.xyz) for m in self.shapes]
        group = np.repeat(np.arange(len(counts)), counts)

        def each(a):
            return a[group].astype(np.float32)
        px, py, up = np.array([v for m in self.shapes for v in m.xyz]).T
        a = each(np.array([f.angle for f in self.items]))
        xy = centres[group] + np.column_stack([px*np.cos(a)-py*np.sin(a), px*np.sin(a)+py*np.cos(a)])
        face = np.array([f for m in self.shapes for f in m.faces])
        offset = np.repeat(np.cumsum(counts)-counts, [len(m.faces) for m in self.shapes])
        face = np.where(face < 0, -1, face+offset[:, None])
        colour = np.array([c for m in self.shapes for c in m.colours], np.float32)
        # A span is attached to BOTH towers. Interpolate the feet, not the
        # ground under the sag. Each end retains its own response to edits.
        u = L._u_at(rays, x, y)
        columns = [each(v) for v in (u, d, base, low, high)]
        towers = {(f.x, f.y): i for i, f in enumerate(self.items) if f.kind == "pylon"}
        for i, feature in enumerate(self.items):
            if feature.kind != "wire":
                continue
            j = towers[feature.x + SPAN, feature.y]
            at = group == i
            share = np.clip(px[at] / SPAN, 0., 1.)
            for target, values in zip(columns, (u, d, base, low, high)):
                delta = values[j] - values[i]
                if values is u:
                    delta -= round(delta)
                target[at] += share*delta
        for z in columns[2:]:
            z += up
        return L.Piece(xy, face, *columns, colour, None, np.ones(len(face), bool))


def seed(name):
    return zlib.crc32(name.encode())


def mapped(town):
    d = town.district
    if not d.buildings:
        return
    # Leave space for the skyline even when a detailed map fills the whole budget.
    reserve = min(4000, town.left // 4)
    houses = real_houses.outlines(d.buildings, (-20000., -20000., 20000., 20000.))
    for index, h in enumerate(sorted(houses.each, key=lambda h: np.linalg.norm(h.ring.mean(0)))):
        if index % 64 == 0:
            d.source._check()
        if town.left < reserve + 10:
            break
        real_houses.height_of(h)
        p = h.ring.mean(0)
        r = np.hypot(*(h.ring-p).T).max()
        # Test edges too. A thin road can pass right through a large building
        # while missing all its corners.
        rim, _ = P.cut_segments(h.ring, np.roll(h.ring, -1, axis=0), 1.)
        if d.blocked(*rim.T, .5).any() or d.inside(*rim.T, {"water"}).any():
            continue
        name = h.thing.id
        k = seed(name)
        kind = "tank" if h.thing.kind == "tank" else "hall" if h.thing.what in WORKS else "house"
        shape = M.footprint(h, L.WALLS[k % 4] if kind == "house" else M.CHALK, L.ROOFS[(k//4) % 4])
        if shape.cost > town.left - reserve or not town.add(name, kind, p, 0, r, shape, True):
            continue
        if h.thing.what in ("church", "cathedral"):
            town.add(name + "/tower", "spire", p, 0, 6, M.landmark("spire", k), True)


def berth(town):
    """Go along a real bank, not a compass grid. The dry side must be a port.
    Check a whole hull on the wet side, including room round both ends."""
    d = town.district
    if not any(use in PORT for use, _ in d.areas):
        return
    candidates = []
    for use, rings in d.areas:
        if use != "water":
            continue
        for ring in rings:
            for a, b in zip(ring, np.roll(ring, -1, axis=0)):
                length = np.linalg.norm(b-a)
                if length < 200:
                    continue
                u = (b-a)/length
                for s in np.linspace(102, length-102, max(1, min(30, int(length/175)))):
                    p = a+s*u
                    if 115 < distance(d.rect, *p) < 4000:
                        candidates.append((np.linalg.norm(p), p, u))
    for _, p, direction in sorted(candidates, key=lambda a: a[0]):
        for u in (direction, -direction):
            v = np.array([u[1], -u[0]])
            xx, yy = (p + np.array([-55, 0, 55])[:, None]*u - 16*v).T
            if not d.inside(xx, yy, PORT).all() or (d.inside(xx, yy, {"water"}) | d.blocked(xx, yy, 14)).any():
                continue
            q = p+27*v
            points = q + np.arange(-90, 91, 6)[:, None]*u
            if d.blocked(*points.T, 16).any() or not all(d.inside(*(points+k*v).T, {"water"}).all() for k in (-16, 16)):
                continue
            name = f"ship/{q[0]:.1f}/{q[1]:.1f}"
            angle = math.atan2(u[1], u[0])
            if town.left >= 700 and town.add(name, "ship", q, angle, 21, M.landmark("ship", seed(name))):
                for i, xy in enumerate(zip(xx, yy)):
                    town.add(f"{name}/crane/{i}", "crane", xy, angle, 16, M.landmark("crane", i))
                return


def populate(d, most):
    town = Town(d, most)
    mapped(town)
    rect, source = d.rect, d.source
    source._check()
    # Streets from the map take precedence over the fallback blocks.
    rows = []
    for index, path in enumerate(d.paths):
        if index % 64 == 0:
            source._check()
        if path.kind == "trees" and path.spacing > 0:
            pts = list(along(path.line, max(2., path.spacing), path.phase, 1400))
            if not pts:
                continue
            x, y = np.array([p for p, _ in pts]).T
            clear = ~d.blocked(x, y, 3.8, trees=True) & (source.kind(x, y) != L.WATER)
            for i in np.flatnonzero(clear):
                if town.left < min(most, 4000):
                    break
                name = f"{path.id}/{i}"
                town.add(name, "tree", pts[i][0], 0, 3.7, M.landmark("tree", seed(name)))
        elif path.kind == "road":
            for p, a in along(path.line, 18, 12):
                if len(rows) >= 8 * most // L.HOUSE:
                    break
                for side in (-1, 1):
                    q = p + side * (path.width/2+13) * np.array([-math.sin(a), math.cos(a)])
                    rows.append((*q, a))

    # Sample neighbourhoods, not single jittered roofs. Local cover sets demand.
    x0, y0, x1, y1 = rect
    x, y = (v.ravel() for v in np.meshgrid(np.arange(x0-3600, x1+3600, 96.), np.arange(y0-3600, y1+3600, 96.)))
    away = distance(rect, x, y)
    keep = (away > 15) & (away < 3600)
    # A full budget must not create one last square row.
    order = np.argsort(-d.pixels(x[keep], y[keep], 10.), kind="stable")
    x, y = x[keep][order], y[keep][order]
    cover = source.kind(x, y)
    wet = (cover == L.WATER) | d.inside(x, y, {"water"})
    port = d.inside(x, y, PORT)
    work = d.inside(x, y, WORKS)
    farm = d.inside(x, y, FIELDS)
    built = ((cover == L.TOWN) | d.inside(x, y, {"residential"})) & ~wet & ~work & ~farm
    free = ~d.blocked(x, y, 10)
    keys = np.array([seed(f"{d.seed}/{a:g}/{b:g}") for a,b in zip(x,y)])
    # Keep one palette and direction along a row, with the same position in every shot.
    angle = (L._noise(x, y, 500., 26) - .5) * 1.4
    for kind, p, name in d.marks:
        if distance(rect, *p) > 5 and not d.blocked(*p[:, None], 4)[0]:
            town.add(name, kind, p, 0, 4, M.landmark(kind, seed(name)), True)

    def put(kind, i, r, a=0., at=None):
        p = (x[i], y[i]) if at is None else at
        if distance(rect, *p) < r or d.blocked(*np.asarray(p)[:, None], r)[0]:
            return False
        # Test the extent, not only the centre, against water and the land use.
        if kind == "spire":
            xx, yy = p[0] + np.array([4., 18., 18.]), p[1] + np.array([0., -5., 5.])
            if (source.kind(xx, yy) == L.WATER).any() or d.inside(xx, yy, {"water"} | WORKS | FIELDS).any():
                return False
        if kind in ("hall", "silo", "tank", "stack"):
            q = np.arange(8) * math.pi/4
            xx, yy = p[0] + r*np.cos(q), p[1] + r*np.sin(q)
            if not d.inside(xx, yy, WORKS).all() or d.inside(xx, yy, {"water"}).any() or (source.kind(xx, yy) == L.WATER).any():
                return False
        key = f"{kind}/{p[0]:.1f}/{p[1]:.1f}"
        m = M.landmark(kind, int(keys[i]))
        if kind == "spire":
            # Never simplify a guessed church into a lone spike. The mapped
            # case already has its own footprint, so leave that one alone.
            m.box(9., 0., -2., 18., 10., 8., M.BRICK, M.SLATE, 5.)
        return town.add(key, kind, p, a, r, m)

    berth(town)
    for i in np.flatnonzero(work & ~wet & free)[:40]:
        xx, yy = x[i] + np.arange(3)*SPAN, np.full(3, y[i])
        if (town.left >= 480 and d.inside(xx, yy, WORKS).all() and not d.inside(xx, yy, {"water"}).any() and (distance(rect, xx, yy) > 10).all()
                and not (d.blocked(xx, yy, 9) | (source.kind(xx, yy) == L.WATER)).any()):
            towers = [put("pylon", i, 9, at=p) for p in zip(xx, yy)]
            for j in (0, 1):
                if not towers[j] or not towers[j+1]:
                    continue
                m = M.Shape()
                for side in (-7, 7):
                    pts = [(k*SPAN/6, side, 36 - 6*k*(6-k)/9) for k in range(7)]
                    for a, b in zip(pts, pts[1:]):
                        m.beam(a, b, .19, M.SLATE)
                town.add(f"wire/{xx[j]}/{yy[j]}", "wire", (xx[j], yy[j]), 0, 0, m)
            break
    for i in np.flatnonzero(work & free & ~wet)[:100]:
        choice = int(keys[i]) % 10
        kind = "hall" if choice < 6 else "tank" if choice < 8 else "stack" if choice == 8 else "silo"
        radius = {"hall": 53, "tank": 17, "stack": 4, "silo": 6}[kind]
        if town.left < most * .50:
            break
        put(kind, i, radius, 0 if port[i] else angle[i])

    # In a settlement use an occasional spire, in open farmland a wind row.
    # No named landmark is invented. A developed corridor carries the wires.
    for kind, eligible, count, radius in (
            ("spire", built & free, 3, 19), ("turbine", ((cover == L.CROPS) | farm) & ~work & ~wet & free, 5, 58),
            ("mast", (work | built) & free & ~wet, 2, 5)):
        previous = []
        for i in np.flatnonzero(eligible):
            if (kind == "turbine" and keys[i] % 17) or (kind == "mast" and keys[i] % 23):
                continue
            if all(math.hypot(x[i]-x[j], y[i]-y[j]) > 850 for j in previous) and put(kind, i, radius):
                previous.append(i)
                if len(previous) == count:
                    break
    source._check()

    # Each block follows a common street. Leave its middle open. Keep groups
    # together as the budget thins, and spend it on near groups first.
    for i in np.flatnonzero(built & free)[:1600]:
        a = angle[i]
        c, s = math.cos(a), math.sin(a)
        for side in (-18, 18):
            for offset in (-32, -16, 0, 16, 32):
                rows.append((x[i]+offset*c-side*s, y[i]+offset*s+side*c, a))
    if rows:
        x, y, a = np.array(rows).T
        ok = (distance(rect, x, y) > 9) & ~d.blocked(x, y, 8.5)
        ok &= ((source.kind(x, y) == L.TOWN) | d.inside(x, y, {"residential"}))
        ok &= ~d.inside(x, y, WORKS | FIELDS | {"water"})
        ids = np.flatnonzero(ok)
        # One draw per address, never per frame. Small roofs dissolve into the
        # ground sheet first. Prioritise whole streets with a scatter of outliers.
        keys = np.array([seed(f"{d.seed}house/{x[i]:.2f}/{y[i]:.2f}") for i in ids], dtype=np.int64)
        height = 7.5 + (keys//5) % 3
        px = d.pixels(x[ids], y[ids], height) * (.78 + .44*(keys % 997)/997)
        rank = np.minimum(px, 70.) / np.maximum(.008, -np.log(1. - ((keys//997) % 991)/991))**.75
        # Gardens break the rows. Group roof colours by neighbourhood.
        # Neither changes the address used for a stable guess.
        garden = L._noise(x[ids], y[ids], 49., 70) < .23
        roofs = (L._noise(x[ids], y[ids], 135., 71)*4).astype(int) % 4
        order = np.argsort(-rank, kind="stable")
        for j, row in enumerate(order):
            i = ids[row]
            if j % 256 == 0:
                source._check()
            if town.left < 10 or rank[row] < 2.4:
                break
            name = f"house/{x[i]:.2f}/{y[i]:.2f}"
            k = int(keys[row])
            level = int(np.searchsorted([-42., -18., -9.], -px[row]))
            # At the two outer scales only groups of roofs and then their
            # coloured outlines remain. No floating roof or facing billboard.
            if garden[row] or px[row] < 2.4 or (level >= 2 and k % 5 < level - 1):
                continue
            m = M.Shape()
            wall = L.WALLS[(k//8) % 4]
            roof = L.ROOFS[roofs[row] if k % 7 < 5 else (k//32) % 4]
            pitch = 2.2 + .4*(k % 4) if level < 3 else 0.
            h = height[row] - (pitch or 1.5)
            # Set the front further back on shallower houses. Fit even the
            # corners of the back wall within the reserved 7.9 m radius.
            depth = 7 + (k//16) % 4
            offset = 5. - depth/2
            m.box(0, offset, -2, 9 + k % 4, depth, h, wall, roof, pitch)
            if level == 0:
                m.box(2, 1, h, .8, .8, h+pitch+.8, M.BRICK)
            if level <= 1:
                m.box(-2, offset-depth/2, .05, 1.25, .22, 2.3, M.SLATE)
            town.add(name, "house", (x[i], y[i]), a[i], 7.9, m, level=level)
    return town
