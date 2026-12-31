"""Fixed-roof liquid storage. Follow the actual facets, including at the stair supports."""

import math

from .. import building as B
from .. import building_shape as S
from . import BLOCK

BRIGHT = ("frame", "steel white")
RAIL = ("frame", "{rail}")
DARK = ("frame", "steel dark")
CONCRETE = ("plinth", "{base}")


def standard_cover(b):
    """Preserve hand changes to the service marker, including its appearance."""
    return not any(path.startswith(("openings/X/", "main/0/0/", "things/main/0/0/")) for path in b.edits)


def fit(b, p, put):
    cx, cy = S.centre(p.outline)
    n = len(p.outline)
    radius = min(math.dist((cx, cy), q) for q in p.outline)*math.cos(math.pi/n)
    eaves = B.eaves(p)
    if b.details.get("layout", {}).get(p.id, {}).get("sealed") and standard_cover(b):
        edge = B.wall_edges(p)[0]
        put("g5/cover", p.id, (*edge[0], 0), S.direction(edge), S.length(edge)/2, p.base, .8, 0)
    for i, edge in enumerate(B.wall_edges(p)):
        for q in B.openings(b, p, i):
            if q.letter == "X" and standard_cover(b):
                put("g5/cover", q.slot(p.id, i), (*edge[0], 0), S.direction(edge), (q.u0+q.u1)/2, q.z0, q.u1-q.u0, q.z1-q.z0)
    if radius >= 3 and eaves > 2 and not any(w.role in ("joint", "party") for w in p.walls):
        # At block the body keeps every third vertex. Follow its first
        # corner after mirroring as well as on an ordinary plot.
        x, y = p.outline[0]
        angle = math.atan2(y - cy, x - cx)
        put("g5/rim", p.id, (cx, cy, 0), (1, 0), round(radius, 3), eaves, n, round(angle, 6))
        put("g5/stair", p.id, (cx, cy, 0), (1, 0), round(radius, 3), eaves, n)


def cover(op, x, bottom, width, height):
    op.tag("door")
    m = op.shared
    if op.level == BLOCK:
        return
    if height:
        m.box(x-width/2-.022, x+width/2+.022, -.008, .015, bottom-.012, bottom+height+.02, ("wall", "{wall}"))
    z = bottom+.65
    m.tube([(x, .025, z), (x, -.12, z)], .4, BRIGHT, 24 if op.full else 10, caps=(True, True))
    m.tube([(x, -.11, z), (x, -.145, z)], .31, RAIL, 24 if op.full else 10, caps=(True, True))
    if op.full:
        for i in range(16):
            a = math.tau*i/16
            u, h = x+.355*math.cos(a), z+.355*math.sin(a)
            m.tube([(u, -.105, h), (u, -.17, h)], .019, DARK, 6, caps=(True, True))


def rim(op, r, z, n, start=0):
    m = op.shared
    # The generator's diameter is measured across flats.
    scale = 1/math.cos(math.pi/n)

    def collar(bottom, top, out, look):
        a, b = (r-.025)*scale, (r+out)*scale
        m.lathe([(a, bottom), (b, bottom), (b, top), (a, top)], look, n=n, smooth=False, caps=(False, False))

    op.tag("coping")
    if op.level == BLOCK:
        points = [(math.cos(start + math.tau*i/n), math.sin(start + math.tau*i/n))
                  for i in range(0, n, 3 if n >= 24 else 1)]
        for a, b in S.edges(points):
            m.face([(x * radius, y * radius, h) for (x, y), radius, h in (
                (a, r*scale+.04, z-.45), (b, r*scale+.04, z-.45),
                (b, r*scale-.01, z), (a, r*scale-.01, z))], BRIGHT)
        return
    collar(z-.45, z-.09, .055, BRIGHT)
    op.tag("plinth")
    collar(-.04, .23, .14, CONCRETE)
    collar(.222, .27, .104, DARK)
    op.tag("rail")
    # Break both rails AND the post run at the stair landing.
    start, run = flight(r, z)
    opening = (start+run+.56)/r
    width = .51/r
    for a, b in S.edges(S.ring(0, 0, (r+.004)*scale, n)):
        count = max(1, math.ceil(math.dist(a, b)/(2 if op.full else 4)))
        for i in range(count):
            x, y = (u+(v-u)*i/count for u, v in zip(a, b))
            if abs(math.atan2(x, -y)-opening) > width:
                m.box(x-.023, x+.023, y-.023, y+.023, z-.25, z+1.11, BRIGHT)
    for side in (-1, 1):
        a = opening+side*width
        x, y = radial(r, n, a, .004)
        m.box(x-.025, x+.025, y-.025, y+.025, z-.25, z+1.11, BRIGHT)
    angles = sorted((math.tau*(i+.5)/n-opening) % math.tau for i in range(n))
    path = [width, *(a for a in angles if width < a < math.tau-width), math.tau-width]
    for h in (.56, 1.1):
        m.tube([(*radial(r, n, a+opening, .004), z+h) for a in path], .031, BRIGHT,
               6 if op.full else 4, caps=(True, True))
    if op.full:
        op.tag("band")
        for i in range(1, math.ceil(z/2.5)):
            height = z*i/math.ceil(z/2.5)
            collar(height, height+.023, .012, RAIL)


def radial(r, n, a, off):
    angle = math.tau/n
    d = (r+off)/math.cos((a+angle/2) % angle-angle/2)
    return d*math.sin(a), -d*math.cos(a)


def flight(r, z):
    run = min(math.ceil(z/.178)*.27, math.pi*r*1.6)
    return -min(run*.53, r*1.15), run


def stair(op, r, z, n):
    """900 mm treads on radial supports. The outer stringer carries the posts."""
    m = op.shared
    op.tag("step")
    steps = math.ceil(z/.178)
    start, run = flight(r, z)

    def point(s, off, h):
        a = (start+s)/r
        # Intersect the ray with its facet before adding the standoff.
        return (*radial(r, n, a, off), h)

    if op.level == BLOCK:
        m.tube([point(run*i/5, .47, z*i/5) for i in range(6)], .37, DARK, 4, caps=(True, True))
        return

    def bar(path, radius, look):
        m.tube(path, radius, look, 6 if op.full else 4, caps=(True, True))

    def tread(s, length, h, depth, width):
        a, b = point(s, .04, h), point(s+length, .04, h)
        m.plank(a[:2], b[:2], -width, 0, h-depth, h, RAIL)

    # The light stair uses a continuous inclined flight between the stringers.
    count = steps if op.full else max(5, math.ceil(run/1.5))
    for i in range(count):
        u, v = run*i/count, run*(i+1)/count
        if op.full:
            tread(u, v-u-.008, z*(i+1)/count, .053, .9)
        else:
            corners = [point(s, off, s*z/run) for s, off in ((u, .94), (v, .94), (v, .04), (u, .04))]
            m.face(corners, RAIL)
            m.face([(x, y, h-.08) for x, y, h in reversed(corners)], RAIL)
            for a, b in S.edges(corners):
                m.face([(*a[:2], a[2]-.08), (*b[:2], b[2]-.08), b, a], RAIL)
    tread(run, 1.2, z, .13, 1.02)
    count = math.ceil(run/1.2)
    for off in (.08, .9):
        bar([point(run*i/count, off, i*z/count+.035) for i in range(count+1)], .085, DARK)
    for i in range(count+1):
        s, h = run*i/count, i*z/count
        bar([point(s, -.04, h), point(s, .92, h)], .055, RAIL)
        bar([point(s, .9, h), point(s, .9, h+1.1)], .032, BRIGHT)
    for height in (.55, 1.1):
        path = [point(run*i/count, .9, height+i*z/count) for i in range(count+1)]
        bar([*path, point(run+1.12, .9, z+height), point(run+1.12, .02, z+height)], .033, BRIGHT)
    bar([point(run+1.12, .9, z-.05), point(run+1.12, .9, z+1.1)], .032, BRIGHT)


PIECES = {"g5/cover": cover, "g5/rim": rim, "g5/stair": stair}
