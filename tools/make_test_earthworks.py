"""Write the test model of material that vehicles carry as a STEP assembly (task 0898b; generic, invented – no maker's equipment).

    python tools/make_test_earthworks.py out.step                                   TEST.EARTHWORKS (test_earthworks.step)

Standing on z = 0, mm, Z up.

  EXCAVATOR.ASM   the excavator of test_soil.step (tools/make_test_soil.py) at the origin, forward = +X
  DUMPER.ASM      beside it (``DUMPER``), forward = +X: CHASSIS, CAB, BED (it tips about ``TIP``), TAILGATE (it hangs from its upper
                  edge, ``HANG``), four wheels
  MIXER.ASM       behind them (``MIXER``), its rear towards +X: MIXER CHASSIS, MIXER CAB, DRUM (a shell of revolution open at its upper
                  end, it turns about ``DRUM_AT`` + ``DRUM_WAY``), CHUTE, four wheels
  FORMWORK        an open box under the chute

The numbers the app's set-up needs are written in ``blender/carried_example.py`` too; a test compares them."""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from fresing_render.demo_model import geom as G  # noqa: E402
from make_test_soil import DARK, STEEL, YELLOW, excavator, side  # noqa: E402

DUMPER = (-1300.0, 3400.0)                              # x, y of its origin: the bed's rear edge, its middle
MIXER = (1500.0, 7400.0)                                # x, y of its origin: its rear end (turned round: forward = -X)
TIP, HANG = (150.0, 860.0), (-25.0, 1490.0)             # x, z in the dumper
BED = (2600.0, 1700.0, 560.0, 900.0)                    # inside: length, width, height, its floor's height
SLOPE = math.radians(12.0)
DRUM_AT, DRUM_WAY = (3400.0, 0.0, 1900.0), (-math.cos(SLOPE), 0.0, math.sin(SLOPE))     # in the mixer: its low end, towards its mouth
WHITE, GREY, WOOD = (0.75, 0.75, 0.72), (0.30, 0.31, 0.33), (0.46, 0.30, 0.15)


def wheels(a, name: str, xs, y: float, r: float, wide: float) -> None:
    for x, end in zip(xs, "RF"):
        for s, n in ((1, "L"), (-1, "R")):
            tyre = G.cyl(r, wide, (x, s * y - wide / 2, r), (0.0, 1.0, 0.0))
            hub = G.cyl(r * 0.5, 60.0, (x, s * (y + wide / 2) - 30.0, r), (0.0, 1.0, 0.0))
            a.add(G.Part(f"{name} {end}{n}", G.cut(tyre, hub), DARK))


def dumper() -> G.Asm:
    a = G.Asm("DUMPER.ASM")
    length, width, high, z = BED
    t = 40.0
    a.add(G.Part("CHASSIS", G.fuse(G.box(-20.0, -420.0, 520.0, 3900.0, 840.0, 220.0), G.box(2760.0, -800.0, 520.0, 1120.0, 1600.0, 260.0)),
                 GREY))
    a.add(G.Part("CAB", G.fuse(G.box(2860.0, -700.0, 780.0, 900.0, 1400.0, 700.0), G.box(2900.0, -640.0, 1480.0, 760.0, 1280.0, 650.0)),
                 YELLOW))
    shell = G.cut(G.box(0.0, -width / 2 - t, z - t, length + t, width + 2 * t, high + t),
                  G.box(-10.0, -width / 2, z, length + 10.0, width, high + 10.0))
    ribs = [G.box(x, s * (width / 2 + t + 25.0) - 25.0, z - t, 70.0, 50.0, high + t) for x in (300.0, 1250.0, 2200.0) for s in (1, -1)]
    a.add(G.Part("BED", G.fuse(shell, *ribs), YELLOW))
    a.add(G.Part("TAILGATE", G.box(-45.0, -width / 2 - t, z - t, 40.0, width + 2 * t, high + t + 20.0), STEEL))
    wheels(a, "WHEEL", (550.0, 3300.0), 790.0, 440.0, 300.0)
    return a


def mixer() -> G.Asm:
    a = G.Asm("MIXER.ASM")
    beam = [G.box(100.0, s * 380.0 - 60.0, 560.0, 5000.0, 120.0, 260.0) for s in (1, -1)]
    beam += [G.box(x, -440.0, 600.0, 120.0, 880.0, 180.0) for x in (300.0, 1500.0, 2900.0, 4300.0)]
    post = [G.box(620.0, s * 380.0 - 60.0, 800.0, 160.0, 120.0, 560.0) for s in (1, -1)]
    a.add(G.Part("MIXER CHASSIS", G.fuse(*beam, *post, G.box(3560.0, -400.0, 700.0, 160.0, 800.0, 1250.0)), GREY))
    a.add(G.Part("MIXER CAB", G.fuse(G.box(4000.0, -800.0, 820.0, 1150.0, 1600.0, 850.0), G.box(4050.0, -740.0, 1670.0, 950.0, 1480.0, 750.0)),
                 WHITE))
    # the shell: (along the axis, radius) outside, then back inside, 20 mm thinner
    out = [(0.0, 0.0), (0.0, 520.0), (500.0, 900.0), (1500.0, 960.0), (3000.0, 330.0)]
    back = [(3000.0, 300.0), (1490.0, 935.0), (510.0, 875.0), (25.0, 505.0), (25.0, 0.0)]
    a.add(G.Part("DRUM", G.revolve([(r, x) for x, r in out + back], DRUM_AT, DRUM_WAY), WHITE))
    # the chute: a gutter from under the drum's mouth down past the rear end
    (x0, z0), (x1, z1) = (640.0, 1960.0), (-760.0, 960.0)
    d = math.hypot(x1 - x0, z1 - z0)
    u, v = ((x1 - x0) / d, (z1 - z0) / d), (-(z1 - z0) / d, (x1 - x0) / d)
    v = (-v[0], -v[1]) if v[1] < 0 else v

    def gutter(low: float, up: float, y: float, more: float):
        p = [(-more, low), (d + more, low), (d + more, up), (-more, up)]
        return side([(x0 + u[0] * q + v[0] * h, z0 + u[1] * q + v[1] * h) for q, h in p], -y, y)
    gut = G.cut(gutter(-15.0, 240.0, 415.0, 0.0), gutter(0.0, 300.0, 400.0, 10.0))
    end = side([(x0 + u[0] * q + v[0] * h, z0 + u[1] * q + v[1] * h) for q, h in ((-15.0, -15.0), (0.0, -15.0), (0.0, 240.0), (-15.0, 240.0))],
               -415.0, 415.0)
    a.add(G.Part("CHUTE", G.fuse(gut, end), STEEL))
    wheels(a, "MIXER WHEEL", (900.0, 4400.0), 830.0, 480.0, 300.0)
    return a


def model() -> G.Asm:
    root = G.Asm("TEST.EARTHWORKS")
    root.add(excavator())
    root.add(dumper(), G.T(*DUMPER, 0.0))
    root.add(mixer(), G.T(*MIXER, 0.0) @ G.Rot((0.0, 0.0, 1.0), 180.0))
    box = G.cut(G.box(0.0, -760.0, 0.0, 2120.0, 1520.0, 560.0), G.box(60.0, -700.0, 60.0, 2000.0, 1400.0, 600.0))
    root.add(G.Part("FORMWORK", box, WOOD), G.T(MIXER[0] + 560.0, MIXER[1], 0.0))
    return root


def write(path: str) -> None:
    G.write_step(model(), path)


if __name__ == "__main__":
    write(sys.argv[1])
