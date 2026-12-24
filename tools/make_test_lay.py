"""Write the cable-lay test line as a STEP assembly (task 0532b; generic, invented – no real ship, no maker's equipment).

    python tools/make_test_lay.py out.step     TEST.LAY   (tests/data/test_lay.step, a copy in fresing_render/data/)
    python tools/make_test_lay.py numbers      prints NUMBERS
    python tools/make_test_lay.py --lesson out.step   the same line without the quadrant and its pedestal (task 0535:
                                               tests/data/test_lay_lesson.step, a copy in fresing_render/data/ – the
                                               learning set "Lay vessel" lays only, so the user imports only what he uses)

A workboat's working deck set up to lay a power cable over its stern: a carousel with a loading arm, two tensioners one
behind the other, two deck rollers, a stern chute, and a quadrant beside the chute for the cable's second end (task
0532g). Study 0532's line (``tasks/0532/make_lay_line.py``: a reel, one tensioner) with the owner's notes n1–n4. The cable
(Ø 120) is NOT in the file: the user draws it with "Draw cable route" – click the carousel's coil where the cable comes
off, the loading arm's guide sheave, the four cable rollers of the tensioners, the two deck rollers and the chute, then
Enter for a free end – ONE cable item from the carousel to the sea (``blender/paths.set_up_lay_line`` does those clicks).

mm, Z up, x towards the bow, the transom at x = 0, the waterline at z = 0 (as tools/make_test_sea.py). Every part is one
solid. The cable's middle runs in the plane y = 0 from the loading arm aft.

======================================================================================================================
TEST.LAY                                                                                       (the stations, bow to stern)
======================================================================================================================
  HULL              tools/make_test_sea.py ``deck_shape`` (task 0234's workboat hull): working deck x 0..22000 at
                    z 2500, y ±5000, a bulwark 1000 high with an opening |y| < 900 in the transom
  CAROUSEL BASE     a fixed plinth r 2100, z 2500..2560 under the carousel (the lesson's line: see LESSON_ below)
  CAROUSEL.ASM      origin (18500, -1540, 2500); turns about +Z through it (paying out: anticlockwise seen from above)
    TURNTABLE       disc r 2000, z 2560..2640
    INNER CORE      tube r 960..1000, z 2640..3300
    RIM FENCE       tube r 1960..2000, z 2640..3200
    CABLE COIL      the stored cable as one revolved solid: r 1000..1960, z 2640..3120 – 4 layers of Ø 120, 8 turns a
                    layer (rope-middle radii 1060 … 1900); a notch under the guide sheave. Its top layer's middle is at
                    z 3060; the turn at r 1540 passes y = 0 at x 18500 heading aft: there the cable comes off
  SLEW POST         fixed column r 150 at (20800, 0), z 2500..4700, on a foot flange r 300
  ARM.ASM           origin (20800, 0, 2500); slews about +Z through it (the loading arm's pivot)
    LOADING ARM     a boss r 150 on the post (z 4700.5..5100), a beam aft to x 18050 (z 4800..4960) and two hanger
                    cheeks (y ±95..±125) round the guide sheave with a bore Ø 62 on its pin
    GUIDE PIN       Ø 60 along Y, y -135..135, at (18200, *, 3860)
    GUIDE SHEAVE    on the pin: rope-middle radius 800 (a round groove r 62), centre (18200, 0, 3860), axis Y: the
                    cable comes off the coil straight under it (at z 3060), bends up round its aft side (~21°) and
                    down again over the first tensioner's inlet roller to the line at z 4500
  TENSIONER.ASM     (2 x) tools/make_test_tracks.py's tensioner x 2 (two caterpillar tracks of 22 links + pads, a
                    lift carriage, two cable rollers at x ±1400 of its middle; the belt drive, the CAD cable and the tilt
                    parts left out), its base on the deck: tensioner 1 at x 12800 (cable rollers x 14200, 11400),
                    tensioner 2 at x 9000 (rollers x 10400, 7600); the cable's middle through both at z 4500. The
                    TOP CARRIAGE.ASM is drawn 100 mm up (task 0532c, ``NUMBERS["tensioner_open"]``): the pads stand
                    open, and a grip closes them on the cable's diameter
  DECK ROLLER       (2 x) r 150, 600 long along Y, at x 6000 and 4300, their tops at the cable's underside (z 4440,
                    0.2 below it), each on a DECK ROLLER STAND
  STERN CHUTE       a flat-bottomed trough bent round the axis (2000, *, 1500) along Y: the cable's middle on radius
                    3000 – its top at (2000, 4500) –, from 5° before the top to 100° past it (over the transom); walls at
                    |y| 260..300; on a CHUTE STAND
  QUADRANT.ASM      beside the chute, standing up (stowed): origin on its pivot (1200, 2000, 3700), axis Y
    QUADRANT        a quarter disc r 2300 (40 thick) from straight up to straight aft, with a gutter round its arc
                    (cable middle on r 2400, walls at |y| 110..150 from the quadrant's middle)
    QUADRANT PIN    Ø 160 along Y through the pivot, y 1800..2200
  QUADRANT PEDESTAL a block from the deck up to the pin (x 950..1450, y 1780..1820 and 2180..2220 cheeks, open at
                    the top: the pin lies in two saddles, task 0532g; a foot plate)

The same numbers are in ``NUMBERS`` for tests and the app's set-up.

The lesson's line (``--lesson``, task 0716) passes its own bend check (MBR 10 x Ø = 1.2 m): the carousel stands ~0.59 m
higher (its top layer's middle at z ~3648, its rim fence 60 mm lower), the loading arm ~1.09 m higher with a guide sheave of rope radius 1300, and
an INLET CHUTE (radius 1300, its top on the line at x 15400, on an INLET CHUTE STAND) in front of the first tensioner:
the cable bends up 20° round the sheave, runs straight and bends down 20° over the inlet chute onto the line – it
enters the tensioners straight. Its numbers: ``LESSON_NUMBERS``.
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT_DIR)

from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform  # noqa: E402
from OCP.gp import gp_Pnt, gp_Trsf  # noqa: E402

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.LAY"
DECK = 2500.0
CABLE_D = 120.0
CABLE_R = CABLE_D / 2
LINE_Z = 4500.0                         # the cable's middle through the tensioners, over the rollers and the chute's top
CLEAR = 0.2
# the carousel
CAR_C = np.array([18500.0, -1540.0, DECK])
BASE_R, BASE_TOP = 2100.0, DECK + 60.0
TABLE_R, TABLE_TOP = 2000.0, DECK + 140.0
CORE_IN, CORE_OUT, CORE_TOP = 960.0, 1000.0, DECK + 800.0
RIM_IN, RIM_OUT, RIM_TOP = 1960.0, 2000.0, DECK + 700.0
LAYERS = 4
COIL_TOP = TABLE_TOP + LAYERS * CABLE_D                     # 3120
LEAVE_R = 1540.0                                            # the turn the cable comes off (y = 0 at x 18500)
LEAVE_Z = COIL_TOP - CABLE_R                                # 3060
# the loading arm
PIVOT = np.array([20800.0, 0.0, DECK])
POST_R, POST_TOP = 150.0, 4700.0
GUIDE_C = np.array([18200.0, 0.0, LEAVE_Z + 800.0])         # (18200, 0, 3860)
GUIDE_R, GUIDE_GROOVE = 800.0, 62.0
# the tensioners
TENS_X, TENS_K = (12800.0, 9000.0), 2.0
TENS_OPEN = 50.0                        # task 0532c: the top carriage drawn this much up (before the x 2): pads 100 mm open
# rollers, chute, quadrant
ROLLER_X, ROLLER_R, ROLLER_HALF = (6000.0, 4300.0), 150.0, 300.0
CHUTE_C, CHUTE_R = np.array([2000.0, 0.0, 1500.0]), 3000.0
CHUTE_FROM, CHUTE_TO = -5.0, 100.0      # degrees from straight up, towards aft (-x)
QUAD_C, QUAD_R, QUAD_GUTTER = np.array([1200.0, 2000.0, 3700.0]), 2300.0, 2400.0
# task 0716: the lesson's line (``model(lesson=True)``) passes its own bend check (MBR 1.2 m = 10 x the Ø 120 cable):
# every wheel the cable bends round is larger than that. The cable comes off the coil under the loading arm's guide
# sheave (rope-middle radius LESSON_R), bends up round its aft side by LESSON_BEND, runs straight up to an INLET
# CHUTE (the same radius, its top at the line) in front of the first tensioner and bends down over it onto the line:
# it enters the tensioners straight (no bend over their small rollers). For that the carousel stands LESSON_LIFT
# higher on its plinth and the arm LESSON_ARM_UP higher on its post; the cable clears the rim fence by ~5 cm.
LESSON_R = 1300.0
LESSON_BEND = math.radians(20.0)
INLET_X = 15400.0                                           # the inlet chute's top (tensioner 1 ends at x 14580)
INLET_C = np.array([INLET_X, 0.0, LINE_Z - LESSON_R])       # (15400, 0, 3200)
INLET_FROM, INLET_TO = -25.0, 5.0                           # degrees from straight up, towards aft (as the stern chute)
_ARC_X, _ARC_Z = LESSON_R * math.sin(LESSON_BEND), LESSON_R * (1.0 - math.cos(LESSON_BEND))
_SPAN = (GUIDE_C[0] - _ARC_X) - (INLET_X + _ARC_X)          # flat length of the straight between the two bends
LESSON_LEAVE_Z = LINE_Z - 2.0 * _ARC_Z - _SPAN * math.tan(LESSON_BEND)     # ~3648: the coil's top layer's middle
LESSON_LIFT = LESSON_LEAVE_Z - LEAVE_Z                      # ~588
LESSON_GUIDE_C = np.array([GUIDE_C[0], 0.0, LESSON_LEAVE_Z + LESSON_R])
LESSON_GUIDE_R = LESSON_R
LESSON_ARM_UP = LESSON_GUIDE_C[2] - GUIDE_C[2]              # ~1088: the post, the arm's beam and boss that much higher
LESSON_CORE = 1200.0                    # task 0532d: the inner core's outside – the first turn's middle at R 1.26 m, over
#                                         the cable's MBR (1.2 m): the carousel's inner turns are checked too now
LESSON_RIM_DOWN = 60.0                  # the rim fence 20 mm over the coil, not 80: the larger sheave's flange clears it

NUMBERS = {
    "cable_diameter": CABLE_D, "line_z": LINE_Z, "deck_z": DECK, "transom_x": 0.0, "waterline_z": 0.0,
    "carousel_centre": CAR_C.tolist(), "carousel_axis": [0.0, 0.0, 1.0], "coil_r": [CORE_OUT, RIM_IN],
    "coil_z": [TABLE_TOP, COIL_TOP], "layers": LAYERS, "turns_per_layer": 8, "leave_r": LEAVE_R, "leave_z": LEAVE_Z,
    "leave_point": [float(CAR_C[0]), 0.0, LEAVE_Z],
    "arm_pivot": PIVOT.tolist(), "guide_centre": GUIDE_C.tolist(), "guide_r": GUIDE_R, "guide_axis": [0.0, 1.0, 0.0],
    "tensioners_x": list(TENS_X), "tensioner_rollers_x": [x + d for x in TENS_X for d in (1400.0, -1400.0)],
    "tensioner_roller_r": 100.0, "tensioner_open": TENS_OPEN * TENS_K, "deck_rollers_x": list(ROLLER_X), "roller_r": ROLLER_R,
    "chute_centre": CHUTE_C.tolist(), "chute_r": CHUTE_R, "chute_sector_deg": [CHUTE_FROM, CHUTE_TO],
    "quadrant_pivot": QUAD_C.tolist(), "quadrant_gutter_r": QUAD_GUTTER,
}
LESSON_NUMBERS = dict(NUMBERS, carousel_centre=(CAR_C + [0.0, 0.0, LESSON_LIFT]).tolist(),
                      coil_z=[TABLE_TOP + LESSON_LIFT, COIL_TOP + LESSON_LIFT], leave_z=LEAVE_Z + LESSON_LIFT,
                      leave_point=[float(CAR_C[0]), 0.0, LEAVE_Z + LESSON_LIFT], guide_centre=LESSON_GUIDE_C.tolist(),
                      guide_r=LESSON_GUIDE_R, carousel_lift=LESSON_LIFT, inlet_centre=INLET_C.tolist(),
                      inlet_r=LESSON_R, inlet_sector_deg=[INLET_FROM, INLET_TO],
                      bend_deg=math.degrees(LESSON_BEND), coil_r=[LESSON_CORE, RIM_IN])

GREY, STEEL, YELLOW, BLACK = (0.3, 0.3, 0.3), (0.55, 0.57, 0.6), (0.976, 0.659, 0.0), (0.05, 0.05, 0.05)
BLUE = (0.05, 0.25, 0.55)


def ring(r_in, r_out, z0, z1):
    return G.revolve([(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)])


# ---------------------------------------------------------------------------------------------------------------------
# the carousel and its loading arm
# ---------------------------------------------------------------------------------------------------------------------

def carousel_base(lift=0.0):
    return G.cyl(BASE_R, BASE_TOP - DECK + lift, tuple(CAR_C))


def cable_coil(lift=0.0, guide_c=GUIDE_C, guide_r=GUIDE_R, core=CORE_OUT):
    """In CAROUSEL.ASM's coordinates: 4 full layers, less a notch under the guide sheave (its rim dips below the top).
    ``lift``: the carousel stands that much higher (the lesson's line, task 0716)."""
    coil = ring(core, RIM_IN, TABLE_TOP - DECK, COIL_TOP - DECK)
    gx, gy = guide_c[0] - CAR_C[0], guide_c[1] - CAR_C[1]
    low = guide_c[2] - lift - (guide_r + 1.25 * GUIDE_GROOVE) - 20.0 - DECK
    # (1200 long: the lesson's larger sheave's flange meets the coil's top just at its ends; a longer notch takes the
    # coil from under the cable's first turn and Draw cable route reads that turn as a free bend – task 0716)
    notch = G.box(gx - 600.0, gy - 120.0, low, 1200.0, 240.0, COIL_TOP - DECK - low + 10.0)
    return G.cut(coil, notch)


def slew_post(up=0.0):
    return G.fuse(G.cyl(POST_R, POST_TOP - DECK + up, tuple(PIVOT)), G.cyl(300.0, 40.0, tuple(PIVOT)))


def loading_arm(guide_c=GUIDE_C, up=0.0):
    """In ARM.ASM's coordinates (origin on the pivot at deck height): boss, beam, hanger cheeks with the pin's bore.
    ``up``: the post, beam and boss that much higher (the lesson's line, task 0716)."""
    gx, gz = guide_c[0] - PIVOT[0], guide_c[2] - DECK
    top = POST_TOP - DECK + up
    beam = 4800.0 - DECK + up
    parts = [G.cyl(POST_R, 5100.0 - POST_TOP - 0.5, (0.0, 0.0, top + 0.5)),
             G.box(gx - 150.0, -150.0, beam, -(gx - 150.0), 300.0, 160.0)]
    for s in (1.0, -1.0):
        y0 = 95.0 if s > 0 else -125.0
        parts.append(G.box(gx - 150.0, y0, gz - 150.0, 300.0, 30.0, beam - (gz - 150.0) + 1.0))
    pin = G.rod((gx, -200.0, gz), (gx, 200.0, gz), 31.0)
    return G.cut(G.fuse(*parts), pin)


# ---------------------------------------------------------------------------------------------------------------------
# rollers, chute, quadrant (as study 0532's line)
# ---------------------------------------------------------------------------------------------------------------------

def roller():
    return G.cyl(ROLLER_R, 2 * ROLLER_HALF, (0.0, -ROLLER_HALF, 0.0), (0.0, 1.0, 0.0))


def roller_stand(zc):
    """A yoke from the deck up to the roller's axis, cheeks outside its ends."""
    parts = [G.box(-400.0, -450.0, DECK, 800.0, 900.0, 60.0)]
    for s in (1.0, -1.0):
        y0 = s * (ROLLER_HALF + 5.0)
        parts.append(G.box(-120.0, min(y0, s * (ROLLER_HALF + 85.0)), DECK + 60.0, 240.0, 80.0, zc - DECK - 60.0 + 120.0))
    return G.fuse(*parts)


def chute(c=CHUTE_C, r=CHUTE_R, frm=CHUTE_FROM, to=CHUTE_TO):
    """The trough: its floor (the cable's underside + CLEAR) and two walls, revolved about the chute's axis."""
    floor = r - CABLE_R - CLEAR
    prof = [(floor - 60.0, -300.0), (floor + 260.0, -300.0), (floor + 260.0, -260.0), (floor, -260.0),
            (floor, 260.0), (floor + 260.0, 260.0), (floor + 260.0, 300.0), (floor - 60.0, 300.0)]
    s = G.revolve(prof, c, (0.0, -1.0, 0.0), angle=to - frm)       # from +x towards +z (about -y)
    return G.xform(s, G.Rot((0.0, -1.0, 0.0), 90.0 + frm, about=c))


def chute_stand(c=CHUTE_C, r=CHUTE_R, x0=1200.0, x1=2200.0):
    floor = r - CABLE_R - CLEAR - 60.0
    top = c[2] + math.sqrt(floor ** 2 - max(abs(x0 - c[0]), abs(x1 - c[0])) ** 2) - 2.0
    return G.fuse(G.box(x0 - 200.0, -450.0, DECK, x1 - x0 + 400.0, 900.0, 60.0),
                  G.box(x0, -220.0, DECK + 60.0, x1 - x0, 440.0, top - DECK - 60.0))


def inlet_chute():
    """Task 0716 (the lesson's line): a short trough of radius LESSON_R in front of the first tensioner, its top on the
    line – the cable comes down over it onto the line."""
    return chute(INLET_C, LESSON_R, INLET_FROM, INLET_TO)


def inlet_stand():
    return chute_stand(INLET_C, LESSON_R, INLET_X - 300.0, INLET_X + 300.0)


def quadrant():
    """In QUADRANT.ASM's coordinates (origin on the pivot, y across): a quarter disc from up to aft with a gutter."""
    floor = QUAD_GUTTER - CABLE_R - CLEAR
    plate = [(100.0, -20.0), (QUAD_R, -20.0), (QUAD_R, 20.0), (100.0, 20.0)]
    gutter = [(floor - 80.0, -150.0), (floor + 120.0, -150.0), (floor + 120.0, -110.0), (floor, -110.0),
              (floor, 110.0), (floor + 120.0, 110.0), (floor + 120.0, 150.0), (floor - 80.0, 150.0)]
    hub = G.cyl(160.0, 300.0, (0.0, -150.0, 0.0), (0.0, 1.0, 0.0))
    s = G.fuse(G.revolve(plate, (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), angle=90.0),
               G.revolve(gutter, (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), angle=90.0))
    s = G.xform(s, G.Rot((0.0, -1.0, 0.0), 90.0))                     # from straight up to straight aft
    return G.cut(G.fuse(s, hub), G.rod((0.0, -400.0, 0.0), (0.0, 400.0, 0.0), 81.0))


def quadrant_pedestal():
    x0, x1 = QUAD_C[0] - 250.0, QUAD_C[0] + 250.0
    parts = [G.box(x0 - 100.0, QUAD_C[1] - 320.0, DECK, x1 - x0 + 200.0, 640.0, 60.0)]
    for y0 in (QUAD_C[1] - 220.0, QUAD_C[1] + 180.0):
        parts.append(G.box(x0, y0, DECK + 60.0, x1 - x0, 40.0, QUAD_C[2] + 250.0 - DECK - 60.0))
    pin = G.rod((QUAD_C[0], QUAD_C[1] - 300.0, QUAD_C[2]), (QUAD_C[0], QUAD_C[1] + 300.0, QUAD_C[2]), 81.0)
    # task 0532g: open at the top (a saddle) – the quadrant is lifted out of it; closed holes held its pin for good
    out = G.box(QUAD_C[0] - 81.0, QUAD_C[1] - 300.0, QUAD_C[2], 162.0, 600.0, 400.0)
    return G.cut(G.cut(G.fuse(*parts), pin), out)


# ---------------------------------------------------------------------------------------------------------------------
# the tensioner (tools/make_test_tracks.py's, scaled)
# ---------------------------------------------------------------------------------------------------------------------

def _scaled(shape, k):
    t = gp_Trsf()
    t.SetScale(gp_Pnt(0.0, 0.0, 0.0), float(k))
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def _scale_asm(node, k, memo):
    """A copy of a G.Asm tree with every shape and every child's place scaled by k about the origin."""
    if id(node) in memo:
        return memo[id(node)]
    if isinstance(node, G.Part):
        out = G.Part(node.name, _scaled(node.shape, k), node.color)
    else:
        out = G.Asm(node.name)
        for c in node.children:
            M = np.array(c.M, float)
            M[:3, 3] *= k
            out.add(_scale_asm(c.node, k, memo), M, c.instance)
    memo[id(node)] = out
    return out


def tensioner():
    import make_test_tracks as TT
    src = TT.model()
    keep = G.Asm("TENSIONER.ASM")
    drop = {"CABLE", "BELT DRIVE.ASM", "TILT FOUNDATION", "TILT PIN", "TILT CYLINDER BARREL", "TILT CYLINDER ROD"}
    for c in src.children:
        if c.node.name not in drop:
            M = np.array(c.M, float)
            if c.node.name == "TOP CARRIAGE.ASM":       # (task 0532c: drawn open – the app closes the pads on the cable)
                M[2, 3] += TENS_OPEN
            keep.add(c.node, M, c.instance)
    return _scale_asm(keep, TENS_K, {})


# ---------------------------------------------------------------------------------------------------------------------

def model(lesson: bool = False):
    """The line; ``lesson`` (task 0535): without QUADRANT.ASM and QUADRANT PEDESTAL (the lay only)."""
    import make_test_sea as TS
    root = G.Asm(ROOT)
    root.add(G.Part("HULL", TS.deck_shape(22000.0, (4000.0, 9000.0, 14000.0, 19000.0), half=5000.0), GREY))
    # the carousel and its loading arm
    lift = LESSON_LIFT if lesson else 0.0
    guide_c, guide_r = (LESSON_GUIDE_C, LESSON_GUIDE_R) if lesson else (GUIDE_C, GUIDE_R)
    up = LESSON_ARM_UP if lesson else 0.0
    root.add(G.Part("CAROUSEL BASE", carousel_base(lift), GREY))
    car = G.Asm("CAROUSEL.ASM")
    car.add(G.Part("TURNTABLE", G.cyl(TABLE_R, TABLE_TOP - BASE_TOP, (0.0, 0.0, BASE_TOP - DECK)), YELLOW))
    core = LESSON_CORE if lesson else CORE_OUT
    car.add(G.Part("INNER CORE", ring(core - (CORE_OUT - CORE_IN), core, TABLE_TOP - DECK, CORE_TOP - DECK), YELLOW))
    rim_top = RIM_TOP - (LESSON_RIM_DOWN if lesson else 0.0)
    car.add(G.Part("RIM FENCE", ring(RIM_IN, RIM_OUT, TABLE_TOP - DECK, rim_top - DECK), YELLOW))
    car.add(G.Part("CABLE COIL", cable_coil(lift, guide_c, guide_r, core), BLACK))
    root.add(car, G.T(CAR_C[0], CAR_C[1], CAR_C[2] + lift))
    root.add(G.Part("SLEW POST", slew_post(up), GREY))
    arm = G.Asm("ARM.ASM")
    arm.add(G.Part("LOADING ARM", loading_arm(guide_c, up), YELLOW))
    on_pin = G.Frame((guide_c[0] - PIVOT[0], 0.0, guide_c[2] - DECK), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))  # local z = +Y
    arm.add(G.Part("GUIDE PIN", G.cyl(30.0, 270.0, (0.0, 0.0, -135.0)), STEEL), on_pin)
    arm.add(G.Part("GUIDE SHEAVE", G.sheave(guide_r, GUIDE_GROOVE, hub_r=120.0, bore_r=31.0), STEEL), on_pin)
    root.add(arm, G.T(*PIVOT))
    # two tensioners in a row
    tens = tensioner()
    for x in TENS_X:
        root.add(tens, G.T(x, 0.0, DECK))
    # deck rollers, the chute, the quadrant
    zc = LINE_Z - CABLE_R - ROLLER_R - CLEAR
    rp = G.Part("DECK ROLLER", roller(), STEEL)
    st = G.Part("DECK ROLLER STAND", roller_stand(zc), GREY)
    for x in ROLLER_X:
        root.add(rp, G.T(x, 0.0, zc))
        root.add(st, G.T(x, 0.0, 0.0))
    root.add(G.Part("STERN CHUTE", chute(), STEEL))
    root.add(G.Part("CHUTE STAND", chute_stand(), GREY))
    if lesson:
        root.add(G.Part("INLET CHUTE", inlet_chute(), STEEL))
        root.add(G.Part("INLET CHUTE STAND", inlet_stand(), GREY))
        return root
    q = G.Asm("QUADRANT.ASM")
    q.add(G.Part("QUADRANT", quadrant(), BLUE))
    q.add(G.Part("QUADRANT PIN", G.cyl(80.0, 400.0, (0.0, -200.0, 0.0), (0.0, 1.0, 0.0)), STEEL))
    root.add(q, G.T(*QUAD_C))
    root.add(G.Part("QUADRANT PEDESTAL", quadrant_pedestal(), GREY))
    return root


def main(argv):
    if not argv or argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    import make_test_tracks as TT
    lesson = argv[0] == "--lesson"
    if lesson:
        argv = argv[1:]
    root = model(lesson=lesson)
    TT.write_step(root, argv[0])
    print(argv[0], G.count_parts(root), "parts", round(os.path.getsize(argv[0]) / 1e6, 2), "MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
