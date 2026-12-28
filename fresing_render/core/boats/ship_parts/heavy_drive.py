"""Two shafts far apart under a stern that rises in a slope (task 0890b): each in a fin that grows out of the plates, a propeller, a rudder with its horn."""
import numpy as np

from .. import fit as F, hull as H, plain as PL, ship_kit as K

from ..model import Model
from ..ship_frame import Drive
from .drives import _count, _names, _t

E = np.array
RISE = .19                                                              # how steeply such a bottom rises, at least


def _fin(x, y, z, r, top):
    """The fin that carries a shaft: round at the shaft, sharp in front, its upper edge inside the hull."""
    l = (top - z + .35 * r) / RISE
    q = np.linspace(0, 1, 5 if K.light() else 11)
    wide = .30 * r * np.where(q < .55, 1, 1 - ((q - .55) / .45) ** 2) + .02
    lines = []
    for k, (up, w) in enumerate(((-.36, .10), (-.26, .72), (0, 1.0), (.30, .85), (1, .55))):
        X = x + .42 * r + q * l
        roof = top + .25 - q * l * RISE
        Z = z + up * r * (1 - .1 * q) if k < 4 else np.maximum(roof, z + .34 * r)
        lines.append(H.Line(tuple((float(a), float(b * w), float(c)) for a, b, c in zip(X, wide, np.broadcast_to(np.minimum(Z, np.maximum(roof, z + .34 * r)) if k < 4 else Z, X.shape))), 0, 3))
    V, T = H.loft(lines, y, 1.0, 6 if K.light() else 16)
    return [K.part("SHAFT FIN", "shell", V, T, 50)]


def _make(v):
    parts, moves = [], {}
    for n, (x, y, z, r, top) in zip(_names(v.spots), v.spots):
        got, mv = F.propeller((x, y, z), r, 4, "prop_" + n, hand=1 if y >= 0 else -1)
        parts += got
        moves.update(mv)
        parts += [PL.cyl("STERN TUBE", "shell", (x + .25 * r, y, z), (x + 1.0 * r, y, z), .26 * r, 9 if K.light() else 26, r2=.31 * r), *_fin(x, y, z, r, top)]
        if not K.light():
            parts.append(PL.cyl("ROPE GUARD", "bronze", (x + .20 * r, y, z), (x + .30 * r, y, z), .28 * r, 26))
        h = top - z + .95 * r
        at = x - 1.25 * r
        got, mv = F.rudder((at, y, top - .12 * r), h - .12 * r, 1.5 * r, .24 * r, "rudder_" + n, "shell")
        parts += [p for p in got if p.name != "RUDDER STOCK"]
        moves.update(mv)
        parts += [PL.rbox("RUDDER HORN", "shell", (1.0 * r, .34 * r, .5 * r + .4), (at - .06 * r, y, top - .11 * r + (.5 * r + .4) / 2), .1 * r, 1)]
        if not K.light():
            parts += [PL.rbox("ANODE", "anode", (.8, .06, .22), (at - .5 * r, y + s * .13 * r, z + q * r), .02, 1, "rudder_" + n) for s in (-1, 1) for q in (.25, .7)]
    return PL.trimmed(Model(parts, moves=moves))


def _rooms(v):
    return tuple(b for x, y, z, r, top in v.spots for b in ((x - 2.5 * r, x + 1.2 * r, y - 1.1 * r, y + 1.1 * r, z - 1.05 * r, top + .4 * r + .5), (x, x + .6 * r + (top - z + .35 * r) / RISE, y - .45 * r, y + .45 * r, z - .4 * r, top + .4)))


MODULE = Drive("finned", "Two shafts in fins, a rudder behind each", _make, normal=1.4, weight=0, fields=(_count(2, 2),), asks=("spots",), what="prop", count=lambda v: 2, rooms=_rooms, mass=_t, ships=(100, 400), high=lambda v: .01)
