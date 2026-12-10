"""Task 0594 prototype (branch only): the robot's routines in the invented cell, as KRL-like programs (task 0591's
reader and planner, ``tasks/0591/proto/krl.py``), taught like 0591's ``make_program.py``.

The cell program (``cell.py``) runs them one after the other and puts its waits between them: a robot program in a
real cell has the same waits as ``WAIT FOR $IN[n]`` lines; here the cell's solver owns them, so every routine is a
plain list of moves the planner can time.

Routines (world mm; BASE = the world, TOOL 1 = 212 mm out of the flange, between the finger tips' upper part):
  PICK_IN    from HOME: above the infeed's stop, down, close (takes the block), up, to the door
  LOAD_A     from the door: into the mill over the vise, down (the block now in the open vise)
  LOAD_B     open (the vise holds it now), up, out to the door, HOME
  UNLOAD_A   from HOME: to the door, into the mill, down, close (takes the cut block)
  UNLOAD_B   up, out to the door
  PLACE_OUT  over the outfeed's start, down, open (gives the block to the outfeed), up
  HOME_OUT   from over the outfeed back to HOME
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tasks", "0591", "proto"))
sys.path.insert(0, HERE)
import krl  # noqa: E402
import make_cell as C  # noqa: E402
import robot_kin as K  # noqa: E402

TOOL1 = (0.0, 0.0, 212.0)
GRIP_DEPTH = 15.0                  # the tool point this far below the block's top: the fingers hold its top 35 mm
IN_X = C.IN_X[1] - 2.0 - C.BLOCK[0] / 2          # the block's centre at the infeed's end stop
OUT_X = C.OUT_X[0] + 100.0                        # where the robot sets the block down on the outfeed
TOP_BELT = C.BELT_TOP + C.BLOCK[2]
TOP_VISE = float(C.vise_top_world()[2])
ABC = (90.0, 0.0, 180.0)           # the tool points down, the fingers close along the world's x
POINTS = [  # name, x, y, z (world mm)
    ("P_HOME", 0.0, -800.0, 1400.0),
    ("P_IN_UP", IN_X, C.BELT_Y, TOP_BELT + 190.0),
    ("P_IN", IN_X, C.BELT_Y, TOP_BELT - GRIP_DEPTH),
    ("P_DOOR", -150.0, -760.0, 1250.0),
    ("P_VISE_UP", C.VISE_X, 0.0, TOP_VISE + 130.0),
    ("P_VISE", C.VISE_X, 0.0, TOP_VISE - GRIP_DEPTH),
    ("P_OUT_UP", OUT_X, C.BELT_Y, TOP_BELT + 190.0),
    ("P_OUT", OUT_X, C.BELT_Y, TOP_BELT - GRIP_DEPTH + 1.0),   # 1 mm over the belt when the fingers open
]
SEED = np.radians([0.0, -20.0, 50.0, 0.0, 60.0, 0.0])

HEAD = """  $TOOL = TOOL_DATA[1]
  $BASE = BASE_DATA[1]
  BAS(#VEL_PTP, 70)
  $VEL.CP = 0.8
  $APO.CDIS = 30
"""
ROUTINES = {
    "PICK_IN": """PTP P_HOME
  PTP P_IN_UP
  $VEL.CP = 0.3
  LIN P_IN
  $OUT[1] = TRUE
  WAIT SEC 0.2
  LIN P_IN_UP C_DIS
  $VEL.CP = 0.8
  LIN P_DOOR""",
    "LOAD_A": """PTP P_DOOR
  LIN P_VISE_UP
  $VEL.CP = 0.25
  LIN P_VISE""",
    "LOAD_B": """PTP P_VISE
  $OUT[1] = FALSE
  WAIT SEC 0.2
  $VEL.CP = 0.25
  LIN P_VISE_UP
  $VEL.CP = 0.8
  LIN P_DOOR
  PTP P_HOME""",
    "UNLOAD_A": """PTP P_HOME
  PTP P_DOOR
  LIN P_VISE_UP
  $VEL.CP = 0.25
  LIN P_VISE
  $OUT[1] = TRUE
  WAIT SEC 0.2""",
    "UNLOAD_B": """PTP P_VISE
  $VEL.CP = 0.25
  LIN P_VISE_UP
  $VEL.CP = 0.8
  LIN P_DOOR""",
    "PLACE_OUT": """PTP P_DOOR
  PTP P_OUT_UP
  $VEL.CP = 0.3
  LIN P_OUT
  $OUT[1] = FALSE
  WAIT SEC 0.2
  LIN P_OUT_UP""",
    "HOME_OUT": """PTP P_OUT_UP
  PTP P_HOME""",
}


def robroot():
    return C.robroot()


def frame_text(name, xyz, abc=(0, 0, 0)):
    return f"{name}={{X {xyz[0]:.1f},Y {xyz[1]:.1f},Z {xyz[2]:.1f},A {abc[0]:.1f},B {abc[1]:.1f},C {abc[2]:.1f}}}"


def teach():
    """The .dat: every point with its S and T as taught from the seed, in the cell's order."""
    rr = robroot()
    tool = krl.pose(TOOL1, np.eye(3))
    q = SEED.copy()
    lines = ["DEFDAT cell", frame_text("TOOL_DATA[1]", TOOL1), frame_text("BASE_DATA[1]", (0, 0, 0))]
    taught = {}
    for name, x, y, z in POINTS:
        Tw = krl.pose((x, y, z), K.abc_to_matrix(*ABC))
        Tf = krl.inv(rr) @ Tw @ krl.inv(tool)
        qq, ok = K.pick(Tf[None], near=q[None])
        if not ok[0]:
            raise SystemExit(f"{name} cannot be reached")
        q = qq[0]
        back, down, flip = (int(v) for v in K.config(q))
        s = back | (down << 1) | (flip << 2)
        t = sum(1 << i for i in range(6) if q[i] < 0)
        taught[name] = q
        a, b, c = ABC
        lines.append(f"DECL E6POS {name}={{X {x:.1f},Y {y:.1f},Z {z:.1f},A {a:.1f},B {b:.1f},C {c:.1f},"
                     f"S 'B{s:03b}',T 'B{t:06b}',E1 0.0}}")
    lines.append("ENDDAT")
    return "\n".join(lines) + "\n", taught


def src_of(name):
    return f"DEF {name.lower()}( )\n{HEAD}  {ROUTINES[name]}\nEND\n"


def plans(folder=None):
    """{routine: krl.Plan}; writes the program files when ``folder`` is given."""
    dat, taught = teach()
    out = {}
    for name in ROUTINES:
        src = src_of(name)
        if folder:
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, f"{name.lower()}.src"), "w") as f:
                f.write(src)
        out[name] = krl.Plan(src, dat, robroot=robroot())
    if folder:
        with open(os.path.join(folder, "cell.dat"), "w") as f:
            f.write(dat)
    return out, taught


def grip_moments(plan):
    """[(t, closes?)]: the moments the gripper has closed (end of a closing) or starts to open, in the routine."""
    out = []
    for s in plan.segs:
        if s.kind == "GRIP":
            closes = s.grip[1] > s.grip[0]
            out.append((s.t1 if closes else s.t0, closes))
    return out


if __name__ == "__main__":
    ps, taught = plans(os.path.join(HERE, "program"))
    for k, q in taught.items():
        print(f"{k:10s}", np.degrees(q).round(1))
    for k, p in ps.items():
        print(f"{k:10s} {p.duration:6.2f} s  grips {grip_moments(p)}  warnings {p.warnings}")
    names = list(ps)
    for a, b in zip(names, names[1:]):
        qa = ps[a].sample(np.array([ps[a].duration]))[0][0]
        qb = ps[b].sample(np.array([0.0]))[0][0]
        print(f"  {a} -> {b}: joint jump {np.degrees(np.abs(qa - qb)).max():.4f} deg")
