"""Steel coils in a well (task 0893c): they lie with their eye across the truck in a trough of wood, posts and beams hold them."""
import numpy as np

from ..trailer_parts import revolve
from ..truck_frame import Body, Field, Number, Option
from ._open import EMPTY, GUARDED, HALF, MORE, Bed, headboard, mark, subframe, tape

TOP = .42                                   # its floor: the well needs the height
WELL = 1.10                                 # half the wells' width


def sizes(v):
    """(radius, width) of a coil."""
    return (v.coil_across or 1.30) / 2, v.coil_wide or 1.25


def wells(v):
    """The middle of every coil's trough."""
    r = sizes(v)[0]
    n = int(v.coils or max(1, min(4, int((v.length - .9) / (2 * r + .55)))))
    return [float(d) for d in np.linspace(.75 + r, v.length - .45 - r, n)] if n > 1 else [v.length * .47]


def make(v):
    s, L, w = Bed(v), v.length, 2 * HALF
    h, wood = w / 2, "wood"
    subframe(s, .06, L - .06)
    n = max(3, round(L / (.52 if s.near else 1.6)))
    r, wide = sizes(v)
    at, half = wells(v), min(.62, .72 * r)                                          # half a trough's opening along the truck
    cuts = [(d - half, d + half) for d in at]
    free = lambda d: all(d < a - .03 or d > b + .03 for a, b in cuts)                  # noqa: E731
    for d in np.linspace(.12, L - .12, n):
        if free(d):
            s.box("CROSS BEARER", "chassis", (d - .04, d + .04), (-h + .06, h - .06), (.12, TOP - .031), .005)
    s.box("BED EDGE", "body", (0, L), (h - .052, h - .008), (TOP - .24, TOP + .012), .010, both=True)
    s.box("BED EDGE LIP", "body", (.002, L - .002), (h - .012, h), (TOP - .030, TOP + .016), .006, both=True)
    for d in (.0, L - .05):
        s.box("BED END", "body", (d, d + .05), (-h + .053, h - .053), (TOP - .24, TOP + .012), .010)
    edges = [.05, *[q for c in cuts for q in c], L - .05]
    m = 9 if s.close else 4 if s.near else 1
    for a, b in zip(edges[::2], edges[1::2]):
        for k in range(m):                                                          # the floor between the wells
            y0, y1 = -h + .056 + (w - .112) * k / m, -h + .056 + (w - .112) * (k + 1) / m
            s.box("BED FLOOR", "plywood", (a, b), (y0 + .002, y1 - .002), (TOP - .030, TOP), .004 if s.close else 0)
    for d, (a, b) in zip(at, cuts):                                                 # a trough: two sloping sides of wood on steel, its bottom, its ends
        for q in (-1, 1):
            s.side_plate("WELL SIDE", "chassis", [(d + q * half, TOP - .004), (d + q * .10, .135), (d + q * .10, .120), (d + q * (half + .02), TOP - .02)], (-WELL, WELL), both=False)
            for k in range(5 if s.close else 2 if s.near else 1):
                u = 5 if s.close else 2 if s.near else 1
                p = lambda f, o: (d + q * (.10 + (half - .10) * f - o * .5), .137 + (TOP - .141) * f + o)    # noqa: E731,B023
                s.side_plate("WELL BOARD", wood, [p(k / u + .01, 0), p((k + 1) / u - .01, 0), p((k + 1) / u - .01, .035), p(k / u + .01, .035)], (-WELL + .02, WELL - .02), both=False)
        s.box("WELL BOTTOM", "chassis", (d - .10, d + .10), (-WELL, WELL), (.120, .134), 0)
        for y in (WELL + .001, -WELL - .013):
            s.side_plate("WELL END", "chassis", [(d - half, TOP - .004), (d + half, TOP - .004), (d + .11, .12), (d - .11, .12)], (y, y + .012), both=False)
    headboard(s, w, TOP, v.head_height or 1.55, "mesh", mat="body", post="body")
    mark(s, L, h - .004, TOP - .15)
    tape(s, .1, L - .1, h, TOP)
    if v.cargo == "coils":
        for k, d in enumerate(at):
            coil(s, d, r, wide, half, k, v.wrapped == "yes")
    for d in (np.array(at) + r + .13 if v.cargo == "coils" else [b + .10 for _a, b in cuts]) if v.posts_in == "yes" else ():     # posts behind each coil, a beam between them
        if d < L - .10:
            for q in (1, -1):
                s.box("COIL POST", "galv", (d - .04, d + .04), (q * .78 - .04, q * .78 + .04), (TOP + .001, TOP + .95), .010)
            s.box("COIL BEAM", "alu", (d - .035, d + .035), (-.739, .739), (TOP + .52, TOP + .64), .008)
    boxes = [(0, L, h, .10, TOP), (0, .08, h, TOP, TOP + 1.5)] + ([(min(at) - r, max(at) + r, wide / 2, TOP, TOP + 2 * r - .2)] if v.cargo == "coils" and len(at) else [])
    return s.finish(boxes)


def rest(r, half):
    """How high a coil's middle lies above the frame: its round side rests on the two slopes, or on the edges of the trough."""
    m = (TOP - .137) / (half - .10)                                                  # the slope
    n = np.hypot(m, 1)
    z = .137 + .035 - m * .10 + r * n
    return max(float(z), .175 + r)


def coil(s, d, r, wide, half, k, wrapped):
    """Steel strip rolled up: its turns at the ends, five bands, two chains through its eye down to the bed."""
    n = 56 if s.close else 22 if s.near else 9
    z, h, eye = rest(r, half), wide / 2, min(.305, r * .55)
    turns = 9 if s.close else 2 if s.near else 0
    g = np.random.default_rng(71 + k)
    face = []
    for i in range(turns):                                                            # some turns stand out a few millimetres
        a, b = eye + (r - eye) * i / turns, eye + (r - eye) * (i + 1) / turns
        o = .006 * float(g.random())
        face += [(a + .002, h - o), (b - .002, h - o)]
    face = face or [(eye, h), (r, h)]
    prof = [*face, *[(a, -b) for a, b in face[::-1]]]
    s.add(revolve("STEEL COIL", "film" if wrapped else "bare_steel", prof, n, angle=35, closed=True).moved(t=(s.x(d), 0, z)))
    if s.near:
        for y in np.linspace(-h + .12, h - .12, 3):
            s.add(revolve("COIL BAND", "black" if not wrapped else "steel", [(r - .002, y - .016), (r + .003, y - .016), (r + .003, y + .016), (r - .002, y + .016)], n, closed=True).moved(t=(s.x(d), 0, z)))
        for q in (-1, 1):                                                              # chains: from the eye to the edge, crosswise
            e = np.array([d + q * eye * .4, 0, z - eye * .9])
            for y in (1, -1):
                s.tube("LOAD CHAIN", "steel", [(e[0], y * (h - .10), e[2]), (e[0], y * (h + .02), e[2]), (d + q * (half + .18), y * 1.235, TOP + .02)], .011, 6 if s.close else 4)


def high(v):
    r, _w = sizes(v)
    return TOP + max((v.head_height or 1.55) + .02, rest(r, min(.62, .72 * r)) + r - TOP + .02 if v.cargo == "coils" else 0, .97)


def check(v, lay):
    if v.coils and v.coils * (2 * sizes(v)[0] + .20) > v.length - .55:
        yield f"{int(v.coils)} coils of {2 * sizes(v)[0]:.2f} m do not lie behind each other on {v.length:.2f} m", ("body_coils", "body_coil_across", "body_length")


MODULE = Body("coil_well", "Steel coils in wells", make, weight=.3, length=(4.6, 9.0, .05, 7.2), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("cargo", "On it", (EMPTY, Option("coils", "Steel coils", 2))), Number("coils", "Number of coils", 1, 4, 1, ""), Number("coil_across", "Diameter of a coil", .80, 2.00, .10),
                      Number("coil_wide", "Width of a coil", .60, 1.80, .10), Field("wrapped", "Coils packed", (Option("none", "Bare steel", 3), Option("yes", "In film", 1))),
                      Field("posts_in", "Posts behind the coils", (Option("yes", "Yes", 3), Option("none", "Taken out", 0)), group=MORE), Number("head_height", "Front wall's height", .60, 2.20, .05, group=MORE)),
              high=high, mass=lambda v: 1.0 + .30 * v.bed, least=lambda v: 5.0, check=check,
              says=lambda v: {"coils": len(wells(v)), "coil_across": 1.30, "coil_wide": 1.25, "head_height": 1.55},
              grows=lambda v: round((v.coils or 0) * (2 * sizes(v)[0] + .20) + .60, 2) if v.coils else 0.0)
