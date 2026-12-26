"""Task 0591 prototype (branch only): an invented robot cell as a STEP assembly, made with the app's model library.

Nothing of a real robot: the arm has the usual industrial layout (``robot_kin.py`` holds its numbers), simple shapes,
a neutral grey-white with dark motors. Every part one solid. All in mm, the CAD pose = every joint at 0 (upper arm up,
forearm and gripper pointing along +x), the robot's foot at x = 0 on the track's carriage.

TEST.ROBOT CELL
  TRACK                    the 7th axis' beam, x -400..3000, top at z 200; two rails on it
  TABLE A / TABLE B        pick and place tables, top z 750, x 450..950 / 2050..2550, y 650..1150
  BLOCK 80x80x100          the part the robot carries, on table A at x 700, y 900
  E1.ASM                   the track carriage (slides along x)
    CARRIAGE               plate z 200..260
    ROBOT BASE             the foot (fixed to the carriage)
    A1.ASM                 turns about z through x = 0
      A1 TURNTABLE  A1 MOTOR
      A2.ASM               turns about y at (150, 0, 450)
        A2 UPPER ARM  A2 MOTOR
        A3.ASM             turns about y at (150, 0, 1150)
          A3 ELBOW  A3 MOTOR
          A4.ASM           turns about x on the line z 1270
            A4 FOREARM
            A5.ASM         turns about y at the wrist centre (910, 0, 1270)
              A5 WRIST
              A6.ASM       turns about x
                A6 FLANGE  GRIPPER BODY
                FINGER L.ASM / FINGER R.ASM   slide along y (20 mm each)
                  FINGER L / FINGER R

usage: ~/venv/bin/python make_robot.py out.step
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, HERE)
from machine_parts import DARK, GREY, RAIL_STEEL, STEEL, asm, g, part, write  # noqa: E402

import robot_kin as K  # noqa: E402

TRACK_TOP = 200.0
FOOT = 260.0                    # the robot's foot on the carriage (world z of the robot's base frame)
BODY = (0.86, 0.87, 0.89)       # a neutral grey-white
MOTOR = (0.2, 0.21, 0.23)
GRIP = (0.35, 0.37, 0.4)
WOOD = (0.62, 0.48, 0.32)
TABLE_TOP = 750.0
BLOCK = (80.0, 80.0, 100.0)
PICK = (700.0, 900.0)
OPEN_GAP = 120.0                # fingers open: 20 mm each side of the block


def ycyl(r, y0, y1, x, z):
    return g.cyl(r, y1 - y0, (x, y0, z), (0, 1, 0))


def xcyl(r, x0, x1, y, z):
    return g.cyl(r, x1 - x0, (x0, y, z), (1, 0, 0))


def robot_parts():
    sx, sz = K.SHOULDER_X, K.SHOULDER_Z + FOOT
    ez = sz + K.UPPER
    az = ez + K.ELBOW_UP
    wx = sx + K.FOREARM
    fx = wx + K.FLANGE
    base = g.fuse(g.box(-210, -210, FOOT - 0, 420, 420, 25), g.cyl(185, 120, (0, 0, FOOT)))
    turntable = g.fuse(g.cyl(170, 110, (0, 0, FOOT + 120)),
                       g.box(-60, -125, FOOT + 200, 290, 250, sz - FOOT - 200),
                       ycyl(135, -125, 125, sx, sz))
    a1_motor = g.cyl(70, 180, (-120, 0, FOOT + 150))
    upper = g.fuse(g.box(sx - 75, 130, sz, 150, 90, K.UPPER), ycyl(125, 130, 220, sx, sz), ycyl(110, 130, 220, sx, ez))
    a2_motor = ycyl(75, -300, -125, sx, sz)
    elbow = g.fuse(ycyl(115, -125, 125, sx, ez), xcyl(100, sx - 230, sx + 380, 0, az),
                   g.box(sx - 330, -110, az - 110, 120, 220, 200), g.box(sx - 60, -95, ez, 140, 190, az - ez))
    a3_motor = ycyl(65, -280, -125, sx, ez)
    forearm = g.fuse(xcyl(82, sx + 380, wx - 70, 0, az),
                     g.box(wx - 90, 58, az - 65, 150, 26, 130), g.box(wx - 90, -84, az - 65, 150, 26, 130),
                     g.box(wx - 110, -84, az - 65, 40, 168, 130))
    wrist = g.fuse(ycyl(62, -56, 56, wx, az), xcyl(58, wx, wx + 72, 0, az))
    flange = g.fuse(xcyl(50, wx + 72, fx - 8, 0, az), xcyl(62, fx - 8, fx, 0, az))
    gripper = g.fuse(g.box(fx, -85, az - 45, 70, 170, 90), g.box(fx + 70, -95, az - 30, 12, 190, 60))
    return dict(base=base, turntable=turntable, a1_motor=a1_motor, upper=upper, a2_motor=a2_motor, elbow=elbow,
                a3_motor=a3_motor, forearm=forearm, wrist=wrist, flange=flange, gripper=gripper,
                fx=fx, az=az)


def finger(fx, az, side):
    y0 = OPEN_GAP / 2
    if side > 0:
        return g.box(fx + 82, y0, az - 25, 150, 22, 50)
    return g.box(fx + 82, -y0 - 22, az - 25, 150, 22, 50)


def table(x0):
    y0 = PICK[1] - 250
    legs = [g.box(x, y, 0, 50, 50, TABLE_TOP - 40) for x in (x0 + 10, x0 + 440) for y in (y0 + 10, y0 + 440)]
    frame = g.box(x0 + 10, y0 + 10, TABLE_TOP - 120, 480, 480, 80)
    return g.fuse(g.box(x0, y0, TABLE_TOP - 40, 500, 500, 40), frame, *legs)


def build(path):
    P = robot_parts()
    fx, az = P["fx"], P["az"]
    finger_l = asm("FINGER L.ASM", part("FINGER L", finger(fx, az, +1), GRIP))
    finger_r = asm("FINGER R.ASM", part("FINGER R", finger(fx, az, -1), GRIP))
    a6 = asm("A6.ASM", part("A6 FLANGE", P["flange"], STEEL), part("GRIPPER BODY", P["gripper"], GRIP),
             finger_l, finger_r)
    a5 = asm("A5.ASM", part("A5 WRIST", P["wrist"], BODY), a6)
    a4 = asm("A4.ASM", part("A4 FOREARM", P["forearm"], BODY), a5)
    a3 = asm("A3.ASM", part("A3 ELBOW", P["elbow"], BODY), part("A3 MOTOR", P["a3_motor"], MOTOR), a4)
    a2 = asm("A2.ASM", part("A2 UPPER ARM", P["upper"], BODY), part("A2 MOTOR", P["a2_motor"], MOTOR), a3)
    a1 = asm("A1.ASM", part("A1 TURNTABLE", P["turntable"], BODY), part("A1 MOTOR", P["a1_motor"], MOTOR), a2)
    carriage = g.fuse(g.box(-320, -300, TRACK_TOP, 640, 600, FOOT - TRACK_TOP),
                      g.box(-320, -330, TRACK_TOP - 70, 640, 30, 130), g.box(-320, 300, TRACK_TOP - 70, 640, 30, 130))
    e1 = asm("E1.ASM", part("CARRIAGE", carriage, DARK), part("ROBOT BASE", P["base"], MOTOR), a1)
    track = g.fuse(g.box(-400, -260, 0, 3400, 520, TRACK_TOP - 20),
                   *[g.box(x, -320, 0, 120, 640, 20) for x in range(-400, 3000, 600)])
    rails = [part(f"TRACK RAIL {k}", g.box(-350, y - 10, TRACK_TOP - 20, 3300, 20, 20), RAIL_STEEL)
             for k, y in ((1, -200.0), (2, 200.0))]
    bx, by, bz = BLOCK
    block = g.box(PICK[0] - bx / 2, PICK[1] - by / 2, TABLE_TOP, bx, by, bz)
    root = asm("TEST.ROBOT CELL", part("TRACK", track, GREY), *rails,
               part("TABLE A", table(450.0), WOOD), part("TABLE B", table(2050.0), WOOD),
               part("BLOCK 80x80x100", block, (0.85, 0.35, 0.1)), e1)
    write(root, path)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "test_robot.step")
    print("written")
