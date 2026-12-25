"""A tractor and a curtain trailer (branch claude/fervent-thompson-zylgo7, worktree ~/w/truck): parts that move at "near" and "light", the whole
combination in one piece at "light" for traffic.   ~/venv/bin/python make_truck.py <out>"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.expanduser("~/w/truck"), HERE]
import bpy  # noqa: F401
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import assembly, looks, spec as SP
from glb import Glb, Palette

COL = {"truck": (.55, .035, .012), "trailer": (.62, .62, .60)}


def rows(paint):
    r = {"body": (paint, .28, 0), "plate": ((.75, .75, .72), .4, 0), "rubber": ((.012, .012, .012), .85, 0), "mirror": ((.8, .8, .8), .03, 1)}
    r.update({k: (v[0], v[1], v[2]) for k, v in looks.PLAIN.items()})
    return r


def pieces(w, node, level):
    """[(look, V, N, T)] of one moving part, from its own hinge."""
    out = []
    for r in w.rows.get(node, ()):
        a = w.shapes[r.shape].data.get(f"{level}:{r.part}" if r.part else level)
        if a is None:
            continue
        t = np.array((r.turn[0], r.turn[1], 1.0))
        VV, NN, T = a["V"] * t + np.array(r.at), a["N"] * t, a["T"]
        if t[0] * t[1] < 0:
            T = T[:, ::-1]
        for k in np.unique(a["mat"]):
            tt = T[a["mat"] == k]
            u, inv = np.unique(tt.ravel(), return_inverse=True)
            out.append((looks.KEYS[k], VV[u], NN[u], inv.reshape(-1, 3)))
    return out


def main(out):
    os.makedirs(out, exist_ok=True)
    os.makedirs("/tmp/tr", exist_ok=True)
    tr = V.new("truck", design="truck_long_round", body="tractor")
    semi = V.new("semi_curtain", legs="up")
    info, W = {}, {}
    for name, sp in (("truck", tr), ("trailer", semi)):
        d = SP.design_of(sp)
        lay = d.frame.layout(sp)
        w = W[name] = assembly.put_together(d.frame.drawn(sp, True).pieces(), lay.axle_list(), lay.size(), *d.frame.limits, "/tmp/tr", True)
        info[name] = {"axles": w.meta["axles"], "size": w.meta["size"], "pivots": w.meta["pivots"], "couplings": {k: list(v) for k, v in (SP.trait(sp, "couplings") or {}).items()}, "hitch": SP.trait(sp, "hitch")}
        for lv in ("near", "light"):
            g = Glb()
            pal = Palette(g, rows(COL[name]), looks.GLASS)
            root = g.node(name)
            for node in w.rows:
                p = pieces(w, node, lv)
                if p:
                    g.node(node, g.mesh(node, pal.prims(p)), w.meta["pivots"].get(node, (0, 0, 0)), root)
            info[name][lv] = {"bytes": g.save(os.path.join(out, f"{name}_{lv}.glb")), "triangles": g.tris, "surfaces": sum(len(m["primitives"]) for m in g.d["meshes"])}
    # traffic: the combination as one mesh. "body" stands in its own column of the palette, so the game can give each its own colour
    kp = info["truck"]["couplings"].get("fifth_wheel")
    hitch = info["trailer"]["hitch"]
    print(kp, hitch)
    shift = np.array((kp[0] - hitch[1][0], 0, 0))
    g = Glb()
    pal = Palette(g, rows((1, 1, 1)), looks.GLASS)
    ps = []
    for name, off in (("truck", np.zeros(3)), ("trailer", shift)):
        for node in W[name].rows:
            c = np.array(W[name].meta["pivots"].get(node, (0, 0, 0))) + off
            ps += [(k, VV + c, NN, T) for k, VV, NN, T in pieces(W[name], node, "light")]
    g.node("combination", g.mesh("combination", pal.prims(ps)))
    info["combination"] = {"bytes": g.save(os.path.join(out, "traffic.glb")), "triangles": g.tris, "surfaces": 2, "body_u": pal.u["body"][0], "shift": shift.tolist()}
    json.dump(info, open(os.path.join(out, "truck.info.json"), "w"), indent=1, default=lambda o: list(o) if isinstance(o, tuple) else str(o))
    print({k: {a: b for a, b in v.items() if a in ("near", "light", "bytes", "triangles", "couplings", "hitch")} for k, v in info.items()})


main(sys.argv[1])
