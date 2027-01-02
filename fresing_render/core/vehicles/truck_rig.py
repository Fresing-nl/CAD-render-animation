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


def drive(lay, turns, gear=1., *, steer=0., pto=False, locked=False, brake=0.):
    """Turns at the named rig nodes for an engaged gear (negative for reverse,
    zero for neutral). Positive wheel rotation is about world +Y on BOTH sides.
    The input PTO runs with the clutch open. An output retarder opposes rotation
    without reversing it. Ratios are generic approximations, see 1019/a/REF.md.
    """
    import math
    from .. import vehicle_rig as rig
    from .drivelines.shafts import spans

    if not all(map(math.isfinite, (turns, gear, steer, brake))) or not 0 <= brake <= 1:
        raise ValueError("Give finite turns, gear and steering, and a brake setting from zero to one.")
    power = lay.drive
    direct = power.gearbox.id == "axle_motors"
    electric = bool(power.engine.unit)
    ratio = (3.6 if lay.cab.id == "site" else 2.6) if lay.final() != "hub" else 4.5
    output = turns / gear if gear else 0.
    if electric:
        output /= 3. if not direct else 10.
    mean = output if direct else output / ratio
    axles = lay.axle_list()
    spec = wheel_spec(lay)
    driven = [i for i, a in enumerate(axles) if a.driven]
    # Roll a unit distance first. On a curve each tyre follows its own
    # arc. The differential fixes the mean of the driven wheels.
    rolls = rig.roll_step(spec, steer, 1.)[1]
    def roll(i, side):
        return rolls[rig.key(i, side, "roll")]
    average = sum(roll(i, s) for i in driven for s in "LR") / (2*len(driven))
    result = {"motor" if electric else "crank": turns}
    if not electric:
        result.update({n: turns for n in ("fan", *(f"pulley_{i}" for i in range(1, 6)))})
    if not direct:
        result["flange"] = output
    if power.transfer:
        result["flange_front"] = output
    if power.pump:
        result["pto"] = turns if pto else 0.
    if power.gearbox.id == "auto_12_retarder":
        result["retarder"] = output
        result["retarder_torque"] = -math.copysign(brake, output) if output else 0.
    interlock = locked and lay.one("locks") == "all"
    for i, a in enumerate(axles):
        both = [mean*roll(i, s)/average for s in "LR"]
        carrier = sum(both)*.5
        if a.driven and locked and (interlock or lay.one("locks") == "rear" and i >= len(lay.axles.front)):
            both = [mean if interlock else carrier]*2
        for s, w in zip("LR", both):
            result[a.wheels[s]] = w
            if a.driven:
                result[f"axle{i+1}.sun.{s}"] = w*(3.33 if lay.final() == "hub" or i < len(lay.axles.front) else 1.)
        if direct and a.driven:
            result[f"axle{i+1}.motor"] = sum(both)*5.
    targets = []
    for p in power.pieces():
        if p.kind != "shafts":
            continue
        for node, _, _, _, _, _, target in spans(p.v):
            result[node] = output
            if target is not None:
                result[node+".end"] = output
                targets.append(target)
    if sorted(targets) != ([] if direct else sorted(axles[i].x for i in driven)):
        raise ValueError("Every driven axle needs exactly one input shaft.")
    return result


def wheel_spec(lay):
    """Wheel centres and IDs for the application's steering and roll solver."""
    return {"axles": [{"steered": a.steered, "sides": {
        s: {"wheel": {"at": [a.x, sign*a.y, a.up], "r": a.r, "w": a.w, "parts": [a.wheels[s]]}}
        for s, sign in (("L", 1), ("R", -1))}} for a in lay.axle_list()]}


def running_gear(lay, nodes, doors):
    """Use the app's joint planner. Parent shaft spin to each moving half
    at its own flange. The same spin ratio also drives the engine auxiliaries.
    """
    import numpy as np
    from .. import vehicle_rig as rig
    spec = wheel_spec(lay)
    for axle, more in zip(spec["axles"], suspension(lay.sp, {n: n for n in nodes})):
        onto(axle, more)
    plan = rig.plan(spec)
    if "axle1.drag" in nodes:
        from .chassis._steering import balls
        front = next(p.v for p in lay.full_pieces() if p.kind == "axle")
        spec["drag_link"] = balls(front), front.plumbed
    parents = {part: j.key for j in plan for part in j.parts}
    for node, d in doors.items():
        if d.how != "spin" or node not in nodes:
            continue
        for j in plan:
            if node in j.parts:
                j.parts.remove(node)
        plan.append(rig.Joint("turn."+node, "ROTATE", np.array(d.pivot), np.array(d.far[1:]), [node],
                              parents.get(node, ""), "drive."+node, ratio=d.far[0]))
    return spec, plan


def pose(spec, plan, turns, travel, steer=0.):
    """Part matrices at one sample. Motion inputs in turns, metres, radians."""
    from math import tau
    from .. import vehicle_rig as rig
    values = {"steer": steer, **{"drive."+name: tau*v for name, v in turns.items()}}
    for i, axle in enumerate(spec["axles"]):
        for s, t in zip("LR", travel[i]):
            lo, hi = axle["travel"]
            if not lo-1e-8 <= t <= hi+1e-8:
                raise ValueError(f"Axle {i+1} is beyond its stops.")
            values[rig.key(i, s, "travel")] = t
            values[rig.key(i, s, "roll")] = tau*turns[axle["sides"][s]["wheel"]["parts"][0]]
    moved = rig.place(plan, values)
    matrices = {part: moved[j.key] for j in plan for part in j.parts}
    if "drag_link" in spec:
        from .chassis._steering import movement
        movement(*spec["drag_link"], matrices)
    return matrices


def moving_lines(network, matrices):
    """Replace the flexible runs of a split model at a joint sample.
    Metal tails and fittings stay on their own joints. The replacement
    tubes already have truck coordinates, including the moving endpoint.
    """
    moved = network.posed(matrices)
    faults = moved.check()
    if faults:
        raise ValueError(" ".join(faults))
    return [line.draw(6) for line in moved.lines.values() if line.loop]


def service_cab(cab, tilt, mounted=()):
    """The cab in the service position, including roof accessories and
    constant-length lines in the hinge brackets. Input in cab coordinates.
    """
    import numpy as np
    from . import cab_kit, lines, kit
    net = lines.cab_looms(cab, tilt)
    if errors := net.check():
        raise ValueError(" ".join(errors))
    parts = [p for p in cab.posed(tilt=tilt) if p.name != "CAB LOOM"]
    parts += cab_kit.turned(mounted, cab_kit._ry(np.radians(tilt*cab.tilt)), np.array(cab.pivot))
    if net.lines:
        parts.extend(line.draw() for line in net.lines.values())
        for port in net.required["ignition"]:
            x, _, z = port.at
            parts.append(kit.rbox("LOOM CONNECTOR", "chassis", (.048,.244,.045), (x,.544,z), .004, 1))
    return parts
