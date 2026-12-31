"""1034a - the numbers of the page: sizes, cost at each level, what may not touch, the photos' cameras. ``python check.py [what ...]``

what = fold, stand, clip, cost, photos (all when none is named); writes a line each and, with --json <file>, the numbers.
"""
import importlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K          # noqa: E402  (Blender first)
import bpy               # noqa: E402
import fit               # noqa: E402
import numpy as np       # noqa: E402
import photos            # noqa: E402
import stage as S        # noqa: E402
from mathutils.bvhtree import BVHTree   # noqa: E402

THINGS = ("chair", "barbecue", "bike", "radio", "gloves", "bag")


def meshes(root):
    """name -> (points in mm, faces, tree) of every part as it is drawn, modifiers and all."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in root.children_recursive:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", v)
        m = np.array(o.matrix_world)
        v = (v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) * 1000
        f = [tuple(p.vertices) for p in me.polygons]
        out[o.name] = (v, f, BVHTree.FromPolygons(v.tolist(), f))
        e.to_mesh_clear()
    return out


def fold(steps=41):
    """The chair from open to shut: which parts of its three moving frames cut into each other, at any of the steps."""
    import chair
    hits, K.LEVEL = {}, 1
    for q in np.linspace(0, 1, steps):
        S.fresh()
        parts = meshes(chair.build(fold=float(q)))
        group = {"back": [], "rear": [], "seat": []}
        for n in parts:
            b = n.split(".")[0]
            g = "back" if b in ("long leg", "back slat", "front stretcher") else "rear" if b in ("short leg", "rear stretcher") else "seat" if b.startswith("seat") else None
            if g:
                group[g].append(n)
        for a, b in (("back", "rear"), ("back", "seat"), ("rear", "seat")):
            for x in group[a]:
                for y in group[b]:
                    if parts[x][2].overlap(parts[y][2]):
                        hits.setdefault((x, y), []).append(round(float(q), 3))
    return hits


def stand():
    """What of the bike touches the ground: the front tyre and the stand's two feet, the rear tyre free."""
    import bike
    S.fresh()
    K.LEVEL = 0
    p = meshes(bike.build())
    low = {n: round(float(v[0][:, 2].min()), 1) for n, v in p.items() if n.split(".")[0] in ("tyre", "stand foot")}
    return {"lowest of all": round(min(float(v[0][:, 2].min()) for v in p.values()), 1), **low}


def clip():
    """The hand microphone in its clip: the stud's place in the slot, and what of the microphone touches what is not the clip."""
    import radio
    S.fresh()
    K.LEVEL = 0
    p = meshes(radio.build())
    stud, cl = p["mic stud"][0], p["clip"][0]
    mic = [n for n in p if n.startswith("mic ") and n not in ("mic stud", "mic socket")] + ["talk key"]
    rest = [n for n in p if n not in mic and not n.startswith(("mic stud", "clip", "cord", "mic s", "talk key"))]
    return {"stud in the clip's width (mm)": [round(float(x), 1) for x in (stud[:, 0].min() - cl[:, 0].min(), cl[:, 0].max() - stud[:, 0].max())],
            "neck passes the clip's sheet": bool(stud[:, 1].min() < cl[:, 1].min() and stud[:, 1].max() > cl[:, 1].max()),
            "microphone through the radio": [(a, b) for a in mic for b in rest if p[a][2].overlap(p[b][2])]}


def cost():
    """Triangles, MB as a saved file and seconds to make, at 30 cm, 3 m and 15 m."""
    out = {}
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"close_{os.getpid()}.blend")
    for t in THINGS:
        for lv in (0, 1, 2):
            S.fresh()
            K.LEVEL = lv
            a = time.time()
            r = importlib.import_module(t).build()
            tri = K.triangles(r)
            sec = time.time() - a
            lo, hi = S.box_of(r)
            bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True)
            out.setdefault(t, []).append(dict(triangles=tri, mb=round(os.path.getsize(tmp) / 1e6, 1), seconds=round(sec, 1), box=[round(float(x) * 1000) for x in hi - lo]))
            os.remove(tmp)
    K.LEVEL = 0
    return out


def cameras():
    out = {}
    for t, rows in photos.PHOTOS.items():
        for n, w, h, p in rows:
            pts, px = [a[1] for a in p], [a[2] for a in p]
            q = fit.solve(pts, px, w, h, **photos.KNOWN.get(t, {}))
            d, mm = fit.report(q, pts, px, w, h)
            size = max(np.ptp([a for a in pts if a[0] != "ring"], 0))
            i = int(mm.argmax())
            out.setdefault(t, []).append(dict(photo=n, places=len(p), mean=round(float(mm.mean()), 1), largest=round(float(mm.max()), 1), at=p[i][0], share=round(float(mm.max() / size * 100), 1), lens=round(float(36 * np.exp(q[6])))))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    js = a.pop(a.index("--json") + 1) if "--json" in a else None
    a = [x for x in a if x != "--json"]
    todo = dict(photos=cameras, fold=fold, stand=stand, clip=clip, cost=cost)
    got = {}
    for k in a or todo:
        got[k] = todo[k]()
        print(k, json.dumps(got[k] if k != "fold" else [[*x, s] for x, s in got[k].items()], indent=None), flush=True)
    if js:
        json.dump({k: v if k != "fold" else [[*x, s] for x, s in v.items()] for k, v in got.items()}, open(js, "w"), indent=1)
