"""Steel coils, cable drums, a vessel on saddles, a pump set on its frame (task 0884k); and ``own``: the user's own machine.

Weights from the shape: steel 7.85 t/m3; a coil's eye 508 mm (the usual mandrel); a cable drum 1.9 t/m3 of its cable's room.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import revolve
from ..loads import Block, box
from ..trailer_chassis._kit import Bench, bar
from ..trailer_frame import Load
from ._goods import ASKS, FILL, NEEDS, Number, fit, room

EYE = .254
CRADLE = .12


def _round_ones(v, sizes, tonnes, gap):
    """(outer radius, width, how many) of the round things that use the bed best: big ones before many small ones."""
    L, W, H, T = room(v)
    best = None
    for r, w in sizes:
        if w > W - .10 or 2 * r + CRADLE > H or 2 * r > L:
            continue
        k = min(5, math.floor(T / tonnes(r, w) + 1e-6), fit(L * .95, 2 * r, gap))
        if k and (best is None or k * tonnes(r, w) > best[0] * 1.10):
            best = (k * tonnes(r, w), r, w, k)
    if best is None:
        r, w = sizes[-1]
        best = (0, r, w, 1)
    _t, r, w, k = best
    return r, w, max(1, round(k * {"full": 1, "half": .5, "few": .2}[v.fill]))


def _coil_t(r, w):
    return math.pi * (r * r - EYE ** 2) * w * 7.85


def _coils(v):
    return _round_ones(v, ((.85, 1.5), (.75, 1.25), (.65, 1.25), (.55, 1.0), (.45, .8), (.38, .5)), _coil_t, .75)


def _drums(v):
    return _round_ones(v, ((1.3, 1.6), (1.1, 1.3), (.9, 1.1), (.7, .9), (.5, .7)), _drum_t, .45)


def _drum_t(r, w):
    return math.pi * ((r - .12) ** 2 - (r * .45) ** 2) * (w - .20) * 1.9 + .35 * r


def _middles(r, k, gap) -> list:
    return [r + j * (2 * r + gap) for j in range(k)]


def _cradle(s, d, r, w):
    """Two bearers across with wedges: what is round cannot roll."""
    for q in (-1, 1):
        c = d + q * r * .52
        s.box("CRADLE BEAM", "pallet", (c - .07, c + .07), (-w / 2 - .12, w / 2 + .12), (0, CRADLE * .55), 0, 0)
        top = CRADLE + r - math.sqrt(r * r - (r * .52 + .06) ** 2) - .004
        low = CRADLE + r - math.sqrt(r * r - max(0.0, r * .52 - .06) ** 2) - .004
        s.side_plate("CRADLE WEDGE", "pallet", [(c - .07, CRADLE * .55), (c + .07, CRADLE * .55), (c + q * .06, top), (c - q * .06, low)] if q > 0 else [(c - .07, CRADLE * .55), (c + .07, CRADLE * .55), (c + .06, low), (c - .06, top)],
                     (-w / 2 - .06, w / 2 + .06), both=False)


def steel_coils(v):
    s, (r, w, k) = Bench(v), _coils(v)
    n = s.v.pick(56, 30, 10)
    for d in _middles(r, k, .75):
        prof = [(EYE, -w / 2), (r, -w / 2), (r, w / 2), (EYE, w / 2)]
        s.add(revolve("STEEL COIL", "steel", prof, n, "y", 40, closed=True).moved(t=(s.x(d), 0, CRADLE + r)))
        if s.v.close:                                                 # the turns seen at its end
            for q in np.linspace(EYE + .05, r - .04, 9):
                for side in (-1, 1):
                    s.add(revolve("COIL TURN", "dark", [(q - .0015, 0), (q + .0015, 0), (q + .0015, side * .0012), (q - .0015, side * .0012)], 40, "y", 40, closed=True).moved(t=(s.x(d), side * w / 2, CRADLE + r)))
        if s.near:
            for y in (-w * .28, w * .28):
                s.add(revolve("STEEL BAND", "dark", [(r, y - .016), (r + .0015, y - .016), (r + .0015, y + .016), (r, y + .016)], n, "y", 40, closed=True).moved(t=(s.x(d), 0, CRADLE + r)))
        _cradle(s, d, r, w)
    return s.ready([(d - r, d + r, w / 2, 0, CRADLE + 2 * r) for d in _middles(r, k, .75)])


def cable_drums(v):
    s, (r, w, k) = Bench(v), _drums(v)
    n = s.v.pick(44, 24, 10)
    for i, d in enumerate(_middles(r, k, .45)):
        at = (s.x(d), 0, CRADLE + r)
        full = r - .10 - .05 * (i % 3)
        s.add(revolve("CABLE", "black" if i % 3 != 1 else "drum", [(0, -w / 2 + .07), (full, -w / 2 + .07), (full, w / 2 - .07), (0, w / 2 - .07)], n, "y", 40).moved(t=at))
        if s.v.close:
            t = .038
            turns = round((w - .16) / (2 * t))
            for j in range(turns):
                y = -w / 2 + .08 + t + j * (w - .16 - 2 * t) / max(1, turns - 1)
                s.add(revolve("CABLE TURN", "black" if i % 3 != 1 else "drum", [(full, y - t * .9), (full + t * .55, y - t * .5), (full + t * .55, y + t * .5), (full, y + t * .9)], 30, "y", 60).moved(t=at))
        for side in (-1, 1):
            prof = [(.05, side * (w / 2 - .06)), (r, side * (w / 2 - .06)), (r, side * w / 2), (.05, side * w / 2)]
            s.add(revolve("DRUM FLANGE", "wood", prof, n, "y", 40, closed=True).moved(t=at))
            if s.near:
                s.add(revolve("DRUM HUB", "galv", [(.05, side * w / 2), (.16, side * w / 2), (.16, side * (w / 2 + .008)), (.05, side * (w / 2 + .008))], 14, "y", 40, closed=True).moved(t=at))
                for q in np.arange(8) * math.pi / 4:
                    s.add(revolve("DRUM BOLT", "galv", [(0, 0), (.022, 0), (.018, side * .014), (0, side * .016)], 6, "y", 50).moved(t=(at[0] + .45 * r * math.cos(q), side * w / 2, at[2] + .45 * r * math.sin(q))))
        if s.v.close:
            for q in np.arange(-r + .11, r - .05, .15):
                h = math.sqrt(r * r - q * q) - .01
                for side in (-1, 1):
                    s.box("FLANGE JOINT", "dark", (d + q - .002, d + q + .002), (side * w / 2, side * (w / 2 + .0008)), (CRADLE + r - h, CRADLE + r + h), 0, 0)
        _cradle(s, d, r, w)
    return s.ready([(d - r, d + r, w / 2, 0, CRADLE + 2 * r) for d in _middles(r, k, .45)])


def _round_size(got, gap):
    r, w, k = got
    return round(k * (2 * r + gap) - gap, 4), round(w + .24, 4), round(CRADLE + 2 * r + .003, 4)


def _round_blocks(got, gap):
    """Two straps over each, a little before and behind its top."""
    r, w, k = got
    out = []
    for d in _middles(r, k, gap):
        for q in (-1, 1):
            e = .22 * r
            z = CRADLE + r + math.sqrt(r * r - (e - .03) ** 2)
            out.append(Block(d + min(q * (e - .03), q * (e + .03)), d + max(q * (e - .03), q * (e + .03)), ((-w / 2, CRADLE + r), (w / 2, CRADLE + r), (w / 2, z), (-w / 2, z))))
    return tuple(out)


# ---- a vessel
SADDLE = .30


def _vessel(v) -> tuple:
    """(length, radius)"""
    L, W, H, T = room(v)
    n = round(min(L * .9, 11.0) * {"full": 1, "half": .6, "few": .35}[v.fill], 1)
    r = round(min((W - .15) / 2, (H - SADDLE - .28) / 2, n / 3.2, 1.2), 2)
    while _vessel_t(n, r) > T and r > .3:
        r = round(r - .05, 2)
    return n, r


def _vessel_t(n, r):
    return 2 * math.pi * r * (n + r) * .012 * 7.85 * 1.25


def vessel(v):
    s, (n, r) = Bench(v), _vessel(v)
    z, m = SADDLE + r, s.v.pick(48, 26, 10)
    e = r * .5                                                        # an elliptical end is half as deep as it is wide
    a = np.linspace(0, math.pi / 2, s.v.pick(9, 6, 3))
    front = [(r * math.sin(q), e - e * math.cos(q)) for q in a]
    prof = [*front, *((x, n - y) for x, y in front[::-1])]
    s.add(revolve("VESSEL", "machine" if v.fill == "half" else "sheet" if v.fill == "few" else "grey", prof, m, "x", 40).moved(t=(-n, 0, z)))
    for d in (n * .22, n * .78):
        pts = [(math.cos(q) * (r + .006), z + math.sin(q) * (r + .006)) for q in np.linspace(math.radians(-150), math.radians(-30), 13)]
        o = [(-r * .80, 0), (r * .80, 0), *pts[::-1]]
        from ..kit import FRONT, plate
        for q in (-.09, .09):
            s.add(plate("SADDLE", "castiron", o, FRONT, s.x(d + q + .008), s.x(d + q - .008)))
        s.box("SADDLE FOOT", "castiron", (d - .14, d + .14), (-r * .82, r * .82), (0, .018), 0, 0)
    if s.near:
        for d, y, k in ((n * .35, 0, .10), (n * .50, 0, .25), (n * .62, 0, .075)):
            h = .13
            prof = [(0, -.05), (k, -.05), (k, h - .03), (k * 1.45, h - .03), (k * 1.45, h), (0, h)]
            s.add(revolve("NOZZLE", "steel" if k < .2 else "castiron", prof, s.v.pick(24, 14, 6), "z", 35).moved(t=(s.x(d), y, z + r)))
            if s.v.close:
                for q in np.arange(8) * math.pi / 4:
                    s.add(revolve("NOZZLE BOLT", "galv", [(0, 0), (.013, 0), (.013, .016), (0, .016)], 6, "z", 35).moved(t=(s.x(d) + k * 1.25 * math.cos(q), y + k * 1.25 * math.sin(q), z + r + h)))
        for d in (n * .2, n * .5, n * .8):                            # the welds round it
            s.add(revolve("WELD", "steel", [(r - .002, -.009), (r + .003, -.004), (r + .003, .004), (r - .002, .009)], m, "x", 50, closed=True).moved(t=(-d, 0, z)))
    return s.ready([(0, n, r, SADDLE * .5, z + r)])


def _vessel_blocks(v):
    n, r = _vessel(v)
    z = SADDLE + r
    a = np.arange(28) * np.pi / 14
    ring = tuple((float(r * math.cos(q)), float(z + r * math.sin(q))) for q in a)
    return tuple(Block(n * q - .3, n * q + .3, ring) for q in (.14, .28, .72, .86))


# ---- a pump set
def _set(v) -> tuple:
    """(long, wide, how much of its full size): a machine is not made longer, a small bed gets a smaller one."""
    L, W, H, T = room(v)
    k = min(1.0, L / 5.2, (W - .2) / 1.9, H / 2.2, (T / 8.2) ** (1 / 3))
    k = max(.35, math.floor(k * 20 + 1e-6) / 20)
    return 5.2 * k, 1.9 * k, k


def pump_set(v):
    s, (n, w, k) = Bench(v), _set(v)
    K = lambda *q: tuple(x * k for x in q)                            # noqa: E731
    h, f, t = .13 * k, .014 * k, .006 * k
    sec = [(-h * .55, -h), (h * .55, -h), (h * .55, -h + f), (t, -h + f), (t, h - f), (h * .55, h - f), (h * .55, h), (-h * .55, h), (-h * .55, h - f), (-t, h - f), (-t, -h + f), (-h * .55, -h + f)]
    for y in (-w / 2 + .08 * k, w / 2 - .08 * k):
        s.add(bar("SKID BEAM", "machine", [(0, y, h), (-n, y, h)], sec, (0, 1.0, 0), angle=20))
    for d in np.linspace(.08 * k, n - .08 * k, 5):
        s.box("SKID CROSS BEAM", "machine", (d - .05 * k, d + .05 * k), (-w / 2 + .10 * k, w / 2 - .10 * k), (.02 * k, 2 * h - .015 * k), 0, 0)
    top = 2 * h
    s.box("SKID PLATE", "steel", (.15 * k, n - .15 * k), (-w / 2 + .16 * k, w / 2 - .16 * k), (top - .012 * k, top), 0, 0)
    m, zc = s.v.pick(40, 20, 8), top + .72 * k
    at = lambda d, z=zc, y=0.0: (s.x(d * k), y, z)                    # noqa: E731
    # the motor, its feet, its fins, its fan's cover
    R = .46 * k
    s.add(revolve("MOTOR", "drum", [(0, 0), (R * .55, 0), (R, .10 * k), (R, 1.50 * k), (R * .92, 1.58 * k), (0, 1.58 * k)], m, "x", 40).moved(t=at(2.05)))
    s.box("MOTOR FOOT", "drum", K(.60, 1.95), K(-.42, .42), (top, top + .34 * k), 0, 0)
    if s.near:
        for q in np.arange(s.v.pick(28, 12, 0)) * 2 * math.pi / s.v.pick(28, 12, 1):
            if math.sin(q) > -.62:
                c, z = math.cos(q), math.sin(q)
                o = np.array([[c, z], [-z, c]])
                P = np.array([[R * .98, -.006 * k], [R + .045 * k, -.004 * k], [R + .045 * k, .004 * k], [R * .98, .006 * k]]) @ o
                from ..kit import FRONT, plate
                s.add(plate("MOTOR FIN", "drum", P + (0, zc), FRONT, s.x(1.95 * k), s.x(.62 * k)))
        s.box("TERMINAL BOX", "drum", K(1.0, 1.45), K(-.22, .22), (zc + R - .02 * k, zc + R + .26 * k), .012, 1)
        s.tube("LIFTING EYE", "steel", [((1.62 + .06 * math.cos(q)) * k, 0, zc + R + (.07 + .06 * math.sin(q)) * k) for q in np.arange(10) * math.pi / 5], .013 * k, 6, closed=True)
    # coupling guard, bearing housing, pump
    s.box("COUPLING GUARD", "orange_plate", K(2.10, 2.60), K(-.17, .17), (top, zc + .17 * k), .05 * k, 2)
    s.add(revolve("BEARING HOUSING", "machine", [(0, 0), (.20 * k, 0), (.20 * k, .55 * k), (.28 * k, .60 * k), (.28 * k, .68 * k), (0, .68 * k)], m, "x", 40).moved(t=at(3.32)))
    s.box("BEARING FOOT", "machine", K(2.70, 3.20), K(-.20, .20), (top, zc - .10 * k), 0, 0)
    s.add(revolve("PUMP CASING", "machine", [(0, 0), (.50 * k, 0), (.62 * k, .08 * k), (.62 * k, .40 * k), (.50 * k, .48 * k), (0, .48 * k)], m, "x", 40).moved(t=at(3.82)))
    s.box("PUMP FOOT", "machine", K(3.38, 3.78), K(-.40, .40), (top, zc - .40 * k), 0, 0)
    pipe = [(0, 0), (.15 * k, 0), (.15 * k, .42 * k), (.26 * k, .42 * k), (.26 * k, .47 * k), (0, .47 * k)]
    s.add(revolve("PUMP OUTLET", "machine", pipe, s.v.pick(24, 14, 6), "z", 35).moved(t=(s.x(3.58 * k), .36 * k, zc + .42 * k)))
    s.add(revolve("PUMP INLET", "machine", [(x, -y) for x, y in pipe][::-1], s.v.pick(24, 14, 6), "x", 35).moved(t=at(3.80)))
    # the cabinet at its end
    s.box("CONTROL CABINET", "bag", K(4.55, 4.95), K(-.55, .55), (top, top + 1.70 * k), .010, 1)
    if s.near:
        for y in (-.27, .27):
            s.box("CABINET DOOR", "bag", K(4.95, 4.962), K(y - .255, y + .255), (top + .08 * k, top + 1.64 * k), 0, 0)
            s.box("CABINET HANDLE", "black", K(4.962, 4.985), K(y * .15 - .012, y * .15 + .012), (top + .75 * k, top + .92 * k), 0, 0)
        s.tube("CABLE", "black", [K(4.6, .3, 1.2), K(4.35, .42, .5), K(3.0, .62, .32), K(1.9, .55, .34), K(1.3, .40, .60), K(1.22, .22, 1.30)], .018 * k, s.v.pick(8, 6, 3), spline=4)
        for d, y, z in _lugs(v):
            for q in (1, -1):
                s.side_plate("LUG", "machine", [(d - .06 * k, 2 * h - .002), (d + .06 * k, 2 * h - .002), (d + .035 * k, z + .05 * k), (d - .035 * k, z + .05 * k)], (q * y - .010 * k, q * y + .010 * k), both=False)
    return s.ready([(0, n, w / 2, 0, 2 * h), (.4 * k, 4.95 * k, .5 * k, 2 * h, top + 1.4 * k)])


def _lugs(v) -> list:
    n, w, k = _set(v)
    return [(d, w / 2 - .08 * k, .33 * k) for d in (.20 * k, n - .13 * k)]


MODULES = (
    Load("steel_coils", "Steel coils", steel_coils, weight=1.5, asks=ASKS, fields=(FILL,), size=lambda v: _round_size(_coils(v), .75), needs=NEEDS, tie="chains", mass=lambda v: _coils(v)[2] * _coil_t(*_coils(v)[:2]),
         blocks=lambda v: _round_blocks(_coils(v), .75), every=.3),
    Load("cable_drums", "Cable drums", cable_drums, weight=1.5, asks=ASKS, fields=(FILL,), size=lambda v: _round_size(_drums(v), .45), needs=NEEDS, mass=lambda v: _drums(v)[2] * _drum_t(*_drums(v)[:2]),
         blocks=lambda v: _round_blocks(_drums(v), .45), every=.3),
    Load("vessel", "Vessel on saddles", vessel, weight=1, asks=ASKS, fields=(FILL,), size=lambda v: (_vessel(v)[0], round(2 * _vessel(v)[1] + .012, 4), round(SADDLE + 2 * _vessel(v)[1] + .13, 4)), needs=NEEDS,
         mass=lambda v: _vessel_t(*_vessel(v)), blocks=_vessel_blocks),
    Load("pump_set", "Pump and motor on a frame", pump_set, weight=1, asks=ASKS, size=lambda v: (round(_set(v)[0], 4), round(_set(v)[1], 4), round((.26 + 1.71) * _set(v)[2], 4)), needs=NEEDS, tie="chains",
         mass=lambda v: 8.0 * _set(v)[2] ** 3, blocks=lambda v: (Block(0.0, _set(v)[0], box(0, 1, _set(v)[1] / 2, .26 * _set(v)[2]).section, tuple(_lugs(v))),)),
    Load("own", "A model of yours", lambda v: Bench(v).ready(), weight=0, unseen=True, spans=True, needs=NEEDS, close=False, mass=lambda v: v.tonnes or 5.0, size=lambda v: (v.length or 4.0, v.width or 2.0, v.height or 2.0),
         fields=(Number("length", "Length of the load", .1, 60.0, .05), Number("width", "Width of the load", .1, 9.0, .05), Number("height", "Height of the load", .1, 9.0, .05), Number("tonnes", "Its weight", .1, 800.0, .1, "t"))),
)
