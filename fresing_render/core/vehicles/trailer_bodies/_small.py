"""Shared by the bodies of small trailers (task 0884i, no Blender): walls cut from a side view, bent roofs, windows, doors in a side, corner legs,
wheel boxes, cloth hoods. Places as in ``trailer_chassis/_kit.Bench``: d behind the bed's front edge, y to the left, z up from the bed."""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..kit import SIDE, Door, plate, rect, revolve
from ..spec import Field, Option

GROUND = lambda v: -v.floor                                            # noqa: E731 – the road, in a body's own coordinates


def span(q, a, b):
    """(y from, y to) of what lies between ``a`` and ``b`` from the middle, on the left (q = 1) or the right (−1)."""
    return (min(q * a, q * b), max(q * a, q * b))


def _pick(s, n):
    """Pieces of a round corner: ``n`` close by, 3, 1."""
    return n if s.v.close else min(n, 3) if s.near else 1


# --------------------------------------------------------------------------------------------- walls from a side view
def grown(line, t):
    """The open line [(d, z)] moved ``t`` to its left."""
    P = np.asarray(line, float)
    e = np.diff(P, axis=0)
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    n = np.column_stack([-e[:, 1], e[:, 0]])
    m = np.vstack([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    k = np.r_[1.0, np.maximum(.5, np.einsum("ij,ij->i", n[:-1], m[1:-1])), 1.0]
    return P + m * (t / k)[:, None]


def bent(s, name, mat, line, w, t=.028, node="body", zone=None):
    """A sheet ``w`` wide bent along ``line`` [(d, z)] (front low – up – over the roof to the rear), ``t`` thick to the inside."""
    a, b = np.asarray(line, float), grown(line, -t)
    f = [(s.x(d), z) for d, z in np.vstack([a, b[::-1]])]
    s.add(plate(name, mat, f, SIDE, -w / 2, w / 2, 0, node), zone=zone)


def curve(*pts, r=.12, seg=5):
    """A line with round corners: [(d, z) or (d, z, radius)]."""
    P, out = [(*p, r)[:3] for p in pts], []
    seg = max(1, seg)
    for k, (d, z, q) in enumerate(P):
        if k in (0, len(P) - 1) or q <= 0:
            out.append((d, z))
            continue
        a, b, c = np.array(P[k - 1][:2]), np.array((d, z)), np.array(P[k + 1][:2])
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        half = math.acos(float(np.clip(u @ v, -1, 1))) / 2
        cut = min(q / math.tan(half), .49 * np.linalg.norm(a - b), .49 * np.linalg.norm(c - b))
        R = cut * math.tan(half)
        m = b + (u + v) / np.linalg.norm(u + v) * R / math.sin(half)
        a0, a1 = (math.atan2(*(b + w * cut - m)[::-1]) for w in (u, v))
        turn = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [tuple(m + R * np.array([math.cos(a0 + turn * f), math.sin(a0 + turn * f)])) for f in np.linspace(0, 1, seg + 1)]
    return out


def sides(s, name, mat, outline, w, t=.028, left=(), right=(), node="body", zone=None):
    """Both side walls, cut to ``outline`` [(d, z)]; ``left`` / ``right`` = holes in each (outlines)."""
    for q, holes in ((1, left), (-1, right)):
        s.side_plate(name, mat, outline, span(q, w / 2 - t, w / 2), both=False, node=node, holes=[list(h) for h in holes])


def edging(s, name, mat, line, w, r=.016, node="body"):
    """A rail along the edge where a side wall meets the bent sheet."""
    P = [(d, z) for d, z in line]
    for q in (1, -1):
        s.tube(name, mat, [(d, q * (w / 2 - r * .4), z - r * .3) for d, z in P], r, 8 if s.v.close else 5, node=node)


def hole(a, b, z0, z1, r=.05, seg=4):
    return rect(a, z0, b, z1, r, seg)


def arch(d, z, r, low, seg=12):
    """A wheel's opening in a side wall: open downwards to ``low``."""
    a = np.linspace(0, math.pi, seg)
    return [(d + r, low), *[(d + r * math.cos(t), z + r * math.sin(t)) for t in a], (d - r, low)]


def window(s, q, y, a, b, z0, z1, node="body", mat="smoke", r=.05, out=.012, frame="black"):
    """A pane that stands a little proud of the wall at ``y``."""
    if not s.near:
        s.box("WINDOW", mat, (a, b), span(q, y - .004, y + .006), (z0, z1), 0, 0, node=node)
        return
    n = 5 if s.v.close else 3
    s.side_plate("WINDOW RUBBER", frame, rect(a - .014, z0 - .014, b + .014, z1 + .014, r + .014, n), span(q, y - .010, y + .005), both=False, node=node, holes=[rect(a + .003, z0 + .003, b - .003, z1 - .003, r, n)])
    s.side_plate("WINDOW", mat, rect(a, z0, b, z1, r, n), span(q, y - .006, y + out), both=False, node=node, bevel=.005 if s.v.close else 0)


def side_leaf(s, node, q, y, a, b, z0, z1, mat="body", hinge="front", far=110.0, r=.05, thick=.032, glass=None, on="", handle=True, name="SIDE DOOR", zone=None):
    """A door in the side at ``y`` (its outer face) from ``a`` to ``b``: turns out about its front or its rear edge. ``glass`` = (d0, d1, z0, z1) of its window."""
    n = 5 if s.v.close else 3 if s.near else 1
    g = .006
    f = [(s.x(d), z) for d, z in rect(a + g, z0 + g, b - g, z1 - g, r, n)]
    holes = [[(s.x(d), z) for d, z in rect(*glass[:1], glass[2], glass[1], glass[3], .04, n)]] if glass and s.near else []
    s.add(plate(name, mat, f, SIDE, *span(q, y - thick, y + .002), .004 if s.v.close else 0, node, holes), zone=zone)
    if glass:
        window(s, q, y + .002, *glass, node=node, r=.04, out=.006)
    front = hinge == "front"
    h, o = (a, b) if front else (b, a)
    way = 1 if front else -1
    if s.near:
        for z in (z0 + .16 * (z1 - z0), z1 - .16 * (z1 - z0)):
            s.box("SIDE HINGE", "galv", (min(h - way * .035, h + way * .055), max(h - way * .035, h + way * .055)), span(q, y - .002, y + .014), (z - .035, z + .035), .005, node=node)
        if handle:
            zc = z0 + min(1.0, .5 * (z1 - z0))
            s.box("DOOR HANDLE", "black", (min(o - way * .17, o - way * .05), max(o - way * .17, o - way * .05)), span(q, y, y + .030), (zc - .022, zc + .022), .010, 2 if s.v.close else 1, node=node)
    s.m.doors[node] = Door((s.x(h), q * (y + .012), (z0 + z1) / 2), "z", -q * way * far, on)


def flap_up(s, node, q, y, a, b, z0, z1, mat="body", far=85.0, thick=.028, name="SIDE FLAP", on="", louvres=0, zone=None):
    """A flap in the side that swings up about its upper edge."""
    s.box(name, mat, (a + .006, b - .006), span(q, y - thick, y), (z0 + .005, z1 - .005), .010, 2 if s.v.close else 1, node=node, zone=zone)
    if s.near:
        for k in range(louvres):
            z = z0 + (z1 - z0) * (.25 + .5 * k / max(1, louvres - 1))
            s.box("LOUVRE", "black", (a + .12, b - .12), span(q, y - .004, y + .005), (z - .008, z + .010), .003, node=node)
        for d in (a + .12, b - .12):
            s.box("FLAP LATCH", "black", (d - .045, d + .045), span(q, y, y + .012), (z0 + .035, z0 + .085), .006, node=node)
    s.m.doors[node] = Door((s.x((a + b) / 2), q * (y - .004), z1), "x", q * far, on)


def rear_ramp(s, node, d, w, z0, high, mat="body", ground=-.5, name="RAMP", thick=.05, skin="dark", on="", mesh=False):
    """One across the rear, hinged at its foot: closed it is the rear wall, open its upper edge lies on the road. -> its reach behind ``d``."""
    if mesh and s.near:                                               # a frame with bars across
        for y in (-w / 2 + .03, 0, w / 2 - .03):
            s.box(name, mat, (d - thick, d), (y - .025, y + .025), (z0, z0 + high), .004, node=node)
        for z in np.linspace(z0 + .02, z0 + high - .02, max(4, round(high / (.075 if s.v.close else .14)))):
            s.box(name + " BAR", mat, (d - thick * .8, d - thick * .1), (-w / 2 + .01, w / 2 - .01), (z - .014, z + .014), .002, 0, node=node)
    else:
        s.box(name, mat, (d - thick, d), (-w / 2, w / 2), (z0, z0 + high), .010, 1, node=node)
        if s.near:
            s.box(name + " SKIN", skin, (d - thick - .004, d - thick + .001), (-w / 2 + .04, w / 2 - .04), (z0 + .03, z0 + high - .03), 0, 0, node=node)
            for z in np.arange(z0 + .16, z0 + high - .06, .22):       # treads
                s.box(name + " TREAD", "alu", (d - thick - .016, d - thick), (-w / 2 + .10, w / 2 - .10), (z - .012, z + .012), .003, 0, node=node)
    for y in (-w / 2 + .16, w / 2 - .16) if s.near else ():
        s.tube("RAMP HINGE", "galv", [(d + .004, y - .06, z0), (d + .004, y + .06, z0)], .014, 8, node=node)
    drop = min(.95, (z0 - ground) / high)
    s.m.doors[node] = Door((s.x(d + .004), 0.0, z0), "y", 90.0 + math.degrees(math.asin(drop)), on)
    return high * math.sqrt(1 - drop * drop)


def rear_flap(s, node, d, w, z0, z1, mat="body", far=95.0, name="REAR FLAP", thick=.03, on=""):
    """One across the rear that swings up."""
    s.box(name, mat, (d - thick, d), (-w / 2, w / 2), (z0, z1), .010, 1, node=node)
    if s.near:
        s.box("FLAP LATCH", "black", (d, d + .016), (-.07, .07), (z0 + .05, z0 + .10), .006, node=node)
    s.m.doors[node] = Door((s.x(d - .01), 0.0, z1), "y", -far, on)


def slide_ramp(s, name, d0, d1, y, z, w, ground, mat="alu"):
    """A ramp that is kept under the bed from ``d0`` to ``d1`` (the bed's end), pulled out and laid down: two parts, ``<name>_out`` and ``<name>``."""
    L, node, q = d1 - d0, name, name + "_out"
    drop = min(.9, (z - .050 - ground) / L)                         # (its beams are 55 mm high: their lower edge lies on the road)
    s.m.doors[q] = Door((s.x(d1), y, z), "slide", (-L, 0.0, 0.0))
    s.m.doors[node] = Door((s.x(d0), y, z), "y", math.degrees(math.asin(drop)), q)
    for e in (-w / 2 + .02, w / 2 - .02):
        s.box("RAMP BEAM", mat, (d0, d1), (y + e - .02, y + e + .02), (z - .055, z), .004, node=node)
    n = max(3, round(L / (.10 if s.v.close else .20 if s.near else 9)))
    if s.near:
        for d in np.linspace(d0 + .03, d1 - .03, n):
            s.box("RAMP RUNG", mat, (d - .016, d + .016), (y - w / 2 + .03, y + w / 2 - .03), (z - .030, z - .003), .003, 0, node=node)
    else:
        s.box("RAMP RUNG", mat, (d0, d1), (y - w / 2, y + w / 2), (z - .04, z - .01), 0, 0, node=node)
    return {q: 1.0, node: 1.0}


# --------------------------------------------------------------------------------------------- what it stands on when it is left alone
STEADIES = Field("steadies", "Corner legs", (Option("up", "Up", 1), Option("down", "Down to the road", 0)))
CORNERS = ("fl", "fr", "rl", "rr")
STEADY_NAMES = {f"steady_{n}": f"Corner leg, {a} {b}" for n, a, b in (("fl", "front", "left"), ("fr", "front", "right"), ("rl", "rear", "left"), ("rr", "rear", "right"))}
STEADY_AWAY = {("steadies", "down"): {n: 1.0 for n in STEADY_NAMES}}


def steadies(s, a, b, y, top, ground, out=0.0, mat="galv", r=.028):
    """Four legs at ``a`` and ``b``: a tube, in it the one with the foot that slides down to the road. ``out`` = arms to the side, so far."""
    for n in CORNERS:
        d, q = a if n[0] == "f" else b, 1 if n[1] == "l" else -1
        up = min(.42, max(.10, .55 * (top - ground) - .10))
        c = q * (y + out)
        s.tube("STEADY", mat, [(d, c, top - .02), (d, c, ground + up + .06)], r, 12 if s.v.close else 6)
        if out:
            s.box("STEADY ARM", mat, (d - .03, d + .03), span(q, y - .10, y + out), (top - .10, top - .04), .006)
        else:
            s.box("STEADY HOLDER", mat, (d - .05, d + .05), span(q, y - .05, y + .05), (top - .10, top - .025), .006)
        node = "steady_" + n
        s.tube("STEADY LEG", "steel", [(d, c, ground + up + .30 * (top - ground)), (d, c, ground + up + .02)], r * .78, 10 if s.v.close else 6, node=node)
        s.add(revolve("STEADY FOOT", mat, [(0, 0), (.075, 0), (.080, .012), (.030, .030), (0, .034)], s.v.pick(20, 12, 6), "z", node=node).moved(t=(s.x(d), c, ground + up)))
        if s.near:
            s.tube("STEADY CRANK", "steel", [(d, c, top - .02), (d, c, top + .03), (d + .07, c, top + .03), (d + .07, c, top + .08)], .007, 6)
        s.m.doors[node] = Door((s.x(d), c, ground + up), "slide", (0.0, 0.0, -up))


# --------------------------------------------------------------------------------------------- cloth and lids
def hood(s, d0, d1, w, z0, z1, mat="tarp", r=.10, node="body", bows=None, name="TARP HOOD"):
    """A cloth hood over bows: tight on them, a little in between; a rope holds it along the lower edge."""
    n = bows or max(2, round((d1 - d0) / .62))
    per, seg = ((6, 5) if s.v.close else (4, 3)) if s.near else (1, 1)
    out = []
    for d in np.linspace(d0, d1, n * per + 1):
        f = abs(math.sin(math.pi * n * (d - d0) / (d1 - d0))) if s.near else 0
        half, top = w / 2 - .012 * f, z1 - .020 * f
        out.append((s.x(d), curve((half, z0, 0), (half, top, r), (-half, top, r), (-half, z0, 0), seg=seg)))
    s.add(S.loft(name, mat, out, angle=50, node=node))
    if s.near:
        for q in (1, -1):
            k = max(3, round((d1 - d0) / (.18 if s.v.close else .36)))
            at = np.linspace(d0 + .05, d1 - .05, k)
            s.tube("TARP ROPE", "grey", [(d, q * (w / 2 + .006), z0 + (.055 if i % 2 else .02)) for i, d in enumerate(at)], .004, 4, node=node)


def tread_floor(s, d0, d1, w, z=.004, mat="alu", node="body", name="TREAD FLOOR"):
    """Chequer plate over the frame."""
    s.box(name, mat, (d0, d1), (-w / 2, w / 2), (z - .008, z), .002, 0, node=node)
    if s.v.close:
        rows, k = np.arange(d0 + .06, d1 - .04, .12), 0
        for d in rows:
            for y in np.arange(-w / 2 + .06 + .06 * (k % 2), w / 2 - .05, .12):
                s.box(name + " STUD", mat, (d - .014, d + .014), (y - .004, y + .004), (z, z + .003), 0, 0, node=node)
            k += 1


def wheel_boxes(s, v, w, high=.05, mat="grey"):
    """Boxes over wheels that stand within the body. ``v.axles`` count from the ball: ``v.ahead`` brings them to the body's zero."""
    r, a = v.tyre_r + high, [d + v.ahead for d in v.axles]
    z = 2 * v.tyre_r - v.floor + high
    if z > .01:
        s.box("WHEEL BOX", mat, (a[0] - r, a[-1] + r), (w / 2 - v.tyre_w - .10, w / 2 - .03), (z - .02, z), .008, both=True)
        s.box("WHEEL BOX", mat, (a[0] - r + .001, a[-1] + r - .001), (w / 2 - v.tyre_w - .099, w / 2 - v.tyre_w - .08), (.0, z - .002), .002, both=True)
        for d in (a[0] - r, a[-1] + r - .02):
            s.box("WHEEL BOX", mat, (d + (.002 if d < a[0] else -.002), d + (.022 if d < a[0] else .018)), (w / 2 - v.tyre_w - .098, w / 2 - .032), (.0, z - .003), .002, both=True)
    return r


def arches(v, more=.045, low=-1.0):
    """The openings of the side walls over the wheels: [outline]."""
    return [arch(d + v.ahead, v.tyre_r - .012 - v.floor, v.tyre_r + more, low, 16 if v.close else 10 if v.near else 6) for d in v.axles]


def guard_lips(s, v, w, mat="black", more=.045):
    """A narrow lip round each wheel opening."""
    if not s.near:
        return
    for o in arches(v, more, 0.0):
        P = [(d, z) for d, z in o[1:-1] if z > -.10]
        s.tube("ARCH LIP", mat, [(d, w / 2 + .004, z) for d, z in P], .010, 6, both=True)
