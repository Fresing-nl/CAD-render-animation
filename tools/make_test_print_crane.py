"""Write the test model for "Model for 3D printing" as a STEP assembly (task 0949a; generic, invented).

    python tools/make_test_print_crane.py out.step     TEST.PRINT CRANE  (tests/data/test_print_crane.step, a copy in
                                                       fresing_render/data/)
    python tools/make_test_print_crane.py numbers      prints the joints below

A plain crawler crane, about 18 m long with its boom out (mm, Z up, the boom to +X, the ground at z 0):

* CRAWLER.ASM        a box between two TRACK.ASM (frame, belt, wheels, rollers), a round seat on top
* HOUSE.ASM          slews on the seat: frame, a 20 mm deck, railings of 42 mm pipe, a cabin with 40 mm walls, an engine
                     house with an ENGINE inside (nobody sees it), a ladder, a hose, bolts, a counterweight
* LOWER BOOM.ASM     goes up on the house, UPPER BOOM.ASM bends on its end, HOOK.ASM hangs on a rope

``JOINTS`` = (name, kind, moving sub-assembly, a point on the axis, direction, lowest, highest) – degrees or mm.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fresing_render.demo_model import geom as g                      # noqa: E402

STEEL, YELLOW, DARK, WHITE, ORANGE, GREY = ((0.45, 0.47, 0.50), (0.95, 0.70, 0.05), (0.10, 0.10, 0.11),
                                            (0.86, 0.87, 0.88), (0.90, 0.35, 0.05), (0.30, 0.32, 0.35))
SLEW = (0.0, 0.0, 2300.0)
FOOT = (2200.0, 0.0, 4600.0)
BEND = (9200.0, 0.0, 4600.0)
TIP = (12700.0, 0.0, 4600.0)
TRACK_Y = 2400.0
DECK = 2850.0

JOINTS = [("Slew", "ROTATE", "HOUSE.ASM", SLEW, (0.0, 0.0, 1.0), -150.0, 150.0),
          ("Boom", "ROTATE", "LOWER BOOM.ASM", FOOT, (0.0, -1.0, 0.0), 0.0, 65.0),
          ("Boom bend", "ROTATE", "UPPER BOOM.ASM", BEND, (0.0, -1.0, 0.0), -80.0, 10.0),
          ("Hook", "SLIDE", "HOOK.ASM", (TIP[0], 0.0, TIP[2] - 300.0), (0.0, 0.0, -1.0), 0.0, 4000.0)]


def part(name, shape, colour):
    return g.Part(name, shape, colour)


def across(r, wide, x, z, y=0.0):
    """A round bar along Y, its middle at y."""
    return g.cyl(r, wide, (x, y - wide / 2, z), (0, 1, 0))


def ring(half, z, r, wide):
    """What a belt with its ends at ±half goes round: filled."""
    return g.fuse(g.box(-half, -wide / 2, z - r, 2 * half, wide, 2 * r), across(r, wide, -half, z), across(r, wide, half, z))


def track(half=2600.0, r=600.0):
    """One plain track along X, its middle over the origin, standing on z 0."""
    a = g.Asm("TRACK.ASM")
    a.add(part("TRACK FRAME", g.fuse(*(g.box(-half - 100, s * 480 - 50, r - 250, 2 * half + 200, 100, 500) for s in (-1, 1)),
                                     g.box(-900, -530, r - 150, 1800, 1060, 300)), YELLOW))
    a.add(part("BELT", g.cut(ring(half, r, r, 800), ring(half, r, r - 90, 1000)), DARK))
    wheel = part("TRACK WHEEL", g.fuse(across(r - 90, 300, 0, 0), across(120, 1000, 0, 0)), GREY)
    roller = part("TRACK ROLLER", g.fuse(across(150, 700, 0, 0), across(60, 1000, 0, 0)), GREY)
    for s in (-1, 1):
        a.add(wheel, g.T(s * half, 0, r))
    for x in (-1600.0, -1200.0, 1200.0, 1600.0):
        a.add(roller, g.T(x, 0, 90 + 150))
    return a


def crawler():
    a = g.Asm("CRAWLER.ASM")
    a.add(part("CRAWLER FRAME", g.fuse(g.box(-1300, -1500, 750, 2600, 3000, 800),
                                       *(g.box(x - 300, -TRACK_Y, 550, 600, 2 * TRACK_Y, 300) for x in (-600, 600)),
                                       g.cyl(950, SLEW[2] - 1400, (0, 0, 1400))), GREY))
    one = track()
    for s in (-1, 1):
        a.add(one, g.T(0, s * TRACK_Y, 0))
    return a


def fork(x, z, low, r, along):
    """Two cheeks with round ends about the pin at (x, z), down to ``low``."""
    return [g.fuse(g.box(x - along / 2, s * 520 - 130, low, along, 260, z - low), across(r, 260, x, z, s * 520)) for s in (-1, 1)]


def house():
    x, _y, z = FOOT
    a = g.Asm("HOUSE.ASM")
    frame = g.fuse(g.cyl(950, 200, SLEW), g.box(-4200, -1000, SLEW[2] + 150, 7000, 2000, DECK - SLEW[2] - 150),
                   g.box(x - 500, -650, DECK - 100, 1000, 1300, 700), *fork(x, z, DECK, 400, 1000))
    a.add(part("HOUSE FRAME", g.cut(frame, across(121, 4000, x, z)), YELLOW))
    a.add(part("BOOM PIN", across(120, 1300, x, z), STEEL))
    a.add(part("DECK PLATE", g.box(-4200, -1900, DECK, 5800, 3800, 20), GREY))
    top = DECK + 20
    for s in (-1, 1):
        posts = [g.cyl(21, 1100, (px, s * 1850, top)) for px in range(-4100, 0, 1000)]
        rails = [g.cyl(21, 4000, (-4100, s * 1850, top + h), (1, 0, 0)) for h in (550, 1079)]
        a.add(part("RAILING", g.fuse(*posts, *rails), YELLOW))
    a.add(part("CABIN", g.cut(g.box(-100, 800, top, 1700, 1100, 2000), g.box(-60, 840, top + 40, 1620, 1020, 1920),
                              g.box(1500, 950, top + 900, 300, 800, 900), g.box(200, 1700, top + 900, 1100, 400, 900)), WHITE))
    a.add(part("ENGINE HOUSE", g.cut(g.box(-3300, -1500, top, 2700, 3000, 1600), g.box(-3250, -1450, top + 50, 2600, 2900, 1500)),
               ORANGE))
    a.add(part("ENGINE", g.fuse(g.box(-2800, -600, top + 50, 1700, 1200, 900), g.cyl(180, 300, (-2000, 0, top + 900))), STEEL))
    a.add(part("EXHAUST", g.tube(110, 95, 900, (-2900, 1100, top + 1600)), STEEL))
    a.add(part("COUNTERWEIGHT", g.box(-5000, -1500, SLEW[2] + 200, 850, 3000, 1900), DARK))
    a.add(part("LADDER", g.fuse(*(g.box(-300 + s * 200 - 25, -1960, 1700, 50, 60, 1170) for s in (-1, 1)),
                                *(g.cyl(15, 400, (-500, -1930, 1850 + k * 300), (1, 0, 0)) for k in range(4))), YELLOW))
    a.add(part("HYDRAULIC HOSE", g.rod((-500, 300, top + 30), (1500, 300, top + 30), 30.0), DARK))
    bolt = part("BOLT M24x80", g.fuse(g.cyl(18, 15, (0, 0, 0)), g.cyl(12, 80, (0, 0, -80))), STEEL)
    for k in range(10):
        for s in (-1, 1):
            a.add(bolt, g.T(-4000 + k * 400, s * 1700, top))
    a.add(boom())
    return a


def boom():
    x, _y, z = FOOT
    k = BEND[0]
    a = g.Asm("LOWER BOOM.ASM")
    arm = g.fuse(g.box(x, -350, z - 350, k - 700 - x, 700, 700), across(400, 700, x, z),
                 *(g.fuse(g.box(k - 1100, s * 420 - 110, z - 330, 1100, 220, 660), across(330, 220, k, z, s * 420)) for s in (-1, 1)),
                 g.box(k - 1100, -530, z - 330, 400, 1060, 660))
    a.add(part("LOWER BOOM", g.cut(arm, across(121, 4000, x, z), across(91, 4000, k, z)), YELLOW))
    a.add(part("BEND PIN", across(90, 1060, k, z), STEEL))
    up = g.Asm("UPPER BOOM.ASM")
    up.add(part("UPPER BOOM", g.cut(g.fuse(g.box(k, -300, z - 300, TIP[0] + 300 - k, 600, 600), across(330, 600, k, z)),
                                    across(91, 4000, k, z)), YELLOW))
    hook = g.Asm("HOOK.ASM")
    t = TIP[0]
    hook.add(part("HOOK ROPE", g.cyl(14, 900, (t, 0, z - 1200)), STEEL))
    hook.add(part("HOOK BLOCK", g.box(t - 250, -200, z - 1950, 500, 400, 850), ORANGE))
    hook.add(part("HOOK", g.cut(across(300, 180, t, z - 2200), across(150, 400, t, z - 2200),
                                g.box(t - 400, -200, z - 2200, 260, 400, 130)), STEEL))
    up.add(hook)
    a.add(up)
    return a


def model():
    a = g.Asm("TEST.PRINT CRANE")
    a.add(crawler())
    a.add(house())
    return a


def main(argv):
    if len(argv) < 2 or argv[1] == "numbers":
        for j in JOINTS:
            print(*j)
        return 0
    root = model()
    g.write_step(root, argv[1])
    print(f"written: {g.count_parts(root)} parts, {os.path.getsize(argv[1]) / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
