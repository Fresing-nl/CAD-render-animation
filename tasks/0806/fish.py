"""Study 0806: a fish made by ourselves – a slim silver shoal fish (horse mackerel kind) of 0.30 m and a deeper brown one
(pouting kind). ``mesh(kind, phase, bend)``: the body wave runs from head to tail, one wave length = 0.95 of the body, the
tail's beat 0.2 body lengths from side to side. Pushed forward 0.65 body lengths per beat. x forward, y left, z up."""

import math

import numpy as np

KINDS = {"silver": dict(L=0.30, deep=0.100, wide=0.062, top=(0.045, 0.085, 0.075), side=(0.42, 0.47, 0.46), belly=(0.72, 0.73, 0.70), stripe=0.0),
         "brown": dict(L=0.26, deep=0.165, wide=0.075, top=(0.10, 0.062, 0.035), side=(0.30, 0.20, 0.125), belly=(0.62, 0.55, 0.46), stripe=1.0)}
S = np.array([0.0, 0.03, 0.09, 0.18, 0.30, 0.44, 0.58, 0.70, 0.80, 0.87, 0.91])
H = np.array([0.03, 0.22, 0.52, 0.82, 1.00, 0.97, 0.76, 0.50, 0.27, 0.15, 0.13])
WD = np.array([0.03, 0.26, 0.60, 0.90, 1.00, 0.90, 0.64, 0.38, 0.18, 0.09, 0.05])


def wave(s, L, phase, bend):
    amp = L * (0.02 - 0.05 * s + 0.13 * s * s)
    return amp * np.sin(2 * np.pi * (phase - s / 0.95)) + bend * L * (s - 0.3) ** 2 * np.sign(s - 0.3)


def mesh(kind, phase=0.0, bend=0.0, sides=10):
    k = KINDS[kind]
    L = k["L"]
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    P, F, C = [], [], []
    for i, s in enumerate(S):
        for t in a:
            z = L * k["deep"] * H[i] * math.sin(t) * (1.0 if math.sin(t) > 0 else 1.06)
            P.append((L * (0.42 - s), L * k["wide"] * WD[i] * math.cos(t), z, s))
            u = math.sin(t)
            c = np.array(k["top"]) if u > 0.45 else (np.array(k["side"]) if u > -0.6 else np.array(k["belly"]))
            if k["stripe"] and u > -0.5 and i in (3, 5, 7):
                c = c * 0.55
            C.append(c)
    n = len(S)
    for i in range(n - 1):
        for j in range(sides):
            F.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))

    def fin(pts, col):
        b = len(P)
        for s, z, y in pts:
            P.append((L * (0.42 - s), L * y, L * z, s))
            C.append(np.array(col))
        F.append(tuple(range(b, b + len(pts))))

    d, tail = k["deep"], np.array(k["side"]) * 0.55
    fin([(0.90, 0.012, 0), (1.0, 0.085 + 0.2 * d, 0), (0.955, 0.0, 0)], tail)
    fin([(0.90, -0.012, 0), (1.0, -0.085 - 0.2 * d, 0), (0.955, 0.0, 0)], tail)
    fin([(0.28, d * 0.96, 0), (0.36, d * 1.55, 0), (0.46, d * 1.08, 0)], tail)
    fin([(0.47, d * 0.86, 0), (0.52, d * 1.30, 0), (0.80, d * 0.33, 0)], tail)
    fin([(0.50, -d * 0.9, 0), (0.55, -d * 1.35, 0), (0.80, -d * 0.33, 0)], tail)
    for s in (1, -1):
        w = k["wide"] * s
        fin([(0.24, -0.2 * d, w * 0.95), (0.33, -0.25 * d, w * 2.1), (0.36, -0.55 * d, w * 1.5)], tail)
        b = len(P)
        for ds, dz in ((0.012, 0), (0, 0.013), (-0.012, 0), (0, -0.013)):
            P.append((L * (0.42 - 0.075 - ds), L * w * 0.60, L * (0.18 * d + dz), 0.075))
            C.append(np.array((0.01, 0.01, 0.01)))
        F.append((b, b + 1, b + 2, b + 3))
    P = np.array(P)
    y = wave(P[:, 3], L, phase, bend)
    return np.stack([P[:, 0], P[:, 1] + y, P[:, 2]], 1), F, np.array(C)
