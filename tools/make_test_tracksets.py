"""Write the test model for a machine on track sets as a STEP assembly (task 0868a; generic, invented).

    python tools/make_test_tracksets.py out.step     TEST.TRACKSETS   (tests/data/test_tracksets.step, a copy in
                                                     fresing_render/data/)
    python tools/make_test_tracksets.py check        parts that lie in each other (none expected but neighbour links)

A plain machine of no kind in particular on four sets of two tracks. Millimetres, Z up, forward = +X, the ground at z 0.

  FRAME.ASM            MAIN FRAME (two long beams, two cross beams and, over every set, a fork with the pivot pin), DECK,
                       CABIN, POWER UNIT, HOPPER, CONVEYOR
  TRACK SET.ASM (4 x)  at x ±SET_X, y ±SET_Y: SET BEAM with a lug round the frame's pin (its axis along Y at PIVOT_Z;
                       a slot: the set goes 110 mm up and down on it, and leans left and right too) and four stubs for the wheels,
                       and two TRACK.ASM at y ±TRACK_Y:
    TRACK.ASM          TRACK DRIVE WHEEL, TRACK IDLER WHEEL (pitch radius R, centres HALF from the middle), N x TRACK LINK
                       (hinges PITCH apart, a shoe with one grouser; the grousers' tips are the ground)

``NUMBERS`` holds the sizes in metres for the tests.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.demo_model import geom as G  # noqa: E402

ROOT = "TEST.TRACKSETS"
YELLOW, GREY, DARK = (0.86, 0.55, 0.06), (0.32, 0.34, 0.36), (0.10, 0.10, 0.11)
STEEL, LINK, GLASS = (0.55, 0.57, 0.60), (0.24, 0.24, 0.25), (0.16, 0.24, 0.30)

PITCH, TEETH, RUN = 200.0, 10, 9                            # links, teeth of a wheel, links on a straight run
R = PITCH / (2.0 * math.sin(math.pi / TEETH))               # 323.6068
HALF = RUN * PITCH / 2.0                                    # 900
N = 2 * RUN + TEETH                                         # 28 links
SHOE = (14.0, 34.0)                                         # a shoe outside the hinge line
GROUSER = 64.0                                              # its bar's tip: what stands on the ground
TRACK_W = 380.0                                             # a shoe's width
TRACK_Y = 620.0
AXLE_Z = R + GROUSER                                        # 387.6
WHEEL_R = R - 18.0
SET_X, SET_Y = 4200.0, 3000.0
PIVOT_Z = 960.0
PIN_R, HOLE_R, PLAY = 45.0, 60.0, 110.0      # the pin goes up and down PLAY in its slot
FRAME_Z = (1500.0, 1950.0)

NUMBERS = {"sets": [(x / 1e3, y / 1e3) for x in (SET_X, -SET_X) for y in (SET_Y, -SET_Y)], "pivot_z": PIVOT_Z / 1e3,
           "track_y": TRACK_Y / 1e3, "half_width": TRACK_W / 2e3, "links": N, "pitch": PITCH / 1e3,
           "flat": 2 * HALF / 1e3, "wheel_r": R / 1e3}


def pins() -> np.ndarray:
    """The hinge points of a track in its own coordinates (its middle on the ground at 0): N, all PITCH apart; the first
    ones along the top to the front."""
    out = [(-HALF + k * PITCH, AXLE_Z + R) for k in range(RUN)]
    step = 2 * math.pi / TEETH
    out += [(HALF + R * math.sin(k * step), AXLE_Z + R * math.cos(k * step)) for k in range(TEETH // 2)]
    out += [(HALF - k * PITCH, AXLE_Z - R) for k in range(RUN)]
    out += [(-HALF - R * math.sin(k * step), AXLE_Z - R * math.cos(k * step)) for k in range(TEETH // 2)]
    return np.array([(x, 0.0, z) for x, z in out])


def ycyl(r, x, z, y0, y1):
    return G.cyl(r, y1 - y0, (x, y0, z), (0.0, 1.0, 0.0))


def box(x0, x1, y0, y1, z0, z1):
    return G.box(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0)


def link():
    """In its own frame: hinges at x ±PITCH/2, z out of the loop."""
    e, w = PITCH / 2, TRACK_W / 2
    return G.fuse(box(-e + 6, e - 6, -w, w, *SHOE), box(-e, e, -70.0, 70.0, 0.0, SHOE[1] - 8),
                  ycyl(13.0, -e, 0.0, -70.0, 70.0), ycyl(13.0, e, 0.0, -70.0, 70.0),
                  box(-11.0, 11.0, -w, w, SHOE[1] - 2, GROUSER))


def wheel():
    body = G.fuse(ycyl(WHEEL_R, 0, 0, -55.0, 55.0), ycyl(130.0, 0, 0, -120.0, 120.0))
    holes = [ycyl(52.0, 190 * math.cos(a), 190 * math.sin(a), -60, 60) for a in np.radians(np.arange(0, 360, 60))]
    return G.cut(body, ycyl(60.0, 0, 0, -130, 130), *holes)


def set_beam():
    inner = TRACK_Y - TRACK_W / 2 - 40.0                    # 390
    top = PIVOT_Z + PLAY
    parts = [box(-1050.0, 1050.0, -inner, inner, 480.0, 660.0),
             box(-140.0, 140.0, -150.0, 150.0, 650.0, top), ycyl(140.0, 0, top, -150.0, 150.0)]
    parts += [box(x - 130, x + 130, -inner, inner, 260.0, 520.0) for x in (-HALF, HALF)]
    parts += [ycyl(60.0, x, AXLE_Z, -TRACK_Y - 110, TRACK_Y + 110) for x in (-HALF, HALF)]
    return G.cut(G.fuse(*parts), box(-HOLE_R, HOLE_R, -200.0, 200.0, PIVOT_Z - PLAY, PIVOT_Z + PLAY),
                 *(ycyl(HOLE_R, 0, PIVOT_Z + z, -200.0, 200.0) for z in (-PLAY, PLAY)))


def main_frame():
    z0, z1 = FRAME_Z
    parts = [box(-5200.0, 5200.0, s * SET_Y - 250, s * SET_Y + 250, z0, z1) for s in (1, -1)]
    parts += [box(x - 300, x + 300, -SET_Y, SET_Y, z0 + 60, z1 - 40) for x in (-SET_X, 0.0, SET_X)]
    for x in (SET_X, -SET_X):
        for y in (SET_Y, -SET_Y):
            for s in (1, -1):
                a, b = sorted((y + s * 175.0, y + s * 235.0))
                parts += [box(x - 120, x + 120, a, b, PIVOT_Z, z0 + 20), ycyl(120.0, x, PIVOT_Z, a, b)]
            parts.append(ycyl(PIN_R, x, PIVOT_Z, y - 230.0, y + 230.0))
    return G.fuse(*parts)


def hopper():
    lo, hi = FRAME_Z[1] + 60.0, FRAME_Z[1] + 1700.0
    a = [(x, y, lo) for x, y in ((-700, -700), (700, -700), (700, 700), (-700, 700))]
    b = [(x, y, hi) for x, y in ((-1700, -1700), (1700, -1700), (1700, 1700), (-1700, 1700))]
    return G.loft([a, b])


def cabin():
    z = FRAME_Z[1] + 60
    return box(3300, 4900, 1500, 3000, z, z + 2100)


def model():
    root = G.Asm(ROOT)
    fr = G.Asm("FRAME.ASM")
    z = FRAME_Z[1]
    fr.add(G.Part("MAIN FRAME", main_frame(), YELLOW))
    fr.add(G.Part("DECK", box(-5200, 5200, -3400, 3400, z, z + 60), GREY))
    fr.add(G.Part("CABIN", cabin(), YELLOW))
    fr.add(G.Part("CABIN WINDOW", box(4900, 4920, 1620, 2880, z + 1000, z + 1950), GLASS))
    fr.add(G.Part("POWER UNIT", box(-4900, -2300, -2600, -200, z + 60, z + 1900), GREY))
    fr.add(G.Part("EXHAUST", G.cyl(110.0, 900.0, (-3000, -800, z + 1900)), DARK))
    fr.add(G.Part("HOPPER", hopper(), YELLOW))
    fr.add(G.Part("CONVEYOR", G.beam((900, -1900, z + 380), (7600, -1900, z + 2300), 900, 260), DARK))
    root.add(fr)

    drive, idler = G.Part("TRACK DRIVE WHEEL", wheel(), STEEL), G.Part("TRACK IDLER WHEEL", wheel(), STEEL)
    lk = G.Part("TRACK LINK", link(), LINK)
    tr = G.Asm("TRACK.ASM")
    tr.add(drive, G.T(-HALF, 0, AXLE_Z))
    tr.add(idler, G.T(HALF, 0, AXLE_Z))
    p = pins()
    for k in range(N):
        a, b = p[k], p[(k + 1) % N]
        x = (b - a) / np.linalg.norm(b - a)
        tr.add(lk, G.Frame((a + b) / 2, x, np.cross(x, [0.0, 1.0, 0.0])))
    st = G.Asm("TRACK SET.ASM")
    st.add(G.Part("SET BEAM", set_beam(), GREY))
    for y in (TRACK_Y, -TRACK_Y):
        st.add(tr, G.T(0, y, 0))
    for x in (SET_X, -SET_X):
        for y in (SET_Y, -SET_Y):
            root.add(st, G.T(x, y, 0))
    return root


def check(say=print):
    """Pairs of parts of one set and the frame over it that share volume (neighbour links do, at their hinge)."""
    parts = [(n.name, u, G.xform(n.shape, W)) for n, u, W, _l, _p in G.walk(model()) if isinstance(n, G.Part)]
    near = [q for q in parts if "TRACK SET.ASM#1" in q[1] or q[0] == "MAIN FRAME"]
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
