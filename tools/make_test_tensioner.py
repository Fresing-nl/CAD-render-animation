"""Write the test model of a hydraulic track tensioner as a STEP assembly (task 0922c; generic, invented – no real machine).

    python tools/make_test_tensioner.py out.step     TEST.TENSIONER   (tests/data/test_tensioner.step, a copy in
                                                     fresing_render/data/)
    python tools/make_test_tensioner.py check        parts that lie in each other (none expected but neighbour links)

A plain carrier on two tracks that stand fast on its body. Millimetres, Z up, forward = +X, the ground at z 0.

  BODY                 a tub with a deck and four stubs to the side frames and two to the sprockets
  TRACK.ASM (2 x)      at y ±TRACK_Y: SPROCKET (at the back), IDLER (at the front), 2 x TRACK ROLLER far apart under the frame, a
                       CARRIER ROLLER, SIDE FRAME, N x TRACK LINK (hinges PITCH apart, a shoe with one grouser), and the
                       tensioner: IDLER FORK (arms beside the idler and a cross piece behind it), TENSIONER ROD, TENSIONER BARREL.
                       The fork can go STROKE in before anything meets.

``NUMBERS`` holds the sizes in metres for the tests.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.TENSIONER"
ORANGE, GREY, STEEL, LINK = (0.80, 0.33, 0.06), (0.30, 0.32, 0.34), (0.55, 0.57, 0.60), (0.22, 0.22, 0.23)
BRIGHT, BLUE = (0.80, 0.81, 0.83), (0.06, 0.25, 0.50)

PITCH, TEETH, RUN = 160.0, 14, 21                           # links, teeth of a wheel, links on a straight run
R = PITCH / (2.0 * math.sin(math.pi / TEETH))               # 359.5
HALF = RUN * PITCH / 2.0                                    # 1680
N = 2 * RUN + TEETH                                         # 56 links
SHOE = (14.0, 34.0)
GROUSER = 64.0
TRACK_W, TRACK_Y = 420.0, 1000.0
AXLE_Z = R + GROUSER
WHEEL_R = R - 18.0
ROLLER_R, CARRIER_R = 120.0, 80.0
ROLLERS = (-640.0, 640.0)
CARRIER_X = -350.0
STROKE = 150.0

NUMBERS = {"links": N, "pitch": PITCH / 1e3, "wheel_r": R / 1e3, "half": HALF / 1e3, "track_y": TRACK_Y / 1e3,
           "stroke": STROKE / 1e3, "rollers": tuple(x / 1e3 for x in ROLLERS)}


def pins() -> np.ndarray:
    """The hinge points of a track in its own coordinates (its middle on the ground at 0): N, all PITCH apart."""
    out = [(-HALF + k * PITCH, AXLE_Z + R) for k in range(RUN)]
    step = 2 * math.pi / TEETH
    out += [(HALF + R * math.sin(k * step), AXLE_Z + R * math.cos(k * step)) for k in range(TEETH // 2)]
    out += [(HALF - k * PITCH, AXLE_Z - R) for k in range(RUN)]
    out += [(-HALF - R * math.sin(k * step), AXLE_Z - R * math.cos(k * step)) for k in range(TEETH // 2)]
    return np.array([(x, 0.0, z) for x, z in out])


def ycyl(r, x, z, y0, y1):
    return G.cyl(r, y1 - y0, (x, y0, z), (0.0, 1.0, 0.0))


def xcyl(r, x0, x1, z):
    return G.cyl(r, x1 - x0, (x0, 0.0, z), (1.0, 0.0, 0.0))


def box(x0, x1, y0, y1, z0, z1):
    return G.box(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0)


def link():
    """In its own frame: hinges at x ±PITCH/2, z out of the loop."""
    e, w = PITCH / 2, TRACK_W / 2
    return G.fuse(box(-e + 5, e - 5, -w, w, *SHOE), box(-e, e, -70.0, 70.0, 0.0, SHOE[1] - 8),
                  ycyl(12.0, -e, 0.0, -70.0, 70.0), ycyl(12.0, e, 0.0, -70.0, 70.0),
                  box(-10.0, 10.0, -w, w, SHOE[1] - 2, GROUSER))


def sprocket():
    step = 2 * math.pi / TEETH
    body = G.fuse(ycyl(WHEEL_R, 0, 0, -50.0, 50.0), ycyl(150.0, 0, 0, -110.0, 110.0))
    notch = [ycyl(26.0, (R - 6) * math.sin(k * step), (R - 6) * math.cos(k * step), -60.0, 60.0) for k in range(TEETH)]
    bolts = [ycyl(16.0, 215 * math.cos(a), 215 * math.sin(a), -60.0, 60.0) for a in np.radians(np.arange(0, 360, 45))]
    return G.cut(body, ycyl(60.0, 0, 0, -130.0, 130.0), *notch, *bolts)


def idler():
    body = G.fuse(ycyl(WHEEL_R, 0, 0, -55.0, 55.0), ycyl(110.0, 0, 0, -120.0, 120.0))
    holes = [ycyl(58.0, 205 * math.cos(a), 205 * math.sin(a), -60.0, 60.0) for a in np.radians(np.arange(0, 360, 60))]
    return G.cut(body, ycyl(50.0, 0, 0, -130.0, 130.0), *holes)


def roller(r):
    return G.cut(G.fuse(ycyl(r, 0, 0, -100.0, 100.0), ycyl(0.6 * r, 0, 0, -120.0, 120.0)), ycyl(30.0, 0, 0, -130.0, 130.0))


def fork():
    """Round the idler's axle at x HALF, with the axle."""
    z, arms = AXLE_Z, []
    for s in (1, -1):
        a, b = sorted((s * 124.0, s * 164.0))
        arms += [box(1210.0, HALF, a, b, z - 62.0, z + 62.0), ycyl(85.0, HALF, z, a, b)]
    return G.fuse(*arms, box(1210.0, 1265.0, -164.0, 164.0, z - 80.0, z + 80.0), ycyl(48.0, HALF, z, -175.0, 175.0))


def rod():
    return xcyl(36.0, 880.0, 1210.0, AXLE_Z)


def barrel():
    z = AXLE_Z
    return G.cut(G.fuse(xcyl(72.0, 565.0, 1010.0, z), xcyl(80.0, 985.0, 1040.0, z)), xcyl(37.0, 700.0, 1050.0, z))


def side_frame():
    z, zr = AXLE_Z, AXLE_Z - WHEEL_R + ROLLER_R
    parts = [box(-1240.0, 560.0, -155.0, 155.0, z - 95.0, z + 90.0)]
    for s in (1, -1):
        a, b = sorted((s * 124.0, s * 155.0))
        parts += [box(x - 90.0, x + 90.0, a, b, zr - 50.0, z + 60.0) for x in ROLLERS]
        parts.append(box(CARRIER_X - 60.0, CARRIER_X + 60.0, a, b, z + 80.0, z + WHEEL_R - CARRIER_R + 40.0))
    parts += [ycyl(28.0, x, zr, -155.0, 155.0) for x in ROLLERS]
    parts.append(ycyl(28.0, CARRIER_X, z + WHEEL_R - CARRIER_R, -155.0, 155.0))
    return G.fuse(*parts)


def body():
    z = AXLE_Z
    parts = [box(-1650.0, 1250.0, -720.0, 720.0, 330.0, 900.0), box(-1900.0, 1900.0, -1150.0, 1150.0, 930.0, 990.0),
             box(-1650.0, 1250.0, -600.0, 600.0, 890.0, 940.0)]
    for s in (1, -1):
        for x in (-900.0, 250.0):
            a, b = sorted((s * 715.0, s * (TRACK_Y - 155.0)))
            parts.append(box(x - 90.0, x + 90.0, a, b, z - 70.0, z + 60.0))
        a, b = sorted((s * 700.0, s * (TRACK_Y + 135.0)))
        parts.append(ycyl(58.0, -HALF, z, a, b))
        a, b = sorted((s * 640.0, s * 780.0))
        parts.append(box(-HALF - 110.0, -1500.0, a, b, 330.0, 560.0))
    return G.fuse(*parts)


def model():
    root = G.Asm(ROOT)
    root.add(G.Part("BODY", body(), ORANGE))
    root.add(G.Part("CAB", box(500.0, 1500.0, -1000.0, 150.0, 990.0, 2150.0), ORANGE))
    root.add(G.Part("POWER UNIT", box(-1750.0, -450.0, -900.0, 900.0, 990.0, 1750.0), GREY))
    z = AXLE_Z
    tr = G.Asm("TRACK.ASM")
    tr.add(G.Part("SPROCKET", sprocket(), STEEL), G.T(-HALF, 0, z))
    tr.add(G.Part("IDLER", idler(), STEEL), G.T(HALF, 0, z))
    r = G.Part("TRACK ROLLER", roller(ROLLER_R), STEEL)
    for x in ROLLERS:
        tr.add(r, G.T(x, 0, z - WHEEL_R + ROLLER_R))
    tr.add(G.Part("CARRIER ROLLER", roller(CARRIER_R), STEEL), G.T(CARRIER_X, 0, z + WHEEL_R - CARRIER_R))
    tr.add(G.Part("SIDE FRAME", side_frame(), GREY))
    tr.add(G.Part("IDLER FORK", fork(), BLUE))
    tr.add(G.Part("TENSIONER ROD", rod(), BRIGHT))
    tr.add(G.Part("TENSIONER BARREL", barrel(), ORANGE))
    lk, p = G.Part("TRACK LINK", link(), LINK), pins()
    for k in range(N):
        a, b = p[k], p[(k + 1) % N]
        x = (b - a) / np.linalg.norm(b - a)
        tr.add(lk, G.Frame((a + b) / 2, x, np.cross(x, [0.0, 1.0, 0.0])))
    for y in (TRACK_Y, -TRACK_Y):
        root.add(tr, G.T(0, y, 0))
    return root


def check(say=print):
    """Pairs of parts that share volume (neighbour links do, at their hinge), with the fork out and STROKE in."""
    parts = [(n.name, u, G.xform(n.shape, W)) for n, u, W, _l, _p in G.walk(model()) if isinstance(n, G.Part)
             if "TRACK.ASM#2" not in u]
    bad = 0
    for way in (0.0, STROKE):
        now = [(n, u, G.xform(s, G.T(-way, 0, 0)) if n in ("IDLER", "IDLER FORK", "TENSIONER ROD") else s) for n, u, s in parts
               if not (way and n == "TRACK LINK")]
        for i, a in enumerate(now):
            for b in now[i + 1:]:
                if a[0] == b[0] == "TRACK LINK":
                    continue
                v = G.volume(G.common(a[2], b[2]))
                if v > 1.0:
                    bad += 1
                    say(f"{a[1]} and {b[1]}: {v:.0f} mm3 ({way:.0f} mm in)")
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
