"""Round 2: boats of tasks 0892b - e -> <name>_near / _light.glb + <name>.json: what moves, the deck crane's pins, and what she weighs and how she
rolls and turns (the app's own numbers). Worktree ~/w/boats (origin/claude/magical-babbage-lc2arj).   ~/venv/bin/python make_boats.py <out> [name …]"""
import json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.expanduser("~/w/boats"), HERE]
import bpy  # noqa: F401
from fresing_render.core import boats as B
from fresing_render.core.boats import bake, boat_kit as K, looks, ship_frame as F, spec as SP
from fresing_render.core.boats.ship_parts import boat_work_gear as WG
from glb import Glb, Palette

WANT = {"work_boat": ("multicat", {}), "crew_boat": ("ctv_long_foredeck_2", {"cranes": []}), "supply_ship": ("supply_ship", {})}


def rows(sp):
    c = SP.colours(sp)
    r = {k: (c[v], .4, 0) for k, v in {**looks.PAINT, **looks.PLATED}.items()}
    r.update({k: (v[0], v[1], v[2]) for k, v in looks.PLAIN.items()})
    for k in ("under", "boot"):
        r["=" + k] = (c[k], .45, 0)
    return r


def split(a, at, hull):
    """[(look, V, N, T)]: the hull's three paints by the height over the water, as the app's material does it."""
    out = []
    for k in np.unique(a["mat"]):
        key, T = looks.KEYS[k], a["T"][a["mat"] == k]
        if hull and key in ("hull", "plating"):
            z = a["V"][T][:, :, 2].mean(1) + at[2]
            sel = [("=under", z < .06), ("=boot", (z >= .06) & (z < .24)), (key, z >= .24)]
        else:
            sel = [(key, np.ones(len(T), bool))]
        for q, m in sel:
            if m.any():
                u, inv = np.unique(T[m].ravel(), return_inverse=True)
                out.append((q, a["V"][u] - 0.0, a["N"][u], inv.reshape(-1, 3)))
    return out


def main(out, names):
    os.makedirs("/tmp/bt", exist_ok=True)
    for name in names:
        t0 = time.time()
        design, own = WANT[name]
        D = B.design(design)
        sp = B.new(D.kind, design=design)
        if own:
            sp = B.change(sp, **own)
        lay = F.FRAME.layout(sp)
        k = lay.floats()
        info = {"name": name, "design": design, "figures": {a: float(b) for a, b in lay.figures().items()}, "size": {a: float(getattr(lay.size(), a)) for a in ("stern", "bow", "width", "height", "deep")},
                "kind": {a: getattr(k, a) for a in ("length", "beam", "lwl", "bwl", "demi", "draught", "block", "weight", "gm", "roll_damping", "cruise", "top", "accel_s", "stop_lengths", "turn_lengths", "spin", "hull")}, "moves": {}, "cranes": [], "levels": {}}
        for lv in ("near", "light"):
            g = Glb()
            pal = Palette(g, rows(sp), looks.GLASS)
            root = g.node(name)
            ids, place, names_, every = {"body": root}, {"body": np.zeros(3)}, {"body"}, []
            for p in sorted(lay.pieces(), key=lambda q: q.module.role != "hull"):
                got = bake.piece(p, lv, 1.0, "/tmp/bt")
                meta, at = got["meta"], np.array(p.at, float)
                if "body" in got:
                    a = split(got["body"], at, p.module.role in ("hull", "drive"))
                    every += [(q, VV + at, N, T) for q, VV, N, T in a]
                node, todo = F.new_names(sorted(meta["moves"]), names_), dict(meta["moves"])
                node["body"] = "body"
                while todo:
                    for n in [n for n, q in todo.items() if q["on"] not in todo]:
                        q = todo.pop(n)
                        up = node[q["on"]] if q["on"] in node else "body"
                        c = at + q["at"]
                        # (a mesh's points count from the piece's own zero: from here on they count from the hinge)
                        a = [(s, VV - np.array(q["at"]), N, T) for s, VV, N, T in split(got[n], at, False)] if n in got else []
                        ids[node[n]] = g.node(node[n], g.mesh(node[n], pal.prims(a)) if a else None, c - place[up], ids[up])
                        place[node[n]] = c
                        info["moves"][node[n]] = {"how": q["how"], "axis": list(q["axis"]), "lo": q["lo"], "hi": q["hi"], "on": up, "free": q["free"], "words": q["title"], "at": c.tolist()}
                for i, own_, P in meta["many"]:                                          # rails, bollards, windows: one shape, many places
                    u = bake.piece(F.unit(i, own_), lv, 1.0, "/tmp/bt")
                    if "body" not in u:
                        continue
                    for x, y, z, turn in np.array(P, float).reshape(-1, 4):
                        c_, s_ = math.cos(turn), math.sin(turn)
                        R = np.array(((c_, -s_, 0), (s_, c_, 0), (0, 0, 1)))
                        every += [(q, VV @ R.T + at + (x, y, z), N @ R.T, T) for q, VV, N, T in split(u["body"], (0, 0, 0), False)]
                if lv == "near" and "crane_ram1" in meta["moves"]:
                    made, was = [], K.Crane.build
                    K.Crane.build = lambda self: (made.append(self), was(self))[1]
                    F.model_of(p, "near", 1.0)
                    K.Crane.build = was
                    c = made[-1]
                    q = c.points(*c.pose[:2])
                    flip = np.array((-1.0, -1.0, 1.0)) if p.module.id == "work_crane" else np.ones(3)      # (its module turns it half round)
                    turn = np.array((p.turn[0], p.turn[1], 1.0)) * flip
                    tst = []                             # the app's own places for four poses: the hook, the elbow and the folding ram's pin, on the boat
                    for boom, jib, ext, slew in ((-57, 123, 0, 0), (46, 9, 1.1, 0), (60, -20, .4, 90), (10, 0, 1.4 * c.k, -120)):
                        mv = K.Crane(c.at, c.k, slew, boom, jib, ext, fold=c.fold).build()[1]
                        tst.append({"pose": [boom, jib, ext, slew], "at": {m: (np.array(mv[f"crane_{m}"].at) * turn + at).tolist() for m in ("hook", "jib", "ram2")}})
                    info["cranes"].append({"nodes": {m: node[f"crane_{m}"] for m in ("slew", "boom", "jib", "out1", "out2", "hook", "ram1", "rod1", "ram2", "rod2")}, "k": c.k, "pose": list(c.pose), "at": (c.at * turn + at).tolist(), "turn": turn.tolist(),
                                           **{m: (q[m] if m in "AB" else getattr(c, m)).tolist() for m in "ABCDG"}, "L1": c.L1, "L2": c.L2, "check": tst})
            if lv == "near":                             # half her breadth at the water, stern to bow: where the game draws no sea
                P = np.concatenate([VV[T] for q, VV, N, T in every if q in ("=under", "=boot", "hull", "plating")])
                cut, zs = [], P[:, :, 2] - .2
                for i, j in ((0, 1), (1, 2), (2, 0)):
                    m = zs[:, i] * zs[:, j] < 0
                    f = (zs[m, i] / (zs[m, i] - zs[m, j]))[:, None]
                    cut.append((np.flatnonzero(m), P[m, i] + (P[m, j] - P[m, i]) * f))
                tri, at_ = np.concatenate([c_[0] for c_ in cut]), np.concatenate([c_[1] for c_ in cut])
                o = np.argsort(tri, kind="stable")
                seg = at_[o].reshape(-1, 2, 3)                       # where the hull's skin crosses the water: one line a triangle
                Q = np.concatenate([seg[:, 0] + (seg[:, 1] - seg[:, 0]) * u for u in np.linspace(0, 1, 60)])
                x = np.linspace(Q[:, 0].min(), Q[:, 0].max(), 33)
                info["outline"] = {"x0": float(x[0]), "x1": float(x[-1]), "half": [float(np.abs(Q[(Q[:, 0] >= a_) & (Q[:, 0] <= b_)][:, 1]).max(initial=0)) for a_, b_ in zip(x, x[1:])]}
                D_ = lay.free_deck() if hasattr(lay, "free_deck") else None
                info["deck"] = [float(v) for v in np.ravel(D_)] if D_ is not None else []
            g.d["nodes"][root]["mesh"] = g.mesh("body", pal.prims(every))
            info["levels"][lv] = {"triangles": g.tris, "bytes": g.save(os.path.join(out, f"{name}_{lv}.glb"))}
        json.dump(info, open(os.path.join(out, name + ".json"), "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
        print(name, round(time.time() - t0, 1), "s", info["levels"], info["figures"], list(info["moves"]), flush=True)


main(sys.argv[1], sys.argv[2:] or list(WANT))
