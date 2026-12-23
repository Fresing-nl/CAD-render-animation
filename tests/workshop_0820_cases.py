"""Task 0820a: the halls, the closed-shell test and the face test its test files share (not a test file)."""

import math
import random

import numpy as np

from fresing_render.core import workshop as W
from fresing_render.core import workshop_roofs as R

import test_workshop_independent as I

NEW = tuple(R.KINDS)
PITCH = {"barrel": 35.0, "hipped": 20.0, "monitor": 8.0, "butterfly": 6.0, "uneven": 25.0, "pitched": 10.0}


def hall(roof="barrel", w=30.0, d=18.0, eaves=7.0, pitch=None, **room):
    ws = W.rectangle(w, d, eaves, roof, PITCH.get(roof, 6.0) if pitch is None else pitch)
    for k, v in room.items():
        assert hasattr(ws.rooms[0], k), k
        setattr(ws.rooms[0], k, v)
    return ws


def variants() -> dict:
    """{name: workshop}: every new roof, one span and several, the ridge both ways and at an angle, L and T rooms,
    a lower room beside it, a room inside."""
    out = {}
    for roof in NEW + ("pitched",):
        for spans in ((1, 3) if roof in R.SPANNED else (1,)):
            for ridge in ("long", "short", 25.0):
                out[f"{roof} x{spans} {ridge}"] = hall(roof, spans=spans, ridge=ridge)
        for name, shape in (("L", I.L_SHAPE), ("T", I.T_SHAPE)):
            out[f"{roof} {name}"] = I.poly_ws(shape, roof=roof, pitch=PITCH[roof], eaves=5.0,
                                              spans=2 if roof in R.SPANNED else 1, roof_lights=1)
        ws = W.example()
        ws.room("hall").roof, ws.room("hall").pitch = roof, PITCH[roof]
        ws.room("shop").roof, ws.room("shop").pitch = "hipped", 15.0
        out[f"{roof} beside"] = ws
    out["uneven quarter flipped"] = hall("uneven", ridge_at="quarter", saw_flip=True, spans=2)
    return out


def leaks(ws, rng, tries=60, detail="simple", reach=1000.0) -> list:
    """Lines from points inside every roofed room that leave the building without meeting a wall, the roof or the
    floor (the openings taken out)."""
    ws.openings = []
    parts = W.parts(ws, detail)
    infos = W.layout(ws)
    shell = I.joined(parts, ("wall ", "node ", "roof ", "floor "))
    bad = []
    groups = [(P, *_plane(P)) for _i, P, _u in I._groups(shell)]
    for ri in infos:
        if ri.room.roof == "open":
            continue
        xs, ys = [q[0] for q in ri.outline], [q[1] for q in ri.outline]
        for _ in range(3):
            for _ in range(300):
                x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
                if I.room_at(infos, x, y) is ri and min(I.poly_dist(r.outline, x, y) for r in infos) > 0.6:
                    break
            else:
                break
            p = np.array((x, y, ri.room.level + rng.uniform(0.3, max(ri.room.eaves - 0.3, 0.4))))
            for _ in range(tries // 3):
                v = np.array([rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0.2, 0.6)])
                v *= reach / np.linalg.norm(v)
                if not _meets(groups, p, v):
                    bad.append((ri.room.id, tuple(np.round(p, 2)), tuple(np.round(v / reach, 3))))
    return bad


def _plane(P):
    Q = P - P.mean(axis=1, keepdims=True)
    nv = np.cross(Q, np.roll(Q, -1, axis=1)).sum(axis=1)
    return nv / np.maximum(np.linalg.norm(nv, axis=1), 1e-300)[:, None], np.roll(P, -1, axis=1) - P


def _meets(groups, o, d) -> bool:
    for P, n, e in groups:
        den = n @ d
        ok = np.abs(den) > 1e-12
        t = np.where(ok, ((P[:, 0, :] - o) * n).sum(axis=1) / np.where(ok, den, 1.0), -1.0)
        x = o + t[:, None] * d
        inside = ((np.cross(e, x[:, None, :] - P) * n[:, None, :]).sum(axis=2) >= -1e-9).all(axis=1)
        if (ok & (t >= 0) & (t <= 1) & inside).any():
            return True
    return False


def bad_parts(ws, detail="full") -> list:
    """(part, face, words) of every face that is not flat, convex, finite, with UVs in metres."""
    return [(n, i, w) for n, p in W.parts(ws, detail).items() for i, w in I.bad_faces(p)]


def costs(ws, name) -> tuple:
    p = W.parts(ws, "full", only=[name])
    return sum(q.tris() for q in p.values())


def random_hall(rng: random.Random):
    """Any hall: a random outline, roof, steel, spans, gutters, columns, lamps."""
    k = rng.random()
    if k < 0.5:
        w, d = rng.uniform(3, 90), rng.uniform(3, 60)
        a = rng.uniform(0, math.pi)
        c, s = math.cos(a), math.sin(a)
        pts = [(x * c - y * s, x * s + y * c) for x, y in ((0, 0), (w, 0), (w, d), (0, d))]
    elif k < 0.75:
        pts = I.rand_convex(rng, rng.randint(4, 9), rng.uniform(5, 30))
    else:
        pts = I.rand_star(rng, rng.randint(5, 9), rng.uniform(8, 30))
    if len(pts) < 3:
        pts = [(0, 0), (12, 0), (12, 9), (0, 9)]
    roof = rng.choice(NEW + ("pitched",))
    lo, hi = W.PITCH_RANGE[roof]
    ws = I.poly_ws(pts, roof=roof, pitch=rng.uniform(lo, hi), eaves=rng.uniform(2.5, 16.0),
                   ridge=rng.choice(("long", "short", rng.uniform(-90, 90))), spans=rng.randint(1, 5),
                   ridge_at=rng.choice(W.RIDGES_AT), saw_flip=rng.random() < 0.5, glazing=rng.uniform(60, 85),
                   gutters=rng.choice(W.GUTTERS), roof_lights=rng.randint(0, 3), steel=rng.choice(W.STEELS),
                   columns=rng.choice(W.COLUMN_LAYOUTS), lamps=rng.choice(W.LAMP_KINDS),
                   level=rng.choice((0.0, 1.2)))
    return ws
