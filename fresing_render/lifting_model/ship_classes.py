"""The five cranes that stand on a ship's deck (task 0858c): parameters, layout, joints – plain Python, as ``classes.py``,
which hands them out as ``SHIP_CLASSES``. They are no part of ``CLASSES`` (the twelve cranes on wheels and tracks, which
Make a crane starts from): a ship's crane is bolted or welded down, has no counterweight or outriggers to choose, and its
charts go by the wave height.

* ``SC-10``, ``SC-50``, ``SC-150`` – a box boom on a pedestal, luffed by two cylinders, its hoist winch on the boom's foot;
* ``SK-100`` – a knuckle boom for work under water, with a big winch on the main boom;
* ``AF-25`` – an A-frame for the stern: two legs on hinges, two tilt cylinders, a winch on deck.

Model frame: mm, Z up, the deck at z = 0. A pedestal's slew axis is the z axis, its boom points along +x and lies level on its
rest in the CAD pose; the A-frame's hinges are the y axis over the deck, +x is outboard, its legs stand upright in the CAD pose.

Every number is invented, in the range of public data sheets of each size (``tasks/0858/CRANE-SOURCES.md``), never one maker's.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

KINDS = {"SC": "offshore_crane", "SK": "knuckle_boom_crane", "AF": "a_frame"}
KIND_WORDS = {"SC": "ship's crane with a box boom on a pedestal", "SK": "knuckle-boom crane for work under water",
              "AF": "A-frame"}


@dataclass(frozen=True)
class Pedestal:
    """A crane on a pedestal: box boom (``jib_len`` 0) or main boom and jib with a knuckle between them."""
    name: str
    rated: float                  # t, still water, close in
    boom_len: float               # mm, boom foot pin -> head sheaves (knuckle: -> knuckle pin)
    boom_w: float                 # mm, the box
    boom_h: float
    tip_h: float                  # mm, its height at the head
    ped_r: float                  # the pedestal's radius and height, mm
    ped_h: float
    col_h: float                  # slewing ring -> boom foot pin, mm
    barrel_r: float               # the luffing cylinders
    hook_falls: int
    line_pull: float              # t
    block_h: float
    hook_mass: float
    hoist: float                  # m the hook goes down
    mass_base: float              # t: pedestal and boom rest
    mass_upper: float
    mass_boom: float
    flat: float                   # m: the full load as far out as this
    outer: float                  # t at the largest radius, still water
    waves: tuple                  # ((wave height m, share of the still-water load), …)
    speed: float                  # the winch: m/s and m/s² of rope at the drum, s
    accel: float
    delay: float
    modes: tuple
    off_lead: float               # degrees
    side_lead: float
    drum_ds: float = 11.0         # the drum's radius in rope diameters
    drum_w: float = 0.62          # the winch between its flanges, share of the boom's width
    jib_len: float = 0.0          # mm, knuckle pin -> tip sheave
    jib_w: float = 0.0
    jib_h: float = 0.0
    mass_jib: float = 0.0
    luff_max: float = 78.0
    knuckle_min: float = -80.0
    rest_at: float = 0.46         # the boom rest stands under this share of the boom
    wind_max: float = 15.0
    kind: str = "SC"

    @property
    def max_cap(self) -> float:
        return self.rated


@dataclass(frozen=True)
class AFrame:
    """An A-frame: legs on hinges at the ship's edge, tilt cylinders inboard, the winch on deck further in."""
    name: str
    rated: float                  # t, still water
    leg: float                    # mm, hinge -> head sheave, upright
    half: float                   # hinges' middle to a leg's, mm
    half_top: float               # the same at the top
    leg_w: float                  # a leg's box: along x, across
    leg_h: float
    hinge_z: float
    tilt: tuple                   # degrees from upright, + = outboard
    foot: tuple                   # the cylinders' lower pins (x, z), mm
    lug: tuple                    # their upper pins on the legs, as far as (x, z over the hinge)
    barrel_r: float
    winch_x: float                # the winch's place inboard (x), mm
    winch_w: float                # between its flanges
    hook_falls: int
    line_pull: float
    block_h: float
    hook_mass: float
    hoist: float
    mass_base: float
    mass_frame: float
    speed: float
    accel: float
    delay: float
    modes: tuple
    tilts: tuple                  # its load table: (degrees, t standing still, t while it tilts)
    waves: tuple
    off_lead: float
    side_lead: float
    drum_ds: float = 11.0
    wind_max: float = 15.0
    kind: str = "AF"

    @property
    def max_cap(self) -> float:
        return self.rated


SHIP_CLASSES = {c.name: c for c in (
    Pedestal("SC-10", 10.0, 16000.0, 560.0, 780.0, 420.0, 850.0, 3500.0, 2700.0, 105.0, 2, 5.3, 720.0, 0.18, 45.0, 9.5, 14.0, 6.0,
             9.0, 4.8, ((1.0, 0.75), (1.5, 0.60)), 1.0, 0.6, 0.30, (), 3.0, 3.0),
    Pedestal("SC-50", 50.0, 28000.0, 1000.0, 1550.0, 820.0, 1450.0, 4600.0, 4300.0, 200.0, 4, 13.3, 1350.0, 0.9, 60.0, 46.0, 62.0, 30.0,
             14.0, 17.0, ((1.0, 0.76), (1.5, 0.62), (2.0, 0.48)), 1.6, 0.9, 0.25, ("passive",), 4.0, 3.0, drum_w=0.70),
    Pedestal("SC-150", 150.0, 35000.0, 1500.0, 2250.0, 1250.0, 2000.0, 5600.0, 5900.0, 310.0, 4, 40.0, 2300.0, 3.2, 60.0, 58.0, 78.0, 44.0,
             17.0, 58.0, ((1.0, 0.78), (1.5, 0.64), (2.0, 0.50)), 1.2, 0.6, 0.30, ("passive", "tension"), 4.0, 3.0, drum_ds=10.0,
             drum_w=0.74),
    Pedestal("SK-100", 100.0, 17000.0, 1450.0, 1650.0, 1500.0, 1950.0, 5000.0, 5400.0, 290.0, 2, 52.0, 1900.0, 2.4, 200.0, 62.0, 92.0, 58.0,
             16.0, 26.0, ((1.0, 0.92), (1.5, 0.84), (2.5, 0.68)), 2.5, 1.6, 0.10, ("passive", "active", "tension"), 6.0, 5.0,
             drum_ds=15.0, drum_w=1.25, jib_len=12500.0, jib_w=1050.0, jib_h=1250.0, mass_jib=22.0, luff_max=80.0, knuckle_min=-110.0, rest_at=0.485, kind="SK"),
    AFrame("AF-25", 25.0, 10000.0, 3000.0, 2100.0, 620.0, 460.0, 900.0, (-20.0, 45.0), (-5500.0, 650.0), (-560.0, 4500.0), 150.0,
           -9500.0, 1500.0, 2, 13.3, 1100.0, 0.5, 60.0, 16.0, 19.0, 1.5, 0.8, 0.12, ("passive", "active"),
           ((-20.0, 25.0, 15.0), (0.0, 25.0, 15.0), (20.0, 25.0, 13.0), (35.0, 20.0, 10.0), (45.0, 15.0, 7.0)),
           ((1.0, 0.80), (1.5, 0.64), (2.0, 0.48)), 5.0, 4.0),
)}


# ---------------------------------------------------------------------------------------------------------------------

def _pin(point, carrier) -> dict:
    return {"point": [round(float(v), 4) for v in point], "axis": [0.0, 1.0, 0.0], "carrier": carrier}


def barrel(word: str, side: str) -> list:
    """What moves with a cylinder's barrel: its pipe and its hoses."""
    n = f"{word} CYLINDER BARREL {side}"
    return [n, f"{n} HYDRAULIC PIPE", *[f"{n} {q} HOSE" for q in ("OUT", "IN")],
            *[f"{n} {q} FITTING" for q in ("OUT PORT", "OUT END", "IN PORT", "IN END")]]


def cylinder(*args, **kw) -> dict:
    """``classes.fit_cylinder`` with a barrel a little shorter: its head stays clear of the fork round the rod's eye."""
    from . import classes as C
    fit = C.fit_cylinder(*args, **kw)
    fit["barrel_len"] -= 0.9 * fit["rod_r"]
    return fit


def _rope(c, p) -> tuple:
    """(rope Ø, the head sheaves' rope radius), noted in the points."""
    from . import classes as C
    d = C.rope_d(c.line_pull)
    rh = C.head_sheave_r(c, 0.0)
    p.update(rope_d=d, head_sheave_r=rh, head_r=C.rope_middle(rh))
    return d, p["head_r"]


def drum_ratio(c, r: float) -> float:
    """Degrees the hoist drum turns per mm of hoist (round the first layer of rope)."""
    return round(math.degrees(c.hook_falls / r), 6)


WINCH_PLATE = 40.0            # mm: the plate a winch stands on, on the boom
SKID = 200.0                  # mm: the A-frame's winch stands on a skid


def winch_foot(drum_r: float, rope_d: float, layers: int) -> float:
    """``details.winch_foot`` (that module needs OpenCascade, this one does not)."""
    return 1.12 * (drum_r + (layers + 1.6) * rope_d)


def layout(c):
    return aframe(c) if c.kind == "AF" else pedestal(c)


def pedestal(c: Pedestal):
    """Points in the CAD pose: the boom (and the jib) level. ``top`` / ``low``: the boxes' upper and lower side over the pin."""
    from . import classes as C
    from .equipment import full_drum
    L = C.Layout(c)
    p = L.pts
    d, R = _rope(c, p)
    knuckle = c.kind == "SK"
    zr, zp = c.ped_h, c.ped_h + c.col_h
    s = (0.29 if not knuckle else 0.40) * c.boom_len
    col = 0.86 * c.ped_r                                   # the column's front: the cylinders stand before it
    b = np.array([col + 1.25 * c.barrel_r + 0.10 * c.ped_r, 0.0, zp - 0.46 * s])
    pin = np.array([b[0] - 0.15 * s, 0.0, zp])
    top = 0.5 * c.boom_h if not knuckle else R - d / 2 - 45.0      # a knuckle's rope lies over its pins' sheave
    low = top - c.boom_h
    lug = 1.15 * c.barrel_r + 70.0
    q = pin + np.array([s, 0.0, low - lug])
    luff = "Main boom" if knuckle else "Luff"
    p.update(zr=zr, pin=pin.tolist(), top=top, low=low, col_front=col, luff_s=s, lug=lug, b=b.tolist(), q=q.tolist(), luff=luff)
    J = L.joints
    J.append(C._j("Slew", "ROTATE", ["COLUMN.ASM"], (0, 0, zr), C.UP, (-180.0, 180.0), role="slew"))
    J.append(C._j(luff, "ROTATE", ["MAIN BOOM.ASM"], pin, C.LUFF_AXIS, (0.0, c.luff_max), rides_on="Slew", role="luff"))
    last, end = luff, pin                                  # the box that carries the head: its joint, its pin
    e_top, e_low = top, top - c.tip_h
    if knuckle:
        k = pin + np.array([c.boom_len, 0.0, 0.0])
        J.append(C._j("Knuckle", "ROTATE", ["OUTER BOOM.ASM"], k, C.LUFF_AXIS, (c.knuckle_min, 0.0), rides_on=luff, role="knuckle"))
        last, end = "Knuckle", k
        e_low = top - 0.62 * c.jib_h
        p["knuckle"] = k.tolist()
    # the head: its sheaves in front of and under the box, so that the falls hang free at every angle
    zs = e_low - 0.8 * R
    plate = max(20.0, 0.03 * c.tip_h)
    back = max(C.steel_back(R, 0.8 * R, d / 2 + 20.0, c.luff_max), 13.0 * d) + plate
    reach = c.jib_len if knuckle else c.boom_len
    sheave = end + np.array([reach, 0.0, zs])
    p.update(sheave=sheave.tolist(), head_joint=last, back=back, plate=plate, e_top=e_top, e_low=e_low, box_end=float(sheave[0]) - back)
    d0 = R + 14.0 * d + c.block_h
    hmax = 1000.0 * c.hoist
    J.append(C._j("Hook swing", "ROTATE", ["HOOK SWING.ASM"], sheave, C.LUFF_AXIS, None, rides_on=last, follows=luff, ratio=-1.0, role="swing"))
    swing = "Hook swing"
    if knuckle:
        J.append(C._j("Hook swing 2", "ROTATE", ["HOOK SWING 2.ASM"], sheave, C.LUFF_AXIS, None, rides_on=swing, follows="Knuckle",
                      ratio=-1.0, role="swing"))
        swing = "Hook swing 2"
    J.append(C._j("Hoist", "SLIDE", ["HOOK BLOCK.ASM"], sheave, C.DOWN, (0.0, hmax), rides_on=swing, role="hoist"))
    # the winch on the boom's foot, high enough for all its rope
    wr = c.drum_ds * d
    w = c.drum_w * c.boom_w
    full = full_drum(d, wr, w, c.hook_falls, hmax)
    aw = full + (0.75 if not knuckle else 0.95) * c.boom_h
    layers = math.ceil((full - wr) / d) + (0 if not knuckle else 2)
    at = pin + np.array([aw, 0.0, top + WINCH_PLATE + winch_foot(wr, d, layers)])
    p["winch_layers"] = layers
    J.append(C._j("Winch drum", "ROTATE", ["HOIST WINCH DRUM"], at, (0, 1, 0), None, rides_on=luff, follows="Hoist",
                  ratio=drum_ratio(c, wr + d / 2)))
    p.update(winch=(float(at[0]), float(at[2]), wr), winch_w=w, winch_joint=luff, winch_full=full, winch_side=0.0, d0=d0, hmax=hmax)
    # the lead's rollers: a knuckle's sheave on its pin (it hands the rope from boom to jib), one on the head
    rg = 4.0 * d
    first = -(C.heads_of(c) - 1) / 2 * C.PITCH * d
    rows = []
    if knuckle:
        rows.append({"name": "knuckle", "joint": luff, "to_joint": "Knuckle", "at": (float(k[0]), float(k[2])), "r": R, "y": 0.0})
    rows.append({"name": "boom head", "joint": last, "at": (p["box_end"] + plate + rg + 1.2 * d, float(end[2]) + e_top + d / 2 + 25.0 - rg),
                 "r": rg, "y": first})
    p["rollers"] = rows
    # the cylinders, two side by side
    y = 0.5 * c.boom_w - 0.95 * c.barrel_r
    rod = 0.66 * c.barrel_r
    p["cyl_y"] = y
    fit = cylinder(pin, b, q, (0.0, c.luff_max), rod_r=rod, barrel_r=c.barrel_r)
    for side, sg in (("L", 1.0), ("R", -1.0)):
        o = np.array([0.0, sg * y, 0.0])
        L.cylinders.append({"name": f"Luffing cylinder {side}", "barrel": barrel("LUFFING", side),
                            "rod": [f"LUFFING CYLINDER ROD {side}"], "barrel_pin": _pin(b + o, "COLUMN.ASM"),
                            "rod_pin": _pin(q + o, "MAIN BOOM.ASM"), "fit": fit})
    if knuckle:                                            # under the main boom, pushing the jib up
        kr = 0.86 * c.barrel_r
        yk = max(0.5 * c.jib_w - kr, 1.22 * kr)
        kb = k + np.array([-0.44 * c.boom_len, 0.0, low - 2.1 * kr - 60.0])
        a = math.radians(-32.0)
        kq = k + 2.05 * c.jib_h * np.array([math.cos(a), 0.0, math.sin(a)])
        fit = cylinder(k, kb, kq, (c.knuckle_min, 0.0), rod_r=0.66 * kr, barrel_r=kr)
        p.update(kb=kb.tolist(), kq=kq.tolist(), kn_y=yk, kn_r=kr)
        for side, sg in (("L", 1.0), ("R", -1.0)):
            o = np.array([0.0, sg * yk, 0.0])
            L.cylinders.append({"name": f"Knuckle cylinder {side}", "barrel": barrel("KNUCKLE", side),
                                "rod": [f"KNUCKLE CYLINDER ROD {side}"], "barrel_pin": _pin(kb + o, "MAIN BOOM.ASM"),
                                "rod_pin": _pin(kq + o, "OUTER BOOM.ASM"), "fit": fit})
    L.hook_point = (float(sheave[0]), 0.0, float(sheave[2] - d0))
    if knuckle:
        L.poses = [{"name": "Working", "values": {"Slew": 90.0, luff: 55.0, "Knuckle": -50.0, "Hoist": 4000.0}},
                   {"name": "Long reach", "values": {"Slew": 90.0, luff: 28.0, "Knuckle": -18.0, "Hoist": 9000.0}},
                   {"name": "Close in", "values": {"Slew": 90.0, luff: 74.0, "Knuckle": -105.0, "Hoist": 3000.0}},
                   {"name": "Stowed", "values": {}}]
    else:
        L.poses = [{"name": "Working", "values": {"Slew": 90.0, luff: 48.0, "Hoist": round(0.10 * hmax, 1)}},
                   {"name": "Long reach", "values": {"Slew": 90.0, luff: 15.0, "Hoist": round(0.08 * hmax, 1)}},
                   {"name": "Steep", "values": {"Slew": 90.0, luff: c.luff_max - 3.0, "Hoist": round(0.12 * hmax, 1)}},
                   {"name": "Stowed", "values": {}}]
    return L


def aframe(c: AFrame):
    from . import classes as C
    from .equipment import full_drum
    L = C.Layout(c)
    p = L.pts
    d, R = _rope(c, p)
    out = (0.0, 1.0, 0.0)                                  # a positive tilt leans outboard (+x)
    h = np.array([0.0, 0.0, c.hinge_z])
    sheave = h + np.array([0.30 * c.leg_w, 0.0, c.leg])
    b, q = np.array([c.foot[0], 0.0, c.foot[1]]), h + np.array([c.lug[0], 0.0, c.lug[1]])
    p.update(hinge=h.tolist(), sheave=sheave.tolist(), b=b.tolist(), q=q.tolist(), beam_low=float(sheave[2]) + 17.0 * d)
    J = L.joints
    J.append(C._j("Tilt", "ROTATE", ["FRAME.ASM"], h, out, c.tilt, role="tilt"))
    J.append(C._j("Hook swing", "ROTATE", ["HOOK SWING.ASM"], sheave, out, None, rides_on="Tilt", follows="Tilt", ratio=-1.0, role="swing"))
    J.append(C._j("Winch payout", "SLIDE", [], sheave, C.DOWN, None, rides_on="Hook swing", follows="Tilt", ratio=0.0, role="payout"))
    hmax = 1000.0 * c.hoist
    J.append(C._j("Hoist", "SLIDE", ["HOOK BLOCK.ASM"], sheave, C.DOWN, (0.0, hmax), rides_on="Winch payout", role="hoist"))
    wr = c.drum_ds * d
    full = full_drum(d, wr, c.winch_w, c.hook_falls, hmax + c.leg)
    layers = math.ceil((full - wr) / d) + 1
    at = np.array([c.winch_x, 0.0, SKID + winch_foot(wr, d, layers)])
    p["winch_layers"] = layers
    J.append(C._j("Winch drum", "ROTATE", ["HOIST WINCH DRUM"], at, (0, 1, 0), None, follows="Hoist", ratio=drum_ratio(c, wr + d / 2)))
    d0 = R + 14.0 * d + c.block_h + 250.0
    p.update(winch=(float(at[0]), float(at[2]), wr), winch_w=c.winch_w, winch_joint=None, winch_full=full, winch_side=0.0, d0=d0, hmax=hmax,
             head_joint="Tilt")
    fit = cylinder(h, b, q, c.tilt, axis=out, rod_r=0.66 * c.barrel_r, barrel_r=c.barrel_r)
    for side, sg in (("L", 1.0), ("R", -1.0)):
        o = np.array([0.0, sg * leg_y(c, c.lug[1]), 0.0])
        L.cylinders.append({"name": f"Tilt cylinder {side}", "barrel": barrel("TILT HYDRAULIC", side), "rod": [f"TILT HYDRAULIC CYLINDER ROD {side}"],
                            "barrel_pin": _pin(b + o, "BASE.ASM"), "rod_pin": _pin(q + o, "FRAME.ASM"), "fit": fit})
    L.hook_point = (float(sheave[0]), 0.0, float(sheave[2] - d0))
    L.poses = [{"name": "Over the deck", "values": {"Tilt": -18.0, "Hoist": 2500.0}},
               {"name": "Upright", "values": {"Hoist": 2500.0}},
               {"name": "Over the stern", "values": {"Tilt": 38.0, "Hoist": 4000.0}}]
    return L


def leg_y(c: AFrame, up: float) -> float:
    """How far from the middle a leg stands ``up`` mm over its hinge: straight up to its lug, then leaning in to the top."""
    at = c.lug[1] + 700.0
    t = max(0.0, (up - at) / (c.leg - at))
    return c.half + (c.half_top - c.half) * min(t, 1.2)
