"""Funnels (task 0890a): a casing with its pipes, the company's mark on both sides."""
import numpy as np

from .. import fit as F, ship_kit as K
from ..model import Model
from ..ship_frame import Funnel, Number
from ...vehicles.kit import part

G = "House"


def _casing(x0, x1, w, z0, z1, lean):
    """A casing with round ends that leans aft a little."""
    n = 5 if K.light() else 12
    r = w / 2
    a = np.linspace(-np.pi / 2, np.pi / 2, n)
    P = np.concatenate([np.stack([x1 - r + r * np.cos(a), r * np.sin(a)], 1), np.stack([x0 + r * .5 - r * .5 * np.cos(a), -r * np.sin(a)], 1)])
    rows = [(z0, 0, 1), (z0 + .72 * (z1 - z0), -.72 * lean, 1), (z0 + .73 * (z1 - z0), -.73 * lean, 1.03), (z0 + .90 * (z1 - z0), -.9 * lean, 1.03), (z0 + .91 * (z1 - z0), -.91 * lean, 1), (z1, -lean, 1)]
    return P, rows


def _one(y, v):
    l, w, h = v.long, v.wide, v.high
    lean = .10 * l
    P, rows = _casing(-l / 2 + lean, l / 2 - .1, w, 0, h, lean)
    c, k = len(P), len(rows)
    mid = P.mean(0)
    V = np.concatenate([np.column_stack([(P - mid) * s + mid + [dx, 0], np.full(c, z)]) for z, dx, s in rows])
    i = np.arange(c)
    j = (i + 1) % c
    out = []
    for q in range(k - 1):
        T = np.concatenate([np.stack([q * c + i, q * c + j, q * c + c + j], 1), np.stack([q * c + i, q * c + c + j, q * c + c + i], 1)])
        out.append((T, "band" if q == 2 else "funnel"))
    import manifold3d as m3
    cap = np.asarray(m3.triangulate([P]), int)
    out += [(cap[:, ::-1], "funnel"), (cap + (k - 1) * c, "black")]
    parts = []
    for mat in ("funnel", "band", "black"):
        T = np.concatenate([t for t, m in out if m == mat])
        u, inv = np.unique(T, return_inverse=True)
        parts.append(part("FUNNEL", mat, V[u], inv.reshape(-1, 3), 35))
    n = 2 if l < 4 else 4
    for q in range(n):
        x, dy, r = (-.28 + .56 * (q // 2) / max(1, n // 2 - 1)) * l * .8 - lean * .5, (.2 if q % 2 else -.2) * w, .11 * w
        parts.append(F.cyl("EXHAUST", "black", (x, dy, h - .3), (x - .15 * r, dy, h + .13 * h), r, K.light() and 7 or 18))
    if not K.light():
        parts += F.louvre((-l / 2 + lean - .06, 0, h * .35), w * .6, h * .3, 180, 7)
    return F.turned(parts, t=(0, y, 0))


def _make(v):
    y = v.apart / 2
    many = [] if K.light() else [("hoop", {}, [(-.3 * v.long, -y - v.wide / 2, 3 * k, -np.pi / 2) for k in range(int(v.high * .7 / 3))])]
    parts = _one(0, v) if not y else _one(y, v) + _one(-y, v)
    if v.legs > 0:
        parts.append(K.slab("CASING", "house", -v.long / 2, v.long / 2, -y - v.wide / 2 - .3, y + v.wide / 2 + .3, 0, v.legs, .06))
        parts = [parts[-1], *F.turned(parts[:-1], t=(0, 0, v.legs))]
        many = K.moved_many(many, (0, 0, v.legs))
    return Model(parts, logo=[((0, s * (y + v.wide / 2 + .02), v.legs + v.high * .5), (0, s, 0), .5 * v.long, .35 * v.high) for s in (1, -1)], many=many)


def _size(v):
    return v.long, v.apart + v.wide + (.6 if v.legs else 0), v.legs + v.high * 1.14


def _legs(f):
    """The casing under it: so that the funnel ends a little over the house."""
    return max(0.0, min(30.0, f["up"] - .55 * AUTO["high"](f)))


AUTO = {"long": lambda f: float(np.clip(.033 * f["length"], 2.2, 12)), "wide": lambda f: float(np.clip(.13 * f["beam"], 1.4, 7)), "high": lambda f: float(np.clip(.04 * f["length"], 3, 13)), "legs": _legs}
F_ = (Number("long", "Length", 1.5, 16, .1, "m", True, G), Number("wide", "Breadth", 1, 10, .1, "m", True, G), Number("high", "Height", 2, 18, .1, "m", True, G), Number("legs", "Casing under it, height", 0, 30, .1, "m", True, G))
BASE = dict(size=_size, mass=lambda v: .06 * v.long * (v.wide + v.apart) * (v.high + v.legs), far="funnel")
MODULES = (
    Funnel("single", "One funnel", _make, fields=(*F_, Number("apart", "Apart", 0, 0, 1, "m", True, G)), auto=AUTO, ships=(30, 500), **BASE),
    Funnel("pair", "Two funnels side by side", _make, weight=.5, fields=(*F_, Number("apart", "Apart", 3, 40, .1, "m", True, G)), auto={**AUTO, "long": lambda f: float(np.clip(.022 * f["length"], 2, 7)), "wide": lambda f: float(np.clip(.08 * f["beam"], 1.2, 4)),
           "apart": lambda f: .55 * f["beam"]}, ships=(40, 500), **BASE),
)
