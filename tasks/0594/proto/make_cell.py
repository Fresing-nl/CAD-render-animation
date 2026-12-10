"""Task 0594 prototype (branch only, never in the app): an invented automated cell as one STEP assembly.

Nothing of a real machine or maker; all sizes in mm, Z up, the floor at z 0.

TEST.CELL
  TEST.MILL.ENCLOSED  the enclosed test mill of tools/make_test_mill_cabinet.py (the VMC of make_test_mill.py, raised
                      900), with:  its head 450 higher than the plain mill in the CAD pose (the robot loads under it);
                      a plain END MILL D10 + TOOL HOLDER in the spindle (tip at z 1360); a VISE on the table, off the
                      spindle's axis at x -250 (BASE + FIXED JAW on the table, VISE JAW.ASM slides along +y to close,
                      12 mm); a hidden-free VISE ZERO mark is not needed: the work zero is a point on the vise;
                      both SLIDING DOORs drawn OPEN (left at -350, right at +350): the joint closes them.
  PEDESTAL + ROBOT    task 0591's invented 6-axis arm (tasks/0591/proto/make_robot.py) on a 600 mm pedestal at
                      (0, -1350), turned so that A1 = 0 faces the mill (+y)
  INFEED              a belt conveyor along x from -2600 to -760 (top z 850) with a low END STOP at its end
  OUTFEED             the same from 760 to 2600, its end stop at 2600
  RAW BLOCK 1 / 2     80 x 80 x 60 aluminium blocks lying on the infeed (centres x -1600 and -2400, y -1350)

usage: ~/venv/bin/python make_cell.py out.step
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tasks", "0591", "proto"))
import make_robot as R  # noqa: E402
R.FOOT = 0.0                                   # the robot's base frame at its foot (placed on the pedestal below)
import make_test_mill as mill  # noqa: E402
import make_test_mill_cabinet as cab  # noqa: E402
from machine_parts import (ALU, DARK, GREY, RAIL_STEEL, SCREEN, ENCLOSURE_GREY, asm, g, part,  # noqa: E402
                           write)

# ---- the layout (world mm) ----
ROBOT_XY = (0.0, -1350.0)
PED = 600.0                    # the pedestal's top: the robot's foot
BELT_Y = -1350.0
BELT_TOP = 850.0
IN_X = (-2600.0, -760.0)
OUT_X = (760.0, 2600.0)
BLOCK = (80.0, 80.0, 60.0)
STARTS = (-1600.0, -2400.0)    # the raw blocks' centres on the infeed in the CAD pose
HEAD_UP = 450.0                # the head above the plain mill's CAD pose
TIP = 10.0                     # the end mill's tip in the head's coordinates (before HEAD_UP)
VISE_X = -250.0                # the vise's centre on the table (mill coordinates; y 0)
VISE_FLOOR = 60.0              # the block sits on the vise's floor (mill z; the table's top is 30)
JAW_TOP = 80.0
JAW_OPEN = 12.0                # the moving jaw's gap to the block when open
DOOR_OPEN = cab.DOOR_OPEN      # 350
END_STOP_H = 20.0


def tip_world():
    return np.array([0.0, 0.0, TIP + HEAD_UP + cab.RAISE])


def vise_top_world():
    """The block's top centre in the vise with the mill at its CAD pose (= the load pose) – the work zero."""
    return np.array([VISE_X, 0.0, VISE_FLOOR + BLOCK[2] + cab.RAISE])


def robroot():
    """The robot's base frame in the world (mm): at the pedestal's top, x towards the mill."""
    return g.T(ROBOT_XY[0], ROBOT_XY[1], PED) @ g.Rot((0, 0, 1), 90.0)


def vise_parts():
    x0, x1 = VISE_X - 80.0, VISE_X + 80.0
    base = g.fuse(g.box(x0, -70.0, mill.TABLE_TOP, 160.0, 140.0, VISE_FLOOR - mill.TABLE_TOP),
                  g.box(x0 + 10, 40.0, VISE_FLOOR, 140.0, 30.0, 1.0))
    fixed = g.box(x0, 40.0, VISE_FLOOR, 160.0, 25.0, JAW_TOP - VISE_FLOOR)
    screw = g.cyl(10.0, 80.0, (VISE_X, -150.0, 45.0), (0, 1, 0))
    jaw = g.fuse(g.box(x0, -40.0 - JAW_OPEN - 25.0, VISE_FLOOR, 160.0, 25.0, JAW_TOP - VISE_FLOOR),
                 g.box(VISE_X - 20, -40.0 - JAW_OPEN - 70.0, 35.0, 40.0, 55.0, 30.0))
    handle = g.fuse(g.cyl(12.0, 30.0, (VISE_X, -40.0 - JAW_OPEN - 100.0, 47.0), (0, 1, 0)),
                    g.cyl(5.0, 120.0, (VISE_X - 60.0, -40.0 - JAW_OPEN - 88.0, 47.0), (1, 0, 0)))
    del screw
    return base, fixed, jaw, handle


def the_mill():
    tool = part("END MILL D10", g.cyl(5.0, 60.0, (0, 0, TIP)), (0.75, 0.76, 0.78))
    holder = part("TOOL HOLDER", g.fuse(g.cyl(16.0, 25.0, (0, 0, TIP + 60.0)),
                                        g.cone(16.0, 31.75, 35.0, (0, 0, TIP + 85.0)),
                                        g.cyl(31.75, mill.NOSE - TIP - 120.0, (0, 0, TIP + 120.0))),
                  (0.45, 0.46, 0.5))
    base, fixed, jaw, handle = vise_parts()
    vise_b = part("VISE BASE", base, (0.18, 0.32, 0.55))
    vise_f = part("VISE FIXED JAW", fixed, (0.62, 0.63, 0.66))
    jaw_asm = asm("VISE JAW.ASM", part("VISE JAW", jaw, (0.62, 0.63, 0.66)), part("VISE HANDLE", handle, DARK))
    m = mill.machine("TEST.MILL", None, None, mill.STOCK, [(tool, (0, 0, 0)), (holder, (0, 0, 0))],
                     extra_table=(vise_b, vise_f, jaw_asm), clamps=False, head_up=HEAD_UP)
    right, left = cab.doors()
    return asm("TEST.MILL.ENCLOSED", part("ENCLOSURE", cab.enclosure(), ENCLOSURE_GREY),
               part("DOOR RAIL", cab.door_rail(), RAIL_STEEL),
               (asm("DOOR L.ASM", part("SLIDING DOOR", left, DARK)), (-DOOR_OPEN, 0.0, 0.0)),
               (asm("DOOR R.ASM", part("SLIDING DOOR RIGHT", right, DARK)), (DOOR_OPEN, 0.0, 0.0)),
               part("CONTROL PANEL", cab.control_panel(), SCREEN),
               part("WORK LIGHT", cab.work_light(), (0.9, 0.9, 0.85)), (m, (0.0, 0.0, cab.RAISE)))


def belt(name, x0, x1, stop_at_end):
    """A plain belt conveyor along x: frame, belt, end drums, legs, a motor; a low end stop at the far end."""
    y = BELT_Y
    rails = g.fuse(*[g.box(x0, y + s * 130.0 - 10.0, BELT_TOP - 70.0, x1 - x0, 20.0, 80.0) for s in (-1, 1)])
    legs = [g.box(x, y + s * 130.0 - 20.0, 0.0, 40.0, 40.0, BELT_TOP - 70.0)
            for x in (x0 + 40.0, (x0 + x1) / 2 - 20.0, x1 - 80.0) for s in (-1, 1)]
    feet = [g.box(x - 20.0, y - 170.0, 0.0, 80.0, 340.0, 15.0) for x in (x0 + 40.0, (x0 + x1) / 2 - 20.0, x1 - 80.0)]
    frame = g.fuse(rails, *legs, *feet)
    belt_s = g.box(x0 + 30.0, y - 110.0, BELT_TOP - 20.0, x1 - x0 - 60.0, 220.0, 20.0)
    drums = [g.cyl(28.0, 220.0, (x, y - 110.0, BELT_TOP - 28.0), (0, 1, 0)) for x in (x0 + 32.0, x1 - 32.0)]
    motor = g.fuse(g.box(x0 + 60.0, y + 140.0, BELT_TOP - 160.0, 160.0, 120.0, 110.0),
                   g.cyl(45.0, 150.0, (x0 + 140.0, y + 260.0, BELT_TOP - 105.0), (0, 1, 0)))
    xs = x1 if stop_at_end else x0
    stop = g.box(xs - (10.0 if stop_at_end else 0.0), y - 100.0, BELT_TOP, 10.0, 200.0, END_STOP_H)
    return asm(name, part(f"{name} FRAME", frame, GREY), part(f"{name} BELT", belt_s, (0.08, 0.08, 0.09)),
               part(f"{name} DRUM A", drums[0], RAIL_STEEL), part(f"{name} DRUM B", drums[1], RAIL_STEEL),
               part(f"{name} MOTOR", motor, (0.18, 0.32, 0.55)),
               part(f"{name} END STOP", stop, (0.95, 0.75, 0.1)))


def the_robot():
    P = R.robot_parts()
    fx, az = P["fx"], P["az"]
    finger_l = asm("FINGER L.ASM", part("FINGER L", R.finger(fx, az, +1), R.GRIP))
    finger_r = asm("FINGER R.ASM", part("FINGER R", R.finger(fx, az, -1), R.GRIP))
    a6 = asm("A6.ASM", part("A6 FLANGE", P["flange"], (0.7, 0.7, 0.72)), part("GRIPPER BODY", P["gripper"], R.GRIP),
             finger_l, finger_r)
    a5 = asm("A5.ASM", part("A5 WRIST", P["wrist"], R.BODY), a6)
    a4 = asm("A4.ASM", part("A4 FOREARM", P["forearm"], R.BODY), a5)
    a3 = asm("A3.ASM", part("A3 ELBOW", P["elbow"], R.BODY), part("A3 MOTOR", P["a3_motor"], R.MOTOR), a4)
    a2 = asm("A2.ASM", part("A2 UPPER ARM", P["upper"], R.BODY), part("A2 MOTOR", P["a2_motor"], R.MOTOR), a3)
    a1 = asm("A1.ASM", part("A1 TURNTABLE", P["turntable"], R.BODY), part("A1 MOTOR", P["a1_motor"], R.MOTOR), a2)
    return asm("ROBOT", part("ROBOT BASE", P["base"], R.MOTOR), a1)


def model():
    bx, by, bz = BLOCK
    blocks = [part(f"RAW BLOCK {k + 1}", g.box(x - bx / 2, BELT_Y - by / 2, BELT_TOP, bx, by, bz), ALU)
              for k, x in enumerate(STARTS)]
    ped = part("PEDESTAL", g.fuse(g.box(ROBOT_XY[0] - 250, ROBOT_XY[1] - 250, 0.0, 500.0, 500.0, 20.0),
                                  g.box(ROBOT_XY[0] - 200, ROBOT_XY[1] - 200, 20.0, 400.0, 400.0, PED - 40.0),
                                  g.box(ROBOT_XY[0] - 240, ROBOT_XY[1] - 240, PED - 20.0, 480.0, 480.0, 20.0)),
               (0.95, 0.75, 0.1))
    fence = part("SAFETY FENCE", g.fuse(*[g.box(x, -2250.0, 0.0, 40.0, 40.0, 1800.0) for x in (-2900.0, -1500.0, 0.0,
                                                                                              1500.0, 2900.0)],
                                        g.box(-2900.0, -2250.0, 1760.0, 5840.0, 40.0, 40.0)), (0.95, 0.75, 0.1))
    return asm("TEST.CELL", the_mill(), ped, (the_robot(), robroot()), belt("INFEED", *IN_X, True),
               belt("OUTFEED", *OUT_X, True), *blocks, fence)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "test_cell.step"
    write(model(), out)
    print("written", out)
