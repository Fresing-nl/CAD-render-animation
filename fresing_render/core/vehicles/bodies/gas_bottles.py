"""Gas bottles (task 0893c): racks of twelve on an open bed behind bars – gas must have air –, with or without a roof."""
import numpy as np

from ..trailer_parts import revolve
from ..truck_frame import Body, Field, Number, Option
from ._goods import rows
from ._open import EMPTY, FILL, GUARDED, HALF, Bed, bed, flat_floor, full, headboard

TOP = .28
COLOURS = {"mixed": None, "grey": ("gas_grey",), "green": ("gas_green",), "red": ("gas_red",), "blue": ("gas_blue",), "brown": ("gas_brown",)}
ROOF = 2.25


def side(v):
    return v.side_height or 1.05


def make(v):
    s, L, w = Bed(v), v.length, 2 * HALF
    h, y = side(v), HALF
    bed(s, 0.0, L, w, TOP, "body", "galv", rings=False)
    headboard(s, w, TOP, max(1.45, h), "mesh", mat="body", post="body")
    z = TOP + .014
    n = max(2, round(L / 1.55))
    at = np.linspace(.08, L - .05, n + 1)
    up = ROOF if v.roof != "none" else h
    for d in at[1:]:
        s.box("CAGE POST", "body", (d - .035, d + .035), (y - .075, y - .010), (z, z + up), .010, both=True)
    for a, b in zip(at, at[1:]):                                                       # each field is a gate that is lifted out
        for q in (1, -1):
            m = lambda p, k: tuple(sorted((q * p, q * k)))                                 # noqa: E731,B023
            u, e = float(a) + .045, float(b) - .045
            for zz in (z + .02, z + h * .5, z + h - .045):
                s.box("CAGE RAIL", "body", (u, e), m(y - .055, y - .022), (zz, zz + .035), .005)
            for d in np.arange(u + .10, e - .04, .11 if s.close else .17 if s.near else .5):
                s.tube("CAGE BAR", "body", [(d, q * (y - .038), z + .05), (d, q * (y - .038), z + h - .04)], .008, 6 if s.close else 4)
            s.box("CAGE CATCH", "galv", (e - .06, e + .01), m(y - .020, y - .006), (z + h - .20, z + h - .08), .003)
    for zz in (z + .02, z + h * .5, z + h - .045):
        s.box("CAGE RAIL", "body", (L - .050, L - .015), (-y + .08, y - .08), (zz, zz + .035), .005)
    for q in np.arange(-y + .18, y - .14, .11 if s.near else .5):
        s.tube("CAGE BAR", "body", [(L - .032, q, z + .05), (L - .032, q, z + h - .04)], .008, 6 if s.close else 4)
    s.box("GAS SIGN", "reflex_amber", (L - .012, L - .006), (-.60, -.30), (z + h * .62, z + h * .62 + .30), 0)         # an orange board, as the rules for dangerous goods ask
    s.box("GAS SIGN RIM", "black", (L - .0135, L - .0115), (-.61, -.29), (z + h * .62 - .01, z + h * .62 + .31), 0)
    if v.roof != "none":
        s.box("CAGE ROOF RAIL", "body", (.02, L - .01), (y - .080, y - .005), (z + up, z + up + .07), .010, both=True)
        for d in (.05, *at[1:]):
            s.box("CAGE ROOF RAIL", "body", (d - .035, d + .035), (-y + .081, y - .081), (z + up, z + up + .06), .008)
        s.box("CAGE POST", "body", (.015, .085), (y - .075, y - .010), (z + max(1.45, h), z + up), .010, both=True)
        if v.roof == "sheet":
            s.box("CAGE ROOF", "body", (.02, L - .01), (-y + .01, y - .01), (z + up + .071, z + up + .085), 0)
    if v.cargo == "bottles":
        racks(s, .14, .14 + max(1.0, (L - .22) * full(v)), TOP + .002, COLOURS[v.gas])
    boxes = [(0, L, y, .10, TOP + .05)] + ([(.15, L - .1, 1.1, TOP, TOP + 1.6)] if v.cargo == "bottles" else [(0, .08, y, TOP, TOP + h)])
    return s.finish(boxes)


def racks(s, d0, d1, z, only):
    """Pallets with rails (1.03 x 0.81 m): twelve bottles of 50 l each, some places empty."""
    g = np.random.default_rng(83)
    kinds = only or ("gas_grey", "gas_green", "gas_blue", "gas_red", "gas_brown", "gas_white")
    k = 14 if s.close else 5
    one = {}
    for d in rows(d0, d1, .83, .03):
        for y in (-.57, .57):
            c = kinds[int(g.integers(len(kinds)))]
            if not s.near:                                                            # from far: a block and its coloured top
                s.box("GAS BOTTLES", "gas_grey", (d + .03, d + .78), (y - .48, y + .48), (z + .10, z + 1.36), 0)
                s.box("GAS BOTTLES", c, (d + .08, d + .73), (y - .43, y + .43), (z + 1.36, z + 1.60), 0)
                continue
            s.box("BOTTLE PALLET", "galv", (d, d + .81), (y - .515, y + .515), (z + .06, z + .10), .006)
            for q in (d + .10, d + .71):
                s.box("BOTTLE PALLET FOOT", "galv", (q - .05, q + .05), (y - .50, y + .50), (z, z + .06), 0)
            for a in (d + .02, d + .79):
                for b in (y - .495, y + .495):
                    s.box("BOTTLE PALLET POST", "galv", (a - .02, a + .02), (b - .02, b + .02), (z + .10, z + 1.21), 0)
            for zz in (.62, 1.17) if s.close else (1.17,):
                for a in (d + .02, d + .79):
                    s.box("BOTTLE PALLET RAIL", "galv", (a - .015, a + .015), (y - .48, y + .48), (z + zz - .02, z + zz + .02), 0)
                for b in (y - .495, y + .495):
                    s.box("BOTTLE PALLET RAIL", "galv", (d + .04, d + .77), (b - .015, b + .015), (z + zz - .02, z + zz + .02), 0)
            for i in range(3):
                for j in range(4):
                    if g.random() < .06:
                        continue
                    r = .115
                    if c not in one:
                        one[c] = [revolve("GAS BOTTLE", "gas_grey", [(r, 0), (r, 1.28)], k, "z", 35),
                                  revolve("GAS BOTTLE", c, [(r, 1.281), (r * .82, 1.40), (.045, 1.47)] if s.close else [(r, 1.281), (.045, 1.47)], k, "z", 60),
                                  revolve("BOTTLE CAP", "gas_white", [(.040, 1.46), (.040, 1.58), (.028, 1.61), (0, 1.61)] if s.close else [(.040, 1.46), (.036, 1.60), (0, 1.61)], max(5, k // 2), "z", 40)]
                    t = (s.x(d + .15 + .255 * i), y - .372 + .248 * j, z + .10)
                    for p in one[c]:
                        s.add(p.moved(t=t))


MODULE = Body("gas_bottles", "Gas bottles", make, weight=.4, length=(3.4, 8.6, .05, 5.8), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("cargo", "On it", (EMPTY, Option("bottles", "Racks of bottles", 3))), FILL, Field("gas", "Colour of their shoulders", tuple(Option(i, n, 1) for i, n in
                      (("mixed", "Mixed"), ("grey", "Grey"), ("green", "Green"), ("red", "Red"), ("blue", "Blue"), ("brown", "Brown")))),
                      Field("roof", "Roof", (Option("none", "None", 3), Option("sheet", "Sheet", 1), Option("bars", "Only its frame", .3))), Number("side_height", "Side height", .60, 1.60, .10)),
              says=lambda v: {"fill": 100, "side_height": 1.05}, floor=flat_floor(TOP),
              high=lambda v: TOP + max(1.50, side(v) + .03, ROOF + .11 if v.roof != "none" else 0, 1.75 if v.cargo == "bottles" else 0), mass=lambda v: .7 + .25 * v.bed)
