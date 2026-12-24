"""Write the test model of cams, a Geneva wheel, a planetary drive and a bolt that stops (task 0857b; generic, invented –
no real machine).

    python tools/make_test_cams.py a out.step   TEST.CAMS (tests/data/test_cams.step, copy in fresing_render/data/)
    python tools/make_test_cams.py numbers      prints NUMBERS (the joints' lines, the sizes)

Four small machines on one upright plate, seen from the front (x to the right, z up; every shaft lies along y). An angle is
counted against the clock seen from the front (about -y).

mm. Every part is one solid.

  PLATE.ASM    PLATE       x -160..1120, z 0..560, y 60..80, with the bosses, the tappet's guide, the bolt's guide and stop
  SHAFT.ASM    CAMSHAFT    about (0, 300): a disc cam at the front (lift 40: up in 90°, rests 60°, down in 90°), the crank
                           with the Geneva pin (radius 100, pointing left) and the locking disc behind it
  TAPPET.ASM   TAPPET      a round foot (r 15) on the cam, a stem straight up through its guide
  WHEEL.ASM    GENEVA WHEEL  four slots, about (141.4, 300)
  SUN.ASM      SUN         roller r 40 about (520, 300) with a hand at the front
  RING.ASM     RING        inside r 100, with a lever
  CARRIER.ASM  CARRIER     three arms with a pin each at radius 70
  PLANET.1 … 3 PLANET      rollers r 30 between sun and ring, three holes each
  PUSHER.ASM   PUSHER      a sleeve on the bolt's tail (goes 100 to the right)
  BOLT.ASM     BOLT        reaches its stop after 60
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from fresing_render.core import follow_curve as FC  # noqa: E402
from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.CAMS"
GREY, STEEL, BLUE, ORANGE, GREEN, WHITE, RED = ((0.3, 0.3, 0.3), (0.55, 0.57, 0.6), (0.075, 0.267, 0.486),
                                                (0.85, 0.36, 0.08), (0.28, 0.61, 0.16), (0.86, 0.87, 0.87),
                                                (0.62, 0.09, 0.07))
Z = 300.0
FRONT = (0.0, -1.0, 0.0)
BASE, FOOT, LIFT, GAP = 60.0, 15.0, 40.0, 0.1               # the cam's round, the tappet's foot, how far it lifts, the play
UP, REST = 90.0, 60.0
CRANK, PIN, SLOTS, LOCK = 100.0, 10.0, 4, 75.0              # the Geneva drive
APART = CRANK / math.sin(math.pi / SLOTS)
IN_AT = 180.0 - (90.0 - 180.0 / SLOTS)                      # the shaft's angle where the pin (at 180°) enters a slot
SUN_X, R_SUN, R_PLANET, R_RING = 520.0, 40.0, 30.0, 100.0
BOLT_Y, STOP, PUSH = -20.0, 60.0, 100.0
NUMBERS = {"root": ROOT, "shaft": (0.0, 0.0, Z), "wheel": (APART, 0.0, Z), "sun": (SUN_X, 0.0, Z), "front": FRONT,
           "planets": [(SUN_X + 70.0 * math.cos(math.radians(a)), 0.0, Z + 70.0 * math.sin(math.radians(a)))
                       for a in (90.0, 210.0, 330.0)],
           "bolt": (850.0, BOLT_Y, Z), "tappet": (0.0, -37.0, Z + BASE + FOOT), "lift": LIFT, "up": UP, "rest": REST,
           "slots": SLOTS, "in_at": IN_AT, "r_sun": R_SUN, "r_planet": R_PLANET, "r_ring": R_RING, "stop": STOP,
           "push": PUSH}


def _y(r, x, z, y0, y1):
    """A round bar along y."""
    return G.cyl(r, y1 - y0, (x, y0, z), (0.0, 1.0, 0.0))


def cam_outline(n: int = 120) -> np.ndarray:
    """(n + 1, 2) the cam's edge (x, z) round its shaft at the drawn place: the tappet's foot stands on it at every
    angle, ``GAP`` away."""
    def middle(a):                                          # the foot's middle seen from the cam, at the shaft's angle a
        r = BASE + FOOT + FC.exact(FC.shape("CAM", LIFT, 0.0, UP, REST), a, True)
        phi = np.radians(90.0 - np.asarray(a, float))
        return np.stack([r * np.cos(phi), r * np.sin(phi)], -1)
    a = np.linspace(0.0, 360.0, n + 1)
    d = middle(a + 0.01) - middle(a - 0.01)
    d /= np.linalg.norm(d, axis=1)[:, None]
    p = middle(a) + (FOOT + GAP) * np.stack([d[:, 1], -d[:, 0]], -1)        # (clockwise: the middle lies on the right)
    p[-1] = p[0]
    return p


def _cam(y0, y1):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.collections import HArray1_gp_Pnt
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.gp import gp_Vec
    pts = cam_outline()[:-1]
    arr = HArray1_gp_Pnt(1, len(pts))
    for i, (x, z) in enumerate(pts):
        arr.SetValue(i + 1, G.P((x, y0, Z + z)))
    fit = GeomAPI_Interpolate(arr, True, 1e-6)
    fit.Perform()
    wire = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(fit.Curve()).Edge()).Wire()
    s = BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(wire, True).Face(), gp_Vec(0.0, y1 - y0, 0.0)).Shape()
    if G.volume(s) < 0:
        s.Reverse()
    return s


def shaft():
    s = G.fuse(_y(14.9, 0.0, Z, -60.0, 80.0), _y(28.0, 0.0, Z, -26.0, 6.0), _y(118.0, 0.0, Z, 30.0, 45.0),
               G.cut(_y(LOCK, 0.0, Z, 5.0, 31.0), _y(CRANK + 1.0, -APART, Z, 0.0, 30.0)),
               _y(PIN, -CRANK, Z, 5.0, 31.0), _cam(-50.0, -25.0))
    return G.cut(s, _y(6.0, 0.0, Z + 40.0, -51.0, -24.0))


def wheel():
    s = _y(CRANK, APART, Z, 8.0, 27.0)
    cuts = [_y(12.1, APART, Z, 0.0, 40.0)]
    for k in range(SLOTS):
        a = math.radians(45.0 + 360.0 * k / SLOTS)
        d = np.array((math.cos(a), 0.0, math.sin(a)))
        c = np.array((APART, 17.5, Z))
        w = PIN + GAP
        cuts += [G.beam(c + d * (APART - CRANK), c + d * 130.0, 2.0 * w, 40.0, up=(0.0, 1.0, 0.0)),
                 _y(w, *(c + d * (APART - CRANK))[[0, 2]], 0.0, 40.0)]
        b = math.radians(360.0 * k / SLOTS)
        cuts.append(_y(LOCK + GAP, APART + APART * math.cos(b), Z + APART * math.sin(b), 0.0, 40.0))
    return G.cut(s, *cuts)


def model() -> G.Asm:
    root = G.Asm(ROOT)

    def one(name, shape, colour, part=""):
        asm = G.Asm(name + ".ASM")
        asm.add(G.Part(part or name, shape, colour))
        root.add(asm)
    plate = G.fuse(G.box(-160.0, 60.0, 0.0, 1280.0, 20.0, 560.0), _y(12.0, APART, Z, 2.0, 61.0),
                   _y(40.0, SUN_X, Z, 20.0, 61.0), G.box(-30.0, -60.0, 440.0, 60.0, 121.0, 40.0),
                   G.box(900.0, -50.0, Z - 30.0, 40.0, 111.0, 60.0), G.box(1060.2, -50.0, Z - 30.0, 20.0, 111.0, 60.0))
    plate = G.cut(plate, _y(15.0, 0.0, Z, 50.0, 90.0), _y(12.1, SUN_X, Z, 10.0, 90.0), G.cyl(10.1, 60.0, (0.0, -37.0, 430.0)),
                  G.cyl(10.1, 60.0, (890.0, BOLT_Y, Z), (1.0, 0.0, 0.0)))
    one("PLATE", plate, GREY)
    one("SHAFT", shaft(), ORANGE, "CAMSHAFT")
    foot = Z + BASE + FOOT
    one("TAPPET", G.fuse(_y(FOOT, 0.0, foot, -47.0, -27.0), G.cyl(10.0, 210.0, (0.0, -37.0, foot))), GREEN)
    one("WHEEL", wheel(), BLUE, "GENEVA WHEEL")
    one("SUN", G.fuse(_y(R_SUN - GAP, SUN_X, Z, -10.0, 18.0), _y(12.0, SUN_X, Z, -52.0, 80.0),
                      G.box(SUN_X - 6.0, -50.0, Z, 12.0, 10.0, 60.0)), ORANGE)
    ring = G.fuse(_y(130.0, SUN_X, Z, -10.0, 32.0), G.box(SUN_X - 10.0, 0.0, Z + 120.0, 20.0, 20.0, 80.0))
    one("RING", G.cut(ring, _y(R_RING + GAP, SUN_X, Z, -20.0, 22.0), _y(40.1, SUN_X, Z, 10.0, 40.0)), BLUE)
    arms = []
    for x, _yy, z in NUMBERS["planets"]:
        arms += [G.beam((SUN_X, -22.0, Z), (x, -22.0, z), 24.0, 16.0, up=(0.0, 1.0, 0.0)), _y(12.0, x, z, -30.0, -14.0),
                 _y(8.0, x, z, -15.0, 15.0)]
    one("CARRIER", G.cut(G.fuse(_y(26.0, SUN_X, Z, -30.0, -14.0), *arms), _y(12.1, SUN_X, Z, -40.0, 0.0)), GREEN)
    planet = G.cut(_y(R_PLANET - GAP, 0.0, 0.0, -8.0, 15.0), _y(8.1, 0.0, 0.0, -20.0, 30.0),
                   *[_y(5.0, 19.0 * math.cos(a), 19.0 * math.sin(a), -20.0, 30.0) for a in np.radians((90.0, 210.0, 330.0))])
    part = G.Part("PLANET", planet, WHITE)
    for k, (x, _yy, z) in enumerate(NUMBERS["planets"]):
        asm = G.Asm(f"PLANET.{k + 1}")
        asm.add(part, G.T(x, 0.0, z))
        root.add(asm)
    ex = (1.0, 0.0, 0.0)
    one("PUSHER", G.cut(G.fuse(G.cyl(22.0, 60.0, (720.0, BOLT_Y, Z), ex), G.cyl(8.0, 70.0, (750.0, BOLT_Y, Z + 15.0))),
                        G.cyl(10.1, 80.0, (710.0, BOLT_Y, Z), ex)), ORANGE)
    one("BOLT", G.cyl(10.0, 300.0, (700.0, BOLT_Y, Z), ex), STEEL)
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
