"""1035k. Closed envelopes for mapped roofs. Local metres, degrees clockwise from north.

Intersect the upright plan with one or two swept sections. A sweep includes the
wall down to the foot, so a cut through a gable or across a yard closes as well.
Pointed and curved caps instead follow shrinking rings around a bearing point.
"""
from __future__ import annotations

import math

import numpy as np

from . import building as B
from . import building_shape

STYLES = {"flat": "flat", "gabled": "gable", "hipped": "hip", "half-hipped": "halfhip",
          "gambrel": "mansard", "mansard": "mansard", "skillion": "mono", "pyramidal": "spire",
          "round": "barrel", "dome": "barrel", "onion": "spire", "cone": "spire",
          "saltbox": "gable", "sawtooth": "mono", "spire": "spire"}
ALIASES = {"pyramid": "pyramidal", "gabel": "gabled", "gable": "gabled", "hip": "hipped",
           "half_hipped": "half-hipped", "halfhipped": "half-hipped", "barrel": "round",
           "conical": "cone", "mono": "skillion", "saw-tooth": "sawtooth"}
COMPASS = "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()
STEPS = {"near": 16, "normal": 8, "far": 4}


def _degrees(word):
    word = str(word).strip().upper().rstrip("°")
    if word in COMPASS:
        return COMPASS.index(word) * 22.5
    try:
        n = float(word)
        if math.isfinite(n):
            return n
    except ValueError:
        pass
    return None


def _axis(deg):
    a = math.radians(deg)
    return math.sin(a), math.cos(a)


def _range(ring, axis):
    u, v = axis
    values = [x*u + y*v for x, y in ring]
    return min(values), max(values)


def style(p, tags, height, guesses):
    """Choose the slope and the closest editable 1018 roof. Return the exact profile."""
    name = tags.get("roof:shape", "flat")
    shape = ALIASES.get(name, name)
    if shape not in STYLES:
        guesses.append("unknown roof " + shape)
        shape = "flat"
    edges = B.wall_edges(p)[:len(p.outline)]
    deg = _degrees(tags.get("roof:direction"))
    if deg is None:
        a, c = max(edges, key=lambda e: math.dist(*e))
        deg = math.degrees(math.atan2(c[1]-a[1], a[0]-c[0])) % 180
        if tags.get("roof:orientation") == "across":
            deg += 90
        if shape != "flat":
            guesses.append("direction")
    deg %= 360
    axis = _axis(deg)
    lo, hi = _range(p.outline, axis)
    span = hi-lo
    run = span if shape == "skillion" else span/2
    if shape == "sawtooth":
        run = span * .9 / _teeth(span)
    angle = _degrees(tags.get("roof:angle"))
    if angle is None or not 0 < angle < 90:
        angle = {"spire": 73, "dome": 45, "onion": 55, "cone": 50, "skillion": 15}.get(shape, 30)
        if height is None and shape != "flat":
            guesses.append("pitch")
    rise = 0. if shape == "flat" else height if height is not None else run*math.tan(math.radians(angle))
    if rise <= 0:
        shape = "flat"
    # The renderer also needs a useful style when only the 1018 record is read.
    r = p.roof = B.Roof(STYLES[shape])
    if shape != "flat":
        r.pitch = min(85., max(1., math.degrees(math.atan2(rise, run))))
        r.cap = min(60., rise)
        ends = [i for i, (a, c) in enumerate(edges)
                if abs((c[0]-a[0])*axis[0] + (c[1]-a[1])*axis[1]) > .707*math.dist(a, c)]
        if shape in ("gabled", "saltbox", "gambrel", "round"):
            r.ends = ends if len(ends) < len(edges) else []
        if r.type == "mono":
            r.low = max(range(len(edges)), key=lambda i: sum(_range(edges[i], axis)))
        if r.type == "halfhip":
            r.halves, r.cut = ends, .55
        if r.type == "mansard":
            r.cut, r.pitch2 = min(40., .7*rise), r.pitch*.45
            r.pitch = min(85., math.degrees(math.atan2(.7*rise, .3*run)))
    return dict(shape=shape, direction=deg, rise=rise)


def _teeth(span):
    return min(32, max(2, round(span/6)))


def _profile(shape, span, steps):
    if shape == "skillion":
        return [(0, 1), (1, 0)]
    if shape in ("gambrel", "mansard"):
        return [(0, 0), (.15, .7), (.5, 1), (.85, .7), (1, 0)]
    if shape == "sawtooth":
        n = _teeth(span)
        return [(0, 0)] + [q for i in range(n) for q in (((i+.1)/n, 1), ((i+1)/n, 0))]
    if shape == "round":
        return [((1-math.cos(i*math.pi/steps))/2, math.sin(i*math.pi/steps)) for i in range(steps+1)]
    return [(0, 0), (.32 if shape == "saltbox" else .5, 1), (1, 0)]


def _sweep(ring, axis, eaves, rise, profile):
    import manifold3d as m
    u, v = axis
    x0, x1 = _range(ring, axis)
    y0, y1 = _range(ring, (-v, u))
    # Start outside the plan. The lower edge is below the foot.
    top = [(x0+x*(x1-x0), eaves+z*rise) for x, z in profile]
    section = [(x0-1, -1), (x1+1, -1), (x1+1, top[-1][1]), *reversed(top), (x0-1, top[0][1])]
    return m.CrossSection([section]).extrude(y1-y0+2).transform(
        ((u, 0, v, -v*(y1+1)), (v, 0, -u, u*(y1+1)), (0, 1, 0, 0)))


def _cap(plan, shape, eaves, rise, steps):
    """Loft a drum and roof together. For a re-entrant plan with no visible centre,
    pick an interior point and clip the larger cap back to the full plan, yards included."""
    import manifold3d as m
    rings = sorted(plan.to_polygons(), key=lambda r: building_shape.area(r.tolist()), reverse=True)
    ring = rings[0]
    centre = ring.mean(axis=0)
    x, y = (ring-centre).T
    clip = len(rings) > 1 or min(x*np.roll(y, -1)-y*np.roll(x, -1)) <= 1e-8
    if clip:
        tri = np.concatenate(rings)[m.triangulate(rings)]
        a, c = tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]
        centre = tri[np.argmax(a[:, 0]*c[:, 1]-a[:, 1]*c[:, 0])].mean(axis=0)
        ring = plan.hull().to_polygons()[0]
    # A cone on a square tower has a circular sill and four level spandrels.
    # Retain a mapped drum when its own ring already describes the curve.
    round_sill = shape in ("cone", "onion", "dome") and len(ring) < 10 and not clip
    wall = ring
    if round_sill:
        a, c = ring-centre, np.roll(ring, -1, axis=0)-ring
        radius = min(abs(a[:, 0]*c[:, 1]-a[:, 1]*c[:, 0])/np.linalg.norm(c, axis=1))
        t = np.arange(steps*4)*math.tau/(steps*4)
        ring = centre + .999*radius*np.column_stack((np.cos(t), np.sin(t)))
    levels = [(1., eaves)]
    if shape == "dome":
        levels += [(math.cos(i*math.pi/(2*steps)), eaves+rise*math.sin(i*math.pi/(2*steps)))
                   for i in range(1, steps)]
    elif shape == "onion":
        levels += [(s, eaves+rise*z) for s, z in
                   ((.74, .04), (.92, .17), (1., .32), (.96, .44), (.81, .55),
                    (.55, .65), (.29, .75), (.1, .86))]
    elif shape == "spire":
        levels.append((.78, eaves+.09*rise))
    # Build the shoulder as an annulus in the same mesh. This avoids a 3D union of
    # a whole drum with an almost coincident prism and leaves the sill edge shared.
    w, n = len(wall), len(ring)
    verts = [(x, y, 0.) for x, y in wall]
    faces = m.triangulate([wall])[:, ::-1].tolist()
    for i in range(w):
        j = (i+1) % w
        faces.extend(((i, j, j+w), (i, j+w, i+w)))
    if round_sill:
        verts.extend((x, y, eaves) for x, y in wall)
        # Hole winding is clockwise. Translate its indices back to the ascending roof ring.
        at = np.r_[w:2*w, 2*w+n-1:2*w-1:-1]
        faces.extend(at[m.triangulate([wall, ring[::-1].copy()])].tolist())
    start = len(verts)
    verts.extend((x, y, z) for s, z in levels for x, y in centre+s*(ring-centre))
    tip = len(verts)
    verts.append((*centre, eaves+rise))
    for i in range(start, tip):
        j = i+1 if (i+1-start) % n else i+1-n
        if i+n >= tip:
            faces.append((i, j, tip))
        else:
            faces.extend(((i, j, j+n), (i, j+n, i+n)))
    obj = m.Manifold(m.Mesh64(np.array(verts), np.array(faces, dtype=np.uint64)))
    return obj ^ plan.extrude(eaves+rise+1) if clip else obj


def solid(b, p, level="normal"):
    """Closed solid for one part. The bottom is at p.base, the tip at eaves + rise."""
    import manifold3d as m
    steps = STEPS[level]
    data = b.more["real_parts"][p.id]
    shape, rise = data["shape"], data["rise"]
    eaves = B.eaves(p)-p.base
    plan = m.CrossSection(B.rings(p), m.FillRule.EvenOdd)
    if shape == "flat":
        obj = plan.extrude(eaves)
    elif shape in ("onion", "dome", "spire", "cone", "pyramidal"):
        obj = _cap(plan, shape, eaves, rise, steps)
    else:
        u, v = _axis(data["direction"])
        lo, hi = _range(p.outline, (u, v))
        obj = plan.extrude(eaves+rise+1) ^ _sweep(p.outline, (u, v), eaves, rise, _profile(shape, hi-lo, steps))
        if shape in ("hipped", "half-hipped", "mansard"):
            a, c = _range(p.outline, (-v, u))
            half = shape == "half-hipped"
            k = min(.49, (hi-lo)/(c-a)*(.225 if half else .5))
            end = .55 if half else 0
            profile = [(0, end), (k, 1), (1-k, 1), (1, end)]
            if shape == "mansard":
                profile[1:1] = [(.3*k, .7)]
                profile[-1:-1] = [(1-.3*k, .7)]
            obj = obj ^ _sweep(p.outline, (-v, u), eaves, rise, profile)
            # On an L or a courtyard the two ridges can meet in empty space.
            # Only stretch above the wall plate, preserving its height exactly.
            made = obj.bounding_box()[5]-eaves
            if .000001 < made < rise-1e-6:
                scale = rise/made
                obj = obj.warp(lambda q: (q[0], q[1], q[2]+max(0., q[2]-eaves)*(scale-1)))
    return obj.translate((0, 0, p.base))
