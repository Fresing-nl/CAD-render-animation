"""How far the double-deckers and the two old buses lie from real ones (task 0888d): glass, doors, size and the steps in depth, as ``tools/bus_measure.py`` does it for the city bus and the coach.

    ~/venv/bin/python tools/bus_measure_d.py double_coach --keep /tmp/made --out tasks/0888_page/d/double_coach.json      (double_city, old_city, old_coach; "all" = the four side by side)

The real numbers were read from photos worked out as cameras (``tasks/0888/REF-buses.md`` part 7; metres; x forward from the front axle, y as seen, z up). Ours come from the finished mesh.
Most of these photos are taken from the ground close by: 50 mm where the edge is seen well, more where the table says so."""
from __future__ import annotations

import json
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
from van_measure import cross_at, outline  # noqa: E402

SIZE = {"double_coach": "l2", "double_city": "l1 floor=tall traffic=left", "old_city": "l1", "old_coach": "l2"}       # as long and as high as the one in the photo
SKIN = ("WINDSCREEN", "WINDSCREEN EDGE", "UPPER SCREEN", "UPPER SCREEN EDGE", "SIGN GLASS", "SIGN GLASS EDGE", "CORNER GLASS", "FRONT PANEL", "BUMPER", "ROOF FRONT PANEL")
LOOSE = ("MIRROR", "WIPER", "SIDE MARKER", "MARKER HOLDER", "DOOR SENSOR", "NUMBER PLATE", "PLATE PANEL", "BADGE")
both = lambda P: [*P, *[(-y, z) for y, z in reversed(P)]]                                                      # noqa: E731

# from the front: one half, from its foot in the middle up to the top
LINES = {
    "double_coach": {"The lower screen, from the front": (both([(1.160, 1.230), (1.160, 2.060)]), ("WINDSCREEN",)),
                     "The black field round it": (both([(.930, .930), (1.240, 1.045), (1.240, 2.195)]), ("WINDSCREEN EDGE", "WINDSCREEN"))},
    "double_city": {"The lower screen, from the front": (both([(.384, 1.050), (.824, 1.151), (1.125, 1.241), (1.125, 2.370)]), ("WINDSCREEN",)),
                    "The upper screen with its black edge": (both([(1.130, 3.035), (1.130, 3.780), (.476, 3.900)]), ("UPPER SCREEN", "UPPER SCREEN EDGE"))},
    "old_city": {"One pane of the screen, from the front": ([(.988, 2.538), (1.022, 2.312), (1.060, 2.035), (1.067, 1.803), (1.001, 1.672), (.676, 1.652), (.246, 1.646), (.115, 1.674), (.034, 1.772), (.018, 1.981), (.010, 2.183), (.010, 2.432),
                                                             (.105, 2.535), (.577, 2.583)], ("WINDSCREEN",))},
    "old_coach": {"The screen inside its rubber, from the front": (both([(.035, 1.426), (.750, 1.432), (1.163, 1.439), (1.215, 1.543), (1.202, 1.921), (1.158, 2.592), (1.113, 3.022), (1.063, 3.067), (.686, 3.101), (.024, 3.120)]), ("WINDSCREEN",))}}


def numbers(kind, m, ray):
    """Rows [what, lowest real, highest real, ours, off, unit, trust]."""
    of = lambda *n: [p for p in m.parts if p.name in n]                                                       # noqa: E731
    pts = lambda *n: np.concatenate([p.V[np.unique(p.T)] for p in of(*n)])                                    # noqa: E731
    rows = []

    def add(what, lo, hi, ours, unit="mm", trust=50):
        k = 1000 if unit == "mm" else 1
        rows.append([what, round(k * lo, 1), round(k * hi, 1), round(k * ours, 1), round(k * (ours - min(max(ours, lo), hi)), 1), unit, trust])
    front = lambda *n: outline([p for p in of(*n) if p.V[:, 0].max() > 0], [1, 2])                            # noqa: E731
    def at(P, y=.30, low=True):
        q = cross_at(P, y, 0) if P[:, 0].min() < y < P[:, 0].max() else cross_at(P, -y, 0)                    # (a screen of two panes: the outline is one of them)
        return float(q.min() if low else q.max())
    wide = lambda P, z: 2 * float(np.abs(cross_at(P, z)).max())                                               # noqa: E731
    x = lambda y, z: float(ray.ray_cast((6, y, z), (-1, 0, 0))[0].x)                                          # noqa: E731
    lean = lambda a, b: math.degrees(math.atan2(x(.55, a) - x(.55, b), b - a))                                # noqa: E731

    def band(what, lo, hi, zlo, zhi, trust=50):
        q = np.concatenate([p.V[np.unique(p.T)] for p in of("SIDE GLASS") if p.V[:, 2].min() > zlo and p.V[:, 2].max() < zhi])       # (the pane beside the stairs runs through both decks)
        add(f"{what}: lower edge", *lo, float(q[:, 2].min()), trust=trust), add(f"{what}: upper edge", *hi, float(q[:, 2].max()), trust=trust)

    def door(lo, hi, foot, head, trust=80):
        q = np.concatenate([p.V for p in m.parts if p.name == "DOOR EDGE" and p.node in ("leaf_a_1", "leaf_b_1")])
        add("Front door: from the axle to its rear edge", *lo, float(q[:, 0].min()) - .048, trust=trust), add("Front door: from the axle to its front edge", *hi, float(q[:, 0].max()) + .048, trust=trust)
        add("Front door: lower edge", *foot, float(q[:, 2].min())), add("Front door: upper edge", *head, float(q[:, 2].max()))
    if kind == "double_coach":
        w, b, s = front("WINDSCREEN"), front("WINDSCREEN EDGE", "WINDSCREEN"), front("SIGN GLASS")
        add("Lower screen: lower edge", 1.23, 1.23, at(w), trust=30), add("Lower screen: upper edge", 2.06, 2.06, at(w, low=False), trust=30), add("Lower screen: width", 2.32, 2.32, wide(w, 1.70))
        add("Black field under it: lower edge in the middle", .93, .93, at(b), trust=30), add("Joint between the two screens", 2.18, 2.21, at(b, low=False), trust=30)
        add("Lower screen: lean", 2, 4, lean(1.30, 1.95), "°", 2), add("Upper screen: lean", 8, 11, lean(2.75, 3.55), "°", 2)
        add("Sign: lower edge of the letters", 2.565, 2.59, float(s[:, 1].min()), trust=30), add("Sign: upper edge of the letters", 2.78, 2.80, float(s[:, 1].max()), trust=30)
        band("Side windows, lower deck", (1.315, 1.315), (2.145, 2.145), 1.2, 2.3, 30), band("Side windows, upper deck", (2.90, 2.95), (3.65, 3.70), 2.6, 3.9)
        door((1.41, 1.41), (2.31, 2.31), (.29, .33), (2.16, 2.16))
        r = pts("REAR GLASS")
        add("Rear window: lower edge", 2.95, 2.95, float(r[:, 2].min())), add("Rear window: upper edge", 3.65, 3.65, float(r[:, 2].max()))
        size = (14.10, None, 4.00, 4.00)
    elif kind == "double_city":
        w, u, s = front("WINDSCREEN"), front("UPPER SCREEN", "UPPER SCREEN EDGE"), front("SIGN GLASS")
        b = front("WINDSCREEN EDGE", "WINDSCREEN")
        add("Lower screen: lower edge in the middle", 1.047, 1.05, at(w, .02), trust=30), add("Lower screen: lower edge .82 m out", 1.151, 1.151, at(w, .824), trust=30)
        add("Lower screen: width", 2.25, 2.30, wide(w, 1.80)), add("Black field under it: lower edge in the middle", .879, .917, at(b, .28), trust=30)
        add("Joint between lower screen and sign", 2.415, 2.443, at(b, low=False), trust=30), add("Joint between sign and upper screen", 3.017, 3.052, at(u), trust=30)
        add("Upper screen with the sign: lean", 3.5, 4.9, lean(2.55, 3.60), "°", 2)
        add("Sign: lower edge", 2.505, 2.539, float(s[:, 1].min()), trust=30), add("Sign: upper edge", 2.713, 2.748, float(s[:, 1].max()), trust=30)
        band("Side windows, lower deck", (1.316, 1.324), (2.210, 2.289), 1.2, 2.4, 30), band("Side windows, upper deck", (3.06, 3.08), (3.857, 3.901), 2.95, 4.1, 30)
        door((.90, .925), (2.18, 2.225), (.308, .33), (2.32, 2.327))
        r, q = pts("REAR GLASS"), pts("REAR GLASS LOWER")
        add("Rear window, upper deck: lower edge", 3.23, 3.23, float(r[:, 2].min())), add("Rear window, upper deck: upper edge", 3.77, 3.77, float(r[:, 2].max()), trust=100)
        add("Rear window, lower deck: lower edge", 1.73, 1.73, float(q[:, 2].min())), add("Rear window, lower deck: upper edge", 2.21, 2.21, float(q[:, 2].max()))
        size = (10.90, 5.62, 4.25, 4.30)
    elif kind == "old_city":
        w = front("WINDSCREEN")
        s, box = front("SIGN GLASS"), front("SIGN GLASS EDGE")
        add("Screen: lower edge", 1.646, 1.670, at(w, .50)), add("Screen: upper edge .58 m out", 2.575, 2.600, at(w, .58, False)), add("Screen: width over both panes", 2.11, 2.16, 2 * float(np.abs(w[:, 0]).max()))
        add("Screen: height of a pane at its inner edge", .83, .88, at(w, .11, False) - at(w, .11))
        add("Screen: lean below", 4, 7, lean(1.68, 1.88), "°", 2), add("Screen: lean above", 24, 28, lean(2.20, 2.50), "°", 2)
        add("Sign's box: lower edge", 2.678, 2.731, float(box[:, 1].min()))
        band("Side windows", (1.798, 1.850), (2.778, 2.824), 1.5, 3.0), add("Moulding under them", 1.72, 1.76, float(pts("SIDE FRAME PANEL")[:, 2].min()))
        door((1.431, 1.439), (2.588, 2.70), (.33, .40), (2.73, 2.752))
        g, f = pts("FRONT GRILLE BACK"), [p for p in of("BUMPER") if p.V[:, 0].max() > 0][0].V
        add("Grille and lamps: lower edge", .785, .814, float(g[:, 2].min())), add("Grille and lamps: upper edge", 1.147, 1.175, float(g[:, 2].max()))
        add("Bumper: lower edge", .541, .565, float(f[:, 2].min())), add("Bumper: upper edge", .711, .721, float(f[:, 2].max()))
        size = (12.00, 6.00, 2.97, 3.07)
    else:
        w = front("WINDSCREEN")
        add("Screen: lower edge", 1.426, 1.464, at(w), trust=30), add("Screen: upper edge", 3.087, 3.120, at(w, .30, False), trust=30)
        add("Screen: width half way up", 2.340, 2.380, wide(w, 2.26), trust=50), add("Screen: width near the upper edge", 2.215, 2.245, wide(w, 2.95), trust=50), add("Screen: lean", 5, 8, lean(1.67, 2.88), "°", 2)
        band("Side windows", (1.968, 1.976), (2.956, 3.065), 1.8, 3.2, 30), door((1.009, 1.093), (1.931, 1.949), (.336, .365), (3.026, 3.048))
        g = pts("FRONT GRILLE BACK")
        add("Lamps and grille: lower edge", .795, .796, float(g[:, 2].min())), add("Lamps and grille: upper edge", 1.072, 1.082, float(g[:, 2].max()))
        add("Lower edge of the bus", .336, .373, float(pts("SIDE PANEL")[:, 2].min()))
        size = (12.00, None, 3.29, 3.36)
    W = np.concatenate([p.V for p in m.parts if not p.name.startswith((*LOOSE, "HATCH", "AIR", "ROOF BOX"))])
    add("Length", size[0], size[0], float(np.ptp(W[:, 0])), trust=80)
    if size[1]:
        add("Wheelbase", size[1], size[1], m.axles[0].x - m.axles[-1].x, trust=80)
    add("Width without mirrors", 2.55, 2.55, 2 * float(np.abs(pts("SIDE PANEL")[:, 1]).max()), trust=10), add("Height of the body", size[2], size[3], float(max(p.V[:, 2].max() for p in of("ROOF PANEL"))))
    return rows


def steps(m):
    """How deep things really are: rows [what, wanted, ours in mm]."""
    P = {}
    for p in m.parts:
        P.setdefault(p.name, []).append(p.V[np.unique(p.T)])
    y = lambda n, q=99: 1000 * float(np.percentile(np.abs(np.concatenate(P[n])[:, 1]), q))                    # noqa: E731
    fore = lambda n: np.concatenate([a for a in P[n] if a[:, 0].max() > 0])                                  # noqa: E731
    x = lambda n, q=99.5: 1000 * float(np.percentile(fore(n)[:, 0], q))                                     # noqa: E731
    aft = lambda n: 1000 * float(min(a[:, 0].min() for a in P[n]))                                           # noqa: E731
    out, half, has = [], 1275.0, lambda *n: all(q in P for q in n)                                           # noqa: E731
    row = lambda what, want, v: out.append([what, want, round(v, 1)])                                       # noqa: E731
    row("Wheel housing: from the side inwards", "≥ 500", half - 1000 * float(np.abs(np.concatenate(P["WHEEL HOUSING"])[:, 1]).min()))
    row("Door leaves behind the side", "0 – 20", half - y("DOOR EDGE"))
    if has("SIDE GLASS TRIM"):
        row("Side glass behind the panel round it", "3 – 12", half - y("SIDE GLASS")), row("Rubber round the side glass, before the side", "6 – 16", y("SIDE GLASS EDGE") - half)
    if has("HEAD LAMP COVER"):
        row("Lamp: cover to the front of its lenses", "≥ 20", x("HEAD LAMP COVER") - x("HEAD LAMP LENS")), row("Lamp: cover to the back of its bowl", "≥ 80", x("HEAD LAMP COVER") - x("HEAD LAMP REFLECTOR", 1))
        row("Air opening in the bumper: depth", "≥ 50", x("BUMPER") - x("BUMPER MOUTH", 2))
    if has("FRONT GRILLE", "FRONT GRILLE BACK"):
        row("Bumper before the face", "≥ 50", x("BUMPER") - x("FRONT PANEL"))
    if has("SIGN GLASS", "DESTINATION SIGN"):
        row("Destination sign behind its glass", "15 – 90", x("SIGN GLASS", 50) - x("DESTINATION SIGN", 50))
    row("Cooling opening at the rear: depth", "≥ 30", 1000 * float(max(a[:, 0].max() for a in P["REAR GRILLE"] if a[:, 0].min() < -5)) - aft("REAR GRILLE"))
    return out


def one(kind, out="", keep=""):
    import bus_sheet
    from fresing_render.core.vehicles import bus_frame as F
    from mathutils.bvhtree import BVHTree
    m = bus_sheet.made(kind, SIZE[kind], "close", keep)
    m.layout = F.FRAME.layout(bus_sheet.spec_of(kind, SIZE[kind]))
    skin = [q for q in m.parts if q.name in SKIN]
    n = np.cumsum([0] + [len(q.V) for q in skin[:-1]])
    ray = BVHTree.FromPolygons(np.concatenate([q.V for q in skin]).tolist(), np.concatenate([q.T + k for q, k in zip(skin, n)]).tolist())
    rows, deep = numbers(kind, m, ray), steps(m)
    lines = {}
    for what, (real, names) in LINES[kind].items():
        got = [p for p in m.parts if p.name in names and p.V[:, 0].max() > 0]
        o = outline(got, [1, 2])
        ours = [o, o * [-1, 1]] if kind == "old_coach" else [o * [np.sign(o[:, 0].mean()), 1]] if kind == "old_city" else [o]
        lines[what] = [[np.round(real, 4).tolist()], [np.round(q, 4).tolist() for q in ours]]
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"glass": rows, "steps": deep, "lines": lines}, f, ensure_ascii=False, separators=(",", ":"))
    return rows, deep


def said(kind, rows, deep):
    print("==", kind, SIZE[kind])
    for what, lo, hi, ours, off, unit, trust in rows:
        print(f"{what:58s} {lo:7.0f} … {hi:5.0f} {ours:8.1f} {off:+7.1f} {unit}{'   <-- more than ' + str(trust) if abs(off) > trust else ''}")
    for what, want, v in deep:
        print(f"{what:58s} {want:>10s} {v:8.1f} mm")
    print(f"{len(rows)} numbers, {sum(abs(r[4]) > r[6] for r in rows)} further off than asked", flush=True)


def main(argv=None):
    import argparse
    import subprocess
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind")
    p.add_argument("--out", default="", help="a file, or with \"all\" a folder")
    p.add_argument("--keep", default="", help="the folder of made shapes (tools/bus_sheet.py)")
    a = p.parse_args(argv)
    if a.kind != "all":
        said(a.kind, *one(a.kind, a.out, a.keep))
        return 0
    with ThreadPoolExecutor(2) as pool:
        run = lambda k: subprocess.run([sys.executable, __file__, k, "--keep", a.keep, "--out", os.path.join(a.out, k + ".json") if a.out else ""], capture_output=True, text=True)       # noqa: E731
        for r in pool.map(run, SIZE):
            print(r.stdout or r.stderr[-800:], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
