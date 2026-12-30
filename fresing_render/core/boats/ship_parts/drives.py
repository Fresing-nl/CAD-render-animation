"""What drives her (task 0890a): propellers with rudders, pods, thrusters that turn round, water jets. ``v.spots`` = where the hull has room for them."""
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K
from ...vehicles.kit import rbox, revolve
from ..model import Model, Move
from ..ship_frame import Drive, Number

G = "Drive"


def _names(spots):
    if len(spots) == 2 and spots[0][1] > 0 > spots[1][1]:
        return ["p", "s"]
    return ["m"] if len(spots) == 1 else [f"{'p' if y > 0 else 's' if y < 0 else 'm'}{k + 1}" for k, (_x, y, *_q) in enumerate(spots)]


def _screws(v):
    parts, moves = [], {}
    for n, (x, y, z, r, top) in zip(_names(v.spots), v.spots):
        got, mv = F.propeller((x, y, z), r, 4 if r < 3 else 5, "prop_" + n, hand=1 if y >= 0 else -1)
        parts += got
        moves.update(mv)
        parts.append(F.cyl("STERN TUBE", "hull", (x + .28 * r, y, z), (x + 3.2 * r, y, z), .24 * r, 9 if K.light() else 20, r2=.34 * r))
        parts.append(rbox("BRACKET", "hull", (.9 * r, .16 * r, max(.1, top - z + .3 * r)), (x + 1.2 * r, y, z + (top - z + .3 * r) / 2), .05 * r, 1))
        h = top - z + .92 * r
        got, mv = F.rudder((x - 1.25 * r, y, top + .02), h, 1.45 * r, .22 * r, "rudder_" + n)
        for p in got:
            if p.name == "RUDDER STOCK":                               # as thick as her size asks for
                p.V = (p.V - [x - 1.25 * r, y, top]) * [max(1, 2.5 * r), max(1, 2.5 * r), 2.0] + [x - 1.25 * r, y, top]
        parts += got
        moves.update(mv)
    for p in parts:                                                    # always in the paint for under water, also where a ship without cargo shows them
        p.mat = "belly" if p.mat == "hull" else p.mat
    return Model(parts, moves=moves)


def _hangs(v, ring):
    """Under the hull on a leg that turns: a pod with its propeller in front (towards the bow it pulls), or a thruster in a ring."""
    parts, moves = [], {}
    for n, (x, y, z, r, top) in zip(_names(v.spots), v.spots):
        a = ("thruster_" if ring else "pod_") + n
        got = [F.cyl("LEG", "hull", (0, 0, top - z + .25 * r), (0, 0, .2 * r), .55 * r if not ring else .34 * r, 10 if K.light() else 24, r2=.34 * r if not ring else .26 * r),
               F.outward(revolve("POD", "hull", [(0, -1.25 * r), (.18 * r, -1.1 * r), (.36 * r, -.5 * r), (.38 * r, .35 * r), (.24 * r, .8 * r), (0, .8 * r)], 10 if K.light() else 28, "x", 40)),
               F.cyl("LEG RING", "gear", (0, 0, top - z - .05 * r), (0, 0, top - z + .1 * r), .72 * r, 12 if K.light() else 30)]
        parts += [p.moved(t=(x, y, z), node=a) for p in got]
        s = -1 if ring else 1                                           # (the ring stands aft, the pod's propeller in front)
        q, mv = F.propeller((x + s * .92 * r, y, z), r * (.95 if ring else 1), 4, a + "_prop", hand=1 if y >= 0 else -1)
        parts += q
        moves[a] = Move((x, y, z), (0, 0, 1), "turn", -180, 180, title="Thruster" if ring else "Pod")
        moves[a + "_prop"] = Move(mv[a + "_prop"].at, mv[a + "_prop"].axis, free=True, on=a, title=mv[a + "_prop"].title)
        if ring:
            parts += [p.moved(node=a) for p in F.nozzle((x - .92 * r, y, z), r * 1.0, r * .85)]
    return PL.trimmed(Model(parts, moves=moves))


def _jets(v):
    parts, moves = [], {}
    for n, (x, y, z, r, _top) in zip(_names(v.spots), v.spots):
        got, mv = F.jet((x, y, z), r, "jet_" + n, 3 * r)
        parts += got
        moves.update(mv)
    return Model(parts, moves=moves)


def _rooms(back, fore, up=.8, wide=1.12):
    """``up`` = half as broad as this the leg, the bracket or the stock goes on up into the hull."""
    return lambda v: tuple(q for x, y, z, r, top in v.spots for q in ((x - back * r, x + fore * r, y - wide * r, y + wide * r, z - (wide - .07) * r, z + r),
                                                                      *(((x - back * r, x + fore * r, y - up * r, y + up * r, z + r, top + .3 * r),) if up else ())))


def _t(v):
    return sum(1.1 * r ** 3 + 2 * r for _x, _y, _z, r, _t in v.spots)


def _count(lo, hi):
    return Number("count", "How many", lo, hi, 1, "", True, G)


MODULES = (
    Drive("screws", "Propellers and rudders", _screws, fields=(_count(1, 4),), asks=("spots",), what="prop", count=lambda v: int(v.count), auto={"count": lambda f: 1 if f["beam"] / f["draught"] < 4 else 2}, rooms=_rooms(2.4, 3.2), mass=_t, ships=(12, 500), high=lambda v: .01),
    Drive("pods", "Pods", lambda v: _hangs(v, False), weight=.4, fields=(_count(1, 4),), asks=("spots",), what="pod", count=lambda v: int(v.count), auto={"count": lambda f: 2}, rooms=_rooms(1.5, 1.5), mass=_t, ships=(50, 400), high=lambda v: .01),
    Drive("thrusters", "Thrusters that turn round", lambda v: _hangs(v, True), weight=.6, fields=(_count(1, 8),), asks=("spots",), what="pod", count=lambda v: int(v.count), auto={"count": lambda f: 2}, rooms=_rooms(1.9, 1.4, wide=1.25), mass=_t, ships=(20, 300),
          high=lambda v: .01),
    Drive("jets", "Water jets", _jets, weight=.2, fields=(_count(2, 4),), asks=("spots",), what="jet", count=lambda v: int(v.count), auto={"count": lambda f: 2}, rooms=lambda v: tuple((x - 3.4 * r, x + .05, y - 1.5 * r, y + 1.5 * r, z - 1.5 * r, z + 1.5 * r) for x, y, z, r, _t in v.spots), mass=_t, ships=(8, 130), high=lambda v: .01),
)
