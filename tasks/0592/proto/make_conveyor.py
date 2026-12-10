"""Task 0592 prototype: an invented conveyor line as a STEP assembly (generic, made up – branch / study only).

    ~/venv/bin/python tasks/0592/proto/make_conveyor.py <out.step>

All sizes in mm, Z up, conveying height 800 (the top of belts and rollers). Every part is one solid.

  A  BELT CONVEYOR        along +X, x 0..3000, belt 460 wide (y -230..230), a closed belt round two drums
  T  90° TRANSFER         x 3000..3500, y -250..250: five rollers along Y (they carry on along +X) and between them
                          four pop-up belt strips that lift 25 mm and carry the product sideways (+Y) onto B
  B  ROLLER CONVEYOR      along +Y, x 3000..3500, y 250..3750, 35 rollers r 25 at pitch 100; STOPPER (a pin between
                          two rollers at y 3250, up = its top 40 mm over the rollers); END STOP at y 3750
  P  PICK AND PLACE       a portal beam along X at y 3600, z 1750; CARRIAGE (slides X) + Z RAM (slides Z) + VACUUM PAD;
                          picks at (3250, 3600), places at (3900, 3600)
  C  OUTFEED              a short belt x 3650..4500 along +X at y 3600, a 90° roller curve (centre (4500, 4200),
                          middle radius 600) to +Y, then 1300 of rollers along +Y (x 5100); a BIN at its end
  CARTON                  300 x 200 x 150, on the belt at x 150 (the product the user picks)

The numbers the flow logic needs (metres) are in ``LINE``.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)

from fresing_render.demo_model import geom as G  # noqa: E402

GREY = (0.32, 0.36, 0.42)
BLUE = (0.10, 0.28, 0.55)
RUBBER = (0.05, 0.05, 0.05)
STEEL = (0.70, 0.71, 0.72)
YELLOW = (0.95, 0.75, 0.05)
ORANGE = (0.92, 0.42, 0.08)
CARD = (0.72, 0.55, 0.36)
TOP = 800.0
R = 25.0

LINE = {  # metres, for the flow logic
    "top": 0.800,
    "spawn_x": 0.150,
    "transfer": (3.250, 0.0),
    "b_x": 3.250, "b_start_y": 0.450, "stop_y": 3.250, "pick_y": 3.600,
    "place": (3.900, 3.600),
    "c_straight_end_x": 4.500, "curve_centre": (4.500, 4.200), "curve_r": 0.600,
    "c_end_y": 5.500, "bin_y": 5.750,
    "carton": (0.300, 0.200, 0.150),
    "gantry_z_up": 1.300,          # the pad's face when up
}


def legs(xs, ys, z1=TOP - 60):
    out = []
    for x in xs:
        for y in ys:
            out.append(G.box(x - 30, y - 30, 0, 60, 60, z1))
    return out


def belt_loop(x0, x1, y0, y1, along="x"):
    """A closed belt round two drums (r R at the ends, top at TOP, 4 mm thick)."""
    zc = TOP - R
    if along == "x":
        outer = G.fuse(G.box(x0, y0, zc - R, x1 - x0, y1 - y0, 2 * R),
                       G.cyl(R, y1 - y0, (x0, y0, zc), (0, 1, 0)), G.cyl(R, y1 - y0, (x1, y0, zc), (0, 1, 0)))
        inner = G.fuse(G.box(x0, y0 - 1, zc - R + 4, x1 - x0, y1 - y0 + 2, 2 * R - 8),
                       G.cyl(R - 4, y1 - y0 + 2, (x0, y0 - 1, zc), (0, 1, 0)),
                       G.cyl(R - 4, y1 - y0 + 2, (x1, y0 - 1, zc), (0, 1, 0)))
    else:
        outer = G.fuse(G.box(x0, y0, zc - R, x1 - x0, y1 - y0, 2 * R),
                       G.cyl(R, x1 - x0, (x0, y0, zc), (1, 0, 0)), G.cyl(R, x1 - x0, (x0, y1, zc), (1, 0, 0)))
        inner = G.fuse(G.box(x0 - 1, y0, zc - R + 4, x1 - x0 + 2, y1 - y0, 2 * R - 8),
                       G.cyl(R - 4, x1 - x0 + 2, (x0 - 1, y0, zc), (1, 0, 0)),
                       G.cyl(R - 4, x1 - x0 + 2, (x0 - 1, y1, zc), (1, 0, 0)))
    return G.cut(outer, inner)


def belt_a():
    asm = G.Asm("BELT CONVEYOR.ASM")
    frame = G.fuse(G.box(-60, -270, TOP - 110, 3120, 20, 120), G.box(-60, 250, TOP - 110, 3120, 20, 120),
                   *legs((100, 1500, 2900), (-260, 260)),
                   G.box(70, -260, 300, 60, 520, 50), G.box(2870, -260, 300, 60, 520, 50))
    asm.add(G.Part("BELT FRAME", frame, GREY))
    asm.add(G.Part("BELT", belt_loop(0, 3000, -230, 230), RUBBER))
    drum = G.Part("DRUM", G.cyl(R - 4, 500, (0, -250, 0), (0, 1, 0)), STEEL)
    asm.add(drum, G.T(0, 0, TOP - R))
    asm.add(drum, G.T(3000, 0, TOP - R))
    motor = G.fuse(G.cyl(70, 260, (3000, -290, TOP - R), (0, -1, 0)), G.box(2930, -560, TOP - R - 70, 140, 40, 140))
    asm.add(G.Part("GEAR MOTOR", motor, BLUE))
    return asm


def transfer():
    asm = G.Asm("TRANSFER.ASM")
    frame = G.fuse(G.box(3000, -270, TOP - 110, 500, 20, 120), G.box(3000, 250, TOP - 110, 500, 20, 90),
                   *legs((3050, 3450), (-260, 260)),
                   G.box(3030, -260, 300, 40, 520, 40), G.box(3430, -260, 300, 40, 520, 40))
    asm.add(G.Part("TRANSFER FRAME", frame, GREY))
    roller = G.Part("TRANSFER ROLLER", G.cyl(R, 500, (0, -250, 0), (0, 1, 0)), STEEL)
    for k in range(5):
        asm.add(roller, G.T(3050 + 100 * k, 0, TOP - R))
    lift = G.Asm("TRANSFER LIFT.ASM")
    strip = G.Part("TRANSFER STRIP", belt_loop(-10, 10, -240, 240, along="y"), RUBBER)
    for k in range(4):
        lift.add(strip, G.T(3100 + 100 * k, 0, -10))          # tops 10 mm under the rollers (down)
    lift.add(G.Part("LIFT BEAM", G.fuse(G.box(3080, -60, TOP - 110, 340, 120, 40),
                                        G.box(3230, -20, 500, 40, 40, 190)), YELLOW))
    asm.add(lift)
    return asm


def rollers_b():
    asm = G.Asm("ROLLER CONVEYOR.ASM")
    frame = G.fuse(G.box(2980, 250, TOP - 110, 20, 3520, 130), G.box(3500, 250, TOP - 110, 20, 3520, 130),
                   *legs((2990, 3510), (600, 2000, 3600)),
                   *[G.box(2980, y - 20, 400, 540, 40, 40) for y in (600, 2000, 3600)],
                   G.box(3000, 3740, TOP - 10, 500, 20, 110))         # the END STOP plate, part of the frame
    asm.add(G.Part("ROLLER FRAME", frame, GREY))
    roller = G.Part("ROLLER", G.cyl(R, 480, (-240, 0, 0), (1, 0, 0)), STEEL)
    for k in range(35):
        asm.add(roller, G.T(3250, 300 + 100 * k, TOP - R))
    asm.add(G.Part("STOPPER BODY", G.box(3205, 3230, 560, 90, 40, 150), BLUE))
    st = G.Asm("STOPPER.ASM")
    st.add(G.Part("STOPPER PIN", G.box(3215, 3235, 700, 70, 30, 140), YELLOW))   # up: its top at TOP + 40
    asm.add(st)
    return asm


def gantry():
    asm = G.Asm("PICK AND PLACE.ASM")
    col = lambda x: G.fuse(G.box(x - 50, 3150, 0, 100, 100, 1850),  # noqa: E731
                           G.box(x - 50, 3150, 1800, 100, 500, 60))
    frame = G.fuse(col(2880), col(4250), G.box(2830, 3570, 1860, 1470, 60, 120))
    asm.add(G.Part("PORTAL", frame, GREY))
    car = G.Asm("CARRIAGE.ASM")
    car.add(G.Part("CARRIAGE", G.fuse(G.box(3170, 3530, 1840, 160, 140, 180), G.box(3200, 3500, 1640, 100, 30, 240)),
                   ORANGE))
    ram = G.Asm("Z RAM.ASM")
    ram.add(G.Part("Z RAM", G.box(3225, 3575, 1320, 50, 50, 560), STEEL))
    ram.add(G.Part("VACUUM PAD", G.fuse(G.box(3150, 3525, 1300, 200, 150, 15), G.box(3215, 3565, 1315, 70, 70, 10)),
                   RUBBER))
    car.add(ram)
    asm.add(car)
    return asm


def outfeed():
    asm = G.Asm("OUTFEED.ASM")
    cx, cy, rm = 4500.0, 4200.0, 600.0
    ri, ro = rm - 250, rm + 250
    parts = [G.box(3650, 3330, TOP - 110, 860, 20, 120), G.box(3650, 3850, TOP - 110, 860, 20, 120),
             *legs((3700, 4450), (3340, 3860)),
             G.box(4830, 4190, TOP - 110, 20, 1310, 120), G.box(5350, 4190, TOP - 110, 20, 1310, 120),
             *legs((4840, 5360), (4800, 5450)),
             *[G.box(x - 20, 3320, 300, 40, 560, 40) for x in (3700, 4450)],
             *[G.box(4820, y - 20, 300, 560, 40, 40) for y in (4800, 5450)]]
    for r, w in ((ri - 20, 20), (ro, 20)):                            # curved side rails: rings, a quarter each
        ring = G.cut(G.cyl(r + w, 120, (cx, cy, TOP - 110)), G.cyl(r, 122, (cx, cy, TOP - 111)))
        quarter = G.box(cx, cy - ro - 50, TOP - 120, ro + 100, ro + 50, 140)
        parts.append(G.common(ring, quarter))
    a45 = math.radians(-45)
    parts += legs((cx + (ro + 10) * math.cos(a45),), (cy + (ro + 10) * math.sin(a45),))
    asm.add(G.Part("OUTFEED FRAME", G.fuse(*parts), GREY))
    asm.add(G.Part("OUTFEED BELT", belt_loop(3650, 4500, 3370, 3830), RUBBER))
    croller = G.Part("CURVE ROLLER", G.cone(R - 6, R + 6, ro - ri - 20, (0, 0, 0), (1, 0, 0)), STEEL)
    for k in range(9):
        a = math.radians(-90 + 10 + 70 * k / 8)
        M = G.T(cx + (ri + 10) * math.cos(a), cy + (ri + 10) * math.sin(a), TOP - R) @ G.Rot((0, 0, 1), math.degrees(a))
        asm.add(croller, M)
    roller = G.Part("OUTFEED ROLLER", G.cyl(R, 480, (-240, 0, 0), (1, 0, 0)), STEEL)
    for k in range(13):
        asm.add(roller, G.T(5100, 4250 + 100 * k, TOP - R))
    b = G.cut(G.box(4800, 5560, 0, 600, 500, 650), G.box(4820, 5580, 20, 560, 460, 640))
    asm.add(G.Part("BIN", b, BLUE))
    return asm


def build():
    root = G.Asm("TEST CONVEYOR LINE")
    root.add(belt_a())
    root.add(transfer())
    root.add(rollers_b())
    root.add(gantry())
    root.add(outfeed())
    L, W, H = (v * 1000 for v in LINE["carton"])
    root.add(G.Part("CARTON", G.box(150 - L / 2, -W / 2, TOP, L, W, H), CARD))
    return root


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "test_conveyor.step")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    root = build()
    G.write_step(root, out)
    print(out, G.count_parts(root), "parts")
