"""Plan one garden, in metres. No scene objects or saved state. See tasks/1015/LIFE-API.md."""
from __future__ import annotations

import json
import math
import random
import zlib
from functools import lru_cache
from pathlib import Path

from manifold3d import CrossSection as Region, FillRule, JoinType, OpType

from . import barrier_kinds as BK, fence_rules

RULES = json.loads(Path(__file__).with_name("garden_life_rules.json").read_text(encoding="utf-8"))
SIZE = RULES["size"]

# Families in 1015c with more than one recipe name. These are exact choices,
# unlike a substitute for something that the catalogue does not yet have.
_ALIASES = {
    "town_bike": "bike", "sport_bike": "bike", "old_bike": "bike",
    "lamp": "garden_lamp", "bucket": "bucket_spade", "planks": "planks_sheet",
    "tools": "tool", "sand_heap": "heap", "stones": "stone_pallet",
}
_CHOICES = {k: {"kind": k.split("_")[0], "pose": "lean"} for k in _ALIASES if k.endswith("_bike")}
_CHOICES.update(tools={"pose": "lie"}, ladder={"pose": "lie"}, bowl={"style": "bowl"})


def _seed(*values):
    return zlib.crc32(json.dumps(values, separators=(",", ":")).encode())


def _map_points(ring, origin):
    # Quantise only the seed inputs. Retain the surveyed coordinates in the plan.
    return [(round(x+origin[0], 5) or 0., round(y+origin[1], 5) or 0.) for x, y in ring]


def _points(ring):
    return [(float(x), float(y)) for x, y in ring]


def _region(ring):
    return Region([ring], FillRule.EvenOdd) if len(ring) >= 3 else Region()


def _union(parts):
    return Region.batch_boolean(list(parts), OpType.Add)


def _edges(ring):
    return [(a, b) for a, b in zip(ring, ring[1:] + ring[:1]) if math.dist(a, b) > 1e-6]


def _angle(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def _at(origin, turn, x, y):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return origin[0] + x*c - y*s, origin[1] + x*s + y*c


@lru_cache(maxsize=1024)
def _rectangle(turn, w, d):
    return Region.square((w, d), True).rotate(turn)


def _box(p, turn, w, d):
    return _rectangle(turn, w, d).translate(p)


def _line(points, width):
    """Stroke, including its ends and the outside of each bend."""
    r = width / 2
    cap = Region.circle(r, 16)
    parts = [cap.translate(p) for p in points]
    for a, b in zip(points, points[1:]):
        if a != b:
            parts.append(_box(_mid(a, b), _angle(a, b), math.dist(a, b), width))
    return _union(parts)


def _mid(a, b):
    return ((a[0]+b[0])/2, (a[1]+b[1])/2)


def _bound(ring, turn):
    x, y, u, v = _region(ring).rotate(-turn).bounds()
    return _at((0, 0), turn, (x+u)/2, (y+v)/2), u-x, v-y


def _closest(p, edge):
    a, b = edge
    x, y = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((p[0]-a[0])*x + (p[1]-a[1])*y)/(x*x+y*y)))
    return a[0]+t*x, a[1]+t*y


def _near_edge(p, ring):
    return min(_edges(ring), key=lambda e: math.dist(p, _closest(p, e)))


def _inward(ring, edge):
    area2 = sum(a[0]*b[1] - b[0]*a[1] for a, b in _edges(ring))
    return _angle(*edge) + (180 if area2 < 0 else 0)


def _contains(space, shape):
    # Tolerate rounding at coincident edges in metres. An area tolerance alone
    # admits a triangular overhang at the corner of a rotated footprint.
    outside = shape - space
    return outside.is_empty() or (outside.area() < 1e-6 and outside.offset(-1e-7).is_empty())


_FAMILIES = [
    "town_bike sport_bike old_bike", "shed garage carport greenhouse playhouse dog_house",
    "chair bench deck_chair broken_chair", "table workbench", "pot bucket bowl",
    "swing slide trampoline sandpit", "scooter tricycle", "IBC water_butt wheelie_bin",
    "PALLET planks stones rubble_bag", "CONTAINER container_40 site_hut tank_container",
    "PALLET broken_pallet fish_boxes blocks", "steel_coil reel rope_coil", "skip basket big_bag",
]


def _nearest(name, available):
    if available is None or name in available:
        return name
    # Prefer the same family, then a matching word, then a similar envelope.
    family = next((s.split() for s in _FAMILIES if name in s.split()), [])
    words = set(name.lower().split("_"))

    def distance(k):
        dims = SIZE.get(k, (1, 1, 1))
        error = sum(abs(math.log(a/b)) for a, b in zip(SIZE.get(name, (1, 1, 1)), dims))
        return k.lower() != name.lower(), k not in family, -len(words.intersection(k.lower().split("_"))), error, k
    return min(available, key=distance, default=name)


@lru_cache(maxsize=2048)
def _model(catalogue, name, size, picks, form):
    """THINGS-API shares a mesh across wear, colour and numbers of the same form."""
    ask = catalogue.ask(name, size=size, number=form, wear=0., **dict(picks))
    info = catalogue.info(ask)
    local = _region(info.outline)
    keep = _union(_region(r) for r in info.free) if info.free else None
    return ask, info.height, local, local.bounds(), keep


class _Plot:
    """One free-space polygon for the two layouts. Never test just corners or centres."""

    def __init__(self, ring, number, blocked, paths, edits, available, substitutes=None, choices=None, map_origin=(0, 0)):
        self.land = _region(ring) - _union(_region(r) for r in blocked)
        self.free = self.land
        self.edits = edits or {}
        self.catalogue = available if hasattr(available, "things") else None
        self.available = self.catalogue.things() if self.catalogue else available
        self.substitutes = substitutes or {}
        self.choices = choices or {}
        self.models = {}
        self.clearances = []
        self.seed = _seed(number, _map_points(ring, map_origin))
        self.out = dict(things=[], zones=[], notes=[], wanted=[])
        for points, width in paths:
            self.reserve("path", _line(_points(points), width))

    def zone(self, kind, shape):
        if not shape.is_empty():
            self.out["zones"].append(dict(kind=kind, rings=[r.tolist() for r in shape.to_polygons()]))

    def reserve(self, kind, shape, *, inside=False):
        self.zone(kind, shape if inside else shape ^ self.land)
        self.free = self.free - shape

    def put(self, key, kind, p, turn, size, why, wear, *, ring=None, sure=False, moved=False, align=None):
        if key in self.edits and not moved:
            return False
        number = self.edits[key]["number"] if moved else zlib.crc32(key.encode(), self.seed)
        name = kind
        # A recipe word such as "lamp" keeps its garden meaning when a street model has that id.
        if self.available is None or kind not in self.available or _ALIASES.get(kind) in self.available:
            name = _ALIASES.get(kind, kind)
        if (self.available is None and kind in self.substitutes) or (
                self.available is not None and name not in self.available):
            if kind not in self.out["wanted"]:
                self.out["wanted"].append(kind)
            if self.available is not None and not self.available:
                return False
            name = self.substitutes.get(kind)
            if self.available is not None and name not in self.available:
                name = self.catalogue.nearest(kind) if self.catalogue else _nearest(kind, self.available)

        options = self.choices.get(key, self.choices.get(kind, {}))
        if moved:
            saved = self.edits[key]
            options = saved.get("ask", saved.get("choices", options))
        # A map ring is authoritative, even if the nearest model is rectangular.
        ask = None
        clearance = None
        if ring is not None:
            shape = _region(ring)
        elif self.catalogue:
            # A failed fit tries several positions of exactly the same item.
            # Resolve its dimensions and its free side just once on this plot.
            cache_key = (key, tuple(size))
            if cache_key not in self.models:
                spec = self.available[name]
                allowed = getattr(spec, "choices", {})
                picks = tuple((k, v) for k, v in options.items() if v in allowed.get(k, ()))
                form = number % max(1, getattr(spec, "forms", 1))
                self.models[cache_key] = _model(self.catalogue, name, tuple(size), picks, form)
            ask, height, local, (x, y, u, v), keep = self.models[cache_key]
            # Keep the contact plane, even for an asymmetric or fixed-size substitute.
            if align == "back":
                p = _at(p, turn, 0, size[1]/2-v)
            elif align == "front":
                p = _at(p, turn, 0, -size[1]/2-y)
            size = (u-x, v-y, height)
            shape = local.rotate(turn).translate(p)
            if keep is not None:
                clearance = keep.rotate(turn).translate(p)
                if not _contains(self.free, clearance):
                    return False
        else:
            shape = _box(p, turn, *size[:2])
        if shape.is_empty() or not _contains(self.free, shape):
            return False
        thing = dict(id=key, kind=name, requested=kind, place=p, turn=turn, size=tuple(size),
                     number=number, wear=wear, why=why, confidence="sure" if sure else "guess",
                     outline=ring if ring is not None else shape.to_polygons()[0].tolist())
        if ring is not None:
            thing["original_pose"] = (*p, turn)
        if ask is not None:
            thing["ask"] = dict(ask, number=number, wear=round(wear, 3), size=list(ask["size"]))
            if name == "shed" and options.get("colour"):
                thing["ask"]["colour"] = options["colour"]
        elif options:
            thing["choices"] = options.copy()
        if clearance is not None:
            self.reserve("clearance", clearance, inside=True)
            self.clearances.append(clearance)
        self.out["things"].append(thing)
        self.free = self.free - shape
        return True

    def restore(self):
        for key, t in sorted(self.edits.items()):
            if t is None:
                continue
            ring = None
            if "original_pose" in t:
                x, y, turn = t["original_pose"]
                ring = [_at(t["place"], t["turn"]-turn, a-x, b-y) for a, b in t["outline"]]
            size = t.get("ask", {}).get("size", t["size"]) if self.catalogue else t["size"]
            if not self.put(key, t["requested"], tuple(t["place"]), t["turn"], size, "moved by user",
                            t["wear"], ring=ring, sure=True, moved=True):
                self.out["notes"].append(f"{key} no longer fits at the user's position")
            else:
                for attr in ("tiers", "seam", "colour"):
                    if attr in t:
                        self.out["things"][-1][attr] = t[attr]


def _household(seed, country, home, street, tidy, way, previous, holiday):
    """1015p A–J. The caller passes the two previous primary keys in street order."""
    local = RULES["countries"].get(country, RULES["countries"]["default"])
    homes = RULES["homes"]
    home = {"terrace": "row", "semidetached_house": "semi", "farm": "rural",
            "apartments": "flat", "cottage": "rural"}.get(home, home)
    profile = homes.get(home, homes["detached"])
    ways = list(RULES["ways"])
    block = random.Random(_seed(street, country))
    rng = random.Random(seed)
    weights = [a*b for a, b in zip(local["weights"], profile["weights"])]
    weights[block.randrange(9)] *= 1.4
    if len(previous) >= 2 and previous[-1] == previous[-2]:
        weights[ways.index(previous[-1])] *= .25
    others = sum(weights[:-1])
    weights[-1] = others*.65/.35 if holiday else min(weights[-1], others/99)
    primary = way or rng.choices(ways, weights)[0]
    weights[ways.index(primary)] = 0
    if primary in ("very tidy", "holiday home"):
        weights[ways.index("neglected")] = 0
    mix = rng.choices(ways, weights)[0] if rng.random() < .25 else None
    level = rng.uniform(*RULES["ways"][primary]["tidy"])
    level += {"Tidy": .2, "Usual": 0, "Messy": -.2}[tidy]
    family = dict(way=primary, mix=mix, tidy=min(1., max(0., level)),
                  money=.55*block.random()+.45*rng.random(), age=round(block.uniform(1, 26)*rng.uniform(.1, 2)),
                  paving=block.choice(["stone", "brick", "concrete"]), collection_day=block.randrange(7),
                  boundary_height=block.choice([1.2, 1.5, 1.8]), bins=rng.randint(1, 3))
    return family, {**profile, "bike": local["bike"]}


def _house_choices(plot, family, country):
    """The palette belongs to the collection area, the selection to this address."""
    bins = RULES["bins"]
    scheme = country
    if scheme not in bins["streams"]:
        scheme = bins["like"].get(country, "NL")
        palette = "UK" if scheme == "GB" else scheme
        plot.out["notes"].append(f"Estimated bins for {country or 'unknown country'} using the {palette} palette")
    code = "uk" if scheme == "GB" else scheme.lower()
    rng = random.Random(_seed(plot.seed, "bins"))
    first, *others = bins["streams"][scheme]
    rng.shuffle(others)
    streams = family.setdefault("bin_streams", [first, *others])
    for i, waste in enumerate(streams):
        plot.choices[f"wheelie_bin/{i}"] = dict(country=code, waste=waste,
            lid="full" if rng.random() < .28*(1-family["tidy"]) else "shut")
    rng = random.Random(_seed(plot.seed, "shed"))
    wall = rng.choice(("wood", "wood", "wood", "metal", "brick"))
    plot.choices["shed"] = dict(wall=wall, colour=rng.choice(RULES["shed_finishes"][wall]),
                                roof=rng.choice(("gable", "mono", "flat")),
                                door="open" if rng.random() < .35 else "shut")


def _drive(plot, frontage, point, building):
    """A car-width rectangle ending squarely on the street, never over the plot edge."""
    if len(frontage) != 2 or math.dist(*frontage) < 2.8:
        return None
    a, b = frontage
    end = _closest(point, frontage)
    if min(math.dist(end, a), math.dist(end, b)) < 1.4:
        return None
    drive = _box(_mid(end, point), _angle(end, point), math.dist(point, end), 2.8) - building
    return drive if drive.area() > 1 and _contains(plot.free, drive) else None


def _records(buildings, land):
    """Use one outline per building. Enrich a register footprint with an explicit map use."""
    rows = []
    for b in buildings:
        if not isinstance(b, dict):
            b = dict(kind=b.thing.tags.get("building", b.thing.what), outline=b.ring, id=b.thing.id,
                     height=b.height)
        if b.get("status") in ("demolished", "withdrawn", "proposed") or b.get("part"):
            continue
        shape = _region(b["outline"])
        if (shape ^ land).is_empty():
            continue
        source = b.get("source", "map")
        rank = {"bag": 0, "register": 0, "3dbag": 1, "map": 2, "osm": 2}.get(source.lower(), 3)
        rows.append((rank, str(b["id"]), dict(b, source=source), shape))

    accepted = []
    for _, key, b, shape in sorted(rows, key=lambda row: row[:2]):
        for other, area in accepted:
            if key != str(other["id"]) and (area ^ shape).area() < .6*(area + shape).area():
                continue
            if other["kind"] in ("unknown", "yes", "outbuilding", "roof"):
                other.update(kind=b["kind"], use_source=b["source"])
            if not other.get("height") and b.get("height"):
                other.update(height=b["height"], height_source=b["source"])
            break
        else:
            accepted.append((b, shape))
    return accepted


def _mapped(plot, buildings, frontage):
    """Use a register record or a projected real_houses.House. Never guess a use from area alone."""
    kinds = set()
    for b, shape in _records(buildings, plot.land):
        name = {"garages": "garage"}.get(b["kind"], b["kind"])
        key = "map/" + str(b["id"])
        ring = _points(b["outline"])
        if name not in ("garage", "shed", "carport", "greenhouse"):
            kinds.add("unknown")
            plot.land = plot.land - shape
            plot.free = plot.free - shape
            plot.out["notes"].append(f"{key} kept clear, building use uncertain")
            continue
        kinds.add(name)
        if key in plot.edits:
            continue
        turn = _angle(*max(_edges(ring), key=lambda edge: math.dist(*edge)))
        if name in ("garage", "carport") and len(frontage) == 2 and math.dist(*frontage) > 0:
            edge = min(_edges(ring), key=lambda e: math.dist(_mid(*e), _closest(_mid(*e), frontage)))
            turn = _inward(ring, edge)
        p, w, d = _bound(ring, turn)
        if not plot.put(key, name, p, turn, (w, d, b.get("height") or SIZE[name][2]),
                        b["source"], .25, ring=ring, sure=b.get("confidence", "sure") == "sure"):
            plot.out["notes"].append(f"{key} conflicts with the plot or a reserved way")
            plot.free = plot.free - shape
            plot.land = plot.land - shape
        else:
            thing = plot.out["things"][-1]
            thing.update(source=b["source"], use_source=b.get("use_source", b["source"]),
                         height_confidence="sure" if b.get("height") else "guess")
            for attr in ("year", "height_source"):
                if attr in b:
                    thing[attr] = b[attr]
    return kinds


def _drives(plot, frontage):
    for t in plot.out["things"]:
        if t["requested"] in ("garage", "carport"):
            drive = _drive(plot, frontage, t["place"], _region(t["outline"]))
            if drive is None:
                plot.out["notes"].append(f"No clear drive to {t['id']}")
            else:
                plot.reserve("drive", drive)


def _garage(plot, frontage, rng):
    if len(frontage) != 2 or math.dist(*frontage) < 4:
        return
    a, b = frontage
    turn = _angle(a, b)
    if (_box(_at(_mid(a, b), turn, 0, .1), turn, .1, .1) ^ plot.land).is_empty():
        a, b = b, a
        turn = _angle(a, b)
    kind = "carport" if rng.random() < .25 else "garage"
    w, d, h = SIZE[kind]
    sides = [w/2+.35, math.dist(a, b)-w/2-.35]
    rng.shuffle(sides)
    for x in sides:
        for length in (5., 6.):
            p = _at(a, turn, x, length+d/2)
            drive = _drive(plot, frontage, p, _box(p, turn, w, d))
            if drive is not None and plot.put("garage", kind, p, turn, (w, d, h), "off the street", .2):
                plot.reserve("drive", drive)
                return


def _walk(space, door, gate):
    """Prefer a straight run, then a dogleg. Look round corners of a concave plot as well."""
    def clear(a, b):
        strip = _box(_mid(a, b), _angle(a, b), math.dist(a, b), .9)
        return _contains(space, strip)
    if clear(door, gate):
        return [door, gate]
    # At a slant to an edge the very end of the paving is cut to the boundary.
    margin = space.offset(-.48, JoinType.Miter)
    edges = [e for r in margin.to_polygons() for e in _edges(_points(r))]
    if not edges:
        return []
    def entry(p):
        return min((_closest(p, e) for e in edges), key=lambda a: math.dist(p, a))
    start, end = entry(door), entry(gate)
    if max(math.dist(door, start), math.dist(gate, end)) > 1.1:
        return []
    if not clear(door, start) or not clear(end, gate):
        return []
    if clear(start, end):
        return [door, start, end, gate]
    # Shortest visible chain through inset vertices.
    pending = {p: math.inf for p, _ in edges}
    pending[end] = math.inf
    pending[start] = 0.
    paths = {start: [door, start]}
    while pending:
        p = min(pending, key=pending.get)
        cost = pending.pop(p)
        if not math.isfinite(cost):
            break
        if p == end:
            return paths[p] + [gate]
        for q, old in pending.items():
            new = cost + math.dist(p, q)
            if new < old and clear(p, q):
                pending[q] = new
                paths[q] = paths[p] + [q]
    return []


def _shed(plot, ring, door, rng, wealth, openings, inset):
    scale = .68 + .46*wealth
    w, d, h = SIZE["shed"]
    w, d = round(w*scale*5)/5, round(d*scale*5)/5
    # Keep a 1.5 m strip at ground openings, including space for the eaves.
    keep = _union(_line(segment, 3.4) for segment in openings)
    # Try both edges at each far corner, then the sides.
    corners = []
    for edge in _edges(ring):
        turn = _inward(ring, edge)
        for end in edge:
            along = 1 if end == edge[0] else -1
            if turn != _angle(*edge):
                along *= -1
            p = _at(end, turn, along*(w/2+inset), d/2+inset)
            corners.append((math.dist(door, p)*rng.uniform(.8, 1.2), p, turn))
    for _, p, turn in sorted(corners, reverse=True):
        if math.dist(p, door) < 3 or not (keep ^ _box(p, turn, w, d)).is_empty():
            continue
        apron = _box(_at(p, turn, 0, d/2+.6), turn, 1.2, 1.2)
        if _contains(plot.free, apron) and plot.put("shed", "shed", p, turn+180, (w, d, h), "far corner", rng.random()*.6):
            plot.reserve("apron", apron)
            return


def _boundaries(ring, door, frontage, fences, country, season, origin, neighbourhood, year, street, plot_number):
    """Normalise raw lines, Barrier objects and dictionary records for the same reader."""
    if fences is None:
        front = _near_edge(door, ring)
        edges = _edges(ring)
        back = max(edges, key=lambda e: math.dist(door, _mid(*e)))
        open_edge = front if math.dist(door, _closest(door, front)) < .1 else None
        fences = [dict(points=edge, place="street" if edge == front else "back" if edge == back else "side")
                  for edge in edges if edge != open_edge and set(edge) != set(frontage)]
    out = []
    for line in fences:
        if hasattr(line, "points"):
            row = vars(line)
        elif isinstance(line, dict):
            row = line
        else:
            row = dict(points=line, style="hedge")
        points = _points(row["points"])
        if len(points) < 2:
            continue
        coords = _map_points(points, origin)
        # A local outline can recur at every house. With map coordinates a
        # shared line already has a stable identity from either direction.
        key = min(coords, coords[::-1])
        seed = _seed("fence", key, plot_number) if plot_number else _seed("fence", key)
        number = row.get("number", seed & 0x7fffffff)
        word = row.get("style", row.get("kind"))
        fraction = (number % 2**32) / 2**32
        side = row.get("place", "side")
        defaults = {}
        if word is None and side in ("front", "street", "side", "between neighbours", "water", "back"):
            defaults = fence_rules.choose(country, neighbourhood, side, year, number, street)
            style = defaults["style"]
        else:
            style = BK.of_word(word, fraction) if word is not None else BK.pick(country, side, fraction)
        if not style:
            continue
        spec = BK.kinds()[style]
        gates = tuple(sorted(tuple(g) for g in row.get("gates", ())))
        height = .15 if str(word).lower() == "kerb" else defaults.get("height", spec.high)
        out.append(dict(points=points, closed=row.get("closed", False), style=style, number=number,
                        details=row.get("details", defaults.get("details", {})),
                        age=row.get("age", defaults.get("age", BK.AGE)), season=row.get("season", season), gates=gates,
                        width=row.get("width") or spec.wide, height=row.get("height", height)))
    return out


def _segments(fence):
    line = fence["points"]
    if fence["closed"]:
        line = line + line[:1]
    start = 0.
    for a, b in zip(line, line[1:]):
        length = math.dist(a, b)
        if length > 1e-6:
            yield a, b, start, length
            start += length


def _along_line(fence, distance):
    for a, b, start, length in _segments(fence):
        if start <= distance <= start+length:
            return _at(a, _angle(a, b), distance-start, 0)
    raise ValueError(f"Gate at {distance} m is outside the fence")


def _faces(plot, boundaries, gate):
    """Cut each continuous centre line at its gates, then offset towards this plot."""
    supports, solids, swings = [], [], []
    for f in boundaries:
        sides = set()
        half = f["width"]/2
        for a, b, start, length in _segments(f):
            turn = _angle(a, b)
            mid = _mid(a, b)
            left = not (plot.land ^ _box(_at(mid, turn, 0, .02), turn, .01, .01)).is_empty()
            sides.add("left" if left else "right")
            face = half if left else -half
            q = _closest(gate, (a, b))
            if math.dist(q, gate) < .001 and not f["gates"] and min(math.dist(q, p) for p in (a, b)) >= .55:
                f["gates"] = ((start+math.dist(a, q), 1.1, "swing", 0.),)
            cut = 0.
            for centre, width, how, _ in f["gates"] + ((0., 0., "", 0.),):
                low, high = (centre-start-width/2, centre-start+width/2) if width else (length, length)
                if high <= 0 or low > length:
                    continue
                if low > cut:
                    solids.append(_box(_at(a, turn, (cut+low)/2, 0), turn, low-cut, 2*half))
                    if f["height"] >= .75:
                        supports.append((_at(a, turn, cut, face), _at(a, turn, low, face),
                                         turn if left else turn+180))
                if width:
                    # Keep both the passage and the posts clear, even with a shut leaf.
                    depth = width if how == "swing" else half+.25
                    post = BK.kinds()[f["style"]].post[1]
                    swings.append(_box(_at(a, turn, centre-start, 0), turn, width+2*post+.1, 2*depth+.2))
                cut = max(cut, high)
        f["side"] = next(iter(sides)) if len(sides) == 1 else "both"
    plot.out["fences"] = boundaries
    occupied = _union(solids)
    plot.free = plot.free - occupied
    if swings:
        plot.reserve("gate clearance", _union(swings))
    return supports, occupied


def garden(outline, *, door=None, gate=None, house=(), home="house", country="NL", street="", number=0,
           tidy="Usual", amount=1, way=None, buildings=(), frontage=(), blocked=(), paths=(), height=None,
           edits=None, available=None, fences=None, tap=None, collection=False, previous=(), holiday=False,
           covered=(), downpipe=None, day=None, windows=(), doors=(), season="summer", map_origin=None, household=None, shared=None,
           neighbourhood="new estate", year=0, month=None):
    """Plan a garden. The caller supplies known outlines, access and prior user edits."""
    ring, house, frontage = map(_points, (outline, house, frontage))
    country = country.upper()
    if country == "UK":
        country = "GB"
    # With no projection supplied, the caller's persistent number identifies
    # the site and the outline is relative to its first vertex.
    origin = map_origin if map_origin is not None else ((-ring[0][0], -ring[0][1]) if ring else (0, 0))
    plot = _Plot(ring, number, [house, *blocked], (), edits, available,
                 {"workbench": "bench", "bowl": "pot"}, _CHOICES.copy(), origin)
    seed = _seed(plot.seed, country, home, street, _map_points(house, origin))
    family, local = _household(seed, country, home, street, tidy, way, previous, holiday)
    if household is not None:
        family = household.copy()
    plot.out.update(household=family, fences=[], number=plot.seed)
    _house_choices(plot, family, country)
    if plot.free.is_empty():
        plot.out["notes"].append("No garden space")
        return plot.out
    rng = random.Random(seed)
    edges = _edges(ring)
    door = tuple(door) if door is not None else _mid(*edges[0])
    if month is not None:
        season = fence_rules.season(month)
    boundaries = _boundaries(ring, door, frontage, fences, country, season, origin, neighbourhood, year, street,
                             number if map_origin is None else 0)
    # A boundary needs room on both sides. Check the strip, not just its
    # centre, before another plot adopts it. Map and user exclusions win.
    exclusions = _union(_region(p) for p in (house, *blocked))
    if not exclusions.is_empty():
        clear = []
        for record in boundaries:
            path = record["points"]
            if record["closed"]:
                path = [*path, path[0]]
            if (_line(path, record["width"] + .10) ^ exclusions).is_empty():
                clear.append(record)
            else:
                plot.out["notes"].append("Boundary left out where a building or reserved area crosses it")
        boundaries = clear
    if shared is not None:
        for i, record in enumerate(boundaries):
            line = tuple(record["points"])
            key = min(line, line[::-1])
            # Own the centre line once. Only the free side changes for a neighbour.
            if key in shared:
                boundaries[i] = shared[key].copy()
            else:
                shared[key] = record
    if gate is None:
        gate = next((_along_line(f, g[0]) for f in boundaries for g in f["gates"]), None)
    # Keep surveyed structures first. An obstructed entrance needs a note,
    # not a moved or missing building. An explicit edit still supersedes its ID.
    known = _mapped(plot, buildings, frontage)
    for points, width in paths:
        strip = _line(_points(points), width) ^ plot.land
        if not _contains(plot.free, strip):
            plot.out["notes"].append("Existing footprint obstructs a supplied path")
        plot.reserve("path", strip ^ plot.free, inside=True)
    if gate is not None:
        plot.free = plot.free - Region.circle(.86, 16).translate(gate)
    plot.free = plot.free - Region.circle(.86, 16).translate(door)
    plot.restore()
    _drives(plot, frontage)
    walkable = plot.land - _union(_region(t["outline"]) for t in plot.out["things"])
    if plot.clearances:
        walkable = walkable - _union(plot.clearances)
    for t in plot.out["things"]:
        if t["requested"] in ("swing", "trampoline"):
            swing = t["requested"] == "swing"
            w = t["size"][0]
            space = _play_space(swing, w, t["place"], t["turn"])
            _wear(plot, space, swing, w, t["place"], t["turn"])
            walkable = walkable - space
    if plot.free.is_empty():
        plot.out["notes"].append("No garden space remaining")
        return plot.out
    if gate is None:
        candidates = sorted((_mid(*e) for e in edges), key=lambda p: -math.dist(door, p))
        candidates += [_mid(p, _mid(*e)) for e in edges for p in e]
        gate = next((p for p in candidates if _contains(walkable, Region.circle(.86, 16).translate(p) ^ plot.land)),
                    candidates[0])
    else:
        gate = tuple(gate)
    supports, occupied = _faces(plot, boundaries, gate)
    walkable = walkable - occupied
    turn = (_inward(house, _near_edge(door, house))+180 if house else _inward(ring, _near_edge(door, ring)))
    for kind, p in (("door", door), ("gate", gate)):
        landing = (Region.circle(.86, 16).translate(p) ^ plot.land) - occupied
        if not _contains(walkable, landing):
            plot.out["notes"].append(f"Existing footprint obstructs {kind}")
        plot.reserve(kind, landing ^ walkable, inside=True)
    # A path may share an earlier path, a driveway or a door landing.
    route = _walk(walkable, door, gate)
    paving = _line(route, .9) ^ walkable
    if route and len(paving.decompose()) == 1:
        plot.reserve("path", paving, inside=True)
    else:
        route = []
        plot.out["notes"].append("No clear path between door and gate")
    known.update(covered)
    amount = max(0., min(1.5, amount))
    if not known.intersection(("garage", "carport", "unknown")) and amount and rng.random() < local["garage"]:
        _garage(plot, frontage, rng)
    if not known.intersection(("shed", "unknown")) and amount and rng.random() < local["shed"]:
        # No survey of windows? Treat the whole house wall as glazed.
        openings = [*windows, *doors, [door]]
        if not windows:
            openings.extend(_edges(house) if house else [_near_edge(door, ring)])
        inset = .24 + max((f["width"]/2 for f in boundaries), default=0.)
        _shed(plot, ring, door, rng, family["money"], openings, inset)

    paved = family["way"] == "paved and empty"
    depth = min(3.2+family["money"], math.sqrt(plot.land.area())*.44)
    terrace = (_box(_at(door, turn, 0, depth/2), turn, 6+family["money"]*4, depth) ^ plot.free)
    if paved:
        terrace = plot.free
    green = plot.free - terrace
    border = .32 + (.82 if family["way"] == "garden lover" else .28)*rng.random()
    beds = green - plot.land.offset(-border, JoinType.Miter)
    lawn = green - beds
    plot.zone("terrace", terrace)
    plot.zone("bed", beds)
    plot.zone("lawn", lawn)
    _furnish(plot, ring, house, supports, door, gate, turn, route, lawn, terrace, rng, family, local,
             amount, height, tap, collection or day == family["collection_day"], downpipe)
    _traces(plot, lawn, beds, family["way"])
    return plot.out


def from_piece(piece, house, **options):
    """1015a includes the house in the lawn and gives the FRONT door. Find its opposite wall."""
    ring, walls = _points(piece.outline), _points(house.ring)
    if piece.door:
        _, _, dx, dy = piece.door
        def front(p):
            return p[0]*dx + p[1]*dy
        rear = min((_mid(*e) for e in _edges(walls)), key=front)
        options.setdefault("door", rear)
        # Prefer an opening beside the house. For a terrace use the back fence.
        ends = sorted(ring, key=front, reverse=True)
        for corner in ends[:2]:
            wall = _closest(corner, _near_edge(corner, walls))
            if math.dist(wall, corner) > 1.15:
                options.setdefault("gate", _at(wall, _angle(wall, corner), .59, 0))
                break
        else:
            options.setdefault("gate", _mid(*ends[-2:]))
    options.setdefault("number", getattr(house.thing, "id", 0))
    options.setdefault("home", house.thing.tags.get("building", house.thing.what))
    options.setdefault("fences", [dict(points=edge, style=piece.style, height=piece.height,
                                       season=piece.season, age=piece.age, width=piece.thick, details=piece.details) for edge in piece.edges])
    if piece.shed:
        x, y, angle, w, d = piece.shed
        # The roof overhangs its walls by 15 cm on every side (extra_pieces._shed).
        roof = _box((x, y), angle, w+.3, d+.3).to_polygons()[0]
        options["blocked"] = [*options.get("blocked", ()), roof]
        options["covered"] = [*options.get("covered", ()), "shed"]
    if piece.path:
        options["paths"] = [*options.get("paths", ()), (piece.path, piece.path_wide)]
    return garden(ring, house=walls, **options)


def _dining(plot, terrace, door, turn, rng, family, amount):
    """Fit the group as a whole. Facing is local −Y."""
    if amount < .4 or family["way"] == "paved and empty":
        return
    moved = next((t for t in plot.out["things"] if t["id"] == "table"), None)
    if "table" in plot.edits and not moved:
        return
    w, d, _ = SIZE["table"]
    sides = [-1, 1]
    rng.shuffle(sides)
    candidates = [(moved["place"], moved["turn"])] if moved else [
        (_at(door, turn, side*1.95, dy), turn+rng.uniform(-6, 6))
        for side in sides for dy in (1.65, 1.35, 1.95)]
    for p, angle in candidates:
        if not moved and not _contains(terrace, _box(p, angle, w, d)):
            continue
        chairs = []
        for i, (x, y, a) in enumerate(((0, .84, 180), (0, -.84, 0), (1.14, 0, 90), (-1.14, 0, -90))):
            q = _at(p, angle, x, y)
            face = angle+a+rng.uniform(-10, 10)
            if i == 2 and rng.random() < .5*(1-family["tidy"]):
                q = _at(q, face, 0, -rng.uniform(.8, 1.2))
                face += rng.uniform(25, 50)
            if _contains(terrace, _box(q, face, *SIZE["chair"][:2])):
                chairs.append((i, q, face+180))
        if moved or len(chairs) >= 2 and plot.put("table", "table", p, angle, SIZE["table"], "terrace by back door", .15):
            for i, q, face in chairs[:max(2, round(4*amount))]:
                plot.put(f"chair/{i}", "chair", q, face, SIZE["chair"], "faces terrace table", .17)
            return
def _along(edges, width, depth, gap, rng, near=None):
    """Centres at exact depth from a supporting edge, never beyond its ends."""
    choices = []
    for a, b, turn in edges:
        length = math.dist(a, b)
        if length < width:
            continue
        x, y = _at(a, turn, 0, depth/2+gap)
        dx, dy = b[0]-a[0], b[1]-a[1]
        for frac in (.02, .98, rng.random(), rng.random()):
            t = (width/2 + (length-width)*frac)/length
            p = (x+dx*t, y+dy*t)
            choices.append(((math.dist(near, p) if near else 0)+rng.random(), p, turn))
    for _, p, turn in sorted(choices):
        yield p, turn


def _roll(space, start, height, rng):
    """Follow a local grade. Test every swept step, including the ball's radius."""
    r = SIZE["ball"][0]/2
    step = .2
    p = start
    if not _contains(space, _box(p, 0, 2*r, 2*r)):
        return None
    bearing = rng.randrange(360)
    for _ in range(rng.randint(3, 25)):
        if height is not None:
            before = float(height(*p))
            a = min(range(0, 360, 45), key=lambda v: float(height(*_at(p, v, step, 0))))
            if float(height(*_at(p, a, step, 0))) >= before - .00001:
                break
            bearing = a
        q = _at(p, bearing, step, 0)
        def clear(end):
            swept = _box(_mid(p, end), 0, abs(p[0]-end[0])+2*r, abs(p[1]-end[1])+2*r)
            return _contains(space, swept)
        if not clear(q):
            lo, hi = p, q
            for _ in range(8):
                trial = _mid(lo, hi)
                if clear(trial):
                    lo = trial
                else:
                    hi = trial
            return lo
        p = q
    return p


def _play_space(swing, w, p, angle):
    return _box(p, angle, w, 2*1.5*1.9) if swing else Region.circle(w/2+1.5, 24).translate(p)


def _wear(plot, clear, swing, w, p, angle):
    plot.reserve("play clearance", clear)
    if swing:
        for x0 in (-.54, .54):
            plot.zone("worn", Region.circle(1, 16).scale((.28, 1.16)).rotate(angle).translate(_at(p, angle, x0, 0)))
    else:
        rim = Region.circle(w/2+.32, 24).translate(p) - Region.circle(w/2, 24).translate(_at(p, angle, .09, 0))
        plot.zone("worn", rim + _box(_at(p, angle, 0, -w/2-.45), angle, .75, .7))



def _play(plot, lawn, kind, key, rng, wear, turn, height, route):
    swing = kind == "swing"
    w, d, h = SIZE[kind]
    x, y, u, v = lawn.bounds()
    for _ in range(24):
        p = (rng.uniform(x, u), rng.uniform(y, v))
        angle = turn
        if not swing and route:
            angle = _angle(p, _closest(p, _near_edge(p, route)))+90
        clear = _play_space(swing, w, p, angle)
        if not _contains(lawn, clear) or not _contains(plot.free, clear):
            continue
        if height is not None:
            levels = [float(height(*q)) for q in clear.to_polygons()[0]]
            if max(levels)-min(levels) > .22:
                continue
        if not plot.put(key, kind, p, angle, (w, d, h), "open lawn", wear):
            return None
        _wear(plot, clear, swing, w, p, angle)
        return p
    return None


def _traces(plot, lawn, beds, way):
    """Traces belong to the objects that caused them, including after a move."""
    for t in plot.out["things"]:
        kind, p, a = t["requested"], t["place"], t["turn"]
        if kind in ("dog_house", "rabbit_hutch"):
            strip = _box(_at(p, a, 0, -1.7), a, .45, 3.4)
            plot.zone("worn", strip ^ plot.free ^ (lawn + beds))
        elif kind == "sand_heap" and way == "half finished":
            plot.zone("unfinished", _box(p, a, 5, 3.5) ^ (lawn + beds))
        elif kind in ("tyres", "broken_chair", "washing_machine") and way == "neglected":
            plot.zone("overgrown", Region.circle(1.35, 11).translate(p) ^ (lawn + beds))
        elif kind == "barbecue":
            plot.zone("slab", _box(p, a, 1.4, 1.) ^ (lawn + beds))


def _furnish(plot, ring, house, supports, door, gate, turn, route, lawn, terrace, rng, family, local, amount, height, tap, collection, downpipe):
    if amount <= 0:
        return
    area = plot.land.area()
    if area >= 30 and family["way"] not in ("neglected", "half finished"):
        _dining(plot, terrace, door, turn, rng, family, amount)
    # Start along the inner face, including for things that need a gap.
    # An open side still has a plot edge but cannot support a bike.
    widths = {tuple(f["points"]): f["width"]/2 for f in plot.out["fences"]}
    boundary = []
    for a, b in _edges(ring):
        angle = _inward(ring, (a, b))
        inset = widths.get((a, b), widths.get((b, a), 0.))
        boundary.append((_at(a, angle, 0, inset), _at(b, angle, 0, inset), angle))
    walls = [(a, b, _inward(house, (a, b))+180) for a, b in _edges(house)]
    if not walls:
        walls = [(*_near_edge(door, ring), turn)]
    supports = walls + supports
    way, tidy = family["way"], family["tidy"]
    primary = RULES["ways"][way]["things"]
    secondary = RULES["ways"][family["mix"]]["things"] if family["mix"] else []
    kinds = primary[:max(1, round(len(primary)*amount))]
    if way != "paved and empty":
        if way == "teenagers" and "football_goal" in kinds and rng.random() < .5:
            kinds[kinds.index("football_goal")] = "trampoline"
        kinds += secondary[:round(amount)]
        if amount > 1:
            kinds += ["pot", "lamp", "bench", "pot"][:round((amount-1)*4)]
        if tidy < .38:
            kinds += ["leaves", "broken_chair", "tyres"][:round((.4-tidy)*8)]
    if way not in ("paved and empty", "teenagers") and rng.random() < local["bike"]*amount:
        kinds += ["town_bike"] * rng.randint(1, 2)
    kinds += ["wheelie_bin"] * min(3, round(amount*family["bins"]))
    if tap is not None:
        kinds.insert(0, "hose_reel")
    if downpipe is not None:
        kinds.insert(0, "water_butt")
    if area < 30:
        kinds = kinds[:1] + [k for k in kinds[1:] if max(SIZE[k][:2]) <= .8][:2]
    elif area < 60:
        kinds = kinds[:4]
    count = {}
    anchor = None
    x, y, u, v = plot.land.bounds()
    spread = RULES["ways"][way]["angle"] * (1.4-tidy)
    store = next((t["place"] for t in plot.out["things"] if t["requested"] == "shed"), None)
    discarded = None
    groups = {}
    radius = 1.4
    for kind in kinds:
        index = count.get(kind, 0)
        count[kind] = index+1
        key = f"{kind}/{index}"
        if key in plot.edits or index and kind in ("trampoline", "swing", "hose_reel", "water_butt", "greenhouse"):
            continue
        size = SIZE[kind]
        w, d, _ = size
        wear = min(1., family["age"]*.009 + (1-tidy)*rng.uniform(.38, .8) + rng.random()*.1)
        if kind in ("swing", "trampoline"):
            if not lawn.is_empty():
                play = _play(plot, lawn, kind, key, rng, wear, turn, height, route)
                if play:
                    anchor = play
                    radius = w/2 + (1.7 if kind == "trampoline" else .18)
            continue
        if kind == "ball":
            if anchor:
                for a in range(0, 360, 45):
                    start = _at(anchor, a, radius, 0)
                    p = _roll(plot.free, start, height, rng)
                    if p and plot.put(key, kind, p, 0, size, "rolled from play", wear):
                        plot.out["things"][-1].update(start=start, seam=rng.randrange(360))
                        break
            continue
        due = kind == "wheelie_bin" and collection and index == 0
        if kind.endswith("_bike"):
            choices = _along(supports, w, d, 0, rng, gate)
            why = "leaning on wall or fence"
        elif kind == "wheelie_bin":
            if due:
                edge = _near_edge(gate, ring)
                direction = _inward(ring, edge)
                choices = [(_at(gate, direction, x, d/2+.12), direction) for x in (-1.25, 1.25, -2, 2)]
            else:
                choices = _along(supports, w, d, .12, rng, door)
            why = "collection at gate" if due else "side return"
        elif kind in ("hose_reel", "water_butt"):
            pipe = tap if kind == "hose_reel" else downpipe
            if pipe is None:
                continue
            choices = [(_at(pipe, a, offset, d/2+.04), a) for _, _, a in walls for offset in (0, .3, -.3)]
            why = "service wall"
        elif way == "neglected" and discarded and kind in ("tyres", "leaves", "rubble_bag", "broken_chair"):
            choices = [(_at(discarded, rng.randrange(360), rng.uniform(.7, 1.5), 0),
                        turn+rng.uniform(-spread, spread)) for _ in range(12)]
            why = "by activity"
        elif kind in ("sandpit", "slide", "tricycle", "bucket", "scooter", "bowl", "tools", "leaves", "fire_bowl"):
            near = anchor or discarded or ((x+u)/2, (y+v)/2)
            if kind == "sandpit":
                near = next((t["place"] for t in plot.out["things"] if t["requested"] == "table"), near)
            if kind in ("bucket", "bowl", "tools") and not anchor:
                continue
            choices = [(_at(near, rng.randrange(360), rng.uniform(.9, 1.35 if kind in ("bucket", "bowl", "tools") else 3.), 0),
                        turn+rng.uniform(-spread, spread)) for _ in range(16)]
            why = "by activity" if anchor else "open ground"
        else:
            gap = rng.uniform(.2, .5) if kind == "raised_bed" else rng.uniform(.1, .25)
            near = door if kind in ("pot", "barbecue", "deck_chair") else store
            if way == "neglected" and discarded:
                near = discarded
            choices = _along(boundary, w, d, gap, rng, near)
            why = "along boundary"
        grouped = kind in ("pot", "wheelie_bin", "raised_bed") and not due
        if grouped and kind in groups:
            spot, direction = groups[kind]
            gap = .6 if kind == "raised_bed" else .12
            choices = [(_at(spot, direction, i*(w+gap), 0), direction)
                       for i in (1, -1, 2, -2, 3, -3, 4, -4) if abs(i) <= index]
        for p, angle in choices:
            if kind in ("hose_reel", "water_butt") and math.dist(pipe, p) > .6:
                continue
            if kind == "wheelie_bin" and due and math.dist(gate, p) > 2.5:
                continue
            if kind == "sandpit" and not _contains(lawn, _box(p, angle, w, d)):
                continue
            if why not in ("by activity", "open ground"):
                angle += 180
            align = "back" if kind.endswith("_bike") or kind == "wheelie_bin" else None
            if plot.put(key, kind, p, angle, size, why, wear, align=align):
                if grouped:
                    groups.setdefault(kind, (p, angle-180))
                if way == "neglected" and discarded is None:
                    discarded = p
                if kind in ("sandpit", "football_goal", "dog_house", "workbench", "slide"):
                    anchor, radius = p, 1.4
                break


def barrier(record):
    """Make one drawable 1015f Barrier, including after a plan's JSON round trip."""
    from .extra_pieces import Barrier
    values = {k: v for k, v in record.items() if k != "side"}
    values["points"] = tuple(map(tuple, values["points"]))
    values["gates"] = tuple(map(tuple, values["gates"]))
    return Barrier(**values, id=f"boundary {record['number']}")


def street(plots, yards=(), *, country="NL", street="", map_origin=(0, 0), season="summer", level="near", month=None):
    """A row per garden in street order, and optionally work yards. Draw shared edges once.

    Each row supplies the arguments to garden or yard. Use matching endpoints for
    shared fences. The first owner supplies the style and the direction of its gates.
    Supply the same address for front and back gardens of the same household.
    """
    from . import garden_things, yard_life, yard_things
    detail = {"near": BK.NORMAL, "close": BK.CLOSE, "far": BK.FAR}[level]
    plans, ways, shared, families = [], [], {}, {}
    for row in plots:
        options = dict(country=country, street=street, season=season, month=month, previous=ways[-2:])
        options.update(row)
        address = options.pop("address", None)
        if address in families:
            options["household"] = families[address]
        options.update(map_origin=map_origin, available=garden_things, shared=shared)
        plan = garden(**options)
        plans.append(plan)
        if address not in families:
            ways.append(plan["household"]["way"])
            if address is not None:
                families[address] = plan["household"]
    work = [yard_life.yard(**row, available=yard_things, map_origin=map_origin) for row in yards]
    return dict(gardens=plans, yards=work, fences=list(shared.values()), level=level, fence_level=detail)
