"""Write the test model of a machine that drives into the sea as a STEP assembly (task 0949b; generic, invented).

    python tools/make_test_sea_box.py out.step     TEST.SEA BOX   (tests/data/test_sea_box.step, a copy in fresing_render/data/)
    python tools/make_test_sea_box.py check        parts that lie in each other (none expected but neighbour links)

A plain box on two long tracks, an air pipe on it that stays above the water, a simple share behind it. Millimetres, Z up,
forward = +X, the ground at z 0.

  FRAME.ASM            BOX (with the stubs its wheels turn on), BOX LID (the flat plate on it, its underside at ``LID_Z``),
                       AIR PIPE, SHARE HOLDER (a ring at the box's back)
  SHARE.ASM            SHARE POST (goes up and down in the ring), SHARE (cuts; drawn ``UP`` over the ground)
  TRACK.ASM (2 x)      the long tracks of ``make_test_slot_box.py``

``NUMBERS`` holds the sizes in metres for the tests."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_test_slot_box as S  # noqa: E402

T, G = S.T, S.G
ROOT = "TEST.SEA BOX"
LID_Z = 3000.0
PIPE_TOP = 5600.0
SHARE_X = -5200.0
UP = 500.0                                                   # the share's lowest point over the ground, as drawn
SHARE_W = 700.0
NUMBERS = {"track_y": S.NUMBERS["track_y"], "links": S.NUMBERS["links"], "lid_z": LID_Z / 1e3, "pipe_top": PIPE_TOP / 1e3,
           "share_x": SHARE_X / 1e3, "up": UP / 1e3, "share_w": SHARE_W / 1e3}


def body():
    x0, x1, y0, y1, _z0, z1 = S.BOX
    return G.fuse(S.body(), T.box(x0, x1, y0, y1, z1 - 100, LID_Z))


def air_pipe():
    x, z = 2600.0, LID_Z + 100
    return G.fuse(G.cyl(260.0, 40.0, (x, 0, z)), G.cyl(160.0, PIPE_TOP - z, (x, 0, z)), G.cyl(280.0, 120.0, (x, 0, PIPE_TOP - 120)))


def holder():
    x, back = SHARE_X, S.BOX[0]
    return G.cut(T.box(x - 230, back, -230, 230, 2250, 2650), T.box(x - 170, x + 170, -170, 170, 2200, 2700))


def share():
    w, x = SHARE_W / 2, SHARE_X
    v = G.polygon_prism([(x + 700.0, 0.0), (x - 350.0, w), (x - 350.0, -w)], 1500.0, G.T(0.0, 0.0, UP))
    return G.cut(v, T.box(x + 330, x + 800, -w, w, UP + 1100, UP + 1600))


def model():
    root, fr, tool = G.Asm(ROOT), G.Asm("FRAME.ASM"), G.Asm("SHARE.ASM")
    fr.add(G.Part("BOX", body(), T.YELLOW))
    fr.add(G.Part("BOX LID", T.box(-4200, 4200, -1450, 1450, LID_Z, LID_Z + 100), T.GREY))
    fr.add(G.Part("AIR PIPE", air_pipe(), T.STEEL))
    fr.add(G.Part("SHARE HOLDER", holder(), T.GREY))
    root.add(fr)
    tool.add(G.Part("SHARE POST", T.box(SHARE_X - 150, SHARE_X + 150, -150, 150, UP + 1500, 4300), T.STEEL))
    tool.add(G.Part("SHARE", share(), T.STEEL))
    root.add(tool)
    tr = S.track()
    for y in (S.TRACK_Y, -S.TRACK_Y):
        root.add(tr, G.T(0, y, 0))
    return root


def check(say=print):
    """Pairs of parts, but the tracks' links, that share volume."""
    parts = [(n.name, u, G.xform(n.shape, M)) for n, u, M, _l, _p in G.walk(model()) if isinstance(n, G.Part) and n.name != "TRACK LINK"]
    bad = 0
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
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
