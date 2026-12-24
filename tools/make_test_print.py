"""Write the test model for "Model for 3D printing" as a STEP assembly (task 0871; generic, invented).

    python tools/make_test_print.py out.step     TEST.PRINT  (tests/data/test_print.step, a copy in
                                                 fresing_render/data/)
    python tools/make_test_print.py numbers      prints the numbers below

A plain tracked machine, made up for this test, about 24 m long with its digging boom (mm, Z up, +X = the digging end):

* CHASSIS.ASM        two box beams, two cross beams with the pivot lugs, a 20 mm deck, railings of 42 mm pipe, a cabin
                     with 40 mm walls, an engine house with an ENGINE inside (nobody sees it), a ladder, a hose, bolts
* TRACK SET 1 … 4    a frame over the belt, the belt with its shoes, sprockets and rollers; each tilts about its PIVOT
                     PIN (along Y, z 2650) in the middle
* CRANE.ASM          PEDESTAL (stands on the deck), SLEW COLUMN.ASM, MAIN BOOM.ASM, KNUCKLE BOOM.ASM, HOOK.ASM on a rope
* DIGGING BOOM.ASM   the boom with its chain, and on its back CABLE GUIDE.ASM with a pivot of its own

``JOINTS`` = (name, kind, moving sub-assembly, a point on the axis, direction, lowest, highest) – degrees or mm.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fresing_render.demo_model import geom as g                      # noqa: E402

STEEL, YELLOW, DARK, WHITE, ORANGE, GREY = ((0.45, 0.47, 0.50), (0.95, 0.70, 0.05), (0.10, 0.10, 0.11),
                                            (0.86, 0.87, 0.88), (0.90, 0.35, 0.05), (0.30, 0.32, 0.35))
SETS = [(-6500.0, -3600.0), (6500.0, -3600.0), (-6500.0, 3600.0), (6500.0, 3600.0)]
PIVOT_Z = 2650.0
SLEW = (-1500.0, 0.0, 5600.0)
LUFF = (-1500.0, 0.0, 8000.0)
KNUCKLE = (-8500.0, 0.0, 8000.0)
TIP = (-13000.0, 0.0, 8000.0)
DIG = (9600.0, 0.0, 3300.0)
GUIDE = (11600.0, 0.0, 4700.0)

JOINTS = [(f"Track set {i + 1}", "ROTATE", f"TRACK SET {i + 1}.ASM", (x, y, PIVOT_Z), (0.0, 1.0, 0.0), -9.0, 9.0)
          for i, (x, y) in enumerate(SETS)] + [
    ("Crane slew", "ROTATE", "SLEW COLUMN.ASM", SLEW, (0.0, 0.0, 1.0), -150.0, 150.0),
    ("Crane boom", "ROTATE", "MAIN BOOM.ASM", LUFF, (0.0, 1.0, 0.0), 0.0, 65.0),
    ("Crane knuckle", "ROTATE", "KNUCKLE BOOM.ASM", KNUCKLE, (0.0, 1.0, 0.0), -80.0, 10.0),
    ("Hook", "SLIDE", "HOOK.ASM", (TIP[0], 0.0, 7700.0), (0.0, 0.0, -1.0), 0.0, 4000.0),
    ("Digging boom", "ROTATE", "DIGGING BOOM.ASM", DIG, (0.0, 1.0, 0.0), -10.0, 50.0),
    ("Cable guide", "ROTATE", "CABLE GUIDE.ASM", GUIDE, (0.0, 1.0, 0.0), -25.0, 3.0)]


def part(name, shape, colour):
    return g.Part(name, shape, colour)


def asm(name, *nodes):
    a = g.Asm(name)
    for n in nodes:
        if isinstance(n, tuple):
            a.add(n[0], g.T(*n[1]))
        else:
            a.add(n)
    return a


def stadium(x0, x1, z, r, y0, y1):
    return g.fuse(g.box(x0, y0, z - r, x1 - x0, y1 - y0, 2 * r), g.cyl(r, y1 - y0, (x0, y0, z), (0, 1, 0)),
                  g.cyl(r, y1 - y0, (x1, y0, z), (0, 1, 0)))


def bore(r, x, z, y=6000.0):
    return g.cyl(r, 2 * y, (x, -y, z), (0, 1, 0))


# ---- one track set, its pivot at the origin -----------------------------------------------------------------------

def track_set(n):
    z = -PIVOT_Z                                                       # the ground, seen from the pivot
    r, half = 720.0, 1800.0
    c = z + r + 30.0
    side = [g.box(-1900, s * 500 - 60, c - 250, 3800, 120, 500) for s in (-1, 1)]
    legs = [g.box(-450, s * 500 - 60, c, 900, 120, 1950 + z - c) for s in (-1, 1)]
    top = g.box(-450, -560, 1700 + z, 900, 1120, 250)
    lug = g.fuse(g.box(-300, -250, 1900 + z, 600, 500, -1900 - z), g.cyl(300, 500, (0, -250, 0), (0, 1, 0)))
    frame = g.cut(g.fuse(*side, *legs, top, lug), bore(101, 0, 0))
    belt = g.cut(stadium(-half, half, c, r, -400, 400), stadium(-half, half, c, r - 60, -500, 500))
    shoe = part("TRACK SHOE", g.box(-140, -430, 0, 280, 860, 30), DARK)
    wheel = part("SPROCKET", g.fuse(g.cyl(r - 60, 300, (0, -150, 0), (0, 1, 0)), g.cyl(120, 1000, (0, -500, 0), (0, 1, 0))),
                 GREY)
    roller = part("ROLLER", g.fuse(g.cyl(180, 700, (0, -350, 0), (0, 1, 0)), g.cyl(60, 1000, (0, -500, 0), (0, 1, 0))), GREY)
    a = asm(f"TRACK SET {n}.ASM", part("TRACK FRAME", frame, YELLOW), part("TRACK BELT", belt, DARK),
            (wheel, (-half, 0, c)), (wheel, (half, 0, c)))
    for x in (-900.0, -300.0, 300.0, 900.0):
        a.add(roller, g.T(x, 0, c - r + 60 + 180))
    for k in range(12):                                                # shoes under and over the two runs
        a.add(shoe, g.T(-1650 + k * 300, 0, c - r - 30))
        a.add(shoe, g.T(-1650 + k * 300, 0, c + r))
    return a


# ---- the chassis ---------------------------------------------------------------------------------------------------

def chassis():
    a = g.Asm("CHASSIS.ASM")
    beams = [g.box(-9000, s * 1500 - 250, 3150, 18000, 500, 850) for s in (-1, 1)]
    cross = [g.box(x - 350, -4200, 3150, 700, 8400, 850) for x in (-6500, 6500)]
    lugs = []
    for x, y in SETS:
        for s in (-1, 1):
            lugs.append(g.fuse(g.box(x - 300, y + s * 380 - 110, PIVOT_Z, 600, 220, 600),
                               g.cyl(300, 220, (x, y + s * 380 - 110, PIVOT_Z), (0, 1, 0))))
    nose = [g.fuse(g.box(8800, s * 620 - 130, 2950, 800, 260, 900), g.cyl(350, 260, (DIG[0], s * 620 - 130, DIG[2]), (0, 1, 0)))
            for s in (-1, 1)]
    front = g.box(8600, -1300, 3150, 400, 2600, 850)
    frame = g.cut(g.fuse(*beams, *cross, *lugs, *nose, front), bore(101, -6500, PIVOT_Z), bore(101, 6500, PIVOT_Z),
                  bore(141, DIG[0], DIG[2]))
    a.add(part("CHASSIS FRAME", frame, YELLOW))
    pin = part("PIVOT PIN", g.cyl(100, 1000, (0, -500, 0), (0, 1, 0)), STEEL)
    for x, y in SETS:
        a.add(pin, g.T(x, y, PIVOT_Z))
    a.add(part("BOOM PIN", g.cyl(140, 1540, (DIG[0], -770, DIG[2]), (0, 1, 0)), STEEL))
    a.add(part("DECK PLATE", g.box(-9000, -2600, 4000, 18000, 5200, 20), GREY))
    for s in (-1, 1):
        posts = [g.cyl(21, 1100, (x, s * 2550, 4020)) for x in range(-8900, 9000, 1780)]
        rails = [g.cyl(21, 17800, (-8900, s * 2550, 4020 + h), (1, 0, 0)) for h in (550, 1079)]
        a.add(part("RAILING", g.fuse(*posts, *rails), YELLOW))
    cab = g.cut(g.box(6200, -2300, 4020, 2200, 2000, 2400), g.box(6240, -2260, 4060, 2120, 1920, 2320),
                g.box(8300, -2100, 5000, 300, 1600, 1100), g.box(6500, -2500, 5000, 1600, 300, 1100))
    a.add(part("CABIN", cab, WHITE))
    a.add(part("CONTROL DESK", g.box(7700, -2000, 4060, 500, 1400, 900), DARK))
    house = g.cut(g.box(1200, -2000, 4020, 4000, 4000, 2000), g.box(1250, -1950, 4070, 3900, 3900, 1900))
    a.add(part("ENGINE HOUSE", house, ORANGE))
    a.add(part("ENGINE", g.fuse(g.box(2000, -700, 4070, 2400, 1400, 1200), g.cyl(200, 500, (3200, 0, 5200))), STEEL))
    a.add(part("EXHAUST", g.tube(110, 95, 1200, (4600, 1400, 6020)), STEEL))
    rungs = [g.box(9000 + 0, s * 200 - 1900 - 25, 2300, 60, 50, 1720) for s in (-1, 1)] + \
            [g.cyl(15, 400, (9030, -2100, 2500 + k * 300), (0, 1, 0)) for k in range(5)]
    a.add(part("LADDER", g.fuse(*rungs), YELLOW))
    route = [((-8000, 0, 4050), (5000, 0, 4050))]
    a.add(part("HYDRAULIC HOSE", g.fuse(*(g.rod(p, q, 30.0) for p, q in route)), DARK))
    bolt = part("BOLT M24x80", g.fuse(g.cyl(18, 15, (0, 0, 0)), g.cyl(12, 80, (0, 0, -80))), STEEL)
    for k in range(20):
        a.add(bolt, g.T(-8800 + k * 900, -2450, 4020))
        a.add(bolt, g.T(-8800 + k * 900, 2450, 4020))
    return a


# ---- the crane -----------------------------------------------------------------------------------------------------

def crane():
    x, _y, z = SLEW
    a = g.Asm("CRANE.ASM")
    a.add(part("PEDESTAL", g.fuse(g.cyl(800, z - 4020, (x, 0, 4020)), g.cyl(950, 200, (x, 0, z - 200))), YELLOW))
    col = g.Asm("SLEW COLUMN.ASM")
    forks = [g.fuse(g.box(x - 500, s * 520 - 130, 7000, 1000, 260, 1000), g.cyl(400, 260, (x, s * 520 - 130, LUFF[2]), (0, 1, 0)))
             for s in (-1, 1)]
    body = g.fuse(g.cyl(950, 200, (x, 0, z)), g.box(x - 600, -650, z + 150, 1200, 1300, 1500), *forks)
    col.add(part("SLEW COLUMN", g.cut(body, bore(121, x, LUFF[2])), YELLOW))
    col.add(part("BOOM PIVOT PIN", g.cyl(120, 1300, (x, -650, LUFF[2]), (0, 1, 0)), STEEL))
    a.add(col)
    boom = g.Asm("MAIN BOOM.ASM")
    k = KNUCKLE[0]
    arm = g.fuse(g.box(k + 700, -350, LUFF[2] - 350, x - k - 700, 700, 700), g.cyl(400, 700, (x, -350, LUFF[2]), (0, 1, 0)),
                 *[g.fuse(g.box(k, s * 420 - 110, KNUCKLE[2] - 330, 1100, 220, 660),
                          g.cyl(330, 220, (k, s * 420 - 110, KNUCKLE[2]), (0, 1, 0))) for s in (-1, 1)],
                 g.box(k + 700, -530, KNUCKLE[2] - 330, 400, 1060, 660))
    boom.add(part("MAIN BOOM", g.cut(arm, bore(121, x, LUFF[2]), bore(91, k, KNUCKLE[2])), YELLOW))
    boom.add(part("KNUCKLE PIN", g.cyl(90, 1060, (k, -530, KNUCKLE[2]), (0, 1, 0)), STEEL))
    kn = g.Asm("KNUCKLE BOOM.ASM")
    arm = g.fuse(g.box(TIP[0] - 300, -300, TIP[2] - 300, k - TIP[0] + 300, 600, 600), g.cyl(330, 600, (k, -300, KNUCKLE[2]), (0, 1, 0)))
    kn.add(part("KNUCKLE BOOM", g.cut(arm, bore(91, k, KNUCKLE[2])), YELLOW))
    hook = g.Asm("HOOK.ASM")
    hook.add(part("HOIST ROPE", g.cyl(14, 1700, (TIP[0], 0, 6000)), STEEL))
    hook.add(part("HOOK BLOCK", g.box(TIP[0] - 250, -200, 5200, 500, 400, 850), ORANGE))
    hook.add(part("HOOK", g.cut(g.cyl(300, 180, (TIP[0], -90, 4950), (0, 1, 0)), g.cyl(150, 400, (TIP[0], -200, 4950), (0, 1, 0)),
                                g.box(TIP[0] - 400, -200, 4950, 260, 400, 130)), STEEL))
    kn.add(hook)
    boom.add(kn)
    col.add(boom)
    return a


# ---- the digging boom ----------------------------------------------------------------------------------------------

def digging_boom():
    a = g.Asm("DIGGING BOOM.ASM")
    x, _y, z = DIG
    end = x + 9000
    arm = g.fuse(g.box(x, -300, z - 350, 9000, 600, 700), g.cyl(420, 600, (x, -300, z), (0, 1, 0)),
                 *[g.fuse(g.box(GUIDE[0] - 300, s * 420 - 110, z + 200, 600, 220, GUIDE[2] - z - 200),
                          g.cyl(300, 220, (GUIDE[0], s * 420 - 110, GUIDE[2]), (0, 1, 0))) for s in (-1, 1)],
                 g.box(GUIDE[0] - 300, -530, z + 200, 600, 1060, 160))
    a.add(part("DIGGING BOOM", g.cut(arm, bore(141, x, z), bore(81, GUIDE[0], GUIDE[2])), YELLOW))
    a.add(part("GUIDE PIN", g.cyl(80, 1060, (GUIDE[0], -530, GUIDE[2]), (0, 1, 0)), STEEL))
    lo, hi, r = x + 3300, end, 500.0
    chain = g.cut(stadium(lo, hi, z, r + 60, -260, 260), stadium(lo, hi, z, r, -400, 400))
    a.add(part("DIGGING CHAIN", chain, DARK))
    tooth = part("CUTTER", g.box(-90, -420, 0, 180, 840, 160), ORANGE)
    n = 10
    for k in range(n):
        a.add(tooth, g.T(lo + 200 + k * (hi - lo - 400) / (n - 1), 0, z - r - 60 - 160))
        a.add(tooth, g.T(lo + 200 + k * (hi - lo - 400) / (n - 1), 0, z + r + 60))
    a.add(part("END WHEEL", g.fuse(g.cyl(r, 300, (hi, -150, z), (0, 1, 0)), g.cyl(100, 700, (hi, -350, z), (0, 1, 0))), GREY))
    gd = g.Asm("CABLE GUIDE.ASM")
    gx, _gy, gz = GUIDE
    chute = g.cut(g.box(gx, -300, gz - 300, 6500, 600, 600), g.box(gx + 600, -240, gz - 240, 7000, 480, 700))
    gd.add(part("CABLE GUIDE", g.cut(g.fuse(chute, g.cyl(300, 600, (gx, -300, gz), (0, 1, 0))), bore(81, gx, gz)), WHITE))
    roll = part("GUIDE ROLLER", g.cyl(60, 560, (0, -280, 0), (0, 1, 0)), GREY)
    for k in range(6):
        gd.add(roll, g.T(gx + 1000 + k * 1000, 0, gz - 150))
    a.add(gd)
    return a


def model():
    a = g.Asm("TEST.PRINT")
    a.add(chassis())
    for i, (x, y) in enumerate(SETS):
        a.add(track_set(i + 1), g.T(x, y, PIVOT_Z))
    a.add(crane())
    a.add(digging_boom())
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
