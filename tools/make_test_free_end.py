"""Write the free-end test stations as a STEP assembly (task 0762; generic, invented – no real ship, no maker's equipment).

    python tools/make_test_free_end.py out.step      TEST.FREE END (tests/data/test_free_end.step)
    python tools/make_test_free_end.py numbers       prints NUMBERS

Draw cable route ends with Enter for a free end: the cable "goes on from here". Before task 0762 that end always hung
0.5 m straight down beside the last wheel, as if the cable turned a full quarter round it – a stern chute whose curve
stops earlier was refused ("'CHUTE' and 'CHUTE' overlap"), and after a tensioner the cable looped back. Each lane of this
model is one case: the cable starts on a START POST's aft face and runs aft (-x) over what the lane is about.

mm, Z up, the cable's middle at z 4500 (as tools/make_test_lay.py's line), lanes side by side along +Y. Every part is one
solid; the tensioners are make_test_lay.py's (make_test_tracks.py's, scaled 2 x).

======================================================================================================================
TEST.FREE END                                                       (lane y; the cable runs from x 11000 towards -x)
======================================================================================================================
  START POST        (one per lane) a block x 11000..11400, |y - lane| < 300, z 2500..4800: the route's start is
                    clicked on its aft face (x 11000) at z 4500
  CHUTE 30 / 60 / 85  (lanes 0, 4000, 8000) make_test_lay's stern chute (radius 3000 to the cable's middle, its top at
                    (2000, lane, 4500), axis along Y) from 5° before the top to 30°, 60° or 85° past it; each on a
                    CHUTE STAND
  SHEAVE            (lane 12000) a grooved sheave of rope radius 800 on a SHEAVE PIN, centre (2000, lane, 3700), axis Y
  FLAT ROLLER       (lane 16000) make_test_lay's deck roller (r 150, 600 long), its top at the cable's underside, x 2000,
                    on a FLAT ROLLER STAND
  TENSIONER.ASM     (lane 20000) make_test_lay's tensioner at x 6000 (its two cable rollers at x 7400 and 4600)
  BARE TENSIONER.ASM  (lane 24000) the same without its cable rollers (the grip alone carries the cable); a FLAT
                    ROLLER on its stand in front of it at x 9000
  SWING FRAME.ASM   (lane 28000) a CHUTE 60 on a SWING FRAME plate that turns about a pin along Y at
                    (4500, lane, 2500) (the joint is made by the tests)
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT_DIR)

from fresing_render.demo_model import geom as G  # noqa: E402

import make_test_lay as L  # noqa: E402

ROOT = "TEST.FREE END"
LINE_Z = L.LINE_Z                       # 4500
DECK = L.DECK                           # 2500
START_X = 11000.0
CHUTE_X = 2000.0
CHUTE_R = L.CHUTE_R                     # 3000
CHUTE_FROM = -5.0
LANES = {"chute30": 0.0, "chute60": 4000.0, "chute85": 8000.0, "sheave": 12000.0, "roller": 16000.0,
         "tensioner": 20000.0, "bare": 24000.0, "swing": 28000.0}
CHUTES = {"chute30": 30.0, "chute60": 60.0, "chute85": 85.0, "swing": 60.0}
SHEAVE_R, SHEAVE_GROOVE = 800.0, 62.0
TENS_X = 6000.0
SWING_PIVOT_X = 4500.0
BARE_ROLLER_X = 9000.0

NUMBERS = {"line_z": LINE_Z, "start_x": START_X, "chute_x": CHUTE_X, "chute_r": CHUTE_R, "chute_from": CHUTE_FROM,
           "lanes": LANES, "chutes": CHUTES, "sheave_r": SHEAVE_R, "sheave_centre_z": LINE_Z - SHEAVE_R,
           "roller_r": L.ROLLER_R, "tensioner_x": TENS_X, "bare_roller_x": BARE_ROLLER_X, "cable_rollers_x": [TENS_X + 1400.0, TENS_X - 1400.0],
           "swing_pivot": [SWING_PIVOT_X, LANES["swing"], DECK]}


def start_post(y):
    return G.box(START_X, y - 300.0, DECK, 400.0, 600.0, LINE_Z + 300.0 - DECK)


def bare_tensioner():
    """make_test_lay's tensioner without its two cable rollers."""
    full = L.tensioner()
    out = G.Asm("BARE TENSIONER.ASM")
    for c in full.children:
        if c.node.name != "CABLE ROLLER":
            out.add(c.node, c.M, c.instance)
    return out


def model():
    root = G.Asm(ROOT)
    post = G.Part("START POST", start_post(0.0), L.GREY)
    for y in LANES.values():
        root.add(post, G.T(0.0, y, 0.0))
    for key in ("chute30", "chute60", "chute85"):
        y = LANES[key]
        c = np.array([CHUTE_X, y, LINE_Z - CHUTE_R])
        root.add(G.Part(f"CHUTE {int(CHUTES[key])}", L.chute(c, CHUTE_R, CHUTE_FROM, CHUTES[key]), L.STEEL))
        root.add(G.Part(f"CHUTE {int(CHUTES[key])} STAND", L.chute_stand(c, CHUTE_R, 1200.0, 2200.0), L.GREY))
    # the sheave
    y = LANES["sheave"]
    on_pin = G.Frame((CHUTE_X, y, LINE_Z - SHEAVE_R), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    root.add(G.Part("SHEAVE PIN", G.cyl(30.0, 270.0, (0.0, 0.0, -135.0)), L.STEEL), on_pin)
    root.add(G.Part("SHEAVE", G.sheave(SHEAVE_R, SHEAVE_GROOVE, hub_r=120.0, bore_r=31.0), L.STEEL), on_pin)
    # the flat roller
    y = LANES["roller"]
    zc = LINE_Z - L.CABLE_R - L.ROLLER_R - L.CLEAR
    root.add(G.Part("FLAT ROLLER", L.roller(), L.STEEL), G.T(CHUTE_X, y, zc))
    root.add(G.Part("FLAT ROLLER STAND", L.roller_stand(zc), L.GREY), G.T(CHUTE_X, y, 0.0))
    # the tensioners
    root.add(L.tensioner(), G.T(TENS_X, LANES["tensioner"], DECK))
    root.add(bare_tensioner(), G.T(TENS_X, LANES["bare"], DECK))
    root.add(G.Part("FLAT ROLLER", L.roller(), L.STEEL), G.T(BARE_ROLLER_X, LANES["bare"], zc))
    root.add(G.Part("FLAT ROLLER STAND", L.roller_stand(zc), L.GREY), G.T(BARE_ROLLER_X, LANES["bare"], 0.0))
    # a chute on a frame that swings
    y = LANES["swing"]
    sw = G.Asm("SWING FRAME.ASM")
    c = np.array([CHUTE_X - SWING_PIVOT_X, 0.0, LINE_Z - CHUTE_R - DECK])
    sw.add(G.Part("SWING CHUTE", L.chute(c, CHUTE_R, CHUTE_FROM, CHUTES["swing"]), L.STEEL))
    floor = CHUTE_R - L.CABLE_R - L.CLEAR - 60.0
    top = c[2] + (floor ** 2 - 800.0 ** 2) ** 0.5 - 2.0
    sw.add(G.Part("SWING CHUTE STAND", G.box(-3300.0, -220.0, 100.0, 1000.0, 440.0, top - 100.0), L.GREY))
    sw.add(G.Part("SWING FRAME", G.box(-3600.0, -450.0, 0.0, 3800.0, 900.0, 100.0), L.GREY))
    sw.add(G.Part("SWING PIN", G.cyl(80.0, 1000.0, (0.0, -500.0, 0.0), (0.0, 1.0, 0.0)), L.STEEL))
    root.add(sw, G.T(SWING_PIVOT_X, y, DECK))
    return root


def main(argv):
    if not argv or argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    import make_test_tracks as TT
    root = model()
    TT.write_step(root, argv[0])
    print(argv[0], G.count_parts(root), "parts", round(os.path.getsize(argv[0]) / 1e6, 2), "MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
