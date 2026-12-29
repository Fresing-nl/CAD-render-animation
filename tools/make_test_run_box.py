"""Write the test model of the cable run as a STEP assembly (task 0879b; generic, invented): a plain box on two long tracks with a digging
arm that slides down behind it, a bent guide and two round discs for a thick and a thin cable.

    python tools/make_test_run_box.py out.step     TEST.RUN BOX   (tests/data/test_run_box.step, a copy in fresing_render/data/)
    python tools/make_test_run_box.py check        parts that lie in each other (none expected but neighbour links)

Millimetres, Z up, forward = +X, the ground at z 0; the origin = the point it turns about. The links and wheels are those of
``make_test_tracksets.py``, the guide that of ``make_test_ground_cables.py``.

  BODY.ASM             BODY (the box), TRACK BEAM (2 x: the tracks' axles), ARM RAIL (2 x), DISC POST (2 x), SHAFT, DISC 90, DISC 50
  TOOL.ASM             DIGGING ARM (a block with bars: it digs the slot), ARM SLIDE, BENT GUIDE behind it, GUIDE HOLDER (2 x) – drawn raised by ``UP``;
                       it goes straight down along the rails, ``DOWN`` at most
  TRACK.ASM (2 x)      TRACK DRIVE WHEEL, TRACK IDLER WHEEL, N x TRACK LINK

``NUMBERS`` holds the sizes in metres for the tests and the app's set-up (``blender/cable_run_example.py``)."""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_test_ground_cables as C  # noqa: E402
import make_test_tracksets as T  # noqa: E402

G = T.G
ROOT = "TEST.RUN BOX"
RUN, TRACK_Y = 34, 1900.0                                    # links on a straight run
HALF, N = RUN * T.PITCH / 2.0, 2 * RUN + T.TEETH             # 3400, 78 links
BOX = (0.0, 3800.0, 1660.0, 1000.0, 2500.0)                  # x from, to, half its width, z from, to
UP = 350.0                                                   # the arm's lowest point over the ground, as drawn
DOWN = 4850.0                                                # how far it goes down: 4.5 m deep
ARM_X, ARM_TOP = (-1550.0, -800.0), 5600.0
SLOT_W, CORE_W = 800.0, 640.0                                # its bars dig the slot, its core is narrower
THICK, LANES = (90.0, 50.0), (140.0, -140.0)
SHAFT_X, SHAFT_Z, SEAT = 2200.0, 4300.0, 1700.0              # the discs; the groove's bottom
C.SHAFT_X, C.SHAFT_Z, C.SEAT = SHAFT_X, SHAFT_Z, SEAT
C.TOP, C.FOOT, C.BEND, C.WIDE = (-2050.0, 5700.0), (-5200.0, UP + 60.0), 2600.0, 360.0
NUMBERS = {"tracks": (TRACK_Y / 1e3, -TRACK_Y / 1e3), "half_width": T.TRACK_W / 2e3, "links": N, "pitch": T.PITCH / 1e3, "flat": 2 * HALF / 1e3,
           "wheel_r": T.R / 1e3, "up": UP / 1e3, "down": DOWN / 1e3, "arm_x": tuple(v / 1e3 for v in ARM_X), "slot_w": SLOT_W / 1e3,
           "shaft": (SHAFT_X / 1e3, SHAFT_Z / 1e3), "seat": SEAT / 1e3, "lanes": tuple(y / 1e3 for y in LANES),
           "thick": tuple(t / 1e3 for t in THICK), "top": tuple(v / 1e3 for v in C.TOP), "foot": tuple(v / 1e3 for v in C.FOOT),
           "wide": C.WIDE / 1e3}


def pair(s, a, b):
    """The two edges of a thing on side ``s``, ``a`` … ``b`` from the middle."""
    return sorted((s * a, s * b))


def track_beam(s):
    parts = [T.box(-HALF - 150, HALF + 150, *pair(s, 1500.0, 1660.0), 260.0, BOX[3])]
    parts += [T.ycyl(60.0, x, T.AXLE_Z, *pair(s, 1600.0, TRACK_Y + 130)) for x in (-HALF, HALF)]
    return G.fuse(*parts)


def disc_post(s):
    post = T.box(SHAFT_X - 250, SHAFT_X + 250, *pair(s, 290.0, 390.0), BOX[4], SHAFT_Z + 200)
    return G.cut(post, G.rod((SHAFT_X, -500.0, SHAFT_Z), (SHAFT_X, 500.0, SHAFT_Z), 91.0))


def disc(thick):
    return G.revolve([(91.0, -130.0), *C.rim(thick)[1:-1], (91.0, 130.0)])


def arm():
    parts = [T.box(ARM_X[0], ARM_X[1] - 110, -CORE_W / 2, CORE_W / 2, UP + 60, ARM_TOP)]
    z = UP
    while z < ARM_TOP - 1100:                                # its bars, on the side that digs
        parts.append(T.box(ARM_X[1] - 130, ARM_X[1], -SLOT_W / 2, SLOT_W / 2, z, z + 150))
        z += 420.0
    parts.append(T.box(ARM_X[0] + 60, ARM_X[1], -SLOT_W / 2, SLOT_W / 2, UP, UP + 80))
    return G.fuse(*parts)


def model():
    root = G.Asm(ROOT)
    x0, x1, w, z0, z1 = BOX
    body = G.Asm("BODY.ASM")
    body.add(G.Part("BODY", T.box(x0, x1, -w, w, z0, z1), T.YELLOW))
    for name, s in (("LEFT", 1), ("RIGHT", -1)):
        body.add(G.Part(f"TRACK BEAM {name}", track_beam(s), T.GREY))
        body.add(G.Part(f"ARM RAIL {name}", T.box(x0 - 120, x0, *pair(s, 200.0, 340.0), z0, ARM_TOP + 200), T.GREY))
        body.add(G.Part(f"DISC POST {name}", disc_post(s), T.GREY))
    body.add(G.Part("SHAFT", G.rod((SHAFT_X, -390.0, SHAFT_Z), (SHAFT_X, 390.0, SHAFT_Z), 90.0), T.STEEL))
    for t, lane in zip(THICK, LANES):
        body.add(G.Part(f"DISC {int(t)}", disc(t), T.STEEL), C.across(lane))
    root.add(body)
    tool = G.Asm("TOOL.ASM")
    side = C.WIDE / 2 + C.WALL
    tool.add(G.Part("DIGGING ARM", arm(), T.DARK))
    tool.add(G.Part("ARM SLIDE", T.box(ARM_X[1] - 110, x0 - 122, -340.0, 340.0, ARM_TOP - 900, ARM_TOP - 350), T.STEEL))
    tool.add(G.Part("BENT GUIDE", C.guide(), T.YELLOW))
    for name, s in (("LEFT", 1), ("RIGHT", -1)):
        tool.add(G.Part(f"GUIDE HOLDER {name}", T.box(-2550, ARM_X[0], *pair(s, side + 1, side + 41), ARM_TOP - 900, ARM_TOP - 350), T.STEEL))
    root.add(tool)
    track = G.Asm("TRACK.ASM")
    track.add(G.Part("TRACK DRIVE WHEEL", T.wheel(), T.STEEL), G.T(-HALF, 0, T.AXLE_Z))
    track.add(G.Part("TRACK IDLER WHEEL", T.wheel(), T.STEEL), G.T(HALF, 0, T.AXLE_Z))
    link, p = G.Part("TRACK LINK", T.link(), T.LINK), pins()
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        x = (b - a) / np.linalg.norm(b - a)
        track.add(link, G.Frame((a + b) / 2, x, np.cross(x, [0.0, 1.0, 0.0])))
    for y in (TRACK_Y, -TRACK_Y):
        root.add(track, G.T(0, y, 0))
    return root


def pins():
    """The hinge points of a track in its own coordinates (its middle on the ground at 0), all PITCH apart."""
    step, z = 2 * math.pi / T.TEETH, T.AXLE_Z
    out = [(-HALF + k * T.PITCH, z + T.R) for k in range(RUN)]
    out += [(HALF + T.R * math.sin(k * step), z + T.R * math.cos(k * step)) for k in range(T.TEETH // 2)]
    out += [(HALF - k * T.PITCH, z - T.R) for k in range(RUN)]
    out += [(-HALF - T.R * math.sin(k * step), z - T.R * math.cos(k * step)) for k in range(T.TEETH // 2)]
    return np.array([(x, 0.0, z) for x, z in out])


def check(say=print):
    """Pairs of parts that share volume, as drawn and with the tool lowered."""
    parts = [(n.name, u, G.xform(n.shape, W)) for n, u, W, _l, _p in G.walk(model()) if isinstance(n, G.Part)]
    near = [q for q in parts if "TRACK.ASM#2" not in q[1]]
    tool, rest = ([q for q in near if ("TOOL.ASM" in q[1]) == it] for it in (True, False))
    bad = 0

    def look(a, b, how=""):
        nonlocal bad
        v = G.volume(G.common(a[2], b[2]))
        if v > 1.0:
            bad += 1
            say(f"{a[1]} and {b[1]}{how}: {v:.0f} mm3")
    for i, a in enumerate(near):
        for b in near[i + 1:]:
            if not a[0] == b[0] == "TRACK LINK":
                look(a, b)
    for low in (0.5 * DOWN, DOWN):
        for a in tool:
            moved = (a[0], a[1], G.xform(a[2], G.T(0.0, 0.0, -low)))
            for b in rest:
                look(moved, b, f" (tool {low:.0f} down)")
    say(f"{len(parts)} parts, {bad} pairs in each other")
    return bad


def main(argv):
    if len(argv) < 2 or argv[1] == "check":
        return 1 if check() else 0
    if "new" in argv[2:]:                                    # the next revision of the same machine, for the model update's test
        global SLOT_W
        SLOT_W += 60.0
        C.TOP = (C.TOP[0], C.TOP[1] + 60.0)
    root = model()
    G.write_step(root, argv[1])
    print(f"written: {G.count_parts(root)} parts, {os.path.getsize(argv[1]) / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
