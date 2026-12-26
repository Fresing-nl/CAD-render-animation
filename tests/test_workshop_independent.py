"""Independent tests of the workshop core (task 0618), written by a tester who did not write the code.

They test what ``tasks/0618/WORKSHOP-API.md`` (the hand-over note) and the brief promise – not what the code happens to
do. The tests named ``test_finding_…`` are faults found against the note: each fails until the fault is fixed (its
comment says what is wrong; "UNSURE" = it may be a misreading of the note). Fixed random seeds throughout.

    ~/venv/bin/python -m pytest tests/test_workshop_independent.py -q
"""
from __future__ import annotations

import copy
import json
import math
import random
import re
import signal
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from fresing_render.core import workshop as W, workshop_trace as T

DETAILS = ("simple", "full")
FIXTURE = Path(__file__).parent / "data" / "workshop" / "plan_lines.json"


# ----------------------------------------------------------------------------------------------------------------------
# a time box (a hang must fail one test, not the whole file)
# ----------------------------------------------------------------------------------------------------------------------

class _TooLong(BaseException):
    pass


class time_box:
    def __init__(self, seconds: float):
        self.seconds = seconds

    def __enter__(self):
        self.on = hasattr(signal, "setitimer")
        if self.on:
            def ring(_sig, _frame):
                raise _TooLong()
            self.old = signal.signal(signal.SIGALRM, ring)
            signal.setitimer(signal.ITIMER_REAL, self.seconds)
        return self

    def __exit__(self, *exc):
        if self.on:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, self.old)
        return False


# ----------------------------------------------------------------------------------------------------------------------
# workshops to test on
# ----------------------------------------------------------------------------------------------------------------------

def mk(nodes, walls, **room):
    """A workshop from corners {id: (x, y)} and walls [(a, b[, thickness[, bulge]])]; every room gets ``room``."""
    ws = W.Workshop(name="t")
    for k, p in nodes.items():
        ws.nodes[k] = (float(p[0]), float(p[1]))
    for wl in walls:
        a, b = wl[0], wl[1]
        ws.walls.append(W.Wall(f"w{a}{b}", a, b, wl[2] if len(wl) > 2 else 0.3, wl[3] if len(wl) > 3 else 0.0))
    ws.sync_rooms()
    for r in ws.rooms:
        for k, v in room.items():
            setattr(r, k, v)
    return ws


def poly_ws(pts, t=0.3, **room):
    names = [chr(65 + i) if i < 26 else f"P{i}" for i in range(len(pts))]
    return mk(dict(zip(names, pts)), [(names[i], names[(i + 1) % len(pts)], t) for i in range(len(pts))], **room)


L_SHAPE = [(0, 0), (12, 0), (12, 5), (6, 5), (6, 10), (0, 10)]
T_SHAPE = [(0, 0), (4, 0), (4, 6), (9, 6), (9, 10), (-5, 10), (-5, 6), (0, 6)]
U_SHAPE = [(0, 0), (14, 0), (14, 10), (10, 10), (10, 4), (4, 4), (4, 10), (0, 10)]


def rect(**room):
    """10 x 8 m, eaves 4.0, flat roof, walls 0.2 thick, no doors: corners A B C D, walls wAB wBC wCD wDA, room r1."""
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    for k, v in room.items():
        setattr(ws.rooms[0], k, v)
    return ws


def grid_ws(nx, ny, sx=6.0, sy=5.0, t=0.2, eaves=None, **room):
    nodes = {f"g{i}_{j}": (i * sx, j * sy) for i in range(nx + 1) for j in range(ny + 1)}
    walls = []
    for i in range(nx + 1):
        for j in range(ny + 1):
            if i < nx:
                walls.append((f"g{i}_{j}", f"g{i + 1}_{j}", t))
            if j < ny:
                walls.append((f"g{i}_{j}", f"g{i}_{j + 1}", t))
    ws = mk(nodes, walls, **room)
    if eaves:
        for k, r in enumerate(ws.rooms):
            r.eaves = eaves[k % len(eaves)]
    return ws


def island_ws(roof_out="flat", roof_in="flat", office=((5, 4), (10, 4), (10, 8), (5, 8)), size=(20, 12)):
    """A hall (eaves 8) with an office (eaves 3, walls 0.15) standing free inside it."""
    nodes = {"A": (0, 0), "B": (size[0], 0), "C": size, "D": (0, size[1])}
    nodes.update(zip("IJKL", office))
    ws = mk(nodes, [("A", "B"), ("B", "C"), ("C", "D"), ("D", "A"),
                    ("I", "J", 0.15), ("J", "K", 0.15), ("K", "L", 0.15), ("L", "I", 0.15)])
    for r in ws.rooms:
        if "I" in r.nodes:
            r.id, r.eaves, r.roof, r.name = "office", 3.0, roof_in, "Office"
        else:
            r.id, r.eaves, r.roof, r.name = "hall", 8.0, roof_out, "Hall"
    return ws


def dangling_ws():
    """12 x 8 m with a wall M-N that ends in the middle of the room."""
    nodes = {"A": (0, 0), "B": (12, 0), "C": (12, 8), "D": (0, 8), "M": (6, 0), "N": (6, 4)}
    return mk(nodes, [("A", "M"), ("M", "B"), ("B", "C"), ("C", "D"), ("D", "A"), ("M", "N", 0.2)], eaves=4.0)


def two_rooms(roof_a, roof_b, eaves_a, eaves_b, **b):
    """Room "a" (10 x 8) and room "b" (12 x 8) side by side, the wall B-E (0.2 thick) between them."""
    nodes = {"A": (0, 0), "B": (10, 0), "C": (22, 0), "D": (22, 8), "E": (10, 8), "F": (0, 8)}
    ws = mk(nodes, [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("E", "F"), ("F", "A"), ("B", "E", 0.2)])
    for r in ws.rooms:
        if "A" in r.nodes:
            r.id, r.name, r.roof, r.eaves = "a", "Room a", roof_a, float(eaves_a)
        else:
            r.id, r.name, r.roof, r.eaves = "b", "Room b", roof_b, float(eaves_b)
            for k, v in b.items():
                setattr(r, k, v)
    return ws


def two_heights(roof_a="pitched", roof_b="flat", ea=9.0, eb=6.0):
    ws = W.example()
    ws.room("hall").roof, ws.room("hall").eaves = roof_a, float(ea)
    ws.room("shop").roof, ws.room("shop").eaves = roof_b, float(eb)
    return ws


def curved_ws(bulge=0.4, **room):
    """10 x 8 m whose wall A-B is an arc; + bulges away from the room."""
    nodes = {"A": (0, 0), "B": (10, 0), "C": (10, 8), "D": (0, 8)}
    return mk(nodes, [("A", "B", 0.3, bulge), ("B", "C"), ("C", "D"), ("D", "A")], **room)


def round_ws(**room):
    ws = W.Workshop()
    ws.nodes.update(A=(0.0, 0.0), B=(10.0, 0.0))
    ws.walls += [W.Wall("w1", "A", "B", 0.3, 1.0), W.Wall("w2", "B", "A", 0.3, 1.0)]
    ws.sync_rooms()
    for r in ws.rooms:
        for k, v in room.items():
            setattr(r, k, v)
    return ws


def spokes(n, t=0.2, **room):
    """n rooms round one corner O: an outline of n corners P0 … and a wall from O to each (n walls meet at O)."""
    nodes, walls = {"O": (0.3, -0.2)}, []
    for i in range(n):
        a = 2 * math.pi * i / n + 0.2
        nodes[f"P{i}"] = (9.0 * math.cos(a), 7.2 * math.sin(a))
    for i in range(n):
        walls += [(f"P{i}", f"P{(i + 1) % n}", 0.3), ("O", f"P{i}", t)]
    return mk(nodes, walls, **room)


def nested_ws():
    """A hall (pitched, 9.0) with an office in it (5.0) that has a store in it (2.5), and a second office (3.0)."""
    nodes = {"A": (0, 0), "B": (30, 0), "C": (30, 20), "D": (0, 20), "I": (5, 4), "J": (17, 4), "K": (17, 14),
             "L": (5, 14), "M": (8, 6), "N": (12, 6), "P": (12, 10), "Q": (8, 10), "R": (22, 5), "S": (27, 5),
             "T": (27, 9), "U": (22, 9)}
    ws = mk(nodes, [("A", "B"), ("B", "C"), ("C", "D"), ("D", "A"),
                    ("I", "J", 0.15), ("J", "K", 0.15), ("K", "L", 0.15), ("L", "I", 0.15),
                    ("M", "N", 0.1), ("N", "P", 0.1), ("P", "Q", 0.1), ("Q", "M", 0.1),
                    ("R", "S", 0.15), ("S", "T", 0.15), ("T", "U", 0.15), ("U", "R", 0.15)])
    for r in ws.rooms:
        r.eaves = 9.0 if "A" in r.nodes else 5.0 if "I" in r.nodes else 2.5 if "M" in r.nodes else 3.0
        r.roof = "pitched" if "A" in r.nodes else "flat"
    return ws


def skew_t_ws(**room):
    """14 x 9 m with a wall across it that meets the two long walls at a slant."""
    nodes = {"A": (0, 0), "M": (7, 0), "B": (14, 0), "C": (14, 9), "N": (3, 9), "D": (0, 9)}
    return mk(nodes, [("A", "M"), ("M", "B"), ("B", "C"), ("C", "N"), ("N", "D"), ("D", "A"), ("M", "N", 0.2)], **room)


def rand_convex(rng, n, R=10.0):
    out = []
    for a in sorted(rng.uniform(0, 2 * math.pi) for _ in range(n)):
        if not out or a - out[-1] > 0.35:
            out.append(a)
    if len(out) > 2 and out[0] + 2 * math.pi - out[-1] < 0.35:
        out.pop()
    return [(R * math.cos(a) * rng.uniform(0.9, 1.0) + 3, R * math.sin(a) * rng.uniform(0.9, 1.0) - 2) for a in out]


def rand_star(rng, n, R=12.0):
    return [(R * rng.uniform(0.45, 1.0) * math.cos(2 * math.pi * i / n),
             R * rng.uniform(0.45, 1.0) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def add_all_openings(ws):
    """An opening of every kind in turn, where a straight wall has the room; open 0 … 1 and flip in turn."""
    kinds = list(W.OPENINGS)
    heights = W.wall_heights(ws)
    k = 0
    for w in list(ws.walls):
        if abs(w.bulge) > 0:
            continue
        L = ws.length(w.id)
        spec = W.OPENINGS[kinds[k % len(kinds)]]
        wd = min(spec.width, L - 1.6)
        ht = min(spec.height, heights[w.id] - spec.sill - 0.3)
        if wd < 0.5 or ht < 0.5:
            continue
        ws.add_opening(w.id, L / 2, kinds[k % len(kinds)], width=wd, height=ht, open=(k % 5) / 4.0, flip=bool(k % 2))
        k += 1
    return ws


def _zoo():
    rng = random.Random(1)
    out = {"example": W.example(), "shed": W.rectangle(3, 4, 2.4), "hall": W.rectangle(120, 40, 12)}
    for roof in W.ROOFS:
        for ridge in ("long", "short", 30.0):
            ws = W.rectangle(14, 9, 5.0, roof if roof != "open" else "flat", 12.0)
            r = ws.rooms[0]
            r.roof, r.ridge, r.roof_lights, r.columns, r.lamps = roof, ridge, 2, "grid", "line"
            out[f"rect {roof} {ridge}"] = ws
    out["L pitched"] = add_all_openings(poly_ws(L_SHAPE, eaves=5.0, roof="pitched", pitch=15, roof_lights=1,
                                                columns="walls", lamps="highbay"))
    out["L flat"] = add_all_openings(poly_ws(L_SHAPE, eaves=4.0, roof="flat", columns="grid", lamps="line"))
    out["T mono"] = add_all_openings(poly_ws(T_SHAPE, eaves=6.0, roof="mono", pitch=10, roof_lights=3, columns="grid",
                                             lamps="highbay"))
    out["U pitched short"] = add_all_openings(poly_ws(U_SHAPE, eaves=7.0, roof="pitched", pitch=30, ridge="short",
                                                      roof_lights=2, columns="walls", lamps="line"))
    out["U open"] = poly_ws(U_SHAPE, eaves=3.0, roof="open")
    out["skew"] = add_all_openings(poly_ws([(0, 0), (11, 1.5), (13, 9), (-2, 7)], eaves=4.5, roof="pitched", pitch=20,
                                           roof_lights=1, columns="walls", lamps="line"))
    out["sharp tri"] = poly_ws([(0, 0), (20, 0), (19, 2.5)], eaves=3.5, roof="pitched", pitch=10)
    out["sharp tri flat"] = poly_ws([(0, 0), (20, 0), (10, 1.6)], eaves=3.5, roof="flat")
    out["tri mono"] = poly_ws([(0, 0), (9, 0), (3, 7)], eaves=3.5, roof="mono", pitch=14)
    out["grid 2x2"] = add_all_openings(grid_ws(2, 2, eaves=[3.0, 4.5, 6.0, 8.0]))          # four walls at a corner
    g = grid_ws(3, 2, eaves=[3.0, 6.0, 4.0])
    for i, r in enumerate(g.rooms):
        r.roof, r.pitch, r.ridge = W.ROOFS[i % 4], 9.0, ("long", "short", 45.0)[i % 3]
        r.lamps, r.columns = ("highbay", "line", "none")[i % 3], ("grid", "walls", "none")[i % 3]
    out["grid 3x2 mixed"] = add_all_openings(g)
    out["grid 4x3"] = grid_ws(4, 3, eaves=[4.0, 6.0], roof="pitched", pitch=8)
    for ro in ("flat", "pitched", "mono", "open"):
        for ri in ("flat", "pitched"):
            out[f"island {ro}/{ri}"] = add_all_openings(island_ws(ro, ri))
    out["dangling"] = add_all_openings(dangling_ws())
    for ra, rb, ea, eb in (("pitched", "flat", 9, 6), ("flat", "pitched", 6, 9), ("mono", "mono", 7, 4),
                           ("pitched", "pitched", 6, 6), ("flat", "flat", 5, 5), ("open", "flat", 5, 4),
                           ("flat", "open", 5, 6), ("pitched", "open", 5, 3)):
        out[f"two {ra}/{rb} {ea}/{eb}"] = two_heights(ra, rb, ea, eb)
    for b in (0.1, 0.4, 1.0, -0.2, 1.8):
        for roof in ("flat", "pitched", "mono"):
            out[f"curved {b} {roof}"] = curved_ws(b, eaves=4.0, roof=roof, pitch=10, lamps="line", columns="grid")
    out["round flat"] = round_ws(eaves=4.0, roof="flat")
    out["round pitched"] = round_ws(eaves=4.0, roof="pitched", pitch=12)
    ws = W.rectangle(12, 8, 6.0, "flat", doors=False)                                       # openings above each other
    ws.add_opening("wAB", 4.0, "door")
    ws.add_opening("wAB", 4.0, "window", width=1.6, height=1.0, sill=2.6)
    ws.add_opening("wAB", 8.0, "roller", width=3.0, height=3.0)
    ws.add_opening("wAB", 7.0, "window", width=4.0, height=1.0, sill=3.5)
    ws.add_opening("wBC", 4.0, "window", width=2.0, height=1.0, sill=1.0)
    ws.add_opening("wBC", 4.5, "window", width=1.0, height=1.0, sill=2.0)
    out["stacked"] = ws
    for i in range(8):
        pts = rand_convex(rng, rng.randint(3, 9))
        if len(pts) >= 3:
            out[f"convex {i}"] = add_all_openings(poly_ws(
                pts, rng.choice([0.12, 0.2, 0.3, 0.5]), eaves=rng.choice([2.5, 4.0, 7.0, 12.0]),
                roof=rng.choice(W.ROOFS), pitch=rng.uniform(3, 30),
                ridge=rng.choice(["long", "short", rng.uniform(0, 180)]), roof_lights=rng.randint(0, 3),
                columns=rng.choice(W.COLUMN_LAYOUTS), lamps=rng.choice(W.LAMP_KINDS)))
    for i in range(8):
        out[f"star {i}"] = add_all_openings(poly_ws(
            rand_star(rng, rng.randint(5, 11)), rng.choice([0.12, 0.2, 0.3]), eaves=rng.choice([2.5, 4.0, 7.0]),
            roof=rng.choice(W.ROOFS), pitch=rng.uniform(3, 30),
            ridge=rng.choice(["long", "short", rng.uniform(0, 180)]), roof_lights=rng.randint(0, 3),
            columns=rng.choice(W.COLUMN_LAYOUTS), lamps=rng.choice(W.LAMP_KINDS)))
    ws = W.example()                                                                        # single columns
    ws.columns += [W.Column("c1", 8.0, 6.0, "HEA 200", None, 0.0), W.Column("c2", 33.0, 11.0, "", 3.0, 30.0),
                   W.Column("c3", 50.0, 5.0, "HEA 300", None, 0.0)]
    out["single columns"] = ws
    out["spokes 3"] = add_all_openings(spokes(3, eaves=4.0, roof="flat"))                # three walls at a corner
    out["spokes 4 mono"] = spokes(4, eaves=4.0, roof="mono", pitch=7.0)
    out["spokes 7"] = spokes(7, eaves=5.0, roof="flat", lamps="line", columns="grid")    # seven walls at a corner
    out["nested"] = add_all_openings(nested_ws())
    out["skew T"] = add_all_openings(skew_t_ws(eaves=4.0, roof="pitched", pitch=15.0))
    return out


@lru_cache(maxsize=None)
def zoo() -> dict:
    """About 85 workshops; never change one of them – take ``fresh(name)``."""
    return _zoo()


def fresh(name: str) -> W.Workshop:
    return copy.deepcopy(zoo()[name])


@lru_cache(maxsize=None)
def built(name: str, detail: str) -> dict:
    return W.parts(zoo()[name], detail)


# ----------------------------------------------------------------------------------------------------------------------
# geometry helpers (NumPy, whole parts at a time)
# ----------------------------------------------------------------------------------------------------------------------

def _groups(part):
    """The part's faces by corner count: (face indices, points (F, n, 3), uvs (F, n, 2))."""
    V = np.asarray(part.V, float).reshape(-1, 3)
    U = np.asarray(part.UV, float).reshape(-1, 2)
    N = np.asarray(part.N, int)
    start = np.concatenate([[0], np.cumsum(N)[:-1]]) if len(N) else np.zeros(0, int)
    for n in np.unique(N):
        idx = np.nonzero(N == n)[0]
        rows = start[idx][:, None] + np.arange(n)[None, :]
        yield idx, V[rows], U[rows]


def face_table(part):
    """Per face: unit normal (counter-clockwise rule), area, middle of its corners."""
    F = len(part.N)
    nrm, area, cen = np.zeros((F, 3)), np.zeros(F), np.zeros((F, 3))
    for idx, P, _U in _groups(part):
        c = P.mean(axis=1)
        Q = P - c[:, None, :]
        nv = np.cross(Q, np.roll(Q, -1, axis=1)).sum(axis=1) / 2
        a = np.linalg.norm(nv, axis=1)
        nrm[idx], area[idx], cen[idx] = nv / np.maximum(a, 1e-300)[:, None], a, c
    return nrm, area, cen


def bad_faces(part) -> list:
    """What is wrong with a part's faces against the note: [(face, words)]."""
    if not (len(part.N) == len(part.K) == len(part.M)) or sum(part.N) != len(part.V) or len(part.UV) != len(part.V):
        return [(-1, "the lists do not fit each other")]
    out = [(i, f"kind {k!r} is not in KIND_IDS") for i, k in enumerate(part.K) if k not in W.KIND_IDS]
    out += [(i, f"material choice {m!r} is not text") for i, m in enumerate(part.M) if not isinstance(m, str)]
    if any(n < 3 for n in part.N):
        return out + [(i, "fewer than 3 corners") for i, n in enumerate(part.N) if n < 3]
    for idx, P, U in _groups(part):
        n = P.shape[1]
        if not (np.isfinite(P).all() and np.isfinite(U).all()):
            out += [(int(i), "not a number") for i in idx]
            continue
        Q = P - P.mean(axis=1, keepdims=True)
        nv = np.cross(Q, np.roll(Q, -1, axis=1)).sum(axis=1)
        area = np.linalg.norm(nv, axis=1) / 2
        nrm = nv / np.maximum(np.linalg.norm(nv, axis=1), 1e-300)[:, None]
        scale = np.maximum(1.0, np.abs(Q).max(axis=(1, 2)))
        off = np.abs((Q * nrm[:, None, :]).sum(axis=2)).max(axis=1)
        e = np.roll(P, -1, axis=1) - P
        shortest = np.linalg.norm(e, axis=2).min(axis=1)
        turn = (np.cross(np.roll(e, 1, axis=1), e) * nrm[:, None, :]).sum(axis=2).min(axis=1)
        fan = np.ones(len(idx))
        if n > 3:
            f = np.cross(P[:, 1:-1, :] - P[:, :1, :], P[:, 2:, :] - P[:, :1, :])
            fan = (f * nrm[:, None, :]).sum(axis=2).min(axis=1)
        d3 = np.linalg.norm(P[:, :, None, :] - P[:, None, :, :], axis=3)
        d2 = np.linalg.norm(U[:, :, None, :] - U[:, None, :, :], axis=3)
        uv = (np.abs(d3 - d2) / np.maximum(1.0, d3)).max(axis=(1, 2))
        for j, i in enumerate(idx):
            if area[j] < 1e-9:
                out.append((int(i), f"no area ({area[j]:.3g})"))
                continue
            if off[j] > 1e-6 * scale[j]:
                out.append((int(i), f"not flat ({off[j]:.3g} m)"))
            if shortest[j] < 1e-7:
                out.append((int(i), "two corners at one place"))
            if turn[j] < -1e-7 * scale[j] or fan[j] < -1e-7 * scale[j]:
                out.append((int(i), "not convex"))
            if uv[j] > 1e-6:
                out.append((int(i), f"UVs are not metres (off by {uv[j]:.3g})"))
    return out


def hits(part, o, d) -> list:
    """The faces the segment o → o + d goes through: [(t, kind, unit normal)], nearest first."""
    o, d, out = np.asarray(o, float), np.asarray(d, float), []
    for idx, P, _U in _groups(part):
        Q = P - P.mean(axis=1, keepdims=True)
        nv = np.cross(Q, np.roll(Q, -1, axis=1)).sum(axis=1)
        n = nv / np.maximum(np.linalg.norm(nv, axis=1), 1e-300)[:, None]
        den = n @ d
        ok = np.abs(den) > 1e-12
        t = np.where(ok, ((P[:, 0, :] - o) * n).sum(axis=1) / np.where(ok, den, 1.0), -1.0)
        x = o + t[:, None] * d
        e = np.roll(P, -1, axis=1) - P
        inside = ((np.cross(e, x[:, None, :] - P) * n[:, None, :]).sum(axis=2) >= -1e-9).all(axis=1)
        for k in np.nonzero(ok & (t >= 0) & (t <= 1) & inside)[0]:
            out.append((float(t[k]), part.K[idx[k]], n[k]))
    return sorted(out, key=lambda h: h[0])


def joined(parts: dict, prefixes=("wall ",)) -> W.Part:
    out = W.Part("joined")
    for name, p in parts.items():
        if name.startswith(prefixes):
            out.add(p)
    return out


def point_in(poly, x, y) -> bool:
    c, n = False, len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def poly_dist(poly, x, y) -> float:
    best = 1e30
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 < 1e-18 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
        best = min(best, math.hypot(x - ax - dx * t, y - ay - dy * t))
    return best


def room_at(infos, x, y):
    """The (smallest) room this floor point lies in, or None."""
    best = None
    for ri in infos:
        if point_in(ri.outline, x, y) and (best is None or ri.area < best.area):
            best = ri
    return best


def side_of(infos, parts, q):
    """"in" = the point is in a roofed room, under its roof; "out" = outdoors or above the roof; None = not judged
    (a yard, or inside the roof's own thickness)."""
    ri = room_at(infos, q[0], q[1])
    if ri is None:
        return "out"
    roof = parts.get(f"roof {ri.room.id}")
    if ri.room.roof == "open" or roof is None:
        return None
    up = sum(1 for h in hits(roof, q, (0.0, 0.0, 500.0)) if abs(h[2][2]) > 0.05)
    down = sum(1 for h in hits(roof, q, (0.0, 0.0, -500.0)) if abs(h[2][2]) > 0.05)
    if up >= 2 and down == 0:
        return "in"
    if up == 0:
        return "out"
    return None


INSIDE_KINDS = {"wall_in", "dado", "reveal"}
OUTSIDE_KINDS = {"wall_out", "plinth", "reveal"}


def seen_wrong(ws, detail="full", heights=None, rooms=None, count=None) -> list:
    """Looks along level lines from points inside every roofed room and from outdoors: the first wall face a line
    meets must be an inside kind where it stands in a roofed room under its roof, an outside kind outdoors or above
    a roof (the note's table of kinds). Gives [(room, from, hit point, kind, expected)]."""
    parts = W.parts(ws, detail)
    infos = W.layout(ws)
    walls = joined(parts)
    bad = []
    dirs = [(math.cos(a), math.sin(a)) for a in np.radians([3, 47, 91, 139, 184, 226, 271, 317])]

    def look(tag, p, d, reach):
        h = hits(walls, p, (d[0] * reach, d[1] * reach, 0.0))
        if not h:
            return
        t, kind, n = h[0]
        if abs(n[2]) > 0.5 or kind == "wall_top":
            return
        hit = np.asarray(p) + np.asarray((d[0], d[1], 0.0)) * reach * t
        want = side_of(infos, parts, hit + n * 0.03)
        if count is not None and want is not None:
            count.append(kind)
        if want == "in" and kind not in INSIDE_KINDS or want == "out" and kind not in OUTSIDE_KINDS:
            bad.append((tag, tuple(np.round(p, 2)), tuple(np.round(hit, 2)), kind, want))

    xs = [q[0] for ri in infos for q in ri.outline] + [p[0] for p in ws.nodes.values()]
    ys = [q[1] for ri in infos for q in ri.outline] + [p[1] for p in ws.nodes.values()]
    reach = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) + 10.0
    top = max(W.wall_heights(ws).values())
    for ri in infos:
        if ri.room.roof == "open" or (rooms is not None and ri.room.id not in rooms):
            continue
        rng = random.Random(7)
        ox = [q[0] for q in ri.outline]
        oy = [q[1] for q in ri.outline]
        pts = []
        for _ in range(400):
            x, y = rng.uniform(min(ox), max(ox)), rng.uniform(min(oy), max(oy))
            if room_at(infos, x, y) is ri and min(poly_dist(r.outline, x, y) for r in infos) > 0.6:
                pts.append((x, y))
                if len(pts) == 3:
                    break
        zs = heights or [0.07, 1.13, ri.room.eaves - 0.21, ri.room.eaves + 0.37, ri.room.eaves + 1.03, top - 0.11]
        for x, y in pts:
            for z in zs:
                if z > 0:
                    for d in dirs:
                        look(ri.room.id, (x, y, z), d, reach)
    if rooms is None:
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        for d in dirs:
            for z in (0.07, 1.13, top - 0.11):
                for off in (-0.31, 0.0, 0.43):
                    p = (cx - d[0] * reach + off * -d[1] * 3, cy - d[1] * reach + off * d[0] * 3, z)
                    look("outdoors", p, d, 2 * reach)
    return bad


def area_by(part, pick) -> float:
    nrm, area, cen = face_table(part)
    return float(sum(area[i] for i in range(len(part.N)) if pick(part.K[i], nrm[i], cen[i])))


def differing(a: dict, b: dict) -> set:
    """The names of the parts that are not the same in two builds (a part in only one of them counts)."""
    out = set(a) ^ set(b)
    for n in set(a) & set(b):
        p, q = a[n], b[n]
        if p.V != q.V or p.UV != q.UV or p.N != q.N or p.K != q.K or p.M != q.M:
            out.add(n)
    return out


def sentences(ws) -> dict:
    out = {}
    for p in W.check(ws):
        out.setdefault(p.code, []).append(p.sentence())
    return out


# ----------------------------------------------------------------------------------------------------------------------
# 1. every face of every part
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("detail", DETAILS)
def test_every_face_is_flat_convex_with_metre_uvs(detail):
    bad, faces = [], 0
    for name in zoo():
        for pname, part in built(name, detail).items():
            faces += len(part.N)
            assert part.name == pname
            bad += [(name, pname, i, part.K[i] if i >= 0 else "", words) for i, words in bad_faces(part)]
    assert faces > (5000 if detail == "simple" else 40000)
    assert not bad, f"{len(bad)} bad faces, the first: {bad[:8]}"


@pytest.mark.parametrize("detail", DETAILS)
def test_part_names_are_the_parts_and_simple_is_the_shell(detail):
    shell = {"wall_out", "wall_in", "wall_top", "reveal", "roof_out", "roof_in", "roof_edge", "roof_light", "floor",
             "slab"}
    for name, ws in zoo().items():
        parts = built(name, detail)
        assert list(parts) == W.part_names(ws, detail), name
        for pname, part in parts.items():
            assert part.kinds() <= set(W.KIND_IDS)
            assert part.tris() == sum(n - 2 for n in part.N)
            if detail == "simple":
                glazed = {"glass"} if any(r.roof == "monitor" for r in ws.rooms) else set()      # task 0820a
                assert part.kinds() <= shell | glazed, (name, pname, part.kinds() - shell)
                assert pname.split(" ")[0] in ("wall", "node", "floor", "roof", "apron"), (name, pname)   # 0630a
        for r in ws.rooms:
            assert (f"roof {r.id}" in parts) == (r.roof != "open"), (name, r.id)
            assert f"floor {r.id}" in parts, (name, r.id)
        for w in ws.walls:
            assert f"wall {w.id}" in parts, (name, w.id)
        if any(p.stops for p in W.check(ws)):
            continue                                                     # (an opening that does not fit is left out)
        for o in ws.openings:
            assert (f"opening {o.id} frame" in parts) == (detail == "full"), (name, o.id)
            assert (f"opening {o.id} leaf" in parts) == (detail == "full" and o.kind != "window"), (name, o.id)


def test_arrays_fit_the_lists():
    for name in list(zoo())[::3]:
        for pname, p in built(name, "full").items():
            a = p.arrays()
            assert a["co"].dtype == np.float32 and a["co"].shape == (len(p.V), 3), (name, pname)
            assert a["uv"].dtype == np.float32 and a["uv"].shape == (len(p.V), 2)
            assert a["loop_total"].dtype == np.int32 and a["loop_start"].dtype == np.int32
            assert a["loop_total"].tolist() == list(p.N)
            assert a["loop_start"].tolist() == [sum(p.N[:i]) for i in range(len(p.N))]
            assert [W.KIND_IDS[i] for i in a["kind"]] == list(p.K)
            assert [tuple(a["slots"][i]) for i in a["slot"]] == list(zip(p.K, p.M))
            assert len(set(map(tuple, a["slots"]))) == len(a["slots"])
            assert np.isfinite(a["co"]).all() and np.isfinite(a["uv"]).all()
            assert np.allclose(a["co"], np.asarray(p.V, float), atol=2e-5, rtol=1e-6)
            lo, hi = p.bounds()
            assert np.allclose(lo, np.asarray(p.V, float).min(axis=0)) and np.allclose(hi, np.asarray(p.V).max(axis=0))
    empty = W.Part("x").arrays()
    assert empty["co"].shape == (0, 3) and empty["uv"].shape == (0, 2) and len(empty["loop_total"]) == 0


def test_normals_point_outwards():
    for name, ws in zoo().items():
        parts = built(name, "full")
        total = np.zeros(3)
        twice_volume = 0.0
        for pname, part in parts.items():
            nrm, area, cen = face_table(part)
            K = np.asarray(part.K)
            assert (nrm[K == "floor"][:, 2] > 0.999).all(), (name, pname, "a floor looks down")
            assert (nrm[K == "roof_out"][:, 2] > 1e-3).all(), (name, pname, "roof_out looks down")
            assert (nrm[K == "roof_in"][:, 2] < -1e-3).all(), (name, pname, "roof_in looks up")
            assert (nrm[K == "wall_top"][:, 2] > -1e-6).all(), (name, pname, "wall_top looks down")
            big = (K == "wall_top") & (area > 0.01)                      # (the ends of a gable's top are small steps)
            assert (nrm[big][:, 2] > 1e-3).all(), (name, pname, "a wall_top that is no top")
            vec = (nrm * area[:, None]).sum(axis=0)
            vol = float(((cen * nrm).sum(axis=1) * area).sum()) / 3
            kind = pname.split(" ")[0]
            if kind in ("wall", "node"):
                total += vec
                twice_volume += float(((cen[:, :2] * nrm[:, :2]).sum(axis=1) * area).sum())
            elif kind == "lamps" or (kind == "roof" and not ws.room(pname[5:]).roof_lights):
                assert np.abs(vec).max() < 1e-6 * max(1.0, area.sum()), (name, pname, "not closed", vec)
                assert vol > 0, (name, pname, "inside out")
            elif kind == "floor":
                assert np.abs(vec[:2]).max() < 1e-6 * max(1.0, area.sum()), (name, pname, "open sideways", vec)
        # all the walls and corner fillings together are closed sideways and the right way round
        assert np.abs(total[:2]).max() < 1e-6 * 1000, (name, "walls open sideways", total)
        assert twice_volume > 0, (name, "walls inside out")


def test_wall_faces_look_away_from_their_wall():
    checked = 0
    for name, ws in zoo().items():
        parts = built(name, "full")
        for w in ws.walls:
            if abs(w.bulge) > 0:
                continue
            (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
            L = math.hypot(bx - ax, by - ay)
            px, py = -(by - ay) / L, (bx - ax) / L
            part = parts[f"wall {w.id}"]
            nrm, area, cen = face_table(part)
            for i in range(len(part.N)):
                side = nrm[i][0] * px + nrm[i][1] * py
                off = (cen[i][0] - ax) * px + (cen[i][1] - ay) * py
                if abs(side) > 0.999 and abs(abs(off) - w.thickness / 2) < 1e-6:
                    checked += 1
                    assert side * off > 0, (name, w.id, i, part.K[i], "a wall face looks into its own wall")
    assert checked > 3000


# ----------------------------------------------------------------------------------------------------------------------
# 2. does the geometry make sense
# ----------------------------------------------------------------------------------------------------------------------

def test_wall_heights():
    ws = W.example()
    par = W.sizes(6.0).parapet
    assert par > 0
    h = W.wall_heights(ws)
    assert h == pytest.approx({"wAB": 9.0, "wEF": 9.0, "wFA": 9.0, "wBE": 9.0,           # the higher room's eaves
                               "wBC": 6.0 + par, "wCD": 6.0 + par, "wDE": 6.0 + par})    # + the flat roof's parapet
    ws.room("shop").parapet = 0.0
    assert W.wall_heights(ws)["wCD"] == pytest.approx(6.0)
    ws.room("shop").parapet = 1.1
    assert W.wall_heights(ws)["wCD"] == pytest.approx(7.1)
    assert W.wall_heights(ws)["wBE"] == pytest.approx(9.0)
    ws.wall("wCD").height = 7.7
    assert W.wall_heights(ws)["wCD"] == pytest.approx(7.7)
    assert W.parts(ws)["wall wCD"].bounds()[1][2] == pytest.approx(7.7 + 0.0, abs=0.05)   # a coping may lie on it
    ws = two_rooms("flat", "flat", 3.0, 7.0, parapet=0.0)
    ws.room("a").parapet = 0.0
    assert W.wall_heights(ws)["wBE"] == pytest.approx(7.0)
    assert W.parts(ws, "simple")["wall wBE"].bounds()[1][2] == pytest.approx(7.0)
    assert W.parts(ws, "simple")["wall wAB"].bounds()[1][2] == pytest.approx(3.0)
    free = mk({"A": (0, 0), "B": (5, 0)}, [("A", "B", 0.2)])
    assert W.wall_heights(free) == {"wAB": pytest.approx(2.5)}
    assert W.parts(free, "simple")["wall wAB"].bounds()[1][2] == pytest.approx(2.5)


def test_areas_of_a_flat_rectangle_by_hand():
    # 10 x 8 m between the walls' centre lines, walls 0.2, eaves 4.0, parapet 0.3 -> walls 4.3 high
    ws = rect()
    t, par = 0.2, W.sizes(4.0).parapet
    assert ws.wall("wAB").thickness == t and W.wall_heights(ws)["wAB"] == pytest.approx(4.0 + par)
    ws.add_opening("wAB", 3.0, "roller", width=3.0, height=3.0)
    ws.add_opening("wBC", 4.0, "window", width=2.0, height=1.2, sill=1.0)
    holes = 3.0 * 3.0 + 2.0 * 1.2
    for detail in DETAILS:
        parts = W.parts(ws, detail)
        walls = joined(parts)

        def outward(k, n, c):
            return abs(n[2]) < 1e-6 and k in ("wall_out", "plinth") and n[0] * (c[0] - 5) + n[1] * (c[1] - 4) > 0

        def inward(k, n, c):
            return abs(n[2]) < 1e-6 and k in ("wall_in", "dado")
        # the outside, from the walls' foot up (how far they go below the floor is the code's own choice)
        z0 = min(v[2] for v in walls.V)
        assert -0.25 <= z0 <= 0.0
        assert area_by(walls, outward) == pytest.approx(2 * (10.2 + 8.2) * (4.0 + par - z0) - holes, abs=1e-6), detail
        # the lining goes up to the top of the roof slab (decision after round 1: no strip of wall_out under the roof)
        slab = W.sizes(4.0).roof
        assert area_by(walls, inward) == pytest.approx(2 * (9.8 + 7.8) * (4.0 + slab) - holes, abs=1e-6), detail
        # … and what a person in the room sees of it is the room's clear height
        seen = [(c[2], a) for (k, c, a) in zip(walls.K, face_table(walls)[2], face_table(walls)[1])
                if k in ("wall_in", "dado")]
        assert max(z for z, a in seen) < 4.0 + slab
        assert area_by(walls, lambda k, n, c: k == "reveal") == pytest.approx(
            t * (2 * 3.0 + 3.0) + t * (2 * 1.2 + 2 * 2.0), abs=1e-6), detail
        floor = parts["floor r1"]
        assert area_by(floor, lambda k, n, c: k == "floor") == pytest.approx(9.8 * 7.8, abs=1e-6) or \
            area_by(floor, lambda k, n, c: k == "floor") == pytest.approx(10.2 * 8.2, abs=1e-6)
        lo, hi = floor.bounds()
        assert hi[2] == pytest.approx(0.0, abs=1e-9) and lo[2] == pytest.approx(-0.2)
        roof = parts["roof r1"]
        assert area_by(roof, lambda k, n, c: k == "roof_in") == pytest.approx(9.8 * 7.8, abs=1e-6), detail
        assert area_by(roof, lambda k, n, c: k == "roof_out") == pytest.approx(9.8 * 7.8, abs=1e-6), detail
        assert roof.bounds()[0][2] == pytest.approx(4.0)                    # the underside at the eaves


def test_a_pitched_roof_by_hand():
    # 10 x 8 m, ridge along the long side, 20 degrees: each slope's underside is 3.9 / cos(20) wide, 9.8 long
    ws = rect(roof="pitched", pitch=20.0, overhang=0.0)
    parts = W.parts(ws, "simple")
    under = area_by(parts["roof r1"], lambda k, n, c: k == "roof_in")       # over the room, at most over its walls too
    assert 9.8 * 7.8 - 1e-6 <= under * math.cos(math.radians(20.0)) <= 10.2 * 8.2 + 1e-6
    nrm, area, cen = face_table(parts["roof r1"])
    for i, k in enumerate(parts["roof r1"].K):
        if k in ("roof_in", "roof_out"):
            assert math.degrees(math.acos(abs(nrm[i][2]))) == pytest.approx(20.0, abs=1e-6)
    # the ridge is over the middle, about 4 m * tan(20) above the eaves; the two slopes are alike
    def under_at(y):
        return min(500 * t for t, k, n in hits(parts["roof r1"], (5.0, y, 0.0), (0, 0, 500.0)) if k == "roof_in")
    assert under_at(3.999) == pytest.approx(4.0 + 4.0 * math.tan(math.radians(20.0)), abs=0.06)
    assert under_at(1.3) == pytest.approx(under_at(6.7)) and under_at(2.9) == pytest.approx(under_at(5.1))
    assert under_at(2.3) - under_at(1.3) == pytest.approx(math.tan(math.radians(20.0)))
    assert W.wall_heights(ws) == pytest.approx({w.id: 4.0 for w in ws.walls})        # (without the gable)
    tops = {w.id: parts[f"wall {w.id}"].bounds()[1][2] for w in ws.walls}
    assert tops["wAB"] == pytest.approx(4.0, abs=0.05) and tops["wCD"] == pytest.approx(4.0, abs=0.05)
    assert tops["wBC"] == pytest.approx(under_at(3.999), abs=0.01) and tops["wDA"] == pytest.approx(tops["wBC"])
    # a mono-pitch roof rises all the way across
    ws = rect(roof="mono", pitch=10.0, overhang=0.0)
    r = W.parts(ws, "simple")["roof r1"]
    zs = [500 * t for y in (0.3, 7.7) for t, k, n in hits(r, (5.0, y, 0.0), (0, 0, 500.0)) if k == "roof_in"]
    assert max(zs) - min(zs) == pytest.approx(7.4 * math.tan(math.radians(10.0)), abs=2e-3)
    assert min(zs) >= 4.0 - 1e-6


def test_ridge_setting_turns_the_roof():
    def slope_dirs(ws):
        part = W.parts(ws, "simple")["roof r1"]
        nrm, area, cen = face_table(part)
        return [nrm[i] for i, k in enumerate(part.K) if k == "roof_out"]
    ws = W.rectangle(14, 9, 5.0, "pitched", 12.0, doors=False)
    assert all(abs(n[0]) < 1e-9 and abs(n[1]) > 0.1 for n in slope_dirs(ws))              # ridge along x, the long side
    ws.rooms[0].ridge = "short"
    assert all(abs(n[1]) < 1e-9 and abs(n[0]) > 0.1 for n in slope_dirs(ws))
    ws.rooms[0].ridge = 90.0                                                              # degrees from +x
    assert all(abs(n[1]) < 1e-9 and abs(n[0]) > 0.1 for n in slope_dirs(ws))
    ws.rooms[0].ridge = 30.0
    u = (math.cos(math.radians(30)), math.sin(math.radians(30)))
    assert all(abs(n[0] * u[0] + n[1] * u[1]) < 1e-9 for n in slope_dirs(ws))
    assert W.layout(ws)[0].ridge == pytest.approx(u) or W.layout(ws)[0].ridge == pytest.approx((-u[0], -u[1]))


HOLE_CASES = ["example", "stacked", "L flat", "skew", "grid 2x2", "island flat/flat", "convex 2", "star 1"]


@pytest.mark.parametrize("name", HOLE_CASES)
def test_holes_are_holes_and_walls_are_whole(name):
    ws = zoo()[name]
    checked = 0
    for detail in DETAILS:
        parts = built(name, detail)
        heights = W.wall_heights(ws)
        for w in ws.walls:
            if abs(w.bulge) > 0:
                continue
            (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
            L = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / L, (by - ay) / L
            px, py = -uy, ux
            part = parts[f"wall {w.id}"]
            mine = [o for o in ws.openings if o.wall == w.id]

            def through(s, z):
                o = (ax + ux * s - px * 2.0, ay + uy * s - py * 2.0, z)
                return hits(part, o, (px * 4.0, py * 4.0, 0.0))
            for o in mine:
                for fs in (0.07, 0.5, 0.93):
                    for fz in (0.07, 0.5, 0.93):
                        s, z = o.at - o.width / 2 + o.width * fs, o.sill + o.height * fz
                        assert not through(s, z), (name, detail, o.id, "a wall face covers the opening")
                        checked += 1
                if any(q is not o and abs(q.at - o.at) <= (q.width + o.width) / 2 + 1e-6
                       and q.sill <= o.sill + o.height + 1e-6 and o.sill <= q.sill + q.height + 1e-6 for q in mine):
                    continue                                             # two holes that touch are one hole
                # the hole is closed all round by reveals: looking along the wall and up / down from its middle
                e, ds, dz = 0.137 * w.thickness, 0.0731 * o.width, -0.0387 * o.height   # (off the middle: no edge)
                mid = (ax + ux * (o.at + ds) + px * e, ay + uy * (o.at + ds) + py * e, o.sill + o.height / 2 + dz)
                for d, reach in (((ux, uy, 0), o.width / 2 - ds), ((-ux, -uy, 0), o.width / 2 + ds),
                                 ((0, 0, 1), o.height / 2 - dz)):
                    h = hits(part, mid, tuple(c * (reach + 0.01) for c in d))
                    assert [k for t, k, n in h] == ["reveal"], (name, detail, o.id, d, h)
                    assert h[0][0] * (reach + 0.01) == pytest.approx(reach, abs=1e-6)
                    assert float(np.dot(h[0][2], d)) < -0.999, (name, o.id, "a reveal does not look into its hole")
                if o.sill > 1e-6:
                    h = hits(part, mid, (0, 0, -(o.height / 2 + dz + 0.01)))
                    assert [k for t, k, n in h] == ["reveal"], (name, detail, o.id, "no sill", h)
            # beside the openings the wall is whole: one face on each side, the middle of the wall's length
            rng = random.Random(3)
            for _ in range(12):
                s, z = rng.uniform(0.8, L - 0.8), rng.uniform(0.35, heights[w.id] - 0.35)
                if any(abs(s - o.at) < o.width / 2 + 0.05 and o.sill - 0.05 < z < o.sill + o.height + 0.05
                       for o in mine):
                    continue
                if min(math.hypot(ax + ux * s - x, ay + uy * s - y) for k, (x, y) in ws.nodes.items()) < 1.2:
                    continue                                                # near a corner other walls come in
                h = through(s, z)
                assert len(h) == 2, (name, detail, w.id, s, z, h)
                assert float(np.dot(h[0][2], (px, py, 0))) < -0.999 < 0.999 < float(np.dot(h[1][2], (px, py, 0)))
                assert (h[1][0] - h[0][0]) * 4.0 == pytest.approx(w.thickness, abs=1e-6)
                checked += 1
    assert checked > 20


COVER_CASES = ["example", "shed", "hall", "L pitched", "T mono", "U pitched short", "U open", "grid 3x2 mixed",
               "island flat/flat", "island pitched/pitched", "island open/flat", "rect mono 30.0", "rect pitched short",
               "rect flat long", "skew", "curved 0.4 pitched", "star 3", "convex 5", "two flat/open 5/6"]


@pytest.mark.parametrize("name", COVER_CASES)
def test_floors_and_roofs_cover_their_room(name):
    ws = zoo()[name]
    infos = W.layout(ws)
    parts = built(name, "simple")
    rng = random.Random(5)
    n = 0
    for ri in infos:
        xs, ys = [q[0] for q in ri.outline], [q[1] for q in ri.outline]
        mine = 0
        for _ in range(400):
            x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
            if not point_in(ri.outline, x, y) or min(poly_dist(r.outline, x, y) for r in infos) < 0.75 or mine >= 12:
                continue
            mine += 1
            here = room_at(infos, x, y)
            n += 1
            for other in infos:
                floor = [h for h in hits(parts[f"floor {other.room.id}"], (x, y, 5.0), (0, 0, -10.0))
                         if h[1] == "floor"]
                if other is here:
                    assert len(floor) == 1 and floor[0][0] * 10 == pytest.approx(5.0), (name, other.room.id, x, y)
                    assert floor[0][2][2] > 0.999
                else:
                    assert not floor, (name, "the floor of", other.room.id, "lies in", here.room.id, x, y)
                roof = parts.get(f"roof {other.room.id}")
                if roof is None:
                    assert other.room.roof == "open"
                    continue
                h = [q for q in hits(roof, (x, y, -1.0), (0, 0, 500.0)) if abs(q[2][2]) > 0.05]
                if other is here:
                    assert len(h) == 2 and h[0][2][2] < 0 < h[1][2][2], (name, other.room.id, x, y, h)
                    assert h[0][1] in ("roof_in", "roof_light") and h[1][1] in ("roof_out", "roof_light")
                    assert h[0][0] * 500 - 1.0 >= here.room.eaves - 1e-6, (name, "a roof below its eaves")
                    if here.room.roof == "flat":
                        assert h[0][0] * 500 - 1.0 == pytest.approx(here.room.eaves)
                elif here.inside is not other.room.id and getattr(here.inside, "id", here.inside) != other.room.id \
                        and getattr(other.inside, "id", other.inside) != here.room.id:
                    # a neighbour's roof (its overhang apart) does not hang over this room
                    assert not h or poly_dist(other.outline, x, y) < 1.5, (name, other.room.id, "roof over",
                                                                           here.room.id, x, y)
    assert n >= 4


GABLE_CASES = [("pitched", "long", 12.0), ("pitched", "short", 30.0), ("pitched", 30.0, 20.0), ("mono", "long", 8.0),
               ("mono", "short", 25.0), ("mono", 70.0, 15.0)]


def _closed_cases():
    out = {name: fresh(name) for name in ("example", "L pitched", "T mono", "U pitched short", "skew", "sharp tri",
                                          "tri mono", "grid 2x2", "grid 3x2 mixed", "island pitched/pitched",
                                          "island mono/flat", "two flat/pitched 6/9", "two mono/mono 7/4",
                                          "two pitched/open 5/3", "curved 0.4 pitched", "curved 1.8 mono",
                                          "curved -0.2 flat", "round pitched", "convex 3", "star 5", "star 6",
                                          "spokes 3", "spokes 4 mono", "spokes 7", "nested", "skew T")}
    out["spokes 3 pitched"] = spokes(3, eaves=4.0, roof="pitched", pitch=20.0)
    out["spokes 5 mono"] = spokes(5, eaves=5.0, roof="mono", pitch=10.0)
    for roof, ridge, pitch in GABLE_CASES:
        ws = W.rectangle(14, 9, 5.0, roof, pitch, doors=False)
        ws.rooms[0].ridge = ridge
        out[f"rect {roof} {ridge} {pitch}"] = ws
    out["steep and thick"] = poly_ws([(0, 0), (9, 0), (9, 7), (0, 7)], 0.5, eaves=3.0, roof="pitched", pitch=45.0)
    out["rooms of four heights"] = grid_ws(2, 2, eaves=[3.0, 4.5, 6.0, 8.0], roof="pitched", pitch=25.0)
    return out


def test_no_light_comes_in_between_walls_roof_and_floor():
    """With the openings taken out, every line from a point inside a roofed room meets a wall, the roof or the floor:
    no gap between a wall's top or gable and its roof, at a corner, at a T-joint, between rooms of different heights."""
    rng = random.Random(21)
    rays = 0
    for name, ws in _closed_cases().items():
        ws.openings = []
        parts = W.parts(ws, "simple")
        infos = W.layout(ws)
        shell = joined(parts, ("wall ", "node ", "roof ", "floor "))
        for ri in infos:
            if ri.room.roof == "open":
                continue
            xs, ys = [q[0] for q in ri.outline], [q[1] for q in ri.outline]
            for _ in range(300):
                x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
                if room_at(infos, x, y) is ri and min(poly_dist(r.outline, x, y) for r in infos) > 0.6:
                    break
            else:
                continue
            p = (x, y, rng.uniform(0.3, ri.room.eaves - 0.3))
            for _ in range(70):
                v = np.array([rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.6)])
                v *= 1000.0 / np.linalg.norm(v)
                rays += 1
                assert hits(shell, p, v), f"{name}: from {np.round(p, 2)} in room {ri.room.id} a line towards " \
                                          f"{np.round(v / 1000, 3)} leaves the building without meeting anything"
    assert rays > 2500


SEEN_CASES = ["example", "shed", "rect flat long", "rect pitched long", "rect pitched short", "rect mono 30.0",
              "L pitched", "L flat", "T mono", "U pitched short", "skew", "grid 2x2", "island flat/flat",
              "island pitched/pitched", "island mono/flat", "two pitched/flat 9/6", "two flat/flat 5/5",
              "two pitched/pitched 6/6", "stacked", "convex 1", "star 2", "spokes 3", "spokes 7", "nested", "skew T",
              "grid 4x3"]


@pytest.mark.parametrize("name", SEEN_CASES)
def test_inside_faces_inside_and_outside_faces_outside(name):
    """wall_in / dado in a roofed room under its roof; wall_out / plinth outdoors, above a lower roof, in a parapet."""
    count = []
    bad = seen_wrong(zoo()[name], "full", count=count)
    assert not bad, f"{len(bad)} wrong, the first: {bad[:5]}"
    assert len(count) > 100 and {"wall_in", "wall_out"} <= set(count)


def test_simple_and_full_have_the_same_shell():
    def planes(part):
        nrm, area, cen = face_table(part)
        acc = {}
        for i, k in enumerate(part.K):
            if k != "trim":
                key = (tuple(np.round(nrm[i], 5) + 0.0), round(float(nrm[i] @ cen[i]), 5))
                acc[key] = acc.get(key, 0.0) + area[i]
        return acc
    for name, ws in zoo().items():
        s, f = built(name, "simple"), built(name, "full")
        assert set(s) <= set(f), name
        for n in s:
            a, b = planes(s[n]), planes(f[n])
            assert set(a) == set(b), (name, n)
            assert all(abs(a[k] - b[k]) < 1e-6 for k in a), (name, n)
        assert {p.group for n, p in f.items() if n not in s} <= {"openings", "frame", "lamps", "trim"}, name


def test_a_curved_wall_follows_its_arc():
    ws = curved_ws(0.4, eaves=4.0, roof="flat")                 # chord 10, sagitta 2: radius 7.25 round (5, 5.25)
    assert ws.length("wAB") == pytest.approx(4 * math.atan(0.4) * 7.25)
    assert round_ws().length("w1") == pytest.approx(math.pi * 5.0)
    part = W.parts(ws, "simple")["wall wAB"]
    nrm, area, cen = face_table(part)
    side = [i for i, k in enumerate(part.K) if k in ("wall_out", "wall_in") and abs(nrm[i][2]) < 1e-6]
    assert 6 <= len(side) <= 2 * 48 * 3
    start = np.concatenate([[0], np.cumsum(part.N)[:-1]])
    worst, us = 0.0, []
    for i in side:
        pts = np.asarray(part.V[start[i]:start[i] + part.N[i]])
        r = np.hypot(pts[:, 0] - 5.0, pts[:, 1] - 5.25)
        mid = float(np.hypot(cen[i][0] - 5.0, cen[i][1] - 5.25))
        face_r = 7.25 + 0.15 if part.K[i] == "wall_out" else 7.25 - 0.15
        if np.abs(r - face_r).max() < 0.03:                      # (not an end piece cut by the corner's mitre)
            worst = max(worst, abs(mid - face_r))
            assert nrm[i][1] * (1 if part.K[i] == "wall_in" else -1) > 0 or abs(cen[i][0] - 5) > 3
        us += [u for u, v in part.UV[start[i]:start[i] + part.N[i]]]
    assert worst <= 0.020 + 1e-6, f"a piece is {worst * 1000:.1f} mm off the arc (20 mm promised)"
    assert max(us) - min(us) == pytest.approx(4 * math.atan(0.4) * 7.25, rel=0.06)      # u runs on along the curve
    assert not W.check(ws)
    assert not seen_wrong(ws, "full")


def test_opening_spec_lamp_points_column_points():
    ws = W.example()
    s = W.opening_spec(ws, "o3")                                 # the sectional door, 7.0 m from B along B -> C
    assert s["centre"] == pytest.approx((33.0, 0.0)) and s["along"] == pytest.approx((1.0, 0.0))
    assert (s["width"], s["height"], s["sill"], s["kind"], s["open"]) == (4.0, 4.2, 0.0, "sectional", 0.0)
    assert s["thickness"] == pytest.approx(0.3) and s["wall_height"] == pytest.approx(W.wall_heights(ws)["wBC"])
    assert abs(s["inner"][0]) < 1e-9 and abs(abs(s["inner"][1]) - 1.0) < 1e-9
    inner = s["inner"]
    ws.opening("o3").flip = True
    assert W.opening_spec(ws, "o3")["inner"] == pytest.approx((-inner[0], -inner[1]))
    door = W.opening_spec(ws, "o2")
    assert len(door["hinges"]) == 1 and len(W.opening_spec(ws, "o1")["hinges"]) == 0
    hx, hy = door["hinges"][0][:2]
    assert math.hypot(hx - door["centre"][0], hy - door["centre"][1]) == pytest.approx(0.5, abs=0.16)
    ws.add_opening("wEF", 10.0, "double")
    assert len(W.opening_spec(ws, ws.openings[-1].id)["hinges"]) == 2
    with pytest.raises(W.WorkshopError):
        W.opening_spec(ws, "nothing")
    infos = {ri.room.id: ri for ri in W.layout(ws)}
    for rid in ("hall", "shop"):
        r = ws.room(rid)
        lamps = W.lamp_points(ws, rid)
        assert lamps and all(room_at(list(infos.values()), x, y) is infos[rid] for x, y, z in lamps)
        assert all(0.5 < z < r.eaves + 6 for x, y, z in lamps)
        cols = W.column_points(ws, rid)
        assert bool(cols) == (r.columns != "none")
        for x, y, h in cols:
            assert point_in(infos[rid].outline, x, y) and h >= r.eaves - 1.0
    cols = W.column_points(ws, "hall")                           # along the two long walls, whole bays apart
    xs = sorted({round(x, 6) for x, y, h in cols})
    steps = {round(b - a, 6) for a, b in zip(xs, xs[1:])}
    assert len(steps) == 1 and len({round(y, 6) for x, y, h in cols}) == 2


# ----------------------------------------------------------------------------------------------------------------------
# 3. changes() is never too small
# ----------------------------------------------------------------------------------------------------------------------

CHANGE_CASES = ["example", "shed", "L pitched", "T mono", "grid 2x2", "grid 3x2 mixed", "island flat/flat",
                "island pitched/pitched", "island open/flat", "dangling", "two flat/pitched 6/9", "two mono/mono 7/4",
                "curved 0.4 pitched", "stacked", "skew", "star 4", "single columns", "rect mono short", "spokes 4 mono",
                "nested", "skew T"]


def _edits(ws, rng):
    """(what, id, a function that makes the change) for one workshop."""
    out = []
    for k in list(ws.nodes)[:5]:
        x, y = ws.nodes[k]
        dx, dy = rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25)
        out.append(("node", k, lambda ws, k=k, x=x, y=y, dx=dx, dy=dy: ws.move_node(k, x + dx, y + dy)))
    for w in ws.walls[:4]:
        H = W.wall_heights(ws)[w.id]
        for key, val in (("thickness", w.thickness * 0.8), ("thickness", w.thickness + 0.11), ("height", H + 1.3),
                         ("plinth", 0.55), ("material", "brick"), ("lining", "tiles")):
            out.append(("wall", w.id, lambda ws, i=w.id, key=key, val=val: setattr(ws.wall(i), key, val)))
        if not any(o.wall == w.id for o in ws.openings):
            out.append(("wall", w.id, lambda ws, i=w.id, b=w.bulge: setattr(ws.wall(i), "bulge", b + 0.12)))
    for r in ws.rooms[:3]:
        for key, val in (("eaves", r.eaves + 0.7), ("eaves", max(2.0, r.eaves - 0.6)),
                         ("roof", W.ROOFS[(W.ROOFS.index(r.roof) + 1) % 4]),
                         ("roof", W.ROOFS[(W.ROOFS.index(r.roof) + 2) % 4]), ("pitch", r.pitch + 3.0),
                         ("ridge", "short" if r.ridge == "long" else "long"), ("ridge", 77.0), ("parapet", 0.0),
                         ("parapet", 0.8), ("overhang", 0.55), ("roof_lights", (r.roof_lights + 1) % 4),
                         ("light_width", 0.9), ("roof_material", "sheet"), ("floor", "tiles"),
                         ("columns", "grid" if r.columns != "grid" else "walls"), ("column_bay", 3.7),
                         ("column_section", "HEA 400"), ("lamps", "line" if r.lamps != "line" else "highbay"),
                         ("lamp_spacing", 2.9), ("lamp_drop", 0.8)):
            out.append(("room", r.id, lambda ws, i=r.id, key=key, val=val: setattr(ws.room(i), key, val)))
    for o in ws.openings[:4]:
        kinds = list(W.OPENINGS)
        for key, val in (("at", o.at + 0.21), ("width", o.width * 0.8), ("height", o.height - 0.15),
                         ("sill", o.sill + 0.12), ("open", 0.6), ("flip", not o.flip), ("material", "red"),
                         ("kind", kinds[(kinds.index(o.kind) + 1) % len(kinds)])):
            out.append(("opening", o.id, lambda ws, i=o.id, key=key, val=val: setattr(ws.opening(i), key, val)))
    return out


@pytest.mark.parametrize("detail", DETAILS)
def test_changes_names_every_part_that_differs(detail):
    rng = random.Random(11)
    trials = 0
    for name in CHANGE_CASES:
        base = zoo()[name]
        before = built(name, detail)
        was = W.topology(base)
        edits = _edits(base, rng)
        for what, ident, change in (edits if detail == "full" else edits[::3]):
            ws = copy.deepcopy(base)
            change(ws)
            after = W.parts(ws, detail, problems=[])
            same_rooms = W.topology(ws) == was
            named = W.changes(ws, detail=detail, was=was, **{what: ident})
            if same_rooms:                                       # then the plain call must be enough too
                assert W.changes(ws, detail=detail, **{what: ident}) == named
            names = set(W.part_names(ws, detail))
            assert named <= names, (name, what, ident)
            missed = (differing(before, after) & names) - named
            assert not missed, f"{name}: after a change of {what} {ident}, changes() misses {sorted(missed)}"
            only = W.parts(ws, detail, only=named, problems=[])
            assert set(only) == named & set(after) and not differing(only, {n: after[n] for n in only})
            if what == "opening":
                o = ws.opening(ident)
                T = W._Topo(ws)                         # task 0820a: a new roof's downpipes stand clear of the doors
                pipes = {f"trim {sh.r.id}" for sh in T.rooms_at(o.wall) if sh.r.roof in W.ROOFS[5:]} & set(after)
                assert named - pipes == {f"wall {o.wall}", f"flashings {o.wall}", f"opening {o.id} frame",
                                 f"opening {o.id} leaf", f"apron {o.id}"} & names           # 0630a: + its apron
                assert pipes <= named
            trials += 1
    assert trials > (400 if detail == "full" else 130)


def test_changes_when_a_room_leaves_its_hall():
    # the office stands free in the hall; the hall's corner is dragged so that the office is outdoors: with
    # was=topology(...) from before, every part that changed is named (the note, "When the rooms themselves change")
    ws = island_ws("flat", "flat", office=((15, 6), (18, 6), (18, 9), (15, 9)), size=(20, 10))
    for detail in DETAILS:
        w2 = copy.deepcopy(ws)
        before, was = W.parts(w2, detail), W.topology(w2)
        w2.move_node("C", 10, 10)
        after = W.parts(w2, detail)
        assert differing(before, after) & set(after) <= W.changes(w2, node="C", detail=detail, was=was)
        assert W.wall_heights(w2)["wIJ"] > W.wall_heights(ws)["wIJ"]      # outdoors now: its flat roof has a parapet
        before, was = after, W.topology(w2)
        w2.move_node("C", 20, 10)
        after = W.parts(w2, detail)
        assert differing(before, after) & set(after) <= W.changes(w2, node="C", detail=detail, was=was)
    assert W.parts_of_node(ws, "A") == W.changes(ws, node="A")


def test_parts_only_and_problems():
    ws = W.example()
    full = W.parts(ws)
    some = W.parts(ws, only=["wall wBE", "roof shop", "no such part"])
    assert list(some) == ["wall wBE", "roof shop"] or set(some) == {"wall wBE", "roof shop"}
    assert not differing(some, {n: full[n] for n in some})
    assert W.parts(ws, only=[]) == {}
    # a workshop with problems still builds what it can, and nothing raises with problems=[]
    ws.add_opening("wAB", 25.5, "gate")                              # runs past the corner
    ws.add_opening("wBC", 3.0, "window", sill=5.5, height=4.0)       # higher than its wall
    ws.room("shop").pitch, ws.room("shop").roof = 89.0, "pitched"
    ws.wall("wCD").thickness = 1.4
    assert {p.code for p in W.check(ws)} >= {"off_wall", "too_high", "roof_angle", "thickness"}
    problems = []
    got = W.parts(ws, problems=problems)
    assert "wall wAB" in got and "wall wFA" in got and "floor hall" in got
    assert all(p.code == "build" and p.where[0] == "part" and p.sentence() for p in problems)
    for part in got.values():
        assert not [b for b in bad_faces(part) if "kind" in b[1] or "number" in b[1]]


# ----------------------------------------------------------------------------------------------------------------------
# 4. the settings dict
# ----------------------------------------------------------------------------------------------------------------------

def test_round_trip_through_json_keeps_everything():
    for name, base in zoo().items():
        ws = copy.deepcopy(base)
        ws.columns.append(W.Column("c9", 1.0, 2.0, "HEA 200", None, 30.0))
        d = json.loads(json.dumps(W.to_data(ws)))
        assert d["format"] == W.FORMAT == 1
        for key in ("name", "nodes", "walls", "rooms", "openings", "columns", "mezzanines", "cranes", "markings",
                    "plan"):
            assert key in d, key
        back = W.from_data(d)
        assert back == ws, name
        assert json.loads(json.dumps(W.to_data(back))) == d, name
        assert not differing(W.parts(back, "simple"), built(name, "simple")), name


def test_unknown_keys_are_kept():
    d = json.loads(json.dumps(W.to_data(W.example())))
    d["made_by"] = {"app": "0.9", "list": [1, 2, {"deep": None}]}
    d["walls"][0]["fire_rating"] = "EI 60"
    d["rooms"][1]["crane_ready"] = True
    d["openings"][2]["lock"] = {"code": 1234}
    d["columns"] = [{"id": "c1", "x": 3.0, "y": 4.0, "section": "", "height": None, "turn": 0.0, "painted": "yes"}]
    d["mezzanines"] = [{"id": "m1", "x": 13.0, "y": 18.0, "length": 10.0, "depth": 4.0, "deck": 3.2,   # prep 0624: the
                        "stairs": [{"edge": "front", "at": 0.0, "width": 1.0}], "lift": "goods"}]          # real shape
    d["cranes"] = [{"span": 25.4}]
    d["markings"] = [{"kind": "walkway", "points": [[1, 1], [9, 1]]}]
    d["plan"] = {"file": "plan.dxf", "scale": 0.001}
    ws = W.from_data(copy.deepcopy(d))
    assert json.loads(json.dumps(W.to_data(ws))) == d
    assert W.from_data(W.to_data(ws)) == ws
    # (task 0623a: a crane entry now has a format – one without an id is said in words; it is kept all the same)
    assert not [p for p in W.check(ws) if not p.code.startswith("crane")] and W.parts(ws)
    assert [p.code for p in W.check(ws)] == ["crane_broken"]


def _good():
    ws = W.rectangle(10, 8, 4.0, "flat")
    ws.columns.append(W.Column("c1", 3.0, 3.0, "HEA 200", None, 0.0))
    return json.loads(json.dumps(W.to_data(ws)))


def _refuses(d):
    with time_box(20):
        with pytest.raises(W.WorkshopError) as e:
            W.from_data(d)
    text = str(e.value)
    assert len(text) > 10 and text[0].isupper() and text.rstrip()[-1] in ".!?", text
    assert "Traceback" not in text and "Error" not in text, text
    return text


@pytest.mark.parametrize("bad", [None, [], "a workshop", 7, 1.5, True, [("format", 1)]])
def test_from_data_refuses_what_is_not_a_workshop(bad):
    _refuses(bad)


def test_from_data_refuses_in_words():
    def with_(path, value):
        d = _good()
        at = d
        for k in path[:-1]:
            at = at[k]
        at[path[-1]] = value
        return d
    assert "newer" in _refuses(with_(["format"], 2))
    assert "newer" in _refuses(with_(["format"], 99))
    _refuses(with_(["format"], "1"))
    _refuses(with_(["format"], None))
    _refuses(with_(["walls", 0, "a"], "Z"))                              # a wall naming a corner that is not there
    _refuses(with_(["walls", 1, "b"], "nowhere"))
    _refuses(with_(["openings", 0, "wall"], "w99"))                      # an opening naming a wall that is not there
    for path in (["nodes", "A"], ["walls", 0, "thickness"], ["walls", 0, "bulge"], ["rooms", 0, "eaves"],
                 ["rooms", 0, "pitch"], ["openings", 0, "at"], ["openings", 0, "width"], ["openings", 0, "height"],
                 ["openings", 0, "sill"], ["openings", 0, "open"], ["columns", 0, "x"], ["columns", 0, "y"],
                 ["columns", 0, "turn"]):
        for value in ("abc", None, float("nan"), float("inf"), -float("inf"), [1.0], {"v": 1.0}, "1,5"):
            if path == ["nodes", "A"]:
                for v in ([value, 0.0], [0.0, value], value, [0.0], []):
                    _refuses(with_(path, v))
            else:
                _refuses(with_(path, value))
    for path in (["walls", 0, "height"], ["walls", 0, "plinth"], ["rooms", 0, "parapet"], ["rooms", 0, "overhang"],
                 ["rooms", 0, "light_width"], ["rooms", 0, "column_bay"], ["rooms", 0, "lamp_spacing"],
                 ["columns", 0, "height"]):                              # None is allowed here, text is not
        W.from_data(with_(path, None))
        for value in ("abc", float("nan"), float("inf"), [2.0]):
            _refuses(with_(path, value))
    _refuses(with_(["rooms", 0, "roof"], "dome"))
    _refuses(with_(["rooms", 0, "roof"], None))
    _refuses(with_(["openings", 0, "kind"], "portal"))
    _refuses(with_(["openings", 0, "kind"], 3))
    d = _good()
    d["walls"][1]["id"] = d["walls"][0]["id"]
    _refuses(d)
    d = _good()
    d["openings"][1]["id"] = d["openings"][0]["id"]
    _refuses(d)
    d = _good()
    d["rooms"].append(copy.deepcopy(d["rooms"][0]))
    _refuses(d)
    d = _good()
    d["columns"].append(copy.deepcopy(d["columns"][0]))
    _refuses(d)
    for key in ("walls", "rooms", "openings", "columns"):
        for value in ("text", 5, [1], ["x"], [None], [[]]):
            d = _good()
            d[key] = value
            _refuses(d)
        d = _good()
        del d[key][0]["id"]                                              # a thing without an id: refused or lived with
        _either(d)
    _refuses(with_(["nodes"], [1, 2]))
    _refuses(with_(["nodes"], "ABCD"))


def _either(d):
    """from_data either refuses in words or gives a workshop that the rest of the core can live with."""
    try:
        with time_box(20):
            ws = W.from_data(d)
    except W.WorkshopError as e:
        assert len(str(e)) > 10
        return None
    with time_box(20):
        for p in W.check(ws):
            assert isinstance(p.sentence(), str)
        W.part_names(ws)
        W.parts(ws, problems=[])
        W.layout(ws)
        W.wall_heights(ws)
        json.dumps(W.to_data(ws))
    return ws


GARBAGE = [None, "x", "", [], {}, -1, 0, 3, 2.5, True, [1, 2], {"a": 1}, float("nan"), float("inf"), ["A", "B"], "A"]


def test_finding_garbage_in_every_setting_is_refused_in_words_or_lived_with():
    """Every setting of the dict in turn replaced by every kind of garbage: ``from_data`` raises WorkshopError or
    gives a workshop on which check / part_names / parts(problems=[]) / layout / to_data do not raise.
    (A FINDING: fails for a room's "columns" and "column_section" – see test_finding_from_data_lets_garbage_through;
    every other setting passes.)"""
    good = _good()
    wrong = []
    paths = [[k] for k in good] + [["nodes", "A"]]
    for key in ("walls", "rooms", "openings", "columns"):
        paths += [[key, 0, k] for k in good[key][0]]
    for path in paths:
        for value in GARBAGE:
            d = copy.deepcopy(good)
            at = d
            for k in path[:-1]:
                at = at[k]
            at[path[-1]] = copy.deepcopy(value)
            try:
                _either(d)
            except _TooLong:
                wrong.append((path, value, "took more than 20 s"))
            except AssertionError:
                raise
            except Exception as e:                                       # noqa: BLE001
                wrong.append((path, value, f"{type(e).__name__}: {e}"))
    assert not wrong, f"{len(wrong)} cases, the first: {wrong[:6]}"


# ----------------------------------------------------------------------------------------------------------------------
# 5. the checks
# ----------------------------------------------------------------------------------------------------------------------

def test_clean_workshops_have_no_problems():
    for name in ("example", "shed", "hall", "L pitched", "T mono", "grid 2x2", "island flat/flat", "stacked", "skew",
                 "rect mono short", "curved 0.4 flat", "round flat"):
        assert [p.sentence() for p in W.check(zoo()[name]) if p.stops] == [], name
    assert W.check(W.example()) == [] and W.check(W.rectangle(3, 4, 2.4)) == [] and W.check(W.rectangle(120, 40, 12)) == []


def test_check_sentences():
    no_room = ("The walls do not close a room yet. A room is closed when its last wall ends on a corner that is "
               "already there.")
    ws = W.Workshop()
    ws.nodes.update(A=(0.0, 0.0), B=(5.0, 0.0), C=(5.0, 4.0))
    ws.walls += [W.Wall("w1", "A", "B"), W.Wall("w2", "B", "C")]
    assert sentences(ws)["no_room"] == [no_room]

    ws = rect()                                                         # the last wall stops 0.45 m short of A
    ws.nodes["Z"] = (0.0, 0.45)
    ws.wall("wDA").b = "Z"
    s = sentences(ws)
    assert ("The wall from D to Z ends 0.45 m from the corner A – they do not meet, so no room is closed there. "
            "Drag its end onto it.") in s["gap"]
    assert s["no_room"] == [no_room]

    ws = rect()                                                         # a wall that ends on another wall
    ws.nodes.update(M=(5.0, 0.0), N=(5.0, 4.0))
    ws.walls.append(W.Wall("wMN", "M", "N", 0.2))
    assert sentences(ws)["gap"] == ["The wall from M to N ends on the wall from A to B without a corner there. "
                                    "Put a corner where they meet."]

    ws = dangling_ws()
    p = [p for p in W.check(ws) if p.code == "open_wall"]
    assert [q.sentence() for q in p] == ['The wall from M to N ends in the middle of "Room 1": it closes no room of '
                                         'its own. It is built as a wall inside that room.']
    assert p[0].stops is False and p[0].where == ("wall", "wMN")
    ws = rect()                                                          # a wall beside the building, in no room
    ws.nodes.update(P=(20.0, 0.0), Q=(25.0, 0.0))
    ws.walls.append(W.Wall("wPQ", "P", "Q", 0.2))
    p = [p for p in W.check(ws) if p.code == "open_wall"]
    assert [q.sentence() for q in p] == ["The wall from P to Q is not part of a closed room. It is built as a wall "
                                         "on its own."]

    ws = rect()
    ws.nodes["M"] = (0.1, 0.0)
    ws.wall("wAB").a = "M"
    ws.walls.append(W.Wall("wAM", "A", "M", 0.3))
    assert sentences(ws)["short_wall"] == ["The wall from A to M is only 0.10 m long – shorter than it is thick "
                                           "(0.30 m). Remove it or move one of its corners."]
    ws.nodes["M"] = (0.0, 0.0)
    assert sentences(ws)["short_wall"] == ["The wall from A to M has no length. Remove it or move one of its corners."]

    ws = rect()
    ws.wall("wAB").thickness = 1.5
    assert sentences(ws)["thickness"] == ["The wall from A to B is 1.50 m thick – use 0.05 m to 1.00 m."]
    ws.wall("wAB").thickness = 0.01
    assert sentences(ws)["thickness"] == ["The wall from A to B is 0.01 m thick – use 0.05 m to 1.00 m."]

    ws = rect()
    ws.walls.append(W.Wall("w2", "A", "B", 0.3))
    assert sentences(ws)["double_wall"] == ["Two walls lie on top of each other between A and B. Remove one of them."]

    ws = rect()
    ws.nodes.update(P=(5.0, -2.0), Q=(5.0, 3.0))
    ws.walls.append(W.Wall("wPQ", "P", "Q", 0.2))
    assert sentences(ws)["crossing"] == ["The wall from A to B and the wall from P to Q cross without a corner. "
                                         "Put a corner where they cross."]

    ws = poly_ws([(0, 0), (20, 0), (19, 2.5)], eaves=3.5, roof="flat")
    p = [p for p in W.check(ws) if p.code == "sharp"]
    assert len(p) == 1 and p[0].stops is False
    assert re.fullmatch(r"The wall from (A to B and the wall from C to A|C to A and the wall from A to B) meet at a "
                        r"very sharp angle \(7°\) at A: their ends are cut square\.", p[0].sentence()), p[0].sentence()

    ws = rect()
    ws.wall("wAB").bulge = 3.0
    assert sentences(ws)["curve"] == ["The wall from A to B is curved further than a wall can be built. Make its "
                                      "curve flatter."]

    ws = rect(eaves=80.0, name="Hall")
    assert sentences(ws)["eaves"] == ["\"Hall\": the eaves are 80.00 m high – use 1.80 m to 60.00 m."]
    ws = rect(eaves=1.0, name="Hall")
    assert sentences(ws)["eaves"] == ["\"Hall\": the eaves are 1.00 m high – use 1.80 m to 60.00 m."]
    ws = rect(roof="pitched", pitch=60.0, name="Hall")
    assert sentences(ws)["roof_angle"] == ["\"Hall\": the roof angle is 60° – a pitched roof takes 2° to 45°."]
    ws = rect(roof="mono", pitch=40.0, name="Hall")
    assert sentences(ws)["roof_angle"] == ["\"Hall\": the roof angle is 40° – a mono-pitch roof takes 1° to 30°."]
    assert "roof_angle" not in sentences(rect(roof="flat", pitch=60.0))                 # a flat roof has no angle

    ws = rect()
    ws.add_opening("wAB", 9.95, "roller", height=3.0)
    assert re.fullmatch(r"The roller door in the wall from A to B reaches (1\.95|2\.05) m past the end of the wall\. "
                        r"Move it or make it narrower\.", sentences(ws)["off_wall"][0])
    ws = rect()
    ws.add_opening("wAB", 5.0, "window", sill=-0.2)
    assert sentences(ws)["off_wall"][0].startswith("The window in the wall from A to B starts 0.20 m under the floor.")
    ws = rect()
    ws.add_opening("wBC", 4.0, "window", sill=8.8)
    assert sentences(ws)["too_high"] == ["The window in the wall from B to C reaches 10.00 m high, but its wall is "
                                         "4.30 m high. Leave at least 0.05 m of wall above it."]
    ws = rect()
    ws.add_opening("wAB", 4.0, "roller", height=3.0)
    ws.add_opening("wAB", 5.5, "door")
    assert sentences(ws) == {"overlap": ["The roller door and the personnel door in the wall from A to B overlap by "
                                         "1.00 m. Move one of them."]}
    ws = rect()                                                         # above each other is fine, touching too
    ws.add_opening("wAB", 4.0, "door")
    ws.add_opening("wAB", 4.0, "window", width=2.0, height=1.0, sill=2.5)
    ws.add_opening("wAB", 5.0, "door")
    assert sentences(ws) == {}
    ws = rect()
    ws.wall("wBC").bulge = 0.2
    ws.add_opening("wBC", 4.0, "window")
    assert sentences(ws)["curved_opening"] == ["The window in the wall from B to C sits in a curved wall, which "
                                               "cannot take an opening yet. Make the wall straight or move the "
                                               "opening."]
    for code, make in (("opening_size", lambda ws: ws.add_opening("wBC", 4.0, "window", width=0.0)),
                       ("opening_size", lambda ws: ws.add_opening("wBC", 4.0, "door", height=-1.0)),
                       ("missing", lambda ws: ws.openings.append(W.Opening("o9", "gone", 1.0, 1.0, 2.0, 0.0, "door"))),
                       ("roof", lambda ws: setattr(ws.rooms[0], "roof", "dome")),
                       ("columns", lambda ws: setattr(ws.rooms[0], "columns", "many")),
                       ("lamps", lambda ws: setattr(ws.rooms[0], "lamps", "candles")),
                       ("lost_room", lambda ws: ws.rooms.append(W.Room("r9", ("X", "Y", "Z"), "Ghost")))):
        ws = rect()
        make(ws)
        got = [p for p in W.check(ws) if p.code == code]
        assert got and all(p.sentence()[0].isupper() or p.sentence()[0] == '"' for p in got), code
        assert got[0].stops is (code != "lost_room")
        W.parts(ws, problems=[])


def test_problem_sentence_with_the_windows_own_numbers():
    def show(value, kind):
        return f"<{value * 1000:.0f} mm {kind}>" if kind != "angle" else f"<{value:.1f} deg>"
    ws = rect()
    ws.wall("wAB").thickness = 1.5
    p = [p for p in W.check(ws) if p.code == "thickness"][0]
    assert p.sentence(show) == "The wall from A to B is <1500 mm size> thick – use <50 mm size> to <1000 mm size>."
    assert p.where == ("wall", "wAB") and p.stops and all(len(v) == 2 for v in p.values.values())
    assert {k for v, k in p.values.values()} <= {"distance", "size", "angle"}
    ws = rect(roof="pitched", pitch=60.0)
    p = [p for p in W.check(ws) if p.code == "roof_angle"][0]
    assert p.sentence(show) == "\"Workshop\": the roof angle is <60.0 deg> – a pitched roof takes <2.0 deg> to <45.0 deg>."
    ws = rect()
    ws.nodes["Z"] = (0.0, 0.45)
    ws.wall("wDA").b = "Z"
    p = [p for p in W.check(ws) if p.code == "gap" and "D to Z" in p.text][0]
    assert p.sentence(show).startswith("The wall from D to Z ends <450 mm distance> from the corner A")
    for q in W.check(ws):                                               # every {name} in a text has its value
        assert set(re.findall(r"\{(\w+)\}", q.text)) <= set(q.values)


def _degenerate(rng):
    """A small workshop with degenerate numbers in it (no huge ones: see test_finding_lamps_without_end)."""
    ws = rng.choice([rect, W.example, lambda: poly_ws(L_SHAPE), lambda: grid_ws(2, 1), island_ws, dangling_ws,
                     lambda: curved_ws(0.4)])()
    ws = copy.deepcopy(ws)
    nums = [0.0, -1.0, 1e-9, 0.05, 0.2, 1.0, 3.0, 45.0, 89.0, 90.0, 180.0, -5.0, 400.0]
    for _ in range(rng.randint(1, 5)):
        what = rng.randrange(9)
        if what == 0 and ws.nodes:
            k = rng.choice(list(ws.nodes))
            other = rng.choice(list(ws.nodes))
            ws.nodes[k] = rng.choice([ws.nodes[other], (ws.nodes[other][0] + 1e-9, ws.nodes[other][1]),
                                      (rng.uniform(-30, 30), rng.uniform(-30, 30)), (0.0, 0.0)])
        elif what == 1 and ws.walls:
            w = rng.choice(ws.walls)
            setattr(w, rng.choice(["thickness", "bulge", "height", "plinth"]), rng.choice(nums))
        elif what == 2 and ws.rooms:
            r = rng.choice(ws.rooms)
            setattr(r, rng.choice(["eaves", "pitch", "parapet", "overhang", "light_width", "column_bay",
                                   "column_across", "lamp_drop", "ridge"]), rng.choice(nums))
        elif what == 3 and ws.rooms:
            r = rng.choice(ws.rooms)
            r.roof, r.columns, r.lamps = rng.choice(W.ROOFS), rng.choice(W.COLUMN_LAYOUTS), rng.choice(W.LAMP_KINDS)
            r.roof_lights = rng.choice([0, 1, 6, 7, -1, 50])
        elif what == 4 and ws.walls:
            w = rng.choice(ws.walls)
            ws.openings.append(W.Opening(ws.new_id("o"), w.id, rng.choice(nums), rng.choice(nums), rng.choice(nums),
                                         rng.choice([0.0, 1.0, -0.5, 30.0]), rng.choice(list(W.OPENINGS)),
                                         rng.choice([0.0, 1.0, -1.0, 7.0]), rng.random() < 0.5))
        elif what == 5 and ws.walls:
            w = rng.choice(ws.walls)
            w.a, w.b = rng.choice([(w.a, w.a), (w.b, w.a), (w.a, rng.choice(list(ws.nodes)))])
        elif what == 6 and len(ws.nodes) >= 2:
            a, b = rng.sample(list(ws.nodes), 2)
            ws.walls.append(W.Wall(ws.new_id("w"), a, b, rng.choice([0.0, 0.2, 0.3, 5.0])))
        elif what == 7 and ws.walls:
            ws.walls.remove(rng.choice(ws.walls))
        elif what == 8:
            ws.columns.append(W.Column(ws.new_id("c"), rng.uniform(-5, 30), rng.uniform(-5, 30),
                                       rng.choice(["", "HEA 200", "HEA 999", "x"]), rng.choice([None, 0.0, -1.0, 4.0]),
                                       rng.choice(nums)))
        if rng.random() < 0.3:
            ws.sync_rooms()
    return ws


def test_check_never_raises_and_parts_still_build():
    rng = random.Random(2026)
    wrong = []
    for i in range(350):
        ws = _degenerate(rng)
        data = None
        try:
            with time_box(15):
                data = W.to_data(ws)
                for p in W.check(ws):
                    assert isinstance(p.sentence(), str) and p.sentence()
                    assert p.where[0] in ("wall", "room", "opening", "node", "part", "workshop")
                problems = []
                got = W.parts(ws, problems=problems)
                assert set(got) | {p.where[1] for p in problems} == set(W.part_names(ws))
                for part in got.values():
                    V = np.asarray(part.V, float)
                    assert np.isfinite(V).all(), "a part with NaN in it"
                W.parts(ws, "simple", problems=[])
                W.layout(ws)
                W.wall_heights(ws)
                W.topology(ws)
                T.lines_of(ws)
                copy.deepcopy(ws).sync_rooms()
        except _TooLong:
            wrong.append((i, "took more than 15 s", json.dumps(data)[:300]))
        except Exception as e:                                           # noqa: BLE001
            wrong.append((i, f"{type(e).__name__}: {e}", json.dumps(data, default=str)[:600]))
    assert not wrong, f"{len(wrong)} of 350, the first: {wrong[:3]}"


def test_small_and_big_wall_counts():
    assert W.check(W.Workshop()) == [] or all(p.sentence() for p in W.check(W.Workshop()))
    assert W.parts(W.Workshop()) == {} and W.part_names(W.Workshop()) == [] and W.layout(W.Workshop()) == []
    one = mk({"A": (0, 0), "B": (5, 0)}, [("A", "B")])
    assert "no_room" in sentences(one) and set(W.parts(one)) - {"flashings wAB"} == {"wall wAB"}
    two = mk({"A": (0, 0), "B": (5, 0), "C": (5, 4)}, [("A", "B"), ("B", "C")])
    assert "no_room" in sentences(two) and {"wall wAB", "wall wBC"} <= set(W.parts(two))
    # 500 walls: a ring of 500 corners
    pts = [(80 * math.cos(2 * math.pi * i / 500), 80 * math.sin(2 * math.pi * i / 500)) for i in range(500)]
    ws = W.Workshop()
    for i, p in enumerate(pts):
        ws.nodes[f"n{i}"] = p
    ws.walls = [W.Wall(f"w{i}", f"n{i}", f"n{(i + 1) % 500}", 0.3) for i in range(500)]
    with time_box(30):
        t = time.perf_counter()
        ws.sync_rooms()
        assert len(ws.rooms) == 1 and W.layout(ws)[0].area == pytest.approx(math.pi * 80 * 80, rel=1e-3)
        assert not [p for p in W.check(ws) if p.stops]
        parts = W.parts(ws, "simple")
        took = time.perf_counter() - t
    assert len(parts) == 502 and not [b for p in parts.values() for b in bad_faces(p)]
    print(f"\n500 walls in a ring: sync + check + simple build {took:.2f} s")
    assert took < 20


# ----------------------------------------------------------------------------------------------------------------------
# 6. the editing helpers
# ----------------------------------------------------------------------------------------------------------------------

def test_a_wall_across_a_room_makes_two_rooms_and_back():
    ws = W.rectangle(12, 8, 5.0, "pitched", 12.0, doors=False)
    r = ws.rooms[0]
    r.name, r.floor, r.lamps, r.roof_lights = "Assembly", "epoxy", "highbay", 2
    ws.add_opening("wAB", 3.0, "door")
    ws.add_opening("wAB", 9.0, "roller", width=3.0, height=3.0)
    where = {o.id: W.opening_spec(ws, o.id)["centre"] for o in ws.openings}
    area = {k: area_by(joined(W.parts(ws, "simple")), lambda kk, n, c, k=k: kk == k) for k in ("wall_out", "wall_in")}
    m1 = ws.split_wall("wAB", 6.0)
    assert ws.nodes[m1] == pytest.approx((6.0, 0.0)) and len(ws.walls) == 5 and len(ws.rooms) == 1
    assert ws.rooms[0].id == "r1" and ws.rooms[0].name == "Assembly" and set(ws.rooms[0].nodes) == set("ABCD") | {m1}
    for o in ws.openings:                                                # the openings stay where they are
        assert W.opening_spec(ws, o.id)["centre"] == pytest.approx(where[o.id]), o.id
        w = ws.wall(o.wall)
        assert 0 < o.at < ws.length(w.id)
    assert ws.opening("o1").wall == "wAB" and ws.opening("o2").wall != "wAB"
    assert not W.check(ws)
    # a straight wall cut in two is still the same wall to look at
    now = joined(W.parts(ws, "simple"), ("wall ", "node "))
    for k in area:
        assert area_by(now, lambda kk, n, c, k=k: kk == k) == pytest.approx(area[k], abs=1e-6), k
    m2 = ws.split_wall("wCD", 6.0)                                       # C (12, 8) -> D (0, 8)
    assert ws.nodes[m2] == pytest.approx((6.0, 8.0))
    new = ws.add_wall(m1, m2, 0.15)
    assert len(ws.rooms) == 2
    ids = [x.id for x in ws.walls + ws.rooms + ws.openings] + list(ws.nodes)
    assert len(ids) == len(set(ids))
    assert "r1" in {r.id for r in ws.rooms}
    for r in ws.rooms:                                                   # both keep the first room's settings
        assert (r.eaves, r.roof, r.pitch, r.floor, r.lamps, r.roof_lights) == (5.0, "pitched", 12.0, "epoxy",
                                                                               "highbay", 2)
        assert len(r.nodes) == 4 and m1 in r.nodes and m2 in r.nodes
    assert sum(ri.area for ri in W.layout(ws)) == pytest.approx(96.0) and all(ri.synced for ri in W.layout(ws))
    assert ws.wall_between(m2, m1) is new and ws.wall_between(m1, m2) is new
    assert not W.check(ws) and not [b for p in W.parts(ws).values() for b in bad_faces(p)]
    # settings follow the face: change the room with corner B, split again, and it is still that room
    east = next(r for r in ws.rooms if "B" in r.nodes)
    east.eaves, east.name = 7.5, "East"
    ws.split_wall(ws.wall_between("B", "C").id, 4.0)
    assert next(r for r in ws.rooms if "B" in r.nodes).name == "East"
    assert next(r for r in ws.rooms if "B" in r.nodes).eaves == 7.5
    assert next(r for r in ws.rooms if "A" in r.nodes).eaves == 5.0
    ws.remove_wall(new.id)
    assert len(ws.rooms) == 1 and ws.rooms[0].roof == "pitched" and ws.rooms[0].floor == "epoxy"
    assert m1 in ws.nodes and m2 in ws.nodes and len(ws.openings) == 2
    assert W.layout(ws)[0].area == pytest.approx(96.0) and not W.check(ws)


def test_parts_never_change_the_workshop_and_show_unsynced_rooms():
    ws = W.rectangle(12, 8, 5.0, "flat", doors=False)
    m1, m2 = ws.split_wall("wAB", 6.0), ws.split_wall("wCD", 6.0)
    ws.add_wall(m1, m2, 0.15, sync=False)
    snapshot = copy.deepcopy(ws)
    infos = W.layout(ws)
    assert len(infos) == 2 and sorted(ri.synced for ri in infos) == [False, True]
    parts = W.parts(ws)
    W.check(ws)
    W.part_names(ws)
    W.changes(ws, node=m1)
    assert ws == snapshot
    assert sum(1 for n in parts if n.startswith("floor ")) == 2 and sum(1 for n in parts if n.startswith("roof ")) == 2
    ws.sync_rooms()
    assert len(ws.rooms) == 2 and all(ri.synced for ri in W.layout(ws))


def test_editing_helpers_refuse_in_words():
    ws = rect()
    for call in (lambda: ws.wall("zz"), lambda: ws.room("zz"), lambda: ws.opening("zz"),
                 lambda: ws.add_wall("A", "Z"), lambda: ws.add_wall("A", "A"), lambda: ws.add_node(1, 1, "A"),
                 lambda: ws.add_opening("wAB", 2.0, "portal"), lambda: ws.add_opening("w99", 2.0, "door"),
                 lambda: ws.move_node("Z", 0, 0), lambda: ws.remove_wall("w99"), lambda: ws.split_wall("w99", 1.0),
                 lambda: ws.split_wall("wAB", 0.0), lambda: ws.split_wall("wAB", 10.0),
                 lambda: ws.split_wall("wAB", 55.0), lambda: ws.split_wall("wAB", -3.0), lambda: ws.length("w99")):
        with pytest.raises(W.WorkshopError) as e:
            call()
        assert len(str(e.value)) > 10 and str(e.value).rstrip()[-1] == "."
    assert ws == rect()                                                  # a refused call changed nothing
    curved = curved_ws(0.4)
    with pytest.raises(W.WorkshopError):
        curved.split_wall("wAB", 3.0)


def test_nodes_ids_and_removing():
    ws = rect()
    assert ws.node_at(0.02, 0.03) == "A" and ws.node_at(10.0, 8.04) == "C" and len(ws.nodes) == 4
    n = ws.node_at(3.0, 3.0)
    assert n not in "ABCD" and ws.nodes[n] == (3.0, 3.0) and ws.node_at(3.04, 3.0) == n
    assert ws.node_at(3.3, 3.0, reach=0.5) == n and len(ws.nodes) == 5
    for prefix in ("w", "o", "r", "n", "c"):
        i = ws.new_id(prefix)
        assert i.startswith(prefix) and i not in ws.nodes
        assert i not in {x.id for x in ws.walls + ws.rooms + ws.openings + ws.columns}
    assert ws.wall_between("A", "B").id == "wAB" and ws.wall_between("B", "A").id == "wAB"
    assert ws.wall_between("A", "C") is None
    assert ws.length("wAB") == pytest.approx(10.0) and ws.length("wBC") == pytest.approx(8.0)
    ws.add_opening("wAB", 3.0, "door")
    ws.add_opening("wCD", 3.0, "window")
    o = ws.add_opening("wBC", 2.0, "gate", width=3.0, height=3.5, open=0.5, flip=True, material="blue")
    assert (o.width, o.height, o.sill, o.open, o.flip, o.material) == (3.0, 3.5, 0.0, 0.5, True, "blue")
    d = W.OPENINGS["window"]
    assert (ws.openings[1].width, ws.openings[1].height, ws.openings[1].sill) == (d.width, d.height, d.sill)
    ws.remove_node("B")                                                  # its two walls go, and their openings
    assert "B" not in ws.nodes and {w.id for w in ws.walls} == {"wCD", "wDA"}
    assert [x.wall for x in ws.openings] == ["wCD"] and ws.rooms == []
    assert "no_room" in sentences(ws)
    ws.remove_wall("wCD")
    assert "C" not in ws.nodes and "D" in ws.nodes and ws.openings == []
    ws.move_node("D", 1.5, 2.5)
    assert ws.nodes["D"] == (1.5, 2.5)


def test_furnish_and_rectangle_follow_the_size_table():
    for width, depth, eaves in ((3, 4, 2.4), (10, 8, 4.0), (30, 20, 7.0), (60, 30, 10.0), (120, 40, 12.0)):
        for roof in ("flat", "pitched", "mono"):
            ws = W.rectangle(width, depth, eaves, roof)
            s = W.sizes(eaves)
            assert len(ws.rooms) == 1 and ws.rooms[0].eaves == eaves and ws.rooms[0].roof == roof
            assert all(w.thickness == pytest.approx(s.outer) for w in ws.walls)
            assert W.layout(ws)[0].area == pytest.approx(width * depth)
            assert W.check(ws) == [], (width, depth, eaves, roof, [p.sentence() for p in W.check(ws)])
            lo = np.min([p.bounds()[0] for p in W.parts(ws, "simple").values()], axis=0)
            hi = np.max([p.bounds()[1] for p in W.parts(ws, "simple").values()], axis=0)
            assert lo[0] == pytest.approx(-s.outer / 2, abs=0.8) and hi[0] == pytest.approx(width + s.outer / 2, abs=0.8)
            assert hi[2] >= eaves
    ws = rect(columns="none", lamps="none")
    r = W.furnish(ws, "r1")
    assert r is ws.rooms[0] and r.columns in W.COLUMN_LAYOUTS and r.lamps in W.LAMP_KINDS
    assert W.sizes(2.0).outer <= W.sizes(7.0).outer <= W.sizes(30.0).outer
    for name, (h, b, web, flange) in ((k, v[:4]) for k, v in W.SECTIONS.items()):
        assert 0.05 < b <= h * 1.2 and 0.003 < web < flange < 0.05, name


# ----------------------------------------------------------------------------------------------------------------------
# 7. plan lines -> walls
# ----------------------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def plan_lines():
    return tuple(tuple(s) for s in json.loads(FIXTURE.read_text())["segments"])


def turned(segs, angle=0.0, shift=(0.0, 0.0)):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(l, x0 * c - y0 * s + shift[0], x0 * s + y0 * c + shift[1], x1 * c - y1 * s + shift[0],
             x1 * s + y1 * c + shift[1]) for l, x0, y0, x1, y1 in segs]


def turned_ws(ws, angle=0.0, shift=(0.0, 0.0)):
    out = copy.deepcopy(ws)
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    out.nodes = {k: (x * c - y * s + shift[0], x * s + y * c + shift[1]) for k, (x, y) in ws.nodes.items()}
    return out


def trace_faults(ws, tr, tol=1e-3) -> list:
    """What the traced walls and openings miss or add against the workshop they were drawn from."""
    bad, used = [], set()
    want = {w.id: (ws.nodes[w.a], ws.nodes[w.b], w.thickness) for w in ws.walls}
    for i, j, t in tr.walls:
        p, q = tr.nodes[i], tr.nodes[j]
        hit = [wid for wid, (a, b, th) in want.items()
               if (math.dist(p, a) < tol and math.dist(q, b) < tol) or (math.dist(p, b) < tol and math.dist(q, a) < tol)]
        if not hit:
            bad.append(("a wall that is not there", tuple(np.round(p, 3)), tuple(np.round(q, 3)), round(t, 3)))
        elif hit[0] in used:
            bad.append(("a wall twice", hit[0]))
        else:
            used.add(hit[0])
            if abs(want[hit[0]][2] - t) > 1e-3:
                bad.append(("thickness", hit[0], want[hit[0]][2], round(t, 4)))
    bad += [("wall not found", wid) for wid in want if wid not in used]
    doors = []
    for o in ws.openings:
        if o.sill < 1e-6:
            w = ws.wall(o.wall)
            (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
            L = math.hypot(bx - ax, by - ay)
            doors.append((o.id, ax + (bx - ax) * o.at / L, ay + (by - ay) * o.at / L, o.width))
    found = []
    for wi, at, width in tr.openings:
        i, j, _t = tr.walls[wi]
        (ax, ay), (bx, by) = tr.nodes[i], tr.nodes[j]
        L = math.hypot(bx - ax, by - ay)
        found.append((ax + (bx - ax) * at / L, ay + (by - ay) * at / L, width))
    for oid, x, y, width in doors:
        hit = [f for f in found if math.hypot(f[0] - x, f[1] - y) < 2e-3 and abs(f[2] - width) < 2e-3]
        if len(hit) != 1:
            bad.append(("opening not found" if not hit else "opening twice", oid, (round(x, 3), round(y, 3)), width))
    if len(found) != len(doors):
        bad.append(("openings", len(found), "found for", len(doors)))
    return bad


def test_the_studys_plan_gives_its_walls_and_door_gaps():
    tr = T.walls_from_layer(list(plan_lines()), "A-WALL")
    corners = {"A": (0, 0), "B": (26, 0), "C": (40, 0), "D": (40, 22), "E": (26, 22), "F": (0, 22)}
    assert len(tr.nodes) == 6 and len(tr.walls) == 7
    name = {}
    for i, p in enumerate(tr.nodes):
        near = [k for k, q in corners.items() if math.dist(p, q) < 1e-3]
        assert len(near) == 1, (p, "is no corner of the plan (within 1 mm)")
        name[i] = near[0]
    got = {frozenset((name[i], name[j])): t for i, j, t in tr.walls}
    want = {frozenset(k): 0.30 for k in ("AB", "BC", "CD", "DE", "EF", "FA")}
    want[frozenset("BE")] = 0.20
    assert set(got) == set(want)
    for k in want:
        assert got[k] == pytest.approx(want[k], abs=1e-3), sorted(k)
    gaps = []
    for wi, at, width in tr.openings:
        i, j, _t = tr.walls[wi]
        (ax, ay), (bx, by) = tr.nodes[i], tr.nodes[j]
        L = math.dist((ax, ay), (bx, by))
        gaps.append((ax + (bx - ax) * at / L, ay + (by - ay) * at / L, width))
    truth = [(9.0, 0.0, 5.0), (20.5, 0.0, 1.0), (33.0, 0.0, 4.0), (38.0, 0.0, 1.0), (3.0, 22.0, 1.0), (0.0, 11.0, 4.0),
             (26.0, 4.0, 2.0)]
    assert len(gaps) == 7
    for x, y, width in truth:
        assert [g for g in gaps if math.hypot(g[0] - x, g[1] - y) < 2e-3 and abs(g[2] - width) < 2e-3], (x, y, width)
    for g in gaps:                                                       # no false gap at the T-joints B and E
        assert min(math.dist(g[:2], corners["B"]), math.dist(g[:2], corners["E"])) > 1.0
    assert tr.lines == 126 and 0 <= tr.unused < 126
    words = tr.words()
    assert isinstance(words, str) and "7 walls" in words and "7 openings" in words and "\n" not in words
    ws = tr.to_workshop(eaves=7.0, roof="flat", name="From the plan")
    assert ws.name == "From the plan" and len(ws.rooms) == 2 and len(ws.openings) == 7
    assert all(r.eaves == 7.0 and r.roof == "flat" for r in ws.rooms)
    assert W.check(ws) == [] and sorted(round(ri.area) for ri in W.layout(ws)) == [308, 572]
    assert not [b for p in W.parts(ws).values() for b in bad_faces(p)]
    # the same plan turned and moved far away, its lines shuffled and turned round
    rng = random.Random(4)
    for angle, shift in ((90.0, (0.0, 0.0)), (-17.3, (5000.0, -3000.0)), (201.0, (-88000.0, 41000.0))):
        segs = turned([s for s in plan_lines() if s[0] == "A-WALL"], angle, shift)
        rng.shuffle(segs)
        segs = [(l, x1, y1, x0, y0) if rng.random() < 0.5 else (l, x0, y0, x1, y1) for l, x0, y0, x1, y1 in segs]
        t2 = T.walls_from_layer(segs, "A-WALL")
        assert len(t2.walls) == 7 and len(t2.openings) == 7, (angle, shift)
        assert sorted(round(t, 3) for i, j, t in t2.walls) == [0.2] + [0.3] * 6
        assert sorted(round(w, 3) for wi, at, w in t2.openings) == [1.0, 1.0, 1.0, 2.0, 4.0, 4.0, 5.0]
        truth2 = [(x1, y1) for _l, x0, y0, x1, y1 in turned([("", 0, 0, x, y) for x, y in corners.values()], angle, shift)]
        for p in t2.nodes:
            assert min(math.dist(p, q) for q in truth2) < 1e-3, (angle, shift)


def test_other_layers_are_left_alone_when_the_layer_is_named():
    lines = list(plan_lines())
    walls_only = [s for s in lines if s[0] == "A-WALL"]
    a, b = T.walls_from_layer(lines, "A-WALL"), T.walls_from_layer(walls_only, "A-WALL")
    assert (a.nodes, a.walls, a.openings, a.lines, a.unused) == (b.nodes, b.walls, b.openings, b.lines, b.unused)
    c = T.walls_from_layer(walls_only)                                   # no layer named: every line given
    assert (c.walls, c.openings) == (b.walls, b.openings)
    assert T.walls_from_layer(lines, "NO-SUCH-LAYER").walls == []


TRACE_CASES = ["example", "shed", "hall", "rect flat long", "L flat", "U open", "island flat/flat", "wall into room",
               "spokes 3", "spokes 7", "nested", "skew T"]


@pytest.mark.parametrize("name", TRACE_CASES)
def test_a_workshop_drawn_as_a_plan_comes_back(name):
    base = dangling_ws() if name == "wall into room" else fresh(name)
    for o in base.openings:                  # (a gap of the full 6 m: see test_finding_trace_a_six_metre_gate…)
        o.width = min(o.width, 5.5)
    rng = random.Random(9)
    for angle, shift in ((0.0, (0.0, 0.0)), (90.0, (0.0, 0.0)), (33.3, (0.0, 0.0)), (171.7, (5000.0, -5000.0)),
                         (-0.4, (12.5, 7.25)), (45.0, (-100000.0, 3.0))):
        ws = turned_ws(base, angle, shift)
        segs = T.lines_of(ws)
        assert segs and all(len(s) == 5 and s[0] == "A-WALL" for s in segs)
        rng.shuffle(segs)
        segs = [(l, x1, y1, x0, y0) if rng.random() < 0.5 else (l, x0, y0, x1, y1) for l, x0, y0, x1, y1 in segs]
        segs += rng.sample(segs, len(segs) // 3)                         # some lines drawn twice
        tr = T.walls_from_layer(segs, "A-WALL")
        faults = trace_faults(ws, tr)
        assert not faults, (name, angle, shift, faults[:5])
        made = tr.to_workshop()
        assert len(made.rooms) == len(base.rooms) and len(made.walls) == len(base.walls)
        assert not [p.sentence() for p in W.check(made) if p.stops], (name, angle)
        assert sorted(round(ri.area, 3) for ri in W.layout(made)) == sorted(round(ri.area, 3) for ri in W.layout(base))


def _partition_ws():
    """12 x 8 m, walls 0.3, with a 0.2 partition M-N at x = 6 (two T-joints)."""
    nodes = {"A": (0, 0), "M": (6, 0), "B": (12, 0), "C": (12, 8), "N": (6, 8), "D": (0, 8)}
    return mk(nodes, [("A", "M"), ("M", "B"), ("B", "C"), ("C", "N"), ("N", "D"), ("D", "A"), ("M", "N", 0.2)])


def _box(x0, y0, x1, y1):
    return [("A-WALL", x0, y0, x1, y0), ("A-WALL", x1, y0, x1, y1), ("A-WALL", x1, y1, x0, y1), ("A-WALL", x0, y1, x0, y0)]


def test_t_joints_drawn_both_ways():
    ws = _partition_ws()
    outer = _box(-0.15, -0.15, 12.15, 8.15)
    broken = outer + _box(0.15, 0.15, 5.9, 7.85) + _box(6.1, 0.15, 11.85, 7.85)     # each room's own outline
    through = outer + _box(0.15, 0.15, 11.85, 7.85) + [("A-WALL", 5.9, 0.15, 5.9, 7.85),
                                                       ("A-WALL", 6.1, 0.15, 6.1, 7.85)]  # the long faces run through
    for how, segs in (("broken", broken), ("through", through)):
        for angle in (0.0, 27.0):
            tr = T.walls_from_layer(turned(segs, angle), "A-WALL")
            faults = trace_faults(turned_ws(ws, angle), tr)
            assert not faults, (how, angle, faults)
            assert tr.openings == [] and tr.unused == 0


def test_collinear_walls_of_different_thickness():
    # A-M is 0.4 thick, M-B 0.2: one line, two walls, a corner at M
    nodes = {"A": (0, 0), "M": (6, 0), "B": (12, 0), "C": (12, 8), "D": (0, 8)}
    ws = mk(nodes, [("A", "M", 0.4), ("M", "B", 0.2), ("B", "C"), ("C", "D"), ("D", "A")])
    assert not W.check(ws)
    for angle in (0.0, 61.0):
        w2 = turned_ws(ws, angle, (40.0, -20.0))
        tr = T.walls_from_layer(T.lines_of(w2), "A-WALL")
        faults = trace_faults(w2, tr, tol=0.06)       # (the step in the faces may be drawn a little beside M)
        assert not faults, (angle, faults)
        assert sorted(round(t, 3) for i, j, t in tr.walls) == [0.2, 0.3, 0.3, 0.3, 0.4]


def test_a_corridor_is_not_a_wall_and_wide_faces_are_no_wall():
    # two rooms with a corridor 1.2 m wide between them (wall centre lines 1.4 apart, faces 1.2 apart)
    # (the second building stands 1 m to the side: its end walls are not on one line with the first one's)
    nodes = {"A": (0, 0), "B": (20, 0), "C": (20, 5), "D": (0, 5), "E": (1, 6.4), "F": (21, 6.4), "G": (21, 12),
             "H": (1, 12)}
    ws = mk(nodes, [("A", "B", 0.2), ("B", "C", 0.2), ("C", "D", 0.2), ("D", "A", 0.2),
                    ("E", "F", 0.2), ("F", "G", 0.2), ("G", "H", 0.2), ("H", "E", 0.2)])
    for angle in (0.0, 14.0):
        w2 = turned_ws(ws, angle)
        tr = T.walls_from_layer(T.lines_of(w2), "A-WALL")
        assert not trace_faults(w2, tr), (angle, trace_faults(w2, tr))
        assert len(tr.walls) == 8 and tr.openings == []
    # two lines 0.7 m apart are not a wall (0.08 ... 0.6), 0.5 m apart they are, 0.05 apart they are not
    for gap, walls in ((0.7, 0), (0.61, 0), (0.5, 1), (0.3, 1), (0.1, 1), (0.05, 0)):
        tr = T.walls_from_layer([("A-WALL", 0, 0, 10, 0), ("A-WALL", 0, gap, 10, gap)], "A-WALL")
        assert len(tr.walls) == walls, (gap, tr.walls)
        if walls:
            assert tr.walls[0][2] == pytest.approx(gap) and tr.openings == []
            ends = sorted(tr.nodes)
            assert ends[0] == pytest.approx((0.0, gap / 2)) and ends[1] == pytest.approx((10.0, gap / 2))
    # the limits are settings
    assert len(T.walls_from_layer([("L", 0, 0, 10, 0), ("L", 0, 0.7, 10, 0.7)], tmax=0.8).walls) == 1
    assert len(T.walls_from_layer([("L", 0, 0, 10, 0), ("L", 0, 0.3, 10, 0.3)], tmin=0.35).walls) == 0


def test_noise_on_the_wall_layer():
    ws = W.rectangle(14, 9, 5.0, "flat", doors=False)
    ws.add_opening("wAB", 4.0, "door")
    ws.add_opening("wCD", 7.0, "roller", width=4.0, height=4.0)
    clean = T.lines_of(ws)
    noise = []
    # a door leaf and its swing, as chords of 7.5 degrees
    for hx, hy, r, a0 in ((3.5, 0.1, 1.0, 0.0), (9.0, 8.9, 0.9, 180.0)):
        noise.append(("A-WALL", hx, hy, hx + r * math.cos(math.radians(a0 + 90)), hy + r * math.sin(math.radians(a0 + 90))))
        arc = [(hx + r * math.cos(math.radians(a0 + a)), hy + r * math.sin(math.radians(a0 + a)))
               for a in np.arange(0, 90.01, 7.5)]
        noise += [("A-WALL", *p, *q) for p, q in zip(arc[:-1], arc[1:])]
    # dimension lines with their ticks, 1.5 m outside
    noise += [("A-WALL", 0.0, -1.5, 14.0, -1.5), ("A-WALL", 0.0, -1.7, 0.0, -1.3), ("A-WALL", 14.0, -1.7, 14.0, -1.3),
              ("A-WALL", -0.1, -1.6, 0.1, -1.4), ("A-WALL", 13.9, -1.6, 14.1, -1.4),
              ("A-WALL", 15.5, 0.0, 15.5, 9.0), ("A-WALL", 15.3, 0.0, 15.7, 0.0), ("A-WALL", 15.3, 9.0, 15.7, 9.0)]
    # hatch in a wall (short slanted strokes), a north arrow, a point, a lone long line across the room
    noise += [("A-WALL", 6.0 + 0.15 * i, -0.1, 6.2 + 0.15 * i, 0.1) for i in range(12)]
    noise += [("A-WALL", 20.0, 3.0, 20.0, 6.0), ("A-WALL", 20.0, 6.0, 19.7, 5.5), ("A-WALL", 20.0, 6.0, 20.3, 5.5),
              ("A-WALL", 7.0, 4.0, 7.0, 4.0), ("A-WALL", 2.0, 3.1, 11.0, 5.7)]
    rng = random.Random(8)
    for angle in (0.0, 58.0):
        segs = turned(clean + noise, angle, (300.0, 200.0))
        rng.shuffle(segs)
        w2 = turned_ws(ws, angle, (300.0, 200.0))
        tr = T.walls_from_layer(segs, "A-WALL")
        assert not trace_faults(w2, tr), (angle, trace_faults(w2, tr))
        assert tr.lines == len(clean) + len(noise) - 1 or tr.lines == len(clean) + len(noise)
        assert tr.unused >= len(noise) - 2
        assert str(tr.unused) in tr.words()


def test_trace_with_nothing_and_with_garbage():
    for segs in ([], (), [("A-WALL", 0, 0, 10, 0)], [("A-WALL", 0, 0, 0, 0)] * 5,
                 [("A-WALL", float("nan"), 0, 10, 0), ("A-WALL", 0, 0.3, float("inf"), 0.3)],
                 [("A-WALL", 0, 0, 10, 0), ("A-WALL", 0, 0.3, 10, float("nan"))],
                 [("OTHER", 0, 0, 10, 0), ("OTHER", 0, 0.3, 10, 0.3)]):
        tr = T.walls_from_layer(segs, "A-WALL")
        assert tr.walls == [] and tr.openings == [] and tr.nodes == []
        words = tr.words()
        assert isinstance(words, str) and len(words) > 10 and "\n" not in words
        ws = tr.to_workshop()
        assert ws.walls == [] and ws.rooms == [] and W.parts(ws) == {}
    # garbage among good lines is dropped, the good lines still make their walls
    good = T.lines_of(rect())
    bad = [("A-WALL", float("nan"), 1, 2, 3), ("A-WALL", 1, float("-inf"), 2, 3), ("A-WALL", 5, 5, 5, 5)]
    tr = T.walls_from_layer(good + bad, "A-WALL")
    assert not trace_faults(rect(), tr)
    assert all(math.isfinite(c) for p in tr.nodes for c in p)
    assert T.lines_of(W.Workshop()) == []
    nodes, walls = T.corners(T.centre_lines(good, "A-WALL")[0])         # its two halves
    assert len(nodes) == 4 and len(walls) == 4 and all(abs(w[2] - 0.2) < 1e-9 for w in walls)


def test_snapper():
    plan = [("L", 0, 0, 10, 0), ("L", 3, -2, 3, 6), ("M", 0, 5, 10, 5)]
    sn = T.Snapper(plan)
    s = sn.snap((0.05, 0.04), 0.1)
    assert (s.kind, s.point) == ("end", (0.0, 0.0))
    s = sn.snap((3.03, 0.02), 0.1)
    assert s.kind == "crossing" and s.point == pytest.approx((3.0, 0.0))
    s = sn.snap((5.02, 0.03), 0.1)
    assert (s.kind, s.point) == ("middle", (5.0, 0.0))
    s = sn.snap((7.0, 0.04), 0.1)
    assert s.kind == "line" and s.point == pytest.approx((7.0, 0.0))
    s = sn.snap((7.0, 3.0), 0.1)
    assert s.kind == "none" and s.point == pytest.approx((7.0, 3.0))
    assert sn.snap((0.05, 0.2), 0.1).kind == "none" and sn.snap((0.05, 0.2), 0.25).kind == "end"   # the radius
    # kinds= limits what may be snapped to
    s = sn.snap((0.05, 0.04), 0.1, kinds={"line"})
    assert s.kind == "line" and s.point == pytest.approx((0.05, 0.0))
    assert sn.snap((3.03, 0.02), 0.1, kinds={"end", "middle"}).kind == "none"
    assert sn.snap((3.03, 0.02), 0.1, kinds={"none"}).kind == "none"
    # layer=
    assert T.Snapper(plan, layer="M").snap((7.0, 0.04), 0.1).kind == "none"
    assert T.Snapper(plan, layer="M").snap((7.0, 5.04), 0.1).kind == "line"
    # the workshop's own corners come first, its walls before plan lines
    ws = rect()
    both = T.Snapper(plan + [("L", 0, 0.02, 10, 0.02)], ws)
    s = both.snap((0.05, 0.04), 0.1)
    assert (s.kind, s.point, s.ref) == ("corner", (0.0, 0.0), "A")
    s = both.snap((10.03, 7.96), 0.1)
    assert (s.kind, s.ref) == ("corner", "C")
    s = both.snap((8.2, 0.012), 0.1)
    assert s.kind == "wall" and s.ref == "wAB" and s.point == pytest.approx((8.2, 0.0))
    s = T.Snapper([], ws).snap((10.04, 3.3), 0.1)
    assert s.kind == "wall" and s.ref == "wBC" and s.point == pytest.approx((10.0, 3.3))
    assert T.Snapper([], ws).snap((5.0, 4.0), 0.1).kind == "none"
    # a right angle from the last point
    empty = T.Snapper([])
    assert empty.snap((5.0, 0.1), 0.3).kind == "none"
    s = empty.snap((5.0, 0.1), 0.3, last=(0.0, 0.0))
    assert s.kind == "square" and s.point == pytest.approx((5.0, 0.0))
    s = empty.snap((0.2, -7.0), 0.3, last=(0.0, 0.0))
    assert s.kind == "square" and s.point == pytest.approx((0.0, -7.0))
    assert empty.snap((5.0, 1.0), 0.3, last=(0.0, 0.0)).kind == "none"           # 11 degrees off
    s = empty.snap((3.0, 3.1), 0.3, last=(0.0, 0.0), along=(1.0, 1.0))
    assert s.kind == "square" and s.point == pytest.approx((3.05, 3.05))
    s = empty.snap((-3.0, 3.1), 0.3, last=(0.0, 0.0), along=(1.0, 1.0))          # square to it
    assert s.kind == "square" and s.point == pytest.approx((-3.05, 3.05))
    s = T.Snapper([("L", 5, -1, 5, 7)]).snap((4.9, 0.1), 0.3, last=(0.0, 0.0))
    assert s.kind == "square+line" and tuple(s.point) == pytest.approx((5.0, 0.0))
    s = T.Snapper([], ws).snap((3.05, 0.1), 0.3, last=(3.0, 3.0))
    assert s.kind == "square+wall" and tuple(s.point) == pytest.approx((3.0, 0.0))
    assert T.Snapper([("L", 5, -1, 5, 7)]).snap((4.9, 0.1), 0.3, last=(0.0, 0.0), kinds={"line"}).kind == "line"
    # points are plain numbers, and every kind has its words for the hint
    for s in (sn.snap((3.03, 0.02), 0.1), sn.snap((7.0, 0.04), 0.1), empty.snap((5.0, 0.1), 0.3, last=(0.0, 0.0))):
        assert len(s.point) == 2 and all(math.isfinite(float(c)) for c in s.point)
    for kind in ("corner", "end", "crossing", "middle", "square", "square+line", "square+wall", "wall", "line", "none"):
        assert isinstance(T.SNAP_WORDS[kind], str)
    # garbage lines are dropped
    assert T.Snapper([("L", float("nan"), 0, 1, 1), ("L", 2, 2, 2, 2)]).snap((2.0, 2.0), 0.1).kind in ("none", "end")
    assert T.Snapper([("L", float("nan"), 0, 1, 1)]).snap((0.5, 0.5), 0.1).kind == "none"


def test_square():
    q, u = T.square((5.0, 0.1), (0.0, 0.0))
    assert tuple(q) == pytest.approx((5.0, 0.0)) and tuple(u) == pytest.approx((1.0, 0.0))
    q, u = T.square((0.9, -4.0), (1.0, 1.0))
    assert tuple(q) == pytest.approx((1.0, -4.0)) and tuple(u) == pytest.approx((0.0, -1.0))
    assert T.square((5.0, 1.0), (0.0, 0.0)) is None                       # 11.3 degrees off
    assert T.square((5.0, 0.3), (0.0, 0.0)) is not None                   # 3.4 degrees: within 4
    assert T.square((5.0, 0.4), (0.0, 0.0)) is None                       # 4.6 degrees
    assert T.square((2.0, 2.0), (2.0, 2.0)) is None
    q, u = T.square((3.0, 3.1), (0.0, 0.0), along=(2.0, 2.0))
    assert tuple(q) == pytest.approx((3.05, 3.05)) and abs(u[0] * u[1]) == pytest.approx(0.5)
    q, u = T.square((3.0, 3.1), (0.0, 0.0), along=[(1.0, 0.0), (1.0, 1.0)])
    assert tuple(q) == pytest.approx((3.05, 3.05))
    q, u = T.square((10.0, 0.2), (0.0, 0.0), along=(1.0, 0.03))           # the nearest of x and the wall's direction
    assert q is not None


def test_centre_points_the_walls_side():
    box = [(0, 0), (10, 0), (10, 8), (0, 8)]
    out = [(-0.15, -0.15), (10.15, -0.15), (10.15, 8.15), (-0.15, 8.15)]
    inn = [(0.15, 0.15), (9.85, 0.15), (9.85, 7.85), (0.15, 7.85)]
    for pts, o, i in ((box, out, inn), (box[::-1], out[::-1], inn[::-1])):       # drawn either way round
        assert np.allclose(T.centre_points(pts, 0.3, "inside", closed=True), o)
        assert np.allclose(T.centre_points(pts, 0.3, "outside", closed=True), i)
        assert np.allclose(T.centre_points(pts, 0.3, "centre", closed=True), pts)
        assert np.allclose(T.centre_points(pts + [pts[0]], 0.3, "inside", closed=True), o)   # the last = the first
    # a skew corner is mitred: the centre line stays 0.15 from both clicked faces
    tri = [(0, 0), (10, 0), (4, 7)]
    c = T.centre_points(tri, 0.3, "inside", closed=True)
    for k in range(3):
        (ax, ay), (bx, by) = tri[k], tri[(k + 1) % 3]
        L = math.hypot(bx - ax, by - ay)
        for p in (c[k], c[(k + 1) % 3]):
            assert abs((p[0] - ax) * (by - ay) - (p[1] - ay) * (bx - ax)) / L == pytest.approx(0.15)
            assert not point_in(tri, p[0], p[1])
    # an open line: the inside is named, or it is the side the line turns to
    left = [(0, 0), (5, 0), (5, 4)]
    assert np.allclose(T.centre_points(left, 0.3, "inside", inside="left"), [(0, -0.15), (5.15, -0.15), (5.15, 4)])
    assert np.allclose(T.centre_points(left, 0.3, "inside", inside="right"), [(0, 0.15), (4.85, 0.15), (4.85, 4)])
    assert np.allclose(T.centre_points(left, 0.3, "outside", inside="left"), [(0, 0.15), (4.85, 0.15), (4.85, 4)])
    assert np.allclose(T.centre_points(left, 0.3, "inside"), [(0, -0.15), (5.15, -0.15), (5.15, 4)])
    right = [(0, 0), (5, 0), (5, -4)]
    assert np.allclose(T.centre_points(right, 0.3, "inside"), [(0, 0.15), (5.15, 0.15), (5.15, -4)])
    assert np.allclose(T.centre_points(left, 0.3, "centre"), left)
    assert np.allclose(T.centre_points([(0, 0), (5, 0)], 0.4, "inside", inside="left"), [(0, -0.2), (5, -0.2)])
    assert list(T.centre_points([], 0.3)) == [] and np.allclose(T.centre_points([(1, 2)], 0.3), [(1, 2)])
    # and the walls drawn that way are the room that was clicked
    ws = W.Workshop()
    ids = [ws.add_node(x, y) for x, y in T.centre_points(box, 0.3, "inside", closed=True)]
    for a, b in zip(ids, ids[1:] + ids[:1]):
        ws.add_wall(a, b, 0.3, sync=False)
    ws.sync_rooms()
    part = joined(W.parts(ws, "simple"))
    eaves = ws.rooms[0].eaves                                             # the lining: up to the roof slab's top
    assert area_by(part, lambda k, n, c: k == "wall_in") == pytest.approx(2 * (10 + 8) * (eaves + W.sizes(eaves).roof))


# ----------------------------------------------------------------------------------------------------------------------
# 8. speed (generous limits; the numbers are printed: run with -s)
# ----------------------------------------------------------------------------------------------------------------------

def _best(f, n=5):
    best = 1e9
    for _ in range(n):
        t = time.perf_counter()
        f()
        best = min(best, time.perf_counter() - t)
    return best


def test_speed():
    lines = []
    for label, ws, corner in (("example (2 rooms)", W.example(), "B"), ("12 rooms (4 x 3)", fresh("grid 4x3"), "g2_1"),
                              ("hall 120 x 40", W.rectangle(120, 40, 12), "B"), ("shed 3 x 4", W.rectangle(3, 4, 2.4), "B")):
        full = _best(lambda: W.parts(ws, "full"))
        simple = _best(lambda: W.parts(ws, "simple"))
        x, y = ws.nodes[corner]

        def drag(detail):
            was = W.topology(ws)
            ws.move_node(corner, x + 0.1, y + 0.05)
            names = W.changes(ws, node=corner, detail=detail, was=was)
            got = W.parts(ws, detail, only=names)
            ws.move_node(corner, x, y)
            return got
        move_full, move_simple = _best(lambda: drag("full")), _best(lambda: drag("simple"))
        chk = _best(lambda: W.check(ws))
        n = len(W.parts(ws))
        faces = sum(len(p.N) for p in W.parts(ws).values())
        lines.append(f"{label:20s} {n:3d} parts {faces:6d} faces: full build {full * 1000:6.1f} ms, simple "
                     f"{simple * 1000:6.1f} ms, one corner moved (changes + parts) full {move_full * 1000:6.1f} ms / "
                     f"simple {move_simple * 1000:6.1f} ms ({len(drag('full'))} parts), check {chk * 1000:5.1f} ms")
        assert full < 2.0 and simple < 2.0 and chk < 2.0, label
        assert move_full < 1.0, label
        if label.startswith("example"):
            assert move_full < 0.25, "a corner of the 2-room workshop: the brief's target is 0.05 s"
    segs = list(plan_lines())
    tr = _best(lambda: T.walls_from_layer(segs, "A-WALL"), 3)
    sn = T.Snapper(segs, W.example())
    snap = _best(lambda: sn.snap((12.3, 0.2), 0.3, last=(0.0, 0.0)))
    lines.append(f"walls from the plan's layer ({len(segs)} lines) {tr * 1000:.1f} ms, one snap {snap * 1000:.2f} ms")
    assert tr < 5.0 and snap < 0.5
    print("\n" + "\n".join(lines))


# ----------------------------------------------------------------------------------------------------------------------
# 9. FINDINGS – each of these fails for a fault against the note (most serious first)
# ----------------------------------------------------------------------------------------------------------------------

def test_finding_gable_under_a_rooms_own_roof_is_an_outside_face():
    # Rooms a and b share the wall B-E. a: flat, eaves 9. b: pitched 20 degrees, eaves 6 (its ridge runs away from
    # the wall, so the wall closes b's gable: b's roof underside on it goes from 6.0 up to 7.44). The note: wall_in =
    # "a wall's face in a room (up to that room's eaves; the gable under its roof)". The code makes b's side of the
    # wall wall_in only up to 6.0 and wall_out from 6.0 to 9.0 – the gable triangle inside room b gets the outside
    # material. (Same with a mono roof, and on a's side when a is pitched 6.5 and b mono "short" 25 degrees.)
    ws = two_rooms("flat", "pitched", 9.0, 6.0, pitch=20.0)
    assert not W.check(ws)
    parts = W.parts(ws, "simple")
    under = min(500 * t for t, k, n in hits(parts["roof b"], (10.5, 4.0, 0.0), (0, 0, 500.0)) if n[2] < 0)
    assert under > 7.0                                                   # room b is 7.4 m high inside at its gable
    seen = hits(parts["wall wBE"], (10.5, 4.0, 6.8), (-1.0, 0.0, 0.0))   # from inside b, at 6.8 m, look at the wall
    assert seen and seen[0][1] == "wall_in", f"the gable inside room b is {seen[0][1]!r}"


def test_finding_gable_kinds_with_rooms_of_different_heights():
    # the same fault, found by looking from inside the rooms in several pairs of roofs
    bad = []
    for ws in (two_rooms("flat", "pitched", 9.0, 6.0, pitch=20.0), two_rooms("flat", "mono", 9.0, 6.0, pitch=15.0),
               two_rooms("pitched", "mono", 6.5, 6.0, pitch=25.0, ridge="short")):
        bad += seen_wrong(ws, "simple")
    assert not bad, f"{len(bad)} faces of the wrong kind, the first: {bad[:4]}"


def test_finding_gable_kinds_with_rooms_of_one_height_and_ridges_that_differ():
    # The same fault without any difference in height: three rooms round one corner, all pitched 20 degrees, eaves
    # 4.0. Their ridges run in three directions, so on each wall between two rooms one roof meets the wall lower than
    # the other. The room with the lower roof line gets wall_out on that wall from its eaves (4.0) up to the wall's
    # top – also the part under its own roof (to 4.6 m in the middle of the wall): the outside material on a gable
    # inside the room. (With both roof lines alike – two rooms side by side, the same roof – both sides are wall_in.)
    ws = spokes(3, eaves=4.0, roof="pitched", pitch=20.0)
    assert not W.check(ws)
    bad = seen_wrong(ws, "simple")
    assert not bad, f"{len(bad)} faces of the wrong kind, the first: {bad[:4]}"


def test_finding_flat_roof_beside_a_yard_stands_above_its_wall():
    # a: flat roof, eaves 6. b: a yard ("open"), eaves 3. The note: a wall's height = "the higher room's eaves, + the
    # parapet where a flat roof meets outdoors". A yard has no roof: the wall B-E between a's flat roof and the yard
    # is 6.0 high, without the parapet the other three walls have (6.5) – while the roof slab of a (underside 6.0, top
    # 6.15) runs to within 0.1 m of that wall's centre: its edge stands free above the wall top, seen from the yard.
    ws = two_rooms("flat", "open", 6.0, 3.0)
    assert not W.check(ws)
    h = W.wall_heights(ws)
    lo, hi = W.parts(ws, "simple")["roof a"].bounds()
    assert h["wAB"] == pytest.approx(6.0 + W.sizes(6.0).parapet)
    assert h["wBE"] >= hi[2] - 1e-6, (f"the wall to the yard is {h['wBE']} m high, the flat roof behind it reaches "
                                      f"{hi[2]:.2f} m (the other walls of the room: {h['wAB']} m)")


def test_finding_lamps_without_end():
    # Nothing caps the number of lamps: a small lamp_spacing (a typing slip, 0.01 for 1.0; or a huge room) makes
    # part_names / parts / changes hang – 843,600 lamp points for a 12 x 8 m room – and parts(problems=[]) does not
    # help, the time goes before any part is built. check() says nothing about it.
    ws = W.rectangle(12, 8, 4.0, "flat")
    ws.rooms[0].lamps, ws.rooms[0].lamp_spacing = "line", 0.01
    t = time.perf_counter()
    with time_box(20):
        names = W.part_names(ws)
    took = time.perf_counter() - t
    n = len(W.lamp_points(ws, "r1"))
    said = [p.code for p in W.check(ws)]
    assert took < 0.5 and (n < 20000 or said), f"part_names took {took:.1f} s for {n} lamps, check says {said}"
    assert names


def test_finding_lamp_spacing_of_nearly_nothing_raises():
    # lamp_spacing = 5e-324 (or a room a few thousand km wide): OverflowError out of part_names, parts(problems=[])
    # and changes – "parts still builds what it can"
    ws = W.rectangle(12, 8, 4.0, "flat")
    ws.rooms[0].lamps, ws.rooms[0].lamp_spacing = "line", 5e-324
    with time_box(20):
        [p.sentence() for p in W.check(ws)]
        problems = []
        W.parts(ws, problems=problems)                                   # OverflowError: cannot convert float infinity
        W.part_names(ws)


@pytest.mark.parametrize("name", ["Bay {1}", "50 % {", "{eaves}", "Hall }{"])
def test_finding_a_name_with_braces_breaks_the_sentence(name):
    # Problem.sentence() fills the numbers in with str.format on the whole text, the room's name included: a room
    # called "Bay {1}" makes sentence() raise IndexError, "50 % {" ValueError, and "{eaves}" prints a number where the
    # name stands. (check itself does not raise – the window does when it shows the line.)
    ws = rect(name=name, eaves=80.0)
    got = [p.sentence() for p in W.check(ws) if p.code == "eaves"]
    assert got == [f"\"{name}\": the eaves are 80.00 m high – use 1.80 m to 60.00 m."]


@pytest.mark.parametrize("key,value", [("column_section", []), ("column_section", {}), ("columns", {}),
                                       ("columns", {"a": 1})])
def test_finding_from_data_lets_garbage_through(key, value):
    # from_data takes a room whose column_section is a list (then parts and part_names raise TypeError: unhashable
    # type) or whose columns is a dict (then the sentence of check's own "columns" problem raises IndexError /
    # KeyError). Either refuse in words, or live with it.
    d = _good()
    d["rooms"][0][key] = value
    _either(d)


def test_finding_from_data_overflow_on_a_huge_whole_number():
    # JSON can hold a whole number too big for a float: from_data raises OverflowError ("int too large to convert to
    # float") instead of WorkshopError – "a number that is no number"
    d = json.loads('{"format": 1, "nodes": {"A": [1' + "0" * 400 + ', 0]}}')
    try:
        W.from_data(d)
    except W.WorkshopError:
        pass


def test_finding_trace_four_walls_at_one_corner():
    # Four rooms 6 x 5 m round one corner (an X joint), drawn by lines_of: the trace gives 10 walls of 12 – the two
    # walls through the middle are not cut at the crossing – with two false openings 0.2 m wide there; the workshop
    # made from it has a "crossing" problem and 1 room of 4. (walls_from_layer's own words: L, T and X joints.)
    ws = grid_ws(2, 2)
    tr = T.walls_from_layer(T.lines_of(ws), "A-WALL")
    assert not trace_faults(ws, tr), trace_faults(ws, tr)
    assert not W.check(tr.to_workshop()) and len(tr.to_workshop().rooms) == 4


def test_finding_trace_moves_corners_of_a_plan_that_is_a_little_out_of_square():
    # A room 20 m long whose one wall is 0.43 degrees out of parallel (0.15 m over 20 m – a surveyed old building):
    # walls within 1 degree are forced onto one direction, and the corners come out 37 mm off (the brief: corners
    # within 1 mm). At 1.4 degrees it is exact again.
    ws = poly_ws([(0, 0), (20, 0), (20, 10.15), (0, 10)])
    tr = T.walls_from_layer(T.lines_of(ws), "A-WALL")
    assert len(tr.walls) == 4
    worst = max(min(math.dist(p, q) for q in ws.nodes.values()) for p in tr.nodes)
    assert worst < 1e-3, f"a corner is {worst * 1000:.1f} mm off"


def test_finding_trace_loses_a_door_near_a_corner():
    # A personnel door whose jamb is 0.45 m from the inside corner (a common place for a door): the short piece of
    # wall between the door and the corner is not seen, and then neither is the door – the wall stops 1.5 m short of
    # the corner, no opening, and the room is not closed ("no_room"). The note only says that a short piece between
    # TWO OPENINGS joins them into one wide opening.
    ws = rect()
    ws.add_opening("wAB", 1.05, "door")
    tr = T.walls_from_layer(T.lines_of(ws), "A-WALL")
    faults = trace_faults(ws, tr)
    assert not faults, faults
    assert not [p.code for p in W.check(tr.to_workshop())]


@pytest.mark.parametrize("angle", [0.0, 12.0, 33.3, 90.0, 137.0])
def test_finding_trace_a_six_metre_gate_depends_on_rounding(angle):
    # The default gate is 6.0 m wide and the default largest gap is 6.0 m: whether the gate is found depends on the
    # last bit of the numbers – found with the plan at 0 and 90 degrees, lost (5 walls, no opening, no room) at some
    # other angles. A gap of exactly `gap` should be in (the note: "gaps up to 6 m"), with a little tolerance.
    ws = W.rectangle(14, 9, 7.0, "flat", doors=False)
    ws.add_opening("wAB", 7.0, "gate")
    assert ws.openings[0].width == 6.0
    w2 = turned_ws(ws, angle)
    tr = T.walls_from_layer(T.lines_of(w2), "A-WALL")
    assert not trace_faults(w2, tr), trace_faults(w2, tr)


def test_finding_trace_joins_walls_across_a_recess():
    # UNSURE (the note's rule read to the letter gives this): a T-shaped building – the two walls (0,0)-(0,6)… on one
    # line with the stem's 4 m between them: the trace takes the stem's width as a door gap between two collinear
    # walls: 9 walls for 8, one false opening 4.3 m wide, 2 rooms for 1 and an "off_wall" problem. The faces of the
    # two walls turn the corner there (jamb lines 2.3 m long, not a wall's thickness) – that tells a recess from a door.
    ws = poly_ws(T_SHAPE)
    tr = T.walls_from_layer(T.lines_of(ws), "A-WALL")
    assert not trace_faults(ws, tr), trace_faults(ws, tr)


def test_finding_trace_closes_an_alley_between_two_buildings():
    # UNSURE, the same rule: two buildings in line, an alley 1.2 m wide between them. The end walls of the two are on
    # one line with 1.4 m between them: the trace makes a wall with a "door" across each end of the alley (2 walls and
    # 2 openings that are not there), and to_workshop() then has a third room.
    nodes = {"A": (0, 0), "B": (20, 0), "C": (20, 5), "D": (0, 5), "E": (0, 6.4), "F": (20, 6.4), "G": (20, 12),
             "H": (0, 12)}
    ws = mk(nodes, [("A", "B", 0.2), ("B", "C", 0.2), ("C", "D", 0.2), ("D", "A", 0.2),
                    ("E", "F", 0.2), ("F", "G", 0.2), ("G", "H", 0.2), ("H", "E", 0.2)])
    tr = T.walls_from_layer(T.lines_of(ws), "A-WALL")
    assert not trace_faults(ws, tr), trace_faults(ws, tr)
    assert len(tr.to_workshop().rooms) == 2


def test_finding_an_office_in_a_yard_has_inside_faces_outside():
    # UNSURE: an office (flat roof, eaves 3) standing free in a yard (a room with roof "open"): the office's outer
    # faces are dado / wall_in ("a wall's face in a room") and its flat roof gets no parapet (walls 3.0 high) – but
    # the yard has no roof: "the parapet where a flat roof meets outdoors", and rain falls on a lining. The same
    # office in the open (no yard walls round it) gets wall_out / plinth and its parapet.
    ws = island_ws("open", "flat")
    alone = island_ws("open", "flat")
    for wid in ("wAB", "wBC", "wCD", "wDA"):
        alone.remove_wall(wid, sync=False)
    alone.sync_rooms()
    assert W.wall_heights(alone)["wIJ"] == pytest.approx(3.0 + W.sizes(3.0).parapet)
    part = W.parts(ws)["wall wIJ"]                                        # I (5, 4) -> J (10, 4): its outside is -y
    nrm, area, cen = face_table(part)
    outside = {part.K[i] for i in range(len(part.N)) if nrm[i][1] < -0.999}
    assert {"wall_out"} <= outside <= {"wall_out", "plinth", "trim"}, f"the office's face to the yard is {sorted(outside)}"
    assert W.wall_heights(ws)["wIJ"] == pytest.approx(3.0 + W.sizes(3.0).parapet)
    # the coping ("trim") is at the parapet's top only
    low = [cen[i][2] for i in range(len(part.N)) if nrm[i][1] < -0.999 and part.K[i] == "trim"]
    assert all(z > 3.0 for z in low), low
    # the same office under the hall's roof is indoors: a lining, no parapet unless one is set
    under = island_ws("flat", "flat")
    part = W.parts(under)["wall wIJ"]
    nrm, area, cen = face_table(part)
    assert {part.K[i] for i in range(len(part.N)) if nrm[i][1] < -0.999} <= {"wall_in", "dado"}
    assert W.wall_heights(under)["wIJ"] <= 3.0 + W.sizes(3.0).roof + 1e-9


def test_finding_a_wall_ending_in_a_room_is_an_outdoor_wall():
    # UNSURE: a wall that starts on a wall of the room and ends in the middle of it (a screen wall; check's remark
    # "open_wall": "built as a wall on its own") is built 2.5 m high with wall_out / plinth faces, though it stands
    # in a roofed room: "wall_in = a wall's face in a room". An office in a hall gets wall_in on its outer faces.
    ws = dangling_ws()
    kinds = W.parts(ws)["wall wMN"].kinds()
    assert not kinds & {"wall_out", "plinth"}, f"the wall inside the room has {sorted(kinds)}"


def test_finding_gap_sentence_for_two_corners_at_one_place():
    # A new wall started exactly on corner A's place without taking that corner (M at the same point as A): check
    # says "The wall from M to N ends on the corner A without a corner there. Put a corner where they meet." – it
    # contradicts itself. The note's sentence for a loose end at a corner: "… ends 0.45 m from the corner Z – they
    # do not meet … Drag its end onto it." (at no distance: say "join the two corners" or the like).
    ws = rect()
    ws.nodes.update(M=(0.0, 0.0), N=(3.0, 3.0))
    ws.walls.append(W.Wall("wMN", "M", "N", 0.2))
    got = sentences(ws).get("gap", [])
    assert got and not any("on the corner A without a corner there" in s for s in got), got


def test_finding_short_wall_sentence_names_a_thickness_the_wall_does_not_have():
    # A wall 0.12 m thick and 0.15 m long: "… is only 0.15 m long – shorter than it is thick (0.20 m)". It is 0.12
    # thick; the 0.20 is the shortest wall the core builds, not its thickness.
    ws = rect()
    ws.nodes["M"] = (0.15, 0.0)
    ws.wall("wAB").a = "M"
    ws.walls.append(W.Wall("wAM", "A", "M", 0.12))
    got = sentences(ws).get("short_wall", [])
    assert got == ["The wall from A to M is only 0.15 m long – a wall is at least 0.20 m long. Remove it or move one "
                   "of its corners."], got
    # shorter than its own thickness: the sentence names the wall's real thickness
    ws = rect()
    ws.nodes["M"] = (0.25, 0.0)
    ws.wall("wAB").a = "M"
    ws.walls.append(W.Wall("wAM", "A", "M", 0.4))
    got = sentences(ws).get("short_wall", [])
    assert got and "0.40 m" in got[0] and "0.25 m" in got[0], got


def test_finding_snapper_calls_a_curved_walls_joints_crossings():
    # A curved wall is kept as straight pieces in the Snapper; where two pieces meet, "crossing" answers before
    # "wall" – the hint says "crossing" at points all along a curved wall where nothing crosses.
    ws = curved_ws(0.4)                                # the arc A -> B: radius 7.25 round (5, 5.25), below the chord
    sn = T.Snapper([], ws)
    half = math.asin(5 / 7.25)
    kinds = set()
    for f in np.linspace(-0.9, 0.9, 400):
        x, y = 5 + 7.25 * math.sin(f * half), 5.25 - 7.25 * math.cos(f * half)
        kinds.add(sn.snap((x, y), 0.03).kind)
    assert kinds <= {"wall"}, kinds


def test_finding_square_with_an_empty_list_of_directions():
    # along=[] (no wall drawn yet, a caller that always hands a list): IndexError out of square() and Snapper.snap()
    assert T.square((5.0, 0.1), (0.0, 0.0), along=[]) is not None
    assert T.Snapper([]).snap((5.0, 0.1), 0.3, last=(0.0, 0.0), along=[]).kind == "square"


def test_finding_five_walls_at_a_corner_give_a_face_with_a_corner_twice():
    # Five rooms round one corner, mono-pitch roofs (also 8 and 9 rooms): the top of one of the walls at the middle
    # corner is a face whose last two corners are the same point – a face with an edge of no length ("no degenerate
    # faces"; every other face of the 85 test workshops is clean).
    bad = []
    for n in (5, 8, 9):
        ws = spokes(n, eaves=5.0, roof="mono", pitch=10.0)
        assert not [p for p in W.check(ws) if p.stops]
        for detail in DETAILS:
            bad += [(n, detail, name, i, words) for name, p in W.parts(ws, detail).items() for i, words in bad_faces(p)]
    assert not bad, bad[:4]


def test_finding_a_groove_between_the_wall_and_a_steep_roof():
    # UNSURE (a matter of looks, no light comes through): the roof's underside is at eaves - 0.02 over the wall's
    # CENTRE line, the wall's inside face stops at the eaves. At the inside face the underside is (thickness / 2) x
    # tan(pitch) - 0.02 higher: nothing for a low roof (6 degrees, walls 0.3: the wall goes 4 mm into the roof), but
    # an open wedge along the top of every eaves wall and gable for a steep one – 6 cm here (40 degrees, walls 0.2),
    # 23 cm for 45 degrees on walls 0.5. The lining should go up to the underside of the roof.
    ws = rect(roof="pitched", pitch=40.0)
    parts = W.parts(ws, "simple")
    top = max(v[2] for v, k in zip(parts["wall wAB"].V, np.repeat(parts["wall wAB"].K, parts["wall wAB"].N))
              if k == "wall_in")
    under = min(500 * t for t, k, n in hits(parts["roof r1"], (5.0, 0.101, 0.0), (0, 0, 500.0)) if n[2] < 0)
    assert under - top < 0.01, f"the wall's inside face stops {(under - top) * 100:.1f} cm under the roof"


def test_finding_editing_helpers_do_not_all_refuse_in_words():
    # The note: the editing helpers "all refuse in words with WorkshopError". These do not:
    faults = []
    for label, call in (("add_wall with a thickness that is no number", lambda ws: ws.add_wall("A", "C", "thick")),
                        ("add_opening at a place that is no number", lambda ws: ws.add_opening("wAB", "x")),
                        ("add_node with text", lambda ws: ws.add_node("a", 1)),
                        ("add_wall with a setting that is none", lambda ws: ws.add_wall("A", "C", 0.2, colour="red")),
                        ("add_opening with a setting that is none",
                         lambda ws: ws.add_opening("wAB", 2.0, "door", colour="red")),
                        ("remove_node of a corner that is not there", lambda ws: ws.remove_node("Z")),
                        ("add_wall with the id of another wall", lambda ws: ws.add_wall("A", "C", 0.2, id="wAB")),
                        ("add_opening with the id of a wall", lambda ws: ws.add_opening("wAB", 2.0, "door", id="wAB")),
                        ("move_node to a place that is no number", lambda ws: ws.move_node("A", float("nan"), 0.0)),
                        ("add_node at a place that is no number", lambda ws: ws.add_node(float("nan"), 1.0))):
        ws = rect()
        try:
            call(ws)
        except W.WorkshopError:
            continue
        except Exception as e:                                           # noqa: BLE001
            faults.append(f"{label}: {type(e).__name__}")
            continue
        try:                                                             # taken: then it must still be a workshop
            assert W.from_data(json.loads(json.dumps(W.to_data(ws)))) == ws
        except Exception as e:                                           # noqa: BLE001
            faults.append(f"{label}: taken, and the workshop can no longer be saved and read back "
                          f"({type(e).__name__})" if label != "remove_node of a corner that is not there" else
                          f"{label}: {type(e).__name__}")
            continue
        if label == "remove_node of a corner that is not there":
            faults.append(f"{label}: nothing said")
    assert not faults, faults


def test_finding_not_a_number_set_from_code():
    # from_data refuses NaN, but the tab sets values on the objects: (1) an opening whose place is NaN is left out
    # and check says nothing; (2) eaves NaN / infinite: check says "eaves", and parts(problems=[]) hands out roof,
    # column and wall parts with NaN in their points instead of leaving them out and naming them; (3) eaves None or
    # text: check raises TypeError ("check never raises").
    faults = []
    ws = rect()
    with pytest.raises(W.WorkshopError):                                  # the helper refuses it in words
        ws.add_opening("wAB", float("nan"))
    ws.openings.append(W.Opening("o1", "wAB", float("nan")))              # … set straight on the objects
    if not W.check(ws) and "opening o1 frame" not in W.parts(ws, problems=[]):
        faults.append("an opening at NaN: not built, and check has no problem")
    for value in (float("nan"), float("inf")):
        ws = rect(eaves=value)
        problems = []
        got = W.parts(ws, problems=problems)
        nan = [n for n, p in got.items() if not np.isfinite(np.asarray(p.V, float)).all()]
        if nan:
            faults.append(f"eaves {value}: parts with points that are no numbers: {nan}")
    for value in (None, "high"):
        try:
            W.check(rect(eaves=value))
        except Exception as e:                                           # noqa: BLE001
            faults.append(f"eaves {value!r}: check raises {type(e).__name__}")
    assert not faults, faults


# ---------------------------------------------------------------------------------------------------------------
# Round 2 – faults found after the fixes of commit 4a7520e3. Each test fails for the fault its comment names.
# ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("roofs", [("flat", "flat"), ("pitched", "flat")])
def test_finding2_an_inner_room_higher_than_its_hall(roofs):
    # An office that stands free in a hall and is HIGHER than the hall (hall eaves 4, office eaves 6). check() has
    # no problem with it, and the build then (1) runs the hall's roof slab straight through the office – a ceiling
    # at 4.0 m in the middle of the 6 m room –, (2) gives the office's walls above the hall's roof the inside lining
    # (wall_in) on their outdoor side, and (3) gives its flat roof no parapet though it stands above everything.
    # Either the build cuts the hall's roof round the office and treats the part above it as outdoors, or check()
    # says in words that a room inside a room cannot be higher.
    ws = island_ws(*roofs)
    ws.room("hall").eaves, ws.room("office").eaves = 4.0, 6.0
    problems = W.check(ws)
    if any(p.stops for p in problems) or any("office" in str(p.where) or "Office" in p.sentence() for p in problems):
        return                                                            # said in words: fine as well
    faults = []
    for detail in DETAILS:
        parts = W.parts(ws, detail)
        roofs_ = joined(parts, ("roof ",))
        through = [(round(0.2 + 12 * t, 3), k) for t, k, _n in hits(roofs_, (7.5, 6.0, 0.2), (0, 0, 12.0))
                   if 0.2 + 12 * t < 5.9]
        if through:
            faults.append(f"{detail}: a roof inside the office, below its own: {through}")
        if roofs[0] == "flat":
            shell = joined(parts, ("wall ", "node "))
            first = hits(shell, (7.5, 1.0, 5.0), (0, 6.0, 0))               # outdoors, above the hall's roof
            if first and first[0][1] not in ("wall_out", "trim", "plinth"):
                faults.append(f"{detail}: the office wall above the hall's roof looks outdoors with {first[0][1]}")
    assert not faults, faults


def _backs(ws, node, detail, n=300, seed=1, r=0.6):
    """Lines from far outdoors towards a corner whose FIRST face is met from behind: a hole one looks into."""
    rng = random.Random(seed)
    shell = joined(W.parts(ws, detail), ("wall ", "node ", "roof ", "floor "))
    zmax = float(np.asarray(shell.V, float).reshape(-1, 3)[:, 2].max())
    x, y = ws.nodes[node]
    out = []
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        cx, cy, cz = x + rng.uniform(-r, r), y + rng.uniform(-r, r), rng.uniform(0.05, zmax + 0.1)
        p = (cx + 80 * math.cos(a), cy + 80 * math.sin(a), rng.uniform(0.3, zmax + 6.0))
        d = tuple(1.5 * (q - s) for q, s in zip((cx, cy, cz), p))
        h = hits(shell, p, d)
        if h and float(np.dot(h[0][2], d)) > 1e-9 and not (len(h) > 1 and abs(h[1][0] - h[0][0]) < 1e-7):
            out.append((tuple(round(p[i] + d[i] * h[0][0], 3) for i in range(3)), h[0][1]))
    return out


def test_finding2_a_hole_at_a_sharp_corner_between_walls_of_different_heights():
    # Older than round 2 (the code before the fixes does the same). Two walls leave corner A 13 degrees apart;
    # check() only remarks "sharp … their ends are cut square". The low room (eaves 3) lies between them, the high
    # room (eaves 5) beside it. The high wall E–A has NO end face at A: its end is hidden inside the low wall A–B
    # only up to that wall's top. Above it (z about 3.4 … 4.6) one looks from outdoors into the open end of the wall
    # and sees its faces from behind – a hole in the corner. The same workshop with both rooms 5 m high is closed.
    def sliver(low, high):
        y = 10 * math.tan(math.radians(13))
        ws = mk({"A": (0, 0), "B": (10, 0), "C": (10, y), "D": (10, 8), "E": (0, 8)},
                [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"), ("E", "A"), ("A", "C", 0.2)])
        for r in ws.rooms:
            r.eaves = low if "B" in r.nodes else high
        return ws

    assert not any(p.stops for p in W.check(sliver(3.0, 5.0)))
    assert not _backs(sliver(5.0, 5.0), "A", "simple"), "my own check: the corner with equal heights is closed"
    faults = {d: _backs(sliver(3.0, 5.0), "A", d) for d in DETAILS}
    assert not any(faults.values()), {d: (len(f), f[:3]) for d, f in faults.items()}


def test_finding2_ids_and_lists_set_from_code_never_raise():
    # Decision 6: values set straight on the objects never raise – check() names them, parts() builds with a safe
    # value. That holds for every setting of the settings table, but not for what lies outside it: an id that
    # cannot be a dictionary key, a list that is no list, a thing in a list that is no Wall / Room. parts() and
    # part_names() then raise TypeError / AttributeError / KeyError (low: only code can do this, never the tab's
    # fields – but "broken" was meant as the last net).
    def cases():
        for bad_id in ([], {}):
            ws = rect(); ws.walls[0].id = bad_id; yield f"wall.id = {bad_id!r}", ws
            ws = rect(); ws.rooms[0].id = bad_id; yield f"room.id = {bad_id!r}", ws
        for name in ("walls", "rooms", "openings", "columns"):
            ws = rect(); setattr(ws, name, None); yield f"ws.{name} = None", ws
            ws = rect(); getattr(ws, name).append(None); yield f"None in ws.{name}", ws
            ws = rect(); getattr(ws, name).append(2.5); yield f"2.5 in ws.{name}", ws

    faults = []
    for label, ws in cases():
        for what, call in (("check", lambda: W.check(ws)), ("parts", lambda: W.parts(ws, problems=[])),
                           ("part_names", lambda: W.part_names(ws))):
            try:
                with time_box(5):
                    call()
            except Exception as e:                                       # noqa: BLE001
                faults.append(f"{label}: {what} raises {type(e).__name__}")
    assert not faults, faults


def _cut_at(segs, points):
    """The plan lines, each cut in two where it passes through one of the points."""
    out = []
    for layer, x0, y0, x1, y1 in segs:
        L, ts = math.hypot(x1 - x0, y1 - y0), []
        for px, py in points:
            t = ((px - x0) * (x1 - x0) + (py - y0) * (y1 - y0)) / (L * L)
            if 1e-6 < t < 1 - 1e-6 and math.hypot(x0 + (x1 - x0) * t - px, y0 + (y1 - y0) * t - py) < 1e-6:
                ts.append(t)
        ts = [0.0] + sorted(ts) + [1.0]
        out += [(layer, x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)
                for a, b in zip(ts, ts[1:])]
    return out


def test_finding2_trace_a_wall_whose_two_piers_have_a_face_in_two_pieces_is_lost():
    # CAD plans often have a face drawn as several collinear lines (a line broken at a dimension point). An L-shaped
    # building; wall E–F (6 m) has a 4.4 m door in its middle, so two piers of 0.8 m. With the OUTER face of each
    # pier in two pieces (0.70 + 0.25 m and 0.49 + 0.46 m – all well above the 0.1 m a piece needs), the whole wall
    # E–F is not found and its neighbours D–E and F–A stop 0.15 m short of their corners. One of the two cuts alone
    # traces right, and so do the whole lines. Collinear touching pieces should be joined before pairing faces.
    ws = fresh("L flat")
    ws.openings = [o for o in ws.openings if o.sill < 1e-6]
    segs = T.lines_of(ws)
    assert not trace_faults(ws, T.walls_from_layer(segs))
    for one in ((0.5543, 10.15), (5.6918, 10.15)):
        assert not trace_faults(ws, T.walls_from_layer(_cut_at(segs, [one])))
    cut = _cut_at(segs, [(0.5543, 10.15), (5.6918, 10.15)])
    assert len(cut) == len(segs) + 2
    assert not trace_faults(ws, T.walls_from_layer(cut)), trace_faults(ws, T.walls_from_layer(cut))


def test_finding2_trace_a_short_piece_of_a_face_beside_a_door_makes_the_door_wider():
    # A face line broken 6 cm before a door's jamb (pieces of 0.94 m and 0.06 m, touching, collinear): the short
    # piece is thrown away instead of being joined to its neighbour, so the door gap is read 1.06 m wide and 3 cm
    # off its place. The same with the cut 0.3 m from the jamb traces right. (Less serious: 0.1 m is the stated
    # least piece – but these pieces touch a longer piece of the same line.)
    ws = W.rectangle(10, 8)
    ws.openings = []
    ws.add_opening("wAB", 8.5, width=1.0, kind="door")                    # jambs at x = 8 and 9, a pier of 1 m to B
    segs = T.lines_of(ws)
    assert not trace_faults(ws, T.walls_from_layer(segs))
    assert not trace_faults(ws, T.walls_from_layer(_cut_at(segs, [(9.3, -0.15)])))
    tr = T.walls_from_layer(_cut_at(segs, [(9.06, -0.15)]))
    assert not trace_faults(ws, tr), (trace_faults(ws, tr), tr.openings)
