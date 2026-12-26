"""Write the test model of ball ends as a STEP assembly (task 0857a; generic, invented – no real machine).

    python tools/make_test_ball_ends.py a out.step   TEST.BALL ENDS (tests/data/test_ball_ends_a.step, copy in
                                                     fresing_render/data/)
    python tools/make_test_ball_ends.py b out.step   the next revision (tests/data/test_ball_ends_b.step): the platform's
                                                     sockets 30 mm further out and the cylinders' rods drawn to them
    python tools/make_test_ball_ends.py numbers      prints NUMBERS (the ends, the joints' lines)

A platform that tilts two ways on a cross, held by three cylinders with a ball at both ends (one telescopic), and a
steering linkage with two rods of one part: a drag link from an arm that swings up and down to one that swings sideways,
and a tie rod between the two steering knuckles.

mm, Z up. Every part is one solid.

  BASE.ASM       BASE          a plate x -1000..2900, y -1000..1000, z 0..60, with three cups for balls Ø90 at radius 800
                               (30°, 150°, 270°; z 150) and the post Ø200 with two cheeks that hold the cross along X
                 STAND         holds the pitman arm's shaft (along Y at x 1500, z 700)
                 KINGPIN.L, .R the knuckles' pins (vertical at x 2400, y -300 and y 700)
  CROSS.ASM      CROSS         two shafts Ø40 crossing at (0, 0, 1200): it turns about X in the post
  PLATFORM.ASM   PLATFORM      a disc Ø1400 at z 1300..1350 with two cheeks on the cross's Y shaft and three cups under it
                               (radius 560, z 1230; revision B: radius 590)
  CYL.1 … CYL.3  .BARREL .ROD  a cylinder from cup to cup, a ball Ø90 at both ends; CYL.3 has a .STAGE between them
  PITMAN.ASM     PITMAN        an arm 280 long hanging from the stand's shaft, a half cup for a ball Ø44 at its end
  DRAG LINK.ASM  DRAG LINK     a rod Ø24 with a ball Ø44 at both ends, pitman -> left knuckle; LOCK NUT on it
  KNUCKLE.L.ASM, KNUCKLE.R.ASM on the kingpins: a stub axle, a steering arm (L) and a tie arm (L and R)
  TIE ROD.ASM    TIE ROD       a rod Ø24 with a ball Ø44 at both ends, between the tie arms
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

ROOT = "TEST.BALL ENDS"
GREY, DARK, STEEL, BLUE, ORANGE, GREEN, WHITE = ((0.3, 0.3, 0.3), (0.13, 0.13, 0.14), (0.55, 0.57, 0.6),
                                                 (0.075, 0.267, 0.486), (0.85, 0.36, 0.08), (0.28, 0.61, 0.16),
                                                 (0.86, 0.87, 0.87))
CROSS = (0.0, 0.0, 1200.0)
BALL, SMALL = 45.0, 22.0                                   # the balls' radii
LOW, HIGH = (800.0, 150.0), (560.0, 1230.0)                # the cups' radius from the post and height
HIGH_B = (590.0, 1230.0)
AT = (30.0, 150.0, 270.0)
PITMAN_AXIS, PITMAN_BALL = (1500.0, -550.0, 700.0), (1500.0, -550.0, 420.0)
KING_L, KING_R = (2400.0, -300.0, 0.0), (2400.0, 700.0, 0.0)
DRAG_BALL = (2400.0, -550.0, 420.0)                        # on the left knuckle's steering arm
TIE_L, TIE_R = (2640.0, -250.0, 320.0), (2640.0, 650.0, 320.0)


def _ring(rz, deg) -> np.ndarray:
    a = math.radians(deg)
    return np.array((rz[0] * math.cos(a), rz[0] * math.sin(a), rz[1]))


def numbers(rev: str = "a") -> dict:
    high = HIGH_B if rev == "b" else HIGH
    return {"root": ROOT, "cross": CROSS, "low": [tuple(map(float, _ring(LOW, d))) for d in AT],
            "high": [tuple(map(float, _ring(high, d))) for d in AT], "pitman_axis": PITMAN_AXIS,
            "pitman_ball": PITMAN_BALL, "king_l": KING_L, "king_r": KING_R, "drag_ball": DRAG_BALL, "tie_l": TIE_L,
            "tie_r": TIE_R, "ball": BALL, "small": SMALL}


NUMBERS = numbers()


def _ball(r, p, d):
    """A ball at ``p`` whose pole points along ``d``: a cut round the pole never crosses the ball's seam (some
    such balls come out of OpenCascade's mesher whole, not cut)."""
    return G.xform(G.sphere(r), G.on_axis(p, d))


def _half_cup(p, away):
    """A cup round the ball at ``p`` that is open on the side ``away`` (a horizontal unit direction)."""
    p, d = np.asarray(p, float), np.asarray(away, float)
    body = G.cyl(34.0, 48.0, p - (0.0, 0.0, 24.0))
    open_ = G.beam(p + 4.0 * d, p + 60.0 * d, 90.0, 60.0)
    return body, open_, _ball(SMALL, p, d)


def cylinder(name: str, a, b, stage: bool = False) -> G.Asm:
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / L
    at = lambda t: a + d * t                                                                       # noqa: E731
    asm = G.Asm(name)
    ro, ri, end = (64.0, 54.0, 700.0) if stage else (50.0, 40.0, 840.0)
    barrel = G.fuse(_ball(BALL, a, d), G.rod(a, at(80.0), 24.0), G.rod(at(75.0), at(end), ro))
    if stage:
        barrel = G.cut(barrel, G.rod(at(110.0), at(end + 1.0), ri))
        asm.add(G.Part(name + ".STAGE", G.cut(G.rod(at(200.0), at(780.0), 52.0), G.rod(at(199.0), at(781.0), 40.0)),
                       STEEL))
        rod = G.fuse(G.rod(at(330.0), b, 38.0))
        rod = G.fuse(G.cut(rod, G.rod(at(L - 80.0), at(L + 60.0), 60.0)), G.rod(at(L - 85.0), b, 24.0), _ball(BALL, b, -d))
    else:
        barrel = G.cut(barrel, G.rod(at(110.0), at(800.0), ri), G.rod(at(799.0), at(end + 1.0), 28.5))
        rod = G.fuse(G.rod(at(300.0), at(340.0), 39.5), G.rod(at(339.0), at(L - 80.0), 28.0), G.rod(at(L - 85.0), b, 24.0),
                     _ball(BALL, b, -d))
    asm.add(G.Part(name + ".BARREL", barrel, ORANGE))
    asm.add(G.Part(name + ".ROD", rod, WHITE))
    return asm


def link(name: str, a, b, nut: bool = False) -> G.Asm:
    a, b = np.asarray(a, float), np.asarray(b, float)
    asm = G.Asm(name + ".ASM")
    asm.add(G.Part(name, G.fuse(G.rod(a, b, 12.0), _ball(SMALL, a, b - a), _ball(SMALL, b, a - b)), GREEN))
    if nut:
        d = (b - a) / np.linalg.norm(b - a)
        asm.add(G.Part("LOCK NUT", G.tube(20.0, 12.02, 16.0, a + d * 120.0, d), STEEL))
    return asm


def model(rev: str = "a") -> G.Asm:
    n = numbers(rev)
    root = G.Asm(ROOT)
    x, y, z = CROSS
    # the base: plate, cups, post with the two cheeks of the cross's X shaft
    base = G.Asm("BASE.ASM")
    s = G.fuse(G.box(-1000.0, -1000.0, 0.0, 3900.0, 2000.0, 60.0), G.cyl(100.0, 1030.0, (0.0, 0.0, 50.0)),
               *[G.box(sx * 90.0 - 20.0, -45.0, 1070.0, 40.0, 90.0, 130.0) for sx in (-1, 1)],
               *[G.cyl(45.0, 40.0, (sx * 90.0 - 20.0, 0.0, z), (1, 0, 0)) for sx in (-1, 1)],
               *[G.cyl(75.0, 105.0, (p[0], p[1], 60.0)) for p in n["low"]])
    s = G.cut(s, G.cyl(20.1, 260.0, (-130.0, 0.0, z), (1, 0, 0)), *[G.sphere(BALL, p) for p in n["low"]])
    base.add(G.Part("BASE", s, GREY))
    px, py, pz = PITMAN_AXIS
    base.add(G.Part("STAND", G.fuse(G.box(px - 60.0, -790.0, 60.0, 120.0, 100.0, 700.0),
                                    G.cyl(20.0, 110.0, (px, -700.0, pz), (0, 1, 0))), DARK))
    for side, k in (("L", KING_L), ("R", KING_R)):
        base.add(G.Part(f"KINGPIN.{side}", G.fuse(G.cyl(60.0, 90.0, (k[0], k[1], 60.0)), G.cyl(30.0, 400.0, (k[0], k[1], 140.0))),
                        DARK))
    root.add(base)
    cross = G.Asm("CROSS.ASM")
    cross.add(G.Part("CROSS", G.fuse(G.cyl(20.0, 230.0, (-115.0, 0.0, z), (1, 0, 0)),
                                     G.cyl(20.0, 230.0, (0.0, -115.0, z), (0, 1, 0)), G.box(-32.0, -32.0, z - 32.0, 64.0, 64.0, 64.0)),
                     STEEL))
    root.add(cross)
    top = G.Asm("PLATFORM.ASM")
    s = G.fuse(G.cyl(700.0, 50.0, (0.0, 0.0, 1300.0)),
               *[G.box(-45.0, sy * 90.0 - 20.0, z, 90.0, 40.0, 110.0) for sy in (-1, 1)],
               *[G.cyl(45.0, 40.0, (0.0, sy * 90.0 - 20.0, z), (0, 1, 0)) for sy in (-1, 1)],
               *[G.cyl(75.0, 90.0, (p[0], p[1], 1215.0)) for p in n["high"]])
    s = G.cut(s, G.cyl(20.1, 260.0, (0.0, -130.0, z), (0, 1, 0)), *[G.sphere(BALL, p) for p in n["high"]])
    top.add(G.Part("PLATFORM", s, BLUE))
    root.add(top)
    for k in range(3):
        root.add(cylinder(f"CYL.{k + 1}", n["low"][k], n["high"][k], stage=k == 2))
    # the steering
    ex = np.array((1.0, 0.0, 0.0))
    ey = np.array((0.0, 1.0, 0.0))
    pb = np.asarray(PITMAN_BALL)
    body, open_, ball = _half_cup(pb, ex)
    arm = G.fuse(G.cyl(40.0, 60.0, (px, -660.0, pz), (0, 1, 0)), G.box(px - 25.0, -660.0, pb[2] - 20.0, 40.0, 60.0, 280.0),
                 G.box(px - 25.0, -610.0, pb[2] - 20.0, 25.0, 50.0, 40.0), body)
    pit = G.Asm("PITMAN.ASM")
    pit.add(G.Part("PITMAN", G.cut(arm, open_, ball, G.cyl(20.1, 70.0, (px, -665.0, pz), (0, 1, 0))), ORANGE))
    root.add(pit)
    root.add(link("DRAG LINK", PITMAN_BALL, DRAG_BALL, nut=True))
    for side, k, tie, out in (("L", KING_L, TIE_L, -1.0), ("R", KING_R, TIE_R, 1.0)):
        kx, ky, _z = k
        shapes = [G.cyl(60.0, 310.0, (kx, ky, 155.0)), G.cyl(35.0, 300.0, (kx, ky, 230.0), (0.0, out, 0.0)),
                  G.beam((kx, ky, tie[2]), (tie[0] - 10.0, tie[1] + out * 14.0, tie[2]), 36.0, 40.0)]
        tools = [G.cyl(30.1, 330.0, (kx, ky, 145.0))]
        body, open_, ball = _half_cup(tie, -out * ey)
        shapes.append(body)
        tools += [open_, ball]
        if side == "L":
            body, open_, ball = _half_cup(DRAG_BALL, -ex)
            shapes += [body, G.beam((kx + 15.0, ky, DRAG_BALL[2]), (kx + 15.0, DRAG_BALL[1], DRAG_BALL[2]), 30.0, 40.0)]
            tools += [open_, ball]
        a = G.Asm(f"KNUCKLE.{side}.ASM")
        a.add(G.Part(f"KNUCKLE.{side}", G.cut(G.fuse(*shapes), *tools), BLUE))
        root.add(a)
    root.add(link("TIE ROD", TIE_L, TIE_R))
    return root


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    G.write_step(model(argv[0]), argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
