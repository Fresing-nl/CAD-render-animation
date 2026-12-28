"""What a work ship carries (task 0890e1): the parts of wind turbines."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K
from ..cabin import ccw
from ..model import Model
from ..ship_frame import Load, Number

E = np.array
G = "Load"


def nacelle(L=10.0, node="body") -> list:
    """The head of a turbine, its middle at the origin, the rotor's hub to +x."""
    w, h = .40 * L, .42 * L
    ring = lambda x, a, b, r: [(x, *q) for q in _round(a, b, r)]          # noqa: E731
    out = [O.lofted("NACELLE", "white", [ring(-.5 * L, .74 * w, .70 * h, .3), ring(-.46 * L, .92 * w, .90 * h, .4), ring(-.1 * L, w, h, .4), ring(.36 * L, .98 * w, .96 * h, .5), ring(.43 * L, .80 * w, .80 * h, .7)], 34, node)]
    r = .30 * L * .62
    t = np.linspace(0, 1, 8)
    hub = [(0, .43 * L), (r * .92, .43 * L), (r, .47 * L), *[(r * math.cos(q * math.pi / 2 * .98), .56 * L + .9 * r * math.sin(q * math.pi / 2)) for q in t]]
    hub[-1] = (0, hub[-1][1])
    out.append(F.outward(F.revolve("NACELLE HUB", "white", hub, 10 if K.light() else 28, "x", 40, node)))
    if not K.light():
        for a in (0, 2.094, 4.189):
            u = E([0, math.sin(a), math.cos(a)])
            c = E([.56 * L, 0, 0])
            out += [PL.cyl("NACELLE BLADE ROOT", "steel", c + u * .80 * r, c + u * 1.10 * r, .42 * r, 20, node), PL.cyl("NACELLE BLADE ROOT", "dark", c + u * 1.10 * r, c + u * 1.11 * r, .34 * r, 18, node)]
        out += [PL.slab("NACELLE COOLER", "gear", -.44 * L, -.40 * L, -.36 * w, .36 * w, .44 * h, .44 * h + .22 * L, .02, node), PL.slab("NACELLE HATCH", "white", -.1 * L, .06 * L, -.2 * w, .2 * w, .50 * h, .515 * h, .01, node), PL.cyl("NACELLE FOOT", "steel", (.05 * L, 0, -.60 * h), (.05 * L, 0, -.46 * h), .27 * L * .7, 28, node)]
        out += O.railing([(-.36 * L, -.42 * w, .49 * h), (.28 * L, -.42 * w, .49 * h), (.28 * L, .42 * w, .49 * h), (-.36 * L, .42 * w, .49 * h), (-.36 * L, -.42 * w, .49 * h)], 1.1, 1.4, node)
    return out


def _round(a, b, r) -> list:
    from ...vehicles.kit import rounded
    return [tuple(q) for q in rounded([(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)], min(r, .45 * min(a, b)), 2 if K.light() or PL.plain() else 4)]


# ------------------------------------------------------------------------------------------------- turbines on deck
def blade(L, node="body", rough=False) -> list:
    """A blade lying on its edge, its root at x = 0, its tip at x = L; the root's middle at the origin."""
    n = 3 if K.light() else 8 if PL.plain() or rough else 20
    m = 6 if K.light() else 10 if PL.plain() or rough else 20
    rings, d = [], .045 * L
    for t in np.linspace(0, 1, n) ** 1.15:
        c = d * (1 if t < .04 else np.interp(t, (.04, .20, .5, .85, .97, 1), (1, 1.36, .92, .46, .26, .04)))
        k = d * np.interp(t, (0, .04, .20, .5, .85, 1), (1, 1, .50, .22, .09, .012))
        a = np.linspace(0, 2 * math.pi, m, endpoint=False)
        q = min(1.0, max(0.0, (t - .04) / .14))
        z = c * (.5 * np.cos(a)  - .12 * q)               # its nose down, its thin edge up
        y = k * .5 * np.sin(a) * (1 - q * .55 * (np.cos(a) * .5 + .5))
        bend = .018 * L * t * t
        rings.append(np.stack([np.full(m, t * L), y + bend, z], 1))
    out = [O.lofted("BLADE", "white", rings, 40, node)]
    if not K.light():
        out += [PL.cyl("BLADE ROOT", "steel", (-.02, 0, 0), (.10, 0, 0), .505 * d, 22, node), PL.cyl("BLADE ROOT", "yellow", (-.06, 0, 0), (-.02, 0, 0), .47 * d, 20, node)]
    return out


def tower(r, h, at, foot="yellow") -> list:
    """A section of a tower, upright on its ring."""
    n = 10 if K.light() else 20 if PL.plain() else 40
    x, y, z = at
    out = [PL.cyl("TOWER SECTION", "white", (x, y, z + .7), (x, y, z + h), r, n, r2=.86 * r)]
    if K.light():
        return out
    out += [PL.cyl("TOWER FLANGE", "steel", (x, y, z + q - .08), (x, y, z + q + .08), r * (1 - .14 * q / h) + .07, n) for q in (.78, .5 * h, h - .1)] + [PL.cyl("TOWER COVER", "canvas", (x, y, z + h), (x, y, z + h + .12), .83 * r, n)]
    out += [PL.cyl("TOWER STAND", foot, (x, y, z), (x, y, z + .7), 1.10 * r, 12)] + [PL.rbox("TOWER STAND FOOT", foot, (.9, .5, .5), (x + 1.25 * r * math.cos(a), y + 1.25 * r * math.sin(a), z + .25), .03, 1) for a in np.arange(4) * math.pi / 2 + .785]
    out.append(PL.slab("TOWER DOOR", "gear", x + r - .12, x + r + .04, y - .45, y + .45, z + 2.2, z + 4.3, .1))
    return out


def _turbine_plan(v) -> dict:
    """How long the blades are, how many towers and nacelles have room beside them."""
    B, W = v.bed, v.wide
    L = min(B - 2.5, float(v.blade))
    d = .045 * L
    pitch = 1.42 * d + .3
    rows = 2 if W > 5 * pitch + 6 else 1
    high = max(1, min(int(v.layers), int((v.up - 3.0) / (1.5 * d + .4))))
    strip = rows * 1.15 * d + 1.6
    free = W - strip - 1.6
    r = min(.034 * L + .5, .5 * free - .6)
    h = min(8.0 * r + 6, v.up - 1.5)
    n = max(0, int((B - 2) / (2 * r + 1.6))) if r > 1.2 and h > 6 else 0
    k = min(int(v.sets), max(0, n // 2)) if n else 0
    return dict(L=L, d=d, rows=rows, high=high, strip=strip, r=r, h=h, n=n, k=k, free=free, y0=-W / 2 + strip)


def _turbines(v):
    D = _turbine_plan(v)
    B, W, L, d = v.bed, v.wide, D["L"], D["d"]
    parts = []
    step = 1.5 * d + .35
    x0 = -min(L, B) / 2
    yb = -W / 2 + .8 + .55 * d
    for i in range(D["rows"]):
        for q in range(D["high"]):
            c = E([x0, yb + i * 1.15 * d + .1, .9 + .75 * d + q * step])
            parts += [p.moved(t=c) for p in blade(L, rough=q < D["high"] - 1)]
    H = .5 + D["high"] * step
    w0, w1 = yb - .62 * d, yb + (D["rows"] - 1) * 1.15 * d + .62 * d + .1
    for f in (.02, .64):                                                # frames that hold them at the root and further out
        x = x0 + f * L
        for y in (w0, w1):
            parts += [PL.slab("BLADE FRAME", "red" if f < .1 else "yellow", x - .16, x + .16, y - .14, y + .14, 0, H, .02)] + ([PL.tube("BLADE FRAME", "yellow", [(x - .1, y, H * .8), (x - 2.0, y, .1)], .09, 6)] if f > .1 and not K.light() else [])
        parts += [PL.slab("BLADE FRAME", "red" if f < .1 else "yellow", x - .14, x + .14, w0, w1, z - .12, z + .12, .02) for z in (.15, *[.5 + (q + 1) * step - .1 for q in range(D["high"])])]
        if not K.light():
            parts += [PL.slab("BLADE PAD", "rubber", x - .22, x + .22, yb + i * 1.15 * d - .3 * d, yb + i * 1.15 * d + .3 * d, .26 + q * step + (.75 * d - .64 * d if f > .1 else .13 * d), .40 + q * step + (.12 * d if f > .1 else .25 * d), .02) for i in range(D["rows"]) for q in range(D["high"])]
    if D["n"]:
        y = D["y0"] + .8 + D["free"] / 2
        s = (B - 2) / D["n"]
        for i in range(D["n"]):
            x = -B / 2 + 1 + (i + .5) * s
            if i < D["n"] - D["k"]:
                parts += tower(D["r"], D["h"] * (1.0 if i % 2 else .93), (x, y, 0))
        LN = min(.95 * 2 * s, 3.4 * D["r"], D["free"] * .95 / .45)
        for j in range(D["k"]):                                         # heads on their feet at the fore end
            x = B / 2 - 1 - (j + .5) * s
            LJ = min(LN, s * .95)
            c = E([x, y, .60 * .42 * LJ + .6])
            parts += [p.moved(t=c) for p in nacelle(LJ)]
            if not K.light():
                parts += [PL.rbox("NACELLE STAND", "yellow", (.55 * LJ, .5, .5), (x, y + q * .13 * LJ, .28), .03, 1) for q in (-1, 1)]
    return PL.trimmed(Model(O.merged(parts)))


def _turbine_rooms(v):
    D = _turbine_plan(v)
    B, W = v.bed / 2, v.wide / 2
    H = .5 + D["high"] * (1.5 * D["d"] + .35) + .9 * D["d"]
    return ((-B, B, -W, -W + D["strip"] + .3, 0, H), (-B, B, -W + D["strip"] - .2, W, 0, max(D["h"] if D["n"] else .3, H if D["k"] else 0) + .3))


TURBINES = Load("turbines", "Wind turbines: blades, towers, heads", _turbines, normal=2.6, asks=("bed", "wide", "up"), weight=0, ships=(70, 260), once=True, far="white", size=lambda v: (v.bed if v.bed > 26 and v.wide > 9 else 0.0, v.wide, _turbine_rooms(v)[1][5]), rooms=_turbine_rooms, close=True,
                mass=lambda v: 90 * max(1, _turbine_plan(v)["n"]) + 30 * _turbine_plan(v)["rows"] * _turbine_plan(v)["high"], high=lambda v: .4 * _turbine_plan(v)["h"],
                fields=(Number("blade", "Blade, length", 25, 125, 1, "m", True, G), Number("layers", "Blades one over the other", 1, 5, 1, "", True, G), Number("sets", "Turbine heads", 0, 6, 1, "", True, G)),
                auto={"blade": lambda f: float(np.clip(f["bed"] - 3, 25, 95)), "layers": lambda f: 3, "sets": lambda f: 2})


# ------------------------------------------------------------------------------------------------- foundations
def _pile_plan(v) -> dict:
    B, W = v.bed, v.wide
    r = min(v.across / 2, W / 2 - 1.2, (v.up - 2.4) / 2)
    ln = min(v.long, B - 1.5)
    n = max(1, min(int(v.count), int((W - 1) / (2 * r + 1.1))))
    room = B - ln - 2.5                                                 # yellow pieces stand where the piles end
    rt = min(.92 * r, .5 * room - .8, W / 2 - 1)
    ht = min(2.4 * v.across, v.up - 1.0, 22)
    m = max(0, min(2, int((W - 1) / (2 * rt + 1.6)))) if rt > 1.4 and ht > 6 else 0
    return dict(r=r, ln=ln, n=n, rt=rt, ht=ht, m=m, room=room)


def _piles(v):
    D = _pile_plan(v)
    B, r, ln = v.bed / 2, D["r"], D["ln"]
    parts = []
    k = 14 if K.light() else 26 if PL.plain() else 56
    z = r + 1.15
    for i in range(D["n"]):
        y = (i - (D["n"] - 1) / 2) * (2 * r + 1.1)
        x0, x1 = -B + .6, -B + .6 + ln
        cone = x0 + .16 * ln
        c = [(x0, .86 * r), (cone, r), (x1 - .22 * ln, r), (x1, r)]
        for (a, ra), (b, rb), m in zip(c, c[1:], ("rusty", "rusty" if i % 2 else "winch", "yellow")):
            parts.append(F.cyl("PILE", m, (a, y, z), (b, y, z), ra, k, r2=rb, bevel=0))
        if not K.light():
            parts += [PL.cyl("PILE MOUTH", "dark", (x, y, z), (x + g * .02, y, z), .955 * q * r, k) for x, g, q in ((x0, -1, .86), (x1, 1, 1.0))]
            parts += [PL.cyl("PILE SEAM", "winch", (x - .02, y, z), (x + .02, y, z), r + .012, k) for x in np.arange(cone + 3, x1 - .22 * ln - 1, 4.0 if not PL.plain() else 12.0)]
        for x in np.linspace(x0 + .18 * ln, x1 - .12 * ln, 4 if ln > 45 else 3):              # cradles: curved, on beams
            a = np.linspace(-2.3, -.84, 5 if K.light() else 13)
            P = [((r + .10) * math.cos(t), (r + .10) * math.sin(t) + z) for t in a]
            P = [(-.72 * r - .55, .30), *[(p[0], p[1]) for p in P], (.72 * r + .55, .30)]
            V, T = K.arrays(m3.CrossSection([ccw(P)]).extrude(.7).rotate([90, 0, 90]).translate([x - .35, y, 0]))
            parts.append(K.part("PILE CRADLE", "yellow", V, T, 30))
            parts.append(PL.slab("PILE BEAM", "casing", x - .55, x + .55, y - r - .45, y + r + .45, 0, .32, .02))
    for j in range(D["m"]):
        rt, h = D["rt"], D["ht"]
        parts += transition((B - .6 - rt, (j - (D["m"] - 1) / 2) * (2 * rt + 1.8), 0), rt, h)
    return PL.trimmed(Model(O.merged(parts)))


def transition(at, r, h) -> list:
    """The yellow piece between pile and tower: its platform with a rail, boat landing, ladder, cable pipes."""
    x, y, _z = at
    n = 12 if K.light() else 22 if PL.plain() else 44
    parts = [PL.cyl("TRANSITION PIECE", "yellow", (x, y, .4), (x, y, h), r, n), PL.cyl("TRANSITION PLATFORM", "gear", (x, y, .78 * h), (x, y, .78 * h + .25), r + 1.0, n)]
    if K.light():
        return parts
    parts += [PL.cyl("TRANSITION STAND", "casing", (x, y, 0), (x, y, .4), r + .3, 16), PL.cyl("TRANSITION FLANGE", "steel", (x, y, h - .1), (x, y, h + .06), r + .06, n), PL.cyl("TRANSITION COVER", "canvas", (x, y, h + .06), (x, y, h + .16), .95 * r, n)]
    a = np.linspace(0, 2 * math.pi, 25)
    parts += O.railing([(x + (r + .92) * math.cos(t), y + (r + .92) * math.sin(t), .78 * h + .25) for t in a], 1.1, 1.3)
    parts += [PL.tube("BOAT LANDING", "yellow", [(x + r + .05, y + s * .9, 1.4), (x + r + .65, y + s * .9, 1.8), (x + r + .65, y + s * .9, .62 * h), (x + r + .05, y + s * .9, .66 * h)], .16, 10) for s in (-1, 1)] + O.cage_ladder((x + r + .30, y, 1.4), (x + r + .30, y, .77 * h), (1, 0, 0))
    parts += [PL.tube("CABLE PIPE", "yellow", [(x + (r + .22) * math.cos(t), y + (r + .22) * math.sin(t), z) for z in (.8, .76 * h)], .16, 8) for t in (2.2, 2.6)] + [PL.slab("TRANSITION DOOR", "gear", x + r - .1, x + r + .05, y - .5, y + .5, .82 * h, .82 * h + 2.1, .05)]
    return parts


def _pile_rooms(v):
    D = _pile_plan(v)
    B, W = v.bed / 2, v.wide / 2
    return ((-B, -B + 1 + D["ln"], -W, W, 0, 2 * D["r"] + 1.4), *(((B - 2 * D["rt"] - 2.2, B + 0, -W, W, 0, D["ht"] + .3),) if D["m"] else ()))


FOUNDATIONS = Load("foundations", "Foundations: piles and yellow pieces", _piles, normal=2.6, asks=("bed", "wide", "up"), weight=0, ships=(70, 260), once=True, far="rusty", size=lambda v: (v.bed if v.bed > 24 and _pile_plan(v)["r"] > 1.2 else 0.0, v.wide, max(b[5] for b in _pile_rooms(v))), rooms=_pile_rooms, close=True,
                   mass=lambda v: 1.9 * _pile_plan(v)["n"] * _pile_plan(v)["ln"] * _pile_plan(v)["r"] ** 1.6 + 120 * _pile_plan(v)["m"], high=lambda v: _pile_plan(v)["r"] + 1.5,
                   fields=(Number("long", "Pile, length", 20, 120, 1, "m", True, G), Number("across", "Pile, diameter", 2.5, 11, .1, "m", True, G), Number("count", "Piles", 1, 4, 1, "", True, G)),
                   auto={"long": lambda f: float(np.clip(.72 * f["bed"], 24, 85)), "across": lambda f: float(np.clip(.24 * f["wide"], 3, 9.5)), "count": lambda f: 2})
MODULES = (TURBINES, FOUNDATIONS)
