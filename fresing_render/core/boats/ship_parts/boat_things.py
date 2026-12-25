"""What several boats up to 45 m carry (task 0890a): the small folding crane, a container or two, boxes and gear; propellers on shafts, outboards."""
import numpy as np

from .. import fit as F, shared as S
from ..model import Model
from ..ship_frame import Drive, Field, Load, Number, Option, Thing
from ...vehicles.kit import rbox, tube
from .cranes import X, _stand

BOATS = (5, 45)


def _crane(v):
    parts, moves, _hook = F.crane((0, 0, 0), v.big, (0, 72, -151))
    return Model(parts, moves=moves)


def _boxes(v):
    """How many containers lie on this deck: (length, breadth, height, along her, across her)."""
    l, w, h = (2.99, 2.44, 2.59) if v.wide >= 2.44 and v.bed >= 2.99 else (1.98, 1.97, 1.97)
    if v.wide < w or v.bed < l:
        return l, w, h, 0, 0
    n = int(min(v.count or 1, 6))
    across = max(1, min(n, int((v.wide + .2) / (w + .2))))
    return l, w, h, min(max(1, n // across), int((v.bed + .2) / (l + .2))), across


def _box(v):
    l, w, h, a, b = _boxes(v)
    parts = []
    for i in range(a):
        for k in range(b):
            parts += F.container(((i - (a - 1) / 2) * (l + .2), (k - (b - 1) / 2) * (w + .2), .02), l, w, h, mat=("box", "orange")[(i + k) % 2], turn=180)
    return Model(parts)


def _box_size(v):
    l, w, h, a, b = _boxes(v)
    return a * (l + .2) - .2, b * (w + .2) - .2, h + .02


def _coil(v):
    a = np.linspace(0, 10 * np.pi, 40 if F.light() else 100)
    return tube("COIL OF ROPE", "rope", np.stack([.38 * np.cos(a), .38 * np.sin(a), .06 + .012 * a], 1), .036, 7)


GEAR = ((.85, .60, .50, lambda v: [rbox("GEAR BOX", "orange", (.80, .55, .42), (0, 0, .23), .05, 2), rbox("GEAR LID", "black", (.82, .57, .05), (0, 0, .45), .02, 1)]),
        (1.25, .85, .75, lambda v: [rbox("PALLET", "box", (1.2, .8, .7), (0, 0, .37), .03, 1)]),
        (.90, .90, .50, lambda v: [_coil(v)]),
        (.80, .50, .36, lambda v: [rbox("GEAR BAG", "canvas", (.75, .42, .34), (0, 0, .17), .13, 3)]))


def _rows(v):
    """Boxes, a pallet, a coil of rope, a bag: in rows across her, as many as there is room for: [(x, y, which)]."""
    out, x, k = [], 0.0, 0
    while len(out) < 9:
        y, deep, row = 0.0, 0.0, []
        for _ in range(6):
            l, w, _h, _d = GEAR[k % 4]
            if y + w > v.wide or x + max(deep, l) > v.bed:
                break
            row.append((y + w / 2, k % 4))
            y, deep, k = y + w + .25, max(deep, l), k + 1
        if not row:
            break
        out += [(x + deep / 2, q - (y - .25) / 2, i) for q, i in row]
        x += deep + .3
    total = max([q[0] + GEAR[q[2]][0] / 2 for q in out] or [0])
    return [(a - total / 2, b, i) for a, b, i in out]


def _gear(v):
    return Model([p for x, y, i in _rows(v) for p in F.turned(GEAR[i][3](v), t=(x, y, 0))])


def _gear_size(v):
    R = _rows(v)
    return (2 * max([abs(x) + GEAR[i][0] / 2 for x, _y, i in R] or [0]), 2 * max([abs(y) + GEAR[i][1] / 2 for _x, y, i in R] or [0]), .75)


def _shafts(v):
    parts, moves = [], {}
    x, y, z, r, top = v.spots[0]
    S.props(parts, moves, x, abs(y), z, r, top, nozzle=v.ring == "nozzle")
    return Model(parts, moves=moves)


def _outboards(v):
    parts, moves = [], {}
    for n, (x, y, z, k, _t) in zip(["m"] if len(v.spots) == 1 else ["p", "s"] if len(v.spots) == 2 else [str(i + 1) for i in range(9)], v.spots):
        got, mv = F.outboard((x, y, z), "engine_" + n, k)
        parts += got
        moves.update(mv)
    return Model(parts, moves=moves)


def _count(lo, hi):
    return Number("count", "How many", lo, hi, 1, "", True, "Drive")


MODULES = (
    Thing("small_crane", "Small folding crane", _crane, where="crane", most=2, ships=BOATS, close=False, fields=(_stand("port"), Number("big", "Size", .6, 1.4, .02, "", True, "Cranes"), X), auto={"big": lambda f: .72 + .02 * max(0, f["length"] - 15)},
          size=lambda v: (.7 * v.big, .7 * v.big, 4.0 * v.big), rooms=lambda v: ((-.36 * v.big, .36 * v.big, -.36 * v.big, .36 * v.big, 0, 1.7 * v.big), (-.45 * v.big, 1.65 * v.big, -.25 * v.big, .25 * v.big, .9 * v.big, 4.35 * v.big)), mass=lambda v: .7 * v.big ** 3, far="crane"),
    Load("boxes", "A container or two", _box, ships=BOATS, close=False, once=True, asks=("bed", "wide"), fields=(Number("count", "How many", 1, 6, 1, "", True, "Load"),), auto={"count": lambda f: 1}, size=_box_size, mass=lambda v: 2.2 * _boxes(v)[3] * _boxes(v)[4], far="orange"),
    Load("gear", "Boxes and gear", _gear, ships=BOATS, close=False, once=True, asks=("bed", "wide"), size=_gear_size, mass=lambda v: .12 * len(_rows(v)), far="orange"),
    Drive("shafts", "Propellers on shafts, with rudders", _shafts, weight=0, fields=(Field("ring", "Round the propeller", (Option("open", "Nothing"), Option("nozzle", "A nozzle")), True, "Drive"),), asks=("spots",), what="prop", close=False,
          count=lambda v: 2, rooms=lambda v: tuple((x - 2.6 * r, x + 3.5, y - 1.3 * r, y + 1.3 * r, z - (1.24 if v.ring == "nozzle" else .99) * r, _t + .3) for x, y, z, r, _t in v.spots), mass=lambda v: .3 * len(v.spots), ships=BOATS, high=lambda v: .01),
    Drive("outboards", "Outboard engines", _outboards, weight=0, fields=(_count(1, 4),), asks=("spots",), what="engine", close=False, count=lambda v: int(v.count), auto={"count": lambda f: 2 if f["length"] > 6 else 1},
          rooms=lambda v: tuple((x - .72, x + .1, y - .24, y + .24, z - 1.05, z + .85) for x, y, z, _k, _t in v.spots), mass=lambda v: .3 * len(v.spots), ships=(5, 16), high=lambda v: .3),
)
