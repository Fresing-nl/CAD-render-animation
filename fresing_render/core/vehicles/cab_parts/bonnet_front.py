"""What can stand on an old cab with a bonnet (task 0883d): two bumpers, two pairs of headlamps in the wings, two grilles, mirrors on straight arms, a visor of green glass.
They ask for the tag ``bonnet``."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..truck_frame import Field, Mount, Option
from ._front import FACE, Bench, bars, box, bumper_plate, lines, on_surface, posts, rail, rbox, rect, revolve, ring, rod, rounded, share, sheet, smaller, spot, tube, unit    # noqa: F401
from .closed_nose import _shade

FITS = ("truck", "bonnet")
COLOURS = Field("colour", "Colour", (Option("body", "As the cab"), Option("black", "Black"), Option("alu_paint", "Silver", .5)))
_AT = lambda v: {"bumper": Mount((.02, 0, 0), (1.0, 0, 0), .75, .08)}                    # noqa: E731


# --------------------------------------------------------------------------------------------- bumpers
def _run(v, a, b, n):
    """Heights 0 along the bumper from ``a`` to ``b``: closer together where it turns round to the wings."""
    t = np.linspace(-1, 1, n)
    y = np.sin(t * np.pi / 2) if a < 0 < b and -a == b else None
    return [(float(q), 0.0) for q in (y * b if y is not None else np.linspace(a, b, n))]


def bright(v):
    """A round-backed bumper of chrome with two upright horns that keep the grille whole."""
    b = Bench(v)
    (a0, a1), (z0, z1) = box(v)
    h = (z1 - z0) / 2
    t = np.linspace(-1, 1, v.pick(11, 7, 3))
    face = [(-.030 * abs(q) ** 2.4, q * (h - .004)) for q in t]
    sec = face + [(-.060, h - .001), (-.085, h - .012), (-.080, h - .017), (-.048, h - .014), (-.030, 0), (-.048, -h + .014), (-.080, -h + .017), (-.085, -h + .012), (-.060, -h + .001)] if v.near else [*face, (-.07, h), (-.07, -h)]
    b.add(rail(v, "BUMPER", "chrome", _run(v, a0, a1, v.pick(61, 27, 13)), sec, 0, False, 32))
    for k in (1, -1):                                                                    # the horns: a drop of steel, rounder at the top
        P = on_surface(v, "front", k * .44, .000, .026)
        def bow(V):
            V = V.copy()
            u = np.clip(V[:, 2] / .12, -1, 1)
            V[:, 0] -= .030 * np.abs(u) ** 2.2
            V[:, 1] *= 1 - .22 * np.clip(u, 0, 1) ** 2
            return V
        b.add(rbox("BUMPER HORN", "chrome", (.062, .056, .205), tuple(P), .024, v.pick(4, 1, 1), taper=bow) if v.near else rbox("BUMPER HORN", "chrome", (.06, .055, .20), tuple(P), 0, 0))
        if v.near:
            b.add(rbox("BUMPER HORN PAD", "rubber", (.012, .022, .120), tuple(P + [.031, 0, -.010]), .005, 1))
    b.out += bumper_plate(v, 0.0, .003)
    return b.done()


def three(v):
    """Heavy steel in three pieces: a middle that stands out with a strip of rubber on it, two corners bolted behind it."""
    b = Bench(v)
    (a0, a1), (z0, z1) = box(v)
    h, mid = (z1 - z0) / 2, .66
    c = [(-.090, -h), (-.012, -h), (0, -h + .012), (0, h - .012), (-.012, h), (-.090, h), (-.090, h - .010), (-.016, h - .010), (-.016, -h + .010), (-.090, -h + .010)] if v.near else [(-.09, -h), (0, -h), (0, h), (-.09, h)]
    b.add(rail(v, "BUMPER", v.colour, _run(v, -mid, mid, v.pick(23, 13, 5)), c, .022, False, 30))
    for k in (1, -1):
        ys = [(k * y, 0.0) for y in (mid - .05) + (a1 - mid + .05) * np.sin(np.linspace(0, np.pi / 2, v.pick(27, 15, 6)))]
        b.add(rail(v, "BUMPER CORNER", v.colour, ys if k > 0 else ys[::-1], c, 0, False, 30))
        if v.near:
            for z in (-.050, .050):
                P, N = lines(v, [(k * (mid - .045), z)], .022)
                b.add(revolve("BUMPER STUD", "steel", [(0, .012), (.011, .012), (.015, .005), (.015, -.004)], v.pick(12, 8, 4), "x").moved(t=P[0]))
    if v.near:                                                                           # rubber left and right of the number plate, a bright line round it
        for k in (1, -1):
            ys = [(k * y, 0.0) for y in np.linspace(.300, mid - .085, v.pick(9, 5, 2))]
            b.add(rail(v, "BUMPER RUBBER", "rubber", ys if k > 0 else ys[::-1], [(-.004, -.030), (.008, -.030), (.016, -.014), (.016, .014), (.008, .030), (-.004, .030)], .022))
    b.out += bumper_plate(v, 0.0, .024)
    return b.done()


# --------------------------------------------------------------------------------------------- headlamps in the wings
def square(v):
    """A square glass in a chrome frame, the indicator upright beside it on the outside."""
    b, o = Bench(v), np.asarray(v.outline)
    (a0, a1), (b0, b1) = box(v)
    cut = a0 + .745 * (a1 - a0)
    left = rounded(rect(a0 + .024, b0 + .024, cut - .008, b1 - .024, 0), .026, 5)
    amber = rounded(rect(cut + .008, b0 + .030, a1 - .024, b1 - .030, 0), .014, 4)
    b.add(sheet(v, "HEAD LAMP PLATE", "chrome", o, .018, .050, .005, [left, amber] if v.near else ()))
    if v.near:
        b.out += unit(v, "HEAD LAMP HOUSING", left, .085, "reflector", "reflector", .72)
        b.add(sheet(v, "HEAD LAMP COVER", "clear", smaller(left, .001), .014, .006, .002))
        if v.close:                                                                      # the glass is ribbed
            for y in np.linspace(a0 + .045, cut - .033, 9):
                b.add(rail(v, "HEAD LAMP FIN", "clear", [(y, z) for z in np.linspace(b0 + .030, b1 - .030, 5)], [(-.003, -.004), (.0015, 0), (-.003, .004)], .014))
    y = (a0 + cut) / 2 + .004
    L, q = spot(v, "HEAD LAMP", "dipped.L", "dipped", y, .018, .052, .040 if v.near else -.022, ring_="chrome")
    b.out += L
    b.lamps.append(q)
    L, q = spot(v, "HEAD LAMP", "main.L", "main", y - .078, -.052, .022, .034 if v.near else -.022, lens=False)
    b.out += L
    b.lamps.append(q)
    L, q = spot(v, "HEAD LAMP", "position.L", "front_position", y + .076, -.054, .016, .030 if v.near else -.022, lens=False)
    b.out += L
    b.lamps.append(q)
    from ..parts import lamp_over, tagged
    p = tagged(sheet(v, "INDICATOR", "lens_amber", smaller(amber, .002), .026, .030, .007), "turn_front.L", "face")
    b.add(p)
    b.lamps.append(lamp_over("turn_front.L", "indicator", [p], (1, 0, 0), function="left"))
    if v.close:
        for z in np.linspace(amber[:, 1].min() + .02, amber[:, 1].max() - .02, 7):
            b.add(tagged(rail(v, "INDICATOR", "lens_amber", [(y_, z) for y_ in np.linspace(amber[:, 0].min() + .010, amber[:, 0].max() - .010, 4)], [(-.002, -.004), (.0025, 0), (-.002, .004)], .026), "turn_front.L", "face"))
    return b.done()


def twin(v):
    """Two small round lamps side by side in one pressed frame, the indicator as a bar under them."""
    b, o = Bench(v), np.asarray(v.outline)
    (a0, a1), (b0, b1) = box(v)
    r, z = .064, .024
    ys = (share(o, -.47, 0)[0], share(o, .42, 0)[0])
    b.add(sheet(v, "HEAD LAMP PLATE", v.colour, o, .010, .040, .012))
    for y, name, kind in ((ys[1], "dipped.L", "dipped"), (ys[0], "main.L", "main")):
        P = on_surface(v, "front", y, z, .022)
        L, q = spot(v, "HEAD LAMP", name, kind, y, z, r, -.022)
        b.out += L
        b.lamps.append(q)
        n = v.pick(36, 20, 8)
        if v.near:
            b.add(revolve("HEAD LAMP COLLAR", "chrome", [(r + .002, .002), (r + .009, .006), (r + .016, .000), (r + .019, -.012), (r + .019, -.085), (r + .002, -.085)], n, "x", 50, closed=True).moved(t=P),
                  revolve("HEAD LAMP COVER", "clear", [(0, .014)] + [(r * s, .003 + .011 * (1 - s * s)) for s in np.linspace(.25, 1, v.pick(6, 4, 2))], n, "x", 60).moved(t=P))
        if v.close:
            for q_ in np.linspace(-.7, .7, 7) * r:
                h = float(np.sqrt(r * r - q_ * q_)) * .92
                s = np.linspace(-h, h, 5)
                b.add(tube("HEAD LAMP FIN", "clear", np.stack([.004 + .010 * (1 - (q_ * q_ + s * s) / r ** 2), 0 * s + q_, s], 1) + P, .0016, 4))
    zi = b0 + .030
    L, q = rod(v, "INDICATOR", "turn_front.L", "indicator", [(y, zi) for y in np.linspace(share(o, -.10, 0)[0], share(o, .84, 0)[0], v.pick(9, 6, 3))], .0135, -.008, "lens_amber", function="left")
    b.out += L
    b.lamps.append(q)
    L, q = rod(v, "HEAD LAMP LINE", "position.L", "front_position", [(y, zi) for y in np.linspace(share(o, -.82, 0)[0], share(o, -.22, 0)[0], v.pick(6, 4, 2))], .0135, -.008, "lens_white")
    b.out += L
    b.lamps.append(q)
    return b.done()


# --------------------------------------------------------------------------------------------- grilles
def _arch(v, frame):
    b, o = Bench(v), np.asarray(v.outline)
    b.out += unit(v, "GRILLE", o, .080, "black", "dark", .97)
    if v.near:
        b.add(ring(v, "GRILLE FRAME", frame, o, [(-.030, .000), (.006, .000), (.016, .006), (.018, .014), (.010, .020), (-.030, .020)], v.pick(90, 48, 14)))
    return b, o


def lying(v):
    """Broad bars across, one over the other, on a slim post in the middle."""
    b, o = _arch(v, "chrome")
    (_a, (b0, b1)) = box(v)
    zs = np.linspace(b0, b1, 11)[1:-1]
    if not v.near:
        zs = zs[1::2]
    sec = [(-.032, -.012), (-.004, -.017), (.003, -.010), (.005, 0), (.003, .010), (-.004, .017), (-.032, .012)] if v.near else [(-.03, -.03), (0, -.03), (0, .03), (-.03, .03)]
    b.out += bars(v, "GRILLE BAR", v.colour, smaller(o, .010), zs, sec, -.004, .002, v.pick(13, 7, 3))
    b.out += posts(v, "GRILLE POST", "chrome", smaller(o, .010), [0.0], [(-.040, -.012), (.004, -.012), (.010, 0), (.004, .012), (-.040, .012)], .002, .002)
    return b.done()


def woven(v):
    """A net of crossed wires in a painted frame, a painted band low across it."""
    b, o = _arch(v, "body")
    q = smaller(o, .008)
    if v.near:
        (a0, a1), (b0, b1) = box(q)
        s = v.pick(.034, .066, 1)
        wire = [(-.003, -.003), (.003, -.003), (.003, .003), (-.003, .003)] if v.close else [(-.004, -.005), (.005, 0), (-.004, .005)]
        b.out += posts(v, "GRILLE WIRE", "chrome", q, np.arange(-int(a1 / s) * s, a1, s)[1:-1] if a1 / s % 1 < .2 else np.arange(-int(a1 / s) * s, a1, s), wire, -.022, .001, v.pick(6, 3, 2))
        b.out += bars(v, "GRILLE WIRE", "chrome", q, np.arange(b0 + s, b1 - .01, s), wire, -.017, .001, v.pick(9, 5, 2))
    b.out += bars(v, "GRILLE BAND", "body", q, [box(q)[1][0] + .100], [(-.030, -.040), (.004, -.040), (.012, -.026), (.012, .026), (.004, .040), (-.030, .040)], 0, .002, v.pick(13, 7, 3))
    return b.done()


# --------------------------------------------------------------------------------------------- over the screen, at the door
def glass_visor(v):
    """A sheet of green glass in a bright edge, as they were made before plastic."""
    b = Bench(v)
    b.add(_shade(v, "SUN VISOR", "smoke", .190, .105, .770, .007, .016, .010, .10))
    U = np.linspace(-1, 1, v.pick(31, 15, 5))
    e = np.abs(U) ** 6
    x = on_surface(v, "front", U * .770, 0 * U, 0)[:, 0] + .016 * (1 - .8 * e) + .190 * (1 - .55 * e) - .10 * e
    b.add(tube("SUN VISOR EDGE", "chrome", np.stack([x, U * .770, .010 - .105 - .018 * U ** 2], 1), .006, v.pick(8, 5, 3)))
    if v.near:
        for y in (.26, .66):
            for k in (1, -1):
                P = on_surface(v, "front", k * y, 0, 0)
                b.add(tube("SUN VISOR STAY", "chrome", [P + [-.01, 0, .004], P + [.070, 0, .006], P + [.150, 0, -.045]], .0055, 6, spline=2))
    return b.done()


def round_mirrors(v):
    """A round glass in chrome on a straight arm from the door's upper hinge, stayed from the lower one."""
    b = Bench(v)
    r, n = .105, v.pick(40, 24, 10)
    at = np.array([.110, .335, .060])
    turn = np.radians(12)
    R = np.array([[np.cos(turn), -np.sin(turn), 0], [np.sin(turn), np.cos(turn), 0], [0, 0, 1.0]])
    dish = revolve("MIRROR", v.colour, [(0, .046), (r * .5, .040), (r * .85, .022), (r, .002), (r + .003, -.008), (r - .005, -.010), (0, -.006)], n, "x", 40)
    glass = revolve("MIRROR GLASS", "mirror", [(0, .0095), (r - .006, .0095)], n, "x").moved([[-1, 0, 0], [0, -1, 0], [0, 0, 1]])
    b.add(dish.moved(R, at), glass.moved(R, at))
    up, low = on_surface(v, "side", .010, .200, 0), on_surface(v, "side", .010, -.230, 0)
    b.add(tube("MIRROR ARM", "chrome", [up + [0, -.01, 0], up + [.030, .10, .020], at + [.050, -.010, .050], at + [.040, 0, .000]], .009, v.pick(9, 7, 4), spline=v.pick(4, 2, 0)))
    if v.near:
        b.add(tube("MIRROR ARM", "chrome", [low + [0, -.01, 0], at + [.044, -.020, -.030]], .006, 6), *(rbox("MIRROR FOOT", "chrome", (.05, .022, .055), tuple(P + [0, .006, 0]), .006, 1) for P in (up, low)))
    return b.done()


BUMPER = dict(slot="bumper", fits=FITS, wide=(2.2, 2.6), high=(.12, .24), mounts=_AT)
LAMPS = dict(slot="headlamps", fits=FITS, asks=FACE, forms=("wing",))
MODULES = (
    Part("old_bright", "Chrome, with two horns", bright, **BUMPER, asks=FACE, ahead=lambda v: .06, weight=4),
    Part("old_three", "Heavy steel, three pieces", three, **BUMPER, asks=FACE, fields=(COLOURS,), ahead=lambda v: .04, mass=.03, weight=4),
    Part("old_square", "Square, in a chrome frame", square, **LAMPS, weight=4),
    Part("old_twin", "Two round ones side by side", twin, **LAMPS, fields=(Field("colour", "Frame", (Option("body", "As the cab"), Option("chrome", "Chrome"), Option("black", "Black"))),), weight=4),
    Part("old_lying", "Bars across", lying, slot="grille", fits=FITS, asks=FACE, wide=(.5, 1.0), high=(.5, 1.0), fields=(Field("colour", "Bars", (Option("chrome", "Chrome"), Option("body", "As the cab"), Option("black", "Black"))),), weight=4),
    Part("old_woven", "Net of wires, painted frame", woven, slot="grille", fits=FITS, asks=FACE, wide=(.5, 1.0), high=(.5, 1.0), weight=4),
    Part("old_glass", "Tinted glass", glass_visor, slot="visor", fits=FITS, asks=FACE, wide=(1.4, 1.8), weight=4),
    Part("old_round", "Round, on a straight arm", round_mirrors, slot="mirrors", fits=FITS, asks=FACE, fields=(Field("colour", "Colour", (Option("chrome", "Chrome"), Option("black", "Black"), Option("body", "As the cab"))),), weight=4),
)
