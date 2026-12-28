"""An axle with all that holds it (tasks 0883e, 0896b): beam or housing, the wheels' ends, the steering's rods; its springs are in ``springs.py``,
what drives it in ``driven.py``. x = 0 its middle, z = 0 the road.

What moves has a name of its own (``node``), so 0847's rig can use it: ``beam`` (goes up and down and leans), ``knuckle.L`` / ``.R`` (steers),
``track_rod``, ``damper_low.L``, ``damper_high.L``, an independent axle's ``lower_arm.L``, ``upper_arm.L``, ``tie_rod.L``, ``rack``, and what turns on a
pin while the axle moves (``springs.hung``): ``leaf_front.L``, ``arm.L``, ``stay`` …, ``shaft``. What is bolted to the frame stays "body".
``points(v)`` = the rig's points.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import bar, plate, rounded, tube
from ..truck_frame import Shape
from . import _steel as S
from ._steel import rbox
from ._kit import Bench
from .driven import FRONT_OFF, LOW, NOSE, front_shaft, hub_motors, housing
from .guards import guard
from .rails import WIDE
from .springs import PIN, RAIL, hung as _hung, pin_y, points, springs, travel, upright        # noqa: F401 (points, travel: for whoever asks the axle)


def shape_of(v) -> str:
    """front (a dropped beam) · driven · driven_front · tag (a tube, steered or not) · "" (none: independent wheels)."""
    if v.springs == "independent":
        return ""
    if v.driven:
        return "driven_front" if v.lead else "driven"
    return "front" if v.lead else "tag"


def lowest(v) -> float:
    """The height of its lowest part over the road (metres): what a kerb or a stone meets first."""
    z = v.axle_z
    if v.springs == "independent":
        return z - .206
    low = z - (LOW[v.final or "single"] if v.driven else .215 if v.lead else .196 if v.pusher else .066)
    if v.partner and v.springs == "rubber":
        low = min(low, z - .26)
    elif v.partner and v.springs in ("steel", "leaves"):
        low = min(low, z - .26)
    elif v.springs in ("air", "air_two", "hydraulic") and not v.lead:
        low = min(low, z - (.205 if not v.pusher else .14))
    elif v.springs in ("steel", "leaves") and v.driven:
        low = min(low, z - .145)
    return low


def hung(v) -> dict:
    """``springs.hung`` and the last piece of propeller shaft, that follows its axle."""
    out = _hung(v)
    if v.driven and not v.lead and v.to_axle and v.final != "electric":
        a, on = shaft_ends(v)[-1]
        out["shaft"] = {"at": tuple(float(q) for q in a), "to": (NOSE, 0.0, v.axle_z + .015), "on": on, "bends": False}
    if v.driven and v.lead and v.fed:
        x, y, down, box = v.fed
        out["shaft"] = {"at": (x, y, v.frame_z - down if box else v.axle_z + .015), "to": (-NOSE, FRONT_OFF, v.axle_z + .015), "on": "body" if box else "next", "bends": False}
    return out


# --------------------------------------------------------------------------------------------- beams and housings (node "beam")
def front_beam(b, v, z, y):
    """The forged beam of a steered axle: an I across, dropped between the wheels, with an eye for the king pin at each end."""
    c, drop = b.v.close, .155
    k = np.array([0.0, .30, .42, .50, .58, .66, .74, y - .05]) if c else np.array([0.0, .42, .60, y - .05])
    k = k[k <= y - .05 + 1e-9]
    t = np.clip((k - .46) / (y - .10 - .46), 0, 1)
    zz = z - drop + (drop - .015) * t * t * (3 - 2 * t)
    P = np.r_[np.c_[0 * k[::-1], -k[::-1], zz[::-1]], np.c_[0 * k[1:], k[1:], zz[1:]]]
    I = [(-.048, -.060), (.048, -.060), (.050, -.050), (.046, -.040), (.014, -.030), (.014, .030), (.046, .040), (.050, .050), (.048, .060), (-.048, .060), (-.050, .050), (-.046, .040), (-.014, .030), (-.014, -.030), (-.046, -.040), (-.050, -.050)]
    b.add(bar("FRONT AXLE", "castiron", P, I if c else [(-.048, -.06), (.048, -.06), (.048, .06), (-.048, .06)], [1.0, 0, 0], "beam", angle=30))
    for s in (1, -1):
        b.add(S.turned("KING PIN EYE", "castiron", [(0, 0), (.050, 0), (.056, .006), (.056, .114), (.050, .12), (0, .12)], (0, s * y, z - .062), (0, s * y, z + .06), 18 if c else 8, node="beam"))
        if b.near:                                                    # the seat the spring stands on
            b.add(rbox("SPRING SEAT", "castiron", (.16, .125, .035), (0, s * RAIL, z - drop + .070), .008, 1, "beam"))


def tag_beam(b, v, z, y):
    """The beam of an axle that only carries: a square tube, bent down under the shaft when it stands before the driven one."""
    end = y if v.steered else v.track - .22
    low = z - (.13 if v.pusher else 0)
    n = 16 if b.v.close else 8
    st = [(end, z), (end - .06, z), (.56, z), (.40, low), (0.0, low)] if v.pusher else [(end, z), (0.0, z)]
    st = [(-w, q) for w, q in st] + [(w, q) for w, q in st[:-1][::-1]]
    b.add(S.loft("REAR AXLE BEAM", "castiron", [(w, S.ring(.066, .066, 5.0 if abs(w) < end - .05 else 2.6, n, 0, q)) for w, q in st], "y", 35, "beam"))
    if v.steered:
        for s in (1, -1):
            b.add(S.turned("KING PIN EYE", "castiron", [(0, 0), (.050, 0), (.056, .006), (.056, .114), (.050, .12), (0, .12)], (0, s * y, z - .06), (0, s * y, z + .06), 16 if b.v.close else 8, node="beam"))


# --------------------------------------------------------------------------------------------- the wheel's end
def wheel_end(b, v, z, y, s, node):
    """Hub carrier, brake caliper and brake cylinder of one side (``node``: the knuckle of a steered axle, else the beam)."""
    c = b.v.close
    deep = v.rim_r * .83
    disc = v.track - (.16 if v.twin else .155)                        # (``wheel.py`` draws the disc there: it turns with the wheel)
    n = 16 if c else 8
    P = lambda name, mat, prof, a, e, k=n: S.turned(name, mat, prof, a, e, k, node=node)               # noqa: E731
    alone = v.springs == "independent"
    b.add(P("HUB CARRIER", "castiron", [(0, 0), (.085, 0), (.095, .02), (.080, .07), (.080, disc - y + .05 if v.steered else .10)], (0, s * (y - .01 if v.steered else disc - .10), z), (0, s * 5, z)))
    if alone:
        upright(b, v, z, s, node)
    elif v.steered:
        yoke = [(-.045, z - .115), (.045, z - .115), (.075, z - .05), (.075, z + .05), (.045, z + .115), (-.045, z + .115), (-.075, z + .05), (-.075, z - .05)]
        b.add(plate("KNUCKLE", "castiron", yoke, np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), *sorted((s * (y + .058), s * (y + .098))), .004 if c else 0, node))
        for q in (-1, 1):
            b.add(P("KNUCKLE EYE", "castiron", [(0, 0), (.046, 0), (.052, .006), (.052, .036), (.046, .042), (0, .042)], (0, s * y, z + q * .064), (0, s * y, z + q * 5)),
                  rbox("KNUCKLE ARM", "castiron", (.085, .075, .036), (0, s * (y + .045), z + q * .085), .008, 1, node))
            if c:
                b.add(P("KING PIN COVER", "steel", [(0, 0), (.036, 0), (.036, .006), (.012, .009), (0, .009)], (0, s * y, z + q * .106), (0, s * y, z + q * 5), 12))
        b.add(tube("STEERING ARM", "castiron", [(-.03, s * (y + .05), z - .085), (-.11, s * (y + .015), z - .092), (-.20, s * (y - .03), z - .09)], [.026, .022, .024], 10 if c else 6, node))
    # the caliper grips the disc from behind and above; its cylinder points inwards
    a = math.radians(150)
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    m = np.array([0, s * disc, z])
    if b.near:
        b.add(rbox("BRAKE CALIPER", "castiron", (.075, .155, .24), (0, 0, 0), .018, 1, node).moved(R, m + R @ np.array([deep - .042, -s * .015, 0])),
              rbox("BRAKE CALIPER", "castiron", (.13, .06, .20), (0, 0, 0), .016, 1, node).moved(R, m + R @ np.array([deep - .085, -s * .070, 0])))
    lever = m + R @ np.array([deep - .105, -s * .095, .0])
    if b.near:
        b.add(*S.brake_cylinder(lever, (0, -s, 0), not v.lead, node, c, 16 if c else 8, .92))
    if c:
        b.add(*[rbox("BRAKE CALIPER RIB", "castiron", (.080, .10, .012), (0, 0, 0), 0, 0, node).moved(R, m + R @ np.array([deep - .040, -s * .01, q])) for q in (-.07, 0.0, .07)],
              S.bolts("BRAKE CALIPER BOLT", "steel", [m + R @ np.array([deep - .12, -s * .105, q]) for q in (-.075, .075)], (0, -s, 0), .024, .015, node),
              S.hose("BRAKE HOSE", "black", [lever + [0, -s * .06, .08], lever + [-.05, -s * .16, .16], [-.16, s * .30, v.frame_z - .27], [-.22, s * .36, v.frame_z - .20]], .0075, node="body"),
              S.hose("SENSOR CABLE", "black", [m + [-.04, -s * .06, -.03], m + [-.13, -s * .16, .02], [-.13, s * .36, v.frame_z - .24]], .0045, 5, node="body"))


# --------------------------------------------------------------------------------------------- the whole axle
def rods(b, v, z, y, c):
    """The rod between the two wheels, and on the first axle the steering gear with its arm and rod."""
    n, zz = 12 if c else 6, z - .09
    e = y - .03
    if v.springs == "independent":                                    # (a rack of its own, ``springs.independent``)
        return
    b.add(S.turned("TRACK ROD", "chassis", [(0, .03), (.017, .03), (.020, .09), (.020, 2 * e - .09), (.017, 2 * e - .03), (0, 2 * e - .03)], (-.20, -e, zz - .045), (-.20, e, zz - .045), n, node="track_rod"))
    for s in (1, -1):
        b.add(S.turned("TRACK ROD END", "castiron", [(0, 0), (.024, 0), (.032, .01), (.032, .040), (.022, .048), (.014, .052), (.014, .07), (0, .07)], (-.20, s * e, zz - .066), (-.20, s * e, 9), n, node="track_rod"))
        if c:
            b.add(S.turned("TRACK ROD CLAMP", "steel", [(.020, 0), (.029, 0), (.029, .035), (.020, .035)], (-.20, s * (e - .12), zz - .045), (-.20, 0, zz - .045), 12, node="track_rod"))
    if v.lead and v.first and b.near:                                 # on the left before the axle: gear, drop arm, drag link
        zf = v.frame_z
        b.add(rbox("STEERING GEAR", "castiron", (.30, .15, .17), (.52, WIDE + .085, zf - .16), .035, 2 if c else 1), S.turned("STEERING GEAR", "castiron", [(0, 0), (.055, 0), (.062, .01), (.062, .10), (.045, .12), (0, .12)], (.52, WIDE + .085, zf - .10), (.60, WIDE + .085, zf + .3), n),
              S.turned("STEERING GEAR", "castiron", [(0, 0), (.048, 0), (.048, .05), (0, .05)], (.50, WIDE + .15, zf - .17), (.50, 9, zf - .17), n),
              S.bracket("DROP ARM", "castiron", rounded([(.46, zf - .13), (.54, zf - .13), (.535, zf - .40), (.475, zf - .40)], .03, 2), WIDE + .20, WIDE + .225),
              S.turned("DRAG LINK", "chassis", [(0, .02), (.024, .02), (.024, .05), (.019, .07), (.019, .52), (.024, .54), (.024, .57), (0, .57)], (.505, WIDE + .25, zf - .385), (-.06, y + .02, z - .02 + .13), n, node="track_rod"))
        if c:
            b.add(S.bolts("STEERING GEAR BOLT", "steel", [(.52 + dx, WIDE + .008, zf - .16 + dz) for dx in (-.17, .17) for dz in (-.05, .05)], (0, 1, 0), .026, .016), S.bolts("DROP ARM NUT", "steel", [(.50, WIDE + .225, zf - .17)], (0, 1, 0), .05, .028),
                  S.hose("STEERING HOSE", "black", [(.60, WIDE + .06, zf - .10), (.42, WIDE + .03, zf - .02), (.20, .37, zf - .06), (0.0, .30, zf - .10)], .010), S.hose("STEERING HOSE", "black", [(.60, WIDE + .10, zf - .10), (.40, WIDE + .06, zf + .0), (.18, .39, zf - .10), (-.05, .30, zf - .14)], .010))


def axle(v):
    b = Bench(v)
    z, y, kind = v.axle_z, pin_y(v), shape_of(v)
    c = v.close
    if not v.near:
        b.add(rbox("AXLE", "castiron", (.13, 2 * y, .13), (0, 0, z - (.12 if kind == "front" else 0)), 0, 0))
        if v.driven:
            k = .27 if v.final == "hub" else .36
            b.add(rbox("AXLE", "castiron", (k, k, k), (0, FRONT_OFF if v.lead else 0, z), 0, 0))
        if not (v.lead and v.first):
            guard(b, v)
        return b.done()
    if kind == "front":
        front_beam(b, v, z, y)
    elif v.driven:
        housing(b, v, z, y)
    elif kind:
        tag_beam(b, v, z, y)
    for s in (1, -1):
        wheel_end(b, v, z, y, s, ("knuckle.L" if s > 0 else "knuckle.R") if v.steered else "beam")
    if v.steered:
        rods(b, v, z, y, c)
    if v.hub_drive == "motor":
        hub_motors(b, v, z, y)
    springs(b, v, z)
    if v.driven and not v.lead and v.to_axle and v.final != "electric":
        propshaft(b, v, c)
    if v.driven and v.lead:
        front_shaft(b, v, z)
    if not (v.lead and v.first):
        guard(b, v)
    return b.done()


def shaft_ends(v) -> list:
    """[(where a piece of the propeller shaft begins, what that end belongs to)] from the gearbox, or from the axle before this one."""
    e = np.array([NOSE, 0.0, v.axle_z + .015])
    far = v.to_axle > 1.2
    a = np.array([v.to_axle, 0.0, v.frame_z - .27 if far else e[2]])
    out = [(a, "body" if far else "before")]
    if a[0] - e[0] >= 2.6:                                            # a long way gets a bearing in the middle
        k = max(1, math.ceil((a[0] - e[0]) / 1.9) - 1)
        out += [(np.array([a[0] + (e[0] + 1.35 - a[0]) * q / k, 0.0, v.frame_z - .29]), "body") for q in range(1, k + 1)]
    return out


def propshaft(b, v, c):
    """From the gearbox, or from the axle before this one; the last piece goes up and down with the axle."""
    n, zf = 18 if c else 8, v.frame_z
    p = [q for q, _on in shaft_ends(v)]
    for q, m in enumerate(p[1:]):
        b.add(*S.shaft(p[q], m, .058, n, c))
        if b.near:                                                    # the bearing hangs from a beam between the rails
            b.add(S.turned("SHAFT BEARING", "rubber", [(.055, 0), (.095, 0), (.095, .045), (.055, .045)], m + [.16, 0, 0], m, n), rbox("SHAFT BEARING", "chassis", (.06, .82, .045), (m[0] + .137, 0, zf - .165), .006, 1),
                  *[rbox("SHAFT BEARING", "chassis", (.055, .016, .13), (m[0] + .137, s * .098, zf - .235), .004, 1) for s in (1, -1)], rbox("SHAFT BEARING", "chassis", (.055, .21, .014), (m[0] + .137, 0, zf - .39), .004, 1))
    b.add(*S.shaft(p[-1], (NOSE, 0.0, v.axle_z + .015), .058, n, c, "shaft"))


MODULE = Shape("axle", "Axle", axle, version=2, asks=("axle_z", "tyre_r", "tyre_w", "rim_r", "frame_z", "springs", "driven", "steered", "twin", "track", "to_axle", "lead", "first", "partner", "lifts", "pusher", "guards",
                                                      "final", "through", "lock", "fed", "hub_drive"))
