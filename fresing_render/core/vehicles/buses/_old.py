"""What the ends of both old buses share (task 0888d): panes in rubber, square lamps, a bumper that is a bar of its own, lamps in a row at the rear."""
from __future__ import annotations

import numpy as np

from ..bus_kit import dress, lamp_over, part, rbox, resample, revolve, tagged
from . import city_ends
from .city_ends import frame, lying, skirt_mat

RUBBER = [(-.014, -.022), (.006, -.022), (.013, -.014), (.014, .004), (.008, .018), (-.014, .018)]        # (out, across): the rubber round a pane


def form(*a, **kw):
    """The ends' form; its room reaches further back, for a front that goes back far at its corners."""
    f = city_ends.form(*a, **kw)
    f.rear -= .18
    return f


def ring(e, s, outline, look="front", name="SCREEN SEAL", mat="black", section=RUBBER, n=150):
    """Rubber (or a bright strip) all along an outline."""
    q = resample(np.pad(np.asarray(outline, float), ((0, 0), (0, 1))), n if e.close else n // 3 if e.near else 12, True)[:, :2]
    if e.near:
        s.strip(name, mat, q, section if e.close else section[1:-1:3] + section[-2:-1] if len(section) > 4 else section, look, closed=True)


def square(e, s, L, lamps, nm, kind, y, z, wide, high, mat="lens_glass", rim="chrome", fn="", out=.006, name="HEAD LAMP"):
    """A square lamp in a rim (the left one)."""
    P, N = s.line([(y, z)], "front")
    if rim and e.near:
        L.append(dress(s.S, name + " RIM", rim, P[0] + N[0] * (out - .004), N[0], (wide + .022, high + .022, .020), .008))
    q = tagged(dress(s.S, name, mat, P[0] + N[0] * (out + .004), N[0], (wide, high, .020), .006), nm, "face")
    L.append(q), lamps.append(lamp_over(nm, kind, [q], (1, 0, 0), function=fn))


def beam(e, s, L, lamps, nm, kind, y, z, wide, high, out=.030, deep=.018, mat="black", name="HEAD LAMP"):
    """A lamp as they were sealed then (the left one): a mirror dish in a rim, before it plain glass with upright flutes. ``high`` 0 = a round one."""
    P, N = s.line([(y, z)], "front")
    c, F = P[0], frame(N[0])                                           # axes: up, across, out
    a, b = (high or wide) / 2, wide / 2
    if not e.near:
        flat = rbox(name, "reflector", (2 * a, 2 * b, .010), (0, 0, out - .005), 0, 0)
        L.append(tagged(flat.moved(F, c), nm, "face")), lamps.append(lamp_over(nm, kind, L[-1:], (1, 0, 0)))
        return
    n, m = (32, 6) if e.close else (16, 3)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False) + (np.pi / n if high else 0)
    q = np.stack([np.cos(t), np.sin(t)], 1)
    if high:                                                           # a square with soft corners
        q /= np.maximum(np.abs(q) ** 7 @ np.ones(2), 1e-9)[:, None] ** (1 / 7)
    q *= [a, b]
    r = np.linspace(1, .14, m)
    V = [np.c_[q * k, np.full(n, out - .003 - deep * (1 - k * k))] for k in r]
    V = np.concatenate([np.c_[q, np.full(n, .0)], np.c_[q * [1 + .007 / a, 1 + .007 / b], np.full(n, .0)], np.c_[q * [1 + .007 / a, 1 + .007 / b], np.full(n, out - .003)], np.c_[q * [1 + .003 / a, 1 + .003 / b], np.full(n, out)], *V])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    band = lambda k, o: np.concatenate([np.stack([k * n + i, k * n + j, o * n + j], 1), np.stack([k * n + i, o * n + j, o * n + i], 1)])        # noqa: E731
    L.append(part(name + " RIM", mat, V @ F.T + c, np.concatenate([band(1, 2), band(2, 3), band(3, 4)]), 40))
    k = 3 + m
    L.append(tagged(part(name + " REFLECTOR", "reflector", V @ F.T + c, np.concatenate([*[band(4 + o, 5 + o) for o in range(m - 1)], np.stack([np.full(n - 2, k * n), k * n + i[1:-1], k * n + i[2:]], 1)]), 50), nm, "reflector"))
    x = out - .003 - deep
    L.append(tagged(revolve(name + " SOURCE", "white_lamp", [(0, x + .010), (.10 * wide, x + .009), (.12 * wide, x)], 12, "z", 50).moved(F, c), nm, "source"))
    # the glass: flutes across it (a wave 6 mm wide, 0.6 mm high), bent out a little
    g = 40 if e.close else 8
    yy = np.linspace(-1, 1, g + 1)
    k = np.sqrt(np.maximum(1 - yy ** 2, 0)) if not high else (1 - np.abs(yy) ** 7) ** (1 / 7)
    h = out + .004 * (1 - yy ** 2) + (.0007 * (-1.0) ** np.arange(g + 1) if e.close else 0) - .002
    V = np.concatenate([np.c_[sign * k * a, yy * b, h - .004 * (sign != 0)] for sign in (-1, 0, 1)])
    i = np.arange(g)
    T = np.concatenate([np.concatenate([np.stack([o + i, o + g + 1 + i, o + g + 2 + i], 1), np.stack([o + i, o + g + 2 + i, o + 1 + i], 1)]) for o in (0, g + 1)])
    W = V @ F.T
    if np.einsum("ij,ij->i", np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]), np.tile(N[0], (len(T), 1))).sum() < 0:
        T = T[:, ::-1]
    L.append(tagged(part(name + " LENS", "clear", W + c, T, 60), nm, "lens"))
    lamps.append(lamp_over(nm, kind, [L[-1]], (1, 0, 0)))


def round_one(e, s, L, lamps, nm, kind, y, z, r, mat, fn="", name="REAR LAMP"):
    P, N = s.line([(y, z)], "front")
    q = tagged(revolve(name, mat, [(0, .012), (.6 * r, .011), (.92 * r, .006), (r, 0)], 28 if e.close else 14, "x").moved(lying(N[0]), P[0] + N[0] * .002), nm, "face")
    L.append(q), lamps.append(lamp_over(nm, kind, [q], (1, 0, 0), function=fn))


def flush(y, half):
    """Metres from the middle, kept to 3 mm outside the side: the bar runs round the corner and ends flush."""
    m, a = half + .003, half - .10
    k = m - a
    return np.where(y <= a, y, a + k * np.tanh(np.maximum(y - a, 0) / k))


def bumper(e, s, v, z, high, out=.075, half=45.6, c=(-1.15, 0.0), dark="black"):
    """A bar of steel round the end, a rubber strip along it when the bus has strips."""
    h, r = high / 2, .022
    m = skirt_mat(v, dark)
    s.girdle("BUMPER", m, z, c, half, [(-.030, -h), (out - r, -h), (out, -h + r), (out, h - r), (out - r, h), (-.030, h)] if e.near else [(-.02, -h), (out, -h), (out, h), (-.02, h)])
    b = s.out.pop()
    s.out.append(part("BUMPER", m, np.stack([b.V[:, 0], np.sign(b.V[:, 1]) * flush(np.abs(b.V[:, 1]), v.half), b.V[:, 2]], 1), b.T, 34))
    if v.bumper == "strips" and e.near:
        s.girdle("BUMPER STRIP", "black", z, c, half - .5, [(out - .004, -.026), (out + .012, -.022), (out + .014, 0), (out + .012, .022), (out - .004, .026)])


def slats(e, s, name, mat, y0, y1, zs, section=((-.004, -.011), (.010, -.009), (.013, 0), (.010, .009), (-.004, .011))):
    """Thin bars across the face."""
    for z in zs if e.near else list(zs)[::3]:
        s.strip(name, mat, [(y, z) for y in np.linspace(y0, y1, 13)], list(section), "front")
