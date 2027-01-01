"""Write the test model for a deep, narrow slot as a STEP assembly (task 0920; generic, invented).

    python tools/make_test_slot_box.py out.step     TEST.SLOT BOX   (tests/data/test_slot_box.step, a copy in fresing_render/data/)
    python tools/make_test_slot_box.py check        parts that lie in each other (none expected but neighbour links)

A plain box on two long tracks with a boom behind it and one arc for one cable. Millimetres, Z up, forward = +X, the ground at z 0;
as drawn the boom lies level behind the box, its cable shoe stands level.

  FRAME.ASM            BOX (with the two beams and the stubs its wheels turn on), BOOM HOLDER (hangs the boom's head at ``HEAD``),
                       ARC POST, CABLE ARC (an arc with a groove, centre ``REAR``)
  BOOM.ASM             BOOM, HEAD WHEEL; it tilts about the head's axis (along Y)
    TIP.ASM            TIP, NOSE WHEEL; it slides out of the boom along -X, up to ``SLIDE``
      SHOE.ASM         CABLE SHOE: a hollow box that bends from steep to level; it turns about the nose wheel's axis
  TRACK.ASM (2 x)      at y ±TRACK_Y: the wheels and links of ``make_test_tracksets.py``, a long loop of them

No link and no tooth on the boom: the app makes its digging chain (task 0868b). ``NUMBERS`` holds the sizes in metres for the tests
and the app's set-up (``blender/slot_example.py``)."""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_test_tracksets as T  # noqa: E402

G = T.G
ROOT = "TEST.SLOT BOX"
RUN, TRACK_Y = 35, 1700.0                                   # links on a straight run of a track, its middle
HALF = RUN * T.PITCH / 2.0                                  # its wheels' axes: 3500 from the middle
BOX = (-4100.0, 4100.0, -1350.0, 1350.0, 600.0, 2300.0)
HEAD, LONG, SLIDE = (-5900.0, 3400.0), 9600.0, 3800.0        # the head's axis (x, z), to the nose's axis as drawn, how far the tip slides out
WHEEL_R, WHEEL_W = 420.0, 400.0                             # of the chain's two wheels
CHAIN_W = 560.0                                             # what the chain is to be wide
THICK, SEAT = 120.0, 1900.0                                 # the cable, the radius of the arc's groove
REAR = (-6700.0, 6450.0)                                    # the arc's centre (x, z)
FRONT_OF, BEHIND = 50.0, 105.0                              # degrees the arc reaches before and behind its top
RIM_W = 150.0
WIDE, HIGH, PLATE = 500.0, 320.0, 15.0                      # the shoe inside, its plates
SHOE_BEND, SHOE_TURN = 1900.0, math.radians(80.0)
MOUTH = (-2800.0, -595.0)                                   # the middle of its floor at its end, from the nose's axis
FLARE = 250.0                                               # its straight inlet
NUMBERS = {"pitch": T.PITCH / 1e3, "links": 2 * RUN + T.TEETH, "track_y": TRACK_Y / 1e3, "half": HALF / 1e3,
           "head": tuple(v / 1e3 for v in HEAD), "long": LONG / 1e3, "slide": SLIDE / 1e3, "thick": THICK / 1e3, "seat": SEAT / 1e3,
           "chain_w": CHAIN_W / 1e3, "rear": tuple(v / 1e3 for v in REAR), "mouth": tuple(v / 1e3 for v in MOUTH), "shoe_wide": WIDE / 1e3}
NOSE = (HEAD[0] - LONG, HEAD[1])


def side(points, y0, y1):
    """An outline seen from the side (x, z; also ("arc", through, to)), from y0 to y1."""
    return G.prism(points, y1 - y0, G.Frame((0.0, y1, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))


def disc(r, at, wide, shaft, reach):
    return G.fuse(T.ycyl(r, at[0], at[1], -0.5 * wide, 0.5 * wide), T.ycyl(shaft, at[0], at[1], -reach, reach))


def body():
    parts = [T.box(*BOX)]
    for s in (1, -1):
        parts.append(T.box(-HALF + 450, HALF - 450, *sorted((s * (TRACK_Y - 140), s * (TRACK_Y + 140))), 260, 500))
        parts += [T.box(x - 150, x + 150, *sorted((s * 1300.0, s * TRACK_Y)), 270, 490) for x in (-1800.0, 1800.0)]
        parts += [T.box(x - 150, x + 150, *sorted((s * 1300.0, s * 1350.0)), 270, 700) for x in (-1800.0, 1800.0)]
        parts += [T.box(x - 100, x + 100, *sorted((s * 1300.0, s * 1350.0)), T.AXLE_Z - 100, 700) for x in (-HALF, HALF)]
        parts += [T.ycyl(60.0, x, T.AXLE_Z, *sorted((s * 1300.0, s * (TRACK_Y + 130)))) for x in (-HALF, HALF)]
    return G.fuse(*parts)


def holder():
    """Two plates at the box's back, up to the boom's head."""
    (x, z), back, low = HEAD, BOX[0], BOX[4] + 500
    parts = [side([(back, low), (back, BOX[5]), (x + 160, z + 170), (x - 160, z + 170), (x - 160, z - 170)], *sorted((s * 345.0, s * 385.0)))
             for s in (1, -1)]
    parts.append(T.box(back - 60, back, -385, 385, low + 300, BOX[5]))
    return G.cut(G.fuse(*parts), T.ycyl(61.0, x, z, -500, 500))


def post():
    """Two plates from the box's top up to the arc's centre."""
    (x, h), z, lo, hi = REAR, BOX[5], BOX[0] + 100, BOX[0] + 900
    out = [side([(hi, z), (lo, z), (x - 60, h - 130), (x - 60, h + 130), (x + 130, h + 130)], *sorted((s * 300.0, s * 340.0))) for s in (1, -1)]
    return G.fuse(*out, T.ycyl(60.0, x, h, -340, 340), T.box(lo + 60, hi - 60, -340, 340, z, z + 60))


def arc():
    """The groove's rim on three struts to a hub. Its own axes: x = -X, y = Z, so its top is at 90 degrees."""
    w, d, h = 0.5 * THICK + 6.0, 0.55 * THICK, 0.5 * RIM_W
    rim = [(SEAT - 90.0, -h), (SEAT + d, -h), (SEAT + d, -w - 0.05 * d), (SEAT, -w), (SEAT, w), (SEAT + d, w + 0.05 * d), (SEAT + d, h), (SEAT - 90.0, h)]
    a0, a1 = 90.0 - BEHIND, 90.0 + FRONT_OF
    s = G.xform(G.revolve(rim, angle=a1 - a0), G.Rot((0.0, 0.0, 1.0), a0))
    struts = [G.beam((120.0 * math.cos(t), 120.0 * math.sin(t), 0.0), ((SEAT - 60.0) * math.cos(t), (SEAT - 60.0) * math.sin(t), 0.0), 100.0, 80.0)
              for t in np.radians((a0 + 6.0, 0.5 * (a0 + a1), a1 - 6.0))]
    s = G.cut(G.fuse(s, G.cyl(160.0, 140.0, (0.0, 0.0, -70.0)), *struts), G.cyl(61.0, 400.0, (0.0, 0.0, -200.0)))
    return s, G.Frame((REAR[0], 0.0, REAR[1]), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0))


def boom():
    (x, z), e = HEAD, 200.0
    parts = [T.box(x - 8900, x - 560, s * 215 - 15, s * 215 + 15, z - 230, z + 230) for s in (1, -1)]
    parts += [T.box(x - 8900, x - 560, -230, 230, z + k * 215 - 15, z + k * 215 + 15) for k in (1, -1)]
    parts += [side([(x - 600, z - 230), (x - 600, z + 230), (x + 40, z + 110), (x + 110, z), (x + 40, z - 110)], *sorted((s * 215.0, s * 245.0)))
              for s in (1, -1)]
    parts += [T.box(x - 620, x - 540, -230, 230, z - e, z + e)]
    return G.cut(G.fuse(*parts), T.ycyl(61.0, x, z, -400, 400))


def tip():
    x, z = NOSE
    parts = [T.box(x + 560, x + 560 + SLIDE + 700, -190, 190, z - 190, z + 190)]
    parts += [side([(x + 640, z - 190), (x + 640, z + 190), (x - 40, z + 100), (x - 100, z), (x - 40, z - 100)], *sorted((s * 212.0, s * 242.0)))
              for s in (1, -1)]
    parts += [T.box(x + 560, x + 640, -242, 242, z - 190, z + 190)]
    return G.cut(G.fuse(*parts), T.ycyl(51.0, x, z, -400, 400))


def shoe_box(low, high, wide, past=0.0):
    """The shoe's bend ``wide`` across, from ``low`` under to ``high`` over the line of its floor."""
    x, z = NOSE[0] + MOUTH[0], NOSE[1] + MOUTH[1]
    c, a = (x, z + SHOE_BEND), SHOE_TURN
    d, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    end = (c[0] + SHOE_BEND * math.sin(a), c[1] - SHOE_BEND * math.cos(a))
    top = (end[0] + (FLARE + past) * d[0], end[1] + (FLARE + past) * d[1])

    def on(r, t):
        return c[0] + r * math.sin(t), c[1] - r * math.cos(t)
    p = [(x - 200 - past, z - low), on(SHOE_BEND + low, 0.0), ("arc", on(SHOE_BEND + low, 0.5 * a), on(SHOE_BEND + low, a)),
         (top[0] - low * n[0], top[1] - low * n[1]), (top[0] + high * n[0], top[1] + high * n[1]), on(SHOE_BEND - high, a),
         ("arc", on(SHOE_BEND - high, 0.5 * a), on(SHOE_BEND - high, 0.0)), (x - 200 - past, z + high)]
    return side(p, -0.5 * wide, 0.5 * wide)


def shoe():
    x, z = NOSE
    out = [G.cut(shoe_box(PLATE, HIGH + PLATE, WIDE + 2 * PLATE), shoe_box(0.0, HIGH, WIDE, 40.0))]
    for s in (1, -1):
        a, b = sorted((s * (0.5 * CHAIN_W + 10.0), s * (0.5 * CHAIN_W + 28.0)))
        out.append(G.cut(side([(x + 90, z - 90), (x + 90, z + 90), (x - 1080, z + 470), (x - 1400, z + 470), (x - 1400, z + 180), (x - 700, z - 60)], a, b),
                         T.ycyl(41.0, x, z, -400, 400)))
        a, b = sorted((s * (0.5 * WIDE), s * (0.5 * CHAIN_W + 28.0)))                 # (from the shoe's side out to its arm)
        out.append(T.box(x - 1360, x - 1120, a, b, z + 230, z + 430))
    return G.fuse(*out)


def track():
    """The wheels and links of ``make_test_tracksets.py`` with a longer run."""
    tr, R, step = G.Asm("TRACK.ASM"), T.R, 2 * math.pi / T.TEETH
    tr.add(G.Part("TRACK DRIVE WHEEL", T.wheel(), T.STEEL), G.T(-HALF, 0, T.AXLE_Z))
    tr.add(G.Part("TRACK IDLER WHEEL", T.wheel(), T.STEEL), G.T(HALF, 0, T.AXLE_Z))
    p = [(-HALF + k * T.PITCH, T.AXLE_Z + R) for k in range(RUN)]
    p += [(HALF + R * math.sin(k * step), T.AXLE_Z + R * math.cos(k * step)) for k in range(T.TEETH // 2)]
    p += [(HALF - k * T.PITCH, T.AXLE_Z - R) for k in range(RUN)]
    p += [(-HALF - R * math.sin(k * step), T.AXLE_Z - R * math.cos(k * step)) for k in range(T.TEETH // 2)]
    p, lk = np.array([(x, 0.0, z) for x, z in p]), G.Part("TRACK LINK", T.link(), T.LINK)
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        x = (b - a) / np.linalg.norm(b - a)
        tr.add(lk, G.Frame((a + b) / 2, x, np.cross(x, [0.0, 1.0, 0.0])))
    return tr


def model():
    root, fr = G.Asm(ROOT), G.Asm("FRAME.ASM")
    fr.add(G.Part("BOX", body(), T.YELLOW))
    fr.add(G.Part("BOOM HOLDER", holder(), T.GREY))
    fr.add(G.Part("ARC POST", post(), T.YELLOW))
    s, m = arc()
    fr.add(G.Part("CABLE ARC", s, T.STEEL), m)
    root.add(fr)
    b, t, k = G.Asm("BOOM.ASM"), G.Asm("TIP.ASM"), G.Asm("SHOE.ASM")
    b.add(G.Part("BOOM", boom(), T.YELLOW))
    b.add(G.Part("HEAD WHEEL", disc(WHEEL_R, HEAD, WHEEL_W, 60.0, 385.0), T.STEEL))
    t.add(G.Part("TIP", tip(), T.GREY))
    t.add(G.Part("NOSE WHEEL", disc(WHEEL_R - 40, NOSE, WHEEL_W, 40.0, 0.5 * CHAIN_W + 28.0), T.STEEL))
    k.add(G.Part("CABLE SHOE", shoe(), T.DARK))
    t.add(k)
    b.add(t)
    root.add(b)
    tr = track()
    for y in (TRACK_Y, -TRACK_Y):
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
