"""A truck's axles for the vehicle rig (task 0883e, no Blender): which moving parts a rigid axle has and where they turn.

``suspension(sp, uid)`` -> per axle {"beam": …, "L": …, "R": …} in the words of ``tasks/0847/RIG-API.md``; ``uid`` = {node: part ID}. () for a vehicle
that is not put together from modules. The nodes are the axle module's own ("beam", "knuckle.L" …) behind the axle's name ("axle2.").
"""
from __future__ import annotations

ROLES = {r: r for r in ("knuckle", "damper_low", "damper_high", "lower_arm", "upper_arm", "tie_rod")}
WORDS = {"leaf_front": "leaf spring, front", "leaf_rear": "leaf spring, rear", "arm": "suspension arm", "stay": "V stay", "panhard": "Panhard rod", "pack": "leaf pack", "rod": "torque rod", "rod_up": "upper torque rods",
         "steady": "stabiliser", "shaft": "propeller shaft"}
SIDES = {"": "", "L": ", left", "R": ", right"}


def suspension(sp: dict, uid: dict) -> list:
    from . import spec
    from .chassis import axle
    d = spec.design_of(sp)
    if d.frame is None or not hasattr(d.frame, "limits"):
        return []
    out, lay = [], d.frame.layout(sp)
    if getattr(lay, "previous", False) and "shaft_1" in uid:
        lay = d.frame.layout({**sp, "quality": "full"})
    room = [a["travel"] for a in lay.axle_facts()] if hasattr(lay, "axle_facts") else []
    pieces = lay.pieces()
    for p in pieces:
        if p.kind != "axle" or "lead" not in p.module.asks:             # (a van's axle has no moving parts of its own)
            continue
        part = lambda node: [uid[p.prefix + node]] if p.prefix + node in uid else []                   # noqa: B023, E731
        one = {"beam": {k: q for k, q in (("parts", part("beam")), ("springs", part("springs")), ("track_rod", part("track_rod"))) if q}}
        n, hung = len(out), []
        for node, h in axle.hung(p.v).items():
            stem, _dot, side = node.partition(".")
            for q, w in (("L", 1), ("R", -1)) if side else (("", 1),):
                ids = part(f"{stem}.{q}" if q else node)
                if ids:
                    on = {"before": n - 1, "next": n + 1}.get(h["on"])
                    hung.append({"name": WORDS[stem] + SIDES[q], "parts": ids, **{k: [round(h[k][0] + p.at[0], 5), round(w * h[k][1], 5), round(h[k][2], 5)] for k in ("at", "to")}, "bends": bool(h["bends"]), **({"on": on} if on is not None else {})})
        if hung:
            one["beam"]["hung"] = hung
        if part("rack"):
            one["rack"] = part("rack")
        if room:
            one["travel"] = [-room[n][0], room[n][1]]
        if "to_axle" in p.v._got:
            from .chassis import _previous
            pts = _previous.points(p.v)
        else:
            pts = axle.points(p.v)
        for s, w in (("L", 1), ("R", -1)):
            one[s] = {role: part(f"{node}.{s}") for role, node in ROLES.items() if part(f"{node}.{s}")}
            one[s]["points"] = {k: [round(x + p.at[0], 5), round(w * y, 5), round(z, 5)] for k, (x, y, z) in pts.items()}
        out.append(one)
    for p in pieces:
        if p.kind == "shafts" and out:
            _shafts(lay, p, uid, out)
    return out


def _shafts(lay, piece, uid, axles):
    from .drivelines.shafts import spans
    from .modular import on

    stations = {a[0]: k for k, a in enumerate(lay.xs)}
    for node, a, b, _, _, source, target in spans(piece.v):
        if target is None:                                          # both ends on the frame
            continue
        for name, end in ((node, False), (node + ".end", True)):
            if name not in uid:
                continue
            h = {"name": WORDS["shaft"], "parts": [uid[name]], "at": list(on(piece, a)), "to": list(on(piece, b)), "socket": end}
            if source is not None:
                h["on"] = stations[source]
            axles[stations[target]]["beam"].setdefault("hung", []).append(h)


def plate(sp: dict, uid: dict) -> dict:
    """The fifth wheel's plate and the pins it rocks on; {} without one."""
    from . import spec
    from .bodies.fifth_wheel import TILT
    d = spec.design_of(sp)
    if d.frame is None or not hasattr(d.frame, "limits"):
        return {}
    for p in d.frame.layout(sp).pieces():
        if p.kind == "body" and p.prefix + "plate" in uid:
            return {"parts": [uid[p.prefix + "plate"]], "at": [round(p.at[0], 5), 0.0, round(p.at[2] + TILT, 5)], "most": .122}                       # (further down its ramp meets the mounting plate)
    return {}


def onto(axle: dict, more: dict) -> None:
    """The rig's text of one axle with its beam: from "up and down" to a rigid axle. Without a beam it stays as it was."""
    alone = all(more.get(s, {}).get("lower_arm") for s in axle["sides"])
    if not more["beam"].get("parts") and not alone:
        return
    axle.update({"suspension": "DOUBLE_WISHBONE"} if alone else {"suspension": "RIGID", "beam": more["beam"]})
    if more.get("travel"):
        axle["travel"] = more["travel"]
    for s, side in axle["sides"].items():
        side.update(more.get(s, {}))
