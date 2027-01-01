"""Single seats share the rig hard points. Dimensions here are in metres."""
import math
from functools import partial
import numpy as np

from .. import kit
from ..cab_behind._frame import seat_mounts
from ..looks.cab_materials import Choice
from . import _arm_long, _arm_pod, _arm_short, _base_air, _base_box, _base_open, _base_swivel, _sewn, seats
from ._front import FABRIC, SEAM, finish, fitting, menu
from ._upholstery import _pad

BASES = {"open": _base_open, "box": _base_box, "swivel": _base_swivel}
ARMS = {"short": _arm_short, "long": _arm_long, "pod": _arm_pod}


def singles(key, label, width, depth, back, *, wings=False, head=False):
    fields = (FABRIC, SEAM, seats.WEB,
              menu("base", "Seat base", ("air", "Bellows"), ("open", "Open pedestal"),
                   ("swivel", "Swivel plate"), ("box", "Box with shutter")),
              finish("plastic metal rubber", "pebble", "frame", "Base finish"),
              menu("arm", "Armrest", ("none", "Without"), ("short", "Short"),
                   ("long", "Long folding"), ("pod", "Control pod")),
              finish("leather imitation cloth suede", "microfibre", "rest", "Arm pad"))
    draw = partial(make, width=width, depth=depth, height=back, wings=wings, head=head)
    return tuple(fitting(slot, key+suffix, label, draw, fields, ("hip_high", "hand", "foot", "back", "low_back"),
                         family=key, high=(1.2, 9.))
                 for slot, suffix in (("driver_seat", ""), ("passenger_seat", "_passenger")))


def arm(v, hand, width, out, doors, z):
    if v.arm == "none":
        return
    y = -hand*(width/2 + (.068 if v.arm == "pod" else .040))
    pivot = (-.070, y, z+.295)
    node = "back"
    if v.arm == "long":
        doors["arm"] = kit.Door(pivot, "y", 90, "back")
        node = "arm"
    out.append(seats._pin("ARM PIN", "steel", (pivot[0], y+hand*.024, pivot[2]), .016, .145, "back"))
    out.append(seats._pin("ARM HUB", "black", pivot, .033, .066, node, n=24))
    pads = []
    ARMS[v.arm].draw(pads, v.rest)
    out.extend(p.moved(t=pivot, node=node) for p in pads)


def cushion(ps, mat, width, depth, z, node):
    for s, name in ((-1, "RIGHT"), (0, "CENTRE"), (1, "LEFT")):
        pad, _ = _pad("CUSHION "+name, mat, depth, .071 if s else width-.142, .112 if s else .100,
                      node, bool(s), False, "comfort_seat", False)
        ps.append(pad.moved(t=(min(-.046, .405-depth), s*(width-.071)/2, z)))


def backrest(v, ps, width, height, bottom, wings):
    # The thread follows the same lumbar curve as the centre cut.
    def face(u, t):
        x = -.039+.016*np.sin(2*np.pi*t/height)
        return np.stack((x, u-(width-.15)/2, t+bottom), -1)
    ps.append(kit.rbox("BACK SHELL", v.material, (.072, width-.014, height),
                       (-.109, 0, bottom+height/2), .035, 4, "back"))
    ps.extend(_sewn.panel("BACK INLAY", Choice(v.material, v.sewing, stitch=7), (width-.15, height-.025),
                          face, node="back", depth=.051, repeat=(.135, .18),
                          remaining=45000-kit.triangles(ps)))
    for s in (-1, 1):
        pad, line = _pad("BACK ROLL", v.material, height, .075, .096, "back", True, True, "comfort_seat", False)
        R = np.array(((0, 0, 1), (0, 1, 0), (1, 0, 0)))
        at = (-.108, s*(width-.075)/2, bottom)
        ps.append(pad.moved(R, at))
        ps.append(kit.tube("BACK WELT", "grey", (line*(1, -s, 1))@R.T+at, .002, 8, "back"))
        if wings:
            ps.append(kit.rbox("SPORT WING", v.material, (.169, .065, .275),
                               (-.018, s*(width/2+.0225), bottom+.425), .032, 4, "back",
                               taper=lambda p: p * np.column_stack((1-10*p[:, 2]**2, np.ones((len(p), 2))))))


def feet(ps, stations):
    # The different plinths land on adaptor ears over the same captive nuts.
    for x, pitch in stations:
        for s in (-1, 1):
            y = s*pitch
            ps.append(kit.rbox("BASE EAR", "chassis", (.114, .087, .009),
                               (x+(.036 if x<0 else -.036), y, .0045), .004, 1))
            ps.append(seats._pin("FLOOR BOLT", "steel", (x, y, .014), .011, .010, "body", 2, 6))


def make(v, width, depth, height, wings, head):
    hand = v.hand if v._module.slot == "in_driver_seat" else -v.hand
    z = v.hip_high-.19
    ps, doors = [], {}
    offset, stations = seat_mounts(v.foot, v.low_back)
    free = min(v.back, v.low_back+offset)
    if v.base == "air":
        travel = _base_air.draw(v, width, hand, ps, doors, free)
        seats._switches(width, z, hand, ps, doors)
    else:
        BASES[v.base].draw(v, ps, doors, z, hand)
        travel = .092 if v.base == "swivel" else 0
        if "lift" not in doors:
            doors["lift"] = kit.Door((.135, 0, z-.03), "slide", (.016, 0, 0))
        ps.append(kit.rbox("SEAT PAN", "chassis", (depth, width-.01, .030),
                           (depth/2-.046, 0, z-.015), .008, 2, "lift"))
        feet(ps, stations)
    pivot = (-.075, 0, z+.09)
    limit = min(16, math.degrees(math.asin(max(0., free-.157-travel)/1.02)))
    doors["back"] = kit.Door(pivot, "y", limit, "lift")
    for s in (-1, 1):
        y = s*(width/2-.022)
        ps.append(kit.rbox("HINGE PLATE", "steel", (.083, .026, .153), (-.069, y, z+.056), .008, 2, "lift"))
        ps.append(seats._pin("RECLINER", "black", (-.075, y, z+.09), .042, .052, "back", n=24))
    cushion(ps, v.material, width, depth, z, "lift")
    backrest(v, ps, width, height, z+.100, wings)
    if head:
        top = z+.100+height
        doors["head"] = kit.Door((-.096, 0, top), "slide", (0, 0, .052), "back")
        for s in (-1, 1):
            ps.append(seats._pin("HEAD POST", "steel", (-.096, .082*s, top), .008, .16, "head", 2))
        ps.append(kit.rbox("HEAD REST", v.material, (.11, .26, .165), (-.089, 0, top+.11), .043, 4, "head"))
    outer = width+(.11 if wings else 0)
    seats._belt(v, outer, z+.09, hand, ps)
    if height < .55:
        ps.append(kit.rbox("GUIDE SUPPORT", "black", (.045, .040, .09),
                           (-.09, hand*(width/2-.022), z+.605), .008, 2, "back"))
    buckle = -hand*(width/2+.025)
    raised = .047 if v.foot < .08 else 0
    if raised:
        # Turn upward before the shoulder of the tall cover, then across
        # to the stalk. A straight bar would cut through the service lid.
        edge = buckle+hand*.015
        ps.append(kit.tube("BUCKLE ANCHOR", "chassis",
                           [(.005, buckle+hand*.05, z-.012), (.005, edge, z-.012),
                            (.005, edge, z+.070), (.008, buckle, z+.070)], .008, 10, "lift"))
    else:
        ps.append(kit.rbox("BUCKLE ANCHOR", "chassis", (.035, .066, .035),
                           (.005, buckle+hand*.026, z+.006), .005, 2, "lift"))
    seats._buckle(buckle, z+.151+raised, "lift", ps, doors)
    arm(v, hand, outer, ps, doors, z)
    if offset:
        ps = [p.moved(t=(offset, 0, 0)) for p in ps]
        for joint in doors.values():
            joint.pivot = tuple(np.add(joint.pivot, (offset, 0, 0)))
    return kit.Model(ps, doors=doors)
