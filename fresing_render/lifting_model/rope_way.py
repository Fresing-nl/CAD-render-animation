"""The hoist rope's way from the winch to the head sheaves (task 0833e): over which rollers, and between which angles it
lies on each. Plain NumPy.

A layout (``classes``) puts the rollers where the rope is clear of the steel: ``pts["rollers"]`` = rows ``{"name", "joint",
"at": (x, z), "r": the rope's middle round it, "y": across}`` in the CAD pose, the lead's way from the winch to the head;
``pts["head_joint"]`` = the joint that carries the head sheaves. Every roller rides on its joint, so the line from one to
the next turns against both while the boom moves; built-ins store axle positions and wrap sides. The live drawing works out
the two contacts from them. Custom layouts keep the previous averaged arcs.

Angles: in the x-z plane from +x towards +z, degrees; the rope runs clockwise (over the rollers' upper side, down at +x)."""

from __future__ import annotations

import itertools
import math

import numpy as np

from . import classes as C

ONTO = 45.0                   # degrees of the lead sheave's arc that stay plumb; the rest turns with the boom


def touch(c1, r1: float, c2, r2: float) -> float:
    """The angle (rad) at which a line touches two circles it passes on the same side, running clockwise from 1 to 2."""
    dx, dz = float(c2[0] - c1[0]), float(c2[1] - c1[1])
    return math.atan2(dz, dx) + math.acos(max(-1.0, min(1.0, (r1 - r2) / max(math.hypot(dx, dz), 1e-9))))


def _turn(M) -> float:
    """How far a motion turns in the x-z plane (rad, x towards z)."""
    return math.atan2(M[2, 0], M[0, 0])


def poses(c, L) -> list:
    """Joint values over the whole range of the boom."""
    lim = {j["name"]: j.get("limits") for j in L.joints}
    lead = {"AT": (("Luff", 10), ("Telescope", 3)), "CC": (("Luff", 9), ("Jib", 7)),
            "KB": (("Main boom", 6), ("Knuckle", 7), ("Extension", 3))}[c.kind]
    lead = [(n, k) for n, k in lead if lim.get(n)]
    return [dict(zip([n for n, _k in lead], v)) for v in itertools.product(*[np.linspace(*lim[n], k) for n, k in lead])]


def way(c, L, drum: dict, head_r: float) -> dict:
    """``{"guides": [...], "onto": deg, "leave": deg}`` for the crane's file (``equipment.reeving``), or {} when the layout
    has no rollers. ``drum``: its ``centre`` (mm), ``r`` and ``joint``."""
    p = L.pts
    rollers = p.get("rollers")
    if not rollers:
        return {}
    head = [float(v) for v in (p["tip"] if c.kind == "KB" else p["sheave"])]
    if C.standard_hoist(c):
        # The lead sheave is one arc in the plumb frame, ending at the first fall.
        # Keep a CAD pose for readers of path() without an articulated rig.
        guides = [{"name": q["name"], "joint": q["joint"], "centre": [round(q["at"][0], 3), 0., round(q["at"][1], 3)],
                   "r": round(q["r"], 1), "under": q.get("under", False), "y": round(q["y"], 1)} for q in rollers]
        return {"guides": guides, "head_centre": head}
    row = ([(drum["joint"], (drum["centre"][0], drum["centre"][2]), drum["r"])]
           + [(q["joint"], q["at"], q["r"]) for q in rollers] + [(p["head_joint"], (head[0], head[2]), head_r)])
    off, on = [[] for _ in row], [[] for _ in row]     # where it leaves each, where it comes onto each: in its own frame
    for v in poses(c, L):
        M = C.motions(L, v)
        # the plane of the boom: a turn of the slew changes nothing here (it stays 0)
        at = [(M[j] @ np.array([q[0], 0.0, q[1], 1.0]))[[0, 2]] for j, q, _r in row]
        turn = [_turn(M[j]) for j, _q, _r in row]
        for i in range(len(row) - 1):
            a = touch(at[i], row[i][2], at[i + 1], row[i + 1][2])
            off[i].append(a - turn[i])
            on[i + 1].append(a - turn[i + 1])

    def mid(angles):
        u = np.unwrap(np.asarray(angles))
        m = math.degrees(0.5 * (float(u.min()) + float(u.max())))
        return (m + 180.0) % 360.0 - 180.0
    out = []
    for i, q in enumerate(rollers, 1):
        a, b = mid(on[i]), mid(off[i])
        if a < b - 180.0:
            a += 360.0
        if a < b:                                      # it only passes: one point
            a = b = 0.5 * (a + b)
        out.append({"name": q["name"], "joint": q["joint"], "centre": [round(float(q["at"][0]), 1), 0.0, round(float(q["at"][1]), 1)],
                    "r": round(q["r"], 1), "from": round(a, 2), "to": round(b, 2), "y": round(q["y"], 1)})
    # the lead sheave: from where the lead comes onto it (it turns with the boom) and on into the plumb arc
    a = mid(on[-1])
    M = [_turn(C.motions(L, v)[p["head_joint"]]) for v in poses(c, L)]
    far = math.degrees(max(M)) + a                     # the steepest the head stands: the arc still to go
    out.append({"name": "lead sheave", "joint": p["head_joint"], "centre": [round(head[0], 1), 0.0, round(head[2], 1)],
                "r": round(head_r, 1), "from": round(a, 2), "to": round(a - max(far - ONTO, 0.0), 2), "y": round(rollers[-1]["y"], 1)})
    return {"guides": out, "onto": ONTO, "leave": round(mid(off[0]), 2)}
