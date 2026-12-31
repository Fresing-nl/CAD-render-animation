"""Write the second swashplate test model (task 0857g; invented – no real machine) as a STEP assembly.

    python tools/make_test_swash.py tail out.step      TEST.TAIL ROTOR (tests/data/test_tail_rotor.step): three blades
    python tools/make_test_swash.py tail_b out.step    its next revision (tests/data/test_tail_rotor_b.step): the horns 6 mm longer
    python tools/make_test_swash.py round<N> out.step  the same with N blades (2 … 8), made for a test when it runs
    python tools/make_test_swash.py numbers            prints the numbers

mm. A tail rotor: its mast lies along +Y, away from the origin (``PLACE``). All that ``test_swashplate.step`` does not have:
no cylinders under the ring; the upper ring lies round the lower one; a scissor link (not a pin) keeps the lower ring from
turning; two scissor links take the upper ring along; mast and hub are two parts; grip and blade are two parts beside each
other; a pitch link is a sub-assembly of three parts used N times; the sub-assemblies mix what belongs to different bodies.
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

TAIL = "TEST.TAIL ROTOR"
DARK, STEEL, BLUE, ORANGE, GREEN, WHITE, YELLOW = (
    (0.13, 0.13, 0.14), (0.55, 0.57, 0.6), (0.075, 0.267, 0.486), (0.85, 0.36, 0.08), (0.28, 0.61, 0.16), (0.86, 0.87, 0.87),
    (0.9, 0.68, 0.08))
PLACE = G.T(3000.0, 400.0, 1500.0) @ G.Rot((1, 0, 0), -90.0)          # drawn along +Z, then laid along +Y
C, HEAD, R_BALL = 200.0, 340.0, 7.0                                   # the rings' middle and the blades along the mast
X = np.array((1.0, 0.0, 0.0))


def _ball(r, p, d):
    return G.xform(G.sphere(r), G.on_axis(p, d))


def numbers(n: int = 3, horn: float = 50.0) -> dict:
    lead = 86.6 if n < 6 else 112.0                                   # (more blades: further out)
    turn = [G.Rot((0, 0, 1), 360.0 * k / n)[:3, :3] for k in range(n)]
    w = lambda p: [float(v) for v in (PLACE @ np.append(p, 1.0))[:3]]                                 # noqa: E731
    return {"root": TAIL, "n": n, "lead": lead, "horn": horn, "centre": w((0, 0, C)), "hub": w((0, 0, HEAD)), "mast": [0.0, 1.0, 0.0],
            "link_a": [w(R @ (lead, 50.0, C)) for R in turn], "link_b": [w(R @ (lead, horn, HEAD)) for R in turn],
            "feather": [[float(v) for v in PLACE[:3, :3] @ R @ X] for R in turn]}


def tail(n: int = 3, horn: float = 50.0) -> G.Asm:
    m = numbers(n, horn)
    lead, out = m["lead"], m["lead"] + 14.0
    reach = math.hypot(lead, 50.0)
    root = G.Asm(TAIL)
    whole = G.Asm("TAIL.ASM")
    root.add(whole, PLACE)
    box, control, head = G.Asm("GEARBOX.ASM"), G.Asm("CONTROL.ASM"), G.Asm("HEAD.ASM")
    for a in (box, control, head):
        whole.add(a)
    rot = lambda deg: G.Rot((0, 0, 1), deg)                                                           # noqa: E731
    # the gearbox: a tube round the mast, the lug of the lower ring's scissor at 90 degrees
    y = np.array((0.0, 1.0, 0.0))
    hinge, elbow, eye = np.array((0, 62.0, 60.0)), np.array((0, 112.0, 108.0)), np.array((0, 58.0, 164.0))
    s = G.fuse(G.cyl(50, 100), G.cyl(24, 150), G.box(-6, 40, 50, 12, 30, 20))
    box.add(G.Part("GEARBOX", G.cut(s, G.cyl(15.5, 160, (0, 0, -5)), G.cyl(4, 40, hinge - 20 * X, X)), DARK))
    box.add(G.Part("COVER", G.cyl(52, 10, (0, 0, -10)), STEEL))
    control.add(G.Part("SLIDE.BALL", G.cut(G.common(G.sphere(40, (0, 0, C)), G.cyl(60, 54, (0, 0, C - 27))),
                                           G.cyl(15.5, 100, (0, 0, C - 50))), WHITE))
    s = G.fuse(G.cyl(reach - 26, 24, (0, 0, C - 12)), G.box(-9, 40, C - 46, 18, 30, 40))
    control.add(G.Part("LOWER.RING", G.cut(s, G.sphere(40, (0, 0, C)), _ball(R_BALL, eye, y), G.box(-5, eye[1], eye[2] - 14, 10, 30, 22),
                                           G.cyl(44, 60, (0, 0, C - 72))), BLUE))
    lugs = [np.array((r * math.cos(a), r * math.sin(a), C)) for r, a in
            [(reach, math.atan2(50.0, lead) + 2 * math.pi * k / n) for k in range(n)]]
    side = 0.0 if n % 2 else 180.0 / n * 0.0                           # the scissors stand under blade 1 and across
    pair = [rot(side + a)[:3, :3] @ np.array((reach, 0.0, C)) for a in (0.0, 180.0)]
    s = G.fuse(G.tube(reach - 10, reach - 25.5, 24, (0, 0, C - 12)), *[G.cyl(12, 24, p - (0, 0, 12)) for p in lugs + pair])
    s = G.cut(s, *[_ball(R_BALL, p, (0, 0, 1)) for p in lugs + pair], *[G.cyl(6, 30, p) for p in lugs], *[
        G.cyl(9, 30, p) for p in pair])
    control.add(G.Part("UPPER.RING", s, ORANGE))
    # the lower ring's scissor
    s = G.fuse(G.beam(hinge, elbow, 8, 8, up=(1, 0, 0)), G.cyl(4, 34, hinge - 17 * X, X), G.cyl(7, 8, elbow - 4 * X, X),
               G.box(-17, hinge[1] - 4, hinge[2] - 4, 7, 8, 8), G.box(10, hinge[1] - 4, hinge[2] - 4, 7, 8, 8))
    s = G.cut(G.fuse(*[G.beam(hinge + o * X, elbow + o * X, 6, 8, up=(1, 0, 0)) for o in (-12, 12)], G.cyl(4, 34, hinge - 17 * X, X),
                     *[G.cyl(8, 6, elbow + (o - 3) * X, X) for o in (-12, 12)]), G.cyl(4, 40, elbow - 20 * X, X))
    control.add(G.Part("HOLD.LOW", s, STEEL))
    control.add(G.Part("HOLD.HIGH", G.fuse(G.beam(elbow, eye, 10, 6, up=(1, 0, 0)), G.cyl(4, 32, elbow - 16 * X, X),
                                           _ball(R_BALL, eye, elbow - eye)), STEEL))
    # the head: mast, hub with a spindle for each blade and a lug for each upper scissor
    head.add(G.Part("MAST", G.cyl(15, HEAD + 20, (0, 0, 8)), STEEL))
    root_x, end_x = lead - 32.0, lead + 22.0
    lug, knee = np.array((38.0, 0, HEAD - 62)), np.array((reach + 44, 0, HEAD - 88))
    s = G.fuse(G.cyl(34, 50, (0, 0, HEAD - 25)), *[G.xform(G.rod((0, 0, HEAD), (end_x, 0, HEAD), 9), rot(360.0 * k / n)) for k in range(n)],
               G.cyl(24, 60, (0, 0, HEAD - 75)), *[G.xform(G.box(18, -5, HEAD - 70, 28, 10, 16), rot(side + a)) for a in (0, 180)])
    s = G.cut(s, G.cyl(15, 200, (0, 0, HEAD - 100)), *[G.xform(G.cyl(4, 40, lug - 20 * y, y), rot(side + a)) for a in (0, 180)])
    head.add(G.Part("HUB", s, STEEL))
    ball = np.array((reach, 0, C))
    for k, a in enumerate((0, 180)):
        s = G.cut(G.fuse(*[G.beam(lug + o * y, knee + o * y, 6, 8, up=y) for o in (-10, 10)], G.cyl(4, 30, lug - 15 * y, y),
                         *[G.cyl(8, 6, knee + (o - 3) * y, y) for o in (-10, 10)]), G.cyl(4, 40, knee - 20 * y, y))
        control.add(G.Part(f"DRIVE.HIGH.{k + 1}", G.xform(s, rot(side + a)), STEEL))
        s = G.fuse(G.beam(knee, ball, 8, 6, up=y), G.cyl(4, 28, knee - 14 * y, y), _ball(R_BALL, ball, knee - ball))
        control.add(G.Part(f"DRIVE.LOW.{k + 1}", G.xform(s, rot(side + a)), STEEL))
    # the blades: a grip on its spindle, the blade in the grip
    up = np.array((lead, horn, HEAD))
    grip = G.fuse(G.cyl(16, end_x + 14 - root_x, (root_x, 0, HEAD), X), G.beam((lead, 8, HEAD), (lead, horn, HEAD), 14, 12),
                  G.cyl(12, 14, up - (0, 0, 7)), G.box(end_x + 8, -20, HEAD - 8, 30, 40, 16))
    grip = G.cut(grip, G.cyl(9.05, end_x + 2 - root_x, (root_x - 1, 0, HEAD), X), _ball(R_BALL, up, (0, 0, 1)), G.cyl(6, 30, up - (0, 0, 30)),
                 G.box(end_x + 16, -30, HEAD - 3, 40, 60, 6))
    wing = G.loft([[(end_x + 17, -20, HEAD - 3), (end_x + 17, 20, HEAD - 3), (end_x + 17, 20, HEAD + 3), (end_x + 17, -20, HEAD + 3)],
                   [(end_x + 60, -30, HEAD - 3), (end_x + 60, 34, HEAD - 1), (end_x + 60, 34, HEAD + 1), (end_x + 60, -30, HEAD + 4)],
                   [(520, -30, HEAD - 3), (520, 34, HEAD - 1), (520, 34, HEAD + 1), (520, -30, HEAD + 4)]])
    for k in range(n):
        head.add(G.Part(f"GRIP.{k + 1}", G.xform(grip, rot(360.0 * k / n)), BLUE))
        head.add(G.Part(f"BLADE.{k + 1}", G.xform(wing, rot(360.0 * k / n)), GREEN if k == 0 else WHITE))
    # the pitch link: a tube and two ends with a ball, one sub-assembly used n times
    a, b = np.array((lead, 50.0, C)), up
    d = (b - a) / np.linalg.norm(b - a)
    link = G.Asm("PITCH.LINK")
    link.add(G.Part("LINK.TUBE", G.cut(G.rod(a + 24 * d, b - 24 * d, 5.5), G.rod(a + 20 * d, b - 20 * d, 3.5)), YELLOW))
    link.add(G.Part("LINK.END.A", G.fuse(_ball(R_BALL, a, d), G.rod(a, a + 40 * d, 3.5)), STEEL))
    link.add(G.Part("LINK.END.B", G.fuse(_ball(R_BALL, b, -d), G.rod(b, b - 40 * d, 3.5)), STEEL))
    for k in range(n):
        control.add(link, rot(360.0 * k / n), f"PITCH.LINK.{k + 1}")
    assert out > lead
    return root


def make(which: str) -> G.Asm:
    if which == "tail":
        return tail()
    if which == "tail_b":
        return tail(horn=56.0)
    if which.startswith("round") and which[5:].isdigit():
        return tail(int(which[5:]))
    raise SystemExit(__doc__)


def main(argv) -> int:
    if argv == ["numbers"]:
        print(json.dumps(numbers(), indent=1))
        return 0
    if len(argv) != 2:
        print(__doc__)
        return 2
    G.write_step(make(argv[0]), argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
