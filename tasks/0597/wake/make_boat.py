"""Study 0597 W: two invented fast boats as projects for the wake pictures – a 9 m RIB-like boat and a 24 m
crew-boat-like monohull. Nobody's design: a deep-V hull lofted through a handful of stations (the idea of stations
with deadrise and a bow that narrows is study 0312's ``tools/vessels_proto/hulls.py`` ``monohull``; nothing of its
code is copied – these are OpenCascade lofts written here), tubes, a console or a wheelhouse, outboards. Every part
is one solid (``demo_model/geom.write_step`` refuses anything else).

    ~/venv/bin/python tasks/0597/wake/make_boat.py <work folder> [rib|crew]

Writes <work>/boat_<kind>.step, imports it with the app's own importer (Normal), sets the open sea with the
waterline at the boat's own draught and saves <work>/boat_<kind>.blend (+ boat_<kind>.json: sizes, seconds).
x to the bow, the transom at x = 0, z = 0 the waterline at rest, mm in the STEP.
"""
import json
import math
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, ROOT)

BOATS = {
    # length, hull half beam, draught at rest, freeboard, deadrise (rise per half beam), where the bow starts to narrow
    "rib": dict(L=9.0, hb=1.05, T=0.45, fb=0.55, dead=0.36, bow=0.42, tube=0.26, prop_dia=0.42),
    "crew": dict(L=24.0, hb=3.1, T=1.25, fb=1.7, dead=0.28, bow=0.50, tube=0.0, prop_dia=0.9),
}
N_ST = 15


def _stations(p):
    """Per station: x, the hull's half width, the keel's z, the chine (y, z), the sheer (y, z) – metres."""
    out = []
    for i in range(N_ST):
        s = i / (N_ST - 1)
        hw = p["hb"]
        if s > p["bow"]:
            q = (s - p["bow"]) / (1.0 - p["bow"])
            hw *= max(math.sqrt(max(1.0 - q ** 2.3, 0.0)), 0.035)
        if s < 0.1:
            hw *= 0.94 + 0.06 * s / 0.1
        zk = -p["T"] + (p["T"] + 0.75 * p["fb"]) * max(0.0, (s - 0.62) / 0.38) ** 2.2
        yc = 0.86 * hw
        zc = zk + p["dead"] * yc + 0.02 * p["T"]
        zs = p["fb"] * (1.0 + 0.45 * s * s)
        ys = hw * (1.0 + 0.06 * (1.0 - s))
        out.append((s * p["L"], hw, zk, (yc, min(zc, zs - 0.05)), (ys, zs)))
    return out


def build(kind: str):
    from fresing_render.demo_model import geom as g
    p = BOATS[kind]
    st = _stations(p)
    mm = 1000.0

    def pt(x, y, z):
        return (x * mm, y * mm, z * mm)
    hull = g.loft([[pt(x, 0.0, zk), pt(x, -yc, zc), pt(x, -ys, zs), pt(x, ys, zs), pt(x, yc, zc)]
                   for x, hw, zk, (yc, zc), (ys, zs) in st], ruled=True)
    root = g.Asm("FAST BOAT " + kind.upper())
    grey, dark, white, orange, black = (0.32, 0.34, 0.36), (0.10, 0.11, 0.12), (0.86, 0.87, 0.86), (0.85, 0.33, 0.05), \
        (0.03, 0.03, 0.03)
    root.add(g.Part("HULL", hull, dark if kind == "rib" else (0.80, 0.42, 0.06)))
    L, hb, fb = p["L"], p["hb"], p["fb"]
    if p["tube"]:
        r = p["tube"]
        for side, name in ((1.0, "TUBE PS"), (-1.0, "TUBE SB")):
            secs = []
            for x, hw, zk, (yc, zc), (ys, zs) in st:
                s = x / L
                rr = r * (1.0 if s < 0.85 else max(0.35, 1.0 - (s - 0.85) / 0.15 * 0.65))
                cy, cz = side * (ys + 0.55 * rr) if s < 0.999 else side * 0.03, zs + 0.15 * r
                secs.append([pt(x, cy + rr * math.cos(a), cz + rr * math.sin(a))
                             for a in [k * math.pi / 4 for k in range(8)]])
            root.add(g.Part(name, g.loft(secs, ruled=True), orange))
        deck = fb + 0.02
        root.add(g.Part("CONSOLE", g.fuse(g.box(0.40 * L * mm, -0.42 * mm, deck * mm, 0.9 * mm, 0.84 * mm, 1.05 * mm),
                                          g.box((0.40 * L + 0.74) * mm, -0.36 * mm, (deck + 1.0) * mm, 0.08 * mm, 0.72 * mm,
                                                0.45 * mm)), white))
        root.add(g.Part("SEAT", g.box(0.25 * L * mm, -0.45 * mm, deck * mm, 0.55 * mm, 0.9 * mm, 0.78 * mm), grey))
        frame = g.fuse(g.beam(pt(0.9, -0.85, deck), pt(0.55, -0.80, deck + 1.9), 70.0),
                       g.beam(pt(0.9, 0.85, deck), pt(0.55, 0.80, deck + 1.9), 70.0),
                       g.beam(pt(0.55, -0.86, deck + 1.9), pt(0.55, 0.86, deck + 1.9), 70.0))
        root.add(g.Part("STERN FRAME", frame, grey))
        for y, name in ((0.42, "OUTBOARD PS"), (-0.42, "OUTBOARD SB")):
            eng = g.fuse(g.box(-0.55 * mm, (y - 0.19) * mm, 0.35 * mm, 0.62 * mm, 0.38 * mm, 0.62 * mm),
                         g.box(-0.42 * mm, (y - 0.07) * mm, -0.62 * mm, 0.22 * mm, 0.14 * mm, 1.0 * mm))
            root.add(g.Part(name, eng, black))
    else:
        deck = fb + 0.03
        house = g.fuse(g.box(0.50 * L * mm, -0.70 * hb * mm, deck * mm, 0.27 * L * mm, 1.4 * hb * mm, 2.5 * mm),
                       g.box(0.53 * L * mm, -0.60 * hb * mm, (deck + 2.5) * mm, 0.17 * L * mm, 1.2 * hb * mm, 1.9 * mm))
        root.add(g.Part("WHEELHOUSE", house, white))
        root.add(g.Part("MAST", g.fuse(g.cyl(60.0, 3200.0, pt(0.60 * L, 0.0, deck + 4.4)),
                                       g.box((0.60 * L - 0.03) * mm, -0.9 * mm, (deck + 6.6) * mm, 0.06 * mm, 1.8 * mm, 0.08 * mm)),
                        grey))
        root.add(g.Part("BOW FENDER", g.box((L - 0.9) * mm, -0.55 * mm, (fb * 1.05) * mm, 0.75 * mm, 1.1 * mm, 0.75 * mm),
                        black))
        rail = g.fuse(*[g.cyl(30.0, 1000.0, pt(x, y, deck)) for x in (1.0, 4.0, 7.0, 10.0) for y in (-0.9 * hb, 0.9 * hb)],
                      g.beam(pt(1.0, -0.9 * hb, deck + 1.0), pt(10.0, -0.9 * hb, deck + 1.0), 50.0),
                      g.beam(pt(1.0, 0.9 * hb, deck + 1.0), pt(10.0, 0.9 * hb, deck + 1.0), 50.0),
                      g.box(0.9 * mm, -0.9 * hb * mm, (deck - 0.04) * mm, 9.2 * mm, 1.8 * hb * mm, 0.05 * mm))
        root.add(g.Part("AFT RAIL", rail, grey))
    return root, p


def main(work: str, kind: str) -> None:
    import bpy
    import addon_utils
    from mathutils import Vector

    import fresing_render
    from fresing_render.demo_model import geom as g
    os.makedirs(work, exist_ok=True)
    t0 = time.time()
    root, p = build(kind)
    step = os.path.join(work, f"boat_{kind}.step")
    g.write_step(root, step)
    t_step = time.time() - t0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = work
    t1 = time.time()
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    from fresing_render.blender import build as B
    s = sc.fresing
    s.background, s.env_detail = "SEA", "DETAILED"
    bpy.context.view_layer.update()
    low = min((ob.matrix_world @ Vector(c)).z for ob in B.iter_parts(sc) for c in ob.bound_box)
    rootz = min(ob.matrix_world.translation.z for ob in sc.objects if ob.parent is None and ob.type == "EMPTY")
    s.water_level = float(rootz - low)             # the STEP's z = 0 is the waterline (a RIB's lowest: its outboards)
    blend = os.path.join(work, f"boat_{kind}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    out = {"kind": kind, "step": step, "blend": blend, "length_m": p["L"], "half_beam_m": p["hb"] + 2 * p["tube"],
           "draught_m": p["T"], "prop_dia_m": p["prop_dia"], "parts": g.count_parts(root),
           "step_s": round(t_step, 1), "import_s": round(time.time() - t1, 1), "low": low, "water_level": s.water_level}
    with open(os.path.join(work, f"boat_{kind}.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.endswith(".py")]
    main(a[0], a[1] if len(a) > 1 else "rib")
