"""What every platform that lifts people has (task 0891d): its railing of tube, a gate, the toe board, the floor, the control box, the lower controls, a harness eye.

All of it is drawn onto a ``_lift.Sheet`` (``m``) inside a ``@drawn(…)`` module; metres, x forward, y left, z up. The numbers come from real sheets and EN 280:
top rail 1.10 m over the floor, a middle rail, a toe board of 0.15 m. Where they are used: ``tasks/0891/PEOPLE-KIT.md``."""
from __future__ import annotations

import math

import numpy as np

from . import _lift as L
from ._lift import FLAT, K, SIDE, TOP, against, bent, bolt, circle, cross, few, laid, rbox, revolve, rounded, slab, tube, unit  # noqa: F401

HIGH, MID, TOE = 1.10, .56, .15
R_TOP, R_MID = .0195, .0165


def rail(m, pts, r=R_TOP, mat="body", node="body", bend=.06, sides=None):
    """One bent tube."""
    m.add(tube("RAILING", mat, bent(pts, bend, 6) if bend and len(pts) > 2 else pts, r, sides or (12 if m.close else 7), node))


def railing(m, pts, z0=0.0, posts=(), mat="body", node="body", closed=False, high=HIGH, mid=MID, bend=.07, r=R_TOP, feet=True):
    """A run of railing along ``pts`` [(x, y), …] at floor height ``z0``: the top rail with bent corners, the middle rail, posts at ``posts`` [(x, y), …]
    (none = at every corner and end). ``closed`` = all the way round."""
    P = [tuple(map(float, p)) for p in pts]
    loop = [*P, P[0]] if closed else P
    if closed:                                                         # begins in the middle of a side: every corner is bent
        c = tuple((np.array(P[-1]) + P[0]) / 2)
        loop = [c, *P, c]
    for h, q in ((high, r), (mid, min(r, R_MID))):
        if h:
            rail(m, [(*p, z0 + h) for p in loop], q, mat, node, bend)
    for p in posts or P:
        a = np.asarray(p, float)
        if not posts and bend:                                         # a corner's post stands where the bent rail passes it
            i = P.index(tuple(a))
            if closed or 0 < i < len(P) - 1:
                b, c = np.array(P[i - 1]), np.array(P[(i + 1) % len(P)])
                w = unit(*(b - a)) + unit(*(c - a))
                a = a + w * bend * .29
        m.add(tube("RAILING", mat, [(*a, z0), (*a, z0 + high)], r * .95, 12 if m.close else 7, node))
        if feet and m.close:
            m.add(rbox("RAIL FOOT", mat, (.070, .070, .008), (*a, z0 + .004), .002, 1, node))


def toe(m, pts, z0=0.0, mat="body", node="body", closed=False, high=TOE, t=.004):
    """The toe board along the same line: a thin sheet with its upper edge folded."""
    P = [np.asarray(p, float) for p in pts]
    for a, b in zip(P, [*P[1:], P[0]] if closed else P[1:]):
        u, n = b - a, np.linalg.norm(b - a)
        ang = math.atan2(u[1], u[0])
        R = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1.0]])
        c = (a + b) / 2
        m.add(rbox("TOE BOARD", mat, (n, t, high), (0, 0, high / 2), .0015, 1, node).moved(R, (*c, z0)))


def tread(m, x0, x1, y0, y1, z, node="body", mat="galv", pitch=.055):
    """A floor of ribbed sheet, its top at ``z``: the sheet and, near, its raised lines."""
    m.add(rbox("FLOOR", mat, (x1 - x0, y1 - y0, .004), ((x0 + x1) / 2, (y0 + y1) / 2, z - .002), .001, 0, node))
    if m.light:
        return
    p = pitch * (1 if m.close else 2)
    xs = np.arange(x0 + p, x1 - p * .5, p)
    m.add(*(rbox("FLOOR RIB", mat, (.012, y1 - y0 - .03, .0022), (x, (y0 + y1) / 2, z + .0008), 0, 0, node) for x in xs))


def grating(m, x0, x1, y0, y1, z, node="body", mat="galv"):
    """An open floor of bars, as boom lifts have: one sees through it from below."""
    if m.light:
        m.add(rbox("FLOOR", mat, (x1 - x0, y1 - y0, .02), ((x0 + x1) / 2, (y0 + y1) / 2, z - .01), 0, 0, node))
        return
    n, k = max(4, round((y1 - y0) / (.045 if m.close else .09))), max(3, round((x1 - x0) / (.10 if m.close else .2)))
    m.add(*(rbox("GRATING", mat, (x1 - x0, .004, .025), ((x0 + x1) / 2, y, z - .0125), 0, 0, node) for y in np.linspace(y0 + .02, y1 - .02, n)))
    m.add(*(rbox("GRATING", mat, (.005, y1 - y0, .010), (x, (y0 + y1) / 2, z - .005), 0, 0, node) for x in np.linspace(x0 + .03, x1 - .03, k)))


def control_box(m, at, turn=0.0, w=.38, d=.22, h=.17, sticks=2, node="body", mat="plastic", guard="body", feet=True):
    """The driver's box on the rail: ``at`` = the middle of its underside, ``turn`` = degrees to the left it is turned (0 = the driver looks along +x, stands
    behind it). A slanting face with levers in rubber boots, a red button, switches, a bow that keeps the levers from being pushed."""
    a = math.radians(turn)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    n0 = len(m.parts)
    o = [(-d / 2, 0), (d / 2, 0), (d / 2, h), (d / 2 - .05, h), (-d / 2, h * .62)]
    if m.light:
        m.add(rbox("CONTROL BOX", mat, (d, w, h * .85), (0, 0, h * .43), 0, 0, node))
        m.parts[n0:] = [p.moved(R, at) for p in m.parts[n0:]]
        return
    m.add(slab("CONTROL BOX", mat, rounded(o, .018, 4), SIDE, -w / 2, w / 2, .006, node))
    s0, s1 = np.array([-d / 2, h * .62]), np.array([d / 2 - .05, h])          # the face, from the driver's edge up
    along = unit(*(s1 - s0))
    up = np.array([-along[1], along[0]])
    face = (np.stack([[0, -1.0, 0], [along[0], 0, along[1]], [up[0], 0, up[1]]], 1), np.array([(s0[0] + s1[0]) / 2, 0, (s0[1] + s1[1]) / 2]))
    long = float(np.linalg.norm(s1 - s0))
    m.add(laid(slab("CONTROL FACE", "ink", rounded([(-w / 2 + .012, -long / 2 + .010), (w / 2 - .012, -long / 2 + .010), (w / 2 - .012, long / 2 - .010), (-w / 2 + .012, long / 2 - .010)], .010, 3), FLAT, -.001, .0012, 0, node), face))
    q = lambda u, v, w_=0.0: face[0] @ np.array([u, v, w_]) + face[1]                                                   # noqa: E731
    for k in range(sticks):
        u = (-.32 + .64 * k / max(sticks - 1, 1)) * w if sticks > 1 else -.28 * w
        stand = lambda p: p.moved(face[0], q(u, .012))                                                       # noqa: E731,B023
        m.add(stand(revolve("LEVER BOOT", "rubber", [(0, 0), (.026, 0), (.024, .006), (.017, .012), (.018, .017), (.012, .024), (.012, .030), (0, .030)], 20, "z", node=node)),
              stand(revolve("LEVER", "plastic", [(0, .028), (.0085, .028), (.0085, .060), (.014, .068), (.016, .092), (.012, .104), (0, .107)], 16, "z", node=node)))
    m.add(revolve("STOP BUTTON", "gasred", [(0, 0), (.010, 0), (.010, .010), (.019, .012), (.020, .019), (.014, .024), (0, .025)], 20, "z", node=node).moved(face[0], q(.02 * w, .020)))
    m.add(*(p for k in range(5) for p in few(revolve("SWITCH", "zinc" if k % 2 else "plastic", [(0, 0), (.007, 0), (.007, .004), (.0035, .006), (.003, .018), (0, .020)], 10, "z", node=node).moved(face[0], q((-.18 + .09 * k) * w, -.052)))))
    if guard:
        g = [q(-w / 2 + .03, .062, -.02), q(-w / 2 + .03, .070, .125), q(w / 2 - .03, .070, .125), q(w / 2 - .03, .062, -.02)]
        m.add(tube("LEVER GUARD", guard, bent(g, .045, 5), .008, 10 if m.close else 6, node))
    m.parts[n0:] = [p.moved(R, at) for p in m.parts[n0:]]


def lower_controls(m, at, to, w=.30, h=.22, node="body"):
    """The controls on the ground: a recessed plate with a key, a red button, a row of rocker switches, a small display. ``at`` on the body, ``to`` = the way it looks."""
    if m.light:
        return
    F = against(at, to)
    m.add(laid(slab("GROUND CONTROLS", "ink", rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .012, 3), FLAT, -.004, .003, .001, node), F))
    put = lambda p, u, v: p.moved(F[0], F[0] @ np.array([u, v, .003]) + F[1])                               # noqa: E731
    m.add(put(revolve("STOP BUTTON", "gasred", [(0, 0), (.010, 0), (.010, .010), (.019, .012), (.020, .019), (.014, .024), (0, .025)], 20, "z", node=node), -w * .34, h * .20),
          put(revolve("KEY SWITCH", "zinc", [(0, 0), (.013, 0), (.013, .006), (.010, .008), (0, .008)], 16, "z", node=node), -w * .34, -h * .22),
          put(rbox("DISPLAY", "led", (w * .30, h * .22, .002), (0, 0, .001), 0, 0, node), .02 * w, h * .24))
    m.add(*(p for k in range(5) for p in few(put(rbox("SWITCH", "plastic", (.018, .030, .010), (0, 0, .005), .003, 1, node), w * (-.12 + .13 * k), -h * .20))))


def eye(m, at, along=(1, 0, 0), mat="signal", node="body"):
    """Where a harness hooks on: a small ring on its plate; ``along`` = the way the ring's plane runs."""
    if not m.close:
        return
    a = unit(*along)
    P = [np.asarray(at, float) + .024 * (math.cos(t) * a + math.sin(t) * np.array([0, 0, 1.0])) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]
    m.add(tube("HARNESS EYE", mat, P, .0055, 8, node, closed=True), rbox("EYE PLATE", mat, (.05, .05, .006), np.asarray(at, float) - [0, 0, .027], .001, 1, node))


def basket(m, W, D, node="body", mat="body", floor="galv", gate="side", box=True, sticks=2, high=HIGH, x0=0.0, z0=0.0):
    """A boom lift's basket, 0 = the middle of its rear edge at the floor's underside: ``W`` across, ``D`` forward. The floor's frame, a grating, the railing all
    round with its toe board, a way in (``gate`` "side" = on the left under a sliding bar, "rear" = a small door), the control box on the front rail, two eyes."""
    f, y = z0 + .055, W / 2 - .022
    a, b = x0 + .022, x0 + D - .022
    frame = [(x0 + .02, -y), (x0 + D - .02, -y), (x0 + D - .02, y), (x0 + .02, y)]
    m.add(*(rbox("BASKET FRAME", mat, (D, .045, .045), (x0 + D / 2, q * y, z0 + .0225), .004, 1, node) for q in (1, -1)), *(rbox("BASKET FRAME", mat, (.045, W - .089, .045), (x, 0, z0 + .0225), .004, 1, node) for x in (a, x0 + D / 2, b)))
    grating(m, x0 + .02, x0 + D - .02, -y, y, f + .012, node, floor)
    corners = [(a, -y), (b, -y), (b, y), (a, y)]
    if m.light:
        railing(m, corners, z0 + .04, mat=mat, node=node, closed=True, high=high, mid=high * .5, bend=0)
        return
    inner = [(a, y * .33), (a, -y * .33), (b, y * .33), (b, -y * .33)] if W > 1.4 else [(b, 0)]
    if gate == "side":                                                # the opening in the left side, a bar that slides up across it
        s0, s1 = x0 + D * .5 - min(.30, D * .36), x0 + D * .5 + min(.30, D * .36)
        rail(m, [(*p, z0 + .04 + high) for p in (((a + b) / 2, y), corners[3], corners[0], corners[1], corners[2], ((a + b) / 2, y))], R_TOP, mat, node, .07)
        rail(m, [(*p, z0 + .04 + high * .5) for p in ((s0, y), corners[3], corners[0], corners[1], corners[2], (s1, y))], R_MID, mat, node, .07)
        m.add(tube("BASKET GATE", "signal", [(s0 - .02, y, z0 + .04 + high * .5), (s1 + .02, y, z0 + .04 + high * .5)], R_MID * .8, 10, node))
        inner += [(s0, y), (s1, y)]
    else:                                                             # a small door in the rear, on the left
        g0, g1 = y - .06, y - .62
        for h, r in ((high, R_TOP), (high * .5, R_MID)):
            rail(m, [(*p, z0 + .04 + h) for p in ((a, g1), corners[0], corners[1], corners[2], corners[3], (a, g0))], r, mat, node, .07 if g0 < y - .09 else .05)
        ps = bent([(a, g0 - .03, z0 + .12), (a, g0 - .03, z0 + .02 + high), (a, g1 + .03, z0 + .02 + high), (a, g1 + .03, z0 + .12)], .06, 5)
        m.add(tube("BASKET GATE", mat, [*ps, ps[0]], R_MID, 10, node), tube("BASKET GATE", mat, [(a, g0 - .03, z0 + high * .55), (a, g1 + .03, z0 + high * .55)], R_MID * .85, 10, node))
        inner = [q for q in inner if not (q[0] == a and g1 - .05 < q[1])] + [(a, g1)]
    for p in [(x + (.02 if x == a else -.02), q - math.copysign(.02, q)) for x, q in corners] + inner:
        m.add(tube("RAILING", mat, [(*p, z0 + .04), (*p, z0 + .04 + high)], R_TOP * .92, 12 if m.close else 7, node))
    line = [(s0, y), corners[3], corners[0], corners[1], corners[2], (s1, y)] if gate == "side" else [(a, y - .66), corners[0], corners[1], corners[2], corners[3]]
    t = .024                                                          # the toe board stands just inside the posts
    mid = np.array([(a + b) / 2, 0.0])
    toe(m, [mid + (np.array(p) - mid) * [1 - t / (D / 2), 1 - t / (W / 2)] for p in line], z0 + .058, mat, node)
    if box:
        control_box(m, (b - .125, -y * .30, z0 + .04 + high - .10), 0, min(.42, W * .4), node=node, sticks=sticks, guard=mat)
        m.add(*(rbox("BOX BRACKET", "blackpaint", (.10, .030, .008), (b - .035, -y * .30 + e, z0 + .04 + high + .012), .002, 1, node) for e in (-.10, .10)))
    eye(m, (a + .05, y - .10, z0 + .10), (1, 0, 0), node=node)
    eye(m, (a + .05, -y + .10, z0 + .10), (1, 0, 0), node=node)
