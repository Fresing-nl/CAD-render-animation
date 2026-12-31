"""Containers of 20, 30, 40 and 45 feet (task 0905b): corner castings, pressed sides, a front wall, two doors with four locking bars, a roof in panels; number, owner and
colour are choices. x = 0 its middle, z = 0 what it stands on, the doors look to -x. Outside sizes: ISO 668; the rest is drawn after photographs."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Field, Load, Option, Text
from ..trains_plain.loads import SIZES
from ._look import LIMITS, Look, drawn

# id: (its name, the look, the ink one can read on it)
COLOURS = {"rust": ("Oxide red", "box_rust", "white"), "blue": ("Blue", "box_blue", "white"), "grey": ("Light grey", "box_grey", "dark"), "green": ("Green", "box_green", "white"), "orange": ("Orange", "box_orange", "white"),
           "white": ("White", "box_white", "dark"), "sand": ("Sand", "box_sand", "dark"), "navy": ("Dark blue", "box_navy", "white"), "brown": ("Brown", "box_brown", "white"), "wagon": ("The wagon's second colour", "body", "auto")}
WEIGHTS = {20: (30480, 2230), 30: (36000, 2980), 40: (30480, 3740), 45: (34000, 4700)}         # full, empty: kg


def waves(a, b, out, wave, deep):
    """The line of a wall pressed in trapezoid waves from ``a`` to ``b``, its outer faces at ``out``: (along, out) points."""
    n = max(1, round((b - a) / wave))
    k = (b - a) / n
    line = [(a, out)] + [(a + k * (i + t), out - d) for i in range(n) for t, d in ((.37, 0), (.50, deep), (.87, deep), (1.0, 0))]
    return np.array(line)


def pressed(name, mat, line, h0, h1, front=False):
    """The wall of such a line between two heights: it looks to +y, or to +x (``front``)."""
    m, i = len(line), np.arange(len(line) - 1)
    P = np.concatenate([np.column_stack([line, np.full(m, h)]) for h in (h0, h1)])
    T = np.concatenate([np.stack([i, i + m + 1, i + 1], 1), np.stack([i, i + m, i + m + 1], 1)])
    if front:
        P, T = P[:, [1, 0, 2]], T[:, ::-1]
    return M.part(name, mat, P, T, 20)


def container(long):
    @drawn
    def make(v):
        return _container(v, *SIZES[long][:2], float(v.tall), int(long), *COLOURS[v.colour][1:])
    return make


def _container(v, L, W, H, feet, C, ink):
    s = Look(v, LIMITS["load"], 1, drop=("LOCK CAM", "BOLT"))
    a, w = L / 2, W / 2
    s.boxes.append(((L, W, H), (0, 0, H / 2)))
    if not v.near:
        s.put(M.slab("CONTAINER SHELL", C, [(-w, .02), (w, .02), (w, H), (-w, H)], FRONT, -a, a, 0))
        for x in (-a * .5, 0, a * .5) if feet > 20 else (0,):
            s.both(M.slab("CONTAINER SHADE", "dark", [(x - .02, .2), (x + .02, .2), (x + .02, H - .15), (x - .02, H - .15)], SIDE, w, w + .002, 0))
        return s.ready()
    r = v.pick(.004, 0, 0)
    frame(s, v, a, w, H, feet, C, r)
    side, front = waves(-a + .150, a - .170, w - .010, .278, .036), waves(-w + .15, w - .15, a - .020, .25, .045)
    s.both(pressed("SIDE WALL", C, side, .150, H - .072))
    s.put(pressed("FRONT WALL", C, front, .12, H - .10, True))
    s.put(M.slab("CONTAINER ROOF", C, rect(-a + .05, -w + .03, a - .05, w - .03, 0), TOP, H - .040, H - .020, 0), M.slab("CONTAINER FLOOR", "dark", rect(-a + .05, -w + .05, a - .05, w - .05, 0), TOP, .05, .12, 0))
    m = round((L - .5) / (.209 if v.close else .418))
    k = (L - .5) / m
    for i in range(m):
        x = -L / 2 + .25 + k * (i + .5)
        s.put(M.slab("ROOF WAVE", C, [(x - k * .36, H - .020), (x + k * .36, H - .020), (x + k * .22, H - .004), (x - k * .22, H - .004)], SIDE, -w + .10, w - .10, 0))
    doors(s, v, a, w, H, C, r)
    marks(s, v, a, w, H, feet, ink, side, front)
    return s.ready()


def frame(s, v, a, w, H, feet, C, r):
    """Corner castings with their holes, the posts, the rails along the sides and across the front; fork pockets in a short one."""
    n = v.pick(5, 2, 0)
    top = rect(a - .178, w - .162, a - .001, w - .001, .006, 1)
    for z0 in (0, H - .118):
        cast = [M.slab("CORNER CASTING", C, rect(a - .178, z0, a, z0 + .118, .006, 1), SIDE, w - .012, w, r, holes=[rounded([(a - .125, z0 + .028), (a - .055, z0 + .028), (a - .055, z0 + .092), (a - .125, z0 + .092)], .030, n)], seg=1),
                M.slab("CORNER CASTING", C, rect(w - .162, z0, w, z0 + .118, .006, 1), FRONT, a - .012, a, r, holes=[rounded([(w - .118, z0 + .022), (w - .048, z0 + .022), (w - .048, z0 + .096), (w - .118, z0 + .096)], .030, n)], seg=1),
                M.slab("CORNER CORE", "dark", rect(a - .170, z0 + .004, a - .030, z0 + .114, 0), SIDE, w - .15, w - .030, 0),
                M.slab("CORNER CASTING", C, top, TOP, z0, z0 + .012, 0), M.slab("CORNER CASTING", C, top, TOP, z0 + .106, z0 + .118, 0)]
        for p in cast:
            s.both(p, p.moved(np.diag([-1., -1, 1])))
    s.both(M.slab("CORNER POST", C, [(a - .170, w - .008), (a - .110, w - .008), (a - .090, w - .040), (a - .012, w - .040), (a - .012, w - .150), (a - .170, w - .150)], TOP, .118, H - .118, r, seg=1),
           M.slab("CORNER POST", C, rect(-a + .012, w - .170, -a + .150, w - .008, .008, 1), TOP, .118, H - .118, r, seg=1))
    forks = [rect(k * 1.025 - .18, .026, k * 1.025 + .18, .136, .004, 1) for k in (1, -1)] if feet in (20, 30) else ()
    s.both(M.slab("SIDE RAIL", C, rect(-a + .17, .012, a - .17, .158, 0), SIDE, w - .050, w - .006, r, holes=forks, seg=1), M.slab("SIDE RAIL", C, rect(-a + .17, H - .075, a - .17, H - .015, 0), SIDE, w - .060, w - .004, r, seg=1))
    for q in forks:
        s.both(M.slab("FORK POCKET", "dark", q, SIDE, w - .30, w - .045, 0))
    for z0, z1 in ((.010, .150), (H - .110, H - .004)):
        s.put(M.slab("FRONT RAIL", C, rect(-w + .16, z0, w - .16, z1, .004, 1), FRONT, a - .06, a - .006, r, seg=1))


def doors(s, v, a, w, H, C, r):
    x = -a
    for z0, z1 in ((.010, .135), (H - .125, H - .004)):
        s.put(M.slab("DOOR SILL", C, rect(-w + .16, z0, w - .16, z1, .004, 1), FRONT, x + .004, x + .10, r, seg=1))
    s.put(M.slab("DOOR SEAL", "rubber", rect(-w + .15, .125, w - .15, H - .115, 0), FRONT, x + .036, x + .060, 0))
    z0, z1, out = .163, H - .153, w - .182
    s.both(M.slab("DOOR LEAF", C, rect(.018, z0, out, z1, .012, 1), FRONT, x + .028, x + .040, 0))
    for p in (rect(.018, z0, .075, z1, 0), rect(out - .065, z0, out, z1, 0), rect(.075, z0, out - .065, z0 + .075, 0), rect(.075, z1 - .075, out - .065, z1, 0)):
        s.both(M.slab("DOOR FRAME", C, p, FRONT, x + .014, x + .032, r, seg=1))
    b = (z1 - z0 - .15) / 5
    for i in range(5):                                            # the leaf's own waves lie flat
        z = z0 + .075 + b * (i + .5)
        s.both(M.slab("DOOR PRESSING", C, [(x + .030, z - b * .36), (x + .016, z - b * .22), (x + .016, z + b * .22), (x + .030, z + b * .36)], SIDE, .080, out - .070, 0))
    for y, to in ((.215, .34), (w - .365, -.34)):                 # a bar near the middle and one near the edge, their handles towards each other
        s.both(tube("LOCK BAR", "galv", [(x - .004, y, .070), (x - .004, y, H - .070)], .0168, v.pick(12, 7, 4)))
        for z, dy, dz in ((.36, .042, .034), (H * .37, .042, .034), (H * .60, .042, .034), (H - .42, .042, .034), (.085, .048, .022), (H - .085, .048, .022)):
            s.both(M.slab("LOCK GUIDE" if dy < .045 else "LOCK CAM", "galv", rect(y - dy, z - dz, y + dy, z + dz, .008, 1), FRONT, x - .023, x + .016, 0))
        z = 1.16 if to > 0 else 1.02
        s.both(tube("LOCK HANDLE", "galv", [(x - .010, y, z), (x - .022, y + .15 * to, z), (x - .022, y + to, z - .012)], .0105, v.pick(8, 5, 3)),
               M.slab("HANDLE CATCH", "galv", rect(y + .8 * to - .032, z - .045, y + .8 * to + .032, z + .026, .006, 1), FRONT, x - .012, x + .014, 0))
    for z in (.30, H * .36, H * .62, H - .32):
        s.both(revolve("DOOR HINGE", C, [(0, -.075), (.019, -.075), (.019, .075), (0, .075)], v.pick(10, 6, 4), "z").moved(t=(x + .000, w - .150, z)), M.slab("DOOR HINGE", C, rect(w - .255, z - .055, w - .145, z + .055, .008, 1), FRONT, x + .002, x + .016, 0))


def marks(s, v, a, w, H, feet, ink, side, front):
    """The number on both sides, the front and the right-hand door; the owner's name in the middle; the weights as small print. Painted on: they follow the waves."""
    def lay(source, high, wide, x, z, sgn, name):
        on = lambda P: (np.column_stack([P[:, 0], sgn * np.interp(P[:, 0], *side.T), P[:, 2]]), np.tile([0, sgn, 0.0], (len(P), 1)))            # noqa: E731
        s.put(words.strip(source, high, wide, (x, sgn * w, z), (0, sgn, 0), ink, name=name, lift=.0015, on=on, bends=tuple((side[:, 0] - x) * -sgn)))
    for sgn in (1, -1):
        lay("own", .115, 1.30, -sgn * (a - .98), H - .30, sgn, "BOX NUMBER")
        lay("mark", .56 if feet > 20 else .40, min(4.6, 1.3 * a), 0, H * .54, sgn, "BOX MARK")
    on = lambda P: (np.column_stack([np.interp(P[:, 1], *front.T), P[:, 1], P[:, 2]]), np.tile([1.0, 0, 0], (len(P), 1)))                       # noqa: E731
    s.put(words.strip("own", .10, 1.15, (a, .35, H - .30), (1, 0, 0), ink, name="BOX NUMBER", lift=.0015, on=on, bends=tuple(front[:, 0] - .35)),
          words.strip("own", .080, .56, (-a + .014, -.535, H - .285), (-1, 0, 0), ink, name="BOX NUMBER", lift=.0015))
    if not v.close:
        return
    if H > 2.7:                                                    # a high one says so: yellow and black at its upper corners
        for j in range(5):
            x = a - .20 - .055 * j
            p = M.slab("HIGH BOX SIGN", "black" if j % 2 else "tap_yellow", rect(x - .055, H - .070, x, H - .020, 0), SIDE, w - .0045, w - .0032, 0)
            s.both(p, p.moved(np.diag([-1., -1, 1])))
    if ink == "auto":                                              # (its colour is not known here)
        return
    R = np.array([[0, 0, -1.0], [-1.0, 0, 0], [0, 1.0, 0]])
    full, own = WEIGHTS[feet]
    for i, line in enumerate((f"MAX {full} KG", f"TARE {own} KG", f"NET {full - own} KG")):
        s.put([replace(p, mat="white" if ink == "white" else "black").moved(R, (-a + .0145, -.305, z0_of(H, i))) for p in M.letters(line, .034, "white", weight=.15)])
    s.put(M.slab("SAFETY PLATE", "stainless", rect(.30, .80, .50, .98, .006, 1), FRONT, -a + .010, -a + .0145, 0))


def z0_of(H, i):
    return H - .47 - .060 * i


def tall(*ids):
    return Field("tall", "Height", tuple(Option(i, {"2.591": "2.59 m", "2.896": "2.90 m, high"}[i], 4) for i in ids))


def colour(first):
    return Field("colour", "Colour", tuple(Option(i, COLOURS[i][0]) for i in sorted(COLOURS, key=lambda i: i != first)))


def box(i, label, weight, full, most, high, first):
    return Load(f"c{i}", label, container(i), version=2, weight=weight, size=lambda v: (*SIZES[i][:2], float(v.tall)), on="container", full=full, most=most, gap=.076,
                fields=(tall(*high), colour(first), Text("number", "Number", 14, "", words.SIGNS), Text("mark", "Owner's name", 14, "", words.SIGNS)))


MODULES = (box("20", "Container, 20 ft", 6, 14.0, 30.5, ("2.591", "2.896"), "rust"), box("30", "Container, 30 ft", 1, 18.0, 36.0, ("2.591", "2.896"), "grey"),
           box("40", "Container, 40 ft", 9, 22.0, 30.5, ("2.591", "2.896"), "blue"), box("45", "Container, 45 ft", 3, 22.0, 34.0, ("2.896", "2.591"), "orange"))
