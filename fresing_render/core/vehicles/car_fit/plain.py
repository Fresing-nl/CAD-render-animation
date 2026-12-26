"""Signs, roof bars, a roof box, a tow ball (task 0836e3). x = 0 the front axle, z = 0 the road; the tow ball: x = 0 the car's rear end."""
from __future__ import annotations

import numpy as np

from ..car_frame import BEHIND, HITCH, Thing
from ..chassis._kit import Bench
from ..kit import bar, rbox, revolve, rounded, tube
from ..parts import tagged
from ...lamps import Lamp

# letters drawn as strokes: ((x, z), (x, z)) in a field of 1 x 1; a taxi's sign says "TAXI" everywhere, a driving school's "L"
STROKES = {"T": (((0, 1), (1, 1)), ((.5, 1), (.5, 0))), "A": (((0, 0), (.5, 1)), ((.5, 1), (1, 0)), ((.2, .36), (.8, .36))), "X": (((0, 0), (1, 1)), ((0, 1), (1, 0))),
           "I": (((.5, 0), (.5, 1)),), "L": (((.1, 1), (.1, 0)), ((.1, 0), (.9, 0)))}


def _at(v, x):
    """The roof's height at x, in the middle."""
    R = np.asarray(v.roof_line, float)
    return float(np.interp(-x, -R[:, 0], R[:, 1]))


def _letters(b, text, x, face, z, high, wide, mat):
    """The text on a face that looks to +x (``face`` 1) or -x (-1)."""
    step = wide / len(text)
    for k, c in enumerate(text):
        w = step * .62 if c != "I" else step * .2
        y0 = -wide / 2 + (k + .5) * step
        for (p, q), (r, s) in STROKES[c]:
            P = np.array([[x, face * (y0 + (a - .5) * w), z + (e - .5) * high] for a, e in ((p, q), (r, s))])
            d = P[1] - P[0]
            long, n = float(np.linalg.norm(d)), high * .085
            u = d / long
            side = np.cross([1.0, 0, 0], u)
            o = [P[0] - u * n * .8 + side * n, P[1] + u * n * .8 + side * n, P[1] + u * n * .8 - side * n, P[0] - u * n * .8 - side * n]
            b.add(_flat("SIGN LETTER", mat, o, face))


def _flat(name, mat, o, face):
    from ..kit import part
    V = np.asarray(o, float) + [face * .0012, 0, 0]
    T = np.array([[0, 1, 2], [0, 2, 3]])
    n = np.cross(V[1] - V[0], V[2] - V[0])[0]
    return part(name, mat, V, T if n * face > 0 else T[:, ::-1], 30)


def _sign(v, text, wide, high, mat, ink, lit):
    b = Bench(v)
    x = v.roof_line[0][0] - .42
    z = _at(v, x)
    b.block("SIGN FOOT", "black", (.13, wide * .82, .035), (x, 0, z + .012), .012, 2)
    mid = z + .034 + high / 2
    shell = rbox("ROOF SIGN", mat, (.125, wide, high), (x, 0, mid), .022, 3 if v.close else 2, taper=lambda V: V * np.stack([1 - .38 * (V[:, 2] / high + .5), np.ones(len(V)), np.ones(len(V))], 1))
    b.add(tagged(shell, "sign", "face") if lit else shell)
    if v.near:
        for face in (1, -1):
            o = .0625 * (1 - .38 * .5) + .0015
            lean = .125 * .38 / 2 / high
            k = len(b.out)
            _letters(b, text, 0.0, face, 0.0, high * .56, wide * .80, ink)
            for p in b.out[k:]:                                          # onto the leaning face
                p.V = p.V + np.stack([face * (o - lean * p.V[:, 2]), np.zeros(len(p.V)), np.full(len(p.V), mid)], 1) - [0, 0, 0]
                p.V[:, 0] += x
    if lit:
        b.lamps.append(Lamp("sign", "cab", (x, 0.0, mid), (0.0, 0.0, 1.0), wide, .12, function="pos", round=False, power=.2))
    return b.done()


def taxi(v):
    return _sign(v, "TAXI", .46, .135, "white_lamp", "black", True)


def school(v):
    return _sign(v, "L", .30, .185, "mark_blue", "plate_white", False)


def _places(v):
    """The two bars: [(x, half, z)]."""
    E = np.asarray(v.roof_edge, float)
    a, b = E[0][0] - .30, max(E[0][0] - 1.12, E[-1][0] + .22)
    return [(x, float(E[0][1]), float(np.interp(-x, -E[:, 0], E[:, 2]))) for x in (a, b)]


UP = .105                                                              # a bar's upper side above its feet


def _level(v):
    return max(z for _x, _y, z in _places(v)) + UP


def bars(v):
    b, top = Bench(v), _level(v)
    wing = rounded([(-.040, -.004), (-.020, -.014), (.024, -.013), (.040, -.004), (.028, .008), (-.010, .011)], .006, 2 if v.near else 1)
    for x, y, z in _places(v):
        b.add(bar("ROOF BAR", "alu", [(x, s * (y + .035), top - .011) for s in (-1, -.5, 0, .5, 1)] if v.near else [(x, -y - .035, top - .011), (x, y + .035, top - .011)], [(-p, q) for p, q in wing], np.array([1.0, 0, 0])))
        high = top - z - .010
        foot = rbox("ROOF BAR FOOT", "black", (.085, .050, high), (x, y - .010, z + high / 2 - .004), .014, 2, taper=lambda V, h=high: V + np.stack([V[:, 0] * -.35 * (V[:, 2] / h + .5), V[:, 1] * 0, V[:, 2] * 0], 1))
        b.pair([foot, rbox("ROOF BAR END", "rubber", (.082, .010, .030), (x, y + .038, top - .012), .008, 1)] if v.near else [foot])
    b.boxes = [((.08, 2 * y + .08, .10), (x, 0, z + .05)) for x, y, z in _places(v)]
    return b.done()


def box(v):
    """Bars with a long box on them."""
    m = bars(v)
    b, top = Bench(v), _level(v)
    b.out, b.lamps = list(m.parts), []
    (xa, _y, _z), (xb, _q, _r) = _places(v)
    L, w, h = 1.90, .74, .36
    x0 = max(xa + .46, (xa + xb) / 2 + L / 2 - .10)
    xs = np.linspace(0, 1, 17 if v.near else 7)
    from ..kit import part
    # rings along the box: a pointed nose, a cut-off rear
    n = 28 if v.near else 12
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .45, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .55], 1)
    P = []
    for t in xs:
        k = min(1.0, .42 + 1.9 * t ** .75) * min(1.0, .86 + 1.6 * (1 - t))
        up = min(1.0, .30 + 1.75 * t ** .70) * min(1.0, .72 + 2.2 * (1 - t))
        P.append(np.stack([np.full(n, x0 - t * L), ring[:, 0] * w / 2 * k, top + .012 + (np.where(ring[:, 1] > 0, ring[:, 1] * (h * up - .11), ring[:, 1] * .10) + .10)], 1))
    V = np.concatenate([*P, P[0].mean(0)[None], P[-1].mean(0)[None]])
    m_ = len(xs)
    T = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + j) for i in range(m_ - 1) for j in range(n)] + [((i + 1) * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n) for i in range(m_ - 1) for j in range(n)]
    T += [(m_ * n, (j + 1) % n, j) for j in range(n)] + [(m_ * n + 1, (m_ - 1) * n + j, (m_ - 1) * n + (j + 1) % n) for j in range(n)]
    T = np.array(T)
    vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum()
    b.add(part("ROOF BOX", "gloss", V, T if vol > 0 else T[:, ::-1], 40))
    if v.near:
        seam = [tuple(np.array([x0 - t * L, (w / 2 * min(1.0, .42 + 1.9 * t ** .75) * min(1.0, .86 + 1.6 * (1 - t)) + .002), top + .112])) for t in xs]
        b.pair([tube("ROOF BOX SEAM", "rubber", seam, .005, 5), rbox("ROOF BOX LOCK", "chrome", (.045, .008, .030), (x0 - L * .55, w / 2 + .003, top + .085), .004, 1)])
    b.boxes = [((L, w, h), (x0 - L / 2, 0, top + h / 2))]
    return b.done()


def ball(v):
    b, n = Bench(v), 20 if v.near else 8
    x = -BEHIND + .025
    b.rail("TOW NECK", "castiron", [(.22, 0, .235), (.06, 0, .235), (x - .004, 0, .262), (x, 0, HITCH - .035)], .018, 12)
    b.add(revolve("TOW BALL", "chrome", [(0, HITCH + .025), (.013, HITCH + .021), (.0225, HITCH + .010), (.025, HITCH), (.022, HITCH - .012), (.014, HITCH - .022), (.0135, HITCH - .05)], n, "z").moved(t=(x, 0, 0)))
    if v.near:
        b.block("TOW SOCKET", "black", (.03, .075, .06), (.10, .10, .262), .012, 2)
    return b.done()


MODULES = (
    Thing("taxi", "Taxi", taxi, where="sign", high=.17, asks=("roof_line",), mass=.002, close=True),
    Thing("school", "Driving school", school, where="sign", high=.22, asks=("roof_line",), mass=.002),
    Thing("bars", "Roof bars", bars, where="roof", high=.12, weight=2, asks=("roof_edge",), mass=.006),
    Thing("box", "Roof box", box, where="roof", high=.46, weight=1, asks=("roof_edge",), mass=.06),
    Thing("ball", "Tow ball", ball, where="rear", gives=("ball",), mass=.02, close=False),
)
