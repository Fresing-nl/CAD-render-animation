"""Write the "reached later" test model as a STEP assembly (task 0762 item 6; generic, invented – no real ship, no maker's
equipment).

    python tools/make_test_later.py out.step       TEST.LATER (tests/data/test_later.step)
    python tools/make_test_later.py numbers        prints NUMBERS

A pulley on a frame that tilts: in the CAD pose the cable runs straight from a START POST to an END POST and does not
touch the PULLEY, which sits on a TILT ARM under it; when the arm tilts up, the pulley comes into the cable and lifts it.
Before task 0762 no button gave such a pulley a wrap of 0° in the CAD pose: drawn round it, the cable bent down to it from
the start (and Build warned); without it, the cable ran through the pulley once the arm tilted.

mm, Z up, the cable's middle at z 4500 in the plane y = 0, running from the start post (x 8000) towards -x.

======================================================================================================================
TEST.LATER
======================================================================================================================
  START POST        a block x 8000..8400, |y| < 300, z 2500..4800: the route's start is clicked on its face x 8000 at
                    z 4500
  END POST          a block x -400..0, |y| < 300, z 2500..4800: the route's end is clicked on its face x 0 at z 4500
  ARM PEDESTAL      a block under the arm's pivot, x 1300..1700, |y| < 250, z 2500..3800
  TILT ARM.ASM      origin on its pivot (1500, 0, 3900), turns about Y (a joint made by the tests: + = the far end up)
    TILT ARM        a beam beside the pulley (y 100..180) from behind the pivot to past the pulley (local x -150..3060),
                    160 high on the pivot line
    ARM PIN         Ø 120 along Y through the pivot
    PULLEY PIN      Ø 60 along Y at the arm's end (local x 3000), from the arm through the pulley
    PULLEY          a grooved sheave on that pin, rope-middle radius 400 (groove r 62, Ø 120 cable), centre (4500, 0, 3900):
                    the cable's middle would lie on z 4300 over its top – 200 mm under the line. Tilted up 3.8° it
                    reaches the cable; at 10° it lifts it ~320 mm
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

ROOT = "TEST.LATER"
LINE_Z = 4500.0
DECK = 2500.0
START_X, END_X = 8000.0, 0.0
PIVOT = (1500.0, 0.0, 3900.0)
ARM = 3000.0
PULLEY_R, PULLEY_GROOVE = 400.0, 62.0
REACH_DEG = math.degrees(math.asin((LINE_Z - PULLEY_R - PIVOT[2]) / ARM))     # the tilt at which it reaches the line

NUMBERS = {"line_z": LINE_Z, "start_x": START_X, "end_x": END_X, "pivot": list(PIVOT), "arm": ARM,
           "pulley_r": PULLEY_R, "pulley_centre": [PIVOT[0] + ARM, 0.0, PIVOT[2]], "reach_deg": REACH_DEG}


def model():
    root = G.Asm(ROOT)
    root.add(G.Part("START POST", G.box(START_X, -300.0, DECK, 400.0, 600.0, LINE_Z + 300.0 - DECK), L.GREY))
    root.add(G.Part("END POST", G.box(END_X - 400.0, -300.0, DECK, 400.0, 600.0, LINE_Z + 300.0 - DECK), L.GREY))
    root.add(G.Part("ARM PEDESTAL", G.box(PIVOT[0] - 200.0, -250.0, DECK, 400.0, 500.0, PIVOT[2] - 100.0 - DECK),
                    L.GREY))
    arm = G.Asm("TILT ARM.ASM")
    arm.add(G.Part("TILT ARM", G.box(-150.0, 100.0, -80.0, ARM + 210.0, 80.0, 160.0), L.GREY))
    arm.add(G.Part("ARM PIN", G.cyl(60.0, 500.0, (0.0, -250.0, 0.0), (0.0, 1.0, 0.0)), L.STEEL))
    arm.add(G.Part("PULLEY PIN", G.cyl(30.0, 315.0, (ARM, 180.0, 0.0), (0.0, -1.0, 0.0)), L.STEEL))
    on_pin = G.Frame((ARM, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    arm.add(G.Part("PULLEY", G.sheave(PULLEY_R, PULLEY_GROOVE, hub_r=120.0, bore_r=31.0), L.STEEL), on_pin)
    root.add(arm, G.T(*PIVOT))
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
