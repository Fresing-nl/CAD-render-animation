"""What the inside of a bus is drawn with (task 0888e): upholstery as one smooth skin along a line, and letters of dots for a screen."""
from __future__ import annotations

import numpy as np

from ..bus_parts._kit import Bench, bar, flat, part, plate, rbox, revolve, rounded, tube             # noqa: F401
from ..kit import FRONT, SIDE, TOP, Part                              # noqa: F401


def pad(name, mat, line, half, thick, n, wing=0.0, end=.35, power=4.0, y=0.0, node="body") -> Part:
    """A cushion along ``line`` [(x, z)] = the middle of its thickness, from the front edge back and up. ``half`` = half its width and ``thick`` its thickness,
    one number or one per point; ``wing`` = how far its sides stand forward; ``end`` = how much of a thickness the round ends take."""
    P = np.asarray(line, float)
    k = len(P)
    w, t = np.broadcast_to(np.asarray(half, float), (k,)), np.broadcast_to(np.asarray(thick, float), (k,))
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    rows = [(P[0] - d[0] * t[0] * end, d[0], w[0] - t[0] * .45, t[0] * .45)] if end else []
    rows += [(P[i], d[i], w[i], t[i]) for i in range(k)]
    rows += [(P[-1] + d[-1] * t[-1] * end, d[-1], w[-1] - t[-1] * .45, t[-1] * .45)] if end else []
    a = 2 * np.pi * (np.arange(n) + .5) / n
    c, s = (np.sign(f) * np.abs(f) ** (2 / power) for f in (np.cos(a), np.sin(a)))
    V = []
    for p, q, ww, tt in rows:
        out = np.array([q[1], -q[0]])                                  # up on a seat, forward on a back
        h = s * tt / 2 + wing * np.abs(c) ** 4
        V.append(np.stack([p[0] + out[0] * h, y + c * ww, p[1] + out[1] * h], 1))
    m = len(rows)
    i = np.arange(n)
    j = (i + 1) % n
    T = [q for r in range(m - 1) for q in (np.stack([r * n + i, r * n + j, (r + 1) * n + j], 1), np.stack([r * n + i, (r + 1) * n + j, (r + 1) * n + i], 1))]
    fan = np.array([(0, q, q + 1) for q in range(1, n - 1)])
    T += [fan[:, ::-1], fan + (m - 1) * n]
    V, T = np.concatenate(V), np.concatenate(T)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if np.einsum("ij,ij->", V[T[:, 0]] - V.mean(0), f) < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, 50, node)


def platform(b, x0, x1, y1, z0, z1, y0=.305):
    """The step a row of seats stands on, from x0 back to x1: a top, a face to the aisle and one at each end; hollow, a wheel may stand under it."""
    ends = [[(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], [(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)]] if b.near else []
    b.add(*(flat("SEAT PLATFORM", "platform", c) for c in ([(x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1)], [(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)], *ends)))


def bend(points, n):
    """More points on a smooth line through ``points`` (``n`` between two; 1 = as they are)."""
    P = np.asarray(points, float)
    if n < 2:
        return P
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    out = [.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3) for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]) for s in np.linspace(0, 1, n, endpoint=False)]
    return np.array([*out, P[-1]])


FONT = {"K": "11121418141211", "1": "040C040404040E", "2": "0E11010204081F", "A": "0E11111F111111", "C": "0E11101010110E", "E": "1F10101E10101F", "H": "1111111F111111", "M": "111B1515111111", "N": "11191915131311", "O": "0E11111111110E", "P": "1E11111E101010", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404",
        "a": "00000E010F110F", "b": "10101E1111111E", "c": "00000E1110110E", "d": "01010F1111110F", "e": "00000E111F100E", "h": "1010161911111100", "i": "04000C0404040E", "k": "10101214181412", "l": "0C04040404040E", "n": "00001619111111", "o": "00000E1111110E",
        "p": "00001E111E1010", "r": "00001619101010", "s": "00000E100E011E", "t": "08081C08080906", "u": "0000111111130D", "v": "00001111110A04", "x": "0000110A040A11", " ": "00" * 7}


def text(name, mat, words, at, size, along=(0, 1, 0), up=(0, 0, 1)) -> Part:
    """Letters of dots, ``size`` high, their lower left corner at ``at``; ``along`` = the way one reads."""
    d, A, U, P = size / 7, np.asarray(along, float), np.asarray(up, float), np.asarray(at, float)
    V, T, x = [], [], 0
    for ch in words:
        g = FONT[ch]
        for r in range(7):
            bits, c = int(g[2 * r:2 * r + 2], 16), 0
            while c < 5:
                k = c
                while k < 5 and bits >> (4 - k) & 1:
                    k += 1
                if k > c:
                    n = len(V)
                    V += [P + A * d * (x + p) + U * d * q for p, q in ((c, 6 - r), (k, 6 - r), (k, 7 - r), (c, 7 - r))]
                    T += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
                c = max(k, c + 1)
        x += 6
    V = np.array(V)
    return Part(name, mat, V, np.array(T), np.tile(np.cross(A, U), (len(V), 1)))
