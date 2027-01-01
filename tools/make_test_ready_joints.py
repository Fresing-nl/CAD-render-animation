"""Write the test model of the ready joints (task 0857c; generic, invented – no real machine).

    python tools/make_test_ready_joints.py a out.step   TEST.READY (tests/data/test_ready_joints.step, copy in fresing_render/data/)
    python tools/make_test_ready_joints.py numbers      prints NUMBERS (lines, sizes: the exact values the tests use)

Six small stations on one bench, left to right along x (seen from the front, -y). mm. Every part is one solid.

  BENCH.ASM     BENCH     the plate z 0..20 with the ball stud, the bearings, the bush, the table and the slotted plate
  HOOK.ASM      HOOK      hangs with its socket on the ball Ø40 at (0, 0, 400), with an arm to +x
  SHAFT A.ASM   SHAFT A   along x to the universal joint at (600, 0, 300), its fork's holes upright
  CROSS.ASM     CROSS     two pins Ø10
  SHAFT B.ASM   SHAFT B   25° to the side (towards +y)
  SPINDLE.ASM   SPINDLE   Ø20 along x at y 0, z 150, with a hand crank
  NUT.ASM       NUT       on it at x 1100..1140; it can go 120 to the right
  QUILL.ASM     QUILL     Ø30 upright at (1500, 0) in its bush, with a cross bar
  PLATE.ASM     PLATE     90 x 60 x 20 on the table (top at z 120), turned 0°
  LEVER.ASM     LEVER     a pin Ø16 in a slot of 100 between its ends' middles, 20° uphill, 20 from its lower end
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

ROOT = "TEST.READY"
GREY, STEEL, BLUE, ORANGE, GREEN, WHITE = ((0.3, 0.3, 0.3), (0.55, 0.57, 0.6), (0.075, 0.267, 0.486), (0.85, 0.36, 0.08),
                                           (0.28, 0.61, 0.16), (0.86, 0.87, 0.87))
EX, EY, EZ = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
BALL, R_BALL = (0.0, 0.0, 400.0), 20.0
JOINT, BEND = (600.0, 0.0, 300.0), 25.0
SECOND = (math.cos(math.radians(BEND)), math.sin(math.radians(BEND)), 0.0)
PIN2 = (SECOND[1], -SECOND[0], 0.0)                         # the cross's other pin: square to the upright one and shaft B
SPINDLE, R_SPINDLE, NUT_X = (1100.0, 0.0, 150.0), 10.0, 1100.0
QUILL, R_QUILL = (1500.0, 0.0, 300.0), 15.0
TABLE, TOP = (1900.0, 0.0), 120.0
SLOPE, R_PIN = 20.0, 8.0
ALONG = (math.cos(math.radians(SLOPE)), 0.0, math.sin(math.radians(SLOPE)))
LOW_END = (2360.0, 0.0, 180.0)                              # the middle of the slot's lower round end
SLOT_LENGTH, PIN_AT = 100.0, 20.0
GAP = 0.1
NUMBERS = {"root": ROOT, "ball": BALL, "r_ball": R_BALL, "joint": JOINT, "bend": BEND, "first": EX, "second": SECOND,
           "pin": EZ, "pin2": PIN2, "spindle": SPINDLE, "r_spindle": R_SPINDLE, "quill": QUILL, "r_quill": R_QUILL,
           "table": (*TABLE, TOP), "along": ALONG, "pin_at": tuple(LOW_END[k] + ALONG[k] * PIN_AT for k in range(3)),
           "slot": (-PIN_AT, SLOT_LENGTH - PIN_AT), "r_pin": R_PIN}


def at(p, d, s):
    return tuple(float(p[k] + d[k] * s) for k in range(3))


def hook():
    x, y, z = BALL
    body = G.fuse(G.cyl(32.0, 32.0, (x, y, z - 28.0)), G.cyl(8.0, 180.0, (x, y, z - 200.0)), G.cyl(35.0, 40.0, (x, y, z - 240.0)),
                  G.cyl(6.0, 90.0, (x, y, z - 220.0), EX))
    return G.cut(body, G.sphere(R_BALL + GAP, BALL))


def _fork(axis, pin, to: float, sign: float):
    """A shaft along ``axis`` that ends in a fork round the joint's middle, its two holes along ``pin``. ``sign``: which way
    along the axis the shaft lies."""
    c = np.asarray(JOINT)
    a, p = np.asarray(axis) * sign, np.asarray(pin)
    ears = []
    for s in (1.0, -1.0):
        q = c + p * s * 18.0
        ears += [G.beam(q + p * s * 4.0, q + p * s * 4.0 + a * 50.0, 20.0, 8.0, up=pin), G.cyl(10.0, 8.0, q, p * s)]
    s = G.fuse(G.cyl(28.0, 10.0, c + a * 42.0, a), G.cyl(10.0, to - 50.0, c + a * 50.0, a), *ears)
    return G.cut(s, G.cyl(5.0 + GAP, 80.0, c - p * 40.0, p))


def shaft_a():
    c = JOINT
    return G.fuse(_fork(EX, EZ, 170.0, -1.0), G.cyl(24.0, 8.0, (c[0] - 170.0, 0.0, c[2]), EX),
                  G.box(c[0] - 170.0, -5.0, c[2], 8.0, 10.0, 50.0))


def shaft_b():
    end = np.asarray(JOINT) + np.asarray(SECOND) * 170.0
    return G.fuse(_fork(SECOND, PIN2, 170.0, 1.0), G.cyl(24.0, 8.0, end - np.asarray(SECOND) * 8.0, SECOND),
                  G.beam(end - np.asarray(SECOND) * 4.0, end - np.asarray(SECOND) * 4.0 + (0.0, 0.0, 50.0), 10.0, 8.0, up=SECOND))


def cross():
    c = np.asarray(JOINT)
    return G.fuse(G.sphere(9.0, JOINT), *[G.cyl(5.0, 60.0, c - np.asarray(p) * 30.0, p) for p in (EZ, PIN2)])


def spindle():
    x, y, z = SPINDLE
    return G.fuse(G.cyl(R_SPINDLE, 330.0, (980.0, y, z), EX), G.cyl(16.0, 8.0, (1021.0, y, z), EX), G.cyl(16.0, 8.0, (1051.0, y, z), EX),
                  G.box(980.0, y - 6.0, z, 10.0, 12.0, 55.0), G.cyl(5.0, 35.0, (985.0, y, z + 48.0), (-1.0, 0.0, 0.0)))


def nut():
    _x, y, z = SPINDLE
    return G.cut(G.box(NUT_X, y - 25.0, z - 25.0, 40.0, 50.0, 50.0), G.cyl(R_SPINDLE + GAP, 60.0, (NUT_X - 10.0, y, z), EX))


def quill():
    x, y, z = QUILL
    return G.fuse(G.cyl(R_QUILL, 200.0, (x, y, z - 60.0)), G.cyl(6.0, 90.0, (x - 45.0, y, z + 130.0), EX),
                  G.cone(6.0, R_QUILL, 25.0, (x, y, z - 85.0)))


def plate():
    x, y = TABLE
    return G.fuse(G.box(x - 45.0, y - 30.0, TOP + GAP, 90.0, 60.0, 20.0), G.cyl(8.0, 25.0, (x + 25.0, y, TOP + 10.0)))


def lever():
    p = NUMBERS["pin_at"]
    return G.fuse(G.cyl(R_PIN, 45.0, (p[0], -20.0, p[2]), EY), G.cyl(14.0, 10.0, (p[0], -20.0, p[2]), EY),
                  G.box(p[0] - 8.0, -20.0, p[2], 16.0, 10.0, 90.0))


def bench():
    bx, by, bz = BALL
    c, d2 = np.asarray(JOINT), np.asarray(SECOND)
    x, y, z = SPINDLE
    qx, qy, qz = QUILL
    low = np.asarray(LOW_END)
    high = low + np.asarray(ALONG) * SLOT_LENGTH
    b2 = c + d2 * 120.0
    s = G.fuse(G.box(-200.0, -200.0, 0.0, 2800.0, 500.0, 20.0),
               G.box(-20.0, 260.0, 10.0, 40.0, 30.0, 460.0), G.box(-20.0, -20.0, 450.0, 40.0, 300.0, 20.0),
               G.cyl(8.0, 55.0, (bx, by, bz)), G.sphere(R_BALL, BALL),
               G.box(c[0] - 140.0, -20.0, 10.0, 20.0, 40.0, 320.0),
               G.beam(b2 + (0.0, 0.0, -290.0), b2 + (0.0, 0.0, 30.0), 40.0, 20.0, up=SECOND),
               G.box(1031.0, -25.0, 10.0, 18.0, 50.0, 165.0), G.box(1280.0, -25.0, 10.0, 18.0, 50.0, 165.0),
               G.box(qx - 40.0, 80.0, 10.0, 80.0, 30.0, 320.0), G.box(qx - 40.0, -30.0, qz - 20.0, 80.0, 130.0, 50.0),
               G.box(TABLE[0] - 160.0, -150.0, 10.0, 320.0, 300.0, TOP - 10.0),
               G.box(low[0] - 60.0, 0.0, 10.0, 220.0, 12.0, 270.0))
    cuts = [G.cyl(10.0 + GAP, 40.0, c - (150.0, 0.0, 0.0), EX), G.cyl(10.0 + GAP, 40.0, b2 - d2 * 20.0, d2),
            G.cyl(10.0 + GAP, 40.0, (1020.0, 0.0, z), EX), G.cyl(10.0 + GAP, 40.0, (1270.0, 0.0, z), EX),
            G.cyl(R_QUILL + GAP, 80.0, (qx, qy, qz - 30.0)),
            *[G.cyl(R_PIN + GAP, 40.0, (p[0], -10.0, p[2]), EY) for p in (low, high)],
            G.beam(low + (0.0, 6.0, 0.0), high + (0.0, 6.0, 0.0), 2.0 * (R_PIN + GAP), 40.0, up=EY)]
    return G.cut(s, *cuts)


def model() -> G.Asm:
    root = G.Asm(ROOT)
    for name, shape, colour in (("BENCH", bench(), GREY), ("HOOK", hook(), ORANGE), ("SHAFT A", shaft_a(), ORANGE),
                                ("CROSS", cross(), WHITE), ("SHAFT B", shaft_b(), BLUE), ("SPINDLE", spindle(), STEEL),
                                ("NUT", nut(), ORANGE), ("QUILL", quill(), GREEN), ("PLATE", plate(), BLUE),
                                ("LEVER", lever(), ORANGE)):
        if G.solids(shape) != 1:
            raise RuntimeError(f"{name}: {G.solids(shape)} solids")
        asm = G.Asm(name + ".ASM")
        asm.add(G.Part(name, shape, colour))
        root.add(asm)
    return root


def main(argv) -> int:
    if argv[:1] == ["numbers"]:
        print(json.dumps(NUMBERS, indent=1))
        return 0
    if len(argv) != 2 or argv[0] != "a":
        print(__doc__)
        return 2
    G.write_step(model(), argv[1])
    print(argv[1], os.path.getsize(argv[1]) // 1024, "KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
