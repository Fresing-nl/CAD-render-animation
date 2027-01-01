"""Task 0860d, round 2: pictures of the things close up. One thing (or a few side by side) on a workshop floor, from any place;
the near form instead with ``--near``, one mid-grey with a low sun with ``--grey``. Invented things only.

    ~/venv/bin/python tasks/0860/close_sheet.py --out x.png --things workbench:1001 --cam 0.5,-1.0,1.6 --to 0,0,0.95
    … --things "pallet:0:0:0:0,load:2:1.5:0:0"          (kind:look:x:y:turn; "load" = the racks' goods)
"""

from __future__ import annotations

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import things_sheet as TS  # noqa: E402

from fresing_render.core import workshop_things as T  # noqa: E402


def thing(sc, text, near):
    import bpy

    from fresing_render.blender import maker_workshop_things as MT
    p = (text.split(":") + ["0"] * 5)[:5]
    kind, look, x, y, turn = p[0], int(p[1]), *map(float, p[2:])
    if kind == "load":
        me = MT._load_object(look, True).data if near else MT.close_load(look)
        ob = bpy.data.objects.new("load", me)
        obs = [ob]
    else:
        ln, dp, hi = T.KINDS[kind].size
        q = {"id": "t1", "kind": kind, "x": 0.0, "y": 0.0, "turn": 0.0, "length": ln, "depth": dp, "height": hi}
        if kind == "racking":
            q.update(levels=2, load=0.85)
        ob = bpy.data.objects.new(kind, MT.mesh_for(q, look) if near else MT.close_mesh(q, look))
        obs = [ob]
        if kind == "racking":
            for lx, ly, lz, a, which in T.rack_loads(ln, dp, 2, 0.85, look):
                o = bpy.data.objects.new("goods", MT._load_object(which, True).data if near else MT.close_load(which))
                o.location, o.rotation_euler = (lx, ly, lz), (0, 0, a)
                o.parent = ob
                obs.append(o)
        if near and "fr_lod" in ob.data.attributes:
            lod = bpy.data.objects.new("lod", ob.data)
            _ = lod
    for o in obs:
        sc.collection.objects.link(o)
    ob.location, ob.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
    if near and kind != "load":
        MT.ensure_modifiers(ob, sc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--things", required=True)
    ap.add_argument("--cam", default="0.6,-1.2,1.6")
    ap.add_argument("--to", default="0,0,0.9")
    ap.add_argument("--lens", type=float, default=35)
    ap.add_argument("--ev", type=float, default=0.0)
    ap.add_argument("--sun", type=float, default=215.0)
    ap.add_argument("--near", action="store_true")
    ap.add_argument("--grey", action="store_true")
    ap.add_argument("--res", type=int, default=960)
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--wear", default="", help="NEW,USED,WORN: a picture of each, <out>_new.png …")
    a = ap.parse_args()
    import bpy
    sc = TS.start()
    sc.fresing.props_detail = "DETAILED"
    TS.light(sc, a.sun)
    bpy.ops.mesh.primitive_plane_add(size=120)
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    from fresing_render.blender.maker_looks import T as Tree
    t = Tree(m)
    co = t.n("ShaderNodeTexCoord").outputs["Object"]
    n, fine = t.noise(co, 1.3, 6.0, 0.62), t.noise(co, 60.0, 6.0, 0.7)
    col = t.scale_col((0.27, 0.265, 0.25), t.m("MULTIPLY", t.rng(n, 0.3, 0.7, 0.75, 1.15), t.rng(fine, 0.3, 0.7, 0.88, 1.08)))
    t.out(t.bsdf(col, t.rng(n, 0.3, 0.7, 0.35, 0.6), 0.0, t.bump(fine, 0.4, 0.0008)))
    bpy.context.object.data.materials.append(m)
    for x in a.things.split(","):
        thing(sc, x, a.near)
    if a.grey:
        g = bpy.data.materials.new("grey")
        g.use_nodes = True
        b = g.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.21, 0.21, 0.21, 1), 0.6
        for me in bpy.data.meshes:
            for i in range(len(me.materials)):
                me.materials[i] = g
    from fresing_render.blender import condition
    from fresing_render.core import condition as CO
    for w in a.wear.split(","):
        out = a.out
        if w:
            choice = CO.of("SLIGHT" if w == "USED" else w)
            condition.dress(sc, list(sc.objects), chosen=(choice, "thing", None))
            out = out.replace(".png", f"_{w.lower()}.png")
        TS.shoot(sc, os.path.abspath(out), tuple(map(float, a.cam.split(","))), tuple(map(float, a.to.split(","))), a.lens, a.ev, a.res, a.samples, a.threads)


if __name__ == "__main__":
    main()
