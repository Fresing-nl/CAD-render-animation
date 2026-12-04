"""Task 0505: three invented lifting-gear models as STEP (mm) – no maker's product copied.

* hframe.step  "HF-12"  H-shaped spreader frame: one top eye (padeye, Ø70 hole, level axis), four hooks at the arm ends;
                        a decoy: a Ø40 hole through the cross beam's web at mid height (not a lift point).
* yoke.step    "YK-3"   lifting yoke: a beam with three top holes in one plate (choose by the CoG), two bottom padeyes.
* beam.step    "LB-6"   plain lifting beam: one top padeye, two bottom padeyes 6 m apart.
Parts are named in English, Dutch and German on purpose (HOOK / HIJSHAAK / HAKEN, PADEYE / HIJSOOG / ANSCHLAGLASCHE).
Run with the app's venv from the repository root:  ~/venv/bin/python tasks/0505/make_models.py <out folder>
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from fresing_render.demo_model import geom as G  # noqa: E402

STEEL = (0.85, 0.55, 0.05)   # yellow paint
GREY = (0.35, 0.35, 0.38)
RED = (0.7, 0.1, 0.08)


def padeye(cx, cy, z_base, width=220.0, height=200.0, t=40.0, hole=35.0, along="y", up=True):
    """A padeye plate standing on (up) or hanging from (not up) z_base, its hole's axis level (along x or y)."""
    sgn = 1.0 if up else -1.0
    hz = z_base + sgn * (height - width / 2)            # the hole's centre (the round end's centre)
    if along == "y":                                    # plate in the x-z plane, hole along y
        body = G.box(cx - width / 2, cy - t / 2, min(z_base, hz), width, t, abs(hz - z_base))
        end = G.cyl(width / 2, t, (cx, cy - t / 2, hz), (0, 1, 0))
        h = G.cyl(hole, t + 2, (cx, cy - t / 2 - 1, hz), (0, 1, 0))
    else:
        body = G.box(cx - t / 2, cy - width / 2, min(z_base, hz), t, width, abs(hz - z_base))
        end = G.cyl(width / 2, t, (cx - t / 2, cy, hz), (1, 0, 0))
        h = G.cyl(hole, t + 2, (cx - t / 2 - 1, cy, hz), (1, 0, 0))
    return G.cut(G.fuse(body, end), h), (cx, cy, hz)


def hook(cx, cy, z_top, R=85.0, r=28.0, shank=260.0):
    """A hook welded under a beam end: a shank down from z_top, a bowl (torus piece, axis along y) and its tip."""
    zc = z_top - shank - R
    top_plate = G.box(cx + R - 70, cy - 70, z_top - 30, 140, 140, 30)
    sh = G.cyl(r * 1.15, shank + R + 5, (cx + R, cy, zc - 5), (0, 0, 1))
    bowl = G.torus_piece((cx, cy, zc), (0, 1, 0), (cx + R, cy, zc), 230.0, r)
    return G.fuse(top_plate, sh, bowl), (cx, cy, zc - (R - r))


def hframe():
    a = G.Asm("HF-12 H-frame spreader")
    pts = {"top": [], "bottom": []}
    hx, hy, bh = 1500.0, 1200.0, 300.0                  # arm ends, beam depth (mm); beam tops at z = 0
    a.add(G.Part("CROSS BEAM", G.cut(G.box(-hx, -100, -bh, 2 * hx, 200, bh),
                                     G.cyl(20, 202, (0, -101, -bh / 2 - 60), (0, 1, 0)),     # decoy: a level hole
                                     G.cyl(20, 202, (800, -101, -bh / 2), (0, 1, 0))), STEEL))
    for i, x in enumerate((-hx, hx)):
        a.add(G.Part(f"SIDE BEAM {i + 1}", G.box(x - 110 + (220 if x < 0 else -220) * 0 - (0 if x < 0 else 0),
                                                 -hy - 110, -bh - 1, 220, 2 * hy + 220, bh + 2), STEEL))
    sh, p = padeye(0, 0, 0.0, width=260, height=280, t=50, hole=40, along="y")
    a.add(G.Part("PADEYE TOP", sh, RED))
    pts["top"].append(p)
    names = ["HOOK A", "HOOK B", "HIJSHAAK C", "HAKEN D"]
    k = 0
    for x in (-hx, hx):
        for y in (-hy, hy):
            sh, p = hook(x, y, -bh - 1)
            a.add(G.Part(names[k], sh, GREY))
            pts["bottom"].append(p)
            k += 1
    return a, pts


def yoke():
    a = G.Asm("YK-3 lifting yoke")
    pts = {"top": [], "bottom": []}
    L, bh = 2400.0, 360.0
    a.add(G.Part("YOKE BEAM", G.box(-L / 2, -120, -bh, L, 240, bh), STEEL))
    plate = G.box(-520, -30, 0, 1040, 60, 260)
    holes = []
    for x in (-360.0, 0.0, 360.0):
        holes.append(G.cyl(45, 62, (x, -31, 150), (0, 1, 0)))
        pts["top"].append((x, 0.0, 150.0))
    a.add(G.Part("HIJSOOG PLAAT", G.cut(plate, *holes), RED))
    for i, x in enumerate((-L / 2 + 200, L / 2 - 200)):
        sh, p = padeye(x, 0, -bh, width=200, height=230, t=40, hole=32, along="y", up=False)
        a.add(G.Part(f"ANSCHLAGLASCHE {i + 1}", sh, RED))
        pts["bottom"].append(p)
    # a counterweight box at one end (moves the CoG off the middle: the outer holes then make it hang level)
    a.add(G.Part("BALLAST", G.box(L / 2 - 500, -120, -bh - 200, 400, 240, 200), GREY))
    return a, pts


def beam():
    a = G.Asm("LB-6 lifting beam")
    pts = {"top": [], "bottom": []}
    L, bh = 6400.0, 400.0
    a.add(G.Part("BEAM", G.box(-L / 2, -110, -bh, L, 220, bh), STEEL))
    sh, p = padeye(0, 0, 0.0, width=240, height=260, t=50, hole=38, along="y")
    a.add(G.Part("PADEYE", sh, RED))
    pts["top"].append(p)
    for i, x in enumerate((-3000.0, 3000.0)):
        sh, p = padeye(x, 0, -bh, width=200, height=220, t=40, hole=30, along="y", up=False)
        a.add(G.Part(f"PADEYE {i + 1}", sh, RED))
        pts["bottom"].append(p)
    return a, pts


if __name__ == "__main__":
    import json
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    truth = {}
    for name, fn in (("hframe", hframe), ("yoke", yoke), ("beam", beam)):
        asm, pts = fn()
        G.write_step(asm, os.path.join(out, name + ".step"))
        vol = sum(G.volume(n.shape) for n, *_ in G.walk(asm) if isinstance(n, G.Part))
        truth[name] = {"top": pts["top"], "bottom": pts["bottom"], "volume_mm3": vol,
                       "mass_kg_steel": vol * 1e-9 * 7850}
        print(name, len(pts["top"]), "top", len(pts["bottom"]), "bottom", round(vol * 1e-9 * 7850, 1), "kg")
    with open(os.path.join(out, "truth.json"), "w") as fh:
        json.dump(truth, fh, indent=1)
