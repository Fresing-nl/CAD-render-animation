"""Write the test model of the live ground as a STEP assembly (task 0861b; generic, invented – no maker's equipment).

    python tools/make_test_soil.py out.step                                         TEST.EARTHWORK (test_soil.step)

Two plain machines beside each other, standing on z = 0. mm, Z up, forward = +X.

  TRENCHER.ASM    a sled that is pulled: SLED FRAME, SKID L, SKID R (they press), SHARE (the V that cuts, drawn lifted,
                  its point ``UP`` over 0.8 m deep), CABLE GUIDE behind it, TOW EYE. It slides along X; share and guide go
                  down along Z
  EXCAVATOR.ASM   TRACK L, TRACK R, UNDERCARRIAGE, SLEW RING, HOUSE, CAB, COUNTERWEIGHT, BOOM, ARM, BUCKET, BOOM PIN,
                  ARM PIN, BUCKET PIN. Boom, arm and bucket turn about the pins (axes along Y, ``PINS``); the bucket hangs
                  over the ground as drawn

The numbers the app's set-up needs (``PINS`` …) are written in ``blender/soil_example.py`` too; a test compares them.
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.demo_model import geom as G  # noqa: E402

YELLOW, DARK, STEEL, GLASS = (0.80, 0.42, 0.04), (0.06, 0.065, 0.07), (0.55, 0.56, 0.58), (0.10, 0.16, 0.20)
EY = 6500.0                                             # the excavator's middle beside the trencher's
UP = 900.0                                              # the share and the guide are drawn this much lifted
PINS = {"BOOM": (500.0, 1150.0), "ARM": (2700.0, 2500.0), "BUCKET": (3300.0, 1050.0)}      # x, z


def side(points, y0: float, y1: float):
    """An outline seen from the side (x, z), from y0 to y1."""
    return G.polygon_prism(points, y1 - y0, G.Frame((0.0, y1, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))


def trencher() -> G.Asm:
    a = G.Asm("TRENCHER.ASM")
    runner = [(-1500, 0), (1250, 0), (1700, 330), (1640, 380), (1200, 40), (-1500, 40)]
    for s, n in ((1, "L"), (-1, "R")):
        y = s * 1150.0
        post = [side([(x - 60, 40), (x + 60, 40), (x + 60, 420), (x - 60, 420)], y - 50, y + 50) for x in (-1100, 900)]
        a.add(G.Part(f"SKID {n}", G.fuse(side(runner, y - 200, y + 200), *post), DARK))
    beams = [G.box(-1300.0, s * 1150.0 - 75, 420.0, 2500.0, 150.0, 150.0) for s in (1, -1)]
    beams += [G.box(1050.0, -1225.0, 420.0, 150.0, 2450.0, 150.0), G.box(-1300.0, -1225.0, 420.0, 150.0, 1050.0, 150.0),
              G.box(-1300.0, 175.0, 420.0, 150.0, 1050.0, 150.0)]                 # (open in the middle: the guide goes through)
    beams += [G.box(-560.0, -1225.0, 420.0, 120.0, 2450.0, 150.0), G.box(-560.0, -480.0, 420.0, 1700.0, 60.0, 150.0),
              G.box(-560.0, 420.0, 420.0, 1700.0, 60.0, 150.0)]
    a.add(G.Part("SLED FRAME", G.fuse(*beams), YELLOW))
    v = G.polygon_prism([(420.0, 0.0), (-420.0, 340.0), (-420.0, -340.0)], 1900.0, G.T(0.0, 0.0, -800.0))
    rake = side([(420.0, -800.0), (1200.0, -800.0), (1200.0, 1200.0), (-60.0, 1200.0)], -400.0, 400.0)
    a.add(G.Part("SHARE", G.cut(v, rake), STEEL), G.T(0.0, 0.0, UP))
    route = [(-900.0, 1250.0), (-1000.0, 800.0), (-1080.0, 300.0), (-1250.0, -200.0), (-1600.0, -600.0), (-2000.0, -720.0)]
    pipe = [G.rod((x0, 0.0, z0), (x1, 0.0, z1), 90.0) for (x0, z0), (x1, z1) in zip(route, route[1:])]
    pipe += [G.sphere(90.0, (x, 0.0, z)) for x, z in route[1:-1]]
    arm = [G.box(-1050.0, s * 80.0 - 20, 640.0, 630.0, 40.0, 110.0) for s in (1, -1)]
    a.add(G.Part("CABLE GUIDE", G.fuse(*pipe, *arm), DARK), G.T(0.0, 0.0, UP))
    a.add(G.Part("TOW EYE", G.cut(G.box(1200.0, -30.0, 400.0, 330.0, 60.0, 190.0), G.cyl(50.0, 200.0, (1430.0, 100.0, 495.0),
                                                                                       (0.0, -1.0, 0.0))), STEEL))
    return a


def excavator() -> G.Asm:
    a = G.Asm("EXCAVATOR.ASM")
    r = 310.0
    for s, n in ((1, "L"), (-1, "R")):
        y = s * 850.0
        round_ = [G.cyl(r, 400.0, (x, y - 200.0, r), (0.0, 1.0, 0.0)) for x in (-950.0, 950.0)]
        a.add(G.Part(f"TRACK {n}", G.fuse(G.box(-950.0, y - 200.0, 0.0, 1900.0, 400.0, 2 * r), *round_), DARK))
    a.add(G.Part("UNDERCARRIAGE", G.box(-650.0, -650.0, 230.0, 1300.0, 1300.0, 330.0), STEEL))
    a.add(G.Part("SLEW RING", G.cyl(480.0, 130.0, (0.0, 0.0, 560.0)), STEEL))
    a.add(G.Part("HOUSE", G.cut(G.box(-1150.0, -900.0, 690.0, 1900.0, 1800.0, 820.0), G.box(200.0, -260.0, 900.0, 900.0, 520.0, 900.0)),
                 YELLOW))
    a.add(G.Part("CAB", G.box(-350.0, 290.0, 1510.0, 1050.0, 600.0, 950.0), GLASS))
    a.add(G.Part("COUNTERWEIGHT", G.box(-1500.0, -900.0, 690.0, 350.0, 1800.0, 700.0), DARK))
    (bx, bz), (ax, az), (cx, cz) = PINS["BOOM"], PINS["ARM"], PINS["BUCKET"]

    def bar(x0, z0, x1, z1, w0, w1, y):
        d = math.hypot(x1 - x0, z1 - z0)
        nx, nz = -(z1 - z0) / d, (x1 - x0) / d
        ends = [G.cyl(w, 2 * y, (x, -y, z), (0.0, 1.0, 0.0)) for x, z, w in ((x0, z0, w0), (x1, z1, w1))]
        return G.fuse(side([(x0 - nx * w0, z0 - nz * w0), (x1 - nx * w1, z1 - nz * w1), (x1 + nx * w1, z1 + nz * w1),
                            (x0 + nx * w0, z0 + nz * w0)], -y, y), *ends)

    def bored(shape, *pins):
        return G.cut(shape, *(G.cyl(40.5, 1200.0, (x, -600.0, z), (0.0, 1.0, 0.0)) for x, z in pins))
    a.add(G.Part("BOOM", bored(bar(bx, bz, ax, az, 190.0, 120.0, 150.0), (bx, bz), (ax, az)), YELLOW))
    fork = [G.fuse(bar(ax, az, ax + 0.25 * (cx - ax), az + 0.25 * (cz - az), 130.0, 120.0, 200.0))]
    slot = G.box(ax - 260.0, -155.0, az - 235.0, 460.0, 310.0, 500.0)
    low = bar(ax + 0.2 * (cx - ax), az + 0.2 * (cz - az), cx, cz, 120.0, 80.0, 100.0)
    a.add(G.Part("ARM", bored(G.fuse(G.cut(fork[0], slot), low), (ax, az), (cx, cz)), YELLOW))
    # the bucket: a shell round (cx + 30, cz - 380), open towards the machine, its teeth at the lower lip
    ox, oz, ro, ri = cx + 30.0, cz - 380.0, 400.0, 370.0
    ang = [math.radians(a_) for a_ in range(100, -121, -10)]
    outer, inner = ([(ox + q * math.cos(t), oz + q * math.sin(t)) for t in ang] for q in (ro, ri))
    parts = [side(outer + inner[::-1], -330.0, 330.0)]
    parts += [side(outer, y, y + 25.0) for y in (-330.0, 305.0)]
    lx, lz = outer[-1]
    for k in range(4):
        y = -330.0 + 25.0 + k * (560.0 / 3.0)
        parts.append(side([(lx + 60.0, lz + 45.0), (lx + 40.0, lz - 5.0), (lx - 190.0, lz + 75.0), (lx - 30.0, lz + 80.0)], y, y + 50.0))
    ears = [side([(cx - 90, cz - 60), (cx - 60, cz + 75), (cx + 60, cz + 75), (cx + 130, cz - 40), (cx + 130, cz + 5 - 90),
                  (cx - 60, cz + 5 - 90)], y, y + 30.0) for y in (-135.0, 105.0)]
    room = G.cyl(95.0, 208.0, (cx, -104.0, cz), (0.0, 1.0, 0.0))                    # the arm's end turns in it
    a.add(G.Part("BUCKET", bored(G.fuse(G.cut(G.fuse(*parts), room), *ears), (cx, cz)), STEEL))
    for n, (x, z), y in (("BOOM PIN", (bx, bz), 250.0), ("ARM PIN", (ax, az), 210.0), ("BUCKET PIN", (cx, cz), 145.0)):
        a.add(G.Part(n, G.cyl(40.0, 2 * y, (x, -y, z), (0.0, 1.0, 0.0)), STEEL))
    return a


def model() -> G.Asm:
    root = G.Asm("TEST.EARTHWORK")
    root.add(trencher())
    root.add(excavator(), G.T(0.0, EY, 0.0))
    return root


def write(path: str) -> None:
    G.write_step(model(), path)


if __name__ == "__main__":
    write(sys.argv[1])
