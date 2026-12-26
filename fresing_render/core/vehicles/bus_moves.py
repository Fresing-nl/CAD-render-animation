"""What a bus does (task 0888f; no Blender): it kneels, its doors go as their kind really goes, the ramp folds out, a coach's flaps and lift, the
charging arm, the hatches, the wipers – and "Stop here", which is a few of them after each other. Sizes and times: ``tasks/0888/REF-buses.md``,
part 3. The hinges come from the shapes (``bus_parts/_ways.py``, ``bus_parts/moving.py``); what is worked out here is what no shape knows: the lean
to the kerb, how far down the ramp lies, how high the arm goes.
"""
from __future__ import annotations

import math

from .. import vehicle_moves as M
from . import bus_frame as F
from .bus_parts import _ways, moving

DROP = .07                              # metres the door side goes down (60 to 80)
WHOLE = .07                             # … and the whole bus, or up over a bump
STEEP = .12                             # the slope a ramp may have on a kerb of 150 mm (part 3)
NAMES = {"front": "Front door", "middle": "Second door", "second": "Door before the last axle", "rear": "Rear door", "lift": "Lift door"}


def door_of(node: str) -> int:
    """The number of the door a leaf, its arm or hanger belongs to; 0 = none."""
    head, _, n = node.rpartition("_")
    return int(n) if n.isdigit() and head in ("leaf_a", "leaf_b", "fold_a", "fold_b", "arm_a", "arm_b", "hang_a", "hang_b") else 0


def _label(lay, node: str, d: dict) -> str:
    n = door_of(node)
    if n:
        g = next(g for g in lay.gaps if g.number == n)
        what = {"leaf": "", "fold": " outer half", "arm": " arm", "hang": " slide"}[node.partition("_")[0]]
        side = "" if g.leaves == 1 else " front leaf" if node.split("_")[1] == "a" else " rear leaf"
        return NAMES[g.slot] + side + what
    head = node.rstrip("0123456789").rstrip("_")
    said = {"ramp": "Ramp", "flap_arm": "Luggage flap arms", "flap": "Luggage flap", "hatch": "Roof hatch", "arm_low": "Charging arm", "arm_up": "Charging arm upper half", "arm_head": "Charging arm rails",
            "wiper_a": "Wiper left", "wiper_b": "Wiper right", "lift_slide": "Lift out", "lift_arm": "Lift up / down", "lift": "Lift plate"}
    return said.get(node) or said.get(head) or M.words(node)


def lean(lay) -> float:
    """The turn about the bus's length (radians) that brings the door side ``DROP`` down: it leans over the wheels of the other side."""
    return -lay.s * math.asin(DROP / (lay.bus.width / 2 + lay.axle_list()[0].y))


def kneels(lay) -> bool:
    return "old" not in lay.bus.kin


def joints(sp: dict, meta: dict) -> list:
    """Per body: Bend (not the first), Height, Kneel; then every hinge. The wheels stay on the road: they hang on Bend alone."""
    lay, out, doors = F.FRAME.layout(sp), [], meta["doors"]
    axles = lay.axle_list()
    bodies = [b.node for b in lay.bodies]
    wheels = {b: tuple(w for a in axles if lay.body_at(a.x) == k for w in a.wheels.values()) for k, b in enumerate(bodies)}
    far = lean(lay)
    for k, (b, node) in enumerate(zip(lay.bodies, bodies)):
        tail = f"_{k + 1}" if k else ""
        if k:
            most = math.radians(F.BEND)
            word = "Bend" if k == 1 else "Bend at the rear"
            out.append(M.Joint("bend" + tail, word, "ROTATE", (b.joint, 0.0, lay.level.floor), (0.0, 0.0, 1.0), most, tuple(q for n in bodies[k:] for q in (n, *wheels[n])), "" if k == 1 else f"bend_{k}", reach=(-most, most)))
        if not kneels(lay):
            continue
        with_first = {"follows": "height", "ratio": 1.0} if k else {}
        near = [n for n in (node, *(("steer",) if not k and "steer" in meta["pivots"] else ()), *(n for n, d in doors.items() if not k and not d["on"] and not n.startswith("body")), *(q for q in meta["pivots"] if q == f"bellows_{k + 2}"))]
        out.append(M.Joint("height" + tail, "Height" + (" rear half" if k else ""), "SLIDE", (b.x0, 0.0, 0.0), (0.0, 0.0, 1.0), -WHOLE, tuple(near), "bend" + tail if k else "", reach=(-WHOLE, WHOLE), **with_first))
        out.append(M.Joint("kneel" + tail, "Kneel" + (" rear half" if k else ""), "ROTATE", (b.x0, -lay.s * axles[0].y, lay.axle_z), (1.0, 0.0, 0.0), far, tuple(near), "height" + tail, reach=(min(0.0, far) * 1.15, max(0.0, far) * 1.15), **({**with_first, "follows": "kneel"} if k else {})))
    for node, d in doors.items():
        if node in bodies:
            continue
        j = M.hinge(node, d, _label(lay, node, d), doors)
        if node.startswith("ramp"):
            j.reach = tuple(sorted((0.0, math.copysign(math.radians(200.0), j.far))))
        elif node.startswith("lift_arm"):
            j.reach = (-abs(j.far) - .02, abs(j.far) + .02)
        out.append(j)
    return M.in_order(out)


def ramp_end(lay, z: float, y: float, kneeled: float, kerb: float) -> tuple:
    """(degrees the ramp turns, its slope, a sentence or "") when its hinge stands ``z`` above the road at ``y`` from the middle and the bus leans
    ``kneeled`` radians: its end lies on the pavement."""
    far = lay.bus.width / 2 + lay.axle_list()[0].y
    down = math.sin(abs(kneeled)) * far * (abs(y) + lay.axle_list()[0].y) / far
    high = z - down - .018 - kerb                                       # its lower face when it lies outside
    if abs(high) > .5 * moving.RAMP[1]:
        return 180.0, 0.0, "The ramp does not reach the ground here"
    b = math.asin(high / moving.RAMP[1])
    slope = math.tan(b)
    said = "" if slope <= STEEP + .005 else f"The ramp slopes {slope * 100:.0f} % here: more than the {STEEP * 100:.0f} % it may. Let the bus kneel, or give the stop a higher kerb"
    if high < -.02:
        said = "The kerb is higher than the floor of the bus: the ramp points up"
    return 180.0 + math.degrees(b - abs(kneeled)), slope, said


def arm_turn(rise: float) -> float | None:
    """Degrees the charging arm's lower half turns to lift its rails ``rise`` metres; None = out of reach."""
    s = rise / (2 * moving.LINK) + math.sin(math.radians(moving.ARM_REST))
    return None if s > math.sin(math.radians(45.0 + moving.ARM_REST)) or rise < 0 else math.degrees(math.asin(s)) - moving.ARM_REST


def moves(sp: dict, meta: dict, place: M.Place = M.Place()) -> list:
    lay, js, out = F.FRAME.layout(sp), {j.node: j for j in joints(sp, meta)}, []
    lead = lambda *heads: [j for n, j in js.items() if not j.follows and n.startswith(heads)]                           # noqa: E731
    kneel = js.get("kneel")
    if kneel is not None:
        out.append(M.Move("kneel", "Kneel", 2.5, [M.way(kneel)], f"The door side goes {DROP * 1000:.0f} mm down to the kerb"))
        out.append(M.Move("lower", "Lower the whole bus", 3.0, [M.way(js["height"])], f"The whole bus goes {WHOLE * 1000:.0f} mm down on its wheels"))
    kind, doors = lay.door.id, []
    for g in lay.gaps:
        if g.slot == "lift":
            continue
        ways = [M.way(j) for n, j in js.items() if door_of(n) == g.number and not j.follows]
        doors.append(f"door_{g.number}")
        said = ["The kerb is higher than the lower edge of the doors: they would hit it"] if kind in ("swing_out", "plug") and place.kerb > lay.level.step - DROP - .01 else []
        out.append(M.Move(doors[-1], NAMES[g.slot], _ways.SECONDS[kind], ways, "Opens as this kind of door does: " + {"swing_in": "its leaves turn into the bus", "folding": "its leaves fold against the posts", "swing_out": "out on their arms, then along the side", "plug": "a little out, then along the side"}[kind], said))
    if len(doors) > 1:
        out.append(M.Move("doors", "All doors", _ways.SECONDS[kind], [w for m in out if m.id in doors for w in m.ways], "Every door for passengers at once"))
    ramp = next(iter(lead("ramp")), None)
    if ramp is not None:
        deg, _slope, said = ramp_end(lay, ramp.at[2], ramp.at[1], kneel.far if kneel else 0.0, place.kerb)
        out.append(M.Move("ramp", "Ramp", 6.0, [M.way(ramp, v1=math.copysign(math.radians(deg), ramp.far))], "Folds out of the floor onto the pavement, with the bus kneeling and the door open", [said] if said else []))
    slide = next(iter(lead("lift_slide")), None)
    if slide is not None:
        arm, leaf = lead("lift_arm")[0], [j for n, j in js.items() if door_of(n) == next(g.number for g in lay.gaps if g.slot == "lift") and not j.follows]
        low = _down(arm, lay.level.floor, place.kerb)
        out.append(M.Move("lift", "Wheelchair lift", 18.0, [*(M.way(j, 0, 18) for j in leaf), M.way(slide, 16, 42), M.way(arm, 42, 62), M.way(arm, 70, 100, arm.far, low)], "Its door opens, the plate slides out, goes up to the floor and down to the pavement"))
    flaps = lead("flap_arm")
    for i, label, some in (("flaps", "Luggage flaps", [j for j in flaps if j.at[1] * lay.s > 0]), ("flaps_2", "Luggage flaps on the driver's side", [j for j in flaps if j.at[1] * lay.s < 0])):
        n = len(some)
        if n:
            out.append(M.Move(i, label, 2.0 + .4 * (n - 1), [M.way(j, 100 * .4 * k / (2 + .4 * (n - 1)), 100 * (2 + .4 * k) / (2 + .4 * (n - 1))) for k, j in enumerate(sorted(some, key=lambda j: -j.at[0]))], "They swing out and up one after the other and stay upright"))
    arm = js.get(next((n for n in js if n.startswith("arm_low")), ""))
    if arm is not None:
        rise = place.contact - lay.level.roof - moving.ARM_TOP
        deg = arm_turn(rise)
        said = [] if deg is not None else [f"The rails of the mast hang {place.contact:.2f} m above the road: the arm reaches from {lay.level.roof + moving.ARM_TOP:.2f} to {lay.level.roof + moving.ARM_TOP + 2 * moving.LINK * (math.sin(math.radians(45 + moving.ARM_REST)) - math.sin(math.radians(moving.ARM_REST))):.2f} m"]
        out.append(M.Move("arm", "Charging arm", 5.0, [M.way(arm, v1=math.radians(deg) if deg is not None else (arm.far if rise > 0 else 0.0))], "Goes straight up until its rails touch the mast's", said))
    hatches = lead("hatch")
    if hatches:
        out.append(M.Move("hatches", "Roof hatches", 2.0, [M.way(j) for j in hatches], "Their front edges lift for air"))
    wipers = lead("wiper")
    if wipers:
        out.append(M.Move("wipers", "Wipers", 1.4, [w for j in wipers for w in (M.way(j, 0, 50), M.way(j, 50, 100, j.far, 0.0))], "One wipe up and back"))
    have = {m.id: m for m in out}
    chain = [(i, have[i].seconds) for i in ("kneel", "doors" if "doors" in have else doors[0] if doors else "", "ramp") if i in have]
    if chain:
        t, parts, whole = 0.0, [], sum(s for _i, s in chain)
        for i, s in chain:
            parts.append((i, 100 * t / whole, 100 * (t + s) / whole))
            t += s
        out.insert(0, M.Move("stop", "At the stop", whole, [], "Kneels, opens its doors and lays the ramp out; back in the other order", [w for i, _s in chain for w in have[i].warnings], tuple(parts)))
    return out


def _down(arm, floor: float, kerb: float) -> float:
    """How far the lift's arms go down until the plate lies on the pavement."""
    r, z, _deg = moving.lift_sizes(floor)
    s = (z - .040 - kerb) / r
    return -math.copysign(math.asin(min(max(s, 0.0), math.sin(abs(arm.far)))), arm.far)
