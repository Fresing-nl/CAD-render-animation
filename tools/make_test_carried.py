"""Write the "carried cable" test model as a STEP assembly (task 0768; generic, invented – no real ship, no maker's
equipment).

    python tools/make_test_carried.py out.step     TEST.CARRIED (tests/data/test_carried.step)
    python tools/make_test_carried.py numbers      prints NUMBERS

Two things the cable lane met on the owner's own set-ups, made plain:

* A CARRIAGE on a slide way carries a cable clamped on it; from the clamp the cable lies over two DECK ROLLERs on the
  deck and runs on past them. When the carriage moves, the cable's own speed is 0 – yet it is dragged over the deck
  rollers, which must turn (before task 0768 they stood still).
* A WINCH whose drum is NOT a sub-assembly of its own: the barrel, its two flanges, the frame and the motor all sit
  directly in WINCH.ASM. Add drum must turn only the drum's parts (before: the whole winch).

mm, Z up. The cable's middle at z 3050 in the plane y = 0, the carriage at x 8000..10000; the winch in the plane
y = 3000 (its barrel along Y).

======================================================================================================================
TEST.CARRIED
======================================================================================================================
  DECK              a plate x -1000..12500, y -1500..4500, z 2300..2500
  SLIDE WAY         a rail x 6500..12500, |y| < 500, z 2500..2600: the carriage's way (a joint made by the tests, +X)
  ROLLER STAND (2x) a block under each roller, x ±250 of it, |y| < 300, z 2500..2700
  DECK ROLLER (2x)  plain rollers Ø 300 (r 150), 500 long along Y, centres (5000, 0, 2860) and (2000, 0, 2860): the
                    cable's middle (Ø 80) lies on z 3050 over their tops
  END POST          a block x -400..0, |y| < 300, z 2500..3300: the route's end can be clicked on its face x 0
  CARRIAGE.ASM      origin (9000, 0, 2600)
    CARRIAGE        a plate x 8000..10000, |y| < 600, z 2600..2800
    CLAMP           a block x 8000..8400, |y| < 150, z 2800..3300: the cable starts on its face x 8000 at z 3050
  WINCH.ASM         origin (6000, 3000, 2500), every part directly in it
    WINCH FRAME     two side plates (y ±560..±600 of the winch) under the barrel's axis, x ±450, z 2500..3400, with
                    bores for the shaft, joined by a base plate 60 thick
    WINCH MOTOR     a box beside the frame, y 600..1000 of the winch, x ±300, z 2900..3500
    WINCH BARREL    Ø 500 (r 250), 1000 long along Y, axis (6000, *, 3200)
    DRUM FLANGE (2x)  discs Ø 900, 40 thick at the barrel's ends (y ±500..±540 of the winch)
    DRUM SHAFT      Ø 120 along Y through the barrel and the frame, y ±650 of the winch
  SHEAVE POST      a block x 3850..4150, y 3060..3200, z 2500..3290: carries the lead sheave's axle
  LEAD SHEAVE       Ø 400 (r 200) between two flanges r 250, 60 wide in all (y 2970..3030), axis (4000, *, 3250) along
                    Y: the winch wire bends over its top and down
  WIRE POST         a block x 3685..3885, y 2850..3150, z 2500..2700: the winch wire ends on its top face z 2700
  WINCH WIRE        a Ø 30 wire rope drawn in CAD (not in WINCH.ASM): half a turn round the barrel's +x side (middle
                    r 265, from its bottom to its top, plane y 3000), straight -x at z 3465 to the lead sheave's top,
                    a quarter turn over it (middle r 215) and straight down at x 3785 to the WIRE POST's top
"""

from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT_DIR)

from fresing_render.demo_model import geom as G  # noqa: E402

import make_test_lay as L  # noqa: E402

ROOT = "TEST.CARRIED"
DECK = 2500.0
LINE_Z = 3050.0
CABLE_D = 80.0
ROLLER_R = 150.0
ROLLER_Z = LINE_Z - 0.5 * CABLE_D - ROLLER_R
ROLLERS_X = (5000.0, 2000.0)
CLAMP_X = 8000.0
CARRIAGE_O = (9000.0, 0.0, 2600.0)
WINCH_O = (6000.0, 3000.0, DECK)
BARREL_R, BARREL_L, AXIS_Z = 250.0, 1000.0, 3200.0
FLANGE_R = 450.0
WIRE_D = 30.0
SHEAVE_X, SHEAVE_R, SHEAVE_FLANGE = 4000.0, 200.0, 250.0
SHEAVE_Z = AXIS_Z + BARREL_R - SHEAVE_R           # the wire runs level from the barrel's top to the sheave's top
POST_TOP = 2700.0

NUMBERS = {"line_z": LINE_Z, "cable_d": CABLE_D, "roller_r": ROLLER_R, "roller_z": ROLLER_Z, "rollers_x": ROLLERS_X,
           "clamp_x": CLAMP_X, "carriage": list(CARRIAGE_O), "winch": list(WINCH_O), "barrel_r": BARREL_R,
           "barrel_l": BARREL_L, "axis_z": AXIS_Z, "flange_r": FLANGE_R, "wire_d": WIRE_D, "sheave_x": SHEAVE_X,
           "sheave_r": SHEAVE_R, "sheave_z": SHEAVE_Z, "post_top": POST_TOP}


def model():
    root = G.Asm(ROOT)
    root.add(G.Part("DECK", G.box(-1000.0, -1500.0, DECK - 200.0, 13500.0, 6000.0, 200.0), L.GREY))
    root.add(G.Part("SLIDE WAY", G.box(6500.0, -500.0, DECK, 6000.0, 1000.0, 100.0), L.STEEL))
    for x in ROLLERS_X:
        root.add(G.Part("ROLLER STAND", G.box(x - 250.0, -300.0, DECK, 500.0, 600.0, 200.0), L.GREY))
        root.add(G.Part("DECK ROLLER", G.cyl(ROLLER_R, 500.0, (x, -250.0, ROLLER_Z), (0.0, 1.0, 0.0)), L.STEEL))
    root.add(G.Part("END POST", G.box(-400.0, -300.0, DECK, 400.0, 600.0, 800.0), L.GREY))
    car = G.Asm("CARRIAGE.ASM")
    ox, oy, oz = CARRIAGE_O
    car.add(G.Part("CARRIAGE", G.box(8000.0 - ox, -600.0, 0.0, 2000.0, 1200.0, 200.0), L.YELLOW))
    car.add(G.Part("CLAMP", G.box(CLAMP_X - ox, -150.0, 200.0, 400.0, 300.0, 500.0), L.STEEL))
    root.add(car, G.T(*CARRIAGE_O))
    w = G.Asm("WINCH.ASM")
    az = AXIS_Z - DECK
    for s in (-1.0, 1.0):
        plate = G.box(-450.0, 560.0 if s > 0 else -600.0, 0.0, 900.0, 40.0, az + 200.0)
        if s < 0:
            frame = plate
        else:
            frame = G.fuse(frame, plate, G.box(-450.0, -600.0, 0.0, 900.0, 1200.0, 60.0))   # a base joins them
    frame = G.cut(frame, G.cyl(62.0, 1400.0, (0.0, -700.0, az), (0.0, 1.0, 0.0)))
    w.add(G.Part("WINCH FRAME", frame, L.BLUE))
    w.add(G.Part("WINCH MOTOR", G.box(-300.0, 600.0, 400.0, 600.0, 400.0, 600.0), L.BLUE))
    w.add(G.Part("WINCH BARREL", G.cut(G.cyl(BARREL_R, BARREL_L, (0.0, -0.5 * BARREL_L, az), (0.0, 1.0, 0.0)),
                                       G.cyl(61.0, BARREL_L + 10.0, (0.0, -0.5 * BARREL_L - 5.0, az), (0.0, 1.0, 0.0))),
                 L.STEEL))
    for y0 in (-0.5 * BARREL_L - 40.0, 0.5 * BARREL_L):
        w.add(G.Part("DRUM FLANGE", G.cut(G.cyl(FLANGE_R, 40.0, (0.0, y0, az), (0.0, 1.0, 0.0)),
                                          G.cyl(61.0, 50.0, (0.0, y0 - 5.0, az), (0.0, 1.0, 0.0))), L.STEEL))
    w.add(G.Part("DRUM SHAFT", G.cyl(60.0, 1300.0, (0.0, -650.0, az), (0.0, 1.0, 0.0)), L.STEEL))
    root.add(w, G.T(*WINCH_O))
    from fresing_render.demo_model import route as RT
    wire = RT.Route("winch wire", WIRE_D)
    centre = (WINCH_O[0], WINCH_O[1], AXIS_Z)
    rw = BARREL_R + 0.5 * WIRE_D
    arc = RT.Arc(centre, (0.0, -1.0, 0.0), (centre[0], centre[1], AXIS_Z - rw), math.pi)
    wire.add(arc)
    rs = SHEAVE_R + 0.5 * WIRE_D
    wire.add(RT.Line(arc.end, (SHEAVE_X, centre[1], SHEAVE_Z + rs)))
    over = RT.Arc((SHEAVE_X, centre[1], SHEAVE_Z), (0.0, -1.0, 0.0), (SHEAVE_X, centre[1], SHEAVE_Z + rs), 0.5 * math.pi)
    wire.add(over)
    wire.add(RT.Line(over.end, (SHEAVE_X - rs, centre[1], POST_TOP)))
    root.add(G.Part("WINCH WIRE", G.route_solid(wire, 0.5 * WIRE_D), L.STEEL))
    sy = centre[1]
    sheave = G.cyl(SHEAVE_R, 60.0, (SHEAVE_X, sy - 30.0, SHEAVE_Z), (0.0, 1.0, 0.0))
    for y0 in (sy - 30.0, sy + 20.0):
        sheave = G.fuse(sheave, G.cyl(SHEAVE_FLANGE, 10.0, (SHEAVE_X, y0, SHEAVE_Z), (0.0, 1.0, 0.0)))
    root.add(G.Part("LEAD SHEAVE", G.cut(sheave, G.cyl(40.0, 80.0, (SHEAVE_X, sy - 40.0, SHEAVE_Z), (0.0, 1.0, 0.0))),
                    L.STEEL))
    root.add(G.Part("SHEAVE POST", G.box(SHEAVE_X - 150.0, sy + 60.0, DECK, 300.0, 140.0, SHEAVE_Z + 40.0 - DECK),
                    L.GREY))
    root.add(G.Part("WIRE POST", G.box(SHEAVE_X - rs - 100.0, sy - 150.0, DECK, 200.0, 300.0, POST_TOP - DECK),
                    L.GREY))
    return root


def main(argv):
    if not argv or argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    import make_test_tracks as TT
    root = model()
    TT.write_step(root, argv[0])
    print(argv[0], G.count_parts(root), "parts", round(os.path.getsize(argv[0]) / 1e3, 1), "kB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
