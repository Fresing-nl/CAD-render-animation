"""Grain handling. All branches start at one head and end in the individual fill necks."""
import math

from .. import building as B
from .. import building_shape as S
from .g4_parts import Detail

STEEL = ("frame", "{trim}")
DARK = ("frame", "steel dark")
ZINC = ("gutter", "zinc grey")


def _cell(m, p, x, y, r, z, top):
    m.mark(p.id, "band")
    n = len(p.outline)
    outer = r / math.cos(math.pi / n)
    # The first course is interrupted at the door. Start the continuous hoops above it.
    for j in range(3 if m.full else 8, int(z / .8) + 1, 1 if m.full else 8):
        h = j * .8 - .08
        profile = [(outer + .028, h), (outer + .028, h + .046)]
        if m.full:
            profile = [(outer - .01, h), *profile, (outer - .01, h + .046)]
        m.lathe(profile, ZINC, (x, y), n, caps=(False, False))
    m.mark(p.id, "vent")
    m.lathe([(.28, top - .27), (.28, top + .45)], DARK, (x, y), 12 if m.full else 6)
    if not m.full:
        return
    m.lathe([(.32, top + .32), (.32, top + .405)], STEEL, (x, y), 12, caps=(True, True))
    m.mark(p.id, "ridge")
    for a, b in S.edges(p.outline):
        u, v = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        m.tube([(u, v, z + .04), (x, y, top + .04)], .038, ZINC, 5, (True, True))
    m.mark(p.id, "plinth")
    m.lathe([(outer + .115, -.02), (outer + .115, .085), (outer - .02, .085)],
            ("plinth", "{base}"), (x, y), n, caps=(False, False))
    # One replacement panel, folded seam and two offset rows of fixings.
    m.mark(p.id, "band")
    offset = 1 if p.id == "main" else 2 if p.id == "next" else 5
    a, b = p.outline[offset:offset+2]
    m.plank(a, b, -.014, .01, .06, z - .05, ZINC)
    m.plank(a, (a[0] + .03*(b[0]-a[0]), a[1] + .03*(b[1]-a[1])), -.035, -.012, .12, z - .055, STEEL)
    dx, dy = S.direction((a, b))
    for j in range(2, int(z / .32)):
        u = .07 if j % 2 else .12
        q = (a[0] + u * dx, a[1] + u * dy, .32 * j)
        m.tube([q, (q[0] + dy * .037, q[1] - dx * .037, q[2])], .019, DARK, 6, (False, True))
    # Ladder at the left shoulder of the access aisle.
    m.mark(p.id, "post")
    a, b = p.outline[-1], p.outline[0]
    dx, dy = S.direction((a, b))

    def point(u, h, out=.24):
        return ((a[0] + b[0]) / 2 + dx*u + dy*out, (a[1] + b[1]) / 2 + dy*u - dx*out, h)

    for u in (-.25, .25):
        # Split the long rails at their anchors to avoid very thin triangles up to the cap.
        rail = [.18, *range(1, int(z), 2), z + .92]
        m.tube([point(u, h) for h in rail], .035, DARK, 6, (True, True))
        for j in range(1, int(z), 2):
            m.tube([point(u, j, -.02), point(u, j)], .029, STEEL, 5, (True, True))
    for j in range(1, int(z / .29)):
        m.tube([point(-.25, j*.29), point(.25, j*.29)], .019, STEEL, 5, (True, True))
    for j in range(3, int(z) + 1):
        m.tube([point(.36*math.cos(a), j, .24 + .62*math.sin(a)) for a in
                [i*math.pi/10 for i in range(11)]], .022, STEEL, 5, (True, True))


def hatch(sh, i, o):
    """An angular opening is one bent leaf. No jamb at an internal facet boundary."""
    sh.tag("door", o.slot)
    a, b = o.x0, o.x1
    lo, hi = o.z0, o.z1
    sh.m.face([sh.on(i, x, 0, z) for x, z in ((a, lo), (b, lo), (b, hi), (a, hi))], ("door", "{door}"))
    if sh.full:
        for x, y in ((a, a+.03), (b-.03, b)):
            if (x == a and a < .001) or (y == b and sh.n[i]-b < .001):
                continue
            sh.m.face([sh.on(i, u, -.008, z) for u, z in ((x, lo), (y, lo), (y, hi), (x, hi))], STEEL)


def silos(b, d):
    if b.kind != "silo":
        return
    cells = [p for p in b.parts if p.body == "round" and p.roof.type == "spire" and not p.on]
    if not cells:
        return
    m = Detail(b, d)
    bins = []
    for p in cells:
        x, y = S.centre(p.outline)
        r = S.to_ring((x, y), p.outline)
        top = max(v[2] for face in B.roof_faces(p) for v in face.points)
        bins.append((p, x, y, r, B.eaves(p), top))
    if m.block:
        if len(cells) != len(b.parts) or any(p.roof.chimneys for p in cells):
            return
        m.omit(lambda slot, what: slot.split("/")[0] in {p.id for p in cells})
        for p, x, y, r, z, top in bins:
            m.mark(p.id, "wall")
            n = min(len(p.outline), 16)
            radius = r / math.cos(math.pi / n)
            m.lathe([(radius, 0), (radius, z)], ("wall", "{wall}"), (x, y), n, caps=(False, False))
            m.mark(p.id, "roof")
            m.lathe([(radius, z), (0, top)], ("roof", "{roof}"), (x, y), n)
    else:
        for cell in bins:
            _cell(m, *cell)
    _, cx, cy, radius, _, _ = bins[len(bins)//2]
    walk = max(cell[-1] for cell in bins) + .5
    head, back = walk + 5.3, cy - radius - .60
    cx += radius*.72
    m.mark("plot", "post")
    m.box(cx-.31, cx+.31, back-.32, back+.32, 0, head, DARK)
    m.box(cx-.77, cx+.77, back-.69, back+.69, head-.45, head+.92, STEEL)
    for p, x, y, _, _, top in bins:
        m.mark("plot", "vent")
        m.tube([(cx, back, head), (x, y, top + (-.21 if m.block else .31))], .125, ZINC, 3 if m.block else 8, (False, False))
    if len(bins) > 1:
        left, right = bins[0][1]-.42, bins[-1][1]+.42
        m.mark("plot", "rail")
        m.box(left, right, cy-.72, cy+.18, walk-.12, walk, DARK)
        if not m.block:
            for y in (cy-.69, cy+.15):
                for h in (.55, 1.1):
                    m.box(left, right, y-.024, y+.024, walk+h-.04, walk+h, STEEL)
                count = math.ceil((right-left)/1.4)
                for j in range(count+1):
                    x = left+.035+(right-left-.07)*j/count
                    m.tube([(x, y, walk-.03), (x, y, walk+.53), (x, y, walk+1.09)],
                           .026, STEEL, 6, (True, True))
    if m.full:
        m.mark("plot", "post")
        for side in (-1, 1):
            x = cx + side*.53
            m.box(x-.045, x+.045, back-.45, back+.45, 0, head-.42, STEEL)
            for i in range(int(head/2)):
                m.tube([(x, back-.4, 2*i), (x, back+.4, 2*i+1), (x, back-.4, 2*i+2)],
                       .053, DARK, 4, (True, True))
    m.finish()


PIECES = {"building/round_store": silos}
