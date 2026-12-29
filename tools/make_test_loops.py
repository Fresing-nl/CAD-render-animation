"""Write the test models of closed rings (task 0857f; generic, invented – no real machine) as STEP assemblies.

    python tools/make_test_loops.py lift out.step     TEST.RING LIFT (tests/data/test_ring_lift.step, copy in
                                                      fresing_render/data/)
    python tools/make_test_loops.py lift_b out.step   its next revision (tests/data/test_ring_lift_b.step): the lever's end of
                                                      the push rod 12 mm further out, the platform's slot 6 mm higher
    python tools/make_test_loops.py swash out.step    TEST.SWASHPLATE (tests/data/test_swashplate.step, copy in
                                                      fresing_render/data/)
    python tools/make_test_loops.py numbers           prints both models' numbers

mm, Z up. Every part is one solid; every sub-assembly holds one part unless named.

TEST.RING LIFT – a scissor lift pushed by a hand lever. The rings: arm B's foot stays in the base's slot, arm A's head
stays in the platform's slot, the push rod (a ball at both ends) keeps lever and arm A a length apart.

  BASE.ASM       BASE       a plate, two lugs for arm A's foot (x -600), two cheeks with a slot along X for arm B's foot
                            (x 240..860), a post for the lever; pins at z 250
  ARM A.ASM      ARM A      two bars (y ±220) from A = (-600, 250) to C = (600, 950), the middle pin, the horn at its foot
  ARM B.ASM      ARM B      two bars (y ±130) from B = (600, 250) to D = (-600, 950), on arm A's middle pin M = (0, 600)
  PLATFORM.ASM   PLATFORM   a deck at z 1020..1060, lugs at D, cheeks with a slot along X for arm A's head
  LEVER.ASM      LEVER      turns about X on the post (y 700, z 780), its ball at LEVER_BALL
  PUSH ROD.ASM   PUSH ROD   a rod Ø24 with a ball Ø44 at both ends, lever -> horn

  Arm A at an angle t (30.26° as drawn): the platform stands at 250 + L sin t, level, right above the base.

TEST.SWASHPLATE – a helicopter's swashplate (study 0808): a ring that tilts on a ball and slides on the mast, a second
ring that turns with the rotor on top of it, four pitch links to four blades, a scissor that takes the second ring along,
a pin that keeps the first one from turning, three actuators under it.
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

LIFT, SWASH = "TEST.RING LIFT", "TEST.SWASHPLATE"
GREY, DARK, STEEL, BLUE, ORANGE, GREEN, WHITE, YELLOW = (
    (0.3, 0.3, 0.3), (0.13, 0.13, 0.14), (0.55, 0.57, 0.6), (0.075, 0.267, 0.486), (0.85, 0.36, 0.08), (0.28, 0.61, 0.16),
    (0.86, 0.87, 0.87), (0.9, 0.68, 0.08))

# --- the lift ---
A, B, C, D, M = ((-600.0, 0.0, 250.0), (600.0, 0.0, 250.0), (600.0, 0.0, 950.0), (-600.0, 0.0, 950.0), (0.0, 0.0, 600.0))
SHAFT = 22.0
HORN_BALL = (-900.0, 340.0, 250.0)
LEVER_AXIS = (-900.0, 700.0, 780.0)
LEVER_BALL = (-900.0, 430.0, 780.0)
LEVER_BALL_B = (-900.0, 418.0, 780.0)
SMALL = 22.0


def lift_numbers(rev: str = "a") -> dict:
    return {"root": LIFT, "a": A, "b": B, "c": C, "d": D, "m": M, "horn": HORN_BALL, "lever_axis": LEVER_AXIS,
            "lever_ball": LEVER_BALL_B if rev == "b" else LEVER_BALL, "length": math.hypot(1200.0, 700.0),
            "up": 6.0 if rev == "b" else 0.0}


def _ball(r, p, d):
    """A ball at ``p`` whose pole points along ``d`` (a cut round the pole never crosses its seam)."""
    return G.xform(G.sphere(r), G.on_axis(p, d))


def _link(name: str, a, b, r_ball: float, r_rod: float, col) -> G.Asm:
    a, b = np.asarray(a, float), np.asarray(b, float)
    asm = G.Asm(name + ".ASM")
    asm.add(G.Part(name, G.fuse(G.rod(a, b, r_rod), _ball(r_ball, a, b - a), _ball(r_ball, b, a - b)), col))
    return asm


def _one(root: G.Asm, name: str, shape, col) -> None:
    a = G.Asm(name + ".ASM")
    a.add(G.Part(name, shape, col))
    root.add(a)


def _bars(p, q, y: float, w: float = 60.0, t: float = 40.0) -> list:
    """The two bars of an arm from ``p`` to ``q`` (x, z), at ±``y``, round at their ends."""
    out = []
    for s in (-1.0, 1.0):
        a, b = np.array((p[0], s * y, p[2])), np.array((q[0], s * y, q[2]))
        out.append(G.beam(a, b, t, w))
        out += [G.cyl(w / 2, t, (e[0], s * y - t / 2, e[2]), (0, 1, 0)) for e in (a, b)]
    return out


def _cup(p, away, body_h=48.0):
    """A cup round the ball at ``p``, open on the side ``away``: (body, tools)."""
    p, d = np.asarray(p, float), np.asarray(away, float)
    return G.cyl(34.0, body_h, p - (0.0, 0.0, body_h / 2)), [G.beam(p + 4.0 * d, p + 60.0 * d, 90.0, 70.0), _ball(SMALL, p, d)]


def lift(rev: str = "a") -> G.Asm:
    n = lift_numbers(rev)
    root = G.Asm(LIFT)
    ey = np.array((0.0, 1.0, 0.0))
    # the base
    lx, ly, lz = LEVER_AXIS
    s = G.fuse(G.box(-1000.0, -420.0, 0.0, 1950.0, 1260.0, 60.0),
               *[G.box(-650.0, y - 15.0, 50.0, 100.0, 30.0, 200.0) for y in (-275.0, 275.0)],
               *[G.cyl(50.0, 30.0, (A[0], y - 15.0, A[2]), (0, 1, 0)) for y in (-275.0, 275.0)],
               *[G.box(200.0, y - 15.0, 50.0, 700.0, 30.0, 250.0) for y in (-180.0, 180.0)],
               G.box(lx - 40.0, ly - 40.0, 50.0, 80.0, 80.0, 680.0),
               *[G.box(lx + k * 50.0 - 10.0, ly - 40.0, 700.0, 20.0, 80.0, 130.0) for k in (-1, 1)],
               )
    s = G.cut(s, G.cyl(SHAFT + 0.1, 640.0, (A[0], -320.0, A[2]), (0, 1, 0)),
              G.box(240.0, -240.0, B[2] - SHAFT - 0.1, 620.0, 480.0, 2 * SHAFT + 0.2),
              G.cyl(18.1, 200.0, (lx - 100.0, ly, lz), (1, 0, 0)))
    _one(root, "BASE", s, GREY)
    # arm A with its horn and pins
    body, tools = _cup(HORN_BALL, ey)
    s = G.fuse(*_bars(A, C, 220.0), G.cyl(SHAFT, 660.0, (A[0], -300.0, A[2]), (0, 1, 0)),
               G.cyl(SHAFT, 580.0, (C[0], -290.0, C[2]), (0, 1, 0)), G.cyl(18.0, 440.0, (M[0], -220.0, M[2]), (0, 1, 0)),
               G.cyl(36.0, 44.0, (A[0], 316.0, A[2]), (0, 1, 0)),
               G.beam((A[0], 338.0, A[2]), (HORN_BALL[0], 332.0, HORN_BALL[2]), 34.0, 40.0), body)
    _one(root, "ARM A", G.cut(s, *tools), ORANGE)
    # arm B
    s = G.fuse(*_bars(B, D, 130.0), G.cyl(SHAFT, 400.0, (B[0], -200.0, B[2]), (0, 1, 0)),
               G.cyl(SHAFT, 400.0, (D[0], -200.0, D[2]), (0, 1, 0)), G.cyl(32.0, 220.0, (M[0], -110.0, M[2]), (0, 1, 0)))
    _one(root, "ARM B", G.cut(s, G.cyl(18.1, 400.0, (M[0], -200.0, M[2]), (0, 1, 0))), BLUE)
    # the platform
    up = n["up"]
    s = G.fuse(G.box(-700.0, -320.0, 1020.0, 1620.0, 640.0, 40.0),
               *[G.box(-650.0, y - 15.0, 950.0, 100.0, 30.0, 80.0) for y in (-180.0, 180.0)],
               *[G.cyl(50.0, 30.0, (D[0], y - 15.0, D[2]), (0, 1, 0)) for y in (-180.0, 180.0)],
               *[G.box(200.0, y - 15.0, 900.0 + up, 700.0, 30.0, 130.0) for y in (-275.0, 275.0)])
    s = G.cut(s, G.cyl(SHAFT + 0.1, 480.0, (D[0], -240.0, D[2]), (0, 1, 0)),
              G.box(240.0, -300.0, C[2] - SHAFT - 0.1 + up, 620.0, 600.0, 2 * SHAFT + 0.2))
    _one(root, "PLATFORM", s, GREEN)
    # the lever and the push rod
    ball = n["lever_ball"]
    body, tools = _cup(ball, -ey)
    s = G.fuse(G.cyl(36.0, 78.0, (lx - 39.0, ly, lz), (1, 0, 0)), G.cyl(18.0, 150.0, (lx - 75.0, ly, lz), (1, 0, 0)),
               G.beam((lx, ly, lz), (lx, ball[1] + 14.0, lz), 34.0, 36.0), G.rod((lx, ly, lz), (lx, ly + 190.0, lz + 330.0), 15.0),
               G.sphere(26.0, (lx, ly + 190.0, lz + 330.0)), body)
    _one(root, "LEVER", G.cut(s, *tools), YELLOW)
    root.add(_link("PUSH ROD", ball, HORN_BALL, SMALL, 12.0, WHITE))
    return root


# --- the swashplate (study 0808) ---
CENTRE, HUB_Z, RING_Z, HORN, LEAD = (0.0, 0.0, 400.0), 900.0, 450.0, 150.0, 240.0
AZ = (0.0, 90.0, 180.0, 270.0)


def _polar(r, deg, z) -> np.ndarray:
    a = math.radians(deg)
    return np.array((r * math.cos(a), r * math.sin(a), z))


def swash_numbers() -> dict:
    turn = [G.Rot((0, 0, 1), a)[:3, :3] for a in AZ]

    def lst(v):
        return [[float(c) for c in p] for p in v]
    return {"root": SWASH, "centre": CENTRE, "hub_z": HUB_Z, "ring_z": RING_Z,
            "link_a": lst(R @ np.array((LEAD, HORN, RING_Z)) for R in turn),
            "link_b": lst(R @ np.array((LEAD, HORN, HUB_Z)) for R in turn),
            "feather": lst(R @ np.array((1.0, 0.0, 0.0)) for R in turn),
            "act_a": lst(_polar(250, 120 * k + 20, 75) for k in range(3)),
            "act_b": lst(_polar(232, 120 * k + 20, 400) for k in range(3)),
            "sc_ring": lst([_polar(205, 135, RING_Z)])[0], "sc_elbow": lst([_polar(330, 135, 640)])[0],
            "sc_hub": lst([_polar(120, 135, 800)])[0], "sc_axis": lst([_polar(1, 225, 0)])[0], "pin": [-352.0, 0.0, 400.0],
            "horn": HORN, "lead": LEAD}


def _actuator(name: str, a, b) -> G.Asm:
    """Barrel (its ball at a) and rod (its ball at b), 70 mm of stroke either way."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    d, r, rb = (b - a) / L, 22.0, 16.0
    bl = min(L - 70.0 - 2.0 * rb - 0.05 * L, L * 0.62)
    barrel = G.fuse(_ball(rb, a, d), G.rod(a, a + d * rb * 1.6, rb * 0.6), G.cyl(r, bl, a + d * rb * 1.4, d))
    barrel = G.cut(barrel, G.cyl(r * 0.62, bl, a + d * (rb * 1.4 + 0.12 * bl), d))
    rod = G.fuse(G.rod(a + d * (rb * 1.4 + 0.6 * bl), b, r * 0.55), _ball(rb, b, -d))
    asm = G.Asm(name)
    asm.add(G.Part(name + ".BARREL", barrel, STEEL))
    asm.add(G.Part(name + ".ROD", rod, WHITE))
    return asm


def swash() -> G.Asm:
    n = {k: ([np.array(p) for p in v] if isinstance(v, list) and isinstance(v[0], list) else v)
         for k, v in swash_numbers().items()}
    root = G.Asm(SWASH)
    act_a, act_b, link_a, link_b, feather = n["act_a"], n["act_b"], n["link_a"], n["link_b"], n["feather"]
    # the housing: foot, mast tube, the slot of the pin that keeps the first ring from turning
    body = G.fuse(G.cyl(400, 40), G.cyl(150, 170), G.cyl(54, 500), *[G.cyl(26, 45, (p[0], p[1], 38)) for p in act_a],
                  G.box(-380, -14, 38, 50, 28, 480), G.box(-380, -14, 38, 260, 28, 40))
    body = G.cut(body, G.cyl(42, 520, (0, 0, -5)), *[G.sphere(18, p) for p in act_a], G.box(-385, -8.02, 250, 60, 16.04, 262))
    _one(root, "HOUSING", body, DARK)
    _one(root, "SWASH.BALL", G.cut(G.common(G.sphere(92, CENTRE), G.cyl(200, 120, (0, 0, 340))),
                                   G.cyl(55, 400, (0, 0, 200))), WHITE)
    # the ring that does not turn
    pin = np.array(n["pin"])
    ring = G.fuse(G.cyl(170, 50, (0, 0, 375)),
                  *[G.beam((p[0] * .6, p[1] * .6, 385), (p[0], p[1], 385), 36, 20) for p in act_b],
                  *[G.cyl(24, 40, (p[0], p[1], 372)) for p in act_b], G.rod((-150, 0, 400), pin, 7), _ball(8, pin, (-1, 0, 0)))
    _one(root, "SWASH.FIXED RING", G.cut(ring, G.sphere(92, CENTRE), *[G.sphere(16, p) for p in act_b]), BLUE)
    # the ring that turns with the rotor
    r, e, h, t = (np.array(n[k]) for k in ("sc_ring", "sc_elbow", "sc_hub", "sc_axis"))
    zr = RING_Z
    ring = G.fuse(G.cyl(195, 30, (0, 0, zr - 15)), *[G.beam((p[0] * .5, p[1] * .5, zr), (p[0], p[1], zr), 34, 22) for p in link_a],
                  *[G.cyl(24, 32, (p[0], p[1], zr - 18)) for p in link_a], G.cyl(24, 32, (r[0], r[1], zr - 18)))
    ring = G.cut(ring, G.cyl(130, 60, (0, 0, zr - 30)), *[G.sphere(14, p) for p in link_a], G.sphere(15, r),
                 *[G.cyl(11.5, 40, p) for p in link_a], G.cyl(14, 40, r))
    _one(root, "SWASH.TURNING RING", ring, ORANGE)
    hub = G.fuse(G.cyl(38, 1000, (0, 0, 20)), G.cyl(110, 80, (0, 0, 860)),
                 *[G.rod((0, 0, HUB_Z), f * 330 + (0, 0, HUB_Z), 26) for f in feather],
                 G.beam((h[0] * .3, h[1] * .3, 870), (h[0], h[1], 800), 40, 40))
    _one(root, "ROTOR.HUB", G.cut(hub, G.cyl(9, 200, h - t * 100, t)), STEEL)
    for k, a in enumerate(AZ):
        grip = G.fuse(G.cyl(42, 190, (150, 0, 900), (1, 0, 0)), G.beam((LEAD, 30, 900), (LEAD, HORN, 900), 26, 26),
                      G.cyl(24, 26, (LEAD, HORN, 893)),
                      G.loft([[(330, -45, 885), (330, 45, 890), (330, 45, 910), (330, -45, 905)],
                              [(480, -90, 888), (480, 110, 893), (480, 110, 901), (480, -90, 912)],
                              [(1500, -90, 888), (1500, 110, 893), (1500, 110, 901), (1500, -90, 912)]]))
        grip = G.cut(grip, G.cyl(26.05, 182, (149, 0, 900), (1, 0, 0)), G.sphere(14, (LEAD, HORN, 900)),
                     G.cyl(13, 40, (LEAD, HORN, 860)), G.box(LEAD - 16, HORN - 16, 870, 32, 32, 23))
        _one(root, f"BLADE.{k + 1}", G.xform(grip, G.Rot((0, 0, 1), a)), GREEN if k == 0 else WHITE)
        root.add(_link(f"PITCH LINK.{k + 1}", link_a[k], link_b[k], 14.0, 7.0, YELLOW))
    for k in range(3):
        root.add(_actuator(f"ACTUATOR.{k + 1}", act_a[k], act_b[k]))
    up = G.fuse(G.beam(h, e, 26, 16, up=t), G.cyl(16, 50, h - t * 25, t), G.cyl(16, 50, e - t * 25, t))
    _one(root, "SCISSOR.UPPER", G.cut(up, G.cyl(9, 60, h - t * 30, t), G.cyl(9, 60, e - t * 30, t)), STEEL)
    _one(root, "SCISSOR.LOWER", G.fuse(G.beam(e, r, 20, 12, up=t), G.cyl(9, 70, e - t * 35, t), _ball(15, r, e - r)), STEEL)
    return root


MODELS = {"lift": lift, "lift_b": lambda: lift("b"), "swash": swash}


def main(argv) -> int:
    if not argv or (argv[0] != "numbers" and argv[0] not in MODELS):
        print(__doc__)
        return 2
    if argv[0] == "numbers":
        print(json.dumps({"lift": lift_numbers(), "swash": swash_numbers()}, indent=1))
        return 0
    G.write_step(MODELS[argv[0]](), argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
