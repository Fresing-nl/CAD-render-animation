"""Write the test model of a machine that drives into the sea as a STEP assembly (task 0874; generic, invented – no maker's
equipment, no real machine).

    python tools/make_test_wading.py out.step     TEST.WADER   (tests/data/test_wading.step, a copy in fresing_render/data/)
    python tools/make_test_wading.py check        parts that lie in each other (none expected but neighbour links)

A plain deck on four legs over the four sets of two tracks of ``make_test_tracksets.py``. Millimetres, Z up, forward = +X, the
ground at z 0.

  FRAME.ASM            MAIN FRAME (that model's), LEG 1 … 4, HIGH DECK (its underside at ``DECK_Z``), RAILING, CABIN, POWER UNIT
  TOOL.ASM             MAST (goes up and down through the deck, drawn with its share ``UP`` over the ground), SHARE (cuts)
  TRACK SET.ASM (4 x)  as there

``NUMBERS`` holds the sizes in metres for the tests and the app's set-up (``blender/wading_example.py``)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_test_tracksets as T  # noqa: E402

G = T.G
ROOT = "TEST.WADER"
DECK_Z = 4400.0
TOOL_X = -2100.0
UP = 500.0                                                   # the share's lowest point over the ground, as drawn
SHARE_W = 700.0
NUMBERS = {**T.NUMBERS, "deck_z": DECK_Z / 1e3, "tool_x": TOOL_X / 1e3, "up": UP / 1e3, "share_w": SHARE_W / 1e3}


def deck():
    z = DECK_Z
    return G.cut(T.box(-5200, 5200, -3400, 3400, z, z + 140), T.box(TOOL_X - 300, TOOL_X + 300, -300, 300, z - 10, z + 200))


def leg(x, y):
    z0, z1 = T.FRAME_Z[1], DECK_Z
    return G.fuse(G.cyl(170.0, z1 - z0, (x, y, z0)), G.cyl(260.0, 40.0, (x, y, z0)), G.cyl(260.0, 40.0, (x, y, z1 - 40)))


def railing():
    z, e = DECK_Z + 140, 22.0
    parts = []
    for h in (550.0, 1100.0):
        parts += [T.box(-5160 - e, 5160 + e, y - e, y + e, z + h - e, z + h + e) for y in (-3360.0, 3360.0)]
        parts += [T.box(x - e, x + e, -3360, 3360, z + h - e, z + h + e) for x in (-5160.0, 5160.0)]
    parts += [T.box(x - e, x + e, y - e, y + e, z, z + 1122) for x in range(-5160, 5161, 1720) for y in (-3360.0, 3360.0)]
    parts += [T.box(x - e, x + e, y - e, y + e, z, z + 1122) for x in (-5160.0, 5160.0) for y in (-1120.0, 1120.0)]
    return G.fuse(*parts)


def mast():
    z0 = UP + 1500
    return G.fuse(T.box(TOOL_X - 220, TOOL_X + 220, -220, 220, z0, 6600.0), T.box(TOOL_X - 320, TOOL_X + 320, -320, 320, 6600.0, 6680.0))


def share():
    w = SHARE_W / 2
    v = G.polygon_prism([(TOOL_X + 700.0, 0.0), (TOOL_X - 350.0, w), (TOOL_X - 350.0, -w)], 1500.0, G.T(0.0, 0.0, UP))
    top = T.box(TOOL_X + 330, TOOL_X + 800, -w, w, UP + 1100, UP + 1600)
    return G.cut(v, top)


def model():
    root = G.Asm(ROOT)
    fr = G.Asm("FRAME.ASM")
    z = DECK_Z + 140
    fr.add(G.Part("MAIN FRAME", T.main_frame(), T.YELLOW))
    for k, (x, y) in enumerate(((T.SET_X, T.SET_Y), (T.SET_X, -T.SET_Y), (-T.SET_X, T.SET_Y), (-T.SET_X, -T.SET_Y))):
        fr.add(G.Part(f"LEG {k + 1}", leg(x, y), T.YELLOW))
    fr.add(G.Part("HIGH DECK", deck(), T.GREY))
    fr.add(G.Part("RAILING", railing(), T.YELLOW))
    fr.add(G.Part("CABIN", T.box(2600, 4600, 900, 2900, z, z + 2200), T.YELLOW))
    fr.add(G.Part("CABIN WINDOW", T.box(4600, 4620, 1020, 2780, z + 1050, z + 2050), T.GLASS))
    fr.add(G.Part("POWER UNIT", T.box(-4700, -2900, -2600, -500, z, z + 1700), T.GREY))
    fr.add(G.Part("EXHAUST", G.cyl(110.0, 900.0, (-3800, -900, z + 1700)), T.DARK))
    root.add(fr)
    tool = G.Asm("TOOL.ASM")
    tool.add(G.Part("MAST", mast(), T.STEEL))
    tool.add(G.Part("SHARE", share(), T.STEEL))
    root.add(tool)
    old = T.model()
    for c in old.children[1:]:
        root.add(c.node, c.M)
    return root


def check(say=print):
    """Pairs of parts of the frame, the tool and one set that share volume (neighbour links do, at their hinge)."""
    parts = [(n.name, u, G.xform(n.shape, W)) for n, u, W, _l, _p in G.walk(model()) if isinstance(n, G.Part)]
    near = [q for q in parts if "TRACK SET.ASM" not in q[1] or "TRACK SET.ASM#1" in q[1]]
    bad = 0
    for i, a in enumerate(near):
        for b in near[i + 1:]:
            if a[0] == b[0] == "TRACK LINK":
                continue
            v = G.volume(G.common(a[2], b[2]))
            if v > 1.0:
                bad += 1
                say(f"{a[1]} and {b[1]}: {v:.0f} mm3")
    say(f"{len(parts)} parts, {bad} pairs in each other")
    return bad


def main(argv):
    if len(argv) < 2 or argv[1] == "check":
        return 1 if check() else 0
    root = model()
    G.write_step(root, argv[1])
    print(f"written: {G.count_parts(root)} parts, {os.path.getsize(argv[1]) / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
