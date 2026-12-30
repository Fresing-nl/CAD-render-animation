"""The arm of a straight boom lift (task 0891d): one long boom of two to four sections on a pin high over the counterweight, then the level head, the jib and the basket
(``lift_turntable.front_end``). Numbers: ``lift_turntable.LOOKS``, sources in ``tasks/0891/REF-boom-lifts.md``."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Move, Ram, Rig
from ..machine_frame import Arm
from . import lift_services as S, lift_turntable as T
from .lift_bent import ASKS


def rig(v, base) -> Rig:
    P = T.stood(v)
    s = P.s
    pin = (round(v.arm[0], 5), 0.0, round(v.arm[2], 5))
    nodes, puts, last, tip = T.sections(s, P.name, pin, base, lambda p, at: p["raise"], lambda p: p["extend"])
    along, down = T.lift_pin(s)
    rams = [Ram("raise", "Lifting cylinder", (base, (round(P.x(s.foot[0]), 5), 0.0, round(P.z(s.foot[1]), 5))), ("boom", (pin[0] + along, 0.0, pin[2] - down)), T.ram_r(s))]
    rams.append(T.push(s, pin))
    p3, lines = S.tracks(s, pin)
    root, behind = T.mast_ports(P, pin, v.ring[2])
    G = S.layout(s)["root"]
    lines += [S.tied("boom_hose", "Hoses to the boom", base, (base, root), (-.5, 0, 1), ("boom", (pin[0] + G[0], G[1], pin[2] + s.u)), (-1, 0, 0), .010, 1.10), *T.push_hose(s, base, pin, behind)]
    moves = [Move("raise", "Boom at", P.low, s.most, "°", .5, P.stow), Move("extend", "Boom out", 0.0, s.out, "m", .05)]
    steer, more = T.steering(v)
    out = Rig(moves, nodes, [*puts, *p3, *steer], [*rams, *more], lines, None, [*(("boom", (pin[0] - s.back, 0.0, pin[2] + s.u + e * s.h / 2)) for e in (1, -1))])
    return out.add(T.front_end(s, P.name, last, tip, lambda p: p["raise"], T.level_at(s, tip), P.low, s.most))


_KEPT: dict = {}


def kept(v):
    k = v.key()
    if k not in _KEPT:
        while len(_KEPT) > 40:
            _KEPT.pop(next(iter(_KEPT)))
        _KEPT[k] = rig(v, "body")
    return _KEPT[k]


def reach(v, pose) -> float:
    """How far the basket's outer corners are from the middle of the ring."""
    r = kept(v)
    s = r.solve(pose)
    C = np.array([s.at(n, a) for n, a in r.feels])
    return float(np.hypot(C[:, 0] - v.ring[0], C[:, 1]).max())


def poses(v, pose):
    P = T.stood(v)
    if T.in_itself(kept(v), pose, T.boxes(P)):
        return [("The basket would stand in the machine's own hoods: raise the boom or slide it out", ("to_raise", "to_extend", "to_jib", "to_turn"))]
    most = P.s.out_most
    if most and pose.get("extend", 0.0) > .01:
        have = reach(v, {**pose, "turn": 0.0})
        if have > most + .35:                                                # (the basket's corner stands a little further out than its middle)
            return [(f"The basket would be {have:.1f} m out, and this one goes {most:.1f} m out at most: lift the boom higher or pull it in", ("to_raise", "to_extend", "to_jib"))]
    return []


def work(v):
    """Only the big one's axles slide out."""
    if v.run == "lift_wide" and T.LOOKS[v.look].axles != "slide":
        return {}, [("Only the 40 m one has axles that slide out: take four wheels", ("run", "size"))]
    return {}, []


MOVES = (Move("raise", "Boom at", -18.0, 76.0, "°", .5), Move("extend", "Boom out", 0.0, 24.0, "m", .05), T.JIB, T.TURN)
MODULE = Arm("lift_straight", "Straight boom", None, asks=ASKS, work=work, rig=rig, moves=MOVES, head="deck", gives=("lifts_people",), high=lambda v: v.top, poses=poses,
             stands={"half": {"raise": .45, "extend": 0.0, "jib": .45}, "up": {"raise": 1.0, "extend": 1.0, "jib": 1.0}, "out": {"raise": .68, "extend": 1.0, "jib": .42}})
