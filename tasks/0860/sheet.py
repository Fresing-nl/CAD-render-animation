"""Task 0860a: six workshops of every kind, from outside and inside – built from the generator's settings as the app builds
them (parts, looks, cranes), the loose things as plain shapes of the right size (their models are task 0860d's). Venv's bpy,
no graphics card; invented workshops only.

    ~/venv/bin/python tasks/0860/sheet.py --out <folder> --kinds shed,small         # the pictures, one process
    ~/venv/bin/python tasks/0860/sheet.py --out <folder> --join tasks/0860/img      # … into one sheet per kind
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "0621"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "0635", "proto"))

from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_kinds as K  # noqa: E402

EXAMPLES = (("S", 1), ("S", 2), ("M", 3), ("M", 4), ("L", 5), ("L", 6))
COLOURS = {"racking": (0.10, 0.18, 0.45), "steel_rack": (0.25, 0.27, 0.30), "workbench": (0.45, 0.32, 0.18),
           "cabinet": (0.45, 0.06, 0.04), "shelf": (0.40, 0.42, 0.44), "screen": (0.50, 0.09, 0.03),
           "bin": (0.10, 0.28, 0.14), "pallet": (0.50, 0.38, 0.22), "desk": (0.70, 0.68, 0.62), "load": (0.48, 0.36, 0.22),
           "person": (0.8, 0.35, 0.02)}


def boxes(q: dict) -> list:
    """A loose thing as boxes in its own frame: (colour, x0, x1, y0, y1, z0, z1)."""
    a, b, h, c = q["length"] / 2, q["depth"] / 2, q["height"], q["kind"]
    if c in ("workbench", "desk"):
        return [(c, -a, a, -b, b, h - 0.05, h)] + [(c, x, x + 0.06, -b, b, 0, h - 0.05) for x in (-a, a - 0.06)]
    if c == "racking":
        n, lv = max(1, round(q["length"] / 2.8)), q["levels"]
        out = [(c, -a + i * 2.8 - 0.05, -a + i * 2.8 + 0.05, s, s + 0.1, 0, h) for i in range(n + 1)
               for s in (-b, -0.15, 0.05, b - 0.1)]
        r = G.Rng(int(q["id"][1:]), "load")
        for k in range(lv):
            z = k * 1.9
            if k:
                out += [("screen", -a, a, s, s + 0.05, z - 0.12, z) for s in (-b, -0.15, 0.1, b - 0.05)]
            for i in range(n * 3):
                for s in (-b + 0.05, 0.12):
                    if r.u() < q["load"]:
                        x = -a + 0.12 + i * 2.8 / 3
                        out.append(("load", x, x + 0.8, s, s + 1.0, z, z + r.between(0.7, 1.5)))
        return out
    if c in ("shelf", "steel_rack"):
        return [(c, -a, a, -b, b, z, z + 0.05) for z in (0.3, h * 0.5, h - 0.1)] + \
               [(c, x, x + 0.06, -b, b, 0, h) for x in (-a, a - 0.06)]
    return [(c, -a, a, -b, b, 0.0, h)]


def things(ws, col):
    import bpy
    v, f, slot, names = [], [], [], list(COLOURS)
    for q in ws.more[G.THINGS_KEY]:
        t = math.radians(q["turn"])
        cs, sn = math.cos(t), math.sin(t)
        for c, x0, x1, y0, y1, z0, z1 in boxes(q):
            i = len(v)
            v += [(q["x"] + x * cs - y * sn, q["y"] + x * sn + y * cs, z) for z in (z0, z1) for y in (y0, y1)
                  for x in (x0, x1)]
            f += [tuple(i + k for k in p) for p in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2),
                                                    (1, 3, 7, 5))]
            slot += [names.index(c)] * 6
    me = bpy.data.meshes.new("things")
    me.from_pydata(v, [], f)
    for n in names:
        me.materials.append(colour(n, COLOURS[n]))
    me.polygons.foreach_set("material_index", slot)
    col.objects.link(bpy.data.objects.new("things", me))


def colour(name, rgb):
    import bpy
    m = bpy.data.materials.get("s " + name) or bpy.data.materials.new("s " + name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"].inputs
    b["Base Color"].default_value, b["Roughness"].default_value = (*rgb, 1.0), 0.6
    return m


def cranes(ws, col):
    import bpy
    from mathutils import Matrix

    from fresing_render.blender import workshop_crane as BC
    from fresing_render.core import ral as RAL
    from fresing_render.core import workshop_crane as C
    from fresing_render.core import workshop_runway as R
    for p in R.plan(ws):
        for k, piece in ((k, q) for k, rows in C.parts(p.crane).items() for q in rows if k != "remote"):
            me = bpy.data.meshes.new(piece.name)
            for look in piece.looks:
                ral = C.colour_of(p.crane, look) if look in C.LOOKS else ""
                rgb = RAL.parse_colour(ral) if ral else None
                me.materials.append(colour("crane " + look + ral, rgb[1] if rgb else (0.30, 0.31, 0.32)))
            BC._write(me, piece)
            ob = bpy.data.objects.new(piece.name, me)
            ob.matrix_world = Matrix(p.matrix)
            col.objects.link(ob)


def picture(kind, size, n, view, path, res, samples, threads):
    import bpy
    import look_sheet as LS

    from fresing_render.blender import maker_looks as ML
    from fresing_render.blender import maker_looks_floors as MF
    from fresing_render.core import workshop as W
    from fresing_render.core import workshop_looks as WL
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.context.scene.collection
    ws = G.make(kind, size, n).ws
    for o in ws.openings:                                 # every third big door stands open
        if o.kind in ("roller", "sectional") and int(o.id[1:]) % 3 == 1:
            o.open = 0.8
    ctx = WL.Context(ws)
    for name, part in W.parts(ws, "full").items():
        faces = {km: ctx.face(name, *km) for km in dict.fromkeys(zip(part.K, part.M))}
        mats = {km: ML.material(r, r.age or ws.weather) for km, r in faces.items()}
        LS.mesh_object(name, part, [mats[km] for km in zip(part.K, part.M)], col)
    MF.make_map(ws, [o for o in col.objects if o.name.startswith("floor ")])
    things(ws, col)
    cranes(ws, col)
    xs, ys = [p[0] for p in ws.nodes.values()], [p[1] for p in ws.nodes.values()]
    hall = [ws.nodes[k] for k in ws.rooms[0].nodes]
    L, B, e = max(xs), max(ys), ws.rooms[0].eaves
    hl, size_ = max(p[0] for p in hall), math.hypot(L, B)
    LS.PEOPLE = ((-1.6, -1.2, 200.0),) + (((hl * 0.52, 1.6, 120.0),) if hl > 7.0 else ())
    LS.ground(col, False)
    LS.world(sun_az=215.0)
    LS.lamps(ws, col, power=450.0 * (e / 9.0) ** 2 + 60.0)
    LS.people(col)
    if view == "out":
        d = size_ * 0.52 + 3.5
        LS.CAMS[view] = ((-0.80 * d, -0.80 * d, e * 0.8 + 0.10 * size_ + 1.0), (0.40 * L, 0.36 * B, e * 0.45), 28.0, 0.0)
    else:
        z = min(max(1.7, e * 0.5), 7.0)
        LS.CAMS[view] = ((min(2.2, hl * 0.2), min(2.0, B * 0.2), z), (hl * 0.62, B * 0.72, min(e * 0.30, z)), 18.0, 1.4)
    bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = "FIXED", threads
    return LS.render(path, view, res, samples, True)


def join(folder: str, out: str):
    import sheets as SH
    SH.TILES, SH.OUT = folder, out
    for kind in K.ORDER:
        rows = []
        for view in ("out", "in"):
            for i in (0, 3):
                row = []
                for size, n in EXAMPLES[i:i + 3]:
                    ws = G.make(kind, size, n).ws
                    c = [p for k, p in ws.nodes.items() if k in "ABCD"]
                    row.append((f"{kind}_{size}_{n}_{view}.png", f"number {n} · {K.SIZE_WORDS[size].lower()} · "
                                f"{max(p[0] for p in c):.0f} x {max(p[1] for p in c):.0f} m, eaves {ws.rooms[0].eaves:.1f} m"
                                if view == "out" else f"number {n}, inside"))
                rows.append(row)
        words = K.table()[kind]["words"]
        SH.save(SH.grid(rows, 480, 270, heads=[words, "", ""]), f"{kind}.jpg", 80)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--kinds", default=",".join(K.ORDER))
    ap.add_argument("--views", default="out,in")
    ap.add_argument("--examples", type=int, default=6)
    ap.add_argument("--res", type=int, default=640)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--join", default="")
    a = ap.parse_args()
    if a.join:
        return join(a.out, os.path.abspath(a.join))
    os.makedirs(a.out, exist_ok=True)
    for kind in a.kinds.split(","):
        for size, n in EXAMPLES[:a.examples]:
            for view in a.views.split(","):
                path = os.path.join(a.out, f"{kind}_{size}_{n}_{view}.png")
                if not os.path.exists(path):
                    t = time.time()
                    s = picture(kind, size, n, view, path, a.res, a.samples, a.threads)
                    print(kind, size, n, view, f"{s} s, {time.time() - t:.0f} s in all", flush=True)


if __name__ == "__main__":
    main()
