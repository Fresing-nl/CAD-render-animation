"""Study 0532: an invented cable-lay line on a workboat's stern, as a STEP assembly (hardware only, no CAD cable).

    ~/venv/bin/python tasks/0532/make_lay_line.py <out.step>        writes LAY LINE (a few seconds)
    ~/venv/bin/python tasks/0532/make_lay_line.py numbers           prints NUMBERS

Everything is invented (no real ship, no maker's equipment). mm, Z up, x towards the bow, the transom at x = 0, the
waterline at z = 0 (as tools/make_test_sea.py). The cable (Ø 120) is NOT in the file: the study draws it in the app
with "Draw cable route" (start on the reel, then the tensioner's two cable rollers, the two deck rollers, the stern
chute), winds it on the reel and hangs it into the sea – one cable item, as a user would.

  HULL            tools/make_test_sea.py ``deck_shape`` (task 0234's workboat hull): working deck x 0..22000 at z 2500,
                  y ±5000, a bulwark with an opening |y| < 900 in the transom
  REEL.ASM        a cable reel, axis +Y through (17000, 0, 6060): CABLE REEL (barrel r 1500, flanges r 2400 with inner
                  faces at y ±1200, 80 thick, a shaft r 200 to y ±1750): the cable's first layer has its middle at
                  r 1560 and leaves the reel's UNDERSIDE heading aft at z 4500 (an underwound reel)
  REEL PEDESTAL   (2 x) towers on the deck under the shaft ends (y ±1450..±1750)
  TENSIONER.ASM   tools/make_test_tracks.py's tensioner x 2 (two caterpillar tracks of 22 links + pads, a lift
                  carriage, two cable rollers at x ±1400 of its middle; the belt drive, the CAD cable and the tilt
                  parts left out), its base on the deck at x 11000: the cable line through it at z 4500
  DECK ROLLER     (2 x) r 150, 600 long along Y, at x 7500 and 5000, their tops at the cable's underside (z 4440),
                  each on a DECK ROLLER STAND
  STERN CHUTE     a flat-bottomed trough bent round the axis (2000, *, 1500) along Y: the cable's middle on radius
                  3000 – its top at (2000, 4500) –, from 5° before the top to 100° past it (over the transom); walls
                  at |y| 260..300; on a CHUTE STAND
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT_DIR, "tools"))
sys.path.insert(0, ROOT_DIR)

from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform  # noqa: E402
from OCP.gp import gp_Pnt, gp_Trsf  # noqa: E402

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "LAY LINE"
DECK = 2500.0
CABLE_D = 120.0
CABLE_R = CABLE_D / 2
LINE_Z = 4500.0                         # the cable's middle through the tensioner, over the rollers and the chute's top
REEL_C = np.array([17000.0, 0.0, 6060.0])
BARREL_R, FLANGE_R, FLANGE_IN, FLANGE_T, SHAFT_R, SHAFT_Y = 1500.0, 2400.0, 1200.0, 80.0, 200.0, 1750.0
TENS_X, TENS_K = 11000.0, 2.0           # the tensioner's middle; tools/make_test_tracks.py scaled by 2
ROLLER_X, ROLLER_R, ROLLER_HALF = (7500.0, 5000.0), 150.0, 300.0
CHUTE_C, CHUTE_R = np.array([2000.0, 0.0, 1500.0]), 3000.0      # the cable's middle on the chute: radius 3000
CHUTE_FROM, CHUTE_TO = -5.0, 100.0      # degrees from straight up, towards aft (-x)
CLEAR = 0.2

NUMBERS = {
    "cable_diameter": CABLE_D, "line_z": LINE_Z, "reel_centre": REEL_C.tolist(), "reel_axis": [0.0, 1.0, 0.0],
    "reel_r1": BARREL_R + CABLE_R, "reel_flange_r": FLANGE_R, "reel_inner_faces": [-FLANGE_IN, FLANGE_IN],
    "tensioner_x": TENS_X, "tensioner_rollers_x": [TENS_X - 1400.0, TENS_X + 1400.0],
    "tensioner_grip": [TENS_X - 600.0, TENS_X + 600.0],
    "deck_rollers_x": list(ROLLER_X), "roller_r": ROLLER_R, "chute_centre": CHUTE_C.tolist(), "chute_r": CHUTE_R,
    "chute_sector_deg": [CHUTE_FROM, CHUTE_TO], "transom_x": 0.0, "waterline_z": 0.0, "deck_z": DECK,
}

GREY, STEEL, YELLOW, DARK = (0.3, 0.3, 0.3), (0.55, 0.57, 0.6), (0.976, 0.659, 0.0), (0.18, 0.2, 0.22)
BLUE = (0.05, 0.25, 0.55)


def reel():
    """Barrel, two flanges and the shaft as one solid about local z (= the reel's axis)."""
    prof = [(0.0, -SHAFT_Y), (SHAFT_R, -SHAFT_Y), (SHAFT_R, -FLANGE_IN - FLANGE_T), (FLANGE_R, -FLANGE_IN - FLANGE_T),
            (FLANGE_R, -FLANGE_IN), (BARREL_R, -FLANGE_IN), (BARREL_R, FLANGE_IN), (FLANGE_R, FLANGE_IN),
            (FLANGE_R, FLANGE_IN + FLANGE_T), (SHAFT_R, FLANGE_IN + FLANGE_T), (SHAFT_R, SHAFT_Y), (0.0, SHAFT_Y)]
    return G.revolve(prof)


def pedestal(sign):
    y0 = sign * 1450.0
    top = REEL_C[2] - SHAFT_R
    body = G.box(REEL_C[0] - 600.0, min(y0, sign * 1750.0), DECK, 1200.0, 300.0, top - DECK - 300.0)
    neck = G.box(REEL_C[0] - 300.0, min(y0, sign * 1750.0), top - 300.0, 600.0, 300.0, 300.0)
    return G.fuse(body, neck)


def roller():
    return G.cyl(ROLLER_R, 2 * ROLLER_HALF, (0.0, -ROLLER_HALF, 0.0), (0.0, 1.0, 0.0))


def roller_stand(zc):
    """A yoke from the deck up to the roller's axis, cheeks outside its ends."""
    parts = [G.box(-400.0, -450.0, DECK, 800.0, 900.0, 60.0)]
    for s in (1.0, -1.0):
        y0 = s * (ROLLER_HALF + 5.0)
        parts.append(G.box(-120.0, min(y0, s * (ROLLER_HALF + 85.0)), DECK + 60.0, 240.0, 80.0, zc - DECK - 60.0 + 120.0))
    return G.fuse(*parts)


def chute():
    """The trough: its floor (the cable's underside + CLEAR) and two walls, revolved about the chute's axis."""
    floor = CHUTE_R - CABLE_R - CLEAR
    prof = [(floor - 60.0, -300.0), (floor + 260.0, -300.0), (floor + 260.0, -260.0), (floor, -260.0),
            (floor, 260.0), (floor + 260.0, 260.0), (floor + 260.0, 300.0), (floor - 60.0, 300.0)]
    span = CHUTE_TO - CHUTE_FROM
    s = G.revolve(prof, CHUTE_C, (0.0, -1.0, 0.0), angle=span)       # from +x towards +z (about -y)
    return G.xform(s, G.Rot((0.0, -1.0, 0.0), 90.0 + CHUTE_FROM, about=CHUTE_C))


def chute_stand():
    floor = CHUTE_R - CABLE_R - CLEAR - 60.0
    x0, x1 = 1200.0, 2200.0
    top = CHUTE_C[2] + math.sqrt(floor ** 2 - max(abs(x0 - CHUTE_C[0]), abs(x1 - CHUTE_C[0])) ** 2) - 2.0
    return G.fuse(G.box(x0 - 200.0, -450.0, DECK, x1 - x0 + 400.0, 900.0, 60.0),
                  G.box(x0, -220.0, DECK + 60.0, x1 - x0, 440.0, top - DECK - 60.0))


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
            keep.add(c.node, c.M, c.instance)
    return _scale_asm(keep, TENS_K, {})


def model():
    import make_test_sea as TS
    root = G.Asm(ROOT)
    root.add(G.Part("HULL", TS.deck_shape(22000.0, (4000.0, 9000.0, 14000.0, 19000.0), half=5000.0), GREY))
    r = G.Asm("REEL.ASM")
    r.add(G.Part("CABLE REEL", reel(), BLUE), G.on_axis(REEL_C, (0.0, 1.0, 0.0)))
    root.add(r)
    for s in (1.0, -1.0):
        root.add(G.Part("REEL PEDESTAL", pedestal(s), YELLOW))
    root.add(tensioner(), G.T(TENS_X, 0.0, DECK))
    zc = LINE_Z - CABLE_R - ROLLER_R - CLEAR
    rp = G.Part("DECK ROLLER", roller(), STEEL)
    for x in ROLLER_X:
        root.add(rp, G.T(x, 0.0, zc))
    st = G.Part("DECK ROLLER STAND", roller_stand(zc), GREY)
    for x in ROLLER_X:
        root.add(st, G.T(x, 0.0, 0.0))
    root.add(G.Part("STERN CHUTE", chute(), STEEL))
    root.add(G.Part("CHUTE STAND", chute_stand(), GREY))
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
