"""Write the test model of "Use this set-up on…" as a STEP assembly (task 0769; generic, invented – no real ship).

    python tools/make_test_same_parts.py out.step   TEST.SAME PARTS (tests/data/test_same_parts.step, copy in
                                                    fresing_render/data/)
    python tools/make_test_same_parts.py many out.step   TEST.SAME MANY (tests/data/test_same_many.step, task 0835c)
    python tools/make_test_same_parts.py numbers    prints NUMBERS

A work deck with four identical winches and six identical deck rollers, as a ship has several of the same winch or
roller. One winch and one roller are set up by hand in the tests (``blender/same_setup.set_up_test_model``); "Use this
set-up on…" puts that set-up onto the others. A fifth winch has the same name but a longer motor: it must be named as
"not the same", never set up.

mm, Z up. Every part is one solid; a sub-assembly that appears several times is ONE node in the file placed several
times (as a CAD program writes copies of a sub-assembly), so the copies share their shapes.

  DECK              a plate x 0..24000, y 0..10000, z -200..0, grey
  WINCH.ASM (4 x)   instances WINCH 1 … WINCH 4, each at its own place and turn about Z (0°, 90°, 180°, 33°):
    WINCH FRAME     a base plate 1600 x 1000 x 60 with two cheeks (x ±700..±760, z 60..900), yellow
    WINCH DRUM      a barrel Ø500 x 1100 along X with flanges Ø800 x 40 at its ends, its axis at (0, 0, 600), steel
    WINCH MOTOR     a cylinder Ø300 x 300 along X on the outside of the +X cheek (x 760..1060), axis (·, 0, 600), blue
    BRAKE LEVER     a bar 60 x 60 x 560 standing on a pin along X at (-640, 420, 200), dark
    BOLT (4 x)      identical bolts (a cylinder Ø40 x 80) at the base plate's corners, dark
  ROLLER.ASM (6 x)  instances ROLLER 1 … ROLLER 6 along y = 7000, x = 2000 + 3000 k (ROLLER 4 turned 180°):
    ROLLER STAND    a foot 800 x 720 x 40 with two cheeks (y ±330..±360, z 40..500), grey
    DECK ROLLER     a cylinder Ø300 x 600 along Y, its axis at (0, 0, 400), steel
  WINCH.ASM (odd)   instance WINCH 5 at (22500, 7000), turned 90°: the same name and parts but its motor is 500 long
                    (``WINCH MOTOR``, another shape): "not the same"
  CAROUSEL.ASM      task 0787: a turntable at (30000, 5000) on the deck's extension (x 24000..36000):
    TURNTABLE       a disc Ø8000 x 100 (z 550..650), its axis Z through the centre, grey
  SUPPORT.ASM (6 x) task 0787: identical support rollers under the turntable, NO instance names (each is named
                    "SUPPORT.ASM", as a supplier's copies are) – three at radius 2000 (0°, 120°, 240°), three at 3500
                    (60°, 180°, 300°); each turned so its roller's axis points out from the centre, the one at 180°
                    turned round (its axis points in):
    SUPPORT STAND   a foot 500 x 300 x 30 with two cheeks (x ±220..±250, z 30..450), grey
    SUPPORT ROLLER  a cylinder Ø240 x 400 along X, its axis at (0, 0, 430): its top touches the turntable, steel

TEST.SAME MANY: 15 round tables 1500 apart along X, each with four identical clamps at 0°, 90°, 180° and 270° (instances
CLAMP 01 … CLAMP 60). One pusher along X works them all: which way a clamp at 90° / 270° is linked to it, its place does
not say – "Use this set-up on…" asks. 59 copies: put on in lots, with the progress and Esc.
  TABLE (15 x)      a disc Ø600 x 50 (z -50..0), grey     PUSHER   a bar 600 x 100 x 50 beside them (y -700), blue
  CLAMP.ASM (60 x)  CLAMP BASE a block 100 x 80 x 50 at x 300..400 (z -50..0); CLAMP SLIDE a bar 120 x 40 x 30 on it
                    (x 260..380, z 0..30), steel
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(HERE)
sys.path.insert(0, ROOT_DIR)

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.SAME PARTS"
GREY, YELLOW, STEEL, BLUE, DARK = (0.3, 0.3, 0.3), (0.976, 0.659, 0.0), (0.55, 0.57, 0.6), (0.075, 0.267, 0.486), \
    (0.13, 0.13, 0.14)
DRUM_AXIS = (0.0, 0.0, 600.0)                 # in the winch's coordinates, along X
LEVER_PIN = (-640.0, 420.0, 200.0)            # along X
ROLLER_AXIS = (0.0, 0.0, 400.0)               # in the roller's coordinates, along Y
ROLLER_R = 150.0
WINCHES = {"WINCH 1": (2000.0, 2000.0, 0.0), "WINCH 2": (7000.0, 2500.0, 90.0), "WINCH 3": (12000.0, 2000.0, 180.0),
           "WINCH 4": (17500.0, 3000.0, 33.0)}
ODD = {"WINCH 5": (22500.0, 7000.0, 90.0)}
CAROUSEL = (30000.0, 5000.0)                  # task 0787: the turntable's centre
SUPPORT_R = 120.0                             # the support roller's radius
SUPPORT_AXIS = (0.0, 0.0, 430.0)              # in the support's coordinates, along X
SUPPORTS = [(2000.0, 0.0, False), (2000.0, 120.0, False), (2000.0, 240.0, False), (3500.0, 60.0, False),
            (3500.0, 180.0, True), (3500.0, 300.0, False)]   # radius, angle, turned round
ROLLERS = {f"ROLLER {k + 1}": (2000.0 + 3000.0 * k, 7000.0, 180.0 if k == 3 else 0.0) for k in range(6)}
NUMBERS = {"root": ROOT, "drum_axis": DRUM_AXIS, "lever_pin": LEVER_PIN, "roller_axis": ROLLER_AXIS,
           "roller_r": ROLLER_R, "winches": WINCHES, "odd": ODD, "rollers": ROLLERS, "carousel": CAROUSEL,
           "support_r": SUPPORT_R, "support_axis": SUPPORT_AXIS, "supports": SUPPORTS}


def winch(motor_len: float = 300.0) -> G.Asm:
    a = G.Asm("WINCH.ASM")
    frame = G.fuse(G.box(-800, -500, 0, 1600, 1000, 60), G.box(-760, -350, 60, 60, 700, 840),
                   G.box(700, -350, 60, 60, 700, 840))
    a.add(G.Part("WINCH FRAME", frame, YELLOW))
    drum = G.fuse(G.cyl(250.0, 1100.0, (-550.0, 0.0, 600.0), (1, 0, 0)),
                  G.cyl(400.0, 40.0, (-590.0, 0.0, 600.0), (1, 0, 0)),
                  G.cyl(400.0, 40.0, (550.0, 0.0, 600.0), (1, 0, 0)))
    a.add(G.Part("WINCH DRUM", drum, STEEL))
    a.add(G.Part("WINCH MOTOR", G.cyl(150.0, motor_len, (760.0, 0.0, 600.0), (1, 0, 0)), BLUE))
    a.add(G.Part("BRAKE LEVER", G.box(LEVER_PIN[0] - 30, LEVER_PIN[1] - 30, LEVER_PIN[2] - 30, 60, 60, 560), DARK))
    bolt = G.Part("BOLT", G.cyl(20.0, 80.0, (0.0, 0.0, 0.0)), DARK)
    for x, y in ((-720, -420), (720, -420), (-720, 420), (720, 420)):
        a.add(bolt, G.T(x, y, 20.0))
    return a


def roller() -> G.Asm:
    a = G.Asm("ROLLER.ASM")
    stand = G.fuse(G.box(-400, -360, 0, 800, 720, 40), G.box(-60, -360, 40, 120, 30, 460),
                   G.box(-60, 330, 40, 120, 30, 460))
    a.add(G.Part("ROLLER STAND", stand, GREY))
    a.add(G.Part("DECK ROLLER", G.cyl(ROLLER_R, 600.0, (0.0, -300.0, 400.0), (0, 1, 0)), STEEL))
    return a


def support() -> G.Asm:
    a = G.Asm("SUPPORT.ASM")
    stand = G.fuse(G.box(-250, -150, 0, 500, 300, 30), G.box(-250, -60, 30, 30, 120, 420),
                   G.box(220, -60, 30, 30, 120, 420))
    a.add(G.Part("SUPPORT STAND", stand, GREY))
    a.add(G.Part("SUPPORT ROLLER", G.cyl(SUPPORT_R, 400.0, (-200.0, 0.0, SUPPORT_AXIS[2]), (1, 0, 0)), STEEL))
    return a


def carousel() -> G.Asm:
    a = G.Asm("CAROUSEL.ASM")
    a.add(G.Part("TURNTABLE", G.cyl(4000.0, 100.0, (0.0, 0.0, SUPPORT_AXIS[2] + SUPPORT_R)), GREY))
    return a


def model() -> G.Asm:
    root = G.Asm(ROOT)
    root.add(G.Part("DECK", G.box(0, 0, -200, 36000, 10000, 200), GREY))
    w = winch()
    for name, (x, y, turn) in WINCHES.items():
        root.add(w, G.T(x, y, 0.0) @ G.Rot((0, 0, 1), turn), instance=name)
    r = roller()
    for name, (x, y, turn) in ROLLERS.items():
        root.add(r, G.T(x, y, 0.0) @ G.Rot((0, 0, 1), turn), instance=name)
    odd = winch(motor_len=500.0)
    for name, (x, y, turn) in ODD.items():
        root.add(odd, G.T(x, y, 0.0) @ G.Rot((0, 0, 1), turn), instance=name)
    root.add(carousel(), G.T(CAROUSEL[0], CAROUSEL[1], 0.0), instance="CAROUSEL")
    sp = support()
    for rad, ang, back in SUPPORTS:
        a = np.radians(ang)
        root.add(sp, G.T(CAROUSEL[0] + rad * np.cos(a), CAROUSEL[1] + rad * np.sin(a), 0.0)
                 @ G.Rot((0, 0, 1), ang + (180.0 if back else 0.0)))
    return root


def many() -> G.Asm:
    """Task 0835c: 60 clamps (see the top)."""
    root = G.Asm("TEST.SAME MANY")
    table = G.Part("TABLE", G.cyl(300.0, 50.0, (0.0, 0.0, -50.0)), GREY)
    root.add(G.Part("PUSHER", G.box(-300.0, -750.0, -50.0, 600.0, 100.0, 50.0), BLUE))
    a = G.Asm("CLAMP.ASM")
    a.add(G.Part("CLAMP BASE", G.box(300.0, -40.0, -50.0, 100.0, 80.0, 50.0), GREY))
    a.add(G.Part("CLAMP SLIDE", G.box(260.0, -20.0, 0.0, 120.0, 40.0, 30.0), STEEL))
    for t in range(15):
        at = G.T(1500.0 * t, 0.0, 0.0)
        root.add(table, at)
        for k in range(4):
            root.add(a, at @ G.Rot((0, 0, 1), 90.0 * k), instance=f"CLAMP {4 * t + k + 1:02d}")
    return root


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "numbers":
        print(json.dumps(NUMBERS, indent=1))
        return 0
    if argv[0] == "many":
        G.write_step(many(), argv[1])
        return 0
    G.write_step(model(), argv[0])
    return 0


if __name__ == "__main__":
    np.set_printoptions(suppress=True)
    sys.exit(main(sys.argv[1:]))
