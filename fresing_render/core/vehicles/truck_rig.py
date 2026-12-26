"""A truck's axles for the vehicle rig (task 0883e, no Blender): which moving parts a rigid axle has and where they turn.

``suspension(sp, uid)`` -> per axle {"beam": …, "L": …, "R": …} in the words of ``tasks/0847/RIG-API.md``; ``uid`` = {node: part ID}. () for a vehicle
that is not put together from modules. The nodes are the axle module's own ("beam", "knuckle.L" …) behind the axle's name ("axle2.").
"""
from __future__ import annotations

ROLES = {"knuckle": "knuckle", "damper_low": "damper_low", "damper_high": "damper_high"}


def suspension(sp: dict, uid: dict) -> list:
    from . import spec
    from .chassis import axle
    d = spec.design_of(sp)
    if d.frame is None or not hasattr(d.frame, "limits"):
        return []
    out = []
    for p in d.frame.layout(sp).pieces():
        if p.kind != "axle" or "axle_z" not in p.module.asks:         # a forklift's or loader's axle has no springs under a frame
            continue
        part = lambda node: [uid[p.prefix + node]] if p.prefix + node in uid else []                   # noqa: B023, E731
        one = {"beam": {k: q for k, q in (("parts", part("beam")), ("springs", part("springs")), ("track_rod", part("track_rod"))) if q}}
        pts = axle.points(p.v)
        for s, w in (("L", 1), ("R", -1)):
            one[s] = {role: part(f"{node}.{s}") for role, node in ROLES.items() if part(f"{node}.{s}")}
            one[s]["points"] = {k: [round(x + p.at[0], 5), round(w * y, 5), round(z, 5)] for k, (x, y, z) in pts.items()}
        out.append(one)
    return out


def onto(axle: dict, more: dict) -> None:
    """The rig's text of one axle with its beam: from "up and down" to a rigid axle. Without a beam it stays as it was."""
    if not more["beam"].get("parts"):
        return
    axle.update(suspension="RIGID", beam=more["beam"])
    for s, side in axle["sides"].items():
        side.update(more.get(s, {}))
