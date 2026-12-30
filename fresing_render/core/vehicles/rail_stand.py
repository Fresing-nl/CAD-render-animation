"""Where a train of the vehicle page stands, and wagons left in a yard (task 0905g; no Blender).

``on_ground(whole)`` = each vehicle's place along a straight line; ``on_track(worked, whole, track, m, way)`` = each one's place with the front of the first at the metre ``m``
of a track of the net, on both its bogies in bends and through turnouts (``core/rail_pose.py``). ``sidings`` / ``beside`` = lines wagons can stand on; ``wagons`` = the cuts on them,
at random. A place is a 4 x 4 matrix: x to the vehicle's own front, z up, 0 on the rails.
"""
from __future__ import annotations

import math

import numpy as np

from .. import rail_pose as RP
from . import many as M, train_row as R, train_uses as U
from .spec import draw

USES = ("yard", "side", "port", "industry", "workshop")          # tracks wagons are left on
FREE = 3.0                                                       # m kept free at a track's end
CLEAR = 12.0                                                     # m kept free behind a turnout's end: a train beside it has to pass
NEAR = 2.5                                                       # m from a track's middle: a train goes on it
STANDARD = 1.435


def _matrix(place, axes) -> np.ndarray:
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = axes, place
    return m


def on_ground(whole: dict) -> list:
    """[4 x 4] to the first vehicle's middle, the train looking along +x."""
    turned = np.diag([-1.0, -1.0, 1.0])
    return [_matrix((x, 0.0, 0.0), turned if t else np.eye(3)) for _sp, x, t in R.placed(whole)]


def nearest(worked, x: float, y: float, reach: float = NEAR):
    """(track, metre, distance) of the track under this place, None."""
    best = None
    for t in worked.tracks.values():
        P = _middle(t)
        s, d = M.Line(P).nearest((x, y))
        if d < (best[2] if best else reach):
            best = t.id, s * t.length / max(M.Line(P).length, 1e-9), d
    return best


def _middle(t) -> np.ndarray:
    """The track's middle line, a point every few metres (kept with the track)."""
    if getattr(t, "_fr_xy", None) is None:
        t._fr_xy = np.asarray(t.at(np.linspace(0.0, t.length, max(2, int(t.length / 4.0) + 2))).mid)[:, :2]
    return t._fr_xy


def on_track(worked, whole: dict, track: str, m: float, way: int = 1) -> tuple:
    """([4 x 4 of each vehicle], metres of it that stand beyond the end of the tracks)."""
    t = worked.tracks[track]
    m = float(np.clip(m, 0.0, t.length))
    line = RP.Line(worked, [(track, m - way * min(1.0, m if way > 0 else t.length - m), m, way)], -min(1.0, m if way > 0 else t.length - m))
    train = RP.of_row(R.row_of(whole))
    line.reach(-train.length, 0.0)
    st = RP.Stood(train, line, 0.0)
    out = []
    for k in range(len(train.vehicles)):
        p, a = st.body(k)
        out.append(_matrix(p[0], a[0]))
    return out, float(max(0.0, line.first + train.length))


def front(worked, whole: dict, x: float, y: float, z_turn: float) -> tuple | None:
    """(track, metre of the train's front, way) for a train whose first vehicle has its middle here and looks about that way; None: no track here."""
    got = nearest(worked, x, y)
    if got is None or abs(worked.tracks[got[0]].gauge - STANDARD) > .01:
        return None
    a = np.asarray(worked.tracks[got[0]].at(np.array([got[1]])).ahead)[0]
    way = 1 if a[0] * math.cos(z_turn) + a[1] * math.sin(z_turn) >= 0 else -1
    return got[0], got[1] + way * R.row_of(whole).cars[0].lay.length / 2, way


# --------------------------------------------------------------------------------------------- wagons in a yard
def sidings(worked) -> list:
    """[(name, metres free, a function: (whole, metres from the free part's start) -> places)] of the tracks wagons are left on."""
    out = []
    for t in worked.tracks.values():
        if t.use.id not in USES or "/" in t.id or t.closed or abs(t.gauge - STANDARD) > .01:
            continue
        a, b = (lead + CLEAR if lead > 0 else FREE for lead in t.lead)
        if t.length - a - b > 12.0:
            out.append((t.id, t.length - a - b, lambda whole, at, i=t.id, a=a: on_track(worked, whole, i, a + at + R.row_of(whole).length, 1)[0]))
    return out


def beside(p, q, tracks: int, apart: float, other_side: bool = False) -> list:
    """The same for straight lines on the ground: the first from ``p`` to ``q``, the others beside it, on its left (or its right). Their places are level, at height 0."""
    p, q = np.asarray(p, float)[:2], np.asarray(q, float)[:2]
    long = float(np.linalg.norm(q - p))
    if long < 5.0:
        return []
    u = (q - p) / long
    n = np.array([-u[1], u[0]]) * (-1.0 if other_side else 1.0)
    turn = np.column_stack([(*u, 0.0), (-u[1], u[0], 0.0), (0.0, 0.0, 1.0)])

    def line(k):
        def places(whole, at):
            x0 = at + R.row_of(whole).length - R.row_of(whole).cars[0].lay.length / 2
            return [_matrix((*(p + n * k * apart + u * x0), 0.0), turn) @ m for m in on_ground(whole)]
        return places
    return [(f"{k + 1}", long, line(k)) for k in range(int(tracks))]


def wagons(a: dict, lines: list) -> tuple:
    """(``many.Put``s with their ``frame``, words): one or two cuts of wagons on as many of the lines as ``filled`` says."""
    out, seed = [], a["seed"]
    take = sorted(range(len(lines)), key=lambda k: draw(seed, "taken", k))[:max(1, math.ceil(a["filled"] * len(lines) - 1e-9))] if lines else []
    for k in sorted(take):
        name, room, places = lines[k]
        at, n = room * .25 * draw(seed, name, "from"), 0
        for c in range(2):
            left = room - at
            whole = U.cut(f"{seed} {name} {c}", left * (.55 + .45 * draw(seed, name, "long", c)), a["wagons"]) if left > 8.0 else None
            if whole is None:
                break
            for whole_car, m in zip(R.cars(whole), places(whole, at)):
                if len(out) >= M.MOST:
                    return out, [f"Stopped at {M.MOST} wagons"]
                out.append(M.Put(10000 * k + n, {**whole_car["v"], "state": M.PARKED}, float(m[0, 3]), float(m[1, 3]), math.atan2(m[1, 0], m[0, 0]), m))
                n += 1
            at += R.row_of(whole).length + 6.0 + 25.0 * draw(seed, name, "between", c)
    return out, [] if out else ["These tracks are too short for a wagon"]
