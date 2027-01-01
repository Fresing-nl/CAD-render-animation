"""Look over a made place, without changing it (1020a, tasks/1020/CHECK-API.md).

Work in local metres. Keep the maker's shapes, never expand a house, plant or
machine into triangles. The small spatial index is only for finding candidates.
"""

from __future__ import annotations

import bisect
import math
import random
from collections import Counter, defaultdict
from copy import copy
from dataclasses import dataclass, field, replace
from hashlib import blake2s

import numpy as np

from . import real_shapes as shapes
from . import road_junctions, roads, scatter, water, workshop, workshop_site, world_rules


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
    joins: tuple = ()             # (end index, other road name, carriageway z)
    frame: object = field(default=None, repr=False, compare=False)  # workshop roof profile
    road: str = ""                # fitted ribbon supporting this foot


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
    "rail": (0., "Something blocks a railway", "Clear the track and its level crossing."),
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
_LOOKS = {
    "pose": (45., "The same model has the same pose within sight", "Turn one or use another model."),
    "colour": (6, "The same colour repeats along the row", "Vary a wall finish within the local style."),
    "roof_row": (6, "The same roof repeats along the row", "Vary a roof pitch or finish."),
    "edge": (40., "A long straight street edge is empty", "Break the line with planting or street furniture."),
    "bare": (600., "A large paved area is bare", "Add markings, wear or objects suited to the site."),
    "square": (10, "All buildings follow the same right-angled grid", "Follow the street or parcel angles."),
    "spacing": (6, "The gaps in a row are all alike", "Vary the gaps where the design allows."),
    "wood": (20, "The wood has no lower growth at the edge", "Add scrub and younger trees at the edge."),
}
_RULES.update(_LOOKS)
_RULES["empty"] = (.25, "Few street items are visible", "Check the verges for missing lamps, signs and trees.")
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
    # Unattached walls and open yards have no solid room. Cut out any passable gate.
    solid_walls = {w for sh in topo.shapes if sh.r.roof != "open" for w in topo.loop_walls(sh)}
    openings = defaultdict(list)
    for o in topo.openings:
        if o.sill <= .05 and o.kind != "window":
            openings[o.wall].append(o)
    for seg in topo.segs:
        wid = seg.wall.id
        if wid in solid_walls:
            continue
        z = topo.wall_level[wid]
        dx, dy = seg.dx, seg.dy

        def at(d, off=0.):
            return seg.ax + dx*d - dy*off, seg.ay + dy*d + dx*off

        start = 0.
        runs = []
        for o in sorted(openings[wid], key=lambda o: o.at):
            d = o.at - seg.s0
            if 0 <= d <= seg.L:
                runs.append((start, d - o.width/2))
                start = d + o.width/2
                kind = "gate" if o.kind == "gate" else "door"
                yield Piece(_key(kind, [at(d)]), kind, (*at(d), z), width=o.width, turn=math.atan2(dx, -dy))
        for lo, hi in [*runs, (start, seg.L)]:
            if hi > lo:
                poly = (at(lo, seg.h), at(hi, seg.h), at(hi, -seg.h), at(lo, -seg.h))
                yield Piece(_key("wall", poly), "wall", (*at((lo+hi)/2), z), topo.H[wid], outline=poly)
    if ws.openings:
        for b in workshop_site._buildings(topo):
            for d in b.doors:
                kind = "gate" if d.kind == "gate" else "door"
                yield Piece(_key(kind, [d.centre]), kind, (*d.centre, b.level), width=d.width,
                            turn=math.atan2(d.out[1], d.out[0]))


def _junction(t, junction):
    # A sign plate is a few centimetres in front of its pole. Count only
    # groups with a foot at ground level, and the tallest part at that foot.
    g = copy(junction)._try()
    if not g or g.look is None:
        return
    things = g.look.things
    heights = {}
    for (x, y, _), vertices in zip(things.foot, things.v):
        if vertices[:, 2].min() <= .001 or (x, y) in heights:
            heights[x, y] = max(heights.get((x, y), 0.), float(vertices[:, 2].max()))
    for (x, y), h in heights.items():
        if h > 5:
            kind = "lamp"
        elif h > 2:
            kind = "tree" if math.dist((x, y), junction.at) < .1 else "sign"
        else:
            kind = "post" if h >= 1 else "bush"
        yield Piece(_key(kind, [(x, y)]), kind, (x, y, float(t.height(x, y))), height=h,
                    allow=("street", "spacing"))  # the crossing has islands in the through road


def _pieces(pl, plants):
    yield from _buildings(pl.workshop)
    for st in pl.terrain.stamps:
        if isinstance(st, roads.Road):
            r = copy(st)   # line() sets a cache
            ln = r.line()
            s = np.linspace(0, ln.length, math.ceil(ln.length) + 1)
            line = np.column_stack((ln.at(s)[0], r.section(s, np.zeros_like(s))))
            kind = r.kind
            if kind == "yard":
                # A service drive into a field need not look like a works or port access.
                t = pl.terrain
                ix = shapes.Grid.of(t).cell(*line[:, :2].T)
                if not any(slot.kind in ("concrete", "asphalt") and (paint[ix] > .5).mean() > .75
                           for slot, paint in zip(t.slots, t.paint)):
                    kind = "lane"
            joins = []
            for end, name in enumerate(r.joins):
                main = pl.terrain.stamp(name) if name else None
                if isinstance(main, roads.Road):
                    main = copy(main)
                    x, y = line[-end, :2]
                    station, offset, _, _ = main.locate(np.array([x]), np.array([y]))
                    level = main.section(station, np.clip(offset, -main.half, main.half))
                    joins.append((-end, _key("road", main.points), float(level[0])))
            yield Piece(_key("road", r.points), "road", line=tuple(map(tuple, line.tolist())),
                        width=r.width, model=kind, joins=tuple(joins))
        elif isinstance(st, road_junctions.Junction) and (st.signs or st.planting != "none"):
            yield from _junction(pl.terrain, st)
        elif isinstance(st, workshop_site.YardStamp):
            x, y = np.mean(st.poly, axis=0).tolist()
            poly = tuple((u, v, st.z(u, v)) for u, v in st.poly) if any(st.plane[1:]) else st.poly
            yield Piece(_key("yard", st.poly), "surface", (x, y, st.z(x, y)), outline=poly)
    if plants:
        for ly in plants.layers:
            if ly.kind not in ("broadleaf", "conifer", "bush"):
                continue
            kind = "bush" if ly.kind == "bush" else "tree"
            pts = plants.layer_points(ly.id)
            for x, y, z, h, yaw, v in zip(*(pts[k].tolist() for k in ("x", "y", "z", "tall", "yaw", "var"))):
                yield Piece(f"{ly.id}/{x:.3f}/{y:.3f}", kind, (x, y, z), h * scatter.KINDS[ly.kind].height,
                            turn=yaw, model=f"{ly.kind}/{v}")


def pieces_of(place):
    """The checker's named pieces, also for looking up a finding after a reload."""
    pl = getattr(place, "place", place)
    items = list(_pieces(pl, place.scatter))
    # Coincident copies are exactly what the check needs to see. Suffix only
    # indistinguishable copies, in the maker's own order.
    seen = Counter()
    for i, p in enumerate(items):
        seen[p.name] += 1
        if seen[p.name] > 1:
            items[i] = replace(p, name=f"{p.name}/copy{seen[p.name]}")
    return items


class _Plan(list):
    """The preview removes exactly the coarse trees its orchard will replace."""
    orchard = None


def planned(rows, terrain=None):
    """Solid pieces of a 1020b/c plan. Keep the planner's ids. Paint, requests and
    scatter masks are not individual solids. Check their effect once the terrain is made.
    """
    out = _Plan()
    for row in rows:
        if terrain is not None and "orchard" in row:
            from . import place_land
            mask = place_land.orchard_mask(terrain, row)
            if out.orchard is None:
                out.orchard = mask
            else:
                out.orchard |= mask
        kind, key = row["kind"], row["id"]
        if kind in ("paint", "mark", "scatter", "car_park", "ditch", "bay", "stop_line", "give_line"):
            continue
        x, y, *level = row["place"]
        z = level[0] if level else float(terrain.height(x, y)) if terrain else 0.
        length, width, height = row["size"]
        angle = row["turn"]
        dx, dy = math.cos(angle), math.sin(angle)

        def xy(u, v=0.):
            return x + dx*u - dy*v, y + dy*u + dx*v

        def box(a, b):
            return (xy(a, -width/2), xy(b, -width/2), xy(b, width/2), xy(a, width/2))

        if kind == "fence":
            start = -length/2
            for i, (fraction, gap, *_) in enumerate(sorted(row.get("gates", ()))):
                mid = (fraction-.5)*length
                end = mid-gap/2
                if end > start:
                    out.append(Piece(f"{key}/span/{i}", "wall", (*xy((start+end)/2), z), height,
                                     outline=box(start, end)))
                out.append(Piece(f"{key}/gate/{i}", "gate", (*xy(mid), z), width=gap, turn=angle+math.pi/2))
                start = mid+gap/2
            if start < length/2:
                out.append(Piece(key, "wall", (*xy((start+length/2)/2), z), height, outline=box(start, length/2)))
            continue
        if kind == "plant":
            kind = "tree"
        allow = list(row.get("allow", ()))
        if kind in ("lamp", "bollard", "stop", "give", "sign"):
            allow.extend(("pose", "spacing"))
        if kind in ("car", "van", "skip") and row.get("why", "").endswith(("bay", "kerb")):
            allow.append("street")
        out.append(Piece(key, kind, (x, y, z), height, turn=angle, width=width,
                         outline=() if kind == "tree" else box(-length/2, length/2),
                         road=row.get("road", ""), model=row.get("model", ""), colour=str(row.get("colour", "")), allow=tuple(allow)))
    return out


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
    def __init__(self, items, base=None, omit=()):
        self.base, self.omit = base, omit
        self.items = list(items)
        self.boxes = list(map(_bounds, self.items))
        self.cells = defaultdict(list)
        for i, box in enumerate(self.boxes):
            for cell in _cells(box, 0):
                self.cells[cell].append(i)

        if base:
            # Cell numbers in this index still refer to the new items only.
            self.extra = self.items, self.boxes
            pairs = [(p, box) for p, box in zip(base.items, base.boxes) if p.name not in omit]
            pairs.extend(zip(self.items, self.boxes))
            pairs.sort(key=lambda pair: pair[0].name)
            self.items = [p for p, _ in pairs]
            self.boxes = [box for _, box in pairs]

    def near(self, box, by=0):
        items, boxes = self.items, self.boxes
        if self.base:
            yield from (p for p in self.base.near(box, by) if p.name not in self.omit)
            items, boxes = self.extra
        a, b, c, d = box
        seen = set()
        for cell in _cells(box, by):
            for i in self.cells.get(cell, ()):
                if i not in seen:
                    seen.add(i)
                    x, y, u, v = boxes[i]
                    if x <= c + by and y <= d + by and u >= a - by and v >= b - by:
                        yield items[i]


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


def _coplanar(a, b, tolerance):
    """Project two faces onto a shared orthonormal basis. Touching edges have no area."""
    if not a.outline or not b.outline:
        return None
    if len(a.outline[0]) == len(b.outline[0]) == 2:
        if abs(a.at[2] - b.at[2]) <= tolerance:
            xy = _overlap(a, b, .01)
            if xy:
                return (*xy, a.at[2])
        return None

    def xyz(p, ring):
        return np.array([(*q, p.at[2]) if len(q) == 2 else q for q in ring], float)

    aa, bb = xyz(a, a.outline), xyz(b, b.outline)
    origin = aa[0]
    normal = np.cross(aa-origin, np.roll(aa, -1, axis=0)-origin).sum(axis=0)
    length = np.linalg.norm(normal)
    if length < 1e-8:
        return None
    normal /= length
    if np.max(np.abs((np.vstack((aa, bb))-origin) @ normal)) > tolerance + 1e-10:
        return None
    u = aa[np.argmax(np.linalg.norm(aa-origin, axis=1))] - origin
    u /= np.linalg.norm(u)
    axes = np.array([u, np.cross(normal, u)])

    def flat(p, vertices):
        poly = (vertices-origin) @ axes.T
        holes = tuple(tuple((xyz(p, h)-origin) @ axes.T) for h in p.holes)
        return Piece(p.name, "surface", (*poly.mean(axis=0), 0.), outline=tuple(poly), holes=holes)

    q = _overlap(flat(a, aa), flat(b, bb), .01)
    if q is not None:
        return tuple(origin + q @ axes)


class _Check:
    def __init__(self, place, pieces, limits):
        self.lim = DEFAULTS | (limits or {})
        for k, v in self.lim.items():
            if k not in DEFAULTS or not math.isfinite(v) or v < 0:
                raise ValueError(f"Unknown world check or invalid limit for {k}")
        self.found = []
        self.reported = set()
        base = place if isinstance(place, _Check) else None
        self.t = self.sea = self.rails = self.support = None
        self.wet = []
        self.eyes = {}
        items = list(pieces)
        omit = set()
        if base:
            self.t, self.sea, self.wet = base.t, base.sea, base.wet
            self.rails, self.support = base.rails, base.support
            mask = getattr(pieces, "orchard", None)
            if mask is not None:
                coarse = [p for p in base.solids.items if p.name.startswith(("woods/", "conifers/"))]
                if coarse:
                    cells = shapes.Grid.of(self.t).cell(*np.asarray([p.at[:2] for p in coarse]).T)
                    omit = {p.name for p, taken in zip(coarse, mask[cells]) if taken}
        elif place is not None:
            pl = getattr(place, "place", place)
            self.t, self.sea = pl.terrain, pl.sea
            self.rails = world_rules.rail_space(pl)
            raw = getattr(pl, "raw", None)
            self.support = getattr(raw, "support", None)
            items.extend(pieces_of(place))
            water_map = getattr(place, "water", {}).get("water", getattr(raw, "water", None))
            if water_map is None:
                # water.sync sets stamps' private keep-out masks. Work on copies.
                t = copy(self.t)
                t.stamps = [copy(s) for s in t.stamps]
                water_map = water.sync(t)
            self.wet = water_map.bodies
        items.sort(key=lambda p: p.name)
        self.by_name = base.by_name.copy() if base else {}
        groups = defaultdict(list)
        for p in items:
            if p.name in self.by_name:
                raise ValueError("Give each world piece a different name.")
            self.by_name[p.name] = p
            groups[p.kind].append(p)

        def together(key, extra):
            if not base:
                return extra
            old = getattr(base, key)
            return sorted(old + extra, key=lambda p: p.name) if extra else old

        def index(key, extra, remove=()):
            old = getattr(base, key) if base else None
            return old if old and not extra and not remove else _Index(extra, old, remove)

        self.roads = together("roads", groups["road"])
        if base and self.roads is base.roads:
            self.eyes = base.eyes
        self.wires = together("wires", groups["wire"])
        self.entries = together("entries", groups["door"] + groups["gate"])
        self.woods = together("woods", groups["wood"])
        self.pools = together("pools", groups["water"])
        self.surfaces = index("surfaces", groups["surface"])
        self.solids = index("solids", [p for p in items if p.kind not in
                            ("road", "wire", "door", "gate", "water", "surface", "wood")], omit)
        self.blocks = index("blocks", groups["building"] + groups["wall"])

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
            back = 5.
            if code in ("colour", "roof_row", "spacing", "square"):
                # Stand across from the row, looking back along it.
                end = self.by_name[other]
                ax, ay = end.at[0]-x, end.at[1]-y
                length = max(math.hypot(ax, ay), 1.)
                dx, dy = (-ay-.3*ax)/length, (ax-.3*ay)/length
                back = max(15., .32*length)
                point = x + ax/2, y + ay/2, (z+end.at[2])/2 + p.height*.8
            elif code == "pose":
                q = self.by_name[other]
                point = _mix(point, q.at, .5)
                back = max(5., math.dist(p.at, q.at))
            elif code == "edge":
                back = 12.
            u, v = x + back*dx, y + back*dy
            eye = (u, v, max(self.ground(u, v) + 1.65, z + 1.65))
            if code in ("colour", "roof_row", "spacing", "square", "wire", "roof", "bare"):
                eye = u, v, max(eye[2], point[2] + max(6., back*.5))
        d = math.dist(eye, point)
        direction = tuple((b - a) / d for a, b in zip(eye, point))
        _, what, mend = _RULES[code]
        severity = "empty" if code == "empty" else "generated" if code in _LOOKS else "wrong"
        self.found.append(Finding(code, what + detail, point, severity, eye, direction, p.name, mend, other))

    def standing(self):
        # Sample all feet in one terrain read. A hollow beneath the middle of
        # a supported slab is not a floating building.
        xyz = np.asarray([p.at for p in self.solids.items], float).reshape(-1, 3)
        delta_z = xyz[:, 2].copy()
        if self.t:
            delta_z -= self.t.height(xyz[:, 0], xyz[:, 1])
        for p, delta in zip(self.solids.items, delta_z):
            x, y, z = p.at
            if self.rails and self.rails.parts:
                outline = p.outline or world_rules.corners(x, y, 0, 2*p.radius, 2*p.radius)
                hit = self.rails.hit(outline, p.height, z)
                if hit:
                    self.add("rail", p, p.at, hit[1], detail=f" ({hit[0]})")
            if p.road and self.support:
                level = self.support.level(p.road, x, y)
                if level is not None:
                    delta = z - level
            if p.outline and _depth(p, x, y) <= 0:
                continue   # centre outside an L or in a courtyard
            if delta > self.lim["floating"] or -delta > self.lim["buried"]:
                gaps = [delta] if p.road else [delta] + [z - self.ground(u, v) for u, v in p.outline]
                if min(gaps) > self.lim["floating"]:
                    self.add("floating", p, p.at)
                if -max(gaps) > self.lim["buried"]:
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
                        if "coplanar" not in b.allow:
                            point = _coplanar(a, b, self.lim["coplanar"])
                            if point:
                                self.add("coplanar", a, point, b.name)
                        continue
                    if a.kind in ("tree", "bush") and b.kind in ("tree", "bush") and "bush" in (a.kind, b.kind):
                        continue   # scrub can grow right up to a trunk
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
            for end, name, z in r.joins:
                if abs(r.line[end][2] - z) > self.lim["step"]:
                    self.add("step", r, r.line[end], name)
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
                    if any(math.dist(a, p.at) < reach + .3 and p.width >= r.width*.6 for p in self.entries):
                        continue
                    for h in self.blocks.near(_bounds_of_line(a, (x, y))):
                        if h.at[2] <= a[2] + .2 < _top(h, x, y) and next(_through(a, (x, y, z), h), None):
                            self.add("dead_end", r, a, h.name)

    def repeats(self):
        same = defaultdict(list)
        for p in self.solids.items:
            if p.model and "pose" not in p.allow:
                same[p.kind, p.model, p.colour, p.height, p.radius, p.width].append(p)
        reach = self.lim["pose"]
        for group in same.values():
            if len(group) < 2:
                continue
            index = _Index(group)
            for p in group:
                for q in index.near(_bounds(p), reach):
                    if q.name >= p.name or math.dist(p.at, q.at) > reach:
                        continue
                    if abs(math.remainder(p.turn - q.turn, math.tau)) > .01:
                        continue
                    a, b = [(*obj.at[:2], obj.at[2] + 1.65) for obj in (p, q)]
                    if not any(h.name not in (p.name, q.name) and h.at[2] < z < _top(h, x, y)
                               for h in self.blocks.near(_bounds_of_line(a, b)) for x, y, z in _through(a, b, h)):
                        self.add("pose", p, p.at, q.name)
                        break

    def rows(self):
        homes = [p for p in self.blocks.items if p.kind == "building" and "square" not in p.allow]
        if len(homes) >= max(2, self.lim["square"]):
            if all(abs(math.remainder(p.turn - homes[0].turn, math.pi/2)) < .025 for p in homes):
                self.add("square", homes[0], homes[0].at, homes[-1].name, detail=f" ({len(homes)} buildings)")
        # Look both along and across the ridge. A different house in the middle breaks the run.
        seen = defaultdict(set)
        candidates = [p for p in self.solids.items if p.kind not in ("tree", "bush", "wall")]
        index = _Index(candidates)
        for p in candidates:
            if "spacing" in p.allow and not p.colour and not p.roof:
                continue
            x, y, _ = p.at
            near = [q for q in index.near((x, y, x, y), 150) if q.kind == p.kind and q is not p]
            for angle in (p.turn, p.turn + math.pi/2):
                u, v = math.cos(angle), math.sin(angle)
                row = [(0., p)]
                for q in near:
                    dx, dy = q.at[0] - x, q.at[1] - y
                    s = dx*u + dy*v
                    if s > 1 and abs(dx*v - dy*u) < 1.5:
                        row.append((s, q))
                if len(row) < 3:
                    continue
                row.sort(key=lambda pair: pair[0])
                for code, attr in (("colour", "colour"), ("roof_row", "roof"), ("spacing", None)):
                    if p.name in seen[code] or code in p.allow or (attr and not getattr(p, attr)):
                        continue
                    gap = row[1][0]
                    run = [p]
                    for (a, _), (b, q) in zip(row, row[1:]):
                        if b-a > 26 or code in q.allow:
                            break
                        if attr and getattr(q, attr) != getattr(p, attr):
                            break
                        if not attr and abs(b-a-gap) > max(.05, gap*.01):
                            break
                        run.append(q)
                    if len(run) >= max(3, self.lim[code]) and not any(q.name in seen[code] for q in run):
                        seen[code].update(q.name for q in run)
                        self.add(code, p, p.at, run[-1].name, detail=f" ({len(run)} in a row)")

    def edges(self):
        # A road mouth interrupts the edge even where there are no objects.
        ends = [(q, r) for r in self.roads if r.line for q in (r.line[0], r.line[-1])]
        for road in self.roads:
            if len(road.line) < 2 or "edge" in road.allow or RATES.get(road.model, 1) == 0:
                continue
            ids = shapes.simplify(np.asarray(road.line)[:, :2], .6)
            best = self.lim["edge"]
            point = None
            for i, j in zip(ids, ids[1:]):
                a, b = road.line[i], road.line[j]
                length = math.dist(a[:2], b[:2])
                if length <= best:
                    continue
                dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
                side = road.width/2
                spans = {1: [], -1: []}
                for p in self.solids.near(_bounds_of_line(a, b), side + 8):
                    x, y = p.at[0]-a[0], p.at[1]-a[1]
                    along, off = x*dx + y*dy, y*dx - x*dy
                    r = max((math.dist(q, p.at[:2]) for q in p.outline), default=p.radius)
                    if abs(off) - r < side + 8 and abs(off) + r >= side - .5:
                        spans[1 if off > 0 else -1].append((along-r, along+r))
                for q, other in ends:
                    if road is other:
                        continue
                    x, y = q[0]-a[0], q[1]-a[1]
                    along, off = x*dx + y*dy, y*dx - x*dy
                    mouth = other.width/2
                    for sign in spans:
                        if abs(off-sign*side) < mouth + 1:
                            spans[sign].append((along-mouth, along+mouth))
                for sign, occupied in spans.items():
                    start = 0.
                    for lo, hi in sorted(occupied) + [(length, length)]:
                        end = min(lo, length)
                        if end - start > best:
                            best = end - start
                            x, y, z = _mix(a, b, (end + start) / (2 * length))
                            point = x - sign*dy*side, y + sign*dx*side, z
                        start = max(start, hi)
            if point:
                self.add("edge", road, point, detail=f" ({best:.1f} m)")

    def areas(self):
        for s in self.surfaces.items:
            if not s.outline or len(s.outline[0]) != 2:
                continue
            area = abs(shapes.area(np.asarray(s.outline))) - sum(abs(shapes.area(np.asarray(h))) for h in s.holes)
            if area > self.lim["bare"] and _depth(s, *s.at[:2]) > 0:
                if not any(_overlap(p, s, 0) for p in self.solids.near(_bounds(s))):
                    self.add("bare", s, s.at, detail=f" ({area:.0f} m²)")
        for w in self.woods:
            trees, fringe = [], []
            for p in self.solids.near(_bounds(w), 5):
                d = _depth(w, *p.at[:2])
                if p.kind == "tree" and d > 0:
                    trees.append(p)
                if -5 < d < 8 and (p.kind == "bush" or p.kind == "tree" and p.height < 4):
                    fringe.append(p)
            self.wood(w, trees, fringe)
        if self.t:
            self.painted()

    def wood(self, w, trees, fringe):
        if len(trees) >= max(1, self.lim["wood"]) and not fringe:
            self.add("wood", w, trees[0].at, detail=f" ({len(trees)} trees)")

    def painted(self):
        """The maker paints woods and paved areas, without keeping the map polygons."""
        t = self.t
        g = shapes.Grid.of(t)
        mask = np.zeros(g.shape, bool)
        for key in ("s_woods", "s_conifers"):
            if key in t.channels:
                mask |= t.channels[key] > .55
        if mask.any():
            lab, _ = shapes.label(mask)
            near = shapes.grow(mask, int(math.ceil(6 / t.step)))
            rim = near & (shapes.distance_in(mask, t.step, 10) < 8)
            # Include scrub just outside a wood, without lending it to a distant patch.
            zones, _ = shapes.label(near)
            trees, fringe = defaultdict(list), defaultdict(list)
            pts = [p for p in self.solids.items if p.kind in ("tree", "bush")]
            if pts:
                rows, cols = g.cell(*np.array([p.at[:2] for p in pts]).T)
                for p, r, c in zip(pts, rows, cols):
                    if lab[r, c] and p.kind == "tree":
                        trees[lab[r, c]].append(p)
                    if rim[r, c] and (p.kind == "bush" or p.height < 4):
                        fringe[zones[r, c]].append(p)
                for group in trees.values():
                    p = group[0]
                    self.wood(Piece("wood/" + p.name, "wood"), group, fringe[zones[g.cell(*p.at[:2])]])
        # Require a full clear square on uniform, dry paving. Exclude buildings, roads and planted points.
        size = int(math.sqrt(self.lim["bare"]) / t.step) + 1
        if size > min(g.shape):
            return
        for slot, paint in zip(t.slots, t.paint):
            if slot.kind not in ("concrete", "asphalt") or paint.max() < .98:
                continue
            clear = paint >= .98
            if self.sea is not None:
                clear &= t.h > self.sea
            for body in self.wet:
                clear[body.win] &= ~body.wet
            for box in self.solids.boxes:
                clear[g.window(*box)] = False
            for p in self.roads:
                r = p.width/2
                for x, y, _ in p.line:
                    clear[g.window(x-r, y-r, x+r, y+r)] = False
            # Summed-area table: one witness well inside the free area, per ground kind.
            m = np.pad(clear, ((1, 0), (1, 0))).cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32)
            rows, cols = np.nonzero(m[size:, size:] - m[:-size, size:] - m[size:, :-size] + m[:-size, :-size] == size**2)
            if len(rows):
                k = len(rows)//2
                x = float(g.origin[0] + (cols[k]+(size-1)/2)*t.step)
                y = float(g.origin[1] + (rows[k]+(size-1)/2)*t.step)
                p = Piece(_key(slot.kind, [(x, y)]), "surface", (x, y, self.ground(x, y)))
                self.add("bare", p, p.at, detail=f" (at least {(size*t.step)**2:g} m²)")


def _bounds_of_line(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])


# 1020p, REF-judged.md. Lower ends for lamps + sign posts + furniture + bikes + trees,
# both sides together per 100 m. No inference about legal spaces or time of day.
RATES = {"street": 11, "residential": 11, "centre": 15, "village": 11, "distributor": 9,
         "yard": 3, "works": 3, "road": 0, "lane": 0, "farm": 0, "motorway": 0, "track": 0}
RADII = (10, 50, 200)
_STREET = {"tree", "lamp", "sign", "give", "stop", "bench", "bin", "cabinet", "bollard", "bike", "bicycle", "post"}


@dataclass(frozen=True)
class Sample:
    piece: str
    eye: tuple
    direction: tuple
    seen: tuple              # counts by kind in each radius
    street: tuple            # visible street items in the verge corridor
    expected: tuple
    source: str


@dataclass
class Report:
    findings: list
    samples: list


def _blocked(eye, targets, edges, owners):
    """Intersect the open sight segments with opaque vertical faces, ignoring the target's own walls.

    Work in small batches to bound temporary memory even for a street in a dense town.
    """
    hidden = np.zeros(len(targets), bool)
    if not len(edges):
        return hidden
    x, y, z = eye
    ax, ay, bx, by, low, high, owner = edges.T
    ux, uy = bx-ax, by-ay
    ax, ay = ax-x, ay-y
    cross = ax*uy - ay*ux
    batch = max(1, 64000 // len(edges))
    for k in range(0, len(targets), batch):
        sl = slice(k, k+batch)
        dx, dy, dz = (targets[sl] - eye).T[:, :, None]
        det = dx*uy - dy*ux
        det[abs(det) < 1e-10] = np.nan
        t = cross / det
        s = (ax*dy - ay*dx) / det
        height = z + dz*t
        hidden[sl] = ((t > 0) & (t < 1) & (s >= 0) & (s <= 1) & (height > low) & (height < high)
                      & (owners[sl, None] != owner)).any(axis=1)
    return hidden


class _Views:
    def __init__(self, c):
        self.items = c.solids.items
        self.t = c.t
        self.targets = np.array([(x, y, z + min(1.65, p.height*.8))
                                 for p in self.items for x, y, z in [p.at]], float).reshape(-1, 3)
        faces = [(a[0], a[1], b[0], b[1], p.at[2], p.at[2]+p.height, k)
                 for k, p in enumerate(self.items) if p.kind in ("wall", "building") and p.outline
                 for a, b in _edges(p.outline)]
        self.edges = np.array(faces, float).reshape(-1, 7)
        self.lo = np.minimum(self.edges[:, :2], self.edges[:, 2:4])
        self.hi = np.maximum(self.edges[:, :2], self.edges[:, 2:4])

    def counts(self, eye, direction, width):
        x, y, z = eye
        dx, dy = self.targets[:, 0]-x, self.targets[:, 1]-y
        d2 = dx*dx + dy*dy
        ids = np.flatnonzero(d2 <= RADII[-1]**2)
        if not len(ids):
            return ({}, {}, {}), (0, 0, 0)
        # No sight line in one quadrant can hit a wall wholly in another.
        # Keep faces crossing a dividing axis on both sides.
        hidden = np.zeros(len(ids), bool)
        if len(self.edges):
            for east in (True, False):
                for north in (True, False):
                    mask = ((dx[ids] >= 0) == east) & ((dy[ids] >= 0) == north)
                    group = ids[mask]
                    if not len(group):
                        continue
                    a, b = dx[group], dy[group]
                    lo = (x + min(0., a.min()), y + min(0., b.min()))
                    hi = (x + max(0., a.max()), y + max(0., b.max()))
                    edges = self.edges[((self.lo <= hi) & (self.hi >= lo)).all(axis=1)]
                    hidden[mask] = _blocked(eye, self.targets[group], edges, group)
        if self.t:
            # Also reject a low target behind a hill. No view changes or Blender ray casts.
            t = np.arange(1, 17)[:, None] / 17
            heights = self.t.height(x+t*dx[ids], y+t*dy[ids])
            hidden |= (heights > z + t*(self.targets[ids, 2]-z) + .1).any(axis=0)
        ids = ids[~hidden]
        seen, street = [], []
        u, v, _ = direction
        for radius in RADII:
            group = ids[d2[ids] <= radius**2]
            seen.append(dict(Counter(self.items[i].kind for i in group)))
            street.append(sum(1 for i in group if self.items[i].kind in _STREET
                              and abs(u*dy[i] - v*dx[i]) <= width/2 + 8))
        return tuple(seen), tuple(street)


def _eyes(c, seed):
    segments, lengths = [], []
    total = 0.
    for road in c.roads:
        for a, b in zip(road.line, road.line[1:]):
            length = math.dist(a[:2], b[:2])
            if length:
                segments.append((road, a, b, length))
                total += length
                lengths.append(total)
    if not total:
        return []
    rng = random.Random(seed)
    eyes = []
    # One draw per equal length of network. Stable street order, no global random state.
    for i in range(100):
        s = (i + rng.random()) * total / 100
        k = bisect.bisect_right(lengths, s)
        road, a, b, length = segments[k]
        x, y, z = _mix(a, b, 1 + (s-lengths[k])/length)
        direction = ((b[0]-a[0])/length, (b[1]-a[1])/length, 0.)
        eye = (x, y, z+1.65)
        eyes.append((road, eye, direction))
    return eyes


def _sample(c, seed, rates):
    if seed not in c.eyes:
        c.eyes[seed] = _eyes(c, seed)
    if not c.eyes[seed]:
        return []
    views = _Views(c)
    samples = []
    for road, eye, direction in c.eyes[seed]:
        x, y, z = eye[0], eye[1], eye[2]-1.65
        seen, street = views.counts(eye, direction, road.width)
        kind = road.model or "street"
        rate = rates.get(kind, RATES.get(kind, 0))
        expected = tuple(rate * 2 * r / 100 for r in RADII)
        source = "supplied" if kind in rates else "1020p guess"
        samples.append(Sample(road.name, eye, direction, seen, street, expected, source))
        if all(n < c.lim["empty"] * want for n, want in zip(street, expected)):
            point = (x+direction[0]*5, y+direction[1]*5, z)
            counts = ", ".join(map(str, street))
            c.add("empty", road, point, eye=eye, detail=f" ({counts} within 10, 50 and 200 m, {source})")
    return samples


def prepare(place):
    """Share one unchanged place across comparisons. Prepare again after a terrain or plant edit."""
    return _Check(place, (), None)


def inspect(place=None, *, pieces=(), limits=None, seed=0, rates=None):
    """Findings for a real_place.Place or place_fit.Ready and any extra Piece records."""
    if place is not None and not isinstance(place, _Check) and getattr(pieces, "orchard", None) is not None:
        place = prepare(place)
    c = _Check(place, pieces, limits)
    c.standing()
    c.collisions()
    c.entrances()
    c.streets()
    c.repeats()
    c.rows()
    c.edges()
    c.areas()
    samples = _sample(c, seed, rates or {})
    return Report(c.found, samples)


def check(place=None, **options):
    """Just the findings. inspect also returns the 100 street views."""
    return inspect(place, **options).findings
