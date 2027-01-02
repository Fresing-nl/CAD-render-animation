"""Optional passes of Real place. All geometry is in the fitted square's metres.
The worker owns the result until the temporary scene has been built successfully.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import numpy as np

from . import extra_pieces as X, geo, place_land, place_things, real_shapes as P, roads, water

PARTS = dict(wear="Wear and wet ground", far="Distant buildings and woods", seams="Detailed joins",
             green="Trees and undergrowth", rivers="Rivers and falls", canals="Canals and locks",
             waters="Local water colours", moor="Moor brook", mountains="Mountain rock and snow", climbs="Mountain roads",
             ways="Footpaths and cycleways", tunnels="Inside tunnels", bridges="Long bridges",
             drives="Drives and front paths", outlines="Mapped building parts", worship="Places of worship")
DEFAULTS = frozenset(PARTS) - {"rivers", "ways", "moor"}
WORSHIP = {"church", "cathedral", "chapel", "mosque", "temple", "synagogue", "shrine", "monastery"}
HOMES = {"house", "detached", "semidetached_house", "terrace", "residential", "yes"}
PATHS = {"steps", "footway", "cycleway", "path", "pedestrian", "bridleway"}


def sacred(tags):
    return tags.get("building") in WORSHIP or tags.get("amenity") == "place_of_worship"


def available(kept):
    """Only scan a fetched map once. Changing a tick never changes the row layout."""
    result = getattr(kept, "_details", None)
    if result is not None:
        return result
    keys = {"wear"}
    if kept.far:
        keys.update(("far", "seams"))
    if kept.coast is not None:
        keys.add("waters")
    high = kept.heights is not None and np.ptp(kept.heights) > 25
    road = False
    for th in kept.map.things:
        tags = th.tags
        if th.kind == "road":
            if th.what in PATHS or any(k.startswith(("sidewalk", "cycleway")) for k in tags):
                keys.add("ways")
            if tags.get("bridge", "no") != "no":
                keys.add("seams")
                if th.points is not None:
                    a = np.asarray(th.points)
                    x, y = geo.Local(kept.square.lat, kept.square.lon).xy(*a.T)
                    if P.length(np.column_stack([x, y])) >= 90 or "bridge:structure" in tags or "bridge:movable" in tags:
                        keys.add("bridges")
            if tags.get("tunnel", "no") != "no" or tags.get("covered") == "yes":
                keys.update(("tunnels", "seams"))
            road |= th.what not in PATHS
        if th.kind == "building":
            if sacred(tags):
                keys.add("worship")
            keys.add("drives")
            if tags.get("building") in HOMES:
                keys.add("outlines")
        if th.kind == "building_part":
            keys.add("outlines")
        if th.kind in ("water", "sea", "coast", "river"):
            keys.add("waters")
        if th.kind == "river":
            if th.what == "stream":
                keys.add("moor")
            keys.add("canals" if th.what == "canal" else "rivers")
        if th.kind in ("land", "tree", "trees"):
            keys.add("green")
        if th.what == "quay":
            keys.add("seams")
        if th.kind == "terrain" and th.what in ("cliff", "ridge", "peak"):
            high = True
    if high:
        keys.add("mountains")
        if road:
            keys.add("climbs")
    if not road:
        keys.discard("drives")
    kept._details = frozenset(keys)
    return kept._details


@dataclass(frozen=True)
class Options:
    enabled: frozenset = DEFAULTS
    month: int = 6
    edits: dict = field(default_factory=dict)


@dataclass
class Mesh:
    name: str
    kind: str
    vertices: object
    faces: object
    finishes: object
    attrs: dict = field(default_factory=dict)
    body: str = ""


class _Nearby:
    """Small index for street samples, parcels and access points, in metres."""

    def __init__(self):
        self.bins = {}

    def add(self, point, value):
        key = tuple(math.floor(a/40) for a in point)
        self.bins.setdefault(key, []).append(value)

    def near(self, point, radius=40):
        a,b = np.floor((point-radius)/40).astype(int)
        c,d = np.floor((point+radius)/40).astype(int)
        for i in range(a,c+1):
            for j in range(b,d+1):
                yield from self.bins.get((i,j), ())


class Drawing:
    def __init__(self, rd, options, pattern_walls=()):
        self.rd, self.options = rd, options
        self.pl = pl = rd.place
        self.t = pl.terrain
        self.g = P.Grid.of(self.t)
        self.on = options.enabled
        self.local = geo.Local(pl.lat, pl.lon)
        self.map = pl.raw.map
        self.source = {(th.kind, th.id): th for th in self.map.things}
        self.ids = {f.piece: f.thing for f in pl.facts if f.thing}
        self.meshes, self.bridges, self.green, self.lights = [], [], [], []
        self.reaches, self.houses, self.canals, self.doors = {}, {}, {}, {}
        self.pattern_walls = pattern_walls
        self.wall_finishes = {}  # generated finishes before accepted or hand edits, for Take back
        self.skip, self.skip_roads, self.skip_houses = set(), set(), set()
        self.off = np.zeros(self.t.shape, bool)
        self.access = None
        self.sea = self.rocks = self.treeline = None
        self.edits = options.edits
        self.t.detail_far = "far" in self.on
        self.t.detail_wear = "wear" in self.on
        self.t.detail_seams = "seams" in self.on

    def note(self, name, reason):
        self.rd.notes.append(f"{name} – {reason}")

    def reserve(self, line, width, mask=None):
        q = np.asarray(line)[:, :2]
        r = width / 2 + self.t.step
        win = self.t.window(*(q.min(0)-r), *(q.max(0)+r))
        if win is not None:
            y, x = win
            origin = (self.t.origin[0]+x.start*self.t.step, self.t.origin[1]+y.start*self.t.step)
            grid = P.Grid(origin, self.t.step, self.off[win].shape)
            target = self.off if mask is None else mask
            target[win] |= np.isfinite(P.near(grid, q[:-1], q[1:], r))

    def waters(self):
        from . import river_data, river_shape, water_kinds as K
        pl = self.pl
        def colour(tags, width=0):
            what = K.what_of(tags)
            ground = ""
            if what == "stream" and "moor" in self.on:
                ground = " ".join(tags.get(key, "") for key in ("ground", "natural", "wetland", "substrate", "surface"))
            return K.guess(what, country=self.rd.country, lat=pl.lat, lon=pl.lon, ground=ground,
                           month=self.options.month, height=pl.zero, width=width)
        if pl.sea is not None and "waters" in self.on:
            self.sea = colour({"place": "sea"})
        for st in self.t.stamps:
            if not isinstance(st, (water.River, water.Lake, water.Pond)):
                continue
            river = isinstance(st, water.River)
            source = self.source.get(("river" if river else "water", self.ids.get(st.id)))
            tags = source.tags if source else ({"waterway": "river"} if river else {"water": "lake"})
            if "waters" in self.on and not st.look:
                pick = colour(tags, getattr(st, "width", 0))
                st.look = pick.text()
                self.note(st.id, K.words(pick))
            if not river:
                continue
            canal = tags.get("waterway") == "canal"
            if ("canals" if canal else "rivers") not in self.on:
                continue
            xy = np.asarray(st.points)
            key = source.id if source else st.id
            levels = st.water_levels()
            features = river_data.features_on(xy, self.map.of("water_feature"), self.local)
            features = [f for f in features if water.nearest(st, *f["xy"])[1] <= st.width/2+1]
            try:
                if canal:
                    self.canal(st, key, xy, levels, features, tags)
                else:
                    reach = river_shape.build(key, xy, levels, tags=tags, features=features,
                                              widths=np.full(len(xy), st.width), lake=st.meets,
                                              detail="normal", edits=self.edits)
                    if reach is None:
                        continue
                    self.reaches[st.id] = reach
                    for name, buf in reach.meshes.items():
                        self.meshes.append(Mesh(st.id+"/"+name, "river", buf["V"], buf["F"],
                                                "mud" if name == "bed" else "water",
                                                {k:v for k,v in buf.items() if k.startswith("fr_")}, st.id))
                self.reserve(xy, st.width)
            except ValueError as ex:
                self.note(key, ex)

    def canal(self, st, key, xy, levels, features, tags):
        from . import waterway_banks
        items, gates = [], []
        for f in features:
            what = f["tags"].get("waterway")
            pos = water.nearest(st, *f["xy"])[0]
            if what == "lock_gate":
                gates.append((pos, f["id"]))
            elif what in ("lock", "weir", "sluice", "pump") or f["tags"].get("lock") == "yes":
                items.append(dict(id=f["id"], kind=what or "lock", s=pos, tags=f["tags"]))
        gates.sort()
        for (a, name), (b, _) in zip(gates[::2], gates[1::2]):
            items.append(dict(id=name, kind="lock", s=(a+b)/2, length=b-a))
        plan = waterway_banks.build(key, xy, dict(tags, width=str(st.width)), country=self.rd.country,
                                    level=float(levels[0]), items=items, edits=self.edits)
        if plan.pieces:
            self.canals[st.id] = plan
            self.bank(plan, xy)
            self.rd.notes.extend(plan.notes)
            for p in plan.pieces:
                self.meshes.append(Mesh(p.name, "canal", p.vertices, p.faces, p.looks, body=st.id))

    def bank(self, plan, xy):
        """Meet the back of each coping or towpath without raising the bed."""
        t = self.t
        s = plan.section
        half = s.width/2
        outer = half+s.run+.46+1.6
        reach = outer+s.path+3*t.step
        win = t.window(*(xy.min(0)-reach), *(xy.max(0)+reach))
        if win is None:
            return
        y,x = win
        g = P.Grid((t.origin[0]+x.start*t.step,t.origin[1]+y.start*t.step),t.step,t.h[win].shape)
        dist, side = P.near(g, xy[:-1], xy[1:], reach, "side")
        path = (side > 0) | (s.style in ("town","venice","french"))
        end = outer+np.where(path,s.path,0.)
        self.off[win] |= dist <= end+t.step
        if not self.t.detail_seams:
            return
        stations = water._arc(xy)
        _, along = P.near(g, xy[:-1], xy[1:], reach, (stations[:-1], stations[1:]))
        z = np.interp(along, [a for a,b,h,k in plan.reaches]+[plan.reaches[-1][1]],
                      [h for a,b,h,k in plan.reaches]+[plan.reaches[-1][3]])
        weight = np.clip(2-(dist-end)/t.step,0,1)
        weight[dist < half+s.run] = 0.
        if self.pl.raw.quay is not None:
            weight[self.pl.raw.quay[win]] = 0.
        t.base[win] += weight*(z+s.freeboard-.08-t.base[win])
        t.refresh_all()

    def relief(self):
        from . import mountain_shape as MS, mountain_kinds as MK, mountain_walls as MW
        t = self.t
        if "mountains" not in self.on or np.ptp(t.base) < 25:
            return
        for st in t.stamps:
            if st.KIND == "road":
                self.reserve(st.points, st.edge*2)
        for q, w, _ in self.pl.raw.strips:
            self.reserve(q, w)
        for h in self.pl.raw.houses:
            y, x, mask = P.fill(self.g, [h.ring])
            self.off[y, x] |= mask
        if self.pl.raw.own is not None:
            self.off |= self.pl.raw.own > 0
        # The square has no survey outside its edge. Extend the last samples
        # for the filter only and taper all displacement to zero at the rim.
        stride = max(1, round(30/t.step))
        size = stride*t.step
        pad = math.ceil(120/size)+1
        z = np.pad(t.base[::stride, ::stride], pad, mode="edge")
        x0, y0 = np.asarray(t.origin)-pad*size
        kind, _, why = MK.guess(z, size, self.pl.lat, country=self.rd.country)
        shape = MS.Shape(MS.Measured(z, x0, y0, size), kind, self.pl.lat, month=self.options.month,
                         above_sea=self.pl.zero, sea=self.pl.sea, **self.pl.raw.relief)
        # Sample regional relief at up to two metres on large terrains.
        # The surveyed terrain and every road still keep their own grid.
        ratio = 1
        while t.step*ratio*2 <= 2 and max(t.shape) > 512*ratio+1 and all((n-1)%(2*ratio)==0 for n in t.shape):
            ratio *= 2
        sq = shape.square(t.rect, t.step*ratio)
        sample = np.s_[::ratio, ::ratio]
        off = self.off.copy()
        off[[0,-1], :] = off[:, [0,-1]] = True
        off = P.grow(off, math.ceil(6/t.step))
        sq.keep_clear(off[sample])
        x, y = sq.xy
        base = shape.m.grid(z, x[None, :], y[:, None])[0]
        delta = np.clip(sq.h-base, -4., 4.) * (1.-sq.off)
        sq.h[:] = t.base[sample] + delta
        self.treeline = shape.tree-self.pl.zero
        skin = MW.skin(shape, sq, MW.Fine())
        stones = MW.settle(MW.stones(shape, sq, most=8000), skin, sq)
        if skin is not None:
            delta -= skin.under
        white = (sq.cover["snow"]+sq.cover["ice"])*(1-sq.off)
        if ratio > 1:
            xx = t.origin[0]+np.arange(t.shape[1])[None,:]*t.step
            yy = t.origin[1]+np.arange(t.shape[0])[:,None]*t.step
            delta = sq.at(delta,xx,yy)
            white = sq.at(white,xx,yy)
        delta[off] = 0.
        t.base += delta
        bright = (white > .02) & ~off
        if bright.any():
            place_things._paint(t,bright,white[bright],{"snow":1.})
            self.off |= bright & (white > .7)
        t.refresh_all()
        self.rocks = (kind, skin, stones)
        self.note("Mountains", why)

    def bridge_road(self, plan):
        """Hide complete ground faces under the joint. The road alone stops short by one cell."""
        t = self.t
        for end in plan.ends():
            centre = np.mean(end["line"], axis=0)[:2]
            tangent = np.asarray(end["direction"])
            for r in roads.roads(t):
                if r.surface != "ribbon" or r.id in self.skip_roads:
                    continue
                xy = r.line().xy
                k = 0 if math.dist(xy[0], centre) < .01 else -1
                if math.dist(xy[k], centre) >= .01:
                    continue
                delta = xy[1 if k == 0 else -2] - xy[k]
                if delta @ tangent < .999 * np.linalg.norm(delta):
                    continue
                half = min(r.half, end["width"]/2) - roads.HIDE_IN
                reach = half + 3*t.step
                win = t.window(*(centre-reach), *(centre+reach))
                if win is None:
                    continue
                x, y = t.grid(win)
                u, v = tangent
                along = (x-centre[0])*u + (y-centre[1])*v
                across = (y-centre[1])*u - (x-centre[0])*v
                under = (abs(across) <= half) & (abs(along) <= 2*t.step)
                under &= (along <= .01) | r.cover(x, y, roads.HIDE_IN)
                under &= abs(t.h[win] - end["level"]) < .25
                hide = under[:-1,:-1] & under[1:,:-1] & under[:-1,1:] & under[1:,1:]
                if hide.any():
                    t.channel("fr_road_openings")[win][:-1, :-1][hide] = 1

    def bridge_paths(self, plan):
        """Taper a raised walk onto dry ground at each end of the deck."""
        deck = plan.deck
        inner = deck.road/2+deck.guard+deck.plane
        for end, contact in enumerate(plan.ends()):
            origin = np.mean(contact["line"], axis=0)[:2]
            along = np.array(contact["direction"])
            across = np.array([-along[1], along[0]])
            top = contact["level"]+.13-contact["crossfall"]*deck.road/2
            for sign in (-1,1):
                line = origin+np.linspace(0,6,13)[:,None]*along
                sides = line[:,None,:]+sign*np.array([inner,inner+deck.foot])[None,:,None]*across
                x,y = sides.reshape(-1,2).T
                z = self.t.height(x,y).reshape(-1,2)
                if np.max(abs(z-top)) > .85:
                    continue
                weight = np.linspace(0,1,len(line))[:,None]
                heights = np.maximum(top*(1-weight)+(z+.03)*weight, z+.03)
                heights[0] = top
                # Return the two exposed edges into the verge. The deck's
                # top is fixed even if the water-side shoulder slopes away.
                top_row = np.column_stack((x,y,heights.ravel()))
                low_row = np.column_stack((x,y,np.minimum(z,heights).ravel()-.12))
                co = np.vstack((top_row,low_row))
                n = len(top_row)
                faces = []
                for i in range(0,n-2,2):
                    faces.extend([face[::sign] for face in (
                        (i,i+2,i+3,i+1), (i,i+n,i+n+2,i+2), (i+1,i+3,i+n+3,i+n+1))])
                faces.append((n-2,2*n-2,2*n-1,n-1)[::sign])
                self.meshes.append(Mesh(f"{plan.key}/walk/{end}/{sign}", "way",co,faces,"concrete"))
                self.reserve(sides.mean(1),deck.foot)

    def crossings(self):
        from . import bridge_place, tunnel_ways
        if "bridges" in self.on:
            for plan in bridge_place.of_place(self.pl, country=self.rd.country, edits=self.edits):
                if plan.reason:
                    self.note(plan.key, plan.reason)
                    continue
                b = next(b for b in self.pl.bridges if b.id == plan.key)
                old = [s for s in self.t.stamps if isinstance(s, X.Bridge) and
                       np.allclose([s.points[0], s.points[-1]], [b.points[0], b.points[-1]], atol=1)]
                self.skip.update(s.id for s in old)
                self.bridges.append(plan)
                if self.t.detail_seams and not plan.deck.water:
                    self.bridge_road(plan)
                    if plan.deck.foot:
                        self.bridge_paths(plan)
                self.reserve(b.points, max(b.width, 2 * plan.deck.half) + 6.)
            self.rd.extras.covered({plan.key for plan in self.bridges})
        if "tunnels" not in self.on:
            return
        for tun in self.pl.tunnels:
            if tun.rail:
                continue
            q = np.asarray(tun.points)
            ends = [next((s for s in self.t.stamps if isinstance(s, X.TunnelMouth)
                          and np.linalg.norm(np.asarray(s.points[-1])-p) < 1), None) for p in q[[0,-1]]]
            z = [st.levels[-1] if st else float(self.t.height(*p)) for st,p in zip(ends,q[[0,-1]])]
            s = water._arc(q)
            line = np.column_stack((q, np.interp(s, [0,s[-1]], z)))
            plan = tunnel_ways.build(tun.source, line, tun.tags, self.t.height, country=self.rd.country,
                                     mouths=ends, edits=self.edits)
            if plan.reason:
                self.note(tun.source, plan.reason)
                continue
            self.skip.update(st.id for st in ends if st)
            self.reserve(q, tun.width)
            # Match the rail and road face hider. The terrain stays editable
            # and the opening survives a save and a tile refresh.
            for cut in plan.cuts:
                win = self.t.window(*(cut.min(0)-self.t.step), *(cut.max(0)+self.t.step))
                if win is None:
                    continue
                x, y = self.t.grid(win)
                mask = P.inside(cut, x+self.t.step/2, y+self.t.step/2)
                self.t.channel("fr_road_openings")[win][mask] = 1
                self.off[win] |= mask
            self.lights.extend(plan.lights)
            for p in plan.parts:
                faces = np.split(p.loops, np.cumsum(p.counts)[:-1])
                self.meshes.append(Mesh(p.name, "tunnel", p.co, faces, p.material))

    def under_climb(self, plan):
        # The regular ribbon hider knows only the old road width. The new
        # paving can widen along a bend. Hide whole cells inside its shoulders.
        t = self.t
        a, b = plan.xy[:-1], plan.xy[1:]
        width = np.minimum(plan.sides[-1].edge, plan.sides[1].edge) + 1.15
        reach = width.max()+t.step
        win = t.window(*(plan.xy.min(0)-reach), *(plan.xy.max(0)+reach))
        if win is None:
            return
        y, x = win
        grid = P.Grid((t.origin[0]+x.start*t.step, t.origin[1]+y.start*t.step), t.step, t.h[win].shape)
        dist, edge = P.near(grid, a, b, reach, (width[:-1],width[1:]))
        inside = dist < edge
        xx, yy = t.grid(win)
        for i, sign in ((0,1),(-1,-1)):
            u, v = plan.tangent[i]
            inside &= sign*((xx-plan.xy[i,0])*u+(yy-plan.xy[i,1])*v) >= -.01
        hide = inside[:-1,:-1] & inside[:-1,1:] & inside[1:,:-1] & inside[1:,1:]
        t.channel("fr_road_openings")[win][:-1,:-1][hide] = 1

    def runway_lines(self):
        """Scenery only. Never infer numbers, thresholds or a taxi route."""
        for th in self.map.of("land"):
            if th.what != "runway" or len(th.rings) != 1 or th.tags.get("markings") == "no":
                continue
            if th.tags.get("surface") not in {"asphalt", "concrete"}:
                continue
            ring = np.column_stack(self.local.xy(*np.asarray(th.rings[0]).T))
            c, s, a, b, d, e = P.box_of(ring)
            if d - a < e - b:
                c, s, a, b, d, e = -s, c, b, -d, e, -a
            length, width = d - a, e - b
            if not (18 <= width <= 85 and 300 <= length <= 6500 and length >= 8 * width):
                continue
            if abs(P.area(ring)) < .995 * length * width:
                continue
            # Space stations from the mapped midpoint so cropping the place
            # does not restart the dashes. Test complete quads at the edge.
            mid = (a + d) / 2
            u = np.arange(math.ceil(a - mid) + 1, math.floor(d - mid))
            lo, hi = self.t.rect[:2], self.t.rect[2:]
            vertices, faces = [], []
            for v, half, centre in ((b + 1, .225, False), (e - 1, .225, False), ((b + e)/2, .45, True)):
                stations = u[(u + 15) % 60 < 30] if centre else u
                x = mid + stations[:, None] + np.array([0, 1, 1, 0])
                y = v + np.array([-half, -half, half, half])
                xy = np.stack((c*x - s*y, s*x + c*y), axis=2)
                keep = ((xy >= lo) & (xy <= hi)).all(axis=(1, 2)) & P.inside(ring, *xy.transpose(2, 0, 1)).all(axis=1)
                points = xy[keep].reshape(-1, 2)
                if len(points):
                    faces.extend((len(vertices) + np.arange(len(points))).reshape(-1, 4))
                    vertices.extend(np.column_stack((points, self.t.height(*points.T) + .025)))
            if faces:
                self.meshes.append(Mesh(th.id + "/lines", "runway", vertices, faces, "white"))
                self.note(th.id, "The runway edge lines and centre dashes are a guess")

    def at_pavement(self, q):
        """Trim a plain, nearly perpendicular dead end to the walk or to the asphalt on roads without kerbs."""
        end = q[0]
        nearby = self.street_index().near(end, 3)
        best = min(nearby, key=lambda a: np.linalg.norm(end-a[0]), default=None)
        if best is None:
            return q
        origin, u, _, edge, _kerb = best
        if np.linalg.norm(end-origin) > 1.6:
            return q
        normal = np.array([-u[1], u[0]])
        offsets = (q-origin) @ normal
        if abs(offsets[0]) > .1:
            return q
        outside = np.flatnonzero(abs(offsets) >= edge)
        if not len(outside):
            return q
        i = outside[0]
        if abs((q[i]-end) @ u) > .15*edge:
            return q
        a, b = offsets[i-1:i+1]
        cut = q[i-1] + (q[i]-q[i-1]) * ((math.copysign(edge, b)-a)/(b-a))
        j = i + int(np.linalg.norm(q[i]-cut) < .1)
        if j >= len(q) or np.linalg.norm(q[-1]-cut) < 1:
            return q
        return np.vstack([cut, q[j:]])

    def roads(self):
        from . import road_edges, road_mountain, ways_small
        if "wear" in self.on:
            self.runway_lines()
        t = self.t
        rows = []
        sections = {}

        def section(name):
            # One map way can enter the square twice or split at a junction.
            sections[name] = index = sections.get(name, 0) + 1
            return name if index == 1 else f"{name}/section/{index}"

        walks = {}
        if "ways" in self.on:
            from collections import Counter
            ends = Counter(tuple(p) for _, line, _, _ in self.pl.raw.walks for p in line[[0, -1]])
            for name, q, tags, width in self.pl.raw.walks:
                name = section(name)
                walks[name] = (q, width)
                if tags.get("highway") in {"path", "footway"} and not any(
                        k in tags for k in ("bridge", "tunnel", "footway", "crossing", "layer")):
                    if ends[tuple(q[0])] == 1:
                        q = self.at_pavement(q)
                    if ends[tuple(q[-1])] == 1:
                        q = self.at_pavement(q[::-1])[::-1]
                # The cut line may have only two vertices over a long, uneven bank.
                if tags.get("highway") != "steps":
                    a, b = P.cut_segments(q[:-1], q[1:], 2.)
                    q = np.vstack([a,b[-1]])
                z = t.height(*q.T) + .035
                rows.append(dict(id=name, tags=tags, line=np.column_stack([q,z]).tolist(), width=width))
        steep = "climbs" in self.on and np.ptp(t.base) > 25
        portals = _Nearby()
        for tun in self.pl.tunnels:
            for endpoint in (tun.points[0],tun.points[-1]):
                portals.add(endpoint,endpoint)
        for r in roads.roads(t):
            name = self.ids.get(r.id)
            source = self.source.get(("road", name))
            if not source:
                continue
            q = np.asarray(r.points)
            tags = source.tags
            if steep and not any(r.joins) and not any(
                    np.linalg.norm(q[i]-p) < 1 for i in (0,-1) for p in portals.near(q[i], 1)):
                x, y = q.T
                span = np.maximum(abs(t.height(x+9,y)-t.height(x-9,y)), abs(t.height(x,y+9)-t.height(x,y-9)))
                if np.max(span) > 3.6:
                    try:
                        plan = road_mountain.fit(dict(id=name, line=q.tolist(), tags=tags, width=r.width),
                                                 t.height, country=self.rd.country, edits=self.edits)
                        parts = list(road_edges.pieces(plan, edits=self.edits))
                    except ValueError as ex:
                        self.note(name, ex)
                    else:
                        if parts:
                            self.under_climb(plan)
                            self.skip_roads.add(r.id)
                            self.reserve(plan.xy, r.width+4)
                            for p in parts:
                                self.meshes.append(Mesh(p.name, "climb", p.vertices, p.faces, p.material))
                            continue
            if "ways" in self.on and any(k.startswith(("sidewalk","cycleway")) for k in tags):
                ln = r.line()
                rows.append(dict(id=section(name), tags=tags, width=r.width,
                                 line=np.column_stack([ln.xy, r.z_centre(ln.s)]).tolist()))
        if rows:
            plan = ways_small.build(rows, country=self.rd.country, edits=self.edits)
            self.paving(plan, "way")
            made = {p["id"] for p in plan["pieces"]}
            if made.intersection(walks):
                # Restore the ground only under successful replacements. A
                # refused path still needs its paint, also at a crossing.
                fallback = walks.keys() - made
                keep = None
                if fallback:
                    from . import real_place
                    keep = np.zeros(t.shape, bool)
                    for name in fallback:
                        real_place.mark_walk(t, keep, *walks[name])
                for cells, shares in self.pl.raw.under_walks:
                    if keep is not None:
                        restore = ~keep[cells]
                        cells = tuple(a[restore] for a in cells)
                        shares = shares[:, restore]
                    t.paint[:, cells[0], cells[1]] = shares
                t.refresh_all()
            for p in plan["pieces"]:
                self.reserve(p["line"], p["width"])

    def paving(self, plan, kind):
        for row in plan["left_out"]:
            reason = row["reason" if kind == "way" else "why"]
            if reason == "span over 60 m to 1035e":
                reason = "The span is over 60 m. Only a separate bridge can carry this path"
            self.note(row["id"], reason)
        for p in plan["pieces"]:
            m = p["mesh"]
            vertices = np.asarray(m["verts"], float)
            if kind == "drive" and len(vertices):
                x,y = vertices[:,:2].T
                vertices[:,2] = np.maximum(vertices[:,2], self.t.height(x,y)+.028)
            self.meshes.append(Mesh(p["id"], kind, vertices, m["faces"], m["materials"]))

    def street_index(self):
        if hasattr(self, "_samples"):
            return self._samples
        streets = roads.roads(self.t)
        samples = _Nearby()
        for r in streets:
            ln = r.line()
            s = np.linspace(0,ln.length,max(2,math.ceil(ln.length/3)+1))
            centres, tangent, _ = ln.at(s)
            for p, u, z in zip(centres, tangent, r.z_centre(s)):
                samples.add(p, (p, u, z, r.edge, r.kerb_h))
        self._samples = samples
        return samples

    def entrance(self, h, building):
        """Where k guessed a door, use an exposed bay facing the street.
        Pass that same threshold to the front path, before l draws the wall."""
        from . import building as B
        centre = h.ring.mean(0)
        nearby = list(self.street_index().near(centre, 48))
        if not nearby:
            return
        origin = min(nearby, key=lambda a: np.linalg.norm(a[0]-centre))[0]
        if np.linalg.norm(origin-centre) < .1:
            return
        aim = (origin-centre)/np.linalg.norm(origin-centre)
        candidates, old = [], []
        for part in building.parts:
            if part.base != 0:
                continue
            for w, (a,b) in zip(part.walls,B.wall_edges(part)):
                if not w.rows or w.role in ("joint","yard"):
                    continue
                edge = np.subtract(b,a)
                length = np.linalg.norm(edge)
                if length < 1:
                    continue
                normal = np.array([edge[1],-edge[0]])/length
                row = w.rows[0]
                margin = min(w.margin,.25*length)
                for i, letter in enumerate(row):
                    if letter == "D":
                        old.append((w,i))
                    if letter not in "DWH" or normal@aim < .7:
                        continue
                    u = (margin+(i+.5)*(length-2*margin)/len(row))/length
                    point = a+u*edge
                    distance = np.linalg.norm(point-origin)
                    candidates.append((distance, point, w, i))
        if not old or not candidates:
            return
        _, point, wall, slot = min(candidates,key=lambda item:item[0])
        for w,i in old:
            w.rows[0] = w.rows[0][:i]+"W"+w.rows[0][i+1:]
            w.role = "side"
        wall.rows[0] = wall.rows[0][:slot]+"D"+wall.rows[0][slot+1:]
        wall.role = "front"
        self.doors[h.thing.id] = point.tolist()

    def home_bays(self, h, building, room, walls):
        """Use the mapped pattern on the Workshop walls. A move, a redraw
        and a change of finish must all keep the openings with their wall."""
        from . import building as B
        if len(building.parts) != 1 or len(room.nodes) != len(h.ring):
            return
        edges = B.wall_edges(building.parts[0])
        for i, (a, b) in enumerate(edges):
            # The parts maker can pick a different first corner.
            j = int(np.argmin(np.linalg.norm(h.ring - a, axis=1)))
            k = (j + 1) % len(h.ring)
            if np.linalg.norm(h.ring[j] - a) > .01 or np.linalg.norm(h.ring[k] - b) > .01:
                continue
            wall = walls.get((room.nodes[j], room.nodes[k]))
            if wall is None:
                continue
            length = math.dist(a, b)
            bays = [[(o.u0 + o.u1) / (2 * length), o.u1 - o.u0, o.z0, o.z1, o.kind]
                    for o in B.openings(building, building.parts[0], i)
                    if o.kind in ("window", "door") and o.storey >= 0]
            if building.made:
                # The map supplies a single entrance. A catalogue back door
                # has no corresponding access on this plot.
                if building.parts[0].walls[i].role != "front":
                    bays = [bay for bay in bays if bay[-1] != "door"]
                # Keep the neighbourhood's brick colour when the design has
                # no matching Workshop tone. Do not turn every custom shade red.
                look = building.looks["wall"]
                finish = {"brick brown": "brick brown", "brick yellow": "brick yellow",
                          "brick white": "brick_white", "brick red": "brick red"}.get(look)
                if look.split()[0] in {"render_rough", "render_smooth"}:
                    finish = "plaster"
                if finish:
                    self.wall_finishes[wall.id] = finish
                    # Map finishes and edits already written for fitting win.
                    if not wall.material:
                        wall.material = finish
            if bays and wall.id not in self.pattern_walls and not wall.more.get("front_openings"):
                wall.more["place_bays"] = bays
            else:
                wall.more.pop("place_bays", None)

    def mapped_street(self, homes, rooms, walls):
        """Use numbered fronts on the actual plots. Keep the Workshop shell
        and fall back to its mapped bays where the plot cannot fit a design."""
        import zlib
        from . import building as B, building_gen, building_rows
        street = building_rows.Street()
        fitted = []
        for h in homes:
            target = self.doors.get(h.thing.id)
            if target is None:
                continue
            mid = (h.ring + np.roll(h.ring, -1, axis=0)) / 2
            front = int(np.argmin(np.linalg.norm(mid - target, axis=1)))
            floors = max(1, round(h.eaves / 3))
            height = h.eaves / floors
            number = zlib.crc32(str(h.thing.id).encode()) % 999999937
            try:
                b = building_gen.make("detached", number, outline=h.ring.tolist(), fronts=[front],
                                      fixed=dict(storeys=floors, h=height, ground_h=height, plinth=0))
            except B.BuildingError:
                continue
            if len(b.parts) != 1 or len(b.parts[0].outline) != len(h.ring):
                continue
            b.level = h.level
            street.buildings.append(b)
            fitted.append(h)
        if not fitted:
            return
        building_rows.finish_street(street, varied=True)
        for h, b in zip(fitted, street.buildings):
            part = b.parts[0]
            doors = [(i, o) for i in range(len(part.walls)) for o in B.openings(b, part, i)
                     if part.walls[i].role == "front" and o.kind == "door" and o.storey == 0]
            if len(doors) != 1:
                continue
            i, door = doors[0]
            a, end = B.wall_edges(part)[i]
            point = a + np.subtract(end, a) * ((door.u0 + door.u1) / (2 * math.dist(a, end)))
            if math.dist(point, self.doors[h.thing.id]) > math.dist(a, end):
                continue
            self.doors[h.thing.id] = point.tolist()
            self.home_bays(h, b, rooms[h.id], walls)

    def buildings(self):
        from . import real_parts
        from .building_kinds import worship
        if not {"outlines","worship"} & self.on:
            return
        parts = self.map.of("building_part") if "outlines" in self.on else []
        relations = {key: th for th in self.map.of("building_relation")
                     for role,key in th.members if role == "outline"}
        # Bin the projected centres once, including large plots in each cell they cover.
        bins = {}
        for th in parts:
            if th.rings and len(th.rings[0]) >= 3:
                xy = self.local.xy(*np.mean(th.rings[0], axis=0))
                bins.setdefault(tuple(np.floor(np.asarray(xy)/50)), []).append((xy,th))
        homes = []
        rooms = {r.id: r for r in self.pl.workshop.rooms}
        walls = {(w.a, w.b): w for w in self.pl.workshop.walls}
        for h in self.pl.raw.houses:
            source = h.thing
            if h.fits or h.how == "box":
                continue
            dress = "worship" in self.on and sacred(source.tags)
            home = ("outlines" in self.on and source.tags.get("building") in HOMES and not sacred(source.tags)
                    and h.yard is None and 25 <= h.area <= 350 and h.height <= 15)
            if not bins and not dress and not home:
                continue
            low, high = h.ring.min(0), h.ring.max(0)
            a,b = np.floor(low/50).astype(int)
            c,d = np.floor(high/50).astype(int)
            near = [p for i in range(a,c+1) for j in range(b,d+1)
                    for xy,p in bins.get((i,j), ()) if np.all(low <= xy) and np.all(xy <= high)]
            try:
                if near:
                    building = real_parts.from_map(source, near, self.local, relation=relations.get(source.id),
                                                   country=self.rd.country, edits=self.edits)
                elif home:
                    # Keep the fitted footprint, roof and editable walls.
                    tags = dict(source.tags)
                    tags.setdefault("height", h.height)
                    tags.setdefault("building:levels", max(1, min(round(h.eaves / 3), int(h.eaves / 2.5))))
                    tags.setdefault("roof:shape", "gabled" if h.roof == "pitched" else h.roof)
                    tags.setdefault("roof:height", h.height - h.eaves)
                    outline = dict(id=source.id, rings=[h.ring.tolist()], tags=tags)
                    building = real_parts.make(outline, [], country=self.rd.country, edits=self.edits)
                elif dress:
                    building = None
                else:
                    continue
                if building and building.parts:
                    self.entrance(h, building)
                    if home and not near:
                        homes.append(h)
                        self.home_bays(h, building, rooms[h.id], walls)
                        continue
                if dress:
                    drew = worship.draw(outline=h.ring.tolist(), tags=source.tags, country=self.rd.country,
                                        parts=building or (), solid=real_parts.solid, level="full", edits=self.edits)
                elif building and building.parts:
                    drew = real_parts.draw(building)
                else:
                    continue
                pack = drew.whole()
                if not len(pack.V) or not np.isfinite(pack.V).all():
                    continue
            except ValueError as ex:
                self.note(source.id, ex)
                continue
            self.houses[source.id] = (pack, h.level, drew if dress else None)
            self.skip_houses.add(h.id)
            if building:
                self.rd.notes.extend(building.left_out)

        self.mapped_street(homes, rooms, walls)

    def hidden_parts(self):
        ws = self.pl.workshop
        rooms = set(self.skip_houses)
        nodes = {n for room in ws.rooms if room.id in rooms for n in room.nodes}
        walls = {w.id for w in ws.walls if w.a in nodes and w.b in nodes}
        return rooms | walls

    def drives(self):
        from . import place_forecourt, ground_wear
        if "drives" not in self.on:
            return
        streets = roads.roads(self.t)
        if not streets:
            return
        # The back garden does not include the strip from door to pavement.
        # Fit that strip in the street frame, stopping before either neighbour.
        samples = self.street_index()
        houses, drives = _Nearby(), _Nearby()
        for h in self.pl.raw.houses:
            houses.add(h.ring.mean(0), h)
        for key, q, tags, width in self.pl.raw.drives:
            drives.add(q.mean(0), (key, q, tags, width))
        for h in self.pl.raw.houses:
            if getattr(h, "plot_parts", None):
                continue
            q = h.ring
            centre = q.mean(0)
            nearby = list(samples.near(centre, 48))
            if not nearby:
                continue
            points = np.array([item[0] for item in nearby])
            i = np.argmin(np.sum((points-centre)**2,axis=1))
            origin, u, z, edge, kerb = nearby[i]
            v = np.array([-u[1],u[0]])
            if (centre-origin)@v < 0:
                v = -v
            depth = (q-origin)@v
            gap = depth.min()-edge
            if not 1.5 < gap < 28:
                continue
            left, right = min((q-origin)@u)-1, max((q-origin)@u)+1
            if right-left > 90:
                continue
            base = origin+edge*v
            front = [base+left*u, base+right*u]
            back = v*(max(depth)-edge+.3)
            plot = np.array([*front,front[1]+back,front[0]+back])
            garden = self.rd.extras.by_house.get(h.id)
            lot = dict(id=h.thing.id, plot=plot.tolist(), street=np.array(front).tolist(), building=q.tolist(),
                       tags=h.thing.tags, street_z=float(self.t.height(*base))+.02+kerb, level=h.level)
            lot["blocked"] = [other.ring.tolist() for other in houses.near(centre, 65)
                              if other is not h and np.all(other.ring.max(0) >= plot.min(0))
                              and np.all(other.ring.min(0) <= plot.max(0))]
            lot["drives"] = []
            rect = (left, 0, right, max(depth)-edge+.3)
            for key, line, tags, width in drives.near(centre, 60):
                axes = np.stack((u,v))
                for clipped, _ in P.clip_line((line-base)@axes.T, rect):
                    lot["drives"].append(dict(id=key, line=(base+clipped@axes).tolist(), width=width, tags=tags))
            if h.thing.id in self.doors:
                lot["door"] = self.doors[h.thing.id]
            elif garden:
                lot["door"] = garden.door[:2]
            # An editable path belongs to its garden, even when it is the
            # only feature on an open lawn. Reserve its width before fitting
            # a drive so the forecourt cannot pave a second path over it.
            if garden and garden.path:
                a, b = np.asarray(garden.path)
                if h.thing.id in self.doors:
                    door = np.asarray(lot["door"])
                    if np.linalg.norm(door - a) < np.linalg.norm(b - a) and (b - door) @ v < 0:
                        a = door
                        garden.path = (tuple(a.tolist()), garden.path[-1])
                        garden.door = (*garden.path[0], *garden.door[2:])
                dx, dy = b - a
                side = np.array([-dy, dx]) * (garden.path_wide / (2 * math.hypot(dx, dy)))
                lot["blocked"].append(np.array([a-side, b-side, b+side, a+side]).tolist())
                lot["door_path"] = True
            plan = place_forecourt.build(lot, country=self.rd.country, edits=self.edits, detail="normal")
            if not plan["ends"]:
                continue
            self.paving(plan, "drive")
            if self.access is None:
                self.access = np.zeros_like(self.off)
            # Wear marks cover only wheel tracks and scuffs. Keep growth off
            # the full paved footprint, including aprons wider than the lane.
            for piece in plan["pieces"]:
                if "line" in piece:
                    self.reserve(piece["line"], piece["width"], self.access)
                elif piece["kind"] in {"apron", "playground", "farmyard", "forecourt", "drop_off",
                                       "delivery", "square", "filling", "margin"}:
                    rings = [np.asarray(r) for r in piece["rings"]]
                    y, x, mask = P.fill(self.g, rings)
                    self.access[y, x] |= mask
            for mark in plan["marks"]:
                line = np.asarray(mark["line"])[:,:2]
                self.reserve(line, mark["width"])
                if "wear" in self.on:
                    ground_wear._stroke(self.t,self.t.channel(ground_wear.TRACE),line,mark["width"],.65)

        # The later street planner needs just the approaches. The full
        # plant exclusion mask also covers roadside rock and bridge work.
        if self.access is not None:
            self.off |= self.access

    def plants(self):
        from . import green_plan
        t, rd = self.t, self.rd
        place_things._clear(t, rd.scatter, self.off, True)
        if "green" not in self.on or not self.map.of("land"):
            return
        patches = green_plan.plan(self.pl, self.map, country=rd.country, region=rd.region or None,
                                  waters=rd.water.get("water"), treeline=self.treeline, month=self.options.month,
                                  excluded=self.off, edits=self.edits)
        if not patches:
            return
        used = np.zeros(t.shape,bool)
        x0,y0,x1,y1 = t.rect
        # Index a patch once. Only expand tiles the patch touches, with the
        # same 11 m halo as _grow. Keep at most a small budget of full masks.
        cells = {}
        budget = 32 * 1024**2
        for p in patches:
            if "runs" in p:
                mask = place_land.mask(t, p)
                used |= mask
                if p.get("shares"):
                    place_things._paint(t, mask, np.ones(mask.sum()), p["shares"])
                if p["kind"] != "scatter" or not mask.any():
                    continue
                rows, cols = np.nonzero(mask)
                lo = np.array([cols.min(),rows.min()])*t.step
                hi = np.array([cols.max(),rows.max()])*t.step
                if mask.nbytes <= budget:
                    p = dict(p, _mask=mask)
                    budget -= mask.nbytes
            else:
                lo = hi = np.asarray(p["place"][:2])-[x0,y0]
            a,b = np.maximum(0,np.floor((lo-11)/100).astype(int))
            c,d = np.floor((hi+11)/100).astype(int)
            for j in range(b,d+1):
                for i in range(a,c+1):
                    cells.setdefault((j,i),[]).append(p)
        place_things._clear(t, rd.scatter, used, False)
        for (j,i), local in sorted(cells.items()):
            x,y = x0+100*i, y0+100*j
            if x >= x1 or y >= y1:
                continue
            bounds = (x,y,min(x+100,x1),min(y+100,y1))
            level = "normal" if np.hypot(x+50,y+50)<60 else "far"
            self.green.extend(green_plan.expand(t, local, bounds=bounds, level=level, edits=self.edits))
        t.refresh_all()
