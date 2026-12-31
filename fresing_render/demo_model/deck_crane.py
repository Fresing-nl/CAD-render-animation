"""The demo ship's deck crane (task 0807e: made again in detail; before it a function of ``vessel.py``, tasks 0076, 0174,
0247). Invented: what such cranes have in general, no maker's shape, colour or name.

A pedestal with a door, a ladder and a platform round it; a slewing house with louvres, a roof rail, an oil cooler and the
glazed cab with its landing; a boom of two plated box girders held up by two luffing cylinders; the hoist drum between the
girders, its wire along under the boom to the head sheave and plumb down to a ball hook. Cab, ladder, rails, hoses, lamps,
pins and the hook come from the cranes' kit (``lifting_model/details.py``, ``hooks.py``, ``extras.py``).

**What the demo counts on stays as it was:** the five joints with their axes and limits, the wire's way, the drum, the names
``CRANE BOOM``, ``HOIST WIRE``, ``WINCH DRUM``, ``WIRE ROPE``, ``HOOK BLOCK`` … (``blender/demo.py`` looks them up).

Local origin on the slewing axis at the deck, z up; the boom points along +x at ``CRANE_LUFF`` degrees (parked). Boom
coordinates: x along the boom from its foot pin, y as the crane's, z square to it.
"""

from __future__ import annotations

import math

import numpy as np

from . import geom as g
from .geom import Asm, Part, Rot, T
from .route import rope_route

YELLOW = (0.976, 0.659, 0.0)
WHITE = (0.93, 0.93, 0.91)
GALV = (0.60, 0.61, 0.62)
DARK = (0.16, 0.17, 0.18)
CHROME = (0.86, 0.87, 0.88)
ROPE_GREY = (0.45, 0.46, 0.47)          # the hoist wire (task 0174)

CRANE_BOOM = 22000.0
CRANE_LUFF = 70.0             # the boom's angle above the horizontal as modelled (joint value 0)
LUFF_LIMITS = (-55.0, 10.0)   # deg from there: 15 … 80 above the horizontal

HOIST_ROPE_D = 28.0           # the crane's hoist wire Ø (task 0174, invented)
HOIST_X = 2900.0              # the hoist drum's middle along the boom (between its first two cross beams)
HOIST_HALF = 350.0            # half the drum's length between its flanges
HOIST_RC = 220.0              # the rope's middle on the first layer
HOIST_LAYERS = 4
HOIST_SHEAVE_R = 300.0        # the head sheave: the rope's middle round it
HOIST_DROP = 1200.0           # the wire from the head sheave down to the hook's top
HOOK = "Hook lower"           # task 0247: the hook's slide joint (the demo lowers it on the hoist wire)
HOOK_DROP = 30000.0           # its travel: down to the water beside the ship with the crane slewed outboard
RATED = 10.0                  # t: written on the hook and the boom (one fall of a 28 mm wire)

# the pedestal and the house (mm above the deck)
R_PED = 1300.0
PED_H = 3200.0
DECK_Z = 1890.0               # the platform round the pedestal: its top
R_DECK = 2350.0
ZS = 3230.0                   # the slewing house starts here ...
FLOOR = ZS + 300.0            # ... its floor, the cab's floor and the landing
ROOF = FLOOR + 2400.0
HX0, HX1, HY = -2600.0, 1000.0, 1300.0      # the house: from, to along x, half its width
PIN = (700.0, 0.0, ZS + 3200.0)              # the boom's foot pin
CAB = (-600.0, -1975.0, 2000.0, 1250.0, 2200.0)      # its rear edge, its middle across, length, width, height

# the boom's girders
G_Y0, G_Y1 = 800.0, 250.0     # their middle from the boom's middle, at the foot and at the head
G_W = 350.0                   # width over the flanges
FOOT_R, FOOT_PIN = 280.0, 240.0

# the luffing cylinders: one under each girder
CYL_S, CYL_N = 4500.0, -480.0                # the rod's pin in boom coordinates (x, z)
CYL_BASE = (1500.0, 3850.0)                  # the barrel's pin (x, z)
CYL_BARREL_R, CYL_ROD_R, CYL_PIN = 130.0, 80.0, 130.0


def girder_y(s: float) -> float:
    return G_Y0 + (G_Y1 - G_Y0) * s / CRANE_BOOM


CYL_Y = girder_y(CYL_S)


def hoist() -> dict:
    """The crane's hoist (task 0174): a grooveless drum with its wire wound full width in ``HOIST_LAYERS`` layers (one
    solid), the wire leaving its underside along under the boom (boom z = -450) to the head sheave hung under the
    boom head, round it and down plumb (the boom parked at ``CRANE_LUFF``) to the hook. Boom coordinates."""
    d = HOIST_ROPE_D
    rr = d / 2.0
    r_out = HOIST_RC + (HOIST_LAYERS - 1) * d * math.cos(math.radians(30.0))     # the outer layer's rope middle
    under = -450.0                                      # the wire's middle along under the boom
    drum_z = under + r_out
    flange_r = HOIST_RC + rr + (HOIST_LAYERS + 1.5) * d * 0.9
    drum = Asm("HOIST DRUM UNIT")
    drum.add(Part("WINCH DRUM", g.cyl(HOIST_RC - rr, 2 * HOIST_HALF + 2.0, (0, -HOIST_HALF - 1.0, 0), (0, 1, 0)),
                  YELLOW))
    for sy in (-1.0, 1.0):
        drum.add(Part("DRUM FLANGE", g.cyl(flange_r, 40.0, (0, sy * HOIST_HALF, 0), (0, sy, 0)), YELLOW))
    drum.add(Part("WIRE ROPE", g.tube(r_out + rr, HOIST_RC - rr - 0.5, 2 * HOIST_HALF - 1.0, (0, -HOIST_HALF + 0.5, 0),
                                      (0, 1, 0)), ROPE_GREY))
    L = CRANE_BOOM
    sc = np.array([L - 300.0, 0.0, under - HOIST_SHEAVE_R])
    a = math.radians(-CRANE_LUFF)                      # the rope leaves the sheave plumb (world down in boom terms)
    tp = sc[[0, 2]] + HOIST_SHEAVE_R * np.array([math.cos(a), math.sin(a)])
    down = np.array([-math.sin(math.radians(CRANE_LUFF)), -math.cos(math.radians(CRANE_LUFF))])
    hook_top = tp + HOIST_DROP * down
    route = rope_route("hoist wire", d, 0.0, [
        ("sheave", (HOIST_X, drum_z), r_out, +1, {"name": "drum"}),
        ("sheave", (sc[0], sc[2]), HOIST_SHEAVE_R, -1, {"name": "head sheave"}),
        ("point", tuple(hook_top))])
    origin = hook_top - 600.0 * down                    # the hook's frame: the wire's end 600 below it, plumb
    return {"drum": drum, "drum_z": drum_z, "sheave_c": sc.tolist(), "route": route, "rope_rc": r_out,
            "hook_origin": [float(origin[0]), 0.0, float(origin[1])], "pin_r": 0.45 * max(0.18 * HOIST_SHEAVE_R,
                                                                                           rr * 2.5) - 3.0}


def luff_pins(value: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """(barrel pin, rod pin) as (x, z) in the crane's coordinates, the luff joint at ``value`` degrees."""
    a = math.radians(CRANE_LUFF + value)
    u, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    return np.array(CYL_BASE), np.array([PIN[0], PIN[2]]) + CYL_S * u + CYL_N * n


def _length(value: float) -> float:
    b, r = luff_pins(value)
    return float(np.linalg.norm(r - b))


def _about(deg: float) -> np.ndarray:
    return Rot((0, 0, 1), deg)


def _bolt_ring(r: float, n: int, z: float, d: float, h: float) -> list:
    return [g.cyl(d, h, (r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]


def _round_rail(r: float, z: float, n: int = 12) -> object:
    """A handrail all round a platform: two rings, a toe board, ``n`` posts (one solid)."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeTorus
    rings = [g.xform(BRepPrimAPI_MakeTorus(r, q).Shape(), T(0, 0, z + h)) for q, h in ((21.0, 1079.0), (16.0, 570.0))]
    posts = [g.xform(g.box(-7.0, -28.0, 0.0, 14.0, 56.0, 1079.0), Rot((0, 0, 1), 360.0 * (k + 0.5) / n) @ T(r, 0, z)) for k in range(n)]
    return g.fuse(*rings, g.tube(r + 3.0, r - 3.0, 100.0, (0, 0, z + 8.0)), *posts)


# ---------------------------------------------------------------------------------------------------------------------
# the pieces

def _pedestal(a: Asm, D) -> None:
    gusset = g.Frame((0, 0, 0), (1, 0, 0), (0, -1, 0))
    tri = [(R_PED - 20.0, 30.0), (1640.0, 30.0), (1640.0, 90.0), (R_PED + 40.0, 520.0), (R_PED - 20.0, 520.0)]
    tri_top = [(R_PED - 20.0, 3060.0), (1500.0, 3060.0), (R_PED + 30.0, 2700.0), (R_PED - 20.0, 2700.0)]
    ribs = [g.xform(g.polygon_prism(tri, 25.0), _about(30.0 * k) @ gusset @ T(0, 0, -12.5)) for k in range(12)
            if k not in (6, 9)]                          # (the ladder, the door)
    ribs += [g.xform(g.polygon_prism(tri_top, 20.0), _about(15.0 + 30.0 * k) @ gusset @ T(0, 0, -10.0)) for k in range(12)]
    # a door in a flat frame, on the inboard side (-y)
    frame = g.box(-420.0, -R_PED - 60.0, 60.0, 840.0, 300.0, 1700.0)
    shell = g.fuse(g.cyl(R_PED, PED_H), g.cyl(1700.0, 40.0), g.cyl(1550.0, 150.0, (0, 0, PED_H - 150.0)), frame, *ribs,
                   *_bolt_ring(1600.0, 24, 39.0, 24.0, 25.0), *_bolt_ring(1450.0, 36, PED_H - 174.0, 22.0, 25.0))
    a.add(Part("CRANE PEDESTAL", shell, YELLOW))
    yd = -R_PED - 60.0
    door = g.fuse(D.across(D.round_rect(700.0, 1560.0, 90.0, (0, 910.0)), yd - 14.0, yd),
                  *[g.cyl(16.0, 160.0, (-352.0, yd - 16.0, z), (0, 0, 1)) for z in (330.0, 1330.0)])
    a.add(Part("PEDESTAL DOOR", door, WHITE))
    a.add(Part("DOOR HANDLE", D._rod_chain([(270.0, yd - 14.0, 880.0), (270.0, yd - 70.0, 880.0), (270.0, yd - 70.0, 1040.0),
                                           (270.0, yd - 14.0, 1040.0)], 9.0), DARK))
    # the platform round it, its hatch and the ladder up through the hatch (aft)
    F = _about(180.0)
    hatch = g.xform(g.box(R_PED + 5.0, -390.0, DECK_Z - 300.0, 860.0, 780.0, 400.0), F)
    ring = g.tube(R_DECK, R_PED + 2.0, 30.0, (0, 0, DECK_Z - 30.0))
    under = [(R_PED + 3.0, DECK_Z - 29.0), (R_DECK - 60.0, DECK_Z - 29.0), (R_DECK - 60.0, DECK_Z - 110.0),
             (R_PED + 3.0, DECK_Z - 620.0)]
    arms = [g.xform(g.polygon_prism(under, 16.0), _about(22.5 + 45.0 * k) @ gusset @ T(0, 0, -8.0)) for k in range(8)]
    a.add(Part("CRANE PLATFORM", g.cut(g.fuse(ring, g.tube(R_DECK, R_DECK - 12.0, 110.0, (0, 0, DECK_Z - 110.0)), *arms),
                                       hatch), GALV))
    D.add(a, D.ladder(DECK_Z + 960.0, 420.0, color=GALV), F @ T(R_PED + 144.0, 0, 41.0))
    r = R_DECK - 45.0
    a.add(Part("HANDRAIL", _round_rail(r, DECK_Z), GALV))
    x1 = R_PED + 905.0
    rail = [(-R_PED - 160.0, 440.0, DECK_Z), (-x1, 440.0, DECK_Z), (-x1, -440.0, DECK_Z)]
    D.add(a, D.handrail(rail, every=1300.0, color=GALV))


def _house(slew: Asm, D, X) -> None:
    xp, zp = PIN[0], PIN[2]
    cx, cy, cl, cw, ch = CAB
    # its side view: the rear leans, a plinth as wide as the cab
    side = D.rounded([(HX0 + 120.0, FLOOR), (HX1, FLOOR), (HX1, ROOF - 120.0), (HX1 - 120.0, ROOF), (HX0, ROOF),
                      (HX0, FLOOR + 500.0)], 60.0)
    body = D.across(side, -HY, HY)
    plinth = g.box(HX0 + 200.0, -HY, FLOOR - 80.0, HX1 - HX0 - 200.0, 2 * HY, 90.0)
    cab_floor = g.box(cx, cy - cw / 2, FLOOR - 80.0, cl, cw + 60.0, 79.0)
    beams = [g.box(x, cy - cw / 2 + 60.0, FLOOR - 200.0, 90.0, 1500.0, 121.0) for x in (cx + 150.0, cx + cl - 700.0)]
    parts = [body, g.cyl(1500.0, 130.0, (0, 0, ZS)), g.cyl(1290.0, 200.0, (0, 0, ZS + 120.0)), plinth, cab_floor, *beams]
    cuts = []
    for sy in (-1.0, 1.0):
        for y in (sy * G_Y0 - 310.0, sy * G_Y0 + 190.0):                       # the boom foot's fork
            parts.append(D.across(D.hull((xp, zp), 300.0, (560.0, ROOF - 100.0), 430.0), y, y + 120.0))
        for y in (sy * CYL_Y - 115.0, sy * CYL_Y + 70.0):                      # the luffing cylinder's fork
            parts.append(D.across(D.hull(CYL_BASE, 150.0, (HX1 - 40.0, CYL_BASE[1] + 60.0), 300.0), y, y + 45.0))
        cuts.append(g.cyl(FOOT_PIN / 2 + 0.5, 800.0, (xp, sy * G_Y0 - 400.0, zp), (0, 1, 0)))
        cuts.append(g.cyl(CYL_PIN / 2 + 0.4, 400.0, (CYL_BASE[0], sy * CYL_Y - 200.0, CYL_BASE[1]), (0, 1, 0)))
    # seams between its panels
    for x in (-1750.0, -880.0, 0.0):
        cuts.append(g.box(x, HY - 6.0, FLOOR + 80.0, 8.0, 20.0, ROOF - FLOOR - 160.0))
    # hollows behind the louvres (they stand in them)
    lou = [(HY, x, 620.0) for x in (-1690.0, -820.0)]
    for y, x, w in lou:
        cuts.append(g.box(x, y - 60.0, FLOOR + 1100.0, w, 80.0, 900.0))
    slew.add(Part("CRANE HOUSE", g.cut(g.fuse(*parts), *cuts), YELLOW))
    for y, x, w in lou:
        fr = g.cut(g.box(x + 1.0, y - 59.0, FLOOR + 1101.0, w - 2.0, 74.0, 898.0),
                   g.box(x + 41.0, y - 61.0, FLOOR + 1141.0, w - 82.0, 90.0, 818.0))
        slats = [g.xform(g.box(x + 40.5, -34.0, -4.0, w - 81.0, 68.0, 8.0), T(0, y - 22.0, FLOOR + 1185.0 + 73.0 * k) @
                         Rot((1, 0, 0), -38.0)) for k in range(11)]
        slew.add(Part("HOUSE LOUVRE", g.fuse(fr, *slats), GALV))
    # a door behind the cab, the ladder to the roof beside it
    yd = -HY
    slew.add(Part("HOUSE DOOR", g.fuse(D.across(D.round_rect(720.0, 1850.0, 80.0, (-1180.0, FLOOR + 985.0)), yd - 14.0, yd),
                                       *[g.cyl(16.0, 160.0, (-1538.0, yd - 16.0, z)) for z in (FLOOR + 350.0, FLOOR + 1450.0)]),
                  WHITE))
    slew.add(Part("DOOR HANDLE", D._rod_chain([(-900.0, yd - 14.0, FLOOR + 900.0), (-900.0, yd - 70.0, FLOOR + 900.0),
                                              (-900.0, yd - 70.0, FLOOR + 1060.0), (-900.0, yd - 14.0, FLOOR + 1060.0)], 9.0), DARK))
    D.add(slew, D.ladder(ROOF - FLOOR + 1000.0, 420.0, color=GALV), T(-2060.0, -HY - 150.0, FLOOR) @ _about(-90.0))
    # the landing: behind the cab and along its outside
    yo = cy - cw / 2
    land = g.fuse(g.box(-2500.0, yo, FLOOR - 40.0, 1899.0, HY * -1.0 - yo - 1.0, 40.0),
                  g.box(-1500.0, yo - 700.0, FLOOR - 40.0, 2000.0, 699.0, 40.0),
                  g.box(-1500.0, yo - 2.0, FLOOR - 40.0, 899.0, 4.0, 40.0),
                  g.box(-1500.0, yo - 700.0, FLOOR - 160.0, 2000.0, 14.0, 121.0),
                  g.box(-2500.0, yo, FLOOR - 160.0, 14.0, HY * -1.0 - yo - 1.0, 121.0),
                  *[g.box(x, yo - 690.0, FLOOR - 160.0, 14.0, 690.0 + (HY * -1.0 - yo - 1.0 if x < cx - 20 else 0.0), 121.0)
                    for x in (-1400.0, -640.0, 480.0)])
    slots = [g.box(x, y, FLOOR - 60.0, 60.0, 400.0, 80.0) for x in np.arange(-2440.0, -680.0, 100.0) for y in
             (yo + 60.0, yo + 560.0)]
    slots += [g.box(x, yo - 600.0, FLOOR - 60.0, 60.0, 500.0, 80.0) for x in np.arange(-1340.0, 420.0, 100.0) if abs(x + 640.0) > 70.0]
    slew.add(Part("CAB LANDING", g.cut(land, *slots), GALV))
    yr, z = yo - 660.0, FLOOR
    D.add(slew, D.handrail([(-2460.0, -HY - 60.0, z), (-2460.0, yo + 40.0, z), (-1460.0, yo + 40.0, z), (-1460.0, yr, z), (460.0, yr, z),
                            (460.0, yo - 230.0, z)], every=1300.0, color=GALV))
    # the cab, its cooler and lamps
    D.add(slew, D.cab(cl, cw, ch, WHITE, door=-1.0), T(cx, cy, FLOOR))
    zt = FLOOR + ch
    slew.add(Part("CAB AIR CONDITIONER", g.cut(D.across(D.rounded([(350.0, 0.0), (1050.0, 0.0), (1000.0, 210.0), (400.0, 210.0)], 40.0),
                                                       -330.0, 330.0), *[g.box(980.0, -270.0, 45.0 + 32.0 * k, 90.0, 540.0, 14.0)
                                                                         for k in range(4)]), WHITE), T(cx, cy, zt))
    lamp = D.work_lamp(190.0)
    for y in (cy - 430.0, cy + 430.0):
        D.add(slew, lamp, T(cx + 1560.0, y, zt))
    # on the roof: a rail, the oil cooler, a beacon
    yk, x0 = HY - 50.0, HX0 + 60.0
    D.add(slew, D.handrail([(-150.0, yk, ROOF), (x0, yk, ROOF), (x0, -yk, ROOF), (-2330.0, -yk, ROOF)], every=1300.0, color=GALV))
    D.add(slew, D.handrail([(-1790.0, -yk, ROOF), (-150.0, -yk, ROOF)], every=1300.0, color=GALV))
    D.add(slew, X.cooler(900.0), T(-1850.0, 350.0, ROOF))
    slew.add(Part("HOUSE HATCH", g.fuse(D.across(D.rounded([(-350.0, 0.0), (350.0, 0.0), (330.0, 90.0), (-330.0, 90.0)], 20.0),
                                                 -350.0, 350.0), D._rod_chain([(-100.0, 0, 85.0), (-100.0, 0, 150.0), (100.0, 0, 150.0),
                                                                               (100.0, 0, 85.0)], 12.0)), YELLOW), T(-850.0, 300.0, ROOF))
    D.add(slew, D.beacon(170.0), T(-2350.0, 1000.0, ROOF))
    # the pins: the boom's foot, the cylinders' lower ends
    foot, low = D.pin(FOOT_PIN, 680.0), D.pin(CYL_PIN, 264.0)
    for sy in (-1.0, 1.0):
        turn = np.eye(4) if sy > 0 else _about(180.0)
        D.add(slew, foot, T(xp, sy * G_Y0, zp) @ turn)
        D.add(slew, low, T(CYL_BASE[0], sy * CYL_Y, CYL_BASE[1]) @ turn)


def _cylinders(slew: Asm, D) -> dict:
    """The two luffing cylinders at the parked pose: a part each for the barrel and the rod in one sub-assembly."""
    b, r = luff_pins()
    now, short, long = _length(0.0), _length(LUFF_LIMITS[0]), _length(LUFF_LIMITS[1])
    gland = 0.45 * 2 * CYL_BARREL_R
    tube = short - 330.0 - gland                         # the rod's eye stays clear of the gland right in
    assert tube > long - short + 400.0, "the barrel is shorter than its stroke"
    piston = now - short + 330.0                          # the piston's face from the barrel pin, as modelled
    eye = D.cylinder_eye(CYL_PIN, 130.0, 170.0, 230.0)       # (the cylinder's own x runs from pin to pin)
    barrel = g.fuse(eye, g.cut(g.cyl(CYL_BARREL_R, tube - 200.0, (200.0, 0, 0), (1, 0, 0)),
                               g.cyl(CYL_BARREL_R - 20.0, tube, (260.0, 0, 0), (1, 0, 0))),
                    g.xform(D.cylinder_gland(2 * CYL_BARREL_R, 2 * CYL_ROD_R, gland), T(tube - 1.0, 0, 0)),
                    *[g.cyl(30.0, 90.0, (x, 0, -CYL_BARREL_R - 80.0)) for x in (340.0, tube - 130.0)],
                    g.tube(CYL_BARREL_R + 14.0, CYL_BARREL_R - 5.0, 60.0, (0.55 * tube, 0, 0), (1, 0, 0)))
    turned = Rot((0, 0, 1), 180.0)
    rod = g.fuse(g.cyl(CYL_BARREL_R - 21.0, 90.0, (piston, 0, 0), (1, 0, 0)),
                 g.cyl(CYL_ROD_R, now - piston - 50.0 - 160.0, (piston + 50.0, 0, 0), (1, 0, 0)),
                 g.xform(D.cylinder_eye(CYL_PIN, 130.0, 2 * CYL_ROD_R - 10.0, 200.0), T(now, 0, 0) @ turned))
    ang = math.degrees(math.atan2(r[1] - b[1], r[0] - b[0]))
    unit = Asm("LUFFING CYLINDER")
    unit.add(Part("LUFFING CYLINDER BARREL", barrel, YELLOW))
    unit.add(Part("LUFFING CYLINDER ROD", rod, CHROME))
    # a pipe along the barrel's outside, from its lower port to the upper one
    q = CYL_BARREL_R
    unit.add(Part("HYDRAULIC PIPE", D._rod_chain([(tube - 130.0, 0, -q - 81.0), (tube - 130.0, 0, -q - 130.0), (tube - 200.0, 45.0, -q - 130.0),
                                                 (tube - 260.0, 45.0, -q - 45.0),
                                                 (440.0, 45.0, -q - 45.0)], 14.0), GALV))
    for sy in (-1.0, 1.0):
        slew.add(unit, T(b[0], sy * CYL_Y, b[1]) @ Rot((0, 1, 0), -ang), "LUFFING CYLINDER " + ("PS" if sy > 0 else "SB"))
    return {"stroke": [short - now, long - now], "length": now}


def _boom_shape(D):
    L = CRANE_BOOM
    parts, tools = [], []
    x_g = L - 500.0                                       # the girders end inside the head
    slope = math.degrees(math.atan2(G_Y1 - G_Y0, L))
    top = [(0.0, 200.0), (CYL_S, 300.0), (x_g, 210.0)]
    bot = [(0.0, -200.0), (CYL_S, -300.0), (x_g, -190.0)]
    web = D.across(top + bot[::-1], -G_W / 2 + 30.0, G_W / 2 - 30.0)
    fl = []
    for line, s in ((top, -1.0), (bot, 1.0)):
        fl.append(D.across(line + [(x, z + s * 24.0) for x, z in reversed(line)], -G_W / 2, G_W / 2))
    ribs = []
    for x in (1200.0, 2300.0, 3500.0, 4500.0, 6300.0, 8600.0, 10900.0, 13200.0, 15500.0, 17800.0, 20000.0):
        hi = float(np.interp(x, [p[0] for p in top], [p[1] for p in top])) - 10.0
        lo = float(np.interp(x, [p[0] for p in bot], [p[1] for p in bot])) + 10.0
        ribs.append(g.box(x - 8.0, -G_W / 2 + 6.0, lo, 16.0, G_W - 12.0, hi - lo))
    girder = g.fuse(web, *fl, *ribs)
    for sy in (-1.0, 1.0):
        parts.append(g.xform(girder, T(0, sy * G_Y0, 0) @ Rot((0, 0, 1), sy * slope)))
        parts.append(g.cyl(FOOT_R, G_W + 10.0, (0, sy * G_Y0 - G_W / 2 - 5.0, 0), (0, 1, 0)))
        tools.append(g.cyl(FOOT_PIN / 2 + 0.5, 700.0, (0, sy * G_Y0 - 350.0, 0), (0, 1, 0)))
        for y in (sy * CYL_Y - 115.0, sy * CYL_Y + 70.0):                  # the lugs for the luffing cylinder's rod
            parts.append(D.across([(CYL_S - 330.0, -285.0), (CYL_S + 330.0, -285.0), (CYL_S + 330.0, -310.0)] +
                                  [(x, z) for x, z in _nose((CYL_S, CYL_N), 135.0)] + [(CYL_S - 330.0, -310.0)], y, y + 45.0))
        tools.append(g.cyl(CYL_PIN / 2 + 0.4, 400.0, (CYL_S, sy * CYL_Y - 200.0, CYL_N), (0, 1, 0)))
    # cross beams, and braces between them past the drum
    xs = np.linspace(1500.0, L - 800.0, 8)
    for x in xs:
        w = girder_y(x) - 60.0
        parts.append(g.box(x - 80.0, -w, -150.0, 160.0, 2 * w, 300.0))
    for k, (x0, x1) in enumerate(zip(xs[1:], xs[2:])):
        s = 1.0 if k % 2 else -1.0
        parts.append(g.beam((x0, s * (girder_y(x0) - 60.0), 0.0), (x1, -s * (girder_y(x1) - 60.0), 0.0), 110.0, 120.0))
    # the head: two cheeks that go on over the sheave, a box between them
    side = [(L - 1000.0, -205.0), (L - 1000.0, 225.0), (L - 60.0, 240.0), (L + 300.0, 90.0), (L + 300.0, -210.0), (L - 60.0, -400.0),
            (L - 560.0, -400.0)]
    for y in (-450.0, 410.0):
        parts.append(D.across(D.rounded(side, 70.0), y, y + 40.0))
    core = [(L - 900.0, -170.0), (L - 900.0, 190.0), (L - 80.0, 200.0), (L + 240.0, 70.0), (L + 240.0, -190.0), (L - 60.0, -370.0),
            (L - 540.0, -370.0)]
    parts.append(D.across(core, -420.0, 420.0))
    sc = hoist()["sheave_c"]
    for y in (-60.0, 60.0):                               # the strip the sheave's bracket is welded to
        parts.append(g.box(sc[0] - 200.0, y - 20.0, -401.0, 400.0, 40.0, 40.0))
    return g.cut(g.fuse(*parts), *tools)


def _nose(c, r: float) -> list:
    """The round lower end of a lug as points, from its front to its rear."""
    return [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in np.linspace(0.0, -math.pi, 13)]


def _boom(D, X, H, hz: dict) -> tuple:
    """(the boom's assembly, its children: drum, head sheave, hook)."""
    L = CRANE_BOOM
    boom = Asm("CRANE BOOM")
    boom.add(Part("CRANE BOOM", _boom_shape(D), YELLOW))
    cd = boom.add(hz["drum"], T(HOIST_X, 0.0, hz["drum_z"]))
    inner = girder_y(HOIST_X) - G_W / 2 + 30.0             # the girders' webs at the drum
    y0 = HOIST_HALF + 50.0                                 # just off the flange
    w = inner - y0 + 5.0
    foot = lambda y, t, h=200.0: g.box(-200.0, y, -70.0, 400.0, t, h)       # a plate on the web, between the flanges  # noqa: E731
    bearing = Part("HOIST BEARING", g.fuse(g.cyl(120.0, w - 42.0, (0, y0, 0), (0, 1, 0)), foot(inner - 32.0 - 6.0, 32.0)), YELLOW)
    for turn in (0.0, 180.0):
        boom.add(bearing, T(HOIST_X, 0.0, hz["drum_z"]) @ Rot((0, 0, 1), turn))
    # the hoist's gearbox and motor outside the port girder, a cap on the other side, the hoses along the girder
    yo = girder_y(HOIST_X) + G_W / 2 - 30.0 + 2.0          # the web's outside
    drive = g.fuse(foot(yo + 6.0, 44.0), g.cyl(175.0, 200.0, (0, yo + 45.0, 0), (0, 1, 0)),
                   g.cyl(105.0, 430.0, (0, yo + 45.0, 0), (0, 1, 0)), g.box(-75.0, yo + 300.0, 60.0, 150.0, 110.0, 110.0),
                   *[g.xform(g.cyl(13.0, 14.0, (145.0, yo + 244.0, 0.0), (0, 1, 0)), Rot((0, 1, 0), 45.0 * k)) for k in range(8)])
    boom.add(Part("HOIST MOTOR", drive, DARK), T(HOIST_X, 0.0, hz["drum_z"]))
    cap = g.fuse(foot(-yo - 50.0, 44.0), g.cyl(120.0, 45.0, (0, -yo - 45.0, 0), (0, -1, 0)))
    boom.add(Part("HOIST BEARING CAP", cap, YELLOW), T(HOIST_X, 0.0, hz["drum_z"]))
    yp = girder_y(700.0) + G_W / 2 + 35.0
    for k, dx in enumerate((40.0, -40.0)):                 # two short hoses to the pipes along the girder
        zt, zp = hz["drum_z"] + 172.0, 130.0 - 70.0 * k
        x0 = 2150.0 - 60.0 * k
        yq = girder_y(x0) + G_W / 2 + 35.0
        D.add(boom, D.hydraulic_hose([(HOIST_X + dx, yo + 355.0, zt), (HOIST_X + dx, yo + 355.0, zt + 110.0),
                                      (HOIST_X - 380.0 - 60.0 * k, yq + 60.0, zp + 60.0), (x0 + 120.0, yq, zp), (x0, yq, zp)], 32.0))
        boom.add(Part("HYDRAULIC PIPE", g.rod((x0 - 61.0, yq + 1.5, zp), (640.0, yp, zp), 14.0), GALV))
    boom.add(Part("PIPE BRACKET", g.box(560.0, girder_y(600.0) + G_W / 2 + 1.0, -10.0, 79.0, 70.0, 210.0), GALV))
    # the head: the sheave in its bracket, lamps, a red lamp and the wind meter on top
    sc = hz["sheave_c"]
    cs = boom.add(Part("BOOM HEAD SHEAVE", g.xform(g.sheave(HOIST_SHEAVE_R, HOIST_ROPE_D / 2 + 1.0, holes=5),
                                                   Rot((1, 0, 0), 90)), YELLOW), T(*sc))
    plates = [D.across(D.hull((sc[0], sc[2]), 130.0, (sc[0], -401.0 - 170.0), 168.0), y, y + 30.0) for y in (-65.0, 35.0)]
    plates += [g.box(sc[0] - 190.0, y, -520.0, 380.0, 30.0, 119.0) for y in (-65.0, 35.0)]
    keeper = [g.cyl(9.0, 104.0, (sc[0] + dx, -52.0, -412.5), (0, 1, 0)) for dx in (-120.0, 60.0)]
    axle = [g.cyl(hz["pin_r"], 180.0, (sc[0], -90.0, sc[2]), (0, 1, 0)), g.cyl(48.0, 12.0, (sc[0], -90.0, sc[2]), (0, 1, 0)),
            g.cyl(48.0, 12.0, (sc[0], 78.0, sc[2]), (0, 1, 0))]
    boom.add(Part("HEAD SHEAVE BRACKET", g.fuse(*plates, *axle, *keeper), YELLOW))
    lamp = D.work_lamp(200.0)
    for sy in (-1.0, 1.0):                                 # under the head's nose, shining down along the wire
        D.add(boom, lamp, T(L + 300.0, sy * 300.0, -60.0) @ Rot((0, 1, 0), 90.0))
    up = Rot((0, 1, 0), CRANE_LUFF)                        # plumb while the boom is parked
    boom.add(Part("HEAD POST", g.box(-90.0, -260.0, 0.0, 180.0, 520.0, 20.0), GALV), T(L - 520.0, 0.0, 232.0))
    D.add(boom, D.beacon(150.0, (0.75, 0.05, 0.04)), T(L - 500.0, -170.0, 252.0))
    D.add(boom, X.camera(), T(L - 500.0, 150.0, 252.0))
    # the rated load on both girders
    pw, ph, s = 1500.0, 260.0, 7450.0
    slope = math.degrees(math.atan2(G_Y1 - G_Y0, L))
    for sy in (-1.0, 1.0):
        F = T(0, sy * G_Y0, 0) @ Rot((0, 0, 1), sy * slope) @ g.Frame((s, sy * (G_W / 2 - 30.0), 0.0), (-sy, 0, 0), (0, sy, 0))
        for p in D.load_plate(f"SWL {RATED:.0f} t", pw, ph, 6.0, name="CRANE LOAD"):
            boom.add(p, F)
    boom.add(Part("HOIST WIRE", g.route_solid(hz["route"], HOIST_ROPE_D / 2), ROPE_GREY))
    # the ball hook: its wedge socket where the wire ends
    u = 1400.0
    spec = H.Spec("ball", RATED, 0, HOIST_ROPE_D, 0.0, 0.0, 0.90 * u, u)
    hook = Asm("HOOK UNIT")
    for p, m in D.upright(H.ball(spec)):
        hook.add(p, T(0, 0, -601.0 - spec.axle) @ m)
    ch = boom.add(hook, T(*hz["hook_origin"]) @ up)
    # the rods' pins
    top = D.pin(CYL_PIN, 264.0)
    for sy in (-1.0, 1.0):
        D.add(boom, top, T(CYL_S, sy * CYL_Y, CYL_N) @ (np.eye(4) if sy > 0 else _about(180.0)))
    return boom, cd, cs, ch


def deck_crane() -> Asm:
    """The whole crane with its joints (Slew, Luff, Hoist drum turn, Head sheave turn, Hook lower) and ``info``."""
    from ..lifting_model import details as D
    from ..lifting_model import extras as X
    from ..lifting_model import hooks as H
    a = Asm("DECK CRANE")
    _pedestal(a, D)
    slew = Asm("CRANE SLEWING HOUSE")
    _house(slew, D, X)
    cyl = _cylinders(slew, D)
    hz = hoist()
    boom, cd, cs_, ch = _boom(D, X, H, hz)
    pin = np.array(PIN)
    cb = slew.add(boom, T(*pin) @ Rot((0, 1, 0), -CRANE_LUFF))
    cs = a.add(slew)
    a.joint("Slew", "rotate", [cs], (0, 0, 0), (0, 0, 1), None,
            {"by": "operator", "note": "slews the crane (parked: the boom forward)"}, motor=True)
    a.joint("Luff", "rotate", [[cs, cb]], pin, (0, -1, 0), list(LUFF_LIMITS),
            {"by": "operator", "note": f"luffs the boom (0 = parked at {CRANE_LUFF:.0f}° up; negative lowers it)"},
            rides_on="Slew")
    B = T(*pin) @ Rot((0, 1, 0), -CRANE_LUFF)           # boom coordinates -> the crane's
    dc = (B @ np.array([HOIST_X, 0.0, hz["drum_z"], 1.0]))[:3]
    a.joint("Hoist drum turn", "rotate", [[cs, cb, cd]], dc, (0, -1, 0), None,
            {"by": "winch", "rope_centre_radius": round(hz["rope_rc"], 3),
             "note": "the hoist drum (task 0174): positive pays out (the wire leaves the drum's underside towards the "
                     "boom head)"}, rides_on="Luff")
    shc = (B @ np.array([*hz["sheave_c"], 1.0]))[:3]
    a.joint("Head sheave turn", "rotate", [[cs, cb, cs_]], shc, (0, 1, 0), None,
            {"by": "winch", "note": "turned by the hoist wire (task 0174)"}, rides_on="Luff")
    hook = (B @ np.array([*hz["hook_origin"], 1.0]))[:3]
    a.joint(HOOK, "slide", [[cs, cb, ch]], hook, (0, 0, -1), [0.0, HOOK_DROP],
            {"by": "winch", "note": "task 0247: the hook lowered on the hoist wire (mm down; plumb while the boom "
                                    "is parked)"}, rides_on="Luff")
    b, r = luff_pins()
    a.info["hook"] = hook.tolist()
    a.info["tip_z"] = float(pin[2] + CRANE_BOOM * math.sin(math.radians(CRANE_LUFF)))
    a.info["hoist"] = {"drum_centre": dc.tolist(), "sheave_centre": shc.tolist(), "rope_d": HOIST_ROPE_D}
    a.info["cylinders"] = [{"name": "LUFFING CYLINDER " + tag, "barrel_pin": [b[0], sy * CYL_Y, b[1]],
                            "rod_pin": [r[0], sy * CYL_Y, r[1]], "stroke": cyl["stroke"]}
                           for tag, sy in (("SB", -1.0), ("PS", 1.0))]
    return a
