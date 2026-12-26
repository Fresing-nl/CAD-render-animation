"""Task 0591 prototype (branch only): "teach" the invented cell's points and write a KRL-like program (.src + .dat).

Like a robot programmer at the pendant: each point is reached from the one before with the nearest of the arm's 8
answers, and the point is stored with the arm's configuration (S) and the turn of each axis (T) – so the reader can
land in exactly the same pose. Invented numbers only.

usage: ~/venv/bin/python make_program.py <folder>
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import krl  # noqa: E402
import make_robot as M  # noqa: E402
import robot_kin as K  # noqa: E402

BASE1 = (0.0, M.PICK[1], M.TABLE_TOP)              # the tables' top line: x along the track, y = 900, z = 750
TOOL1 = (0.0, 0.0, 200.0)                          # the gripper's tool point: 200 mm out of the flange
HOME = dict(A1=90, A2=-20, A3=60, A4=0, A5=50, A6=0, E1=700)
GRIP_Z = 55.0
POINTS = [  # name, x, y, z (base mm), A, B, C, E1
    ("P_ABOVE_A", 700, 0, 300, 0, 0, 180, 700),
    ("P_PICK", 700, 0, GRIP_Z, 0, 0, 180, 700),
    ("P_TRAVEL", 1500, -300, 450, 0, 0, 180, 1500),
    ("P_ABOVE_B", 2300, 0, 300, 0, 0, 180, 2300),
    ("P_PLACE", 2300, 0, GRIP_Z, 0, 0, 180, 2300),
    ("P_ARC_AUX", 2450, -150, 300, 0, 0, 180, 2300),
    ("P_ARC_END", 2300, -300, 300, 30, 0, 180, 2300),
]

SRC = """DEF pick_place( )
  ; invented test cell (task 0591): the gripper takes a block from table A and puts it on table B
  $TOOL = TOOL_DATA[1]
  $BASE = BASE_DATA[1]
  BAS(#VEL_PTP, 60)
  $VEL.CP = 0.6
  $APO.CDIS = 40
  PTP HOME
  PTP P_ABOVE_A
  $VEL.CP = 0.25
  LIN P_PICK
  $OUT[1] = TRUE
  WAIT SEC 0.2
  $VEL.CP = 0.6
  LIN P_ABOVE_A C_DIS
  LIN P_TRAVEL C_DIS
  LIN P_ABOVE_B
  $VEL.CP = 0.25
  LIN P_PLACE
  $OUT[1] = FALSE
  WAIT SEC 0.2
  $VEL.CP = 0.6
  LIN P_ABOVE_B
  CIRC P_ARC_AUX, P_ARC_END
  PTP HOME
END
"""


def frame_text(name, xyz, abc=(0, 0, 0)):
    return f"{name}={{X {xyz[0]:.1f},Y {xyz[1]:.1f},Z {xyz[2]:.1f},A {abc[0]:.1f},B {abc[1]:.1f},C {abc[2]:.1f}}}"


def teach():
    """The .dat text: every point with its S and T as taught from HOME along the program's order."""
    robroot = np.eye(4)
    robroot[2, 3] = M.FOOT
    tool = krl.pose(TOOL1, np.eye(3))
    base = krl.pose(BASE1, np.eye(3))
    q = np.radians([HOME[f"A{i}"] for i in range(1, 7)])
    lines = ["DEFDAT pick_place", frame_text("TOOL_DATA[1]", TOOL1), frame_text("BASE_DATA[1]", BASE1),
             "DECL E6AXIS HOME={" + ",".join(f"A{i} {HOME[f'A{i}']:.1f}" for i in range(1, 7)) + f",E1 {HOME['E1']:.1f}}}"]
    taught = {}
    for name, x, y, z, a, b, c, e1 in POINTS:
        Tw = base @ krl.pose((x, y, z), K.abc_to_matrix(a, b, c))
        foot = robroot.copy()
        foot[0, 3] += e1
        Tf = krl.inv(foot) @ Tw @ krl.inv(tool)
        qq, ok = K.pick(Tf[None], near=q[None])
        if not ok[0]:
            raise SystemExit(f"{name} cannot be reached")
        q = qq[0]
        back, down, flip = (int(v) for v in K.config(q))
        s = back | (down << 1) | (flip << 2)
        t = sum(1 << i for i in range(6) if q[i] < 0)
        taught[name] = q
        lines.append(f"DECL E6POS {name}={{X {x:.1f},Y {y:.1f},Z {z:.1f},A {a:.1f},B {b:.1f},C {c:.1f},"
                     f"S 'B{s:03b}',T 'B{t:06b}',E1 {e1:.1f}}}")
    lines.append("ENDDAT")
    return "\n".join(lines) + "\n", taught


def main(folder):
    os.makedirs(folder, exist_ok=True)
    dat, taught = teach()
    with open(os.path.join(folder, "pick_place.src"), "w") as f:
        f.write(SRC)
    with open(os.path.join(folder, "pick_place.dat"), "w") as f:
        f.write(dat)
    for k, q in taught.items():
        print(k, np.degrees(q).round(1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "program"))
