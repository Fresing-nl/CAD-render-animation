"""Forklifts: the choices every design has, the mast, the driver's place, the roof guard (task 0836f1; designs ``designs/forklift_*.py``).

Coordinates as every vehicle: the front (drive) axle at x = 0, the forks forward. Parts that move: ``mast`` (tilts about the drive axle),
``mast_in`` (the inner rails go up half as far as the forks), ``forks``.
"""
from __future__ import annotations

from .machines import *  # noqa: F401,F403
from .machines import near
from .parts import seat, steering
from .spec import Field, Kind, Option

KINDS = (Kind(
    "forklift", "Forklift", "machine",
    (Field("mast", "Forks", (Option("low", "Forks low, as it drives", 4), Option("up", "Forks up", 1))),
     Field("load", "Load", (Option("none", "Empty", 3), Option("pallet", "A pallet with cartons", 1))),
     Field("extra", "Extras", (Option("beacon", "Beacon", 3), Option("none", "None", 1)))),
    weight=.6, plates=False),)


def channel(a, b, t):
    """A mast rail's outline from above, for the left side: ``a`` deep (along x from 0), ``b`` wide, open to the middle (y −)."""
    return [(0, 0), (a, 0), (a, -b), (a - t * 1.3, -b), (a - t * 1.3, -t), (t * 1.3, -t), (t * 1.3, -b), (0, -b)]


def mast(m, x, width, high, up=0.0, deep=.13, wall=.055, tilt_at=None, foot=.07, chain_y=.12, mat="black"):
    """Two outer rails, two inner ones that go up ``up`` / 2, cross members, lift cylinders behind the rails, chains over their wheels.
    ``x`` = the rails' rear side. Returns where the carriage begins (x)."""
    t, out, h2 = deep * .13, m.parts, up / 2
    left = []
    for nm, off, node, z0, z1, d in (("MAST RAIL", 0, "mast", foot, high, deep), ("INNER RAIL", wall * .82, "mast_in", foot + .03 + h2, high - .015 + h2, deep * .80)):
        o = np.array(channel(d, wall, t)) + [x + (deep - d) * .6, width / 2 - off]
        left.append(plate(nm, mat, o, TOP, z0, z1, .003 if near() else 0, node))
    cy = width / 2 - wall * .9
    r = deep * .22
    left += [tube("LIFT CYLINDER", mat, [(x - r * 1.05, cy, foot + .02), (x - r * 1.05, cy, high * .93)], r, 14, "mast"),
             tube("LIFT ROD", "chrome", [(x - r * 1.05, cy, high * .93), (x - r * 1.05, cy, high - .03 + h2)], r * .62, 10, "mast_in")]
    if tilt_at is not None:
        left += cylinder("TILT CYLINDER", tilt_at, (x - .01, abs(tilt_at[1]), tilt_at[2] + .10), .030 * width, .62)
        left.append(rbox("TILT LUG", mat, (.07, .05, .10), (x - .01, abs(tilt_at[1]), tilt_at[2] + .10), .008, 1, "mast"))
    cz = high - .10 + h2                                                        # the chain wheels under the inner rails' top
    rc = deep * .36
    left.append(revolve("CHAIN WHEEL", "castiron", [(rc * .35, -.018), (rc, -.018), (rc * .86, -.008), (rc * .86, .008), (rc, .018), (rc * .35, .018)], 24).moved(t=(x + deep * .5, chain_y, cz), node="mast_in"))
    fz = foot + .16 + up
    for dx, z0, node in ((rc * .92, fz + .30, "mast_in"), (-rc * .92, high * .55, "mast_in")):
        left.append(rbox("CHAIN", "grease", (.012, .026, max(cz - z0, .05)), (x + deep * .5 + dx, chain_y, (cz + z0) / 2), 0, 0, node))
    out += left + [p.mirrored() for p in left]
    w = width - .01
    for z, h, node, dx in ((foot + .10, .16, "mast", -.012), (high * .56, .09, "mast", -.012), (high - .06, .10, "mast", -.012),
                           (high - .055 + h2, .085, "mast_in", deep * .45), (foot + .16 + h2, .10, "mast_in", deep * .30)):
        ww = w if node == "mast" else w - wall * 1.9
        out.append(rbox("MAST CROSS", mat, (.03, ww, h), (x + dx, 0, z), .006, 1, node))
    if near():
        for y in (-.045, -.015, .015):                                           # the hoses for what the forks can do
            out.append(tube("MAST HOSE", "black", [(x + deep * .2, y, foot + .4 + up), (x + deep * .2, y, cz - .10), (x + deep * .5, y, cz + .02), (x + deep * .8, y, cz - .10), (x + deep * .8, y, fz + .35)], .009, 6, "mast_in", spline=3))
    return x + deep


def low_seat(w=.48, high=.70):
    """The driver's seat of a machine: cushion and a short back, no head rest; its cushion's underside about at z = 0.22."""
    out = []
    for q in seat(near=near(), w=w)[:2]:
        k = np.array([.92, 1.0, high if len(out) else 1.0])
        z0 = .40 if len(out) else 0.0
        V = (q.V - [0, 0, z0]) * k + [0, 0, z0]
        N = q.N / k
        q.V, q.N = V, N / np.linalg.norm(N, axis=1, keepdims=True)
        out.append(q)
    if near():
        for s in (1, -1):
            out.append(rbox("SEAT ARM", "seat", (.26, .055, .045), (-.08, s * (w / 2 + .035), .56), .02, 2))
            out.append(rbox("SEAT RAIL", "steel", (.36, .025, .02), (0, s * w * .3, .235), .003, 1))
    return out


def driver(m, x, z, floor, wheel, seat_w=.48, console=True, y0=0.0):
    """Seat on the hood at (x, z), the steering wheel's middle at ``wheel`` (x, z), column, dash, floor plate, pedals, levers."""
    out = m.parts
    out += [p.moved(t=(x, y0, z - .225)) for p in low_seat(seat_w)]
    a = math.radians(-28)
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    wx, wz = wheel
    axis = R @ np.array([1.0, 0, 0])
    turn = np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])                        # it lies nearly flat, as in any forklift
    out += [p.moved(R @ turn, (wx, y0, wz)) for p in steering(.165, near())]
    out.append(tube("STEERING COLUMN", "black", [(wx, y0, wz - .03), (wx + .16, y0, wz - .34)], .035, 10))
    m.steer = ((wx, y0, wz), tuple((R @ turn @ np.array([1.0, 0, 0])).tolist()))
    if near():
        out += [rbox("PEDAL", "black", (.08, .07, .015), (wx + .10, y0 + y, floor + .10), .004, 1).moved() for y in (-.20, -.08, .16)]
        out += levers(wx + .06, y0 - .26, wz - .13, 4)
        if console:
            out.append(rbox("INSTRUMENTS", "gloss", (.05, .20, .12), (wx + .22, y0 + .20, wz + .02), .012, 1))
    return axis


def guard(m, left, roof, a=.055, b=.075, mat="black", bars=8, across=True, bend=.18, glass=False, bar_=(.030, .012), feet=None):
    """The driver's roof guard: ``left`` = one or two post paths of the left side, ``roof`` = (x0, x1, half width, z at x0, z at x1)."""
    out = m.parts
    for pts in left:
        q = post("GUARD POST", mat, pts, a, b, (1, 0, .35), .014, bend)
        out += [q, q.mirrored()]
    x0, x1, hw, z0, z1 = roof
    zz = lambda x: z0 + (z1 - z0) * (x - x0) / (x1 - x0)                         # noqa: E731
    for x in (x0, x1):
        out.append(rbox("GUARD FRAME", mat, (b, 2 * hw, a), (x, 0, zz(x)), .012, 1))
    if across:
        for x in np.linspace(x0, x1, bars + 2)[1:-1]:
            out.append(rbox("GUARD BAR", mat, (bar_[1], 2 * hw, bar_[0]), (x, 0, zz(x)), .003, 1))
    else:
        for y in np.linspace(-hw, hw, bars + 2)[1:-1]:
            out.append(post("GUARD BAR", mat, [(x0, y, z0), (x1, y, z1)], bar_[1], bar_[0], (0, 1, 0), .003, .01))
    if glass:
        o = [(x0, -hw), (x1, -hw), (x1, hw), (x0, hw)]
        out.append(pane("ROOF GLASS", o, TOP, 0).moved(np.array([[1, 0, 0], [0, 1, 0], [(z1 - z0) / (x1 - x0), 0, 1]]), (0, 0, z0 - (z1 - z0) / (x1 - x0) * x0 + .03)))


def lift_of(sp, most):
    return most if sp["mast"] == "up" else .10
