"""Study 0755 prototype: the pictures (Blender 5.2.3 as a Python module, Cycles on the processor – web machine,
4 cores, no graphics card).

    ~/venv/bin/python shots.py street nl 1        # a generated street (both sides), from a person's eye and above
    ~/venv/bin/python shots.py house nl row 3     # one house close from the street
    ~/venv/bin/python shots.py inside nl row 3    # the furnished house with the invented product: 3 cameras
"""

from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bl_build as BB  # noqa: E402
import gen  # noqa: E402
import inside as I  # noqa: E402
import inside_mesh as IM  # noqa: E402
import mesh as MS  # noqa: E402

OUT = os.path.join(HERE, "..", "img")
PRODUCT = {"name": "an invented air purifier", "w": 0.42, "d": 0.42, "h": 1.05, "rooms": ["living", "main_bedroom"],
           "keep": 0.8, "side": 0.3}


def road_strip(road, half=3.0, name="road"):
    p = MS.Part(name, "road")
    for a, b in zip(road, road[1:]):
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        for (w0, w1, m) in ((-half, half, "asphalt"), (half, half + 1.8, "pavement"), (-half - 1.8, -half, "pavement")):
            z = 0.0 if m == "asphalt" else 0.12
            pts = [(a[0] + nx * w0, a[1] + ny * w0, z), (b[0] + nx * w0, b[1] + ny * w0, z),
                   (b[0] + nx * w1, b[1] + ny * w1, z), (a[0] + nx * w1, a[1] + ny * w1, z)]
            p.poly(pts, [(q[0], q[1]) for q in pts], "furniture", m)
    return p


BB.STAND["asphalt"] = ((0.10, 0.10, 0.11), "render")
BB.STAND["pavement"] = ((0.50, 0.47, 0.43), "stone")


def street(region="nl", seed=1, level="full"):
    road = [(-60.0, 0.0), (60.0, 0.0)]
    t0 = time.perf_counter()
    ds = gen.street(road, side=1, region=region, seed=seed) + gen.street(road[::-1], side=1, region=region,
                                                                         seed=seed + 100)
    t_gen = time.perf_counter() - t0
    BB.reset()
    sc = BB.setup(1280, 720, 32)
    BB.ground(500, at=(0, 0), z=-0.01)
    BB.add(road_strip(road), "road")
    tris = 0
    t0 = time.perf_counter()
    for k, d in enumerate(ds):
        p = MS.place(MS.build(d, level), d)
        tris += MS.triangles(p)
        BB.add(p, f"b{k:03d} {d['kind']}")
    t_mesh = time.perf_counter() - t0
    BB.cam((-38.0, -2.2, 1.7), (-5.0, 7.0, 4.5), 28)
    t1 = BB.render(os.path.join(OUT, f"street_{region}_{seed}_eye.png"))
    BB.cam((-80.0, -12.0, 32.0), (-10.0, 3.0, 0.0), 32)
    t2 = BB.render(os.path.join(OUT, f"street_{region}_{seed}_above.png"))
    info = {"buildings": len(ds), "kinds": sorted({d["kind"] for d in ds}), "gen_s": round(t_gen, 4),
            "mesh_s": round(t_mesh, 3), "triangles": tris, "render_eye_s": round(t1, 1), "render_above_s": round(t2, 1)}
    print(json.dumps(info))
    return info


def house(region="nl", kind="row", seed=3):
    d = gen.generate(kind, seed, region)
    BB.reset()
    BB.setup(1280, 800, 48)
    BB.ground(300, z=-0.01)
    p = MS.build(d, "full")
    BB.add(p, "house")
    x0 = min(q[0] for q in d["outline"]); x1 = max(q[0] for q in d["outline"])
    y0 = min(q[1] for q in d["outline"])
    top = MS.roof_top(d)
    cx = (x0 + x1) / 2
    dist = max(9.0, (x1 - x0) * 1.3, top * 1.6)
    BB.cam((cx - dist * 0.45, y0 - dist, 1.7), (cx, y0, top * 0.45), 30)
    t = BB.render(os.path.join(OUT, f"house_{region}_{kind}_{seed}.png"))
    print(json.dumps({"kind": kind, "seed": seed, "triangles": MS.triangles(p), "render_s": round(t, 1)}))


def inside(region="nl", kind="row", seed=3, storeys=None):
    d = gen.generate(kind, seed, region, fixed={"storeys": int(storeys)} if storeys else None)
    ins = I.plan(d, PRODUCT)
    for path, value in ins.get("outside", []):     # the plan moved the front door into the hall: the outside follows
        d = gen.edit(d, path, value)
    if ins.get("outside"):
        print("outside changed:", ins["notes"])
        ins = I.plan(d, PRODUCT)
    print("problems:", ins["problems"], "product:", ins["product"])
    res = {}
    for c in ins["cameras"]:
        BB.reset()
        BB.setup(1280, 800, 64 if c["name"] == "room" else 48, sun=(30.0, 200.0))
        BB.ground(300, z=-0.01)
        hide = c["hide"]
        drop, zmax = [], None
        for h in hide:
            if h.startswith("outer:"):
                _o, side, _f = h.split(":")
                drop.append(f"outer:{side}")
            if h.startswith("above:"):
                f = int(h.split(":")[1])
                zmax = d["plinth"] + (f + 1) * d["storey_h"] - IM.SLAB - 0.01
                drop.append("roof")
                drop.append("extra")
        drop.append("fake")
        outp = MS.clip(MS.build(d, "full"), zmax, drop)
        inp = MS.clip(IM.build(d, ins), zmax, drop)
        BB.add(outp, "outside")
        BB.add(inp, "inside")
        BB.cam(tuple(c["at"]), tuple(c["look"]), c["lens"])
        import bpy                       # inside, the eye opens up: a photographer's +1.3 stops (indoor exposure)
        bpy.context.scene.view_settings.exposure = 1.3 if c["name"] == "room" else 0.0
        t = BB.render(os.path.join(OUT, f"inside_{region}_{kind}_{seed}_{c['name']}.png"))
        res[c["name"]] = round(t, 1)
    print(json.dumps({"render_s": res, "rooms": len(ins["rooms"]),
                      "items": sum(len(r.items) for r in ins["rooms"]),
                      "left_out": {r.id: r.left_out for r in ins["rooms"] if r.left_out}}))


def sheet(region="nl", kinds=("row", "detached", "shop"), seeds=(1, 2, 3)):
    """Three kinds x three seeds side by side (the brief's "Done when"), each passing the checks."""
    import checks as C
    BB.reset()
    BB.setup(1600, 900, 32)
    BB.ground(400, z=-0.01)
    gx = 0.0
    for kk, kind in enumerate(kinds):
        for ss, seed in enumerate(seeds):
            d = gen.generate(kind, seed, region)
            assert C.check(d) == [], (kind, seed, C.check(d))
            d["at"] = [ss * 24.0, -kk * 26.0]
            BB.add(MS.place(MS.build(d, "full"), d), f"{kind} {seed}")
    BB.cam((-28.0, -80.0, 30.0), (24.0, -26.0, 3.0), 30)
    t = BB.render(os.path.join(OUT, f"sheet_{region}.png"))
    print(json.dumps({"sheet": region, "render_s": round(t, 1)}))


def mapped():
    """Three invented outlines of real shapes (no real address) through from_map: an L corner house, a block round an
    inner yard, a slanted corner building – with two roads."""
    sys.path.insert(0, os.path.join(HERE, "..", "tests"))
    import checks as C
    import test_proto as T
    BB.reset()
    BB.setup(1280, 800, 48)
    BB.ground(400, z=-0.01)
    cases = [(T.L_CORNER, {"building": "house"}, (), (0, 0)),
             (T.RING, {"building": "apartments", "building:levels": "4"}, (T.YARD,), (24, 6)),
             (T.SLANT, {"building": "retail", "height": "9.5"}, (), (-28, 4))]
    for k, (pts, tags, holes, off) in enumerate(cases):
        pw = [(x + off[0], y + off[1]) for x, y in pts]
        hw = [[(x + off[0], y + off[1]) for x, y in h] for h in holes]
        d = gen.from_map(pw, tags, roads=[[(-60, -4), (80, -4)]], holes=hw)
        assert C.check(d) == [], C.check(d)
        BB.add(MS.place(MS.build(d, "full"), d), f"map {k}")
        print(d["kind"], d["storeys"], d["roof"]["type"], d["generated"]["came"], d["generated"]["left_out"])
    BB.add(road_strip([(-60.0, -4.0), (80.0, -4.0)], 3.0), "road")
    BB.cam((-30.0, -48.0, 26.0), (8.0, 10.0, 3.0), 30)
    t = BB.render(os.path.join(OUT, "map_outlines.png"))
    print(json.dumps({"map": True, "render_s": round(t, 1)}))


if __name__ == "__main__":
    what = sys.argv[1]
    a = sys.argv[2:]
    if what == "street":
        street(a[0], int(a[1]))
    elif what == "house":
        house(a[0], a[1], int(a[2]))
    elif what == "inside":
        inside(a[0], a[1], int(a[2]), a[3] if len(a) > 3 else None)
    elif what == "sheet":
        sheet(a[0])
    elif what == "map":
        mapped()
