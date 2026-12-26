"""Round 2: any road vehicle of the app -> <name>_near / _light / _distant.glb + <name>.json (axles, springs' numbers, everything that opens).
Worktree ~/w/all (origin/claude/blissful-sagan-1mh2iq, task 0915: the finished vehicle tasks together).
  ~/venv/bin/python make_vehicles.py <out> <name> …      names: see WANT"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.expanduser("~/w/all"), HERE]
import bpy  # noqa: F401
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import assembly, coarse, kit, looks, parts, spec as SP
from glb import Glb, Palette

RED, WHITE, GREY = (.50, .03, .012), (.66, .66, .64), (.20, .22, .24)
#: name: (kind, choices, paint, {numbers no vehicle of the app has yet: tonnes, height of the middle of weight, how often it bobs a second})
WANT = {
    "truck_square": ("truck", {"design": "truck_long_square", "body": "tractor"}, RED, (8.2, 1.15, 1.7)),
    "truck_site": ("truck", {"design": "truck_site", "body": "tractor"}, (.62, .30, .01), (9.0, 1.2, 1.9)),
    "truck_electric": ("truck", {"design": "truck_electric", "body": "tractor"}, (.03, .16, .30), (10.0, 1.1, 1.7)),
    "curtain": ("semi_curtain", {}, WHITE, (18.0, 1.9, 1.5)),
    "tipper": ("semi_tipper", {"design": "semi_tipper_box"}, GREY, (16.0, 1.7, 1.6)),
    "low_loader": ("semi_low", {"design": "semi_low_ramps"}, (.45, .02, .015), (14.0, 1.1, 1.8)),
    "van": ("van", {"design": "van_large"}, WHITE, (2.6, .85, 1.35)),
    "bus": ("bus", {"design": "bus_city"}, (.05, .22, .42), (13.0, 1.2, 1.25)),
}
WORDS = {"door_fl": "Cab door, left", "door_fr": "Cab door, right", "door_rl": "Rear door, left", "door_rr": "Rear door, right", "legs": "Legs", "tip": "Tip", "ramps": "Ramps"}


def rows(paint):
    r = {"body": (paint, .28, 0), "plate": ((.75, .75, .72), .4, 0), "rubber": ((.012, .012, .012), .85, 0), "mirror": ((.8, .8, .8), .03, 1)}
    r.update({k: (v[0], v[1], v[2]) for k, v in looks.PLAIN.items()})
    return r


def outward(V, T, mat, side):
    """The app's light wheel has its rim's disc facing into the wheel: Blender draws both sides of a face, a game only the front. Here it gets both."""
    a = V[T]
    n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    back = (n[:, 1] * side < -.5 * np.linalg.norm(n, axis=1)) & (mat != looks.KEYS.index("rubber"))
    return np.concatenate([T, T[back][:, ::-1]]), np.concatenate([mat, mat[back]]), back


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
        mat = a["mat"]
        if level == "light" and node.startswith("wheel"):
            T, mat, _ = outward(VV, T, mat, 1 if node.endswith("l") else -1)
        for k in np.unique(mat):
            tt = T[mat == k]
            u, inv = np.unique(tt.ravel(), return_inverse=True)
            out.append((looks.KEYS[k], VV[u], NN[u], inv.reshape(-1, 3)))
    return out


def outline(ps, tol):
    """One look after the other with as few triangles as keep it within ``tol`` metres; small things go. Flat normals."""
    by = {}
    for k, VV, NN, T in ps:
        by.setdefault(k, []).append((VV, T))
    out = []
    for k, L in by.items():
        n = np.cumsum([0] + [len(a) for a, _ in L])
        VV, T = np.concatenate([a for a, _ in L]), np.concatenate([t + n[i] for i, (_, t) in enumerate(L)])
        _, first, inv = np.unique(np.round(VV, 3), axis=0, return_index=True, return_inverse=True)
        VV, T = VV[first], inv.ravel()[T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        root = np.arange(len(VV))                                      # loose lumps smaller than three times the tolerance
        while True:
            m = root[T].min(1)
            new = root.copy()
            for c in range(3):
                np.minimum.at(new, T[:, c], m)
            new = new[new]
            if (new == root).all():
                break
            root = new
        lo, hi = np.full((len(VV), 3), 1e9), np.full((len(VV), 3), -1e9)
        np.minimum.at(lo, root, VV); np.maximum.at(hi, root, VV)
        big = np.sort(hi - lo, 1)[:, 1] > 3 * tol
        T = T[big[root[T[:, 0]]]]
        if not len(T):
            continue
        keep, T2, _ = coarse.coarser(VV, T, tol)
        P = VV[keep]
        a = P[T2]
        nn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
        q = np.linalg.norm(nn, axis=1)
        a, nn = a[q > 1e-9], nn[q > 1e-9] / q[q > 1e-9, None]
        out.append((k, a.reshape(-1, 3), np.repeat(nn, 3, 0), np.arange(len(a) * 3).reshape(-1, 3)))
    return out


def blocks(ps):
    """The shape for far away: every loose lump of a look as the closed skin round its corners (nothing can tear open), wheels too."""
    import bmesh
    out = []
    by = {}
    for k, VV, NN, T in ps:
        by.setdefault("glass" if k in looks.GLASS else k, []).append((VV, T))
    for k, L in by.items():
        n = np.cumsum([0] + [len(a) for a, _ in L])
        VV, T = np.concatenate([a for a, _ in L]), np.concatenate([t + n[i] for i, (_, t) in enumerate(L)])
        _, first, inv = np.unique(np.round(VV, 2), axis=0, return_index=True, return_inverse=True)
        VV, T = VV[first], inv.ravel()[T]
        root = np.arange(len(VV))
        while True:
            m = root[T].min(1)
            new = root.copy()
            for c in range(3):
                np.minimum.at(new, T[:, c], m)
            new = new[new]
            if (new == root).all():
                break
            root = new
        lumps, long = [], {}
        for r in np.unique(root):
            P = VV[root == r]
            size = np.sort(np.ptp(P, 0))
            if size[1] < .5 and size[2] > 2 and k != "glass":            # planks and beams side by side become one deck
                long.setdefault(round(float(P[:, 2].mean()) / .3), []).append(P)
            else:
                lumps.append(P)
        for P in lumps + [np.concatenate(q) for q in long.values()]:
            size = np.sort(np.ptp(P, 0))
            if size[1] < (.35 if k in ("rubber", "glass") else .5) or size[2] < .6:
                continue
            step = .04 if k == "glass" else .12
            c = P.mean(0)
            Q = np.unique(np.round((P - c) / step) * step + c, axis=0)
            P = Q if np.ptp(Q, 0).min() > .02 else np.unique(np.round(P, 2), axis=0)
            if np.ptp(P, 0).min() < .02:                                   # a sheet: it gets a thickness
                P = np.concatenate([P, P + np.eye(3)[np.ptp(P, 0).argmin()] * .03])
            if k == "glass":
                P = P + np.sign(P - ps_mid) * (.05, .04, 0)
            if len(P) < 4:
                continue
            b = bmesh.new()
            for q in P:
                b.verts.new(q)
            bmesh.ops.convex_hull(b, input=b.verts)
            bmesh.ops.dissolve_limit(b, angle_limit=.08, verts=b.verts, edges=b.edges)
            bmesh.ops.triangulate(b, faces=b.faces)
            a = np.array([[v.co[:] for v in f.verts] for f in b.faces])
            b.free()
            if not len(a):
                continue
            nn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
            if (nn * (a.mean(1) - P.mean(0))).sum() < 0:
                a, nn = a[:, ::-1], -nn
            q = np.linalg.norm(nn, axis=1)
            a, nn = a[q > 1e-6], nn[q > 1e-6] / q[q > 1e-6, None]
            out.append(("frit" if k == "glass" else k, a.reshape(-1, 3), np.repeat(nn, 3, 0), np.arange(len(a) * 3).reshape(-1, 3)))
    return out


ps_mid = np.array((0., 0., 0.))


def move(d):
    ax = {"z": (0, 0, 1), "y": (0, -1, 0), "x": (1, 0, 0)}
    if d["how"] == "slide":
        f = np.array(d["far"], float)
        return {"how": "slide", "axis": (f / np.linalg.norm(f)).tolist(), "far": float(np.linalg.norm(f)), "on": d["on"]}
    return {"how": "turn", "axis": ax[d["how"]], "far": float(d["far"]), "on": d["on"]}


def main(out, names):
    os.makedirs("/tmp/tr", exist_ok=True)
    for name in names:
        t0 = time.time()
        kind, own, paint, (tonnes, high, bob) = WANT[name]
        sp = V.new(kind, **own)
        d = SP.design_of(sp)
        lay = d.frame.layout(sp)
        w = assembly.put_together(d.frame.drawn(sp, True).pieces(), lay.axle_list(), lay.size(), *d.frame.limits, "/tmp/tr", True)
        P = w.meta["pivots"]
        info = {"name": name, "kind": kind, "axles": w.meta["axles"], "size": w.meta["size"], "steer": w.meta["steer"], "couplings": {k: list(v) for k, v in (SP.trait(sp, "couplings") or {}).items()}, "hitch": SP.trait(sp, "hitch"),
                "moves": {k: {**move(q), "words": WORDS.get(k, "Door")} for k, q in w.meta["doors"].items()}, "tonnes": tonnes, "high": high, "bob": bob, "nodes": {n: list(P.get(n, (0, 0, 0))) for n in w.rows}, "levels": {}}
        doors, test, ps = {k: kit.Door(tuple(q["pivot"]), q["how"], tuple(q["far"]) if isinstance(q["far"], (list, tuple)) else q["far"], "" if q["on"] == "body" else q["on"]) for k, q in w.meta["doors"].items()}, [], {}
        for n in doors:
            VV = np.concatenate([q[1] for q in pieces(w, n, "light") or pieces(w, n, "near")])
            VV = VV[np.linspace(0, len(VV) - 1, 6).astype(int)]
            ps[n] = kit.Part(n, "steel", VV + np.array(P[n]), np.zeros((1, 3), int), VV * 0 + (0, 0, 1.), n)
            test.append({"node": n, "rest": VV.tolist()})
        for t, q in zip(test, parts.opened([ps[t["node"]] for t in test], doors, {n: 1.0 for n in doors})):
            t["world"] = q.V.tolist()                            # where the app itself puts them when everything stands open
        info["check"] = test
        for lv in ("near", "light"):
            g = Glb()
            pal = Palette(g, rows(paint), looks.GLASS)
            ids = {"": g.node(name)}
            todo = [n for n in w.rows]
            while todo:
                n = todo.pop(0)
                up = info["moves"].get(n, {}).get("on", "")
                up = "" if up == "body" else up
                if up and up not in ids:
                    todo.append(n)
                    continue
                p = pieces(w, n, lv)
                c = np.array(P.get(n, (0, 0, 0)), float) - np.array(P.get(up, (0, 0, 0)) if up else (0, 0, 0), float)
                ids[n] = g.node(n, g.mesh(n, pal.prims(p)) if p else None, c, ids[up])
            info["levels"][lv] = {"bytes": g.save(os.path.join(out, f"{name}_{lv}.glb")), "triangles": g.tris}
        # traffic: the light level in one piece, and its outline for further away ("distant", 0885a's fifth level made here with 0883b's tool)
        ps = [(k, VV + np.array(P.get(n, (0, 0, 0))), NN, T) for n in w.rows for k, VV, NN, T in pieces(w, n, "light")]
        g = Glb()
        pal = Palette(g, rows((1, 1, 1)), looks.GLASS)
        g.node("whole", g.mesh("whole", pal.prims(ps)))
        a = g.tris
        for lv, tol in (("distant", .035), ("far", .18)):
            q = outline(ps, tol) if lv == "distant" else blocks(ps)
            t = g.tris
            g.node(lv, g.mesh(lv, pal.prims(q)))
            info["levels"][lv] = {"triangles": g.tris - t}
        info["body_u"] = pal.u["body"][0]
        info["levels"]["whole"] = {"triangles": a, "bytes": g.save(os.path.join(out, f"{name}_traffic.glb"))}
        json.dump(info, open(os.path.join(out, name + ".json"), "w"), indent=1, default=lambda o: list(o) if isinstance(o, tuple) else float(o) if hasattr(o, "item") else str(o))
        print(name, round(time.time() - t0, 1), "s", {k: v["triangles"] for k, v in info["levels"].items()}, list(info["moves"]), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or list(WANT))
