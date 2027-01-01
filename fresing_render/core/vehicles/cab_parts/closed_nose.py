"""What can stand at the front of a cab with a closed nose (task 0883d; the electric one): three bumpers, two pairs of headlamps, three grilles, a lower grille, two visors,
mirrors with glass. They ask for the tag ``closed_nose`` and draw to the outline they are given, so the low entry's flatter nose gets the same ones."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..truck_frame import Field, Mount, Option
from ._front import FACE, Bench, bars, box, bumper_plate, clip, on_surface, rail, rbox, rect, revolve, ring, rod, round_lamp, round_part, rounded, scaled, share, sheet, smaller, spot, tube, unit, tagged    # noqa: F401

FITS = ("truck", "closed_nose")
PAINT = Field("colour", "Colour", (Option("body", "As the cab"), Option("black", "Black"), Option("bumper", "Grey plastic")))
SEAM_ = .006                                                                             # a joint between two pressings
_NOSE = lambda v: {"bumper": Mount((.02, 0, -.30 * v.slot_high), (1.0, 0, 0), 1.0, .20)}      # noqa: E731


def _plate_at(v):
    """Over the lower grille where there is room for a number plate, else under it."""
    hole = max((np.asarray(o) for i, o in v.holes if i == "intake"), key=len, default=np.array([[0, -.1], [0, 0]]))
    top, low, (_a, (b0, b1)) = hole[:, 1].max(), hole[:, 1].min(), box(v)
    return top + .085 if b1 - top > .30 else (low + b0) / 2 - .012


# --------------------------------------------------------------------------------------------- bumpers
def smooth(v):
    """One wide pressing from wheel to wheel in the cab's colour, a black lip under it with a bright line on the joint."""
    b, o = Bench(v), v.outline
    holes = [h for _i, h in v.holes]
    (_a, (z0, z1)) = box(v)
    cut = z0 + .22 * (z1 - z0)
    b.add(sheet(v, "BUMPER", v.colour, clip(o, z0=cut + SEAM_ / 2), 0, .045, .012, holes), sheet(v, "BUMPER LIP", "black", clip(o, z1=cut - SEAM_ / 2), .012, .055, .012, holes))
    if v.near:
        y = np.linspace(-1.17, 1.17, v.pick(41, 21, 5))
        b.add(rail(v, "BUMPER LINE", "chrome", [(q, cut) for q in y], [(-.02, -.008), (.014, -.007), (.019, 0), (.014, .007), (-.02, .008)]))
        for k in (1, -1):                                                                # sensors for parking, two at each side
            for y_ in (.30, .62):
                P = on_surface(v, "front", k * y_, z1 - .055, .001)
                b.add(revolve("BUMPER SENSOR", "black", [(0, .002), (.011, .001), (.013, -.004)], 12, "x").moved(t=P))
    b.out += bumper_plate(v, _plate_at(v))
    return b.done()


def band(v):
    """A band of black glass from lamp to lamp, painted corners and a painted lower edge."""
    b, o = Bench(v), v.outline
    holes = [h for _i, h in v.holes]
    lamp = np.concatenate([np.asarray(h) for i, h in v.holes if i == "headlamps"] or [np.array([[0, 0], [0, .1]])])
    (_a, (z0, z1)) = box(v)
    lo, hi = lamp[:, 1].min() + .02, z1 - .055
    inner = np.abs(lamp[:, 0]).min() + .06
    b.add(sheet(v, "BUMPER BAND", "gloss", rounded(rect(-inner, lo, inner, hi, 0), .02, 4), .002, .030, .006, holes))
    mouth = np.concatenate([np.asarray(h) for i, h in v.holes if i == "intake"] or [np.array([[0, lo], [0, lo]])])
    whole = rounded(rect(-inner - .003, lo - .003, inner + .003, hi + .003, 0), .022, 4)
    b.add(sheet(v, "BUMPER", v.colour, o, .006, .055, .012, [*holes, whole]))
    if v.near and mouth[:, 1].min() - z0 > .10:                                                     # a wing under the lower grille
        z = (z0 + mouth[:, 1].min()) / 2
        b.add(rail(v, "BUMPER WING", "gloss", [(q, z + .04 * (abs(q) / .95) ** 4) for q in np.linspace(-.95, .95, v.pick(33, 17, 5))], [(-.02, -.014), (.030, -.010), (.036, 0), (.028, .010), (-.02, .012)], .004))
    b.out += bumper_plate(v, _plate_at(v), .010)
    return b.done()


def rough(v):
    """For bad roads: plastic that may be scratched, in three pieces, a plate of steel under it, a tread in the middle, two eyes to tow with."""
    b, o = Bench(v), v.outline
    holes = [h for _i, h in v.holes]
    (_a, (z0, z1)) = box(v)
    skid, side = z0 + .20 * (z1 - z0), .80 if z1 - z0 > .7 else .74
    b.add(sheet(v, "BUMPER", "bumper", clip(o, -side + SEAM_ / 2, skid, side - SEAM_ / 2), .004, .050 if v.near else 0, .008, [h for h in holes if v.near or abs(np.asarray(h)[:, 0].mean()) < .3]))
    for k in (1, -1):
        y0, y1 = (side + SEAM_ / 2, 9) if k > 0 else (-9, -side - SEAM_ / 2)
        b.add(sheet(v, "BUMPER CORNER", v.colour, clip(o, y0, skid, y1), .018, .064, .012, [h for h in holes if v.near or np.asarray(h)[:, 0].mean() * k > .3]))
    lower = rounded([(-1.10, z0 + .004), (1.10, z0 + .004), (1.18, skid - SEAM_), (-1.18, skid - SEAM_)], .02, 3)
    if v.near:
        b.add(sheet(v, "BUMPER BACK", "black", clip(o, z1=skid), 0, .04, 0))
    else:
        lower = clip(o, z1=skid)
    b.add(sheet(v, "SKID PLATE", "steel", lower, .040, .012, .003))
    if v.near:
        for y in np.linspace(-.92, .92, v.pick(9, 5, 0)):
            P = on_surface(v, "front", y, (z0 + skid) / 2, .042)
            b.add(revolve("SKID BOLT", "steel", [(0, .010), (.010, .010), (.014, .004), (.014, -.004)], 10, "x").moved(t=P))
    top = z1 - .030                                                                      # to stand on when the screen is cleaned
    P = on_surface(v, "front", 0, top, .035)
    if v.near:
        b.add(rbox("BUMPER TREAD", "alu", (.09, .62, .012), tuple(P), .003, 1))
    if v.close:
        for y in np.linspace(-.28, .28, 15):
            b.add(rbox("BUMPER TREAD", "alu", (.075, .008, .006), tuple(P + [0, y, .008]), .002, 1))
    for k in (1, -1):
        P = on_surface(v, "front", k * .48, skid + .04, .012)
        if v.near and not any(abs(np.asarray(h)[:, 0]).min() < .48 < abs(np.asarray(h)[:, 0]).max() and np.asarray(h)[:, 1].min() < skid + .09 for h in holes):
            b.add(tube("TOW EYE", "steel", [P + [-.03, -.035, 0], P + [.045, -.035, 0], P + [.075, 0, 0], P + [.045, .035, 0], P + [-.03, .035, 0]], .011, v.pick(8, 6, 4), spline=v.pick(3, 2, 0)))
    b.out += bumper_plate(v, _plate_at(v), .008 if z1 - z0 > .7 else .044)
    return b.done()


# --------------------------------------------------------------------------------------------- headlamps
def _housing(v, floor="dark", depth=.10):
    o = np.asarray(v.outline)
    L = unit(v, "HEAD LAMP HOUSING", o, depth, "gloss", floor, .84)
    L.append(sheet(v, "HEAD LAMP COVER", "clear", smaller(o, .002), .003, .005, 0 if not v.near else .002))
    return L


def small_ones(v):
    """Rows of small square-set projectors, a hook of light over them, amber under them."""
    b, o = Bench(v), np.asarray(v.outline)
    b.out += _housing(v)
    (a0, a1), (b0, b1) = box(v)
    tall = b1 - b0 > a1 - a0
    r = .036 if tall else .026
    rows = ((.36, (-.34, .30)), (-.22, (-.46, .18))) if tall else ((.06, (-.62, -.20, .22, .64)),)
    lit = {}
    for j, (up, across) in enumerate(rows):
        for i, p in enumerate(across):
            y, z = share(o, p, up)
            name, kind = ("dipped.L", "dipped") if (j == 0 if tall else i > 1) else ("main.L", "main")
            L, q = spot(v, "HEAD LAMP", name, kind, y, z, r, .045, ring_="gloss")
            b.out += L
            if v.near:                                                                   # each in a bright square frame of its own
                b.add(ring(v, "HEAD LAMP FRAME", "chrome", rounded(rect(y - r - .010, z - r - .010, y + r + .010, z + r + .010, 0), .012, 3), [(-.046, -.003), (-.034, -.003), (-.034, .003), (-.046, .003)], v.pick(28, 12, 6)))
            lit.setdefault(name, q)
    b.lamps += lit.values()
    L, q = rod(v, "HEAD LAMP LINE", "position.L", "front_position", round_part(o, .024, 128, 72, v.pick(9, 6, 3)), .007, .020)
    b.out += L
    b.lamps.append(q)
    L, q = rod(v, "DAY LIGHT", "drl.L", "daytime", round_part(o, .024, 68, 8, v.pick(11, 7, 3)), .007, .020)
    b.out += L
    b.lamps.append(q)
    L, q = rod(v, "INDICATOR", "turn_front.L", "indicator", round_part(o, .028, 232, 335, v.pick(18, 11, 4)), .009, .022, "lens_amber", function="left")
    b.out += L
    b.lamps.append(q)
    return b.done()


def one_eye(v):
    """One large projector in a ring of light, the main beam beside or under it, an upright amber bar on the outside."""
    b, o = Bench(v), np.asarray(v.outline)
    b.out += _housing(v, "gloss")
    (a0, a1), (b0, b1) = box(v)
    tall = b1 - b0 > a1 - a0
    y, z = share(o, -.06, .30) if tall else share(o, .18, .02)
    r = .066
    L, q = spot(v, "HEAD LAMP", "dipped.L", "dipped", y, z, r, .045)
    b.out += L
    b.lamps.append(q)
    for name, lamp, kind, a0, a1, up in (("DAY LIGHT", "drl.L", "daytime", 4, 176, .6), ("HEAD LAMP LINE", "position.L", "front_position", 184, 356, -.6)):      # two half rings
        a = np.radians(np.linspace(a0, a1, v.pick(24, 13, 5)))
        P = on_surface(v, "front", y, z, -.030) + np.stack([0 * a, (r + .020) * np.cos(a), (r + .020) * np.sin(a)], 1)
        b.add(tagged(tube(name, "lens_white", P, .0065, v.pick(8, 6, 3)), lamp, "face"))
        b.lamps.append(round_lamp(lamp, kind, on_surface(v, "front", y, z + up * r, -.022), .05))
    y, z = share(o, -.14, -.42) if tall else share(o, -.56, -.02)
    L, q = spot(v, "HEAD LAMP", "main.L", "main", y, z, .046, .045)
    b.out += L
    b.lamps.append(q)
    L, q = rod(v, "INDICATOR", "turn_front.L", "indicator", round_part(o, .024, -58, 44, v.pick(14, 9, 4)), .009, .020, "lens_amber", function="left")
    b.out += L
    b.lamps.append(q)
    return b.done()


# --------------------------------------------------------------------------------------------- grilles
BLADE = [(-.040, -.006), (-.004, -.013), (.006, -.009), (.008, .002), (.000, .010), (-.040, .008)]


def _tray(v, floor="dark"):
    return unit(v, "GRILLE", np.asarray(v.outline), .075, "gloss", floor, .95)


def blades(v):
    """Open: four wide blades one over the other, for who wants air there after all (a cooler for the cells, a warm climate)."""
    b, o = Bench(v), np.asarray(v.outline)
    b.out += _tray(v)
    (_a, (b0, b1)) = box(v)
    zs = np.linspace(b0, b1, 6)[1:-1]
    b.out += bars(v, "GRILLE BLADE", v.colour, smaller(o, .004), zs, [(x, 1.25 * y) for x, y in BLADE], -.006, .006, v.pick(25, 13, 4))
    if v.near:
        b.add(ring(v, "GRILLE FRAME", "gloss", o, [(-.030, .000), (.004, .000), (.007, .006), (.003, .012), (-.030, .014)], v.pick(100, 50, 12)))
    return b.done()


def dashes(v):
    """Closed: a plate in the cab's colour with rows of short slanted dashes, smaller and smaller towards the middle."""
    b, o = Bench(v), np.asarray(v.outline)
    b.add(sheet(v, "GRILLE", "gloss", o, -.014, .030, 0), sheet(v, "GRILLE PLATE", v.colour, smaller(o, .020), -.001, .020, .006))
    if v.near:
        (a0, a1), (b0, b1) = box(v)
        n = v.pick(4, 3, 0)
        for j, z in enumerate(np.linspace(b0 + .062, b1 - .050, n)):
            _l, right = (0, share(o, 1, 0)[0])
            y = .24
            while y < right - .10 - .05 * (z < (b0 + b1) / 2):
                w = .012 + .046 * (y - .24) / (right - .24)
                for k in (1, -1):
                    P = on_surface(v, "front", k * (y + .010 * (j % 2)), z, -.0005)
                    b.add(rbox("GRILLE DASH", "gloss", (.004, w, .011), tuple(P), .003, 1 if v.close else 0))
                y += w + v.pick(.022, .040, 1)
    return b.done()


def plain(v):
    """Closed and smooth, a hollow line of shadow round it, one bright line under it."""
    b, o = Bench(v), np.asarray(v.outline)
    b.add(sheet(v, "GRILLE", "black", o, -.016, .030, 0), sheet(v, "GRILLE PLATE", v.colour, smaller(o, .012), -.002, .020, .009))
    (_a, (b0, b1)) = box(v)
    z = b0 + .050
    w = .80 * share(o, 1, 0)[0]
    b.add(rail(v, "GRILLE LINE", "chrome", [(q, z) for q in np.linspace(-w, w, v.pick(31, 15, 4))], [(-.004, -.006), (.006, -.005), (.009, 0), (.006, .005), (-.004, .006)], .003))
    return b.done()


def mesh(v):
    """The lower grille as a net of wires in a bright frame."""
    b, o = Bench(v), np.asarray(v.outline)
    b.out += unit(v, "INTAKE", o, .075, "gloss", "dark", .95)
    if v.near:
        (a0, a1), (b0, b1) = box(v)
        s, h = v.pick(.052, .095, 1), b1 - b0
        for k in (1, -1):
            for y in np.arange(a0 - h, a1 + h, s):
                pts = [(y + k * (z - b0) * .9, z) for z in np.linspace(b0 + .004, b1 - .004, v.pick(7, 4, 2))]
                inside = [q for q in pts if _in(o, q, .012)]
                if len(inside) > 1:
                    b.add(rail(v, "INTAKE WIRE", "black", inside, [(-.004, -.004), (.004, -.004), (.004, .004), (-.004, .004)] if v.close else [(-.004, -.006), (.005, 0), (-.004, .006)], -.030 + .004 * k))
        b.add(ring(v, "INTAKE FRAME", "chrome", o, [(-.030, .002), (.006, .000), (.012, .006), (.008, .014), (-.030, .016)], v.pick(90, 44, 12)))
    else:
        b.out += bars(v, "INTAKE WIRE", "black", smaller(o, .004), [0.0], [(-.02, -.03), (0, -.03), (0, .03), (-.02, .03)], -.02, .01, 3)
    return b.done()


def _in(o, q, d):
    from ..slots import _beyond
    return _beyond(o, np.array([q]))[0] < -d


# --------------------------------------------------------------------------------------------- over the screen, at the door
def _shade(v, name, mat, reach, drop, half, thick=.010, back=.020, up=.050, ends=.12):
    """A bent sheet from ``up`` over the slot's zero, out and down, its ends turned back towards the cab."""
    n, m = v.pick(33, 17, 7), v.pick(9, 6, 3)
    U, W = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, m), indexing="ij")
    e = np.abs(U) ** 6
    y, z = U * half, up - drop * W ** 1.3 - .018 * U ** 2
    base = on_surface(v, "front", y, np.zeros_like(y), 0)[..., 0]
    x = base + back * (1 - .8 * e) + reach * (.55 * np.sin(W * np.pi / 2) + .45 * W) * (1 - .55 * e) - ends * e
    F = np.stack([x, y, z], -1).reshape(-1, 3)
    i = np.arange(n * m).reshape(n, m)
    q = [np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1)]
    T = np.concatenate([t.reshape(-1, 3) for t in q])
    from ..kit import part, vertex_normals
    N = vertex_normals(F, T)
    if N[:, 2].mean() < 0:
        T, N = T[:, ::-1], -N
    edge = np.concatenate([i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]])
    e1, k = np.roll(edge, -1), n * m
    rim = np.concatenate([np.stack([edge, e1, e1 + k], 1), np.stack([edge, e1 + k, edge + k], 1)])
    V, S = np.concatenate([F, F - N * thick]), np.concatenate([T, T[:, ::-1] + k, rim])
    mid = V[S].mean(1)[-len(rim):]
    out_ = np.cross(V[rim[:, 1]] - V[rim[:, 0]], V[rim[:, 2]] - V[rim[:, 0]])
    if np.einsum("ij,ij->i", out_, mid - V.mean(0)).sum() < 0:
        S[-len(rim):] = S[-len(rim):, ::-1]
    return part(name, mat, V, S, 50)


def deep_visor(v):
    b = Bench(v)
    b.add(_shade(v, "SUN VISOR", v.colour, .235, .150, 1.045, .014))
    for y in (.30, .92) if v.near else ():
        for k in (1, -1):
            P = on_surface(v, "front", k * y, -.004, 0)
            b.add(rbox("SUN VISOR FOOT", "black", (.10, .030, .034), tuple(P + [.045, 0, .016]), .008, 1))
    return b.done()


def lamp_visor(v):
    """A deeper visor whose edge holds two marker lamps and a row of three slim lights between them."""
    b = Bench(v)
    b.add(_shade(v, "SUN VISOR", "gloss", .200, .120, 1.045, .040, .025))
    for y in (.30, .92) if v.near else ():
        for k in (1, -1):
            b.add(rbox("SUN VISOR FOOT", "black", (.09, .030, .034), tuple(on_surface(v, "front", k * y, -.004, 0) + [.040, 0, .012]), .008, 1))
    P = on_surface(v, "front", .86, 0, 0)
    b.lamp("SUN VISOR LAMP", "outline.L", "outline_front", (.026, .11, .020), tuple(P + [.205, 0, -.055]), (1, 0, 0), .005, "lens_white", both=True)
    for i, y in enumerate((-.42, 0, .42)):
        P = on_surface(v, "front", y, 0, 0)
        b.lamp("SUN VISOR LAMP", f"visor_{i + 1}", "main", (.026, .24, .022), tuple(P + [.226, 0, -.046]), (1, 0, 0), .006, "lens_white")
    return b.done()


def glass_mirrors(v):
    """Two glasses one over the other on two arms, for who does not trust a screen."""
    from ..cab_kit import Cab, soft_box
    b, c = Bench(v), Cab(v.level)
    turn = np.radians(14)
    R = np.array([[np.cos(turn), -np.sin(turn), 0], [np.sin(turn), np.cos(turn), 0], [0, 0, 1.0]])
    for at, h, d in (((.180, .185, .065), .40, .15), ((.180, .185, -.265), .20, .14)):
        got = c.mirror_head(h, .215, d, v.colour, ((-.46, .46),))
        b.out += [p.moved(R, at) for p in got] if v.near else [rbox("MIRROR", v.colour, (d, .20, h), at, .03, 1), rbox("MIRROR GLASS", "mirror", (.004, .17, h * .88), (at[0] - d / 2 - .002, *at[1:]), 0)]
    foot = [on_surface(v, "side", .08, q, 0) for q in (.270, -.420)]
    n = v.pick(9, 7, 4)
    b.add(tube("MIRROR ARM", "black", [foot[0] + [0, -.01, 0], foot[0] + [.05, .07, .025], (.180, .170, .285), (.185, .185, .220)], .016, n, spline=v.pick(4, 2, 0)),
          tube("MIRROR ARM", "black", [foot[1] + [0, -.01, 0], foot[1] + [.05, .07, .005], (.180, .170, -.415), (.185, .185, -.340)], .016, n, spline=v.pick(4, 2, 0)))
    if v.near:
        b.add(soft_box("MIRROR FOOT", "black", (.12, .07, .09), foot[0], near=v.near), soft_box("MIRROR FOOT", "black", (.12, .06, .08), foot[1], near=v.near), rbox("MIRROR ARM", "black", (.07, .08, .05), (.175, .185, -.150), .01, 1))
    b.lamp("MIRROR LAMP", "turn_mirror.L", "indicator", (.012, .12, .016), (.262, .205, .155), (1, .3, 0), .004, "reflex_amber", function="left")
    return b.done()


def wide_arch(v):
    """A broad edge round the wheel arch, pressed over the bodywork, with a lip that turns in."""
    b, o = Bench(v), np.asarray(v.outline)
    n = len(o) // 2
    b.add(sheet(v, "ARCH FLARE", v.colour, o, .018, .030, .010, look="side"))
    if v.near:                                                                           # the lip along the wheel's side of it
        P = on_surface(v, "side", o[n:, 0], o[n:, 1], .014)
        b.add(tube("ARCH FLARE LIP", "black", P, .006, v.pick(7, 5, 3)))
    return b.done()


BUMPER = dict(slot="bumper", fits=FITS, wide=(2.2, 2.6), high=(.45, 1.0))
COLOURS = Field("colour", "Colour", (Option("body", "As the cab"), Option("gloss", "Black"), Option("chrome", "Chrome", .4)))
MODULES = (
    Part("nose_smooth", "Smooth, in one piece", smooth, **BUMPER, asks=(*FACE, "holes", "slot_high"), fields=(PAINT,), mounts=_NOSE, ahead=lambda v: .02, weight=4),
    Part("nose_band", "Black band between the lamps", band, **BUMPER, asks=(*FACE, "holes", "slot_high"), fields=(PAINT,), mounts=_NOSE, ahead=lambda v: .04, weight=3),
    Part("nose_rough", "For bad roads, with a steel plate", rough, **BUMPER, asks=(*FACE, "holes", "slot_high"), fields=(Field("colour", "Corners", PAINT.options),), mounts=lambda v: {"bumper": Mount((.05, 0, -.30 * v.slot_high), (1.0, 0, 0), 1.0, .20)},
         ahead=lambda v: .10, gives=("towing_eye",), mass=.03, weight=2),
    Part("nose_small", "Rows of small lamps", small_ones, slot="headlamps", fits=FITS, asks=FACE, wide=(.24, .45), high=(.22, .55), weight=4),
    Part("nose_eye", "One large lamp with a ring of light", one_eye, slot="headlamps", fits=FITS, asks=FACE, wide=(.24, .45), high=(.22, .55), weight=4),
    Part("nose_blades", "Open, four blades", blades, slot="grille", fits=FITS, asks=FACE, wide=(1.2, 2.0), high=(.18, .40), fields=(COLOURS,), weight=3),
    Part("nose_dashes", "Closed, with dashes", dashes, slot="grille", fits=FITS, asks=FACE, wide=(1.2, 2.0), high=(.18, .40), fields=(COLOURS,), weight=3),
    Part("nose_plain", "Closed, smooth", plain, slot="grille", fits=FITS, asks=FACE, wide=(1.2, 2.0), high=(.18, .40), fields=(COLOURS,), weight=3),
    Part("nose_net", "Net with a bright frame", mesh, slot="intake", fits=FITS, asks=FACE, wide=(.9, 1.8), high=(.10, .40), weight=3),
    Part("nose_deep", "Deep, not see-through", deep_visor, slot="visor", fits=FITS, asks=FACE, wide=(1.9, 2.3), fields=(COLOURS,), weight=3),
    Part("nose_lit", "With lamps in it", lamp_visor, slot="visor", fits=FITS, asks=FACE, wide=(1.9, 2.3), weight=2),
    Part("nose_arch", "Wide, painted", wide_arch, slot="arches", fits=FITS, asks=FACE, fields=(PAINT,), beside=lambda v: .015, weight=2),
    Part("nose_glass", "Mirrors with glass", glass_mirrors, slot="mirrors", fits=FITS, asks=FACE, fields=(Field("colour", "Caps", (Option("gloss", "Black"), Option("body", "As the cab"), Option("chrome", "Chrome", .4))),), weight=4),
)
