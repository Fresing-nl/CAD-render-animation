"""Task 0838d, round 2: four invented large, slow vessels as projects for the wake pictures – a 90 m coaster, a 150 m tanker,
a 230 m bulk carrier, a 91 m barge. Nobody's design: sections of a flat bottom, a round bilge and straight sides, a few boxes
on deck.

    ~/venv/bin/python tasks/0838/make_ships.py <work folder> <coaster|tanker|bulk|barge>

Writes <work>/boat/boat_<kind>.step / .blend / .json as ``tasks/0597/wake/make_boat.py`` does. x to the bow, the transom at
x = 0, z = 0 the waterline, mm in the STEP."""
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)

# length, half beam, draught, freeboard, share of the length the bow narrows over, how full it is, … the stern, its width
SHIPS = {"coaster": dict(L=90.0, hb=7.0, T=5.0, fb=2.6, fore=0.24, full=2.2, aft=0.20, tr=0.62, col=(0.10, 0.20, 0.36)),
         "tanker": dict(L=150.0, hb=11.5, T=8.5, fb=4.0, fore=0.20, full=2.5, aft=0.22, tr=0.55, col=(0.42, 0.08, 0.06)),
         "bulk": dict(L=230.0, hb=16.1, T=12.2, fb=5.8, fore=0.16, full=2.7, aft=0.20, tr=0.55, col=(0.05, 0.16, 0.13)),
         "barge": dict(L=91.0, hb=13.7, T=3.2, fb=2.8, fore=0.0, full=2.0, aft=0.0, tr=1.0, col=(0.20, 0.21, 0.23))}


def sections(p):
    L, hb, T, fb = p["L"], p["hb"], p["T"], p["fb"]
    out = []
    if not p["fore"]:                            # the barge: raked ends, square corners
        for x, zk in ((0.0, -0.4), (0.09 * L, -T), (0.91 * L, -T), (L, -0.4)):
            out.append((x, hb, hb, zk, fb))
        return out
    xs = [0.0, 0.04, 0.09, 0.14, p["aft"], 0.35, 0.6] + [1.0 - p["fore"] * (1.0 - q) for q in
                                                         (0.0, 0.2, 0.4, 0.55, 0.7, 0.82, 0.91, 0.97, 1.0)]
    for s in xs:
        w = floor = 1.0
        zk = -T
        if s < p["aft"]:
            q = 1.0 - s / p["aft"]
            w, floor, zk = 1.0 - (1.0 - p["tr"]) * q ** 2, max(1.0 - 1.25 * q, 0.04), -T + (0.97 * T) * max(q - 0.35, 0.0) / 0.65
        if s > 1.0 - p["fore"]:
            q = (s - 1.0 + p["fore"]) / p["fore"]
            w, floor = max((1.0 - q ** p["full"]) ** 0.75, 0.02), max((1.0 - q ** 1.4) * 0.9, 0.015)
        out.append((s * L, hb * w, hb * w * floor, zk, fb * (1.0 + 0.55 * max((s - 0.8) / 0.2, 0.0) ** 2)))
    return out


def build(kind: str):
    from fresing_render.demo_model import geom as g
    p = SHIPS[kind]
    mm = 1000.0

    def ring(x, w, f, zk, zs):
        r = min(0.35 * p["T"], 0.6 * (zs - zk))
        half = [(f, zk), (f + 0.75 * (w - f), zk + 0.25 * r), (w, zk + r), (w, zs)]
        lean = 0.35 * max(x / p["L"] - 0.9, 0.0) * 10.0 * (0.0 if kind == "barge" else 1.0)       # the stem rakes forward
        pts = [(x + lean * z / 3.0 if z > 0 else x, -y, z) for y, z in half] + [(x + lean * z / 3.0 if z > 0 else x, y, z)
                                                                               for y, z in reversed(half)]
        return [tuple(v * mm for v in q) for q in pts]
    root = g.Asm("SHIP " + kind.upper())
    white, grey, hatch = (0.84, 0.85, 0.84), (0.45, 0.47, 0.49), (0.40, 0.17, 0.11)
    root.add(g.Part("HULL", g.loft([ring(*q) for q in sections(p)], ruled=True), p["col"]))
    L, hb, fb = p["L"], p["hb"], p["fb"]

    def box(name, x, w, z, dx, h, col):
        root.add(g.Part(name, g.box(x * mm, -w * mm, z * mm, dx * mm, 2 * w * mm, h * mm), col))
    if kind == "barge":
        for i in range(3):
            box(f"CARGO {i + 1}", (0.16 + 0.24 * i) * L, 0.62 * hb, fb + 0.02, 0.18 * L, 3.5 + i, grey)
    else:
        box("HOUSE", 0.05 * L, 0.72 * hb, fb + 0.02, 0.10 * L, 1.35 * hb, white)
        box("BRIDGE", 0.09 * L, 0.98 * hb, fb + 0.04 + 1.35 * hb, 0.045 * L, 2.8, white)
        box("FUNNEL", 0.03 * L + 0.1, 0.18 * hb, fb + 0.06, 0.016 * L, 1.6 * hb, p["col"])
        n = 7 if kind == "bulk" else 4
        for i in range(n):
            box(f"HATCH {i + 1}", (0.19 + 0.66 * i / n) * L, 0.55 * hb, fb + 0.02, 0.50 / n * L, 1.6, hatch if kind == "bulk" else grey)
    return root, p


def main(work: str, kind: str) -> None:
    import bpy  # noqa: I001 - (first: it brings addon_utils)
    import addon_utils
    from mathutils import Vector

    import fresing_render
    from fresing_render.demo_model import geom as g
    work = os.path.join(work, "boat")
    os.makedirs(work, exist_ok=True)
    t0 = time.time()
    root, p = build(kind)
    step = os.path.join(work, f"boat_{kind}.step")
    g.write_step(root, step)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = work
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    from fresing_render.blender import build as B
    s = sc.fresing
    s.background, s.env_detail = "SEA", "DETAILED"
    bpy.context.view_layer.update()
    low = min((ob.matrix_world @ Vector(c)).z for ob in B.iter_parts(sc) for c in ob.bound_box)
    s.water_level = p["T"]
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, f"boat_{kind}.blend"))
    with open(os.path.join(work, f"boat_{kind}.json"), "w", encoding="utf-8") as fh:
        json.dump({"kind": kind, "low": low if abs(low) > 0.01 else -p["T"], "seconds": round(time.time() - t0, 1)}, fh)
    print(kind, "low", low, round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main(*sys.argv[1:3])
