"""Task 0860d: pictures of the things inside – every kind of thing in a row, and the seven kinds of workshop furnished,
from the door at eye height and from above with the roof off. The app's own scene (``maker_workshop.new_from`` with its
hooks); invented workshops only.

    ~/venv/bin/python tasks/0860/things_sheet.py --out <folder> --row near,far,goods
    ~/venv/bin/python tasks/0860/things_sheet.py --out <folder> --kinds shed,small --views door,above
    ~/venv/bin/python tasks/0860/things_sheet.py --out <folder> --join tasks/0860/img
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

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_kinds as K  # noqa: E402
from fresing_render.core import workshop_things as T  # noqa: E402

SHOW = {"shed": ("M", 1, 0.6), "small": ("M", 3, 0.5), "machine": ("M", 5, 0.6), "fabrication": ("M", 8, 1.0),
        "assembly": ("M", 5, 1.0), "warehouse": ("M", 5, 0.8), "shipyard": ("M", 7, 1.9)}      # size, number, exposure
GROUPS = (("workbench", 0, 1000), ("workbench", 1, 0), ("cabinet", 0, 0), ("cabinet", 1, 0), ("cabinet", 2, 0), ("shelf", 0, 0), ("shelf", 1, 0),
          ("bin", 0, 0), ("bin", 1, 0), ("bin", 2, 0), ("pallet", 0, 0), ("pallet", 1, 0), ("pallet", 2, 0), ("pallet", 3, 0), ("screen", 0, 0),
          ("screen", 1, 0), ("steel_rack", 0, 0), ("racking", 0, 0), ("desk", 0, 0), ("desk", 1, 0),
          ("drawers", 0, 0), ("drawers", 1, 0), ("gas_rack", 0, 0), ("trolley", 0, 0), ("ibc", 0, 0), ("covered", 0, 0), ("covered", 1, 0), ("weld_table", 0, 0),
          ("trestles", 0, 0), ("trestles", 1, 0), ("pallet_truck", 0, 0), ("drums", 0, 0))


def start():
    import bpy

    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import workspaces
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


def light(sc, sun_az=215.0):
    import look_sheet as LS
    LS.world(sun_az=sun_az)


def shoot(sc, path, loc, to, lens, ev, res, samples, threads):
    import look_sheet as LS
    LS.CAMS["x"] = (loc, to, lens, ev)
    sc.render.threads_mode, sc.render.threads = "FIXED", threads
    sc.render.engine = "CYCLES"
    return LS.render(path, "x", res, samples, True, 0.02)


def row(mode, path, a):
    import bpy

    from fresing_render.blender import maker_things as MT
    from fresing_render.blender import props_scale as PS
    sc = start()
    sc.fresing.props_detail = "LIGHT" if mode == "far" else "DETAILED"
    light(sc)
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.36, 0.35, 1)
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.data.materials.append(m)
    x, y, deep = 0.0, 0.0, 0.0
    if mode == "goods":
        for i in range(T.LOADS):
            ob = MT._load_object(i, True)
            ob = ob.copy()
            ob.location = ((i % 10) * 1.65, (i // 10) * 2.4, 0)
            sc.collection.objects.link(ob)
        shoot(sc, path, (7.4, -9.5, 5.2), (7.4, 2.0, 0.4), 32, 0.0, a.res, a.samples, a.threads)
        return
    for kind, look, more in GROUPS:
        ln, dp, hi = T.KINDS[kind].size
        if x + ln > 15.5:
            x, y = 0.0, y + deep + 2.0
            deep = 0.0
        q = {"id": "t1", "kind": kind, "x": x + ln / 2, "y": y, "turn": 0.0, "length": ln, "depth": dp, "height": hi, "hand": True, "look": look + more}
        if kind == "racking":
            q.update(levels=3, load=0.75)
        ob = bpy.data.objects.new(kind, MT.mesh_for(q, look + more))
        ob.matrix_basis = MT.matrix(q, [], 0)
        sc.collection.objects.link(ob)
        MT.ensure_modifiers(ob, sc)
        x, deep = x + ln + 0.45, max(deep, dp)
    _ = PS
    shoot(sc, path, (7.4, -11.5, 9.0), (7.4, 4.2, 0.2), 27, 0.0, a.res, a.samples, a.threads)


def room(kind, view, path, a):
    import bpy

    from fresing_render.blender import maker_things as MT
    from fresing_render.blender import maker_workshop as MW
    sc = start()
    size, n, ev = SHOW[kind]
    ws = G.make(kind, a.size or size, a.number or n).ws
    t = time.perf_counter()
    MW.new_from(sc, ws)
    whole = time.perf_counter() - t
    hall = [ws.nodes[k] for k in ws.rooms[0].nodes]
    L, B, e = max(p[0] for p in hall), max(p[1] for p in hall), ws.rooms[0].eaves
    light(sc)
    import look_sheet as LS
    LS.ground(sc.collection, True)
    LS.PEOPLE = ((L * 0.62, B * 0.60, 200.0),) if kind != "shed" else ()
    LS.people(sc.collection)
    print(kind, size, n, f"{L:.0f} x {B:.0f} m, eaves {e:.1f}, {len(MT.objects(sc))} things, made in {whole:.1f} s", flush=True)
    if view == "above":
        for ob in list(MW.objects(sc).values()):
            name = ob[MW.TAG]
            if name.startswith(("roof", "steel", "lamps", "gable", "purlin", "truss")):
                ob.hide_render = True
        for r in ws.rooms[1:]:
            pass
        from fresing_render.blender import maker_cranes, tree_maps
        with tree_maps.operation():
            for r in maker_cranes.roots(sc).values():
                stack = [r]
                while stack:
                    o = stack.pop()
                    o.hide_render = True
                    stack += tree_maps.children(o)
        cx, cy = L / 2, B / 2
        d = max(L, B * 16 / 9 * 1.05) * 0.78 + e * 0.6
        return shoot(sc, path, (cx, cy - d * 0.36, d * 1.15), (cx, cy + B * 0.02, 0.0), 32, 0.3, a.res, a.samples, a.threads)
    best = (0.0,)
    rows = T.rows(ws)
    for door in (o for o in ws.openings if o.kind != "window"):          # the door and the way to look that show most
        w = next(q for q in ws.walls if q.id == door.wall)
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        ln = math.hypot(bx - ax, by - ay)
        x, y, ux, uy = ax + (bx - ax) * door.at / ln, ay + (by - ay) * door.at / ln, (bx - ax) / ln, (by - ay) / ln
        for nx, ny in ((-uy, ux), (uy, -ux)):
            px, py = x + nx * 0.9, y + ny * 0.9
            if not W._point_in([ws.nodes[k] for k in ws.rooms[0].nodes], px, py):
                continue
            for k in range(-5, 6):
                g = math.atan2(ny, nx) + math.radians(k * 8)
                v = 0.0
                for q in rows:
                    dx, dy = q["x"] - px, q["y"] - py
                    d, off = math.hypot(dx, dy), abs((math.atan2(dy, dx) - g + math.pi) % (2 * math.pi) - math.pi)
                    if d > (1.0 if kind == "shed" else 4.0) and off < 0.66:
                        v += q["length"] * min(q["height"], 3.0) / d ** 1.3
                if v > best[0]:
                    best = (v, px, py, g)
    _v, x, y, g = best
    tx, ty = x + 10 * math.cos(g), y + 10 * math.sin(g)
    return shoot(sc, path, (x, y, 1.65), (tx, ty, 1.45), 20, ev, a.res, a.samples, a.threads)


def join(folder, out):
    import sheets as SH
    SH.TILES, SH.OUT = folder, out
    rows = []
    for kind in K.ORDER:
        rows.append([(f"{kind}_{v}.png", K.table()[kind]["words"] + ", " + w) for v, w in (("door", "from the door"), ("above", "from above, roof off"))])
    SH.save(SH.grid(rows, 960, 540, heads=["", ""]), "things_kinds.jpg", 84)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--row", default="")
    ap.add_argument("--kinds", default="")
    ap.add_argument("--views", default="door,above")
    ap.add_argument("--size", default="")
    ap.add_argument("--number", type=int, default=0)
    ap.add_argument("--res", type=int, default=960)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--join", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.join:
        return join(a.out, os.path.abspath(a.join))
    for m in filter(None, a.row.split(",")):
        row(m, os.path.join(a.out, f"row_{m}.png"), a)
    for kind in filter(None, a.kinds.split(",")):
        for v in a.views.split(","):
            room(kind, v, os.path.join(a.out, f"{kind}_{v}.png"), a)
    _ = W


if __name__ == "__main__":
    main()
