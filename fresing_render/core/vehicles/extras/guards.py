"""Bull bars and guards on a truck's front (task 0883f; no Blender): ten of them, each polished, black or in the truck's colour, with 0 to 6 lamps.

They stand on the frame behind the bumper, so every one has its feet: two upright plates that go back under or through the bumper, bolted.
x = 0 is the front's foremost place at the mount, ``v.bend`` says how it falls back to the corners. What real ones measure: ``tasks/0883/REF-things.md``.
"""
from __future__ import annotations

import numpy as np

from ..kit import FRONT, plate, rbox, rounded, tube
from ..truck_frame import Thing
from . import _kit as K
from ._kit import FINISH, LONG, OLD, SHAPE, WORK, STEEL, Bench, S, back, clamp, lamp, pipe

EXTRA = "Four more headlamps on a guard: a truck may have two extra main beams at most (R48 6.1.2), so the others stay off on the road"
SCREEN = "A guard before the windscreen is for the yard and the mine: on the road the driver needs a free view"


def _more(v):
    return EXTRA if (v.lamps or 0) > 2 else ""


def _rows(n, wide, gap=.23, middle=False):
    """Places across for ``n`` lamps in pairs: from the sides in, the number plate's place in the middle stays free."""
    n = int(n)
    if not n:
        return []
    half = [wide - gap * k for k in range(n // 2)]
    return sorted([*half, *(-h for h in half)])


def _lamps(b, x, z, n, wide, mat, r=.095, gap=.235, foot=.135, kind="main"):
    """Lamps standing on a tube whose top is at ``z - foot``. The first two are main beams, the rest light nothing on the road: they shine as work lamps."""
    v = b.v
    for k, y in enumerate(_rows(n, wide, gap)):
        outer = abs(y) > wide - .01
        lamp(b, f"guard_{k + 1}", (x(y) if callable(x) else x, y, z), v.shape, kind if outer else "work", r, 1.0, 0, "black" if v.finish != "polished" or v.shape == "led" else "stainless", foot,
             foot_mat="black" if mat == "black" else "stainless")


def _feet(b, mat, y, line, bolts=(), t=.010, name="GUARD STAY", holes=()):
    K.stay(b, name, mat, y, line, t, holes)
    if b.v.close and bolts:
        b.pair([S.bolts("GUARD BOLT", "steel", [(x, y + t / 2, z) for x, z in bolts], (0, 1, 0), .022, .014)])


def _curve(v, ys, z, out, more=0.0):
    return [(out + back(v.bend, y) * .9 + more, float(y), z) for y in ys]


def low_tube(v):
    """One tube under the bumper from corner to corner, its ends turned in, on two feet that go back to the frame."""
    b, m, r = Bench(v), STEEL[v.finish], .030
    z, w = -.42, v.half * .98
    pipe(b, "LOW TUBE", m, [(back(v.bend, w) - .34, -w - .02, z + .02), (back(v.bend, w) + .02, -w * .93, z), (.075, -w * .62, z), (.085, 0, z), (.075, w * .62, z), (back(v.bend, w) + .02, w * .93, z), (back(v.bend, w) - .34, w + .02, z + .02)], r, .10)
    if v.near:
        _feet(b, "black", .46, [(.075, z - .03), (.075, z + .03), (-.02, z + .06), (-.34, z + .06), (-.34, z - .01), (-.02, z - .03)], [(-.22, z + .025), (-.30, z + .025)])
        for y in (-.46, .46):
            clamp(b, (.078, y, z), (0, 1, 0), r, "black")
        if v.close:                                                    # small position lamps let into the tube
            pass
    _lamps(b, .115, z + .165, v.lamps or 0, w * .60, m, .072, .19, .105, "front_fog")
    return b.done()


def lamp_tube(v):
    """A tube across the grille that is there for its lamps, on two arms from under the hatch."""
    b, m, r = Bench(v), STEEL[v.finish], .030
    z, w, o = .30, v.half * .80, .20 - v.leans * .5
    pipe(b, "LAMP TUBE", m, [(back(v.bend, w) + .02 - v.leans, -w - .015, z), (back(v.bend, w) + o - .02, -w * .97, z), (o + back(v.bend, w * .6) * .5, -w * .55, z), (o + .01, 0, z), (o + back(v.bend, w * .6) * .5, w * .55, z), (back(v.bend, w) + o - .02, w * .97, z), (back(v.bend, w) + .02 - v.leans, w + .015, z)], r, .07)
    if v.near:
        _feet(b, m, .44, [(o - .02, z - .036), (o + .03, z - .036), (o + .03, z + .036), (o - .03, z + .036), (-.10, z - .16), (-.10, z - .24)], [])
        for y in (-.44, .44):
            clamp(b, (o + .003, y, z), (0, 1, 0), r, m)
            b.add(rbox("GUARD FOOT", m, (.012, .10, .13), (-.05, y, z - .19), .003, v.pick(1, 0, 0)))
            if v.close:
                b.add(S.bolts("GUARD BOLT", "steel", [(-.044, y + q, z - .19 + w_) for q in (-.032, .032) for w_ in (-.042, .042)], (1, 0, 0), .016, .010))
    _lamps(b, lambda y: o + .02 + back(v.bend, y) * .4, z + .17, 4 if v.lamps is None else v.lamps, w * .84, m, .105, .262)
    return b.done()


def _bars(v, heights, top, name="BULL BAR"):
    """Tubes above each other between two uprights that follow the front."""
    b, m, r = Bench(v), STEEL[v.finish], .032
    w = v.half * .92
    lean = lambda z: .15 - v.leans * max(0.0, min(1.0, (z + .05) / .6))                           # noqa: E731
    lo, hi = heights[0], heights[-1]
    ring = []                                                          # the outer tube goes all round: up at the sides, over the top
    for y, z in ((0, lo), (w * .70, lo), (w, lo + .06), (w, hi - .07), (w * .86, hi), (0, hi)):
        ring.append((lean(z) + back(v.bend, y) * .92, y, z))
    pipe(b, name, m, ring + [(x, -y, z) for x, y, z in ring[-2::-1]], r, .10, ends=False)
    for z in heights[1:-1]:
        pipe(b, name, m, [(lean(z) + back(v.bend, w) * .92, -w, z), (lean(z) + back(v.bend, w * .6) * .92, -w * .6, z), (lean(z), 0, z), (lean(z) + back(v.bend, w * .6) * .92, w * .6, z), (lean(z) + back(v.bend, w) * .92, w, z)], r * .8, .05, ends=False)
    if v.near:
        line = [(lean(lo) + .02, lo - .05), (lean(hi) + .02, hi + .02), (lean(hi) - .045, hi + .02), (lean(lo) - .06, lo + .10), (-.32, lo + .07), (-.32, lo - .05)]
        hole = [rounded([(lean(lo) - .005 + (lean(hi) - lean(lo)) * q - .012, lo + (hi - lo) * q - .05), (lean(lo) - .005 + (lean(hi) - lean(lo)) * q + .010, lo + (hi - lo) * q - .05), (lean(lo) - .005 + (lean(hi) - lean(lo)) * q + .010, lo + (hi - lo) * q + .05), (lean(lo) - .005 + (lean(hi) - lean(lo)) * q - .012, lo + (hi - lo) * q + .05)], .010, 3) for q in (.36, .64)]
        _feet(b, m, .43, line, [(-.20, lo + .01), (-.28, lo + .01)], .012, holes=hole)
        for y in (-.43, .43):
            for z in heights:
                clamp(b, (lean(z) + back(v.bend, y) * .5, y, z), (0, 1, 0), r if z in (lo, hi) else r * .8, m)
    return b, m, w, lean


def bull(v):
    b, m, w, lean = _bars(v, (-.28, .18), .18)
    n = v.lamps or 0
    _lamps(b, lambda y: lean(.18) + .02 + back(v.bend, y) * .6, .18 + .17, n, w * .80, m, .105, .262)
    return b.done()


def bull_three(v):
    b, m, w, lean = _bars(v, (-.30, .06, .46), .46)
    n = v.lamps or 0
    _lamps(b, lambda y: lean(.26) + .045 + back(v.bend, y) * .6, .26, n, w * .72, m, .100, .245, .165)
    if v.near and v.close:                                             # rubber pads where a tow rope or a pallet would touch
        for y in (-.43, .43):
            b.add(rbox("BULL BAR PAD", "rubber", (.012, .05, .55), (lean(.08) + .030, y, .08), .004, 1).moved(K.ry(-12 if v.leans > .06 else 0)))
    return b.done()


def front_guard(v):
    """The whole front behind bars: two rings, uprights before the lamps, a skid plate below."""
    b, m, r = Bench(v), STEEL[v.finish], .034
    w, lo, hi = v.half * .98, -.40, min(v.deep - .14, .74)
    lean = lambda z: .20 - v.leans * max(0.0, min(1.0, z / .6))                                 # noqa: E731
    at = lambda y, z: (lean(z) + back(v.bend, y) * .95, y, z)                                   # noqa: E731
    half = [(0, lo), (w * .72, lo), (w, lo + .13), (w, .22), (w * .80, hi - .02), (w * .62, hi), (0, hi)]
    pipe(b, "FRONT GUARD", m, [at(y, z) for y, z in half] + [at(-y, z) for y, z in half[-2::-1]], r, .13, ends=False)
    for z in (-.12, .22):
        pipe(b, "FRONT GUARD", m, [at(q * w, z) for q in (-1, -.6, 0, .6, 1)], r * .82, .05, ends=False)
    if v.near:
        for y in (.56, .74, .90):                                      # short uprights before the headlamps
            y *= w
            b.pair([tube("LAMP GUARD", m, [at(y, -.12), at(y, .22)], .011, v.pick(10, 5, 3))])
        for y in np.linspace(-.30, .30, 5):
            b.add(tube("GRILLE GUARD", m, [at(float(y), .22), at(float(y), hi)], .014, v.pick(10, 5, 3)))
        _feet(b, "black", .43, [(lean(lo) - .02, lo - .04), (lean(hi) - .03, hi - .02), (lean(hi) - .075, hi - .02), (lean(lo) - .09, lo + .12), (-.34, lo + .10), (-.34, lo - .04)], [(-.22, lo + .03), (-.30, lo + .03)], .014)
        for y in (-.43, .43):
            for z, q in ((lo, r), (-.12, r * .82), (.22, r * .82), (hi, r)):
                clamp(b, (lean(z) + back(v.bend, y) * .5, y, z), (0, 1, 0), q, "black")
        o = [(-w * .60, -.015), (w * .60, -.015), (w * .52, -.17), (-w * .52, -.17)]                 # the skid plate, slots in it
        slots = [rounded([(y - .012, -.13), (y + .012, -.13), (y + .012, -.05), (y - .012, -.05)], .011, 3) for y in np.linspace(-.42, .42, 9)] if v.close else ()
        b.add(plate("SKID PLATE", "stainless" if m != "black" else "steel", rounded(o, .03, v.pick(4, 1, 1)), FRONT, -.003, .003, .001 if v.close else 0, holes=slots).moved(K.ry(28), (lean(lo) + .035, 0, lo - .005)))
    n = v.lamps or 0
    _lamps(b, lambda y: lean(.22) + .02 + back(v.bend, y) * .6, .22 + .16, n, w * .74, m, .10, .25)
    return b.done()


def moose(v):
    """The northern guard against moose: heavy square uprights up to the screen, leaning back, thick tubes between them."""
    b, m = Bench(v), STEEL[v.finish]
    w, lo, hi = v.half * 1.0, -.44, v.deep - .03
    lean = lambda z: .24 - v.leans * max(0.0, min(1.0, z / .6)) - .10 * max(0.0, (z - .45))       # noqa: E731
    at = lambda y, z: (lean(z) + back(v.bend, y) * .95, y, z)                                   # noqa: E731
    zs = [lo, -.17, .12, .42, hi] if hi > .75 else [lo, -.15, .14, hi]
    for k, z in enumerate(zs):
        e = w * (1.0 if k < len(zs) - 1 else .86)
        inn = [(at(e, z)[0] - .16, -e - .012, z)] if k in (0, 1) else []
        P = [*inn, *(at(q * e, z) for q in (-1, -.62, 0, .62, 1)), *((x, -y, zz) for x, y, zz in inn)]
        pipe(b, "MOOSE GUARD", m, P, .038 if k in (0, len(zs) - 1) else .030, .08)
    if v.near:
        for y in (.42, .90):
            y *= w
            line = [(lean(z) + back(v.bend, y) * .95 - .036, z) for z in (lo - .05, *zs[1:-1], hi)]
            o = [(x + .0, z) for x, z in line] + [(x - .085, z) for x, z in line[::-1]]
            b.pair([plate("MOOSE UPRIGHT", m, o, K.SIDE, y - .012, y + .012, .002 if v.close else 0, holes=[K.rounded([(line[1][0] - .055, z - .05), (line[1][0] - .030, z - .05), (line[1][0] - .030, z + .05), (line[1][0] - .055, z + .05)], .012, 3) for z in (0.0,)] if v.close else ())])
        _feet(b, "black", .42 * w + .020, [(lean(lo) - .05, lo - .05), (lean(lo) - .05, lo + .22), (-.02, lo + .22), (-.34, lo + .12), (-.34, lo - .05)], [(.04, lo + .02), (.04, lo + .14), (-.22, lo + .03), (-.30, lo + .03)], .012)
        for z in zs[1:-1]:
            for y in (-.42, .42):
                clamp(b, (lean(z) + back(v.bend, y * w) * .8, y * w, z), (0, 1, 0), .030, m)
        if v.close:
            b.pair([rbox("MOOSE GUARD CAP", "black", (.09, .030, .012), (lean(hi) - .080, q * w, hi + .004), .003, 1) for q in (.42, .90)])
    _lamps(b, lambda y: lean(.42) + .10 + back(v.bend, y) * .8, zs[-2] + .175, v.lamps or 0, w * .72, m, .105, .26, .145)
    return b.done()


def site_beam(v):
    """A square steel beam before the bumper with a red-and-white face, two shackles, chequer plate on top to stand on."""
    b, m = Bench(v), {"polished": "galv", "black": "black", "body": "body"}[v.finish]
    w, z, x, d, h = v.half * .96, -.20, .16, .16, .20
    b.block("SITE BEAM", m, (d, 2 * w, h), (x, 0, z), .010, 2, far=True)
    if v.near:
        t, f = v.close, x + d / 2
        for k in range(8):                                             # red and white at a slant, as plates let into the beam's face
            y0 = w * .52 + .055 * k
            if y0 + .055 < w * .98:
                b.pair([plate("BEAM STRIPE", "lens_red" if k % 2 else "plate_white", [(y0, z - .07), (y0 + .055, z - .07), (y0 + .055, z + .07), (y0, z + .07)], FRONT, f, f + .0025)])
        _feet(b, "chassis", .43, [(x - .05, z - .13), (x - .05, z + .06), (-.02, z + .06), (-.34, z), (-.34, z - .12)], [(-.22, z - .06), (-.30, z - .06)], .016)
        b.add(rbox("BEAM STEP", "alu", (d + .02, 2 * w * .50, .005), (x, 0, z + h / 2 + .003), .001, 1 if t else 0))
        b.pair([rbox("BEAM END", "black", (d - .01, .012, h - .012), (x, w + .003, z), .004, v.pick(2, 0, 0))])
        for s in (1, -1):
            y = s * .43
            b.add(plate("SHACKLE EYE", "chassis", rounded([(f - .02, z - .055), (f + .055, z - .045), (f + .075, z), (f + .055, z + .045), (f - .02, z + .055)], .03, v.pick(5, 1, 1)), K.SIDE, y - .014, y + .014, .002 if t else 0, holes=[K.S.circle(f + .040, z, .017, 14)] if t else ()))
            if t:
                b.add(tube("SHACKLE", "galv", K.bends([(f + .040, y - .032, z), (f + .040, y - .032, z - .055), (f + .052, y - .020, z - .100), (f + .052, y + .020, z - .100), (f + .040, y + .032, z - .055), (f + .040, y + .032, z)], .03, 5), .009, 9), tube("SHACKLE PIN", "galv", [(f + .040, y - .052, z), (f + .040, y + .048, z)], .010, 9))
        if t:
            b.add(S.tread("BEAM STEP", "alu", x - d / 2, x + d / 2, -w * .5, w * .5, z + h / 2 + .0055, .04))
            b.add(S.bolts("BEAM BOLT", "steel", [(x + d / 2 + .001, s * .43 + a, z + c) for s in (1, -1) for a in (-.085, .085) for c in (-.06, .06)], (1, 0, 0), .026, .014))
    _lamps(b, x, z + h / 2 + .155, v.lamps or 0, w * .80, "black", .095, .24, .150)
    return b.done()


def plough_plate(v):
    """The plate a snow plough hangs on: a steel frame with four hooks' places, its two locks, hoses and a socket beside it."""
    b, m = Bench(v), {"polished": "galv", "black": "black", "body": "body"}[v.finish]
    z, w, h, x = -.12, .43, .29, .15
    if not v.near:
        b.block("PLOUGH PLATE", m, (.03, 2 * w, 2 * h), (x, 0, z), 0, 0, far=True)
        return b.done()
    c = v.close
    holes = [rounded([(-.20, z - .13), (.20, z - .13), (.24, z + .13), (-.24, z + .13)], .04, v.pick(5, 2, 1))]
    holes += [K.S.circle(s * q, zz, .013, 12) for s in (1, -1) for q in (.31, .37) for zz in (z - .18, z - .06, z + .06, z + .18)] if c else []
    o = [(-w, z - h), (w, z - h), (w, z + h * .8), (w - .07, z + h), (-w + .07, z + h), (-w, z + h * .8)]
    b.add(plate("PLOUGH PLATE", m, rounded(o, .018, v.pick(4, 1, 1)), FRONT, x - .010, x + .010, .002 if c else 0, holes=holes))
    for y in (-w + .012, w - .012):                                     # stiffeners behind it and lugs before it
        b.add(plate("PLOUGH PLATE RIB", m, [(x - .012, z - h * .9), (x - .012, z + h * .75), (x - .07, z + h * .5), (x - .10, z - h * .9)], K.SIDE, y - .007, y + .007))
    for y in (-.36, .36):
        for zz, up in ((z + h - .06, 1), (z - h + .055, -1)):
            for q in (-.030, .030):
                b.add(plate("PLOUGH LUG", m, rounded([(x + .005, zz - .045), (x + .060, zz - .045 + .015 * up), (x + .085, zz + .010 * up), (x + .060, zz + .045), (x + .005, zz + .045)], .015, v.pick(3, 1, 1)), K.SIDE, y + q - .008, y + q + .008, .001 if c else 0))
            b.add(tube("PLOUGH PIN", "steel", [(x + .052, y - .058, zz + .004), (x + .052, y + .055, zz + .004)], .014, v.pick(12, 6, 3)))
    _feet(b, m, .43, [(x - .012, z - h * .8), (x - .012, z + h * .5), (-.02, z + .02), (-.34, z - .10), (-.34, z - .24), (-.02, z - .24)], [(-.22, z - .17), (-.30, z - .17)], .014)
    # hydraulic couplings and the socket for the plough's lamps, on a small bracket beside the plate
    b.add(rbox("PLOUGH COUPLINGS", "chassis", (.012, .20, .10), (x - .02, w + .14, z + .12), .004, v.pick(1, 0, 0)), rbox("PLOUGH COUPLINGS ARM", "chassis", (.20, .05, .008), (x - .12, w + .14, z + .075), 0, 0))
    for k, y in enumerate((w + .075, w + .125, w + .175)):
        cap = ("red_hose", "yellow_hose", "black")[k]
        b.add(S.turned("PLOUGH COUPLING", "galv", [(.012, 0), (.012, .028), (.017, .030), (.017, .050), (0, .050)], (x - .014, y, z + .12), (x + 1, y, z + .12), v.pick(14, 6, 5)), S.turned("PLOUGH COUPLING CAP", cap, [(.0195, .046), (.0195, .062), (.012, .068), (0, .069)], (x - .014, y, z + .12), (x + 1, y, z + .12), v.pick(14, 6, 5)))
        if c:
            b.add(S.hose("PLOUGH HOSE", "rubber", [(x - .026, y, z + .12), (x - .08, y, z + .115), (x - .14, y - .01, z + .02), (x - .22, y - .03, z - .10)], .010, 8, 5))
    n = v.lamps or 0
    if n:                                                              # above the plough's edge: on two posts of their own
        y1 = v.half * .74
        for s in (1, -1):
            b.add(tube("LAMP POST", m, K.bends([(x - .07, s * w, z + h * .55), (x + .06, s * (w + .06), z + h + .10), (x + .06, s * y1, z + h + .20)], .06, v.pick(6, 2, 1)), .018, v.pick(12, 6, 3)))
        pipe(b, "LAMP POST", m, [(x + .06, -y1 - .10, z + h + .20), (x + .06, y1 + .10, z + h + .20)], .018)
        _lamps(b, x + .07, z + h + .36, n, y1, m, .10, .25, .140)
    return b.done()


def _grid(b, name, mat, w0, w1, z0, z1, x, step=.042, wire=.0028, frame=.010):
    """A welded mesh in a round frame, bulged a little; ``x(y, z)`` = where it stands."""
    v = b.v
    n = v.pick(8, 4, 3)
    cy, cz = (w0 + w1) / 2, (z0 + z1) / 2
    edge = [(y, z) for y, z in rounded([(w0, z0), (w1, z0), (w1, z1), (w0, z1)], .035, v.pick(5, 2, 1))]
    b.add(tube(name + " FRAME", mat, [(x(y, z), y, z) for y, z in edge], frame, n, closed=True))
    if not v.near:
        return
    k = 1 if v.close else 2
    for y in np.arange(w0 + step * .7, w1 - step * .3, step * k):
        b.add(tube(name, mat, [(x(y, z) + .001, y, z) for z in np.linspace(z0, z1, v.pick(4, 2, 2))], wire * (1 if v.close else 1.5), 4))
    for z in np.arange(z0 + step * .7, z1 - step * .3, step * k):
        b.add(tube(name, mat, [(x(y, z) + .006, y, z) for y in np.linspace(w0, w1, v.pick(4, 2, 2))], wire * (1 if v.close else 1.5), 4))
    del cy, cz


def lamp_stone(v):
    """Wire guards before the headlamps, hinged on one side, a knurled nut on the other."""
    b, m = Bench(v), {"polished": "stainless", "black": "black", "body": "body"}[v.finish]
    w0, w1, z0, z1 = v.half * .58, v.half * .985, -.02, .24
    x = lambda y, z: .075 + back(v.bend, y) + .020 * (1 - ((abs(y) - (w0 + w1) / 2) / ((w1 - w0) / 2)) ** 2)      # noqa: E731
    k0 = len(b.out)
    _grid(b, "STONE GUARD", m, w0, w1, z0, z1, x)
    if v.near:
        for z in (z0 + .06, z1 - .06):
            b.add(tube("STONE GUARD ARM", m, [(x(w0, z), w0, z), (x(w0, z) - .11, w0 - .015, z)], .008, v.pick(8, 4, 3)), tube("STONE GUARD ARM", m, [(x(w1, z), w1, z), (x(w1, z) - .12, w1 - .010, z)], .008, v.pick(8, 4, 3)))
            if v.close:
                b.add(S.turned("STONE GUARD NUT", "black", [(.0, .024), (.014, .024), (.016, .018), (.016, 0), (0, 0)][::-1], (x(w1, z) + .008, w1, z), (x(w1, z) + 1, w1, z), 10), S.turned("STONE GUARD HINGE", "steel", [(.011, -.022), (.011, .022)], (x(w0, z), w0, z), (x(w0, z), w0, z + 1), 10))
    K.same_on_the_right(b, k0)
    return b.done()


def screen_stone(v):
    """A mesh before the windscreen that swings up on its own hinges over the roof's edge."""
    b, m = Bench(v), {"polished": "galv", "black": "black", "body": "body"}[v.finish]
    w, hi, lo, reach = v.half * .97, .01, -.80, .19
    x = lambda y, z: reach + (hi - z) * .19 + back(v.bend, y) * .85                              # noqa: E731
    _grid(b, "SCREEN GUARD", m, -w, w, lo, hi, x, .055, .0032, .013)
    if v.near:
        n = v.pick(10, 5, 3)
        b.add(*[tube("SCREEN GUARD FRAME", m, [(x(q * w, z), q * w, z) for z in np.linspace(lo, hi, 4)], .010, n) for q in (-.34, .34)])
        for s in (1, -1):
            b.add(tube("SCREEN GUARD ARM", m, K.bends([(x(s * w * .80, hi), s * w * .80, hi), (x(0, hi) - .06, s * w * .80, hi + .06), (.02, s * w * .80, hi + .01)], .05, v.pick(5, 2, 1)), .012, n))
            b.add(rbox("SCREEN GUARD FOOT", "black", (.014, .08, .07), (.012 + back(v.bend, w * .8), s * w * .80, hi + .01), .004, v.pick(1, 0, 0)))
            b.add(tube("SCREEN GUARD ARM", m, [(x(s * w, lo + .10), s * w, lo + .10), (.10 + back(v.bend, w), s * (w - .02), lo + .02)], .010, n))
            if v.close:
                b.add(S.turned("SCREEN GUARD HINGE", "steel", [(.018, -.035), (.018, .035)], (x(0, hi) - .06, s * w * .80, hi + .055), (x(0, hi) - .06, s * w * .80 + 1, hi + .055), 12), S.bolts("SCREEN GUARD BOLT", "steel", [(.020 + back(v.bend, w * .8), s * w * .80 + q, hi + .01) for q in (-.026, .026)], (1, 0, 0), .014, .008))
    return b.done()


GUARD = dict(where="front", layer=1, version=1)
COLD = ("steel", "container", "animals", "cold", "curtain")


def _n(least=0, most=6, usual=None):
    return K.how_many(least, most)


MODULES = (
    Thing("low_tube", "Low tube under the bumper", low_tube, weight=3, mount="bumper", asks=("half", "bend"), fields=(FINISH, _n(), SHAPE), show=_more, room=lambda v: .12, mass=.02, types=(*LONG, "electric"), uses=("curtain", "cold", "container", "cars"),
          area=lambda v: ((-v.half, v.half, -.32, -.24),), **GUARD),
    Thing("lamp_tube", "Tube with lamps before the grille", lamp_tube, weight=2, mount="front", asks=("half", "deep", "bend", "leans"), fields=(FINISH, _n(), SHAPE), show=lambda v: EXTRA if (4 if v.lamps is None else v.lamps) > 2 else "", room=lambda v: .30, mass=.03,
          types=(*LONG, *OLD), uses=("curtain", "cold", "animals", "container"), area=lambda v: ((-v.half, v.half, .22, min(v.deep, .60)),), **GUARD),
    Thing("bull_bar", "Bull bar, two tubes", bull, weight=1, mount="front", asks=("half", "bend", "leans"), fields=(FINISH, _n(), SHAPE), show=_more, room=lambda v: .22, mass=.05, types=(*LONG, *WORK, *OLD), uses=("curtain", "animals", "steel", "sand"),
          area=lambda v: ((-v.half, v.half, -.32, .22),), **{**GUARD, "version": 2}),
    Thing("bull_bar_3", "Bull bar, three tubes", bull_three, weight=1, mount="front", asks=("half", "bend", "leans"), fields=(FINISH, _n(), SHAPE), show=_more, room=lambda v: .24, mass=.07, types=(*LONG, *OLD), uses=("animals", "steel", "heavy"),
          area=lambda v: ((-v.half, v.half, -.34, .50),), **GUARD),
    Thing("front_guard", "Full front guard", front_guard, weight=.6, mount="front", asks=("half", "deep", "bend", "leans"), fields=(FINISH, _n(), SHAPE), show=_more, room=lambda v: .30, mass=.09, types=(*LONG, *WORK, *OLD), uses=("heavy", "cable", "steel", "animals"),
          area=lambda v: ((-v.half, v.half, -.44, v.deep),), **GUARD),
    Thing("moose_guard", "Moose guard for the north", moose, weight=.3, mount="front", asks=("half", "deep", "bend", "leans"), fields=(FINISH, _n(), SHAPE), show=_more, room=lambda v: .36, mass=.14, types=LONG, uses=("timber", "cold", "steel"),
          area=lambda v: ((-v.half, v.half, -.48, v.deep),), **GUARD),
    Thing("site_beam", "Building-site beam", site_beam, weight=.8, mount="bumper", asks=("half", "bend"), fields=(FINISH, _n(), SHAPE), show=_more, room=lambda v: .32, mass=.11, types=(*WORK, *OLD), uses=("sand", "skips", "concrete", "machines"),
          area=lambda v: ((-v.half, v.half, -.32, .0),), **GUARD),
    Thing("plough_plate", "Plough plate", plough_plate, weight=.5, mount="bumper", asks=("half", "bend"), fields=(FINISH, _n(), SHAPE), show=_more, room=lambda v: .25, mass=.12, types=(*WORK, "town"), uses=("gritting", "council", "roadworks"),
          area=lambda v: ((-.62, .62, -.32, .20),), gives=("plough",), **GUARD),
    Thing("lamp_guards", "Stone guards before the lamps", lamp_stone, weight=.6, mount="bumper", asks=("half", "bend"), fields=(FINISH,), room=lambda v: .10, mass=.005, types=(*WORK, *OLD), uses=("sand", "concrete", "timber", "skips"),
          area=lambda v: ((-v.half, -v.half * .56, -.04, .26), (v.half * .56, v.half, -.04, .26)), where="front", layer=0),
    Thing("screen_guard", "Stone guard before the windscreen", screen_stone, weight=.15, mount="screen", asks=("half", "bend"), fields=(FINISH,), show=SCREEN, room=lambda v: .0, mass=.03, types=(*WORK, *OLD), uses=("sand", "machines", "timber"),
          area=lambda v: ((-v.half, v.half, -.05, .05),), where="front", layer=2),
)
