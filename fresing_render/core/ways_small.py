"""Offline geometry for fitted walking and cycling ways (1035c).

See tasks/1035/c-API.md. Length along a way is always horizontal distance.
A road row supplies the datum for its sides, never a second road mesh.
"""
from __future__ import annotations

import math
import random
from bisect import bisect_right
from itertools import pairwise
from math import ceil, cos, dist, pi, sin

from . import place_region, way_verge
from .way_steps import Mesh, Path, bridge, miter, normal, stations, steps

# Local estimates until 1020d has cycle profiles. Lane, one-way track, two-way
# track, riding top, conflict colour, lane boundary, dash and gap, urban walks.
BIKE = {
    "NL": (1.75, 2.1, 3.5, "red", "red", "dash", 1., 3., True),
    "BE": (1.6, 1.8, 3., "red", "red", "dash", .9, .9, True),
    "DE": (1.85, 2., 3., "pavers", "red", "solid", .5, .5, True),
    "DK": (1.7, 2.4, 3., "asphalt", "blue", "solid", 1., 1., True),
    "GB": (2., 2., 3., "asphalt", "green", "solid", 1., 1., True),
    "FR": (1.5, 2., 3., "asphalt", "green", "dash", 3., 1.33, True),
    "NO": (1.8, 2., 3.5, "red", "red", "solid", 1., 2., True),
    "ES": (1.5, 1.8, 2.5, "red", "red", "solid", 1., 1., True),
    "US": (1.52, 1.8, 3.05, "asphalt", "green", "solid", 1., 2., False),
    "": (1.75, 2., 3., "asphalt", "asphalt", "solid", 1., 2., False),
}
# sRGB, roughness, metres per grain. Smaller scale than the mesh relief.
FINISH = {
    "chalk": ("c5bb9c", .93, .021), "clay": ("935937", .64, .019),
    "cobblestone": ("817970", .86, .034), "blade": ("718137", .85, .01),
    "straw": ("b8a565", .91, .017),
    "red": ("a35445", .82, .012), "asphalt": ("555556", .81, .015),
    "blue": ("3872a1", .68, .01), "green": ("348466", .72, .01),
    "white": ("f1efe4", .59, .003), "yellow": ("edbb43", .54, .004),
    "clinker": ("99543f", .82, .017), "burnt": ("814537", .81, .021),
    "slab": ("b2ada3", .77, .032), "pavers": ("98918a", .78, .025),
    "joint": ("625e56", .91, .01), "concrete": ("9a9993", .86, .024),
    "granite": ("89847f", .75, .018), "bluestone": ("676c73", .7, .019),
    "gravel": ("a9997c", .93, .035), "shells": ("ded3b6", .8, .024),
    "chips": ("895d38", .95, .06), "forest": ("78563a", .97, .056),
    "trail": ("95826b", .91, .04), "sand": ("d6bf96", .97, .004),
    "grass": ("778545", .96, .047), "earth": ("72563b", .94, .035),
    "stone": ("827b6e", .87, .072), "root": ("65442d", .93, .028),
    "wood": ("987557", .76, .13), "oak": ("846347", .82, .1),
    "steel": ("737c82", .34, .015), "grip": ("414347", .51, .013),
    "rope": ("977f59", .84, .008), "water": ("28231a", .035, .19),
    "mud": ("574532", .7, .034), "moss": ("69723f", .95, .04),
}
ALIASES = {
    "pasture": "grass", "limestone": "chalk", "cobblestone:flattened": "cobblestone",
    "concrete_flags": "slab", "concrete:plates": "slab", "concrete": "slab",
    "concrete_blocks": "pavers", "patterned_tile": "pavers", "paving_stones": "pavers",
    "sett": "pavers", "bricks": "clinker", "brick": "clinker", "paved": "asphalt",
    "fine_gravel": "gravel", "compacted": "gravel", "shell": "shells", "woodchips": "chips",
    "ground": "forest", "dirt": "forest", "unpaved": "forest", "rock": "trail",
    "grass_paver": "grass", "boardwalk": "wood", "asphalt_red": "red", "black": "asphalt",
}
LOOSE = {"chalk", "clay", "forest", "trail", "earth", "grass", "chips", "gravel", "sand", "shells", "mud"}
CONTACTS = {"crossing", "stop", "door", "square", "drive"}
BIKES = {"cycleway", "lane", "track", "bike_street"}
WALKS = {"path", "footway", "pedestrian", "steps", "bridleway", "sidewalk"}
ACCESS = {"gate": "field_gate", "stile": "stile", "waymark": "wayside_sign"}


def _number(value, fallback, low=-1e5, high=1e5):
    try:
        s = str(value).strip().lower()
        x = float(s.removesuffix("ft").removesuffix("m")) * (.3048 if s.endswith("ft") else 1.)
        if low <= x <= high:
            return x
    except (ValueError, TypeError):
        pass
    return fallback


def _events(row, length, name, edits, kind):
    result = []
    for e in row.get("events", ()):
        if e.get("kind") == "tree" and kind in BIKES:
            continue
        if e.get("side") and not name.endswith(":"+e["side"]):
            continue
        eid = e.get("id", f"{name}/{e['kind']}/{e.get('at')}")
        change = edits.get(eid, {})
        if change.get("delete"):
            continue
        e = dict(e, **change)
        e["id"] = eid
        at = _number(e.get("at"), None, 0, length)
        if at is None:
            continue
        kind = e["kind"]
        w = _number(e.get("width"), 1. if kind == "tree" else 2., .02, length*2)
        result.append(dict(e, at=at, a=max(0., at-w/2), b=min(length, at+w/2),
                           z=_number(e.get("z"), None)))
    return sorted(result, key=lambda e: e["at"])


def _specs(row, region, edits):
    """Expand named road sides before edits. 'separate' has its own mapped line."""
    tags = row["tags"]
    name = row["id"]
    hw = tags.get("highway")
    profile = BIKE.get(region["profile"], BIKE[""])
    if tags.get("bicycle_road") == "yes" or tags.get("cyclestreet") == "yes":
        hw = "bike_street"
    if hw == "path" and tags.get("bicycle") == "designated":
        hw = "cycleway"
    if hw == "track":
        yield name, "farm", tags, 0., 0.
        return
    if hw in WALKS | BIKES:
        yield name, hw, tags, 0., 0.
        if hw != "bike_street":
            return
    if not hw or hw in ("motorway", "motorway_link", "construction", "proposed"):
        return
    half = _number(row.get("width", tags.get("width")), 6., 1., 100.)/2
    for side, sign in (("left", 1), ("right", -1)):
        edge = half
        for key in ("cycleway", "sidewalk"):
            stem = key+":"+side
            value = tags.get(stem, tags.get(key+":both", tags.get(key)))
            if key == "cycleway" and stem not in tags and "cycleway:both" not in tags:
                traffic = "left" if region["driving_side"] == "left" else "right"
                if value in ("opposite_lane", "opposite_track"):
                    if side == traffic:
                        continue
                elif tags.get("oneway") in ("yes", "1", "-1"):
                    if (side == traffic) == (tags["oneway"] == "-1"):
                        continue
            if value is None and key == "sidewalk" and row.get("urban") and profile[-1] and hw in (
                    "residential", "tertiary", "secondary", "primary", "unclassified"):
                value = "yes"
            if key == "sidewalk" and value in ("yes", "both", side):
                kind = "sidewalk"
            elif key == "cycleway" and value in ("lane", "track", "opposite_lane", "opposite_track"):
                kind = value.split("_")[-1]
            else:
                continue
            id_ = name+"/"+stem
            sub = {"side": side, "oneway": "yes", "reverse": value.startswith("opposite")}
            for prefix in (key, key+":both", stem):
                for field in ("width", "oneway", "surface", "colour", "buffer", "segregated"):
                    if prefix+":"+field in tags:
                        sub[field] = tags[prefix+":"+field]
            if "layer" in tags:
                sub["layer"] = tags["layer"]
            if tags.get("bridge", "no") != "no":
                sub["on_deck"] = True
            edit = edits.get(id_, {})
            sub.update(edit.get("tags", {}))
            default = 1.8 if kind == "sidewalk" else profile[0 if kind == "lane" else 2 if sub["oneway"] == "no" else 1]
            w = _number(edit.get("width", sub.get("width")), default, .3, 25.)
            gap = _number(sub.get("buffer"), .35 if kind == "track" else 0., 0., 12.)
            if kind == "lane":
                yield id_, kind, sub, sign*(half-w/2), .004
            else:
                yield id_, kind, sub, sign*(edge+gap+w/2), .12 if kind == "sidewalk" else .075
                edge += gap+w


def _street_cuts(rows):
    """Use one bisector before offsetting either half of a split street.

    The two halves may have opposite digitising directions. Three or more
    carriageways need junction outlines supplied by the road fitter.
    """
    nodes = {}
    for r in rows:
        tags, line = r["tags"], r["line"]
        if tags.get("highway") in WALKS | BIKES or len(line) < 2:
            continue
        for i, j in ((0, 1), (-1, -2)):
            try:
                a, b = tuple(map(float, line[i])), tuple(map(float, line[j]))
                if dist(a[:2], b[:2]) < .0001:
                    continue
                nodes.setdefault((a[:2], tags.get("layer", "0")), []).append((r["id"], i, normal(a, b)))
            except (TypeError, ValueError):
                continue
    cuts = {}
    for ends in nodes.values():
        if len(ends) == 2:
            (a, i, u), (b, j, v) = ends
            cut = miter(u, (-v[0], -v[1]))
            cuts[a, i] = tuple(x if i == 0 else -x for x in cut)
            cuts[b, j] = tuple(-x if j == 0 else x for x in cut)
    return cuts


def _plan(row, spec, region, edits, cuts):
    name, kind, tags, offset, rise = spec
    edit = edits.get(name, {})
    tags = dict(tags, **edit.get("tags", {}))
    guesses = []
    profile = BIKE.get(region["profile"], BIKE[""])
    twin = tags.get("oneway", "no") == "no"
    if kind in BIKES:
        default = 4.5 if kind == "bike_street" else profile[0 if kind == "lane" else 2 if twin else 1]
        paving = profile[3]
        guesses.append("cycle markings")
    elif kind == "farm":
        default, paving = 3., "earth"
    elif kind in ("path", "bridleway"):
        default, paving = 1.15, "trail" if "sac_scale" in tags else "forest"
    else:
        default, paving = (1.8 if kind == "sidewalk" else 1.6), region["paving"]
    raw_w = edit.get("width", tags.get("width", row.get("width") if not offset else None))
    width = _number(raw_w, None, .3, 25.)
    if width is None:
        guesses.append("width")
        width = default
    if offset and kind != "lane":
        guesses.append("stand above street")
    raw = tags.get("surface")
    if tags.get("footway") == "boardwalk" and raw is None:
        raw = "wood"
    surf = ALIASES.get(raw, raw)
    colour = tags.get("colour", tags.get("surface:colour"))
    if colour in ("red", "green", "blue", "black") and surf in (None, "asphalt"):
        surf = ALIASES.get(colour, colour)
    if surf not in FINISH:
        surf = ALIASES.get(paving, paving)
        if surf not in FINISH:
            surf = "asphalt"
        guesses.append("surface")
    if "edge" not in tags:
        guesses.append("edge")
    edge = tags.get("edge", "frayed" if surf in LOOSE else "board" if surf == "wood" else
                    "none" if kind in ("lane", "bike_street") else "kerb")
    if "cross_fall" not in tags:
        guesses.append("cross fall")
    fall = _number(tags.get("cross_fall"), 0. if surf in LOOSE else -.02 if offset > 0 else .02, -.12, .12)
    if kind == "steps" or tags.get("bridge", "no") != "no" or surf == "wood" or kind == "lane":
        fall = 0.
    dx, dy, dz = edit.get("move", (0, 0, 0))
    points = []
    for xyz in row["line"]:
        x, y, z = map(float, xyz)
        if not all(map(math.isfinite, (x, y, z))):
            raise ValueError("non-finite point")
        if not points or dist(points[-1][:2], (x, y)) > .0001:
            points.append((x, y, z))
    if len(points) < 2:
        raise ValueError("no horizontal run")
    base = Path(points)
    if offset:
        for i in (0, -1):
            base.left[i] = cuts.get((row["id"], i), base.left[i])
    if base.length > 30000:
        raise ValueError("clip to the place first")
    events = _events(row, base.length, name, edits, kind)
    ss = set(base.s)
    contacts = [e for e in events if e["kind"] in CONTACTS]
    for e in contacts:
        ss.update((max(0., e["a"]-1.), e["a"], e["at"], e["b"], min(base.length, e["b"]+1.)))
    sag = (tags.get("bridge", "no") != "no" and
           (tags.get("bridge:structure") in ("simple_suspension", "rope") or
            tags.get("bridge:material", tags.get("material")) == "rope"))
    if sag:
        ss.update(stations(base.length, .65))
        if len(points) == 2:
            guesses.append("sag")
    # Keep map station distances for road events when the outer curve is longer.
    line, original = [], []
    for s in sorted(ss):
        x, y, h = base.at(s, offset)
        height = h+rise
        if contacts:
            e = min(contacts, key=lambda e: max(e["a"]-s, s-e["b"], 0))
            mix = max(0., 1-max(e["a"]-s, s-e["b"], 0))
            target = e["z"] if e["z"] is not None else h
            height += mix*(target-height)
        if sag and len(points) == 2:
            height -= .16*s*(1-s/base.length)
        if not line or dist(line[-1][:2], (x+dx, y+dy)) > 1e-5:
            original.append(s)
            line.append((x+dx, y+dy, height+dz))
    if len(line) < 2:
        raise ValueError("collapsed offset")
    path = Path(line)
    def remap(s):
        i = max(0, min(len(original)-2, bisect_right(original, s)-1))
        return path.s[i]+(path.s[i+1]-path.s[i])*(s-original[i])/(original[i+1]-original[i])
    for e in events:
        for key in ("at", "a", "b"):
            e[key] = remap(e[key])
    return dict(id=name, kind=kind, tags=tags, width=width, surface=surf, line=line,
                edge=edge, cross_fall=fall, guesses=guesses, events=events, two_way=twin,
                kerb=region["kerb"], driving=region["driving_side"], centre=region["markings"]["centre"])


def _tee(trunk, j, arm, i):
    """Meet a through strip at its edge, instead of laying two tops on one another.

    One mapped node on the through way. Complex road mouths and hairpins
    remain with 1020i, which has the fitted road outline.
    """
    if trunk["kind"] == "steps" or arm["kind"] == "steps":
        return
    line = trunk["line"]
    node = line[j]
    n = normal(line[j-1], node)
    if dist(n, normal(node, line[j+1])) > .001:
        return
    b = arm["line"][-2 if i else 1]
    d = dist(node[:2], b[:2])
    x, y = (b[0]-node[0])/d, (b[1]-node[1])/d
    sine = x*n[0]+y*n[1]
    if abs(sine) < .35:
        return
    inset = trunk["width"]/(2*abs(sine))
    if inset >= d-.05:
        return
    along = x*n[1]-y*n[0]
    span = arm["width"]/(2*abs(sine))
    path = Path(line)
    middle = path.s[j]+inset*along
    a, b = middle-span, middle+span
    if a < path.s[j-1] or b > path.s[j+1]:
        return
    trunk.setdefault("mouths", []).append((a, b, 1 if sine > 0 else -1))
    arm["line"][i] = (node[0]+inset*x, node[1]+inset*y, path.at(middle)[2])
    scale = (-1 if i else 1)/sine
    arm.setdefault("cuts", {})[i] = (-n[1]*scale, n[0]*scale)
    # At a sloped T the outside corners of the joining edge are at different levels.
    arm.setdefault("end_slopes", {})[i] = (path.at(a)[2]-path.at(b)[2]) * math.copysign(1, scale)/arm["width"]
    limit = Path(arm["line"]).length
    for e in arm["events"]:
        for key in ("a", "at", "b"):
            e[key] = max(0., min(limit, e[key]-(inset if not i else 0.)))
    arm["events"] = [e for e in arm["events"] if e["a"] < e["b"]]


def _join(plans):
    """At a shared node use one top and a common cut across two meeting arms."""
    nodes = {}
    for p in plans:
        for i, (x, y, z) in enumerate(p["line"]):
            key = (round(x, 4), round(y, 4), p["tags"].get("layer", "0"))
            nodes.setdefault(key, []).append((p, i))
    for group in nodes.values():
        if len(group) < 2:
            continue
        def priority(item):
            p, i = item
            station = Path(p["line"]).s[i]
            return (not any(e["kind"] in CONTACTS and e["z"] is not None and
                            e["a"] <= station <= e["b"] for e in p["events"]),
                    p["kind"] == "steps", p["id"])
        owner, j = min(group, key=priority)
        point = owner["line"][j]
        for p, i in group:
            p["line"][i] = point
            p.setdefault("flat", []).append(i)
        through = [(p, i) for p, i in group if 0 < i < len(p["line"])-1]
        if len(through) == 2 and sum(p["kind"] in BIKES for p,i in through) == 1:
            # Two through routes share a node. Flatten the crossfalls over
            # their widths and carry the cycle surface over the footpath.
            for p,i in through:
                p.setdefault("crossing", []).append(i)
        if len(through) == 1:
            trunk, j = through[0]
            for arm, i in group:
                if arm is not trunk:
                    _tee(trunk, j, arm, i)
        elif len(group) == 2:
            (a, i), (b, j) = group
            if i in (0, len(a["line"])-1) and j in (0, len(b["line"])-1):
                u = normal(a["line"][-2 if i else 1], point)
                v = normal(point, b["line"][-2 if j else 1])
                cut = miter(u, v)
                for p, k, sign in ((a, i, 1 if i else -1), (b, j, -1 if j else 1)):
                    p.setdefault("cuts", {})[k] = tuple(sign*x for x in cut)


def _bed(m, p, rng):
    """Solid ribbon with the same cross sections for top, edging and details."""
    path = m.path
    surface, half = p["surface"], p["width"]/2
    loose, near = surface in LOOSE, m.detail == "near"
    events = p["events"]
    ss = set(path.s)
    if near or (loose and m.detail == "normal"):
        ss.update(stations(path.length, .34 if near else 2.5))
    flat = sorted(path.s[i] for i in p.get("flat", ()))
    for a, b, _ in p.get("mouths", ()):
        ss.update((a, b, max(0., a-1), min(path.length, b+1)))
    for s in flat:
        ss.update((max(0., s-1.), min(path.length, s+1.)))
    for e in events:
        ss.update((e["a"], e["b"]))
        if e["kind"] == "ford":
            ss.update((e["at"], (e["a"]+e["b"])/2))
        if e["kind"] in ("plank", "stones"):
            flat.extend((e["a"], e["b"]))
        if e["kind"] == "root":
            ss.update((e["at"], max(0., e["at"]-.2), min(path.length, e["at"]+.2)))
    flat.sort()
    ss = sorted(ss)
    at = path.at
    corners = {s: max(0., math.hypot(*v)-1) for s, v in zip(path.s, path.left)}
    heights, falls, widths, tops = [], [], [], []
    for s in ss:
        k = bisect_right(flat, s)
        f = min(1., s-flat[k-1] if k else 1., flat[k]-s if k < len(flat) else 1.)
        for a, b, _ in p.get("mouths", ()):
            f = min(f, max(a-s, s-b, 0.))
        h, w, top = 0., half, surface
        for i in p.get("crossing", ()):
            weight = max(0., min(1., (4.-abs(s-path.s[i]))/2.))
            f *= 1.-weight
            if p["kind"] in BIKES:
                h += .032*weight
        for e in events:
            if e["kind"] in CONTACTS:
                f = min(f, max(0., e["a"]-s, s-e["b"]))
            elif e["kind"] == "root":
                h += .046*max(0., 1-abs(s-e["at"])/.2)
            elif e["kind"] == "wet" and e["a"] <= s <= e["b"]:
                w += half*.34
            elif e["kind"] == "ford" and e["a"] <= s <= e["b"]:
                h -= .055*min(1., (s-e["a"])*3, (e["b"]-s)*3)
                top = "gravel"
        if loose and s not in (0., path.length):
            w += half*min(.32, corners.get(s, 0.))
        if p["edge"] == "frayed" and f > 0 and s not in (0., path.length) and m.detail != "far":
            w *= rng.uniform(.93, 1.07)
        heights.append(h)
        slope = p["cross_fall"]*f
        for i, v in p.get("end_slopes", {}).items():
            slope += v*max(0., 1-abs(s-path.s[i]))
        falls.append(slope)
        widths.append(w)
        tops.append(top)

    def z(s, t):
        i = min(len(ss)-2, max(0, bisect_right(ss, s)-1))
        f = (s-ss[i])/(ss[i+1]-ss[i])
        return (1-f)*(heights[i]+t*falls[i])+f*(heights[i+1]+t*falls[i+1])

    p["ends_fall"] = [falls[0], falls[-1]]
    tiled = surface in ("clinker", "pavers", "slab", "cobblestone") and near
    gaps = [e for e in events if e["kind"] in ("stones", "plank")]
    last = None
    depth = .035 if p["kind"] == "lane" else .26 if p["kind"] in ("track", "sidewalk") else .115
    for i, (a, b) in enumerate(pairwise(ss)):
        if any(e["a"] <= a and b <= e["b"] for e in gaps):
            if last:
                m.face(last, surface)
                last = None
            continue
        for j in (i, i+1):
            if j == i and last:
                continue
            w = widths[j]
            level = heights[j]-(.013 if tiled else .02 if surface == "wood" else 0)
            ring = m.ring(at(ss[j], y, level+y*falls[j]+dz) for y, dz in
                          ((-w, -depth), (w, -depth), (w, 0.), (-w, 0.)))
            if last is None:
                m.face(ring[::-1], surface)
            else:
                mat = "joint" if tiled else tops[i]
                if p["kind"] in BIKES and any(e["kind"] == "crossing" and
                                              e["a"] <= a and b <= e["b"] for e in events):
                    mat = p["conflict"]
                m.join(last, ring, mat)
            last = ring
    if last:
        m.face(last, surface)
    return z


def _tile(m, mat, a, b, l, r, z, height=.001, bevel=.002):
    """Paver or paint laid on the local cross fall."""
    if a >= b or l >= r:
        return
    def rim(d, h):
        return [m.path.at(s, t, z(s, t)+h) for s, t in
                ((a+d, l+d), (b-d, l+d), (b-d, r-d), (a+d, r-d))]
    if bevel and m.detail == "near":
        d = min(bevel, (b-a)*.22, (r-l)*.22)
        m.loft(mat, (rim(0, -.014), rim(0, height-d), rim(d, height)))
    else:
        m.face(m.ring(rim(0, height)), mat)


def _paving(m, p, rng, z):
    length, w, mat = m.path.length, p["width"], p["surface"]
    if m.detail != "near" or mat not in ("clinker", "pavers", "slab", "cobblestone"):
        return
    step, row = (.4, .4) if mat == "slab" else (.2, .1)
    if mat == "cobblestone":
        step, row = .155, .125
    pits = [e for e in p["events"] if e["kind"] in ("tree", "plank", "stones")]
    rows = stations(w, row)
    for j, (l, r) in enumerate(pairwise(rows)):
        offset = 0 if j % 2 == 0 or mat == "slab" else -step/2
        for i in range(ceil((length-offset)/step)):
            a = offset+i*step
            if any(e["a"] <= a+step*.5 <= e["b"] and (e["kind"] != "tree" or (l < .85 if p["tags"].get("side") == "right" else r > w-.85)) for e in pits):
                continue
            tile = rng.choice((mat, mat, "burnt")) if mat == "clinker" else mat
            if mat == "cobblestone":
                x, y = max(a,0), min(length,a+step)
                if y-x > .015:
                    s, t = (x+y)/2, (l+r-w)/2
                    # Split setts almost touch at the bedding. Round each
                    # corner separately and carry the cross slope through it.
                    dx, dy = .48*(y-x), .48*(r-l)
                    c1,c2,c3,c4 = (rng.uniform(.12,.42) for _ in range(4))
                    rim = ((-1+c1,-1),(1-c2,-1),(1,-1+c2),(1,1-c3),
                           (1-c3,1),(-1+c4,1),(-1,1-c4),(-1,-1+c1))
                    top = rng.uniform(.002,.012)
                    def ring(scale, h):
                        pts = [(s+scale*dx*u,t+scale*dy*v) for u,v in rim]
                        return [m.path.at(i,j,z(i,j)+h) for i,j in pts]
                    m.loft(rng.choice((mat,mat,"stone","bluestone","granite")),
                           (ring(1.,-.052), ring(1.,top-.009), ring(.91,top)))
                continue
            _tile(m, tile, max(0, a+.002), min(length, a+step-.002), l-w/2+.002, r-w/2-.002,
                  z, rng.uniform(-.001, .001))


def _edge(m, p, z, region, rng):
    edge, w, path = p["edge"], p["width"]/2, m.path
    if edge in ("none", "frayed") or m.detail == "far":
        return
    mat, width, height = {"steel": ("steel", .006, .012), "board": ("wood", .035, .022)}.get(
        edge, (p["kerb"] if p["kerb"] in FINISH else "concrete", .115, .034))
    cuts = set(path.s) | {e[k] for e in p["events"] for k in ("a", "b")}
    for a, b, _ in p.get("mouths", ()):
        cuts.update((a, b))
    if m.detail == "near":
        pitch = {"NL": 1., "GB": .915, "IT": .75, "NO": 1.2}.get(region["country"], .98)
        cuts.update(stations(path.length, pitch if edge == "kerb" else 2.5))
    for a, b in pairwise(sorted(cuts)):
        if any(e["a"] <= a and b <= e["b"] and e["kind"] in CONTACTS | {"stones", "plank"} for e in p["events"]):
            continue
        for sign in (-1, 1):
            if any(l <= a and b <= r and side == sign for l, r, side in p.get("mouths", ())):
                continue
            if p["kind"] in ("sidewalk", "track") and (sign > 0) == (p["tags"].get("side") == "left"):
                continue
            t = sign*w
            # Keep the kerb inside the strip so neighbouring widths still fit.
            y = t-sign*width*.5
            d = min(.002, (b-a)*.1) if m.detail == "near" else 0.
            height_here = height
            if d and edge == "kerb":
                height_here += rng.uniform(-.003,.003)
                d = min(.004, (b-a)*.1)
            chip = rng.uniform(.005,.014) if d and edge == "kerb" else d
            m.loft(mat, [[path.at(s, u, z(s, u)+h) for u, h in (
                (y-width/2, -.15), (y+width/2, -.15), (y+width/2, height_here-chip),
                (y+width/2-chip, height_here), (y-width/2+d, height_here), (y-width/2, height_here-d))]
                if d else [path.at(s, u, z(s, u)+h) for u, h in
                           ((y-width/2, -.15), (y+width/2, -.15), (y+width/2, height), (y-width/2, height))]
                for s in (a+d, b-d)])


def _markings(m, p, profile, z):
    length, w = m.path.length, p["width"]
    if m.detail == "far":
        return
    split = p["tags"].get("segregated") == "yes"
    h = w/2
    sign = 1 if p["driving"] == "right" else -1
    if p["tags"].get("side") == "left":
        sign *= -1
    if p["tags"].get("oneway") == "-1" or p["tags"].get("reverse"):
        sign *= -1
    if split:
        _tile_line(m, "white", w*.16, .08, z)
        h = w*.33
    centre = h-w/2
    if p["two_way"] and p["kind"] != "bike_street":
        _tile_line(m, "yellow" if p["centre"] == "yellow" else "white", centre, .08, z, *profile[6:8])
    if p["kind"] == "lane":
        y = (w/2-.055)*(-1 if p["tags"].get("side") == "left" else 1)
        _tile_line(m, "white", y, .1, z, *(profile[6:8] if profile[5] == "dash" else ()))
    for e in p["events"]:
        if e["kind"] == "crossing":
            for y in (-w/2+.11, w/2-.11):
                for a in range(ceil(e["b"]-e["a"])):
                    _tile(m, "white", e["a"]+a, min(e["a"]+a+.48, e["b"]), y-.09, y+.09, z, .004, 0)
    if length < 2:
        return
    for i in range(ceil(length/35)):
        s = min(length*.38, 4.) + i*35
        if s > length-.95:
            continue
        for direction in ([sign, -sign] if p["two_way"] and p["kind"] != "bike_street" else [sign]):
            y = centre-direction*h*.5 if p["two_way"] else centre
            scale = min(1., h*.73)
            if any(e["a"]-.9 < s < e["b"]+.9 for e in p["events"] if e["kind"] in CONTACTS):
                continue
            height = .005
            def point(x, t):
                a, b = s+x*scale*direction, y+t*scale*direction
                return m.path.at(a, b, z(a, b)+height)
            # Stencilled wheels and frame in plan, pointed with traffic.
            for x in (-.48, .48):
                rings = []
                for r in (.19, .255):
                    rings.append(m.ring(point(x+r*cos(j*pi/8), r*sin(j*pi/8)) for j in range(16)))
                m.join(*rings[::-1], "white")
            for (a, b), (c, d) in [((-.48, 0), (-.18, -.27)), ((-.18, -.27), (.29, -.27)),
                                    ((.29, -.27), (.48, 0)), ((.29, -.27), (0, 0)),
                                    ((-.48, 0), (0, 0)), ((0, 0), (-.23, -.33)),
                                    ((-.35, -.33), (-.12, -.33)), ((.29, -.27), (.24, -.36)),
                                    ((.24, -.36), (.4, -.36))]:
                height += .00008
                dx, dy = c-a, d-b
                q = .032/math.hypot(dx, dy)
                m.face(m.ring([point(x+dy*k, t-dx*k) for x, t, k in
                               ((a, b, q), (c, d, q), (c, d, -q), (a, b, -q))]), "white")


def _tile_line(m, mat, y, width, z, dash=None, gap=None):
    length = m.path.length
    if not dash:
        dash, gap = length, 0.
    for i in range(ceil(length/(dash+gap))):
        a = i*(dash+gap)
        b = min(a+dash, length)
        for start, end in pairwise([a]+[s for s in m.path.s if a < s < b]+[b]):
            _tile(m, mat, start, end, y-width/2, y+width/2, z, .003, 0)


def _access(m, p, e, z):
    s, w, at = e["at"], p["width"]/2, m.path.at
    kind = e["kind"]
    t = w+.18 if kind == "waymark" else 0.
    pose = at(s, t, z(s, t))
    left = at(s, t+1)
    turn = math.atan2(left[1]-pose[1], left[0]-pose[0])
    p.setdefault("assets", []).append(dict(id=e["id"], model=ACCESS[kind], at=pose, turn=turn, width=2*w))
    for y in ([t] if t else [-w, w]):
        m.slab("wood", s-.065, s+.065, y-.065, y+.065, 2.3 if t else 1.24, 2.66 if t else 1.6, .006)
    if t:
        for i in range(2):
            m.slab("oak", s-.04, s+.04, t-.35, t+.35, 2.15-i*.19, .145, .005)
            m.slab("yellow" if i else "white", s-.05, s-.04, t-.3, t-.18, 2.13-i*.19, .1)
    else:
        for h in (.28, .62, 1.05):
            m.slab("wood", s-.025, s+.025, -w, w, h, .09, .005)
        if kind == "gate":
            m.rod("oak", at(s-.05, -w, .2), at(s-.05, w, 1.03), .054, 4)
            for h in (.24, 1.):
                m.rod("steel", at(s-.075, -w, h-.08), at(s-.075, -w, h+.08), .023)
        else:
            for i, h in enumerate((.31, .62)):
                y = (-.13, .13)[i]
                m.slab("oak", s-.45, s+.45, y-.09, y+.09, h, .045, .004)
                for x in (s-.34, s+.34):
                    m.slab("wood", x-.045, x+.045, y-.05, y+.05, h-.045, h+.1)


def _detail(m, p, z, rng):
    length, at, w = m.path.length, m.path.at, p["width"]/2
    near = m.detail == "near"
    mat = p["surface"]
    if mat == "grass" and m.detail != "far" and "_margin" not in p:
        for a, b in pairwise(m.path.s):
            _tile(m, "earth", a, b, -.44*w, .44*w, z, .002, 0)
    if mat in LOOSE and near:
        for i in range(ceil(length*18)):
            s = rng.uniform(0., length)
            if any(e["a"] <= s <= e["b"] and e["kind"] in ("plank", "stones") for e in p["events"]):
                continue
            t = rng.uniform(-w, w)
            size = .005+.035*rng.random()**3
            if mat in ("trail", "forest") and abs(t) > .63*w:
                size *= 2.4
            colour = {"gravel": "stone", "shells": "shells", "chips": "oak", "grass": "moss",
                      "sand": "gravel", "forest": "root"}.get(mat, "stone")
            if rng.random() < .35:
                colour = rng.choice(("stone","gravel","granite","earth"))
            m.stone(colour, s, t, size, size*(.22 if mat == "chips" else .67), z(s, t)+size*.42, size, rng, 5)
    for e in p["events"]:
        first = len(m.faces)
        a, b, s, kind = e["a"], e["b"], e["at"], e["kind"]
        if kind == "plank":
            sub = Path([at(u) for u in [a]+[u for u in m.path.s if a < u < b]+[b]])
            old, m.path = m.path, sub
            bridge(m, 2*w, "wood", rng, plank=True)
            m.path = old
        elif kind == "stones":
            n = max(1, ceil((b-a)/.59))
            pitch = (b-a)/n
            for i in range(n):
                m.stone("stone", a+(i+.5)*pitch, (-1)**i*w*.22, pitch*.46, min(.33, w*.66), .015, .42, rng)
        elif kind in ACCESS:
            _access(m, p, e, z)
        elif kind == "tree":
            y = max(0., w-.46) * (-1 if p["tags"].get("side") == "right" else 1)
            r = min(.43, w*.48, (b-a)*.48, s, length-s)
            _tile(m, "earth", s-r, s+r, y-r, y+r, z, .003)
            for sign in (-1, 1):
                t = y+sign*r
                _tile(m, "steel", s-r, s+r, t-.022, t+.022, z, .012)
                x = s+sign*r
                _tile(m, "steel", x-.022, x+.022, y-r, y+r, z, .012)
            p.setdefault("pits", []).append(at(s, y, z(s, y)))
        elif kind in ("crossing", "stop") and p["kind"] in ("sidewalk", "footway", "pedestrian"):
            y = (w-min(.42, w)) * (1 if p["tags"].get("side") == "right" else -1)
            r = min(.3, w*.7)
            _tile(m, "yellow", a, b, y-r, y+r, z, .004)
            if near:
                for i in range(int((b-a)/.06)):
                    for j in range(int(2*r/.06)):
                        x, t = a+.03+i*.06, y-r+.03+j*.06
                        m.rod("yellow", at(x, t, .004), at(x, t, .009), .012, 8)
        elif kind == "root" and m.detail != "far":
            for k in range(3):
                points = []
                for j in range(23):
                    u = j/22
                    t = w*(1.21-u*(2.28-.32*k))
                    x = min(length, max(0., s+.083*sin(8*u+s)+k*u*u*.38))
                    points.append(at(x, t, z(x, t)-.008-.14*(2*u-1)**4))
                for i, (start, end) in enumerate(pairwise(points)):
                    m.rod("root", start, end, (.048-i*.0019)*(1-.28*k))
        elif kind == "wet" and "_margin" not in p:
            for sign in (-1, 1):
                prev = None
                for u in stations(1, .075):
                    x = a+(b-a)*u
                    t = w*sign*(.39+.29*sin(u*pi)+.04*sin(8*u))
                    r = w*(.035+.31*sin(u*pi)**.55)*rng.uniform(.8, 1.15)
                    ids = m.ring(at(x, v, z(x, v)+.005) for v in (t-r, t+r))
                    if prev:
                        m.face((prev[0], ids[0], ids[1], prev[1]), "mud")
                    prev = ids
        elif kind == "puddle" and m.detail != "far":
            way_verge.puddle(m, e, z, w)
        elif kind == "ford" and near:
            for i in range(ceil((b-a)*8)):
                x, y = rng.uniform(a, b), rng.uniform(-w, w)
                m.stone("stone", x, y, .1, .07, z(x, y)+.024, .085, rng)
        if len(m.faces) > first:
            e["faces"] = (first, len(m.faces))


def _make(p, detail, region, seed, ground):
    path = Path(p["line"])
    if detail == "near" and (path.length > 500 or path.length*p["width"] > 1200):
        # Keep the whole network. Avoid millions of individual bricks on a
        # single uncut map feature, even if a caller requests near everywhere.
        detail = "normal"
    p["detail"] = detail
    standalone = p["kind"] in ("farm","path","footway","bridleway","steps","pedestrian")
    if standalone and p["tags"].get("bridge", "no") == "no" and not p.get("mouths") and not p.get("flat") and detail != "far":
        path = way_verge.Rounded(p["line"])
    for i, cut in p.pop("cuts", {}).items():
        path.left[i] = cut
    # The edge-to-edge cuts can be oblique at a bend or a T.
    p["sections"] = []
    m = Mesh(path, detail)
    rng = random.Random(f"{seed}/{p['id']}")
    tags = p["tags"]
    if p["kind"] == "steps":
        if detail != "far" and (ground is not None or detail == "near"):
            way_verge.earth(m, p, rng, ground, False)
        p.update(steps(m, p["width"], tags, p["guesses"], region["country"], rng))
    elif tags.get("bridge", "no") != "no":
        if path.length > 60.000001:
            raise ValueError("span over 60 m to 1035e")
        material = tags.get("bridge:material", tags.get("material", tags.get("surface")))
        if tags.get("bridge:structure") in ("simple_suspension", "rope"):
            material = "rope"
        if material == "metal":
            material = "steel"
        if material not in ("wood", "rope", "steel", "concrete"):
            p["guesses"].append("bridge material")
            material = "wood" if path.length < 10 else "steel"
        p["bridge"] = material
        surf = p["surface"]
        p["surface"] = "wood" if material == "rope" else material
        bridge(m, p["width"], material, rng)
        if material in ("steel", "concrete") and (p["kind"] in BIKES or "surface" in tags):
            p["surface"] = surf
            for a, b in pairwise(path.s):
                _tile(m, surf, a, b, -p["width"]/2, p["width"]/2, lambda s, t: 0., .001, 0)
        if p["kind"] in BIKES:
            _markings(m, p, BIKE.get(region["profile"], BIKE[""]), lambda s, t: 0.)
    else:
        profile = BIKE.get(region["profile"], BIKE[""])
        p["conflict"] = tags.get("crossing:colour", profile[4])
        if p["conflict"] not in FINISH:
            p["conflict"] = profile[4]
        worn = standalone and p["edge"] == "frayed" and p["surface"] in LOOSE and detail != "far"
        if worn:
            z = way_verge.earth(m, p, rng, ground, True)
        else:
            if standalone and (ground is not None or detail == "near") and detail != "far" and not p.get("mouths"):
                way_verge.earth(m, p, rng, ground, False)
            z = _bed(m, p, rng)
        if p["surface"] == "wood":
            for a, b in pairwise(stations(path.length, .16 if detail != "far" else 2.)):
                w = p["width"]/2
                m.slab(rng.choice(("wood", "oak")), a+.003 if a else a, b-.003 if b < path.length else b,
                       -w, w, 0, .04, .002 if a and b < path.length else 0)
        _paving(m, p, rng, z)
        _edge(m, p, z, region, rng)
        if p["kind"] in BIKES:
            _markings(m, p, profile, z)
        _detail(m, p, z, rng)
    for i in (0, -1):
        half = p["width"]/2
        fall = p.get("ends_fall", (0., 0.))[i]
        p["sections"].append([path.at(path.s[i], t, t*fall) for t in (-half, half)])
    p["mesh"] = m.data()
    for key in ("margin","wet"):
        if "_"+key in p:
            mask = p.pop("_"+key)
            p["mesh"][key] = mask+[0.]*(len(m.verts)-len(mask))
    p.pop("flat", None)
    p.pop("end_slopes", None)
    return p


def build(rows, *, country="", seed=0, detail="normal", edits=None, ground=None):
    """Make independent, JSON-ready pieces. Invalid or delegated ways are reported."""
    if detail not in ("far", "normal", "near"):
        raise ValueError("detail must be far, normal or near")
    region = place_region.for_country(country)
    edits = edits or {}
    plans, pieces, ends, left_out = [], [], [], []
    names = set()
    rows = list(rows)
    cuts = _street_cuts(rows)
    for row in rows:
        for spec in _specs(row, region, edits):
            name = spec[0]
            if name in names:
                raise ValueError("duplicate way id "+name)
            names.add(name)
            edit = edits.get(name, {})
            if edit.get("delete"):
                continue
            try:
                if edit.get("tags", {}).get("tunnel", row["tags"].get("tunnel", "no")) != "no":
                    raise ValueError("tunnel to 1035d")
                p = _plan(row, spec, region, edits, cuts)
                plans.append(p)
            except ValueError as exc:
                left_out.append(dict(id=name, reason=str(exc)))
    _join(plans)
    for p in plans:
        try:
            pieces.append(_make(p, detail, region, seed, ground))
        except ValueError as exc:
            left_out.append(dict(id=p["id"], reason=str(exc)))
            continue
        for i, j, sign in ((0, 1, -1), (-1, -2, 1)):
            a, b = p["line"][j], p["line"][i]
            nx, ny = normal(a, b)
            ends.append(dict(id=p["id"], line=[a, b], across=p["sections"][i][::sign],
                             level=b[2], width=p["width"],
                             cross_fall=sign*p.get("ends_fall", [0., 0.])[i],
                             direction=(ny, -nx), surface=p["surface"]))
    return dict(pieces=pieces, ends=ends, left_out=left_out)
