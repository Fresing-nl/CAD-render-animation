"""Loading furniture, folded sheet, lookout brow and short working gallery."""

import math

from .. import building as B
from .. import building_shape as S
from . import BLOCK, LIGHT, STEP, WHAT
from .shell import free

STEEL = ("frame", "steel grey")
PALE = ("frame", "steel white")
RUBBER = ("frame", "steel black")
STRIPE = ("frame", "{trim}")
SAFETY = ("frame", "paint #efac24")


def depot(b, p, i, edge, openings, wall):
    n, z = S.length(edge), B.eaves(p)
    covers = tuple(B.covers(b, p, i))
    gaps = tuple((q.u0, q.u1, q.z0, q.z1) for q in openings) + covers
    for q in openings:
        if q.kind != "gate" or q.z0 < .85 or q.u1-q.u0 < 2:
            continue
        if q.u0 < .55 or q.u1 > n-.55 or q.z1+.65 > z:
            continue
        if any(a < q.u1+.55 and c > q.u0-.55 and (a, c) != (q.u0, q.u1) and lo < q.z1+.65
               for a, c, lo, hi in gaps):
            continue
        wall("g5/dock", q.u0, q.u1, q.z0, q.z1, q=q)
    if n > 1 and not covers:
        wall("g5/sheet", n, p.base, z, gaps, i not in p.roof.ends, p.roof.overhang)
    if p.roof.type == "gable" and i not in p.roof.ends and n > 12 and len(p.outline) == 4 and S.orthogonal(p.outline):
        depth = S.length(B.wall_edges(p)[(i+1) % 4])
        wall("g5/skylights", n, depth, z, p.roof.pitch)


def dock(op, a, b, floor, top):
    m = op.shared
    op.tag("gate")
    mid = (a+b)/2
    if op.level == BLOCK:
        m.box(a-.37, b+.37, -.55, .01, top-.015, top+.38, RUBBER, skip="b")
        return
    for x in (a-.19, b+.19):
        m.box(x-.18, x+.18, -.45, .012, floor-.05, top, RUBBER)
        m.box(x-.125, x+.125, -.21, .01, floor-.62, floor-.12, RUBBER)
        if op.full:
            # Folded side curtains in front of the projecting frame.
            inner = x+.15 if x < mid else x-.15
            m.box(inner-.125, inner+.125, -.492, -.433, floor+.025, top+.05, ("frame", "steel #1c2226"))
            m.box(inner-.023, inner+.023, -.499, -.487, floor+.2, floor+1.05, PALE)
            m.box(x-.13, x+.13, -.22, -.208, floor-.19, floor-.13, SAFETY)
    m.box(a-.37, b+.37, -.46, .01, top-.015, top+.38, RUBBER)
    m.box(mid-1.1, mid+1.1, -.12, .015, floor-.57, floor-.008, STEEL)
    m.box(mid-1.09, mid+1.09, -.137, -.119, floor-.55, floor-.11, RUBBER)
    if not op.full:
        return
    m.box(a-.41, b+.41, -.61, .02, top+.375, top+.44, STEEL)
    m.box(a-.39, b+.39, -.57, -.454, top-.22, top+.36, ("frame", "steel #202428"))
    for x in (a-.2, b+.2):
        m.box(x-.064, x+.064, -.576, -.568, top-.12, top+.19, SAFETY)
    m.box(mid-.32, mid+.32, -.21, .01, top+.52, top+.64, STEEL)
    m.box(mid-.26, mid+.26, -.19, -.04, top+.49, top+.53, PALE)
    for x in (mid-.68, mid, mid+.68):
        m.box(x-.26, x+.26, .133, .186, floor+1.58, floor+1.86, STEEL)
        m.box(x-.23, x+.23, .127, .139, floor+1.61, floor+1.83, ("glass", "dark"))
    for x in (a-.52, b+.52):
        m.lathe([(.087, -.03), (.087, .86), (.064, .91)], SAFETY, (x, -.76))
        m.lathe([(.09, .61), (.09, .76)], RUBBER, (x, -.76), caps=(True, True))


def sheet(op, n, base, z, gaps, gutter, e):
    if op.level == BLOCK:
        return
    m = op.shared
    op.tag("band")
    if all(high < z-.5 for _, _, _, high in gaps):
        m.box(.008, n-.008, -.069, .015, z-.46, z-.1, STRIPE)
    if gutter and e:
        op.tag("gutter")
        m.box(0, n, -e-.06, -.025, z-.18, z-.045, STEEL)
        for x in (.23, n-.23):
            if all(a > x+.11 or c < x-.11 for a, c, _, _ in gaps):
                op.tag("downpipe")
                m.box(x-.07, x+.07, -.225, -.077, .08, z-.12, STEEL)
    if not op.full:
        return
    op.tag("flashing")
    for x in (.067, n-.067):
        m.box(x-.06, x+.06, -.05, .006, base, z-.465, STEEL)
    for a, c in free(.12, n-.12, [(u-.045, v+.045) for u, v, lo, hi in gaps if lo < base+.16]):
        m.box(a, c, -.044, .008, base, base+.15, STEEL)
    # A rib above a door stays on the same centre as one below a window.
    op.tag("wall")
    for k in range(1, math.floor(n/.2)):
        x = .2*k
        for low, high in free(base+.151, z-.465, [(lo-.04, hi+.04) for a, c, lo, hi in gaps if a-.06 < x < c+.06]):
            m.box(x-.019, x+.019, -.035, .006, low, high, ("wall", "{wall}"))


def skylights(op, n, depth, z, pitch):
    if op.level == BLOCK or depth < 8:
        return
    op.tag("roof")
    slope = math.tan(math.radians(pitch))
    for k in range(1, int(n/6), 2):
        x = k*6
        for a, c, lift, look in ((.75, .15, .16, STEEL), (.67, .23, .185, ("frame", "aluminium #bed4d7"))):
            strip = [(x-a, depth*.17+c), (x+a, depth*.17+c), (x+a, depth*.4-c), (x-a, depth*.4-c)]
            top = [(u, v, z+v*slope+lift) for u, v in strip]
            op.shared.face(top, look)
            for q, r in S.edges(top):
                op.shared.face([(*q[:2], q[2]-lift-.04), (*r[:2], r[2]-lift-.04), r, q], look)


def working_rail(b):
    return "B" in b.openings and not any(k.startswith("openings/B/") for k in b.edits)


def seals(d, slots, put):
    """Fit the light door and its side pane after 1018c has decided where each fits."""
    pack = d.mesh
    at = 0
    for tag, count in zip(pack.tag, pack.N):
        at += int(count)
        if tag % STEP != WHAT["glass"] or count != 4:
            continue
        slot = d.slots[tag//STEP]
        if slot not in slots:
            continue
        a, b, c, e = pack.V[at-count:at]
        width, height = math.dist(a, b), float(c[2]-a[2])
        if min(width, height) > .05 and abs(e[2]-c[2]) < .001:
            put("g5/seal", slot, tuple(a.tolist()), S.direction((a[:2].tolist(), b[:2].tolist())), round(width, 4), round(height, 4))


def seal(op, w, h):
    """At light the flat frame stops 2–5 mm short of the glass. Full already has a deep frame."""
    if op.level != LIGHT:
        return
    op.tag("frame")
    look = ("frame", "{frame}")
    m = op.shared
    for z in (0, h):
        m.box(-.01, w+.01, -.009, .014, z-.011, z+.011, look)
    for x in (0, w):
        m.box(x-.011, x+.011, -.008, .015, .009, h-.009, look)


def office(b, p, i, edge, openings, wall):
    n = S.length(edge)
    upper = [q for q in openings if q.storey == 1 and q.kind in ("window", "balcony")]
    if working_rail(b):
        for q in upper:
            if q.letter == "B":
                wall("g5/watch", max(.05, q.u0-.28), min(n-.05, q.u1+.28), q.z0, q=q)
    if len(upper) < 2:
        return
    z = B.eaves(p)
    water = p.walls[i].role == "back"
    if p.roof.type == "flat" and len(p.heights) == 2:
        wall("g5/visor", n, z, water)
    # Fold the head of the lookout band round both water corners.
    for j, a, end in (((i-1) % len(p.outline), 0, upper[0].u0),
                      ((i+1) % len(p.outline), upper[-1].u1, n)):
        if {p.walls[i].role, p.walls[j].role} == {"back", "side"} and .06 < end-a < 1:
            wall("g5/mullion", a, end, upper[0].z0, upper[0].z1)
    # Only the uninterrupted upper rows receive dark infill.
    for q, r in zip(upper, upper[1:]):
        if .09 < r.u0-q.u1 < .8:
            wall("g5/mullion", q.u1, r.u0, max(q.z0, r.z0), min(q.z1, r.z1))


def visor(op, n, z, mast):
    m = op.shared
    if op.level == BLOCK and not mast:
        return
    op.tag("canopy")
    m.box(.003, n-.003, -.9, .02, z-.14, z-.02, PALE)
    if mast:
        op.tag("antenna")
        x = n*.24
        m.box(x-.055, x+.055, .96, 1.07, z-.2, z+3.4, STEEL)
        if op.level != BLOCK:
            m.box(x-.6, x+.6, .99, 1.04, z+2.55, z+2.62, STEEL)
            for u in (-.48, .48):
                m.box(x+u-.014, x+u+.014, 1, 1.03, z+2.6, z+3.8, PALE)
                m.tube([(x+3*u, 1, z), (x, 1, z+2.2)], .012, STEEL, 4)
    if op.full:
        op.tag("canopy")
        for i in range(1, math.ceil(n/1.5)):
            x = n*i/math.ceil(n/1.5)
            m.box(x-.01, x+.01, -.89, -.015, z-.146, z-.137, STEEL)


def mullion(op, a, b, lo, hi):
    if op.level == BLOCK:
        return
    op.tag("frame")
    op.shared.box(a+.005, b-.005, -.04, .005, lo, hi, ("frame", "{frame}"))


def watch(op, a, b, z):
    m = op.shared
    if op.level == BLOCK:
        return
    op.tag("rail")
    for x in (a+.05, (a+b)/2, b-.05):
        m.box(x-.025, x+.025, -.91, -.86, z-.015, z+1.08, STEEL)
    for h in (.35, .7, 1.07):
        m.box(a+.01, b-.01, -.924, -.853, z+h-.025, z+h+.025, STEEL)
        for u in (a+.05, b-.05):
            m.box(u-.021, u+.021, -.88, .01, z+h-.021, z+h+.021, STEEL)


PIECES = {"g5/seal": seal, "g5/watch": watch, "g5/dock": dock, "g5/sheet": sheet, "g5/skylights": skylights, "g5/visor": visor,
          "g5/mullion": mullion}
