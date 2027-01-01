"""The roof of a curtain side that opens (task 0893b; no Blender): cloth on bows that run in the side rails and gather at the front, the rear or at both ends; the same
roof lifted for loading; hoops with sides and roof in one that gather over a flat bed. Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import math

import numpy as np

from ..kit import FRONT, plate
from . import _fittings as H
from ._closed import FLOOR, sheet

FOLD = .085                              # metres a bow takes when the roof is gathered (its carriage and the cloth's fold)
PITCH = .62                              # … and how far the bows stand apart when it is shut


def bows(L, share, to, a=.10, pitch=PITCH) -> list:
    """Where the bows stand, metres behind the front wall, opened by ``share``: [(place, how full the cloth hangs behind it: 0 tight … 1 gathered), …]."""
    e = L - .17
    n = max(4, round((e - a) / pitch))
    shut = np.linspace(a, e, n + 1)
    if share <= 0:
        return [(float(d), 0.0) for d in shut]
    if to == "both":
        k = n // 2
        front, rear = a + FOLD * np.arange(k + 1), e - FOLD * np.arange(n - k)[::-1]
        packed = np.concatenate([front, rear])
    else:
        packed = a + FOLD * np.arange(n + 1) if to == "front" else e - FOLD * np.arange(n + 1)[::-1]
    way = shut + (packed - shut) * min(1.0, share)
    gaps = [*np.diff(way), 0.0]
    wide = (e - a) / n
    out = [(float(d), float(np.clip(1 - g / wide, 0, 1))) for d, g in zip(way, gaps)]
    if to == "both":                                                         # the two halves part in the middle: nothing between them
        out[n // 2] = (out[n // 2][0], -1.0)
    return out


def packed(L, to) -> float:
    """Metres the gathered roof takes."""
    return FOLD * max(4, round((L - .27) / PITCH))


def folds(b, name, line, places, high=.17, node="body", inner=True) -> None:
    """Cloth over bows: ``line`` = its section across, [(y, z, how far a fold rises there along (y, z)), …]; between two bows it sags a little when tight and stands up in a
    fold when they come together."""
    k = b.v.pick(6, 3, 2)
    S = np.array([(y, z) for y, z, *_ in line], float)
    out = np.array([(p, q) for *_yz, p, q in line], float)
    runs, run = [], []
    for (d, full), nxt in zip(places, [*places[1:], (None, None)]):
        run.append((d, 0.0))
        if nxt[0] is None or full < 0:
            runs.append(run)
            run = []
            continue
        for t in np.linspace(0, 1, k + 1)[1:-1] if k > 1 else ():
            rise = high * full ** 1.4 * math.sin(math.pi * t) if full > .12 else -.022 * math.sin(math.pi * t) * (1 - full / .12)
            run.append((d + (nxt[0] - d) * t, rise))
    for run in runs:
        if len(run) < 2:
            continue
        P = np.array([[(-d, *(S[j] + out[j] * r)) for j in range(len(S))] for d, r in run])
        P = P.reshape(-1, 3)
        b.put(sheet(name, "tarp", P, len(run), len(S), (0, 0, 1), node))
        if b.near and inner:
            In = P - np.tile(np.column_stack([np.zeros(len(S)), out * .004]), (len(run), 1))
            b.put(sheet(name, "tarp", In, len(run), len(S), (0, 0, -1), node))


def roof(b, share, to, up=0.0, node="body") -> None:
    """The cloth roof on its bows, open by ``share``; ``up`` = metres it is lifted."""
    w, t = b.w / 2 - .075, b.top + up
    P = bows(b.L, share, to)
    ys = np.linspace(-w, w, b.v.pick(13, 7, 3))
    line = [(y, t - .020 + .012 * (1 - (y / w) ** 2), 0.0, 1.0 - .45 * abs(y / w) ** 4) for y in ys]
    folds(b, "ROOF COVER", line, P, .15, node)
    if not b.near:
        return
    f = H.Face(b, node)
    for k, (d, _full) in enumerate(P):
        b.box("ROOF BOW", "alu", (d - .016, d + .016), (-w, w), (t - .066, t - .030), .004, node=node)
        f.box("ROOF CARRIAGE", "bar_cast" if b.v.close else "galv", (d - .034, d + .034), (w - .030, w - .014), (t - .106, t - .034), .003)
        if b.v.close:                                                        # a roller each side of the rail's web
            for s in (-1, 1):
                f.rod("ROOF ROLLER", "black", [(d + s * .021, w - .016, t - .092), (d + s * .021, w + .018, t - .092)], .012, 12)


def rails(b, up=0.0) -> None:
    """The rail the bows run in, on the cant rail's inner side."""
    w, t = b.w / 2 - .075, b.top + up
    b.run("ROOF RUNNER", "alu", [(w + .050, t - .124), (w + .050, t - .046), (w + .040, t - .046), (w + .040, t - .070), (w - .012, t - .070), (w - .012, t - .078), (w + .024, t - .078), (w + .024, t - .106), (w - .012, t - .106), (w - .012, t - .124)]
          if b.v.close else [(w + .050, t - .124), (w + .050, t - .046), (w + .040, t - .070), (w - .012, t - .070), (w - .012, t - .124)], .055, b.L - .108, both=True)
    for d in (.058, b.L - .111) if b.v.close else ():                        # end stops
        b.box("RUNNER STOP", "black", (d - .006, d + .006), (w - .010, w + .022), (t - .105, t - .079), 0, both=True, seg=0)


def struts(b, up, node="roof_up") -> None:
    """What lifts the roof: a hydraulic ram in each corner post, its bright rod out by ``up``; without a lift nothing shows."""
    if not b.near or up <= 0:
        return
    for d in (.115, b.L - .150):
        b.rod("LIFT RAM", "chrome", [(d, b.h - .135, b.top - .17), (d, b.h - .135, b.top + up - .068)], .020, 14, both=True)
        b.box("LIFT RAM", "black", (d - .032, d + .032), (b.h - .167, b.h - .103), (b.top - .24, b.top - .14), .006, both=True)


# --------------------------------------------------------------------------------------------- sides and roof in one
def hoop_line(b, low, r=.24, n=6) -> list:
    """Half a hoop's section from its foot to the middle: [(y, z, outwards y, outwards z), …]."""
    h, t = b.h - .012, b.top - .012
    a = np.linspace(0, math.pi / 2, n)
    out = [(h, z, 1.0, 0.0) for z in np.linspace(low, t - r, b.v.pick(5, 3, 2))]
    out += [(h - r + r * math.cos(q), t - r + r * math.sin(q), math.cos(q), math.sin(q)) for q in a[1:]]
    out += [(y, t + .018 * (1 - (y / (h - r)) ** 2), 0.0, 1.0) for y in np.linspace(h - r, 0, b.v.pick(5, 3, 2))[1:]]
    return out


def cover(b, share, to, low=FLOOR + .085) -> None:
    """The whole cover: hoops on carriages that run along the bed's edge, cloth over them down to the rail; the first and the last hoop have a stiff frame and latches."""
    half = hoop_line(b, FLOOR + .004, n=b.v.pick(7, 4, 3))
    line = [*half, *[(-y, z, -p, q) for y, z, p, q in half[-2::-1]]]
    e, a = b.L - .03, .168
    P = bows(e + .17, share, to, a)
    folds(b, "SLIDING COVER", line, P, -.13 if share > .12 else .0)          # (gathered it folds inwards: no wider than the truck)
    if not b.near:
        return
    f, k = H.Face(b), len(P)
    r = .24 - .02
    h, t = b.h - .020, b.top - .020
    arc = [(h - r + r * math.cos(q), t - r + r * math.sin(q)) for q in np.linspace(0, math.pi / 2, b.v.pick(6, 3, 2))]
    cut = lambda o, w: [(y - w if y > 0 else y + w, z) for y, z in o]                                     # noqa: E731
    outer = [(h, low + .02), *arc, *[(-y, z) for y, z in arc[::-1]], (-h, low + .02)]
    arc2 = [(y - .034 * math.cos(q), z - .034 * math.sin(q)) for (y, z), q in zip(arc, np.linspace(0, math.pi / 2, len(arc)))]
    inner = [(h - .034, low + .02), *arc2, *[(-y, z) for y, z in arc2[::-1]], (-h + .034, low + .02)]
    for j, (d, _full) in enumerate(P):
        end = j in (0, k - 1) or P[j][1] < 0 or j and P[j - 1][1] < 0
        w = .030 if end else .014
        b.put(plate("COVER HOOP", "alu", [*outer, *inner[::-1]], FRONT, -d - w, -d + w))
        f.box("COVER CARRIAGE", "galv", (d - .040, d + .040), (b.h - .040, b.h - .006), (low - .030, low + .030), .005)
        if b.v.close:
            for s in (-1, 1):
                f.rod("COVER ROLLER", "black", [(d + s * .024, b.h - .036, low - .022), (d + s * .024, b.h - .010, low - .022)], .016, 12)
        if end:                                                              # a latch in reach of the ground
            f.box("COVER LATCH", "black", (d - .020, d + .020), (b.h - .030, b.h + .010), (low + .10, low + .28), .006)
            if b.v.close:
                f.heads([(d, b.h + .010, low + q) for q in (.13, .25)], .006)
    f.along("COVER RAIL", "alu", [(b.h - .046, low - .046), (b.h - .002, low - .046), (b.h - .002, low - .030), (b.h - .046, low - .030)], .127, b.L - .03)


def end_wall(b, d, mat="tarp") -> None:
    """The cover's stiff end: a framed cloth wall across, at ``d``."""
    h, t, r = b.h - .06, b.top - .06, .20
    a = np.linspace(0, math.pi / 2, b.v.pick(6, 3, 2))
    o = [(h, FLOOR), *[(h - r + r * math.cos(q), t - r + r * math.sin(q)) for q in a]]
    o += [(-y, z) for y, z in o[::-1]]
    b.put(plate("COVER END", mat, o, FRONT, -d - .006, -d + .006, 0, "body"))
