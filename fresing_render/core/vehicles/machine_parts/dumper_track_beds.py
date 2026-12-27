"""What the dumpers on tracks carry with (task 0891f): the site dumper's tub, or a flat bed with sides whose front flap hangs open as it tips."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, rbox
from ._kit import Arm, Bench, Move, Node, Put, Ram, Rig, Shape
from .site_dumper_tubs import FORMS, Sizes, Tub, badge_of, slope

TIPS = {"0.7": 60.0, "1.2": 57.0, "3.7": 65.0}


def board(name, frame, a, b, z0, h, y, s, k, near):
    """An upright side board of folded sheet from ``a`` to ``b``: its outside at ``y`` looks to ``s``; two beads pressed along it, a folded rim."""
    t = .020 * k + .006
    out = [X.slab(name, "body", rounded([(a, z0), (b, z0), (b, z0 + h), (a, z0 + h)], .012, pick(4, 1, 1)), frame, *sorted((y, y - s * t)), pick(.004, 0, 0), seg=1)]
    if near:
        for q in (.30, .66):
            out.append(X.pressed(name, "body", [(a + .05, z0 + h * q - .035 * k), (b - .05, z0 + h * q - .035 * k), (b - .05, z0 + h * q + .035 * k), (a + .05, z0 + h * q + .035 * k)], .03 * k, frame, *sorted((y - s * .004, y + s * .014 * k)), .010 * k, pick(5, 1, 1), pick(3, 1, 1)))
        lo, hi = sorted((y + s * .006, y - s * (t + .006)))
        out.append(X.slab(name, "body", rounded([(a - .002, z0 + h - .016), (b + .002, z0 + h - .016), (b + .002, z0 + h + .008), (a - .002, z0 + h + .008)], .006, pick(3, 1, 1)), frame, lo, hi, pick(.003, 0, 0), seg=1))
    return out


@drawn
def bed(v):
    """The bed without its front flap. ``sizes`` = its back, its front, the floor's underside, the sides' height, half its width."""
    b, k, near = Bench(v), v.r, X.near()
    xr, xf, z0, h, w = v.sizes
    zf = z0 + .055 * k + .012                                         # the floor's upper side
    b.add(X.slab("BED FLOOR", "worn", [(xr, -w), (xf, -w), (xf, w), (xr, w)], TOP, zf - .010, zf, 0))
    for s in BOTH:                                                    # sills along, bearers across
        b.add(rbox("BED FRAME", "body", (xf - xr, .030, zf - .010 - z0), ((xr + xf) / 2, s * (w - .015), (zf - .010 + z0) / 2), 0, 0), rbox("BED FRAME", "body", (xf - xr - .02, .045 * k + .01, zf - .010 - z0), ((xr + xf) / 2, s * .30 * k, (zf - .010 + z0) / 2), 0, 0))
    for x in np.linspace(xr + .02, xf - .02, 5) if near else (xr + .02, xf - .02):
        b.add(rbox("BED FRAME", "body", (.035, 2 * w - .06, (zf - .010 - z0) * .8), (x, 0, zf - .010 - (zf - .010 - z0) * .4), 0, 0))
    for s in BOTH:
        b.add(*board("BED SIDE", SIDE, xr + .035, xf - .035, zf + .004, h, s * w, s, k, near))
        for x in (xr + .015, xf - .015):                              # corner posts
            b.add(rbox("BED POST", "body", (.034, .044, h + .03), (x, s * (w - .020), zf + h / 2 + .005), pick(.004, 0, 0), 1))
        if near:
            for x in np.linspace(xr + .18 * (xf - xr), xf - .18 * (xf - xr), 3):             # the sides' hinges
                b.add(tube("BED HINGE", "zinc", [(x - .035, s * (w + .012), zf + .002), (x + .035, s * (w + .012), zf + .002)], .010, pick(10, 5, 3)), rbox("BED HINGE", "zinc", (.05, .006, .060), (x, s * (w + .005), zf + .028), 0, 0), rbox("BED HINGE", "zinc", (.05, .006, .040), (x, s * (w + .004), zf - .024), 0, 0))
            for x, q in ((xr + .035, 1), (xf - .035, -1)):            # and their latches
                z = zf + h * .80
                b.add(*few(rbox("BED LATCH", "zinc", (.075, .010, .030), (x, s * (w + .006), z), 0, 0), tube("BED LATCH", "zinc", [(x + q * .03, s * (w + .016), z), (x + q * .045, s * (w + .024), z - .05), (x + q * .045, s * (w + .024), z - .09)], .005, 7), tube("BED LATCH", "zinc", [(x - q * .02, s * (w + .004), z), (x - q * .02, s * (w + .022), z)], .007, 8)))
    # the board behind, higher, with a guard of bars
    b.add(*board("BED BACK", FRONT, -w + .045, w - .045, zf + .004, h, xr, -1, k, near))
    if near:
        hg = .20 * k + .10
        yy = w - .06
        from ..machines import bent
        b.add(tube("BED GUARD", "body", bent([(xr + .015, -yy, zf + h - .02), (xr + .015, -yy, zf + h + hg), (xr + .015, yy, zf + h + hg), (xr + .015, yy, zf + h - .02)], .06, pick(6, 2, 1)), .014, pick(12, 6, 4)))
        b.add(*(tube("BED GUARD", "body", [(xr + .015, y, zf + h), (xr + .015, y, zf + h + hg)], .007, pick(8, 4, 3)) for y in np.linspace(-yy, yy, pick(12, 7, 3))[1:-1]))
    b.boxes = [((xf - xr, 2 * w, h + .06), ((xr + xf) / 2, 0, zf + h / 2 - .03))]
    return b.done()


@drawn
def flap(v):
    """The front board, hung from its upper edge: its pins are at 0, it hangs down."""
    b, k, near = Bench(v), v.r, X.near()
    _xr, _xf, _z0, h, w = v.sizes
    b.add(*board("FRONT FLAP", FRONT, -w + .004, w - .004, -h + .006, h - .012, .014, 1, k, near))
    if near:
        for s in BOTH:
            y = s * (w - .07)
            b.add(tube("FLAP PIN", "zinc", [(-.004, y - .055, 0), (-.004, y + .055, 0)], .011, pick(12, 6, 4)), rbox("FLAP PIN", "zinc", (.012, .05, .07), (.014, y, -.030), 0, 0))
    return b.done()


# where it all turns, as drawn: which tub, the frame's top, then for the tub and for the flat bed the hinge, the cylinder's foot and its eye (x, z), the flat bed's back,
# its front, its floor's underside, how high its sides are, half its width; the plate the hinge stands on, from and to
PLACES = (
    {"form": 3, "top": .480, "half": .20, "r": .026, "tub": ((.095, .617), (-.780, .352), (-.300, .522)), "flat": ((-.020, .515), (-.780, .352), (-.400, .522)), "bed": (-.870, .330, .560, .270, .400), "post": (.030, -.100), "drop": 0.0, "thin": .62},
    {"form": 4, "top": .800, "half": .235, "r": .034, "tub": ((.654, 1.192), (-.620, .850), (.200, .872)), "flat": ((.170, .860), (-.950, .855), (-.300, .862)), "bed": (-1.138, .637, .925, .300, .745), "post": (.240, -.700), "drop": .02, "thin": .57},
)


def rig(flat):
    def make(v, base) -> Rig:
        n = dict(v.n)
        k, g = n["k"], PLACES[int(n["gear"])]
        f = FORMS[g["form"]]
        size = float(k)
        pin, foot, eye = g["flat" if flat else "tub"]
        R = lambda *q: tuple(round(float(a), 4) for a in q)           # noqa: E731
        at = (pin[0] * k, 0.0, pin[1] * k)
        rel = lambda q: ((q[0] - pin[0]) * k, (q[1] - pin[1]) * k)     # noqa: E731
        P = lambda q, y=0.0: (at[0] + q[0], y, at[2] + q[1])           # noqa: E731
        half, r, W = g["half"] * k, g["r"] * k, v.width / 2
        ff, fe = rel(foot), rel(eye)
        zp = (g["top"] - pin[1]) * k + .004
        xa, xb = ((q - pin[0]) * k for q in g["post"])
        nodes = [Node("tub", "Bed" if flat else "Tub", base, at, "y", lambda p, at_: -p["tip"])]
        puts = [Put("site_stand", {"sizes": R(half, ff[0], 0.0, ff[1], r, zp, min(xa, .02 * k), xb, 0.0, 0.0, g["drop"] * k), "r": round(size * g["thin"], 4), "count": 0}, base, at, "arm")]
        rams = [Ram("tip", "Tipping cylinder", (base, P(ff)), ("tub", P(fe)), r)]
        if flat:
            back, front, low, h, w = (q * k for q in g["bed"])
            back, front, z0, w = back - at[0], front - at[0], low - at[2], min(w, W + .010)
            U = lambda x: ((x - pin[0]) * k, z0 + .006)                # noqa: E731
            s = {"sizes": R(back, front, z0, h, w), "r": round(size, 4)}
            hung = (front + .018, z0 + .055 * k + .012 + h)
            nodes.append(Node("flap", "Front flap", "tub", P(hung), "y", lambda p, at_: p["tip"]))
            puts += [Put("track_bed", s, "tub", at, "arm"), Put("bed_flap", s, "flap", P(hung), "arm")]
            marks = feels = [("tub", P((x, z), s_ * w)) for s_ in BOTH for x, z in ((front, z0), (front + .03, z0 + h + .06 * k), (back, z0 + h + .10 * k), (back, z0), (.5 * (back + front), z0))]
        else:
            U = lambda x: ((x - pin[0]) * k, (slope(f, x) - pin[1]) * k + .007)      # noqa: E731
            wide = f["across"][-1][0] * k
            sizes = R(g["form"], at[0], at[2], k, f["face"] * k, f["waist"] * k, f["tyre"] * k, f["rim"] * k, wide, wide)
            puts.append(Put("site_tub", {"sizes": sizes, "r": round(size, 4), "count": badge_of(v)}, "tub", at, "arm"))
            A = Tub(Sizes(sizes, k))
            wa = lambda a: float(np.interp(a, A.plan[:4, 0], A.plan[:4, 1]))      # noqa: E731
            feels = [("tub", P((a, z), s_ * wa(a))) for s_ in BOTH for a, z in A.along[3:9]] + [("tub", P((a, z), s_ * min(A.half[0][0], wa(a)))) for s_ in BOTH for a, z in A.along[:3]]
            marks = [("tub", P(A.along[i], s_ * wa(A.along[i, 0]))) for s_ in BOTH for i in (3, 4, 7, 8)]
        hx, ex = pin[0], eye[0]
        puts.append(Put("tub_feet", {"sizes": R(half, fe[0], 0.0, fe[1], r, *U(hx - .10), *U(hx + .10), *U(ex - .07), *U(ex + .07)), "r": round(size, 4)}, "tub", at, "arm"))
        return Rig([Move("tip", "Bed tipped" if flat else "Tub tipped", 0.0, TIPS.get(v.klass, 60.0), "°", 1.0)], nodes, puts, rams, [], None, marks, feels)
    return make


ASKS = ("arm", "face", "rear", "klass", "width", "tyre_w", "n")
MODULES = (
    Arm("track_tub", "Tub tips forward", None, weight=5, asks=ASKS, rig=rig(False), moves=(Move("tip", "Tub tipped", 0.0, 65.0, "°", 1.0),), head=""),
    Arm("track_flat", "Flat bed with sides", None, weight=3, asks=ASKS, rig=rig(True), moves=(Move("tip", "Bed tipped", 0.0, 65.0, "°", 1.0),), head=""),
    Shape("track_bed", "Flat bed", bed, asks=("sizes", "r")), Shape("bed_flap", "Front flap", flap, asks=("sizes", "r")))
