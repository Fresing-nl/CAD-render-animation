"""Write the test model of made tracks and digging chains as a STEP assembly (task 0868b; generic, invented – no real
machine).

    python tools/make_test_chains.py a out.step      TEST.CHAINS (tests/data/test_chains.step, copy in
                                                     fresing_render/data/)
    python tools/make_test_chains.py numbers         prints NUMBERS (the wheels, the boom)

A simple concept model: a deck on two plain blocks that stand for its tracks, a boom of plates with a disc at the head and
one at the nose, whose tip slides out, a fixed arm with two discs at the back, and beside it a track frame with two discs.
No link, shoe, tooth or roller anywhere: the app makes those.

mm, Z up, x = the way it drives. Every part is one solid.

  MACHINE.ASM    DECK          a deck 4600 x 1300 at z 900..1100 with axle stubs to the blocks and cheeks for both arms
                 TRACK BLOCK L, TRACK BLOCK R    plain blocks 4000 x 450 x 800 standing on z 0
  BOOM.ASM       BOOM PLATES   two plates; it tilts about the head's axis (along Y at HEAD)
                 HEAD WHEEL    a disc Ø700 x 200 with a shaft Ø100
                 TIP.ASM       TIP           slides out between the plates along +x
                               NOSE WHEEL    a disc Ø500 x 200
  ARM.ASM        ARM PLATES, ARM HEAD WHEEL (Ø500 x 140), ARM NOSE WHEEL (Ø400 x 140): sloping down to the back
  SPARE.ASM      SPARE FRAME, SPARE DRIVE (Ø640 x 160), SPARE IDLER (Ø520 x 160): a track with wheels, beside the machine
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.CHAINS"
GREY, STEEL, BLUE, ORANGE = (0.3, 0.3, 0.3), (0.55, 0.57, 0.6), (0.075, 0.267, 0.486), (0.85, 0.36, 0.08)
HEAD, NOSE = (2900.0, 0.0, 1500.0), (7400.0, 0.0, 1500.0)
SLOPE = math.radians(28.0)
ARM_HEAD = (-2900.0, 0.0, 1300.0)
ARM_NOSE = (-2900.0 - 2600.0 * math.cos(SLOPE), 0.0, 1300.0 - 2600.0 * math.sin(SLOPE))
SPARE = ((-1300.0, 2600.0, 460.0), (1300.0, 2600.0, 400.0))
NUMBERS = {"root": ROOT, "head": HEAD, "nose": NOSE, "head_r": 350.0, "nose_r": 250.0, "arm_head": ARM_HEAD,
           "arm_nose": ARM_NOSE, "arm_head_r": 250.0, "arm_nose_r": 200.0, "spare": SPARE, "spare_r": (320.0, 260.0),
           "block": (4000.0, 450.0, 800.0), "block_y": 1000.0}
Y = (0.0, 1.0, 0.0)


def wheel(name, p, r, width, shaft, reach) -> G.Part:
    """A disc about a line along Y with its shaft."""
    x, y, z = p
    return G.Part(name, G.fuse(G.cyl(r, width, (x, y - 0.5 * width, z), Y), G.cyl(shaft, 2.0 * reach, (x, y - reach, z), Y)),
                  STEEL)


def plates(a, b, y0, y1, high, holes, over=0.0, tie=None):
    """Two plates from ``a`` to ``b`` (points in the plane y = a[1]) at y0..y1 on both sides, a hole round each of
    ``holes`` (point, radius), joined by the bar ``tie`` (a point, its radius)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    a, b = a - d * over, b + d * over
    mid = 0.5 * (y0 + y1)
    s = [G.beam(a + (0.0, k * mid, 0.0), b + (0.0, k * mid, 0.0), y1 - y0, high) for k in (-1.0, 1.0)]
    if tie is not None:
        p, r = tie
        s.append(G.cyl(r, 2.0 * y1 - 10.0, (p[0], p[1] - y1 + 5.0, p[2]), Y))
    s = G.fuse(*s)
    return G.cut(s, *[G.cyl(r, 2.0 * y1 + 20.0, (p[0], p[1] - y1 - 10.0, p[2]), Y) for p, r in holes]) if holes else s


def model() -> G.Asm:
    root = G.Asm(ROOT)
    m = G.Asm("MACHINE.ASM")
    hx, _hy, hz = HEAD
    ax, _ay, az = ARM_HEAD
    deck = [G.box(-2300.0, -650.0, 900.0, 4600.0, 1300.0, 200.0)]
    deck += [G.box(x - 150.0, s * 775.0 - (155.0 if s > 0 else 0.0), 500.0, 300.0, 155.0, 420.0) for x in (-1000.0, 1000.0)
             for s in (-1.0, 1.0)]
    deck += [G.box(x - 150.0, -775.0, 850.0, 300.0, 1550.0, 60.0) for x in (-1000.0, 1000.0)]
    for x0, x1, zz in ((1900.0, hx + 120.0, hz), (ax - 120.0, -1900.0, az)):
        for s in (-1.0, 1.0):
            deck.append(G.box(x0, 215.0 if s > 0 else -255.0, 1050.0, x1 - x0, 40.0, zz + 120.0 - 1050.0))
    deck = G.cut(G.fuse(*deck), *[G.cyl(51.0, 600.0, (x, -300.0, z), Y) for x, z in ((hx, hz), (ax, az))])
    m.add(G.Part("DECK", deck, ORANGE))
    L, W, H = NUMBERS["block"]
    for side, s in (("L", 1.0), ("R", -1.0)):
        m.add(G.Part(f"TRACK BLOCK {side}", G.box(-0.5 * L, s * 1000.0 - 0.5 * W, 0.0, L, W, H), GREY))
    root.add(m)
    nx, _ny, nz = NOSE
    boom = G.Asm("BOOM.ASM")
    boom.add(G.Part("BOOM PLATES", plates(HEAD, (6000.0, 0.0, hz), 112.0, 150.0, 180.0, [(HEAD, 51.0)], 90.0,
                                          ((3500.0, 0.0, hz), 60.0)), BLUE))
    boom.add(wheel("HEAD WHEEL", HEAD, 350.0, 200.0, 50.0, 260.0))
    tip = G.Asm("TIP.ASM")
    s = G.fuse(G.box(4300.0, -90.0, nz - 80.0, 2750.0, 180.0, 160.0),
               G.box(6900.0, -150.0, nz - 80.0, 150.0, 300.0, 160.0),
               *[G.box(6900.0, 112.0 if k > 0 else -150.0, nz - 80.0, 580.0, 38.0, 160.0) for k in (-1, 1)])
    tip.add(G.Part("TIP", G.cut(s, G.cyl(41.0, 340.0, (nx, -170.0, nz), Y)), GREY))
    tip.add(wheel("NOSE WHEEL", NOSE, 250.0, 200.0, 40.0, 155.0))
    boom.add(tip)
    root.add(boom)
    arm = G.Asm("ARM.ASM")
    half = 0.5 * (np.asarray(ARM_HEAD) + np.asarray(ARM_NOSE))
    arm.add(G.Part("ARM PLATES", plates(ARM_HEAD, ARM_NOSE, 80.0, 110.0, 130.0, [(ARM_HEAD, 51.0), (ARM_NOSE, 36.0)], 60.0,
                                        (tuple(half), 45.0)), BLUE))
    arm.add(wheel("ARM HEAD WHEEL", ARM_HEAD, 250.0, 140.0, 50.0, 260.0))
    arm.add(wheel("ARM NOSE WHEEL", ARM_NOSE, 200.0, 140.0, 35.0, 115.0))
    root.add(arm)
    spare = G.Asm("SPARE.ASM")
    a, b = SPARE
    mid = tuple(0.5 * (np.asarray(a) + np.asarray(b)))
    spare.add(G.Part("SPARE FRAME", plates(a, b, 95.0, 130.0, 160.0, [(a, 41.0), (b, 36.0)], 70.0, (mid, 50.0)), ORANGE))
    spare.add(wheel("SPARE DRIVE", a, 320.0, 160.0, 40.0, 135.0))
    spare.add(wheel("SPARE IDLER", b, 260.0, 160.0, 35.0, 135.0))
    root.add(spare)
    return root


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    G.write_step(model(), argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
