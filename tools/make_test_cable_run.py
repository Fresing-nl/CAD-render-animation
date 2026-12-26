"""Write the test model of a tracked machine that digs a deep slot and lays five cables in it, as a STEP assembly (task 0879b;
generic, invented – no maker's equipment, no real machine).

    python tools/make_test_cable_run.py out.step     TEST.CABLE LAYER   (tests/data/test_cable_run.step, a copy in fresing_render/data/)
    python tools/make_test_cable_run.py check        parts that lie in each other (none expected but neighbour links)

The four sets of two tracks of ``make_test_tracksets.py``, the cable wheels and the bent guide of ``make_test_ground_cables.py``, on a frame
of its own. Millimetres, Z up, forward = +X, the ground at z 0; the origin = the point it turns about.

  FRAME.ASM            MAIN FRAME (that model's), LEG 1 … 4, SIDE DECK (2 x), RAILING (2 x), CABIN, POWER UNIT, SHAFT,
                       SHAFT POST (2 x), TOOL RAIL (2 x)
  OVERHEAD.ASM         per cable (y = LANES) a CABLE WHEEL (the outer two: they turn) or a CABLE QUADRANT
  TOOL.ASM             DIGGING BOOM (a plain block with bars: it digs the slot), CABLE GUIDE behind it, YOKE – drawn raised by ``UP``; it goes
                       straight down between its rails, ``DOWN`` at most
  TRACK SET.ASM (4 x)  as there

``NUMBERS`` holds the sizes in metres for the tests and the app's set-up (``blender/cable_run_example.py``)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_test_ground_cables as C  # noqa: E402
import make_test_tracksets as T  # noqa: E402

G = T.G
ROOT = "TEST.CABLE LAYER"
DECK_Z = 3400.0
DECK_Y = (1700.0, 3400.0)
UP = 350.0                                                   # the boom's lowest point over the ground, as drawn
DOWN = 4850.0                                                # how far the tool goes down: 4.5 m deep
BOOM_X, BOOM_TOP = (-1550.0, -800.0), 5600.0
SLOT_W, CORE_W = 1200.0, 960.0                               # its bars dig the slot, its core is narrower
C.SHAFT_X, C.SHAFT_Z = 3400.0, 4900.0
C.TOP, C.FOOT, C.BEND = (-2050.0, 6500.0), (-5200.0, UP + 60.0), 2600.0
NUMBERS = {**T.NUMBERS, "up": UP / 1e3, "down": DOWN / 1e3, "boom_x": tuple(v / 1e3 for v in BOOM_X), "slot_w": SLOT_W / 1e3,
           "shaft": (C.SHAFT_X / 1e3, C.SHAFT_Z / 1e3), "seat": C.SEAT / 1e3, "lanes": tuple(y / 1e3 for y in C.LANES),
           "thick": tuple(t / 1e3 for t in C.THICK), "top": tuple(v / 1e3 for v in C.TOP), "foot": tuple(v / 1e3 for v in C.FOOT),
           "wide": C.WIDE / 1e3}


def leg(x, y):
    z0, z1 = T.FRAME_Z[1], DECK_Z
    return G.fuse(G.cyl(170.0, z1 - z0, (x, y, z0)), G.cyl(240.0, 40.0, (x, y, z0)), G.cyl(240.0, 40.0, (x, y, z1 - 40)))


def side_deck(s):
    a, b = sorted((s * DECK_Y[0], s * DECK_Y[1]))
    return T.box(-5200, 5200, a, b, DECK_Z, DECK_Z + 140)


def railing(s):
    z, e = DECK_Z + 140, 22.0
    ys = (s * (DECK_Y[0] + 40), s * (DECK_Y[1] - 40))
    parts = []
    for h in (550.0, 1100.0):
        parts += [T.box(-5160 - e, 5160 + e, y - e, y + e, z + h - e, z + h + e) for y in ys[1:]]
        parts += [T.box(x - e, x + e, min(ys) - e, max(ys) + e, z + h - e, z + h + e) for x in (-5160.0, 5160.0)]
    parts += [T.box(x - e, x + e, ys[1] - e, ys[1] + e, z, z + 1122) for x in range(-5160, 5161, 1720)]
    parts += [T.box(x - e, x + e, ys[0] - e, ys[0] + e, z, z + 1122) for x in (-5160.0, 5160.0)]
    return G.fuse(*parts)


def shaft_post(s):
    post = T.box(C.SHAFT_X - 220, C.SHAFT_X + 220, *sorted((s * 1720.0, s * 1900.0)), DECK_Z + 140, C.SHAFT_Z + 170)
    return G.cut(post, G.rod((C.SHAFT_X, -2000.0, C.SHAFT_Z), (C.SHAFT_X, 2000.0, C.SHAFT_Z), 91.0))


def shaft():
    return G.rod((C.SHAFT_X, -1960.0, C.SHAFT_Z), (C.SHAFT_X, 1960.0, C.SHAFT_Z), 90.0)


def rail(s):
    """It stands on the middle beam of the frame and holds the tool where it slides."""
    a, b = sorted((s * 930.0, s * 1130.0))
    return T.box(-280, 60, a, b, T.FRAME_Z[1] - 40, 6100.0)


def boom():
    parts = [T.box(BOOM_X[0], BOOM_X[1] - 110, -CORE_W / 2, CORE_W / 2, UP + 60, BOOM_TOP)]
    z, k = UP, 0
    while z < BOOM_TOP - 1100:                               # its bars, on the side that digs
        parts.append(T.box(BOOM_X[1] - 130, BOOM_X[1], -SLOT_W / 2, SLOT_W / 2, z, z + 150))
        z, k = z + 420.0, k + 1
    parts.append(T.box(BOOM_X[0] + 60, BOOM_X[1], -SLOT_W / 2, SLOT_W / 2, UP, UP + 80))
    return G.fuse(*parts)


def yoke():
    z0, z1 = BOOM_TOP - 900, BOOM_TOP - 350
    w = C.WIDE / 2 + C.WALL
    arms = [T.box(-2550, BOOM_X[0] - 0, *sorted((s * (w + 2), s * (w + 52))), z0, z1) for s in (1, -1)]
    shoes = [T.box(BOOM_X[1] - 105, 60, *sorted((s * (CORE_W / 2 + 2), s * 560.0)), z0 + 100, z1) for s in (1, -1)]
    shoes += [T.box(-280, 60, *sorted((s * 556.0, s * 922.0)), z0 + 100, z1) for s in (1, -1)]
    back = [T.box(BOOM_X[0], BOOM_X[1] - 100, *sorted((s * (CORE_W / 2 + 2), s * 560.0)), z0 + 100, z1) for s in (1, -1)]
    joins = [T.box(BOOM_X[0] - 60, BOOM_X[0] + 60, *sorted((s * (w + 2), s * 560.0)), z0 + 100, z1) for s in (1, -1)]
    return [G.fuse(arms[i], shoes[i], shoes[i + 2], back[i], G.cut(joins[i], T.box(BOOM_X[0], BOOM_X[1], -CORE_W / 2 - 2, CORE_W / 2 + 2, z0, z1)))
            for i in (0, 1)]


def model():
    root = G.Asm(ROOT)
    fr = G.Asm("FRAME.ASM")
    z = DECK_Z + 140
    fr.add(G.Part("MAIN FRAME", T.main_frame(), T.YELLOW))
    for k, (x, y) in enumerate(((T.SET_X, T.SET_Y), (T.SET_X, -T.SET_Y), (-T.SET_X, T.SET_Y), (-T.SET_X, -T.SET_Y))):
        fr.add(G.Part(f"LEG {k + 1}", leg(x, y), T.YELLOW))
    for name, s in (("LEFT", 1), ("RIGHT", -1)):
        fr.add(G.Part(f"SIDE DECK {name}", side_deck(s), T.GREY))
        fr.add(G.Part(f"RAILING {name}", railing(s), T.YELLOW))
        fr.add(G.Part(f"TOOL RAIL {name}", rail(s), T.GREY))
        fr.add(G.Part(f"SHAFT POST {name}", shaft_post(s), T.YELLOW))
    fr.add(G.Part("CABIN", T.box(3000, 4800, 1980, 3280, z, z + 2100), T.YELLOW))
    fr.add(G.Part("CABIN WINDOW", T.box(4800, 4820, 2080, 3180, z + 950, z + 1950), T.GLASS))
    fr.add(G.Part("POWER UNIT", T.box(-4700, -1500, -3250, -1950, z, z + 1600), T.GREY))
    fr.add(G.Part("EXHAUST", G.cyl(100.0, 800.0, (-3600, -2600, z + 1600)), T.DARK))
    fr.add(G.Part("WINCH HOUSE", T.box(-4300, -2300, 1950, 3150, z, z + 1100), T.GREY))
    fr.add(G.Part("SHAFT", shaft(), T.STEEL))
    root.add(fr)
    over = G.Asm("OVERHEAD.ASM")
    for k, (t, lane) in enumerate(zip(C.THICK, C.LANES)):
        turns = k in (0, len(C.THICK) - 1)
        over.add(G.Part("CABLE WHEEL" if turns else f"CABLE QUADRANT {int(t)}", C.cable_wheel(t) if turns else C.quadrant(t), T.STEEL),
                 C.across(lane))
    root.add(over)
    tool = G.Asm("TOOL.ASM")
    tool.add(G.Part("DIGGING BOOM", boom(), T.DARK))
    tool.add(G.Part("CABLE GUIDE", C.guide(), T.YELLOW))
    for name, shape in zip(("LEFT", "RIGHT"), yoke()):
        tool.add(G.Part(f"YOKE {name}", shape, T.STEEL))
    root.add(tool)
    old = T.model()
    for c in old.children[1:]:
        root.add(c.node, c.M)
    return root


def check(say=print):
    """Pairs of parts that share volume, of the frame, the overhead wheels, the tool – as drawn and lowered – and one track set."""
    parts = [(n.name, u, G.xform(n.shape, W)) for n, u, W, _l, _p in G.walk(model()) if isinstance(n, G.Part)]
    near = [q for q in parts if "TRACK SET.ASM" not in q[1] or "TRACK SET.ASM#1" in q[1]]
    tool = [q for q in near if "TOOL.ASM" in q[1]]
    rest = [q for q in near if "TOOL.ASM" not in q[1]]
    bad = 0

    def pair(a, b, how=""):
        nonlocal bad
        v = G.volume(G.common(a[2], b[2]))
        if v > 1.0:
            bad += 1
            say(f"{a[1]} and {b[1]}{how}: {v:.0f} mm3")
    for i, a in enumerate(near):
        for b in near[i + 1:]:
            if not a[0] == b[0] == "TRACK LINK":
                pair(a, b)
    for low in (0.5 * DOWN, DOWN):
        for a in tool:
            moved = (a[0], a[1], G.xform(a[2], G.T(0.0, 0.0, -low)))
            for b in rest:
                pair(moved, b, f" (tool {low:.0f} down)")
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
