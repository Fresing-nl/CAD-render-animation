"""What a trailer looks like from below (task 0884d): beams with holes and welds, bearers, members, the king pin's plate, legs, pipes, valves,
hose heads, the lamp bar. ``Bench`` (``_kit.py``) draws every module's beams, legs and rear bar with these, so a new frame gets them by itself.

Places are (d, y, z), d to the rear. ``s`` = the ``Bench``: ``s.close`` = Close-up, ``s.near`` = Close-up and Normal; Traffic keeps ``trailer_parts``'
plain shapes. The pieces themselves (bolts, bellows, brake cylinders, eyes, hoses) are the trucks' own: ``chassis/_steel.py``.
"""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..kit import FRONT, SIDE, bar, circle, plate, revolve, rounded, tube

X = lambda d, y, z: (-d, y, z)                                                                          # noqa: E731


def at(line, d) -> float:
    """The height of a line [(d, z)] at d."""
    P = np.asarray(line, float)
    return float(np.interp(d, P[:, 0], P[:, 1]))


# --------------------------------------------------------------------------------------------- plates and bolts
def across(s, name, mat, outline, d, t=.008, holes=(), both=False, bevel=0.0):
    """A plate that stands across the trailer: its outline (y, z), from d to d + t."""
    s.add(plate(name, mat, outline, FRONT, -d - t, -d, bevel if s.close else 0, holes=[circle(*h, 14 if s.close else 6) for h in holes]), both=both)


def bolts(s, name, places, look, af=.024, h=.015, mat="steel", both=False):
    """Bolt heads at (d, y, z), seen from ``look`` (d, y, z). Close-up only."""
    if s.close and len(places):
        s.add(S.bolts(name, mat, [X(*p) for p in places], X(*look), af, h), both=both)


def hose(s, name, mat, pts, r=.0075, n=6, both=False, spline=4):
    s.add(tube(name, mat, [X(*p) for p in pts], r, n if s.close else 4, spline=spline if s.close else 2), both=both)


def I(h, w, tf, tw) -> list:                                                                            # noqa: E743
    """An I across the way it runs: [(up, aside)]."""
    a, b, c = h / 2, w / 2, tw / 2
    return [(-a, -b), (-a + tf, -b), (-a + tf, -c), (a - tf, -c), (a - tf, -b), (a, -b), (a, b), (a - tf, b), (a - tf, c), (-a + tf, c), (-a + tf, b), (-a, b)]


def weld(s, name, mat, line, y, side, up, r=.008):
    """A bead along a corner: ``line`` [(d, z)], beside a web at y, below (up = -1) or above a flange."""
    sec = [(0, 0), (up * r, 0), (0, side * r)]
    s.add(bar(name, mat, [X(d, y, z) for d, z in line], sec if up * side > 0 else sec[::-1], (0, 0, 1.0), caps=False), both=True)


# --------------------------------------------------------------------------------------------- the beams
def girder(s, top, bottom, y, flange, t, mat):
    """A welded I-beam on each side: a web with round holes, their pressed rims, a flange above and below, stiffeners where it bends."""
    c, w = s.close, .004
    a, b = top[0][0], top[-1][0]
    holes = []
    n = int((b - a - .9) / 1.15) if b - a > 2 else 0
    for d in np.linspace(a + .55, b - .45, n + 1) if n else ():
        hi, lo = min(at(top, d - .1), at(top, d + .1)), max(at(bottom, d - .1), at(bottom, d + .1))
        if hi - lo > .25:
            holes.append((d, (hi + lo) / 2 - .02, min(.075, .20 * (hi - lo))))
    s.add(plate("GIRDER WEB", mat, [(-d, z) for d, z in list(top) + list(bottom)[::-1]], SIDE, y - w, y + w, 0, "body", [circle(-d, z, r, 16 if c else 7) for d, z, r in holes]), both=True)
    sec = [(-t / 2, -flange / 2), (t / 2, -flange / 2), (t / 2, flange / 2), (-t / 2, flange / 2)]
    for line in (top, bottom):
        s.add(bar("GIRDER FLANGE", mat, [(-d, y, z) for d, z in line], sec, (0, 0, 1.0)), both=True)
    kinks = [d for d, _z in bottom[1:-1]]
    for d in kinks:                                                   # a rib outside where the lower flange bends
        lo, hi = at(bottom, d) + t / 2, at(top, d) - t / 2
        if hi - lo > .12:
            across(s, "GIRDER RIB", mat, [(y + w, lo), (y + flange / 2 - .006, lo), (y + flange / 2 - .006, hi), (y + w, hi)], d - .004, .008, both=True)
    if not c:
        return
    for d, z, r in holes:
        s.add(revolve("HOLE RIM", mat, [(r - .001, -.013), (r + .006, -.013), (r + .010, -w), (r + .010, w), (r + .006, .013), (r - .001, .013)], 16, "y", 40, closed=True).moved(t=(-d, y, z)), both=True)
    for line, up in ((top, -1), (bottom, 1)):
        for q in (1, -1):
            weld(s, "WELD", mat, [(d, z + up * t / 2) for d, z in line], y + q * w, q, up)


def bearer(s, d, z, w, h, mat, name="CROSS BEARER"):
    """One I across the frame, its top at z."""
    if h < .045 or not s.near:
        return s.box(name, mat, (d - .025, d + .025), (-w / 2, w / 2), (z - h, z), .003 if h > .02 else 0)
    s.add(bar(name, mat, [X(d, w / 2, z - h / 2), X(d, -w / 2, z - h / 2)], I(h, .046, .007, .005), (0, 0, 1.0)))


def gussets(s, places, z, y, w, mat, deep=.055, reach=.30):
    """Under a bearer, outside the beam: a flat triangle."""
    if s.near and w / 2 - y > .25:
        for d in places:
            across(s, "BEARER GUSSET", mat, [(y + .006, z), (min(y + reach, w / 2 - .06), z), (min(y + reach, w / 2 - .06), z - .008), (y + .006, z - deep)], d - .003, .006, both=True)


def member(s, d, y, z0, z1, mat, name="CROSS MEMBER BEAM", wide=.10):
    """A pressed member between the beams: its web with holes, a lip above and below, an end plate bolted to each beam."""
    if not s.near or z1 - z0 < .07:
        return s.box(name, mat, (d - wide / 2, d + wide / 2), (-y, y), (z0, z1), .006)
    c, h = s.close, z1 - z0
    r = min(.055, h * .27)
    q = [k * .24 for k in (-1, 0, 1)] if h > .12 and y > .36 else []
    y0 = y - .008
    across(s, name, mat, [(-y0, z0), (y0, z0), (y0, z1), (-y0, z1)], d - .004, .008, [(k, (z0 + z1) / 2, r) for k in q])
    for z in (z0, z1 - .008):
        s.box(name, mat, (d - wide / 2 if z == z0 else d - .004, d + .004 if z == z0 else d + wide / 2), (-y0, y0), (z, z + .008), 0, 0)
    s.box("MEMBER PLATE", mat, (d - wide / 2 - .02, d + wide / 2 + .02), (y - .016, y - .006), (z0 + .004, z1 - .004), .002, both=True)
    bolts(s, "FRAME BOLT", [(d + a, y - .016, z) for a in (-wide / 2, wide / 2) for z in (z0 + .032, z1 - .032)], (0, -1, 0), .022, .014, mat, both=True)
    if c:
        for k in q:
            s.add(revolve("HOLE RIM", mat, [(r - .001, -.010), (r + .007, -.010), (r + .009, 0), (r + .007, .010), (r - .001, .010)], 14, "x", 40, closed=True).moved(t=(-d, k, (z0 + z1) / 2)))


# --------------------------------------------------------------------------------------------- pipes, cables, valves
def lines(s, pts, clip=.95, wall=None):
    """Along the frame: the red and the yellow air pipe and the cables, in clamps. ``pts`` = [(d, y, z)] of the middle one; ``wall`` = how
    far the beam's face is from them (+ outwards)."""
    P = np.asarray(pts, float)
    for q, (mat, r) in enumerate((("red_hose", .0065), ("yellow_hose", .0065), ("black", .0105))):
        s.add(tube("AIR PIPE" if q < 2 else "CABLE LOOM", mat, [X(d, y, z - .026 * (q - 1)) for d, y, z in P], r, 6 if s.close else 4))
    if s.close:
        L = P[-1, 0] - P[0, 0]
        for d in np.linspace(P[0, 0] + .3, P[-1, 0] - .2, max(2, round(L / clip))):
            y, z = np.interp(d, P[:, 0], P[:, 1]), np.interp(d, P[:, 0], P[:, 2])
            e = [-.015, .015] if wall is None else sorted((wall, -.014 * np.sign(wall)))
            s.add(S.rbox("PIPE CLAMP", "black", (.022, e[1] - e[0], .088), X(d, y + (e[0] + e[1]) / 2, z), .004, 1))


def valve(s, d, y, z):
    """The brake valve before the first axle: a block with its ports, two silencers, a plug with its cable, pipes to both sides."""
    if not s.near:
        return
    c = s.close
    s.box("BRAKE VALVE", "alu", (d - .075, d + .075), (y - .085, y + .085), (z - .060, z + .055), .012)
    s.box("BRAKE VALVE", "black", (d - .055, d + .055), (y - .070, y + .070), (z + .050, z + .092), .012)
    for q in (-.045, .045):
        s.add(S.turned("VALVE SILENCER", "black", [(0, 0), (.027, 0), (.030, .008), (.030, .040), (.022, .050), (0, .050)], X(d, y + q, z - .058), X(d, y + q, z - 1), 12 if c else 6))
    if c:
        for sd in (1, -1):
            for q in (-.05, 0, .05):
                s.add(S.turned("AIR FITTING", "steel", [(.011, 0), (.011, .016), (.008, .018), (.008, .030), (0, .030)], X(d + q, y + sd * .083, z - .01), X(d + q, y + sd, z - .01), 8))
        bolts(s, "BRAKE VALVE BOLT", [(d + a, y + b, z + .092) for a in (-.04, .04) for b in (-.055, .055)], (0, 0, 1), .014, .008)


def tail_pipes(s, d, y, z, to):
    """From the valve to the axles: hoses in soft bows. ``to`` = [(d, y, z)]."""
    for k, e in enumerate(to if s.close else ()):
        q = 1 if e[1] > 0 else -1
        a = np.array([d - .05 + .05 * (k % 3), y + q * .11, z - .01])
        e = np.asarray(e, float)
        m = (a + e) / 2 + [0, 0, -.035]
        hose(s, "AIR HOSE", "black", [a, a + .18 * (e - a) + [0, q * .044, -.018], m, e], .0065)


def knobs(s, d, y, z):
    """The two valves by the wheels: red parks it, black (blue on some) lets go. On the left beam's outside."""
    if not s.near:
        return
    s.box("PARK VALVE", "black", (d - .085, d + .085), (y, y + .036), (z - .045, z + .045), .006)
    for q, mat in ((-.04, "lens_red"), (.04, "dark")):
        s.add(S.turned("PARK KNOB", mat, [(0, 0), (.009, 0), (.009, .020), (.021, .024), (.023, .030), (.019, .038), (0, .040)], X(d + q, y + .034, z), X(d + q, y + 1, z), 12 if s.close else 6))


# --------------------------------------------------------------------------------------------- the king pin
def king_pin(s, z, front, back, high=.0):
    """The rubbing plate, its front bent up, stiffeners on it (``high`` = the room above it); the 2-inch pin with its bolted ring."""
    if not s.near:
        return None
    c, mat = s.close, s.frame
    o = [(front, z + .040), (front + .012, z + .032), (front + .085, z), (back, z), (back, z + .010), (front + .088, z + .010), (front + .008, z + .044)]
    s.side_plate("SKID PLATE", mat, o, (-.60, .60), both=False)
    for d in [q for q in (front + .22, -.24, .24, back - .10) if front + .15 < q < back - .05] if high > .04 else ():
        s.add(bar("PLATE STIFFENER", mat, [X(d, .575, z + .012 + high / 2), X(d, -.575, z + .012 + high / 2)], [(-high / 2, -.03), (high / 2, -.03), (high / 2, -.022), (-high / 2 + .008, -.022), (-high / 2 + .008, .03), (-high / 2, .03)], (0, 0, 1.0)))
    n = 24 if c else 10
    prof = [(0, -.084), (.0335, -.084), (.0357, -.081), (.0357, -.071), (.0254, -.069), (.0254, -.036), (.0365, -.034), (.0365, -.006), (.040, 0)] if c else [(0, -.084), (.0357, -.084), (.0357, -.070), (.0254, -.069), (.0254, -.036), (.0365, -.034), (.0365, 0)]
    s.add(revolve("KING PIN", "steel", prof, n, "z").moved(t=(0, 0, z)))
    if c:                                                             # the ring it is bolted in with, let into the plate
        s.add(revolve("KING PIN RING", "castiron", [(.040, 0), (.040, -.003), (.094, -.003), (.096, 0)], 28, "z", 30).moved(t=(0, 0, z)))
        bolts(s, "KING PIN BOLT", [(.076 * math.cos(a), .076 * math.sin(a), z - .003) for a in np.radians(np.arange(8) * 45 + 22)], (0, 0, -1), .017, .003, "dark")
        s.add(revolve("GREASE", "dark", [(.10, 0), (.10, -.0012), (.24, -.0012), (.25, 0)], 28, "z", 30).moved(t=(0, 0, z)))
    return True


# --------------------------------------------------------------------------------------------- landing legs
def legs(s, d, top, y, up, style, beam, low):
    """Two square legs, each bolted to a plate on its beam; gearbox and crank on the right one, a shaft across to the left one; braces."""
    from ..kit import Door, rbox
    from ..parts import opened
    c, mat, h = s.close, s.frame, .060 if style == "square" else .054
    foot = .42 if up else 0.0
    s.box("LEG", mat, (d - h, d + h), (y - h, y + h), (.44, top), .012, 2 if c else 1, both=True)
    s.box("LEG COLLAR", mat, (d - h - .010, d + h + .010), (y - h - .010, y + h + .010), (.435, .500), .008, both=True)
    s.box("LEG HEAD", mat, (d - h - .012, d + h + .012), (y - h - .012, y + h + .012), (top - .27, top - .02), .010, both=True)
    s.box("LEG LID", mat, (d - h - .004, d + h + .004), (y - h - .004, y + h + .004), (top - .012, top + .006), .003, both=True)
    side = beam + .07 if low is None else beam                        # the plate on the beam, a box out to the leg
    in_ = y - h - .010
    s.box("LEG PLATE", mat, (d - .15, d + .15), (in_ - .012, in_), (top - .36, top - .03), .003, both=True)
    if in_ - .012 - side > .015:
        s.box("LEG BRACE", mat, (d - .13, d - .05), (side - .06, in_ - .012), (top - .30, top - .08), .004, both=True)
        s.box("LEG BRACE", mat, (d + .05, d + .13), (side - .06, in_ - .012), (top - .30, top - .08), .004, both=True)
    bolts(s, "LEG BOLT", [(d + a, in_, z) for a in (-.115, -.085, .085, .115) for z in (top - .32, top - .23, top - .14, top - .06) if abs(a) > .1 or z in (top - .32, top - .06)], (0, 1, 0), .024, .014, both=True)
    rest = []
    for y0 in (y, -y):
        rest.append(rbox("LEG INNER", "steel", (.088, .088, .64), X(d, y0, .39), .008, 1, "legs"))
        if c:                                                         # the scale of it: grease, a stop, the pin of the foot
            rest += [rbox("LEG STOP", mat, (.10, .10, .014), X(d, y0, .102), .003, 1, "legs")]
        if style == "square":                                         # a rocking foot: half a drum on a turned-up plate
            a = np.radians(np.linspace(180, 0, 9 if c else 5))
            drum = [(-d + .085 * math.cos(q), .020 + .085 * math.sin(q)) for q in a] + [(-d + .085, .018), (-d - .085, .018)]
            rest.append(plate("LEG FOOT", mat, drum, SIDE, y0 - .085, y0 + .085, .004 if c else 0, "legs"))
            o = [(-.150, .034), (-.138, .004), (.138, .004), (.150, .034), (.140, .036), (.131, .016), (-.131, .016), (-.140, .036)]
            rest.append(plate("LEG FOOT", mat, [(-d + q, z) for q, z in o], SIDE, y0 - .13, y0 + .13, 0, "legs"))
            if c:
                rest += [plate("LEG FOOT", mat, [(-d - .036, .03), (-d + .036, .03), (-d + .030, .15), (-d - .030, .15)], SIDE, y0 + q, y0 + q + .012, .002, "legs") for q in (-.062, .050)]
                rest.append(tube("LEG FOOT PIN", "steel", [X(d, y0 - .092, .098), X(d, y0 + .092, .098)], .014, 8, "legs"))
        else:                                                         # two small steel rollers on an axle
            for q in (-.082, .034):
                rest.append(S.turned("LEG WHEEL", mat, [(0, 0), (.040, 0), (.046, .010), (.130, .010), (.135, 0), (.150, 0), (.150, .048), (.135, .048), (.130, .038), (.046, .038), (.040, .048), (0, .048)] if c else [(0, 0), (.15, 0), (.15, .048), (0, .048)], X(d, y0 + q, .150), X(d, y0 + q + 1, .150), 24 if c else 12, 30, "legs"))
            rest.append(tube("LEG FOOT PIN", "steel", [X(d, y0 - .105, .15), X(d, y0 + .105, .15)], .020, 8, "legs"))
    s.m.doors["legs"] = Door(X(d, 0.0, .38), "slide", (0.0, 0.0, .42))
    s.add(opened(rest, s.m.doors, {"legs": 1.0}) if foot else rest)
    # the shaft between the two, the gearbox, the crank folded in its hook
    z = top - .14 if low is None else min(top - .14, low - .04)
    if c:
        s.add(S.turned("LEG SHAFT", mat, [(0, 0), (.026, 0), (.026, .05), (.017, .055), (.017, 2 * in_ - .055), (.026, 2 * in_ - .05), (.026, 2 * in_), (0, 2 * in_)], X(d, -in_, z), X(d, 9, z), 10))
        bolts(s, "LEG BOLT", [(d, q * (in_ - .026), z + .026) for q in (1, -1)], (0, 0, 1), .016, .010)
    else:
        s.tube("LEG SHAFT", mat, [(d, -in_, z), (d, in_, z)], .019, 6)
    g = -y - h - .012
    s.add(plate("LEG GEARBOX", mat, rounded([(-d - .075, top - .25), (-d + .075, top - .25), (-d + .075, top - .05), (-d - .075, top - .05)], .035, 4 if c else 1), SIDE, g - .075, g, .008 if c else 0))
    zc = top - .14
    s.add(S.turned("LEG GEARBOX", mat, [(.045, 0), (.045, .012), (.028, .018), (.028, .045), (0, .045)], X(d, g - .073, zc), X(d, -9, zc), 14 if c else 6))
    bolts(s, "LEG BOLT", [(d + a, g - .075, top + z0) for a in (-.055, .055) for z0 in (-.075, -.225)], (0, -1, 0), .016, .010)
    e = min(-1.13, g - .13)
    s.tube("LEG CRANK", "steel", [(d, g - .10, zc), (d, e, zc), (d + .03, e - .02, zc), (d + .30, e - .02, zc - .012), (d + .32, e - .045, zc - .012), (d + .32, e - .02 - .10 if e > -1.10 else e - .06, zc - .012)], .011, 8 if c else 5)
    if c:
        s.tube("LEG CRANK HOOK", mat, [(d + .06, g - .04, zc + .03), (d + .16, g - .06, zc + .02), (d + .20, e + .02, zc - .03), (d + .20, e - .035, zc - .035), (d + .20, e - .045, zc + .0)], .006, 6)
        s.add(S.turned("LEG CRANK", "black", [(0, 0), (.016, 0), (.017, .03), (.014, .034), (0, .034)], X(d + .32, e - .046, zc - .012), X(d + .32, -9, zc - .012), 10))
    # braces: flat ends, a tube between them
    to = max(.30, min(.55, beam))
    for q in (-1, 1):
        ways = [((d + h, q * y, .60), (d + .46, q * to, top)), ((d, -q * (in_ - .028), .60), (d, q * y * .12, top)) if low is None else ((d, q * (in_ - .028), .60), (d, q * (beam + .02), top))]
        for a, b in ways:
            s.tube("LEG BRACE", mat, [a, b], .021, 8 if c else 5)
            if c:
                s.box("LEG BRACE", mat, (a[0] - .035, a[0] + .035), (a[1] - .034, a[1] + .034) if b[0] == a[0] else (a[1] - .012, a[1] + .012), (a[2] - .045, a[2] + .03), .004)
    if c and low is None:
        across(s, "LEG BRACE", mat, [(-.13, top), (.13, top), (.10, top - .10), (-.10, top - .10)], d - .005, .010)
        bolts(s, "LEG BOLT", [(d - .005, q, top - .055) for q in (-.075, .075)], (-1, 0, 0), .022, .014)


# --------------------------------------------------------------------------------------------- the front's connections
def head(s, d, z):
    """Two hose heads with lids that swing aside, two sockets with their lids, all on a plate; the pipes leave it behind."""
    if not s.near:
        return False
    c = s.close
    s.add(plate("CONNECTION PLATE", s.frame, rounded([(-.43, z - .085), (.43, z - .085), (.43, z + .085), (-.43, z + .085)], .02, 3 if c else 1), FRONT, -d, -d + .010, .002 if c else 0))
    f = d - .010                                                      # its face
    for y, mat in ((-.32, "red_hose"), (.32, "yellow_hose")):
        w = 1 if y > 0 else -1
        s.add(S.turned("HOSE HEAD", "castiron", [(0, 0), (.020, 0), (.020, .022), (.032, .026), (.034, .034), (.034, .058), (.028, .064), (.020, .064), (.018, .058), (0, .058)] if c else [(0, 0), (.022, 0), (.034, .028), (.034, .062), (0, .062)], X(f, y, z), X(f - 1, y, z), 18 if c else 8),
              S.turned("HOSE HEAD SEAL", "rubber", [(.010, .058), (.019, .058), (.018, .066), (.011, .066)], X(f, y, z), X(f - 1, y, z), 14 if c else 6))
        o = rounded([(y - .040, z - .038), (y + .040, z - .038), (y + .040, z + .020), (y + .018, z + .050), (y - .018, z + .050), (y - .040, z + .020)], .012, 3 if c else 1)
        s.add(plate("HOSE HEAD LID", mat, np.asarray(o) + [w * .072, 0], FRONT, -f + .034, -f + .043, .002 if c else 0))
        s.box("HOSE HEAD CLAW", "castiron", (f - .052, f - .034), (y - w * .030 - .020, y - w * .030 + .020), (z - .024, z + .024), .005)
        s.tube("HOSE HEAD PIN", "steel", [(f, y + w * .040, z), (f - .040, y + w * .040, z)], .006, 6)
    for y, r in ((-.12, .034), (.12, .038)):
        s.add(S.turned("SOCKET", "black", [(0, 0), (r + .010, 0), (r + .010, .008), (r, .010), (r, .044), (r - .006, .046), (r - .008, .030), (0, .030)] if c else [(0, 0), (r + .006, 0), (r, .046), (0, .046)], X(f, y, z - .008), X(f - 1, y, z - .008), 18 if c else 8),
              S.turned("SOCKET LID", "black", [(0, 0), (r + .004, 0), (r + .006, .004), (r + .004, .011), (0, .013)], X(f - .047, y, z - .006), X(f - 1, y, z + .16), 18 if c else 8))
        s.box("SOCKET HINGE", "black", (f - .058, f - .030), (y - .014, y + .014), (z + r - .010, z + r + .008), .003)
        bolts(s, "SOCKET BOLT", [(f, y + a * r * .95, z - .008 + b * r * .95) for a in (1, -1) for b in (1, -1)], (-1, 0, 0), .009, .006)
    if c:
        bolts(s, "CONNECTION BOLT", [(f, y, z + q) for y in (-.40, -.22, 0, .22, .40) for q in (-.068, .068)], (-1, 0, 0), .014, .009)
        for y, mat in ((-.32, "red_hose"), (-.12, "black"), (.12, "black"), (.32, "yellow_hose")):          # behind the plate, in under the bed
            hose(s, "HOSE LOOP", mat, [(d + .004, y, z), (d + .05, y, z - .012), (d + .11, y * .85, z - .055), (d + .24, y * .70, z - .065)], .0085 if mat != "black" else .0065)
    return True


def type_plate(s, d, y, z):
    """The maker's plate on the right beam: a small sheet, four rivets, lines of text."""
    if not s.near:
        return
    s.side_plate("TYPE PLATE", "alu", [(d - .07, z - .045), (d + .07, z - .045), (d + .07, z + .045), (d - .07, z + .045)], (-y - .0085, -y - .006), both=False)
    if s.close:
        for k in range(4):
            s.box("TYPE PLATE TEXT", "dark", (d - .055, d + (.05, .02, .045, -.005)[k]), (-y - .0089, -y - .0085), (z + .024 - k * .017, z + .030 - k * .017), 0, 0)


# --------------------------------------------------------------------------------------------- the rear bar
def rear(s, d, z, style, w, h, arms, arm_top, mat):
    """What holds the lamp bar and what is on it beside the lamps: end caps, arm plates with bolts and ribs, cables, the plate's frame."""
    if not s.near:
        return
    c, f = s.close, d
    s.add(plate("BAR END", "black", rounded([(-f, z - h / 2 - .004), (-f + .094, z - h / 2 - .004), (-f + .094, z + h / 2 + .004), (-f, z + h / 2 + .004)], .014, 3 if c else 1), SIDE, w / 2 - .002, w / 2 + .010, .003 if c else 0), both=True)
    s.box("UNDERRUN FOOT", mat, (f - .100, f - .088), (arms - .085, arms + .085), (z - h / 2 + .010, z + h / 2 - .010), .003, both=True)
    bolts(s, "UNDERRUN BOLT", [(f - .100, arms + a, z + b) for a in (-.062, .062) for b in (-h / 2 + .035, h / 2 - .035)], (-1, 0, 0), .024, .015, both=True)
    if arm_top - z > .16:
        s.box("UNDERRUN TOP", mat, (f - .36, f - .08), (arms - .070, arms + .070), (arm_top - .012, arm_top), .003, both=True)
        bolts(s, "UNDERRUN BOLT", [(f - q, arms + a, arm_top - .012) for q in (.32, .12) for a in (-.054, .054)], (0, 0, -1), .022, .014, both=True)
    # Terminate on the outer face of the lamp arm below its mounting plate.
    shoulder = arms + .058
    plug = max(z + .024, min(z + .14, arm_top - .094))
    s.box("LAMP SOCKET", "black", (f - .232, f - .17), (arms + .013, shoulder), (plug - .022, plug + .022), .004, both=True)
    hose(s, "LAMP CABLE", "black", [(f - .094, w / 2 - .20, z + .02), (f - .145, (w / 2 - .20 + shoulder) / 2, z - .012),
                                    (f - .20, shoulder + .036, plug - .018), (f - .20, shoulder, plug)], .008, 6, both=True)
    if c:
        for q in (-.27, .27):                                         # the number plate's frame
            s.box("PLATE HOLDER", "black", (f - .002, f + .009), (q - .006, q + .006), (z - .060, z + .060), .002)
        for q in (-.060, .060):
            s.box("PLATE HOLDER", "black", (f - .002, f + .009), (-.264, .264), (z + q - .004, z + q + .004), .002)
        bolts(s, "LAMP SCREW", [(f + .001, w / 2 - .028 - q, z + b) for q in (0.0,) for b in (-h / 2 + .014, h / 2 - .014)], (1, 0, 0), .010, .005, both=True)


# --------------------------------------------------------------------------------------------- what runs along a frame of two beams
def service(s, top, bottom, y, axles, r, front, members=True):
    """Pipes along the left beam, the brake valve on a member before the first axle, its hoses to every axle, two knobs outside; members in the
    neck and over the axles, where nothing hangs between the beams."""
    if not s.near:
        return
    mat, a = s.frame, top[0][0]
    z = lambda d: min(at(top, d) - .070, max(at(bottom, d) + .065, at(top, d) - .150))          # noqa: E731
    first = axles[0] if len(axles) else top[-1][0]
    dv = first - r - .22                                              # the valve: just before the first wheel
    behind = sorted(d for d in axles if d > front) or [first]
    dv = behind[0] - r - .22
    dv = max(dv, a + .34)                                             # (a dolly: its first wheel stands at the front of the frame)
    ds = [d for d in (a + .30, *[q[0] for q in bottom[1:-1]], dv) if a + .29 < d <= dv]
    lines(s, [(d, y - .042, z(d)) for d in sorted(set(ds))] + [(dv + .02, y - .07, z(dv)), (dv + .05, .12, z(dv) - .02)] if dv > a + .6 else [(a + .1, y - .042, z(a + .1)), (dv, .12, z(dv))], wall=.038)
    if members and dv > a + .5:
        lo, hi = at(bottom, dv) + .01, at(top, dv) - .115
        h = min(.17, hi - lo)
        if h > .07:
            member(s, dv + .09, y, hi - h, hi, mat)
        for p, q in zip(behind, behind[1:]):                          # between two axles, over their dampers
            d = (p + q) / 2 + .10
            hi, lo = at(top, d) - .115, at(bottom, d) + .02
            if hi - lo > .07:
                member(s, d, y, max(lo, hi - .16), hi, mat)
    zv = z(dv) - .02
    valve(s, dv, 0.0, zv)
    tail_pipes(s, dv, 0.0, zv, [(d - .43, q * .23, at(bottom, d - .43) - .02) for d in behind for q in (1, -1)])
    dk = max(dv - .30, a + .16)
    hi, lo = at(top, dk), at(bottom, dk)
    if hi - lo > .20:
        knobs(s, dk, y + .006, (hi + lo) / 2)
        type_plate(s, dk, y, (hi + lo) / 2)


# --------------------------------------------------------------------------------------------- a closed box beam, one in the middle
def box_beam(s, d0, d1, w, lower, high, wheels=(), step=2.4, node="body"):
    """What is on a box beam from ``d0`` to ``d1``, ``w`` half its width, its lower edge ``lower`` [(d, z)], ``high`` its height: seams of weld, lids with bolts,
    plates where it is lifted, the pipes and the cables along its left side."""
    if not s.near or d1 - d0 < .8:
        return
    c, mat = s.close, s.frame
    n = max(1, int((d1 - d0) / step))
    for k in range(n) if c or n < 4 else ():
        d = d0 + (d1 - d0) * (k + .5) / n
        z = at(lower, d) + high * .56
        o = rounded([(d - .13, z - .085), (d + .13, z - .085), (d + .13, z + .085), (d - .13, z + .085)], .05, 3 if c else 1)
        s.side_plate("BEAM LID", mat, o, (w, w + .007), bevel=.002)
        bolts(s, "BEAM BOLT", [(d + a, w + .007, z + b) for a in (-.105, 0, .105) for b in (-.063, .063) if a or 1], (0, 1, 0), .017, .010, both=True)
    ds = sorted({d0 + .06, d1 - .06, *[q[0] for q in lower if d0 + .06 < q[0] < d1 - .06]})
    if c:
        weld(s, "WELD", mat, [(d, at(lower, d) + .012) for d in ds], w, 1, 1)
        for d in (d0 + .30, d1 - .30):
            s.box("LIFT PLATE", mat, (d - .12, d + .12), (-w * .8, w * .8), (at(lower, d) - .010, at(lower, d) + .004), .003)
    lines(s, [(d, w + .022, at(lower, d) + .085) for d in ds], wall=-.023)


def tie(s, d, y0, y1, z0, z1, mat):
    """A gusset under a cross beam, outside a box beam: a triangle with its flange."""
    if s.near:
        across(s, "BEARER GUSSET", mat, [(y0, z1), (y1, z1), (y1, z1 - .010), (y0, z0)], d - .005, .010, both=True)
