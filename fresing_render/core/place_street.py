"""Street pieces for a real_place.Place (1020b). Pure planning in local metres. See tasks/1020/STREET-API.md."""
from __future__ import annotations

import copy
import json
import math
import random
from importlib.util import find_spec
from pathlib import Path

import numpy as np

from . import area_pieces, car_park_cars, geo, mapdata, place_catalogue, real_place, real_shapes, real_tables, real_water
from . import road_junctions, roads, water, workshop, workshop_kinds, world_rules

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

    def hit(self, poly, own=None, bay=None):
        x, y, u, v = bounds = _bounds(poly)
        a, b, c, d = self.rect
        if x < a or y < b or u > c or v > d:
            return "outside"
        for key in self.keys(bounds):
            for (l, h, r, k), other, why in self.cells.get(key, ()):
                if why == own or why == bay or x > r or y > k or u < l or v < h:
                    continue
                if not _apart(poly, other):
                    return why
        return ""


def _crossings(grid, pl, by_id):
    for cross in pl.crossings:
        x, y = cross.at
        main = by_id.get(cross.through)
        if not main:
            grid.add(_box(x, y, 0, 24, 24), "crossing")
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
        grid.strip([p, street[1] if street else p], max(1.6, door.width+0.6), "doorway")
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


def broken_line(pattern, wide):
    """Use the junction maker's blocks and double lines on a straight approach too."""
    from . import road_look

    if pattern == "blocks":
        length, depth, gap = road_look.COUNTRIES["DE"].mark
    else:
        length, depth, gap = road_look.COUNTRIES["GB"].mark
    rows = (-.25, .25) if pattern == "double" else (0.,)
    n = max(1, int(wide / (length + gap)))
    u, v = depth / 2, min(length, wide) / 2
    return [[(x-u, y-v), (x+u, y-v), (x+u, y+v), (x-u, y+v)]
            for x in rows for y in ((k - (n-1)/2) * (length+gap) for k in range(n))]


class Support:
    """The actual ribbon under a foot. Cache face bounds only for roads we use."""
    def __init__(self, terrain, ribbons):
        self.t, self.ribbons = terrain, ribbons
        self.version = terrain.version
        self.bounds = {}

    def level(self, rid, x, y):
        if self.t.version != self.version:
            return None
        mesh = self.ribbons.get(rid)
        if mesh is None:
            return None
        if rid not in self.bounds:
            xy = mesh["co"][mesh["faces"], :2]
            self.bounds[rid] = (*xy.min(1).T, *xy.max(1).T)
        left, bottom, right, top = self.bounds[rid]
        near = (left <= x) & (bottom <= y) & (right >= x) & (top >= y)
        best = None
        for face in mesh["co"][mesh["faces"][near]]:
            ax, ay, az = face[0]
            for i in range(1, len(face)-1):
                bx, by, bz = face[i] - face[0]
                cx, cy, cz = face[i+1] - face[0]
                det = bx*cy - by*cx
                if abs(det) < 1e-12:
                    continue
                u = ((x-ax)*cy - (y-ay)*cx) / det
                v = ((y-ay)*bx - (x-ax)*by) / det
                if min(u, v, 1-u-v) >= -1e-8:
                    z = float(az + u*bz + v*cz)
                    best = z if best is None else max(best, z)
        return best

    def __call__(self, rid, x, y):
        x, y = np.atleast_1d(x, y)
        z = np.asarray(self.t.height(x, y), float)
        for i, (a, b) in enumerate(zip(x, y)):
            level = self.level(rid, a, b)
            if level is not None:
                z[i] = level
        return z


def _map(pl, source):
    """Use the tagged nodes from the same read as the fitted ways."""
    if source is None:
        return [], []
    loc = geo.Local(pl.lat, pl.lon)
    nodes = []
    if not isinstance(source, mapdata.MapData):
        source = mapdata.read(source)
    if source.tagged_nodes:
        x, y = loc.xy(*np.asarray([p for _, p, _ in source.tagged_nodes]).T)
        nodes = [(f"node/{k}", p, tags) for (k, _, tags), p in zip(source.tagged_nodes, zip(x.tolist(), y.tolist()))]
    ways = mapdata.MapData(source.of("road", "rail", "tree", "trees", "fence", "land"))
    xy = real_place._xy_all(ways, loc)
    return [(th, xy[id(th)]) for th in ways.things if xy[id(th)]], nodes


def _node_kind(tags):
    if tags.get("entrance") not in (None, "no") or "door" in tags:
        return "doorway"
    if tags.get("kerb") in ("lowered", "flush", "dropped", "rolled") or tags.get("highway") == "crossing":
        return "lowered kerb"
    if tags.get("barrier") in ("gate", "lift_gate", "swing_gate"):
        return "drive"
    if tags.get("public_transport") in ("platform", "stop_position") or tags.get("highway") == "bus_stop":
        return "stop_flag"
    if tags.get("traffic_sign") == "maxspeed" or tags.get("highway") == "speed_limit":
        return "speed"
    for tag in ("highway", "amenity", "barrier", "man_made", "advertising", "traffic_sign"):
        value = tags.get(tag)
        kind = {"street_lamp": "lamp", "give_way": "give", "stop": "stop", "bench": "bench",
                "bicycle_parking": "cycle_stand", "waste_basket": "bin", "waste_disposal": "bin",
                "bollard": "bollard", "street_cabinet": "cabinet", "manhole": "manhole", "drain": "drain",
                "shelter": "shelter", "poster": "poster", "parking": "parking", "parking_space": "bay"}.get(value)
        if kind:
            return kind


def _region(country):
    if find_spec(__package__ + ".place_region"):
        from . import place_region
        return place_region.for_country(country)
    return {"driving_side": "left" if country in ("GB", "IE", "JP", "AU", "UK") else "right"}


def _row(cls):
    return RULES["classes"].get(cls.removesuffix("_link"), RULES["classes"]["road"])


def _parking(tags, hand):
    side = "left" if hand > 0 else "right"
    for key in ("parking:", "parking:lane:", "parking:condition:"):
        for suffix in (side, "both"):
            if tags.get(key+suffix+":restriction") in ("no_parking", "no_stopping"):
                return "no"
            if key+suffix in tags:
                return tags[key+suffix]
    return tags.get("parking", "")


def _face(r, p):
    s, o, _, _ = r.locate(np.array([p[0]]), np.array([p[1]]), far=60)
    centre, tangent, _ = r.line().at(s)
    tx, ty = tangent[0]
    return float(s[0]), float(o[0]), math.atan2(ty, tx)


def _at(r, s, offset):
    xy = r.place([s], offset)[0]
    return xy, float(r.section([s], offset)[0])


def _gap(points, at):
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        if at <= length and length:
            return tuple(i+(j-i)*at/length for i, j in zip(a, b))
        at -= length


def _directed(tags, reverse):
    if not reverse:
        return tags
    # A mapped way can run counter to the fitted road it became part of.
    out = {":".join({"left": "right", "right": "left"}.get(t, t) for t in k.split(":")): v
           for k, v in tags.items()}
    if out.get("oneway") in ("yes", "1", "true", "-1"):
        out["oneway"] = "yes" if out["oneway"] == "-1" else "-1"
    return out


class _Plan:
    def __init__(self, pl, seed, amount, swept, keep_clear, edits, waters):
        self.t, self.seed = pl.terrain, seed
        self.factor = RULES["density"][amount.lower()]
        self.pieces, self.left = [], []
        self.edits = edits
        self.collect = None
        self.support = getattr(pl.raw, "support", None)
        self.rails = world_rules.rail_space(pl)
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
        self.junctions = road_junctions.junctions(self.t)
        for j in self.junctions:
            # Geo.core includes its own lamps, splitters and signs as well as the road.
            radius = j.geo().core
            g.add(_box(*j.at, 0, 2*radius, 2*radius), "junction")
        _crossings(g, pl, self.roads)
        _houses(g, pl.workshop, self.nearest)
        _swept(g, swept)
        for poly in keep_clear:
            g.add(poly, "reserved")
        raw = getattr(pl, "raw", None)
        for p, width, rail in getattr(raw, "strips", ()):
            g.strip(p, width+0.4, "rail" if rail else "drive or path")
        for st in self.t.stamps:
            if isinstance(st, area_pieces.Surface):
                g.add(st.outline, "yard")
                for at, wide in st.gaps:
                    p = _gap(list(st.outline)+[st.outline[0]], at)
                    if p:
                        self.access(p, wide, "lowered kerb")
            # 1015a supplies these stamps. Keep the 0863c planner usable on its own.
            if st.KIND == "garden":
                g.add(st.outline, "garden")
                for edge in st.edges:
                    g.strip(edge, st.thick, "hedge")
                if st.path:
                    g.strip(st.path, st.path_wide, "garden path")
                    self.access(st.path[-1], st.path_wide, "garden path")
                elif st.door:
                    self.access(st.door[:2], st.path_wide, "doorway")
            if st.KIND in ("bridge", "tunnel_mouth"):
                g.strip(st.points, 2*(st.half if st.KIND == "bridge" else st.road().edge+1), st.KIND)
            if isinstance(st, area_pieces.Fence) or st.KIND == "barrier":
                line = list(st.points) + ([st.points[0]] if st.closed else [])
                g.strip(line, getattr(st, "thick", 0.5), "fence")
                for at, wide, *_ in st.gates:
                    p = _gap(line, at)
                    if p:
                        self.access(p, wide, "gate")
        for layer in pl.scatter.layers:
            if layer.kind in ("broadleaf", "conifer"):
                pts = pl.scatter.layer_points(layer.id)
                for x, y in zip(pts["x"], pts["y"]):
                    g.add(_box(float(x), float(y), 0, 1.6, 1.6), "existing tree")
        self.wet = np.zeros(self.t.shape, bool) if pl.sea is None else self.t.h <= pl.sea
        if waters is None:
            waters = water.sync(self.t)
        for body in waters.bodies:
            self.wet[body.win] |= body.wet

    def restore(self):
        # Edits take precedence over suggestions, but cannot make a blocked route safe.
        for key, piece in sorted(self.edits.items()):
            if piece is None:
                continue
            x, y, *level = piece["place"]
            rid = piece.get("road", "")
            if not level:
                z = self.support(rid, x, y)[0] if self.support else self.t.height(x, y)
                piece = piece | {"place": [x, y, float(z)]}
            reserved = place_catalogue.reserved(piece["kind"], piece.get("profile", "default"), piece["size"])
            poly = _box(x, y, piece["turn"], *reserved)
            hit = self.blocked(poly, piece["kind"], rid, key, piece["size"][2], piece["place"][2])
            if hit:
                self.left.append(dict(id=key, why=str(hit)))
                continue
            self.pieces.append(dict(copy.deepcopy(piece), id=key))
            self.grid.add(poly, ("bay", key) if piece["kind"] == "bay" else "edited piece")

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

    def blocked(self, poly, kind, rid, key, height, z):
        rail = self.rails.hit(poly, height, z)
        if rail:
            return rail[0]
        on_road = kind in ("car", "van", "skip", "bay", "stop_line", "give_line")
        hit = self.grid.hit(poly, ("road", rid) if on_road else None, ("bay", key+"/bay"))
        if not hit:
            ox, oy = self.t.origin
            step = self.t.step
            a, b, c, d = _bounds(poly)
            if self.wet[int((b-oy)/step):math.ceil((d-oy)/step)+1, int((a-ox)/step):math.ceil((c-ox)/step)+1].any():
                hit = "water"
        return hit

    def put(self, key, kind, r, xy, z, angle, size, why, source="guess", **more):
        if self.collect is not None and key not in self.collect:
            return True
        if self.collect is None and key in self.edits:
            return False
        x, y = xy
        profile = self.info[r.id][2].get("profile", "default")
        if kind in place_catalogue.FURNITURE:
            more["profile"] = profile
        length, width = place_catalogue.reserved(kind, profile, size)
        if self.support:
            level = self.support.level(r.id, x, y)
            z = level if level is not None else self.t.height(x, y)
        piece = dict(id=key, kind=kind, road=r.id, place=[float(x), float(y), float(z)],
                     turn=float(angle), size=list(size), why=why, source=source, **more)
        if self.collect is not None:
            self.edits[key] = piece | self.collect.pop(key)
            return True
        poly = _box(x, y, angle, length+0.2, width+0.2)
        hit = self.blocked(poly, kind, r.id, key, size[2], z)
        if hit:
            if source == "sure":
                self.left.append(dict(id=key, why=str(hit)))
            return False
        self.grid.add(poly, ("bay", key) if kind == "bay" else "street piece")
        self.pieces.append(piece)
        return True

    def read(self, pl, source, quarter, country):
        ways, nodes = _map(pl, source)
        by_id, self.segments = {}, {}
        self.districts, self.info, self.mapped = {}, {}, {}
        self.requests = []
        self.profiles = {}
        self.country = (country or getattr(pl.raw, "country", "")).upper()
        for th, paths in ways:
            if th.kind == "road":
                by_id[th.id] = th, paths[0]
                drive = real_tables.PAINTED_SERVICE.get(th.tags.get("service"))
                row = real_tables.ROADS.get(th.what)
                if drive or (row and not row.kind):
                    width = real_water.metres(th.tags.get("width")) or drive or row.width
                    self.grid.strip(paths[0], min(40, max(width, 1))+0.6, "drive or path")
                elif len(paths[0]) >= 2:
                    # A single run often spans several differently tagged ways.
                    for q, _ in real_shapes.clip_line(paths[0], self.t.rect):
                        points = q.tolist()
                        for (x, y), (u, v) in zip(points, points[1:]):
                            bounds = min(x,u)-3, min(y,v)-3, max(x,u)+3, max(y,v)+3
                            for cell in self.grid.keys(bounds):
                                self.segments.setdefault(cell, []).append((x, y, u-x, v-y, th))
            if th.kind in ("trees", "tree", "fence"):
                line = paths[0]
                self.grid.strip(line if len(line) > 1 else [line[0]]*2,
                                {"tree": 3, "trees": 3, "fence": 0.6}[th.kind], th.kind)
            if th.kind == "land" and th.what in ("retail", "commercial", "industrial", "residential", "construction"):
                district = {"retail": "centre", "construction": "industrial"}.get(th.what, th.what)
                rings = [ring.tolist() for ring in paths]
                for key in self.grid.keys(_bounds(paths[0])):
                    self.districts.setdefault(key, []).append((rings, district))
        refs = {f.piece: f.thing for f in pl.facts if f.what == "width"}
        for r in self.roads.values():
            th, path = by_id.get(refs.get(r.id), (None, None))
            cls = th.what if th else RULES["fallback"].get(r.kind, r.kind)
            tags = {}
            if th:
                forward = np.subtract(r.points[-1], r.points[0])
                tags = _directed(th.tags, (path[-1]-path[0]) @ forward < 0)
            code = (self.country or r.country).upper()
            if code not in self.profiles:
                self.profiles[code] = _region(code)
            self.info[r.id] = cls, tags, self.profiles[code], quarter
        for key, p, tags in nodes:
            kind = _node_kind(tags)
            if kind in ("doorway", "lowered kerb", "drive"):
                self.access(p, 1.8 if kind == "doorway" else 3.5, kind)
            elif kind:
                near = self.nearest(p)
                if near:
                    r = near[0]
                    self.mapped.setdefault(r.id, []).append((key, p, tags, kind))
        # Reserve even stops we cannot draw yet before considering any furniture.
        for rid, points in self.mapped.items():
            r = self.roads[rid]
            for key, p, tags, kind in points:
                if kind in ("stop_flag", "shelter"):
                    s, o, a = _face(r, p)
                    hand = 1 if o > 0.1 else -1
                    xy, _ = _at(r, s, hand*r.half)
                    self.grid.add(_box(*xy, a, 17, 7), "bus stop")
                    self.want(key, kind, r, p)
                    if kind == "stop_flag" and tags.get("shelter") != "no":
                        self.want(key, "shelter", r, p, source="sure" if tags.get("shelter") == "yes" else "guess")

    def propose(self, pl):
        for rid, points in self.mapped.items():
            r = self.roads[rid]
            for key, p, tags, kind in points:
                if kind not in ("stop_flag", "shelter"):
                    self.mapped_piece(key, kind, r, p, tags)

        self.controls(pl)
        for r in self.roads.values():
            self.lamps(r)
        for r in self.roads.values():
            self.parked(r)
            self.furniture(r)

    def local(self, r, centre, tangent):
        """Class and side tags at a station. Ignore transverse roads and the far carriageway."""
        cls, tags = self.info[r.id][:2]
        px, py = centre
        tx, ty = tangent
        best = 9
        for x, y, dx, dy, th in self.segments.get((math.floor(px/10), math.floor(py/10)), ()):
            dd = dx*dx+dy*dy
            dot = tx*dx+ty*dy
            if dd == 0 or dot*dot < 0.7*dd:
                continue
            t = min(1, max(0, ((px-x)*dx+(py-y)*dy)/dd))
            d = (px-x-t*dx)**2 + (py-y-t*dy)**2
            if d < best:
                best = d
                cls, tags = th.what, _directed(th.tags, dot < 0)
        return cls, tags

    def want(self, key, kind, r, p, text="", source="sure"):
        self.requests.append(dict(id=key+"/"+kind, kind=kind, road=r.id, place=list(map(float, p)),
                                  text=text, source=source,
                                  ask=place_catalogue.street(kind, self.info[r.id][2].get("profile", "default"), text)))

    def mapped_piece(self, key, kind, r, p, tags):
        if kind in RULES["wanted"]:
            self.want(key, kind, r, p, tags.get("maxspeed", ""))
            return
        s, o, a = _face(r, p)
        hand = 1 if o > 0 else -1
        if kind == "bay":
            self.slot(r, key, s, hand, True, p)
            return
        if kind in ("give", "stop"):
            # A stop node on the centreline controls the approach to the nearer end.
            direction = -hand*self.drive(r) if abs(o) > 0.25 else (1 if s > r.line().length/2 else -1)
            direction = {"forward": 1, "backward": -1}.get(tags.get("direction"), direction)
            self.control(r, key, s, direction, kind, "sure")
            return
        size = self.size(r, kind)
        if abs(o) < r.half + size[1]/2:
            self.left.append(dict(id=key, why="in carriageway"))
            return
        if kind == "lamp":
            h = real_water.metres(tags.get("height"))
            if h and 2 <= h <= 20:
                size[2] = h
            a -= hand*math.pi/2
        z = r.section([s], o)[0] if abs(o) <= r.edge else self.t.height(*p)
        self.put(key, kind, r, p, z, a, size, "map point", "sure")

    def size(self, r, kind):
        if kind == "lamp":
            return [0.2, 0.2, _row(self.info[r.id][0])["height"]]
        if kind == "bin":
            return [0.72, 0.65, 1.05]  # refuse_more.wheeled, lid shut
        if kind == "bollard":
            return [0.20, 0.20, 0.75]
        return list(workshop_kinds.THINGS[kind])

    def drive(self, r):
        _, tags, profile, _ = self.info[r.id]
        side = tags.get("driving_side") or (profile["driving_side"] if self.country or r.country else r.drive)
        return 1 if side == "right" else -1

    def district(self, r, xy):
        cls, tags, _, quarter = self.info[r.id]
        if tags.get("landuse") in RULES["parking"] and tags["landuse"] != "hours":
            return tags["landuse"]
        for paths, district in self.districts.get(tuple(math.floor(v/10) for v in xy), ()):
            if sum(workshop._point_in(ring, *xy) for ring in paths) % 2:
                return district
        return quarter or ("industrial" if cls == "service" else "residential")

    def parked(self, r):
        if r.cycle:
            return
        if r.width < 5.35 or (r.width < 6.2 and r.markings != "none"):
            return
        rng = random.Random(f"{self.seed}/{r.id}/parking")
        preferred = rng.choice([-1, 1])
        stations = np.arange(rng.uniform(4.0, 7.0), r.line().length-3.5, 6.6)
        centres, tg, curvature = r.line().at(stations)
        offset = r.half-1.18
        heights = {hand: r.section(stations, hand*offset) for hand in (-1, 1)}
        marked = set()
        for i, (s, centre, (tx, ty), k) in enumerate(zip(stations, centres, tg, curvature)):
            if abs(k) > 0.026:
                continue
            cls, tags = self.local(r, centre, (tx, ty))
            if tags.get("junction") or cls in ("motorway", "trunk", "track") or cls.endswith("_link"):
                continue
            sides = {}
            for hand in (-1, 1):
                value = _parking(tags, hand)
                if value in ("no", "none", "separate", "no_parking", "no_stopping", "perpendicular", "diagonal"):
                    continue
                if value or (_row(cls).get("park") and r.kind in ("street", "yard")):
                    sides[hand] = value
            if len(sides) == 2 and r.width < 7.6:
                # One parking strip still leaves at least three metres for traffic.
                side = preferred if bool(sides[1]) == bool(sides[-1]) else (1 if sides[1] else -1)
                sides = {side: sides[side]}
            for hand, value in sides.items():
                bay = value in ("lane", "street_side", "lay_by", "marked", "bay")
                p = centre[0]-hand*ty*offset, centre[1]+hand*tx*offset
                if bay and hand not in marked:
                    self.want(r.id+f"/{hand}", "parking", r, p, source="guess")
                    marked.add(hand)
                self.slot(r, f"{r.id}/park/{hand}/{i}", s, hand, bay, p, heights[hand][i], math.atan2(ty, tx), tags)

    def slot(self, r, key, s, hand, bay, p, z=None, turn=None, tags=None):
        mapped = z is None
        if mapped:
            s, offset, turn = _face(r, p)
            z = r.section([s], offset)[0] if abs(offset) <= r.edge else self.t.height(*p)
            if abs(offset) < 1.1 or r.half-1.1 < abs(offset) < r.edge+1.1:
                self.left.append(dict(id=key, why="no room for bay"))
                return
        if tags is None:
            tags = self.info[r.id][1]
        oneway = tags.get("oneway")
        backwards = oneway == "-1" if oneway in ("yes", "1", "true", "-1") else hand*self.drive(r) > 0
        if backwards:
            turn += math.pi
        district = self.district(r, p)
        hours = RULES["parking"]
        chance = float(np.interp(self.hour, hours["hours"], hours[district]))
        rng = random.Random(f"{self.seed}/{key}")
        if bay:
            drawn = self.put(key+"/bay", "bay", r, p, z, turn, [6.35, 2.2, 0.004], "parallel bay",
                     "sure" if mapped else "guess")
            if not drawn:
                return
        if rng.random() >= min(0.98, chance*self.factor):
            return
        kind = "car"
        if 7 <= self.hour < 18 and rng.random() < (0.13 if district == "industrial" else 0.03):
            kind = "van" if rng.random() < 0.8 else "skip"
        if kind == "skip":
            size, more = [3.6, 2.04, 1.58], {}
        else:
            model = "van" if kind == "van" else rng.choices(*zip(*car_park_cars.MIX["low"]))[0]
            size = car_park_cars.SIZES[model]
            more = dict(model=model, colour=list(rng.choice(car_park_cars.COLOURS[kind])))
        self.put(key, kind, r, p, z, turn, size, f"{district}, {self.hour:g} h, " + ("bay" if bay else "kerb"),
                 **more)

    def furniture(self, r):
        cls, tags, _, _ = self.info[r.id]
        row = _row(cls)
        if r.kind not in ("street", "yard") or cls.endswith("_link") or tags.get("junction"):
            return
        # The trees form a row. Other pieces do not share its cadence.
        for kind, step, chance in (("tree", row.get("tree"), 0.83), ("bin", 41, 0.69),
                                   ("cabinet", 113, 0.64), ("bollard", 74, 0.62)):
            if not step or tags.get(kind) == "no":
                continue
            rng = random.Random(f"{self.seed}/{r.id}/{kind}")
            for hand in (-1, 1):
                stations = np.arange(rng.uniform(0.2, 0.8)*step, r.line().length-2, step)
                # Keep the walk clear. The cabinet, bin and tree stand behind it.
                outside = kind != "bollard"
                offset = hand*(r.edge + (2.1 if kind == "tree" else 0.6) if outside else r.half+0.38)
                centres = r.place(stations, offset)
                _, tg, _ = r.line().at(stations)
                heights = self.t.height(*centres.T) if outside or not r.walk else r.section(stations, offset)
                for i, (p, z, (tx, ty)) in enumerate(zip(centres, heights, tg)):
                    key = f"{r.id}/{kind}/{hand}/{i}"
                    if rng.random() >= chance*self.factor:
                        continue
                    a = math.atan2(ty, tx) + (math.pi if hand < 0 else 0)
                    if kind == "tree":
                        variant = random.Random(f"{self.seed}/{key}")
                        height = round(variant.uniform(5.3, 7.4), 2)
                        self.put(key, kind, r, p, z, variant.random()*math.tau, [4.4, 4.4, height],
                                 f"{cls}, {step} m row", variant=variant.randint(1, 12))
                    else:
                        self.put(key, kind, r, p, z, a, self.size(r, kind), f"beside {cls}")

    def control(self, r, key, s, direction, kind, source):
        if not 0 <= s <= r.line().length:
            return
        # direction = +1 when the driver follows the road's line.
        hand = -direction*self.drive(r)
        _, (tx, ty), _ = r.line().at(s)
        a = math.atan2(-direction*ty, -direction*tx)
        xy, z = _at(r, s, hand*(r.half+0.75))
        self.put(key+"/sign", kind, r, xy, z, a, [0.12, 0.92, 3.1], "incoming traffic", source)
        xy, z = _at(r, s, hand*r.half/2)
        profile = self.info[r.id][2]
        pattern = "solid" if kind == "stop" else profile.get("markings", {}).get("give_way", "teeth")
        self.put(key+"/line", kind+"_line", r, xy, z, a, [0.7 if pattern == "double" else 0.6, max(0.5, r.half-0.25), 0.004],
                 "approach marking", pattern=pattern)

    def controls(self, pl):
        for r in self.roads.values():
            tags = self.info[r.id][1]
            if tags.get("maxspeed"):
                self.want(r.id, "speed", r, r.points[0], tags["maxspeed"])
        for cross in pl.crossings:
            main = self.roads.get(cross.through)
            if not main:
                continue
            # A fitted junction already supplies its own controls and approach paint.
            fitted = any(math.dist(j.at, cross.at) < 1 for j in self.junctions)
            for rid, end, _ in cross.arms:
                if end < 0 or rid not in self.roads:
                    continue
                r = self.roads[rid]
                cls, tags, _, _ = self.info[rid]
                if r.kind not in ("street", "road") or cls in ("motorway", "trunk"):
                    continue
                key = f"{rid}/end/{end}"
                rng = random.Random(f"{self.seed}/{rid}/name")
                name = rng.choice(("Ash", "Brook", "Orchard", "Willow", "Mill", "Linden", "Birch", "Meadow"))
                self.want(key, "name", r, cross.at, name + rng.choice((" Lane", " Road", " Street")), "guess")
                if fitted or cross.signals:
                    continue
                if any(kind in ("give", "stop") and math.dist(p, cross.at) < 25
                       for _, p, _, kind in self.mapped.get(rid, ())):
                    continue
                oneway = tags.get("oneway")
                if (end == 0 and oneway in ("yes", "true", "1")) or (end == 1 and oneway == "-1"):
                    continue
                kind = "stop" if (self.country or r.country) == "US" and cross.kind != "roundabout" else "give"
                distance = main.edge+5.0 - math.dist(cross.at, r.points[0 if end == 0 else -1])
                s = distance if not end else r.line().length-distance
                self.control(r, key, s, 1 if end else -1, kind, "guess")

    def lamps(self, r):
        cls = self.info[r.id][0]
        row = _row(cls)
        mapped = [p for _, p, _, kind in self.mapped.get(r.id, ()) if kind == "lamp"]
        rng = random.Random(f"{self.seed}/{r.id}/lamp")
        side = -self.drive(r) if row["side"] == "right" else rng.choice((-1, 1))
        pitch = row["lamp"]
        stations = np.arange(pitch*rng.uniform(0.35, 0.65), r.line().length-2, pitch)
        xy, tg, _ = r.line().at(stations)
        offset = r.half + (0.45 if r.kerb_h else r.shoulder+0.4)
        heights = {h: r.section(stations, h*offset) for h in (-1, 1)}
        for i, ((x, y), (tx, ty)) in enumerate(zip(xy, tg)):
            local, here = self.local(r, (x, y), (tx, ty))
            if here.get("lit") in ("no", "disused") or (
                    not _row(local).get("lit", r.kind in ("street", "yard")) and here.get("lit") != "yes"):
                continue
            if row["side"] == "alternate":
                side *= -1
            for hand in (-1, 1) if row["side"] == "both" else (side,):
                p = x-hand*ty*offset, y+hand*tx*offset
                if any(math.dist(p, q) < pitch*0.8 for q in mapped):
                    continue
                slot = hand if row["side"] == "both" else 0
                self.put(f"{r.id}/lamp/{slot}/{i}", "lamp", r, p, heights[hand][i] if offset <= r.outer else self.t.height(*p),
                         math.atan2(-hand*tx, hand*ty), [0.2, 0.2, row["height"]], f"{cls}, {pitch} m")


def build(pl, *, seed=0, amount="usual", source=None, country="", quarter=None, hour=12,
          swept=(), keep_clear=(), edits=None, waters=None, placed=()):
    """An editable plan on Ready or Place in local metres. Both parsed maps and bytes include stops.

    Supply the maker's Water as waters to share its calculation. An edit is a whole replacement,
    a patch to a proposed piece, or None to remove it. Only the caller keeps the edits.
    """
    if not 0 <= hour < 24:
        raise ValueError("Give a local hour from 0 to just before 24")
    if quarter is not None and (quarter not in RULES["parking"] or quarter == "hours"):
        raise ValueError("Unknown quarter")
    if amount.lower() not in RULES["density"]:
        raise ValueError("Choose Few, Usual or Many")
    if hasattr(pl, "place"):
        country = country or pl.country
        waters = waters if waters is not None else pl.water.get("water")
        pl = pl.place
    if source is None:
        source = pl.raw.map
    changes = dict(edits or {})
    patches = {key: changes.pop(key) for key, p in list(changes.items()) if p is not None and
               not {"kind", "place", "turn", "size"}.issubset(p)}
    if waters is None:
        waters = getattr(pl.raw, "water", None)
    reserved = [*keep_clear, *world_rules.footprints(placed or getattr(pl.raw, "placed", ()))]
    with pl.terrain.still():
        plan = _Plan(pl, seed, amount, swept, reserved, changes, waters)
        plan.hour = hour
        plan.read(pl, source, quarter, country)
        if patches:
            # Recover a candidate before exclusions. Even a now blocked patch
            # has a position and can be returned with the actual reason.
            plan.collect = patches
            n = len(plan.requests)
            plan.propose(pl)
            plan.collect = None
            del plan.requests[n:]
            plan.left = [dict(id=key, why="no matching street piece") for key in sorted(patches)]
        plan.restore()
        plan.propose(pl)
    return dict(pieces=plan.pieces, left=plan.left, wanted=copy.deepcopy(RULES["wanted"]), requests=plan.requests)


def plan(pl, m=None, **options):
    """Just the drawable pieces, like place_land.plan."""
    return build(pl, source=m, **options)["pieces"]
