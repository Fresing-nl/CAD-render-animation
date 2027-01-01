"""The machine room of a heavy electric locomotive of the 1970s (task 0905c1): a smooth painted sheet drawn down over the frame, above it sections with rubber joints – air filters behind fine
blades, a row of four windows, pressed ribs –, round shoulders and a sunk middle of the roof with ribbed hoods. x = 0 its middle, z from the rail. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Body, Field, Option
from ..trains_plain.locos import ASKS
from ._kit import sized
from ._look import LIMITS, Look, drawn
from .body_box import under
from .cab_seventy import BELT, FOLD, LOW, Size, outline

HALF = 6.60                                      # half its length as drawn; another length moves the sections
DROP, EDGE = .155, .985                          # how far the middle of the roof lies below its shoulders; where the shoulders end, from the middle
JOINTS = (-2.64, 2.64)
FILTER, FILTER_Z = (2.86, 6.48), (2.670, 3.360)
WINDOWS, WINDOW_Z = (-1.920, -.640, .640, 1.920), (2.690, 3.350)
RIBS = (2.17, 2.38)


@drawn
def body(v):
    return _body(v)


def _body(v):
    s, c = Look(v, LIMITS["body"], 0), Size(v.wide, v.floor, v.high)
    L, w, z, k = v.length / 2, c.w, c.z, v.length / 2 / HALF
    out = outline(c)
    top = z(3.375)                                               # up to here the side is upright: sheets with holes; above it the shoulder
    seg = v.pick(16, 8, 3)
    up = out[(out[:, 1] > top) & (out[:, 0] > EDGE * c.k)]
    up = np.concatenate([[[np.interp(top, *out[(out[:, 0] > w - .1)][:, ::-1].T), top]], up])
    i = np.unique(np.round(np.interp(np.linspace(0, 1, seg), np.r_[0, np.cumsum(np.linalg.norm(np.diff(up, axis=0), axis=1))] / np.linalg.norm(np.diff(up, axis=0), axis=1).sum(), np.arange(len(up)))).astype(int))
    up = up[i]
    lower = [(w * .972 - .020, z(LOW) + .001), (w * .972, z(LOW)), (w * .985, z(LOW) + .02), (w * .9985, z(FOLD)), (w, z(FOLD) + .10)]
    cuts = [-L, *[j * k for j in JOINTS], L] if v.near else [-L, L]
    stand = v.high - DROP
    if v.near:
        wall(s, v, c, k, L, lower, cuts, top)
    else:
        s.both(M.slab("BODY SIDE", "body", [*lower, (w, top), (w - .03, top), (w - .03, z(LOW))], FRONT, -L, L, 0))
        for a, b in ((-FILTER[1], -FILTER[0]), FILTER):
            s.both(M.slab("SIDE FILTER", "chassis", rect(a * k, z(FILTER_Z[0]), b * k, z(FILTER_Z[1]), 0), SIDE, w, w + .004, 0))
        for x in WINDOWS:
            s.both(M.slab("SIDE WINDOW GLASS", "gloss", rect(x * k - .47, z(WINDOW_Z[0]), x * k + .47, z(WINDOW_Z[1]), 0), SIDE, w, w + .004, 0))
    # ---- the shoulders, a rubber joint between two sections, the edge that stands up along the middle of the roof
    inner = [(up[-1][0] - .012, up[-1][1] - .004), (up[-1][0] - .016, stand - .02), (w - .06, stand - .30), (w - .03, top)]
    for a, b in zip(cuts[:-1], cuts[1:]):
        e = .005
        s.both(M.slab("BODY SHOULDER", "body", [*up, *inner], FRONT, a + e * (a > -L), b - e * (b < L), 0, angle=30))
    # ---- the middle of the roof
    s.put(M.slab("ROOF FLOOR", "roofgrey", rect(-L + .002, -EDGE * c.k, L - .002, EDGE * c.k, 0), TOP, stand - .03, stand, 0))
    s.box("BODY CORE", "dark", (-L + .02, L - .02), (-w + .20, w - .20), (z(1.00), stand - .06), 0, 0)
    for x in (-L, L):                                            # where the sunk middle meets the cab's roof
        s.box("ROOF END", "body", (x - .03, x + .03), (-EDGE * c.k, EDGE * c.k), (stand - .02, v.high - .012), 0, 0)
    s.boxes += [((2 * L, v.wide, top - z(1.0)), (0, 0, (top + z(1.0)) / 2)), ((2 * L, v.wide * .80, stand - top + .06), (0, 0, (stand + top) / 2))]
    if v.near:
        roof(s, v, c, k, L, stand)
    under(s, v, c.a)
    s.logo += [(q, 0.0, z(2.28), min(2.35 * k, L), .56, w + .0025) for q in (1, -1)]
    return s.ready()


def wall(s, v, c, k, L, lower, cuts, top):
    """The side: one long sheet below the line round the locomotive, three sections above it with holes for filters and windows; each sheet lies a hair in or out as welded sheets do."""
    z, w = c.z, c.w
    n = max(4, round(2 * L / v.pick(.22, .6, 2)))
    x = np.linspace(-L, L, n + 1)
    rows = [*lower, *[(w, h) for h in np.linspace(z(FOLD) + .10, z(BELT), v.pick(5, 3, 2))[1:]]]
    Y, Z = np.array(rows).T
    X = np.repeat(x[:, None], len(Y), 1)
    free = (np.arange(len(Y)) > 3) * (np.arange(len(Y)) < len(Y) - 1) * np.minimum(np.minimum(x + L, L - x) / .3, 1)[:, None]
    bow = (.0011 * np.cos(2 * np.pi * X / 1.31) * np.cos(2 * np.pi * (Z - z(1.4)) / .9) + .0009 * np.sin(1.9 * X + 2.3 * Z)) * free
    P = np.stack([X, Y + bow, np.repeat(Z[None], len(x), 0)], -1).reshape(-1, 3)
    m = len(Y)
    i = (np.arange(len(x) - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    s.both(M.part("BODY SIDE", "body", P, np.concatenate([np.stack([i, i + m + 1, i + m], 1), np.stack([i, i + 1, i + m + 1], 1)]), 35))
    s.both(M.slab("BELT BEAD", "body", [(w - .004, z(BELT) - .011), (w + .005, z(BELT) - .009), (w + .008, z(BELT)), (w + .005, z(BELT) + .009), (w - .004, z(BELT) + .011)], FRONT, -L, L, 0))
    s.box("BODY SIDE BACK", "dark", (-L, L), (w - .16, w - .15), (z(1.0), top), 0, 0, both=True)
    near = v.pick(7, 3, 1)
    windows = v.side != "filters"
    ends = [(a * k, b * k) for a, b in (FILTER, (-FILTER[1], -FILTER[0]))]
    for a, b in zip(cuts[:-1], cuts[1:]):
        e0, e1 = .005 * (a > -L), .005 * (b < L)
        holes = []
        for f0, f1 in ends if windows else [*ends, (-2.42 * k, 2.42 * k)]:
            if a <= f0 and f1 <= b:
                holes.append(rounded(rect(f0, z(FILTER_Z[0]), f1, z(FILTER_Z[1]), 0), .03, near))
                filters(s, v, c, f0, f1, z(FILTER_Z[0]), z(FILTER_Z[1]), 3 if f1 - f0 < 4.2 else 4)
        if windows and a < 0 < b:
            for x in WINDOWS:
                o = rounded(rect(x * k - .515, z(WINDOW_Z[0]), x * k + .515, z(WINDOW_Z[1]), 0), .085, v.pick(8, 4, 1))
                holes.append(o)
                window(s, v, c, o)
        s.both(M.slab("BODY SIDE", "body", [(a + e0, z(BELT)), (b - e1, z(BELT)), (b - e1, top), (a + e0, top)], SIDE, w - .012, w, 0, holes=holes))
        # pressed ribs; in the middle they stop where the emblem stands
        spans = [(max(a, f0 - .06 * k), f1 - .10 * k) if f0 > 0 else (f0 + .10 * k, min(b, f1 + .06 * k)) for f0, f1 in ends if a <= f0 and f1 <= b] or [(a + .14, -1.30 * k), (1.30 * k, b - .14)]
        for p, q in spans:
            for h in RIBS:
                s.both(M.slab("BODY RIB", "body", rect(p, z(h) - .017, q, z(h) + .017, .016, near), SIDE, w - .001, w + .009, v.pick(.007, 0, 0), seg=v.pick(3, 1, 1), both=False))
    for x in (*cuts[1:-1], -L, L):                                # the rubber in the joints, up over the shoulder
        s.both(M.slab("BODY JOINT", "rubber", rect(x - .006, z(BELT) + .01, x + .006, top, 0), SIDE, w - .02, w - .003, 0))


def filters(s, v, c, x0, x1, z0, z1, panes):
    """An air inlet: panes in a frame, fine upright blades that turn the air twice, a net behind them."""
    w = c.w
    d = (x1 - x0) / panes
    s.both(M.slab("FILTER BACK", "dark", rect(x0 - .02, z0 - .02, x1 + .02, z1 + .02, 0), SIDE, w - .060, w - .055, 0))
    for i in range(panes):
        a, b = x0 + d * i, x0 + d * (i + 1)
        s.both(M.slab("FILTER FRAME", "greypaint", rect(a + .004, z0 + .004, b - .004, z1 - .004, .028, v.pick(4, 2, 0)), SIDE, w - .045, w - .012, v.pick(.004, 0, 0), seg=1, holes=[rect(a + .040, z0 + .040, b - .040, z1 - .040, .008, v.pick(2, 0, 0))]))
        n = int((b - a - .08) / v.pick(.026, .055, 1))
        for x in np.linspace(a + .040, b - .040, n + 2)[1:-1]:
            s.both(M.slab("FILTER BLADE", "greypaint", [(x - .0085, w - .046), (x - .0060, w - .046), (x + .0085, w - .022), (x + .0060, w - .022)], TOP, z0 + .038, z1 - .038, 0))


def window(s, v, c, o):
    """A window of the machine room: a pane in its rubber, a light wall and pipes behind it."""
    w = c.w
    lo, hi = np.min(o, 0), np.max(o, 0)
    inner = M.grown(o, -.020)
    s.both(M.slab("SIDE WINDOW GLASS", "gloss", inner, SIDE, w - .024, w - .018, 0), M.slab("SIDE WINDOW RUBBER", "rubber", M.grown(o, .008), SIDE, w - .022, w + .008, v.pick(.005, 0, 0), seg=v.pick(2, 1, 1), holes=[M.grown(o, -.024)]))
    s.close(M.slab("SIDE WINDOW BAR", "alu", rect(lo[0] + .03, hi[1] - .20, hi[0] - .03, hi[1] - .185, 0), SIDE, w - .019, w - .012, 0), both=True)


def roof(s, v, c, k, L, top):
    """Four hoods side by side, ribbed across, bolted down along their edges; a walkway on each side, eyes to lift them by."""
    y = EDGE * c.k - .020
    cuts = np.linspace(-L + .06, L - .06, 5)
    for a, b in zip(cuts[:-1], cuts[1:]):
        s.put(M.slab("ROOF HOOD", "roofgrey", rounded([(-y, top - .01), (y, top - .01), (y - .05, top + .040), (-y + .05, top + .040)], [0, 0, .03, .03], v.pick(4, 2, 1)), FRONT, a + .012, b - .012, v.pick(.006, 0, 0), seg=1))
        for x in np.linspace(a + .20, b - .20, max(2, round((b - a) / v.pick(.36, .7, 3)))):
            s.put(M.slab("ROOF HOOD RIB", "roofgrey", rect(x - .030, -y + .16, x + .030, y - .16, .029, v.pick(4, 1, 0)), TOP, top + .036, top + .054, v.pick(.012, 0, 0), seg=v.pick(3, 1, 1), both=False))
        for x in (a + .10, b - .10):
            for q in (y - .13, .13 - y):
                s.put(tube("LIFTING EYE", "roofgrey", [(x - .035, q, top + .01), (x - .035, q, top + .065), (x, q, top + .092), (x + .035, q, top + .065), (x + .035, q, top + .01)], .009, v.pick(10, 6, 4), spline=v.pick(4, 2, 0)))
    # over the transformer a high hood with sloping sides, grey-brown from the pantographs' dust, its edges in clamps; tall insulators in pairs beside the pantographs
    h = .30 * c.k
    for a, b in ((-3.35 * k, -1.10 * k), (-1.07 * k, 1.07 * k), (1.10 * k, 3.35 * k)):
        o = rounded([(-.80, top + .03), (.80, top + .03), (.62, top + h), (-.62, top + h)], [0, 0, .10, .10], v.pick(6, 3, 1))
        s.put(M.slab("HIGH HOOD", "bogiegrey", o, FRONT, a, b, v.pick(.02, 0, 0), seg=v.pick(3, 1, 1), angle=30), M.slab("HIGH HOOD RIM", "roofgrey", rect(a - .02, -.86, b + .02, .86, 0), TOP, top + .035, top + .062, .003, seg=1))
        for x in np.linspace(a + .25, b - .25, 4) if v.near else ():
            s.both(M.slab("HIGH HOOD RIB", "bogiegrey", rounded([(.80, top + .05), (.835, top + .05), (.645, top + h + .012), (.60, top + h + .012)], .004, 1), FRONT, x - .02, x + .02, 0))
    m = v.pick(26, 12, 6)
    for x in (3.75 * k, -3.75 * k) if v.near else ():
        for y0 in (.42, -.42):
            line = [(0, 0), (.075, 0), (.075, .03), (.045, .04)]
            for i in range(5):
                line += [(.045, .055 + .058 * i), (.105, .070 + .058 * i), (.108, .078 + .058 * i), (.048, .098 + .058 * i)]
            s.put(revolve("BIG INSULATOR", "castiron", [*line, (.040, .36), (.055, .365), (.055, .40), (0, .40)], m, "z").moved(t=(x, y0, top + .035)))
    for sgn in (1, -1):
        s.put(words.strip("number", .085, .95, (0, sgn * c.w, c.z(1.525)), (0, sgn, 0), name="BODY NUMBER", lift=.0025))
    if v.close:
        for x in (-.44, .47):                                     # what it weighs, how fast, which brake: small lines by the frame, as every locomotive has them
            for sgn in (1, -1):
                R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
                for i, line in enumerate(("118 T  120 KM/H", "P 118 T  G 114 T", "19.49 M")):
                    s.put([p.moved(R, (sgn * x * L, sgn * (c.w + .0022), c.z(1.36) - .046 * i)) for p in M.letters(line, .028, "white", weight=.14)])


SIDES = Field("side", "Its sides", (Option("windows", "Air filters and four windows"), Option("filters", "Air filters all along")))
MODULES = (
    Body("loco_seventy", "One long box, 1970s", body, version=1, says=("number", "mark"), weight=2, kinds=("rail_loco",), length=(12.0, 25.0, .01, 19.49), over=5.1, clear=lambda v: v.bed - .1, belly=lambda v: v.bed - .75, waist=lambda v: v.bed + .51, gives=("box",),
         roof=lambda v: ((v.length / 2 - .1, -v.length / 2 + .1),), stand=lambda v: v.top - DROP + .054, mass=lambda v: 2.6 * v.length,
         usual={"body_across": 3.11, "body_bed": 1.3, "body_top": 3.93, "gear": "six_large", "head": "loco_seventy", "tail": "loco_seventy"}, **{**sized(ASKS, fields=(SIDES,)), "close": True}),
)
